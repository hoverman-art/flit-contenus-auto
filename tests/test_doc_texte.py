"""Le texte du robot des documentaires : ce que le modèle propose passe par des règles. Lancer : python3 tests/test_doc_texte.py"""
import os, sys, tempfile
os.environ.setdefault('FLIT_ETAT', tempfile.mkdtemp())
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'chaine'))
import doc_recherche as D, doc_texte as T

PAGES = [{'url': 'https://fr.wikipedia.org/wiki/Jour_de_l%27an', 'titre': "Jour de l'an", 'paragraphes': ["En 153 av. J.-C., le jour de l'investiture des consuls, jusqu'alors fixé au 15 mars, passe au 1er janvier. Les Romains dédient ce jour à Janus."]},
         {'url': 'https://en.wikipedia.org/wiki/Roman_calendar', 'titre': 'Roman calendar', 'paragraphes': ["The beginning of the consular year changed from March to 1 January in 153 BC to respond to a rebellion in Hispania."]},
         {'url': 'https://exemple.org/a', 'titre': 'x', 'paragraphes': ["In 153 BC, consuls began to assume power on January 1, which now marked the beginning of the year.", "Why January 1 was chosen isn't known for certain by any historian of ancient Rome."]}]
PH = D.toutes(PAGES)


def test_une_date_abregee_ne_coupe_pas_la_phrase():
    assert D.phrases(PAGES[0]['paragraphes'][0])[0].endswith('passe au 1er janvier.')


def test_un_numero_devient_l_extrait_de_la_page():
    f = T.avec_sources([{'fait': 'En 153 avant notre ère, les consuls prennent leur poste le 1er janvier.', 'preuves': [1, 4, 99]}], PH)
    assert list(f) == ['f1'] and [s['extrait'] for s in f['f1']['sources']] == [PH[0]['dit'], PH[3]['dit']]      # le numéro inventé sort


def test_on_cherche_la_deuxieme_preuve_sur_un_autre_site():
    f = {'fait': 'En 153, les consuls prennent leur poste le 1er janvier.', 'sources': [{'url': PH[0]['url'], 'extrait': PH[0]['dit']}]}
    c = T.candidates(f, PH)
    assert c and c[0]['site'] == 'exemple.org' and all(x['site'] != 'wikimedia.org' for x in c)


def test_la_prudence_ne_se_dit_qu_une_fois():
    F_ = {'f1': {'fait': 'x', 'sources': [], 'doute': True}, 'f2': {'fait': 'y', 'sources': []}}; P = lambda *a: {'phrases': [{'role': r, 'dit': d, 'faits': f} for r, d, f in a]}
    deux = P(('fait', 'La fête vient sans doute des Romains.', ['f1']), ('fait', 'Le roi du jour, lui, vient de Rome.', ['f1']), ('reponse', 'Donc la galette vient de Rome.', ['f1', 'f2']))
    assert T.sans_prudence(deux, F_) == [], 'une fois dite, la prudence vaut pour la suite'
    trop = P(('fait', 'La fête vient sans doute des Romains.', ['f1']), ('reponse', 'Donc on tire les rois sans doute depuis le XIVe siècle.', ['f2'])); assert T.prudence_en_trop(trop, F_) == [1] and T.prudence_en_trop(deux, F_) == []


def test_un_fait_discute_se_dit_avec_prudence():
    faits = {'f1': {'fait': 'x', 'sources': [], 'doute': True}}
    assert T.sans_prudence({'phrases': [{'role': 'fait', 'dit': 'Une révolte change tout.', 'faits': ['f1']}]}, faits) == [0]
    assert T.sans_prudence({'phrases': [{'role': 'fait', 'dit': 'Une révolte a sans doute tout changé.', 'faits': ['f1']}]}, faits) == []


def test_un_texte_nettoye_garde_ses_mots():
    t = T.propre({'phrases': [{'role': 'fait', 'dit': 'Rome attend — déjà — la guerre .', 'faits': ['[f1]', 'f2 ']}]})
    assert t['phrases'][0] == {'role': 'fait', 'dit': 'Rome attend, déjà, la guerre.', 'faits': ['f1', 'f2']}


def test_le_numero_d_une_preuve_n_est_pas_un_nombre_du_fait():
    assert T.CROCHETS.sub('', "L'année commençait en mars [2, 41].") == "L'année commençait en mars."
    assert T.CROCHETS.sub('', 'Le roi décide (1564).') == 'Le roi décide (1564).'


