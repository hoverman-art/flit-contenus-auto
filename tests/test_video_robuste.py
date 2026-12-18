"""Fondateur, 18/12/2026 : « aucune vidéo n'a été publiée récemment, sur aucun réseau ». La dernière vidéo partie date du 10/12. Le jeudi
17/12, dix sept passages ont échoué :
  - l'événement « 20 ans du musée d'histoire de Nantes » : les dates de l'édition (« du 16 au 26 ») ne se lisent que sur la fiche de Flit,
    une seule source ; la réécriture ne les retire pas et la vidéo entière est abandonnée (« chiffres non recoupés ») ;
  - l'info du jour (Proust, l'albatros Wisdom) : la relecture retire deux phrases fautives, il reste 7 phrases et 397 caractères, et le
    contrôle de longueur LÈVE une erreur au lieu de garder une vidéo plus courte ;
  - chaque échec avait déjà payé ses appels au modèle : le plafond de 4 000 Neurons est atteint au deuxième passage, les quinze suivants
    échouent au premier appel.
Désormais une phrase douteuse sort de la vidéo (jamais toute la vidéo), une vidéo raccourcie reste publiable (5 phrases et 300 caractères
au moins), et si le texte du modèle ne peut pas être écrit ou corrigé (Neurons épuisés compris), la vidéo se fait avec le texte de
secours : l'actu déjà rédigée et recoupée, lue telle quelle, relue une fois. Le passage n'échoue que si même ce texte est impossible.
Aucun appel au réseau. Lancer : python3 -I tests/test_video_robuste.py"""
import os, sys, tempfile
os.environ['FLIT_ETAT'] = tempfile.mkdtemp()
os.environ.pop('FLIT_FORMAT', None)
os.environ.pop('FLIT_RESEAUX', None)
os.environ['FLIT_PUBLIER'] = 'non'
os.environ['FLIT_JOUR'] = '2026-12-17'
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, 'chaine'))
sys.path.insert(0, os.path.join(RACINE, 'gabarits'))
import commun as C
import video as Vd

TEXTE_1 = ("Wisdom, l'albatros de Laysan le plus âgé connu au monde, a pondu un nouvel œuf sur l'atoll de Midway. Les biologistes du service "
           "américain de la faune la suivent depuis des décennies. Elle a déjà élevé de nombreux poussins avec plusieurs partenaires. Les "
           "albatros reviennent chaque hiver sur l'atoll pour se reproduire. Les chercheurs saluent une longévité exceptionnelle.")
TEXTE_2 = ("Sur l'atoll de Midway, Wisdom, l'albatros le plus âgé connu au monde, a de nouveau pondu un œuf. Les biologistes la suivent depuis "
           "des décennies et l'ont baguée il y a longtemps. Les albatros reviennent chaque hiver sur l'atoll pour se reproduire. Elle a déjà "
           "élevé de nombreux poussins. Une longévité exceptionnelle, saluent les chercheurs.")
ACTU = {'rubrique': 'NATURE', 'sujet': "Wisdom, l'albatros record", 'images': ['Wisdom albatros'],
        'phrase': "Wisdom, l'albatros le plus âgé connu au monde, a pondu un nouvel œuf.",
        'detail': ("Wisdom vit sur l'atoll de Midway, où les albatros reviennent chaque hiver pour se reproduire. Les biologistes la suivent "
                   "depuis des décennies et l'ont baguée il y a longtemps. Elle a déjà élevé de nombreux poussins avec plusieurs partenaires. "
                   "Les chercheurs saluent une longévité exceptionnelle."),
        'sources': 'Sources : Le Monde, Futura', 'textes': [TEXTE_1, TEXTE_2], 'organisations': []}

PHRASES = ["L'info du jour : Wisdom, le plus vieil albatros, pond encore.",
           "Wisdom vit sur l'atoll de Midway.",
           "Les biologistes la suivent depuis des décennies.",
           "Ils l'ont baguée il y a très longtemps déjà, sur cet atoll.",
           "Les albatros reviennent chaque hiver sur l'atoll.",
           "Elle a élevé de nombreux poussins.",
           "Les chercheurs saluent une longévité vraiment exceptionnelle chez elle.",
           "Une belle surprise de la nature.",
           "Et toi, tu connaissais Wisdom, l'albatros record ?"]


