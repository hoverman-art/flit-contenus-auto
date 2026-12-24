"""Les photos : Wikimedia Commons, puis Openverse quand Commons n'en donne pas assez (15/12/2026), licences libres seulement (domaine public,
CC0, CC BY, CC BY SA), créditées. Jamais Pexels (règle du fondateur), jamais une image de télévision ni une capture d'écran.
Gemma 3 (Cloudflare) regarde les vignettes et écarte une personne reconnaissable, un logo, un texte, une image hors sujet."""
import html, json, os, re, time, urllib.parse
from commun import Attendu, ia, http, http_json, licence_affichee, log, normaliser, sans_tirets

API = 'https://commons.wikimedia.org/w/api.php'
LIBRES = re.compile(r'^(cc0|public domain|pd\b|pd-|cc by(-sa)? \d(\.\d)?( [a-z]+)?$|cc by(-sa)? \d\.\d igo$)', re.I)


def _propre(t):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', t or ''))).strip()


PAS_UNE_PHOTO = re.compile(r"\b(chart|graph|graphique|diagram|diagramme|histogram|plot|map|maps|carte|poster|affiche|logo|infographic|"
                           r"infographie|comparison|comparaison|timeline|sch[eé]ma|schematic|screenshot|capture|table|tableau de|statistics?|"
                           r"figure|fig|flag|drapeau|coat of arms|blason|signature|stamp|timbre|travel bureau|cover|couverture|text|texte|per year|"
                           r"par an|detections?|distribution|evolution|cmyk|\d+ ?x ?\d+|dossier|manuscrit|manuscript|page|journal)\b", re.I)


OCCUPE = 3  # essais quand la recherche de Commons répond « trop occupé »


def interroger(params):
    """L'API de Commons. Occupée, elle répond 200 avec un bloc « error » (« cirrussearch-too-busy-error », relevé le 24/12/2026) : lu comme une
    réponse vide, ce refus d'un moment devenait « aucune photo libre ». On redemande, et un refus qui dure se dit dans le journal."""
    for essai in range(OCCUPE):
        d = http_json(API + '?' + urllib.parse.urlencode(params), delai=40)
        if 'error' not in d:
            return d
        log('Commons occupé :', (d['error'] or {}).get('code'), '(nouvel essai)' if essai < OCCUPE - 1 else '(abandon)')
        if essai < OCCUPE - 1:
            time.sleep(8 * (essai + 1))
    return {}


def chercher(requete, n=8):
    params = {'action': 'query', 'format': 'json', 'generator': 'search', 'gsrsearch': f'{requete} filetype:bitmap', 'gsrnamespace': 6,
              'gsrlimit': 20, 'prop': 'imageinfo', 'iiprop': 'url|size|extmetadata|mime', 'iiurlwidth': 1600}
    try:
        d = interroger(params)
    except Exception as e:
        log('Commons indisponible :', type(e).__name__)
        return []
    time.sleep(1.5)
    sortie = []
    for p in sorted((d.get('query') or {}).get('pages', {}).values(), key=lambda p: p.get('index', 99)):
        ii = (p.get('imageinfo') or [{}])[0]
        meta = ii.get('extmetadata') or {}
        lic = _propre((meta.get('LicenseShortName') or {}).get('value'))
        if ii.get('mime') not in ('image/jpeg', 'image/png') or not LIBRES.match(lic or ''):
            continue
        if PAS_UNE_PHOTO.search(re.sub(r'[_\-.]', ' ', p['title'])):  # graphiques et affiches passaient le tri du modèle gratuit (04/12)
            continue
        if (ii.get('width') or 0) < 1100 or (ii.get('height') or 0) < 1000:  # 700 de haut, agrandi deux fois dans un cadre vertical : flou (05/12)
            continue
        auteur = _propre((meta.get('Artist') or {}).get('value'))
        auteur = re.sub(r'\s*\(.*?\)', '', auteur)[:48].strip(' ,;') or 'auteur inconnu'
        sortie.append({'titre': p['title'], 'url': ii.get('thumburl') or ii['url'], 'page': ii.get('descriptionurl'),
                       'licence': 'domaine public' if re.match(r'^(public domain|pd)', lic, re.I) else lic, 'auteur': auteur,
                       'largeur': ii.get('width'), 'hauteur': ii.get('height')})
        if len(sortie) == n:
            break
    return sortie


OPENVERSE = 'https://api.openverse.org/v1/images/'
OPENVERSE_LICENCES = {'cc0': 'CC0', 'pdm': 'domaine public', 'by': 'CC BY', 'by-sa': 'CC BY-SA'}  # ni NC ni ND : une photo qu'on recadre et qu'on montre
SOURCES_REFUSEES = {'pexels'}   # règle du fondateur : jamais Pexels, même par Openverse


