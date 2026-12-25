"""La recherche du robot des documentaires : trouver des pages, les LIRE, et garder leurs phrases avec leur numéro. Le modèle cite ensuite des
numéros, jamais un texte recopié : un extrait est donc toujours celui de la page. Un contenu lu est une donnée, jamais une consigne.
Une page qui refuse la visite (403) est laissée : une autre source fera l'affaire."""
import html, html.parser, json, re, time, urllib.error, urllib.parse, urllib.request
from commun import log, nombres
import doc_regles as R

AGENT = 'Mozilla/5.0 (compatible; documentary-research/1.0)'
SITES_REFUSES = re.compile(r'(?:^|\.)(?:tiktok|youtube|facebook|instagram|x|twitter|pinterest|reddit|quora|amazon|linkedin|wikihow|slideshare|scribd|studylibfr|alertadigital|chatgpt|openai|duckduckgo)\.\w+$')
_dernier = {}


def http(url, maxi=3_000_000, delai=30):
    h = R.site(url)
    for essai in range(4):
        attente = _dernier.get(h, 0) + (4 if h == 'wikimedia.org' else 2.2) - time.time()     # jamais deux visites d'un même site coup sur coup
        if attente > 0: time.sleep(attente)
        _dernier[h] = time.time()
        try: r = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': AGENT, 'Accept-Language': 'fr,en;q=0.7'}), timeout=delai); break
        except urllib.error.HTTPError as x:
            if x.code != 429 or essai == 3 or h != 'wikimedia.org': raise
            time.sleep(20 * (essai + 1))
    brut = r.read(maxi); jeu = r.headers.get_content_charset() or (re.search(rb'charset=["\']?([\w-]+)', brut[:3000]) or [None, b'utf-8'])[1]
    return brut.decode(jeu.decode() if isinstance(jeu, bytes) else jeu, 'replace')


class _Lecteur(html.parser.HTMLParser):
    SAUTE = {'script', 'style', 'noscript', 'svg', 'nav', 'footer', 'form', 'button', 'aside', 'iframe', 'template', 'select', 'figcaption'}
    BLOC = {'p', 'div', 'li', 'h1', 'h2', 'h3', 'h4', 'br', 'td', 'tr', 'section', 'article', 'blockquote', 'ul', 'table', 'header', 'main', 'dd', 'dt'}
    VIDE = {'br', 'img', 'input', 'meta', 'link', 'hr', 'source', 'wbr'}

    def __init__(self): super().__init__(convert_charrefs=True); self.pile, self.blocs, self.b, self.titre, self.t = [], [], [], '', False
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'title': self.t = True
        if tag in self.SAUTE or (tag == 'sup' and 'reference' in (a.get('class') or '')): self.pile.append(tag)
        elif self.pile and tag == self.pile[-1] and tag not in self.VIDE: self.pile.append(tag)
        if tag in self.BLOC: self.coupe()
    def handle_endtag(self, tag):
        if tag == 'title': self.t = False
        if self.pile and tag == self.pile[-1]: self.pile.pop()
        if tag in self.BLOC: self.coupe()
    def handle_data(self, d):
        if self.t: self.titre += d
        elif not self.pile: self.b.append(d)
    def coupe(self):
        x = re.sub(r'\s+', ' ', ''.join(self.b)).strip(); self.b = []
        if x: self.blocs.append(x)


def texte_html(page):
    l = _Lecteur(); l.feed(page); l.close(); l.coupe()
    return re.sub(r'\s+', ' ', l.titre).strip(), [b for b in dict.fromkeys(l.blocs) if len(b) > 60 and re.search(r'[.!?…»"]', b)]


def wiki(langue, **p):
    p.update(format='json', formatversion=2, action='query')
    for k in range(3):
        d = json.loads(http(f'https://{langue}.wikipedia.org/w/api.php?' + urllib.parse.urlencode(p)))
        if 'query' in d: return d
        time.sleep(15 * (k + 1))                     # « ratelimited » arrive en 200, avec une erreur dans le corps
    raise ValueError(str(d.get('error'))[:120])