def script(phrases=PHRASES):
    sc = ['titre'] + ['photo'] * (len(phrases) - 2) + ['fin']
    return {'actu': 0, 'titre': [{'t': "wisdom, l'albatros record", 'h': True}], 'sous_ligne': '', 'sujet': 'Midway',
            'phrases': [{'dit': t, 'sous_titre': t, 'scene': s, 'photo': 0, 'habillages': []} for t, s in zip(phrases, sc)],
            'son': 0, 'titre_tiktok': "Wisdom, l'albatros le plus âgé du monde, pond encore", 'legende_tiktok': 'Wisdom pond encore.',
            'legende_instagram': '🐦 Wisdom pond encore.', 'hashtags': ['albatros']}


class Arrive(Exception):
    """La voix est demandée : le texte de la vidéo est arrêté, le test le lit."""


def jusqu_a_la_voix(ecrire, relire=lambda faits, articles: {}, reecrire=None):
    """Lance produire() jusqu'à la synthèse de la voix, avec des doublures du modèle, des photos et de la voix. Rend (le texte lu, les
    appels au modèle hors relecture)."""
    C.RACINE = Vd.RACINE = tempfile.mkdtemp()
    appels = []
    Vd.I.candidates = lambda *a, **k: []
    Vd.I.choisir = lambda sujets, listes, combien=1: [[{'description': f'albatros {k}', 'url': f'https://x/{k}.jpg'} for k in range(3)] for _ in sujets]
    Vd.I.telecharger = lambda p, chemin: chemin
    Vd.sons_du_moment = lambda: []
    Vd.ecrire_script = ecrire
    Vd.A.verifier_faits = relire

    def ia(prompt, **k):
        appels.append(prompt[:60])
        if reecrire:
            return reecrire(prompt)
        raise AssertionError('appel au modèle inattendu')
    Vd.ia = ia

    def voix(dits, *a, **k):
        raise Arrive(dits)
    Vd.synthetiser_phrases = voix
    try:
        Vd.produire([dict(ACTU)], Vd.ACTU)
    except Arrive as x:
        return x.args[0], appels
    raise AssertionError('la voix n’a jamais été demandée')


def test_la_relecture_qui_retire_deux_phrases_garde_une_video_plus_courte():
    """17/12, 7 h 33 UTC : deux phrases retirées, 7 phrases et 397 caractères, « longueur hors cadre » levée, aucune vidéo."""
    import json

    def reecrire(prompt):  # la correction rend les phrases telles quelles : les mêmes passages restent signalés
        debut = prompt.index('Phrases : ') + len('Phrases : ')
        return {'phrases': json.JSONDecoder().raw_decode(prompt[debut:])[0]}
    signale = lambda faits, articles: {k: ['absent des articles'] for k in ('3', '6') if k in faits}
    dits, _ = jusqu_a_la_voix(lambda *a, **k: script(), relire=signale, reecrire=reecrire)
    assert not any('baguée' in t or 'longévité' in t for t in dits), dits
    assert dits[0].startswith("L'info du jour")
    assert dits[-2].startswith('Tape « ') and dits[-1].startswith('Et toi')
    assert len(dits) >= 5 and sum(len(t) for t in dits) >= 300


def test_une_date_que_deux_sources_ne_donnent_pas_retire_sa_phrase_pas_la_video():
    """17/12, 5 h 32 UTC : « du 16 au 26 », lu sur la seule fiche de Flit, a fait abandonner la vidéo entière."""
    phrases = PHRASES[:4] + ["Le suivi de Wisdom continue du 16 au 26 décembre sur l'atoll."] + PHRASES[4:]
    dits, _ = jusqu_a_la_voix(lambda *a, **k: script(phrases), reecrire=lambda prompt: {'phrases': []})
    assert not any('16' in t for t in dits), dits
    assert any('Midway' in t for t in dits) and dits[-1].startswith('Et toi')


def test_sans_neurons_la_video_se_fait_avec_le_texte_de_secours():
    """17/12, 7 h 37 UTC : « plafond de 4000 Neurons du jour atteint », l'actu était déjà rédigée et recoupée, rien n'est parti."""
    def plafond(*a, **k):
        raise RuntimeError('plafond de 4000 Neurons du jour atteint (Cloudflare) : rien de plus aujourd’hui')
    dits, appels = jusqu_a_la_voix(plafond)
    assert appels == [], appels  # le texte de secours n'appelle pas le modèle pour s'écrire
    assert dits[0].startswith("L'info du jour : ") and 'Wisdom' in dits[0], dits
    assert any('Midway' in t for t in dits)
    assert dits[-2].startswith('Tape « ') and dits[-1].startswith('Et toi')
    assert len(dits) >= 5 and sum(len(t) for t in dits) >= 300