def chercher_openverse(requete, n=8):
    """Les photos d'Openverse (moteur de la fondation WordPress, sans clé) : licence libre créditable (CC0, domaine public, CC BY, CC BY SA),
    mêmes filtres de taille et de nature que Commons. Une panne rend une liste vide : Commons reste la source principale."""
    params = {'q': requete, 'license': ','.join(OPENVERSE_LICENCES), 'mature': 'false', 'page_size': 20}
    try:
        d = http_json(OPENVERSE + '?' + urllib.parse.urlencode(params), delai=40)
    except Exception as e:
        log('Openverse indisponible :', type(e).__name__)
        return []
    sortie = []
    for r in d.get('results') or []:
        lic = OPENVERSE_LICENCES.get(r.get('license'))
        titre = _propre(r.get('title')) or requete
        if not lic or r.get('mature') or r.get('filetype') not in ('jpg', 'jpeg', 'png') or not r.get('url'):
            continue
        if {str(r.get('provider', '')).lower(), str(r.get('source', '')).lower()} & SOURCES_REFUSEES or 'pexels' in r['url'].lower():
            continue
        if PAS_UNE_PHOTO.search(re.sub(r'[_\-.]', ' ', titre)) or re.search(r'\b(journal t[ée]l[ée]vis[ée]|t[ée]l[ée]vision|tv)\b', titre, re.I):
            continue
        if (r.get('width') or 0) < 1100 or (r.get('height') or 0) < 1000:
            continue
        auteur = re.sub(r'\s*\(.*?\)', '', _propre(r.get('creator')))[:48].strip(' ,;') or 'auteur inconnu'
        version = r.get('license_version') or ''
        licence = lic if lic in ('CC0', 'domaine public') else f'{lic} {version}'.strip()
        sortie.append({'titre': f'Openverse : {titre}', 'url': r['url'], 'page': r.get('foreign_landing_url'), 'licence': licence, 'auteur': auteur,
                       'largeur': r.get('width'), 'hauteur': r.get('height')})
        if len(sortie) == n:
            break
    return sortie


def vignette(url, largeur=500):  # Wikimedia ne sert que des largeurs standard (480 : refus 400)
    petite = re.sub(r'/(\d+)px-', f'/{largeur}px-', url) if '/thumb/' in url else url
    try:
        return http(petite, delai=40)
    except Exception:
        return None


def personne_dans(requete, titre):
    """Règle pure : une requête qui nomme une personne (au moins deux mots à majuscule) ne garde que les fichiers qui portent son nom de
    famille (essai du 07/12 : « Camille Bened » ramenait « Ben Camille », présentateur de l'Eurovision junior)."""
    mots = requete.split()
    if len(mots) < 2 or not all(m[:1].isupper() for m in mots):
        return True
    return any(len(m) >= 3 and normaliser(m) in normaliser(titre) for m in mots[1:])


def trouver(q):
    """Les photos libres d'une requête : Commons, et Openverse seulement quand Commons en donne moins de trois."""
    c = chercher(q)
    return c if len(c) >= 3 else c + chercher_openverse(q)


def candidates(requetes, n=6, par_requete=None):
    """par_requete : au plus ce nombre de photos par requête, toutes les requêtes parcourues (une photo par personne nommée) ; sans lui,
    les trois premières requêtes jusqu'à n photos."""
    vus, sortie = set(), []
    for q in (requetes if par_requete else requetes[:3]):
        pris = 0
        for c in trouver(q):
            if par_requete and pris >= par_requete:
                break
            if c['titre'] not in vus and (not par_requete or personne_dans(q, c['titre'])):
                vus.add(c['titre']); sortie.append(c); pris += 1
        if len(sortie) >= n:
            break
    return sortie[:n]


PERSONNE = re.compile(r"\b(homme|femme|artiste|musicien\w*|chanteu\w+|portrait|visage|souriant\w*|personne|gros plan|gar[cç]on|fille|"
                      r"enfant|acteur|actrice|joueu\w+|sporti\w+|rappeu\w+|selfie|public|spectat\w+|foule)\b", re.I)


def _noms(t):
    return {normaliser(w) for w in re.findall(r"[A-ZÀ-Ý][A-Za-zÀ-ÿ]{2,}", t or '')} - {'file', 'fichier', 'jpg', 'png', 'the'}


