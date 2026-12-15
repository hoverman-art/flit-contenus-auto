"""Wikipédia, en lecture : l'article d'un sujet (réduit aux paragraphes qui en parlent) et son pendant en anglais, écrit par d'autres
auteurs, qui sert de seconde source aux nombres. Utilisé par evenement.py pour recouper un événement de Flit.
(Ces fonctions vivaient dans insolite.py, supprimé le 15/12/2026 avec le carrousel de faits insolites : le fondateur ne veut plus que
l'actualité du moment ou un événement en cours de Flit.)"""
import re, urllib.parse
from commun import http_json, nombres, noms_propres, normaliser

API = 'https://fr.wikipedia.org/w/api.php'


def wiki(**p):
    p.update(format='json', formatversion=2)
    return http_json(API + '?' + urllib.parse.urlencode(p), delai=60)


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
