"""Les actus du jour : flux gratuits (aucune clé, Brave n'est plus gratuit), choix et rédaction par Gemma 3 (Cloudflare Workers AI),
puis recoupement EN CODE de chaque nombre sur deux sources au moins. Un fait non recoupé sort, une actu sans deux sources sort."""
import concurrent.futures as cf, datetime, email.utils, html, json, os, re
import xml.etree.ElementTree as ET
import performance as P
from commun import ETAT, aujourdhui, GENERIQUES, accentuer, ia, majuscules, noms_propres, refuse, sensible, sujets_publies, http, log, morceaux_titre, normaliser, sans_tirets, en_texte, verifier_chiffres, historique, date_longue

FLUX = {
    'franceinfo': ['https://www.francetvinfo.fr/culture.rss', 'https://www.francetvinfo.fr/sciences.rss', 'https://www.francetvinfo.fr/sports.rss',
                   'https://www.francetvinfo.fr/titres.rss'],
    'Le Monde': ['https://www.lemonde.fr/sciences/rss_full.xml', 'https://www.lemonde.fr/culture/rss_full.xml', 'https://www.lemonde.fr/planete/rss_full.xml'],
    'Le Figaro': ['https://www.lefigaro.fr/rss/figaro_sciences.xml', 'https://www.lefigaro.fr/rss/figaro_culture.xml'],
    '20 Minutes': ['https://www.20minutes.fr/feeds/rss-sciences.xml', 'https://www.20minutes.fr/feeds/rss-culture.xml'],
    'Sciences et Avenir': ['https://www.sciencesetavenir.fr/rss.xml'],
    'Futura': ['https://www.futura-sciences.com/rss/actualites.xml'],
    'Numerama': ['https://www.numerama.com/feed/'],
    'Connaissance des Arts': ['https://www.connaissancedesarts.com/feed/'],
    'Beaux Arts': ['https://www.beauxarts.com/feed/'],
    'Libération': ['https://www.liberation.fr/arc/outboundfeeds/rss/category/culture/'],
    'Ouest France': ['https://www.ouest-france.fr/rss/une'],
    'AlloCiné': ['https://www.allocine.fr/rss/news.xml'],
    'actu.fr': ['https://actu.fr/rss.xml'],
    'RFI': ['https://www.rfi.fr/fr/rss'],
    "L'Équipe": ['https://dwh.lequipe.fr/api/edito/rss?path=/'],
    'Positivr': ['https://positivr.fr/feed/'],
    'La Dépêche': ['https://www.ladepeche.fr/rss.xml'],
    'HuffPost': ['https://www.huffingtonpost.fr/feeds/index.xml'],
    'ICI': ['https://www.francebleu.fr/rss/infos.xml'],
    'Le Dauphiné': ['https://www.ledauphine.com/rss'],
}
A = '{http://www.w3.org/2005/Atom}'


def _texte(x):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', x or ''))).strip()


def _lire_flux(source, url):
    try:
        racine = ET.fromstring(http(url, delai=25))
    except Exception as e:
        log('flux illisible', source, url, type(e).__name__)
        return []
    sortie = []
    for it in racine.findall('.//item') + racine.findall(f'.//{A}entry'):
        titre = _texte(it.findtext('title') or it.findtext(f'{A}title'))
        lien = (it.findtext('link') or '').strip() or (it.find(f'{A}link').get('href') if it.find(f'{A}link') is not None else '')
        date = it.findtext('pubDate') or it.findtext(f'{A}updated') or it.findtext(f'{A}published') or ''
        try:
            quand = email.utils.parsedate_to_datetime(date) if ',' in date else datetime.datetime.fromisoformat(date.replace('Z', '+00:00'))
        except Exception:
            quand = None
        resume = _texte(it.findtext('description') or it.findtext(f'{A}summary'))[:300]
        if titre and lien:
            sortie.append({'source': source, 'titre': titre, 'lien': lien, 'quand': quand, 'resume': resume})
    return sortie


def collecter(heures=40):
    taches = [(s, u) for s, us in FLUX.items() for u in us]
    with cf.ThreadPoolExecutor(12) as ex:
        tous = [x for l in ex.map(lambda t: _lire_flux(*t), taches) for x in l]
    limite = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=heures)
    vus, items = set(), []
    for x in tous:
        q = x['quand']
        if q is None or (q.tzinfo and q < limite):
            continue
        if x['lien'] in vus:
            continue
        vus.add(x['lien'])
        items.append(x)
    for k, x in enumerate(items):
        x['id'] = k
    log(len(items), 'articles des dernières', heures, 'heures, dans', len({x['source'] for x in items}), 'sources')
    return items


DATE_PAGE = re.compile(r'(?:article:published_time"\s+content|itemprop="datePublished"\s+content)="([^"]+)"|"datePublished"\s*:\s*"([^"]+)"', re.I)
VIEUX_JOURS = 7     # un article publié il y a plus de 7 jours n'est pas l'info du jour, même revenu dans un flux (18/12/2026)
DATES_PAGES = {}    # lien → date de publication lue sur la page (None si la page n'en dit rien)


