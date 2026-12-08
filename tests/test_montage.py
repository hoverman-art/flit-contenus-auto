"""La vidéo montée sur le modèle de la Lune (fondateur, 08/12/2026) : sous titres mot à mot, habillages sur le mot dit, carte de France,
et le contrôle du script qui garde chaque habillage dans le cadre du gabarit et recoupe ses nombres. Aucun appel au modèle ni au réseau.
Lancer : python3 -I tests/test_montage.py"""
import os, re, sys, tempfile
os.environ['FLIT_ETAT'] = tempfile.mkdtemp()
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, 'chaine'))
sys.path.insert(0, os.path.join(RACINE, 'gabarits'))
import gabarit_video as V
import video as Vd

LUNE = "Elles ont cartographié la [[gravité]] de la Lune : là où le sol est creux, elle faiblit, à peine."


def test_la_ponctuation_ne_fait_jamais_un_mot():
    mots = V.mots_de("L'info du jour : sous la [[Lune]], il y aurait des [[tunnels]].")
    assert [w for w, _ in mots][-1] == 'tunnels.' and mots[-1][1] is True
    assert "jour :" in [w for w, _ in mots]
    assert [w for w, _ in V.mots_de('Tape « [[la Lune]] » dans Flit.')][:3] == ['Tape', '« la', 'Lune »']


def test_les_sous_titres_tiennent_en_six_mots_et_ne_finissent_pas_sur_de():
    for st in (LUNE, "À l'intérieur, de futurs astronautes seraient à l'abri des [[radiations]], des [[météorites]] et des écarts de [[température]]."):
        mots = V.mots_de(st)
        temps = V.temps_des_mots([w for w, _ in mots], {'debut': 0, 'fin': 6})
        morceaux = V.morceaux_de_sous_titres(mots, temps, 6)
        assert sum(len(g) for g, _, _ in morceaux) == len(mots)
        for g, a, b in morceaux:
            assert len(g) <= 7 and a < b
            if g[-1] != len(mots) - 1:
                assert V.norm(mots[g[-1]][0]) not in {'de', 'la', 'le', 'les', 'des', 'du', 'un', 'une', 'et', 'a', 'l', 'd'}, [mots[i][0] for i in g]


def test_jamais_deux_sous_titres_a_l_ecran_en_meme_temps():
    """Essai Lune du 08/12 : le morceau suivant entrait 60 ms avant que le précédent s'efface, deux textes superposés à l'image."""
    mots = V.mots_de("L'info du jour : sous la [[Lune]], il y aurait des [[tunnels]].")
    temps = V.temps_des_mots([w for w, _ in mots], {'debut': 0, 'fin': 3.0, 'segments': [[0.263, 1.012], [1.245, 2.847]]})
    html = V.sous_titres(mots, temps, 3.2)
    fenetres = [(float(a), float(b)) for a, b in re.findall(r'animation:entre \.01s step-end ([\d.-]+)s 1 both,cache \.01s step-end ([\d.-]+)s', html)]
    assert len(fenetres) == 3
    for (a1, b1), (a2, b2) in zip(fenetres, fenetres[1:]):
        assert a1 < b1 <= a2 < b2, fenetres


def test_les_mots_se_calent_sur_les_pauses_de_la_voix():
    mots = [w for w, _ in V.mots_de("Des vrais, plus larges qu'un [[kilomètre]], cachés sous [[cent mètres]] de roche.")]
    segments = [[0.26, 0.71], [0.97, 2.07], [2.35, 3.63]]
    t = V.temps_des_mots(mots, {'debut': 0, 'fin': 3.8, 'segments': segments})
    assert t == sorted(t)
    assert t[0] == 0.26 and t[mots.index('plus')] == 0.97 and t[mots.index('cachés')] == 2.35
    assert V.instant_du_mot('kilomètres', [(w, False) for w in mots], t, None) == t[mots.index('kilomètre,')]
    assert V.instant_du_mot('cent mètres', [(w, False) for w in mots], t, None) == t[mots.index('cent')]
    assert V.instant_du_mot('radar', [(w, False) for w in mots], t, 9.9) == 9.9