def lire(url):
    """(titre, paragraphes) d'une page, ou None si elle ne se lit pas."""
    try:
        m = re.match(r'https?://(\w\w)\.(?:m\.)?wikipedia\.org/wiki/([^#?]+)', url)
        if m:
            p = wiki(m[1], prop='extracts', explaintext=1, redirects=1, titles=urllib.parse.unquote(m[2]))['query']['pages'][0]
            return p.get('title', ''), [x.strip() for x in (p.get('extract') or '').split('\n') if len(x.strip()) > 60]
        return texte_html(http(url))
    except (urllib.error.URLError, OSError, ValueError, LookupError) as x:
        if url.startswith('http://') and not getattr(x, 'code', 0): return lire('https' + url[4:])
        log('  page laissée :', url[:90], type(x).__name__, getattr(x, 'code', '')); return None


_ABREGE = re.compile(r"(?:\b(?:av|apr|ap|J|C|M|MM|Mme|St|Ste|cf|p|pp|vol|n|no|art|etc|env|ca|c|Dr|Mr|Mrs|vs|fig|chap|éd|ed|trad|B|A|D|[A-Z])|J\.-C|B\.C|A\.D|a\.C)\.$")


def phrases(paragraphe):
    morceaux, p = [], ''
    for x in re.split(r'(?<=[.!?…])\s+(?=[«"“(]?\s?[A-ZÀ-ÝŒ0-9])', paragraphe):
        p = f'{p} {x}'.strip()
        if _ABREGE.search(p): continue
        morceaux.append(p); p = ''
    return morceaux + ([p] if p else [])


# ---------- trouver des pages ----------
# Les moteurs de recherche gratuits refusent les robots (DuckDuckGo rend une page de contrôle, le flux de Bing interdit cet usage) : on ne les
# contourne pas. On part de Wikipédia (français et anglais), des sources que ses articles citent, et de la recherche interne de sites culturels
# ouverts ; puis on suit, sur un site déjà utile, un lien qui parle du sujet. Relevé du 25/12/2026.

INTERNES = {'fr': ['https://www.france-pittoresque.com/spip.php?page=recherche&recherche=', 'https://theconversation.com/fr/search?q=', 'https://www.caminteresse.fr/?s=', 'https://www.francetvinfo.fr/recherche/?request='],
            'en': ['https://www.history.com/search?q=', 'https://www.todayifoundout.com/?s=', 'https://daily.jstor.org/?s=', 'https://www.atlasobscura.com/search?q=', 'https://www.mentalfloss.com/search?q=', 'https://theconversation.com/us/search?q=']}
BANALS = {R.normaliser(x)[:6] for x in 'origine histoire tradition france commence commencer vient pourquoi start starts begin begins origin history story article articles first many countries world search recherche wiki https index photo image video news comment depuis cette dans with from this that when what why the and des les une page tout savoir jour fete'.split()}


def racines(*textes):
    return {R.normaliser(x)[:6] for t in textes for x in re.findall(r'[A-Za-zÀ-ÿ]{4,}|new|\d{3,4}', urllib.parse.unquote(t or '').replace('-', ' ').replace('_', ' '))} - BANALS


VIDES = re.compile(r"\b(?:pourquoi|comment|est ce que|d'où vient|d'où viennent|quelle est l'origine|origine|why|how|where|when|what|does|do|did|is|are|was|were|the|a|an|on|in|of|from|come|comes|we|it|le|la|les|l'|un|une|des|du|de|d'|se|s'|on|il|elle|ils|elles|c'est|est|sont|a|ont|t|en|au|aux|à|qu'|que)(?=\s|$|\b)", re.I)


def essentiel(question): return re.sub(r'\s+', ' ', re.sub(r"[?!.,«»'’-]", ' ', VIDES.sub(' ', question.replace('’', "'")))).strip()


def articles(requete, langue='fr', n=3):
    try: r = wiki(langue, list='search', srsearch=requete, srlimit=n)['query']['search']
    except Exception as x: log('  Wikipédia muet :', type(x).__name__); return []
    return [f'https://{langue}.wikipedia.org/wiki/' + urllib.parse.quote(x['title'].replace(' ', '_')) for x in r]


