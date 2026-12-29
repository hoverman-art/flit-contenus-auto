"""Les films du castor (fondateur, 26/12/2026 : « des video viral meme pour les pub donc aussi longue que les documentaire »), le mardi et le samedi.
La file est etat/films_castor.json, remplie par la session principale, film par film, APRÈS les avoir regardés en entier :
  {"2026-12-29": {"release": "film-castor-2912", "sha256": "empreinte de video.mp4", "titre": "Il ne manque que toi", "sujet": "Culture générale",
                  "quiz": "https://flitnco.com/quiz?q=Culture%20g%C3%A9n%C3%A9rale", "ia": true, "valide": {"version": "hybride", "le": "2026-12-28"},
                  "legendes": {"tiktok": "…", "instagram": "…", "linkedin": "…", "youtube": {"titre": "…", "description": "…"}}}}
`release` : une release BROUILLON de ce dépôt qui porte video.mp4 (personne ne la voit). Rien ne part si l'empreinte n'est pas celle du film regardé,
si le film n'a pas la forme voulue ou si une légende manque : un carrousel prend alors sa place (jour.py), jamais un film raté."""
import datetime, json, os, re, subprocess, urllib.error, urllib.parse
import commun, doc_envoi, medias
from commun import ETAT, TIRETS, Attendu, log

FILE, PARTIS = 'films_castor.json', 'films_castor_partis.json'
DUREE, TAILLE, NIVEAU = (45, 60.5), (1080, 1920), (-17, -11)
MAXI = {'tiktok': 2150, 'instagram': 2150, 'linkedin': 3000}


def file(): return doc_envoi._json(FILE, {})


def partis(): return doc_envoi._json(PARTIS, [])


def _lien(quiz):
    u = urllib.parse.urlparse(str(quiz or ''))
    return u.scheme == 'https' and u.netloc in ('flitnco.com', 'www.flitnco.com')


def legendes(f):
    """Les quatre légendes, chacune avec le lien du quiz (ajouté à la fin quand le texte ne le porte pas)."""
    L = f.get('legendes') or {}; yt = L.get('youtube') if isinstance(L.get('youtube'), dict) else {}
    avec = lambda t: t if f['quiz'] in t else f"{t.rstrip()}\n\nLe quiz : {f['quiz']}"
    return {**{r: avec(str(L[r])) for r in MAXI}, 'youtube': {'titre': str(yt['titre']), 'description': avec(str(yt['description']))}}


def reproches_fiche(f):
    """Ce qui manque à la fiche d'un film, en clair ; une liste vide : elle est complète."""
    if not isinstance(f, dict): return ['fiche illisible']
    non = [f'{c} manquant' for c in ('release', 'sha256', 'titre') if not str(f.get(c) or '').strip()]
    if not re.fullmatch(r'[0-9a-f]{64}', str(f.get('sha256') or '')): non.append('empreinte sha256 mal écrite')
    v = f.get('valide') if isinstance(f.get('valide'), dict) else {}      # le verrou de version (fondateur, 27/12/2026) : posé par la session principale après son accord, jamais avant
    if v.get('version') != 'hybride' or not re.fullmatch(r'20\d\d-\d\d-\d\d', str(v.get('le') or '')): non.append('version hybride pas validée par le fondateur')
    if not _lien(f.get('quiz')): return non + ['le lien du quiz n’est pas une adresse https de flitnco.com']
    L = f.get('legendes') or {}; yt = L.get('youtube') if isinstance(L.get('youtube'), dict) else {}
    non += [f'légende {r} manquante' for r in MAXI if not str(L.get(r) or '').strip()] + [f'YouTube sans {c}' for c in ('titre', 'description') if not str(yt.get(c) or '').strip()]
    if non: return non
    finies = legendes(f); textes = {**{r: finies[r] for r in MAXI}, 'youtube titre': finies['youtube']['titre'], 'youtube description': finies['youtube']['description'], 'titre': str(f['titre'])}
    non += [f'légende {r} trop longue ({len(finies[r])} caractères)' for r, m in MAXI.items() if len(finies[r]) > m]
    if len(finies['youtube']['titre']) > 100: non.append('titre YouTube de plus de 100 caractères')
    non += [f'tiret dans {r}' for r, t in textes.items() if TIRETS.search(t)]
    try: commun.verifier_sensible(*textes.values())
    except RuntimeError as x: non.append(str(x)[:200])
    return non


