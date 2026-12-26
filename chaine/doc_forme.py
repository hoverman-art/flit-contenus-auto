"""La forme d'un objet courant : le dessin est comparé à la photo libre de sa page Wikipédia. Le modèle qui voit juge mal un dessin seul (il a laissé passer une
galette en forme de tourte, 26/12/2026) ; à côté d'une vraie photo, il doit NOMMER la pièce fausse, sinon rien n'est refusé. La photo sert à regarder, elle
n'entre jamais dans le film."""
import json, urllib.parse
import doc_modele as M, doc_recherche as D
from commun import log


def octets(url):
    from doc_scene import _octets
    return _octets(url)


def photo(objet):
    """La photo libre en tête de la page Wikipédia de cet objet, ou None."""
    q = {'action': 'query', 'format': 'json', 'formatversion': 2, 'titles': objet, 'redirects': 1, 'prop': 'pageimages|pageprops', 'ppprop': 'disambiguation', 'piprop': 'thumbnail|name', 'pithumbsize': 500, 'pilicense': 'free'}
    p = (json.loads(D.http('https://fr.wikipedia.org/w/api.php?' + urllib.parse.urlencode(q))).get('query', {}).get('pages') or [{}])[0]
    return None if p.get('missing') or p.get('pageprops') or not p.get('thumbnail') else octets(p['thumbnail']['source'])


def reproche(prompt, dit, dessin):
    """La pièce de l'objet qui n'a pas la bonne forme, ou vide."""
    try:
        n = M.demander(f"""Un dessin a été demandé ainsi : « {prompt} ». Il illustre la phrase : « {dit} »
`objet` : le titre de la page Wikipédia en français de l'OBJET principal (un aliment, un outil, une arme, un vêtement, un meuble, un instrument), au singulier ; vide si c'est une personne, un animal, un lieu, un bâtiment, un paysage ou plusieurs choses. Réponds en JSON.""", M.objet(objet='texte'), temperature=0, sortie=40)['objet'].strip()
        vraie = photo(n) if n else None
    except Exception as x: log('  photo de référence absente :', type(x).__name__); return ''
    if not vraie: return ''
    try: v = M.demander(f"""Première image : un dessin à la plume qui doit montrer « {n} ». Deuxième image : une vraie photo de « {n} ».
Compare seulement la FORME : le contour, les parties, leurs proportions. Le style, la couleur, l'angle, la taille, le décor et la décoration ne comptent pas. Une variante qui existe vraiment n'est pas fausse.
`dessin` : la forme de l'objet dessiné, en une phrase.
`photo` : la forme de l'objet sur la photo, en une phrase.
`piece` : la partie du dessin qui empêche de reconnaître « {n} », en quelques mots ; vide s'il n'y en a pas.
`faux` : vrai seulement si quelqu'un qui connaît « {n} » dirait que ce dessin montre AUTRE CHOSE.
Réponds en JSON.""", M.objet(dessin='texte', photo='texte', piece='texte', faux='vrai'), images=[dessin, vraie], temperature=0, sortie=220)
    except Exception as x: log('  formes non comparées :', type(x).__name__); return ''      # une panne du modèle ne refuse pas un dessin, et n'arrête pas le calcul
    log('  forme de', n, ':', v); return f"forme fausse : {v['piece'].strip()}" if v['faux'] and len(v['piece'].strip()) > 3 else ''
