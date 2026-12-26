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


def test_la_reponse_s_ecrit_dans_l_ordre_de_la_voix():
    p = change(3, lignes=[{'texte': 'un roi de France', 'fort': True, 'mot': 'roi'}, {'texte': 'une guerre romaine', 'fort': False, 'mot': 'guerre'}])
    assert [x['mot'] for x in S._reparer_mots({'plans': p, 'dessins': []}, T)['plans'][3]['lignes']] == ['guerre', 'roi']


def test_aucun_dessin_de_mort_ni_de_supplice():
    for d in ('a wooden guillotine with a sharp blade', 'a hanged man on a gallows', 'dead soldiers lying on the ground', 'a severed head', 'a skeleton with a crown', 'an executioner holding an axe'): assert any('mort' in x for x in mal(z={'horloge': d})), d
    for d in ('an ancient Roman spear', 'a deadline calendar', 'a crossed pair of swords'): assert not any('mort' in x for x in mal(z={'horloge': d})), d


def test_un_document_inconnu_est_refuse(): assert mal(change(2, document='doc7'))


def test_l_episode_a_ses_reperes_ses_origines_et_sa_signature():
    e = S.episode('essai', "Pourquoi l'année commence le 1er janvier ?", T, {'plans': P, 'dessins': []}, D, 'antique')
    assert [p['id'] for p in e['phrases']] == ['p01', 'p02', 'p03', 'p04', 'p05'] and 'Flit' in e['phrases'][-1]['dit'] and '[[janvier]]' in e['phrases'][0]['sous_titre']
    q, m, d, r, f = e['plans']
    assert q['reglages']['encre']['mot'] == 'p01:janvier' and m['reglages']['lignes'][0]['quand']['mot'] == 'p02:septembre' and d['origine'] == {'ia': False, 'oeuvres': ['doc1']} and q['origine'] == {'ia': True, 'oeuvres': []} and not any('mention' in p for p in e['plans']) and f['reglages']['type'] == 'fin'
    assert all(p['scene'] == 'doc' and p['reglages']['id'] == 'essai' for p in e['plans'])



def test_le_code_repare_ce_qu_il_sait_reparer():
    p = change(1, lignes=[{'a': 'nom', 'b': 'sept', 'mot': 'octobre'}, {'a': 'septembre', 'b': '7 – x', 'mot': 'septembre'}]); d = S.reparer({'plans': p, 'dessins': []}, T)
    assert [x['mot'] for x in d['plans'][1]['lignes']] == ['septembre', 'sept'] and d['plans'][1]['lignes'][0]['b'] == '7 x'


def test_un_document_cherche_ce_que_dit_le_texte():
    assert S.hors_texte("Ordinance de Villers-Cotterêts", T, F) and not S.hors_texte('Charles IX portrait', T, F) and not S.hors_texte('Ancient Roman coin', T, F) and S.hors_texte('Portrait of Napoleon', T, F)


def test_commons_qui_refuse_se_redemande():
    vrai, dodo, n = S.D.http, S.time.sleep, []
    S.D.http = lambda u: n.append(u) or ('{"error": {"code": "ratelimited"}}' if len(n) < 2 else '{"query": {"pages": []}}'); S.time.sleep = lambda s: None
    try: S.chercher_documents('x')
    finally: S.D.http, S.time.sleep = vrai, dodo
    assert len(n) == 2


LIGNES = """AMBIANCE antique
1 | question | janvier | horloge
2 | objets | statue / Septième mois / septembre ; livre / Sept / sept
3 | preuve | doc1 / Charles IX / Charles
4 | reponse | horloge / cause ; une guerre romaine * / guerre ; un roi de France / roi ; + livre / France
DESSIN horloge : a large round clock with golden hands
DESSIN statue : a marble statue of a Roman senator, red toga
DESSIN livre : an old closed book with a red cover"""


def test_un_decoupage_s_ecrit_en_lignes():
    d = S.lire_plans(LIGNES); assert d['ambiance'] == 'antique' and [p['type'] for p in d['plans']] == ['question', 'objets', 'preuve', 'reponse'] and len(d['dessins']) == 3
    assert d['plans'][0] == P[0] and d['plans'][2] == P[2] and d['plans'][3]['lignes'] == P[3]['lignes'] and d['plans'][3]['objets'] == [{'dessin': 'livre', 'mot': 'France'}]
    assert S.reproches(d, T, F, D) == [], S.reproches(d, T, F, D)
    assert S.lire_plans(S.en_lignes(d)) == d
    x = S.lire_plans("""```
2,3 | decor | rue ; roi / Le roi signe / signe / leve
4 | chiffre | 1564 / Un an / livre / roi
5 | frise | 153 / Rome / livre / guerre ; 1564 / France / statue / roi
n'importe quoi | ici""", None)['plans']
    assert x[0] == {'type': 'decor', 'phrases': [2, 3], 'fond': 'rue', 'objets': [{'dessin': 'roi', 'etiquette': 'Le roi signe', 'mot': 'signe', 'geste': 'leve'}]} and x[1]['nombre'] == '1564' and len(x) == 3


