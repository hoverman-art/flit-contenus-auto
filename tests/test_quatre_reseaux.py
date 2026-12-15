"""Fondateur, 15/12/2026 : « il faut publier à chaque fois sur les 4 réseaux, pas que 2 ». Chaque post part sur Instagram, TikTok, YouTube
ET LinkedIn (page Flitnco) : le carrousel en images sur Instagram, TikTok et LinkedIn, en Short (diaporama + voix Fenrir) sur YouTube ; la
vidéo en vidéo partout. Un réseau qui refuse ne bloque pas les trois autres : l'erreur va au journal et au rapport.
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
import diaporama as D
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


def test_le_short_du_carrousel_lit_le_titre_de_chaque_slide():
    textes = D.textes_lus(JOUR, HABIT)
    assert len(textes) == len(ACTUS) + 2, 'couverture, une slide par actu, slide Flit : autant de textes que d’images'
    assert textes[0].startswith('Le télescope roman dévoile ses images') or 'télescope' in textes[0]
    assert textes[1:4] == [a['phrase'] for a in ACTUS] and 'Espace' in textes[-1] and 'Flit' in textes[-1]
    assert not any(TIRETS.search(t) for t in textes)


def test_chaque_slide_reste_au_moins_trois_secondes_et_suit_la_voix():
    minutage = [{'debut': 0.0, 'fin': 2.0}, {'debut': 2.6, 'fin': 8.0}, {'debut': 8.6, 'fin': 9.8}]
    d = D.durees(minutage)
    assert [round(x, 2) for x in d] == [3.2, 6.0, 3.2], d  # la slide dure la voix et sa pause, jamais moins de 3,2 s
    assert all(x >= D.MINI for x in D.durees([{'debut': 0, 'fin': 0.5}]))


def test_le_diaporama_se_construit_vraiment():
    if not shutil.which('ffmpeg'):
        print('   (ffmpeg absent ici : construction réelle sautée)')
        return
    tmp = tempfile.mkdtemp()
    images = []
    for k in range(3):
        f = os.path.join(tmp, f'{k}.jpg')
        subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', f'color=c=0x{k}0{k}0{k}0:s=1080x1350', '-frames:v', '1', f], check=True)
        images.append(f)
    voix = os.path.join(tmp, 'voix.wav')
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', 'sine=frequency=220:duration=10', '-ar', '24000', '-ac', '1', voix], check=True)
    minutage = [{'debut': 0.0, 'fin': 2.0}, {'debut': 2.6, 'fin': 6.0}, {'debut': 6.6, 'fin': 9.5}]
    sortie = os.path.join(tmp, 'short.mp4')
    D.assembler(images, voix, minutage, sortie)
    info = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_streams', '-show_format', '-of', 'json', sortie], capture_output=True, text=True, check=True).stdout)
    v = next(s for s in info['streams'] if s['codec_type'] == 'video')
    assert (v['width'], v['height']) == (1080, 1920), 'vertical, comme un Short'
    assert any(s['codec_type'] == 'audio' for s in info['streams']), 'YouTube exige du son : la voix'
    assert 10.6 <= float(info['format']['duration']) <= 11.2, info['format']['duration']  # 3,2 + 4,0 + 3,7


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
    construits = []
    K.D.construire = lambda jour, habit, jpgs, dossier: construits.append(jpgs) or '/tmp/short.mp4'
    return p, construits


def publier():
    return K.publier(JOUR, ACTUS, HABIT, ['/tmp/01.jpg', '/tmp/02.jpg', '/tmp/03.jpg', '/tmp/04.jpg', '/tmp/05.jpg'])


def test_le_carrousel_part_sur_les_quatre_reseaux():
    p, construits = brancher()
    pub = publier()
    assert {a[0] for a in p.appels} == {'tiktok', 'instagram', 'youtube', 'linkedin'}, [a[0] for a in p.appels]
    assert (pub['tiktok'], pub['instagram'], pub['youtube'], pub['linkedin']) == ('sp_tiktok', 'sp_instagram', 'sp_youtube', 'sp_linkedin')
    par = {a[0]: a for a in p.appels}
    assert len(par['linkedin'][1]) == 5 and par['linkedin'][3] == {'linkedin': {}}, 'LinkedIn : un post multi images'
    assert par['youtube'][1] == [{'url': 'https://media.exemple/short.mp4'}] and len(construits) == 1
    assert 'youtube' in par['youtube'][3] and par['youtube'][3]['youtube']['title'].endswith('#Shorts')
    assert par['linkedin'][2] != par['tiktok'][2], 'une légende pour chaque réseau'
    assert pub['erreurs'] == {}


def test_un_reseau_qui_refuse_ne_bloque_pas_les_trois_autres():
    for refuse in ('linkedin', 'youtube'):
        p, _ = brancher(refuse=(refuse,))
        pub = publier()
        assert {a[0] for a in p.appels} == {'tiktok', 'instagram', 'youtube', 'linkedin'} - {refuse}, (refuse, [a[0] for a in p.appels])
        assert pub[refuse] is None and refuse in pub['erreurs'] and 'refus de ' + refuse in pub['erreurs'][refuse], pub['erreurs']


def test_youtube_eteint_ne_construit_aucun_diaporama():
    p, construits = brancher(youtube=False)
    pub = publier()
    assert construits == [] and pub['youtube'] == 'eteint'
    assert {a[0] for a in p.appels} == {'tiktok', 'instagram', 'linkedin'}


def test_le_bilan_attend_les_quatre_reseaux_et_dit_les_refus():
    for quoi, reseau in (('carrousel', 'youtube'), ('carrousel', 'linkedin'), ('video', 'youtube'), ('video', 'linkedin')):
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