def date_de_page(brut):
    """La date de publication écrite dans la page (balise article:published_time, ou datePublished du JSON LD), sinon None."""
    for m in DATE_PAGE.finditer(brut or ''):
        try:
            q = datetime.datetime.fromisoformat((m.group(1) or m.group(2)).strip().replace('Z', '+00:00'))
        except ValueError:
            continue
        return q if q.tzinfo else q.replace(tzinfo=datetime.timezone.utc)
    return None


def lire_article(url):
    try:
        brut = http(url, delai=25).decode('utf-8', 'ignore')
    except Exception:
        return ''
    DATES_PAGES[url] = date_de_page(brut)
    brut = re.sub(r'(?is)<(script|style|nav|footer|header|aside)[^>]*>.*?</\1>', ' ', brut)
    paras = [_texte(p) for p in re.findall(r'(?is)<p[^>]*>(.*?)</p>', brut)]
    paras = [p for p in paras if len(p) > 60 and 'cookie' not in p.lower()]
    return ' '.join(paras)[:7000]


CONSIGNES = """Tu es le rédacteur en chef de Flit, un compte TikTok et Instagram qui publie chaque matin « l'info culture positive du jour »,
dans l'esprit de Le Média Positif. Le lecteur doit APPRENDRE quelque chose (culture, sciences, patrimoine, histoire, nature, espace,
sport, cinéma, musique, records, découvertes), et finir de bonne humeur.
Refuse : politique, faits divers, drame, mort, maladie annoncée comme menace, guerre, crime, procès, polémique, rivalité ou querelle entre
pays (un patrimoine que deux pays revendiquent), publicité pour un produit,
promotion commerciale, pur divertissement people, sujet déjà traité ces derniers jours.
Refuse aussi tout nom ou mot qui a un sens sexuel, grivois ou vulgaire, même dans une autre langue ou en argot, même s'il est le vrai nom d'un lieu (le déversoir « Glory Hole » du lac Berryessa a été refusé le 07/12), ainsi que drogue et suicide.
Style : français correct, avec tous les accents. Jamais de question à inversion qui demande un trait d'union (« connais-tu ») : écris
« Tu connais… ? ». Aucun jugement ni superlatif que les articles ne donnent pas (« avec talent », « incroyable », « magnifique »).
Une reformulation ne change jamais le sens d'un fait (un film de fiction n'est pas un film d'animation, une annonce n'est pas une sortie)."""


def verifier_faits(textes, articles):
    """Relecture par le modèle, en plus du recoupement des chiffres en code : chaque affirmation de `textes` ({clé: texte}) est comparée
    aux articles. Rend {clé: [problèmes]} pour les textes qui affirment une chose absente des articles ou qui la déforment."""
    d = ia(f"""Tu es correcteur et vérificateur de faits. Pour chaque texte ci dessous, compare CHAQUE affirmation aux articles fournis.
Signale SEULEMENT ce qui est FAUX : un fait absent des articles ou contredit par eux, un fait déformé ou exagéré (sens changé, chiffre,
date, lieu, nom, « premier » abusif), un jugement de valeur que les articles ne donnent pas. Ne signale JAMAIS une omission (une date sans
année, un détail en moins), le style, la ponctuation, une question au lecteur ni une simplification fidèle. Une formulation équivalente
ou arrondie (« près de 20 ans » écrit « vingt ans », « 555 jours » écrit « un an et demi »), un accent ou une graphie différente d'un nom
ne sont PAS des erreurs. Dans le doute, ne signale rien.

Textes : {json.dumps(textes, ensure_ascii=False, indent=1)}

Articles :
{articles}

Pour chaque passage relevé, relis les articles une seconde fois puis donne ton verdict : « faux » si le passage est vraiment absent des
articles ou contredit par eux, « exact » si, à la relecture, il est conforme (il sera alors ignoré).

JSON : {{"problemes": [{{"cle": "clé du texte", "affirmation": "le passage fautif", "pourquoi": "ce que disent les articles",
"verdict": "faux ou exact"}}]}}""", temperature=0.1, cle_liste='problemes')
    sortie = {}
    for x in d.get('problemes') or []:
        if not isinstance(x, dict) or str(x.get('verdict', 'faux')).strip().lower() != 'faux':
            continue
        # le modèle gratuit signale parfois un passage en concluant lui même qu'il est juste (essai du 06/12 : « Il n'y a pas d'erreur
        # factuelle ici ») : un tel signalement ne fait pas sortir l'actu
        if re.search(r"pas d.erreur|est (?:donc )?(?:bien )?(?:correct|exact|conforme)e?|ce qui est (?:correct|exact|conforme)|aucune erreur",
                     str(x.get('pourquoi', '')), re.I):
            continue
        if str(x.get('cle')) in {str(k) for k in textes}:
            sortie.setdefault(str(x['cle']), []).append(f"{x.get('affirmation', '')} : {x.get('pourquoi', '')}")
    return arbitrer(sortie, articles) if sortie else sortie


