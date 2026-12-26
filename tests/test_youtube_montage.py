"""Fondateur, 15/12/2026 au soir : « Sur YouTube on a publié un short du carrousel, pas un montage TTS viral. Il faut corriger et publier le
premier montage automatisé avec TTS sur YouTube Shorts. » YouTube ne reçoit plus JAMAIS le diaporama des slides du carrousel : il reçoit la
vidéo montée de la chaîne (celle du jeudi et du dimanche, voix Fenrir, sous titres mot à mot, habillages). Un lancement à la main peut être
limité à certains réseaux (FLIT_RESEAUX) : c'est ainsi que le premier montage part sur YouTube seul, le jour où TikTok, Instagram et
LinkedIn ont déjà reçu le carrousel.
Aucun appel au réseau. Lancer : python3 -I tests/test_youtube_montage.py"""
import importlib.util, os, sys, tempfile
os.environ['FLIT_ETAT'] = tempfile.mkdtemp()
os.environ.pop('FLIT_FORMAT', None)
os.environ.pop('FLIT_RESEAUX', None)
os.environ['FLIT_PUBLIER'] = 'oui'
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, 'chaine'))
sys.path.insert(0, os.path.join(RACINE, 'gabarits'))
import commun as C
import carrousel as K
import linkedin as L
import video as Vd
import youtube as Y

ACTUS = [{'rubrique': 'ESPACE', 'phrase': 'Le télescope Roman dévoile ses premières images', 'detail': 'd1', 'sources': 'Sources : NASA', 'organisations': []},
         {'rubrique': 'SPORT', 'phrase': 'Les Bleues décrochent leur billet pour la finale', 'detail': 'd2', 'sources': 'Sources : L’Équipe', 'organisations': []},
         {'rubrique': 'ART', 'phrase': 'Van Eyck cache des messages dans ses portraits', 'detail': 'd3', 'sources': 'Sources : National Gallery', 'organisations': []}]
JOUR = {'date': 'L’INFO CULTURE DU 15 DÉCEMBRE', 'couverture': {'credit': 'NASA : domaine public'},
        'actus': [{'credit': f'Photo {i} : auteur{i}, CC BY 4.0', **a} for i, a in enumerate(ACTUS)]}
HABIT = {'titre': [{'t': 'le télescope roman'}, {'t': 'dévoile ses images', 'h': True}], 'titre_tiktok': 'Le télescope Roman dévoile ses premières images',
         'legende_tiktok': 'Roman montre ses premières images.', 'legende_instagram': 'Roman montre ses premières images.',
         'sujet_flit': 'Espace', 'hashtags': ['#infodujour', '#espace']}
D_VIDEO = {'titre_tiktok': 'Van Eyck cache des messages', 'phrases': [{'dit': 'L’info du jour : Van Eyck cachait des messages.', 'scene': 'titre'},
                                                                   {'dit': 'Une expo à Londres le révèle.', 'scene': 'photo'}]}


class Poste:
    def __init__(self):
        self.appels = []

    def __call__(self, compte, medias, legende, conf, quand):
        nom = {C.TIKTOK: 'tiktok', C.INSTAGRAM: 'instagram', Y.YOUTUBE: 'youtube', C.LINKEDIN: 'linkedin'}[compte]
        self.appels.append((nom, medias, legende, conf, quand))
        return f'sp_{nom}'


def brancher():
    p = Poste()
    K.pfm_publier = Vd.pfm_publier = Y.pfm_publier = L.pfm_publier = p
    K.pfm_envoyer = lambda f: 'https://media.exemple/' + os.path.basename(f)
    K.creneau_tiktok = Vd.creneau_tiktok = lambda preferes: ('2026-12-16T17:49:00Z', '18 h 49')
    K.C.trouver = lambda orgs: {}
    Y.reglages = lambda: {'youtube_publier': True}
    return p


def limite_a(valeur):
    if valeur is None:
        os.environ.pop('FLIT_RESEAUX', None)
    else:
        os.environ['FLIT_RESEAUX'] = valeur


