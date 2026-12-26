"""Le mini documentaire en série (fondateur, 25/12/2026) : des plans CALCULÉS par du code (scenes/*.js), de vraies archives filmées, et des clips déjà
rendus ailleurs, montés sur la voix. À part de la chaîne quotidienne : rien ici n'est publié, aucun service payant n'est appelé, et seule l'étape
« voix » va sur le réseau (la voix gratuite de google_tts.py).

  python3 -I chaine/documentaire.py voix     documentaires/ep01.json     la voix, phrase par phrase, gardée sur le disque
  python3 -I chaine/documentaire.py etat     documentaires/ep01.json     ce qui est prêt, ce qui manque
  python3 -I chaine/documentaire.py calculer documentaires/ep01.json [--lot 3/20] [--minutes 300] [--logiciel] [--minutage fichier.json]
  python3 -I chaine/documentaire.py monter   documentaires/ep01.json [--minutes 60]     habillage, son, mp4, contrôle, planche

Un épisode (documentaires/*.json) : `phrases` (dit, sous_titre, silence_avant, sources) et `plans`. Un plan commence sur une phrase ou un mot (`a`) et
finit où commence le suivant. Sa matière : `scene` (un module de scenes/ et ses réglages), `archive` (un film libre et sa fiche de licence),
`clip` (clips/<nom>.mp4, peu importe qui l'a rendu ; absent, le `repli` prend sa place). Un instant s'écrit en secondes depuis le début du plan, ou
{"mot": "p04:Minuit", "plus": 0.2} : le mot dit par la voix.

Chaque image calculée est rangée sous l'empreinte de sa scène (code, réglages, passes) : elle n'est jamais recalculée, une coupure reprend à
l'image près, changer un plan ne touche pas les autres, et `--lot i/n` partage le calcul entre n machines."""
import glob, hashlib, json, math, os, re, subprocess, sys, tempfile, time
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gabarits')]
import commun, controle, gabarit_video as G, google_tts, medias, sons
from commun import RACINE, TIRETS, log
from images import LIBRES

IPS, L, H = 30, 1080, 1920
PASSES = 16                 # passes par image : bords, ombres douces, flou de mouvement
PLAN_MAXI = 9.0             # secondes : au delà, le plan traîne
# Le rythme validé (fondateur, 26/12/2026 : « un peu trop rapide dans les animation ») : les gestes prennent un quart de temps de plus que leurs réglages
# ne le disent, et la voix, jamais ralentie, laisse de l'air. Un épisode ou un plan peut porter son `rythme` ; 1 rend l'ancien, sans ralenti.
RYTHME = 1.25
AVANCE = .4                 # l'image s'ouvre un peu avant la phrase : son premier geste, et son bruit, tombent dans le silence (jamais plus de la moitié du silence)
PAUSE = .85                 # silence entre deux phrases, sauf `silence_avant` : le geste d'avant se repose, celui d'après commence
AIR, PAUSE_VRAIE = .2, .2  # l'air ajouté (secondes) à chaque pause que la voix fait déjà dans une phrase, à partir d'un cinquième de seconde ; `air` sur la phrase le change
PAQUET = 30                 # images demandées d'un coup au moteur : l'heure est regardée entre deux paquets
MEDIAS = medias.dossier('sortie/documentaires')


def dossier(id_):
    return os.path.join(MEDIAS, id_)


def lire(chemin):
    return json.load(open(chemin, encoding='utf-8'))


def image(dossier_, k):
    return os.path.join(dossier_, f'c{k + 1:04d}.jpg')


