"""Le catalogue « Cette semaine » de Flit (fondateur, 11/12/2026 : « les quiz en lien avec le catalogue "cette semaine" »), en LECTURE
SEULE : la chaîne ne modifie jamais l'app ni le serveur. La route de l'app (`GET /api/v1/sujets/semaine`) demande la clé d'API de l'app,
qui n'entre PAS dans ce dépôt public (refus du fondateur, 05/12/2026). Donc :
  - sur le Mac (essai_local.sh, qui lit la clé sur le disque), `rafraichir()` copie les TITRES de la semaine dans etat/sujets_semaine.json ;
    ce sont les cartes que tout joueur voit, aucune donnée de joueur ni aucune clé ;
  - sur GitHub, sans clé, on lit cette copie si elle est de la semaine en cours ; sinon les routes PUBLIQUES du site (le rendez vous de
    la semaine, les sujets les plus joués, les thèmes de la soirée quiz).
Sert à deux choses : préférer une actu liée à un sujet du catalogue, et ne dire « Tape « X » dans Flit » que pour un X qui existe."""
import json, os, re
from commun import ETAT, aujourdhui, http_json, log, normaliser

SITE = 'https://flitnco.com/api'
FICHIER = os.path.join(ETAT, 'sujets_semaine.json')
ECRANS = ('ecrans-stars',)        # le thème « écrans » du catalogue
CATEGORIES_ECRANS = ('cine',)
REPLI = 'Cinéma'                  # un thème permanent de Flit (GET /api/v1/web/salle/themes)
ARTICLE = re.compile(r"^(?:le|la|les|l'|l’|un|une|des)\s*", re.I)


def semaine_iso(d=None):
    a, s, _ = (d or aujourdhui()).isocalendar()
    return f'{a}-W{s:02d}'


def rafraichir():
    """Copie les titres de la semaine depuis l'app (clé FLIT_API_KEY de l'environnement, jamais écrite). Sans clé : rien."""
    cle = os.environ.get('FLIT_API_KEY', '').strip()
    if not cle:
        return False
    try:
        d = http_json(SITE + '/v1/sujets/semaine?lang=fr', entetes={'X-API-Key': cle, 'Accept': 'application/json'}, delai=40)
    except Exception as x:
        log('catalogue de la semaine illisible :', type(x).__name__)
        return False
    sujets = [{'titre': s['titre'], 'categorie': s.get('categorie'), 'theme': s.get('theme')} for s in d.get('sujets') or []
              if isinstance(s, dict) and s.get('titre') and s.get('pret') is not False]
    if not sujets:
        return False
    os.makedirs(ETAT, exist_ok=True)
    json.dump({'semaine': d.get('semaine') or semaine_iso(), 'sujets': sujets}, open(FICHIER, 'w'), ensure_ascii=False, indent=1)
    return True


def sujets():
    """Les sujets du catalogue de la semaine EN COURS ([{titre, categorie, theme}]) ; une copie d'une autre semaine ne compte pas."""
    rafraichir()
    if not os.path.exists(FICHIER):
        return []
    d = json.load(open(FICHIER))
    if d.get('semaine') != semaine_iso():
        log('catalogue de la semaine : la copie est celle de', d.get('semaine'), ', pas de la semaine en cours')
        return []
    return d.get('sujets') or []


def d_ecran(s):
    return s.get('theme') in ECRANS or s.get('categorie') in CATEGORIES_ECRANS


def publics():
    """Les sujets que le site donne sans clé : les plus joués des 30 derniers jours et les thèmes de la soirée quiz."""
    sortie = []
    for chemin, lire in (('/v1/web/quiz/trending?days=30&limit=20', lambda d: [x.get('subject') for x in (d.get('data') or {}).get('subjects') or []]),
                         ('/v1/web/salle/themes', lambda d: [x.get('titre') for x in (d.get('data') or {}).get('themes') or []])):
        try:
            sortie += [t for t in lire(http_json(SITE + chemin, entetes={'Accept': 'application/json'}, delai=30)) if t]
        except Exception as x:
            log('sujets publics de Flit illisibles :', chemin, type(x).__name__)
    return sortie


def _cle(titre):
    return normaliser(ARTICLE.sub('', titre or ''))


def sujet_sur(propose, texte, catalogue, connus):
    """Le sujet à taper dans Flit, qui EXISTE dans Flit : un sujet « écrans » du catalogue de la semaine dont le texte parle ; sinon le
    sujet proposé par le modèle s'il est une carte du catalogue ou un sujet connu du site ; sinon le thème permanent « Cinéma »."""
    t = normaliser(texte)
    for s in sorted((s for s in catalogue if d_ecran(s)), key=lambda s: -len(_cle(s['titre']))):
        if len(_cle(s['titre'])) >= 6 and _cle(s['titre']) in t:
            return s['titre']
    p = _cle(propose)
    for titre in [s['titre'] for s in catalogue] + list(connus):
        if p and _cle(titre) == p:
            return titre
    return REPLI
