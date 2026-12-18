"""Les vrais plans vidéo (fondateur, 07/12/2026) : « prioriser des vidéos réelles type reportage, de scènes libres de droit, comme pour
Léon Marchand quand il nage ». Un plan filmé du lieu, de l'événement ou du sujet passe AVANT la photo ; la photo ne reste que pour les
scènes qu'aucun plan ne couvre.

Les images d'une chaîne de télé ne sont PAS libres (France Télévisions, Eurosport, les fédérations en gardent les droits) : on ne les
prend jamais, même courtes. Les sources, toutes sous licence libre et créditées :
  - Wikimedia Commons, vidéos en domaine public, CC0, CC BY ou CC BY SA (sans clé) ;
  - la NASA, domaine public (sans clé), seulement quand le sujet touche l'espace.
Pas de Pexels (fondateur, 07/12/2026 : « fait sans pexels »), ni d'Internet Archive : ses « licences libres » couvrent des génériques de
télévision et des copies de YouTube (relevé du 07/12). Commons n'a souvent aucun plan du sujet : la scène garde alors sa photo.
Gemma 3 (Cloudflare) regarde une image de chaque plan et écarte un inconnu au premier plan, un logo, un texte incrusté, un autre lieu.
Un plan retenu est découpé par ffmpeg en images 1080 x 1920 à 30 i/s, que la capture du gabarit fait défiler."""
import glob, json, os, re, subprocess, time, urllib.parse
from commun import GENERIQUES, UA, ia, http_json, log, normaliser, sans_tirets
from images import LIBRES, PAS_UNE_PHOTO, _propre

API = 'https://commons.wikimedia.org/w/api.php'
ESPACE = re.compile(r"\b(espace|spatial\w*|lune|lunaire|mars|nasa|esa|[ée]toiles?|galaxie\w*|astronaut\w*|astronom\w*|satellite\w*|fus[ée]e\w*|"
                    r"plan[èe]te\w*|com[èe]te\w*|[ée]clipse\w*|aurore\w*|orbite\w*|t[ée]lescope\w*)\b", re.I)
PAS_UN_PLAN = re.compile(r"\b(interview|entretien|conf[ée]rence|conference|lecture|tutorial|tutoriel|slideshow|diaporama|presentation|"
                         r"pr[ée]sentation|animation|animated|render|rendu 3d|simulation|webinar|podcast|trailer|bande annonce)\b", re.I)
SECONDES_MAX = 14     # assez pour trois ou quatre phrases, sans charger tout un film
FPS = 30
LIRE = ['-user_agent', UA]  # sans identification, Wikimedia coupe la lecture (« File ended prematurely », essai du 07/12)


COURANTS = set("""dans pour avec plus sous entre depuis leur leurs cette tous toute toutes jour jours annee fete fetes edition grand grande
traditionnelle traditionnel celebre ville""".split())


def _mots(t):
    return {normaliser(w) for w in re.findall(r"[A-Za-zÀ-ÿ]{4,}", t or '')}


def cles_du_sujet(titre, ville=None, anglais=()):
    """Les mots qui nomment le sujet lui même : ni la ville (un plan du métro de Lyon n'est pas la Fête des Lumières, essai du 07/12),
    ni un mot courant (« fête » ramenait la Fête de la musique). « noms » : ses noms propres (une majuscule hors du premier mot), que le
    plan doit TOUS porter (un marché de Noël de Strasbourg n'est pas celui des Tuileries). `anglais` : les noms anglais du sujet
    (Wikipédia), car les plans de Commons et de la NASA sont presque tous titrés en anglais (18/12/2026) ; un plan qui porte tous les
    mots de l'un d'eux nomme aussi le sujet."""
    cles = _mots(titre) - _mots(ville) - COURANTS - GENERIQUES
    majuscules = _mots(' '.join(w for w in re.findall(r"[A-Za-zÀ-ÿ]{4,}", titre or '')[1:] if w[0].isupper()))
    en = [m for m in (_mots(t) - _mots(ville) - COURANTS - GENERIQUES for t in anglais or () if t) if m]
    return {'cles': cles | set().union(*en) if en else cles, 'noms': majuscules & cles, 'anglais': en}


def nomme_le_sujet(c, cles):
    """Règle pure : le plan nomme le sujet par son titre (Commons et la NASA ont des titres descriptifs). Racines de 5 lettres :
    « lumière » vaut « lumières », « albatros » vaut « albatross »."""
    if not cles or not cles['cles']:
        return False
    racines = {m[:5] for m in _mots(c.get('titre', ''))}
    if cles['noms']:
        if all(k[:5] in racines for k in cles['noms']):
            return True
        return any(all(k[:5] in racines for k in mots) for mots in cles.get('anglais') or [])
    return any(k[:5] in racines for k in cles['cles'])


