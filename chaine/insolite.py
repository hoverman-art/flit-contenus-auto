"""Le fait insolite du soir (fondateur, 05/12/2026 : « des variantes avec des faits insolites, #faitinsolite, comme chronosoff », pour les
vidéos et les carrousels), publié à 22 h 19 sur TikTok ET Instagram. Un jour une vidéo (une anecdote racontée, voix Aoede), le lendemain
un carrousel de faits insolites.
Les faits viennent des anecdotes « Le saviez-vous ? » de Wikipédia : proposées, discutées et sourcées par la communauté avant de passer en
page d'accueil. Chaque fait est relu contre l'article Wikipédia qui l'explique ; un nombre doit figurer dans deux des trois textes (l'anecdote, l'article
français, l'article anglais, écrit par d'autres auteurs).
Usage : python3 chaine/insolite.py   (FLIT_PUBLIER=non pour un essai ; FLIT_FORMAT=video ou carrousel pour forcer le format)"""
import json, os, random, re, sys, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import actus as A, carrousel as K, video as Vd
from commun import (DEBUT, ETAT, aujourdhui, cle_jour, date_longue, en_service, etape, etat_ecrire, etat_lire, gemini, http_json, log, nombres,
                    normaliser, noms_propres, oublier, sujets_publies)

API = 'https://fr.wikipedia.org/w/api.php'
PAGES = ["Wikipédia:Le saviez-vous ?/Anecdotes sur l'accueil", 'Wikipédia:Le saviez-vous ?/Archives/2025', 'Wikipédia:Le saviez-vous ?/Archives/2024']
HEURE = (22, 19)                                  # fondateur, 05/12/2026 : un fait insolite par jour à 22 h 19
CRENEAUX_TK = [(22, 19), (22, 49), (23, 19)]
DEJA = os.path.join(ETAT, 'insolites.json')       # identifiants des anecdotes déjà publiées
TAGS = ('#faitinsolite', '#lesaviezvous')

CONSIGNES = """Tu es le rédacteur en chef de Flit, un compte TikTok et Instagram qui publie chaque soir « le fait insolite du jour », dans
l'esprit du compte chronosoff : une histoire VRAIE et surprenante, racontée simplement, qui fait dire « je ne savais pas ». Le lecteur doit
APPRENDRE quelque chose (histoire, sciences, nature, animaux, art, patrimoine, sport, langue, espace) et finir de bonne humeur.
Refuse : politique, drame, mort violente, guerre, crime, maladie, religion, sexe, sujet triste ou cruel.
Style : français correct, avec tous les accents. Jamais de question à inversion qui demande un trait d'union (« connais-tu ») : écris
« Tu connais… ? ». Aucun jugement ni superlatif que les textes ne donnent pas. Une reformulation ne change jamais le sens d'un fait."""

VIDEO = {
    'cle': 'insolite', 'prefixe': 'insolite_video', 'voix': 'Aoede', 'vitesse': 1.0, 'etiquette': 'FAIT INSOLITE', 'creneaux_tk': CRENEAUX_TK,
    'heure_ig': HEURE, 'consignes': CONSIGNES, 'tags': list(TAGS),
    'consigne': "le texte d'une vidéo verticale de 35 à 50 secondes, lue par une voix de femme vive et chaleureuse, qui RACONTE comme une petite "
                "histoire UN des faits insolites ci dessous (à la manière de chronosoff) : choisis le plus surprenant pour le grand public.",
    'longueur': "7 à 9 phrases parlées, 520 à 760 caractères en tout",
    'accroche': "une accroche surprenante qui pose le fait insolite et donne envie d'écouter la suite",
    'bornes': (6, 11, 430, 880),
}

LIGNE = re.compile(r"^\*\s*<!--@ID_(\d+)-->(.*)$")


def _modele(m):
    parts = m.group(1).split('|')
    nom = parts[0].strip().lower()
    args = [p.strip() for p in parts[1:] if '=' not in p]
    if nom in ('s', 'siècle', 'sp', 's-'):
        return f'{args[0]}e siècle' if args else ''
    if nom in ('lang', 'langue', 'lien') and args:
        return args[-1]
    if not args:
        return parts[0].strip()  # {{Napoléon Ier}}
    return ' '.join(args)        # {{nobr|147 heures}}, {{Unité|2|km}}


def nettoyer(brut):
    """Le texte lisible d'une anecdote en wikicode, son article principal (le lien en gras) et l'image qui l'accompagne."""
    fichier = re.search(r'\[\[(?:Fichier|File|Image):([^|\]]+)', brut)
    w = re.sub(r'<!--.*?-->', '', brut)
    w = re.sub(r'\[\[(?:Fichier|File|Image):(?:[^\[\]]|\[\[[^\]]*\]\])*\]\]', '', w)
    for _ in range(3):
        w = re.sub(r'\{\{([^{}]*)\}\}', _modele, w)
    principal = re.search(r"'''\s*\[\[([^|\]#]+)", w)
    w = re.sub(r"\s*''\([^)]{0,40}\)''", '', w)            # « (photo) », « (illustration) »
    w = re.sub(r'\[\[[^|\]]*\|([^\]]*)\]\]', r'\1', w)
    w = re.sub(r'\[\[([^\]]*)\]\]', r'\1', w)
    w = re.sub(r'<[^>]+>', '', w).replace("'''", '').replace("''", '')
    w = re.sub(r'\s+', ' ', w).strip()
    return w, (principal.group(1).strip() if principal else None), (fichier.group(1).strip() if fichier else None)


