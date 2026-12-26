"""Les images du robot des documentaires : d'une image (dessinée par le modèle libre sur fond blanc, ou un vrai document) à une découpe de papier,
avec la carte de l'encre qui dira à quel instant la couleur atteint chaque point (scenes/theatre.js). Aucune intelligence ici : le fond clair se
retire par le bord, ce qui marche parce que l'image est DEMANDÉE sur fond blanc."""
import heapq, os
import cv2, numpy as np

CREME = np.array([214, 232, 243], np.float32)      # bleu, vert, rouge : le papier


def detourer(i, tolerance=26):
    """(masque 0 ou 255, raison du refus). Le fond est ce qui ressemble au bord et le touche ; un blanc enfermé dans le dessin reste."""
    h, w = i.shape[:2]; lab = cv2.cvtColor(cv2.GaussianBlur(i, (0, 0), 1.0), cv2.COLOR_BGR2LAB).astype(np.int32); b = max(3, min(h, w) // 60)
    bord = np.concatenate([lab[:b].reshape(-1, 3), lab[-b:].reshape(-1, 3), lab[:, :b].reshape(-1, 3), lab[:, -b:].reshape(-1, 3)]); fond = np.median(bord, 0)
    if fond[0] < 195: return np.full((h, w), 255, np.uint8), 'le fond n’est pas blanc'
    e = np.abs(lab - fond); proche = ((e[..., 0] < tolerance) & (e[..., 1:].max(2) < 9)).astype(np.uint8); _, l = cv2.connectedComponents(proche, connectivity=4)      # une ombre est grise, un vieux papier est crème : la teinte les sépare
    dehors = np.isin(l, [k for k in np.unique(np.concatenate([l[0], l[-1], l[:, 0], l[:, -1]])) if k]) & (proche > 0)
    m = cv2.morphologyEx((~dehors).astype(np.uint8) * 255, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    n, l, s, _ = cv2.connectedComponentsWithStats(m); m = np.where(np.isin(l, [k for k in range(1, n) if s[k, 4] > .003 * h * w]), 255, 0).astype(np.uint8)
    part = (m > 0).mean()
    if part < .06: return m, 'presque rien sur l’image'
    if part > .9: return m, 'le fond n’a pas pu être retiré'
    touche = [(m[:, 0] > 0).mean(), (m[:, -1] > 0).mean(), (m[0] > 0).mean(), (m[-1] > 0).mean()]
    return m, 'le sujet est coupé par le bord' if max(touche) > .12 else ''


def vides(i, m):
    """Le fond qu'on voit ENTRE les jambes ou sous une anse : exactement la couleur du fond, sans un trait, et assez grand. Un blanc dessiné (une tunique,
    une barbe) porte des hachures ou une autre teinte ; un reflet ou un pli reste, il est petit : un trou dans une toge se voit bien plus qu'un blanc entre deux jambes."""
    lab = cv2.cvtColor(i, cv2.COLOR_BGR2LAB).astype(np.int32); fond = np.median(lab[m == 0], 0); pur = ((np.abs(lab - fond).max(2) <= 3) & (m > 0)).astype(np.uint8)
    dur = cv2.erode(pur, np.ones((5, 5), np.uint8)); n, l, s, _ = cv2.connectedComponentsWithStats(dur); t = np.isin(l, [k for k in range(1, n) if s[k, 4] > .02 * m.size]).astype(np.uint8)
    return (cv2.dilate(t, np.ones((7, 7), np.uint8)) & pur) > 0


def _bruit(h, w, rng):
    s = np.zeros((h, w), np.float32)
    for o, p in zip((6, 14, 34, 80), (1, .6, .35, .2)): s += p * cv2.resize(rng.random((max(3, h * o // max(h, w) + 3), max(3, w * o // max(h, w) + 3))).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC)
    return (s - s.min()) / (np.ptp(s) + 1e-6)


def arrivee(m, origines, rng, n=230, force=2.2):
    """L'instant (0 à 1) où l'encre atteint chaque point du masque, en suivant le grain du papier depuis les origines (fractions x, y)."""
    h, w = m.shape; k = n / max(h, w); a, b = max(2, int(h * k)), max(2, int(w * k)); mm = cv2.resize(m, (b, a), interpolation=cv2.INTER_AREA) > .25; cout = np.exp(force * _bruit(a, b, rng)); cout[~mm] *= 4
    d, q = np.full((a, b), np.inf), []
    for x, y in origines: j, i = min(a - 1, int(y * a)), min(b - 1, int(x * b)); d[j, i] = 0; heapq.heappush(q, (0., j, i))
    while q:
        v, y, x = heapq.heappop(q)
        if v > d[y, x]: continue
        for dy, dx, l in ((0, 1, 1), (1, 0, 1), (0, -1, 1), (-1, 0, 1), (1, 1, 1.414), (-1, 1, 1.414), (1, -1, 1.414), (-1, -1, 1.414)):
            Y, X = y + dy, x + dx
            if 0 <= Y < a and 0 <= X < b and v + l * cout[Y, X] < d[Y, X]: d[Y, X] = v + l * cout[Y, X]; heapq.heappush(q, (d[Y, X], Y, X))
    d /= np.percentile(d[mm], 99.5); d = cv2.GaussianBlur(cv2.resize(np.clip(d, 0, 1.1).astype(np.float32), (w, h), interpolation=cv2.INTER_CUBIC), (0, 0), 1 / k * .6)
    f = cv2.GaussianBlur(rng.random((h, w)).astype(np.float32), (0, 0), 2.2); return np.clip(d + .012 * (f - f.mean()) / f.std(), 0, 1)


def _boucher(b):
    """Remplit les trous du masque : ce qui est enfermé dans le dessin est du papier."""
    p = cv2.copyMakeBorder(b, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0); cv2.floodFill(p, None, (0, 0), 2); return (p[1:-1, 1:-1] != 2).astype(np.uint8)


def fabriquer(i, sortie, genre, haut=1400, graine=7):
    """Écrit <sortie>.webp et <sortie>-encre.webp ; rend la raison du refus ou ''. genre : decoupe (fond blanc), document (bords gardés), decor."""
    rng = np.random.default_rng(graine); i = i[..., :3]
    if genre == 'decoupe':
        m, mal = detourer(i)
        if mal: return mal
        trou = vides(i, m).astype(np.uint8) * 255; i = i.astype(np.float32); k = min(1.6, haut / i.shape[0]); i = cv2.resize(i, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC if k > 1 else cv2.INTER_AREA); m = cv2.resize(m, (i.shape[1], i.shape[0]), interpolation=cv2.INTER_LINEAR)
        marge = round(.012 * max(i.shape[:2])); p = marge + 8; i = cv2.copyMakeBorder(i, p, p, p, p, cv2.BORDER_REPLICATE); b = _boucher((cv2.copyMakeBorder(m, p, p, p, p, cv2.BORDER_CONSTANT, value=0) > 120).astype(np.uint8))
        b[cv2.copyMakeBorder(cv2.resize(trou, (m.shape[1], m.shape[0]), interpolation=cv2.INTER_LINEAR), p, p, p, p, cv2.BORDER_CONSTANT, value=0) > 120] = 0
        a = cv2.GaussianBlur(cv2.dilate(b, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * marge + 1,) * 2)).astype(np.float32), (0, 0), marge * .45 + .6); a = np.clip((a - .5) * 3 + .5, 0, 1)
        dans = np.clip((cv2.GaussianBlur(b.astype(np.float32), (0, 0), 2.) - .35) / .4, 0, 1)[..., None]; c = np.clip(i, 0, 255) * dans + CREME * (1 - dans); y, x = np.where(a > .1); z = slice(y.min(), y.max() + 1), slice(x.min(), x.max() + 1)
        c, a, zone = c[z], a[z], cv2.GaussianBlur(b.astype(np.float32), (0, 0), 1.6)[z]; H, W = zone.shape; yy, xx = np.where(zone > .9); o = [(xx[j] / W, yy[j] / H) for j in rng.choice(len(yy), 3, replace=False)]
    else:
        k = min(1, (1900 if genre == 'decor' else haut) / i.shape[0]); c = cv2.resize(i, None, fx=k, fy=k, interpolation=cv2.INTER_AREA).astype(np.float32); H, W = c.shape[:2]; a = np.ones((H, W), np.float32); zone = a.copy(); o = [(.5, .72)] if genre == 'decor' else [(.3, .3), (.75, .7)]
        if genre == 'document': p = round(.02 * H); c = cv2.copyMakeBorder(c, p, p, p, p, cv2.BORDER_CONSTANT, value=CREME.tolist()); a = cv2.copyMakeBorder(a, p, p, p, p, cv2.BORDER_CONSTANT, value=1); zone = cv2.copyMakeBorder(zone, p, p, p, p, cv2.BORDER_CONSTANT, value=0)
    q = arrivee(zone, o, rng); os.makedirs(os.path.dirname(sortie) or '.', exist_ok=True)
    cv2.imwrite(sortie + '.webp', np.dstack([c, a * 255]).clip(0, 255).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, 92])
    cv2.imwrite(sortie + '-encre.webp', cv2.merge([np.zeros(q.shape, np.uint8), (np.clip(zone, 0, 1) * 255).astype(np.uint8), (q * 250).astype(np.uint8)]), [cv2.IMWRITE_WEBP_QUALITY, 101])
    return ''
