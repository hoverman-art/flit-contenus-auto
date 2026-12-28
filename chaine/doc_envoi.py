"""L'envoi du documentaire, le jeudi (chaine/jour.py l'appelle ; pas prêt, un carrousel prend sa place). Une seule porte : doc_regles.peut_publier.
Le réglage etat/documentaire_reglage.json n'est écrit que par la session principale : {"publier": true, "seul": true, "accord": {"nouvel-an": 123}},
où 123 est le numéro du passage GitHub dont le film a été REGARDÉ ; un film monté sur une machine se dépose dans une release brouillon et se nomme
{"release": "film-nouvel-an", "sha256": "empreinte de video.mp4"} (une liste d'identifiants marche aussi : le dernier film calculé sur main part alors).
Absent ou éteint : la chaîne d'avant, sans aucun changement. L'envoi est noté AVANT de partir : une coupure ne le fait jamais partir deux fois
(video.reprendre_l_envoi regarde alors Post for Me)."""
import datetime, glob, hashlib, json, os, shutil, subprocess, time
import commun, doc_regles as R, medias
from commun import ETAT, RACINE, log

PRET = os.path.join(medias.dossier('medias'), 'pret')


def _json(nom, defaut):
    f = os.path.join(ETAT, nom); return json.load(open(f)) if os.path.exists(f) else defaut


def reglage(): return _json('documentaire_reglage.json', {})


def actif(): return reglage().get('publier') is True


def diffuser(media, fiche, serie=None):
    """Les comptes de Flit, chacun à son heure, par la fonction de la vidéo du jour. LinkedIn : du lundi au vendredi seulement.
    `serie` : les réseaux et les heures d'un autre rendez vous (midi.py)."""
    import linkedin, video, youtube
    L, q = fiche['legendes'], fiche['question']; cles = sorted(R.cles(q)); assert linkedin and youtube
    conf = {'title': commun.sans_tirets(q)[:90], 'privacy_status': 'public', 'allow_comment': True, 'allow_duet': True, 'allow_stitch': True, 'disclose_your_brand': True, 'disclose_branded_content': False, 'is_ai_generated': fiche.get('ia') is True}
    reseaux = ('tiktok', 'instagram') + (('linkedin',) if commun.aujourdhui().weekday() < 5 else ())
    return video.diffuser({'reseaux': reseaux, 'creneaux_tk': video.ACTU['creneaux_tk'], 'heure_ig': video.ACTU['heure_ig'], 'ia': fiche.get('ia') is True, 'conf_ig': {'is_ai_generated': fiche.get('ia') is True}, **(serie or {})}, media, L['tiktok'], conf, L['instagram'], [], (L['youtube']['titre'], L['youtube']['description'], fiche.get('mots') or cles + ['culture générale', 'histoire', "d'où ça vient"]), L['linkedin'])


def gh(*a, essais=3):
    """Trois essais : une seconde de panne chez GitHub ne doit pas remplacer un film par un carrousel."""
    for k in range(essais):
        try: return subprocess.run(['gh', *a, *(['--clobber'] if a[0] == 'release' else [])], check=True, timeout=900)
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            if k + 1 == essais: raise
            time.sleep(20 * (k + 1))


def telecharger(passage, vers): gh('run', 'download', str(passage), '-R', os.environ['GITHUB_REPOSITORY'], '-n', 'film', '-D', vers)


def telecharger_release(a, vers):
    """Un film fait à la main : ses fichiers sont dans une release brouillon, et l'empreinte de la vidéo dit que c'est bien celle qui a été regardée."""
    os.makedirs(vers, exist_ok=True); gh('release', 'download', a['release'], '-R', os.environ['GITHUB_REPOSITORY'], '-p', 'video.mp4', '-p', 'fiche.json', '-D', vers)
    if hashlib.sha256(open(os.path.join(vers, 'video.mp4'), 'rb').read()).hexdigest() != a['sha256']: shutil.rmtree(vers); raise ValueError('ce n’est pas le film regardé')


def rapatrier(dossier, partis):
    """Le film nommé par l'accord remplace celui du même nom : un recalcul sur main n'est pas le film qui a été regardé."""
    a = reglage().get('accord')
    for ident, passage in a.items() if isinstance(a, dict) else []:
        if ident in partis or not passage: continue
        shutil.rmtree(os.path.join(dossier, ident), ignore_errors=True); os.makedirs(dossier, exist_ok=True)
        try: telecharger_release(passage, os.path.join(dossier, ident)) if isinstance(passage, dict) else telecharger(passage, dossier)
        except Exception as x: raise commun.Attendu(f'film du passage {passage} introuvable : {type(x).__name__}')


def publier(dossier=None):
    """Envoie le film prêt, ou lève Attendu avec TOUTES les raisons de ne pas l'envoyer (un carrousel prend alors sa place)."""
    faits = _json('documentaires.json', []); partis = {x['id'] for x in faits}; dossier = dossier or PRET; rapatrier(dossier, partis)
    f = sorted(glob.glob(os.path.join(dossier, '*', 'fiche.json')), key=lambda f: (os.path.basename(os.path.dirname(f)) not in partis, os.path.basename(os.path.dirname(f)) in (reglage().get('accord') or []), os.path.getmtime(f)))
    if not f: raise commun.Attendu('aucun documentaire prêt cette semaine')
    fiche, mp4 = json.load(open(f[-1])), os.path.join(os.path.dirname(f[-1]), 'video.mp4'); e = commun.etat_lire()
    deja = next((x['jour'] for x in faits if x['id'] == fiche['id']), None) or e.get('video_envoi')
    ok, non = R.peut_publier(fiche['controles'], {'id': fiche['id'], 'envoi': deja}, reglage())
    if not ok or not os.path.exists(mp4): raise commun.Attendu('documentaire non envoyé : ' + ' | '.join(non or ['film absent']))
    essai = os.environ.get('FLIT_PUBLIER', 'oui') != 'oui'
    if not essai: e['video_envoi'], e['video_envoi_a'] = fiche['question'], datetime.datetime.now(datetime.timezone.utc).isoformat(); commun.etat_ecrire(e)
    envoi = diffuser('https://exemple.invalid/video.mp4' if essai else commun.pfm_envoyer(mp4), fiche)
    e = commun.etat_lire(); e['video'] = {'format': 'video', 'documentaire': fiche['id'], 'actu': fiche['question'], 'texte': fiche['texte'], 'duree': fiche['duree'], 'legende_tiktok': fiche['legendes']['tiktok'], 'legende_instagram': fiche['legendes']['instagram'], 'legende_linkedin': fiche['legendes']['linkedin'], **{k: envoi[k] for k in ('tiktok', 'instagram', 'youtube', 'linkedin', 'erreurs', 'tiktok_raison', 'heures')}}
    if essai: log('ESSAI', json.dumps(envoi, ensure_ascii=False)); return e['video']
    commun.etat_ecrire(e); json.dump(faits + [{'id': fiche['id'], 'question': fiche['question'], 'mots': sorted(R.cles(fiche['question'])), 'jour': str(commun.aujourdhui())}], open(os.path.join(ETAT, 'documentaires.json'), 'w'), ensure_ascii=False, indent=1)
    return e['video']
