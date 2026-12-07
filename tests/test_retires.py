"""Un post retiré de Post for Me à la main (fondateur, 07/12/2026 : le fait insolite « Glory Hole ») n'existe plus pour la chaîne :
le bilan ne le cherche plus (il aurait tenté de « réparer » un post supprimé) et le fait insolite du jour peut être refait.
Lancer : python3 -I tests/test_retires.py"""
import json, os, sys, tempfile
DOSSIER = tempfile.mkdtemp()
os.environ['FLIT_ETAT'] = DOSSIER
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'chaine'))
import commun as C

json.dump(['sp_qokP6m0eH5F1KyLMoq6j', 'sp_qLG2EHJ4UDexO6DdXTNTp'], open(os.path.join(DOSSIER, 'retires.json'), 'w'))


def test_un_post_retire_n_existe_plus():
    assert C.en_ligne('sp_qokP6m0eH5F1KyLMoq6j') is None
    assert C.en_ligne('sp_qLG2EHJ4UDexO6DdXTNTp') is None


def test_les_autres_posts_restent():
    assert C.en_ligne('sp_oWPsHtyPuHRD9EsQBcfVN') == 'sp_oWPsHtyPuHRD9EsQBcfVN'
    assert C.en_ligne('essai') == 'essai'
    assert C.en_ligne(None) is None


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in tests:
        f()
    print(f'{len(tests)} tests passés')
