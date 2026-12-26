"""Les règles du robot des documentaires « D'où ça vient ? » (fondateur, 25/12/2026). Des fonctions pures : aucun réseau, aucun modèle. Le
modèle propose, ces règles disposent ; ce qu'elles refusent ne sort jamais.
  - un fait porte deux sources de SITES différents, avec l'extrait retrouvé mot pour mot dans la page lue (retrouve, fait_prouve) ;
  - une phrase de fait mal prouvée sort (phrases_mal_prouvees) ; 90 à 130 mots, phrases courtes, une réponse à la fin (forme) ;
  - jamais deux fois le même sujet, ni religion en débat, ni politique, ni santé, ni drame (sujet_refuse) ;
  - on ne publie que si TOUS les contrôles passent, une seule fois, et avec le feu vert (peut_publier)."""
import re, unicodedata, urllib.parse
import difflib
from commun import _sans_accents, nombres, normaliser, sensible

PREMIER = 'nouvel-an'                 # la vidéo du 31/12/2026 : elle attend le feu vert de la session principale, les suivantes partent seules
MOTS = (90, 130)
PHRASE_MAXI = 24                      # mots dans une phrase lue : au delà, on ne la suit plus à l'oreille
CONTROLES = ('duree', 'son', 'image', 'voix', 'sous_titres', 'preuves', 'licences', 'images_justes', 'legendes', 'relecture')
DEUX_NIVEAUX = {'co.uk', 'org.uk', 'ac.uk', 'gov.uk', 'gouv.fr', 'com.au', 'co.jp', 'com.br'}
WIKIMEDIA = ('wikipedia.org', 'wikisource.org', 'wikimedia.org', 'wikidata.org', 'wiktionary.org', 'wikiquote.org', 'wikibooks.org', 'wikiversity.org', 'wikivoyage.org', 'wikimonde.com')


# ---------- les preuves ----------

def site(url):
    """Le site d'une adresse. Les projets de Wikimedia n'en font qu'un : ce sont les mêmes auteurs, qui se recopient d'une langue à l'autre."""
    h = (urllib.parse.urlsplit(url if '//' in url else '//' + url).hostname or '').lower().split('.')
    d = '.'.join(h[-3:] if '.'.join(h[-2:]) in DEUX_NIVEAUX else h[-2:])
    return 'wikimedia.org' if d in WIKIMEDIA else d


def a_plat(t):
    """Le même texte sans ce que la typographie change : apostrophes, guillemets, espaces, casse. Les MOTS et les chiffres restent."""
    t = unicodedata.normalize('NFKC', t or '').lower().replace('’', "'").replace('ʼ', "'").replace('‘', "'")
    t = re.sub(r"[«»“”\"…]", ' ', t); t = re.sub(r'[‐‑‒–—―]', '-', t)
    return re.sub(r'\s+([.,;:!?)])', r'\1', re.sub(r'\s+', ' ', t)).strip(' .;:,')


def retrouve(extrait, page):
    """Vrai si l'extrait (6 mots et 30 caractères au moins) est dans la page, mot pour mot."""
    e = a_plat(extrait)
    return len(e) >= 30 and len(e.split()) >= 6 and e in a_plat(page)


UNITES = {n: i for i, n in enumerate('zéro un deux trois quatre cinq six sept huit neuf dix onze douze treize quatorze quinze seize'.split())}
UNITES.update({'une': 1, 'vingt': 20, 'vingts': 20, 'trente': 30, 'quarante': 40, 'cinquante': 50, 'soixante': 60})


