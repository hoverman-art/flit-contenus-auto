"""Fondateur, 15/12/2026 : un 4e jour de post à l'essai, le vendredi : le carrousel « 4 bonnes nouvelles culture » de l'actu du jour
(Instagram 8 h 30, TikTok 18 h 49), mêmes règles que le mardi (actu du moment, aucun sujet sensible, aucun fait sans date).
Aucun appel au modèle ni au réseau. Lancer : python3 -I tests/test_vendredi.py"""
import datetime, os, sys, tempfile
os.environ['FLIT_ETAT'] = tempfile.mkdtemp()
os.environ.pop('FLIT_FORMAT', None)
os.environ['FLIT_PUBLIER'] = 'non'
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, 'chaine'))
sys.path.insert(0, os.path.join(RACINE, 'gabarits'))
import commun as C
import carrousel as K


class Doublure:
    def __init__(self):
        self.appels = []


def brancher(nb_actus):
    d = Doublure()
    C.RACINE = K.RACINE = tempfile.mkdtemp()
    K.A.collecter = lambda heures=40: [{'id': 0}]
    K.A.choisir = lambda items, n=8: [{'sujet': 'h0'}]
    K.A.enrichir = lambda hs: hs
    K.A.rediger = lambda hs, **k: (d.appels.append(('rediger', k.get('garder'))), [{'sujet': f'a{i}', 'phrase': f'p{i}'} for i in range(nb_actus)])[1]
    K.A.habiller = lambda actus, **k: (d.appels.append(('habiller', k)), {'date': k.get('date')})[1]

    def illustrer(cle, actus, habiller, px='', mini=3, maxi=5):
        d.appels.append(('illustrer', len(actus), mini, maxi))
        d.habit = habiller(actus)
        return {}, actus, d.habit, []
    K.illustrer = illustrer
    return d


def jour(date, f):
    os.environ['FLIT_JOUR'] = date
    try:
        f()
    finally:
        os.environ.pop('FLIT_JOUR')


def test_le_vendredi_est_un_carrousel_de_quatre_bonnes_nouvelles():
    def f():
        for rediges in (4, 6):  # les actus recoupées sont toutes proposées à illustrer (les suivantes remplacent une actu sans photo)
            d = brancher(rediges)
            K.preparer()
            assert ('illustrer', rediges, 4, 4) in d.appels, d.appels  # quatre photos au moins : le titre promet quatre nouvelles
            assert d.habit['date'] == 'LES 4 BONNES NOUVELLES CULTURE DU 18 DÉCEMBRE', d.habit
            K.oublier('histoires', 'actus')
    jour('2026-12-18', f)


def test_les_autres_jours_gardent_le_carrousel_d_avant():
    def f():
        d = brancher(5)
        K.preparer()
        assert ('illustrer', 5, 3, 5) in d.appels, d.appels
        assert d.habit['date'] is None, d.habit  # le titre « L'INFO CULTURE DU … » est celui d'habiller
    jour('2026-12-15', f)


def test_un_vendredi_a_trois_actus_ne_publie_pas_un_titre_qui_en_promet_quatre():
    def f():
        d = brancher(3)
        try:
            K.preparer()
        except RuntimeError as x:
            assert 'quatre' in str(x) or '4' in str(x), x
        else:
            raise AssertionError('trois actus sous un titre « 4 bonnes nouvelles »')
    jour('2026-12-18', f)


def test_le_vendredi_garde_son_carrousel_a_lui():
    assert C.au_programme(datetime.date(2027, 1, 1)) == 'carrousel_vendredi'
    assert C.au_programme(datetime.date(2026, 12, 28)) == 'carrousel'
    for date in ('2026-12-28', '2027-01-01'):
        jour(date, lambda: (_ for _ in ()).throw(AssertionError('le carrousel doit être au programme')) if not C.prevu('carrousel', 'carrousel_vendredi') else None)
    jour('2026-12-31', lambda: (_ for _ in ()).throw(AssertionError('le jeudi n\'est pas un jour de carrousel')) if C.prevu('carrousel', 'carrousel_vendredi') else None)


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in tests:
        f()
    print(f'{len(tests)} tests passés')