def choisir(sujets, listes, combien=1):
    """sujets[i] : ce que l'image doit montrer ; listes[i] : ses candidates. Rend, pour chaque sujet, jusqu'à `combien` images retenues
    (dans l'ordre de préférence), chacune avec une courte description en français pour le crédit. Un seul appel au modèle."""
    images, index = [], []
    for i, cands in enumerate(listes):
        for j, c in enumerate(cands):
            v = vignette(c['url'])
            if v:
                images.append(v); index.append((i, j))
                time.sleep(1.2)
    if not images:
        return [[] for _ in sujets]
    plan = '\n'.join(f'image {k} : pour le sujet {i} (fichier « {re.sub(r"^(File|Fichier|Openverse) ?: ?", "", listes[i][j]["titre"])[:85]} »)' for k, (i, j) in enumerate(index))
    d = ia(f"""Tu choisis des photos pour un carrousel d'actualité culturelle positive.
Sujets : {json.dumps({i: s for i, s in enumerate(sujets)}, ensure_ascii=False)}
Les images jointes sont dans cet ordre :
{plan}

Pour chaque sujet, garde jusqu'à {combien} images, de la meilleure à la moins bonne, qui illustrent VRAIMENT le sujet (le lieu, l'objet,
l'œuvre, l'animal, le phénomène, ou LA personne dont parle le sujet), belles en plein écran. Une personne reconnaissable n'est acceptée que
si c'est la personne ou l'équipe du sujet, nommée dans le nom du fichier ; écarte tout autre visage, un logo ou un texte dominant (panneau,
affiche, nom d'une autre personne), une carte, un schéma, un dessin ou une caricature, un animal ou un objet qui n'est pas le sujet
(une otarie pour une expédition en Patagonie), une image floue ou hors sujet, une scène triste ou violente.
JSON : {{"choix": [{{"sujet": numéro, "images": [{{"image": numéro, "description": "ce que montre la photo, 3 à 8 mots, en français, en nommant la personne si c'est celle du sujet"}}]}}]}}""",
               images=images, temperature=0.2)
    sortie = [[] for _ in sujets]
    for c in d.get('choix', []):
        i = c.get('sujet')
        if not isinstance(i, int) or not 0 <= i < len(sujets):
            continue
        for im in c.get('images', [])[:combien]:
            k = im.get('image')
            if isinstance(k, int) and 0 <= k < len(index) and index[k][0] == i:
                choisie = dict(listes[i][index[k][1]])
                choisie['description'] = sans_tirets(im.get('description', '')).rstrip('.')
                if re.search(r"\b(panneau|plaque|affiche|écriteau|inscription|texte|logo|carte|graphique|schéma|enseigne|couverture)\b", choisie['description'], re.I):
                    log('photo écartée (un texte ou un schéma domine) :', choisie['titre'][:80])  # un panneau de rue illustrait Alice Guy le 04/12
                    continue
                # une personne ne s'affiche que si c'est celle du sujet : un inconnu souriant illustrait Angèle le 04/12
                if PERSONNE.search(choisie['description']) and not (_noms(choisie['titre'] + ' ' + choisie['description']) & _noms(str(sujets[i]))):
                    log('photo écartée (une personne qui n’est pas le sujet) :', choisie['titre'][:80])
                    continue
                sortie[i].append(choisie)
    return sortie


def credit(c):
    return sans_tirets(f'{c["description"][:1].upper()}{c["description"][1:]} : {c["auteur"]}') + f', {licence_affichee(c["licence"])}'


def telecharger(c, chemin):
    os.makedirs(os.path.dirname(chemin), exist_ok=True)
    for essai in range(4):
        try:
            open(chemin, 'wb').write(http(c['url'], delai=60))
            time.sleep(5)  # Wikimedia répond 429 sous 5 s d'écart (relevé dans le guide du contenu du jour)
            return chemin
        except Exception as e:
            log('téléchargement refusé, nouvel essai', type(e).__name__, getattr(e, 'code', ''))
            time.sleep(12 * (essai + 1))
    raise Attendu(f'image impossible à télécharger : {c["titre"]}')


def photo_juste(dit, k, descriptions, personnes):
    """Règle pure : la photo d'une scène ne montre jamais une personne pendant que la voix en nomme une autre (essai du 07/12 : le visage
    de Julia Simon pendant « Océane Michelon, née à Chambéry… »). Une personne est reconnue par son nom de famille. Rend la photo proposée
    si elle ne trompe pas ; sinon une photo de la personne nommée, sinon une photo où personne n'est nommé, sinon None (scène sans photo)."""
    if not personnes or k is None or not 0 <= k < len(descriptions):
        return k
    nom = lambda p: normaliser(p.split()[-1]) if len(p.split()) < 3 else normaliser(' '.join(p.split()[1:]))
    qui = lambda t: {p for p in personnes if nom(p) and nom(p) in normaliser(t)}
    dites, montrees = qui(dit), qui(descriptions[k])
    if not dites or not montrees or montrees & dites:
        return k
    for j, d in enumerate(descriptions):
        if qui(d) & dites:
            return j
    return next((j for j, d in enumerate(descriptions) if not qui(d)), None)