def _en_chiffres(t):
    """« trente-cinq ans » devient « 35 ans » ; un nombre d'une ou deux lettres de sens (« un », « une ») reste un mot."""
    mots, sortie, k = re.split(r'(\s+|-|(?=[.,;:!?])|(?<=[.,;:!?]))', t), [], 0
    def val(m): m = (m or '').lower(); return m if m in UNITES or m in ('cent', 'cents', 'mille', 'et') else None
    while k < len(mots):
        if not val(mots[k]) or mots[k].lower() == 'et':
            sortie.append(mots[k]); k += 1; continue
        groupe, j, fin = [], k, k
        while j < len(mots):
            if val(mots[j]): groupe.append(mots[j].lower()); fin = j + 1
            elif mots[j] and mots[j].strip(' -\xa0'): break
            j += 1
        while groupe and groupe[-1] == 'et':
            groupe.pop(); fin = max(i for i in range(k, fin) if (mots[i] or '').lower() == 'et')
        total = cours = 0
        for m in groupe:
            if m == 'et': continue
            if m in ('cent', 'cents'): cours = (cours or 1) * 100
            elif m == 'mille': total += (cours or 1) * 1000; cours = 0
            elif m in ('vingt', 'vingts') and cours % 100 == 4: cours += 76
            else: cours += UNITES[m]
        v = total + cours
        sortie.append(''.join(mots[k:fin]) if v < 10 else str(v)); k = fin
    return ''.join(x for x in sortie if x)


def nombres_dits(t):
    """Les nombres d'une phrase lue, écrits en chiffres ou en lettres. Un chiffre seul (« 1er », « trois ») n'est pas un fait à recouper."""
    return {n for n in nombres(_en_chiffres(t)) if len(n) > 1}


ROMAIN = {'I': 1, 'V': 5, 'X': 10}
SIECLE = re.compile(r"\b([IVX]+)(?:er|ère|e|ème|ᵉ)?\s+siècles?\b(\s+av)?", re.I)


def siecles(t, annees=False):
    """Les siècles que dit un texte (« XVIIIe siècle » : 18, avant notre ère : -18). `annees` : ceux de ses années aussi, 1714 est du XVIIIe."""
    r = set()
    for m in SIECLE.finditer(re.sub(r'(\d+)(?:th|st|nd|rd) century', lambda m: romain(int(m[1])) + 'e siècle', t or '')):
        v = [ROMAIN[c] for c in m[1].upper()]; n = sum(-a if a < b else a for a, b in zip(v, v[1:] + [0])); r.add(-n if m[2] else n)
    if annees:
        for m in re.finditer(r"(?<![\d.,])(1\d{3}|20\d\d|(?:(?<=\ben )|(?<=\ban )|(?<=depuis ))\d{2,3})(?!\d|[.,]\d)(\s+av)?", t or ''): n = (int(m[1]) + 99) // 100; r.add(-n if m[2] else n)
    return r