def _empreinte(*parts):
    return hashlib.sha256(json.dumps(parts, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:10]


def _contenu(*chemins):
    return [hashlib.sha256(open(os.path.join(RACINE, c), 'rb').read()).hexdigest() for c in chemins]


# ---------- le temps ----------

def temps_des_mots(mots, m):
    """L'instant de chaque mot, au prorata des lettres DITES : « 1896 » s'écrit en quatre signes et se dit en vingt cinq lettres."""
    seg, g = m.get('segments') or [], [x for x in re.split(r'(?<=[,;:.!?…]) ', ' '.join(mots)) if x]
    if len(seg) == len(g) > 1 and any(len(x) > 45 * (b - a) for x, (a, b) in zip(g, seg)):          # plus de 45 lettres par seconde : la voix a respiré ailleurs qu'aux virgules
        m = {**m, 'segments': [[seg[0][0], seg[-1][1]]]}
    return G.temps_des_mots([re.sub(r'\d+', lambda c: 'x' * {1: 3, 2: 9, 3: 19}.get(len(c[0]), 24), w) for w in mots], m)


DATE = re.compile(r"(\d{1,2}(er)?|[IVX]+(e|er))$"), re.compile(r'(janvier|février|mars|avril|mai|juin|juillet|août|septembre|octobre|novembre|décembre|siècles?)\b', re.I)


def dates_entieres(mots):
    """« 1er janvier » et « XIVe siècle » ne font qu'un mot à l'écran : coupés entre deux bandes, on lit « au 1er », puis « janvier » tout seul."""
    r = []
    for w, cle in mots:
        if r and DATE[0].match(r[-1][0]) and DATE[1].match(w): r[-1] = (r[-1][0] + '\u00a0' + w, r[-1][1] or cle)
        else: r.append((w, cle))
    return r


def mots_dits(e, minutage):
    """Chaque mot du film : (mot, début, fin, important). Un mot finit où commence le suivant, ou à la pause qui le suit."""
    r = []
    for p, m in zip(e['phrases'], minutage):
        mots = G.mots_de(p['sous_titre']); t = temps_des_mots([w for w, _ in mots], m); seg = m.get('segments') or [[m['debut'], m['fin']]]
        for k, ((w, cle), a) in enumerate(zip(mots, t)):
            fin = next((s[1] for s in seg if s[0] - .02 <= a < s[1]), m['fin'])
            r.append((w, a, min(fin, t[k + 1]) if k + 1 < len(t) else fin, bool(cle)))
    return r


def temps_du_mot(e, minutage, repere, fin=False):
    """« p04:Minuit » : l'instant où la voix dit ce mot (où elle finit de le dire, avec `fin`). Un mot absent de la phrase est une faute de l'épisode, jamais une approximation."""
    id_, _, mot = repere.partition(':')
    rang = next((k for k, p in enumerate(e['phrases']) if p['id'] == id_), None)
    if rang is None:
        raise ValueError(f'phrase inconnue : {repere}')
    if not mot:
        return minutage[rang]['debut']
    mots = G.mots_de(e['phrases'][rang]['sous_titre'])
    temps, nu = temps_des_mots([w for w, _ in mots], minutage[rang]), lambda w: commun.normaliser(w).strip(' .,;:!?…»«"')
    exact = next((x for (w, _), x in zip(mots, temps) if nu(w) == nu(mot)), None)          # « avance » n'est pas « avant » : le mot exact d'abord
    t = exact if exact is not None else G.instant_du_mot(mot, mots, temps, None)
    if t is None:
        raise ValueError(f'mot « {mot} » absent de la phrase {id_}')
    return next(x[2] for x in mots_dits(e, minutage) if abs(x[1] - t) < .002) if fin else t


def _instants(v, e, minutage, origine, rythme=1):
    """Remplace chaque {"mot": …} des réglages par des secondes depuis `origine`, comptées sur l'horloge de la scène (`rythme` fois plus lente)."""
    if isinstance(v, dict):
        if 'mot' in v and set(v) <= {'mot', 'plus', 'fin'}:
            return round((temps_du_mot(e, minutage, v['mot'], v.get('fin')) - origine) / rythme + v.get('plus', 0), 3)
        return {k: _instants(x, e, minutage, origine, rythme) for k, x in v.items()}
    return [_instants(x, e, minutage, origine, rythme) for x in v] if isinstance(v, list) else v


def derouler(e, minutage):
    """Les plans de l'épisode avec leur début, leur fin (calés sur une image) et leur matière réelle : un clip absent laisse sa place au repli."""
    cale = lambda t: round(round(t * IPS) / IPS, 4)
    debuts, rangs = [], {p['id']: k for k, p in enumerate(e['phrases'])}
    def avance(a):
        k = rangs.get(a, 0); return min(e.get('avance', AVANCE), (minutage[k]['debut'] - minutage[k - 1]['fin']) / 2) if k else 0
    for k, p in enumerate(e['plans']):
        a = p['a']
        t = temps_du_mot(e, minutage, a['mot']) + a.get('plus', 0) if isinstance(a, dict) else temps_du_mot(e, minutage, a) - (0 if ':' in a else avance(a))
        debuts.append(0.0 if k == 0 else cale(max(0, t)))
    fin = cale(minutage[-1]['fin'] + e.get('fin', 3.0))
    sortie = []
    for p, debut, terme in zip(e['plans'], debuts, debuts[1:] + [fin]):
        if terme - debut < 2 / IPS:
            raise ValueError(f'plan {p["id"]} : sans durée')
        q = {k: v for k, v in p.items() if k not in ('repli', 'a')}
        if q['matiere'] == 'clip':
            f = os.path.join(dossier(e['id']), 'clips', q['clip'] + '.mp4')
            if os.path.exists(f):
                q['fichier'] = f
            elif p.get('repli'):
                q = {**{k: v for k, v in q.items() if k not in ('clip', 'mention', 'depuis', 'vitesse', 'cadre')}, 'attend_clip': p['clip'], **p['repli']}
            else:
                raise ValueError(f'plan {p["id"]} : clip {p["clip"]} absent et sans repli')
        q.update(debut=debut, fin=terme, episode=e['id'])
        if q['matiere'] == 'scene': q['rythme'] = r = p.get('rythme', e.get('rythme', RYTHME))
        else: r = 1
        for champ in ('reglages', 'textes', 'sons', 'depuis'):
            if champ in q:
                q[champ] = _instants(q[champ], e, minutage, debut, r if champ in ('reglages', 'sons') else 1)
        for s in q.get('sons', []): s['quand'] = round(s.get('quand', 0) * r, 3)          # un son se pose à l'instant du geste, donc sur l'horloge de la scène
        if q['matiere'] == 'scene':
            q['reglages'] = {'duree': round((terme - debut) / r, 3), **q.get('reglages', {})}
        sortie.append(q)
    return sortie


def nombre_d_images(p):
    return round((p['fin'] - p['debut']) * IPS)


# ---------- ce que l'écran dit de chaque plan ----------

def verifier_fiche(nom, fiche):
    if not LIBRES.match(fiche.get('licence') or '') or not fiche.get('preuve') or not fiche.get('page') or not fiche.get('auteur'):
        raise ValueError(f'archive {nom} : licence libre non prouvée ({fiche.get("licence") or "aucune"})')
    return fiche


def fiche_archive(nom):
    return verifier_fiche(nom, lire(os.path.join(MEDIAS, 'archives', nom, 'fiche.json')))


def mention(p):
    """Un clip généré, ou une scène qui rejoue un événement passé, porte TOUJOURS « Reconstitution » : l'épisode ne peut pas l'enlever."""
    if p['matiere'] == 'clip' or p.get('evenement'):
        return 'Reconstitution'
    return p.get('mention', '')


def credit(p):
    if p['matiere'] != 'archive':
        return ''
    f = fiche_archive(p['archive'])
    return p.get('credit') or f'{f["auteur"]}, {commun.licence_affichee(f["licence"])}'


def textes_montres(e, plans):
    t = [e['serie'], e['titre']] + [re.sub(r'\[\[|\]\]', '', p['sous_titre']) for p in e['phrases']]
    for p in plans:
        t += [mention(p), p.get('credit', '')] + [x.get(k, '') for x in p.get('textes', []) for k in ('texte', 'sous')]
    return [x for x in t if x]


def verifier(e, plans):
    for p in plans:
        if p['fin'] - p['debut'] > p.get('maxi', PLAN_MAXI):
            raise ValueError(f'plan {p["id"]} : {p["fin"] - p["debut"]:.1f} s, trop long')
        if p['matiere'] == 'archive':
            credit(p)
    fautes = [t for t in textes_montres(e, plans) if TIRETS.search(t)]
    if fautes:
        raise ValueError('tiret dans : ' + ' | '.join(fautes))


def sons_mauvais(e, plans, minutage):
    """Peu de sons, propres : un enregistrement libre de la banque, un par geste, jamais deux à la fois, jamais sous un mot important, jamais lancé sur la voix."""
    B, mal, mots = sons.banque(), [], mots_dits(e, minutage); parle = [s for m in minutage for s in m.get('segments') or [[m['debut'], m['fin']]]]
    tous = sorted((p['debut'] + s.get('quand', 0), s['son'], p['id']) for p in plans for s in p.get('sons', []))
    for t, n, p in tous:
        if n not in B: mal.append(f'{p} : « {n} » n’est pas un enregistrement libre de la banque'); continue
        if any(a + .04 < t + .02 and t + .05 < b - .04 for a, b in parle): mal.append(f'{p} : « {n} » à {t:.2f} s commence sous la voix')
        for w, a, b, cle in mots:
            if cle and t < b - .04 and t + B[n]['utile'] > a + .04: mal.append(f'{p} : « {n} » à {t:.2f} s sous le mot « {w} »')
    for (t, n, p), (u, m, _) in zip(tous, tous[1:]):
        if u < t + B.get(n, {'duree': 1})['duree'] + .1: mal.append(f'{p} : « {n} » et « {m} » en même temps ({t:.2f} s)')
    if len(tous) > max(2, plans[-1]['fin'] / 4.5): mal.append(f'trop de sons : {len(tous)} pour {plans[-1]["fin"]:.0f} s')
    return mal


def trier_les_sons(e, plans, minutage):
    """Le robot propose un son par plan ; ceux qui tomberaient mal (sous la voix, l'un sur l'autre, trop nombreux) se retirent, les autres restent."""
    for _ in range(sum(len(p.get('sons', [])) for p in plans)):
        if not sons_mauvais(e, plans, minutage): break
        def sans(p, x): return [{**q, 'sons': [y for y in q['sons'] if y is not x]} if q is p else q for q in plans]
        p, x = min(((p, x) for p in plans for x in p.get('sons', [])), key=lambda c: (len(sons_mauvais(e, sans(*c), minutage)), -(c[0]['debut'] + c[1].get('quand', 0)) if c[1]['son'] != 'cloche' else 1))
        p['sons'] = [y for y in p['sons'] if y is not x]


# ---------- les images des plans ----------

def _mots_des_reglages(v):
    return [x for y in (v.values() if isinstance(v, dict) else v if isinstance(v, list) else []) for x in _mots_des_reglages(y)] or ([v] if isinstance(v, str) else [])


def fichiers_de_scene(nom, reglages=None):
    """Tout ce dont une scène dépend : son module, ceux qu'elle importe, les images de scenes/pere-noel qu'elle nomme entre guillemets, et celles de
    l'épisode que ses réglages nomment (scenes/episodes/<id>/) : une image redessinée fait recalculer son plan, et lui seul."""
    vus, reste = [], ['scenes/moteur.js', 'scenes/moteur.html', f'scenes/{nom}.js']
    while reste:
        f = reste.pop(0)
        if f in vus:
            continue
        vus.append(f)
        code = open(os.path.join(RACINE, f), encoding='utf-8').read()
        reste += [x for x in re.findall(r"from '/(scenes/[\w/.-]+\.js)'", code)]
        noms = set(re.findall(r"'([\w-]+)'", code)) | ({'c1896', 'c1901', 'c1902', 'c1904', 'c1905'} if "'c' +" in code else set())
        vus += [i for n in sorted(noms) for i in (f'scenes/pere-noel/{n}.webp', f'scenes/pere-noel/{n}-encre.webp') if i not in vus and os.path.exists(os.path.join(RACINE, i))]
    r = reglages or {}
    vus += [i for n in sorted(set(_mots_des_reglages(r))) if re.fullmatch(r'\w+', n) for i in (f'scenes/episodes/{r.get("id")}/{n}.webp', f'scenes/episodes/{r.get("id")}/{n}-encre.webp') if os.path.exists(os.path.join(RACINE, i))]
    return vus


def dossier_images(p):
    base = os.path.join(dossier(p['episode']), 'images')
    if p['matiere'] == 'scene':
        cle = _empreinte(_contenu(*fichiers_de_scene(p['scene'], p['reglages'])), p['reglages'], p.get('passes', PASSES), *([p['rythme']] if p.get('rythme', 1) != 1 else []))
    else:
        f = p.get('fichier') or source_archive(p)
        s = os.stat(f)
        cle = _empreinte(f, s.st_size, int(s.st_mtime), p.get('depuis', 0), p.get('vitesse', 1), p.get('cadre', {}), nombre_d_images(p), *([p['mouvement']] if p.get('mouvement') else []))
    return os.path.join(base, f'{p["id"]}-{cle}')


def moteur(demande):
    """Le vrai moteur : Chrome sans tête et Three.js, image par image (gabarits/capture_scene.mjs)."""
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f:
        json.dump(demande, f)
    try:
        r = subprocess.run(['node', os.path.join(RACINE, 'gabarits', 'capture_scene.mjs'), f.name], env={**os.environ, 'FLIT_CHROME': commun.chrome()},
                           capture_output=True, text=True)
    finally:
        os.remove(f.name)
    if r.returncode:
        raise RuntimeError((r.stderr or r.stdout)[-900:])
    return json.loads(r.stdout.strip().splitlines()[-1])


def calculer(plans, rendre=moteur, lot=(1, 1), minutes=None, maintenant=time.time, logiciel=False):
    """Calcule les images qui manquent. Rend True quand le lot est complet, False quand l'heure l'a arrêté (relancer reprend)."""
    depart, rang, (i, n) = maintenant(), 0, lot
    for p in [p for p in plans if p['matiere'] == 'scene']:
        d, total = dossier_images(p), nombre_d_images(p)
        miennes = [k for k in range(total) if (rang + k) % n == i - 1]
        rang += total
        manquent = [k for k in miennes if not os.path.exists(image(d, k))]
        for j in range(0, len(manquent), PAQUET):
            if minutes is not None and maintenant() - depart > minutes * 60:
                log('arrêt à l’heure : il reste des images, relancer la même commande')
                return False
            paquet = manquent[j:j + PAQUET]
            r = rendre({'scene': p['scene'], 'reglages': p['reglages'], 'passes': p.get('passes', PASSES), 'ips': IPS, 'rythme': p.get('rythme', 1), 'largeur': L, 'hauteur': H,
                        'images': paquet, 'dossier': d, 'logiciel': logiciel})
            log(p['id'], f'{j + len(paquet)}/{len(manquent)}', r or '')
    return True


def source_archive(p):
    return next(iter(sorted(glob.glob(os.path.join(MEDIAS, 'archives', p['archive'], 'original.*')))), None) or sys.exit(f'archive absente : {p["archive"]}')


def cadence(f):
    a, b = subprocess.run(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=avg_frame_rate', '-of', 'csv=p=0', f],
                          capture_output=True, text=True, check=True).stdout.strip().strip(',').split('/')
    return float(a) / float(b)


def filtre_d_images(p, ips_source):
    """Le filtre ffmpeg d'un clip ou d'une archive. Un clip de moins de 25 images par seconde (16 pour les petits modèles) reçoit des images
    intermédiaires calculées d'après le mouvement ; répétées, elles saccadent. Agrandi en dernier, puis un peu de netteté."""
    c, v = p.get('cadre', {}), p.get('vitesse', 1)
    vif = p.get('mouvement') == 'vif'    # un mouvement rapide : aucune image inventée, chaque image montrée deux fois à cadence régulière
    lent = p['matiere'] == 'clip' and ips_source * v < 25 and not vif
    vitesse = f'setpts=PTS/{v},' + (f'minterpolate=fps={IPS}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1' if lent else f'fps={IPS}')
    if p['matiere'] == 'clip' and vif and 13 <= ips_source * v < 20:
        vitesse = f'setpts=PTS*{ips_source / (IPS / 2):.6f},fps={IPS // 2},fps={IPS}'
    x, y, couleur = c.get('x', .5), c.get('y', .5), ',eq=' + c['eq'] if c.get('eq') else ''
    if c.get('film'):    # un film ancien 4:3 : une fenêtre 4:5 sur son propre reflet flou, au lieu d'être agrandi trois fois
        return (f'[0:v]{vitesse}{couleur},split[a][b];[a]crop=ih*9/16:ih:(iw-ow)*{x}:0,scale={L // 8}:{H // 8},gblur=6,scale={L}:{H}:flags=bicubic,eq=brightness=-.12:saturation=.7[f];'
                f'[b]crop=ih*4/5*.94:ih*.94:(iw-ow)*{x}:(ih-oh)*{y},hqdn3d=2:1:3:3,scale={L}:1350:flags=lanczos,unsharp=5:5:.5[v];[f][v]overlay=0:{c.get("haut", 250)}')
    z = c.get('zoom', 1)
    return (f"[0:v]{vitesse}{couleur},crop='min(iw,ih*9/16)/{z}':'min(ih,iw*16/9)/{z}':(iw-ow)*{x}:(ih-oh)*{y},scale={L}:{H}:flags=lanczos"
            + (',unsharp=5:5:.6:3:3:0' if p['matiere'] == 'clip' else ''))


def decouper(p):
    """Un clip ou une archive en images 1080 x 1920."""
    d, n = dossier_images(p), nombre_d_images(p)
    if os.path.exists(image(d, n - 1)):
        return d
    f = p.get('fichier') or source_archive(p)
    os.makedirs(d, exist_ok=True)
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', str(p.get('depuis', 0)), '-i', f, '-an', '-filter_complex', filtre_d_images(p, cadence(f)),
                    '-frames:v', str(n), '-q:v', '2', os.path.join(d, 'c%04d.jpg')], check=True)
    faites = len(glob.glob(os.path.join(d, 'c*.jpg')))
    if faites < n - 5:
        raise ValueError(f'plan {p["id"]} : la source ne donne que {faites} images sur {n}')
    for k in range(faites, n):                      # quelques images de moins que prévu : la dernière est tenue
        open(image(d, k), 'wb').write(open(image(d, faites - 1), 'rb').read())
    return d


