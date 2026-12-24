"""Fondateur, 08/12/2026 : « utiliser le modèle Cloudflare Gemma 3 à la place de la clé free tier ». La chaîne n'appelle plus que Workers AI
(jamais l'API Gemini, que l'app utilise en temps réel), compte ses Neurons et s'arrête d'elle même à son plafond du jour.
Cloudflare est simulé : aucun appel réseau. Lancer : python3 -I tests/test_ia.py"""
import io, json, os, sys, tempfile, urllib.error
os.environ['FLIT_ETAT'] = tempfile.mkdtemp()
os.environ['CLOUDFLARE_ACCOUNT_ID'] = 'compte-essai'
os.environ['CLOUDFLARE_AI_TOKEN'] = 'jeton-essai'
os.environ.pop('FLIT_CF_MODELES', None)
os.environ.pop('FLIT_CF_MODELES_IMAGES', None)
os.environ.pop('FLIT_CF_NEURONES_JOUR', None)
RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RACINE, 'chaine'))
import commun as C

C.INTERVALLE = 0
C.time.sleep = lambda s: None
DEMANDES = []


class Reponse:
    def __init__(self, d):
        self.d = d

    def read(self):
        return json.dumps(self.d).encode()


def simuler(*reponses):
    """Chaque appel rend la réponse suivante : un dict (200) ou un code d'erreur HTTP (int, avec un corps facultatif)."""
    file = list(reponses)

    def urlopen(req, timeout=None):
        DEMANDES.append({'url': req.full_url, 'entetes': dict(req.header_items()), 'corps': json.loads(req.data)})
        r = file.pop(0)
        if isinstance(r, tuple):
            raise urllib.error.HTTPError(req.full_url, r[0], 'refus', {}, io.BytesIO(r[1].encode()))
        return Reponse(r)
    C.urllib.request.urlopen = urlopen


def remise_a_zero():
    DEMANDES.clear()
    C._ecartes.clear()
    C._sans_images[0] = False
    for f in ('neurones.json', 'quota.json'):  # quota.json (24/12/2026) : le quota épuisé d'un test ne vaut pas pour le suivant
        p = os.path.join(C.ETAT, f)
        if os.path.exists(p):
            os.remove(p)


def ok(texte, entree=1000, sortie=200):
    return {'success': True, 'result': {'response': texte, 'usage': {'prompt_tokens': entree, 'completion_tokens': sortie}}}


GEMMA_3 = '@cf/aisingapore/gemma-sea-lion-v4-27b-it'   # SEA-LION v4 : un Gemma 3 27B, le seul Gemma 3 ouvert au compte le 08/12
GEMMA_4 = '@cf/google/gemma-4-26b-a4b-it'


def test_gemma_3_sur_workers_ai_et_neurons_comptes():
    remise_a_zero()
    simuler(ok('Voici :\n```json\n{"a": 1, "b": [2,],}\n```'))
    assert C.ia('Donne un objet.') == {'a': 1, 'b': [2]}
    d = DEMANDES[0]
    assert d['url'] == 'https://api.cloudflare.com/client/v4/accounts/compte-essai/ai/run/' + GEMMA_3
    assert d['entetes']['Authorization'] == 'Bearer jeton-essai'
    assert d['corps']['max_tokens'] == 4096 and d['corps']['messages'][0]['role'] == 'user'
    assert abs(C.neurones_du_jour() - (1000 * 31876 + 200 * 50488) / 1e6) < 0.02


def test_les_neurons_rendus_par_cloudflare_font_foi():
    remise_a_zero()
    r = ok('{"v": 1}')
    r['result']['usage']['neurons'] = 7.285
    simuler(r)
    C.ia('x')
    assert abs(C.neurones_du_jour() - 7.285) < 0.01


def test_un_modele_ferme_au_compte_passe_au_suivant_sans_accuser_le_jeton():
    """Essai réel du 08/12 : 403, code 5018, « This account is not allowed to access @cf/google/gemma-3-12b-it »."""
    remise_a_zero()
    simuler((403, '{"errors":[{"message":"AiError: Ai: This account is not allowed to access ' + GEMMA_3 + '.","code":5018}],"success":false}'),
            ok('{"v": 5}'))
    assert C.ia('x') == {'v': 5}
    assert DEMANDES[1]['url'].endswith('/ai/run/' + GEMMA_4)


def test_les_images_vont_a_un_modele_qui_les_lit_sans_sa_reflexion():
    """Gemma 3 (SEA-LION) refuse les images sur Workers AI ; Gemma 4 les lit, et sans « enable_thinking » il répond en 2 s au lieu de
    dépenser tous ses jetons à réfléchir (essai réel du 08/12 : contenu vide à 400 jetons)."""
    remise_a_zero()
    simuler(ok('{"garde": [1]}'))
    assert C.ia('Choisis.', images=[b'\xff\xd8jpeg']) == {'garde': [1]}
    d = DEMANDES[0]
    assert d['url'].endswith('/ai/run/' + GEMMA_4)
    assert d['corps']['chat_template_kwargs'] == {'enable_thinking': False}
    assert d['corps']['messages'][0]['content'][1]['type'] == 'image_url'


def test_la_reponse_forme_openai_est_lue_aussi():
    remise_a_zero()
    simuler({'result': {'choices': [{'message': {'content': '{"ok": true}'}}], 'usage': {'prompt_tokens': 10, 'completion_tokens': 5}}})
    assert C.ia('x') == {'ok': True}


