"""Les gardes des images et des accroches du carrousel (coordination, 26/12/2026 au soir). Le carrousel du 27/12 montrait Ashley Park, visage
coupé, pour une actu sur Alexis Michalik, et une église de village pour un cabaret : le modèle avait choisi sans regarder et décrit ce qu'on
attendait de lui. Ici, des règles pures sur le nom du fichier et sur les visages trouvés dans l'image. Dans le doute, la photo est refusée."""
import json, os, re, subprocess, sys
from commun import GENERIQUES, Attendu, log, normaliser

PARTICULE = r"(?:de |du |des |d['’]|le |la |von |van |der |ben |el )*"
NOM = r"[A-ZÀ-Ý][a-zà-ÿ]+(?:[A-ZÀ-Ý][a-zà-ÿ]+)?"  # « LeBron », « McLaughlin » : une capitale au milieu (27/12/2026)
PERSONNE = re.compile(rf"\b({NOM}(?:[ -]{NOM})?) ({PARTICULE})({NOM}(?:[ -]{NOM})*)")
# Une bâtisse ou un décor qui n'est jamais « à peu près » le sujet : la photo qui en montre une n'illustre que l'actu qui en parle
DECORS = [('eglise', 'church', 'chapelle', 'cathedrale', 'cathedral', 'basilique'), ('mairie', 'hotel de ville', 'town hall', 'rathaus'), ('gare', 'station'),
          ('ecole', 'school', 'college', 'lycee'), ('cimetiere', 'cemetery', 'monument aux morts', 'war memorial'), ('plaque', 'panneau', 'sign', 'lapide'),
          ('rue', 'street', 'rprincipale', 'route'), ('parking',), ('logo',), ('carte', 'map')]
VAGUE = re.compile(r"^(une? |la |le )?(vue|photo|image|scène|façade)?( principale| générale| d.ensemble| extérieure)?$", re.I)


def _mots(t):
    return [normaliser(m) for m in re.findall(r"[A-Za-zÀ-ÿ]+", t or '')]


def _proche(a, b):
    """« Medici » et « Médicis », « Thiéboudienne » et « thiéboudiène » : le même nom, à la fin près."""
    n = max(4, min(len(a), len(b)) - 2)
    return a == b or (min(len(a), len(b)) >= 5 and a[:n] == b[:n])


def personnes(actu):
    """Les noms de famille des personnes DONT PARLE l'actu : celles de son titre, sinon celles de son sujet, sinon celles du texte."""
    for t in (actu.get('phrase'), actu.get('sujet'), actu.get('detail')):
        noms = [normaliser(m.group(3).split()[-1]) for m in PERSONNE.finditer(t or '')]
        if noms:
            return noms
    return []


def raison_sujet(actu, photo):
    """Pourquoi cette photo ne montre pas le sujet de l'actu (None : elle le montre). Le NOM DU FICHIER fait foi, jamais la description."""
    titre = re.sub(r'^(File|Fichier|Openverse) ?: ?|\.\w{3,4}$', '', photo.get('titre') or '')
    mots, texte = _mots(titre), ' '.join(str(actu.get(c) or '') for c in ('sujet', 'phrase', 'detail'))
    plat, texte_plat = ' '.join(mots), ' '.join(_mots(texte))
    a_dans = lambda mot, t: re.search(r'\b' + re.escape(mot) + r's?\b', t)
    for famille in DECORS:
        if any(a_dans(m, plat) for m in famille) and not any(a_dans(m, texte_plat) for m in famille):
            return f'la photo montre « {next(m for m in famille if a_dans(m, plat))} », l’actu n’en parle pas'
    # « Royal Palace de Kirrwiller » : il faut Royal Palace ; Kirrwiller tout seul ne montre que le village
    tete = re.split(r"\s+(?:de|du|des|d['’]|à|au|aux|en|et|dans)\b\s*", actu.get('sujet') or '')[0]
    propres = [normaliser(m) for m in re.findall(r"[A-ZÀ-Ý][A-Za-zÀ-ÿ]{2,}", tete)]
    if len(propres) >= 2:
        if not any(_proche(p, m) for p in propres for m in mots):
            return f'le fichier ne nomme pas « {tete} »'
        return None
    distinctifs = {m for m in _mots(texte) if len(m) >= 5 and m not in GENERIQUES}
    if not any(len(m) >= 5 and _proche(d, m) for d in distinctifs for m in mots):
        return 'le fichier ne nomme rien de l’actu'
    return None


