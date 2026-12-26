"""Fondateur, 24/12/2026 : « il faut toujours une vidéo de secours », « au plus un mail par jour ». Ce jour là, cinq passages avaient échoué
(pas de photo libre, puis le quota gratuit de Cloudflare épuisé dès 6 h 43) : aucune vidéo, un mail par passage.
Ici Cloudflare, Apify et les photos du jour sont COUPÉS : une vidéo de la réserve doit sortir sur les quatre réseaux, sans un seul appel au
modèle ; un passage qui ne peut rien faire pour une cause attendue finit en vert ; un défaut du code reste rouge, une fois par jour ; une
vidéo de réserve ne sert qu'une fois et ne se fait passer ni pour l'info du jour ni pour une actualité.
Aucun appel au réseau. Lancer : python3 -I tests/test_reserve.py"""
import datetime, io, json, os, re, sys, tempfile, urllib.error, urllib.parse
os.environ['FLIT_ETAT'] = tempfile.mkdtemp()
for v in ('FLIT_FORMAT', 'FLIT_RESEAUX', 'FLIT_JOUR'):
    os.environ.pop(v, None)
os.environ.update(CLOUDFLARE_ACCOUNT_ID='x', CLOUDFLARE_AI_TOKEN='x', POST_FORME='x', APIFY_API='x', FLIT_ESSAIS='1')
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, 'chaine'))
sys.path.insert(0, os.path.join(RACINE, 'gabarits'))
import commun as C
C.CALENDRIER = {1: 'carrousel', 3: 'video_info', 4: 'carrousel_vendredi', 6: 'video_evenement'}  # la semaine d'avant le 26/12/2026 : ces vidéos ne se lancent plus qu'à la main, leur mécanique reste gardée
import images as I, linkedin as L, video as Vd, youtube as Y
import passage as Pa, reserve as R

JEUDI = datetime.date(2026, 12, 24)
VRAIS = {'demander': C._demander, 'http': C.http, 'info': Vd.info_du_jour, 'maintenant': C.maintenant, 'telecharger': I.telecharger,
         'mesurer': Vd.CV.mesurer, 'avis': Vd.CV.avis, 'produire': Vd.produire}


