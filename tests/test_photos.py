"""Passage manuel du 15/12/2026 (49543734059) : « pas assez de photos libres et sûres : pas de carrousel aujourd'hui », trois fois de suite.
Causes : (1) la source des photos était Wikimedia Commons seule ; (2) le choix raté des photos était gardé comme étape du jour : les deux
relances rejouaient le MÊME résultat vide, sans rien chercher de neuf ; (3) cinq actus seulement étaient proposées, sans suivantes quand
les premières n'avaient pas de photo libre. Désormais : Commons puis Openverse (CC0, domaine public, CC BY, CC BY SA, crédités), les actus
suivantes prennent la place d'une actu sans photo, et un échec n'est plus rejoué à l'identique. Jamais Pexels, jamais d'image télé.
Aucun appel au réseau. Lancer : python3 -I tests/test_photos.py"""
import os, sys, tempfile
os.environ['FLIT_ETAT'] = tempfile.mkdtemp()
os.environ.pop('FLIT_FORMAT', None)
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, 'chaine'))
sys.path.insert(0, os.path.join(RACINE, 'gabarits'))
import commun as C
import images as I
import carrousel as K
K.S.sujets, K.S.publics = (lambda: []), (lambda: [])  # le quiz du carrousel se lit sur le site : jamais dans un test


VRAIS = (I.candidates, I.choisir, I.telecharger, I.credit, K.rendre)


def restaurer():  # brancher() remplace des fonctions de images : les tests qui les veulent vraies les rendent d'abord
    I.candidates, I.choisir, I.telecharger, I.credit, K.rendre = VRAIS


def resultat(**k):
    r = {'title': 'Marcel Pagnol au Pavillon des Cigales', 'foreign_landing_url': 'https://commons.wikimedia.org/w/index.php?curid=1',
         'url': 'https://upload.wikimedia.org/wikipedia/commons/a/ab/Pagnol.jpg', 'creator': 'Jean Dupont', 'license': 'by-sa', 'license_version': '4.0',
         'provider': 'wikimedia', 'source': 'wikimedia', 'filetype': 'jpg', 'width': 1600, 'height': 1200, 'mature': False}
    r.update(k)
    return r


def test_openverse_ne_garde_que_les_photos_libres_creditees_et_sures():
    restaurer()
    lot = [resultat(),
           resultat(title='Aix en Provence', license='cc0', license_version='1.0', creator=None, url='https://x/cc0.jpg'),
           resultat(title='Phare', license='pdm', license_version='1.0', url='https://x/pdm.jpg'),
           resultat(title='Sous licence NC', license='by-nc', url='https://x/nc.jpg'),
           resultat(title='Sans dérivés', license='by-nd', url='https://x/nd.jpg'),
           resultat(title='Trop petite', width=800, height=600, url='https://x/petite.jpg'),
           resultat(title='Pexels', provider='pexels', source='pexels', url='https://images.pexels.com/photos/1/p.jpg'),
           resultat(title='Adulte', mature=True, url='https://x/mature.jpg'),
           resultat(title='Capture d écran du journal télévisé', url='https://x/tv.jpg'),
           resultat(title='Logo de la ville', url='https://x/logo.jpg'),
           resultat(title='Un gif', filetype='gif', url='https://x/g.gif')]
    vrai, I.http_json = I.http_json, lambda url, **k: {'results': lot}
    try:
        garde = I.chercher_openverse('Pagnol')
    finally:
        I.http_json = vrai
    assert [c['url'] for c in garde] == ['https://upload.wikimedia.org/wikipedia/commons/a/ab/Pagnol.jpg', 'https://x/cc0.jpg', 'https://x/pdm.jpg'], garde
    assert [c['licence'] for c in garde] == ['CC BY-SA 4.0', 'CC0', 'domaine public'], garde
    assert garde[0]['auteur'] == 'Jean Dupont' and garde[1]['auteur'] == 'auteur inconnu'
    assert all(I.LIBRES.match(c['licence']) or c['licence'] == 'domaine public' for c in garde)
    assert I.credit({**garde[0], 'description': 'Marcel Pagnol'}).endswith('Jean Dupont, ' + C.licence_affichee('CC BY-SA 4.0'))  # le crédit est affiché


def test_openverse_indisponible_ne_plante_rien():
    restaurer()
    def panne(url, **k):
        raise OSError('504')
    vrai, I.http_json = I.http_json, panne
    try:
        assert I.chercher_openverse('Pagnol') == []
    finally:
        I.http_json = vrai