def arbitrer(problemes, articles):
    """Second regard sur chaque passage signalé, avec une seule question. Le correcteur gratuit signale des équivalences (« le plus
    ancien du pays » pour « le plus ancien de France ») et des précisions en moins (essais du 06/12) : la phrase sortait de la vidéo, qui
    finissait trop courte. Un passage n'est gardé fautif que s'il CONTREDIT les articles ou affirme un fait qu'ils ne contiennent pas."""
    liste = [{'n': k, 'cle': c, 'signalement': s} for k, (c, s) in enumerate((c, s) for c, l in problemes.items() for s in l)]
    try:
        d = ia(f"""Tu arbitres des signalements d'un correcteur. Pour chacun, relis les articles et réponds à UNE question : le passage
CONTREDIT il les articles, ou affirme t il un fait qui n'y est PAS du tout ? Réponds non si c'est une formulation équivalente (« du pays »
pour « de France », un arrondi, un synonyme), une précision en moins, un résumé fidèle ou une simple question de style.

Signalements : {json.dumps(liste, ensure_ascii=False, indent=1)}

Articles :
{articles}

JSON : {{"verdicts": [{{"n": numéro, "faux": true ou false}}]}}""", temperature=0.1, cle_liste='verdicts')
    except Exception as e:  # l'arbitre injoignable : on garde les signalements, la prudence d'avant
        log('arbitrage impossible :', type(e).__name__)
        return problemes
    faux = {v.get('n') for v in d.get('verdicts') or [] if isinstance(v, dict) and v.get('faux') is True}
    gardes = {}
    for x in liste:
        if x['n'] in faux:
            gardes.setdefault(x['cle'], []).append(x['signalement'])
    if len(gardes) < len(problemes) or sum(map(len, gardes.values())) < len(liste):
        log('arbitrage : signalements levés', len(liste) - sum(map(len, gardes.values())), 'sur', len(liste))
    return gardes


DEBUTS = set("""pourquoi comment apres avant quand voici cette depuis selon dans pour avec quel quelle quels quelles cest mais plus tout
tous toute toutes enfin encore deux trois quatre cinq nouveaux nouvelles nouvel voila ainsi alors comme entre faut chez sans sous vers
leur leurs notre votre elle elles nous vous video photos photo direct infos exclusif temoignage lundi mardi mercredi jeudi vendredi
samedi dimanche jerome pierre jean paul marie michel nicolas francois philippe alain louis christine anne julie""".split())


def _cles(texte):
    return {n for n in (normaliser(w) for w in re.findall(r"[A-ZÀ-Ý][A-Za-zÀ-ÿ]{3,}", texte or '')) if len(n) >= 4 and n not in GENERIQUES and n not in DEBUTS}


COURANTS = set('''depuis encore plusieurs toujours pendant quatre dernier derniere derniers dernieres premiere premier decembre janvier novembre annee annees
siecle quand cette leurs apres avant alors faire etre aussi moins autre autres entre semaine jours samedi vendredi jeudi millions euros mille retour francais francaise'''.split())


def _ordinaires(texte):
    return {normaliser(w) for w in re.findall(r"(?<![A-Za-zÀ-ÿ])[a-zà-ÿ]{5,}", texte or '')} - COURANTS - DEBUTS