def test_une_date_vue_sur_un_seul_site_se_retire():
    P = {'https://a.fr/x': 'En 1564, le roi Charles IX choisit le 1er janvier.', 'https://b.fr/y': 'Le roi Charles IX choisit le 1er janvier pour tout le royaume.'}
    f = {'id': 'f1', 'fait': 'En 1564, Charles IX choisit le 1er janvier.', 'sans_date': 'Un jour, le roi Charles IX choisit le 1er janvier.', 'sources': [{'url': u, 'extrait': t} for u, t in P.items()]}
    assert T.au_mieux(f, P)['fait'].startswith('Un jour'); assert T.au_mieux({**f, 'sans_date': ''}, P)['fait'] == f['fait']



def test_la_note_au_bout_de_la_phrase_donne_la_source():
    page = '''<p id="a">Rien ici.<sup><a href="#cite_note-9">9</a></sup></p><p>En <b>153</b>, le <a rel="mw:WikiLink" href="https://en.wikipedia.org/wiki/Roman_Senate" title="Roman Senate">Roman Senate</a> changed the first day.<sup class="reference"><a href="#cite_note-1">1</a></sup></p>
    <ol><li about="#x" id="cite_note-1" data-mw="1"><a href="https://web.archive.org/web/2014/https://a.org/b">x</a> <a class="external" href="https://www.livius.org/li/periochae.html#47">Livy</a></li><li id="cite_note-9"><a href="https://autre.org/page">y</a></li></ol>'''
    assert D.sources_de(page, 'En 153, le Roman Senate changed the first day.') == (['https://www.livius.org/li/periochae.html#47'], ['Roman_Senate'])


def test_les_traces_d_autrefois_sortent_des_pages():
    P = [{'url': 'https://a.fr/x', 'titre': '', 'paragraphes': ["Le mot décembre signifie dixième, car il était le dixième mois de l'année romaine. Il fait souvent froid pendant tout le mois de décembre en Europe."]},
         {'url': 'https://b.com/y', 'titre': '', 'paragraphes': ["For example, September and December meant seventh month and tenth month, respectively."]}]
    assert [p['site'] for p in D.traces(P, 'Pourquoi décembre ?')] in (['a.fr', 'b.com'], ['b.com', 'a.fr'])



def test_des_lignes_simples_changent_le_texte():
    t = {'phrases': [{'dit': 'Pourquoi ?', 'faits': []}, {'dit': 'Avant, en mars.', 'faits': ['f1']}, {'dit': 'Inutile.', 'faits': ['f2']}, {'dit': 'Donc voilà.', 'faits': ['f1']}]}
    L = T.lignes("2 : Avant, l'année commence en mars. [f1, f3]\n2+ : Décembre veut dire dixième. [f4]\n3 : SUPPRIMER\n1 : Autre question ?\n4+ : Une phrase de plus. [f5]\n\nVoilà.")
    P = T.appliquer(t, L)['phrases']
    assert [p['dit'] for p in P] == ['Pourquoi ?', "Avant, l'année commence en mars.", 'Décembre veut dire dixième.', 'Une phrase de plus.', 'Donc voilà.'], P
    assert P[1]['faits'] == ['f1', 'f3'] and P[-1]['role'] == 'reponse'
    assert T.lignes('Rome décide.') == [(None, False, 'Rome décide.', [])]
    assert T.lignes('Pourquoi ? [?]') == [(None, False, 'Pourquoi ?', [])]
    assert T.lignes('En 153 av. J.-C., Rome décide. [f2 et f3]') == [(None, False, 'En 153 av. J.-C., Rome décide.', ['f2', 'f3'])]



def test_une_nuance_n_est_pas_un_reproche_une_cause_si():
    t = {'phrases': [{'dit': 'Pourquoi ?', 'faits': []}, {'dit': 'Avant, en mars.', 'faits': ['f1']}, {'dit': 'Donc voilà.', 'faits': ['f1']}]}; F = {'f1': {'fait': 'x', 'sources': [{'url': 'u', 'extrait': 'y'}]}}
    vrai = T.M.demander
    def avec(ajout):
        L = [{'reponse': 'r', 'flou': [], 'clarte': 9, 'envie': 9}, {'trop': [{'n': 2, 'ajout': ajout, 'raison': 'z'}], 'meme': True}]; T.M.demander = lambda *a, **k: L.pop(0)
        try: return T.relire('q', 'r', t, F)
        finally: T.M.demander = vrai
    assert avec('nuance')[:2] == (9.0, []) and avec('cause')[1] and avec('cause')[0] < 8