# ---------- l'habillage ----------

CSS = f"""
.st{{top:1395px}} .st .b{{background:none;font-size:78px;line-height:1.1;color:rgba(255,255,255,.62);-webkit-text-stroke:15px {G.ENCRE};paint-order:stroke fill;letter-spacing:-.5px}}
.serie{{position:absolute;left:54px;top:150px;display:flex;align-items:center;gap:16px;z-index:900;font-weight:900;font-size:31px;letter-spacing:1.5px;color:#fff}}
.serie b{{background:{G.JAUNE};color:{G.ENCRE};padding:7px 16px;border-radius:12px;font-weight:900}} .serie span{{background:rgba(22,29,51,.62);padding:7px 14px;border-radius:12px}}
.mention{{position:absolute;left:54px;top:222px;z-index:900;font-weight:800;font-size:27px;color:#fff;background:rgba(8,11,22,.62);padding:8px 18px;border-radius:12px}}
.date{{position:absolute;left:0;right:0;text-align:center;z-index:41}} .date span{{display:inline-block;background:{G.PAPIER};color:{G.ENCRE};font-weight:900;font-size:66px;padding:16px 38px;border-radius:26px;box-shadow:0 12px 0 {G.ORANGE},0 30px 60px rgba(0,0,0,.35)}}
.annee{{position:absolute;left:54px;font-weight:900;font-size:150px;letter-spacing:-5px;color:{G.PAPIER};z-index:40;text-shadow:0 8px 40px rgba(0,0,0,.55)}}
@keyframes part{{from{{opacity:1}}to{{opacity:0}}}}
@keyframes ouvre{{from{{clip-path:inset(0 100% 0 0)}}to{{clip-path:inset(0 0 0 0)}}}}
"""