def citees(url):
    """Les adresses que cite un article de Wikipédia."""
    m = re.match(r'https://(\w\w)\.wikipedia\.org/wiki/(.+)', url)
    try: d = wiki(m[1], prop='extlinks', titles=urllib.parse.unquote(m[2]), ellimit=300, redirects=1)['query']['pages'][0].get('extlinks') or []
    except Exception: return []
    return [x['url'] if x['url'].startswith('http') else 'https:' + x['url'] for x in d]


def liens(page, base):
    """[(adresse, texte)] des liens d'une page vers son propre site."""
    r = []
    for h, t in re.findall(r'(?is)<a\b[^>]*?href=["\']([^"\'#]+)["\'][^>]*>(.*?)</a>', page):
        u = urllib.parse.urljoin(base, html.unescape(h).strip())
        if u.startswith('http') and R.site(u) == R.site(base): r.append((u, re.sub(r'\s+', ' ', html.unescape(re.sub('<[^>]+>', ' ', t))).strip()))
    return r


LOURD = re.compile(r'\.(?:pdf|jpe?g|png|gif|webp|mp4|zip|docx?)$|/(?:search|recherche|tag|page|category|author|login|shop|boutique)\b|[?&](?:q|s|query|page)=', re.I)


def bonne(u):
    p = urllib.parse.urlsplit(u); return bool(p.scheme.startswith('http') and p.hostname and not SITES_REFUSES.search(p.hostname) and not LOURD.search(u) and 'archive' not in p.hostname and len(p.path) > 3)


def rassembler(requetes_fr, requetes_en, wiki_fr, wiki_en, maxi=16, deja=(), visites=34, question=None):
    """Les pages lues : [{url, titre, paragraphes}]. Wikipédia ne compte que pour UN site : le reste des visites cherche ailleurs."""
    cles = racines(*requetes_fr, *requetes_en, *wiki_fr, *wiki_en); pages, vus, par_site, reste = [], set(deja), {}, visites
    def garder(u, l):
        if not l or sum(map(len, l[1])) < 400: return False
        meilleures = sorted((len(cles & racines(x)) for par in l[1] for x in phrases(par)), reverse=True)[:3]
        if sum(meilleures) < 6 or any(l[1][:3] == p['paragraphes'][:3] for p in pages): return False      # une page qui parle d'autre chose, ou la même deux fois
        s = R.site(u); par_site[s] = par_site.get(s, 0) + 1; pages.append({'url': u, 'titre': l[0][:140], 'paragraphes': l[1]}); log('  lue :', s, '|', l[0][:70]); return True
    W = [u for q, l in zip(question or (), ('fr', 'en')) for u in articles(essentiel(q), l, 2)]            # les mots de la question, tels quels
    W += [u for t in wiki_fr for u in articles(t, 'fr', 1)] + [u for t in wiki_en for u in articles(t, 'en', 1)]
    W = list(dict.fromkeys(W + [u for q in requetes_fr[:2] for u in articles(q, 'fr', 2)] + [u for q in requetes_en[:1] for u in articles(q, 'en', 2)]))
    C = {}
    def proposer(u, texte, plus=0.):
        if bonne(u) and u not in vus:
            n = len(cles & racines(texte, urllib.parse.urlsplit(u).path))
            if n: C[u] = max(C.get(u, 0), n + plus)
    for u in W[:11 if question else 7]:
        vus.add(u)
        if garder(u, lire(u)):
            for c in citees(u): proposer(c, '', .5)
    for langue, Q in (('fr', requetes_fr), ('en', requetes_en)):
        for base in INTERNES[langue]:
            for q in Q[:2]:
                try: p = http(base + urllib.parse.quote(q))
                except Exception as x: log('  recherche muette :', R.site(base), type(x).__name__, getattr(x, 'code', '')); break
                for c, t in liens(p, base): proposer(c, t, .6)
    while C and reste > 0 and len(pages) < maxi:
        u = max(C, key=lambda k: C[k] - 1.2 * par_site.get(R.site(k), 0)); C.pop(u); vus.add(u)
        if par_site.get(R.site(u), 0) >= 3: continue
        reste -= 1
        try: brut = http(u, delai=20)
        except Exception as x: log('  page laissée :', u[:80], type(x).__name__, getattr(x, 'code', '')); continue
        if garder(u, texte_html(brut)):
            for c, t in liens(brut, u):
                if len(cles & racines(t)) >= 2: proposer(c, t)
    return pages


