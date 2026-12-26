"""Du texte prouvé à l'épisode : les vrais documents (Wikimedia Commons, licence libre), le découpage en plans, les dessins à faire, les reperes
posés sur les mots de la voix. Le modèle choisit dans la bibliothèque de scenes/doc.js et la remplit ; il n'écrit jamais de code, et ce que
`reproches` refuse lui revient. Usage : python3 doc_scene.py documentaires/auto/nouvel-an.json"""
import json, os, re, sys, time, urllib.parse
import doc_epoque as E, doc_modele as M, doc_recherche as D, doc_regles as R
from commun import TIRETS, log, normaliser
from doc_texte import garder, lu

AMBIANCES = ('hiver', 'antique', 'campagne', 'mer', 'theatre')
GESTES = ('marche', 'leve', 'tombe')
MOIS = ('janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre')
SCENES = ('porte', 'ville', 'roue')          # les scènes entières (scenes/doc_<type>.js) : un lieu, quelqu'un, un mot écrit ; une seule fois chacune par film
STYLE = ("Vintage hand coloured engraving from a nineteenth century encyclopedia: {}. Fine black ink hatching lines, flat watercolour tints, strong clean outline. The whole subject is visible, centered, "
         "isolated on a plain pure white background, nothing around it, no ground, no shadow, no frame, no text, no letters.")
STYLE_FOND = ("Vintage hand coloured engraving, nineteenth century: {}. Wide view, empty foreground, deep perspective. Fine black ink hatching lines, flat watercolour tints. No people, no text, no letters, no frame.")
SIGNATURE = ('Tu le savais ? Teste ta culture générale sur Flit.', 'Tu le savais ? Teste ta culture générale sur [[Flit]].')


# ---------- des règles sans modèle ----------

def repere(mot, dit):
    """Le mot de la phrase qui porte l'instant : tel qu'il est écrit, ou None. D'une expression, on garde le mot le plus long."""
    M_ = [w.strip('.,;:!?…«»"') for w in dit.replace('\u00a0', ' ').split()]; plat = lambda w: normaliser(re.sub(r"^\w{1,2}['’]", '', w))
    for c in sorted((mot or '').split(), key=len, reverse=True):
        for w in M_:
            if plat(c) and plat(w) == plat(c): return w
    for c in sorted((mot or '').split(), key=len, reverse=True):
        for w in M_:
            if len(plat(c)) >= 5 and plat(w)[:max(4, len(plat(c)) - 2)] == plat(c)[:max(4, len(plat(c)) - 2)]: return w
    return None


def _personnes(faits, texte):
    t = ' . '.join(f['fait'] for f in faits.values()) + ' . ' + lu(texte)
    n = re.findall(r"\b(?:roi|reine|empereur|impératrice|pape|président|général|consul|consuls|saint|sainte|peintre|dessinateur|inventeur|moine)\s+((?:[A-ZÀ-Ý][\wà-ÿ-]+\s?){1,3})", t) + re.findall(r"\b([A-ZÀ-Ý][a-zà-ÿ]+(?:\s[A-ZÀ-Ý][\wà-ÿ]+)+)", t)
    return {normaliser(w) for x in n for w in x.split() if len(w) > 3} - {'france', 'rome', 'etats', 'unis', 'jesus', 'christ', 'pere', 'noel', 'europe', 'espagne', 'moyen', 'age', 'nouvel', 'jour'}


def _reperes(p):
    """Tous les objets d'un plan qui portent un `mot`, dans l'ordre où l'écran les montre."""
    return ([p] if p.get('mot') else []) + [x for k in ('objets', 'lignes', 'dates') for x in p.get(k) or []]


def _textes(p):
    return [x for q in [p] + _reperes(p) for k, x in q.items() if k in ('etiquette', 'a', 'b', 'an', 'texte', 'nombre', 'replique', 'repere') and x]


def _parle(dits):
    """(étiquette, repère) tirés de la phrase elle même : son dernier groupe de mots, « la nouvelle nation »."""
    M_ = re.findall(r"[\w'’-]+", dits[-1]); k = next((i for i in range(len(M_) - 1) if re.fullmatch(r"(?:le|la|les|un|une|des|du|au|aux|ce|cette|ces|son|sa|ses|leur|leurs|nos|notre)", M_[i], re.I) and len(' '.join(M_[i:])) <= 24), max(0, len(M_) - 1))
    e = ' '.join(M_[k:]); return e[0].upper() + e[1:], repere(M_[-1], dits[-1])


def _mois(m): return next((i for i, x in enumerate(MOIS) if normaliser(x) == normaliser(m or '')), None)


def _deux_lignes(t):
    """« Pas avant mars » : le début, puis le mot qui compte ; tout en capitales, comme gravé."""
    m = t.upper().split(); return [' '.join(m[:-1]), m[-1]] if len(m) > 1 else m


def _grand_mot(t, dits):
    ch = set().union(*[R.nombres_dits(x) for x in dits]); return bool(R.nombres_dits(t)) and R.nombres_dits(t) <= ch or not {w for w in _plat(t).split() if len(w) > 2} - set(_plat(' '.join(dits)).split())


ACCORDS = [(r'couronne|sceptre|trone|sceau', r'\broi|reine|royal|prince|empereur'), (r'epee|glaive|casque|bouclier|soldat|legionnaire|lance|bataille|canon', r'guerre|bataille|armee|soldat|conquete'), (r'croix|eglise|cathedrale|cloche|mitre', r'eglise|pape|eveque|chretien|moine')]


def famille(nom, choix):
    """Le remplaçant d'une épée se cherche d'abord parmi les armes : laissé libre, le modèle avait mis une couronne sur le champ de bataille."""
    a = next((x for x, _ in ACCORDS if re.search(x, _plat(nom))), None); return [c for c in choix if a and re.search(a, _plat(c))] or list(choix)