# L'habit « papier » : des bandes de papier crème coupées aux ciseaux, chaque mot imprimé quand la voix le dit, le mot clé en rouge.
POLICE_PAPIER = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Abril+Fatface&amp;display=block">'
CSS_PAPIER = f"""
.st{{top:1328px;align-items:flex-start}} .st .b{{background:#FAF0DB;color:rgba(28,25,23,.3);-webkit-text-stroke:0;font-size:70px;line-height:1.16;letter-spacing:-.5px;padding:18px 34px 22px;border-radius:0;box-shadow:0 3px 0 #B9A68A,0 16px 30px rgba(0,0,0,.5);clip-path:none;transform:rotate(-.6deg)}}
.serie span{{background:#FAF0DB;color:#1C1917;border-radius:0;letter-spacing:1px;font-family:"Abril Fatface",serif;font-weight:400;font-size:33px;padding:9px 20px 11px;box-shadow:0 2px 0 #B9A68A,0 8px 18px rgba(0,0,0,.45);transform:rotate(-1deg)}}
.mention{{top:1541px;right:54px;width:fit-content;font-size:27px;line-height:1.3;border-radius:0;background:rgba(20,17,16,.66)}}
/* La zone du texte : le bas de l'image s'assombrit, l'action se joue au dessus. Les bandes ne couvrent plus jamais le dessin. */
.zone{{position:absolute;left:0;right:0;bottom:0;height:760px;background:linear-gradient(to bottom,rgba(20,13,10,0),rgba(20,13,10,.34) 34%,rgba(16,10,8,.5) 66%,rgba(14,9,7,.62));z-index:2}}
@keyframes encre{{from{{color:rgba(28,25,23,.3)}}to{{color:#1C1917}}}} @keyframes encreR{{from{{color:rgba(28,25,23,.3)}}to{{color:#C4161C}}}}
"""


