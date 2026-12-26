"""Le mini documentaire (fondateur, 25/12/2026 : « generation de video gratuit procedurale »). Aucun appel payant, aucun réseau pour calculer
ou monter ; une image calculée n'est jamais recalculée ; un épisode se calcule en plusieurs passages. Lancer : python3 -I tests/test_documentaire.py"""
import glob, json, os, re, sys, tempfile, urllib.request
os.environ['FLIT_ETAT'] = tempfile.mkdtemp()
os.environ['FLIT_DOCUMENTAIRES'] = tempfile.mkdtemp()
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, 'chaine')); sys.path.insert(0, os.path.join(RACINE, 'gabarits'))
import documentaire as D

MINUTAGE = [{'debut': 0.0, 'fin': 2.0, 'segments': [[0.0, 2.0]]}, {'debut': 2.5, 'fin': 5.0, 'segments': [[2.5, 5.0]]}]


def episode(**k):
    return {'id': 'essai', 'serie': 'Le temps volé', 'numero': 1, 'sur': 6, 'titre': 'Essai', 'sujet_flit': 'Le calendrier', 'phrases': [
        {'id': 'a', 'dit': 'Un pays a effacé son vendredi.', 'sous_titre': 'Un pays a effacé son [[vendredi]].'},
        {'id': 'b', 'dit': 'La ligne a bougé.', 'sous_titre': 'La [[ligne]] a bougé.'}],
        'plans': [{'id': 'un', 'a': 'a', 'matiere': 'scene', 'scene': 'calendrier', 'reglages': {'instants': [{'mot': 'a:effacé'}]}},
                  {'id': 'deux', 'a': 'b', 'matiere': 'clip', 'clip': 'W04', 'repli': {'matiere': 'scene', 'scene': 'carte', 'reglages': {}}}], 'fin': 1.0, **k}


class Doublure:
    """Remplace le moteur de rendu : écrit de fausses images, compte les demandes, et peut tomber en panne après `panne` images."""
    def __init__(self, panne=None): self.demandes, self.panne = [], panne
    def __call__(self, demande):
        for k in demande['images']:
            if self.panne is not None and len(self.demandes) >= self.panne: raise RuntimeError('coupure')
            f = D.image(demande['dossier'], k)
            if os.path.exists(f): continue
            os.makedirs(demande['dossier'], exist_ok=True); open(f, 'w').write('x'); self.demandes.append(f)


def refuse(f, *mots):
    try: f()
    except (ValueError, SystemExit) as e:
        assert all(m in str(e) for m in mots), str(e); return
    raise AssertionError('aurait dû être refusé : ' + ' '.join(mots))


def test_les_plans_se_calent_sur_le_mot_dit():
    p = D.derouler(episode(), MINUTAGE)
    assert [x['id'] for x in p] == ['un', 'deux'] and p[0]['debut'] == 0 and p[0]['fin'] == p[1]['debut'] and 2.3 < p[1]['debut'] <= 2.5
    assert 0.3 < p[0]['reglages']['instants'][0] < 1.6                      # le mot « effacé », en secondes depuis le début du plan
    assert p[1]['fin'] == 6.0                                               # la carte de fin est comptée


def test_un_mot_absent_se_dit_et_ne_se_devine_pas():
    e = episode(); e['plans'][0]['reglages']['instants'] = [{'mot': 'a:cathédrale'}]
    refuse(lambda: D.derouler(e, MINUTAGE), 'cathédrale')


def test_une_image_calculee_ne_l_est_jamais_deux_fois_et_une_coupure_reprend():
    plans = D.derouler(episode(), MINUTAGE)
    moteur = Doublure(panne=20)
    try: D.calculer(plans, moteur); raise AssertionError('la coupure doit remonter')
    except RuntimeError: pass
    suite = Doublure(); D.calculer(plans, suite)
    total = sum(D.nombre_d_images(p) for p in plans)
    assert len(suite.demandes) == total - 20 and not set(suite.demandes) & set(moteur.demandes)
    rien = Doublure(); D.calculer(plans, rien); assert rien.demandes == []


def test_changer_un_reglage_ne_recalcule_que_ce_plan():
    plans = D.derouler(episode(id='autre'), MINUTAGE); D.calculer(plans, Doublure())
    plans[1]['reglages']['tour'] = 12; m = Doublure(); D.calculer(plans, m)
    assert m.demandes and all('deux' in f for f in m.demandes)


def test_les_lots_couvrent_tout_sans_se_recouvrir():
    plans = D.derouler(episode(), MINUTAGE); plans[0]['reglages']['x'] = 'lots'; plans[1]['reglages']['x'] = 'lots'
    vus = []
    for i in range(1, 6):
        m = Doublure(); D.calculer(plans, m, lot=(i, 5)); vus.append(set(m.demandes))
    assert sum(map(len, vus)) == len(set().union(*vus)) == sum(D.nombre_d_images(p) for p in plans)
    assert max(map(len, vus)) - min(map(len, vus)) <= 2