def test_les_reglages_nommes_se_lisent_dans_tous_les_ordres():
    x = S.lire_plans("1 | question | cle=janvier / dessin=horloge\n2 | decor | fond=rue ; dessin=roi / mot=signe / étiquette=Le roi / geste=marche\n4 | reponse | dessin=horloge / cle=cause ; texte=une guerre * / mot=guerre ; + dessin=roi / mot=roi")['plans']
    assert x[0] == P[0] and x[1]['fond'] == 'rue' and x[1]['objets'] == [{'dessin': 'roi', 'mot': 'signe', 'etiquette': 'Le roi', 'geste': 'marche'}], x
    assert x[2]['lignes'] == [{'texte': 'une guerre', 'fort': True, 'mot': 'guerre'}] and x[2]['objets'] == [{'dessin': 'roi', 'mot': 'roi'}]


def test_l_exemple_montre_au_modele_est_lisible():
    d = S.lire_plans(S.EXEMPLE); assert [p['type'] for p in d['plans']] == ['question', 'idee', 'objets', 'decor', 'preuve', 'mots', 'frise', 'reponse'] and len(d['dessins']) >= 5


def test_un_nombre_geant_est_un_nombre_et_un_portrait_se_montre():
    assert any('nombre' in x for x in mal(change(1, type='chiffre', nombre='printemps', etiquette='x', dessin='horloge', mot='mois')))
    p = change(2, type='objets', objets=[{'dessin': 'horloge', 'etiquette': 'Le roi', 'mot': 'roi'}])
    assert any('doc1' in x and '3 |' in x for x in mal(p)), mal(p)


def test_un_mot_court_de_la_phrase_peut_etre_geant():
    assert not any('n’est pas un nombre' in x for x in mal(change(1, type='chiffre', nombre='sept', etiquette='x', dessin='horloge', mot='sept')))


def test_un_calendrier_dessine_est_refuse_il_aurait_de_faux_chiffres():
    assert any('chiffres' in x for x in mal(z={'horloge': 'a large ancient paper calendar with sun symbols'})) and any('chiffres' in x for x in mal(z={'horloge': 'an open book with pages'}))


def test_un_document_choisi_est_regarde_une_deuxieme_fois():
    vrai = S.M.demander
    def avec(**k): S.M.demander = lambda *a, **z: {'vu': 'x', 'montre': True, 'lisible': 9, 'gene': False, **k}; return S.confirmer(b'', 'une pièce')
    try: assert avec() and not avec(montre=False) and not avec(lisible=5) and not avec(gene=True)
    finally: S.M.demander = vrai


def test_peu_de_documents_relance_une_deuxieme_recherche():
    g = {k: getattr(S, k) for k in ('chercher_documents', '_octets', 'confirmer', 'portraits')}; S.portraits = lambda t: []; vrai = S.M.demander; n = []
    def dit(p, sch=None, **k):
        if 'recherches' in sch['properties']: n.append(p); return {'recherches': [{'mots': f'roman coin {len(n)}', 'montre': 'une pièce'}]}
        return {'choix': 1, 'autre': False, 'montre': 'une pièce romaine', 'credit': 'Denier', 'phrase': 3}
    S.M.demander = dit; S.chercher_documents = lambda m, k=4: [{'titre': m, 'url': 'u', 'vignette': 'v', 'page': 'p', 'licence': 'Public domain', 'auteur': 'x', 'dit': ''}]; S._octets = lambda u: b'x'; S.confirmer = lambda *a: True
    try: r = S.trouver_documents('q', T, F, tempfile.mkdtemp())
    finally: S.M.demander = vrai; [setattr(S, k, v) for k, v in g.items()]
    assert [x['phrase'] for x in r] == [3, 3] and [x['nom'] for x in r] == ['doc1', 'doc2'] and len(n) == 2 and 'roman coin 1' in n[1]


def test_un_grand_mot_est_un_mot_que_la_voix_dit():
    f = lambda a, b: mal(change(1, lignes=[{'a': 'septembre', 'b': 'sept', 'mot': 'septembre'}, {'a': a, 'b': b, 'mot': 'sept'}]))
    assert any('fonction' in x for x in f('nom', 'fonction')) and f('nom', '7') == [], f('nom', '7')


