"""La pub question de 12 h 15 (fondateur, 28/12/2026) : un second post dans la journée, à la main seulement, sans rien retirer au post du soir.
Le film du soir garde ses contrôles, et un carrousel ne vient toujours pas s'ajouter à un film. Aucun appel au réseau.
Lancer : python3 -I tests/test_midi.py"""
import datetime, glob, json, os, subprocess, sys
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, 'tests'))
import test_jour as T
from test_jour import C, J, LUNDI, MARDI, Monde, NOMS, QUATRE, actus, castor, fiche, film, passer
try: import midi
except ImportError: midi = None

CLE, VEILLE = '2026-12-29-midi', (20, 0)
COURT = ['instagram', 'tiktok', 'youtube']


def pub(**k): return fiche(film('pub', duree=17), release='film-midi', titre='Le plus grand désert du monde ?', **k)


def monde(file=None, mp4=None, jour=MARDI, **k):
    """La veille au soir : les deux films du 29 se programment depuis le Mac."""
    m = Monde(jour=jour, file=file if file is not None else {CLE: pub()}, mp4=mp4 or film('pub', duree=17), **k); m.heure(LUNDI, *VEILLE); return m


def refuse(m, mot):
    n = len(m.posts)
    try: midi.main()
    except C.Attendu as x: assert mot in str(x), (mot, str(x)); assert len(m.posts) == n and not C.etat_lire().get('midi'); return
    raise AssertionError(f'accepté, alors que : {mot}')


def heures(posts): return {NOMS[p['social_accounts'][0]['id']]: p['scheduled_at'] for p in posts}


def test_la_pub_part_a_12_h_15_sur_trois_reseaux():
    m = monde(); midi.main()
    assert m.par_reseau() == COURT, 'jamais LinkedIn'
    assert set(heures(m.posts).values()) == {'2026-12-29T11:15:00Z'}, heures(m.posts)
    e = C.etat_lire(); assert {e['midi'][r] for r in COURT} == {p['id'] for p in m.posts} and 'video' not in e and 'video_envoi' not in e
    p = m.legendes(); assert p['tiktok']['conf']['tiktok_business']['is_ai_generated'] is True and p['youtube']['conf']['youtube']['contains_synthetic_media'] is True
    assert castor.partis()[-1]['release'] == 'film-midi' and C.historique()[-1]['sujet'] == 'Le plus grand désert du monde ?'


def test_la_duree_hors_bornes_est_refusee():
    for nom, d in (('eclair', 11), ('long', 31), ('bon', 50)):
        f = film(nom, duree=d); refuse(monde({CLE: fiche(f)}, f), 'au lieu de 12 à 30')
    for nom, d in (('douze', 12.5), ('trente', 29.5)):
        f = film(nom, duree=d); m = monde({CLE: fiche(f)}, f); midi.main(); assert m.par_reseau() == COURT, d


def test_une_empreinte_fausse_est_refusee():
    refuse(monde({CLE: {**pub(), 'sha256': 'a' * 64}}), 'différent du film regardé')


def test_les_memes_controles_que_le_film_du_soir():
    carre, muet = film('pub-carre', duree=17, taille='1080x1080'), film('pub-muet', duree=17, volume=0.01); f = pub()
    refuse(monde({CLE: fiche(carre)}, carre), '1080x1920'); refuse(monde({CLE: fiche(muet)}, muet), 'niveau sonore')
    refuse(monde({CLE: {**f, 'valide': None}}), 'validée par le fondateur'); refuse(monde({CLE: {**f, 'quiz': 'http://autre.fr'}}), 'lien du quiz')
    refuse(monde({CLE: {**f, 'legendes': {**f['legendes'], 'instagram': ''}}}), 'instagram'); refuse(monde({CLE: {**f, 'titre': 'Flit — le désert'}}), 'tiret')
    refuse(monde({'2026-12-29': f}), 'aucune pub'); refuse(monde({CLE: 'film'}), 'illisible')
    m = monde(); json.dump([{'jour': '2026-12-22', 'sha256': f['sha256']}], open(os.path.join(C.ETAT, castor.PARTIS), 'w')); refuse(m, 'déjà sorti')


def test_un_second_lancement_ne_renvoie_rien():
    m = monde()
    for _ in range(3): midi.main()
    assert len(m.posts) == 3
    # l'état s'est perdu : Post for Me fait foi
    os.remove(C.etat_chemin()); os.remove(os.path.join(C.ETAT, castor.PARTIS)); refuse(m, 'déjà un post')
    # un envoi coupé après TikTok : rien n'est renvoyé
    m = monde(); vrai = m.publier
    def coupe(compte, *a):
        if NOMS[compte] != 'tiktok': raise SystemExit('coupure')
        return vrai(compte, *a)
    for x in (T.video, T.youtube): x.pfm_publier = coupe
    try: midi.main(); raise AssertionError('la coupure doit se voir')
    except SystemExit: pass
    for x in (T.video, T.youtube): x.pfm_publier = vrai
    refuse(m, 'déjà un post')


def test_le_film_du_soir_part_encore_apres_celui_de_midi():
    soir = film(); m = monde({CLE: pub(), '2026-12-29': fiche(soir)}); midi.main(); m.mp4 = soir
    assert passer() == 0 and passer() == 0 and len(m.posts) == 7 and T.Monde.par_reseau(m) == sorted(COURT + QUATRE), m.par_reseau()
    e = C.etat_lire(); assert e['midi']['tiktok'] and e['video']['castor'] == 'film-castor' and not m.carrousels
    assert '2026-12-29T17:49:00Z' == heures(m.posts[3:])['tiktok'], 'le film du soir garde son heure'


