"""Un objet daté (casque, arme, cloche, vêtement, bâtiment) est de l'époque dite par la phrase, sinon il est refusé et remplacé (session principale, 26/12/2026 :
un casque à visière pour des consuls romains, une cloche du XVIIIe siècle pour le Moyen Âge). Trois gardes : la demande dit l'époque et la forme, l'œil date ce
qu'il voit, le remplaçant est choisi dans la même époque. Aucun modèle n'est appelé ici."""
import json, re, unicodedata

EPOQUES = ('antiquité', 'Moyen Âge', 'XVIe au XVIIIe siècle', 'XIXe siècle', 'XXe siècle')
SANS_AGE = 'toutes'
_plat = lambda t: ''.join(c for c in unicodedata.normalize('NFD', (t or '').replace('’', "'").lower()) if not unicodedata.combining(c))
_ROMAINS = {'i': 1, 'v': 5, 'x': 10}
MAINTENANT = re.compile(r"aujourd.?hui|de nos jours|maintenant|desormais|chaque annee|encore")
MOTS_FR = [(r'antiquit|\bromain|\brome\b|\bgrec|egypt|gaulois|avant notre ere|avant jesus|saturnales|\bcesar|pompei|empire romain', 0), (r'moyen age|medieva|chevaliers?\b|croisade|charlemagne', 1),
           (r'renaissance|ancien regime|louis x[iv]+|revolution francaise', 2), (r'napoleon|second empire|belle epoque|victorien', 3), (r'premiere guerre|seconde guerre|guerre mondiale|television|publicite', 4)]
MOTS_EN = [(r'ancient|roman|greek|egyptian|gallic|antiquity', 0), (r'medieval|gothic|middle ages|(?:sixth|seventh|eighth|ninth|tenth|eleventh|twelfth|thirteenth|fourteenth|fifteenth)[ -]century|1[0-5]th[ -]century', 1),
           (r'renaissance|baroque|(?:sixteenth|seventeenth|eighteenth)[ -]century|1[678]th[ -]century', 2), (r'victorian|napoleonic|nineteenth[ -]century|19th[ -]century', 3), (r'modern|twentieth[ -]century|20th[ -]century|contemporary', 4)]
# ce qui porte une époque dans un dessin ; un soleil, un sablier, une bougie, un gâteau n'en portent pas
DATES = re.compile(r'\b(helmets?|swords?|gladius|shields?|armou?r|spears?|lances?|daggers?|soldiers?|legionar\w+|centurions?|knights?|bells?|crowns?|thrones?|kings?|queens?|emperors?|m[ae]n|wom[ae]n|people|peasants?|monks?|priests?|bakers?|cooks?|merchants?|servants?|child(?:ren)?|famil\w+|robes?|dress\w*|tunics?|togas?|clothes|clothing|coats?|hats?|shoes?|boots?|temples?|church\w*|cathedrals?|abbey|castles?|palaces?|houses?|shops?|bakery|bakeries|streets?|cit(?:y|ies)|villages?|markets?|kitchens?|halls?|battlefields?|statues?|ships?|boats?|carriages?|carts?|cannons?|guns?|rifles?|coins?|furniture|banquets?)\b', re.I)
# les objets que le modèle d'image rend toujours dans leur version de cinéma : on décrit la bonne FORME, sans négation (il dessine ce qu'on nomme)
FORMES = [(r'shield', 0, r'\bround\b', 'tall curved rectangular red legionary shield with one central iron boss'),
          (r'crown', 0, r'\b(?:royal|jewels?|velvet)\b', 'golden laurel wreath'),
          (r'helmet', 1, r'\bcrest(?:ed)?\b', 'simple conical iron helmet with a nose guard'),
          (r'bell', 1, r'\b(?:cast iron|large|yoke)\b', 'plain smooth bronze church bell with one round loop on top, hanging from a rough wooden beam'),
          (r'crown', 1, r'\b(?:arch\w*|velvet)\b', 'open gold circlet with fleur de lys points')]
# ce qu'il dessine TOUJOURS faux, quoi qu'on écrive (cinq tirages sur cinq, 26/12/2026) : un casque romain, vide ou porté, reçoit un masque de métal, un glaive reçoit
# une garde en croix. Un chef tête nue, des lances croisées disent la même chose et n'ont rien à rater.
AUTREMENT = [(r'helmet', 0, 'one {} army commander standing, full body, bareheaded, short dark hair, clean shaven, long red cloak, bronze muscled breastplate, white tunic with leather strips, sandals, one arm pointing forward'),
             (r'sword|gladius|dagger', 0, 'two crossed {} spears, long pale wooden shafts, narrow iron points, tied in the middle with a red ribbon')]