def test_une_frise_porte_des_dates_et_des_etiquettes_differentes():
    f = lambda *l: mal(change(1, type='frise', lignes=[], dates=[{'an': a, 'etiquette': e, 'dessin': 'horloge', 'mot': m} for (a, e), m in zip(l, ('mois', 'septembre'))]))
    assert any('France' in x for x in f(('1564', 'Le roi'), ('France', 'Partout'))) and any('deux fois' in x for x in f(('Moyen Âge', 'Changement'), ('Noël', 'Changement'))) and f(('Moyen Âge', 'Le roi'), ('Noël', 'La fête')) == []


DR = {'phrases': [{'role': 'question', 'dit': 'Pourquoi le drapeau français est bleu blanc rouge ?', 'faits': []}] + [{'role': 'fait', 'dit': x, 'faits': ['f1']} for x in (
    'Regarde bien les couleurs de ce drapeau.', "À l'époque, le blanc est la couleur de la monarchie.", 'Cette union symbolise la nouvelle nation.', 'En 1794, la Convention instaure officiellement les bandes verticales.', 'Depuis le XIVe siècle, on partage cette galette en France.')]
    + [{'role': 'reponse', 'dit': 'Donc, le tricolore réunit le blanc du roi et le bleu de Paris.', 'faits': ['f1']}]}


def test_le_code_repare_la_forme_sans_redemander():
    """Relevé le 25/12/2026 : six essais du modèle, toujours les mêmes défauts de forme (décor vide, frise d'une date, phrase oubliée, repère d'une autre phrase)."""
    d = {'ambiance': 'theatre', 'dessins': [{'nom': k, 'prompt': 'a red ' + k} for k in ('drapeau', 'rue', 'sceau', 'rouleau')], 'plans': [
        {'type': 'question', 'phrases': [1], 'cle': 'bleu', 'dessin': 'drapeau'}, {'type': 'mots', 'phrases': [3], 'lignes': [{'a': 'blanc', 'b': 'monarchie', 'mot': 'blanc'}, {'a': 'rouge', 'b': 'Paris', 'mot': 'rouge'}]},
        {'type': 'decor', 'phrases': [4], 'fond': 'rue', 'objets': []}, {'type': 'frise', 'phrases': [5], 'dates': [{'an': '1794', 'etiquette': 'La Convention', 'dessin': 'sceau', 'mot': '1794'}]},
        {'type': 'frise', 'phrases': [6], 'dates': [{'an': 'XIVe siècle', 'etiquette': 'Partage', 'dessin': 'rouleau', 'mot': 'XIVe'}, {'an': '1789', 'etiquette': 'Révolution', 'dessin': 'sceau', 'mot': 'révolutionnaires'}]},
        {'type': 'reponse', 'phrases': [7], 'dessin': 'drapeau', 'cle': 'bleu', 'lignes': [{'texte': 'le blanc du roi', 'fort': True, 'mot': 'blanc'}, {'texte': 'le bleu de Paris', 'fort': False, 'mot': 'Paris'}], 'objets': []}]}
    F1 = {'f1': {'fait': 'x', 'sources': []}}; r = S.reparer(d, DR); P = {p['phrases'][-1]: p for p in r['plans']}
    assert S.reproches(r, DR, F1, []) == [], S.reproches(r, DR, F1, [])
    d2 = copy.deepcopy(d); d2['plans'][3]['dates'] = [{'an': '1794', 'etiquette': 'La Convention', 'dessin': 'sceau', 'mot': '1794'}, {'an': '1794', 'etiquette': 'Les bandes', 'dessin': 'drapeau', 'mot': 'bandes'}]; d2['plans'][3]['type'] = 'frise'
    assert S.reparer({**d2, 'plans': [p for p in d2['plans'] if p]}, DR)['plans'][3]['type'] == 'chiffre'      # deux fois la même date : une seule
    assert [x['a'] for x in P[3]['lignes']] == ['blanc'] and P[3]['phrases'] == [3] and P[2]['type'] == 'objets', P[3]                 # la phrase oubliée a son plan, elle ne reste pas muette dans celui d'à côté
    assert P[4]['objets'][0]['dessin'] == 'drapeau' and P[4]['objets'][0]['etiquette'] == 'La nouvelle nation' and P[4]['objets'][0]['mot'] == 'nation', P[4]
    assert P[5]['type'] == 'chiffre' and P[5]['nombre'] == '1794' and P[6]['type'] == 'objets' and P[6]['objets'][0]['etiquette'] == 'XIVe siècle', P[6]


