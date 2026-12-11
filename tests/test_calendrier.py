"""Fondateur, 08/12/2026 : « il ne faut pas poster tous les jours ». Trois jours de post par semaine, un seul contenu par jour (mardi
carrousel, jeudi vidéo montée de l'info du jour, dimanche vidéo montée de l'événement de Flit), plus un samedi sur deux le carrousel de
faits insolites. Le calendrier vit en code (commun.au_programme), et chaque workflow ne se lance que les jours de son contenu.
Lancer : python3 -I tests/test_calendrier.py"""
import datetime, os, re, sys, tempfile
os.environ['FLIT_ETAT'] = tempfile.mkdtemp()
os.environ.pop('FLIT_FORMAT', None)
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, 'chaine'))
import commun as C, bilan as B

J = datetime.date


def test_la_semaine_du_8_decembre():
    attendu = {J(2026, 12, 7): None, J(2026, 12, 8): 'carrousel', J(2026, 12, 9): None, J(2026, 12, 10): 'video_info',
               J(2026, 12, 11): None, J(2026, 12, 12): 'insolite', J(2026, 12, 13): 'video_evenement'}
    for d, p in attendu.items():
        assert C.au_programme(d) == p, (d, C.au_programme(d), p)


def test_un_samedi_sur_deux():
    samedis = [J(2026, 12, 12) + datetime.timedelta(weeks=k) for k in range(8)]
    faits = [C.au_programme(d) for d in samedis]
    assert faits == ['insolite', None] * 4, faits


def test_jamais_tous_les_jours():
    """Sur un an : au plus quatre jours de post par semaine, jamais deux jours de post d'affilée sauf samedi puis dimanche."""
    d0 = J(2026, 12, 7)
    jours = [d0 + datetime.timedelta(days=k) for k in range(364)]
    for s in range(52):
        semaine = jours[s * 7:(s + 1) * 7]
        assert sum(1 for d in semaine if C.au_programme(d)) <= 4
    for a, b in zip(jours, jours[1:]):
        if C.au_programme(a) and C.au_programme(b):
            assert (a.weekday(), b.weekday()) == (5, 6), (a, b)


def test_un_essai_force_le_contenu():
    os.environ['FLIT_FORMAT'] = 'video_info'
    try:
        assert C.au_programme(J(2026, 12, 7)) == 'video_info'
        assert C.prevu('video_info', 'video_evenement')
        assert not C.prevu('carrousel')
    finally:
        os.environ.pop('FLIT_FORMAT')
    os.environ['FLIT_FORMAT'] = 'nimporte'  # une valeur inconnue ne force rien
    try:
        assert C.au_programme(J(2026, 12, 7)) is None
    finally:
        os.environ.pop('FLIT_FORMAT')


def test_le_bilan_n_attend_que_le_contenu_du_jour():
    for jour, cle in (('2026-12-08', 'carrousel'), ('2026-12-10', 'video'), ('2026-12-13', 'video'), ('2026-12-12', 'insolite'), ('2026-12-09', None)):
        os.environ['FLIT_JOUR'] = jour
        try:
            assert B.attendu_aujourdhui() == cle, (jour, B.attendu_aujourdhui())
        finally:
            os.environ.pop('FLIT_JOUR')


def jours_du_workflow(nom):
    texte = open(os.path.join(RACINE, '.github', 'workflows', nom)).read()
    jours = set()
    for cron in re.findall(r"cron: '([^']+)'", texte):
        champ = cron.split()[4]
        assert champ != '*', f'{nom} se lance tous les jours : {cron}'
        jours |= {int(x) for x in champ.split(',')}
    return jours