def test_openverse_ne_passe_qu_apres_commons_quand_commons_manque():
    restaurer()
    appels = []
    vrais = I.chercher, I.chercher_openverse
    try:
        I.chercher = lambda q, n=8: appels.append('commons') or [{'titre': 'File:A.jpg'}]
        I.chercher_openverse = lambda q, n=8: appels.append('openverse') or [{'titre': f'Openverse:{k}'} for k in range(3)]
        assert len(I.candidates(['Pagnol'])) == 4 and appels == ['commons', 'openverse'], appels
        appels.clear()
        I.chercher = lambda q, n=8: appels.append('commons') or [{'titre': f'File:{k}.jpg'} for k in range(4)]
        assert len(I.candidates(['Pagnol'])) == 4 and appels == ['commons'], 'Commons suffit : Openverse reste tranquille'
    finally:
        I.chercher, I.chercher_openverse = vrais


def brancher(photos_par_actu):
    """photos_par_actu : numéro d'actu → a une photo libre. Rend la liste des appels au choix des photos."""
    appels = []
    C.RACINE = K.RACINE = tempfile.mkdtemp()
    K.I.candidates = lambda requetes, n=6, par_requete=None: [{'titre': requetes[0]}]

    def choisir(sujets, listes, combien=1):
        appels.append([listes[i][0]['titre'] for i in range(len(listes))])
        return [[{'titre': l[0]['titre'], 'url': 'u', 'description': 'photo'}] if int(l[0]['titre'][1:]) in photos_par_actu else [] for l in listes]
    K.I.choisir = choisir
    K.I.telecharger = lambda c, chemin: chemin
    # les gardes de l'image et de l'accroche ont leurs tests (test_gardes.py) : ici, seul le remplacement compte
    K.K.retenir = lambda a, photos, prendre, **k: (photos[0], prendre(photos[0]), {'pos': '50% 50%', 'ty': 0}) if photos else None
    K.K.accroche = lambda habit, actu, redemander: habit
    K.I.credit = lambda c: 'Photo : auteur, CC BY 4.0'
    K.rendre = lambda cle, jour, nom='carrousel': ['01.jpg']
    return appels


def actus(n):
    return [{'sujet': f'a{k}', 'images': [f'a{k}'], 'phrase': f'p{k}', 'detail': f'd{k}', 'rubrique': 'R', 'sources': 'Sources : S'} for k in range(n)]


def habiller(a):
    return {'date': 'D', 'titre': [], 'aussi': '', 'sujet_flit': 'X'}


def test_une_actu_sans_photo_laisse_la_place_a_la_suivante():
    appels = brancher({0, 1, 5, 6})   # les actus 2, 3 et 4 n'ont aucune photo libre ; les suivantes, si
    jour, gardees, _, _ = K.illustrer('1512', actus(8), habiller)
    assert [a['sujet'] for a in gardees] == ['a0', 'a1', 'a5', 'a6'], [a['sujet'] for a in gardees]
    assert len(appels) == 2 and appels[0] == ['a0', 'a1', 'a2', 'a3', 'a4'] and appels[1] == ['a5', 'a6', 'a7'], appels


def test_assez_de_photos_des_le_premier_lot_ne_cherche_pas_plus_loin():
    appels = brancher({0, 1, 2, 3})
    jour, gardees, _, _ = K.illustrer('1512', actus(8), habiller)
    assert len(gardees) == 4 and len(appels) == 1, appels


def test_un_echec_n_est_pas_rejoue_a_l_identique_par_la_relance():
    appels = brancher({0})            # une seule photo en tout : pas de carrousel
    try:
        K.illustrer('1512', actus(8), habiller)
    except RuntimeError as x:
        assert 'photos' in str(x)
    else:
        raise AssertionError('une seule photo : le carrousel ne doit pas partir')
    dossier = os.path.join(K.RACINE, 'sortie', C.cle_jour(), 'etapes')
    restes = [f for f in os.listdir(dossier) if f.startswith('photos')] if os.path.isdir(dossier) else []
    assert restes == [], f'le choix raté reste gardé et la relance le rejoue : {restes}'


def test_le_vendredi_garde_quatre_photos_au_moins():
    brancher({0, 1, 2})
    try:
        K.illustrer('1512', actus(8), habiller, mini=4, maxi=4)
    except RuntimeError:
        return
    raise AssertionError('trois photos sous un titre « 4 bonnes nouvelles »')


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in tests:
        f()
    print(f'{len(tests)} tests passés')
