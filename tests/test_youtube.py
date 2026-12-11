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


def test_le_depot_laisse_youtube_eteint():
    r = json.load(open(os.path.join(RACINE, 'reglages.json')))
    assert r['youtube_publier'] is False, 'la publication YouTube ne s’allume qu’après l’accord du fondateur'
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
    semaine = {J(2026, 12, 14): True, J(2026, 12, 15): False, J(2026, 12, 16): True, J(2026, 12, 17): False, J(2026, 12, 18): True,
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
        Y.reglages = lambda: {'youtube_publier': False, 'short_reseaux': ['youtube']}
        S.main()
        assert appels == [], 'éteint : aucun appel au modèle'
        Y.reglages = lambda: {'youtube_publier': True, 'short_reseaux': ['youtube']}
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
    assert "tuple(serie['reseaux']) if 'reseaux' in serie else ('tiktok', 'instagram')" in source
    assert "serie.get('reseaux') or" not in source, 'une liste vide retomberait sur TikTok et Instagram'


def test_le_bilan_suit_youtube_et_ignore_eteint():
    assert ('video', 'youtube') in B.ATTENDUS and ('short', 'youtube') in B.ATTENDUS
    assert "pid in ('essai', 'eteint')" in open(os.path.join(RACINE, 'chaine', 'bilan.py')).read()


def test_le_workflow_du_short():
    w = open(os.path.join(RACINE, '.github', 'workflows', 'short.yml')).read()
    crons = re.findall(r"cron: '([^']+)'", w)
    assert crons and all(c.endswith('* * 1,3,5') for c in crons), crons
    assert 'chaine/short.py' in w and 'group: flit-contenus' in w and 'chaine/video.py' not in w


if __name__ == '__main__':
    for nom, f in sorted(globals().items()):
        if nom.startswith('test_') and callable(f):
            f()
            print('ok', nom)