def _texte(x):
    t, y, taille = x.get('quand', 0) + x['_origine'], x.get('y', 760), x.get('taille')
    genre = x.get('type', 'date')
    if genre == 'geant':
        bloc = G.geant(x, t, y)
        if taille:
            bloc = re.sub(r'font-size:\d+px;color', f'font-size:{taille}px;color', bloc)
    elif genre == 'tampon':
        bloc = G.tampon(x, t, y)
    elif genre == 'annee':
        bloc = f'<div class="annee" style="top:{y}px;{G.anim("ouvre", .5, t, "cubic-bezier(.2,.8,.2,1)")}">{G.E(x["texte"])}</div>'
    elif genre == 'castor':
        l = x.get('largeur', 460)
        bloc = (f'<div style="position:absolute;left:{x.get("x", 540) - l // 2}px;top:{y}px;z-index:42;{G.anim("monte", .7, t, G.RESSORT)}">'
                f'<canvas class="boucle" width="480" height="480" data-src="/scenes/castor/{x["pose"]}.webp" data-debut="{t:.3f}" style="width:{l}px;height:{l}px"></canvas></div>')
    else:
        bloc = f'<div class="date" style="top:{y}px;{G.anim("pop", .45, t, G.RESSORT)}"><span{f" style=font-size:{taille}px" if taille else ""}>{G.E(x["texte"])}</span></div>'
    return f'<div style="position:absolute;inset:0;z-index:41;animation:part .18s linear {x["jusqua"] + x["_origine"]:.3f}s 1 both">{bloc}</div>' if x.get('jusqua') else bloc


