"""Le calendrier, en code (commun.au_programme). Fondateur, 26/12/2026 : « generer le moins de video viral pubs et documentaire en les programmant
pour leur publication chaque jour avec en plus des carousel » : un post par jour, un seul contenu. Cette décision remplace celle du 08/12
(trois puis quatre jours par semaine). Toujours vrai : aucun fait insolite (15/12/2026).
Lancer : python3 -I tests/test_calendrier.py"""
import datetime, os, re, sys, tempfile
os.environ['FLIT_ETAT'] = tempfile.mkdtemp()
os.environ.pop('FLIT_FORMAT', None)
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, 'chaine'))
import commun as C, bilan as B

J = datetime.date


def test_la_grille_de_la_feuille_20():
    """Lundi, mercredi, vendredi, dimanche : carrousel ; mardi, samedi : film du castor ; jeudi : documentaire."""
    attendu = {J(2026, 12, 27): 'carrousel', J(2026, 12, 28): 'carrousel', J(2026, 12, 29): 'castor', J(2026, 12, 30): 'carrousel', J(2026, 12, 31): 'documentaire',
               J(2027, 1, 1): 'carrousel_vendredi', J(2027, 1, 2): 'castor', J(2027, 1, 3): 'carrousel', J(2027, 1, 7): 'documentaire', J(2027, 1, 9): 'castor'}
    for d, p in attendu.items():
        assert C.au_programme(d) == p, (d, C.au_programme(d), p)


def test_un_post_chaque_jour_et_plus_aucune_ancienne_video_montee():
    for k in range(366):
        p = C.au_programme(J(2026, 12, 27) + datetime.timedelta(days=k))
        assert p in ('carrousel', 'carrousel_vendredi', 'castor', 'documentaire'), (k, p)


def test_le_fait_insolite_n_existe_plus():
    os.environ['FLIT_FORMAT'] = 'insolite'  # même forcé à la main
    try:
        assert 'insolite' not in C.FORMATS and C.au_programme(J(2027, 1, 2)) == 'castor'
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
        assert C.au_programme(J(2026, 12, 28)) == 'carrousel'
    finally:
        os.environ.pop('FLIT_FORMAT')


def test_le_bilan_n_attend_que_le_contenu_du_jour():
    for jour, cle in (('2026-12-28', 'carrousel'), ('2026-12-29', 'video'), ('2026-12-31', 'video'), ('2027-01-01', 'carrousel'), ('2027-01-02', 'video'), ('2027-01-03', 'carrousel')):
        os.environ['FLIT_JOUR'] = jour
        try:
            assert B.attendu_aujourdhui() == cle, (jour, B.attendu_aujourdhui())
        finally:
            os.environ.pop('FLIT_JOUR')


def crons(nom):
    return re.findall(r"cron: '([^']+)'", open(os.path.join(RACINE, '.github', 'workflows', nom)).read())


def test_un_seul_workflow_publie_et_il_part_tous_les_jours():
    """Deux workflows séparés ne se voyaient pas : le carrousel à la place d'un film aurait pu partir deux fois."""
    dossier = os.path.join(RACINE, '.github', 'workflows')
    assert not os.path.exists(os.path.join(dossier, 'carrousel.yml')) and not os.path.exists(os.path.join(dossier, 'video.yml'))
    for nom in ('post.yml', 'bilan.yml'):
        assert crons(nom) and all(c.endswith(' * * *') for c in crons(nom)), nom
    for nom in os.listdir(dossier):
        texte = open(os.path.join(dossier, nom)).read()
        if 'POST_FORME' in texte and crons(nom): assert nom in ('post.yml', 'bilan.yml'), nom
    assert 'python3 chaine/jour.py' in open(os.path.join(dossier, 'post.yml')).read()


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
    for nom in ('post.yml',):
        h = heures_utc_du_workflow(nom)
        assert h[0] <= 3.5, (nom, 'premier horaire trop tard', h[0])
        # 15/12/2026 : le carrousel du mardi n'avait aucun horaire après 12 h 43 UTC, et GitHub n'en avait lancé aucun avant : rien ce jour là
        assert h[-1] >= 16, (nom, 'dernier horaire trop tôt : une exécution du soir manque', h[-1])
        assert len(h) >= 10, (nom, len(h))
        assert all(b - a <= 1.5 for a, b in zip(h, h[1:])), (nom, 'un trou de plus d’une heure et demie', h)


def test_le_jour_est_fige_au_depart_du_job():
    """Une exécution lancée à 23 h 40 ne change pas de jour en route : la date de Paris est lue une fois, au départ du job."""
    for nom in ('post.yml',):
        texte = open(os.path.join(RACINE, '.github', 'workflows', nom)).read()
        assert 'export FLIT_JOUR="${FLIT_JOUR:-$(TZ=Europe/Paris date +%F)}"' in texte, nom


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in tests:
        f()
    print(f'{len(tests)} tests passés')