def test_un_passage_s_arrete_a_l_heure_et_le_dit():
    plans = D.derouler(episode(), MINUTAGE); plans[0]['reglages']['x'] = 'temps'
    horloge = iter(range(0, 100000, 30)); m = Doublure()
    assert D.calculer(plans, m, minutes=1, maintenant=lambda: next(horloge)) is False and 0 < len(m.demandes) < sum(D.nombre_d_images(p) for p in plans)


def test_un_clip_deja_rendu_remplace_son_repli():
    dossier = os.path.join(D.dossier('essai'), 'clips'); os.makedirs(dossier, exist_ok=True)
    assert D.derouler(episode(), MINUTAGE)[1]['matiere'] == 'scene'
    f = os.path.join(dossier, 'W04.mp4'); open(f, 'w').write('clip')
    try:
        p = D.derouler(episode(), MINUTAGE)[1]
        assert p['matiere'] == 'clip' and p['fichier'] == f
    finally: os.remove(f)


def test_le_mot_exact_passe_avant_un_mot_qui_lui_ressemble():
    e = {'phrases': [{'id': 'p08', 'sous_titre': 'Alors, en [[153]] avant notre ère, on avance la date.'}]}; m = [{'id': 'p08', 'debut': 6.0, 'fin': 10.3, 'segments': [[6.0, 6.5], [6.85, 8.28], [8.74, 10.27]]}]
    assert D.temps_du_mot(e, m, 'p08:avance') > 8.74, D.temps_du_mot(e, m, 'p08:avance')                          # 7,4 s : l'instant d'« avant »
    mots = ['en', '153', 'avant', 'notre', 'ère,']; t = D.temps_des_mots(mots, {'debut': 0, 'fin': 1.5, 'segments': [[0, 1.43]]}); assert t[2] - t[1] > .45, t      # « cent cinquante trois » se dit en plus d'une demi seconde


def test_une_date_ne_se_coupe_pas_entre_deux_bandes():
    m = D.G.mots_de("Alors on avance la date au [[1er janvier]]."); assert [w for w, _ in D.dates_entieres(m)][-1] == '1er\u00a0janvier.', D.dates_entieres(m)
    assert [w for w, _ in D.dates_entieres(D.G.mots_de('Le XIVe siècle a 100 ans.'))] == ['Le', 'XIVe\u00a0siècle', 'a', '100', 'ans.']


def test_rien_de_legal_ne_s_ecrit_dans_l_image_d_une_scene():
    p = {'id': 'x', 'matiere': 'scene', 'scene': 'doc', 'debut': 0, 'fin': 2, 'mention': 'Dessins générés par IA', 'credit': 'Clouet, domaine public', 'origine': {'ia': True, 'oeuvres': ['doc1']}}
    h = D.page({'serie': "D'où ça vient ?", 'habit': 'papier', 'phrases': []}, p, [])
    assert 'IA' not in h.split('<body>')[1] and 'domaine public' not in h and 'class="mention"' not in h, h.split('<body>')[1]


def test_un_plan_genere_porte_toujours_reconstitution():
    p = {'id': 'x', 'matiere': 'clip', 'clip': 'W04', 'mention': 'Archive de 2011'}
    assert D.mention(p) == 'Reconstitution'                                  # même si l'épisode écrit autre chose
    assert D.mention({'id': 'x', 'matiere': 'scene', 'evenement': True}) == 'Reconstitution'
    assert D.mention({'id': 'x', 'matiere': 'scene'}) == ''
    e = episode(); dossier = os.path.join(D.dossier('essai'), 'clips'); f = os.path.join(dossier, 'W04.mp4'); open(f, 'w').write('clip')
    try:
        plans = D.derouler(e, MINUTAGE)
        assert 'Reconstitution' in D.page(e, plans[1], MINUTAGE) and 'IA' in D.legende(e, plans)
    finally: os.remove(f)
    assert 'IA' not in D.legende(e, D.derouler(e, MINUTAGE))


def test_une_archive_sans_licence_libre_prouvee_est_refusee():
    for fiche in ({'licence': 'CC BY-NC 2.0', 'preuve': ['x'], 'page': 'u', 'auteur': 'a'}, {'licence': 'CC BY 3.0', 'preuve': [], 'page': 'u', 'auteur': 'a'}, {'licence': '', 'preuve': ['x'], 'page': 'u', 'auteur': 'a'}):
        refuse(lambda: D.verifier_fiche('essai', fiche), 'licence')
    D.verifier_fiche('ok', {'licence': 'CC BY 3.0', 'preuve': ['{{LicenseReview}}'], 'page': 'u', 'auteur': 'a'})