def grouper(items):
    """Les histoires racontées par DEUX MÉDIAS AU MOINS, trouvées en code (le modèle gratuit en ratait la moitié) : deux articles de médias
    différents sont liés s'ils partagent deux noms propres rares, ou un seul de leurs titres ET trois mots ordinaires : un prénom seul liait
    « Laurent le Magnifique » à Laurent, apiculteur, et la diapo citait La Dépêche en deuxième source (26/12/2026). Rend des groupes d'articles."""
    titres = [_cles(x['titre']) for x in items]
    ordinaires = [_ordinaires(x['titre'] + ' ' + x['resume'][:240]) for x in items]
    tout = [t | _cles(x['resume'][:240]) for t, x in zip(titres, items)]
    df = {}
    for c in tout:
        for k in c:
            df[k] = df.get(k, 0) + 1
    rares = [{k for k in c if df[k] <= 6} for c in tout]
    parent = list(range(len(items)))
    def racine(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    taille = [1] * len(items)
    for i in range(len(items)):
        for j in range(i + 1, len(items)):
            if items[i]['source'] == items[j]['source']:
                continue
            communs_titre = titres[i] & titres[j]
            lie = len(communs_titre) >= 2 or len(rares[i] & rares[j]) >= 2 or (any(df[k] <= 3 for k in communs_titre) and len(ordinaires[i] & ordinaires[j]) >= 3)
            a, b = racine(i), racine(j)
            if lie and a != b and taille[a] + taille[b] <= 6:  # pas de groupe géant fait de proche en proche
                parent[a] = b
                taille[b] += taille[a]
    groupes = {}
    for i in range(len(items)):
        groupes.setdefault(racine(i), []).append(items[i])
    sortie = [g for g in groupes.values() if 2 <= len({x['source'] for x in g}) and len(g) <= 10]
    sortie.sort(key=lambda g: -len({x['source'] for x in g}))
    return sortie


def films_a_venir():
    """Les titres des films du castor des dix jours à venir : un carrousel ne raconte pas la veille ce que le film racontera."""
    p = os.path.join(ETAT, 'films_castor.json'); d = aujourdhui()
    f = json.load(open(p)) if os.path.exists(p) else {}
    return [' '.join(str(x.get(c) or '') for c in ('titre', 'sujet')).strip() for j, x in f.items() if isinstance(x, dict) and d.isoformat() <= j <= (d + datetime.timedelta(days=10)).isoformat()]


def choisir(items, n=8):
    # un post par jour depuis le 26/12/2026 : la mémoire suit (150 sujets, 100 posts), et les films du castor à venir sont réservés
    traites = [h['sujet'] for h in historique()[-150:]] + films_a_venir()
    deja = traites[-60:]
    try:
        publies = sujets_publies(100)
    except Exception as e:  # Post for Me injoignable : l'historique de la chaîne reste, et le carrousel ne part pas sans Post for Me
        log('derniers posts illisibles :', e)
        publies = []
    interdits = set().union(*[noms_propres(t) for t in publies + traites]) if publies or traites else set()
    avant = len(items)
    items = [x for x in items if not (noms_propres(x['titre']) & interdits)]
    log(f'{avant - len(items)} articles écartés car leur sujet est déjà publié ; noms suivis : {len(interdits)}')
    avant = len(items)
    items = [x for x in items if not refuse(f"{x['titre']} {x.get('resume', '')}")]
    log(f'{avant - len(items)} articles écartés en code (décès, politique, guerre, faits divers, maladie, sécurité…)')
    groupes = grouper(items)
    log(len(groupes), 'histoires racontées par deux médias au moins (regroupées en code)')
    if len(groupes) >= 4:
        lignes = '\n'.join(f'G{k} : ' + ' ; '.join(f'[{x["id"]}] {x["source"]} : {x["titre"]}' for x in g[:5]) for k, g in enumerate(groupes[:60]))
        d = ia(f"""{CONSIGNES}

Sujets déjà traités par la chaîne (à ne pas reprendre) : {json.dumps(deja, ensure_ascii=False)}
Début des légendes des 40 derniers posts publiés ou programmés (à ne pas reprendre) : {json.dumps([x[:220] for x in publies[:40]], ensure_ascii=False)}
Une histoire qui parle du même événement, de la même personne, de la même œuvre ou du même lieu qu'un de ces posts est REFUSÉE.{P.consigne()}

Voici des groupes d'articles du jour, formés automatiquement par les noms qu'ils partagent ([id] média : titre) :
{lignes}

Choisis les {n} meilleures HISTOIRES, classées de la plus forte à la moins forte : en tête, une actu positive accrochée à un nom ou un
événement que tout le monde connaît (la portée), qui apprend quelque chose (la culture). Un groupe peut mélanger des histoires sans
rapport : pour chaque histoire, donne SEULEMENT les ids des articles qui racontent VRAIMENT ce même événement (au moins deux médias).
Varie les rubriques : la culture (cinéma, musique, livres, art, expositions, patrimoine, sciences, découvertes) passe d'abord quand
elle est là, et deux histoires de sport au plus.

Réponds en JSON : {{"histoires": [{{"groupe": "G numéro", "ids": [ids], "sujet": "nom court de l'histoire", "rubrique": "UN OU DEUX MOTS
EN CAPITALES", "pourquoi": "une phrase"}}]}}""", temperature=0.3, cle_liste='histoires')
        retenues = []
        for h in d.get('histoires', []):
            m = re.match(r'G?(\d+)$', str(h.get('groupe', '')).strip())
            if not m or int(m.group(1)) >= len(groupes):
                continue
            g = groupes[int(m.group(1))]
            ids = {i for i in h.get('ids') or [] if isinstance(i, int)}
            g = [x for x in g if x['id'] in ids]
            if len({x['source'] for x in g}) < 2:
                log('écartée (moins de deux médias pour cette histoire) :', h.get('sujet'))
                continue
            arts, vus = [], set()
            for x in g:  # un article par média d'abord
                if x['source'] not in vus:
                    arts.append(x); vus.add(x['source'])
            h['articles'] = arts[:4]
            deja_vu = noms_propres(str(h.get('sujet', '')) + ', ' + ', '.join(a['titre'] for a in arts)) & interdits
            if deja_vu:
                log('écartée (déjà publiée) :', h.get('sujet'), sorted(deja_vu))
                continue
            retenues.append(h)
        if len(retenues) >= 4:
            retenues = varier(retenues)
            log('histoires retenues :', [h['sujet'] for h in retenues])
            return retenues
        log('trop peu d’histoires par les groupes : le modèle regroupe lui même')
    lignes = '\n'.join(f'{x["id"]} | {x["source"]} | {x["titre"]} | {x["resume"][:140]}' for x in items)
    d = ia(f"""{CONSIGNES}

Sujets déjà traités par la chaîne (à ne pas reprendre) : {json.dumps(deja, ensure_ascii=False)}
Début des légendes des 40 derniers posts publiés ou programmés (à ne pas reprendre) : {json.dumps([x[:220] for x in publies[:40]], ensure_ascii=False)}
Une histoire qui parle du même événement, de la même personne, de la même œuvre ou du même lieu qu'un de ces posts est REFUSÉE.{P.consigne()}

Voici les articles parus depuis hier (id | source | titre | résumé) :
{lignes}

Choisis les {n} meilleures HISTOIRES du jour. Une histoire doit être racontée par AU MOINS DEUX SOURCES DIFFÉRENTES de la liste
(deux médias distincts, pas deux flux du même média). Classe les de la plus forte à la moins forte : en tête, une actu positive accrochée
à un nom ou un événement que tout le monde connaît (la portée), qui apprend quelque chose (la culture).
Varie les rubriques : la culture (cinéma, musique, livres, art, expositions, patrimoine, sciences, découvertes) passe d'abord quand
elle est là, et deux histoires de sport au plus.

Réponds en JSON : {{"histoires": [{{"sujet": "nom court de l'histoire", "rubrique": "UN OU DEUX MOTS EN CAPITALES", "ids": [ids des articles,
au moins deux sources différentes], "pourquoi": "une phrase"}}]}}""", temperature=0.3, cle_liste='histoires')
    par_id = {x['id']: x for x in items}
    retenues = []
    for h in d.get('histoires', []):
        arts = [par_id[i] for i in h.get('ids', []) if isinstance(i, int) and i in par_id]
        if len({a['source'] for a in arts}) < 2:
            log('écartée (une seule source) :', h.get('sujet'))
            continue
        deja_vu = noms_propres(str(h.get('sujet', '')) + ', ' + ', '.join(a['titre'] for a in arts)) & interdits
        if deja_vu:
            log('écartée (déjà publiée) :', h.get('sujet'), sorted(deja_vu))
            continue
        h['articles'] = arts[:4]
        retenues.append(h)
    retenues = varier(retenues)
    log('histoires retenues :', [h['sujet'] for h in retenues])
    return retenues


HORS_LIGNE = {'culturegenerale', 'culturegene', 'cultureg'}  # fondateur, 06/12/2026 : Flit est un quiz de culture territoriale


COURANTS_AUSSI = set('''le la les l un une des du de au aux ce cet cette ces son sa ses leur leurs victoire victoires succès record
records retour sacre titre titres nouvelle nouveau nouvel nouveaux festival exposition concert film série livre prix match course
découverte découvertes logements logement protection conduite habitat pole podium médaille fleur rare neuf deux trois quatre cinq
six sept huit dix premier première premiers premières grand grande grands grandes petit petite fête fêtes marché marchés musée
musées sauvetage spectacle saison finale record histoire anniversaire ouverture inauguration lancement'''.split())


def varier(histoires, maxi=2):
    """« L'info culture » ne devient pas un carrousel de sport (essai du 06/12 : trois actus de sport sur trois) : au delà de `maxi`
    histoires de la même rubrique, les suivantes passent en fin de liste ; elles ne servent que s'il manque des actus."""
    vues, devant, apres = {}, [], []
    for h in histoires:
        r = normaliser(str(h.get('rubrique', ''))) or '?'
        vues[r] = vues.get(r, 0) + 1
        (devant if vues[r] <= maxi else apres).append(h)
    return devant + apres


def enrichir(histoires):
    """Lit le texte de chaque article ; un article illisible garde son résumé. Une histoire doit garder deux sources lisibles."""
    with cf.ThreadPoolExecutor(8) as ex:
        textes = list(ex.map(lambda a: lire_article(a['lien']), [a for h in histoires for a in h['articles']]))
    k = 0
    limite = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=VIEUX_JOURS)
    for h in histoires:
        for a in h['articles']:
            t = textes[k]; k += 1
            a['texte'] = t if len(t) > 400 else (a['titre'] + '. ' + a['resume'])
        # la date de la PAGE fait foi, pas celle du flux : l'article de franceinfo sur l'ouverture du musée Lucas (20/09/2026) est revenu
        # dans un flux le 18/12 et a fait « l'info du jour » d'une vidéo
        vieux = [a for a in h['articles'] if DATES_PAGES.get(a['lien']) and DATES_PAGES[a['lien']] < limite]
        for a in vieux:
            log('article écarté (publié le', f"{DATES_PAGES[a['lien']]:%d/%m/%Y}) :", a['source'], a['titre'][:70])
        h['articles'] = [a for a in h['articles'] if a not in vieux]
    return [h for h in histoires if len({a['source'] for a in h['articles'] if len(a['texte']) > 150}) >= 2]