def reparer(d, texte, docs=(), faits=None):
    """Ce que le code sait réparer sans redemander : la FORME. Le modèle choisit bien ce qu'on voit, et rate toujours les mêmes règles (décor vide, frise d'une seule date, phrase oubliée, repère d'une autre phrase)."""
    ph = texte['phrases']; P = d['plans']; dit = lambda p: [ph[n - 1]['dit'] for n in p.get('phrases') or [] if 0 < n <= len(ph)]; long = lambda ns: sum(len(R.mots(ph[n - 1]['dit'])) for n in ns)
    sujet = next((p['dessin'] for p in P if p['type'] == 'question' and p.get('dessin')), None); fond = next((p['fond'] for p in P if p.get('fond')), None)
    def simple(p, **k):
        e, m = _parle(dit(p)); return {'type': 'objets', 'phrases': p['phrases'], 'objets': [{'dessin': sujet, 'etiquette': e, 'mot': m, **{a: b for a, b in k.items() if b}}]}
    d = _reparer_mots(d, texte)
    if not sujet or P[-1]['type'] != 'reponse': return _sans_faux_ecrits(d)
    for i, p in enumerate(P):
        D_ = dit(p)
        for k in ('objets', 'lignes', 'dates'):
            if not p.get(k): continue
            bons = [x for x in p[k] if any(repere(x.get('mot'), s) for s in D_) and (p['type'] != 'mots' or _grand_mot(x['a'], D_) and _grand_mot(x['b'], D_))]
            if len(bons) >= (2 if p['type'] == 'reponse' and k == 'lignes' else 0 if p['type'] == 'reponse' else 1): p[k] = bons
            elif k == 'objets': p[k] = [{**p[k][0], **{a: b for a, b in simple(p)['objets'][0].items() if a != 'dessin'}}]
        if p['type'] == 'frise': p['dates'] = list({_plat(x['an']): x for x in reversed(p.get('dates') or [])}.values())[::-1]      # deux fois la même date : la première
        if p['type'] == 'frise' and len(p.get('dates') or []) == 1:
            x = p['dates'][0]
            P[i] = {'type': 'chiffre', 'phrases': p['phrases'], 'nombre': x['an'], 'etiquette': x['etiquette'], 'dessin': x['dessin'], 'mot': x['mot']} if re.fullmatch(r'\d{1,8}', x['an']) else simple(p, dessin=x['dessin'], etiquette=x['an'][0].upper() + x['an'][1:], mot=x['mot'])
        elif p['type'] == 'chiffre' and _chiffre_seul(p, D_): P[i] = simple(p, dessin=p.get('dessin'), **({'etiquette': p.get('etiquette'), 'mot': p['mot']} if any(repere(p.get('mot'), x) for x in D_) else {}))
        elif p['type'] == 'decor' and not p.get('objets'): p['objets'] = [{**simple(p)['objets'][0], 'geste': 'leve'}]
        elif p['type'] in ('objets', 'frise', 'mots') and not (p.get('objets') or p.get('dates') or p.get('lignes')): P[i] = simple(p)
    for n in range(2, len(ph)):                                  # une phrase oubliée rejoint le plan d'à côté
        if any(n in p['phrases'] for p in P): continue
        av = next((p for p in reversed(P) if p['phrases'][-1] == n - 1), None); ap = next((p for p in P if p['phrases'][0] > n), None)
        if av and av['type'] != 'question' and long(av['phrases'] + [n]) <= 24: av['phrases'].append(n)
        elif ap and ap['type'] != 'reponse' and ap['phrases'][0] == n + 1 and long([n] + ap['phrases']) <= 24: ap['phrases'].insert(0, n)
        else: P.append(simple({'phrases': [n]})); P.sort(key=lambda p: p['phrases'][0])
    for p in list(P):                                             # deux phrases dans un plan qui ne montre rien de la seconde : elle a son plan
        if len(p['phrases']) < 2 or p['type'] in ('question', 'reponse'): continue
        vus = [k for k, x in enumerate(dit(p)) if any(repere(y.get('mot'), x) for y in _reperes(p))]; reste = p['phrases'][max(vus) + 1:] if vus else []
        if vus and vus[0] and long(p['phrases'][:vus[0]]) >= 5: P.insert(P.index(p), simple({'phrases': p['phrases'][:vus[0]]})); p['phrases'] = p['phrases'][vus[0]:]; vus = [k - vus[0] for k in vus]
        if reste and long(reste) >= 5: p['phrases'] = p['phrases'][:max(vus) + 1]; P.insert(P.index(p) + 1, simple({'phrases': reste}))
    for x in [x for x in docs if x.get('phrase')]:                  # une vraie œuvre trouvée se montre, et sur la phrase qu'elle prouve
        ou = [p for p in P if p['type'] == 'preuve' and p.get('document') == x['nom']]
        if any(x['phrase'] in p['phrases'] for p in ou): continue
        for p in ou: P[P.index(p)] = simple(p)
        for i, p in enumerate(P):
            if x['phrase'] in p['phrases'] and p['type'] not in ('question', 'reponse', 'preuve') and sum(q['type'] == 'preuve' for q in P) < 3:
                v = next((y for y in _reperes(p) if y.get('etiquette') and repere(y['mot'], ' '.join(dit(p)))), None) or dict(zip(('etiquette', 'mot'), _parle([ph[x['phrase'] - 1]['dit']])))
                P[i] = {'type': 'preuve', 'phrases': p['phrases'], 'document': x['nom'], 'etiquette': v['etiquette'], 'mot': v['mot']}
    O = P[-1].get('objets') or []                                 # la couronne sur « guerre » et l'épée sur « roi » : échangées
    va = lambda x, m: any(re.search(a, _plat(x['dessin'])) and re.search(b, _plat(m)) for a, b in ACCORDS)
    if len(O) == 2 and not va(O[0], O[0]['mot']) and not va(O[1], O[1]['mot']) and (va(O[0], O[1]['mot']) or va(O[1], O[0]['mot'])): O[0]['dessin'], O[1]['dessin'] = O[1]['dessin'], O[0]['dessin']
    for p in P if faits else []:                                    # une étiquette qui nomme ce dont le texte ne parle pas : le mot dit à sa place
        for x in _reperes(p):
            if x.get('etiquette') and hors_texte(x['etiquette'], texte, faits): x['etiquette'] = x['mot'][0].upper() + x['mot'][1:]
    for i, p in enumerate(P):
        vues = set()
        for x in (p.get('dates') or []) + (p.get('objets') or [] if p['type'] != 'reponse' else []):
            if _plat(x.get('etiquette') or '') in vues: x['etiquette'] = x['mot'][0].upper() + x['mot'][1:]
            vues.add(_plat(x.get('etiquette') or ''))
        if i > 1 and P[i - 1]['type'] == P[i - 2]['type'] == p['type'] == 'objets' and fond and len(p['objets']) == 1 and p['objets'][0]['dessin'] != fond: P[i] = {'type': 'decor', 'phrases': p['phrases'], 'fond': fond, 'objets': [{**p['objets'][0], 'geste': 'leve'}]}
    return _sans_faux_ecrits(_noms(d))


def _chiffre_seul(p, dits):
    """Un « 1 » géant tiré de « 1er janvier » ou inventé ; « 7 » se garde si la voix le dit."""
    n = (p.get('nombre') or '').strip(); return bool(re.fullmatch(r'\d', n)) and not any(re.search(rf'\b{n}\b', x) for x in dits)


def en_objet(p, garde):
    """Une scène entière qui a perdu un de ses dessins devient un objet suspendu : ce qui reste, et son étiquette."""
    return {'type': 'objets', 'phrases': p['phrases'], 'objets': [{'dessin': garde, 'etiquette': (p.get('texte') or p['a'][0].upper() + p['a'][1:])[:24], 'mot': p['mot']}]}


def simplifier(d, texte, faits, docs):
    """Après plusieurs essais, un plan toujours refusé devient un seul objet, le grand dessin du sujet, sur la fin de sa phrase : simple et juste."""
    d = json.loads(json.dumps(d)); mal = reproches(d, texte, faits, docs); sujet = next((p['dessin'] for p in d['plans'] if p['type'] == 'question'), None)
    for i, p in enumerate(d['plans']):
        if p['type'] in ('question', 'reponse', 'preuve') or not any(m.startswith(f"ligne « {','.join(map(str, p['phrases']))} | {p['type']} »") for m in mal): continue
        e, m = _parle([texte['phrases'][n - 1]['dit'] for n in p['phrases']]); d['plans'][i] = {'type': 'objets', 'phrases': p['phrases'], 'objets': [{'dessin': sujet, 'etiquette': e, 'mot': m}]}
    return reparer(d, texte, docs, faits)


def _reparer_mots(d, texte):
    """Un repère absent pris dans l'étiquette, des repères dits dans un autre ordre, un tiret."""
    ph = texte['phrases']
    for p in d['plans']:
        dits = [ph[n - 1]['dit'] for n in p.get('phrases') or [] if 0 < n <= len(ph)]
        def rang(m):
            for k, s in enumerate(dits):
                w = repere(m, s)
                if w: return (k, [x.strip('.,;:!?') for x in s.split()].index(w)) if w in [x.strip('.,;:!?') for x in s.split()] else (k, 0)
        for x in _reperes(p):
            for k in ('etiquette', 'a', 'b', 'an', 'texte', 'replique'):
                if x.get(k): x[k] = re.sub(r'\s+', ' ', TIRETS.sub(' ', x[k])).strip()
            if x.get('etiquette') == '' and x.get('mot'): x['etiquette'] = x['mot']
            if x.get('etiquette'): x['etiquette'] = x['etiquette'][0].upper() + x['etiquette'][1:]
            if rang(x['mot']) is None:
                w = next((x[k] for k in ('etiquette', 'b', 'a', 'texte', 'an') if x.get(k) and rang(x[k])), None)
                if w: x['mot'] = next(repere(w, s) for s in dits if repere(w, s))
        for k in ('objets', 'lignes', 'dates'):
            if p.get(k) and all(rang(x['mot']) for x in p[k]): p[k].sort(key=lambda x: rang(x['mot']))
    return d


DATES = re.compile(r'\b(?:age|siecles?|antiquite|epoque|revolution|empire|guerre|noel|paques|epiphanie|aujourd|hier|demain|avant|apres|debut|fin|ans?|annees?|printemps|ete|automne|hiver|janvier|fevrier|mars|avril|mai|juin|juillet|aout|septembre|octobre|novembre|decembre)\b')


def _plat(t): return ' '.join(normaliser(w) for w in re.findall(r'\w+', t))


