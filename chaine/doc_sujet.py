"""Le choix de la question du lundi : ce que les gens TAPENT (suggestions de Google, YouTube et TikTok), croisé avec ce qui arrive dans les dix jours,
les sujets de Flit et ce qui a plu. Les règles (doc_regles.sujet_refuse) trient, le modèle classe ce qui reste, la recherche de preuves tranche :
une question sans réponse prouvée laisse sa place à la suivante. Usage : python3 doc_sujet.py sortie.json"""
import datetime, json, os, re, sys, time, urllib.parse
import commun, doc_modele as M, doc_recherche as D, doc_regles as R
from commun import ETAT, log

FAITS = os.path.join(ETAT, 'documentaires.json')         # les questions déjà traitées : [{id, question, mots, jour}]


def traites():
    """Les questions déjà traitées : les films sortis, et ceux qui attendent leur jour (etat/documentaire_reglage.json)."""
    lire = lambda f, vide: json.load(open(f)) if os.path.exists(f) else vide; a = lire(os.path.join(ETAT, 'documentaire_reglage.json'), {}).get('accord')
    return lire(FAITS, []) + [{'id': i, 'question': x['question']} for i, x in (a.items() if isinstance(a, dict) else []) if isinstance(x, dict) and x.get('question')]


FETES = [((1, 1), 'le 1er janvier'), ((1, 6), 'la galette des rois'), ((2, 2), 'la chandeleur, les crêpes'), ((2, 14), 'la Saint Valentin'), ((3, 8), 'le 8 mars'), ((3, 21), 'le printemps'), ((4, 1), "le poisson d'avril"), ((5, 1), 'le muguet du 1er mai'),
         ((6, 21), "la fête de la musique, l'été"), ((7, 14), "le 14 juillet, le feu d'artifice"), ((8, 10), 'les étoiles filantes'), ((9, 1), 'la rentrée'), ((9, 22), "l'automne"), ((10, 31), 'Halloween, la citrouille'), ((11, 11), 'le 11 novembre'),
         ((11, 25), 'la Sainte Catherine'), ((12, 6), 'la Saint Nicolas'), ((12, 21), "l'hiver, le solstice"), ((12, 25), 'Noël, le sapin, la bûche'), ((12, 31), 'le réveillon, le gui')]