def wiki(**p):
    p.update(format='json', formatversion=2)
    return http_json(API + '?' + urllib.parse.urlencode(p), delai=60)


def anecdotes():
    vus, sortie = set(), []
    for page in PAGES:
        try:
            texte = wiki(action='parse', page=page, prop='wikitext')['parse']['wikitext']
        except Exception as e:
            log('anecdotes illisibles :', page, type(e).__name__)
            continue
        for l in texte.splitlines():
            m = LIGNE.match(l.strip())
            if not m or m.group(1) in vus:
                continue
            t, article, fichier = nettoyer(m.group(2))
            if article and 60 <= len(t) <= 400:
                vus.add(m.group(1))
                sortie.append({'id': m.group(1), 'texte': t, 'article': article, 'fichier': fichier})
    log(len(sortie), 'anecdotes « Le saviez-vous ? » lues')
    return sortie


def article(titre, anecdote, maxi=3400):  # 3 400 : la rédaction et la relecture lisent 3 500 caractères par texte
    """Le texte de l'article Wikipédia, réduit aux paragraphes qui parlent le plus de l'anecdote (le fait est souvent loin de l'intro)."""
    d = wiki(action='query', prop='extracts', explaintext=1, redirects=1, titles=titre)
    pages = d.get('query', {}).get('pages') or [{}]
    texte = pages[0].get('extract') or ''
    mots = {normaliser(w) for w in re.findall(r'[A-Za-zÀ-ÿ]{5,}', anecdote)}
    paras = [p for p in texte.split('\n') if len(p) > 80]
    if sum(len(p) for p in paras) <= maxi:
        return '\n'.join(paras), pages[0].get('title') or titre
    note = sorted(range(len(paras)), key=lambda i: -len(mots & {normaliser(w) for w in re.findall(r'[A-Za-zÀ-ÿ]{5,}', paras[i])}))
    garde, total = set([0]), len(paras[0]) if paras else 0
    for i in note:
        if total + len(paras[i]) > maxi:
            continue
        garde.add(i); total += len(paras[i])
    return '\n'.join(paras[i] for i in sorted(garde)), pages[0].get('title') or titre


def anglais(titre_fr, reference, maxi=3400):
    """L'article de Wikipédia en anglais sur le même sujet : écrit par d'autres auteurs, c'est la seconde source des nombres.
    Réduit aux paragraphes qui partagent le plus de nombres et de noms propres avec `reference` (l'anecdote et l'article français)."""
    d = wiki(action='query', prop='langlinks', lllang='en', redirects=1, titles=titre_fr)
    liens = ((d.get('query', {}).get('pages') or [{}])[0].get('langlinks') or [])
    if not liens:
        return None, None
    titre = liens[0].get('title')
    e = http_json('https://en.wikipedia.org/w/api.php?' + urllib.parse.urlencode(
        {'action': 'query', 'prop': 'extracts', 'explaintext': 1, 'redirects': 1, 'titles': titre, 'format': 'json', 'formatversion': 2}), delai=60)
    texte = ((e.get('query', {}).get('pages') or [{}])[0].get('extract') or '')
    texte = re.sub(r'(?<=\d),(?=\d{3}\b)', '', texte)  # « 1,600 » en anglais est 1600, pas 1,6
    paras = [x for x in texte.split('\n') if len(x) > 80]
    if not paras:
        return None, None
    cles = set(nombres(reference)) | {normaliser(w) for w in noms_propres(reference)}
    def score(x):
        return len(cles & (set(nombres(x)) | {normaliser(w) for w in noms_propres(x)}))
    garde, total = [0], len(paras[0])
    for i in sorted(range(1, len(paras)), key=lambda i: -score(paras[i])):
        if score(paras[i]) and total + len(paras[i]) <= maxi:
            garde.append(i); total += len(paras[i])
    return '\n'.join(paras[i] for i in sorted(garde)), titre


def deja_publies():
    return set(json.load(open(DEJA))) if os.path.exists(DEJA) else set()


