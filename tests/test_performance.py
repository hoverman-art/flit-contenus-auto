"""Règles pures du post phare (chaine/performance.py). Lancer : python3 -I tests/test_performance.py"""
import datetime, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'chaine'))
import performance as P

MAINTENANT = datetime.datetime(2026, 12, 7, 14, 0, tzinfo=datetime.timezone.utc)


def post(reseau, heures, likes, partages=0, legende='x'):
    d = (MAINTENANT - datetime.timedelta(hours=heures)).isoformat().replace('+00:00', 'Z')
    return {'reseau': reseau, 'date': d, 'likes': likes, 'vues': 0, 'partages': partages, 'enregistrements': 0, 'commentaires': 0,
            'score': likes + 2 * partages, 'legende': legende, 'url': ''}


def test_bruit_aucun_phare():
    # 0 à 4 likes partout : rien ne se détache (le compte du 04/12)
    posts = [post('tiktok', h, l) for h, l in ((20, 1), (44, 0), (68, 4), (92, 2))]
    assert P.classer(posts, MAINTENANT)[0] is None


def test_le_post_qui_fait_deux_fois_la_mediane():
    posts = [post('tiktok', h, l, legende=str(l)) for h, l in ((20, 2), (44, 3), (68, 28), (92, 1), (116, 4))]
    phare, med, _ = P.classer(posts, MAINTENANT)
    assert phare and phare['likes'] == 28 and med['tiktok'] == 3


def test_un_post_trop_jeune_ou_trop_vieux_ne_compte_pas():
    posts = [post('tiktok', h, l) for h, l in ((3, 50), (24 * 9, 60), (20, 2), (44, 3), (68, 2))]
    assert P.classer(posts, MAINTENANT)[0] is None


def test_partager_pese_plus_qu_un_like():
    posts = [post('instagram', h, l, p) for h, l, p in ((20, 1, 0), (44, 2, 0), (68, 1, 3), (92, 1, 0))]
    phare = P.classer(posts, MAINTENANT)[0]
    assert phare and phare['partages'] == 3


def test_interactions_des_deux_reseaux():
    # formes réelles de Post for Me : TikTok dit « favorites », Instagram « saved »
    assert P.interactions({'likes': 18, 'comments': 1, 'shares': 2, 'favorites': 1}) == 26
    assert P.interactions({'likes': 3, 'comments': 0, 'shares': 1, 'saved': 2}) == 9
    assert P.interactions(None) == 0


def test_deux_posts_ne_font_pas_une_mediane():
    posts = [post('instagram', 20, 1), post('instagram', 44, 30)]
    assert P.classer(posts, MAINTENANT)[0] is None


def test_l_evenement_proche_du_concept_passe_devant():
    c = {'concept': {'famille': 'traditions de Lyon', 'lieu': 'Lyon', 'mots_cles': ['lumières', 'illuminations']}}
    evs = [{'titre': 'Salon du livre', 'resume': 'Montreuil', 'ville': 'Montreuil'},
           {'titre': 'Marché de Noël', 'resume': 'les illuminations de Lyon', 'ville': 'Lyon'}]
    assert P.proches(evs, c)[0]['titre'] == 'Marché de Noël'


def test_sans_mot_commun_l_ordre_de_l_app_reste():
    c = {'concept': {'famille': 'biathlon féminin', 'lieu': '', 'mots_cles': ['biathlon', 'relais']}}
    evs = [{'titre': 'Fête des Lumières', 'resume': '', 'ville': 'Lyon'}, {'titre': 'Salon du livre', 'resume': '', 'ville': 'Montreuil'}]
    assert P.proches(evs, c) == evs


def test_sans_concept_aucune_consigne():
    assert P.consigne({}) == '' and P.proches([1, 2], None) == [1, 2]


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in tests:
        f()
        print('ok', n)
    print(len(tests), 'tests passés')
