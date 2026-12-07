"""La vidéo du soir (fondateur, 05/12/2026) : « les vidéos ne doivent parler QUE des événements culturels liés à Flit ».
L'événement que l'app met en avant (l'événement du jour de la modale, `GET /v1/events/current`), sinon un événement du globe en cours
(« Aussi en ce moment », `GET /v1/web/globe/evenements`), présenté en vidéo : ce que c'est, où, quand, d'où il vient.
Sources : les articles que le serveur cite pour l'événement, et l'article Wikipédia (français, et anglais pour recouper les nombres).
Un événement déjà présenté dans une vidéo ne revient pas (`etat/evenements_video.json`).
Usage : python3 chaine/evenement.py   (FLIT_PUBLIER=non pour un essai)"""
import concurrent.futures as cf, json, os, re, sys, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import actus as A, insolite as N, performance as P, video as Vd
from commun import ETAT, aujourdhui, en_service, etape, etat_lire, http_json, log, normaliser, oublier

SITE = 'https://flitnco.com/api'
DEJA = os.path.join(ETAT, 'evenements_video.json')
VIDES = {'de', 'du', 'des', 'la', 'le', 'les', 'à', 'a', 'au', 'aux', 'et', 'en', 'sur', 'pour', 'un', 'une', 'd', 'l', 'exposition', 'festival'}

CONSIGNES = """Tu es le rédacteur en chef de Flit, un compte TikTok et Instagram de culture. Chaque soir, Flit présente en vidéo un ÉVÉNEMENT
CULTUREL du moment que l'application Flit met en avant (fête, festival, exposition, tradition, rendez vous) : ce que c'est, où et quand
il a lieu, d'où il vient, ce qu'on y découvre, un fait étonnant de son histoire. Le spectateur doit APPRENDRE quelque chose et avoir
envie d'en savoir plus. Ton positif et chaleureux, jamais publicitaire (pas de prix, pas de « réservez »).
Style : français correct, avec tous les accents. Jamais de question à inversion qui demande un trait d'union (« connais-tu ») : écris
« Tu connais… ? ». Aucun jugement ni superlatif que les textes ne donnent pas. Une reformulation ne change jamais le sens d'un fait."""

SERIE = dict(Vd.ACTU, etiquette='EN CE MOMENT', consignes=CONSIGNES,
             consigne="le texte d'une vidéo verticale de 25 à 40 secondes, lue par une voix d'homme vive et chaleureuse, qui présente "
                      "l'ÉVÉNEMENT CULTUREL ci dessous, celui que Flit met en avant en ce moment. Le spectateur doit APPRENDRE : après "
                      "l'accroche, AU MOINS TROIS faits différents tirés des textes (son origine et sa date, un personnage ou un lieu, une "
                      "tradition, un chiffre, ce qu'on y découvre). Les dates de cette édition se disent UNE seule fois. Aucun adjectif "
                      "creux (magique, superbe, incroyable, célèbre).",
             accroche="l'accroche : l'événement, où et quand, dit pour donner envie",
             jeu='et joue seul ou en soirée quiz sur la télé')  # l'app : « Jouer seul », « Soirée quiz sur la télé » (on y choisit ses sujets)


def deja():
    return set(json.load(open(DEJA))) if os.path.exists(DEJA) else set()


def _jour(t):
    return str(t or '')[:10]


def evenements():
    """Les événements culturels de Flit en cours aujourd'hui, l'événement du jour de l'app en premier."""
    sortie = []
    cle = os.environ.get('FLIT_API_KEY')
    if cle:
        try:
            e = (http_json(SITE + '/v1/events/current?latest=1', entetes={'X-API-Key': cle, 'Accept': 'application/json'}, delai=40)
                 .get('event'))
            if e:
                sortie.append({'id': str(e['id']).split(':')[0], 'globe': e.get('globeId'), 'titre': e['title'], 'resume': e.get('message') or '',
                               'debut': _jour(e.get('startsAt')), 'fin': _jour(e.get('endsAt')), 'ville': None, 'du_jour': True,
                               'sources': [{'titre': '', 'url': u} for u in e.get('sources') or [] if isinstance(u, str)]})
        except Exception as x:
            log('événement du jour illisible :', type(x).__name__)
    else:  # la clé de l'app ne va pas dans le dépôt public : l'événement du jour est aussi dans la liste du globe, en tête
        log('événements du globe de Flit (sans clé d’API)')
    try:
        globe = http_json(SITE + '/v1/web/globe/evenements', entetes={'Accept': 'application/json'}, delai=40).get('evenements') or []
    except Exception as x:
        log('événements du globe illisibles :', type(x).__name__)
        globe = []
    for g in globe:
        s = {'id': 'globe-' + g['id'], 'globe': g['id'], 'titre': g['titre'], 'resume': g.get('resume') or '', 'debut': _jour(g.get('debut')),
             'fin': _jour(g.get('fin')), 'ville': g.get('ville'), 'du_jour': False,
             'sources': [x if isinstance(x, dict) else {'titre': '', 'url': x} for x in g.get('sources') or []]}
        double = next((x for x in sortie if x.get('globe') == g['id']), None)
        if double:  # le double du globe de l'événement du jour : ses articles s'ajoutent à ceux de l'événement
            double['sources'] += s['sources']
            double['ville'] = double['ville'] or s['ville']
            continue
        sortie.append(s)
    j = aujourdhui().isoformat()
    vus = deja()
    return [e for e in sortie if e['debut'] <= j <= e['fin'] and e['id'] not in vus and (e.get('globe') or '') not in vus
            and 'titre:' + normaliser(e['titre']) not in vus]  # un identifiant régénéré par le serveur ne fait pas revenir l'événement


