"""Les contrôles d'un documentaire avant l'envoi : doc_regles.peut_publier n'ouvre la porte que si TOUS sont bons. Chacun rend {'ok', 'dit'}."""
import json, os, re, subprocess
import commun, controle, doc_regles as R
from commun import RACINE, TIRETS, log
from doc_texte import critiques, lu, pages_plates

DUREE = (35.0, 60.5)
SOUS_TITRES, SERIE, BORD = 1322, 212, 8        # pixels : le haut des sous titres, le bas du nom de la série, la marge des côtés


def _rend(mal): return {'ok': not mal, 'dit': ' ; '.join(mal)[:900]}


# ---------- les textes à l'écran ----------

def textes_mal_places(images, serie):
    """`images` : pour chaque instant regardé, la place de chaque texte de la scène. Un texte doit se lire EN ENTIER, à trois relevés au moins, plus d'une demi seconde."""
    mal, haut = [], SERIE if serie else 0
    entier = lambda b: b['vu'] and b['x0'] >= BORD and b['x1'] <= 1080 - BORD and b['y0'] >= haut and b['y1'] <= SOUS_TITRES
    dedans = lambda b: b['vu'] and b['x1'] > 60 and b['x0'] < 1020
    for k, b in enumerate(images[0] if images else []):
        n = sum(entier(i[k]) for i in images)
        if n < 3: v = max((i[k] for i in images), key=lambda x: (x['vu'], -abs((x['x0'] + x['x1']) / 2 - 540))); mal.append(f"« {b['texte']} » ne se lit pas en entier ({', '.join(str(round(v[c])) for c in ('x0', 'x1', 'y0', 'y1'))}{'' if v['vu'] else ', jamais montré'})")
    for a in range(len(images[0]) if images else 0):
        for b in range(a):
            n = 0
            for i in images:
                p, q = i[a], i[b]
                if not (dedans(p) and dedans(q)): continue
                c = max(0, min(p['x1'], q['x1']) - max(p['x0'], q['x0'])) * max(0, min(p['y1'], q['y1']) - max(p['y0'], q['y0'])); aire = lambda r: (r['x1'] - r['x0']) * (r['y1'] - r['y0'])
                n += c > .45 * min(aire(p), aire(q))
            if n > 1: mal.append(f"« {images[0][a]['texte']} » et « {images[0][b]['texte']} » se couvrent")
    return mal


def presente(b):
    """Une chose de la scène est vraiment là : dans le cadre pour moitié au moins, et assez grande pour qu'on la voie (couchée, elle n'est qu'un trait)."""
    l, h = min(b['x1'], 1080) - max(b['x0'], 0), min(b['y1'], 1920) - max(b['y0'], 0)
    return b['vu'] and l > 90 and h > 45 and l * h > .5 * (b['x1'] - b['x0']) * (b['y1'] - b['y0'])


def trop_vide(la):
    """`la` : à chaque relevé (toutes les 7 images), une chose est elle visible ? Plus de sept dixièmes de seconde sans rien : une arche vide."""
    n = pire = 0
    for v in la: n = 0 if v else n + 1; pire = max(pire, n)
    return f'le plan reste vide {pire * 7 / 30:.1f} s, un objet doit être là' if pire > 2 else ''


def relever(plans, moteur, dossier, logiciel=True):
    """La place des textes de chaque plan, quatre fois par seconde, sur un rendu minuscule : quelques secondes par plan, avant les heures de calcul."""
    import shutil
    r = {}
    for p in [p for p in plans if p['matiere'] == 'scene']:
        d = os.path.join(dossier, p['id']); shutil.rmtree(d, ignore_errors=True); n = round((p['fin'] - p['debut']) * 30)
        x = moteur({'scene': p['scene'], 'reglages': p['reglages'], 'passes': 1, 'ips': 30, 'rythme': p.get('rythme', 1), 'largeur': 216, 'hauteur': 384, 'images': list(range(4, n, 7)), 'dossier': d, 'logiciel': logiciel, 'textes': True})
        r[p['id']] = {'serie': not p.get('sans_serie'), 'images': [[{**b, **{c: b[c] * 5 for c in ('x0', 'x1', 'y0', 'y1')}} for b in i] for i in x['textes']], 'choses': [p['scene'] != 'doc' or any(presente({**b, **{c: b[c] * 5 for c in ('x0', 'x1', 'y0', 'y1')}}) for b in i) for i in x['choses']]}
    return r