class Monde:
    """Un jeudi de publication dont les dehors sont des doublures : le modèle, Apify, Post for Me, la voix et le rendu."""
    def __init__(self, heure=(15, 0), publier='oui', jour=JEUDI):
        C.ETAT = R.ETAT = tempfile.mkdtemp()
        C.RACINE = Vd.RACINE = tempfile.mkdtemp()
        os.environ['FLIT_JOUR'], os.environ['FLIT_PUBLIER'] = jour.isoformat(), publier
        for v in ('FLIT_FORMAT', 'FLIT_RESEAUX'):
            os.environ.pop(v, None)
        self.appels_ia, self.envois, self.posts, self.voix, self.apify = 0, [], [], [], []
        self.refuser, self.envoi_refuse = set(), None
        self.heure(*heure, jour=jour)
        C._demander, C.http = self.quota, self.http
        Vd.info_du_jour = VRAIS['info']
        Vd.CV.mesurer, Vd.CV.avis = (lambda mp4: []), self.pas_d_avis
        Vd.synthetiser_phrases = self.dire
        Vd.lancer = lambda cmd, **k: self.rendre(cmd)
        Vd.chrome = lambda: 'chrome'
        Vd.pfm_envoyer = self.envoyer
        for m in (Vd, Y, L):
            m.pfm_publier = self.publier
        Vd.pfm = C.pfm = self.pfm
        Vd.creneau_tiktok = lambda preferes: ('2026-12-24T17:49:00Z', '18 h 49')
        Y.reglages = lambda: {'youtube_publier': True}
        I.telecharger = self.pas_de_telechargement

    def heure(self, h, m, jour=JEUDI):
        q = datetime.datetime(jour.year, jour.month, jour.day, h, m, tzinfo=C.PARIS)
        C.maintenant = lambda: q

    def quota(self, *a, **k):  # la vraie réponse de Cloudflare du 24/12
        self.appels_ia += 1
        raise urllib.error.HTTPError('u', 429, 'Too Many Requests', {}, io.BytesIO(
            b'{"errors":[{"message":"you have used up your daily free allocation of 10,000 neurons"}]}'))

    def http(self, url, *a, **k):
        if 'apify' in url:
            self.apify.append(url)
        raise urllib.error.URLError('coupé')

    def pas_d_avis(self, *a, **k):
        raise AssertionError('l’avis du modèle est demandé pour une vidéo de réserve')

    def pas_de_telechargement(self, *a, **k):
        raise AssertionError('une photo de la réserve est retéléchargée au lieu d’être lue dans le dépôt')

    def dire(self, dits, sortie, voix, vitesse):
        assert voix in ('Fenrir', 'Aoede'), voix
        self.voix.append(list(dits))
        t, m = 0.0, []
        for d in dits:
            m.append({'debut': t, 'fin': t + len(d) / 15, 'phrase': d, 'segments': []})
            t += len(d) / 15 + .15
        return m

    def rendre(self, cmd):
        if cmd[0] == 'ffmpeg':
            open(cmd[-1], 'wb').write(b'mp4')

    def envoyer(self, f):
        if self.envoi_refuse:
            raise self.envoi_refuse
        return 'https://media.exemple/v.mp4'

    def publier(self, compte, medias, legende, conf, quand):
        nom = {C.TIKTOK: 'tiktok', C.INSTAGRAM: 'instagram', Y.YOUTUBE: 'youtube', C.LINKEDIN: 'linkedin'}[compte]
        if os.environ['FLIT_PUBLIER'] != 'oui':
            return 'essai'
        if nom in self.refuser:
            raise RuntimeError(f'Post for Me : 422 refus de {nom}')
        self.envois.append((nom, legende, conf))
        self.posts.append({'id': 'sp_' + nom, 'status': 'scheduled', 'social_accounts': [{'id': compte}], 'caption': legende,
                           'created_at': datetime.datetime.now(datetime.timezone.utc).isoformat()})
        return 'sp_' + nom

    def pfm(self, methode, chemin, corps=None):
        assert methode == 'GET', (methode, chemin)
        return {'data': self.posts if 'social-posts' in chemin else []}


def passer(faire=None):
    """Un passage planifié, comme GitHub le lance. Rend son code de sortie (0 : vert)."""
    try:
        Pa.passage('vidéo', faire or Vd.main)
    except SystemExit as x:
        return x.code if isinstance(x.code, int) else (0 if x.code is None else 1)
    return 0


# ---------- une vidéo sort toujours ----------

def test_sans_cloudflare_ni_apify_ni_photo_du_jour_une_video_de_reserve_sort_sur_les_quatre_reseaux():
    m = Monde(heure=(15, 0))
    Vd.info_du_jour = lambda: C.ia('choisis une actu') and []  # le quota tombe au premier appel, comme le 24/12
    assert passer() == 0
    assert {n for n, _, _ in m.envois} == {'tiktok', 'instagram', 'youtube', 'linkedin'}, m.envois
    assert m.appels_ia == 1 and m.apify == [], (m.appels_ia, m.apify)
    v = C.etat_lire()['video']
    assert v['reserve'] and 'quota' in v['reserve_raison'].lower() or 'neurons' in v['reserve_raison'].lower(), v
    assert R.utilises() == {v['reserve']}
    assert len(m.voix) == 1 and len(m.voix[0]) >= 8


def test_le_soir_de_noel_la_reserve_parle_de_noel():
    m = Monde()
    C.noter_quota('quota gratuit épuisé')
    assert passer() == 0 and m.appels_ia == 0
    assert 'Noël' in ' '.join(m.voix[0]), m.voix


