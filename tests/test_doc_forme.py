"""La forme d'un objet courant se compare à une vraie photo (26/12/2026 : une galette dessinée comme une tourte, un bouclier d'un autre siècle). Lancer : python3 tests/test_doc_forme.py"""
import json, os, sys, tempfile
os.environ.setdefault('FLIT_ETAT', tempfile.mkdtemp())
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'chaine'))
import doc_forme as F

PAGE = {'query': {'pages': [{'title': 'Galette des Rois', 'pageimage': 'g.jpg', 'thumbnail': {'source': 'https://upload.wikimedia.org/g.jpg'}}]}}


def monde(reponses, page=PAGE):
    vus = {'web': [], 'images': []}; R = list(reponses)
    def demander(texte, forme, images=None, **k): vus['images'].append(len(images or [])); return R.pop(0)
    F.M.demander, F.D.http, F.octets = demander, lambda u: vus['web'].append(u) or json.dumps(page), lambda u: b'photo'; return vus


def test_un_dessin_est_compare_a_une_vraie_photo():
    v = monde([{'objet': 'Galette des Rois'}, {'dessin': 'une tourte', 'photo': 'une galette plate', 'piece': 'des bords plissés de tourte', 'faux': True}])
    assert F.reproche('a golden round pie', 'On partage la galette.', b'dessin') == 'forme fausse : des bords plissés de tourte' and v['images'] == [0, 2] and 'wikipedia.org' in v['web'][0], v


def test_on_ne_refuse_que_sur_une_piece_nommee():
    monde([{'objet': 'Galette des Rois'}, {'dessin': 'x', 'photo': 'y', 'piece': '', 'faux': True}]); assert F.reproche('a cake', 'x', b'd') == ''
    monde([{'objet': 'Galette des Rois'}, {'dessin': 'x', 'photo': 'y', 'piece': 'la couleur', 'faux': False}]); assert F.reproche('a cake', 'x', b'd') == ''


def test_sans_objet_ou_sans_photo_rien_n_est_refuse():
    v = monde([{'objet': ''}]); assert F.reproche('a roman soldier', 'x', b'd') == '' and not v['web']
    v = monde([{'objet': 'Chose'}], {'query': {'pages': [{'title': 'Chose', 'missing': True}]}}); assert F.reproche('a thing', 'x', b'd') == '' and v['images'] == [0]
    monde([{'objet': 'Chose'}]); F.D.http = lambda u: 1 / 0; assert F.reproche('a thing', 'x', b'd') == ''


def test_une_panne_pendant_la_comparaison_n_arrete_pas_le_calcul():
    monde([{'objet': 'Galette des Rois'}]); assert F.reproche('a cake', 'x', b'd') == ''      # la deuxième demande tombe : plus aucune réponse


if __name__ == '__main__':
    R = [(n, f) for n, f in list(globals().items()) if n.startswith('test_')]; rates = 0
    for n, f in R:
        try: f(); print('ok   ', n)
        except Exception as x: rates += 1; print('ÉCHEC', n, type(x).__name__, str(x)[:300])
    print(f'{len(R) - rates}/{len(R)}'); sys.exit(bool(rates))