def test_un_dessin_ne_demande_pas_un_mouvement():
    n = lambda z: S._noms({'plans': [{'type': 'question', 'phrases': [1], 'dessin': 'x'}], 'dessins': [{'nom': 'x', 'prompt': z}]})['dessins'][0]['prompt']      # le 25/12/2026, un soldat debout, parfait, refusé deux fois : « falling down »
    assert n('a roman soldier with a shield and spear, falling down') == 'a roman soldier with a shield and spear' and n('a golden sun rising over a horizon') == 'a golden sun rising over a horizon' and n('a man in a toga, walking profile view') == 'a man in a toga, walking profile view'


def test_un_objet_dont_le_mot_n_est_pas_dit_garde_son_dessin():
    r = S.reparer({'ambiance': 'theatre', 'dessins': [{'nom': k, 'prompt': 'a red ' + k} for k in ('horloge', 'casque')], 'plans': [P[0], P[1], {'type': 'objets', 'phrases': [3], 'objets': [{'dessin': 'casque', 'etiquette': 'Consuls', 'mot': 'consuls'}]}, P[3]]}, T)
    assert r['plans'][2]['objets'] == [{'dessin': 'casque', 'etiquette': 'Un texte', 'mot': 'texte'}], r['plans'][2]


def test_un_plan_jamais_juste_devient_un_objet_simple():
    d = {'ambiance': 'theatre', 'dessins': [{'nom': 'horloge', 'prompt': Z['horloge']}], 'plans': [P[0], {'type': 'frise', 'phrases': [2], 'dates': [{'an': '1789', 'etiquette': 'x', 'dessin': 'livre', 'mot': 'demain'}, {'an': '1790', 'etiquette': 'y', 'dessin': 'livre', 'mot': 'hier'}]}, P[2], P[3]]}
    r = S.simplifier(copy.deepcopy(d), T, F, D); assert r['plans'][1]['type'] == 'objets' and r['plans'][1]['objets'][0]['dessin'] == 'horloge' and S.reproches(r, T, F, D) == [], S.reproches(r, T, F, D)


def test_un_vrai_document_trouve_se_montre_sur_sa_phrase():
    d = {'ambiance': 'theatre', 'dessins': [{'nom': 'horloge', 'prompt': Z['horloge']}], 'plans': [P[0], {'type': 'preuve', 'phrases': [2], 'document': 'doc1', 'etiquette': 'Sept', 'mot': 'sept'}, {'type': 'objets', 'phrases': [3], 'objets': [{'dessin': 'horloge', 'etiquette': 'Le roi signe', 'mot': 'roi'}]}, P[3]]}
    r = S.reparer(copy.deepcopy(d), T, [{**D[0], 'phrase': 3}])
    assert [p['type'] for p in r['plans']] == ['question', 'objets', 'preuve', 'reponse'] and r['plans'][2]['etiquette'] == 'Le roi signe' and r['plans'][2]['mot'] == 'roi', r['plans']


def test_un_document_se_montre_sur_la_phrase_qu_il_prouve():
    d = [{**D[0], 'nom': 'doc1', 'montre': 'une statue romaine', 'phrase': 2}]; m = lambda p: S.reproches({'plans': p, 'dessins': [{'nom': k, 'prompt': v} for k, v in Z.items()]}, T, F, d)
    assert any('phrase 2' in x for x in m(P)) and not any('phrase 2' in x for x in m([P[0], {'type': 'preuve', 'phrases': [2], 'document': 'doc1', 'etiquette': 'Rome', 'mot': 'septembre'}, *P[2:]][:2]))


def test_le_nombre_geant_est_celui_que_dit_la_phrase():
    assert any('1564' in x and 'phrase' in x for x in mal(change(1, type='chiffre', nombre='1564', etiquette='x', dessin='horloge', mot='mois')))


def test_les_personnes_nommees_ont_leur_portrait_par_wikipedia():
    vrai, u = S.D.http, []
    def http(x):
        u.append(S.urllib.parse.unquote_plus(x))
        return '{"query": {"pages": [{"index": 2, "title": "Charles IX (roi de France)", "description": "roi", "pageimage": "CharlesIX.jpg", "images": [{"title": "Fichier:Blason Charles.svg"}, {"title": "Fichier:Leonardo self.jpg"}, {"title": "Fichier:Portrait de Charles IX.jpg"}, {"title": "Fichier:Funérailles de Charles IX.jpg"}]}, {"index": 1, "title": "Charles IX"}, {"index": 5, "title": "Charles de Gaulle", "pageimage": "De_Gaulle.jpg"}]}}' if 'wikipedia' in x else '{"query": {"pages": [{"title": "File:CharlesIX.jpg", "imageinfo": [{"mime": "image/jpeg", "width": 2000, "height": 2600, "url": "u", "thumburl": "v", "extmetadata": {"LicenseShortName": {"value": "Public domain"}, "Artist": {"value": "Clouet"}}}]}]}}'
    S.D.http = http
    try: r = S.portraits(T)
    finally: S.D.http = vrai
    assert len(r) == 1 and 'Charles IX' in r[0]['montre'] and r[0]['candidats'][0]['titre'] == 'CharlesIX.jpg' and 'roi' in r[0]['candidats'][0]['dit'] and 'File:CharlesIX.jpg' in u[1] and 'File:Portrait de Charles IX.jpg' in u[1] and not any(w in u[1] for w in ('Blason', 'Leonardo', 'Funérailles', 'Gaulle')), (r, u)