def test_pas_de_photo_libre_la_reserve_prend_la_place():
    m = Monde()
    Vd.info_du_jour = lambda: [{'sujet': 'Sujet', 'phrase': 'Une phrase.', 'detail': 'Un détail.', 'images': ['x'], 'textes': ['a', 'b'],
                                'rubrique': 'SCIENCE', 'sources': 'Sources : A'}]
    vrai, I.candidates = I.candidates, lambda *a, **k: []
    try:
        assert passer() == 0
    finally:
        I.candidates = vrai
    assert C.etat_lire()['video']['reserve'] and 'photo' in C.etat_lire()['video']['reserve_raison'], C.etat_lire()
    # le choix vide n'est pas gardé : Commons répond « trop occupé » un moment, pas toute la journée
    assert not os.path.exists(os.path.join(C.RACINE, 'sortie', C.cle_jour(), 'etapes', 'video_photos.json'))


def test_avant_l_heure_de_la_reserve_le_passage_laisse_sa_chance_a_la_video_du_jour():
    m = Monde(heure=(9, 0))
    Vd.info_du_jour = lambda: C.ia('choisis une actu')
    assert passer() == 0, 'une cause attendue finit en vert'
    assert m.envois == [] and m.appels_ia == 1
    e = C.etat_lire()
    assert 'video' not in e and e['passages'][-1]['quoi'] == 'vidéo' and 'euron' in e['passages'][-1]['cause'], e
    assert passer() == 0 and m.appels_ia == 1, 'le quota du jour épuisé : le passage suivant ne redemande rien au modèle'
    m.heure(14, 40)
    assert passer() == 0 and len(m.envois) == 4 and m.appels_ia == 2, 'trois heures après un refus de Cloudflare on redemande une fois ; refusé encore, la réserve part'


def test_un_quota_epuise_hier_ne_bloque_pas_aujourd_hui():
    Monde()
    C.noter_quota('quota gratuit épuisé')
    assert C.quota_epuise()
    d = json.load(open(os.path.join(C.ETAT, 'quota.json')))
    d['jour'] = '2026-01-01'
    json.dump(d, open(os.path.join(C.ETAT, 'quota.json'), 'w'))
    assert not C.quota_epuise()


def test_la_video_du_jour_qui_marche_ne_touche_pas_a_la_reserve():
    m = Monde()
    Vd.info_du_jour = lambda: [{'sujet': 'Sujet du soir'}]
    Vd.produire = lambda actus, serie: {'tiktok': 'sp_t', 'instagram': 'sp_i', 'actu': 'Sujet du soir'}
    suite, Vd.P.noter_suite = Vd.P.noter_suite, lambda *a: None
    try:
        assert passer() == 0
    finally:
        Vd.produire, Vd.P.noter_suite = VRAIS['produire'], suite
    assert R.utilises() == set() and m.voix == []


def test_le_dimanche_sans_evenement_la_reserve_sort():
    import evenement as E
    m = Monde(jour=datetime.date(2026, 12, 27))
    vrais = E.suite_ou_rien, E.evenements, Vd.actus_de_repli
    E.suite_ou_rien, E.evenements, Vd.actus_de_repli = (lambda: []), (lambda: []), (lambda: [])
    concept, E.P.concept_du_jour = E.P.concept_du_jour, lambda: None
    try:
        assert passer() == 0
    finally:
        (E.suite_ou_rien, E.evenements, Vd.actus_de_repli), E.P.concept_du_jour = vrais, concept
    assert len(m.envois) == 4 and 'événement' in C.etat_lire()['video']['reserve_raison'], C.etat_lire()


# ---------- une seule fois, et jamais deux vidéos ----------

def test_une_video_de_reserve_ne_sert_qu_une_fois():
    vus = []
    m = Monde()
    etat = C.ETAT
    for k, jour in enumerate((JEUDI, JEUDI + datetime.timedelta(days=3), JEUDI + datetime.timedelta(days=7))):
        m = Monde(jour=jour)
        C.ETAT = R.ETAT = etat
        C.noter_quota('quota gratuit épuisé')
        assert passer() == 0 and len(m.envois) == 4
        vus.append(C.etat_lire()['video']['reserve'])
    assert len(set(vus)) == 3, vus


def test_un_second_passage_ne_publie_pas_une_seconde_video():
    m = Monde()
    C.noter_quota('quota gratuit épuisé')
    assert passer() == 0 and passer() == 0
    assert len(m.envois) == 4 and len(m.voix) == 1


