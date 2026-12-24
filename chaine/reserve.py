"""La réserve de vidéos (fondateur, 24/12/2026 : « il faut toujours une vidéo de secours »). Quand la vidéo du jour ne peut pas se faire (quota
du modèle épuisé, pas de photo libre, faits non recoupés, aucun événement), une vidéo de la réserve est montée le jour même par la même
chaîne (voix Google Chirp, sous titres, habillages), SANS UN SEUL appel au modèle : texte, choix des photos, légendes et hashtags sont déjà
écrits dans reserve/<id>.json, les photos sont dans reserve/photos/<id>/ (licences libres, créditées).

Un scénario est de la culture intemporelle. Il porte son étiquette (« PATRIMOINE », « SCIENCES »…), jamais « INFO DU JOUR » ni « EN CE MOMENT »,
et ses légendes ne parlent pas d'actualité. Chaque phrase de fait garde deux sources au moins, avec l'extrait lu (tests/test_reserve.py
vérifie que chaque nombre s'y lit ; reserve/verifier_sources.py relit les pages). `du` et `au` (MM-JJ) : un scénario de saison ne sort que
dans ses dates, et il y passe devant les autres. Une vidéo ne sert qu'une fois (etat/reserve.json).
Pour en ajouter une : copier un fichier, remplir `phrases`, `sources`, `grille` (les quatre questions), poser les photos, lancer les tests."""
import glob, json, os
import commun
from commun import RACINE, aujourdhui

DOSSIER = os.path.join(RACINE, 'reserve')
ETAT = commun.ETAT
MINI = 3  # sous ce nombre de vidéos utilisables, le bilan prévient le fondateur


def scenarios():
    return [json.load(open(f, encoding='utf-8')) for f in sorted(glob.glob(os.path.join(DOSSIER, '*.json')))]


def _etat():
    p = os.path.join(ETAT, 'reserve.json')
    return json.load(open(p)) if os.path.exists(p) else []


def utilises():
    return {x['id'] for x in _etat()}


def noter_utilise(id_):
    if id_ not in utilises():
        os.makedirs(ETAT, exist_ok=True)
        json.dump(_etat() + [{'id': id_, 'jour': aujourdhui().isoformat()}], open(os.path.join(ETAT, 'reserve.json'), 'w'), ensure_ascii=False, indent=1)


def _de_saison(s, d):
    return s['du'] <= f'{d:%m-%d}' <= s['au'] if s.get('du') else None


def disponibles(d=None):
    """Les scénarios jamais publiés qui peuvent sortir ce jour là, ceux de la saison d'abord, puis dans l'ordre des fichiers."""
    d, deja = d or aujourdhui(), utilises()
    libres = [s for s in scenarios() if s['id'] not in deja and _de_saison(s, d) is not False]
    return sorted(libres, key=lambda s: not _de_saison(s, d))


def choisir(d=None):
    return next(iter(disponibles(d)), None)