def reproches(d, texte, faits, docs):
    """Ce qui ne va pas dans un découpage, dit au modèle ; vide : bon."""
    P, mal, ph = d.get('plans') or [], [], texte['phrases']; dessins = {x['nom']: x['prompt'] for x in d.get('dessins') or []}
    ordre = [n for p in P for n in p.get('phrases') or []]
    if ordre != list(range(1, len(ph) + 1)): mal.append(f'les plans doivent couvrir les phrases 1 à {len(ph)} dans l’ordre, chacune une seule fois (reçu {ordre})')
    if not P or P[0]['type'] != 'question' or P[0].get('phrases') != [1]: mal.append('le premier plan est « question », sur la phrase 1 seule')
    if not P or P[-1]['type'] != 'reponse': mal.append('le dernier plan est « reponse »')
    permis = set().union(*[R.nombres_dits(p['dit']) for p in ph], *[R.nombres_dits(f['fait']) for f in faits.values()]); tous = lu(texte); vus, gens = {}, _personnes(faits, texte)
    for i, p in enumerate(P):
        nom = f"ligne « {','.join(map(str, p.get('phrases') or []))} | {p['type']} »"; dits = [ph[n - 1]['dit'] for n in p.get('phrases') or [] if 0 < n <= len(ph)]; n = sum(len(R.mots(x)) for x in dits)
        if p['type'] in ('question', 'reponse') and 0 < i < len(P) - 1: mal.append(f'{nom} : ce type ne sert qu’au début ou à la fin')
        if n > 25: mal.append(f'{nom} : {n} mots, trop long pour un seul plan (24 au plus)')
        if i >= 2 and P[i - 1]['type'] == P[i - 2]['type'] == p['type']: mal.append(f'{nom} : trois plans du même type de suite')
        rangs, der = [], -1
        for x in _reperes(p):
            k = next((j for j, s in enumerate(dits) if repere(x.get('mot'), s)), None)
            if k is None: mal.append(f"{nom} : le mot « {x.get('mot')} » n'est pas dans ses phrases ({' '.join(dits)[:90]})"); continue
            rangs.append((k, [w.strip('.,;:!?') for w in dits[k].split()].index(repere(x['mot'], dits[k]))))
        if p['type'] in ('objets', 'frise', 'mots') and (rangs != sorted(rangs) or len(set(rangs)) != len(rangs)): mal.append(f'{nom} : les mots repères doivent être différents et dans l’ordre où la voix les dit')
        nb = {'objets': (p.get('objets'), 1, 3), 'mots': (p.get('lignes'), 1, 5), 'frise': (p.get('dates'), 2, 3), 'decor': (p.get('objets'), 1, 2), 'reponse': (p.get('lignes'), 2, 3)}.get(p['type'])
        if nb and not nb[1] <= len(nb[0] or []) <= nb[2]: mal.append(f'{nom} : il en faut {nb[1]} à {nb[2]}, pas {len(nb[0] or [])}')
        if p['type'] == 'preuve' and p.get('document') not in {x['nom'] for x in docs}: mal.append(f"{nom} : document inconnu « {p.get('document')} »")
        if p['type'] == 'mots':
            for t in [x.get(k) or '' for x in p.get('lignes') or [] for k in ('a', 'b')]:
                if not _grand_mot(t, dits): mal.append(f'{nom} : le grand mot « {t} » n’est pas dit dans cette phrase ; « mots » ne sert que si la voix dit les deux côtés, sinon prends un autre type')
        if p['type'] in SCENES:
            if sum(q['type'] == p['type'] for q in P[:i]): mal.append(f'{nom} : « {p["type"]} » ne sert qu’une fois par film, prends un autre type')
            if p['type'] == 'porte' and not re.search(r'\b(pas|jamais|interdit\w*|impossible|attend\w*|ferm\w+|trop tard|bloqu\w+|empêch\w+|seulement|refus\w*|problème)\b', ' '.join(dits), re.I): mal.append(f'{nom} : « porte » ne sert que si la voix dit que quelque chose est empêché, interdit ou trop tôt')
            if p['type'] in ('porte', 'ville') and not _grand_mot(re.sub(r'\b(pas|fermé)\b', '', p['texte'], flags=re.I) if p['type'] == 'porte' else p['texte'], dits): mal.append(f'{nom} : « {p["texte"]} » n’est pas dit dans cette phrase')
            if p['type'] == 'roue' and (_mois(p['de']) is None or _mois(p['a']) is None or _mois(p['de']) == _mois(p['a'])): mal.append(f'{nom} : de et a sont deux mois différents')
            elif p['type'] == 'roue' and (not repere(p['a'], ' '.join(dits)) or not repere(p['de'], tous)): mal.append(f'{nom} : le mois d’arrivée doit être dit dans la phrase, et celui de départ dans le texte')
        if p['type'] == 'frise':
            for x in p.get('dates') or []:
                if not re.search(r'\d', x.get('an') or '') and not DATES.search(_plat(x.get('an') or '')): mal.append(f"{nom} : « {x.get('an')} » n’est ni une date ni une époque ; prends « objets » ou « decor »")
        E = [normaliser(x.get('etiquette') or '') for x in (p.get('objets') or []) + (p.get('dates') or []) if x.get('etiquette')]
        if len(set(E)) < len(E): mal.append(f'{nom} : la même étiquette deux fois, dis ce qui change')
        doc = next((x for x in docs if x['nom'] == p.get('document')), {})
        if p['type'] == 'preuve' and doc.get('phrase') and doc['phrase'] not in (p.get('phrases') or []): mal.append(f"{nom} : {doc['nom']} ({doc['montre']}) se montre sur la phrase {doc['phrase']}, pas ici ; prends un autre type pour cette ligne")
        if p['type'] == 'chiffre' and _chiffre_seul(p, dits) or p['type'] == 'chiffre' and R.nombres_dits(p.get('nombre') or '') - set().union(*[R.nombres_dits(x) for x in dits]): mal.append(f"{nom} : le nombre géant « {p['nombre']} » n’est pas dit dans cette phrase")
        if p['type'] == 'chiffre' and not re.search(r'\d', p.get('nombre') or '') and not (len(p.get('nombre') or 'x' * 9) < 9 and any(repere(p['nombre'], x) for x in dits)): mal.append(f'{nom} : « {p.get("nombre")} » n’est pas un nombre, prends un autre type')
        for x in docs:
            m = set(re.findall(r'\b[A-ZÉ]\w{3,}', x['montre'])[0 if x['montre'][:1].islower() else 1:]) & set(re.findall(r'\w+', ' '.join(dits)))
            if m and p['type'] not in ('preuve', 'question', 'reponse') and not any(q['type'] == 'preuve' and q.get('document') == x['nom'] for q in P): mal.append(f"{nom} : la voix nomme {sorted(m)[0]} et {x['nom']} le montre pour de vrai : fais en un plan preuve avec {x['nom']}")
        for t in _textes(p):
            m = 14 if p['type'] in SCENES else 28 if p['type'] in ('reponse', 'idee') else 16 if len(p.get('objets') or []) > 1 else 24
            if len(t) > m: mal.append(f'{nom} : « {t} » est trop long à lire, {m} signes au plus')
            if hors_texte(t, texte, faits): mal.append(f'{nom} : « {t} » nomme {hors_texte(t, texte, faits)[0]}, dont le texte ne parle pas')
            if TIRETS.search(t): mal.append(f'{nom} : un tiret dans « {t} »')
            if R.nombres_dits(t) - permis: mal.append(f'{nom} : le nombre de « {t} » n’est pas dans le texte')
        for t, n in [(x.get(k) or '', 14) for x in p.get('lignes') or [] for k in ('a', 'b') if p['type'] == 'mots'] + [(p.get('nombre') or '', 8)] * (p['type'] == 'chiffre') + [(p.get('replique') or '', 11)] * (p['type'] == 'idee'):
            if len(t) > n: mal.append(f'{nom} : « {t} » est trop long pour être grand, {n} signes au plus')
        for q in [p] + _reperes(p):
            for k in ('dessin', 'fond'):
                if q.get(k):
                    if k == 'dessin' and q[k] in {x['nom'] for x in docs}: continue                  # un vrai document peut aussi pendre à la corde ou à un fil
                    if q[k] not in dessins: mal.append(f'{nom} : le dessin « {q[k]} » n’est pas décrit dans dessins')
                    vus.setdefault(q[k], set()).add(k)
        if p['type'] == 'question' and not repere(p.get('cle'), dits[0] if dits else ''): mal.append(f'{nom} : cle doit être un mot de la question')
        if p['type'] == 'idee' and not re.search(r'faux|pas |non|croi|répond|pens', ' '.join(dits), re.I): mal.append(f'{nom} : « idee » ne sert que si la voix dit qu’une réponse courante est fausse')
    for n, z in dessins.items():
        if vus.get(n) == {'dessin', 'fond'}: mal.append(f'« {n} » sert de décor et d’objet : fais en deux dessins')
        if {normaliser(w) for w in re.findall(r"[A-Za-zÀ-ÿ]+", z)} & gens or re.search(r'\b(portrait of|named|face of)\b', z, re.I): mal.append(f'le dessin « {n} » montre une vraie personne : montre plutôt sa couronne, son sceau, sa main qui écrit')
        if re.search(r'\b(text|word|words|letters|reading|written|inscription|sign with|saying|label|title|number|numbers|roman numeral|date)\b', z, re.I): mal.append(f'le dessin « {n} » demande quelque chose d’écrit, le modèle d’image écrit mal : décris un objet')
        if MORT.search(z): mal.append(f'le dessin « {n} » montre la mort ou un supplice : montre plutôt ce qui a changé (une couronne posée, une bougie qui s’éteint, une porte qui se ferme)')
        if FAUX_ECRITS.search(z): mal.append(f'le dessin « {n} » serait couvert de faux chiffres ou de fausses lettres : dessine autre chose qui dit la même idée (sablier, livre fermé, rouleau noué, statue, soleil et lune)')
        if n not in vus: mal.append(f'le dessin « {n} » ne sert à aucun plan')
    if len(dessins) > 12: mal.append(f'{len(dessins)} dessins, 12 au plus : réutilise les mêmes noms')
    if docs and not any(p['type'] == 'preuve' for p in P): mal.append('aucune preuve à l’écran : un plan « preuve » doit montrer un des vrais documents')
    if len({p['type'] for p in P}) < min(4, len(P)): mal.append('pas assez de types différents')
    return list(dict.fromkeys(mal))


CREUX = re.compile(r"(l[ae] |les |un |une |l )?(poste|changements?|departs?|debuts?|fin|problemes?|habitudes?( perdues?)?|epoques?|moments?|dates?|decisions?|suites?|resultats?|raisons?|causes?|histoire|evenements?|solutions?)")