def test_un_dessin_jamais_reussi_laisse_sa_place():
    d = {'plans': change(3, objets=[{'dessin': 'casque', 'mot': 'guerre'}]), 'dessins': [{'nom': 'horloge', 'prompt': 'x'}, {'nom': 'casque', 'prompt': 'y'}]}
    e = S.echanger(d, 'horloge', 'casque')
    assert e['plans'][0]['dessin'] == e['plans'][3]['dessin'] == 'casque' and e['plans'][3]['objets'] == [] and [x['nom'] for x in e['dessins']] == ['casque'] and d['plans'][0]['dessin'] == 'horloge'
    d['plans'][2] = {'type': 'decor', 'phrases': [3], 'fond': 'palais', 'objets': [{'dessin': 'casque', 'etiquette': 'x', 'mot': 'roi', 'geste': 'leve'}]}
    e = S.echanger(d, 'palais', None)['plans'][2]; assert e['type'] == 'objets' and 'fond' not in e and e['objets'][0]['dessin'] == 'casque'
    d = {'plans': [{'type': 'objets', 'phrases': [2], 'objets': [{'dessin': 'horloge', 'etiquette': 'a', 'mot': 'a'}, {'dessin': 'casque', 'etiquette': 'b', 'mot': 'b'}]}], 'dessins': d['dessins']}
    assert [x['etiquette'] for x in S.echanger(d, 'horloge', 'casque')['plans'][0]['objets']] == ['b']


def test_un_mot_qui_se_retourne_et_un_nombre_geant_sont_courts():
    L = lambda b: change(1, lignes=[{'a': 'septembre', 'b': b, 'mot': 'septembre'}, {'a': 'sept', 'b': '7', 'mot': 'sept'}])
    assert any('capitale impériale' in x for x in mal(L('capitale impériale'))) and not any('trop long' in x for x in mal(L('septième mois')))
    assert any('trop long' in x for x in mal(change(1, type='chiffre', nombre='sept millions', etiquette='x', dessin='horloge', mot='sept')))


def test_les_dessins_gardent_leur_couleur():
    d = S.lire_plans(LIGNES.replace('a marble statue', 'black and white engraving, a marble statue').replace('red cover"', 'red cover, black and white engraving"')); assert not any('black and white' in x['prompt'] for x in d['dessins'])
    d = S.reparer(S.lire_plans(LIGNES.replace('Charles IX / Charles', 'le roi / Charles')), T); assert d['plans'][2]['etiquette'] == 'Le roi'


def test_une_retouche_ne_change_que_le_plan_en_cause():
    d = S.lire_plans(LIGNES); n = S.lire_plans('3 | preuve | doc1 / Le roi / roi\nDESSIN livre : a red book', d)
    assert n['plans'][2]['mot'] == 'roi' and n['plans'][:2] == d['plans'][:2] and n['plans'][3] == d['plans'][3] and {x['nom']: x['prompt'] for x in n['dessins']}['livre'] == 'a red book'
    n = S.lire_plans('2-3 | mots | septembre / sept / septembre ; sept / 7 / sept', d); assert [p['phrases'] for p in n['plans']] == [[1], [2, 3], [4]]


def test_un_dessin_a_faux_chiffres_est_remplace_par_le_code():
    # 25/12/2026 : six découpages de suite refusés pour « calendrier », que le modèle n'a jamais su changer
    d = {'plans': copy.deepcopy(P), 'dessins': [{'nom': 'calendrier', 'prompt': 'an old paper calendar with empty squares, black inks'}, {'nom': 'registre', 'prompt': 'an open book on a table'}]}
    d['plans'][0]['dessin'] = d['plans'][3]['dessin'] = 'calendrier'; d['plans'][3]['objets'] = [{'dessin': 'registre', 'mot': 'roi'}]
    n = S.reparer(d, T, D); z = {x['nom']: x['prompt'] for x in n['dessins']}
    assert 'calendrier' not in z and n['plans'][0]['dessin'] == n['plans'][3]['dessin'] and n['plans'][0]['dessin'] in z and len(z) == 2, z
    assert not any('faux chiffres' in x or 'pas décrit' in x for x in S.reproches(n, T, F, D)), S.reproches(n, T, F, D)


