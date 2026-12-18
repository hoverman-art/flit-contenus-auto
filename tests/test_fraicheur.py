"""Vidéo du 18/12/2026 : « L'info du jour : à Los Angeles, un musée Star Wars ouvre ses portes. » Le musée Lucas a ouvert le 22/09/2026.
L'article de franceinfo (publié le 20/09, `article:published_time`) était revenu dans un flux avec une date du jour : le tri sur 72 heures
ne lit que la date du FLUX. Désormais la date de la PAGE fait foi : un article publié il y a plus de 7 jours sort de l'histoire, et une
histoire qui n'a plus deux sources fraîches n'est plus une actu du jour. Aucun appel au réseau. Lancer : python3 -I tests/test_fraicheur.py"""
import datetime, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'chaine'))
import actus as A

MAINTENANT = datetime.datetime.now(datetime.timezone.utc)
CORPS = '<p>' + 'Le musée de George Lucas ouvre enfin ses portes à Los Angeles, dans Exposition Park, avec des trésors de Star Wars. ' * 6 + '</p>'


def page(quand, forme='meta'):
    iso = quand.isoformat()
    tete = (f'<meta property="article:published_time" content="{iso}">' if forme == 'meta'
            else f'<script type="application/ld+json">{{"@type":"NewsArticle","datePublished":"{iso}"}}</script>')
    return f'<html><head>{tete}</head><body>{CORPS}</body></html>'.encode()


def test_la_date_de_la_page_se_lit():
    q = datetime.datetime(2026, 9, 20, 6, 0, 4, tzinfo=datetime.timezone(datetime.timedelta(hours=2)))
    assert A.date_de_page(page(q).decode()) == q
    assert A.date_de_page(page(q, 'jsonld').decode()) == q
    assert A.date_de_page('<html><p>rien</p></html>') is None


def test_un_article_vieux_de_trois_mois_ne_fait_pas_l_info_du_jour():
    pages = {'https://franceinfo.fr/lucas': page(MAINTENANT - datetime.timedelta(days=89)),
             'https://allocine.fr/lucas': page(MAINTENANT - datetime.timedelta(hours=20)),
             'https://lemonde.fr/proust': page(MAINTENANT - datetime.timedelta(hours=30), 'jsonld'),
             'https://20minutes.fr/proust': page(MAINTENANT - datetime.timedelta(hours=10))}
    A.http = lambda url, **k: pages[url]
    hs = [{'sujet': 'George Lucas Museum', 'articles': [{'source': 'franceinfo', 'titre': 'Lucas ouvre son musée', 'resume': '', 'lien': 'https://franceinfo.fr/lucas'},
                                                       {'source': 'AlloCiné', 'titre': 'Le musée Lucas', 'resume': '', 'lien': 'https://allocine.fr/lucas'}]},
          {'sujet': 'Proust', 'articles': [{'source': 'Le Monde', 'titre': 'La BNF et Proust', 'resume': '', 'lien': 'https://lemonde.fr/proust'},
                                           {'source': '20 Minutes', 'titre': 'Proust à la BNF', 'resume': '', 'lien': 'https://20minutes.fr/proust'}]}]
    gardees = A.enrichir(hs)
    assert [h['sujet'] for h in gardees] == ['Proust'], [h['sujet'] for h in gardees]


if __name__ == '__main__':
    tests = [(n, f) for n, f in sorted(globals().items()) if n.startswith('test_')]
    for n, f in tests:
        f()
        print('ok', n)
    print(len(tests), 'tests passés')
