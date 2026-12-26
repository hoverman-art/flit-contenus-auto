"""Un objet daté est de l'époque dite par la phrase, sinon il est refusé et remplacé. Lancer : python3 tests/test_doc_epoque.py"""
import os, sys, tempfile
os.environ.setdefault('FLIT_ETAT', tempfile.mkdtemp())
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'chaine'))
import doc_epoque as E, doc_passage as P, doc_scene as S

PH = ["Pourquoi l'année commence le 1er janvier ?", 'Au début, chez les Romains, elle commence en mars.', 'Mais une guerre éclate en Espagne.', "Rome est pressée d'y envoyer ses consuls, les chefs de l'armée.",
      'Alors, en 153 avant notre ère, on avance la date au 1er janvier.', "Au Moyen Âge, l'habitude se perd.", 'En 1564, le roi Charles IX tranche.', "Donc, c'est à cause d'une guerre romaine et d'un roi de France."]
T = {'phrases': [{'dit': x, 'role': 'reponse' if i == 7 else 'fait'} for i, x in enumerate(PH)]}
D = {'plans': [{'type': 'question', 'phrases': [1], 'dessin': 'soleil'}, {'type': 'objets', 'phrases': [2], 'objets': [{'dessin': 'statue', 'mot': 'mars'}]}, {'type': 'decor', 'phrases': [3], 'fond': 'champ', 'objets': [{'dessin': 'epee', 'mot': 'guerre'}]},
               {'type': 'objets', 'phrases': [4], 'objets': [{'dessin': 'casque', 'mot': 'consuls'}]}, {'type': 'chiffre', 'phrases': [5], 'dessin': 'sablier'}, {'type': 'frise', 'phrases': [6], 'dates': [{'dessin': 'cloche', 'an': 'Moyen Âge'}]},
               {'type': 'objets', 'phrases': [7], 'objets': [{'dessin': 'couronne', 'mot': 'roi'}]}, {'type': 'reponse', 'phrases': [8], 'dessin': 'soleil', 'objets': [{'dessin': 'epee', 'mot': 'guerre'}, {'dessin': 'couronne', 'mot': 'roi'}]}],
     'dessins': [{'nom': 'soleil', 'prompt': 'a radiant golden sun'}, {'nom': 'statue', 'prompt': 'a stone statue of a roman god'}, {'nom': 'champ', 'prompt': 'an empty battlefield with shields'}, {'nom': 'epee', 'prompt': 'a roman gladius sword, iron blade'},
                 {'nom': 'casque', 'prompt': 'a roman centurion helmet with crest'}, {'nom': 'sablier', 'prompt': 'a wooden hourglass'}, {'nom': 'cloche', 'prompt': 'a large medieval church bell, cast iron'}, {'nom': 'couronne', 'prompt': 'a royal golden crown'}]}


def test_chaque_phrase_a_son_epoque():
    e = E.epoques(T); assert e[0] == set() and e[1] == e[2] == e[3] == e[4] == {'antiquité'} and e[5] == {'Moyen Âge'} and e[6] == {'XVIe au XVIIIe siècle'} and e[7] == set()
    f = lambda x: E.epoques({'phrases': [{'dit': 'Pourquoi ?', 'role': 'question'}, {'dit': x, 'role': 'fait'}]})[1]
    assert f('En 1789, on la rebaptise.') == {'XVIe au XVIIIe siècle'} and f("Aujourd'hui, on la partage encore.") == set() and f('On y met 250 grammes de beurre.') == set()
    assert f('Vers 1300, on cache une fève.') == {'Moyen Âge'} and f('En 1931, une publicité.') == {'XXe siècle'} and f('On la mange en famille.') == set() and f('Au Ier siècle, à Pompéi.') == {'antiquité'} and f('Au XIXe siècle, un pâtissier.') == {'XIXe siècle'}


def test_l_epoque_attendue_d_un_dessin_vient_de_ses_plans_sauf_la_question_et_la_reponse():
    a = lambda n: E.attendues(D, T, n); assert a('epee') == a('casque') == a('champ') == {'antiquité'} and a('cloche') == {'Moyen Âge'} and a('couronne') == {'XVIe au XVIIIe siècle'} and a('soleil') == set() and a('sablier') == set()      # un sablier n'est pas un objet daté : il dit le temps


def test_ce_que_l_oeil_date_autrement_est_refuse():
    # les quatre dessins du 26/12/2026 : casque fermé, épée à garde en croix, bouclier rond, cloche de la liberté
    assert 'Moyen Âge' in E.refus({'antiquité'}, ['Moyen Âge']) and E.refus({'Moyen Âge'}, ['XVIe au XVIIIe siècle']) and E.refus({'antiquité'}, [])
    assert not E.refus({'antiquité'}, ['antiquité']) and not E.refus({'Moyen Âge'}, ['Moyen Âge', 'XVIe au XVIIIe siècle']) and not E.refus(set(), ['XXe siècle']) and not E.refus({'antiquité'}, ['toutes'])


