"""Un post par jour (fondateur, 26/12/2026), un seul, sur chaque réseau. Le contenu prévu d'abord ; pas prêt, un carrousel ; pas de carrousel, la
réserve. Et la file des films du castor : jamais un autre film que celui qui a été regardé, jamais un film raté.
Aucun appel au réseau. Lancer : python3 -I tests/test_jour.py"""
import datetime, hashlib, json, os, subprocess, sys, tempfile
os.environ['FLIT_ETAT'] = tempfile.mkdtemp()
for v in ('FLIT_FORMAT', 'FLIT_RESEAUX', 'FLIT_JOUR'): os.environ.pop(v, None)
os.environ.update(CLOUDFLARE_ACCOUNT_ID='x', CLOUDFLARE_AI_TOKEN='x', POST_FORME='x', APIFY_API='x', FLIT_ESSAIS='1', GITHUB_REPOSITORY='x/y')
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, 'chaine')); sys.path.insert(0, os.path.join(RACINE, 'gabarits'))
import actus, carrousel, castor, commun as C, doc_envoi, jour as J, linkedin, passage as Pa, reserve, semaine, video, youtube

MARDI, JEUDI, LUNDI = datetime.date(2026, 12, 29), datetime.date(2026, 12, 31), datetime.date(2026, 12, 28)
FILMS = tempfile.mkdtemp()
NOMS = {C.TIKTOK: 'tiktok', C.INSTAGRAM: 'instagram', youtube.YOUTUBE: 'youtube', C.LINKEDIN: 'linkedin'}
VRAI_CARROUSEL = carrousel.faire


def film(nom='bon', duree=50, taille='1080x1920', volume=1.0):
    f = os.path.join(FILMS, nom + '.mp4')
    if not os.path.exists(f):
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', f'color=c=blue:s={taille}:r=2:d={duree}', '-f', 'lavfi', '-i', f'sine=f=440:d={duree}', '-af', f'loudnorm=I=-14:TP=-1.5,volume={volume}', '-c:v', 'libx264',
                        '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', '-c:a', 'aac', f], check=True)
    return f


def fiche(f, **k):
    return {'release': 'film-castor', 'sha256': hashlib.sha256(open(f, 'rb').read()).hexdigest(), 'valide': {'version': 'hybride', 'le': '2026-12-28'}, 'titre': 'Il ne manque que toi', 'sujet': 'Culture générale', 'quiz': 'https://flitnco.com/quiz?q=Culture%20g%C3%A9n%C3%A9rale',
            'legendes': {'tiktok': 'Viens jouer.', 'instagram': 'Viens jouer.', 'linkedin': 'Jouez.', 'youtube': {'titre': 'Il ne manque que toi', 'description': 'Le castor.'}}, **k}


class Monde:
    """Une journée dont les dehors sont des doublures : Post for Me, GitHub, le carrousel et la réserve."""
    def __init__(self, jour=MARDI, heure=(9, 0), file=None, mp4=None, carrousel_rate=None, reglage=None):
        C.ETAT = castor.ETAT = doc_envoi.ETAT = actus.ETAT = tempfile.mkdtemp(); C.RACINE = tempfile.mkdtemp()
        os.environ.update(FLIT_JOUR=jour.isoformat(), FLIT_PUBLIER='oui'); os.environ.pop('FLIT_FORMAT', None)
        self.posts, self.refuser, self.carrousels, self.reserves, self.gh = [], set(), 0, 0, []
        self.heure(jour, *heure); self.mp4 = mp4 or film(); self.carrousel_rate = carrousel_rate
        json.dump(file if file is not None else {}, open(os.path.join(C.ETAT, 'films_castor.json'), 'w')); json.dump(reglage or {'publier': True}, open(os.path.join(C.ETAT, 'documentaire_reglage.json'), 'w'))
        C.pfm = self.pfm; C.http = lambda *a, **k: b''; C.pfm_envoyer = doc_envoi.commun.pfm_envoyer = lambda f: 'https://m/v.mp4'
        for m in (video, youtube, linkedin, carrousel): m.pfm_publier = self.publier
        youtube.reglages = lambda: {'youtube_publier': True}; carrousel.faire = self.carrousel; video.publier_la_reserve = self.reserve; doc_envoi.gh = self.telecharger
        castor.medias.dossier = lambda *a, **k: tempfile.mkdtemp(); doc_envoi.PRET = tempfile.mkdtemp()

    def heure(self, jour, h, m): q = datetime.datetime(jour.year, jour.month, jour.day, h, m, tzinfo=C.PARIS); C.maintenant = lambda: q

    def pfm(self, methode, chemin, corps=None): assert methode == 'GET', chemin; return {'data': self.posts}

    def publier(self, compte, medias, legende, conf, quand):
        nom = NOMS[compte]
        if nom in self.refuser: raise RuntimeError('refus de ' + nom)
        self.posts.append({'id': f'sp_{nom}_{len(self.posts)}', 'status': 'scheduled', 'social_accounts': [{'id': compte}], 'caption': legende, 'scheduled_at': quand, 'created_at': C.maintenant().astimezone(datetime.timezone.utc).isoformat(), 'conf': conf})
        return self.posts[-1]['id']

    def carrousel(self):
        if self.carrousel_rate: raise self.carrousel_rate
        self.carrousels += 1; pub = {'format': 'carrousel', **{NOMS[c]: self.publier(c, [], 'carrousel', {}, None) for c in (C.TIKTOK, C.INSTAGRAM, C.LINKEDIN)}}
        e = C.etat_lire(); e['carrousel'] = pub; C.etat_ecrire(e); return pub

    def reserve(self, raison, defaut=None): self.reserves += 1; self.raison = raison; [self.publier(c, [], 'réserve', {}, None) for c in NOMS]; e = C.etat_lire(); e['video'] = {'tiktok': 'x'}; C.etat_ecrire(e)

    def telecharger(self, *a, **k): self.gh.append(a); v = a[a.index('-D') + 1]; subprocess.run(['cp', self.mp4, os.path.join(v, 'video.mp4')], check=True)

    def par_reseau(self): r = [NOMS[p['social_accounts'][0]['id']] for p in self.posts]; return sorted(r)

    def legendes(self): return {NOMS[p['social_accounts'][0]['id']]: p for p in self.posts}