def faiblesses(d, texte=None):
    """Ce qui est permis mais affaiblit l'image : demandé au modèle deux fois, jamais bloquant."""
    noms, mal, avant = {}, [], set()
    for p in d['plans']:
        ici = {x['dessin'] for x in p.get('objets') or [] if x.get('dessin')} if p['type'] in ('objets', 'decor') else set()
        for x in (p.get('objets') or [] if p['type'] in ('objets', 'decor') else []) + (p.get('dates') or []):
            e = x.get('etiquette')
            if e and CREUX.fullmatch(re.sub(r'\W+', ' ', _plat(e)).strip()): mal.append(f"ligne « {','.join(map(str, p['phrases']))} | {p['type']} » : l'étiquette « {e} » n’apprend rien : écris le nom, le lieu, l'époque ou la chose qu'il faut retenir")
            if e and x.get('dessin'):
                v = noms.setdefault(x['dessin'], e)
                if _plat(v) != _plat(e): mal.append(f"ligne « {','.join(map(str, p['phrases']))} | {p['type']} » : le dessin « {x['dessin']} » s'appelle déjà « {v} », il ne peut pas montrer aussi « {e} » : fais un nouveau dessin qui montre vraiment « {e} »")
        for n in ici & avant: mal.append(f"ligne « {','.join(map(str, p['phrases']))} | {p['type']} » : « {n} » est déjà dans le plan juste avant, montre autre chose")
        avant = ici
    for p in d['plans'] if texte else []:
        if p['type'] == 'mots' and not re.search(r'veut dire|veulent dire|signifi|vient d|viennent d|appel|nomm|\bnoms?\b|\bmots?\b|tradui|langue', ' '.join(texte['phrases'][n - 1]['dit'] for n in p['phrases']), re.I): mal.append(f"ligne « {','.join(map(str, p['phrases']))} | mots » : « mots » ne sert que pour le sens d'un nom ; montre plutôt la chose (objets ou decor)")
        dit = ' '.join(texte['phrases'][n - 1]['dit'] for n in p['phrases'] if n <= len(texte['phrases']))
        if re.search(r',[^,.:]{2,30} (?:et|ou) [^,.:]{2,30}', dit.split(':')[-1]) and p['type'] in ('objets', 'decor', 'chiffre') and len(p.get('objets') or []) < 2: mal.append(f"ligne « {','.join(map(str, p['phrases']))} | {p['type']} » : la voix donne une liste (« {dit.split(':')[-1].strip()[:70]} ») et on ne voit qu'une chose : fais « objets » ou « frise » avec un dessin et une étiquette par élément")
    n = sum(p['type'] == 'decor' for p in d['plans'])
    if n < 2 and len(d['plans']) >= 8: mal.append(f"{n} plan « decor », il en faut 2 : montre le LIEU où ça se passe (fond) avec quelqu'un ou quelque chose qui y entre, sur une phrase qui raconte un événement")
    return list(dict.fromkeys(mal))


# Un geste, un son : un vrai enregistrement libre (bruitages/), à l'ouverture du plan, pendant que la voix se tait (fondateur, 26/12/2026). Le niveau est réglé au montage.
SONS = {'question': 'dechirure', 'idee': 'dechirure', 'objets': 'feuille', 'decor': 'feuille', 'preuve': 'page', 'frise': 'bois', 'chiffre': 'bois', 'mots': 'bois', 'porte': 'loquet', 'ville': 'feuille', 'roue': 'tiroir', 'reponse': None}


def _origine(p, t, doc, ia):
    """D'où viennent les images du plan : pour la fiche, la légende et le réglage « contenu généré par IA » du réseau. JAMAIS écrit dans l'image (fondateur, 26/12/2026)."""
    noms = [p['document']] if t == 'preuve' else [n for n in dict.fromkeys([p.get('fond')] + [x.get('dessin') for x in [p] + _reperes(p)]) if n]
    return {'ia': bool(ia and any(n not in doc for n in noms)), 'oeuvres': [n for n in noms if n in doc]}


# L'appareil de chaque scène entière : on découvre le lieu, on s'approche du mot écrit, puis il respire jusqu'au bout du plan. L'instant du milieu suit la voix.
APPAREILS = {'porte': lambda q: [[0, {'x': 0, 'y': -1.0, 'vue': 11.5, 'dx': -1.6, 'dy': .3, 'z': -1}], [{**q, 'plus': .3}, {'x': 0, 'y': .2, 'vue': 12.4, 'dx': -.3, 'dy': .6, 'z': -1}], [12, {'x': 0, 'y': .5, 'vue': 10.6, 'dx': 1.2, 'dy': .4, 'z': -1}]],
             'ville': lambda q: [[0, {'x': .3, 'y': -2.0, 'vue': 10.5, 'dx': -1.4, 'dy': .2, 'z': 0}], [{**q, 'plus': .3}, {'x': 0, 'y': -.1, 'vue': 12.6, 'dx': 0, 'dy': .8, 'z': -1}], [12, {'x': 0, 'y': .8, 'vue': 11.6, 'dx': 1.4, 'dy': .6, 'z': -1}]],
             'roue': lambda q: [[0, {'x': -.05, 'y': 1.1, 'vue': 12.2, 'dx': -1.6, 'dy': .8, 'z': 0}], [{**q, 'plus': .6}, {'x': -.4, 'y': .5, 'vue': 13.6, 'dx': .2, 'dy': .4, 'z': 0}], [12, {'x': -.3, 'y': 1.0, 'vue': 12.4, 'dx': 1.4, 'dy': .2, 'z': 0}]]}


def episode(ident, question, texte, d, docs, ambiance):
    """L'épisode que lit chaine/documentaire.py."""
    P, phrases, cles, doc = [], [], {}, {x['nom']: x for x in docs}
    def anc(x, p, plus=0.):
        for n in p['phrases']:
            w = repere(x.get('mot') or x.get('cle'), texte['phrases'][n - 1]['dit'])
            if w: cles.setdefault(n, []).append(w); return {'mot': f'p{n:02d}:{w}', 'plus': plus}
        raise ValueError(f"repère absent : {x}")
    for i, p in enumerate(d['plans']):
        t, r, sons = p['type'], {'type': p['type'], 'id': ident, 'ambiance': ambiance, 'graine': i + 3}, [{'son': SONS[p['type']], 'quand': .06}] if SONS[p['type']] else []; ia = bool(p.get('dessin') or p.get('fond') or any(x.get('dessin') for x in _reperes(p)))
        if t == 'question': q = anc(p, p, -.1); r.update(titre=question, cle=[q['mot'].split(':', 1)[1]], image=p['dessin'], encre=q)
        elif t == 'idee': q = anc(p, p, -.1); r.update(texte=p['texte'], replique=p['replique'], image=p['dessin'], dechire=q)
        elif t == 'objets':
            r['objets'] = [{'image': x['dessin'], 'texte': x['etiquette'], 'quand': anc(x, p, -.05)} for x in p['objets']]
        elif t == 'mots':
            r['lignes'] = [{'a': x['a'], 'b': x['b'], 'quand': anc(x, p, .1)} for x in p['lignes']]
        elif t == 'preuve': q = anc(p, p, 0); r.update(image=p['document'], texte=p['etiquette'], quand=q)
        elif t == 'frise':
            r['dates'] = [{'an': x['an'], 'texte': x['etiquette'], 'image': x['dessin'], 'quand': anc(x, p, -.02)} for x in p['dates']]
        elif t == 'decor':
            r.update(fond=p['fond'], encre=.35, objets=[{'image': x['dessin'], 'texte': x['etiquette'], 'geste': x['geste'], 'quand': anc(x, p, 0)} for x in p['objets']])
        elif t == 'chiffre': q = anc(p, p, 0); r.update(nombre=p['nombre'], texte=p['etiquette'], image=p['dessin'], quand=q)
        elif t == 'reponse':
            r.update(image=p['dessin'], encre=anc(p, p, -.1), lignes=[{'texte': x['texte'], **({'fort': 1} if x['fort'] else {}), 'quand': anc(x, p, 0)} for x in p['lignes']], objets=[{'image': x['dessin'], 'quand': anc(x, p, 0)} for x in p.get('objets') or []])
        elif t in SCENES:
            q = anc(p, p, -.1); r = {'id': ident, 'appareil': APPAREILS[t](q)}
            if t == 'porte': L = _deux_lignes(p['texte']); r.update(porte=p['dessin'], devant={'image': p['objets'][0]['dessin'], 'h': 4.3}, chaineY=3.45, ecriteau=[[L[0], .3], [L[1], .46]] if len(L) > 1 else [[L[0], .6]], quand={**q, 'plus': -.3}, quandEcriteau=q)
            elif t == 'ville': L = _deux_lignes(p['texte']); r.update(monument={'image': p['dessin'], 'h': 5.4}, foule=p['objets'][0]['dessin'], banniere={'lignes': [[L[0], .62], [L[1], 1]] if len(L) > 1 else [[L[0], 1]], 'quand': q, 'y': 4.3, 'l': 3.3, 'h': 3.0})
            else: r.update(fond=p['fond'], cases=[m.upper() if len(m) < 9 else {8: 'SEPT.', 9: 'OCT.', 10: 'NOV.', 11: 'DÉC.'}.get(k, m.upper()) for k, m in enumerate(MOIS)], de=_mois(p['de']), a=_mois(p['a']), repere=p['repere'].upper(), pousse={**q, 'plus': -.5}, duree=1.0, pousseur={'image': p['dessin'], 'haut': 4.3, 'x': -3.1}); sons = [{**x, 'quand': {**q, 'fin': True, 'plus': .1}} for x in sons]
        n = p['phrases'][0]
        P.append({'id': f'{i + 1:02d}-{t}', 'a': f'p{n:02d}', 'matiere': 'scene', 'scene': f'doc_{t}' if t in SCENES else 'doc', 'reglages': r, 'sons': sons, 'maxi': 9.5, 'origine': _origine(p, t, doc, ia), **({'sans_serie': True} if t in ('question', 'reponse') else {})})
    n = len(texte['phrases']) + 1
    P.append({'id': f'{len(P) + 1:02d}-fin', 'a': f'p{n:02d}', 'matiere': 'scene', 'scene': 'doc', 'sans_serie': True, 'reglages': {'type': 'fin', 'id': ident, 'ambiance': ambiance, 'flit': {'mot': f'p{n:02d}:culture', 'plus': 0}},
              'sons': [{'son': 'cloche', 'quand': {'mot': f'p{n:02d}:Flit', 'fin': True, 'plus': .12}}]})
    for k, x in enumerate(texte['phrases'], 1):
        s = x['dit']
        for w in dict.fromkeys(cles.get(k, [])[:3]): s = re.sub(rf'(?<![\w\[]){re.escape(w)}(?!\w)', lambda m: f'[[{m.group(0)}]]', s, count=1)
        phrases.append({'id': f'p{k:02d}', 'dit': x['dit'], 'sous_titre': s, **({'sans_sous_titre': True} if k == 1 else {})})
    phrases.append({'id': f'p{n:02d}', 'dit': SIGNATURE[0], 'sous_titre': SIGNATURE[1]}); rep = f"p{next(k for k, x in enumerate(texte['phrases'], 1) if x['role'] == 'reponse'):02d}"
    return {'id': ident, 'serie': "D'où ça vient ?", 'titre': question, 'voix': 'Fenrir', 'vitesse': 1.05, 'habit': 'papier', 'phrases': phrases, 'plans': P, 'fin': 2.4, 'sons_tries': True, 'planche': 1,
            'nappes': [{'son': 'boite_mystere', 'de': 0, 'a': {'mot': rep, 'plus': -.35}, 'gain': -10, 'fondu': .3}, {'son': 'boite_joyeuse', 'de': {'mot': rep, 'plus': -.2}, 'gain': -7, 'fondu': .1}]}