def test_sans_pauses_les_mots_restent_dans_la_phrase():
    mots = [w for w, _ in V.mots_de(LUNE)]
    t = V.temps_des_mots(mots, {'debut': 10, 'fin': 15})
    assert t == sorted(t) and 10 <= t[0] < t[-1] < 15


def test_la_carte_de_france_place_les_villes():
    paris, lyon, brest, strasbourg, marseille = (V.point_sur_la_france(*c) for c in
                                                 ((48.8566, 2.3522), (45.764, 4.8357), (48.3904, -4.4861), (48.5734, 7.7521), (43.2965, 5.3698)))
    assert paris[1] < lyon[1] < marseille[1] and brest[0] < paris[0] < strasbourg[0]
    assert V.point_sur_la_france(40.7128, -74.006) is None and V.point_sur_la_france(None, None) is None


def phrase(dit, hs, scene='photo'):
    return {'dit': dit, 'sous_titre': dit, 'scene': scene, 'photo': 0, 'habillages': hs}


def test_les_habillages_hors_cadre_sont_retires():
    hs = [{'type': 'geant', 'texte': '+1 KM', 'sous': 'de large', 'mot': 'kilomètre'},
          {'type': 'feu_artifice', 'texte': 'x'},
          {'type': 'carte', 'titre': 'Une étude', 'texte': 'un texte beaucoup trop long pour tenir dans un encadré lisible au téléphone, vraiment'},
          {'type': 'tampon', 'texte': 'record battu'}]
    p = phrase("Des vrais, plus larges qu'un kilomètre.", hs)
    propres = Vd.habillages_propres(p, [])
    assert [h['type'] for h in propres] == ['geant', 'tampon'] and propres[1]['texte'] == 'RECORD BATTU'
    assert Vd.habillages_propres(phrase('Accroche du jour ici.', hs, 'titre'), []) == []
    pastilles = {'type': 'pastilles', 'items': [{'texte': 'EBB', 'mot': 'Ebb'}]}  # une seule pastille : ce n'est pas une liste
    assert Vd.habillages_propres(phrase('Deux sondes, Ebb et Flow.', [pastilles]), []) == []
    assert Vd.habillages_propres(phrase('À Lyon ce soir.', [{'type': 'carte_france', 'texte': 'Lyon'}]), []) == []


def test_l_ancienne_forme_devient_un_habillage():
    p = {'dit': 'Il y a 120 ans.', 'sous_titre': 'Il y a 120 ans.', 'scene': 'chiffre', 'chiffre': '120 ANS', 'legende': 'de fête'}
    p['scene'] = 'photo'
    assert Vd.habillages_propres(p, []) == [{'type': 'geant', 'mot': '', 'texte': '120 ANS', 'sous': 'de fête'}]
    assert 'chiffre' not in p


ARTICLE = ("La Fête des Lumières de Lyon réunit 2 millions de visiteurs depuis 1852, quand les Lyonnais ont posé des lumignons à leurs "
           "fenêtres. Cette année, 25 installations illuminent la ville du 5 au 8 décembre.")
ACTU = {'phrase': 'Lyon s’illumine', 'detail': ARTICLE, 'textes': [ARTICLE, ARTICLE + ' Source : Le Progrès.'], 'ville': 'Lyon',
        'lat': 45.764, 'lon': 4.8357}


def script(geant='1852'):
    return {'actu': 0, 'titre': [{'t': 'lyon s’illumine', 'h': False}], 'sous_ligne': '', 'sujet': 'Lyon',
            'phrases': [phrase('En ce moment à Lyon, la ville entière brille.', [], 'titre'),
                        phrase('Tout a commencé en 1852, avec des lumignons aux fenêtres.', [{'type': 'geant', 'texte': geant, 'sous': 'la première', 'mot': '1852'}]),
                        phrase('À Lyon, 25 installations illuminent les rues et les places.', [{'type': 'tampon', 'texte': '25 œuvres', 'mot': 'installations'}]),
                        phrase('Elles attirent 2 millions de visiteurs chaque année.', [{'type': 'carte', 'titre': 'Visiteurs', 'texte': '2 millions chaque année', 'mot': 'visiteurs'}]),
                        phrase('Et toi, tu y es déjà allé ?', [], 'fin')]}