def ecran(releve): return _rend([f'{k} : {m}' for k, v in releve.items() for m in textes_mal_places(v['images'], v['serie']) + [x for x in [trop_vide(v.get('choses') or [])] if x]])


def bandes_mauvaises(bandes): return [f"sous titre trop grand : « {b['texte'][:40]} » {b['l']}x{b['h']}" for b in bandes if b['l'] > 980 or b['h'] > 206]


# ---------- le film fini ----------

def film(mp4):
    """Durée, son et image, mesurés par ffmpeg."""
    s = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration,size:stream=codec_name,width,height', '-of', 'json', mp4], capture_output=True, text=True, check=True).stdout)
    t, v = float(s['format']['duration']), next(x for x in s['streams'] if x.get('width')); d = []
    if not DUREE[0] <= t <= DUREE[1]: d.append(f'{t:.1f} s, il faut {DUREE[0]:.0f} à {DUREE[1]:.0f}')
    if (v['width'], v['height'], v['codec_name']) != (1080, 1920, 'h264'): d.append(f'format {v}')
    if int(s['format']['size']) > 99e6: d.append('plus de 99 Mo')
    j = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-i', mp4, '-vf', 'scale=270:-2,freezedetect=n=0.0008:d=1.2', '-af', 'loudnorm=print_format=summary', '-f', 'null', '-'], capture_output=True, text=True).stderr
    fort = re.search(r'Input Integrated:\s*(-?[\d.]+)', j); crete = re.search(r'Input True Peak:\s*([+-]?[\d.]+)', j); mes = controle.mesurer(mp4)
    son = [f"{x['type']} à {x['instant']}" for x in mes if x['type'] != 'image_noire']
    if not fort or not -17 <= float(fort.group(1)) <= -11: son.append(f"niveau {fort and fort.group(1)} LUFS")
    if crete and float(crete.group(1)) > 0: son.append(f'crête {crete.group(1)} dB')
    fige = [f'image figée à {float(x):.1f} s' for x in re.findall(r'freeze_start: ([\d.]+)', j)]
    return {'duree': _rend(d), 'son': _rend(son), 'image': _rend(fige + [f"{x['type']} à {x['instant']}" for x in mes if x['type'] == 'image_noire'])}


def entendre(fichier):
    """La voix du film, transcrite sur la machine par un modèle libre (Whisper small, MIT)."""
    import numpy as np                                                     # le son est lu par ffmpeg : la lecture de faster_whisper casse à chaque nouvelle version de sa bibliothèque « av » (25/12/2026)
    from faster_whisper import WhisperModel
    son = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', fichier, '-f', 'f32le', '-ac', '1', '-ar', '16000', '-'], capture_output=True, check=True).stdout, np.float32)
    s, _ = WhisperModel('small', device='cpu', compute_type='int8').transcribe(son, language='fr', beam_size=5, initial_prompt='Flit, quiz de culture générale.')
    return ' '.join(x.text.strip() for x in s)


def voix(episode, fichier, entendu=None):
    t = ' '.join(p['dit'] for p in episode['phrases']); e = entendu if entendu is not None else entendre(fichier); mal = R.voix_fidele(t, e); log('entendu :', e); n = len(R.mots(t))
    graves = [m for m in mal if re.search(r'\d', m)]                      # une date mal dite arrête tout ; un petit mot mal ENTENDU par la machine, non
    return {**_rend(graves + (mal if len(mal) > max(2, n * .04) else [])), 'ecarts': mal, 'entendu': e}


# ---------- le fond ----------

