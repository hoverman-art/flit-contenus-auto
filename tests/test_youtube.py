"""Fondateur, 11/12/2026 : « pour les posts automatiques, j'ai ajouté la chaîne YouTube […] créer des Shorts et du contenu automatique sur
l'actu du moment ». La publication YouTube reste ÉTEINTE tant qu'il n'a pas vu le premier Short (reglages.json) ; le Short « insolite du
jour » ne part ni sur TikTok ni sur Instagram, et jamais un jour où la chaîne y poste déjà.
Lancer : python3 -I tests/test_youtube.py"""
import datetime, json, os, re, sys, tempfile
os.environ['FLIT_ETAT'] = tempfile.mkdtemp()
os.environ.pop('FLIT_FORMAT', None)
os.environ['FLIT_PUBLIER'] = 'oui'
os.environ['POST_FORME'] = 'cle-de-test'
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, 'chaine'))
sys.path.insert(0, os.path.join(RACINE, 'gabarits'))
import commun as C, youtube as Y, short as S, bilan as B

J = datetime.date


def test_youtube_est_allume_pour_les_posts_et_le_short_cine_reste_eteint():
    """Fondateur, 15/12/2026 : « il faut publier à chaque fois sur les 4 réseaux ». YouTube reçoit chaque post ; le Short actu ciné du
    lundi et du mercredi reste éteint (ne pas doubler YouTube)."""
    r = json.load(open(os.path.join(RACINE, 'reglages.json')))
    assert r['youtube_publier'] is True
    assert r['short_publier'] is False, 'le Short actu ciné ne s’allume que sur décision du fondateur'
    assert r['short_reseaux'] == ['youtube'], 'le Short ne double rien sur TikTok ni Instagram'


def test_seul_le_booleen_true_allume():
    vrai = Y.reglages
    try:
        for v in ('true', 1, 'oui', None, {}):
            Y.reglages = lambda v=v: {'youtube_publier': v}
            assert not Y.allume(), v
        Y.reglages = lambda: {}
        assert not Y.allume()
        Y.reglages = lambda: {'youtube_publier': True}
        assert Y.allume()
    finally:
        Y.reglages = vrai


def test_eteint_rien_ne_part():
    envois = []
    vrai_pfm, vrai_reglages = C.pfm, Y.reglages
    C.pfm = lambda *a, **k: envois.append(a) or {'id': 'sp_x'}
    try:
        Y.reglages = lambda: {'youtube_publier': False}
        assert Y.publier('https://exemple/v.mp4', 'Titre #Shorts', 'Description', ['quiz']) == 'eteint'
        assert envois == []
        Y.reglages = lambda: {'youtube_publier': True}
        assert Y.publier('https://exemple/v.mp4', 'Titre #Shorts', 'Description', ['quiz'], '2026-12-14T18:30:00Z') == 'sp_x'
        methode, chemin, corps = envois[0]
        assert (methode, chemin) == ('POST', '/v1/social-posts')
        assert corps['social_accounts'] == [Y.YOUTUBE] and corps['scheduled_at'] == '2026-12-14T18:30:00Z'
        yt = corps['platform_configurations']['youtube']
        assert yt['made_for_kids'] is False and yt['privacy_status'] == 'public' and yt['category_id'] == '27'
        assert yt['title'] == 'Titre #Shorts' and yt['tags'] == ['quiz'] and yt['default_language'] == 'fr'
        # un essai n'envoie rien, même allumé
        os.environ['FLIT_PUBLIER'] = 'non'
        assert Y.publier('v.mp4', 'Titre #Shorts', 'Description', []) == 'essai' and len(envois) == 1
    finally:
        os.environ['FLIT_PUBLIER'] = 'oui'
        C.pfm, Y.reglages = vrai_pfm, vrai_reglages


def test_titre():
    t = Y.titre('Van Eyck : les secrets cachés de ses portraits #art')
    assert t == 'Van Eyck : les secrets cachés de ses portraits #Shorts', t
    long = Y.titre('Un titre beaucoup trop long pour YouTube ' * 5)
    assert len(long) <= 100 and long.endswith(' #Shorts'), long
    assert '<' not in Y.titre('a < b > c') and not C.TIRETS.search(Y.titre('Mercure – la sonde arrive'))


