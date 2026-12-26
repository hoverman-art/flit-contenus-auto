"""Fondateur, 08/12/2026 : la vidéo du jeudi raconte une DÉCOUVERTE, comme les tunnels sous la Lune. Celle du jour d'abord, sinon une
des trois derniers jours (une découverte reste neuve plusieurs jours) ; s'il n'y en a aucune, l'événement culturel de Flit, comme le
dimanche. Essai GitHub du 08/12 : sans ce filtre, la vidéo a pris Inoxtag, faute de découverte parmi Avengers, Star Wars et l'EPR2.
Fondateur, 15/12/2026 : le dimanche 13/12 la vidéo n'est jamais partie (le globe de Flit n'avait plus d'événement neuf, sept essais ratés) : sans
événement, la vidéo du dimanche prend la découverte du jour, sinon l'actu culturelle du jour, jamais un jour sans post ni un fait insolite.
Aucun appel au modèle ni au réseau. Lancer : python3 -I tests/test_jeudi.py"""
import datetime, os, sys, tempfile
os.environ['FLIT_ETAT'] = tempfile.mkdtemp()
os.environ.pop('FLIT_FORMAT', None)
os.environ['FLIT_PUBLIER'] = 'non'
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, 'chaine'))
sys.path.insert(0, os.path.join(RACINE, 'gabarits'))
import commun as C
C.CALENDRIER = {1: 'carrousel', 3: 'video_info', 4: 'carrousel_vendredi', 6: 'video_evenement'}  # la semaine d'avant le 26/12/2026 : ces vidéos ne se lancent plus qu'à la main, leur mécanique reste gardée
import video as Vd
import evenement as E

MAINTENANT = datetime.datetime.now(datetime.timezone.utc)
MAIN_REEL = E.main  # brancher() le remplace par une doublure : le dimanche teste le vrai


def article(k, titre, heures, source):
    return {'id': k, 'source': source, 'titre': titre, 'lien': f'https://exemple.fr/{k}', 'resume': '', 'quand': MAINTENANT - datetime.timedelta(hours=heures)}


DU_JOUR = [article(0, 'Avengers : Doomsday dévoile sa bande annonce', 5, 'AlloCiné'),
           article(1, 'Inoxtag part en Patagonie avec Mike Horn', 6, '20 Minutes'),
           article(2, 'Relance du nucléaire : le chantier de l’EPR2 avance', 8, 'Le Monde')]
DECOUVERTES = [article(3, 'Des tunnels découverts sous la surface de la Lune', 60, 'Sciences et Avenir'),
               article(4, 'Lune : des chercheurs repèrent des tunnels de lave', 58, 'Futura'),
               article(5, 'Un fossile de dinosaure exhumé en Charente', 12, 'Le Figaro'),
               article(6, 'Charente : les fouilles livrent un squelette de dinosaure', 10, 'franceinfo')]


def test_seules_les_decouvertes_passent():
    gardes = [x['titre'] for x in Vd.decouvertes(DU_JOUR + DECOUVERTES)]
    assert gardes == [x['titre'] for x in DECOUVERTES], gardes


def test_un_appel_a_decouvrir_n_est_pas_une_decouverte():
    """Vrais flux du 08/12 : « Prix des péages : Découvrez de combien… » passait le filtre."""
    bruit = [article(10, 'Prix des péages : vers une hausse à partir du 1er février ? Découvrez de combien', 4, 'La Dépêche'),
             article(11, 'Noël : découvrir les plus beaux marchés de la région', 4, 'Ouest France')]
    assert Vd.decouvertes(bruit) == []
    assert len(Vd.decouvertes([article(12, 'Des chercheurs découvrent une nouvelle grotte ornée', 3, 'Le Monde')])) == 1


def test_la_decouverte_du_jour_passe_devant_celles_d_avant():
    lune = {'sujet': 'Tunnels lunaires', 'articles': DECOUVERTES[:2]}
    dino = {'sujet': 'Dinosaure de Charente', 'articles': DECOUVERTES[2:]}
    tri = Vd.plus_fraiches_d_abord([lune, dino])
    assert [h['sujet'] for h in tri] == ['Dinosaure de Charente', 'Tunnels lunaires']
    assert [h['frais'] for h in tri] == [True, False]


class Doublure:
    def __init__(self):
        self.appels = []


