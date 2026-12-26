"""La fabrique des découpes de papier du robot des documentaires. Lancer : python3 tests/test_doc_images.py (numpy et opencv ; sans eux, le test passe son tour)"""
import os, sys, tempfile
os.environ.setdefault('FLIT_ETAT', tempfile.mkdtemp())
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'chaine'))
try: import cv2, numpy as np
except ImportError: print('opencv absent : test passé'); sys.exit(0)
import doc_images as I


def dessin(bord=False):
    i = np.full((400, 300, 3), (238, 244, 246), np.uint8); cv2.ellipse(i, (150, 200), (150 if bord else 90, 130), 0, 0, 360, (40, 60, 190), -1); cv2.circle(i, (150, 200), 30, (250, 250, 250), -1); return i


def test_le_fond_clair_part_et_le_blanc_du_dessin_reste():
    m, mal = I.detourer(dessin()); assert not mal and m[5, 5] == 0 and m[200, 150] == 255 and m[200, 80] == 255


def test_un_sujet_coupe_par_le_bord_ou_absent_est_refuse():
    assert 'bord' in I.detourer(dessin(True))[1] and I.detourer(np.full((400, 300, 3), 245, np.uint8))[1]


def test_le_fond_vu_entre_les_jambes_part_aussi():
    i = dessin(); cv2.ellipse(i, (150, 275), (45, 38), 0, 0, 360, (238, 244, 246), -1); t = I.vides(i, I.detourer(i)[0]); assert t[270, 150] and not t[200, 150] and not t[200, 80]


def test_un_reflet_reste_et_un_vieux_papier_creme_ne_se_troue_pas():
    i = dessin(); cv2.circle(i, (150, 270), 18, (238, 244, 246), -1); assert not I.vides(i, I.detourer(i)[0]).any()
    i = dessin(); i[:] = (252, 252, 252); cv2.rectangle(i, (60, 80), (240, 320), (20, 20, 20), 3); i[84:318, 64:238] = (222, 242, 250); i[200:206, 55:70] = (222, 242, 250)      # un parchemin dont le trait s'interrompt, le 25/12/2026
    m, mal = I.detourer(i); assert not mal and m[200, 150] == 255 and m[5, 5] == 0


def test_la_decoupe_et_son_encre_ont_la_meme_taille():
    d = tempfile.mkdtemp(); I.fabriquer(dessin(), os.path.join(d, 'x'), 'decoupe')
    a, e = cv2.imread(d + '/x.webp', cv2.IMREAD_UNCHANGED), cv2.imread(d + '/x-encre.webp', cv2.IMREAD_UNCHANGED)
    assert a.shape[:2] == e.shape[:2] and a.shape[2] == 4 and a[0, 0, 3] == 0 and a[a.shape[0] // 2, a.shape[1] // 2, 3] == 255
    r = e[..., 2][a[..., 3] > 200]; assert r.min() < 40 and r.max() > 200                 # l'encre part d'un point et finit par tout couvrir


if __name__ == '__main__':
    R = [(n, f) for n, f in list(globals().items()) if n.startswith('test_')]; rates = 0
    for n, f in R:
        try: f(); print('ok   ', n)
        except Exception as x: rates += 1; print('ÉCHEC', n, type(x).__name__, x)
    print(f'{len(R) - rates}/{len(R)}'); sys.exit(bool(rates))
