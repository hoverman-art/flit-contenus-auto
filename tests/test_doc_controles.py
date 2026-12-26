"""Les contrôles avant l'envoi, les légendes et le choix du sujet. Lancer : python3 tests/test_doc_controles.py"""
import datetime, os, sys, tempfile
os.environ.setdefault('FLIT_ETAT', tempfile.mkdtemp())
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'chaine'))
import doc_controles as C, doc_sujet as J

B = lambda t, x0, x1, y0, y1, vu=True: {'texte': t, 'x0': x0, 'x1': x1, 'y0': y0, 'y1': y1, 'vu': vu}


def test_un_texte_doit_se_lire_en_entier():
    assert C.textes_mal_places([[B('1564', 200, 800, 400, 600)]] * 3, True) == []
    assert C.textes_mal_places([[B('1564', 600, 1200, 400, 600)]] * 3, True)                                    # coupé par le bord
    assert C.textes_mal_places([[B('1564', 200, 800, 1300, 1500)]] * 3, True)                                   # sous les sous titres
    assert C.textes_mal_places([[B('1564', 200, 800, 120, 300)]] * 3, True) and not C.textes_mal_places([[B('1564', 200, 800, 120, 300)]] * 3, False)   # sur le nom de la série
    assert C.textes_mal_places([[B('1564', 600, 1200, 400, 600)], [B('1564', 200, 800, 400, 600)], [B('1564', 200, 800, 400, 600)], [B('1564', 200, 800, 400, 600)]], True) == []       # il arrive, puis se lit
    assert C.textes_mal_places([[B('1564', 200, 800, 400, 600, False)]] * 3, True)                              # jamais montré


def test_un_texte_reste_assez_longtemps():
    # quatre relevés par seconde : « Mars » arrivé sur le dernier mot ne se lisait qu'un quart de seconde (25/12/2026)
    bon, loin = [B('Mars', 200, 800, 400, 600)], [B('Mars', 200, 800, 400, 600, False)]; assert C.textes_mal_places([loin, loin, bon, bon], True) and not C.textes_mal_places([loin, bon, bon, bon], True)


def test_un_plan_n_est_jamais_vide_plus_de_sept_dixiemes():
    # un relevé toutes les 7 images à partir de la 4e ; l'arche nue de « La preuve se cache dans nos mois », vue par la session principale le 26/12/2026
    V, F = True, False
    assert C.trop_vide([V] * 12) == '' and C.trop_vide([F, F, V, V, V]) == '' and C.trop_vide([V, V, F, F, V, V]) == ''
    assert C.trop_vide([F, F, F, V, V]) and C.trop_vide([V, V, F, F, F, V]) and C.trop_vide([V, V, V, F, F, F]) and C.trop_vide([F] * 5)
    r = {'03-mots': {'serie': True, 'images': [], 'choses': [F, F, F, F, V]}}; assert '03-mots' in C.ecran(r)['dit'] and 'vide' in C.ecran(r)['dit']


def test_une_chose_compte_quand_elle_est_vraiment_dans_le_cadre():
    b = lambda **k: {'vu': True, 'x0': 300, 'x1': 780, 'y0': 400, 'y1': 1000, **k}
    assert C.presente(b()) and not C.presente(b(vu=False)) and not C.presente(b(y0=-700, y1=-100)) and not C.presente(b(x0=1100, x1=1500)) and not C.presente(b(y0=700, y1=710))      # couché, vu par la tranche


def test_deux_textes_ne_se_couvrent_pas():
    a, b = B('153', 200, 800, 400, 600), B('les consuls', 250, 750, 500, 700)
    assert C.textes_mal_places([[a, b]] * 3, True) and C.textes_mal_places([[a, B('x', 200, 800, 610, 700)]] * 3, True) == []


def test_un_sous_titre_tient_dans_sa_bande():
    assert C.bandes_mauvaises([{'texte': 'a', 'l': 900, 'h': 202}]) == [] and C.bandes_mauvaises([{'texte': 'a', 'l': 1000, 'h': 121}]) and C.bandes_mauvaises([{'texte': 'a', 'l': 900, 'h': 283}])          # trois lignes : la mention serait couverte


def test_les_legendes_ne_disent_rien_de_plus_que_le_texte():
    T = {'phrases': [{'role': 'question', 'dit': "Pourquoi l'année commence le 1er janvier ?"}, {'role': 'fait', 'dit': 'En 1564, le roi tranche.'}, {'role': 'reponse', 'dit': "Donc c'est à cause d'une guerre romaine."}]}
    F = {'f1': {'sources': [{'url': 'https://www.herodote.net/x'}, {'url': 'https://fr.wikipedia.org/wiki/Y'}]}}
    L = C.legendes("Pourquoi l'année commence le 1er janvier ?", T, F, [{'credit': 'Portrait de Charles IX, Clouet, domaine public'}], True)
    assert set(L) == {'tiktok', 'instagram', 'youtube', 'linkedin'} and len(L['youtube']['titre']) <= 100 and 'Clouet' in L['instagram'] and 'IA' in L['tiktok'] and 'herodote.net' in L['youtube']['description']
    assert C.legendes_mauvaises(L, T) == [] and 'guerre romaine' not in L['tiktok']                               # la réponse se découvre dans la vidéo
    for x in ({**L, 'tiktok': L['tiktok'] + '\nEn 1789.'}, {**L, 'linkedin': 'Un quiz est prêt dans Flit sur ce sujet'}, {**L, 'tiktok': 'a — b'}): assert C.legendes_mauvaises(x, T)


def test_le_calendrier_donne_les_sujets_des_dix_jours():
    m = J.moments(datetime.date(2026, 12, 28)); assert any('1er janvier' in x['quoi'] for x in m) and any('roi' in x['quoi'].lower() for x in m) and not any('Noël' in x['quoi'] for x in m)
    assert any('Pâques' in x['quoi'] for x in J.moments(datetime.date(2027, 3, 22)))                             # Pâques 2027 : le 28 mars


def test_les_suggestions_sont_triees_par_les_regles():
    S = [('google', 'pourquoi on mange une galette des rois'), ('tiktok', 'pourquoi on mange la galette des rois'), ('google', 'pourquoi mon chat miaule'), ('youtube', 'pourquoi on tousse'), ('google', "origine de la galette des rois")]
    r = J.retenir(S, [{'quoi': 'la galette des rois', 'jours': 9}], [])
    assert len(r) == 1 and r[0]['lieux'] == ['google', 'tiktok'] and r[0]['moment'], r
    assert J.retenir(S, [], [{'question': 'Pourquoi on mange une galette des rois ?'}]) == []


def test_une_scene_entiere_n_est_jamais_dite_vide():
    # porte, ville, roue : leurs textes sont peints à une place fixe, réglée à la main ; elles ne déclarent ni textes ni choses
    P = [{'id': 'a', 'matiere': 'scene', 'scene': n, 'debut': 0, 'fin': 4, 'reglages': {}} for n in ('doc_porte', 'doc')]; m = lambda q: {'textes': [[]] * 9, 'choses': [[]] * 9}
    assert C.ecran(C.relever(P[:1], m, tempfile.mkdtemp()))['ok'] and not C.ecran(C.relever(P[1:], m, tempfile.mkdtemp()))['ok']


if __name__ == '__main__':
    R = [(n, f) for n, f in list(globals().items()) if n.startswith('test_')]; rates = 0
    for n, f in R:
        try: f(); print('ok   ', n)
        except Exception as x: rates += 1; print('ÉCHEC', n, type(x).__name__, str(x)[:300])
    print(f'{len(R) - rates}/{len(R)}'); sys.exit(bool(rates))