def brancher(items, actus_rediges):
    d = Doublure()
    C.RACINE = Vd.RACINE = tempfile.mkdtemp()
    Vd.A.collecter = lambda heures=40: (d.appels.append(('collecter', heures)), [dict(x) for x in items])[1]
    Vd.A.choisir = lambda its, n=8: [{'sujet': 'h' + str(x['id']), 'rubrique': 'SCIENCES', 'articles': [x]} for x in its]
    Vd.A.enrichir = lambda hs: hs
    Vd.A.rediger = lambda hs, **k: [dict(a) for a in actus_rediges if a['sujet'] in {h['sujet'] for h in hs}]
    Vd.produire = lambda actus, serie: (d.appels.append(('produire', [a['sujet'] for a in actus])), {'instagram': 'essai'})[1]
    E.main = lambda: d.appels.append(('evenement',))
    return d


def jeudi(f):
    os.environ['FLIT_JOUR'] = '2026-12-10'
    try:
        f()
    finally:
        os.environ.pop('FLIT_JOUR')


def test_un_jeudi_sans_decouverte_prend_l_evenement():
    def f():
        d = brancher(DU_JOUR, [{'sujet': 'h0'}, {'sujet': 'h1'}])
        Vd.main()
        assert ('collecter', 72) in d.appels, d.appels
        assert d.appels[-1] == ('evenement',), d.appels
        assert not any(a[0] == 'produire' for a in d.appels), d.appels
    jeudi(f)


def test_un_jeudi_garde_la_decouverte_du_jour():
    def f():
        d = brancher(DU_JOUR + DECOUVERTES, [{'sujet': 'h3'}, {'sujet': 'h5'}])
        Vd.main()
        assert d.appels[-1] == ('produire', ['h5']), d.appels
    jeudi(f)


def test_sans_decouverte_du_jour_celle_des_trois_derniers_jours():
    def f():
        d = brancher(DU_JOUR + DECOUVERTES[:2], [{'sujet': 'h3'}, {'sujet': 'h4'}])
        Vd.main()
        assert d.appels[-1] == ('produire', ['h3', 'h4']), d.appels
    jeudi(f)


def test_aucune_decouverte_recoupee_prend_l_evenement():
    def f():
        d = brancher(DECOUVERTES, [])
        Vd.main()
        assert d.appels[-1] == ('evenement',), d.appels
    jeudi(f)


def dimanche_sans_evenement(items, actus_rediges):
    d = brancher(items, actus_rediges)
    E.main = MAIN_REEL
    E.evenements = lambda: []        # le globe n'a plus d'événement neuf (13/12/2026)
    E.suite_ou_rien = lambda: []
    E.P.concept_du_jour = lambda: None  # la mesure du post phare appelle Post for Me : pas de réseau ici
    E.P.proches = lambda evenements, concept: evenements
    E.P.noter_suite = lambda *a: None
    Vd.produire = lambda actus, serie: (d.appels.append(('produire', [a['sujet'] for a in actus], serie is Vd.ACTU)),
                                        {'instagram': 'sp_essai_1', 'actu': actus[0]['sujet']})[1]
    return d


def dimanche(f):
    os.environ['FLIT_JOUR'] = '2026-12-13'
    try:
        f()
    finally:
        os.environ.pop('FLIT_JOUR')


def test_un_dimanche_sans_evenement_prend_la_decouverte_du_jour():
    def f():
        d = dimanche_sans_evenement(DU_JOUR + DECOUVERTES, [{'sujet': 'h3'}, {'sujet': 'h5'}])
        E.main()
        assert d.appels[-1] == ('produire', ['h5'], True), d.appels
    dimanche(f)


def test_un_dimanche_sans_evenement_ni_decouverte_prend_l_actu_culturelle():
    def f():
        d = dimanche_sans_evenement(DU_JOUR, [{'sujet': 'h0'}, {'sujet': 'h2'}])
        E.main()
        assert d.appels[-1] == ('produire', ['h0', 'h2'], True), d.appels
        assert 'h0' in [x['sujet'] for x in C.historique()], C.historique()  # l'actu ne revient pas la semaine suivante
        assert not os.path.exists(E.DEJA), 'une actu de repli ne se range pas parmi les événements de Flit déjà présentés'
    dimanche(f)


def test_un_dimanche_sans_aucune_actu_echoue_au_lieu_de_publier_un_fait_hors_sujet():
    def f():
        d = dimanche_sans_evenement([], [])
        try:
            E.main()
        except RuntimeError:
            pass
        else:
            raise AssertionError('aucune actu : la vidéo ne doit pas partir')
        assert not any(a[0] == 'produire' for a in d.appels), d.appels
    dimanche(f)


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in tests:
        f()
    print(f'{len(tests)} tests passés')