def images_a_dessiner(d):
    fonds = {p['fond'] for p in d['plans'] if p.get('fond')}; foules = {p['objets'][0]['dessin'] for p in d['plans'] if p['type'] == 'ville'}
    return [{'nom': x['nom'], 'genre': 'decor' if x['nom'] in fonds else 'decoupe', 'l': 1024 if x['nom'] in foules else 768, 'h': 1344 if x['nom'] in fonds else 704 if x['nom'] in foules else 896, 'graine': 7,
             'prompt': (STYLE_FOND if x['nom'] in fonds else STYLE).format(x['prompt'].strip(' .'))} for x in d['dessins']]


def echanger(d, nom, par):
    """Un dessin que le modèle d'image ne réussit pas laisse sa place à un autre, déjà réussi ; un décor sans remplaçant devient un plan d'objets suspendus."""
    d = json.loads(json.dumps(d)); d['dessins'] = [x for x in d['dessins'] if x['nom'] != nom]
    for i, p in enumerate(d['plans']):
        if p['type'] in SCENES:
            D_ = [x for x in [p.get('dessin'), *[x['dessin'] for x in p.get('objets') or []]] if x]
            if nom in D_ + [p.get('fond')]: d['plans'][i] = en_objet(p, next((x for x in D_ if x != nom), par))
            continue
        if p.get('fond') == nom and par is None: p['type'] = 'objets'; del p['fond']
        elif p.get('fond') == nom: p['fond'] = par
        deja = {p.get('dessin')} | {x.get('dessin') for k in ('objets', 'dates') for x in p.get(k) or []}
        if p.get('dessin') == nom: p['dessin'] = par; deja |= {par}; p['objets'] = [x for x in p['objets'] if x.get('dessin') != par] if p.get('objets') else p.get('objets') or []
        if p.get('objets') and par in deja: p['objets'] = [x for x in p['objets'] if x.get('dessin') != nom] or p['objets']
        for k in ('objets', 'dates'):
            for x in p.get(k) or []:
                if x.get('dessin') == nom: x['dessin'] = par
    return d


# ---------- les vrais documents ----------

COMMONS = 'https://commons.wikimedia.org/w/api.php?'


def chercher_documents(requete, n=4, fichiers=None):
    """Des œuvres libres et assez grandes ; None si Commons refuse de répondre (à redemander plus tard)."""
    q = {'action': 'query', 'format': 'json', 'formatversion': 2, **({'titles': '|'.join('File:' + f for f in fichiers)} if fichiers else {'generator': 'search', 'gsrsearch': requete + ' filetype:bitmap', 'gsrnamespace': 6, 'gsrlimit': 14}), 'prop': 'imageinfo', 'iiprop': 'url|size|extmetadata|mime', 'iiurlwidth': 500}
    for essai in range(3):                                      # trop de visites : Commons répond « 200 » avec une erreur dedans
        try: j = json.loads(D.http(COMMONS + urllib.parse.urlencode(q)))
        except Exception as x: log('  Commons muet :', type(x).__name__); return []
        if 'error' not in j: break
        log('  Commons refuse :', j['error'].get('code')); time.sleep(25 * (essai + 1))
    else: return None
    P = j.get('query', {}).get('pages', []); log(f'  Commons : {len(P)} fichiers', '' if P else str(j)[:160])
    r, net = [], lambda t: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', t or '')).strip()
    for p in sorted(P, key=lambda p: p.get('index', 99)):
        i = (p.get('imageinfo') or [{}])[0]; m = i.get('extmetadata') or {}; v = lambda k: net((m.get(k) or {}).get('value')); an = re.search(r'\b(1\d{3}|20\d\d)\b', v('DateTimeOriginal') + ' ' + p['title'])
        if i.get('mime') not in ('image/jpeg', 'image/png') or not R.licence_permise(v('LicenseShortName')) or min(i.get('width') or 0, i.get('height') or 0) < 900 or not .4 < i['width'] / i['height'] < 1.7: continue
        r.append({'titre': p['title'][5:], 'url': i['url'], 'vignette': i.get('thumburl'), 'page': i.get('descriptionurl'), 'licence': v('LicenseShortName'), 'auteur': re.sub(r'\s*\(.*?\)', '', v('Artist'))[:44].strip(' ,;') or 'auteur inconnu', 'dit': v('ImageDescription')[:220]})
        if len(r) == n: break
    return r


def portraits(texte):
    """[{mots, montre, candidats}] : pour chaque personne que la voix nomme, l'image de sa page Wikipédia ; c'est la bonne personne, là où une recherche d'images hésite."""
    t = lu(texte); r = []
    noms = re.findall(r"\b(?:roi|reine|empereur|impératrice|pape|président|général|consul|saint|sainte|peintre|dessinateur|inventeur|moine)\s+((?:[A-ZÀ-Ý][\wà-ÿ-]*\s?){1,3})", t) + re.findall(r"(?<=[a-zà-ÿ,] )([A-ZÀ-Ý][a-zà-ÿ]+(?:\s[A-ZÀ-Ý][\wà-ÿ]+)+)", t)
    for n in list(dict.fromkeys(x.strip() for x in noms if not re.search(r'Moyen|Âge|Noël|États|Jésus|Nouvel|Révolution|Église', x)))[:3]:
        try: P = json.loads(D.http('https://fr.wikipedia.org/w/api.php?' + urllib.parse.urlencode({'action': 'query', 'format': 'json', 'formatversion': 2, 'generator': 'prefixsearch', 'gpssearch': n, 'gpslimit': 4, 'prop': 'pageimages|description|images', 'piprop': 'name', 'pilimit': 4, 'imlimit': 200}))).get('query', {}).get('pages', [])
        except Exception as x: log('  Wikipédia muette :', type(x).__name__); continue
        dit, mots = {}, [normaliser(w) for w in n.split() if len(w) > 3] or [normaliser(n)]
        for p in sorted(P, key=lambda p: p.get('index', 9)):
            if not normaliser(p['title']).startswith(normaliser(n)) or not p.get('pageimage'): continue
            F = [p['pageimage']] + [x['title'].split(':', 1)[1] for x in p.get('images', [])]      # l'image d'en tête est souvent petite : les autres portraits de la page aussi
            for k in [x for x in F if x == p['pageimage'] or re.search(r'\.(?:jpe?g|png)$', x, re.I) and any(w in normaliser(x) for w in mots) and not re.search(r'blason|arms|signature|autograph|tomb|funéra|mort|logo|carte|map', x, re.I)][:6]:
                dit.setdefault(k.replace('_', ' '), f"{p['title']}, {p.get('description', '')}")
        c = chercher_documents(n, n=6, fichiers=list(dit)[:12]) if dit else []
        for x in c or []: x['dit'] = (dit.get(x['titre'].replace('_', ' '), '') + ' ; ' + x['dit'])[:220]
        if c: r.append({'mots': n, 'montre': f'le portrait de {n}', 'candidats': c})
    return r