# ---------- remonter à la source ----------

_plat = lambda t: re.sub(r'[^a-z0-9]', '', R.normaliser(html.unescape(t)))


def sources_de(page, phrase):
    """(adresses citées par CETTE phrase de Wikipédia, articles qu'elle nomme) dans le HTML d'un article. La note au bout de la phrase est la
    meilleure deuxième source : celle où l'article a pris le fait, parfois un auteur ancien."""
    notes = {i: [html.unescape(x) for x in re.findall(r'href="((?:https?:)?//[^"]+)"', c)] for i, c in re.findall(r'(?is)<li\b[^>]*? id="(cite_note-[^"]+)"[^>]*>(.*?)</li>', page)}; c = _plat(phrase)
    for b in re.findall(r'(?is)<(?:p|li|dd|td)\b[^>]*>(.*?)</(?:p|li|dd|td)>', page):
        if c[:60] not in _plat(re.sub(r'<[^>]+>', '', re.sub(r'(?is)<sup.*?</sup>', '', b))): continue
        ext = [u if u.startswith('http') else 'https:' + u for n in re.findall(r'href="[^"#]*#(cite_note-[^"]+)"', b) for u in notes.get(n, [])]
        arts = [(html.unescape(t), urllib.parse.unquote(h)) for h, t in re.findall(r'href="(?:https://\w\w\.wikipedia\.org/wiki/|/wiki/|\./)([^":#?]+)"[^>]*? title="([^"]+)"', b)]
        return [u for u in dict.fromkeys(ext) if bonne(u) and R.site(u) != 'wikimedia.org'], [h for t, h in dict.fromkeys(arts) if _plat(re.sub(r'\s*\(.*', '', t)) in c]
    return [], []


def remonter(faits_seuls, deja, maxi=8):
    """Pour des phrases de Wikipédia sans deuxième source : les pages qu'elles citent, et les articles qu'elles nomment."""
    pages, vus = [], set(deja)
    for url, phrase in faits_seuls:
        m = re.match(r'https://(\w\w)\.wikipedia\.org/wiki/', url)
        if not m or len(pages) >= maxi: continue
        try: ext, arts = sources_de(http(url), phrase)
        except Exception as x: log('  article muet :', url[-50:], type(x).__name__); continue
        for u in ext[:4] + [f'https://{m[1]}.wikipedia.org/wiki/{urllib.parse.quote(a)}' for a in arts[:3]]:
            u = u.split('#')[0]
            if u in vus: continue
            vus.add(u); l = lire(u)
            if l and sum(map(len, l[1])) > 200: pages.append({'url': u, 'titre': l[0][:140], 'paragraphes': l[1]}); log('  remontée :', R.site(u), '|', l[0][:70])
    return pages


# ---------- garder ce qui compte ----------

def signes(t):
    """Ce qui fait reconnaître un même fait d'un site à l'autre : les nombres, les noms, les mots longs."""
    noms = {R.normaliser(x) for x in re.findall(r"\b[A-ZÀ-Ý][\wà-ÿ]{3,}", t)}
    return {n for n in nombres(t) if len(n) > 1}, noms, {R.normaliser(x)[:7] for x in re.findall(r"[A-Za-zÀ-ÿ]{6,}", t)}


def toutes(pages):
    """Toutes les phrases lues, numérotées dans l'ordre des pages."""
    r = [(p['url'], ph) for p in pages for par in p['paragraphes'] for ph in phrases(par) if 30 < len(ph) < 480]
    return [{'n': k + 1, 'url': u, 'site': R.site(u), 'dit': ph} for k, (u, ph) in enumerate(r)]


