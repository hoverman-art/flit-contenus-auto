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


# Fondateur, 07/12/2026 : « le post biathlètes françaises a bien marché, la vidéo peut porter sur ce sujet ». Chiffres réels du 07/12 à 10 h.
def comptes_du_07_12():
    return [post('tiktok', 13.6, 20, legende='biathlon'), post('tiktok', 15.6, 0), post('tiktok', 37.6, 2), post('tiktok', 39.6, 4),
            post('tiktok', 63.6, 0, 1), post('tiktok', 69.9, 1), post('tiktok', 83.4, 4, 1), post('tiktok', 84.5, 1, 1),
            post('tiktok', 110.6, 16, legende='marchand'), post('tiktok', 111.6, 28, 2, legende='lave')]


def test_le_succes_frais_passe_devant_un_succes_qui_a_eu_cinq_jours():
    phare = P.classer(comptes_du_07_12(), MAINTENANT)[0]
    assert phare and phare['legende'] == 'biathlon'


def test_un_post_frais_sous_le_seuil_ne_detrone_pas_un_succes():
    posts = [p for p in comptes_du_07_12() if p['legende'] != 'biathlon'] + [post('tiktok', 13.6, 4, legende='frais')]
    phare = P.classer(posts, MAINTENANT)[0]
    assert phare and phare['legende'] == 'lave'


def article(source, heures, titre, resume=''):
    return {'source': source, 'titre': titre, 'resume': resume, 'lien': f'https://{source}/{titre[:12]}',
            'quand': MAINTENANT - datetime.timedelta(hours=heures)}


CONCEPT_BIATHLON = {'post': {'date': (MAINTENANT - datetime.timedelta(hours=13.6)).isoformat().replace('+00:00', 'Z'), 'reseau': 'tiktok'},
                    'concept': {'sujet': 'biathlon féminin', 'mot_sujet': 'biathlon', 'noms': ['Julia Simon', 'Justine Braisaz Bouchet', 'Hochfilzen']},
                    'serie': []}


def test_la_suite_prend_les_articles_neufs_du_meme_sujet():
    items = [article("L'Équipe", 3, 'Biathlon : Julia Simon deuxième de la poursuite'),
             article('Le Dauphiné', 5, 'Hochfilzen : les Bleues encore sur le podium', 'en biathlon, la Savoyarde Justine Braisaz Bouchet…'),
             article('franceinfo', 20, 'Biathlon : le relais féminin gagne à Hochfilzen'),  # AVANT le post : déjà raconté
             article('Le Monde', 2, 'Fête des Lumières : la foule à Lyon')]
    garde = P.articles_de_suite(items, CONCEPT_BIATHLON)
    assert [a['source'] for a in garde] == ["L'Équipe", 'Le Dauphiné']


def test_les_mots_generiques_ne_ramenent_rien():
    # essai du 07/12 : un sujet « résultats sportifs en direct » ramenait Futura et un film ; seuls le mot du sujet et un nom complet comptent
    large = {**CONCEPT_BIATHLON, 'concept': {'sujet': 'résultats sportifs en direct', 'mot_sujet': 'sport', 'noms': ['Hochfilzen', 'Valence']}}
    items = [article('Futura', 3, 'Les résultats de la mission en direct'), article('actu.fr', 3, 'Sport : le direct du match'),
             article('Le Dauphiné', 4, 'Valence : un nouveau marché couvert')]
    assert P.articles_de_suite(items, large) == []
    bruit = [article('actu.fr', 3, 'Le film Barça Zou sort mercredi'), article('Le Dauphiné', 4, 'Hochfilzen accueille la Coupe du monde')]
    assert P.articles_de_suite(bruit, CONCEPT_BIATHLON) == []  # un lieu seul ne suffit pas, il faut le mot du sujet ou une personne


def test_un_recap_du_matin_compte_s_il_nomme_le_sujet():
    recap = article('franceinfo', 2, "Marchand sur le toit du monde, les Bleues du biathlon déjà en tête, l'OM remonte sur le podium")
    assert P.articles_de_suite([recap], CONCEPT_BIATHLON) == [recap]


def test_une_suite_se_recoupe_sur_deux_sources_dont_un_media():
    assert P.assez_de_sources([{'source': 'franceinfo'}, {'source': 'Wikipédia'}])
    assert not P.assez_de_sources([{'source': 'Wikipédia'}, {'source': 'Wikipédia'}])
    assert not P.assez_de_sources([{'source': 'franceinfo'}, {'source': 'franceinfo'}])


def test_un_succes_de_plus_de_trois_jours_n_a_plus_de_suite():
    vieux = {**CONCEPT_BIATHLON, 'post': {**CONCEPT_BIATHLON['post'], 'date': (MAINTENANT - datetime.timedelta(hours=80)).isoformat().replace('+00:00', 'Z')}}
    assert not P.suite_possible(vieux, MAINTENANT)
    assert P.suite_possible(CONCEPT_BIATHLON, MAINTENANT)


def test_une_seule_video_de_suite_par_succes():
    fait = {**CONCEPT_BIATHLON, 'serie': [{'jour': '2026-12-07', 'quoi': 'vidéo (suite)', 'sujet': 'biathlon'}]}
    assert not P.suite_possible(fait, MAINTENANT)


def test_la_consigne_de_suite_garde_le_sujet():
    c = {**CONCEPT_BIATHLON, 'post': {**CONCEPT_BIATHLON['post'], 'likes': 20, 'rapport': 4.4, 'legende': 'Les biathlètes françaises…'},
         'concept': {**CONCEPT_BIATHLON['concept'], 'famille': 'exploit sportif', 'angle': 'a', 'suite': 's', 'a_eviter': 'e', 'mots_cles': ['biathlon']}}
    assert 'Jamais le même sujet' in P.consigne(c)
    assert 'Jamais le même sujet' not in P.consigne(c, suite=True) and 'MÊME SUJET' in P.consigne(c, suite=True)



def test_un_recap_multisport_ne_garde_que_le_sujet():
    # essai du 07/12 : le récapitulatif de franceinfo faisait dériver la vidéo vers les records de natation
    recap = ("Léon Marchand a battu le record du monde du 200 m 4 nages. Les nageurs ont battu 32 records du monde à Shanghai. "
             "En biathlon, Julia Simon a remporté la poursuite à Hochfilzen. Elle devance Karoline Knotten. "
             "L'OM remonte sur le podium de Ligue 1. Océane Michelon prend le dossard de leader. Le handball reprend mercredi.")
    e = P.extrait_du_sujet(recap, CONCEPT_BIATHLON)
    assert 'Julia Simon a remporté la poursuite' in e and 'Knotten' in e
    assert 'records du monde' not in e and 'OM' not in e and 'handball' not in e


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in tests:
        f()
        print('ok', n)
    print(len(tests), 'tests passés')