def test_le_carrousel_ne_part_jamais_en_diaporama_sur_youtube():
    """Le défaut du 15/12 : le carrousel partait en Short « monté » avec les images des slides. Il n'y a plus de diaporama du tout."""
    assert importlib.util.find_spec('diaporama') is None, 'chaine/diaporama.py doit disparaître : on ne remplace pas, on supprime l’ancien'
    p = brancher()
    pub = K.publier(JOUR, ACTUS, HABIT, ['/tmp/01.jpg', '/tmp/02.jpg', '/tmp/03.jpg', '/tmp/04.jpg', '/tmp/05.jpg'])
    assert {a[0] for a in p.appels} == {'tiktok', 'instagram', 'linkedin'}, [a[0] for a in p.appels]
    assert pub.get('youtube') is None and 'youtube' not in pub['erreurs']
    assert not hasattr(K, 'D') and not hasattr(K, 'publier_short')


def test_le_bilan_n_attend_plus_de_youtube_un_jour_de_carrousel():
    import bilan as B
    assert ('carrousel', 'youtube') not in B.ATTENDUS, 'le rapport accuserait un manque que la chaîne ne cherche plus à combler'
    assert ('video', 'youtube') in B.ATTENDUS and ('carrousel', 'linkedin') in B.ATTENDUS


def test_un_lancement_limite_a_des_reseaux():
    limite_a(None)
    assert C.reseaux_voulus() == set() and all(C.reseau_voulu(r) for r in ('tiktok', 'instagram', 'youtube', 'linkedin')), 'vide : tous les réseaux'
    limite_a('youtube')
    assert C.reseaux_voulus() == {'youtube'} and C.reseau_voulu('youtube')
    assert not any(C.reseau_voulu(r) for r in ('tiktok', 'instagram', 'linkedin'))
    limite_a(' YouTube , linkedin ')
    assert C.reseaux_voulus() == {'youtube', 'linkedin'}, 'casse et espaces ne comptent pas'
    limite_a(None)


def test_parti_distingue_la_vraie_publication_de_l_essai_et_de_l_eteint():
    limite_a(None)
    assert not C.parti(None) and not C.parti({}) and not C.parti({'instagram': 'essai', 'youtube': 'eteint', 'tiktok': None})
    assert C.parti({'instagram': 'sp_i'}) and C.parti({'youtube': 'sp_y'}), 'un seul réseau parti suffit'
    limite_a('youtube')
    assert C.parti({'youtube': 'sp_y', 'instagram': None}), 'la vidéo du lancement limité à YouTube est partie : elle compte'
    assert not C.parti({'instagram': 'sp_i', 'youtube': None}), 'Instagram n’est pas ce que ce lancement devait publier'
    limite_a(None)


def test_le_montage_part_sur_les_quatre_reseaux_a_leurs_heures():
    limite_a(None)
    p = brancher()
    Y.heure = lambda: '2026-12-16T18:30:00Z'
    r = Vd.diffuser(Vd.ACTU, 'https://media.exemple/montage.mp4', 'légende tiktok', {'title': 't'}, 'légende insta', [],
                    ('Van Eyck cache des messages #Shorts', 'description', ['Flit']), 'légende linkedin')
    assert {a[0] for a in p.appels} == {'tiktok', 'instagram', 'youtube', 'linkedin'}, [a[0] for a in p.appels]
    par = {a[0]: a for a in p.appels}
    assert par['youtube'][1] == [{'url': 'https://media.exemple/montage.mp4'}], 'YouTube reçoit LE montage, la même vidéo que TikTok'
    assert par['youtube'][4] == '2026-12-16T18:30:00Z', 'à l’heure habituelle de YouTube'
    assert (r['tiktok'], r['instagram'], r['youtube'], r['linkedin']) == ('sp_tiktok', 'sp_instagram', 'sp_youtube', 'sp_linkedin')
    assert r['erreurs'] == {} and r['tiktok_raison'] == '18 h 49'


def test_le_montage_limite_a_youtube_ne_part_que_sur_youtube_et_tout_de_suite():
    """Le 15/12 au soir, le carrousel était déjà sur TikTok, Instagram et LinkedIn : le premier montage ne doit atteindre que YouTube."""
    limite_a('youtube')
    p = brancher()
    Y.heure = lambda: '2026-12-16T18:30:00Z'
    r = Vd.diffuser(Vd.ACTU, 'https://media.exemple/montage.mp4', 'légende tiktok', {'title': 't'}, 'légende insta', ['quizflit'],
                    ('Van Eyck cache des messages #Shorts', 'description', ['Flit']), 'légende linkedin')
    limite_a(None)
    assert [a[0] for a in p.appels] == ['youtube'], [a[0] for a in p.appels]
    assert p.appels[0][4] is None, 'un lancement à la main part tout de suite, pas à 19 h 30 le lendemain'
    assert r['youtube'] == 'sp_youtube' and r['tiktok'] is None and r['instagram'] is None and r['linkedin'] is None
    assert r['heures']['youtube'] is None and r['heures']['tiktok'] is None and r['erreurs'] == {}