def test_description():
    d = Y.description('La sonde arrive. Envoie ça à un ami !', 'Tape « Mercure » dans Flit et joue seul, ou en soirée quiz sur la télé avec tes amis.',
                      'Sources : Le Monde, Futura\nAvec @esa', 'Images : NASA, domaine public', ['#espace', 'mercure'])
    assert Y.APP_STORE in d and 'flitnco.com/soiree-quiz' in d and 'tiktok.com/@flitquiz1' in d and 'instagram.com/quiz_flit_app' in d
    assert Y.description('a', 'b', 'c', 'd', ['#shorts', '#faitinsolite', '#espace']).endswith('#Shorts #faitinsolite #espace')
    assert 'Abonne toi' in d and '#Shorts' in d and '#espace' in d and '#mercure' in d
    assert 'Sources : Le Monde, Futura' in d and 'Images : NASA, domaine public' in d
    assert 'Avec esa' in d and 'Avec @esa' not in d, 'une arobase YouTube désigne une chaîne YouTube'
    assert not C.TIRETS.search(d) and len(d.encode()) <= 5000
    # ce que l'app ne fait plus n'est jamais promis (visite et récit d'un lieu retirés le 04/12/2026)
    assert not re.search(r'visite|récit|40 000', Y.ABONNEMENT + Y.APP, re.I)


def test_un_titre_d_article_n_est_pas_un_nom_propre():
    refs = ['BepiColombo : Pourquoi Mercure fascine les chercheurs', 'la sonde arrive près de Mercure, au Grand Palais']
    assert C.majuscules('La mission vise à comprendre pourquoi Mercure a un champ magnétique.', refs) == \
        'La mission vise à comprendre pourquoi Mercure a un champ magnétique.'
    assert C.majuscules('une expo au grand palais', refs) == 'une expo au Grand Palais'


def test_mots_cles():
    m = Y.mots_cles(['#espace', 'Espace', 'mercure'], 'Mercure')
    assert m[:2] == ['Mercure', 'espace'] and 'Flit' in m and sum(len(x) + 1 for x in m) <= 500
    assert len([x for x in m if x.lower() == 'mercure']) == 1


def test_un_sujet_sensible_ne_part_pas():
    try:
        Y.publier('v.mp4', 'Le Glory Hole du lac #Shorts', 'Description', [])
    except RuntimeError:
        return
    raise AssertionError('un titre sensible est parti')


def test_le_short_les_jours_sans_post():
    semaine = {J(2026, 12, 14): True, J(2026, 12, 15): False, J(2026, 12, 16): True, J(2026, 12, 17): False, J(2026, 12, 18): False,
               J(2026, 12, 19): False, J(2026, 12, 20): False}
    for d, attendu in semaine.items():
        assert S.au_programme_short(d) == attendu, d
        assert not (S.au_programme_short(d) and C.au_programme(d)), 'jamais deux contenus le même jour'
    for k in range(120):  # sur quatre mois, jamais un Short un jour de post
        d = J(2026, 12, 11) + datetime.timedelta(days=k)
        assert not (S.au_programme_short(d) and C.au_programme(d)), d


def test_le_short_eteint_ne_produit_rien():
    appels = []
    vrais = S.actus_du_jour, S.Vd.produire, Y.reglages
    S.actus_du_jour = lambda: appels.append('actus') or []
    S.Vd.produire = lambda *a, **k: appels.append('produire') or {}
    os.environ['FLIT_FORMAT'] = 'short'
    try:
        Y.reglages = lambda: {'youtube_publier': True, 'short_publier': False, 'short_reseaux': ['youtube']}  # YouTube allumé pour les posts, pas pour le Short
        S.main()
        assert appels == [], 'éteint : aucun appel au modèle'
        Y.reglages = lambda: {'youtube_publier': True, 'short_publier': True, 'short_reseaux': ['youtube']}
        S.actus_du_jour = lambda: appels.append('actus') or [{'sujet': 'x'}]
        series = []
        S.Vd.produire = lambda actus, serie: series.append(serie) or {'youtube': 'sp_y', 'actu': 'x'}
        S.main()
        assert series[0]['reseaux'] == (), 'ni TikTok ni Instagram pour le Short'
        assert series[0]['cle'] == 'short' and series[0]['voix'] == 'Fenrir' and series[0]['vitesse'] == 1.05
    finally:
        os.environ.pop('FLIT_FORMAT', None)
        S.actus_du_jour, S.Vd.produire, Y.reglages = vrais


