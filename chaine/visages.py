"""Les visages d'une photo, trouvés sur l'image elle même (YuNet, OpenCV Zoo, licence MIT, dans gabarits/visages) : jamais sur la foi d'un nom de
fichier ni d'une description du modèle. Seul programme de la chaîne qui a besoin d'OpenCV : il tourne à part (gardes.visages l'appelle).
Usage : python3 chaine/visages.py photo.jpg    rend {"largeur": .., "hauteur": .., "visages": [[x, y, l, h], ..]} en pixels de la photo."""
import json, os, sys


def lire(chemin):
    import cv2
    modele = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'gabarits', 'visages', 'yunet.onnx')
    im = cv2.imread(chemin)
    h, l = im.shape[:2]
    trouves = []
    for cote in (640, 1280):  # le petit format voit les gros plans, le grand les visages d'une photo prise de loin
        e = min(1, cote / max(l, h))
        petit = cv2.resize(im, (max(1, round(l * e)), max(1, round(h * e))), interpolation=cv2.INTER_AREA)
        d = cv2.FaceDetectorYN.create(modele, '', (petit.shape[1], petit.shape[0]), 0.7)
        for f in (d.detect(petit)[1] if d.detect(petit)[1] is not None else []):
            x, y, w, hh = (float(v) / e for v in f[:4])
            if not any(abs(x + w / 2 - a - c / 2) < max(w, c) / 2 and abs(y + hh / 2 - b - g / 2) < max(hh, g) / 2 for a, b, c, g in trouves):
                trouves.append([round(v) for v in (x, y, w, hh)])
    return {'largeur': l, 'hauteur': h, 'visages': sorted(trouves, key=lambda v: -v[2] * v[3])}


if __name__ == '__main__':
    print(json.dumps(lire(sys.argv[1])))