def raison_visages(actu, photo, lus):
    """Pourquoi les visages de cette photo la font refuser (None : aucun visage qui compte, ou celui de la personne de l'actu)."""
    if lus is None:
        return 'les visages de la photo n’ont pas pu être lus'
    grands = [v for v in lus['visages'] if v[3] >= .04 * lus['hauteur']]
    if not grands:
        return None
    mots, noms = _mots(photo.get('titre')), personnes(actu)
    if not any(_proche(n, m) for n in noms for m in mots):
        return 'une personne qui n’est pas celle de l’actu'
    if len([v for v in grands if v[2] * v[3] >= .5 * grands[0][2] * grands[0][3]]) > max(1, len(set(noms))):
        return 'plusieurs visages : on ne sait pas lequel est le bon'
    return None


def cadrer(lus, haut=150, bas=600, monte=-300, L=1080, H=1350):
    """Où poser la photo (object-position et décalage) pour que la tête entière tienne entre `haut` et `bas`, hors du logo et du texte.
    Sans visage qui compte : le cadrage d'avant. None : la tête serait coupée, la photo est refusée."""
    l, h = lus['largeur'], lus['hauteur']
    grands = [v for v in lus['visages'] if v[3] >= .04 * h]
    if not grands:
        return {'pos': '50% 50%', 'ty': monte, **({'large': True} if l >= 2 * h else {})}  # deux fois plus large que haute : en entier (27/12/2026)
    e = max(L / l, H / h)
    x, y, w, hh = grands[0]
    tete_h, tete_b = y - .45 * hh, y + 1.12 * hh          # les cheveux et le menton
    if tete_h < -.12 * hh:
        return None                                        # déjà coupée par le photographe
    tete_h = max(0, tete_h)
    reste_l, reste_h = l * e - L, h * e - H
    t = min(0, max(-reste_h + monte, min((haut + bas) / 2 - (tete_h + tete_b) / 2 * e, bas - 2 - tete_b * e)))
    if tete_h * e + t < 0 or tete_b * e + t > bas:
        return None
    g = min(0, max(-reste_l, L / 2 - (x + w / 2) * e))
    if (x - .15 * w) * e + g < 0 or (x + 1.15 * w) * e + g > L:
        return None
    ty = min(0, t + reste_h)                                # au delà de la photo, le décalage fait le reste
    pct = lambda d, reste: 50 if reste < 1 else 100 * -d / reste
    return {'pos': f'{pct(g, reste_l):.1f}% {pct(t - ty, reste_h):.1f}%', 'ty': round(ty)}


def bas_du_visage(actu):
    """Le haut du texte de la diapo, estimé sur sa longueur (gabarit A : 60 px et 31 px, ancré à 130 px du bas)."""
    lignes = lambda t, n: -(-len(t or '') // n)
    return 1350 - 130 - 42 * lignes(actu.get('detail'), 56) - 65 * lignes(actu.get('phrase'), 28) - 66 - 44 - 20


def visages(chemin):
    """Les visages de la photo (chaine/visages.py, lancé à part), ou None si OpenCV manque : la garde refuse alors la photo."""
    try:
        r = subprocess.run([os.environ.get('FLIT_PYTHON_VISAGES') or sys.executable, '-I', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'visages.py'), chemin],
                           capture_output=True, text=True, timeout=120)
        return json.loads(r.stdout)
    except Exception as e:
        log('visages illisibles :', type(e).__name__, '(OpenCV absent ? voir FLIT_PYTHON_VISAGES)')
        return None


def retenir(actu, photos, prendre, lire=visages, bas=None, monte=-300):
    """La première photo qui montre le sujet, tête entière : (photo, chemin, cadrage), ou None. `prendre` télécharge et rend le chemin."""
    for p in photos:
        r = raison_sujet(actu, p)
        if not r:
            chemin = prendre(p)
            lus = lire(chemin)
            r = raison_visages(actu, p, lus)
            cadre = None if r else cadrer(lus, bas=bas or bas_du_visage(actu), monte=monte)
            if cadre:
                return p, chemin, cadre
            r = r or 'la tête serait coupée'
        log('photo refusée :', (p.get('titre') or '')[:70], ':', r)
    return None


def accroche(habit, actu, redemander):
    """L'accroche de couverture pose une question, et sa réponse se lit mot pour mot dans le texte de l'actu 1. Deux essais, puis rien ne part."""
    def juste(d):
        titre = ' '.join(m['t'] for m in d.get('titre') or []).strip()
        rep = normaliser(d.get('reponse') or '')
        return titre.endswith('?') and len(rep) >= 4 and rep in normaliser(f"{actu['phrase']} {actu['detail']}") and rep not in normaliser(titre)
    for k in range(3):
        if juste(habit):
            return habit
        if k < 2:
            log('accroche refusée (pas une question à laquelle l’actu répond) :', ' '.join(m['t'] for m in habit.get('titre') or []))
            habit = {**habit, **redemander()}
    raise Attendu('l’accroche de couverture ne pose pas de question à laquelle le carrousel répond')