def test_un_remplacant_deja_pris_laisse_la_place_au_suivant():
    d = {'plans': copy.deepcopy(P), 'dessins': [{'nom': 'horloge', 'prompt': 'an almanac'}, {'nom': 'soleil', 'prompt': 'a sun'}]}; d['plans'][3]['objets'] = [{'dessin': 'soleil', 'mot': 'roi'}]
    n = S.reparer(d, T, D); assert n['plans'][0]['dessin'] not in ('horloge', 'soleil') and {x['nom']: x['prompt'] for x in n['dessins']}['soleil'] == 'a sun', n


def test_un_document_qui_nomme_autre_chose_que_le_texte_n_est_pas_une_preuve():
    # 25/12/2026 : l'édit de Moulins (1566) gardé pour la phrase qui parle du texte de 1564
    j = lambda montre, credit: S.document_juste({'montre': montre, 'credit': credit, 'phrase': 3}, T, F)
    assert not j("page de titre de l'Édit de Moulins", 'Édit de Moulins, 1566, auteur inconnu') and not j("statue de l'empereur Marc Aurèle", 'Statue, IIe siècle')
    assert not j('texte de loi imprimé', 'Édit royal, 1566, auteur inconnu')
    assert j('Portrait de Charles IX de France', 'Portrait de Charles IX, 1572, François Clouet') and j('texte de loi imprimé', 'Édit royal, 1564') and j('pièce de monnaie romaine en argent', 'Denier romain, Ier siècle')


def test_une_etiquette_ne_nomme_rien_hors_du_texte():
    p = change(2, etiquette='Édit de Moulins'); assert any('Moulins' in x for x in mal(p)), mal(p)
    n = S.reparer({'plans': p, 'dessins': [{'nom': k, 'prompt': v} for k, v in Z.items()]}, T, D, F); assert 'Moulins' not in n['plans'][2]['etiquette'] and n['plans'][2]['etiquette'], n['plans'][2]


def test_un_dessin_ne_porte_pas_deux_noms():
    p = copy.deepcopy(P); p[1] = {'type': 'objets', 'phrases': [2], 'objets': [{'dessin': 'soleil', 'etiquette': 'Mars', 'mot': 'mois'}]}; p[2] = {'type': 'objets', 'phrases': [3], 'objets': [{'dessin': 'soleil', 'etiquette': 'Espagne', 'mot': 'roi'}]}
    assert any('soleil' in x and 'Espagne' in x for x in S.faiblesses({'plans': p})) and not S.faiblesses({'plans': P}), S.faiblesses({'plans': P})


def test_une_ligne_presque_juste_se_lit():
    # 25/12/2026 : le forum, le Romain qui marche et le champ de bataille jetés quatre fois pour un « ; » mal placé
    d = S.lire_plans("""2 | decor | fond=forum ; dessin=romain / etiquette=Chez les Romains / mot=Romains ; geste=marche
5 | decor | fond=champ de bataille ; dessin=bouclier / geste=entre
9 | frise | an=Moyen Âge / etiquette=Noël / dessin=bougie ; an=Pâques / etiquette=Pâques / dessin=coquille
11 | reponse | dessin=soleil / cle=janvier ; texte=une guerre romaine * / mot=guerre ; texte=un roi de France / mot=roi ; + dessin=casque / + dessin=couronne""")
    assert [p['type'] for p in d['plans']] == ['decor', 'decor', 'frise', 'reponse'], d['plans']
    assert d['plans'][0]['objets'] == [{'dessin': 'romain', 'etiquette': 'Chez les Romains', 'mot': 'Romains', 'geste': 'marche'}] and d['plans'][1]['objets'][0]['geste'] == 'marche', d['plans']
    assert d['plans'][2]['dates'][0]['mot'] == 'Moyen Âge' and [(x['dessin'], x['mot']) for x in d['plans'][3]['objets']] == [('casque', 'guerre'), ('couronne', 'roi')], d['plans'][3]


def test_un_plan_ne_couvre_pas_en_silence_une_phrase_dont_il_ne_montre_rien():
    t = copy.deepcopy(T); t['phrases'].insert(2, {'role': 'fait', 'dit': "Mais une guerre éclate très loin en Espagne.", 'faits': ['f1']}); p = copy.deepcopy(P); p[1]['phrases'] = [2, 3]; p[2]['phrases'] = [4]; p[3]['phrases'] = [5]
    n = S.reparer({'plans': p, 'dessins': [{'nom': k, 'prompt': v} for k, v in Z.items()]}, t, D, F); assert [q['phrases'] for q in n['plans']] == [[1], [2], [3], [4], [5]], n['plans']