def test_un_refus_de_youtube_ne_perd_pas_le_reste():
    limite_a(None)
    p = brancher()

    def refuse(compte, *a):
        if compte == Y.YOUTUBE:
            raise RuntimeError('Post for Me POST /v1/social-posts : 422 refus de youtube')
        return p(compte, *a)
    Vd.pfm_publier = Y.pfm_publier = L.pfm_publier = refuse
    Y.heure = lambda: None
    r = Vd.diffuser(Vd.ACTU, 'https://media.exemple/montage.mp4', 't', {}, 'i', [], ('t #Shorts', 'd', []), 'l')
    assert {a[0] for a in p.appels} == {'tiktok', 'instagram', 'linkedin'} and r['youtube'] is None and 'youtube' in r['erreurs']


def test_une_serie_sans_tiktok_ni_instagram_ne_part_que_sur_youtube():
    """Le Short actu ciné (short.py) : `reseaux=()` veut dire ni TikTok, ni Instagram, ni LinkedIn."""
    limite_a(None)
    p = brancher()
    Y.heure = lambda: None
    Vd.diffuser(dict(Vd.ACTU, reseaux=()), 'https://media.exemple/m.mp4', 't', {}, 'i', [], ('t #Shorts', 'd', []), 'l')
    assert [a[0] for a in p.appels] == ['youtube']


def test_une_video_partie_sur_youtube_seul_est_retenue_comme_publiee():
    """« Un sujet déjà publié ne repasse pas » : la chaîne ne lisait que `instagram` pour le savoir."""
    for nom in ('video.py', 'evenement.py'):
        source = open(os.path.join(RACINE, 'chaine', nom)).read()
        assert "pub.get('instagram') not in (None, 'essai')" not in source and "pub.get('instagram') in (None, 'essai')" not in source, nom
        assert 'parti(' in source, nom


def test_une_video_partie_sur_youtube_seul_entre_dans_l_historique_des_sujets():
    """Le vrai `video.main` : sans cela, le sujet du lancement à la main repasserait à la prochaine vidéo."""
    os.environ['FLIT_FORMAT'] = 'video_info'
    limite_a('youtube')
    notes, suites = [], []
    sauve = (Vd.info_du_jour, Vd.produire, Vd.historique_ajouter, Vd.P.noter_suite)
    Vd.info_du_jour = lambda: [{'sujet': 'Sujet du soir'}]
    Vd.produire = lambda actus, serie: {'youtube': 'sp_y', 'instagram': None, 'tiktok': None, 'linkedin': None, 'actu': 'Sujet du soir'}
    Vd.historique_ajouter = lambda sujets: notes.append(sujets)
    Vd.P.noter_suite = lambda quoi, sujet: suites.append((quoi, sujet))
    try:
        Vd.main()
    finally:
        Vd.info_du_jour, Vd.produire, Vd.historique_ajouter, Vd.P.noter_suite = sauve
        os.environ.pop('FLIT_FORMAT')
        limite_a(None)
    assert notes == [['Sujet du soir']] and suites == [('vidéo', 'Sujet du soir')], (notes, suites)


def test_le_workflow_de_la_video_accepte_une_limite_de_reseaux():
    wf = open(os.path.join(RACINE, '.github', 'workflows', 'post.yml')).read()
    assert 'reseaux:' in wf and 'FLIT_RESEAUX: ${{ inputs.reseaux' in wf


def test_le_carrousel_ne_demande_plus_de_voix():
    code = open(os.path.join(RACINE, 'chaine', 'carrousel.py')).read()
    assert 'google_tts' not in code and 'youtube' not in code.split('"""', 2)[2].lower().replace('# carrousel', '').split('def publier')[0], 'plus de voix dans le carrousel : plus de diaporama'


def test_reglages_disent_que_youtube_ne_recoit_que_le_montage():
    import json
    r = json.load(open(os.path.join(RACINE, 'reglages.json')))
    assert r['youtube_publier'] is True and 'montage' in r['youtube_note'].lower() and 'carrousel' in r['youtube_note']


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in tests:
        f()
        print('ok', n)
    print(f'{len(tests)} tests passés')