def test_le_texte_de_secours_est_relu_et_perd_ses_phrases_fautives():
    def plafond(*a, **k):
        raise RuntimeError('plafond de 4000 Neurons du jour atteint')
    fautif = lambda faits, articles: {k: ['déformé'] for k, t in faits.items() if 'partenaires' in t}
    dits, _ = jusqu_a_la_voix(plafond, relire=fautif)
    assert not any('partenaires' in t for t in dits), dits
    assert dits[0].startswith("L'info du jour : ")


def test_sans_texte_possible_le_passage_echoue_en_le_disant():
    """Une actu trop courte pour une vidéo : l'échec est visible (le job échoue), jamais un succès sans vidéo."""
    def plafond(*a, **k):
        raise RuntimeError('plafond de 4000 Neurons du jour atteint')
    court = dict(ACTU, detail='Wisdom pond.')
    C.RACINE = Vd.RACINE = tempfile.mkdtemp()
    Vd.ecrire_script = plafond
    try:
        Vd.produire([court], Vd.ACTU)
    except RuntimeError as x:
        assert 'secours' in str(x), x
        return
    raise AssertionError('aucune erreur levée')


def test_les_etapes_du_jour_survivent_d_un_passage_a_l_autre():
    """Chaque passage repartait de zéro (sortie/ n'est pas gardé) et repayait la collecte et la rédaction : le cache d'Actions garde les
    étapes du jour, par jour de Paris. Les étapes de la vidéo ne gardent que des textes et des adresses (les photos et les plans sont
    retéléchargés) ; celles du carrousel gardent des chemins de fichiers locaux, d'où une vidéo seule."""
    yml = open(os.path.join(RACINE, '.github', 'workflows', 'video.yml')).read()
    assert 'actions/cache/restore' in yml and 'actions/cache/save' in yml and 'sortie/*/etapes' in yml


def test_une_legende_ne_porte_aucun_chiffre_que_la_voix_n_a_pas_le_droit_de_dire():
    """18/12, vidéo du musée George Lucas : « 100 000 » a été RETIRÉ du texte lu (une seule source), mais la légende TikTok et Instagram
    le gardaient (« 100 000 objets de cinéma t'attendent »). Les légendes passent le même recoupement que la voix."""
    textes = ["Le musée George Lucas ouvre à Los Angeles. Il a coûté un milliard de dollars. Il compte 100 000 objets.",
              "À Los Angeles, le musée de George Lucas ouvre ses portes après un chantier d'un milliard de dollars."]
    d = {'titre_tiktok': 'Un musée Star Wars ? On y va !',
         'legende_tiktok': "Le musée George Lucas a ouvert ses portes à Los Angeles ! 🤩 100 000 objets de cinéma t'attendent. Envoie ça à un fan de Star Wars ! 🚀 Réponds en commentaire 👇",
         'legende_instagram': "✨ Un musée Star Wars à Los Angeles ! ✨\n🌌 100 000 objets de cinéma à découvrir.\n🚀 Envoie ça à un fan de Star Wars ! Et toi, connais tu ce musée ?",
         'phrases': [{'dit': "L'info du jour : à Los Angeles, un musée Star Wars ouvre ses portes."}]}
    Vd.legendes_recoupees(d, textes)
    for c in ('titre_tiktok', 'legende_tiktok', 'legende_instagram'):
        assert '100' not in d[c], (c, d[c])
    assert 'Los Angeles' in d['legende_tiktok'] and 'Réponds en commentaire' in d['legende_tiktok']
    assert 'connais tu ce musée' in d['legende_instagram']


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    rates = 0
    for n, f in tests:
        try:
            f()
            print('ok', n)
        except Exception as x:
            rates += 1
            print('ÉCHEC', n, type(x).__name__, str(x)[:300])
    print(len(tests) - rates, 'tests passés sur', len(tests))
    sys.exit(1 if rates else 0)