def passer():
    try: Pa.passage('post du jour', J.main)
    except SystemExit as x: return x.code if isinstance(x.code, int) else (0 if x.code is None else 1)
    return 0


QUATRE, TROIS = ['instagram', 'linkedin', 'tiktok', 'youtube'], ['instagram', 'linkedin', 'tiktok']


def test_un_film_sans_version_hybride_validee_ne_part_pas():
    """Fondateur, 27/12/2026 : « ne jamais laisser une vidéo marquée programmée si sa version hybride n'est pas validée »."""
    bonne = fiche(film())
    for valide in (None, {}, True, {'version': 'hybride'}, {'version': 'ancienne', 'le': '2026-12-28'}, {'version': 'hybride', 'le': 'demain'}):
        non = castor.reproches_fiche({**bonne, 'valide': valide}); assert any('hybride' in x for x in non), (valide, non)
    assert castor.reproches_fiche({**bonne, 'valide': {'version': 'hybride', 'le': '2026-12-28'}}) == []


def test_le_film_du_castor_part_une_fois_sur_les_quatre_reseaux():
    m = Monde(file={'2026-12-29': fiche(film())})
    for _ in range(4): assert passer() == 0
    assert m.par_reseau() == QUATRE and not m.carrousels and not m.reserves, m.posts
    p = m.legendes(); assert all('flitnco.com/quiz?q=' in x['caption'] for x in p.values()), 'chaque légende mène au quiz'
    assert p['tiktok']['conf']['tiktok_business']['is_ai_generated'] is True and p['youtube']['conf']['youtube']['contains_synthetic_media'] is True
    assert C.etat_lire()['video']['castor'] == 'film-castor' and castor.partis()[0]['jour'] == '2026-12-29' and C.historique()[-1]['sujet'] == 'Il ne manque que toi'


def test_un_film_absent_ou_rate_laisse_sa_place_a_un_carrousel():
    bon = film(); court = film('court', duree=20); carre = film('carre', taille='1080x1080'); muet = film('muet', volume=0.01); f = fiche(bon)
    cas = {'aucun film': ({}, bon), 'autre film que celui regardé': ({'2026-12-29': {**f, 'sha256': 'a' * 64}}, bon), '20 s': ({'2026-12-29': fiche(court)}, court), 'carré': ({'2026-12-29': fiche(carre)}, carre), 'trop bas': ({'2026-12-29': fiche(muet)}, muet),
           'sans légende': ({'2026-12-29': {**f, 'legendes': {**f['legendes'], 'instagram': ''}}}, bon), 'sans quiz': ({'2026-12-29': {**f, 'quiz': 'http://autre.fr/x'}}, bon), 'tiret': ({'2026-12-29': {**f, 'titre': 'Flit — le castor'}}, bon),
           'illisible': ({'2026-12-29': 'film'}, bon)}
    for nom, (file, mp4) in cas.items():
        m = Monde(file=file, mp4=mp4)
        assert passer() == 0 and passer() == 0 and m.par_reseau() == TROIS and m.carrousels == 1 and not m.reserves, (nom, m.par_reseau())
        assert 'castor' in C.etat_lire()['carrousel']['a_la_place'], (nom, C.etat_lire())