def test_un_envoi_coupe_en_route_ne_donne_jamais_une_seconde_video():
    """La vidéo est partie sur Post for Me, mais le passage est mort avant de l'écrire dans l'état : le suivant le voit et ne renvoie rien."""
    m = Monde()
    C.noter_quota('quota gratuit épuisé')
    C.etat_ecrire({'video_envoi': 'Noël', 'video_envoi_a': '2026-12-24T14:00:00+00:00'})
    m.posts = [{'id': 'sp_1', 'status': 'scheduled', 'created_at': '2026-12-24T14:01:00+00:00', 'social_accounts': [{'id': C.TIKTOK}]}]
    assert passer() != 0, 'un envoi coupé demande un regard : rouge, une fois'
    assert m.envois == [] and passer() == 0


def test_un_envoi_refuse_avant_tout_reseau_se_refait_au_passage_suivant():
    m = Monde()
    C.noter_quota('quota gratuit épuisé')
    m.envoi_refuse = RuntimeError('Post for Me POST /v1/media/create-upload-url : 503')
    assert passer() != 0 and m.envois == [] and R.utilises() == set()
    m.envoi_refuse = None
    assert passer() == 0 and len(m.envois) == 4


def test_un_reseau_qui_refuse_ne_prive_pas_les_autres():
    for refuse in ('tiktok', 'instagram', 'youtube', 'linkedin'):
        m = Monde()
        C.noter_quota('quota gratuit épuisé')
        m.refuser = {refuse}
        assert passer() == 0, refuse
        assert {n for n, _, _ in m.envois} == {'tiktok', 'instagram', 'youtube', 'linkedin'} - {refuse}
        assert refuse in C.etat_lire()['video']['erreurs']


# ---------- au plus un mail par jour, et un vrai défaut reste rouge ----------

def defaut():
    raise KeyError('champ disparu')


def test_un_vrai_defaut_du_code_est_rouge_une_fois_par_jour():
    Monde(heure=(9, 0))
    Vd.info_du_jour = defaut
    assert passer() != 0, 'un KeyError n’est pas une cause attendue'
    assert passer() == 0, 'le même jour, un seul mail'
    e = C.etat_lire()
    assert 'KeyError' in e['mail']['cause'] and 'KeyError' in e['passages'][-1]['cause'], e


def test_un_vrai_defaut_l_apres_midi_n_empeche_pas_la_reserve_et_reste_rouge():
    m = Monde(heure=(15, 0))
    Vd.info_du_jour = defaut
    assert passer() != 0 and len(m.envois) == 4, 'la vidéo sort, et le défaut se dit'
    assert passer() == 0 and len(m.envois) == 4


def test_le_secret_du_modele_absent_n_empeche_pas_la_reserve():
    m = Monde(heure=(15, 0))
    Vd.info_du_jour = lambda: sys.exit('secret manquant : CLOUDFLARE_AI_TOKEN')
    assert passer() != 0 and len(m.envois) == 4


def test_la_reserve_ne_ferme_pas_un_theme_entier_aux_actus_suivantes():
    m = Monde(jour=datetime.date(2026, 12, 27))
    R.noter_utilise('01-boule-de-noel')
    C.noter_quota('quota gratuit épuisé')
    assert passer() == 0
    assert [h['sujet'] for h in C.historique()] == ['Le premier ticket de cinéma coûtait 1 franc'], C.historique()


def test_un_defaut_passager_est_reessaye_dans_le_passage():
    Monde(heure=(9, 0))
    coups = []

    def une_fois():
        coups.append(1)
        if len(coups) == 1:
            raise RuntimeError('Post for Me GET : 503')
    os.environ['FLIT_ESSAIS'], pause = '3', Pa.PAUSE
    Pa.PAUSE = 0
    try:
        assert passer(une_fois) == 0 and len(coups) == 2
        assert 'mail' not in C.etat_lire()
    finally:
        os.environ['FLIT_ESSAIS'], Pa.PAUSE = '1', pause


def test_un_secret_manquant_est_un_defaut():
    Monde(heure=(9, 0))
    assert passer(lambda: sys.exit('secret manquant : POST_FORME')) != 0


