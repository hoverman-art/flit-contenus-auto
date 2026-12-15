"""Fondateur, 15/12/2026 : « il faut publier à chaque fois sur les 4 réseaux, pas que 2 ». La vidéo montée part sur Instagram, TikTok, YouTube
ET LinkedIn (page Flitnco) ; le carrousel part en images sur Instagram, TikTok et LinkedIn. Le soir même, le fondateur corrige : « sur YouTube
on a publié un short du carrousel, pas un montage TTS viral » : YouTube ne reçoit plus jamais le carrousel (tests/test_youtube_montage.py).
Un réseau qui refuse ne bloque pas les autres : l'erreur va au journal et au rapport.
Aucun appel au réseau. Lancer : python3 -I tests/test_quatre_reseaux.py"""
import json, os, re, shutil, subprocess, sys, tempfile
os.environ['FLIT_ETAT'] = tempfile.mkdtemp()
os.environ.pop('FLIT_FORMAT', None)
os.environ['FLIT_PUBLIER'] = 'oui'
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, 'chaine'))
sys.path.insert(0, os.path.join(RACINE, 'gabarits'))
import commun as C
import carrousel as K
import linkedin as L
import youtube as Y
import bilan as B

TIRETS = re.compile(r'[‐‒–—―]| - ')
ACTUS = [{'rubrique': 'ESPACE', 'phrase': 'Le télescope Roman dévoile ses premières images', 'detail': 'd1', 'sources': 'Sources : NASA', 'organisations': []},
         {'rubrique': 'SPORT', 'phrase': 'Les Bleues décrochent leur billet pour la finale', 'detail': 'd2', 'sources': 'Sources : L’Équipe', 'organisations': []},
         {'rubrique': 'ART', 'phrase': 'Van Eyck cache des messages dans ses portraits', 'detail': 'd3', 'sources': 'Sources : National Gallery', 'organisations': []}]
JOUR = {'date': 'L’INFO CULTURE DU 15 DÉCEMBRE', 'couverture': {'credit': 'NASA : domaine public'},
        'actus': [{'credit': f'Photo {i} : auteur{i}, CC BY 4.0', **a} for i, a in enumerate(ACTUS)]}
HABIT = {'titre': [{'t': 'le télescope roman'}, {'t': 'dévoile ses images', 'h': True}], 'titre_tiktok': 'Le télescope Roman dévoile ses premières images',
         'legende_tiktok': 'Roman montre ses premières images. Envoie ça à un ami curieux ! Réponds en commentaire 👇',
         'legende_instagram': '🚀 Roman montre ses premières images.', 'sujet_flit': 'Espace', 'hashtags': ['#infodujour', '#bonnenouvelle', '#espace', '#nasa']}


def test_la_legende_linkedin_est_professionnelle_et_courte():
    t = L.legende_carrousel(ACTUS, HABIT, 'Sources : NASA, L’Équipe, National Gallery')
    assert len(re.findall(r'#\w+', t)) == 3, t
    assert not TIRETS.search(t) and 'soiree-quiz' in t and 'Sources : NASA' in t, t
    assert not re.search(r'Envoie ça|Réponds en commentaire|👇', t), 'le ton de TikTok ne va pas sur LinkedIn'
    assert all(a['phrase'] in t for a in ACTUS) and len(t) <= 3000


def test_la_legende_linkedin_d_une_video():
    d = {'titre_tiktok': 'Van Eyck cache des messages', 'phrases': [{'dit': 'L’info du jour : Van Eyck cachait des messages.', 'scene': 'titre'},
                                                                   {'dit': 'Une expo à Londres le révèle.', 'scene': 'photo'},
                                                                   {'dit': 'Tape « Van Eyck » dans Flit.', 'scene': 'flit'}]}
    t = L.legende_video(d, 'Van Eyck', 'Sources : National Gallery')
    assert len(re.findall(r'#\w+', t)) == 3 and not TIRETS.search(t), t
    assert 'Une expo à Londres le révèle.' in t and 'Tape « Van Eyck » dans Flit.' not in t.split('Jouez')[0], t