def test_un_film_deja_sorti_ne_ressort_pas_un_autre_jour():
    f = fiche(film()); m = Monde(file={'2026-12-29': f}); json.dump([{'jour': '2026-12-22', 'sha256': f['sha256']}], open(os.path.join(C.ETAT, 'films_castor_partis.json'), 'w'))
    assert passer() == 0 and m.par_reseau() == TROIS


def test_une_page_de_quiz_qui_n_existe_pas_arrete_le_film():
    import io, urllib.error
    m = Monde(file={'2026-12-29': fiche(film())})
    def http(*a, **k): raise urllib.error.HTTPError('u', 404, 'x', {}, io.BytesIO(b''))
    C.http = http; assert passer() == 0 and m.par_reseau() == TROIS


def test_le_jeudi_le_documentaire_sinon_un_carrousel():
    m = Monde(jour=JEUDI); vrai = doc_envoi.publier
    try:
        doc_envoi.publier = lambda: [m.publier(c, [], 'doc', {}, None) for c in NOMS] and C.etat_ecrire({'video': {'tiktok': 'x'}})
        C.noter_quota('quota épuisé'); assert passer() == 0 and passer() == 0 and m.par_reseau() == QUATRE and not m.carrousels, 'un film prêt n’a pas besoin du modèle'
    finally: doc_envoi.publier = vrai
    m = Monde(jour=JEUDI); assert passer() == 0 and m.par_reseau() == TROIS and 'documentaire' in C.etat_lire()['carrousel']['a_la_place']
    m = Monde(jour=JEUDI, reglage={'publier': False}); assert passer() == 0 and m.par_reseau() == TROIS


def test_la_reserve_en_dernier_et_seulement_l_apres_midi():
    m = Monde(jour=LUNDI, carrousel_rate=C.Attendu('pas de photo libre')); assert passer() == 0 and not m.posts and 'pas de photo libre' in C.etat_lire()['passages'][-1]['cause']
    m.heure(LUNDI, 14, 5); assert passer() == 0 and passer() == 0 and m.reserves == 1 and m.par_reseau() == QUATRE and 'pas de photo libre' in m.raison
    m = Monde(heure=(15, 0), carrousel_rate=C.Attendu('x')); assert passer() == 0 and m.reserves == 1 and 'castor' in m.raison and 'carrousel' in m.raison


def test_quota_epuise_le_carrousel_n_est_pas_tente():
    m = Monde(jour=LUNDI, heure=(6, 49)); C.noter_quota('Neurons gratuits du jour épuisés'); assert passer() == 0 and not m.carrousels and 'épuisés' in C.etat_lire()['passages'][-1]['cause']


def test_un_refus_du_matin_se_redemande_l_apres_midi():
    """25/12/2026 : un seul refus de Cloudflare à 6 h 49 (la chaîne n'avait rien dépensé ce jour là) a fermé la journée entière. On redemande trois heures après ;
    le plafond propre à la chaîne, lui, tient jusqu'à minuit."""
    m = Monde(jour=LUNDI, heure=(6, 49)); C.noter_quota('épuisés'); m.heure(LUNDI, 9, 30); assert passer() == 0 and not m.carrousels
    m.heure(LUNDI, 10, 0); assert passer() == 0 and m.carrousels == 1
    m = Monde(jour=LUNDI, heure=(6, 49)); C.noter_quota('plafond de la chaîne', C.NEURONES_JOUR); m.heure(LUNDI, 13, 0); assert passer() == 0 and not m.carrousels


def test_une_journee_deja_prise_ne_recoit_rien_de_plus():
    """L'état s'est perdu (envoi du dépôt refusé), ou la session a posté à la main : Post for Me fait foi."""
    for quand, cree in (('2026-12-29T17:49:00Z', '2026-12-28T10:00:00Z'), (None, '2026-12-29T08:00:00Z')):
        m = Monde(file={'2026-12-29': fiche(film())}); m.posts.append({'id': 'main', 'status': 'scheduled', 'social_accounts': [{'id': C.INSTAGRAM}], 'scheduled_at': quand, 'created_at': cree})
        assert passer() == 0 and len(m.posts) == 1 and C.etat_lire()['jour_pris']
    m = Monde(file={'2026-12-29': fiche(film())}); m.posts.append({'id': 'demain', 'status': 'scheduled', 'social_accounts': [{'id': C.INSTAGRAM}], 'scheduled_at': '2026-12-30T17:49:00Z', 'created_at': '2026-12-29T08:00:00Z'})
    assert passer() == 0 and len(m.posts) == 5, 'un post programmé pour demain ne prend pas la journée'