_ANGLAIS = {}


def anglais(terme):
    """Le titre anglais de l'article Wikipédia français `terme` (« Albatros » → « Albatross »), sans clé ; None s'il n'y en a pas."""
    if not terme:
        return None
    if terme not in _ANGLAIS:
        try:
            d = http_json('https://fr.wikipedia.org/w/api.php?' + urllib.parse.urlencode(
                {'action': 'query', 'prop': 'langlinks', 'lllang': 'en', 'redirects': 1, 'titles': terme, 'format': 'json', 'formatversion': 2}), delai=30)
            liens = ((d.get('query', {}).get('pages') or [{}])[0].get('langlinks') or [])
            _ANGLAIS[terme] = liens[0].get('title') if liens else None
        except Exception as e:
            log('Wikipédia (titre anglais) indisponible :', type(e).__name__)
            _ANGLAIS[terme] = None
    return _ANGLAIS[terme]


def requetes_commons(terme, en=None):
    """Les recherches Commons d'un terme (règle pure) : le texte des fiches, puis le TITRE seul, en anglais puis en français. Essai du
    18/12/2026 : « Albatros » dans le texte ramenait un TGV et un avion de chasse ; « intitle:albatross » ramène 16 plans d'albatros."""
    sortie = [f'{terme} filetype:video']
    for t in (en, terme):
        mots = [normaliser(w) for w in re.findall(r"[A-Za-zÀ-ÿ]{4,}", t or '')][:3]
        r = 'filetype:video ' + ' '.join(f'intitle:{m}' for m in mots) if mots else None
        if r and r not in sortie:
            sortie.append(r)
    return sortie


def commons(recherche, n=6):
    params = {'action': 'query', 'format': 'json', 'generator': 'search', 'gsrsearch': recherche, 'gsrnamespace': 6,
              'gsrlimit': 20, 'prop': 'videoinfo', 'viprop': 'url|size|extmetadata|mime|derivatives'}
    try:
        d = http_json(API + '?' + urllib.parse.urlencode(params), delai=40)
    except Exception as e:
        log('Commons (vidéos) indisponible :', type(e).__name__)
        return []
    time.sleep(1.5)
    sortie = []
    for p in sorted((d.get('query') or {}).get('pages', {}).values(), key=lambda p: p.get('index', 99)):
        vi = (p.get('videoinfo') or [{}])[0]
        meta = vi.get('extmetadata') or {}
        lic = _propre((meta.get('LicenseShortName') or {}).get('value'))
        titre = re.sub(r'[_\-.]', ' ', p['title'])
        l, h, duree = vi.get('width') or 0, vi.get('height') or 0, float(vi.get('duration') or 0)
        # AUCUN extrait sans licence libre, même cité (fondateur, 11/12/2026 : « tu peux prendre des extraits vidéo en citant les sources »).
        # Citer la source ne donne aucun droit : un extrait de film, de série, de bande annonce ou de télévision reste protégé, Content ID
        # de YouTube le réclame ou le bloque, et trois avertissements ferment la chaîne. Ne passent donc que les plans dont la LICENCE
        # lue sur la fiche est libre (domaine public, CC0, CC BY, CC BY SA), crédités dans la description. Un média « officiel » n'entre
        # ici que si sa licence autorise noir sur blanc la réutilisation, et que quelqu'un l'a lue. Ne pas élargir ce filtre.
        if not LIBRES.match(lic or '') or PAS_UNE_PHOTO.search(titre) or PAS_UN_PLAN.search(titre):
            continue
        if min(l, h) < 720 or not 4 <= duree <= 3600:
            continue
        derives = {x.get('transcodekey'): x.get('src') for x in vi.get('derivatives') or []}
        url = derives.get('1080p.vp9.webm') or derives.get('720p.vp9.webm') or vi.get('url')
        auteur = re.sub(r'\s*\(.*?\)', '', _propre((meta.get('Artist') or {}).get('value')))[:48].strip(' ,;') or 'auteur inconnu'
        sortie.append({'source': 'commons', 'titre': p['title'], 'url': url, 'page': vi.get('descriptionurl'), 'auteur': auteur,
                       'licence': 'domaine public' if re.match(r'^(public domain|pd)', lic, re.I) else lic,
                       'largeur': l, 'hauteur': h, 'duree': duree})
        if len(sortie) == n:
            break
    return sortie