def hors_texte(requete, texte, faits):
    """Une recherche qui nomme quelqu'un ou un lieu dont le texte ne parle pas ne peut pas servir de preuve."""
    dits = {normaliser(w) for w in re.findall(r'\w+', lu(texte) + ' ' + ' '.join(f['fait'] for f in faits.values()))}
    return [m for m in re.findall(r"[A-ZÉÈÀÎÔ][\wÀ-ÿ]+", requete)[0 if requete[:1].islower() else 1:] if normaliser(m) not in dits and not re.search(r'(?:man|ish|ch|[ie]an|eek|ese|val|nce|que|ain|ine|ge)$', m)]


def document_juste(x, texte, faits):
    """Un document qui nomme quelqu'un, un lieu ou une loi dont le texte ne parle pas, ou une loi d'une autre année, serait une fausse preuve : le modèle qui voit laisse passer (l'édit de Moulins, 1566, pour le texte de 1564)."""
    credit = x['credit'].split(',')[0]; ici = R.nombres_dits(texte['phrases'][x['phrase'] - 1]['dit']); ans = set(re.findall(r'\b1\d{3}\b|\b20\d\d\b', x['credit'] + ' ' + x['montre']))
    if hors_texte(x['montre'], texte, faits) or hors_texte(credit, texte, faits): return False
    return not (re.search(r'\b(?:édit|loi|décret|ordonnance|traité|charte|bulle|lettre|page de titre)\b', x['montre'] + ' ' + credit, re.I) and ans and not {str(n) for n in ici} & ans)


def confirmer(octets, attendu, sur=False):
    """Un second regard sur l'image seule, sans son titre : ce qui passe pour une preuve doit se comprendre d'un coup d'œil. `sur` : la page Wikipédia dit déjà qui c'est."""
    v = M.demander(f"""Regarde cette image sans rien supposer. Elle passerait trois secondes sur un téléphone, avec la légende : « {attendu} ».
`vu` : ce que tu vois vraiment, en une phrase.
`montre` : vrai si quelqu'un qui ne connaît rien au sujet y reconnaît tout de suite cette légende.
`lisible` : de 0 à 10, le sujet est grand, net, bien éclairé, seul.
`gene` : vrai si on voit un mort, un gisant, un squelette, des reliques, du sang, une personne nue, une vitrine de musée ou un visiteur.
Réponds en JSON.""", M.objet(vu='texte', montre='vrai', lisible='entier', gene='vrai'), images=[octets], temperature=0, sortie=160)
    log('  second regard :', v); return (sur or v['montre']) and v['lisible'] >= 7 and not v['gene']


def idees(texte, faits, deja):
    r = M.demander(f"""Texte d'un petit documentaire :\n{lu(texte)}\n\nFaits :\n""" + '\n'.join(f['fait'] for f in faits.values()) + """\n
On veut montrer de VRAIS documents anciens qui prouvent ou montrent ce que dit le texte : portrait d'époque d'une personne nommée, pièce de monnaie, statue, fresque, manuscrit, gravure, texte officiel, vieux calendrier.
`recherches` : 6 recherches pour Wikimedia Commons, en anglais ou dans la langue de l'objet, 2 à 5 mots, chacune avec `montre` : ce que l'on doit voir (en français, 10 mots). Ne nomme que des personnes, des lieux et des textes nommés ci dessus. Rien de moderne. Pense d'abord aux portraits des personnes nommées, puis aux objets célèbres de l'époque. Réponds en JSON.""" + (f"\nDéjà cherché en vain, trouve plus simple et plus célèbre : {', '.join(deja)}." if deja else ''),
                   M.objet(recherches=[M.objet(mots='texte', montre='texte')]), temperature=.2, sortie=600)['recherches'][:6]
    return [q for q in r if q['mots'] not in deja and not (hors_texte(q['mots'], texte, faits) and not log('  recherche hors du texte :', q['mots']))]


def trouver_documents(question, texte, faits, dossier):
    """Deux à quatre vrais documents ; une deuxième série de recherches si la première ne donne presque rien."""
    gardes, deja, dits = [], [], '\n'.join(f"{i + 1}. {p['dit']}" for i, p in enumerate(texte['phrases']))
    for tour in range(2):
        file = (portraits(texte) if not tour else []) + idees(texte, faits, deja)
        while file and len(gardes) < 4:
            q = file.pop(0); deja.append(q['mots'])
            c = q.get('candidats') or chercher_documents(q['mots'])
            if c is None: file += [{**q, 'encore': 1}] if not q.get('encore') else []; continue                # Commons débordé : on y revient après les autres
            log('document :', q['mots'], '|', len(c), 'candidats')
            vues = []
            for x in c:
                try: vues.append((x, _octets(x['vignette'])))
                except Exception as e: log('  vignette refusée', type(e).__name__)
            if not vues: continue
            v = M.demander(f"Images jointes, dans l'ordre : " + ' ; '.join(f"{k + 1} = « {x['titre'][:80]} » {x['dit'][:120]}" for k, (x, _) in enumerate(vues)) + f"""\nTexte lu dans la vidéo, phrase par phrase :\n{dits}\n
Il faut une image ancienne qui montre : {q['montre']}.
`choix` : le numéro de l'image qui le montre vraiment, belle et lisible sur un téléphone ; 0 si aucune ne convient, si c'est moderne, choquant, nu, religieux au point de gêner, ou sans rapport avec le texte.
`autre` : vrai si l'image montre une autre personne, une autre loi ou un autre événement que ceux du texte.
`phrase` : le numéro de la phrase qui NOMME ce que l'image montre (cette personne, cet objet, ce lieu, ce texte de loi) ; 0 si aucune phrase n'en parle : une statue d'un autre siècle ou un empereur jamais cité, c'est 0.
`montre` : ce qu'on voit, en français, 4 à 9 mots, sans rien inventer, en nommant la personne seulement si le titre du fichier la nomme.
`credit` : le nom français de l'œuvre, court, avec son siècle ou son année si le titre ou la description les donnent.
Réponds en JSON.""", M.objet(choix='entier', autre='vrai', phrase='entier', montre='texte', credit='texte'), images=[b for _, b in vues], temperature=0, sortie=250)
            if not 1 <= v['choix'] <= len(vues) or v['autre'] or not 1 < v['phrase'] <= len(texte['phrases']): log('  rien de juste', v); continue
            if not document_juste(v, texte, faits): log('  autre chose que le texte :', v['montre'], '|', v['credit']); continue
            x = dict(vues[v['choix'] - 1][0])
            if any(g['titre'] == x['titre'] for g in gardes) or not confirmer(vues[v['choix'] - 1][1], v['montre'], 'candidats' in q): continue
            nom = f'doc{len(gardes) + 1}'
            try: brut = _octets(re.sub(r'/500px-', '/1920px-', x['vignette']))
            except Exception: brut = _octets(x['vignette'])
            os.makedirs(dossier, exist_ok=True); open(os.path.join(dossier, nom + '.jpg'), 'wb').write(brut)
            nu = TIRETS.sub(' ', v['credit']).strip(' .')[:60]; libre = 'domaine public' if re.search('public|pd|cc0', x['licence'], re.I) else x['licence'].replace('-', ' ')
            gardes.append({'nom': nom, **{k: x[k] for k in ('titre', 'page', 'licence', 'auteur')}, 'montre': v['montre'], 'phrase': v['phrase'], 'credit': f"{nu}, {TIRETS.sub(' ', x['auteur'])}, {libre}"}); log('  gardé :', nom, v['montre'], '|', gardes[-1]['credit'])
        if len(gardes) >= 2: break
    return gardes


def rapatrier_image(url):
    """L'original d'un vrai document ; Commons est souvent occupé, on insiste doucement."""
    for k in range(5):
        try: return _octets(url)
        except Exception as x: log('  image refusée :', type(x).__name__); time.sleep(20 * (k + 1))
    raise SystemExit('un document demandé reste introuvable : ' + url)


def _octets(url):
    import urllib.request
    h = 'wikimedia.org'; attente = D._dernier.get(h, 0) + 4 - time.time()
    if attente > 0: time.sleep(attente)
    D._dernier[h] = time.time(); return urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': D.AGENT}), timeout=60).read()


# ---------- le découpage ----------

# Un plan = une ligne : quatre fois moins de jetons à écrire que du JSON, donc quatre fois moins d'attente sur une machine gratuite.
CHAMPS = {'question': 'cle dessin', 'objets': '*objets dessin etiquette mot', 'mots': '*lignes a b mot', 'preuve': 'document etiquette mot', 'frise': '*dates an etiquette dessin mot', 'decor': '*objets dessin etiquette mot geste',
          'porte': 'dessin qui texte mot', 'ville': 'dessin foule texte mot', 'roue': 'fond dessin de a repere mot',
          'chiffre': 'nombre etiquette dessin mot', 'idee': 'texte replique dessin mot', 'reponse': 'dessin cle'}