def test_un_petit_clip_lent_recoit_des_images_intermediaires():
    lent, normal = D.filtre_d_images({'matiere': 'clip'}, 16), D.filtre_d_images({'matiere': 'clip'}, 30)
    assert 'minterpolate=fps=30' in lent and 'minterpolate' not in normal and 'minterpolate' in D.filtre_d_images({'matiere': 'clip'}, 24)
    assert lent.index('minterpolate') < lent.index('scale=1080:1920') and 'minterpolate' not in D.filtre_d_images({'matiere': 'archive'}, 24)


def test_la_voix_n_est_demandee_qu_une_fois_et_le_son_se_mixe():
    import array, io, math, wave
    def dire(texte, voix, vitesse, cle):
        dits.append(texte); b = io.BytesIO(); w = wave.open(b, 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000)
        w.writeframes(array.array('h', (int(9000 * math.sin(k / 9)) if 7000 < k < 40000 else 0 for k in range(48000))).tobytes()); w.close(); return b.getvalue()
    dits, e = [], episode(id='son', voix='Fenrir', vitesse=1.05, nappes=[{'son': 'tension', 'de': 0, 'gain': -18}]); os.environ['GOOGLE_TTS_CLE'] = 'essai'
    e['plans'][0]['sons'] = [{'son': 'pose', 'quand': {'mot': 'a:effacé'}}]
    m, _ = D.faire_voix(e, dire); assert len(dits) == 2 and D.faire_voix(e, dire)[0] == m and len(dits) == 2
    assert m[0]['fin'] < 1.7 and abs(m[1]['debut'] - m[0]['fin'] - D.PAUSE) < .01          # les blancs de la voix sont coupés
    f = os.path.join(D.dossier('son'), 'son.wav'); plans = D.derouler(e, m); D.mixer(e, plans, m, f)
    with wave.open(f) as w: assert abs(w.getnframes() / w.getframerate() - plans[-1]['fin']) < .05


def test_un_mouvement_vif_ne_recoit_aucune_image_inventee():
    """Calculées sur un mouvement rapide, les images intermédiaires laissent des fantômes (essai du 25/12/2026) : chaque image est alors montrée
    deux fois, à cadence régulière. 16 images par seconde passent à 15, soit 6 % plus lent, jamais une image sur huit répétée au hasard."""
    vif = D.filtre_d_images({'matiere': 'clip', 'mouvement': 'vif'}, 16)
    assert 'minterpolate' not in vif and 'setpts=PTS*1.066667' in vif and 'fps=15,fps=30' in vif
    assert 'fps=30' in D.filtre_d_images({'matiere': 'clip', 'mouvement': 'vif'}, 24) and 'fps=15' not in D.filtre_d_images({'matiere': 'clip', 'mouvement': 'vif'}, 24)
    p = {'id': 'x', 'episode': 'cle', 'matiere': 'clip', 'fichier': __file__, 'debut': 0, 'fin': 1}
    assert D.dossier_images(p) != D.dossier_images(dict(p, mouvement='vif'))          # changer la cadence refait les images


def test_la_legende_credite_la_photo_d_ou_part_un_clip():
    e = episode(titre='T', serie='S', numero=1, sur=6)
    c = {'id': 'x', 'matiere': 'clip', 'source_image': 'Photo, Auteur, CC BY 2.0, image modifiée'}
    t = D.legende(e, [c, dict(c, id='y')]); assert t.count('Auteur, CC BY 2.0') == 1 and 'créées par IA' in t
    assert 'Auteur' not in D.legende(e, [dict(c, matiere='scene')])          # le repli calculé ne doit rien à cette photo


def test_le_trou_de_2011_ne_se_referme_pas():
    """Aux Samoa, le 31 décembre 2011 est resté un samedi : refermer le trou montrerait un vendredi 31. En 1582, la semaine a continué."""
    for f in glob.glob(os.path.join(RACINE, 'documentaires', 'ep[0-9][0-9].json')):
        for p in json.load(open(f)).get('plans', []):
            for q in (p, p.get('repli') or {}):
                r = q.get('reglages', {})
                if q.get('scene') == 'calendrier' and r.get('titre', 'DÉCEMBRE 2011') == 'DÉCEMBRE 2011': assert 'ferme' not in r, p['id']


