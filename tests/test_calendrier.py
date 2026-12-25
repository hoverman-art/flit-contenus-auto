"""Fondateur, 08/12/2026 : « il ne faut pas poster tous les jours ». Trois jours de post par semaine, un seul contenu par jour (mardi
carrousel, jeudi vidéo montée de l'info du jour, dimanche vidéo montée de l'événement de Flit). Fondateur, 15/12/2026 : le carrousel de
faits insolites du samedi est retiré (« il était sur des faits insolites, pas sur l'actu du moment »). Le calendrier vit en code
(commun.au_programme), et chaque workflow ne se lance que les jours de son contenu.
Fondateur, 15/12/2026 : un 4e jour de post à l'essai, le vendredi, le carrousel « 4 bonnes nouvelles culture » de l'actu du jour.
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
               J(2026, 12, 11): 'carrousel_vendredi', J(2026, 12, 12): None, J(2026, 12, 13): 'video_evenement'}
    for d, p in attendu.items():
        assert C.au_programme(d) == p, (d, C.au_programme(d), p)


def test_le_samedi_n_a_aucun_post():
    """15/12/2026 : plus de fait insolite, donc plus de post le samedi, ni un samedi sur deux ni un autre."""
    samedis = [J(2026, 12, 12) + datetime.timedelta(weeks=k) for k in range(60)]
    assert [C.au_programme(d) for d in samedis] == [None] * 60
    assert 'insolite' not in C.FORMATS and not hasattr(C, 'SAMEDI_INSOLITE')
    os.environ['FLIT_FORMAT'] = 'insolite'  # même forcé à la main, le fait insolite n'existe plus
    try:
        assert C.au_programme(J(2026, 12, 12)) is None
    finally:
        os.environ.pop('FLIT_FORMAT')


def test_aucun_chemin_ne_publie_un_fait_insolite():
    """Le fait insolite du 12/12 (orteil dans un cocktail) a été supprimé par le fondateur : ni module, ni workflow, ni hashtag."""
    assert not os.path.exists(os.path.join(RACINE, 'chaine', 'insolite.py'))
    assert not os.path.exists(os.path.join(RACINE, '.github', 'workflows', 'insolite.yml'))
    fautif = re.compile(r"faitinsolite|lesaviezvous|le saviez-vous|insolite du jour", re.I)
    for dossier in ('chaine', '.github/workflows'):
        for nom in sorted(os.listdir(os.path.join(RACINE, dossier))):
            chemin = os.path.join(RACINE, dossier, nom)
            if os.path.isfile(chemin):
                for n, ligne in enumerate(open(chemin, encoding='utf-8'), 1):
                    # les lignes qui racontent le retrait (15/12) sont des commentaires, pas un chemin de publication
                    if fautif.search(ligne) and '15/12' not in ligne and not ligne.lstrip().startswith('#'):
                        raise AssertionError(f'{dossier}/{nom}:{n} : {ligne.strip()[:120]}')


def test_jamais_tous_les_jours():
    """Sur un an : au plus quatre jours de post par semaine, jamais deux jours de post d'affilée sauf jeudi puis vendredi (essai du 15/12/2026)."""
    d0 = J(2026, 12, 7)
    jours = [d0 + datetime.timedelta(days=k) for k in range(364)]
    for s in range(52):
        semaine = jours[s * 7:(s + 1) * 7]
        assert sum(1 for d in semaine if C.au_programme(d)) <= 4
    for a, b in zip(jours, jours[1:]):
        if C.au_programme(a) and C.au_programme(b):
            assert (a.weekday(), b.weekday()) == (3, 4), (a, b)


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
    for jour, cle in (('2026-12-08', 'carrousel'), ('2026-12-10', 'video'), ('2026-12-13', 'video'), ('2026-12-12', None), ('2026-12-18', 'carrousel'), ('2026-12-09', None)):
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
    prevus = {'carrousel.yml': {'carrousel', 'carrousel_vendredi'}, 'video.yml': {'video_info', 'video_evenement'}}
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
    # les jours de post de TikTok et d'Instagram, plus ceux du Short YouTube (lundi, mercredi ; fondateur, 11/12/2026, le vendredi est repris par le carrousel le 15/12)
    assert jours_du_workflow('bilan.yml') == {0, 2, 4, 5} | {1, 3}
    assert jours_du_workflow('short.yml') == {1, 3}  # le vendredi est un jour de carrousel depuis le 15/12/2026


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
        if nom.startswith('documentaire'):      # son modèle tourne sur la machine GitHub : il ne prend rien au quota du carrousel et de la vidéo du dimanche
            assert 'FLIT_GEMINI' not in texte and ('doc_texte' not in texte or 'FLIT_LLAMA' in texte), nom
        elif 'chaine/' in texte and nom != 'bilan.yml':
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
    for nom in ('carrousel.yml', 'video.yml'):
        h = heures_utc_du_workflow(nom)
        assert h[0] <= 3.5, (nom, 'premier horaire trop tard', h[0])
        # 15/12/2026 : le carrousel du mardi n'avait aucun horaire après 12 h 43 UTC, et GitHub n'en avait lancé aucun avant : rien ce jour là
        assert h[-1] >= 16, (nom, 'dernier horaire trop tôt : une exécution du soir manque', h[-1])
        assert len(h) >= 10, (nom, len(h))
        assert all(b - a <= 1.5 for a, b in zip(h, h[1:])), (nom, 'un trou de plus d’une heure et demie', h)


def test_le_jour_est_fige_au_depart_du_job():
    """Une exécution lancée à 23 h 40 ne change pas de jour en route : la date de Paris est lue une fois, au départ du job."""
    for nom in ('carrousel.yml', 'video.yml'):
        texte = open(os.path.join(RACINE, '.github', 'workflows', nom)).read()
        assert 'export FLIT_JOUR="${FLIT_JOUR:-$(TZ=Europe/Paris date +%F)}"' in texte, nom


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in tests:
        f()
    print(f'{len(tests)} tests passés')