def _plan(type_, corps):
    """« statue / Septième mois / septembre ; … » devient les réglages du plan ; ValueError si la ligne n'a pas la bonne forme."""
    B = [[c.strip(' «»"') for c in re.split(r'\s*[/|]\s*', x.strip())] for x in corps.split(';') if x.strip()]; noms = CHAMPS[type_].split(); r = {}
    def remplir(cs, ns):
        nommes = {normaliser(k): v.strip() for k, _, v in (c.partition('=') for c in cs) if _}
        if nommes:
            for k in ('geste', 'mot', 'etiquette'):                  # ce que le code sait compléter ne fait pas jeter une bonne ligne
                if k in ns and ns[0] == 'dessin' or k in ns and ns[0] == 'an': nommes.setdefault(k, '')
            if 'geste' in ns: nommes['geste'] = nommes['geste'] if nommes['geste'] in GESTES else 'marche' if nommes['geste'] else ''
            if 'mot' in ns and not nommes.get('mot') and 'an' in ns: nommes['mot'] = nommes.get('an', '')
            if set(ns) - set(nommes): raise ValueError(f'{type_} : il manque {sorted(set(ns) - set(nommes))} dans « {" / ".join(cs)} »')
            return {k: nommes[k] for k in ns}
        if len(cs) != len(ns): raise ValueError(f'{type_} : {ns} attendus, reçu {cs}')
        return dict(zip(ns, cs))
    geste = next((x[0].split('=')[1].strip() for x in B if len(x) == 1 and x[0].startswith('geste=')), ''); B = [x for x in B if not (len(x) == 1 and x[0].startswith('geste='))]
    if type_ == 'decor': r['fond'] = B.pop(0)[0].split('=')[-1].strip()
    if type_ == 'reponse':
        r = {**remplir(B[0], noms), 'lignes': [], 'objets': []}
        for x in B[1:]:
            if x[0].startswith('+'):
                for y in re.split(r'\s*/\s*\+\s*', ' / '.join(x).lstrip('+ ')): r['objets'].append(remplir(y.split(' / '), ['dessin', 'mot']))
            else: y = remplir(x, ['texte', 'mot']); r['lignes'].append({'texte': y['texte'].strip('* '), 'fort': '*' in y['texte'], 'mot': y['mot']})
        for x, y in zip(r['objets'], r['lignes']): x['mot'] = x['mot'] or y['mot']
        r['objets'] = [x for x in r['objets'] if x['mot']][:2]
    elif noms[0][0] == '*':
        r[noms[0][1:]] = [remplir(x, noms[1:]) for x in B]
        for x in r.get('objets') or [] if type_ == 'decor' else []: x['geste'] = x['geste'] or (geste if geste in GESTES else 'leve')
    else: r.update(remplir([c for x in B for c in x], noms))
    for k in ('qui', 'foule'):
        if k in r: r['objets'] = [{'dessin': r.pop(k), 'mot': r['mot']}]
    return r


def lire_plans(sortie, base=None):
    """Les lignes du modèle, posées sur `base` s'il ne corrige que quelques plans : une ligne remplace les plans qui portent les mêmes phrases."""
    d = json.loads(json.dumps(base or {'ambiance': 'theatre', 'plans': [], 'dessins': []}))
    for l in (sortie or '').splitlines():
        l = l.strip().strip('`').strip('*').strip(); a = re.match(r'AMBIANCE\W+(\w+)', l, re.I); z = re.match(r'DESSIN\s+([^:]+?)\s*:\s*(.+)', l, re.I); m = re.match(r'(\d[\d\s,etàa-]*?)\s*\|\s*(\w+)\s*\|\s*(.+)', l)
        if a and normaliser(a[1]) in AMBIANCES: d['ambiance'] = normaliser(a[1])
        elif z: d['dessins'] = [x for x in d['dessins'] if x['nom'] != z[1].strip()] + [{'nom': z[1].strip(), 'prompt': z[2].strip()}]
        elif m and normaliser(m[2]) in CHAMPS:
            n = [int(x) for x in re.findall(r'\d+', m[1])]; n = list(range(n[0], n[-1] + 1)); t = normaliser(m[2])
            try: p = {'type': t, 'phrases': n, **_plan(t, m[3])}
            except (ValueError, IndexError) as x: log('  ligne illisible :', l[:120], x); continue
            d['plans'] = sorted([q for q in d['plans'] if not set(q['phrases']) & set(n)] + [p], key=lambda q: q['phrases'][0])
    return _noms(d)


def en_lignes(d):
    r = [f"AMBIANCE {d['ambiance']}"]
    for p in d['plans']:
        noms = CHAMPS[p['type']].split(); j = lambda x, ns: ' / '.join(f'{k}={x[k]}' for k in ns)
        if p['type'] == 'reponse': c = [j(p, noms)] + [f"texte={x['texte']}{' *' if x['fort'] else ''} / mot={x['mot']}" for x in p['lignes']] + [f"+ dessin={x['dessin']} / mot={x['mot']}" for x in p['objets']]
        elif noms[0][0] == '*': c = ([f"fond={p['fond']}"] if 'fond' in p else []) + [j(x, noms[1:]) for x in p[noms[0][1:]]]
        else: c = [j({**p, **({k: p['objets'][0]['dessin'] for k in ('qui', 'foule')} if p['type'] in ('porte', 'ville') else {})}, noms)]
        r.append(f"{','.join(map(str, p['phrases']))} | {p['type']} | {' ; '.join(c)}")
    return '\n'.join(r + [f"DESSIN {x['nom']} : {x['prompt']}" for x in d['dessins']])


EXEMPLE = """AMBIANCE hiver
1 | question | cle=rouge / dessin=perenoel
2,3 | idee | texte=C'est Coca-Cola ! / replique=Faux / dessin=bouteille / mot=faux
4 | objets | dessin=manteaumarron / etiquette=Marron / mot=marron ; dessin=manteauvert / etiquette=Vert / mot=vert
5 | decor | fond=atelier ; dessin=artiste / etiquette=Aux États-Unis / mot=artistes / geste=marche
6 | preuve | document=doc1 / etiquette=Noël 1896 / mot=magazine
7 | mots | a=manteau / b=rouge / mot=Manteau ; a=ceinture / b=large / mot=ceinture
8 | frise | an=1896 / etiquette=Le magazine / dessin=journal / mot=magazine ; an=1931 / etiquette=La publicité / dessin=bouteille / mot=1931
9 | reponse | dessin=perenoel / cle=rouge ; texte=des artistes américains * / mot=artistes ; texte=puis une publicité / mot=Coca-Cola ; + dessin=bouteille / mot=célèbre
DESSIN perenoel : an old bearded man in a long red fur trimmed robe holding a small fir tree, golden belt
DESSIN bouteille : a small glass soda bottle with dark drink, red ribbon around the neck
DESSIN manteaumarron : an empty long brown winter robe with a hood and white fur trim
DESSIN manteauvert : an empty long green winter robe with a hood and white fur trim
DESSIN atelier : an empty nineteenth century drawing studio, tall window, wooden table, lamps
DESSIN artiste : a nineteenth century illustrator in a waistcoat drawing with a pen, seen from the side, red scarf
DESSIN journal : a folded old magazine with a plain red cover tied with a string"""

GUIDE = f"""EXEMPLE pour un autre texte, celui du Père Noël rouge (n'en reprends ni les dessins ni les mots, seulement la forme) :
{EXEMPLE}

LES TYPES
- question : phrase 1, toujours ; cle = le mot de la question qui devient rouge, dessin = le grand objet qui dit le sujet.
- objets : 1 à 3 objets suspendus, pour une liste ou une chose à montrer.
- mots : 1 à 5 étiquettes qui se retournent, a = ce qu'on lit, b = ce que ça veut dire, tous les deux DITS dans la phrase ; seulement pour le sens d'un nom.
- preuve : un des vrais documents (doc1, doc2…), nulle part ailleurs.
- frise : 2 ou 3 dates ou époques sur une corde, si la phrase les dit ; chaque étiquette dit ce qui se passe ce jour là, jamais deux fois la même.
- decor : un lieu vide (fond) où entrent 1 ou 2 choses ; geste = marche, leve ou tombe ; pour un événement.
- porte : dessin=porte / qui=consul / texte=Pas avant mars / mot=mars ; une grande porte FERMÉE, quelqu'un devant, vu de dos, et un écriteau qui tombe ; SEULEMENT si la voix dit que quelque chose est empêché, interdit ou trop tôt ; texte : 14 signes au plus, des mots dits dans la phrase.
- ville : dessin=temple / foule=foule / texte=En mars / mot=mars ; un monument au soleil, une foule qui fête, une bannière ; pour une fête ou un début joyeux ; texte : 14 signes au plus, des mots dits.
- roue : fond=salle / dessin=consul / de=mars / a=janvier / repere=Nouvel an / mot=janvier ; une roue des douze mois que quelqu'un, vu de côté, pousse d'un mois à un autre ; SEULEMENT pour une date qui change de mois.
- chiffre : nombre=153 / etiquette=avant notre ère / dessin=… / mot=153 ; un nombre géant, seulement si la phrase dit un nombre.
- idee : une affiche qui se déchire, SEULEMENT si la voix dit qu'une réponse courante est fausse.
- reponse : dernière phrase ; dessin = celui de la question, cle = le mot où il se colore, puis 2 ou 3 lignes courtes qui écrivent la réponse (une seule avec *), puis 0 à 2 dessins déjà vus avec +."""