def wikipedia(e):
    """L'article Wikipédia de l'événement, s'il en a un : le titre doit partager un mot distinctif avec celui de l'événement."""
    mots = {normaliser(w) for w in re.findall(r"[A-Za-zÀ-ÿ]{3,}", e['titre'])} - {normaliser(w) for w in VIDES} - {normaliser(e.get('ville') or '')}
    d = N.wiki(action='query', list='search', srsearch=e['titre'], srlimit=3)
    for r in (d.get('query') or {}).get('search') or []:
        if mots & {normaliser(w) for w in re.findall(r"[A-Za-zÀ-ÿ]{3,}", r['title'])}:
            texte, titre = N.article(r['title'], e['titre'] + ' ' + e['resume'])
            if len(texte) > 400:
                return texte, titre
    return None, None


def histoire(e):
    """L'événement mis au format d'une histoire du carrousel : ses articles (lus), Wikipédia en français et en anglais."""
    liens = [s for s in e['sources'] if (s.get('url') or '').startswith('http')][:6]
    with cf.ThreadPoolExecutor(6) as ex:
        textes = list(ex.map(lambda s: A.lire_article(s['url']), liens))
    articles = []
    for s, t in zip(liens, textes):
        if len(t) > 400:
            source = re.sub(r'^www\.', '', urllib.parse.urlparse(s['url']).netloc)
            articles.append({'source': source, 'titre': s.get('titre') or e['titre'], 'texte': t[:6000], 'lien': s['url']})
    fr, titre_fr = wikipedia(e)
    if fr:
        lien = 'https://fr.wikipedia.org/wiki/' + urllib.parse.quote(titre_fr.replace(' ', '_'))
        articles.append({'source': 'Wikipédia', 'titre': titre_fr, 'texte': fr, 'lien': lien})
        try:
            en, titre_en = N.anglais(titre_fr, e['titre'] + '\n' + fr)
        except Exception:
            en = None
        if en and len(en) > 300:
            articles.append({'source': 'Wikipedia (anglais)', 'titre': titre_en, 'texte': en,
                             'lien': 'https://en.wikipedia.org/wiki/' + urllib.parse.quote(titre_en.replace(' ', '_'))})
    # La fiche de l'événement dans Flit (dates, lieu) : c'est ce que le spectateur retrouvera dans l'app
    articles.append({'source': 'Flit, En ce moment', 'titre': e['titre'],
                     'texte': f"{e['titre']}. {e['resume']} Du {e['debut']} au {e['fin']}{', à ' + e['ville'] if e.get('ville') else ''}.",
                     'lien': 'https://flitnco.com'})
    sources = {a['source'] for a in articles if a['source'] != 'Flit, En ce moment'}
    log('événement', e['titre'], ':', len(articles), 'textes', sorted(sources))
    if len(sources) < 2:
        return None
    return {'id': e['id'], 'sujet': e['titre'], 'rubrique': 'en ce moment', 'articles': articles}


def actus_du_soir():
    for e in P.proches(evenements(), P.concept_du_jour())[:5]:
        h = histoire(e)
        if not h:
            log('événement écarté (moins de deux sources lisibles) :', e['titre'])
            continue
        # pas de relecture ici : ce résumé ne sert qu'à écrire la vidéo, dont le texte final est relu contre les articles (video.produire) ;
        # la relire deux fois écartait tous les événements (essai du 06/12)
        actus = A.rediger([h], garder=1, consignes=CONSIGNES, refus=False, relire=False)
        if actus:
            a = actus[0]
            a['id'], a['globe'], a['titre_evenement'], a['ville'] = e['id'], e.get('globe'), e['titre'], e.get('ville')
            # les sources citées sont les articles lus, jamais la fiche Flit (qui n'est pas une source)
            a['sources'] = 'Sources : ' + ', '.join(dict.fromkeys(x['source'] for x in h['articles'] if x['source'] != 'Flit, En ce moment'))
            a['rubrique'] = 'EN CE MOMENT'
            return actus
        log('événement écarté à la rédaction :', e['titre'])
    raise RuntimeError('aucun événement culturel de Flit présentable aujourd’hui : pas de vidéo')


def main():
    if not en_service():
        return
    e = etat_lire()
    if e.get('video', {}).get('instagram') not in (None, 'essai') and os.environ.get('FLIT_PUBLIER', 'oui') == 'oui':
        log('vidéo déjà publiée aujourd’hui :', e['video']); return
    actus = etape('video_evenement', actus_du_soir)
    pub = Vd.produire(actus, SERIE)
    if pub.get('instagram') not in (None, 'essai'):
        os.makedirs(os.path.dirname(DEJA), exist_ok=True)
        cles = {x for x in (actus[0].get('id'), actus[0].get('globe')) if x} | {'titre:' + normaliser(actus[0].get('titre_evenement') or actus[0].get('sujet') or '')}
        json.dump(sorted(deja() | cles), open(DEJA, 'w'), ensure_ascii=False, indent=1)
        P.noter_suite('vidéo', actus[0].get('titre_evenement') or actus[0].get('sujet') or '')


if __name__ == '__main__':
    main()