def test_un_nombre_geant_n_est_pas_celui_du_premier_janvier():
    p = copy.deepcopy(P); p[1] = {'type': 'chiffre', 'phrases': [2], 'nombre': '1', 'etiquette': 'Mois', 'dessin': 'horloge', 'mot': 'mois'}
    assert any('nombre géant' in x for x in mal(p)) and S.reparer({'plans': p, 'dessins': [{'nom': k, 'prompt': v} for k, v in Z.items()]}, T, D, F)['plans'][1]['type'] == 'objets'


def test_un_decoupage_sans_lieu_est_faible():
    assert any('decor' in x for x in S.faiblesses({'plans': P * 3})) and not any('decor' in x for x in S.faiblesses({'plans': P}))
    d = {'plans': [P[0], {'type': 'mots', 'phrases': [2], 'lignes': [{'a': 'poste', 'b': 'mars', 'mot': 'mars'}]}, P[3]]}; assert any('mots' in x for x in S.faiblesses(d, {'phrases': [{'dit': 'x'}, {'dit': 'Ils prennent leur poste en mars.'}]}))


def test_la_premiere_phrase_d_un_plan_double_n_est_pas_muette():
    t = copy.deepcopy(T); t['phrases'].insert(1, {'role': 'fait', 'dit': "Rome est pressée d'y envoyer ses consuls.", 'faits': ['f1']}); p = copy.deepcopy(P); p[1]['phrases'] = [2, 3]; p[2]['phrases'] = [4]; p[3]['phrases'] = [5]
    n = S.reparer({'plans': p, 'dessins': [{'nom': k, 'prompt': v} for k, v in Z.items()]}, t, D, F); assert [q['phrases'] for q in n['plans']] == [[1], [2], [3], [4], [5]] and n['plans'][2]['type'] == 'mots', n['plans']


def test_un_seul_vrai_son_par_plan_pose_dans_le_silence():
    # 26/12/2026, le fondateur : des bruitages « trop brouillon qui gâche le rendu » ; un geste, un enregistrement libre, avant que la voix reprenne
    import sons
    e = S.episode('essai', "Pourquoi l'année commence le 1er janvier ?", T, {'plans': P, 'dessins': []}, D, 'antique')
    for p in e['plans']: assert len(p['sons']) <= 1 and all(x['son'] in sons.banque() and 'gain' not in x for x in p['sons']), p
    assert e['sons_tries'] and all(p['a'] == f"p{n:02d}" for p, n in zip(e['plans'], (1, 2, 3, 4, 5))) and not any('silence_avant' in p for p in e['phrases'])