def nasa(requete, n=3):
    try:
        d = http_json('https://images-api.nasa.gov/search?' + urllib.parse.urlencode({'q': requete, 'media_type': 'video'}), delai=40)
    except Exception as e:
        log('NASA indisponible :', type(e).__name__)
        return []
    sortie = []
    for it in (d.get('collection') or {}).get('items', [])[:12]:
        info = (it.get('data') or [{}])[0]
        try:
            fichiers = http_json(it['href'], delai=40)
        except Exception:
            continue
        mp4 = next((u for cle in ('~large.mp4', '~medium.mp4', '~orig.mp4') for u in fichiers if isinstance(u, str) and u.endswith(cle)), None)
        if not mp4 or PAS_UN_PLAN.search(info.get('title') or ''):
            continue
        sortie.append({'source': 'nasa', 'titre': info.get('title') or info.get('nasa_id'), 'url': mp4.replace('http://', 'https://'),
                       'page': f"https://images.nasa.gov/details/{info.get('nasa_id')}", 'auteur': 'NASA', 'licence': 'domaine public',
                       'largeur': 0, 'hauteur': 0, 'duree': 0})
        if len(sortie) == n:
            break
    return sortie


def sonder(c):
    """Dimensions et durée d'un plan dont la source ne les donne pas (NASA)."""
    if c['largeur'] and c['duree']:
        return c
    try:
        r = subprocess.run(['ffprobe', '-v', 'error', *LIRE, '-select_streams', 'v:0', '-show_entries', 'stream=width,height:format=duration', '-of', 'json', c['url']],
                           capture_output=True, text=True, timeout=60)
        d = json.loads(r.stdout or '{}')
        s = (d.get('streams') or [{}])[0]
        c.update(largeur=s.get('width') or 0, hauteur=s.get('height') or 0, duree=float((d.get('format') or {}).get('duration') or 0))
    except Exception:
        pass
    return c


def candidats(requetes, texte_sujet='', n=8, en=None):
    """Les plans libres qui peuvent montrer le sujet : Commons (texte des fiches, puis titres en anglais et en français), et la NASA
    quand le sujet touche l'espace. `en` : {terme: nom anglais}, sinon cherché sur Wikipédia."""
    vus, sortie = set(), []
    for q in [x for x in requetes if x][:4]:
        nom_en = (en or {}).get(q) if en is not None else anglais(q)
        trouves = []
        for r in requetes_commons(q, nom_en):
            trouves += commons(r)
        if ESPACE.search(texte_sujet + ' ' + q):
            trouves += nasa(nom_en or q)
        for c in trouves:
            if c['url'] not in vus:
                vus.add(c['url']); sortie.append(c)
        if len(sortie) >= 2 * n:
            break
    sortie = [sonder(c) for c in sortie[:2 * n]]
    return [c for c in sortie if min(c['largeur'], c['hauteur']) >= 720 and c['duree'] >= 4]


def apercu(c, chemin):
    """Une image du plan, prise au tiers, pour que le modèle juge ce qu'il montre."""
    t = min(max(1.0, c['duree'] * 0.3), 30)
    for essai in range(2):
        try:
            subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *LIRE, '-ss', f'{t:.2f}', '-i', c['url'], '-frames:v', '1',
                            '-vf', 'scale=480:-2,scale=out_range=pc,format=yuvj420p', '-q:v', '4', chemin], check=True, timeout=90, capture_output=True)
            return open(chemin, 'rb').read()
        except Exception:
            time.sleep(10)  # un 429 de Wikimedia passe en quelques secondes
    return None