def test_une_phrase_ajoutee_ne_se_repete_pas():
    t = {'phrases': [{'dit': 'Pourquoi ?', 'faits': []}, {'dit': 'Avant, en mars.', 'faits': ['f1']}, {'dit': 'Donc voilà.', 'faits': ['f1']}]}
    assert len(T.appliquer(t, T.lignes('2+ : Avant, en mars ! [f1]'))['phrases']) == 3



def test_la_reponse_sans_preuve_reprend_celles_des_phrases_qu_elle_resume():
    F = {'f1': {'fait': "L'Église a transformé les Saturnales romaines en fête de l'Épiphanie."}, 'f2': {'fait': 'Les boulangers vendent des galettes.'}}
    t = {'phrases': [{'role': 'question', 'dit': 'Pourquoi ?', 'faits': []}, {'role': 'fait', 'dit': 'Une fête.', 'faits': ['f1']}, {'role': 'fait', 'dit': 'Un commerce.', 'faits': ['f2']}, {'role': 'reponse', 'dit': "Donc, l'Église a transformé les Saturnales en Épiphanie.", 'faits': []}]}
    assert T.citer(t, F)['phrases'][-1]['faits'] == ['f1'] and T.citer(t, F)['phrases'][1]['faits'] == ['f1']


def test_un_reproche_se_verifie_dans_les_sources():
    F = {'f2': {'fait': 'Lors de ces fêtes, une fève permettait d’élire le maître des Saturnales.', 'sources': [{'extrait': "ces fêtes qui duraient sept jours et où tout était autorisé, ils élisaient le roi du festin au moyen d'une fève."}]},
         'f3': {'fait': "L'Église catholique a transformé cette coutume païenne en fête de l'Épiphanie.", 'sources': []}}
    rep = "On mange la galette car l'Église a transformé la coutume romaine des Saturnales en fête de l'Épiphanie."
    v = lambda dit, ajout='cause', faits=('f2',), role='fait': T.invente({'ajout': ajout}, {'dit': dit, 'faits': list(faits), 'role': role}, F, rep)
    assert not v('Ces fêtes duraient sept jours.', 'nombre') and not v('Pendant ces fêtes, tout était autorisé.', 'evenement')          # c'est dans la source, le relecteur ne l'a pas vu
    assert not v('Regarde la fève cachée dans ton gâteau.', 'personne', ())                                                            # une accroche n'affirme rien
    assert not v("Donc, on mange la galette car l'Église a transformé les Saturnales romaines en fête de l'Épiphanie.", role='reponse')      # c'est la réponse prouvée elle même
    assert v('Ces fêtes duraient neuf jours.', 'nombre') and v('Le pape Jules invente la galette.', 'personne') and v('Ces fêtes duraient sept jours parce que le roi était au festin.') and v('Donc, on mange la galette pour rendre fous les boulangers parisiens.', role='reponse')


def test_une_phrase_refusee_s_enleve_sans_le_modele_si_le_texte_reste_assez_long():
    long = 'mot ' * 14; P = [{'dit': 'Pourquoi ?', 'faits': []}] + [{'dit': f'{long}{i}.', 'faits': ['f1']} for i in range(8)] + [{'dit': 'Donc voilà.', 'faits': ['f1']}]
    t = T.roles({'phrases': P}); n = T.elaguer(t, ['phrase 4 (« mot ») : aucune preuve', 'phrase 5 : dit plus que les preuves (x)'])
    P[5]['dit'] = 'Il décide ' + long + '.'; assert T.elaguer(T.roles({'phrases': P}), ['phrase 5 : dit plus que les preuves (x)']) is None      # « Il » perdrait son nom
    assert len(n['phrases']) == 8 and P[3] not in n['phrases'] and n['phrases'][-1]['role'] == 'reponse'
    assert T.elaguer(t, ['phrase 10 : dit plus']) is None and T.elaguer(t, ['pas clair : « x »']) is None and T.elaguer(t, [f'phrase {i} : x' for i in range(2, 7)]) is None