def test_les_scenes_neuves_sont_dans_le_catalogue():
    # les scènes du film du nouvel an (porte close, ville en fête, grande roue), remplies par le robot ; aucune ligne de code écrite par le modèle
    t = {'phrases': [{'role': 'question', 'dit': "Pourquoi l'année commence le 1er janvier ?", 'faits': []}, {'role': 'fait', 'dit': "À Rome, le nouvel an se fête en mars.", 'faits': ['f1']},
                     {'role': 'fait', 'dit': "Impossible de partir avant mars.", 'faits': ['f1']}, {'role': 'fait', 'dit': "Alors Rome avance l'année au 1er janvier.", 'faits': ['f1']}, {'role': 'reponse', 'dit': "Donc c'est à cause d'une guerre et d'un roi.", 'faits': ['f1']}]}
    l = """AMBIANCE antique
1 | question | cle=janvier / dessin=horloge
2 | ville | dessin=temple / foule=foule / texte=En mars / mot=mars
3 | porte | dessin=porte / qui=consul / texte=Pas avant mars / mot=mars
4 | roue | fond=salle / dessin=consul / de=mars / a=janvier / repere=Nouvel an / mot=janvier
5 | reponse | dessin=horloge / cle=cause ; texte=une guerre * / mot=guerre ; texte=un roi / mot=roi
""" + '\n'.join(f'DESSIN {n} : {z}' for n, z in (('horloge', 'a large round clock'), ('temple', 'an ancient roman temple'), ('foule', 'a cheering ancient roman crowd'), ('porte', 'a closed ancient roman bronze door'), ('consul', 'an ancient roman consul seen from behind'), ('salle', 'an empty ancient roman hall')))
    d = S.lire_plans(l); assert [p['type'] for p in d['plans']] == ['question', 'ville', 'porte', 'roue', 'reponse'], d; bad = lambda d: S.reproches(d, t, F, [])
    assert bad(d) == [], bad(d); assert S.lire_plans(S.en_lignes(d))['plans'] == d['plans']; assert bad(S.reparer(d, t, [], F)) == [] and [p['type'] for p in S.reparer(d, t, [], F)['plans']] == [p['type'] for p in d['plans']]
    e = S.episode('essai', 'Pourquoi ?', t, d, [], 'antique'); v, p, r = e['plans'][1:4]
    assert (v['scene'], p['scene'], r['scene']) == ('doc_ville', 'doc_porte', 'doc_roue') and v['reglages']['banniere']['lignes'] == [['EN', .62], ['MARS', 1]] and [x[0] for x in p['reglages']['ecriteau']] == ['PAS AVANT', 'MARS'] and (r['reglages']['de'], r['reglages']['a']) == (2, 0) and r['reglages']['cases'][8] == 'SEPT.'
    assert v['origine']['ia'] and {x['nom']: x['genre'] for x in S.images_a_dessiner(d)}['salle'] == 'decor' and [x['l'] for x in S.images_a_dessiner(d) if x['nom'] == 'foule'] == [1024]
    def avec(i, **k): n = copy.deepcopy(d); n['plans'][i].update(k); return n
    assert bad(avec(3, de='Noël')) and bad(avec(3, de='janvier')) and bad(avec(2, texte='Fermé en juin')) and bad(avec(1, texte='Pas dit du tout'))
    ouvert = copy.deepcopy(t); ouvert['phrases'][2]['dit'] = 'Tout le monde part en mars.'; assert any('porte' in x for x in S.reproches(d, ouvert, F, []))          # une porte close ne sert que si quelque chose est empêché
    deux = copy.deepcopy(d); deux['plans'][1] = {**copy.deepcopy(d['plans'][2]), 'phrases': [2]}; assert bad(deux)                                              # une seule fois par film
    for nom, par in (('porte', 'consul'), ('salle', None), ('foule', 'temple')): n = S.echanger(d, nom, par); assert nom not in str(n['plans']).replace("'type': 'porte'", '') and not [x for x in bad(n) if 'dessin' in x and 'ne sert' not in x], (nom, bad(n)); S.episode('essai', 'Pourquoi ?', t, n, [], 'antique')


def test_la_couronne_va_avec_le_roi():
    p = copy.deepcopy(P); p[3]['objets'] = [{'dessin': 'couronne', 'mot': 'guerre'}, {'dessin': 'epee', 'mot': 'roi'}]; z = [{'nom': k, 'prompt': 'x'} for k in ('horloge', 'couronne', 'epee')]
    assert [(x['dessin'], x['mot']) for x in S.reparer({'plans': p, 'dessins': z}, T, D, F)['plans'][3]['objets']] == [('epee', 'guerre'), ('couronne', 'roi')]


def test_une_liste_montre_plus_d_une_chose():
    t = {'phrases': [{'dit': "L'année change à Noël, en mars ou à Pâques, selon les endroits."}]}; o = {'dessin': 'cloche', 'etiquette': 'Moyen Âge', 'mot': 'Noël'}
    assert any('liste' in x for x in S.faiblesses({'plans': [{'type': 'objets', 'phrases': [1], 'objets': [o]}]}, t)) and not S.faiblesses({'plans': [{'type': 'objets', 'phrases': [1], 'objets': [o, {'dessin': 'oeuf', 'etiquette': 'Pâques', 'mot': 'Pâques'}]}]}, t)


def test_l_epee_perdue_est_remplacee_par_une_arme():
    assert S.famille('epee', ['couronne', 'casque', 'cloche', 'bouclier']) == ['casque', 'bouclier'] and S.famille('oeuf', ['couronne', 'cloche']) == ['couronne', 'cloche'] and S.famille('epee', ['couronne']) == ['couronne']


def test_une_etiquette_apprend_quelque_chose():
    def L(e): return ' '.join(S.faiblesses({'plans': [{'type': 'objets', 'phrases': [2], 'objets': [{'dessin': 'casque', 'etiquette': e, 'mot': 'x'}]}]}))
    for e in ('Poste', 'Changement', 'Habitude perdue', 'Le début'): assert e in L(e), e           # vues dans l'épisode du 1er janvier, le 26/12/2026
    for e in ('Consuls', 'Guerre', 'Noël', 'Le début de Rome', 'Prise de poste'): assert 'n’apprend rien' not in L(e), e


if __name__ == '__main__':
    R = [(n, f) for n, f in list(globals().items()) if n.startswith('test_')]; rates = 0
    for n, f in R:
        try: f(); print('ok   ', n)
        except Exception as x: rates += 1; print('ÉCHEC', n, type(x).__name__, x)
    print(f'{len(R) - rates}/{len(R)}'); sys.exit(bool(rates))