def choisir(n):
    tout = anecdotes()
    deja = deja_publies()
    try:
        publies = sujets_publies()
    except Exception:
        publies = []
    interdits = set().union(*[noms_propres(t) for t in publies]) if publies else set()
    libres = [a for a in tout if a['id'] not in deja and not (noms_propres(a['texte']) & interdits)]
    random.Random(cle_jour()).shuffle(libres)
    lot = libres[:140]
    d = gemini(f"""{CONSIGNES}

Voici des anecdotes vérifiées de Wikipédia (id | anecdote) :
{chr(10).join(f"{a['id']} | {a['texte']}" for a in lot)}

Choisis les {n} plus SURPRENANTES pour le grand public français sur TikTok et Instagram (un fait qui étonne, compréhensible sans rien
savoir, qui touche un sujet connu ou visuel), classées de la plus forte à la moins forte, en respectant les refus ci dessus.
JSON : {{"faits": [{{"id": "id", "sujet": "nom court du fait", "rubrique": "UN OU DEUX MOTS EN CAPITALES"}}]}}""", temperature=0.5, cle_liste='faits')
    par_id = {a['id']: a for a in lot}
    histoires = []
    for f in d.get('faits', []):
        a = par_id.get(str(f.get('id', '')).strip())
        if not a:
            continue
        try:
            texte, titre = article(a['article'], a['texte'])
        except Exception as e:
            log('article illisible :', a['article'], type(e).__name__)
            continue
        if len(texte) < 400:
            continue
        lien = 'https://fr.wikipedia.org/wiki/' + urllib.parse.quote(titre.replace(' ', '_'))
        try:
            texte_en, titre_en = anglais(titre, a['texte'] + '\n' + texte)
        except Exception as e:
            log('article anglais illisible :', titre, type(e).__name__)
            texte_en = titre_en = None
        en = ([{'source': 'Wikipedia (anglais)', 'titre': titre_en, 'texte': texte_en,
                'lien': 'https://en.wikipedia.org/wiki/' + urllib.parse.quote(titre_en.replace(' ', '_'))}] if texte_en and len(texte_en) > 300 else [])
        histoires.append({'id': a['id'], 'sujet': f.get('sujet') or titre, 'rubrique': f.get('rubrique') or 'INSOLITE', 'fichier': a['fichier'],
                          'article': titre, 'articles': [
                              {'source': 'Wikipédia, Le saviez-vous ?', 'titre': a['texte'], 'texte': a['texte'], 'lien': lien},
                              {'source': 'Wikipédia', 'titre': titre, 'texte': texte, 'lien': lien}] + en})
    log('faits retenus :', [h['sujet'] for h in histoires])
    return histoires


def rediger(histoires, garder, minimum, etape_histoires):
    actus = A.rediger(histoires, garder=garder, consignes=CONSIGNES)
    if len(actus) < minimum:
        oublier(etape_histoires)
        raise RuntimeError(f'seulement {len(actus)} faits insolites vérifiés : rien ce soir')
    par_sujet = {h['sujet']: h for h in histoires}
    for a in actus:
        h = par_sujet.get(a['sujet']) or {}
        a['id'] = h.get('id')
        a['sources'] = 'Source : Wikipédia'
        a['organisations'] = []  # un fait d'histoire n'a pas de compte officiel à identifier
        a['images'] = [x for x in [re.sub(r'\.\w+$', '', h.get('fichier') or ''), h.get('article')] if x] + list(a.get('images') or [])
    return actus


def main():
    if not en_service():
        return
    e = etat_lire()
    if e.get('insolite', {}).get('instagram') not in (None, 'essai') and os.environ.get('FLIT_PUBLIER', 'oui') == 'oui':
        log('fait insolite déjà publié aujourd’hui :', e['insolite']); return
    fmt = os.environ.get('FLIT_FORMAT') or ('video' if (aujourdhui() - DEBUT).days % 2 == 0 else 'carrousel')
    log('format du jour :', fmt)
    nom = f'insolite_{fmt}_histoires'  # une étape par format : un essai forcé dans l'autre format ne reprend rien
    histoires = etape(nom, lambda: choisir(8 if fmt == 'carrousel' else 5))
    if fmt == 'carrousel':
        actus = etape(f'insolite_{fmt}_actus', lambda: rediger(histoires, 5, 3, nom))
        jour, actus, habit, jpgs = K.illustrer(cle_jour(), actus, lambda a: A.habiller(
            a, consignes=CONSIGNES, date=f'LES FAITS INSOLITES DU {date_longue()}', tags=TAGS, quoi='les faits insolites du carrousel du soir'),
            px='insolite_')  # étapes insolite_photos, insolite_habit ; rendu dans sortie/JJMM/insolite_carrousel
        pub = K.publier(jour, actus, habit, jpgs, heure_ig=HEURE, creneaux_tk=CRENEAUX_TK)
        e = etat_lire()
        e['insolite'] = {**pub, 'jour': jour, 'faits': [a['phrase'] for a in actus]}
        etat_ecrire(e)
        ids = [a.get('id') for a in actus]
        log('FAIT INSOLITE (carrousel)', json.dumps({k: pub[k] for k in ('tiktok', 'instagram', 'heures', 'tiktok_raison')}, ensure_ascii=False))
    else:
        actus = etape(f'insolite_{fmt}_actus', lambda: rediger(histoires, 3, 1, nom))
        pub = Vd.produire(actus, VIDEO)
        ids = [a.get('id') for a in actus if a['sujet'] == pub.get('actu')]
    if pub.get('instagram') not in (None, 'essai'):
        os.makedirs(os.path.dirname(DEJA), exist_ok=True)
        json.dump(sorted(deja_publies() | {i for i in ids if i}), open(DEJA, 'w'), ensure_ascii=False, indent=1)


if __name__ == '__main__':
    main()
