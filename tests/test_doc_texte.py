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


if __name__ == '__main__':
    R = [(n, f) for n, f in list(globals().items()) if n.startswith('test_')]; rates = 0
    for n, f in R:
        try: f(); print('ok   ', n)
        except Exception as x: rates += 1; print('ÉCHEC', n, type(x).__name__, x)
    print(f'{len(R) - rates}/{len(R)}'); sys.exit(bool(rates))