def test_ni_reseau_ni_cle_pour_calculer_et_monter():
    code = open(os.path.join(RACINE, 'chaine', 'documentaire.py')).read()
    for interdit in ('CLOUDFLARE', 'flux', 'higgsfield', 'kaggle', 'gemini', 'elevenlabs', 'pfm_', 'APIFY'):
        assert interdit.lower() not in code.lower(), interdit
    vrai, urllib.request.urlopen = urllib.request.urlopen, lambda *a, **k: (_ for _ in ()).throw(AssertionError('appel réseau'))
    try: plans = D.derouler(episode(id='reseau'), MINUTAGE); D.calculer(plans, Doublure()); D.page(episode(), plans[0], MINUTAGE)
    finally: urllib.request.urlopen = vrai


def test_un_plan_trop_long_ou_un_tiret_est_refuse():
    long = [{'debut': 0, 'fin': 12, 'segments': []}, {'debut': 12.5, 'fin': 14, 'segments': []}]
    refuse(lambda: D.verifier(episode(), D.derouler(episode(), long)), 'un', 's')
    e = episode(); e['plans'][0]['textes'] = [{'texte': 'JEUDI — SAMEDI', 'quand': 0}]
    refuse(lambda: D.verifier(e, D.derouler(e, MINUTAGE)), 'tiret')


def test_une_annee_dure_le_temps_de_la_dire():
    m = {'debut': 0, 'fin': 3, 'segments': [[0, 3]]}
    court, long = D.G.temps_des_mots(['Noël', '1896', 'fin'], m), D.temps_des_mots(['Noël', '1896', 'fin'], m)
    assert long[1] < court[1] and long[2] > court[2]


def test_une_serie_sans_numero_et_l_habit_de_papier():
    """« D'où ça vient ? » : une question par vidéo, jamais « épisode 1 sur 6 » (fondateur, 25/12/2026)."""
    e = episode(habit='papier'); del e['numero'], e['sur']
    e['phrases'][0]['sans_sous_titre'] = True; e['plans'][0]['sans_serie'] = True
    plans = D.derouler(e, MINUTAGE); un, deux = D.page(e, plans[0], MINUTAGE), D.page(e, plans[1], MINUTAGE)
    assert 'None' not in deux and 'class="serie"' in deux and '<b>' not in deux and 'class="serie"' not in un
    assert 'effacé' not in un and 'encreR' in deux and 'épisode' not in D.legende(e, plans)
    assert '<b>1/6</b>' in D.page(episode(), D.derouler(episode(), MINUTAGE)[0], MINUTAGE)


def test_l_empreinte_d_une_scene_suit_ses_modules_et_ses_images():
    f = D.fichiers_de_scene('noel_couleurs')
    assert 'scenes/theatre.js' in f and 'scenes/pere-noel/vert.webp' in f and 'scenes/pere-noel/vert-encre.webp' in f
    assert D.fichiers_de_scene('calendrier')[:3] == ['scenes/moteur.js', 'scenes/moteur.html', 'scenes/calendrier.js']


def test_les_textes_a_l_ecran_des_scenes_n_ont_pas_de_tiret_long():
    for f in glob.glob(os.path.join(RACINE, 'scenes', 'noel_*.js')) + [os.path.join(RACINE, 'documentaires', 'pere-noel-rouge.json')]:
        assert not re.search('[\u2013\u2014]', open(f, encoding='utf-8').read()), f


def test_les_episodes_ecrits_tiennent():
    """Chaque phrase de fait garde deux sources de deux sites différents ; chaque scène et chaque archive citée existe."""
    for f in sorted(glob.glob(os.path.join(RACINE, 'documentaires', 'ep[0-9][0-9].json'))):
        e = json.load(open(f))
        for p in e['phrases']:
            sites = {re.sub(r'^www\.', '', u['url'].split('/')[2]) for u in p['sources']}
            assert len(sites) >= 2 or not p['sources'], (e['id'], p['id'], sites)
            assert re.sub(r'\[\[|\]\]', '', p['sous_titre']).replace('épisode 2', 'épisode deux') == p['dit'], p['id']
        for p in e.get('plans', []):
            for q in (p, p.get('repli') or {}):
                if q.get('scene'): assert os.path.exists(os.path.join(RACINE, 'scenes', q['scene'] + '.js')), q['scene']
        assert set(e['grille']) == {'moment_reconnu', 'pourquoi_il_compte', 'ce_qui_a_change', 'a_emporter'}
        dits = [p['dit'] for p in e['phrases']]
        assert all(v in dits for v in e['grille'].values())
        minutage = f.replace('.json', '.minutage.json')          # les plans se calent sur la vraie voix, tous assez courts, sans tiret
        if e.get('plans') and os.path.exists(minutage):
            plans = D.derouler(e, json.load(open(minutage)))
            D.verifier(e, [p for p in plans if p['matiere'] != 'archive'])


if __name__ == '__main__':
    for nom, f in list(globals().items()):
        if nom.startswith('test_'): f(); print('ok', nom)