def choisir(sujet, cands, dossier, combien=3, cles=None):
    """Les plans qui montrent VRAIMENT le sujet (l'événement, la personne, l'objet), du meilleur au moins bon. Un appel au modèle, puis
    la règle en code (nomme_le_sujet) : Gemini avait retenu le métro de Lyon pour la Fête des Lumières (essai du 07/12)."""
    os.makedirs(dossier, exist_ok=True)
    avant = len(cands)
    if cles is not None:  # un plan dont le titre ne nomme pas le sujet n'est même pas montré
        cands = [c for c in cands if nomme_le_sujet(c, cles)]
    log(f'plans filmés libres : {avant} trouvés (Commons, NASA), {len(cands)} nomment le sujet :', [c['titre'][:50] for c in cands[:6]])
    images, gardes = [], []
    for k, c in enumerate(cands):
        im = apercu(c, os.path.join(dossier, f'apercu{k}.jpg'))
        time.sleep(3)  # Wikimedia répond 429 à des lectures trop rapprochées (essai du 07/12)
        if im:
            images.append(im); gardes.append(c)
    if not images:
        return []
    plan = '\n'.join(f'image {k} : plan « {c["titre"][:90]} » ({c["source"]}, {c["duree"]:.0f} s)' for k, c in enumerate(gardes))
    d = ia(f"""Tu choisis de VRAIS plans filmés, comme ceux d'un reportage télé, pour une vidéo verticale sur ce sujet :
« {sujet} »
Chaque image jointe est tirée d'un plan, dans cet ordre :
{plan}

Garde jusqu'à {combien} plans, du meilleur au moins bon, qui montrent LE SUJET LUI MÊME, comme le plan d'un reportage télé sur ce
sujet : l'événement en train d'avoir lieu (la fête, l'exposition, le marché, la compétition), le monument ou l'œuvre dont il parle, l'objet
ou le phénomène, ou LA personne dont il parle. Une vue quelconque de la même ville ne suffit PAS (un métro, une rue, un autre quartier, un
autre événement de la ville). Écarte aussi : une personne reconnaissable au premier plan qui n'est pas celle du sujet, un logo ou un
filigrane, un texte ou des sous titres incrustés, une interview face caméra, une image de synthèse, une image floue, une scène triste ou
violente. Aucun plan ne convient : rends une liste vide, c'est mieux qu'un plan hors sujet.
JSON : {{"choix": [{{"image": numéro, "description": "ce que montre le plan, 3 à 8 mots, en français", "montre_le_sujet_meme": true,
"inconnu_au_premier_plan": false}}]}}""",
               images=images, temperature=0.2)
    sortie = []
    for x in d.get('choix') or []:
        k = x.get('image')
        if not isinstance(k, int) or not 0 <= k < len(gardes) or x.get('inconnu_au_premier_plan') or x.get('montre_le_sujet_meme') is not True:
            continue
        c = dict(gardes[k], description=sans_tirets(x.get('description') or '').rstrip('.'))
        if cles is not None and not nomme_le_sujet(c, cles):
            log('plan écarté (il ne nomme pas le sujet) :', c['titre'][:70], '|', c['description'])
            continue
        if c['description'] and c not in sortie:
            sortie.append(c)
    log('plans vidéo retenus :', [(c['source'], c['titre'][:60]) for c in sortie[:combien]])
    return sortie[:combien]


def preparer(c, dossier):
    """Le plan découpé en images 1080 x 1920 (c0001.jpg…). Un plan vertical ou très fin remplit l'écran ; un plan horizontal reste
    entier, net, sur un fond flou de lui même (comme un reportage repris en vertical). Rend le nombre d'images."""
    os.makedirs(dossier, exist_ok=True)
    for f in glob.glob(os.path.join(dossier, 'c*.jpg')):
        os.remove(f)
    debut = min(1.0, c['duree'] * 0.1)  # la première seconde est souvent un fondu ou un carton
    duree = min(SECONDES_MAX, c['duree'] - debut)
    remplir = c['hauteur'] >= c['largeur'] or c['hauteur'] >= 1440
    if remplir:
        vf = f'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps={FPS},scale=out_range=pc,format=yuvj420p'
    else:
        vf = (f'split[a][b];[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=28:2,eq=brightness=-0.10[f];'
              f'[b]scale=1440:-2,crop=1080:ih[p];[f][p]overlay=(W-w)/2:(H-h)/2-60,fps={FPS},scale=out_range=pc,format=yuvj420p')  # 810 de haut : le plan occupe l\'écran
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *LIRE, '-ss', f'{debut:.2f}', '-t', f'{duree:.2f}', '-i', c['url'], '-an', '-vf', vf,
                    '-q:v', '3', os.path.join(dossier, 'c%04d.jpg')], check=True, timeout=600)
    n = len(glob.glob(os.path.join(dossier, 'c*.jpg')))
    if n < FPS * 2:
        raise RuntimeError(f'plan trop court après découpe : {c["titre"]}')
    return n


def repartir(scenes, plans):
    """Règle pure. scenes : [(indice de phrase, durée en s)] des scènes à fond d'image ; plans : [{'n': nombre d'images}].
    Chaque scène prend, dans l'ordre et en tournant entre les plans, la suite d'un plan qui a encore assez d'images ; une scène qu'aucun
    plan ne couvre garde sa photo. Rend {indice de phrase: (indice du plan, première image)}."""
    curseurs, sortie, k = [0] * len(plans), {}, 0
    for i, duree in scenes:
        besoin = int(duree * FPS) + 2
        for essai in range(len(plans)):
            j = (k + essai) % len(plans)
            if plans[j]['n'] - curseurs[j] >= besoin:
                sortie[i] = (j, curseurs[j])
                curseurs[j] += besoin
                k = j + 1
                break
    return sortie