def test_un_essai_a_la_main_dit_toujours_son_erreur():
    Monde(heure=(9, 0), publier='non')
    for faire in (defaut, lambda: (_ for _ in ()).throw(C.Attendu('pas de photo'))):
        try:
            Pa.passage('vidéo', faire)
        except (KeyError, C.Attendu):
            continue
        raise AssertionError('un essai doit montrer son erreur')


def test_les_workflows_passent_par_la_regle_du_mail_unique():
    for nom, fichier in (('jour', 'post'), ('short', 'short')):
        yml = open(os.path.join(RACINE, '.github', 'workflows', f'{fichier}.yml')).read()
        assert f'python3 chaine/{nom}.py' in yml and 'for i in 1 2 3; do python3' not in yml, nom
        assert 'passage(' in open(os.path.join(RACINE, 'chaine', f'{nom}.py')).read(), nom


# ---------- Commons « trop occupé » ----------

def test_commons_trop_occupe_n_est_pas_lu_comme_aucune_photo():
    """24/12, relevé à 13 h 30 : la recherche de Commons répond 200 avec « cirrussearch-too-busy-error ». La chaîne y lisait « aucune photo
    libre », puis gardait ce choix vide toute la journée."""
    Monde()
    reponses = [{'error': {'code': 'cirrussearch-too-busy-error'}}, {'query': {'pages': {'1': {'title': 'File:Pont du Gard.jpg', 'index': 1, 'imageinfo': [{
        'mime': 'image/jpeg', 'width': 3000, 'height': 2000, 'url': 'https://x/p.jpg', 'extmetadata': {'LicenseShortName': {'value': 'CC BY-SA 4.0'}}}]}}}}]
    vrais = I.http_json, I.time.sleep
    I.http_json, I.time.sleep = (lambda *a, **k: reponses.pop(0)), (lambda s: None)
    try:
        assert [c['titre'] for c in I.chercher('Pont du Gard')] == ['File:Pont du Gard.jpg']
    finally:
        I.http_json, I.time.sleep = vrais


# ---------- les scénarios de la réserve ----------

NOUVELLES = re.compile(r"info du jour|en ce moment|actualit|aujourd'hui|cette semaine|vient de|\bhier\b|\bdemain\b|dernière minute|breaking|actu\b", re.I)
RETIRE = re.compile(r"\bvisite guidée|récit d|écoute le récit|fais la visite|audioguide", re.I)


def textes(s):
    return [p['dit'] for p in s['phrases']] + Vd.V.textes_montres({'titre': s['titre'], 'sous_ligne': s['sous_ligne'], 'sujet': s['sujet'], 'etiquette': s['etiquette'],
            'phrases': [dict(p, type=p['scene'], sous_titre=p['sous_titre']) for p in s['phrases']]}) \
        + [s['titre_tiktok'], s['legende_tiktok'], s['legende_instagram'], s['legende_linkedin']]


def test_la_reserve_de_depart_compte_au_moins_six_scenarios_dont_un_de_noel():
    ss = R.scenarios()
    assert len(ss) >= 6 and len({s['id'] for s in ss}) == len(ss)
    assert any(s.get('du') == '12-20' for s in ss)
    Monde()
    assert R.choisir()['sujet'] == 'Noël'
    Monde(jour=datetime.date(2027, 3, 4))
    assert all(s['sujet'] != 'Noël' for s in R.disponibles()), 'Noël ne sort pas en mars'


def test_chaque_affirmation_a_deux_sources_qui_donnent_ses_nombres():
    for s in R.scenarios():
        faits = [p for p in s['phrases'] if p['scene'] in ('titre', 'photo')]
        for p in faits:
            assert len(p['sources']) >= 2 or p.get('sans_fait') is True, (s['id'], p['dit'])
            for x in p['sources']:
                assert x['url'].startswith('https://') and len(x['extrait']) >= 15, (s['id'], x)
            sites = {urllib.parse.urlparse(x['url']).netloc for x in p['sources']}
            assert len(sites) >= 2 or p.get('sans_fait'), (s['id'], p['dit'], sites)
            lu = ' '.join([p['dit']] + Vd.textes_des_habillages(p))
            assert not C.verifier_chiffres(lu, [x['extrait'] for x in p['sources']]), (s['id'], p['dit'], C.verifier_chiffres(lu, [x['extrait'] for x in p['sources']]))