# (ce que la demande nomme, l'époque, le nom du trait, ce qu'on demande à l'œil) : vrai, le dessin est refusé
TRAITS = [(r'helmet', None, 0, 'visiere', "vrai si du métal couvre la bouche, le nez ou le menton, ou ne laisse que des fentes pour les yeux"),
          (r'helmet', r'wearing|soldier|legionar|officer|general|m[ae]n', 0, 'col', "vrai si une collerette de métal entoure le cou, sous le casque"),
          (r'sword|gladius|dagger', None, 0, 'croix', "vrai si on voit une épée dont la garde est une barre en croix, plus large que la lame des deux côtés"),
          (r'shield', None, 0, 'rond', "vrai si le bouclier est un disque, rond comme une assiette"),
          (r'bell', None, 1, 'joug', "vrai si la cloche pend à une pièce de MÉTAL épaisse et découpée, au lieu d'une poutre de bois ou d'un simple anneau"),
          (r'm[ae]n|wom[ae]n|king|queen|people|soldier|commander|monk|peasant|merchant|baker|famil\w+', None, None, 'moderne', "vrai si un vêtement, une coiffure ou un objet est d'une époque plus récente que la phrase")]
# ce qui trahit une époque, dit à l'œil qui juge
REPERES = """casque : romain ou grec antique, le visage reste découvert ou presque ; une visière, une plaque percée de fentes, un gorgerin, c'est le Moyen Âge ou après.
épée : le glaive romain est court et large, avec une petite garde de bois ovale ; une garde en croix à deux branches qui dépassent, c'est le Moyen Âge.
bouclier : le légionnaire a un grand bouclier courbe, ovale ou rectangulaire ; un petit bouclier rond de planches à bosse de fer, c'est le Moyen Âge.
cloche : au Moyen Âge, elle est lisse et pend à une poutre de bois ; un joug de métal à épaules, des rangs d'inscriptions, c'est le XVIIIe siècle ou après.
couronne : ouverte, un simple cercle à fleurons, Moyen Âge ; fermée par des arceaux, XVIe siècle et après ; de laurier, antiquité.
vêtement : toge, tunique, sandales, antiquité ; robe longue, capuchon, chausses, Moyen Âge ; perruque, tricorne, bas, XVIe au XVIIIe siècle ; haut de forme, redingote, XIXe siècle ; costume moderne, tablier et toque blancs, XIXe ou XXe siècle.
bâtiment : colonnes et fronton, antiquité ; arc brisé, créneaux, Moyen Âge ; vitrine de magasin, réverbère, XIXe siècle et après."""


def _romain(s):
    v = [_ROMAINS[c] for c in s]; return sum(-a if i + 1 < len(v) and a < v[i + 1] else a for i, a in enumerate(v))


def _an(n): return 0 if n < 476 else 1 if n < 1500 else 2 if n < 1800 else 3 if n < 1900 else 4


def epoque_dite(dit):
    """Les époques que cette phrase dit elle même."""
    t = _plat(dit); r = {k for m, k in MOTS_FR if re.search(m, t)}
    if re.search(r"avant (?:notre ere|jesus)", t): return {EPOQUES[0]}
    ans = [int(x) for x in re.findall(r'\b(1\d{3}|20\d\d)\b', t)] + [int(x) for x in re.findall(r"\b(?:en|vers|des|depuis|an|l an) (\d{3})\b", t) if not re.search(rf'{x} (?:grammes|euros|personnes|metres|kilometres|jours|ans)', t)]
    s = [_romain(x) for x in re.findall(r'\b([ivx]+)(?:e|er|eme) siecle', t)]
    exact = {_an(a) for a in ans} | {_an(100 * x - 50) for x in s}; return {EPOQUES[k] for k in exact or r}


def epoques(texte):
    """Pour chaque phrase, l'époque où elle se passe : celle qu'elle dit, sinon celle de la phrase d'avant. La question et la réponse n'en ont pas : elles réunissent toute l'histoire."""
    r, avant = [], set(); P = texte['phrases']
    for i, p in enumerate(P):
        if not i or p.get('role') == 'reponse': r.append(set()); continue
        d = epoque_dite(p['dit']); avant = d or (set() if MAINTENANT.search(_plat(p['dit'])) else avant); r.append(set(avant))
    return r


def _plans_de(d, nom): return [p for p in d['plans'] if f'"{nom}"' in json.dumps(p, ensure_ascii=False)]


def date(prompt): return bool(DATES.search(prompt or ''))