def test_une_liste_vide_ne_rend_pas_tiktok_ni_instagram():
    source = open(os.path.join(RACINE, 'chaine', 'video.py')).read()
    assert "tuple(serie['reseaux']) if 'reseaux' in serie else ('tiktok', 'instagram', 'linkedin')" in source
    assert "serie.get('reseaux') or" not in source, 'une liste vide retomberait sur TikTok et Instagram'


def test_le_bilan_suit_youtube_et_ignore_eteint():
    assert ('video', 'youtube') in B.ATTENDUS and ('short', 'youtube') in B.ATTENDUS
    assert "pid in ('essai', 'eteint')" in open(os.path.join(RACINE, 'chaine', 'bilan.py')).read()


def test_le_workflow_du_short():
    w = open(os.path.join(RACINE, '.github', 'workflows', 'short.yml')).read()
    crons = re.findall(r"cron: '([^']+)'", w)
    assert crons and all(c.endswith('* * 1,3') for c in crons), crons
    assert 'chaine/short.py' in w and 'group: flit-contenus' in w and 'chaine/video.py' not in w


# ---------- retour du fondateur sur le premier Short (11/12/2026) : 60 à 90 s, cinéma et séries, catalogue, orthographe, hashtags

import semaine as SE, video as Vd
DICO = os.environ.get('FLIT_DICO_TEST') or os.path.join(RACINE, 'etat_local', 'french')


def avec_dico(mots):
    vrai = C._DICO
    C._DICO = set(mots)
    return vrai


def test_le_short_dure_60_a_90_secondes():
    assert S.SERIE['duree'] == (60, 90) and S.SERIE['bornes'][0] >= 10 and S.SERIE['bornes'][2] >= 850
    assert S.SERIE['orthographe'] is True and S.SERIE['voix'] == 'Fenrir' and S.SERIE['vitesse'] == 1.05
    assert '60 à 90 secondes' in S.SERIE['consigne']


def test_la_niche_cinema_et_series():
    oui = ['« Hunger Games » : la bande annonce du nouveau film', 'Netflix annonce la saison 3 de sa série', 'Le tournage de Dune a commencé',
           'Golden Globes : neuf nominations pour « l’Odyssée »']
    non = ['BepiColombo arrive près de Mercure', 'Le biathlon français gagne à Hochfilzen', 'Une exposition Van Eyck à Londres']
    for t in oui:
        assert S.d_ecran({'titre': t, 'resume': ''}), t
    for t in non:
        assert not S.d_ecran({'titre': t, 'resume': ''}), t


def test_sans_dictionnaire_le_texte_lu_est_refuse():
    vrai = avec_dico([])
    try:
        C.mots_inconnus(['Une phrase lue.'], [])
    except RuntimeError as x:
        assert 'dictionnaire' in str(x)
    else:
        raise AssertionError('sans dictionnaire, le texte lu est passé sans vérification')
    finally:
        C._DICO = vrai


def test_la_faute_du_premier_short_est_attrapee():
    mots = 'insolite jour une sonde approche approché mercure après ans mission vise comprendre pourquoi champ magnétique unique séparée module'.split()
    vrai = avec_dico(mots)
    try:
        assert C.mots_inconnus(["L'insolite du jour : une sonde s'approché de Mercure après 8 ans !"], ['La sonde BepiColombo']) == ["s'approché"]
        assert C.mots_inconnus(["L'insolite du jour : une sonde s'approche de Mercure après 8 ans !"], ['La sonde BepiColombo']) == []
        assert C.mots_inconnus(["Une sonde s'est séparée de son module."], []) == []
        assert C.mots_inconnus(['La mission vise à comprendre le chammp magnétique.'], []) == ['chammp']
        assert C.mots_inconnus(['BepiColombo approche Mercure.'], ['La sonde BepiColombo']) == [], 'un nom des articles est connu'
    finally:
        C._DICO = vrai