def _docs(docs): return ' ; '.join(f"{x['nom']} = {x['montre']}" + (f", pour un plan preuve sur la phrase {x['phrase']}" if x.get('phrase') else '') for x in docs) or 'aucun'


def decouper(question, texte, faits, docs, avant=None, mal=None):
    l = '\n'.join(f"{i + 1}. {p['dit']}" for i, p in enumerate(texte['phrases']))
    return lire_plans(M.demander(f"""Tu mets en scène une vidéo verticale : un théâtre de papier, des gravures anciennes découpées, en noir et blanc, qui prennent leur couleur au mot qui compte.

LE TEXTE LU, phrase par phrase :
{l}

LES VRAIS DOCUMENTS trouvés : {_docs(docs)}

{GUIDE}

RÈGLES
- Un plan par phrase, toutes les phrases dans l'ordre (deux phrases très courtes et liées peuvent partager un plan : « 3,4 »). Quatre types différents au moins, jamais trois fois le même de suite{', au moins un plan preuve' if docs else ''}.
- `mot` : un mot EXACT de la phrase du plan, celui où la chose doit apparaître. Dans un plan, les mots suivent l'ordre de la voix.
- Ce qu'on voit est ce que la voix dit au même instant. Jamais une image vague.
- Une étiquette : 1 à 3 mots en français, 24 signes au plus, sans nombre qui ne soit pas dans le texte. Elle apprend quelque chose à qui regarde sans le son : un nom, un lieu, une époque, une chose ; jamais un mot creux (« Changement », « Poste », « Départ »).
- 5 à 10 dessins, chacun décrit par une ligne DESSIN. Le nom : un mot français sans accent ; le prompt : en ANGLAIS, 10 à 25 mots, UN sujet concret, l'ÉPOQUE DE SA PHRASE (ancient roman, medieval, sixteenth century…) et la forme que l'objet avait alors, ses vêtements, ses couleurs (du rouge ou de l'or quelque part). Jamais une personne réelle (montre un roi de dos, une couronne, un sceau), jamais un mouvement (« falling », « running » : le geste du plan s'en charge), jamais rien d'écrit : ni chiffre, ni calendrier, ni livre ouvert, ni affiche (prends un sablier, un livre fermé, un rouleau noué, une statue). Le même dessin sert dans plusieurs plans. Le lieu d'un decor est un dessin à part.
{('TON DÉCOUPAGE D’AVANT' + chr(10) + en_lignes(avant) + chr(10) + 'CE QUI N’ALLAIT PAS' + chr(10) + '- ' + (chr(10) + '- ').join(mal[:14]) + chr(10)) if avant else ''}
Écris une ligne « AMBIANCE » (hiver, antique, campagne, mer ou theatre), puis les lignes des plans, puis une ligne DESSIN pour CHAQUE nom de dessin et de fond utilisé, et rien d'autre.""", temperature=.4 if not avant else .25, sortie=1700, brut=True))


MORT = re.compile(r"\b(guillotines?|gallows|noose|hang(?:ed|ing) (?:man|men|woman|person|body)|execution(?:er|ers)?|beheaded|behead(?:ing)?|decapitat\w+|severed|corpses?|cadavers?|dead (?:body|bodies|man|men|woman|women|soldiers?|people|person|king|child|children)|dying|skeletons?|skulls?|coffins?|tombstones?|bloody|blood|torture\w*|crucif\w+|burning (?:man|woman|person|at the stake)|murder\w*|killed|killing)\b", re.I)      # aucun dessin de mort (fondateur, 26/12/2026)
FAUX_ECRITS = re.compile(r'\b(calendars?|open book|newspapers?|almanac|pages?|parchment with|clock ?face|ledger|poster)\b', re.I)
LEURS_PLACES = {'temps': [('soleil', 'a radiant golden sun with a calm face rising above still water'), ('sablier', 'an antique wooden hourglass with golden sand'), ('lune', 'a silver crescent moon with three golden stars')],
                'livre': [('livre', 'one thick closed book bound in red leather with a brass clasp'), ('rouleau', 'one rolled parchment tied with a red ribbon'), ('plume', 'a goose feather quill standing in a glass inkwell')]}


def _sans_faux_ecrits(d):
    """Un calendrier, un cadran, une page : le modèle d'image les couvre de faux chiffres. Dit six fois au modèle qui découpe, il ne change rien : le code met à la place un objet qui dit la même idée."""
    pris = {x['nom'] for x in d['dessins']}; mieux = {}
    for x in d['dessins']:
        if not FAUX_ECRITS.search(x['prompt']): continue
        L = LEURS_PLACES['temps' if re.search(r'calendar|almanac|clock', x['prompt'], re.I) else 'livre']; n, z = next((y for y in L if y[0] not in pris), L[0]); mieux[x['nom']] = n
        if n in pris: x['prompt'] = next(y['prompt'] for y in d['dessins'] if y['nom'] == n)
        else: x['prompt'] = z
        x['nom'] = n; pris.add(n)
    for q in d['plans']:
        for y in [q] + _reperes(q):
            for k in ('dessin', 'fond'):
                if y.get(k) in mieux: y[k] = mieux[y[k]]
    return d


def _noms(d):
    """Des noms de dessins sans accent ni espace, et seulement ceux qui servent."""
    net = lambda x: re.sub(r'\W', '', normaliser(x)); noms = set()
    for x in d['dessins']: x['nom'] = net(x['nom']); x['prompt'] = re.sub(r'\s*,\s*(?=,|$)', '', re.sub(r',?\s*\b(?:falling|collapsing|fighting|running|jumping|crumbling|breaking|exploding|flying)(?: (?:down|away|over|apart|off))?(?=\s*(?:,|$))|,?\s*\b(?:in )?(?:black[ -]and[ -]white|monochrome|engraving|paper cutout)(?: (?:engraving|style|illustration))*', '', x['prompt'], flags=re.I)).strip(' ,.')   # le style vient du code, et la couleur doit rester
    for q in d['plans']:
        for y in [q] + _reperes(q):
            for k in ('dessin', 'fond'):
                if y.get(k): y[k] = net(y[k]); noms.add(y[k])
    d['dessins'] = [x for x in {x['nom']: x for x in d['dessins']}.values() if x['nom'] in noms]
    return d


def retoucher(texte, docs, d, mal):
    """Ne refait que les plans en cause."""
    dits = '\n'.join(f"{i + 1}. {p['dit']}" for i, p in enumerate(texte['phrases']))
    return lire_plans(M.demander(f"""Une vidéo se découpe en plans, chacun posé sur des phrases lues par une voix.

{GUIDE}

LES PHRASES
{dits}

LE DÉCOUPAGE
{en_lignes(d)}
Vrais documents : {_docs(docs)}

CE QUI NE VA PAS
- {(chr(10) + '- ').join(mal[:14])}

Écris SEULEMENT les lignes à changer ou qui manquent, entières (une ligne remplace le plan des mêmes phrases ; DESSIN pour un dessin nouveau ou réécrit), et rien d'autre. `mot` est un mot EXACT de la phrase du plan ; une étiquette fait 24 signes au plus.""", temperature=.3, sortie=700, brut=True), d)


def main(chemin, arret=None):
    d = json.load(open(chemin)); t = time.time(); dossier = os.path.join(os.path.dirname(chemin), d['id'] + '-documents')
    if 'documents' not in d: d['documents'] = trouver_documents(d['question'], d['texte'], d['faits'], dossier); garder(chemin, d)
    d['documents'] = [x for x in d['documents'] if not x.get('phrase') or document_juste(x, d['texte'], d['faits'])]
    if arret == 'documents': return 0
    c, mal, bon = None, None, None
    for k in range(9):
        entier = c is None or len(mal) > 12
        c = reparer(decouper(d['question'], d['texte'], d['faits'], d['documents'], c, mal) if entier else retoucher(d['texte'], d['documents'], c, mal), d['texte'], d['documents'], d['faits']); c = E.preciser(c, d['texte']); mal = reproches(c, d['texte'], d['faits'], d['documents']); log(f'découpage {k + 1} :', json.dumps(c, ensure_ascii=False), '\n   reproches :', mal)
        if mal and k >= 2 and not reproches(s := simplifier(c, d['texte'], d['faits'], d['documents']), d['texte'], d['faits'], d['documents']): c, mal = s, []; log('   simplifié par le code :', json.dumps(c['plans'], ensure_ascii=False))
        if not mal:
            f = faiblesses(c, d['texte'])
            if bon is None or len(f) < len(faiblesses(bon, d['texte'])): bon = json.loads(json.dumps(c))
            if not f or k >= 6: break
            mal = f; log('   permis, à améliorer :', f)
    if bon: c, mal = bon, []
    d['decoupage'], d['reproches'] = c, mal; d['mesures_scene'] = {**M.MESURES, 'minutes': round((time.time() - t) / 60, 1)}
    if not mal:
        d['images'] = images_a_dessiner(c); e = episode(d['id'], d['question'], d['texte'], c, d['documents'], c['ambiance']); garder(os.path.join(os.path.dirname(chemin), d['id'] + '.episode.json'), e)
    garder(chemin, d); return 1 if mal else 0


if __name__ == '__main__': sys.exit(main(sys.argv[1]))