def _boulangers():
    """Le cas réel du 26/12/2026 (galette des rois, passage 51916233405) : une source dit 1714, l'autre le siècle."""
    S = [{'url': 'https://www.france-pittoresque.com/spip.php?article14340', 'extrait': "Mais voilà qu'en 1714, les boulangers s'avisèrent de faire des galettes et de les envoyer en cadeaux à leurs clients."},
         {'url': 'https://fr.wikipedia.org/wiki/Galette_des_rois', 'extrait': 'Au commencement du XVIIIe siècle, les boulangers envoyaient ordinairement un gâteau des rois à leurs pratiques.'}]
    return {'f5': {'fait': 'Les boulangers offraient gratuitement une galette à leurs clients.', 'sources': S}}, {s['url']: s['extrait'] for s in S}


def test_un_siecle_prouve_deux_fois_n_est_pas_une_invention():
    F, _ = _boulangers(); v = lambda dit, ajout: T.invente({'ajout': ajout}, {'dit': dit, 'faits': ['f5'], 'role': 'fait'}, F, '')
    assert not v('Au XVIIIe siècle, les boulangers ont changé la donne.', 'date') and not v('Au XVIIIe siècle, les boulangers ont changé la donne.', 'nombre')
    assert not T.invente({'ajout': 'cause', 'raison': 'Le fait mentionne 1714, pas le XVIIIe siècle.'}, {'dit': 'Au XVIIIe siècle, les boulangers ont changé la donne.', 'faits': ['f5'], 'role': 'fait'}, F, '')
    assert v('Au XVIe siècle, les boulangers ont changé la donne.', 'date') and v('Au XVIIIe siècle, le pape Jules invente la galette.', 'personne')


def test_une_annee_d_un_seul_site_se_dit_par_son_siecle():
    F, pages = _boulangers(); t = lambda d: {'phrases': [{'role': 'question', 'dit': 'Pourquoi ?', 'faits': []}, {'role': 'fait', 'dit': d, 'faits': ['f5']}, {'role': 'reponse', 'dit': 'Donc voilà.', 'faits': ['f5']}]}
    d = lambda x: T.dater(t(x), F)['phrases'][1]['dit']
    assert d('En 1714, les boulangers offrent une galette.') == 'Au XVIIIe siècle, les boulangers offrent une galette.'
    assert d('Plus tard, en 1714, les boulangers changent.') == 'Plus tard, au XVIIIe siècle, les boulangers changent.' and d('Depuis 1714, ils offrent.') == 'Depuis le XVIIIe siècle, ils offrent.'
    assert d('En 1914, les boulangers arrêtent.') == 'En 1914, les boulangers arrêtent.'                                    # ce siècle là n'est pas prouvé : la règle la refusera
    assert not T.R.phrases_mal_prouvees(T.dater(t('En 1714, les boulangers offrent une galette.'), F), F, pages)


def test_un_siecle_se_prouve_deux_fois_comme_une_annee():
    F, pages = _boulangers(); m = lambda d: T.R.phrases_mal_prouvees({'phrases': [{'role': 'fait', 'dit': d, 'faits': ['f5']}]}, F, pages)
    assert T.R.siecles('800 galettes, 14th century, en 1714, 46 av. J.-C., au Ier siècle avant', True) == {14, 18, -1}
    assert not m('Au XVIIIe siècle, les boulangers offrent une galette.') and 'XVIe siècle' in m('Au XVIe siècle, les boulangers offrent une galette.')[0][1]


def test_deux_phrases_qui_se_suivent_ne_disent_pas_la_meme_chose():
    P = lambda *d: T.roles({'phrases': [{'dit': x, 'faits': ['f1']} for x in ('Pourquoi ?',) + d + ('Donc voilà.',)]})
    r = lambda *d: [p['dit'] for p in T.sans_echo(P(*d))['phrases'][1:-1]]
    assert r('Pendant ces fêtes, on utilisait des fèves pour élire un roi.', 'Ils utilisaient des fèves pour élire un roi.') == ['Pendant ces fêtes, on utilisait des fèves pour élire un roi.']
    assert r('On utilisait des fèves pour élire le roi.', 'Pendant ces fêtes, on utilisait des fèves pour élire le roi du festin.') == ['Pendant ces fêtes, on utilisait des fèves pour élire le roi du festin.']
    assert len(r('Ils offraient une galette à leurs clients.', "Pendant la Révolution, le nom a même changé.")) == 2


if __name__ == '__main__':
    R = [(n, f) for n, f in list(globals().items()) if n.startswith('test_')]; rates = 0
    for n, f in R:
        try: f(); print('ok   ', n)
        except Exception as x: rates += 1; print('ÉCHEC', n, type(x).__name__, x)
    print(f'{len(R) - rates}/{len(R)}'); sys.exit(bool(rates))