def _paques(a):
    g, c, e = a % 19, a // 100, a % 100; h = (19 * g + c - c // 4 - (c - (c + 8) // 25 + 1) // 3 + 15) % 30; l = (32 + 2 * (c % 4) + 2 * (e // 4) - h - e % 4) % 7; m = (g + 11 * h + 22 * l) // 451
    return datetime.date(a, (h + l - 7 * m + 114) // 31, (h + l - 7 * m + 114) % 31 + 1)


def moments(d, jours=10):
    """Ce qui arrive dans les `jours` à venir : [{quoi, jours}]."""
    r = []
    for a in (d.year, d.year + 1):
        p = _paques(a); r += [(datetime.date(a, *x), q) for x, q in FETES] + [(p, "les œufs de Pâques, le lapin de Pâques"), (p - datetime.timedelta(47), 'mardi gras, le carnaval')]
        for mois, n, q in ((5, -1, 'la fête des mères'), (6, 3, 'la fête des pères')):
            s = [x for x in (datetime.date(a, mois, 1) + datetime.timedelta(k) for k in range(30)) if x.weekday() == 6]; r.append((s[n if n < 0 else n - 1], q))
        for mois in (3, 10): r.append((max(x for x in (datetime.date(a, mois, 25) + datetime.timedelta(k) for k in range(7)) if x.weekday() == 6), "le changement d'heure"))
    return sorted(({'quoi': q, 'jours': (x - d).days} for x, q in r if 0 <= (x - d).days <= jours), key=lambda x: x['jours'])


def _suggestions(lieu, amorce):
    q = urllib.parse.quote(amorce)
    try:
        if lieu == 'tiktok': return [x.get('content', '') for x in json.loads(D.http(f'https://www.tiktok.com/api/search/general/sug/?keyword={q}&aid=1988&app_language=fr&region=FR')).get('sug_list') or []]
        return json.loads(D.http(f"https://suggestqueries.google.com/complete/search?client=firefox&hl=fr&gl=fr{'&ds=yt' if lieu == 'youtube' else ''}&q={q}"))[1]
    except Exception as x: log('  suggestions muettes :', lieu, type(x).__name__); return []


def amorces(M_, catalogue):
    base = ['pourquoi on ', 'pourquoi les ', 'pourquoi la ', 'pourquoi le ', "d'où vient la ", "d'où vient le ", "d'où vient l'expression ", "d'où vient la tradition ", "origine de la ", "origine du ", 'qui a inventé la ', 'qui a inventé le ']
    themes = [t.strip() for m in M_ for t in m['quoi'].split(',')]; return base + [f'{a} {t}' for t in themes for a in ('pourquoi', "d'où vient", 'origine')] + [f'pourquoi {t.lower()}' for t in catalogue[:6]]


def retenir(S, M_, faits):
    """Les questions permises, une par sujet : [{question, lieux, moment}]. S : [(lieu, question tapée)]."""
    r = []
    for lieu, q in S:
        q = re.sub(r'\s+', ' ', q.replace('’', "'")).strip(' ?.').lower()
        if not 12 < len(q) < 75 or R.sujet_refuse(q, faits): continue
        meme = next((x for x in r if R.deja_fait(q, [{'question': x['question']}])), None); mo = next((m for m in M_ if R.cles('pourquoi ' + m['quoi']) & R.cles(q)), None)
        if meme:
            if lieu not in meme['lieux']: meme['lieux'].append(lieu)
        else: r.append({'question': q, 'lieux': [lieu], 'moment': mo and mo['quoi'], 'jours': mo and mo['jours']})
    return sorted(r, key=lambda x: -(len(x['lieux']) + (3 if x['moment'] else 0)))


def candidates(d=None):
    d = d or commun.aujourdhui(); m = moments(d + datetime.timedelta(3))          # la vidéo sort le jeudi : une fête passée d’ici là ne sert plus
    try: import semaine; cat = [x['titre'] for x in semaine.sujets()] or semaine.publics()
    except Exception as x: cat = []; log('catalogue muet', type(x).__name__)
    S = [(l, q) for a in amorces(m, cat) for l in ('google', 'youtube', 'tiktok') for q in _suggestions(l, a)]
    faits = traites(); r = retenir(S, m, faits); log(len(S), 'suggestions,', len(r), 'questions permises'); return r[:45], cat


def plu():
    """Le concept du post qui a plu (performance.py), s'il est écrit."""
    f = os.path.join(ETAT, 'concept.json')
    try: return json.dumps(json.load(open(f)), ensure_ascii=False)[:500] if os.path.exists(f) else ''
    except ValueError: return ''


def secours(C, n=5):
    """Le modèle n'a rien choisi : les questions d'origine les plus tapées, telles quelles. La recherche de preuves écartera celles qui n'ont pas de réponse."""
    r = []
    for x in C:
        q = re.sub(r'^origine de la ', "d'où vient la ", re.sub(r'^origine du ', "d'où vient le ", x['question']))
        if len(x['lieux']) > 1 and re.match(r"d'où vien", q): r.append({**x, 'question': q[0].upper() + q[1:] + ' ?', 'raison': 'secours : une des plus tapées'})
    log('aucun choix du modèle, questions de secours :', [x['question'] for x in r[:n]]); return r[:n]


def classer(C, cat, n=5):
    l = '\n'.join(f"{i + 1}. {x['question']} [tapé sur {', '.join(x['lieux'])}{' ; ' + x['moment'] + ' dans ' + str(x['jours']) + ' jours' if x['moment'] else ''}]" for i, x in enumerate(C))
    prompt = (f"""Des questions que des gens tapent vraiment :\n{l}\n\nSujets de l'application de quiz Flit : {', '.join(cat[:25])}\nCe qui a plu récemment : {plu() or 'inconnu'}\n
Choisis les {n} meilleures pour une vidéo de culture générale de 45 secondes, de la meilleure à la moins bonne. Il faut : une question que presque tout le monde s'est posée ; UNE réponse, historique et surprenante, que des livres prouvent (pas une légende, pas dix théories) ; des choses à montrer (objets, personnages, dates). Préfère ce qui arrive dans les prochains jours. Écarte santé, religion, politique, drame, marques, personnes vivantes, sciences difficiles.
`question` : la question bien écrite, avec majuscule, accents et point d'interrogation, 45 à 60 signes au plus, dans les mots des gens. Réponds en JSON.""")
    faits, s = traites(), []
    for t in (.2, .7):                 # un classement vide se redemande une fois, autrement
        try: r = M.demander(prompt, M.objet(choix=[M.objet(n='entier', question='texte', raison='texte')]), temperature=t, sortie=700)
        except commun.Attendu as x: log('classement illisible :', x); continue
        for x in r.get('choix') or [] if isinstance(r, dict) else []:
            x = x if isinstance(x, dict) else {'question': x}
            q = str(x.get('question') or '').rstrip(' ?\xa0\n').strip() + ' ?'; mots = R.cles(q)
            # le modèle numérote parfois ses choix de 1 à 5 au lieu de redonner le numéro de la liste : la question se retrouve par ses mots
            quoi = max([c for c in C if mots & R.cles(c['question'])], key=lambda c: len(mots & R.cles(c['question'])) / len(mots | R.cles(c['question'])), default=None); non = R.sujet_refuse(q, faits) or (None if quoi else 'elle n’est pas dans la liste')
            if non or q in {y['question'] for y in s}: log('question du modèle écartée :', q, ':', non or 'en double'); continue
            s.append({**quoi, 'question': q, 'raison': str(x.get('raison') or '')})
        if s: break
    return s[:n] or secours(C, n)


def identifiant(q): return '-'.join(sorted(R.cles(q), key=lambda m: commun.normaliser(q).find(m))[:3]) or 'sujet'


def main(sortie):
    C, cat = candidates(); r = classer(C, cat); json.dump({'jour': str(commun.aujourdhui()), 'choix': [{**x, 'id': identifiant(x['question'])} for x in r], 'vues': C}, open(sortie, 'w'), ensure_ascii=False, indent=1); log(json.dumps(r, ensure_ascii=False, indent=1)); return 0 if r else 1


if __name__ == '__main__': sys.exit(main(sys.argv[1]))