def test_un_post_prepare_trop_tard_ne_deborde_pas_sur_le_lendemain():
    m = Monde(jour=LUNDI, heure=(23, 10)); assert passer() == 0 and not m.posts
    m = Monde(jour=LUNDI); m.heure(MARDI, 0, 20); assert passer() == 0 and not m.posts


def test_un_envoi_coupe_ne_donne_jamais_un_second_contenu():
    m = Monde(file={'2026-12-29': fiche(film())}, heure=(15, 0)); vrai = doc_envoi.diffuser
    def coupe(*a): m.publier(C.TIKTOK, [], 'x', {}, None); raise KeyError('coupure')
    doc_envoi.diffuser = coupe
    try: assert passer() != 0 and m.par_reseau() == ['tiktok'] and not m.carrousels and not m.reserves
    finally: doc_envoi.diffuser = vrai
    assert passer() in (0, 1) and m.par_reseau() == ['tiktok']
    m = Monde(jour=LUNDI, heure=(15, 0))
    def carrousel_coupe(): m.publier(C.TIKTOK, [], 'x', {}, None); raise KeyError('coupure')
    carrousel.faire = carrousel_coupe; assert passer() != 0 and passer() == 0 and m.par_reseau() == ['tiktok'] and not m.reserves


def test_un_vrai_defaut_laisse_sortir_le_carrousel_et_se_dit():
    m = Monde(file={'2026-12-29': fiche(film())}); vrai = castor.reproches_film; castor.reproches_film = lambda f: {}['trou']
    try: assert passer() != 0 and m.par_reseau() == TROIS and passer() == 0 and m.par_reseau() == TROIS
    finally: castor.reproches_film = vrai


def test_deux_mois_de_posts_jamais_deux_le_meme_jour_sur_un_reseau():
    import collections
    vus = collections.Counter(); sans_li = 0; f = fiche(film()); vraie, castor.reproches_film = castor.reproches_film, lambda x: (50.0, []); m = Monde()
    try:
        for k in range(60):
            d = datetime.date(2026, 12, 27) + datetime.timedelta(days=k); m = Monde(jour=d, file={d.isoformat(): f} if k % 2 else {}, carrousel_rate=C.Attendu('non') if k % 5 == 0 else None)
            for h in (1, 8, 14, 18): m.heure(d, h, 0); passer()
            par = m.par_reseau(); vus.update(par)
            sans = 'linkedin' not in par; sans_li += sans   # LinkedIn : un film n'y part que du lundi au vendredi
            assert (par == ['instagram', 'tiktok', 'youtube'] and d.weekday() >= 5) if sans else par in (TROIS, QUATRE), (d, par)
    finally: castor.reproches_film = vraie
    assert vus['tiktok'] == vus['instagram'] == 60 and sans_li and vus['linkedin'] == 60 - sans_li


def test_le_quiz_d_un_carrousel_existe_dans_flit():
    vrais = semaine.sujets, semaine.publics; semaine.sujets = lambda: [{'titre': 'Le mont Blanc'}]; semaine.publics = lambda: ["Le Château De Versailles", "L'alsace", 'Paris', 'Histoire', 'Sport', 'Cinéma', 'Art']
    try:
        q = semaine.quiz_de
        assert q('Mont Blanc', 'x')[0] == 'Mont Blanc'                                                          # le sujet proposé se joue
        assert q('Marie Antoinette', 'Un bijou de la reine revient au château de Versailles.') == ('Le Château de Versailles', 'https://flitnco.com/quiz?q=Le%20Ch%C3%A2teau%20de%20Versailles')
        assert q('Colmar', "Les marchés d'Alsace battent un record.")[0] == "L'Alsace"
        assert q('Ramsès II', 'Des archéologues ouvrent la tombe de la famille de Ramsès.', rubrique='ARCHÉOLOGIE')[0] == 'Histoire'
        assert q('Handball', 'Les handballeuses gagnent, les Parisiens fêtent.', rubrique='SPORT')[0] == 'Sport', 'Paris n’est pas dans « Parisiens »'
        assert q('Zorglub', 'Rien de connu ici.')[0] == 'Culture générale'
        assert q('Kirrwiller', 'Un cabaret alsacien accueille son 7 millionième visiteur.')[0] == 'Culture générale', 'le quiz suit la couverture, pas une actu secondaire'
        assert q('Mayweather', 'Il gagne un de ses paris.')[0] == 'Culture générale', 'les paris ne sont pas Paris'
        semaine.sujets, semaine.publics = (lambda: []), (lambda: []); assert q('Ramsès II', 'La tombe.', rubrique='HISTOIRE')[0] == 'Culture générale'      # le site ne répond pas : le mélange, toujours jouable
    finally: semaine.sujets, semaine.publics = vrais