def fond(d, pages, question):
    m = critiques(d['texte'], d['faits'], pages_plates(pages), question) + [f"phrase {i + 1} : {r}" for i, r in R.phrases_mal_prouvees(d['texte'], d['faits'], pages_plates(pages))]
    lic = [f"{x['nom']} : licence « {x['licence']} »" for x in d.get('documents') or [] if not R.licence_permise(x['licence']) or not x.get('page')]
    vus = {x['nom'] for x in d['images']} | {p.get('document') for p in d['decoupage']['plans'] if p.get('document')}; jug = d.get('jugements') or {}
    img = [f"{n} : {(jug.get(n) or {}).get('dit') or 'jamais regardée'}" for n in sorted(vus) if n and not (jug.get(n) or {}).get('ok')]
    return {'preuves': _rend(m), 'licences': _rend(lic), 'images_justes': _rend(img), 'relecture': _rend([] if d.get('auditeur') and (d.get('note') or 0) >= 6 else [f"note {d.get('note')}, auditeur : {d.get('auditeur')}"])}


# ---------- les légendes : assemblées, jamais inventées ----------

def legendes(question, texte, faits, docs, ia):
    P = texte['phrases']; rep = ' '.join(p['dit'] for p in P if p['role'] == 'reponse'); recit = ' '.join(p['dit'] for p in P[1:]); mots = [commun.normaliser(w) for w in re.findall(r"[A-Za-zÀ-ÿ]{5,}", question)]
    tags = '#pourquoi #culturegenerale #histoire ' + ' '.join('#' + m for m in dict.fromkeys(mots) if m not in ('pourquoi', 'origine', 'vient', 'comment', 'commence'))
    im = ('Dessins générés par IA. ' if ia else '') + ('Œuvres : ' + ' ; '.join(x['credit'] for x in docs) + '.' if docs else ''); sites = sorted({re.sub(r'^www\.', '', __import__('urllib.parse').parse.urlsplit(s['url']).hostname) for f in faits.values() for s in f['sources']})
    nu = question.rstrip(' ?')
    return {'tiktok': f"{question} La réponse complète en moins d'une minute, avec les preuves. Et toi, tu le savais ?\n\n{im}\n\n{tags}",
            'instagram': f"{question}\n\n{recit}\n\nEnvoie cette vidéo à quelqu'un qui aime les histoires vraies.\n\n{im}\n\n{tags}",
            'youtube': {'titre': question[:100], 'description': f"{question} {recit}\n\nD'où ça vient ? Une question de culture générale, une réponse complète.\n\nSources : {', '.join(sites)}.\n\n{im}\n\nFlit, le quiz de culture générale : https://flitnco.com\n\n{tags}"},
            'linkedin': f"{question}\n\n{recit}\n\nDans notre série « D'où ça vient ? » : une question de culture générale, une réponse complète, en moins d'une minute.\n\nSources : {', '.join(sites)}.\n{im}\n\n#CultureGénérale #Histoire"}


def legendes_mauvaises(L, texte):
    mal, permis = [], R.nombres_dits(lu(texte))
    for k, v in L.items():
        t = v if isinstance(v, str) else v['titre'] + '\n' + v['description']; corps = re.sub(r'^(?:Dessins générés|Œuvres|Sources).*$', '', t, flags=re.M)
        if commun.sensible(t): mal.append(f'{k} : mot sensible « {commun.sensible(t)} »')
        if TIRETS.search(t): mal.append(f'{k} : un tiret')
        if R.nombres_dits(corps) - permis: mal.append(f'{k} : nombre absent du texte {sorted(R.nombres_dits(corps) - permis)}')
        if re.search(r'\bquiz\b[^.]{0,40}\b(prêt|disponible|t.attend)|tape\b.{0,30}\bdans flit', t, re.I): mal.append(f'{k} : promet un quiz qui n’est pas prêt')
        if len(t) > (5000 if k == 'youtube' else 2150): mal.append(f'{k} : trop longue')
    return mal
