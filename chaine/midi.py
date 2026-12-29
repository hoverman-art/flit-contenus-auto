"""La pub question de 12 h 15 (fondateur, 28/12/2026 : une pub courte avant le post du soir ; avec voix permise depuis le 29/12/2026). TikTok, Instagram et YouTube, pas LinkedIn.
Lancée À LA MAIN seulement, depuis le Mac, film par film ; aucun horaire automatique ne l'appelle, et l'oubli de FLIT_PUBLIER=oui reste un essai.
Sa fiche est dans etat/films_castor.json, comme celles du soir, sous la clé « AAAA-MM-JJ-midi » : mêmes contrôles que castor.py, sauf la durée.
L'envoi se retient dans l'état du jour sous « midi » : jour.py met ces posts là de côté, et eux seuls, quand il regarde si la journée est prise.
Usage : FLIT_JOUR=2027-01-04 python3 chaine/midi.py          (essai à blanc : rien ne part, rien n'est écrit)
        FLIT_JOUR=2027-01-04 FLIT_PUBLIER=oui python3 chaine/midi.py"""
import datetime, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gabarits'))
import castor, commun, doc_envoi, medias
from commun import INSTAGRAM, TIKTOK, Attendu, log
from youtube import YOUTUBE

# 60 s depuis le 29/12/2026 : le fondateur a accepté pour midi un film raconté de 48 s, dans la méthode de la galette (avant : 30 s, des pubs sans voix).
HEURE, DERNIERE_MINUTE, DUREE = (12, 15), (11, 45), (12, 60.5)
COMPTES = {'tiktok': TIKTOK, 'instagram': INSTAGRAM, 'youtube': YOUTUBE}
SERIE = {'reseaux': ('tiktok', 'instagram'), 'creneaux_tk': [HEURE], 'heure_ig': HEURE, 'heure_yt': HEURE}      # YouTube reçoit toujours la vidéo (video.diffuser)


def a(h, m): return datetime.datetime.combine(commun.aujourdhui(), datetime.time(h, m), tzinfo=commun.PARIS)


def a_l_heure(limite):
    """Passé cette heure, Post for Me publierait « tout de suite » : la pub ne part pas du tout."""
    if commun.maintenant() >= a(*limite): raise Attendu(f"trop tard pour la pub de {HEURE[0]} h {HEURE[1]} du {commun.aujourdhui()}")


def deja_a_midi():
    """Les posts à moins d'une heure de 12 h 15 sur nos trois comptes : Post for Me fait foi, même si l'état s'est perdu ou si un envoi a été coupé."""
    return [(r, i) for t, i, comptes in commun.posts_du_jour() for r, c in COMPTES.items() if c in comptes and commun.reseau_voulu(r) and abs((t - a(*HEURE)).total_seconds()) < 3600]


def main():
    os.environ.setdefault('FLIT_PUBLIER', 'non'); essai = os.environ['FLIT_PUBLIER'] != 'oui'
    if os.environ.get('GITHUB_EVENT_NAME') == 'schedule': raise Attendu('la pub de midi se lance à la main, jamais par l’horaire')
    if not commun.en_service(): return None
    jour = str(commun.aujourdhui()); e = commun.etat_lire()
    if commun.parti(e.get('midi')): log('la pub de midi est déjà partie :', {r: e['midi'].get(r) for r in COMPTES}); return e['midi']
    a_l_heure(DERNIERE_MINUTE)
    f = castor.file().get(f'{jour}-midi')
    if not f: raise Attendu(f'aucune pub dans la file pour {jour}-midi')
    if isinstance(f, dict) and any(x['sha256'] == f.get('sha256') for x in castor.partis()): raise Attendu('ce film est déjà sorti')
    non = castor.reproches_fiche(f)
    if non: raise Attendu('pub de midi refusée : ' + ' | '.join(non))
    if castor.quiz_mort(f['quiz']): raise Attendu(f"pub de midi refusée : la page du quiz n'existe pas ({f['quiz']})")
    pris = deja_a_midi()
    if pris: raise Attendu(f'il y a déjà un post autour de {HEURE[0]} h {HEURE[1]}, rien n’est renvoyé : {pris}')
    vers = os.path.join(medias.dossier('medias'), 'midi', jour); mp4 = os.path.join(vers, 'video.mp4')
    try: doc_envoi.telecharger_release(f, vers)
    except Exception as x: raise Attendu(f"pub de midi « {f['release']} » introuvable, ou différent du film regardé : {type(x).__name__} {x}"[:300])
    duree, non = castor.reproches_film(mp4, DUREE)
    if non: raise Attendu('pub de midi refusée : ' + ' | '.join(non))
    L, ia = castor.legendes(f), f.get('ia') is not False
    media = 'https://exemple.invalid/video.mp4' if essai else commun.pfm_envoyer(mp4)
    a_l_heure((HEURE[0], HEURE[1] - 6))                                            # l'envoi du fichier a pu durer ; TikTok demande cinq minutes d'avance
    envoi = doc_envoi.diffuser(media, {'question': f['titre'], 'legendes': L, 'ia': ia, 'mots': ['quiz', 'culture générale', 'question', 'Flit']}, SERIE)
    fait = {'format': 'video', 'castor': f['release'], 'actu': f['titre'], 'quiz': f['quiz'], 'duree': round(duree, 1), 'texte': [], 'legende_tiktok': L['tiktok'], 'legende_instagram': L['instagram'],
            'youtube_titre': L['youtube']['titre'], 'youtube_description': L['youtube']['description'], **envoi}
    if essai: log('ESSAI, rien n’est parti :', json.dumps(envoi, ensure_ascii=False)); return fait
    e = commun.etat_lire(); e['midi'] = fait; commun.etat_ecrire(e)
    json.dump(castor.partis() + [{'jour': jour, 'release': f['release'], 'sha256': f['sha256']}], open(os.path.join(castor.ETAT, castor.PARTIS), 'w'), ensure_ascii=False, indent=1)
    commun.historique_ajouter([f['titre']])
    log('la pub de midi est programmée :', json.dumps({r: envoi[r] for r in ('tiktok', 'instagram', 'youtube', 'erreurs', 'heures')}, ensure_ascii=False)); return fait


if __name__ == '__main__':
    try: main()
    except Attendu as x: sys.exit(f'PUB DE MIDI NON ENVOYÉE : {x}')