def test_le_controle_ajoute_flit_et_plante_l_epingle_sur_la_ville():
    d = script()
    manque = Vd.controler(d, [ACTU], bornes=(4, 12, 100, 900), jeu='et joue seul ou en soirée quiz sur la télé')
    assert manque == []
    assert [p['scene'] for p in d['phrases']] == ['titre', 'photo', 'photo', 'photo', 'flit', 'fin']
    assert d['phrases'][-2]['dit'] == 'Tape « Lyon » dans Flit, et joue seul ou en soirée quiz sur la télé.'
    epingles = [h for p in d['phrases'] for h in p['habillages'] if h['type'] == 'carte_france']
    assert len(epingles) == 1 and epingles[0]['texte'] == 'Lyon' and epingles[0]['lat'] == 45.764
    assert any(h['type'] == 'carte_france' for h in d['phrases'][2]['habillages'])  # la phrase qui nomme Lyon, pas l'accroche
    assert Vd.montage_pauvre(d) is None


def test_un_script_aux_champs_en_liste_reste_lisible():
    """Essai GitHub du 08/12 : SEA-LION rend parfois une liste là où le schéma demande un texte. Le script de la vidéo ne doit ni planter,
    ni montrer « ['1852'] » à l'écran : une liste est jointe, une entrée qui n'est pas une phrase est retirée."""
    d = script()
    d['titre'] = 'Lyon s’illumine'
    d['phrases'][1]['dit'] = ['Tout a commencé en 1852,', 'avec des lumignons aux fenêtres.']
    d['phrases'][1]['sous_titre'] = d['phrases'][1]['dit']
    d['phrases'][1]['habillages'] = [{'type': 'geant', 'texte': ['1852'], 'sous': ['la première'], 'mot': ['1852']}]
    d['phrases'].insert(2, 'une phrase rendue sans sa forme')
    d['hashtags'] = 'lyon fetedeslumieres'
    assert Vd.controler(d, [ACTU], bornes=(4, 12, 100, 900)) == []
    assert d['titre'] == [{'t': 'LYON S’ILLUMINE', 'h': False}]
    assert d['phrases'][1]['dit'] == 'Tout a commencé en 1852, avec des lumignons aux fenêtres.'
    assert d['phrases'][1]['habillages'][0] == {'type': 'geant', 'mot': '1852', 'texte': '1852', 'sous': 'la première'}
    assert all(isinstance(p, dict) for p in d['phrases'])
    assert d['hashtags'] == ['lyon', 'fetedeslumieres']


def test_une_phrase_de_promotion_sort_de_la_video():
    """Essai GitHub du 08/12 : « Et Inoxtag lance aussi sa marque de vêtements Skaine ! ». Flit ne fait la publicité d'aucune marque."""
    d = script()
    d['phrases'].insert(3, phrase('Et la ville lance aussi sa marque de vêtements lumineux.', []))
    d['phrases'].insert(4, phrase('Une collection en vente dans les boutiques du centre.', []))
    assert Vd.controler(d, [ACTU], bornes=(4, 12, 100, 900)) == []
    assert not any('marque' in p['dit'] or 'vente' in p['dit'] for p in d['phrases']), [p['dit'] for p in d['phrases']]
    assert any('marque' in p['dit'] for p in [phrase('Ce tunnel marque une première pour la science.', [])] if not Vd.PROMO.search(p['dit']))


def test_seules_les_organisations_citees_sont_invitees():
    """Essai GitHub du 08/12 : The North Face, jamais nommée dans la vidéo, aurait été invitée en collaboratrice sur Instagram."""
    textes = ['Le documentaire sera diffusé sur M6 le 18 décembre.', 'Avec l’Agence spatiale européenne.']
    assert Vd.organisations_citees(['The North Face', 'M6', 'Agence spatiale europeenne', '', 3], textes) == ['M6', 'Agence spatiale europeenne']


