"""Les comptes à identifier (fondateur, 04/12/2026) : le compte OFFICIEL de l'organisation du sujet, mentionné dans la légende,
invité en collaborateur et identifié sur l'image (Instagram) ; mentionné seulement (TikTok).
Garde fou : un compte n'est retenu que s'il est CERTIFIÉ et que son nom correspond à l'organisation. Sinon personne n'est identifié :
une identification manquée ne coûte rien, une mauvaise identification se voit. Les comptes trouvés sont gardés dans etat/comptes.json."""
import concurrent.futures as cf, re, json, os
from commun import ETAT, RACINE, apify, log, normaliser

CACHE = os.path.join(ETAT, 'comptes.json')
# Jamais identifiés, quoi que propose le modèle : sponsors, banques, cartes, assurances, opérateurs (American Express le 05/12)
MARQUES = re.compile(r"american express|amex|visa|mastercard|banque|bank|bnp|crédit|credit|société générale|caisse d|assurance|axa|allianz|"
                     r"orange|sfr|bouygues|free mobile|coca|pepsi|red bull|mcdonald|amazon|uber|airbnb|booking|sponsor|partenaire", re.I)
CONNUS = {  # vérifiés à la main le 04/12/2026 (certifiés, bon nom)
    'afmtelethon': {'instagram': 'telethon_france', 'tiktok': 'telethon_france'},
    'telethon': {'instagram': 'telethon_france', 'tiktok': 'telethon_france'},
    'inrap': {'instagram': 'inrap'},
    'cnes': {'instagram': 'cnes_france'},
    'francetelevisions': {'instagram': 'francetelevisions'},
}


def _cache():
    c = dict(CONNUS)
    if os.path.exists(CACHE):
        c.update(json.load(open(CACHE)))
    return c


def _correspond(org, nom, pseudo):
    o, n, p = normaliser(org), normaliser(nom), normaliser(pseudo)
    return bool(o) and len(o) >= 3 and (n == o or p == o or (n.startswith(o) and len(n) - len(o) <= 6) or p in (o + 'france', o + 'officiel', o + 'fr'))


def trouver(organisations):
    """{organisation: {'instagram': pseudo?, 'tiktok': pseudo?}} pour les organisations dont le compte officiel est sûr."""
    cache, nouveaux, sortie = _cache(), {}, {}
    a_chercher = []
    for org in organisations:
        if MARQUES.search(org):
            log('compte écarté (marque ou sponsor) :', org)
            continue
        k = normaliser(org)
        if k in cache:
            if cache[k]:
                sortie[org] = cache[k]
        elif k and org not in a_chercher:
            a_chercher.append(org)
    # L'acteur refuse toute ponctuation dans la recherche (« Musée d'Orsay » : 400) ; « Musée Orsay » trouve @museeorsay
    termes = {org: re.sub(r'\s+', ' ', re.sub(r'[!?.,:;\-+=*&%$#@/\\~^|<>()\[\]{}"\'`’]', ' ', org)).strip() for org in a_chercher}
    a_chercher = [o for o in a_chercher if termes[o]][:6]
    if a_chercher:
        # UNE recherche par nom, en parallèle : un nom sans compte Instagram fait réessayer l'acteur jusqu'à expirer, et une recherche
        # groupée perdait alors TOUS les noms (journal Apify du 04/12 : « Atelier Simon Marq », « British Summer Time »)
        with cf.ThreadPoolExecutor(6) as ex:
            par_org = dict(zip(a_chercher, ex.map(lambda o: apify('apify/instagram-search-scraper', {'search': termes[o], 'searchType': 'user',
                                                                                                     'searchLimit': 5}, delai=110, essais=1), a_chercher)))
        for org in a_chercher:
            res = par_org[org]
            if res is None:  # panne ou nom introuvable : rien n'est retenu en cache, on recherchera au prochain sujet
                log('compte officiel', org, '→ recherche sans réponse')
                continue
            bons = [r for r in res if r.get('verified') and not r.get('private')
                    and _correspond(org, r.get('fullName', ''), r.get('username', ''))]
            bons.sort(key=lambda r: -(r.get('followersCount') or 0))
            trouve = {'instagram': bons[0]['username']} if bons else {}
            if trouve:
                tk = apify('xmolodtsov/tiktok-search-scraper', {'keywords': [termes[org]], 'location': 'FR', 'maxItems': 20}) or []
                for v in tk:
                    pseudo = v.get('channel', {}).get('username') if isinstance(v.get('channel'), dict) else v.get('channel.username')
                    nom = v.get('channel', {}).get('name') if isinstance(v.get('channel'), dict) else v.get('channel.name')
                    certifie = v.get('channel', {}).get('verified') if isinstance(v.get('channel'), dict) else v.get('channel.verified')
                    if certifie and pseudo and (_correspond(org, nom or '', pseudo) or pseudo == trouve['instagram']):
                        trouve['tiktok'] = pseudo
                        break
            nouveaux[normaliser(org)] = trouve
            if trouve:
                sortie[org] = trouve
            log('compte officiel', org, '→', trouve or 'aucun compte certifié sûr')
        tout = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
        tout.update(nouveaux)
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        json.dump(tout, open(CACHE, 'w'), ensure_ascii=False, indent=1)
    return sortie


def mentions(trouves, reseau):
    """« Inrap (@inrap) » pour la ligne des sources, et la liste des pseudos (sans @)."""
    pseudos = []
    for org, c in trouves.items():
        if c.get(reseau) and c[reseau] not in pseudos:
            pseudos.append(c[reseau])
    return pseudos[:3]


def hashtags_tendance(mot):
    """Les hashtags les plus portés cette semaine sur TikTok France pour le mot du sujet (Apify), proposés à la légende."""
    res = apify('xmolodtsov/tiktok-search-scraper', {'keywords': [mot], 'location': 'FR', 'maxItems': 30}) or []
    compte = {}
    for v in res:
        for h in v.get('hashtags') or []:
            if h:
                h = '#' + normaliser(h)
                compte[h] = compte.get(h, 0) + 1
    return [h for h, _ in sorted(compte.items(), key=lambda x: -x[1]) if len(h) > 2][:10]
