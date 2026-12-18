"""Fondateur, 18/12/2026 : « donne les liens publiés ». Post for Me rend pour TikTok l'adresse du PROFIL (https://www.tiktok.com/@flitquiz1),
jamais celle du post : le rapport ne permettait pas d'ouvrir le carrousel ou la vidéo du jour. L'identifiant rendu (« p_pub_url~v2.7719… »
pour des photos, « v_pub_url~v2.7717… » pour une vidéo) donne l'adresse du post. Aucun appel au réseau. Lancer : python3 -I tests/test_bilan_liens.py"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'chaine'))
import bilan as B


def test_le_lien_tiktok_ouvre_le_post_pas_le_profil():
    assert B.lien({'id': 'p_pub_url~v2.7719589780098385959', 'url': 'https://www.tiktok.com/@flitquiz1'}) == \
        'https://www.tiktok.com/@flitquiz1/photo/7719589780098385959'
    assert B.lien({'id': 'v_pub_url~v2.7717808852410075175', 'url': 'https://www.tiktok.com/@flitquiz1'}) == \
        'https://www.tiktok.com/@flitquiz1/video/7717808852410075175'


def test_les_autres_liens_restent_tels_quels():
    assert B.lien({'id': '18030776633936379', 'url': 'https://www.instagram.com/p/DhFOYwmFTxL/'}) == 'https://www.instagram.com/p/DhFOYwmFTxL/'
    assert B.lien({'id': 'FlgOAekPB3o', 'url': 'https://www.youtube.com/watch?v=FlgOAekPB3o'}) == 'https://www.youtube.com/watch?v=FlgOAekPB3o'
    assert B.lien(None) == '' and B.lien({}) == ''


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in tests:
        f()
        print('ok', n)
    print(len(tests), 'tests passés')