def test_les_legendes_du_carrousel_menent_au_quiz():
    jour = {'couverture': {'credit': 'x : A, CC0'}, 'actus': []}; h = {'legende_tiktok': 'T', 'legende_instagram': 'I', 'sujet_flit': 'Histoire', 'quiz': 'https://flitnco.com/quiz?q=Histoire', 'hashtags': ['#a'], 'titre_tiktok': 'Titre'}
    tk, ig, _ = carrousel.legendes(jour, [], h, {}); assert all('« Histoire »' in t and 'flitnco.com/quiz' in t for t in (tk, ig)) and 'https://flitnco.com/quiz?q=Histoire' in linkedin.legende_carrousel([{'phrase': 'p'}], h, 'Sources : x')


def test_un_carrousel_ne_devance_pas_le_film_qui_arrive():
    Monde(jour=LUNDI, file={'2026-12-29': {'titre': '76 castors parachutés', 'sujet': 'Idaho'}, '2027-02-20': {'titre': 'Loin'}, '2026-12-26': {'titre': 'Passé'}}); assert actus.films_a_venir() == ['76 castors parachutés Idaho']


def test_un_post_se_programme_la_veille_pour_un_autre_jour():
    """26/12/2026 : GitHub ne lance plus rien, les posts se programment depuis le Mac, un ou plusieurs jours en avance (FLIT_JOUR)."""
    m = Monde(file={'2026-12-29': fiche(film())}); m.heure(LUNDI, 23, 30); assert passer() == 0 and m.par_reseau() == QUATRE, m.posts
    assert {p['scheduled_at'][:10] for p in m.posts} == {'2026-12-29'} and passer() == 0 and len(m.posts) == 4, 'tout part le jour dit, et une seule fois'
    m = Monde(); m.heure(LUNDI, 20, 0); m.posts.append({'id': 'lundi', 'status': 'processed', 'social_accounts': [{'id': C.INSTAGRAM}], 'scheduled_at': None, 'created_at': '2026-12-28T09:00:00Z'}); assert passer() == 0 and m.par_reseau() == ['instagram'] + TROIS, 'le post de la veille ne prend pas la journée suivante'
    m = Monde(); m.heure(LUNDI, 20, 0); m.posts.append({'id': 'mardi', 'status': 'scheduled', 'social_accounts': [{'id': C.TIKTOK}], 'scheduled_at': '2026-12-29T17:49:00Z', 'created_at': '2026-12-28T09:00:00Z'}); assert passer() == 0 and len(m.posts) == 1, 'la journée future est déjà prise'


def test_un_jour_futur_ne_part_jamais_tout_de_suite():
    m = Monde(jour=MARDI); m.heure(LUNDI, 20, 0); plein = [{'id': str(k), 'status': 'scheduled', 'social_accounts': [{'id': C.TIKTOK}], 'scheduled_at': f'2026-12-29T{h:02d}:{mi:02d}:00Z', 'created_at': '2026-12-28T09:00:00Z'} for k, (h, mi) in enumerate((h, mi) for h in range(17, 23) for mi in (0, 30))]
    m.posts += plein
    try: q = C.creneau_tiktok([(18, 49)])
    except C.Attendu: q = None
    assert q is None, f'« tout de suite » publierait lundi un post de mardi : {q}'


def test_la_reserve_attend_le_jour_meme():
    m = Monde(jour=MARDI, carrousel_rate=C.Attendu('non')); m.heure(LUNDI, 20, 0); assert passer() == 0 and not m.reserves and not m.posts


if __name__ == '__main__':
    T = [(n, f) for n, f in list(globals().items()) if n.startswith('test_')]; rates = 0
    for n, f in T:
        try: f(); print('ok   ', n)
        except BaseException as x: rates += 1; import traceback; print('ÉCHEC', n, type(x).__name__, str(x)[:500], traceback.extract_tb(x.__traceback__)[-1].lineno)
    print(f'{len(T) - rates}/{len(T)}'); sys.exit(bool(rates))