def test_les_legendes_ne_portent_aucun_nombre_que_la_voix_ne_dit_pas():
    for s in R.scenarios():
        dits = set(C.nombres(' '.join(p['dit'] for p in s['phrases'])))
        for c in ('titre_tiktok', 'legende_tiktok', 'legende_instagram', 'legende_linkedin'):
            assert set(C.nombres(s[c])) <= dits, (s['id'], c, set(C.nombres(s[c])) - dits)


def test_chaque_scenario_repond_aux_quatre_questions_avec_sa_phrase():
    for s in R.scenarios():
        dits = [p['dit'] for p in s['phrases']]
        assert set(s['grille']) == {'moment_reconnu', 'pourquoi_il_compte', 'ce_qui_a_change', 'a_emporter'}, s['id']
        assert all(v in dits for v in s['grille'].values()), (s['id'], [v for v in s['grille'].values() if v not in dits])


def test_un_scenario_de_reserve_ne_se_fait_passer_ni_pour_l_info_du_jour_ni_pour_une_actualite():
    for s in R.scenarios():
        assert s['etiquette'] not in ('INFO DU JOUR', 'EN CE MOMENT')
        for t in textes(s):
            assert not NOUVELLES.search(t), (s['id'], t)
            assert not C.TIRETS.search(t) and not RETIRE.search(t), (s['id'], t)
            C.verifier_sensible(t)
    m = Monde()
    C.noter_quota('quota gratuit épuisé')
    passer()
    for reseau, legende, conf in m.envois:
        assert not re.search(r'#actualit|#infodujour|actu culture du moment|actu du jour', legende + json.dumps(conf, ensure_ascii=False), re.I), (reseau, legende, conf)


def test_chaque_scenario_se_monte_dans_le_cadre_du_gabarit():
    for s in R.scenarios():
        ph = s['phrases']
        assert ph[0]['scene'] == 'titre' and ph[-2]['scene'] == 'flit' and ph[-1]['scene'] == 'fin' and ph[-1]['dit'].endswith('?'), s['id']
        assert ph[-1]['dit'].startswith('Et toi') and f"« {s['sujet']} »" in ph[-2]['dit'], s['id']
        total = sum(len(p['dit']) for p in ph)
        assert 8 <= len(ph) <= 12 and 420 <= total <= 880, (s['id'], len(ph), total)
        for p in ph:
            assert re.sub(r'\[\[|\]\]', '', p['sous_titre']) == p['dit'], (s['id'], p['dit'])
            lieu = next(((h['lat'], h['lon'], h['texte']) for h in p.get('habillages') or [] if h['type'] == 'carte_france'), None)
            assert not lieu or Vd.V.point_sur_la_france(*lieu[:2]), (s['id'], lieu)
            propres = Vd.habillages_propres(json.loads(json.dumps(p)), [], lieu)
            assert len(propres) == len(p.get('habillages') or []), (s['id'], p['dit'], 'habillage hors cadre')
            for h in p.get('habillages') or []:
                for mot in [h['mot']] + [it['mot'] for it in h.get('items') or []]:
                    assert Vd.V.norm(mot) in Vd.V.norm(p['dit']), (s['id'], mot, p['dit'])
        assert Vd.montage_pauvre(s) is None, (s['id'], Vd.montage_pauvre(s))
        assert len(s['hashtags']) >= 3 and len(s['titre_tiktok']) <= 90


def test_les_photos_de_la_reserve_sont_dans_le_depot_libres_et_creditees():
    for s in R.scenarios():
        assert len(s['photos']) >= 4, s['id']
        for p in s['photos']:
            f = os.path.join(R.DOSSIER, p['fichier'])
            assert os.path.getsize(f) > 40_000, f
            assert p['licence'] == 'domaine public' or I.LIBRES.match(p['licence']), (s['id'], p['licence'])
            assert p['auteur'] and p['description'] and p['page'].startswith('https://commons.wikimedia.org/'), (s['id'], p)
        utilisees = {p['photo'] for p in s['phrases']} | {p['photo2'] for p in s['phrases'] if p.get('photo2') is not None}
        assert max(utilisees) < len(s['photos']), s['id']