def test_l_ordre_inverse_marche_aussi():
    soir = film(); m = monde({CLE: pub(), '2026-12-29': fiche(soir)}, soir); assert passer() == 0 and len(m.posts) == 4
    m.mp4 = film('pub', duree=17); midi.main(); midi.main(); assert len(m.posts) == 7 and passer() == 0 and len(m.posts) == 7
    assert set(heures(m.posts[4:]).values()) == {'2026-12-29T11:15:00Z'}


def test_le_carrousel_reste_refuse_apres_le_film_du_soir():
    soir = film(); m = monde({CLE: pub(), '2026-12-29': fiche(soir)}); midi.main(); m.mp4 = soir; passer(); os.environ['FLIT_FORMAT'] = 'carrousel'
    try:
        assert passer() == 0 and not m.carrousels and len(m.posts) == 7
        e = C.etat_lire(); del e['video']; e.pop('video_envoi', None); C.etat_ecrire(e)      # même si l'état du soir s'est perdu
        assert passer() == 0 and not m.carrousels and len(m.posts) == 7 and C.etat_lire()['jour_pris']
    finally: os.environ.pop('FLIT_FORMAT', None)


def test_seuls_les_posts_de_midi_sont_mis_a_part():
    m = monde({CLE: pub(), '2026-12-29': fiche(film())}); midi.main(); m.mp4 = film()
    m.posts.append({'id': 'main', 'status': 'scheduled', 'social_accounts': [{'id': C.INSTAGRAM}], 'scheduled_at': '2026-12-29T18:15:00Z', 'created_at': '2026-12-28T19:00:00Z'})
    assert passer() == 0 and len(m.posts) == 4 and C.etat_lire()['jour_pris'] == [['instagram', 'main']], C.etat_lire().get('jour_pris')


def test_trop_tard_la_pub_ne_part_pas_a_une_autre_heure():
    for h in ((11, 50), (12, 15), (18, 0)): m = monde(); m.heure(MARDI, *h); refuse(m, 'trop tard')
    m = monde(); m.heure(datetime.date(2026, 12, 30), 8, 0); refuse(m, 'trop tard')
    # l'envoi du fichier a duré jusqu'après l'heure : rien ne part « tout de suite »
    m = monde(); m.heure(MARDI, 11, 40); lent = C.pfm_envoyer
    def long(f): m.heure(MARDI, 12, 20); return lent(f)
    C.pfm_envoyer = long; refuse(m, 'trop tard')


def test_un_lancement_limite_garde_l_heure():
    os.environ['FLIT_RESEAUX'] = 'youtube'
    try: m = monde(); midi.main(); assert heures(m.posts) == {'youtube': '2026-12-29T11:15:00Z'}, 'jamais tout de suite'
    finally: os.environ.pop('FLIT_RESEAUX')


def test_l_essai_a_blanc_n_ecrit_rien():
    m = monde(); os.environ['FLIT_PUBLIER'] = 'non'; envois = []; C.pfm_envoyer = envois.append
    for x in (T.video, T.youtube): x.pfm_publier = lambda *a: 'essai'
    avant = sorted(os.listdir(C.ETAT)); r = midi.main(); assert r['tiktok'] == 'essai' and r['duree'] == 17 and not m.posts and not envois and sorted(os.listdir(C.ETAT)) == avant
    os.environ['FLIT_PUBLIER'] = 'oui'


def test_l_oubli_de_la_variable_ne_publie_pas():
    """Partout ailleurs, FLIT_PUBLIER absent vaut « oui » : ici c'est une commande tapée à la main, l'oubli reste un essai."""
    m = monde(); os.environ.pop('FLIT_PUBLIER'); vus = []
    for x in (T.video, T.youtube): x.pfm_publier = lambda *a: vus.append(os.environ.get('FLIT_PUBLIER')) or 'essai'
    midi.main(); assert vus == ['non'] * 3 and not C.etat_lire().get('midi'); os.environ['FLIT_PUBLIER'] = 'oui'


def test_l_horaire_automatique_ne_la_lance_jamais():
    assert not [f for f in glob.glob(os.path.join(RACINE, '.github', 'workflows', '*')) if 'midi' in open(f).read()]
    m = monde(); os.environ['GITHUB_EVENT_NAME'] = 'schedule'
    try: refuse(m, 'à la main')
    finally: os.environ.pop('GITHUB_EVENT_NAME')


def test_la_cle_de_midi_ne_gene_pas_les_autres_lecteurs():
    m = monde({CLE: pub()}); assert actus.films_a_venir() == ['Le plus grand désert du monde ? Culture générale'], 'un carrousel ne raconte pas ce que la pub racontera'
    assert passer() == 0 and m.carrousels == 1 and 'aucun film du castor' in C.etat_lire()['carrousel']['a_la_place'], 'la pub de midi n’est jamais prise pour le film du soir'


if __name__ == '__main__':
    essais = [(n, f) for n, f in list(globals().items()) if n.startswith('test_')]; rates = 0
    for n, f in essais:
        os.environ['FLIT_PUBLIER'] = 'oui'
        try: f(); print('ok   ', n)
        except BaseException as x: rates += 1; import traceback; print('ÉCHEC', n, type(x).__name__, str(x)[:400], traceback.extract_tb(x.__traceback__)[-1].lineno)
    print(f'{len(essais) - rates}/{len(essais)}'); sys.exit(bool(rates))