def test_les_objets_a_risque_sont_decrits_par_leur_forme():
    d = E.preciser(D, T); z = {x['nom']: x['prompt'] for x in d['dessins']}
    assert 'face fully visible' in z['casque'] and 'spears' in z['epee'] and 'plain' in z['cloche'] and z['soleil'] == 'a radiant golden sun' and D['dessins'][4]['prompt'] == 'a roman centurion helmet with crest'
    assert 'roman' in z['champ'].lower() and E.preciser(d, T) == d                                                                     # l'époque manquait à la demande ; refaire ne change plus rien


def test_les_traits_qui_trahissent_se_demandent_un_par_un():
    # 26/12/2026 : à la question ouverte « de quelle époque ? », l'œil a répondu « antiquité » devant un casque à col de métal ; à une question fermée, il répond juste
    t = E.traits({'antiquité'}, 'an ancient roman helmet, empty'); assert {'visiere', 'col'} <= set(t) and 'croix' in E.traits({'antiquité'}, 'a roman gladius') and 'joug' in E.traits({'Moyen Âge'}, 'a medieval church bell')
    assert E.traits(set(), 'a helmet') == {} == E.traits({'antiquité'}, 'a roman temple') and 'col' not in E.traits({'antiquité'}, 'a roman general wearing a bronze helmet')
    assert 'col' in E.refus({'antiquité'}, ['antiquité'], {'visiere': False, 'col': True}) and not E.refus({'antiquité'}, ['antiquité'], {'visiere': False, 'col': False})


def test_ce_que_le_modele_dessine_toujours_faux_se_demande_autrement():
    p = E.demander_juste('a roman centurion helmet with crest', {'antiquité'}, PH[3], T); assert 'wearing' in p and 'face fully visible' in p and 'empty' not in p and E.demander_juste(p, {'antiquité'}, PH[3], T) == p
    p = E.demander_juste('a roman gladius sword, iron blade', {'antiquité'}, PH[2], T); assert 'spears' in p and 'sword' not in p and E.demander_juste(p, {'antiquité'}, PH[2], T) == p


def test_une_epoque_fausse_dans_la_demande_est_corrigee():
    p = E.demander_juste('a medieval round shield', {'antiquité'}, PH[3], T); assert 'medieval' not in p and 'roman' in p and 'round' not in p and E.demander_juste(p, {'antiquité'}, PH[3], T) == p
    assert E.demander_juste('a king crown on a cushion', {'XVIe au XVIIIe siècle'}, PH[6], T).startswith('sixteenth century') and E.demander_juste('a wooden hourglass', {'antiquité'}, PH[3], T) == 'a wooden hourglass'


def test_un_remplacant_est_de_la_bonne_epoque():
    j = {'casque': {'ok': True, 'epoques': ['antiquité']}, 'couronne': {'ok': True, 'epoques': ['XVIe au XVIIIe siècle']}, 'soleil': {'ok': True}}
    assert E.compatibles({'antiquité'}, ['casque', 'couronne', 'soleil'], j) == ['casque', 'soleil'] and E.compatibles(set(), ['casque', 'couronne'], j) == ['casque', 'couronne']


def test_une_retouche_ne_refait_que_le_dessin_nomme():
    d = {'decoupage': D, 'jugements': {'casque': {'ok': True, 'essais': 2}, 'epee': {'ok': True}}, 'documents': [], 'images': S.images_a_dessiner(D), 'texte': T}
    n = P.redessiner(d, {'casque': 'an open bronze helmet'}); im = {x['nom']: x for x in n['images']}
    assert 'casque' not in n['jugements'] and n['jugements']['epee'] == {'ok': True} and 'an open bronze helmet' in im['casque']['prompt'] and im['casque']['graine'] != 7 and im['epee'] == next(x for x in d['images'] if x['nom'] == 'epee')
    o = {'nom': 'doc2', 'montre': 'Le mois de mars', 'phrase': 6, 'credit': 'Mars, XVe siècle, domaine public', 'licence': 'Public domain', 'page': 'https://commons.wikimedia.org/x', 'auteur': 'Limbourg', 'titre': 'x'}
    n = P.redessiner(d, {'cloche': o}); assert n['decoupage']['plans'][5]['dates'][0]['dessin'] == 'doc2' and 'cloche' not in {x['nom'] for x in n['images']} | {x['nom'] for x in n['decoupage']['dessins']} and n['documents'] == [o]


if __name__ == '__main__':
    R = [(n, f) for n, f in list(globals().items()) if n.startswith('test_')]; rates = 0
    for n, f in R:
        try: f(); print('ok   ', n)
        except Exception as x: rates += 1; print('ÉCHEC', n, type(x).__name__, x)
    print(f'{len(R) - rates}/{len(R)}'); sys.exit(bool(rates))