# ---------- le bilan du soir ----------

def bilan(heure, jour=JEUDI):
    import bilan as B
    B.pfm = C.pfm
    B.P.lire = lambda: {}
    B.RACINE = C.RACINE
    C.maintenant = lambda: datetime.datetime(jour.year, jour.month, jour.day, *heure, tzinfo=C.PARIS)
    os.environ.pop('FLIT_JOUR', None)
    try:
        B.main()
    except SystemExit as x:
        return 0 if not x.code else 1
    finally:
        os.environ['FLIT_JOUR'] = jour.isoformat()
    return 0


def rapport(cle='2412'):
    f = os.path.join(C.RACINE, 'rapports', f'{cle}.md')
    return open(f).read() if os.path.exists(f) else ''


def test_seul_le_bilan_du_soir_echoue_une_fois_quand_la_video_manque():
    Monde()
    C.noter_passage('vidéo', 'quota gratuit épuisé')
    assert bilan((19, 40)) == 0, 'des passages restent à venir'
    assert bilan((22, 30)) != 0
    assert 'AUCUNE publication' in rapport() and 'quota gratuit épuisé' in rapport()
    assert bilan((23, 10)) == 0


def test_le_bilan_parti_apres_minuit_juge_la_veille():
    """GitHub lance les bilans du soir avec 3 à 5 heures de retard (relevés du 17 au 24/12 : 23 h 6 à 1 h 47 UTC) : après minuit, ils lisaient
    l'état du lendemain et n'annonçaient jamais la vidéo manquante."""
    Monde()
    C.etat_ecrire({}, '2412')
    assert bilan((0, 40), JEUDI + datetime.timedelta(days=1)) != 0
    assert 'AUCUNE publication' in rapport('2412')
    assert bilan((1, 20), JEUDI + datetime.timedelta(days=1)) == 0


def test_pas_un_second_mail_quand_un_passage_a_deja_echoue():
    Monde(heure=(9, 0))
    assert passer(defaut) != 0
    assert bilan((22, 30)) == 0 and 'AUCUNE publication' in rapport()


def test_le_bilan_annonce_la_video_de_reserve_et_une_reserve_presque_vide():
    m = Monde()
    ids = [s['id'] for s in R.scenarios()]
    for i in ids[:-3]:
        R.noter_utilise(i)
    C.noter_quota('quota gratuit épuisé')
    assert passer() == 0
    reste = len(R.disponibles())
    vrai = __import__('bilan').resultat
    __import__('bilan').resultat = lambda pid, essais=20: {'success': True, 'platform_data': {}}
    try:
        assert bilan((22, 30)) == 0
    finally:
        __import__('bilan').resultat = vrai
    assert 'RÉSERVE' in rapport() and reste < 3 and f'plus que {reste}' in rapport(), (reste, rapport())


def test_un_reseau_refuse_est_un_manque_que_le_bilan_annonce():
    m = Monde()
    C.noter_quota('quota gratuit épuisé')
    m.refuser = {'instagram'}
    assert passer() == 0
    B = __import__('bilan')
    vrai, B.resultat = B.resultat, lambda pid, essais=20: {'success': True, 'platform_data': {}}
    try:
        assert bilan((19, 40)) == 0 and bilan((22, 30)) != 0 and bilan((23, 0)) == 0
    finally:
        B.resultat = vrai
    assert 'instagram' in rapport()


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_') and (len(sys.argv) < 2 or sys.argv[1] in n)]
    rates = 0
    for n, f in tests:
        try:
            f()
            print('ok', n)
        except (Exception, SystemExit) as x:
            rates += 1
            print('ÉCHEC', n, type(x).__name__, str(x)[:400])
    print(len(tests) - rates, 'tests passés sur', len(tests))
    sys.exit(1 if rates else 0)