def test_les_images_partent_en_data_url_puis_en_texte_si_refusees():
    remise_a_zero()
    simuler((400, 'image input not supported'), ok('{"garde": [0]}'))
    assert C.ia('Choisis une photo.', images=[b'\xff\xd8jpeg']) == {'garde': [0]}
    premier, second = DEMANDES
    morceaux = premier['corps']['messages'][0]['content']
    assert morceaux[0]['type'] == 'text' and morceaux[1]['image_url']['url'].startswith('data:image/jpeg;base64,')
    assert isinstance(second['corps']['messages'][0]['content'], str) and 'nom de chaque fichier' in second['corps']['messages'][0]['content']


def test_un_jeton_refuse_arrete_tout():
    remise_a_zero()
    simuler((401, 'Authentication error'))
    try:
        C.ia('x')
        assert False, 'aurait dû lever'
    except RuntimeError as e:
        assert 'CLOUDFLARE_AI_TOKEN' in str(e)
    assert len(DEMANDES) == 1


def test_le_plafond_du_jour_arrete_avant_l_appel():
    remise_a_zero()
    C._compter(C.NEURONES_JOUR - 1, '@cf/google/gemma-3-12b-it')
    simuler(ok('{}'))
    try:
        C.ia('x' * 3000)
        assert False, 'aurait dû lever'
    except RuntimeError as e:
        assert 'plafond' in str(e)
    assert DEMANDES == []


def test_les_neurons_epuises_chez_cloudflare_arretent_tout():
    remise_a_zero()
    simuler((429, 'You have used up your daily free allocation of 10,000 neurons'))
    try:
        C.ia('x')
        assert False, 'aurait dû lever'
    except RuntimeError as e:
        assert 'Neurons' in str(e)


def test_un_modele_retire_passe_au_suivant():
    remise_a_zero()
    simuler((404, 'No such model'), ok('{"v": 2}'))
    assert C.ia('x') == {'v': 2}
    assert DEMANDES[1]['url'].endswith('/ai/run/' + GEMMA_4)


def test_une_reponse_illisible_se_redemande_plus_sage():
    remise_a_zero()
    simuler(ok('je ne sais pas'), ok('{"v": 3}'))
    assert C.ia('x', temperature=0.6) == {'v': 3}
    assert DEMANDES[1]['corps']['temperature'] < DEMANDES[0]['corps']['temperature']


ARTICLE = ("Ariane 6 a décollé de Kourou lundi soir avec 4 satellites Galileo. C'est le 5e vol de la fusée européenne, qui a remplacé "
           "Ariane 5 en 2024. L'Agence spatiale européenne prévoit 8 lancements l'an prochain depuis la Guyane. ") * 3


def test_un_champ_rendu_en_liste_reste_du_texte():
    """Essai GitHub du 08/12 (SEA-LION) : un champ texte de la slide rendu en LISTE (« sources » : ["Le Monde", "France Info"]) faisait
    planter la rédaction trois fois de suite, et la vidéo du jeudi ne partait pas."""
    import actus as A
    remise_a_zero()
    histoires = [{'sujet': 'Ariane 6', 'rubrique': 'Espace', 'articles': [
        {'source': 'Le Monde', 'titre': 'Ariane 6 décolle', 'texte': ARTICLE, 'lien': 'https://exemple.fr/a'},
        {'source': 'France Info', 'titre': 'Cinquième vol pour Ariane 6', 'texte': ARTICLE, 'lien': 'https://exemple.fr/b'}]}]
    slide = {'histoire': 0, 'rubrique': ['Espace'],
             'phrase': 'Ariane 6 réussit son 5e vol depuis Kourou avec 4 satellites Galileo',
             'detail': ["Ariane 6 a décollé de Kourou lundi soir avec 4 satellites Galileo.",
                        "C'est le 5e vol de la fusée européenne, qui a remplacé Ariane 5 en 2024.",
                        "L'Agence spatiale européenne prévoit 8 lancements l'an prochain."],
             'sources': ['Le Monde', 'France Info'], 'images': ['Ariane 6'], 'organisations': ['Agence spatiale européenne']}
    simuler(ok(json.dumps({'actus': [slide]}, ensure_ascii=False)))
    a = A.rediger(histoires, garder=3, relire=False)
    assert len(a) == 1, a
    assert a[0]['sources'] == 'Sources : Le Monde, France Info', a[0]['sources']
    assert a[0]['detail'].startswith('Ariane 6 a décollé de Kourou') and "C'est le 5e vol" in a[0]['detail']
    assert a[0]['rubrique'] == 'ESPACE'
    assert C.sans_tirets(['peut‐être', 'demain']) == 'peut être demain' and C.sans_tirets(12) == '12'


def test_aucun_module_n_appelle_gemini():
    for dossier in ('chaine', 'gabarits'):
        for f in os.listdir(os.path.join(RACINE, dossier)):
            if f.endswith(('.py', '.mjs')) and f != 'gemini_tts.py':
                texte = open(os.path.join(RACINE, dossier, f)).read()
                assert 'generativelanguage' not in texte and 'FLIT_GEMINI' not in texte, f


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in tests:
        f()
    print(f'{len(tests)} tests passés')
