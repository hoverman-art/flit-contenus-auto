"""Règle pure de la répartition des plans filmés (chaine/plans.py). Lancer : python3 -I tests/test_plans.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'chaine'))
import images as I, plans as PL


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


def test_sans_plan_rien_ne_change():
    assert PL.repartir([(0, 3.0)], []) == {}



# essai du 07/12 : la photo de Julia Simon restait à l'écran pendant que la voix nommait Océane Michelon et Camille Bened
PERSONNES = ['Julia Simon', 'Océane Michelon', 'Justine Braisaz Bouchet', 'Camille Bened']
PHOTOS = ['Julia Simon célèbre sa victoire avec médaille', 'Océane Michelon au tir', 'le stand de tir de Hochfilzen sous la neige']


def test_une_phrase_qui_nomme_une_autre_personne_ne_garde_pas_son_visage():
    assert I.photo_juste('Océane Michelon, née à Chambéry, prend le dossard de leader.', 0, PHOTOS, PERSONNES) == 1
    # personne n'a de photo de Camille Bened : une photo où personne n'est nommé, jamais un autre visage
    assert I.photo_juste('Camille Bened, venue d’Évian, a gagné le gros globe.', 0, PHOTOS, PERSONNES) == 2
    assert I.photo_juste('Camille Bened, venue d’Évian, a gagné le gros globe.', 0, PHOTOS[:2], PERSONNES) is None


def test_la_photo_juste_ne_change_rien_quand_rien_ne_trompe():
    assert I.photo_juste('Les Bleues du biathlon ne s’arrêtent plus.', 0, PHOTOS, PERSONNES) == 0  # l'équipe : une de ses membres
    assert I.photo_juste('10 sur 10 au tir pour Julia Simon.', 0, PHOTOS, PERSONNES) == 0
    assert I.photo_juste('La Fête des Lumières illumine Lyon.', 1, PHOTOS, []) == 1  # sans personnes connues, la règle ne joue pas



def test_une_photo_de_personne_porte_son_nom_de_famille():
    # essai du 07/12 : « Camille Bened » ramenait « Ben Camille », présentateur de l'Eurovision junior
    assert not I.personne_dans('Camille Bened', 'File:JESC 2016 presenters - Ben Camille and Valerie Vella.jpg')
    assert I.personne_dans('Justine Braisaz Bouchet', 'File:Braisaz-Bouchet J. – Biathlon WCh 2024 Nove Mesto 2095.jpg')
    assert I.personne_dans('Justine Braisaz Bouchet', 'File:Justine Braisaz WC 2018 Oberhof (cropped).jpg')
    assert I.personne_dans('biathlon', 'File:Biathlon 2013-007.jpg')  # pas une personne : rien à exiger


# Fondateur, 18/12/2026 : « il faut des vidéos avec de vrais plans filmés, libres, gratuits et sans clé d'API ». Commons cherchait en
# français dans TOUT le texte des fiches : « Albatros » ramenait un TGV et un avion de chasse, « biathlon » rien. Ses vidéos sont presque
# toutes titrées en anglais : la recherche passe AUSSI par le titre, avec le nom anglais du sujet (Wikipédia, sans clé).
def test_la_recherche_commons_passe_par_le_titre_et_par_l_anglais():
    r = PL.requetes_commons('Albatros', 'Laysan albatross')
    assert 'Albatros filetype:video' in r
    assert 'filetype:video intitle:laysan intitle:albatross' in r
    assert 'filetype:video intitle:albatros' in r
    assert PL.requetes_commons('Proust', None) == ['Proust filetype:video', 'filetype:video intitle:proust']


def test_un_plan_titre_en_anglais_nomme_le_sujet_francais():
    cles = PL.cles_du_sujet("Wisdom, l'albatros record", anglais=['Laysan albatross', 'Midway Atoll'])
    assert PL.nomme_le_sujet({'source': 'commons', 'titre': 'File:Laysan albatross nests on Midway Atoll NWR.webm'}, cles)
    cles = PL.cles_du_sujet('Des tunnels sous la Lune', anglais=['Moon'])
    assert PL.nomme_le_sujet({'source': 'nasa', 'titre': 'Moon surface seen by Apollo 17'}, cles)
    assert not PL.nomme_le_sujet({'source': 'commons', 'titre': 'File:TGVs, ICE 3 and V250.webm'}, PL.cles_du_sujet('Albatros', anglais=['Albatross']))


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in tests:
        f()
        print('ok', n)
    print(len(tests), 'tests passés')
