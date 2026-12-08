"""Fondateur, 08/12/2026 : « utiliser le modèle Cloudflare Gemma 3 à la place de la clé free tier ». La chaîne n'appelle plus que Workers AI
(jamais l'API Gemini, que l'app utilise en temps réel), compte ses Neurons et s'arrête d'elle même à son plafond du jour.
Cloudflare est simulé : aucun appel réseau. Lancer : python3 -I tests/test_ia.py"""
import io, json, os, sys, tempfile, urllib.error
os.environ['FLIT_ETAT'] = tempfile.mkdtemp()
os.environ['CLOUDFLARE_ACCOUNT_ID'] = 'compte-essai'
os.environ['CLOUDFLARE_AI_TOKEN'] = 'jeton-essai'
os.environ.pop('FLIT_CF_MODELES', None)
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
    for f in ('neurones.json',):
        p = os.path.join(C.ETAT, f)
        if os.path.exists(p):
            os.remove(p)


def ok(texte, entree=1000, sortie=200):
    return {'success': True, 'result': {'response': texte, 'usage': {'prompt_tokens': entree, 'completion_tokens': sortie}}}


def test_gemma_3_sur_workers_ai_et_neurons_comptes():
    remise_a_zero()
    simuler(ok('Voici :\n```json\n{"a": 1, "b": [2,],}\n```'))
    assert C.ia('Donne un objet.') == {'a': 1, 'b': [2]}
    d = DEMANDES[0]
    assert d['url'] == 'https://api.cloudflare.com/client/v4/accounts/compte-essai/ai/run/@cf/google/gemma-3-12b-it'
    assert d['entetes']['Authorization'] == 'Bearer jeton-essai'
    assert d['corps']['max_tokens'] == 4096 and d['corps']['messages'][0]['role'] == 'user'
    assert abs(C.neurones_du_jour() - (1000 * 31371 + 200 * 50560) / 1e6) < 0.02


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


def test_un_modele_retire_passe_au_gemma_3_suivant():
    remise_a_zero()
    simuler((404, 'No such model'), ok('{"v": 2}'))
    assert C.ia('x') == {'v': 2}
    assert DEMANDES[1]['url'].endswith('/ai/run/@cf/aisingapore/gemma-sea-lion-v4-27b-it')


def test_une_reponse_illisible_se_redemande_plus_sage():
    remise_a_zero()
    simuler(ok('je ne sais pas'), ok('{"v": 3}'))
    assert C.ia('x', temperature=0.6) == {'v': 3}
    assert DEMANDES[1]['corps']['temperature'] < DEMANDES[0]['corps']['temperature']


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