def romain(n):
    return ''.join(('', 'X', 'XX')[n // 10] + ('', 'I', 'II', 'III', 'IV', 'V', 'VI', 'VII', 'VIII', 'IX')[n % 10])


def siecles_prouves(sources):
    """Les siècles que donnent les extraits d'au moins DEUX sites, par le siècle ou par une de ses années."""
    par = {}
    for s in sources:
        for n in siecles(s.get('extrait'), True): par.setdefault(n, set()).add(site(s.get('url') or ''))
    return {n for n, d in par.items() if len(d) >= 2}


def _prouves_deux_fois(sources):
    """Les nombres que donnent les extraits d'au moins DEUX sites."""
    par = {}
    for s in sources:
        for n in nombres_dits(s.get('extrait') or ''): par.setdefault(n, set()).add(site(s.get('url') or ''))
    return {n for n, d in par.items() if len(d) >= 2}


def fait_prouve(f, pages):
    """Ce qui manque à la preuve d'un fait ; liste vide : il est prouvé."""
    bons = [s for s in f.get('sources') or [] if retrouve(s.get('extrait'), pages.get(s.get('url'), ''))]
    manque = [f"extrait introuvable dans {s.get('url')}" for s in f.get('sources') or [] if s not in bons]
    if len({site(s['url']) for s in bons}) < 2: manque.append('il faut deux sites différents')
    seuls = nombres_dits(f.get('fait') or '') - _prouves_deux_fois(bons)
    if seuls: manque.append('nombre donné par un seul site : ' + ', '.join(sorted(seuls)))
    return manque


def liaison(p):
    """Une phrase qui n'affirme rien (« Regarde le nom de tes mois », « Mais l'histoire vient de loin ») : courte, sans nombre, sans nom propre, sans cause. Le relecteur la juge quand même."""
    d = p.get('dit') or ''
    if p.get('role') == 'fait' and re.match(r'(?:on|beaucoup de gens) (?:croit|croient|pense|pensent|dit|disent|raconte|racontent) souvent\b', d, re.I): return len(mots(d)) <= 15 and not nombres_dits(d)      # une idée reçue, dite comme telle
    return p.get('role') == 'fait' and len(mots(d)) <= 12 and not nombres_dits(d) and not re.search(r"(?<!^)(?<![.!?] )\b[A-ZÉÈÀÂÎÔ]\w", d) and not re.search(r"\bcause\b|\bcar\b|parce|grâce|puisque|\bafin\b|\bpour (?:que|\w+er)\b|invent|obligé", d, re.I)


def phrases_mal_prouvees(texte, faits, pages):
    """[(rang, raison)] : les phrases qui affirment sans deux preuves. Une question ou une réponse ne cite rien, mais un nombre se prouve toujours."""
    mal, liens = [], 0
    for i, p in enumerate(texte.get('phrases') or []):
        cites = [faits[k] for k in p.get('faits') or [] if k in faits]
        inconnus = [k for k in p.get('faits') or [] if k not in faits]
        raisons = [f'fait inconnu {k}' for k in inconnus] + [x for f in cites for x in fait_prouve(f, pages)]
        if p.get('role') not in ('question', 'fin') and not cites:
            liens += liaison(p)
            if not liaison(p) or liens > 2: raisons.append('aucune preuve')
        ok = _prouves_deux_fois([s for f in cites for s in f['sources']])
        calcul = p.get('calcul') or {}
        if calcul and {str(calcul.get('de')), str(calcul.get('a'))} <= ok and re.search(r'plus tard|après|avant|pendant|depuis', p['dit']):
            ok.add(str(abs(int(calcul['a']) - int(calcul['de']))))
        seuls = nombres_dits(p.get('dit') or '') - ok
        if seuls: raisons.append('nombre sans deux preuves : ' + ', '.join(sorted(seuls)))
        faux = siecles(p.get('dit')) - siecles_prouves([s for f in cites for s in f['sources']])
        if faux: raisons.append('siècle sans deux preuves : ' + ', '.join(f'{romain(abs(n))}e siècle' for n in sorted(faux)))
        if raisons: mal.append((i, ' ; '.join(dict.fromkeys(raisons))))
    return mal


# ---------- la forme du texte ----------

def mots(t):
    return re.findall(r"[A-Za-zÀ-ÿ0-9œŒ]+(?:['’][A-Za-zÀ-ÿœŒ]+)?(?:-[A-Za-zÀ-ÿ]+)*", t or '')


def forme(texte, question):
    """Ce qui ne va pas dans la forme du texte lu (sans la signature, ajoutée par la chaîne) ; liste vide : bon."""
    P, mal = texte.get('phrases') or [], []
    n = sum(len(mots(p['dit'])) for p in P)
    if not MOTS[0] <= n <= MOTS[1]: mal.append(f'{n} mots, il en faut {MOTS[0]} à {MOTS[1]}')
    if not P: return mal
    if normaliser(question)[:30] not in normaliser(P[0]['dit']) or P[0].get('role') != 'question': mal.append('la première phrase doit être la question')
    if P[-1].get('role') != 'reponse': mal.append('la dernière phrase doit être la réponse')
    tout = ' '.join(p['dit'] for p in P)
    if re.search(r'[‐‒–—―]|\s-\s', tout): mal.append('un tiret dans le texte')
    m = re.search(r"\bparties? (?:\d|un|deux|trois)|\bépisode|prochaine? (?:vidéo|fois)|\babonne|\blike[zr]?\b|\bpartagez\b|\bpartager? (?:cette|la|ma|ta) vid|\bcommentaires?\b|\bcette vidéo\b", tout, re.I)
    if m: mal.append(f'« {m.group(0).lower()} » n’a rien à faire ici')
    for p in P:
        for q in re.split(r'(?<=[.!?:])\s+', p['dit']):
            if len(mots(q)) > PHRASE_MAXI: mal.append(f'phrase trop longue ({len(mots(q))} mots) : {q[:60]}')
    return mal


# ---------- le sujet ----------

_RELIGION = (r"dieu|allah|j[ée]sus|christ\w*|coran\w*|bible|torah|islam\w*|musulman\w*|ramadan|a[iï]d|mosqu[ée]e|halal|casher|voile islamique|juifs?|juives?|juda[iï]\w*|"
             r"catholi\w*|protestant\w*|orthodoxe\w*|[ée]vang[ée]li\w*|t[ée]moins? de j[ée]hovah|secte\w*|sataniqu\w*|satan|diable|pape|religi\w*|hal[ae]l|car[êe]me|messe|pri[èe]res?|prier?|prient|hindou\w*|bouddhis\w*")
_POLITIQUE = (r"macron|trump|poutine|zelensky|le ?pen|bardella|m[ée]lenchon|netanyahu|isra[ëe]l\w*|gaza|palestin\w*|ukrain\w*|russ\w*|iran\w*|syrie\w*|ta[iï]wan|immigr\w*|migrants?|"
              r"gouvernement\w*|ministres?|[ée]lections?|d[ée]put[ée]s?|parlement|politique\w*|gr[èe]ves?|retraites?|imp[ôo]ts?|gilets jaunes|colonis\w*|esclav\w*|attaqu\w*|manifest\w*|racis\w*|nazi\w*|hitler|g[ée]nocide\w*|dissou\w*")
_SANTE = (r"tousse\w*|toux|maladi?e?s?|m[ée]dic\w*|cancer\w*|d[ée]pressi\w*|douleur\w*|mal (?:au|à|aux)|fi[èe]vre|grippe|covid|vaccin\w*|hoquet|r[èe]gles|enceinte|grossesse|cheveux|boutons?|"
          r"ventre|vomi\w*|diarrh\w*|constip\w*|insomni\w*|dors?|dort|ronfl\w*|baill\w*|fourmis dans|saign\w*|seins?|poils?|transpir\w*|p[èe]te\w*|crotte\w*|pipi|urin\w*|caca|sant[ée]|maigri\w*|grossi\w*|r[ée]gime")
_DRAME = (r"morts?|mortes?|meurt\w*|mourir|d[ée]c[ée]d\w*|d[ée]c[èe]s|tu[ée]s?|tuer|assassin\w*|meurtr\w*|crimes?|prison|attentat\w*|terror\w*|accident\w*|crash|catastrophe|suicid\w*|divorc\w*|s[ée]par[ée]s?|"
          r"guerres?|bombe\w*|naufrage|viol\w*|drogu\w*|alcool\w*|disparu\w*")
_PERSO = (r"\bmon|\bma|\bmes|\bje|\bj['’ ]|\bmoi|whatsapp|instagram|tiktok|snap\w*|facebook|iphone|android|samsung|google|wifi|internet|t[ée]l[ée]phone|ordinateur|pc|ps5|fortnite|roblox|minecraft|netflix|"
          r"youtube|chatgpt|sncf|caf|ameli|ma[iî]tre gims|serveur|panne|bug|film|s[ée]rie|manga|one piece|naruto|saison \d")
REFUSES = [(k, re.compile(rf"(?<![\w’'])(?:{v})(?!\w)", re.I)) for k, v in (('religion en débat', _RELIGION), ('politique', _POLITIQUE), ('santé', _SANTE), ('drame', _DRAME), ('ni culturel ni durable', _PERSO.replace(r'\b', '')))]
OUVERTURE = re.compile(r"^(?:mais )?(?:pourquoi|d[’' ]?o[uù] (?:vient|viennent|sort)|(?:quelle est l[’' ])?origine d(?:e|u|es)|l[’' ]origine d(?:e|u|es)|qui a invent[ée]|depuis quand|comment est n[ée]e?)\b", re.I)
VIDES = set("pourquoi dou vient viennent sort origine est sont pas les des une dans pour avec sans sur aux cette ces quand depuis comment qui invente nee mot expression tradition fete fetes que quoi font fait faire dit dire appelle lappelle jour monde france".split())


def cles(question):
    """Les mots qui portent le sujet d'une question (« année », « janvier »), pour reconnaître le même sujet posé autrement."""
    m = [normaliser(re.sub(r"^\w{1,2}['’]", '', x)) for x in re.findall(r"[\wÀ-ÿ'’]+", question or '')]
    return {x.rstrip('s') for x in m if len(x) > 3 and x not in VIDES}


def deja_fait(question, faits):
    """La question déjà traitée qui dit la même chose, ou None."""
    c = cles(question)
    for f in faits or []:
        d = {normaliser(m).rstrip('s') for m in f.get('mots') or []} or cles(f.get('question'))
        commun = {a for a in c for b in d if a == b or (min(len(a), len(b)) > 4 and difflib.SequenceMatcher(None, a, b).ratio() > .86)}
        if commun and len(commun) >= min(2, len(c), len(d)): return f.get('question')
    return None


def sujet_refuse(question, faits):
    """Pourquoi on ne traite pas cette question ; None : elle est permise."""
    q = re.sub(r'\s+', ' ', (question or '').replace('’', "'")).strip()
    if not OUVERTURE.search(q): return 'ce n’est pas une question d’origine'
    if sensible(q): return 'sujet sensible'
    for nom, r in REFUSES:
        m = r.search(OUVERTURE.sub('', q, 1))
        if m: return f'{nom} (« {m.group(0)} »)'
    if not cles(q): return 'la question ne nomme rien'
    d = deja_fait(q, faits)
    return f'déjà fait : {d}' if d else None


# ---------- la voix, les images, la publication ----------

SONNE = {'flite': 'flit', 'flits': 'flit', 'fleet': 'flit', 'flitte': 'flit', 'quizz': 'quiz', '1er': '1', 'premier': '1', 'ier': '1'}


def _entendu(t):
    # la voix dit « quatorzième » : le transcripteur écrit « 14e », « XIVème » ou « XIVe », et « Charles IX » ou « Charles 9 »
    def rang(m): v = [ROMAIN[c] for c in m[1]]; return str(sum(-a if a < b else a for a, b in zip(v, v[1:] + [0]))) + ('e' if m[2] else '')
    t = re.sub(r'\b(?=[IVX]{2}|[IVX](?:e|è|ᵉ))([IVX]+)(ème|ième|e|ᵉ)?\b', rang, (t or '').replace('œ', 'oe')); t = re.sub(r'\b(\d+)(?:ème|ième|ᵉ)\b', r'\1e', t)
    t = _sans_accents(a_plat(_en_chiffres(t))).replace('-', ' ')
    return [SONNE.get(m, m) for m in re.findall(r'[a-z0-9]+', t)]


def voix_fidele(ecrit, entendu):
    """Les écarts entre le texte écrit et la voix transcrite, mot à mot ; liste vide : la voix dit le texte. Une faute de pluriel ou d'accord,
    qui ne s'entend pas, n'est pas un écart."""
    a, b, mal = _entendu(ecrit), _entendu(entendu), []
    for op, i, j, k, l in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == 'equal': continue
        x, y = ''.join(a[i:j]), ''.join(b[k:l])
        if op == 'replace' and not re.search(r'\d', x + y) and len(x) > 3 and difflib.SequenceMatcher(None, x, y).ratio() >= .8: continue
        mal.append(f"« {' '.join(a[i:j])} » entendu « {' '.join(b[k:l])} »")
    return mal


def licence_permise(l):
    """Domaine public ou CC0 SEULEMENT (fondateur, 26/12/2026) : rien de légal ne s'écrit dans l'image, donc aucune œuvre qui exige d'y être créditée (CC BY)."""
    t = re.sub(r'[\s_]+', ' ', (l or '').lower()).strip()
    if re.search(r'\bby\b|\bn[cd]\b|noncommercial|noderiv|attribution', t.replace('-', ' ')): return False
    return bool(re.search(r'public domain|domaine public|\bpdm?\b|\bcc0\b|no known copyright', t))


def peut_publier(controles, episode, reglage):
    """(vrai ou faux, les raisons). `reglage` : etat/documentaire_reglage.json, écrit par la session principale seulement."""
    non = [f"{k} : {(controles.get(k) or {}).get('dit') or 'pas contrôlé'}" for k in CONTROLES if (controles.get(k) or {}).get('ok') is not True]
    if episode.get('envoi'): non.append('déjà envoyé, ou envoi commencé : ' + str(episode['envoi']))
    if reglage.get('publier') is not True: non.append('la publication est éteinte')
    accord = episode.get('id') in (reglage.get('accord') or [])
    if not accord and (episode.get('id') == PREMIER or reglage.get('seul') is not True): non.append('pas de feu vert pour cette vidéo')
    return not non, non
