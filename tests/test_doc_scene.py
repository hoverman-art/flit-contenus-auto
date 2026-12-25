"""Du texte prouvé aux plans : ce que le modèle choisit passe par des règles. Lancer : python3 tests/test_doc_scene.py"""
import copy, os, sys, tempfile
os.environ.setdefault('FLIT_ETAT', tempfile.mkdtemp())
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'chaine'))
import doc_scene as S

T = {'phrases': [{'role': 'question', 'dit': "Pourquoi l'année commence le 1er janvier ?", 'faits': []},
                 {'role': 'fait', 'dit': "Regarde le mois de septembre : son nom veut dire sept.", 'faits': ['f1']},
                 {'role': 'fait', 'dit': "En 1564, le roi Charles IX signe un texte.", 'faits': ['f2']},
                 {'role': 'reponse', 'dit': "Donc c'est à cause d'une guerre romaine et d'un roi de France.", 'faits': ['f2']}]}
F = {'f1': {'fait': 'x', 'sources': []}, 'f2': {'fait': 'Le roi Charles IX signe en 1564.', 'sources': []}}
D = [{'nom': 'doc1', 'montre': 'Portrait de Charles IX', 'licence': 'domaine public', 'auteur': 'François Clouet', 'credit': 'Portrait de Charles IX, François Clouet, domaine public'}]
P = [{'type': 'question', 'phrases': [1], 'cle': 'janvier', 'dessin': 'horloge'},
     {'type': 'mots', 'phrases': [2], 'lignes': [{'a': 'septembre', 'b': '7', 'mot': 'septembre'}, {'a': 'sept', 'b': '7', 'mot': 'sept'}]},
     {'type': 'preuve', 'phrases': [3], 'document': 'doc1', 'etiquette': 'Charles IX', 'mot': 'Charles'},
     {'type': 'reponse', 'phrases': [4], 'dessin': 'horloge', 'cle': 'cause', 'lignes': [{'texte': 'une guerre romaine', 'fort': True, 'mot': 'guerre'}, {'texte': 'un roi de France', 'fort': False, 'mot': 'roi'}], 'objets': []}]
Z = {'horloge': 'a large round clock with golden hands'}
mal = lambda p=P, z=Z: S.reproches({'plans': p, 'dessins': [{'nom': k, 'prompt': v} for k, v in z.items()]}, T, F, D)


def change(i, **k): p = copy.deepcopy(P); p[i].update(k); return p


def test_un_bon_decoupage_passe(): assert mal() == [], mal()


def test_chaque_phrase_a_un_plan_et_un_seul():
    assert mal(P[:2] + P[3:]) and mal(change(1, phrases=[1, 2])) and mal(change(0, type='objets', objets=[]))


def test_un_repere_est_un_mot_que_la_voix_dit():
    assert any('hiver' in x for x in mal(change(2, mot='hiver'))) and S.repere('Charles', T['phrases'][2]['dit']) == 'Charles' and S.repere("d'une guerre", T['phrases'][3]['dit']) == 'guerre'


def test_un_chiffre_a_l_ecran_est_dans_le_texte():
    assert any('1789' in x for x in mal(change(2, etiquette='Loi de 1789')))


def test_un_dessin_ne_montre_jamais_une_vraie_personne():
    assert any('personne' in x for x in mal(z={'horloge': 'portrait of king Charles IX with a crown'})) and any('écrit' in x for x in mal(z={'horloge': 'a sign with the text HAPPY NEW YEAR'}))


def test_un_document_inconnu_est_refuse(): assert mal(change(2, document='doc7'))


def test_l_episode_a_ses_reperes_ses_mentions_et_sa_signature():
    e = S.episode('essai', "Pourquoi l'année commence le 1er janvier ?", T, {'plans': P, 'dessins': []}, D, 'antique')
    assert [p['id'] for p in e['phrases']] == ['p01', 'p02', 'p03', 'p04', 'p05'] and 'Flit' in e['phrases'][-1]['dit'] and '[[janvier]]' in e['phrases'][0]['sous_titre']
    q, m, d, r, f = e['plans']
    assert q['reglages']['encre']['mot'] == 'p01:janvier' and m['reglages']['lignes'][0]['quand']['mot'] == 'p02:septembre' and 'François Clouet' in d['mention'] and 'IA' in q['mention'] and 'IA' not in d['mention'] and f['reglages']['type'] == 'fin'
    assert all(p['scene'] == 'doc' and p['reglages']['id'] == 'essai' for p in e['plans'])



def test_le_code_repare_ce_qu_il_sait_reparer():
    p = change(1, lignes=[{'a': 'octobre', 'b': 'sept', 'mot': 'octobre'}, {'a': 'septembre', 'b': '7 – x', 'mot': 'septembre'}]); d = S.reparer({'plans': p, 'dessins': []}, T)
    assert [x['mot'] for x in d['plans'][1]['lignes']] == ['septembre', 'sept'] and d['plans'][1]['lignes'][0]['b'] == '7 x'


def test_une_retouche_ne_change_que_le_plan_en_cause():
    vrai = S.M.demander; S.M.demander = lambda *a, **k: {'plans': [{'n': 3, 'plan': {**P[2], 'mot': 'roi', 'etiquette': 'Charles IX'}}], 'dessins': []}
    try: d = S.retoucher(T, D, {'plans': change(2, mot='hiver'), 'dessins': [{'nom': 'horloge', 'prompt': Z['horloge']}]}, ['plan 3'])
    finally: S.M.demander = vrai
    assert d['plans'] == change(2, mot='roi') and [x['nom'] for x in d['dessins']] == ['horloge']


if __name__ == '__main__':
    R = [(n, f) for n, f in list(globals().items()) if n.startswith('test_')]; rates = 0
    for n, f in R:
        try: f(); print('ok   ', n)
        except Exception as x: rates += 1; print('ÉCHEC', n, type(x).__name__, x)
    print(f'{len(R) - rates}/{len(R)}'); sys.exit(bool(rates))
