"""LinkedIn, la page Flitnco (fondateur, 15/12/2026 : « il faut publier à chaque fois sur les 4 réseaux »), par Post for Me. Le carrousel y part
en post multi images, la vidéo en vidéo ; la légende est celle d'une page d'entreprise (ton posé, pas d'appel à commenter), trois hashtags.
Un réseau qui refuse ne bloque pas les autres (commun.tenter). Aucune clé ici : celle de Post for Me vient du secret POST_FORME."""
import re
from commun import LINKEDIN, TIRETS, pfm_publier

HEURE_CARROUSEL = (12, 15)   # la pause déjeuner, heure de Paris ; tout de suite si elle est passée
HEURE_VIDEO = (17, 30)       # la fin de journée de bureau
HASHTAGS = '#culture #actualité #soireequiz'
SOIREE = 'https://flitnco.com/soiree-quiz'


def _fin(sources, sujet, hashtags=HASHTAGS, quiz=None):
    return (f"Jouez ces sujets en soirée quiz d'équipe : {SOIREE}\nOu seul, dans l'application : tapez « {sujet} » dans Flit{' (' + quiz + ')' if quiz else ''}.\n\n"
            f"{sources}\n\n{hashtags}")


def _net(t):
    if TIRETS.search(t):  # sans_tirets effacerait aussi les retours à la ligne et le trait d'union de l'adresse de la soirée quiz
        raise RuntimeError('tiret dans la légende LinkedIn')
    return re.sub(r'\n{3,}', '\n\n', t).strip()[:3000]


def legende_carrousel(actus, habit, sources):
    """Le titre, une ligne numérotée par actu (la phrase de la slide), l'invitation à jouer en équipe, les sources, trois hashtags."""
    lignes = '\n'.join(f"{k}. {a['phrase']}" for k, a in enumerate(actus, 1))
    return _net(f"{habit['titre_tiktok']}\n\nL'actu culture du jour en {len(actus)} points :\n{lignes}\n\n{_fin(sources, habit['sujet_flit'], quiz=habit.get('quiz'))}")


def legende_video(d, sujet, sources):
    """Le titre, les premières phrases lues (hors phrase Flit et fin), l'invitation à jouer en équipe, les sources, trois hashtags."""
    dits = [p['dit'] for p in d['phrases'] if p.get('scene') not in ('flit', 'fin') and not p['dit'].rstrip().endswith('?')][:4]
    return _net(f"{d['titre_tiktok']}\n\n{' '.join(dits)}\n\n{_fin(sources, sujet)}")


def legende_ecrite(texte, sujet, sources):
    """La légende déjà écrite d'une vidéo de la réserve : même fin, sans le mot dièse de l'actualité (ce n'en est pas une)."""
    return _net(f"{texte}\n\n{_fin(sources, sujet, '#culture #patrimoine #soireequiz')}")


def publier(medias, legende, quand):
    return pfm_publier(LINKEDIN, medias, legende, {'linkedin': {}}, quand)