def test_le_vrai_dictionnaire_accepte_un_texte_juste():
    if not os.path.exists(DICO):
        print('   (dictionnaire wfrench absent ici : test du vrai dictionnaire sauté)')
        return
    vrai = avec_dico(l.strip().lower() for l in open(DICO, encoding='utf-8'))
    try:
        justes = ["L'insolite du jour : une sonde s'est séparée de son module après 8 ans !",
                  'La sonde BepiColombo, lancée en 2018, a séparé ses modules le 9 décembre 2026.',
                  "Aujourd'hui, le réalisateur tourne la suite de sa saga, et les acteurs reviennent en salles.",
                  'Tape « Cinéma » dans Flit, et abonne toi pour le prochain fait insolite.', "Et toi, tu savais qu'elle avait été tournée là ?"]
        assert C.mots_inconnus(justes, ['La sonde BepiColombo']) == [], C.mots_inconnus(justes, ['La sonde BepiColombo'])
        assert C.mots_inconnus(["Une sonde s'approché de Mercure."], []) == ["s'approché"]
    finally:
        C._DICO = vrai


def test_les_hashtags_nomment_le_sujet():
    dits = ['La sonde BepiColombo approche de Mercure.', "C'est une mission de l'ESA et de la JAXA."]
    assert Vd.hashtags_du_sujet(['espace', 'mercure', 'science', 'astronomie', 'nasa', 'esa', 'jaxa'], dits, S.HASHTAGS) == ['mercure', 'jaxa']
    dits = ['Le nouveau film Hunger Games sort en salles.']
    assert Vd.hashtags_du_sujet(['#HungerGames', 'cinema', 'film', 'netflix', 'hungergames'], dits, S.HASHTAGS) == ['hungergames', 'cinema', 'film']


def test_tape_x_ne_nomme_qu_un_sujet_de_flit():
    catalogue = [{'titre': 'Hunger Games', 'categorie': 'actualite', 'theme': 'ecrans-stars'}, {'titre': 'Paris', 'categorie': 'classique', 'theme': 'histoire-monde'},
                 {'titre': 'Les méchants cultes', 'categorie': 'cine', 'theme': 'ecrans-stars'}]
    assert SE.sujet_sur('La saga', 'Le nouveau film Hunger Games sort à Paris', catalogue, []) == 'Hunger Games'
    assert SE.sujet_sur('Dune', 'Dune 3 se tourne à Paris', catalogue, []) == 'Cinéma', 'un sujet inconnu de Flit retombe sur le thème permanent'
    assert SE.sujet_sur('paris', 'Dune 3 se tourne dans le désert', catalogue, []) == 'Paris', 'une carte du catalogue proposée par le modèle'
    assert SE.sujet_sur('Napoléon', 'Le film Napoléon', [], ['Napoléon', 'Sciences']) == 'Napoléon', 'un sujet connu du site'
    assert SE.sujet_sur('', 'rien', [], []) == 'Cinéma'


def test_un_catalogue_d_une_autre_semaine_ne_compte_pas():
    vrai = SE.FICHIER
    SE.FICHIER = os.path.join(tempfile.mkdtemp(), 's.json')
    os.environ.pop('FLIT_API_KEY', None)
    try:
        json.dump({'semaine': '2020-W01', 'sujets': [{'titre': 'Vieux'}]}, open(SE.FICHIER, 'w'))
        assert SE.sujets() == []
        json.dump({'semaine': SE.semaine_iso(), 'sujets': [{'titre': 'Neuf'}]}, open(SE.FICHIER, 'w'))
        assert SE.sujets() == [{'titre': 'Neuf'}]
    finally:
        SE.FICHIER = vrai


def test_aucune_cle_dans_le_module_du_catalogue():
    source = open(os.path.join(RACINE, 'chaine', 'semaine.py')).read()
    assert "os.environ.get('FLIT_API_KEY'" in source and not re.search(r"X-API-Key': '[^']", source)


def test_aucun_extrait_sans_licence_libre():
    source = open(os.path.join(RACINE, 'chaine', 'plans.py')).read()
    assert 'AUCUN extrait sans licence libre, même cité' in source and 'Content ID' in source
    assert "if not LIBRES.match(lic or '')" in source, 'le filtre des licences reste en place'


def test_un_film_dessine_par_ia_le_dit_a_youtube_par_son_reglage_et_les_autres_ne_changent_pas():
    assert 'contains_synthetic_media' not in Y.configuration('t', 'd', [])['youtube'] and Y.configuration('t', 'd', [], ia=True)['youtube']['contains_synthetic_media'] is True


if __name__ == '__main__':
    for nom, f in sorted(globals().items()):
        if nom.startswith('test_') and callable(f):
            f()
            print('ok', nom)