def page(e, p, minutage):
    """La page d'un plan : ses images au fond, les textes et les sous titres dits pendant ce plan, l'étiquette de la série ; la mention et le crédit pour un clip ou une archive seulement."""
    st = []
    for ph, m in zip(e['phrases'], minutage):
        if ph.get('sans_sous_titre') or m['fin'] + .4 < p['debut'] or m['debut'] - .1 > p['fin']:
            continue
        mots = dates_entieres(G.mots_de(ph['sous_titre']))
        st.append(G.sous_titres(mots, temps_des_mots([w for w, _ in mots], m), m['fin'] + .16))
    papier = e.get('habit') == 'papier'
    if papier:
        st = [x.replace('animation:allumeJ', 'animation:encreR').replace('animation:allume', 'animation:encre') for x in st]
    numero = f'<b>{e["numero"]}/{e["sur"]}</b>' if e.get('sur') else ''
    pied = '' if p['matiere'] == 'scene' else ' · '.join(x for x in (mention(p), credit(p)) if x)      # une scène ne porte RIEN de légal : la fiche et la légende le disent
    textes = ''.join(_texte({**x, '_origine': p['debut']}) for x in p.get('textes', []))
    return (f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>{G.E(p["id"])}</title>{G.POLICES}{POLICE_PAPIER if papier else ""}<style>{G.CSS}{CSS}{CSS_PAPIER if papier else ""}</style></head><body><div id="v">'
            f'<img id="fond" style="position:absolute;inset:0;width:{L}px;height:{H}px">{'<div class="zone"></div>' if papier and p['matiere'] == 'scene' else ''}{textes}'
            +             ('' if p.get('sans_serie') else f'<div class="serie">{numero}<span>{G.E(e["serie"] if papier else e["serie"].upper())}</span></div>')
            + (f'<div class="mention"{" style=font-size:22px" if len(pied) > 58 else ""}>{G.E(pied)}</div>' if pied else '') + ('' if p.get('sans_sous_titres') else ''.join(st)) + '</div></body></html>')


def habiller(e, p, minutage, rendre=moteur, minutes=None, depart=None):
    """Pose l'habillage sur les images du plan ; rend le dossier des images finies. Même règle : ce qui est fait ne se refait pas."""
    fond = dossier_images(p) if p['matiere'] == 'scene' else decouper(p)
    html = page(e, p, minutage)
    d = os.path.join(dossier(e['id']), 'montees', f'{p["id"]}-{_empreinte(html, fond, _contenu("gabarits/capture_scene.mjs"))}')
    n = nombre_d_images(p)
    manque = [k for k in range(n) if not os.path.exists(image(d, k))]
    if manque:
        absentes = [k for k in range(n) if not os.path.exists(image(fond, k))]
        if absentes:
            raise ValueError(f'plan {p["id"]} : {len(absentes)} images pas encore calculées')
        os.makedirs(d, exist_ok=True)
        open(os.path.join(d, 'page.html'), 'w').write(html)
        for j in range(0, len(manque), 90):
            if minutes is not None and time.time() - depart > minutes * 60:
                raise SystemExit('arrêt à l’heure : relancer la même commande pour finir')
            r = rendre({'page': os.path.join(d, 'page.html'), 'fond': fond, 'debut': p['debut'], 'images': manque[j:j + 90], 'ips': IPS, 'dossier': d, 'largeur': L, 'hauteur': H})
        log('habillé', p['id'], n, 'images', r)
    return d


def legende(e, plans):
    films = {p['archive']: fiche_archive(p['archive']) for p in plans if p['matiere'] == 'archive'}
    lignes = [f'{e["titre"]} ({e["serie"]}' + (f', épisode {e["numero"]} sur {e["sur"]})' if e.get('sur') else ')')]
    if any(p['matiere'] == 'clip' for p in plans):
        lignes.append('Des images marquées « Reconstitution » ont été créées par IA.')
    departs = sorted({p['source_image'] for p in plans if p['matiere'] == 'clip' and p.get('source_image')})
    if departs:
        lignes.append("D'après la photo : " + ' ; '.join(departs))
    if films:
        lignes.append('Archives : ' + ' ; '.join(f'{f["titre"].rsplit(".", 1)[0]}, {f["auteur"]}, {f["licence"]}' for f in films.values()))
    return commun.sans_tirets('\n'.join(lignes))


# ---------- la voix et le son ----------

def _sans_blancs(brut):
    """La voix rend un tiers de seconde de blanc avant et après chaque phrase : coupé, c'est le montage qui décide des silences."""
    f = brut[:-4] + '-net.wav'
    if not os.path.exists(f):
        m = google_tts.morceaux_de_voix(brut, google_tts.duree(brut))
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-ss', f'{max(0, m[0][0] - .08):.3f}', '-to', f'{m[-1][1] + .12:.3f}', '-i', brut, f], check=True)
    return f


def aerer(segments, air):
    """L'air ajouté dans une phrase, là où la voix marque déjà une vraie pause : [(où couper, durée)], et les morceaux parlés, intacts, à leur nouvelle place."""
    coupes, neufs, plus = [], [], 0.0
    for k, (a, b) in enumerate(segments):
        if air and k and a - segments[k - 1][1] >= PAUSE_VRAIE:
            coupes.append((round((a + segments[k - 1][1]) / 2, 3), air)); plus += air
        neufs.append([round(a + plus, 3), round(b + plus, 3)] if plus else [a, b])
    return coupes, neufs