def test_chaque_workflow_ne_part_que_les_jours_de_son_contenu():
    # cron : 0 = dimanche ; Python : 6 = dimanche
    cron_vers_python = lambda j: (j - 1) % 7
    prevus = {'carrousel.yml': {'carrousel'}, 'video.yml': {'video_info', 'video_evenement'}, 'insolite.yml': {'insolite'}}
    lundi = J(2026, 12, 7)
    for nom, formats in prevus.items():
        jours = jours_du_workflow(nom)
        for j in jours:  # chaque jour lancé a son contenu au moins une semaine sur deux
            d = lundi + datetime.timedelta(days=cron_vers_python(j))
            assert C.au_programme(d) in formats or C.au_programme(d + datetime.timedelta(weeks=1)) in formats, (nom, j)
        for k in range(14):  # et aucun jour de son contenu n'est oublié
            d = lundi + datetime.timedelta(days=k)
            if C.au_programme(d) in formats:
                assert (d.weekday() + 1) % 7 in jours, (nom, d)


def test_le_bilan_suit_les_jours_de_post():
    # les jours de post de TikTok et d'Instagram, plus ceux du Short YouTube (lundi, mercredi, vendredi ; fondateur, 11/12/2026)
    assert jours_du_workflow('bilan.yml') == {0, 2, 4, 6} | {1, 3, 5}
    assert jours_du_workflow('short.yml') == {1, 3, 5}


def test_la_chaine_continue_apres_le_11_decembre():
    """Fondateur, 08/12/2026 : « oui prolonger la chaîne ». Prévue du 05/12 au 11/12, elle ne s'arrête plus d'elle même."""
    for jour in ('2026-12-12', '2026-12-17', '2027-03-04'):
        os.environ['FLIT_JOUR'] = jour
        try:
            assert C.en_service(), jour
        finally:
            os.environ.pop('FLIT_JOUR')


def test_plus_aucune_cle_gemini_dans_les_workflows():
    for nom in os.listdir(os.path.join(RACINE, '.github', 'workflows')):
        texte = open(os.path.join(RACINE, '.github', 'workflows', nom)).read()
        assert 'GEMINI' not in texte, nom
        if 'chaine/' in texte and nom != 'bilan.yml':
            assert 'CLOUDFLARE_ACCOUNT_ID' in texte and 'CLOUDFLARE_AI_TOKEN' in texte, nom


def heures_utc_du_workflow(nom):
    texte = open(os.path.join(RACINE, '.github', 'workflows', nom)).read()
    return sorted(int(c.split()[1]) + int(c.split()[0]) / 60 for c in re.findall(r"cron: '([^']+)'", texte))


def test_les_horaires_tiennent_le_retard_de_github():
    """10/12/2026 : rien n'est parti. Sur ce dépôt, GitHub lance les horaires programmés avec 7 à 19 heures de retard (09/12 : le
    bilan de 18 h 35 UTC parti à 3 h 55 le lendemain ; 08/12 : le carrousel de 3 h 10 UTC parti à 21 h 57), et en abandonne la
    plupart. Les cinq horaires de la vidéo du jeudi (12 h 30 à 14 h 53 UTC) ne pouvaient donc partir qu'après minuit, un vendredi
    sans post. Chaque contenu a désormais des horaires dès la nuit de son jour, toutes les heures environ, pour qu'au moins un parte
    le jour même ; une exécution de trop voit le contenu déjà publié et s'arrête."""
    for nom in ('carrousel.yml', 'video.yml', 'insolite.yml'):
        h = heures_utc_du_workflow(nom)
        assert h[0] <= 3.5, (nom, 'premier horaire trop tard', h[0])
        assert len(h) >= 10, (nom, len(h))
        assert all(b - a <= 1.5 for a, b in zip(h, h[1:])), (nom, 'un trou de plus d’une heure et demie', h)


def test_le_jour_est_fige_au_depart_du_job():
    """Une exécution lancée à 23 h 40 ne change pas de jour en route : la date de Paris est lue une fois, au départ du job."""
    for nom in ('carrousel.yml', 'video.yml', 'insolite.yml'):
        texte = open(os.path.join(RACINE, '.github', 'workflows', nom)).read()
        assert 'export FLIT_JOUR="${FLIT_JOUR:-$(TZ=Europe/Paris date +%F)}"' in texte, nom


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in tests:
        f()
    print(f'{len(tests)} tests passés')
