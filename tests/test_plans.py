"""Règle pure de la répartition des plans filmés (chaine/plans.py). Lancer : python3 -I tests/test_plans.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'chaine'))
import plans as PL


def test_les_scenes_tournent_entre_les_plans():
    r = PL.repartir([(0, 2.0), (1, 3.0), (2, 2.0)], [{'n': 300}, {'n': 300}])
    assert r == {0: (0, 0), 1: (1, 0), 2: (0, 62)}


def test_une_scene_ne_rejoue_jamais_les_memes_images():
    r = PL.repartir([(0, 4.0), (1, 4.0), (2, 4.0)], [{'n': 400}])
    departs = [r[k][1] for k in sorted(r)]
    assert departs == [0, 122, 244]


def test_une_scene_que_rien_ne_couvre_garde_sa_photo():
    r = PL.repartir([(0, 3.0), (1, 6.0), (3, 2.0)], [{'n': 160}])  # 92 images, puis 182 qui manquent, puis 62
    assert 0 in r and 1 not in r and 3 in r


def test_un_plan_de_la_ville_n_illustre_pas_l_evenement():
    # essai du 07/12 : deux rames du métro de Lyon retenues pour « La Fête des Lumières de Lyon », sur les quatre scènes
    cles = PL.cles_du_sujet('La Fête des Lumières de Lyon', 'Lyon')
    assert not PL.nomme_le_sujet({'source': 'commons', 'titre': 'File:Métro automatique - Ligne D Lyon Guillotière.webm', 'description': 'rame de métro à Lyon'}, cles)
    assert not PL.nomme_le_sujet({'source': 'commons', 'titre': 'File:DIWALI.webm', 'description': 'fête indienne des lumières'}, cles)
    assert not PL.nomme_le_sujet({'source': 'commons', 'titre': 'File:Fête de la musique Lyon 2019.webm', 'description': 'concert de rue'}, cles)


def test_le_meme_genre_d_evenement_ailleurs_ne_passe_pas():
    cles = PL.cles_du_sujet('Marché de Noël des Tuileries', 'Paris')
    assert not PL.nomme_le_sujet({'source': 'commons', 'titre': 'File:Marché de Noël de Strasbourg 2018.webm', 'description': 'chalets illuminés'}, cles)
    assert PL.nomme_le_sujet({'source': 'commons', 'titre': 'File:Marché de Noël Jardin des Tuileries.webm', 'description': 'grande roue'}, cles)


def test_un_plan_de_l_evenement_meme_est_garde():
    cles = PL.cles_du_sujet('La Fête des Lumières de Lyon', 'Lyon')
    assert PL.nomme_le_sujet({'source': 'commons', 'titre': 'File:Fête des lumières 2019 - Place Bellecour.webm', 'description': 'façade illuminée'}, cles)
    # Pexels n'a qu'une adresse en anglais : la description en français du plan fait foi
    assert PL.nomme_le_sujet({'source': 'pexels', 'titre': 'video lyon city lights at night', 'description': 'illuminations de la Fête des Lumières'}, cles)


def test_sans_plan_rien_ne_change():
    assert PL.repartir([(0, 3.0)], []) == {}


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in tests:
        f()
        print('ok', n)
    print(len(tests), 'tests passés')
