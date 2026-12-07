"""Aucun sujet sensible, en code (fondateur, 07/12/2026 : « pas de sujet sensible autorisé, Glory Hole est trop explicite, c'est une
erreur »). Le fait insolite du 07/12 parlait du déversoir du lac Berryessa, nommé « Glory Hole » : un nom propre, vrai, que le modèle n'a
pas vu comme un double sens. Lancer : python3 -I tests/test_sensible.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'chaine'))
import commun as C

# la légende TikTok programmée pour 22 h 19 le 07/12, retirée de Post for Me le jour même
LEGENDE_DU_07_12 = ("Le lac Berryessa en Californie abrite un déversoir spectaculaire nommé Glory Hole. Ce système d'évacuation forme un "
                    "entonnoir vertical de plus de 60 mètres de profondeur pour réguler les crues.")


def test_le_glory_hole_est_refuse():
    assert C.sensible(LEGENDE_DU_07_12)
    assert C.refuse(LEGENDE_DU_07_12)  # le choix des faits et des actus l'écarte aussi
    assert C.sensible('le déversoir Gloryhole du barrage')


def test_les_mots_explicites_sont_refuses():
    for t in ('une sculpture érotique', 'le musée du sexe', 'une ancienne maison close', 'un club de strip tease',
              'un rituel de fertilité phallique', 'une plage nudiste', 'le village autrichien de Fucking', 'la ville de Dildo',
              'une affaire de drogue', 'il s’est suicidé', 'un film pornographique', 'la prostitution au Moyen Âge'):
        assert C.sensible(t), t


def test_les_mots_voisins_ne_sont_pas_refuses():
    for t in ('au sein de l’équipe de France', 'le sextant de La Pérouse', 'le comté d’Essex', 'la nudibranche des côtes bretonnes',
              'l’héroïne du roman de Flaubert', 'le baiser de Rodin', 'une droguerie de quartier', 'le violon de Paganini',
              'la violette de Toulouse', 'le relais féminin de biathlon', 'un sexagénaire', 'le sextuor de Brahms'):
        assert not C.sensible(t), t


def test_aucune_legende_sensible_ne_part_meme_en_essai():
    os.environ['FLIT_PUBLIER'] = 'non'
    try:
        C.pfm_publier('compte', [], LEGENDE_DU_07_12, {}, None)
    except RuntimeError as x:
        assert 'sensible' in str(x)
    else:
        raise AssertionError('une légende sensible est partie vers Post for Me')
    assert C.pfm_publier('compte', [], 'Le relais féminin de biathlon gagne à Hochfilzen.', {}, None) == 'essai'


def test_la_garde_regarde_aussi_le_titre_tiktok():
    os.environ['FLIT_PUBLIER'] = 'non'
    try:
        C.pfm_publier('compte', [], 'Un lac de Californie.', {'tiktok_business': {'title': 'Le Glory Hole du lac Berryessa'}}, None)
    except RuntimeError:
        pass
    else:
        raise AssertionError('un titre TikTok sensible est passé')


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in tests:
        f()
    print(f'{len(tests)} tests passés')