def _aeree(f, coupes):
    """La phrase avec ses silences allongés, au millième ; la voix elle même n'est ni ralentie ni refaite."""
    if not coupes: return f
    g = f'{f[:-4]}-{_empreinte(coupes)}.wav'
    if not os.path.exists(g):
        bornes = [0] + [c for c, _ in coupes] + [None]; n = len(coupes) + 1
        fil = [f'[0:a]asplit={n}' + ''.join(f'[e{k}]' for k in range(n))]
        for k in range(n):
            fin, silence = f':end={bornes[k + 1]}' if bornes[k + 1] else '', f',apad=pad_dur={coupes[k][1]}' if k < n - 1 else ''
            fil.append(f'[e{k}]atrim=start={bornes[k]}{fin},asetpts=PTS-STARTPTS{silence}[m{k}]')
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', f, '-filter_complex', ';'.join(fil) + ';' + ''.join(f'[m{k}]' for k in range(n)) + f'concat=n={n}:v=0:a=1[s]', '-map', '[s]', g], check=True)
    return g


def faire_voix(e, dire=None):
    """La voix gratuite, une phrase à la fois : une phrase déjà dite (même texte, même voix, même vitesse) n'est pas redemandée."""
    d = os.path.join(dossier(e['id']), 'voix')
    os.makedirs(d, exist_ok=True)
    cle, voix = None, google_tts.voix_complete(e['voix'])
    t, minutage, morceaux = 0.0, [], []
    for p in e['phrases']:
        brut = os.path.join(d, f'{p["id"]}-{_empreinte(p.get("lu", p["dit"]), voix, e["vitesse"])}.wav')
        if not os.path.exists(brut):
            cle = cle or os.environ.get('GOOGLE_TTS_CLE', '').strip() or open(os.path.expanduser('~/flit-google-tts-cle.txt')).read().strip()
            son = (dire or google_tts.dire)(p.get('lu', p['dit']), voix, e['vitesse'], cle)
            open(brut, 'wb').write(son)
        f = _sans_blancs(brut)
        coupes, parle = aerer(google_tts.morceaux_de_voix(f, google_tts.duree(f)), p.get('air', e.get('air', AIR)))
        f = _aeree(f, coupes); duree = google_tts.duree(f)
        t += p.get('silence_avant', e.get('pause', PAUSE) if minutage else 0)
        minutage.append({'id': p['id'], 'debut': round(t, 3), 'fin': round(t + duree, 3), 'segments': [[round(t + a, 3), round(t + b, 3)] for a, b in parle]})
        morceaux.append((round(t, 3), f))
        t += duree
    json.dump(minutage, open(os.path.join(d, 'minutage.json'), 'w'), indent=1)
    return minutage, morceaux


# La boîte à musique s'éteint entre deux notes (jusqu'à 30 dB) : un peu de salle et une main qui retient les attaques la rendent basse ET continue.
TENUE = 'aecho=.9:.8:170|340|510|760:.5|.38|.28|.2,acompressor=threshold=-34dB:ratio=3:attack=25:release=350:knee=6,volume=3dB'


def mixer(e, plans, minutage, sortie):
    """Voix, bruitages de la banque, ambiance de chaque plan et nappe. Les bruitages se règlent sur la voix mesurée (sons.SOUS_LA_VOIX) ; la nappe reste
    basse et continue, à peine plus douce sous la voix. Tout le film est monté du même gain jusqu'à 14 LUFS négatifs : rien ne pompe."""
    total = plans[-1]['fin']
    entrees, filtres, pistes = [], [], {'voix': [], 'bruits': [], 'fonds': []}

    def ajouter(f, t, gain, groupe, fondu=None, boucle=None, entree=None):
        k = entrees.count('-i')
        entrees.extend((['-stream_loop', '-1'] if boucle else []) + ['-i', f])
        duree = f'atrim=0:{boucle:.3f},' if boucle else ''
        fd = f'afade=t=in:d={entree or fondu},afade=t=out:st={max(0, boucle - fondu):.3f}:d={fondu},' if fondu and boucle else ''
        filtres.append(f'[{k}:a]aresample=48000,aformat=channel_layouts=stereo,{duree}{fd}volume={gain}dB,adelay={max(0, round(t * 1000))}:all=1[s{k}]')
        pistes[groupe].append(f'[s{k}]')
    mix = lambda noms, nom: f'{"".join(noms)}amix=inputs={len(noms)}:normalize=0:duration=longest[{nom}]'
    ffmpeg = lambda f, x: subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', *entrees, '-filter_complex', ';'.join(f), '-map', '[m]', '-ar', '48000', '-c:a', 'pcm_s16le' if x == sortie else 'pcm_f32le', x], check=True)
    voix, brut = sortie[:-4] + '-voix.wav', sortie[:-4] + '-brut.wav'
    for t, f in faire_voix(e)[1]:
        ajouter(f, t, 0, 'voix')
    ffmpeg(filtres + [mix(pistes['voix'], 'v0'), f'[v0]highpass=f=70,acompressor=threshold=-18dB:ratio=2.5:attack=8:release=120:makeup=2,apad=whole_dur={total:.3f}[m]'], voix)
    parle = sons.niveau_parle(voix); entrees, filtres = ['-i', voix], ['[0:a]asplit[v][clef]']; B = sons.banque()
    for p in plans:
        for s in p.get('sons', []):
            ajouter(sons.chemin(s['son']), p['debut'] + s.get('quand', 0), sons.gain_du_son(s['son'], parle, s.get('ecart', 0)) if s['son'] in B else s.get('gain', -8), 'bruits')
        if p.get('ambiance'):
            ajouter(sons.chemin(p['ambiance']), max(0, p['debut'] - .15), p.get('ambiance_gain', -20), 'fonds', .3, p['fin'] - p['debut'] + .3)
    for n in e.get('nappes', []):
        a, b = [temps_du_mot(e, minutage, x['mot']) + x.get('plus', 0) if isinstance(x, dict) else x for x in (n['de'], n.get('a', total))]
        f, fondu = sons.chemin(n['son']), n.get('fondu', 1.0); tour = google_tts.duree(f) - sons.RESONANCE if n['son'].startswith('boite_') and not e.get('anciens_sons') else b - a
        for k in range(max(1, math.ceil((b - a) / tour))):                       # la reprise tombe en mesure, pendant que la dernière note du tour d'avant s'éteint
            ajouter(f, a + k * tour, n.get('gain', -20), 'fonds', fondu, min(b - a - k * tour, tour + sons.RESONANCE) if tour < b - a else b - a, .01 if k else None)
    suite = '[v]'
    if pistes['bruits']:
        filtres.append(mix(pistes['bruits'], 'b')); suite += '[b]'
    if pistes['fonds']:
        filtres += [mix(pistes['fonds'], 'f00'), f"[f00]{'anull' if e.get('anciens_sons') else TENUE}[f0]", '[f0][clef]sidechaincompress=threshold=.03:ratio=2:attack=120:release=900[f]']; suite += '[f]'
    else:
        filtres.append('[clef]anullsink')
    ffmpeg(filtres + [f'{suite}amix=inputs={suite.count("[")}:normalize=0:duration=longest,atrim=0:{total:.3f},apad=whole_dur={total:.3f},afade=t=out:st={total - .5:.3f}:d=0.5[m]'], brut)
    j = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', brut, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
    mesure = float(re.findall(r'I:\s*(-?[\d.]+) LUFS', j)[-1]); entrees = ['-i', brut]
    ffmpeg([f'[0:a]volume={min(24, -14 - mesure):.2f}dB,alimiter=limit=.82:attack=4:release=80:level=0,aresample=48000[m]'], sortie)
    json.dump({'voix_db': round(parle, 1), 'sous_la_voix_db': sons.SOUS_LA_VOIX, 'gain_final_db': round(-14 - mesure, 2)}, open(sortie[:-4] + '-niveaux.json', 'w'))