def test_un_montage_pauvre_est_complete_en_code():
    """Essai GitHub du 08/12 : SEA-LION n'a posé que 3 habillages sur 9 phrases (la Lune en avait 12). Le code complète, à partir de ce
    que la phrase DIT : un nombre devient un chiffre géant, un mot de record un tampon, deux noms propres des pastilles."""
    d = script()
    for p in d['phrases']:
        p['habillages'] = []
    d['phrases'].insert(4, phrase('Les Lyonnais Pauline Martin et Jacques Durand allument la première lanterne.', []))
    assert Vd.controler(d, [ACTU], bornes=(4, 12, 100, 900)) == []
    avant = {k: list(p['habillages']) for k, p in enumerate(d['phrases'])}
    Vd.habillages_d_appoint(d)
    assert Vd.controler(d, [ACTU], bornes=(4, 12, 100, 900)) == []
    for k, p in enumerate(d['phrases']):
        if p['scene'] in ('titre', 'flit', 'fin'):
            assert p['habillages'] == [], p
            continue
        assert p['habillages'][:len(avant[k])] == avant[k]
        for h in p['habillages']:
            textes = [h.get('texte', '')] + [it['texte'] for it in h.get('items', [])]
            assert all(t and V.norm(t.split()[0]) in V.norm(p['dit']) for t in textes if h['type'] != 'tampon'), (h, p['dit'])
            assert h['mot'] and V.norm(h['mot'].split()[0]) in V.norm(p['dit']), (h, p['dit'])
    par_dit = {p['dit']: [h['type'] for h in p['habillages']] for p in d['phrases']}
    assert 'geant' in par_dit['Tout a commencé en 1852, avec des lumignons aux fenêtres.']
    assert 'geant' in par_dit['Elles attirent 2 millions de visiteurs chaque année.']
    assert set(par_dit['Les Lyonnais Pauline Martin et Jacques Durand allument la première lanterne.']) & {'pastilles', 'tampon'}
    assert len({t for ts in par_dit.values() for t in ts}) >= 3


def test_un_nombre_d_habillage_est_recoupe_comme_le_texte_lu():
    d = script(geant='1853')
    assert Vd.controler(d, [ACTU], bornes=(4, 12, 100, 900)) == ['1853']


def test_un_montage_sans_habillages_est_pauvre():
    d = script()
    for p in d['phrases']:
        p['habillages'] = []
    d.pop('actu')
    d['actu'] = 0
    ACTU_SANS_LIEU = dict(ACTU, ville=None)
    Vd.controler(d, [ACTU_SANS_LIEU], bornes=(4, 12, 100, 900))
    assert Vd.montage_pauvre(d)


def test_la_page_du_montage():
    d = script()
    Vd.controler(d, [ACTU], bornes=(4, 12, 100, 900))
    plan = {'titre': [{'t': 'LYON S’ILLUMINE'}], 'sous_ligne': '', 'sujet': d['sujet'], 'etiquette': 'EN CE MOMENT',
            'phrases': [{'type': p['scene'], 'sous_titre': p['sous_titre'], 'photo': 'file:///photo.jpg' if p['scene'] != 'fin' else None,
                         'credit': 'Photo : essai', 'habillages': p['habillages'], 'photo2': None} for p in d['phrases']]}
    minutage, t = [], 0.0
    for p in d['phrases']:
        minutage.append({'debut': t, 'fin': t + 2.5}); t += 2.65
    page = os.path.join(tempfile.mkdtemp(), 'v.html')
    duree = V.ecrire(plan, minutage, page, 'file:///castor.png')
    h = open(page).read()
    assert abs(duree - (minutage[-1]['fin'] + V.FIN)) < 0.01
    for attendu in ('class="geant"', 'class="tampon"', 'class="carte"', FRANCEJ, 'epingle', 'Ton quiz sur', *V.ETAPES_FLIT, 'Télécharge Flit'):
        assert attendu in h, attendu
    texte = re.sub(r'<[^>]+>', ' ', re.sub(r'<style>.*?</style>', '', h, flags=re.S)).replace('&nbsp;', ' ')
    assert not V.TIRETS.search(texte), V.TIRETS.search(texte)


FRANCEJ = V.FRANCE['chemin'][:40]


def test_un_tiret_dans_un_habillage_arrete_la_page():
    plan = {'titre': [{'t': 'X'}], 'sujet': 'x', 'phrases': [{'type': 'photo', 'sous_titre': 'a b c', 'habillages': [{'type': 'carte', 'titre': 'a', 'texte': 'peut‐être'}]}]}
    try:
        V.verifier(plan)
        assert False, 'aurait dû lever'
    except ValueError:
        pass


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in tests:
        f()
    print(f'{len(tests)} tests passés')