def attendues(d, texte, nom):
    """L'époque qu'un dessin doit avoir : celle des phrases où on le voit ; vide pour un objet sans âge."""
    z = next((x['prompt'] for x in d.get('dessins') or [] if x['nom'] == nom), '')
    if not date(z): return set()
    e = epoques(texte); return set().union(*[e[n - 1] for p in _plans_de(d, nom) if p['type'] not in ('question', 'reponse') for n in p['phrases']], set())


def traits(voulues, prompt):
    """{nom: question fermée} : les détails de forme qui trahiraient une autre époque, pour cet objet."""
    return {n: q for m, sauf, k, n, q in TRAITS if voulues and (k is None or voulues == {EPOQUES[k]}) and re.search(rf'\b(?:{m})s?\b', prompt, re.I) and not (sauf and re.search(rf'\b(?:{sauf})\b', prompt, re.I))}


def refus(voulues, vues, vus=None):
    """La raison du refus, ou vide. L'œil qui ne sait pas dater un objet daté ne le valide pas ; un seul trait d'une autre époque suffit."""
    if any((vus or {}).values()): return 'forme d’une autre époque : ' + ', '.join(k for k, v in vus.items() if v)
    if not voulues or SANS_AGE in vues or voulues & set(vues): return ''
    return f"pas de la bonne époque : {' ou '.join(vues) or 'indatable'} au lieu de {' ou '.join(sorted(voulues))}"


def _adjectif(k, dit, texte):
    t = _plat(dit) + ' ' + _plat(' '.join(p['dit'] for p in texte['phrases'])); an = next((int(x) for x in re.findall(r'\b1[5-9]\d\d\b', dit)), 0)
    if k == 0: return next((a for m, a in ((r'\brom(?:e|ains?|aines?)\b', 'ancient roman'), (r'egypt', 'ancient egyptian'), (r'\bgre(?:c|cs|cque|cques|ce)\b', 'ancient greek'), (r'gaulois', 'ancient gallic')) if re.search(m, t)), 'ancient')
    return 'medieval european' if k == 1 else {15: 'sixteenth century', 16: 'seventeenth century', 17: 'eighteenth century'}.get(an // 100, 'seventeenth century') if k == 2 else 'nineteenth century' if k == 3 else 'early twentieth century'


def demander_juste(prompt, voulues, dit, texte, fond=False):
    """La demande faite au modèle d'image, avec la bonne époque et la bonne forme. La refaire ne change plus rien."""
    if len(voulues) != 1 or not date(prompt): return prompt
    k = EPOQUES.index(next(iter(voulues))); la = {n for m, n in MOTS_EN if re.search(rf'\b(?:{m})\b', prompt, re.I)}
    if la and k not in la:
        for m, n in MOTS_EN: prompt = re.sub(rf'\b(?:{m})\b\s*(?:european\b\s*)?', '', prompt, flags=re.I)
        la = set()
    if not la: prompt = _adjectif(k, dit, texte) + ' ' + re.sub(r'^(?:an?|the|one)\s+', '', prompt.strip())
    sujet = re.split(r'\b(?:with|on|in|of|near|beside|holding|wearing)\b|,', prompt)[0]
    seul = lambda m: re.search(rf'\b(?:{m})s?\b', sujet, re.I) and not date(re.sub(rf'\b(?:{m})s?\b|centurion|legionar\w+|knights?|soldiers?|kings?|queens?|church', '', sujet, flags=re.I))
    for m, n, autre in AUTREMENT if not fond else []:
        if n == k and seul(m): return autre.format(_adjectif(k, dit, texte))
    for m, n, sans, forme in FORMES if not fond else []:
        if n == k and seul(m):
            if forme not in prompt: prompt = re.sub(r'\s*,\s*(?=,|$)|\s{2,}', lambda x: '' if ',' in x.group(0) else ' ', re.sub(rf'(?:\bwith (?:an? )?)?{sans}', '', prompt, flags=re.I)).strip(' ,') + ', ' + forme
            break
    return prompt.strip()


def preciser(d, texte):
    """Le découpage, chaque dessin daté demandé avec l'époque de sa phrase."""
    d = json.loads(json.dumps(d)); fonds = {p['fond'] for p in d['plans'] if p.get('fond')}; e = epoques(texte)
    for x in d['dessins']:
        v = attendues(d, texte, x['nom']); dit = ' '.join(texte['phrases'][n - 1]['dit'] for p in _plans_de(d, x['nom']) for n in p['phrases'] if e[n - 1]); x['prompt'] = demander_juste(x['prompt'], v, dit, texte, x['nom'] in fonds)
    return d


def compatibles(voulues, noms, jugements):
    """Les remplaçants de la bonne époque, ou sans âge."""
    return [n for n in noms if not refus(voulues, (jugements.get(n) or {}).get('epoques', [SANS_AGE]))]