class Poste:
    def __init__(self, refuse=()):
        self.appels, self.refuse = [], set(refuse)

    def __call__(self, compte, medias, legende, conf, quand):
        nom = {C.TIKTOK: 'tiktok', C.INSTAGRAM: 'instagram', Y.YOUTUBE: 'youtube', C.LINKEDIN: 'linkedin'}[compte]
        if nom in self.refuse:
            raise RuntimeError(f'Post for Me POST /v1/social-posts : 422 refus de {nom}')
        self.appels.append((nom, medias, legende, conf, quand))
        return f'sp_{nom}'


def brancher(refuse=(), youtube=True):
    p = Poste(refuse)
    K.pfm_publier = Y.pfm_publier = L.pfm_publier = p
    K.pfm_envoyer = lambda f: 'https://media.exemple/' + os.path.basename(f)
    K.creneau_tiktok = lambda preferes: ('2026-12-15T17:49:00Z', '18 h 49')
    K.C.trouver = lambda orgs: {}
    Y.reglages = lambda: {'youtube_publier': youtube}
    return p


def publier():
    return K.publier(JOUR, ACTUS, HABIT, ['/tmp/01.jpg', '/tmp/02.jpg', '/tmp/03.jpg', '/tmp/04.jpg', '/tmp/05.jpg'])


def test_le_carrousel_part_sur_instagram_tiktok_et_linkedin():
    p = brancher()
    pub = publier()
    assert {a[0] for a in p.appels} == {'tiktok', 'instagram', 'linkedin'}, [a[0] for a in p.appels]
    assert (pub['tiktok'], pub['instagram'], pub['linkedin']) == ('sp_tiktok', 'sp_instagram', 'sp_linkedin')
    par = {a[0]: a for a in p.appels}
    assert len(par['linkedin'][1]) == 5 and par['linkedin'][3] == {'linkedin': {}}, 'LinkedIn : un post multi images'
    assert par['linkedin'][2] != par['tiktok'][2], 'une légende pour chaque réseau'
    assert pub['erreurs'] == {}


def test_un_refus_de_linkedin_ne_bloque_pas_les_autres_reseaux_du_carrousel():
    p = brancher(refuse=('linkedin',))
    pub = publier()
    assert {a[0] for a in p.appels} == {'tiktok', 'instagram'}, [a[0] for a in p.appels]
    assert pub['linkedin'] is None and 'refus de linkedin' in pub['erreurs']['linkedin'], pub['erreurs']


def test_une_legende_linkedin_refusee_ne_perd_pas_l_etat_du_carrousel():
    """Instagram et TikTok sont déjà programmés quand la légende LinkedIn est écrite : un tiret ne doit pas faire perdre l'état du jour."""
    brancher()

    def refuse(*a):
        raise RuntimeError('tiret dans la légende LinkedIn')
    sauvee, L.legende_carrousel = L.legende_carrousel, refuse
    try:
        pub = publier()
    finally:
        L.legende_carrousel = sauvee
    assert pub['linkedin'] is None and 'tiret' in pub['erreurs']['linkedin']
    assert pub['tiktok'] == 'sp_tiktok' and pub['instagram'] == 'sp_instagram'


def test_le_bilan_attend_les_quatre_reseaux_et_dit_les_refus():
    for quoi, reseau in (('carrousel', 'linkedin'), ('video', 'youtube'), ('video', 'linkedin')):
        assert (quoi, reseau) in B.ATTENDUS, (quoi, reseau)
    source = open(os.path.join(RACINE, 'chaine', 'bilan.py')).read()
    assert "pub.get('erreurs')" in source, 'le rapport doit citer le réseau qui a refusé'


def test_la_video_aussi_protege_les_autres_reseaux():
    source = open(os.path.join(RACINE, 'chaine', 'video.py')).read()
    assert "tenter(erreurs, 'youtube'" in source and "tenter(erreurs, 'linkedin'" in source
    assert 'id_yt = Y.publier(' not in source, 'un refus de YouTube après TikTok et Instagram perdait tout l’état du jour'


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in tests:
        f()
    print(f'{len(tests)} tests passés')