def reproches_film(mp4, bornes=DUREE):
    """La forme du film, mesurée : 45 à 60 secondes (12 à 60 pour midi.py), 1080x1920, H.264, une bande son au niveau des autres vidéos."""
    s = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration:stream=codec_type,codec_name,width,height', '-of', 'json', mp4], capture_output=True, text=True).stdout or '{}')
    image = next((x for x in s.get('streams', []) if x['codec_type'] == 'video'), {}); son = any(x['codec_type'] == 'audio' for x in s.get('streams', [])); duree = float((s.get('format') or {}).get('duration') or 0); non = []
    if not bornes[0] <= duree <= bornes[1]: non.append(f'{duree:.1f} s au lieu de {bornes[0]} à {int(bornes[1])}')
    if (image.get('width'), image.get('height')) != TAILLE: non.append(f"image de {image.get('width')}x{image.get('height')} au lieu de 1080x1920")
    if image.get('codec_name') != 'h264': non.append(f"image en {image.get('codec_name')}, pas en H.264")
    if not son: return duree, non + ['aucun son']
    j = re.findall(r'I:\s*(-?[\d.]+|-?inf) LUFS', subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', mp4, '-vn', '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr)
    niveau = float(j[-1]) if j else float('-inf')
    return duree, non + ([] if NIVEAU[0] <= niveau <= NIVEAU[1] else [f'niveau sonore de {niveau} LUFS (attendu : autour de 14 négatifs)'])


def quiz_mort(quiz):
    """Vrai si la page du quiz n'existe pas (404 ou 410). Un réseau lent n'est pas une page morte."""
    try: commun.http(quiz, delai=30)
    except urllib.error.HTTPError as x: return x.code in (404, 410)
    except Exception as x: log('page du quiz non vérifiée :', type(x).__name__)
    return False


def publier(dossier=None):
    """Envoie le film du jour aux quatre comptes, ou lève Attendu avec toutes les raisons (un carrousel prend sa place)."""
    jour = str(commun.aujourdhui()); f = file().get(jour)
    if not f: raise Attendu(f'aucun film du castor dans la file pour le {jour}')
    if isinstance(f, dict) and any(x['sha256'] == f.get('sha256') for x in partis()): raise Attendu('ce film du castor est déjà sorti')
    non = reproches_fiche(f)
    if non: raise Attendu('film du castor refusé : ' + ' | '.join(non))
    if quiz_mort(f['quiz']): raise Attendu(f"film du castor refusé : la page du quiz n'existe pas ({f['quiz']})")
    vers = os.path.join(dossier or medias.dossier('medias'), 'castor', jour); mp4 = os.path.join(vers, 'video.mp4')
    try: doc_envoi.telecharger_release(f, vers)
    except Exception as x: raise Attendu(f"film du castor « {f['release']} » introuvable ou différent du film regardé : {type(x).__name__} {x}"[:300])
    duree, non = reproches_film(mp4)
    if non: raise Attendu('film du castor refusé : ' + ' | '.join(non))
    essai = os.environ.get('FLIT_PUBLIER', 'oui') != 'oui'; e = commun.etat_lire(); L = legendes(f); ia = f.get('ia') is not False
    if not essai: e['video_envoi'], e['video_envoi_a'] = f['titre'], datetime.datetime.now(datetime.timezone.utc).isoformat(); commun.etat_ecrire(e)
    envoi = doc_envoi.diffuser('https://exemple.invalid/video.mp4' if essai else commun.pfm_envoyer(mp4), {'question': f['titre'], 'legendes': L, 'ia': ia, 'mots': ['castor', 'quiz', 'culture générale', 'Flit']})
    e = commun.etat_lire(); e['video'] = {'format': 'video', 'castor': f['release'], 'actu': f['titre'], 'quiz': f['quiz'], 'duree': round(duree, 1), 'texte': [], 'legende_tiktok': L['tiktok'], 'legende_instagram': L['instagram'],
                                          'youtube_titre': L['youtube']['titre'], 'youtube_description': L['youtube']['description'], 'legende_linkedin': L['linkedin'], **envoi}
    if essai: log('ESSAI', json.dumps(envoi, ensure_ascii=False)); return e['video']
    commun.etat_ecrire(e); json.dump(partis() + [{'jour': jour, 'release': f['release'], 'sha256': f['sha256']}], open(os.path.join(ETAT, PARTIS), 'w'), ensure_ascii=False, indent=1)
    commun.historique_ajouter([f['titre']])       # le titre, pas « Cinéma » : un thème entier serait écarté des carrousels suivants
    return e['video']