def rediger(histoires, garder=5, consignes=None, refus=True, relire=True, phrase_max=110):
    """Écrit les slides de chaque histoire, puis vérifie chaque nombre sur deux sources ; une actu fautive est réécrite une fois, puis écartée.
    `phrase_max` : 110 caractères pour une slide de carrousel ; une vidéo, qui ne montre pas cette phrase, en accepte davantage (essai du
    11/12/2026 : quatre actus écartées pour 113 à 121 caractères)."""
    def bloc(i, h):
        arts = '\n\n'.join(f'[{a["source"]}] {a["titre"]}\n{a["texte"][:3500]}' for a in h['articles'])
        return f'### HISTOIRE {i} : {h["sujet"]} (rubrique {h["rubrique"]})\n{arts}'
    corps = '\n\n'.join(bloc(i, h) for i, h in enumerate(histoires))
    consignes = f"""{consignes or CONSIGNES}

Écris, pour CHAQUE histoire ci dessous, une slide de carrousel, en français, avec UNIQUEMENT des faits présents dans les articles fournis.
Un chiffre, une date, un nom ne peut venir que des articles ; écris les nombres en chiffres (« 150 000 », « 1987 »), jamais en lettres.
AUCUN tiret ni trait d'union : écris « Pas de Calais », « box office », « peut être ». Pas d'emoji dans les champs de slide.

Réponds en JSON : {{"actus": [{{
  "histoire": numéro de l'histoire,
  "rubrique": "un ou deux mots, avec leurs accents (le code les met en capitales)",
  "phrase": "la nouvelle en UNE phrase de 60 à 95 caractères, au présent, qui donne envie",
  "detail": "2 ou 3 phrases, 220 à 330 caractères : où, qui, combien, depuis quand ; des faits concrets et vérifiables",
  "sources": "Sources : média 1, média 2 (les médias réellement utilisés)",
  "images": ["2 à 3 recherches Wikimedia Commons, en anglais ou en français, pour une photo LIBRE qui montre PRÉCISÉMENT le sujet : d'abord
              le nom exact de la personne, de l'équipe, du lieu, de l'œuvre ou de l'événement au cœur de l'actu (« Céline Dion », « Eurovision
              Song Contest », « France women's national handball team »), puis un lieu ou un objet précis lié ; jamais une recherche vague
              (« cygne », « rue », « fontaine »)"],
  "organisations": ["les institutions, musées, agences, clubs, artistes ou événements AU CŒUR de l'actu (noms exacts), 0 à 3 ; jamais un
sponsor, une marque commerciale, une banque ni un média"]
}}]}}

{corps}"""
    d = ia(consignes, temperature=0.4, cle_liste='actus')
    actus = []
    for a in d.get('actus', []):
        i = a.get('histoire')
        if not isinstance(i, int) or not 0 <= i < len(histoires):
            continue
        h = histoires[i]
        textes = [x['texte'] for x in h['articles']]
        francais = [x for x in h['articles'] if 'anglais' not in x['source']]  # l'orthographe se règle sur le français seulement
        refs = [x['texte'] for x in francais] + [x['titre'] for x in francais]
        for c in ('rubrique', 'phrase', 'detail', 'sources'):
            a[c] = accentuer(sans_tirets(en_texte(a.get(c), ', ' if c == 'sources' else ' ')), refs)
        if a['sources'] and not re.match(r'sources?\s*:', a['sources'], re.I):  # le modèle oublie parfois le mot (essai du 06/12)
            a['sources'] = 'Sources : ' + a['sources']
        a['organisations'] = [accentuer(o, refs) for o in a.get('organisations') or [] if isinstance(o, str)]
        manque = verifier_chiffres(a['phrase'] + ' ' + a['detail'], textes)
        if manque:
            log('chiffres non recoupés dans', h['sujet'], ':', manque, ': réécriture')
            r = ia(f"""Réécris cette slide SANS les nombres {manque}, qui ne sont pas confirmés par deux sources : retire l'information
entière, ne la remplace JAMAIS par une formule vague (« au début des années à venir »). Garde le reste, mêmes règles
(aucun tiret, faits des articles seulement). JSON : {{"phrase": "...", "detail": "..."}}
Slide : {json.dumps({'phrase': a['phrase'], 'detail': a['detail']}, ensure_ascii=False)}""", temperature=0.2)
            a['phrase'], a['detail'] = accentuer(sans_tirets(r.get('phrase', '')), refs), accentuer(sans_tirets(r.get('detail', '')), refs)
            manque = verifier_chiffres(a['phrase'] + ' ' + a['detail'], textes)
            if manque:
                log('actu écartée, chiffres toujours non recoupés :', h['sujet'], manque)
                continue
        if not (40 <= len(a['phrase']) <= phrase_max and 150 <= len(a['detail']) <= 380):
            log('longueurs hors cadre :', h['sujet'], len(a['phrase']), len(a['detail']), ': nouvelle écriture')
            try:  # une slide trop longue se raccourcit, elle n'est plus perdue (essais du 05/12 : 386 et 413 caractères)
                r = ia(f"""Ajuste cette slide : "phrase" de 60 à 95 caractères, "detail" de 220 à 330 caractères. Garde les mêmes faits
(raccourcis en retirant un détail, jamais en le déformant), aucun nombre nouveau, aucun tiret, tous les accents.
JSON : {{"phrase": "...", "detail": "..."}}
Slide : {json.dumps({'phrase': a['phrase'], 'detail': a['detail']}, ensure_ascii=False)}""", temperature=0.2)
                a['phrase'], a['detail'] = accentuer(sans_tirets(r.get('phrase', '')), refs), accentuer(sans_tirets(r.get('detail', '')), refs)
            except Exception as e:
                log('ajustement impossible :', type(e).__name__)
            if not (40 <= len(a['phrase']) <= phrase_max and 150 <= len(a['detail']) <= 380) or verifier_chiffres(a['phrase'] + ' ' + a['detail'], textes):
                log('actu écartée (longueurs) :', h['sujet'], len(a['phrase']), len(a['detail']))
                continue
        # l'histoire d'un événement culturel peut citer une épidémie ou une guerre (refus levé) ; un mot sensible, jamais (07/12)
        mot = (refus and refuse(f"{a['phrase']} {a['detail']}")) or sensible(f"{h['sujet']} {a['phrase']} {a['detail']}")
        if mot:
            log('actu écartée (sujet refusé, « ' + mot + ' ») :', h['sujet'])
            continue
        a['sujet'] = h['sujet']
        a['articles'] = [{'source': x['source'], 'titre': x['titre'], 'lien': x['lien']} for x in h['articles']]
        a['textes'] = textes
        if len(francais) < len(h['articles']):
            a['refs_textes'] = [x['texte'] for x in francais]
        a['rubrique'] = a['rubrique'].upper()
        actus.append(a)
    if actus and relire:  # relecture des faits : une actu fautive est corrigée une fois, puis sort du carrousel si elle l'est encore
        def relire(liste):
            return verifier_faits({str(k): f"{a['phrase']} {a['detail']}" for k, a in enumerate(liste)},
                                  '\n\n'.join(f'### Articles du texte {k}\n' + '\n'.join(t[:3500] for t in a['textes']) for k, a in enumerate(liste)))
        problemes = relire(actus)
        fautives = []
        for k, p in problemes.items():
            a = actus[int(k)]
            log('actu à corriger après relecture :', a['sujet'], p)
            refs = (a.get('refs_textes') or a['textes']) + [x['titre'] for x in a['articles'] if 'anglais' not in x['source']]
            try:
                c = ia(f"""Corrige cette slide : retire ou rectifie les passages signalés pour qu'elle ne dise QUE ce que disent les articles.
Mêmes règles : aucun tiret, accents, phrase de 40 à 110 caractères, détail de 150 à 380 caractères.
Slide : {json.dumps({'phrase': a['phrase'], 'detail': a['detail']}, ensure_ascii=False)}
Passages signalés : {json.dumps(p, ensure_ascii=False)}
Articles :
{chr(10).join(t[:3500] for t in a['textes'])}
JSON : {{"phrase": "...", "detail": "..."}}""", temperature=0.2)
                a['phrase'], a['detail'] = accentuer(sans_tirets(c.get('phrase', '')), refs), accentuer(sans_tirets(c.get('detail', '')), refs)
            except Exception as e:
                log('correction impossible :', type(e).__name__)
            ok = (40 <= len(a['phrase']) <= phrase_max and 150 <= len(a['detail']) <= 380 and not verifier_chiffres(a['phrase'] + ' ' + a['detail'], a['textes']))
            fautives.append((int(k), ok))
        if fautives:
            a_relire = [actus[k] for k, ok in fautives if ok]
            encore = relire(a_relire) if a_relire else {}
            sortent = {k for k, ok in fautives if not ok} | {[k for k, ok in fautives if ok][int(j)] for j in encore}
            for k in sorted(sortent):
                log('actu écartée à la relecture des faits :', actus[k]['sujet'])
            actus = [a for k, a in enumerate(actus) if k not in sortent]
    actus = actus[:garder]
    log('actus rédigées, recoupées et relues :', len(actus))
    return actus