def monter(e, minutes=None, rendre=moteur):
    minutage, _ = faire_voix(e)
    plans = derouler(e, minutage)
    verifier(e, plans)
    if e.get('sons_tries'): trier_les_sons(e, plans, minutage)
    mal = [] if e.get('anciens_sons') else sons_mauvais(e, plans, minutage)
    if mal: raise ValueError('bruitages : ' + ' ; '.join(mal))
    d, depart = dossier(e['id']), time.time()
    dossiers = [habiller(e, p, minutage, rendre, minutes=minutes, depart=depart) for p in plans]
    liste = os.path.join(d, 'images.txt')
    with open(liste, 'w') as f:
        f.writelines(f"file '{image(x, k)}'\nduration {1 / IPS:.6f}\n" for x, p in zip(dossiers, plans) for k in range(nombre_d_images(p)))
    son, mp4 = os.path.join(d, 'son.wav'), os.path.join(d, f'{e["id"]}-maquette.mp4')
    mixer(e, plans, minutage, son)
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', liste, '-i', son, '-r', str(IPS), '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-maxrate', '13M', '-bufsize', '26M',
                    '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p', '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709',
                    '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', mp4], check=True)
    planche = os.path.join(d, f'{e["id"]}-planche.jpg')
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', mp4, '-vf', f'fps={e.get('planche', .5)}:start_time=0,scale=270:-2,tile=8x{math.ceil(plans[-1]["fin"] * e.get('planche', .5) / 8)}:padding=6', '-frames:v', '1', '-q:v', '3', planche], check=True)
    open(os.path.join(d, 'legende.txt'), 'w').write(legende(e, plans))
    return mp4, planche, controle.mesurer(mp4)


def etat(e, plans):
    for p in plans:
        n = nombre_d_images(p)
        faites = sum(os.path.exists(image(dossier_images(p), k)) for k in range(n))
        print(f'{p["debut"]:6.2f} {p["fin"] - p["debut"]:4.1f} s  {p["id"]:<16} {p["matiere"]:<8} {p.get("scene") or p.get("archive") or p.get("clip"):<16} {faites:>3}/{n}'
              + (f'  attend le clip {p["attend_clip"]}' if p.get('attend_clip') else ''))


def main(args):
    if len(args) < 2:
        sys.exit(__doc__)
    option = lambda nom, defaut=None: args[args.index(nom) + 1] if nom in args else defaut
    quoi, e = args[0], lire(args[1])
    minutes = float(option('--minutes')) if '--minutes' in args else None
    if quoi == 'voix':
        m, _ = faire_voix(e)
        return print(len(m), 'phrases,', m[-1]['fin'], 's')
    if quoi == 'monter':
        return print(json.dumps(monter(e, minutes), ensure_ascii=False))
    # le minutage de la voix est rangé avec l'épisode : une machine sans clé (GitHub Actions) calcule les plans sans demander la voix
    a_cote = args[1].replace('.json', '.minutage.json')
    m = lire(option('--minutage') or (a_cote if os.path.exists(a_cote) else os.path.join(dossier(e['id']), 'voix', 'minutage.json')))
    plans = derouler(e, m)
    if quoi == 'etat':
        return etat(e, plans)
    if quoi == 'calculer':
        verifier(e, plans)
        i, n = map(int, option('--lot', '1/1').split('/'))
        return print('lot complet' if calculer(plans, lot=(i, n), minutes=minutes, logiciel='--logiciel' in args) else 'lot incomplet')
    sys.exit(__doc__)


if __name__ == '__main__':
    main(sys.argv[1:])