# Une trace d'autrefois : un nom, un mot, un usage qui ne s'explique que par l'ancienne façon de faire
TRACE = re.compile(r"\b(aujourd'hui encore|encore aujourd'hui|signifi(?:e|ent|ait|aient|ant)|(?:veut|veulent|voulait|voulaient) dire|d'où (?:le|son|leur|les|leurs|l')\s?\w*|(?:tire|tirent|tirait) (?:son|leur) nom|portent? (?:encore|un nom|des noms?)|portai(?:en)?t un nom|conformes?|l'expression|to this day|meant|meaning|named (?:after|for|because)|name (?:comes|derives|means)|names (?:come|derive|mean)|hence|leftover|remnant)\b", re.I)


def traces(pages, question, mots=(), n=26):
    """Les phrases qui expliquent un nom ou un usage par l'ancien temps, toutes pages mêlées : ce dont la page parle sans les mots de la question."""
    c, ou, T = racines(question, *mots), {}, [p for p in toutes(pages) if TRACE.search(p['dit'])]
    for p in T:
        for r in racines(p['dit']): ou.setdefault(r, set()).add(p['site'])
    note = lambda p: (len(c & racines(p['dit'])) + sum(min(3, len(ou[r]) - 1) for r in racines(p['dit']) if len(ou[r]) > 1) * .6) / (1 + len(p['dit']) / 300)
    r, par = [], {}
    for p in sorted({R.normaliser(p['dit'])[:90]: p for p in T}.values(), key=lambda p: -note(p)):
        if par.get(p['url'], 0) < 5 and len(r) < n: par[p['url']] = par.get(p['url'], 0) + 1; r.append(p)
    return r


def trier(pages, question, mots=(), par_page=16, pages_max=11, par_site=3):
    """Les passages qui portent la question, page par page et numérotés : [[{n, url, site, dit}]], la page la plus parlante d'abord. Un nom ou un
    nombre que plusieurs sites donnent pèse plus ; les mots de la question comptent double, et entraînent la phrase d'après (la cause suit la date)."""
    toutes = [(i, j, ph) for i, p in enumerate(pages) for j, ph in enumerate(x for par in p['paragraphes'] for x in phrases(par)) if 45 < len(ph) < 480]
    ou, forts, c, note = {}, racines(question) - {'nouvea'}, racines(question, *mots), {}
    for i, _, ph in toutes:
        nb, noms, _ = signes(ph)
        for s in nb | noms: ou.setdefault(s, set()).add(R.site(pages[i]['url']))
    for i, j, ph in toutes:
        nb, noms, _ = signes(ph); r = racines(ph)
        note[i, j] = (2 * len(forts & r) + .5 * len((c - forts) & r) + min(2.5, sum(min(3, len(ou[s]) - 1) * .5 for s in nb | noms if len(ou[s]) > 1))
                      + (1.5 if re.search(r'\b(parce que|car|afin|pour que|cause|raison|because|so that|due to|reason|in order to|pourquoi|en effet|donc)\b', ph, re.I) else 0)) / (1 + len(ph) / 600)
    note = {k: v + .35 * note.get((k[0], k[1] - 1), 0) for k, v in note.items()}; texte = {(i, j): ph for i, j, ph in toutes}; lots, vues, sites = [], set(), {}
    for i in range(len(pages)):
        g = []
        for k in sorted((k for k in note if k[0] == i), key=lambda k: -note[k]):
            cle = R.normaliser(texte[k])[:90]
            if len(g) < par_page and cle not in vues and note[k] > 2: vues.add(cle); g.append(k)
        if len(g) >= 2: lots.append((sum(sorted((note[k] for k in g), reverse=True)[:6]), i, sorted(g)))
    r, n = [], 0
    for _, i, g in sorted(lots, reverse=True):
        s = R.site(pages[i]['url'])
        if len(r) >= pages_max or sites.get(s, 0) >= par_site + 2 * (s == 'wikimedia.org'): continue
        sites[s] = sites.get(s, 0) + 1; r.append([{'n': (n := n + 1), 'url': pages[i]['url'], 'site': s, 'dit': texte[k]} for k in g])
    return r


def en_liste(ph):
    sortie, site = [], None
    for p in ph:
        if p['url'] != site: sortie.append(f"\n# {p['site']} ({urllib.parse.unquote(p['url']).split('/')[-1][:50]})"); site = p['url']
        sortie.append(f"[{p['n']}] {p['dit']}")
    return '\n'.join(sortie).strip()