def question(actu):
    """Une accroche de plus, quand la première ne pose pas de question à laquelle l'actu répond (gardes.accroche)."""
    d = ia(f"""Écris la question de couverture d'un carrousel : elle intrigue, elle ne donne pas la réponse, et la réponse est dans ce texte.
Texte : {actu['phrase']} {actu['detail']}
5 à 10 mots, français correct avec tous les accents, sans tiret, finie par « ? ». "reponse" : 2 à 12 mots recopiés tels quels du texte.
JSON : {{"titre": [{{"t": "...", "h": false}}], "reponse": "..."}}""", temperature=0.6)
    d['titre'] = morceaux_titre([{**m, 't': accentuer(sans_tirets(m.get('t', '')), [actu['phrase'], actu['detail']]).strip().upper()} for m in d.get('titre') or []])
    return {'titre': d['titre'], 'reponse': d.get('reponse', '')}


def habiller(actus, consignes=None, date=None, tags=('#infodujour', '#bonnenouvelle'), quoi="les actus du carrousel du jour", suivre=True):
    """Le titre de couverture, la ligne « Et aussi », la légende, les hashtags et le sujet à taper dans Flit.
    suivre : le concept du post phare (performance.py) guide le titre, les légendes et les hashtags."""
    resume = [{'rubrique': a['rubrique'], 'phrase': a['phrase'], 'detail': a['detail'], 'sources': a['sources']} for a in actus]
    d = ia(f"""{consignes or CONSIGNES}

Voici {quoi}, dans l'ordre (la première fait la couverture) :
{json.dumps(resume, ensure_ascii=False, indent=1)}{P.consigne() if suivre else ''}

Écris, en français correct AVEC tous les accents et les apostrophes (les capitales gardent leurs accents : É, À, È), SANS aucun tiret ni trait
d'union, avec seulement des faits présents ci dessus :
- "titre" : le titre de couverture, une QUESTION qui intrigue sur l'actu 1, finie par « ? », à laquelle le détail de l'actu 1 répond, 5 à 10
  mots, en morceaux, écrit en minuscules avec TOUS les accents (le code le met en
  capitales) ; deux morceaux au plus sont surlignés (h: true) ;
- "reponse" : la réponse à cette question, 2 à 12 mots recopiés tels quels du texte de l'actu 1, sans la donner dans le titre ;
- "aussi" : « Et aussi : » puis les autres actus en 3 à 5 mots chacune, séparées par des virgules, les noms propres avec leur majuscule ;
- "sujet_flit" : le sujet de l'actu 1 qu'on taperait dans Flit, 1 à 3 mots : son LIEU (ville, région, site) quand elle en a un
  (« Lyon », « Pas de Calais »), sinon son sujet (« Néandertal ») ;
- "titre_tiktok" : 40 à 80 caractères ;
- "legende_tiktok" : l'actu 1 racontée en 2 ou 3 phrases, puis une ligne par autre actu, puis « Envoie ça à quelqu'un qui… », puis une
  question au lecteur et « Réponds en commentaire 👇 » ; 600 à 1100 caractères ; les emojis sont permis, jamais d'icône étoile ;
- "legende_instagram" : la même chose, une ligne par actu commençant par un emoji, puis « 🔖 Enregistre ce post… », puis la question ;
- "hashtags" : 4 à 5 hashtags du jour (seuls les hashtags s'écrivent sans accents), en minuscules, dont {' et '.join(tags)}.

JSON : {{"titre": [{{"t": "...", "h": false}}], "reponse": "...", "aussi": "...", "sujet_flit": "...", "titre_tiktok": "...", "legende_tiktok": "...",
"legende_instagram": "...", "hashtags": ["#..."]}}""", temperature=0.6)
    refs = [x for a in actus for x in [a['phrase'], a['detail'], a['rubrique']] + list(a.get('refs_textes') or a.get('textes') or [])]
    d['titre'] = morceaux_titre([{**m, 't': re.sub(r'\s*[|/\\]+\s*', ' ', accentuer(m.get('t', ''), refs)).strip().upper()}
                                 for m in d.get('titre') or []])  # « MUSICAL | DU CHEF » (essai du 06/12)
    if (d.get('sujet_flit') or '').isupper():
        d['sujet_flit'] = d['sujet_flit'][:1] + d['sujet_flit'][1:].lower()
    for c in ('aussi', 'sujet_flit', 'titre_tiktok', 'legende_tiktok', 'legende_instagram'):
        d[c] = accentuer(sans_tirets(d.get(c, '')), refs)
    # chaque élément de la liste commence en minuscule (« Logements partagés, Victoire de… », essai du 06/12), les noms propres gardent la leur
    corps = re.sub(r'^\s*et aussi\s*:\s*', '', d['aussi'], flags=re.I)
    refs_aussi = [x for a in actus for x in (a['phrase'], a['detail'])]
    mots_refs = re.findall(r"[A-Za-zÀ-ÖØ-öø-ÿ]+", ' '.join(refs_aussi))
    # seul un mot qu'on SAIT courant perd sa majuscule : dans le doute elle reste (« toulouse domine le Racing », essai du 06/12)
    courants = {w for w in mots_refs if w[0].islower()} | COURANTS_AUSSI
    def baisser(x):
        premier = (re.match(r"[A-Za-zÀ-ÖØ-öø-ÿ]+", x) or [''])[0]
        return x[:1].lower() + x[1:] if premier.lower() in courants else x
    corps = ', '.join(baisser(x) for x in corps.split(', '))
    d['aussi'] = majuscules(corps, refs_aussi)
    if d['aussi'] and not d['aussi'].lower().startswith('et aussi'):
        d['aussi'] = 'Et aussi : ' + d['aussi']
    d['hashtags'] = list(dict.fromkeys(list(tags) + ['#' + normaliser(h) for h in d.get('hashtags', []) if normaliser(h) and normaliser(h) not in HORS_LIGNE]))[:5]  # 15/12/2026 : 5 au plus (Le Média Positif : 5)
    d['date'] = date or f"L'INFO CULTURE DU {date_longue()}"
    return d
