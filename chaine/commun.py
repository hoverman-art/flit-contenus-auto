"""Socle de la chaîne automatique du contenu Flit (fondateur, 04/12/2026 : « automatise les 7 prochains jours depuis le serveur »).

Tourne dans GitHub Actions (dépôt privé hoverman-art/flit-contenus). Les clés viennent des secrets du dépôt, jamais d'un fichier,
et ne sont jamais écrites dans un journal. Règles du fondateur tenues ici, en code :
  - la chaîne s'arrête d'elle même après FIN (7 jours) ;
  - aucun tiret dans un texte montré ou publié ;
  - la voix Gemini est interdite (payante) : la voix est Google Cloud Chirp 3 HD, gratuite (google_tts.py) ;
  - un fait chiffré n'est gardé que si DEUX sources au moins le donnent (verifier_chiffres) ;
  - au moindre doute, on ne publie rien (une exception fait échouer le job, et GitHub prévient par e-mail).
"""
import difflib
import base64, datetime, json, os, re, subprocess, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ETAT = os.path.join(RACINE, os.environ.get('FLIT_ETAT', 'etat'))  # essai_local.sh : etat_local, jamais versionné
PARIS = ZoneInfo('Europe/Paris')
DEBUT = datetime.date(2026, 12, 5)
FIN = datetime.date(2026, 12, 11)
TIKTOK = 'spc_SqKByie2TVqRd3jF32FV'      # flitquiz1
INSTAGRAM = 'spc_xlJygSf74qcXdApCdW7UI'  # quiz_flit_app
UA = 'FlitContenus/1.0 (https://flitnco.com)'
MOIS = ['JANVIER', 'FÉVRIER', 'MARS', 'AVRIL', 'MAI', 'JUIN', 'JUILLET', 'AOÛT', 'SEPTEMBRE', 'OCTOBRE', 'NOVEMBRE', 'DÉCEMBRE']
TIRETS = re.compile(r'[‐‒–—―]| - ')
PLAFOND_GEMINI = 70  # appels par jour, sur Gemma seulement (14 400 par jour permis) : jamais sur les modèles de l'app


def secret(nom):
    v = os.environ.get(nom, '').strip()
    if not v:
        sys.exit(f'secret manquant : {nom}')
    return v


def aujourdhui():
    force = os.environ.get('FLIT_JOUR', '').strip()
    return datetime.date.fromisoformat(force) if force else datetime.datetime.now(PARIS).date()


def cle_jour(d=None):
    d = d or aujourdhui()
    return f'{d.day:02d}{d.month:02d}'


def date_longue(d=None):
    d = d or aujourdhui()
    return f'{"1ER" if d.day == 1 else d.day} {MOIS[d.month - 1]}'


def jour_insolite(d=None):
    """Fondateur, 05/12/2026 : « les faits insolites sont de temps en temps pour les carrousels » : un carrousel de faits insolites
    tous les trois jours (le 07/12 puis le 10/12), à 22 h 19, en plus du carrousel du matin. Jamais en vidéo."""
    return ((d or aujourdhui()) - DEBUT).days % 3 == 2


def en_service():
    d = aujourdhui()
    if d > FIN:
        print(f'La chaîne automatique s’est arrêtée le {FIN:%d/%m/%Y} (7 jours voulus par le fondateur) : rien à faire.')
        return False
    return True


def log(*a):
    print(*a, flush=True)


# ---------- état du jour (versionné dans le dépôt) ----------

def etat_chemin(cle=None):
    return os.path.join(ETAT, f'{cle or cle_jour()}.json')


def en_ligne(pid):
    """`pid`, sauf s'il a été retiré de Post for Me à la main (etat/retires.json ; fondateur, 07/12/2026 : le fait insolite « Glory Hole »).
    Un post retiré n'existe plus pour la chaîne : le bilan ne le cherche plus, le contenu du jour peut être refait."""
    f = os.path.join(ETAT, 'retires.json')
    return None if pid and os.path.exists(f) and pid in json.load(open(f)) else pid


def etat_lire(cle=None):
    p = etat_chemin(cle)
    return json.load(open(p)) if os.path.exists(p) else {}


def etat_ecrire(e, cle=None):
    os.makedirs(ETAT, exist_ok=True)
    json.dump(e, open(etat_chemin(cle), 'w'), ensure_ascii=False, indent=1)


def etape(nom, faire):
    """Résultat d'une étape du jour gardé dans sortie/JJMM/etapes : une relance ne refait (ni ne repaie en appels Gemini) que ce qui manque."""
    p = os.path.join(RACINE, 'sortie', cle_jour(), 'etapes', f'{nom}.json')
    if os.path.exists(p):
        log(f'étape « {nom} » reprise')
        return json.load(open(p))
    v = faire()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    texte = json.dumps(v, ensure_ascii=False, default=str)  # les dates des flux deviennent du texte : elles ne servent plus après le tri
    with open(p + '.tmp', 'w') as f:
        f.write(texte)
    os.replace(p + '.tmp', p)
    return json.loads(texte)


def oublier(*noms):
    """Retire des étapes gardées : la relance suivante les refait (un choix d'histoires qui ne donne pas trois actus se refait)."""
    for nom in noms:
        p = os.path.join(RACINE, 'sortie', cle_jour(), 'etapes', f'{nom}.json')
        if os.path.exists(p):
            os.remove(p)
            log(f'étape « {nom} » oubliée : elle sera refaite')


def historique():
    p = os.path.join(ETAT, 'historique.json')
    return json.load(open(p)) if os.path.exists(p) else []


def historique_ajouter(sujets):
    h = historique() + [{'jour': aujourdhui().isoformat(), 'sujet': s} for s in sujets]
    json.dump(h[-200:], open(os.path.join(ETAT, 'historique.json'), 'w'), ensure_ascii=False, indent=1)


# ---------- textes ----------

def sans_tirets(t):
    """Aucun tiret montré (règle du fondateur) : les tirets longs deviennent des virgules, les traits d'union des espaces."""
    if t is None:
        return t
    # une élision écrite avec un tiret ou une espace (« jusqu au 24 décembre », essai du 06/12) reprend son apostrophe
    t = re.sub(r"\b(jusqu|lorsqu|puisqu|presqu|quelqu|qu|[ldjmnstc])(?:[-‐‒]|\s+)(?=[aeiouyhàâäéèêëîïôöûüAEIOUYHÀÂÉÈÊÎÔÛ])", r"\1'", t)
    t = re.sub(r'\s*[–—―]\s*', ', ', t)
    t = re.sub(r'\s+-\s+', ', ', t)
    t = re.sub(r'(?<=\w)[-‐‒](?=\w)', ' ', t)
    return re.sub(r'\s{2,}', ' ', t).strip()


def licence_affichee(lic):
    """Les codes de licence gardent leur trait, en insécable U+2011 (déjà validé sur les carrousels)."""
    return (lic or '').replace('-', '‑')


def morceaux_titre(liste, maxi=90):
    """Un titre en morceaux [{t, h}] : capitales, sans tiret, espaces hors des surlignages (comme JOUR_0412)."""
    morceaux = []
    for m in liste or []:
        t = re.sub(r'\s+(\d+)\b', '\u00a0\\1', sans_tirets(m.get('t', '')).strip().upper())  # « FORMULE 1 » ne se coupe pas avant le 1
        if t:
            if morceaux and bool(m.get('h')) == bool(morceaux[-1].get('h')):
                # deux surlignages côte à côte : un seul bloc (l'espace entre eux s'affichait comme une barre sombre, essai du 06/12)
                morceaux[-1]['t'] += ' ' + t
                continue
            morceaux.append({'t': t, 'h': True} if m.get('h') else {'t': t})
    for k, m in enumerate(morceaux):
        if not m.get('h') and m['t'] != ' ':
            m['t'] = (' ' if k > 0 else '') + m['t'] + (' ' if k < len(morceaux) - 1 else '')
    if not morceaux or len(''.join(m['t'] for m in morceaux)) > maxi:
        raise RuntimeError('titre absent ou trop long')
    return morceaux


_MOT = r"[A-Za-zÀ-ÖØ-öø-ÿ]+"
# des mots courants qu'un article écrit parfois avec une majuscule (un titre, une citation : « Ton marché », essai du 06/12)
_COURANTS = set('''votre notre leur leurs vous nous elle elles ils chaque toute toutes tous tout cette celui celle ceux comme avec
pour dans sans sous vers chez mais donc puis alors ainsi aussi encore enfin depuis pendant avant apres après entre selon quand
comment pourquoi quel quelle quels quelles voici voila voilà bien plus moins tres très trop rien jamais toujours souvent ville
place grand grande petit petite nouveau nouvelle premier première dernier dernière annee année jour jours fete fête fetes fêtes
marche marché marches marchés musee musée'''.split())
_DEBUTS_NOM = {'le', 'la', 'les', 'un', 'une', 'des', 'du', 'de', 'au', 'aux', 'ce', 'cet', 'cette', 'ces', 'pour', 'en', 'il', 'elle',
               'sa', 'son', 'ses', 'leur', 'et', 'mais', 'avec', 'dans', 'sur', 'apres', 'après', 'avant', 'depuis', 'grâce', 'grace'}


def majuscules(texte, refs):
    """Rend leur majuscule aux noms propres de `texte` d'après `refs` (« Et aussi : victoire d'éric perrot » → « d'Éric Perrot ») : un
    nom de plusieurs mots écrit en capitales dans les refs, puis un mot qui n'y est JAMAIS écrit en minuscules."""
    corpus = ' | '.join(refs)
    noms = set()
    for nom in re.findall(r"(?<![A-Za-zÀ-ÖØ-öø-ÿ])[A-ZÀ-ÖØ-Þ][A-Za-zÀ-ÖØ-öø-ÿ]+(?:\s+[A-ZÀ-ÖØ-Þ][A-Za-zÀ-ÖØ-öø-ÿ]+)+", corpus):
        # « Le Stade Toulousain » en début de phrase : le nom est « Stade Toulousain » ; un article au milieu sépare deux noms
        partie = []
        for w in nom.split() + ['le']:
            if w.lower() in _DEBUTS_NOM:
                if len(partie) >= 2:
                    noms.add(' '.join(partie))
                partie = []
            else:
                partie.append(w)
    for nom in sorted(noms, key=len, reverse=True):
        texte = re.sub(rf"(?<![A-Za-zÀ-ÖØ-öø-ÿ]){re.escape(nom)}(?![A-Za-zÀ-ÖØ-öø-ÿ])", nom, texte, flags=re.I)
    mots = re.findall(_MOT, corpus)
    minuscules = {w for w in mots if w[0].islower()}
    # une majuscule en début de phrase ne prouve rien (« Depuis ») : seule compte celle d'un mot au milieu d'une phrase
    capitales = {}
    for m in re.finditer(_MOT, corpus):
        w = m.group(0)
        if w[0].isupper() and not w.isupper() and len(w) > 3 and w.lower() not in _COURANTS and not re.search(r"(^|[.!?…:;|«\n]\s*)$", corpus[max(0, m.start() - 3):m.start()]):
            capitales[w.lower()] = w
    def remettre(m):
        w = m.group(0)
        return capitales[w] if w.islower() and w in capitales and w not in minuscules else w
    return re.sub(_MOT, remettre, texte)


def _sans_accents(t):
    return unicodedata.normalize('NFKD', t).encode('ascii', 'ignore').decode()


MOT = re.compile(r"[A-Za-zÀ-ÖØ-öø-ÿŒœ]+")
_DICO = None


def dico():
    """Le dictionnaire français du système (paquet wfrench, installé par les jobs GitHub) ; vide sur le Mac."""
    global _DICO
    if _DICO is None:
        p = os.environ.get('FLIT_DICO') or '/usr/share/dict/french'
        _DICO = {l.strip().lower() for l in open(p, encoding='utf-8', errors='ignore')} if os.path.exists(p) else set()
    return _DICO


def orthographe(texte, references):
    """Répare un mot écorché par le modèle (« Prénjugés ») : un mot de 5 lettres ou plus, absent du dictionnaire ET des articles, est
    remplacé par le mot des articles le plus proche s'il l'est vraiment. Sans dictionnaire (Mac), rien ne change."""
    d = dico()
    if not d:
        return texte
    connus = {}
    for t in references:
        for w in re.findall(r"[A-Za-zÀ-ÿ]+", t or ''):
            connus.setdefault(w.lower(), w)
    def remplacer(m):
        w = m.group(0)
        if len(w) < 5 or w.lower() in d or w.lower() in connus:
            return w
        proche = difflib.get_close_matches(w.lower(), list(connus), n=1, cutoff=0.86)
        if not proche:
            return w
        bon = connus[proche[0]]
        log('orthographe :', w, '→', bon)
        return bon[:1].upper() + bon[1:] if w[:1].isupper() else bon
    return re.sub(r"[A-Za-zÀ-ÿ]+", remplacer, texte or '')


def accentuer(texte, references):
    """Remet les accents qu'un modèle a oubliés (« PULVERISE », « musee d Orsay ») : un mot écrit sans accent est remplacé par sa forme
    accentuée trouvée dans les articles, SAUF si le mot existe tel quel en français (« donne » n'est jamais changé en « donné »). Sans
    dictionnaire (sur le Mac), un mot n'est remplacé que si les articles ne l'écrivent jamais sans accent. Les mots de deux lettres
    (a/à, ou/où, la/là) ne sont jamais devinés."""
    formes = {}
    for ref in references:
        for w in MOT.findall(ref or ''):
            f = formes.setdefault(_sans_accents(w).lower(), {})
            f[w.lower()] = f.get(w.lower(), 0) + 1
    d = dico()

    def remplacer(m):
        w = m.group(0)
        if len(w) <= 2:  # a/à, ou/où, la/là : jamais devinés
            return w
        if _sans_accents(w) != w:
            # un nom propre accentué par le modèle alors que les articles ne l'écrivent jamais ainsi (« Béjo » pour Bejo, 05/12)
            vues = formes.get(_sans_accents(w).lower(), {})
            if w[0].isupper() and vues and w.lower() not in vues and w.lower() not in d:
                f = max(vues.items(), key=lambda x: x[1])[0]
                return f.upper() if w.isupper() else f[0].upper() + f[1:]
            return w
        vues = formes.get(w.lower(), {})
        accentuees = sorted(((n, f) for f, n in vues.items() if f != w.lower()), reverse=True)
        if not accentuees or (w.lower() in d if d else vues.get(w.lower(), 0) > 0):
            return w
        f = accentuees[0][1]
        return f.upper() if w.isupper() and len(w) > 1 else (f[0].upper() + f[1:] if w[0].isupper() else f)
    texte = MOT.sub(remplacer, texte or '')
    bas = ' '.join(x.lower() for x in references if x)
    # « record a Pékin » : « a » devant un nom propre est « à » quand les articles écrivent « à Pékin » (« il a Paris en tête » reste)
    texte = re.sub(r"(?:^|(?<=[a-zà-ÿ,] ))a (?=([A-ZÀ-Ü][a-zà-ÿ]+))", lambda m: 'à ' if f'à {m.group(1).lower()}' in bas else m.group(0), texte)
    # en capitales (titre de couverture, découpé en morceaux : « A LONDRES » le 05/12) : « À » si les articles écrivent « à Londres »
    texte = re.sub(r"(?:^|(?<=[A-ZÀ-Ü,] )|(?<=^ ))A (?=([A-ZÀ-Ü][A-ZÀ-Ü'’]+))",
                   lambda m: 'À ' if f'à {m.group(1).lower()}' in bas else m.group(0), texte)
    return orthographe(re.sub(r"\b([dDlLjJnNsScC]|[qQ]u) (?=[AEIOUYHÀÂÉÈÊÎÔŒaeiouyhàâéèêîôœ])", r"\1'", texte), references)


GENERIQUES = set("""france francais francaise paris monde mondial mondiale europe europeen unesco musee prix grand grande nouveau nouvelle
premier premiere info jour culture bonnes nouvelles sport histoire science sciences espace cinema musique record records decouverte
patrimoine exposition festival serie film livre saison coupe championnats championnat ville region nord ouest flit quiz tape envoie
gouvernement ministere etat national nationale international internationale association federation agence centre institut
universite ecole fondation societe groupe president maire annonce sortie ceremonie antenne mondiaux voiture video prime store
phone game games plan simple pass pexels unis etats royaume londres pekin rome berlin madrid tokyo york lyon marseille lune soleil terre
mars voie lactee nasa cnes thomas john patrick victor alfred jerry madame monsieur saint sainte""".split())


# Les refus de la consigne, tenus EN CODE (essai du 06/12 avec Gemma : un décès, une grâce de Donald Trump, un crash d'avion militaire,
# une ville sous haute sécurité, un forfait pour maladie). Le modèle gratuit ignore la consigne ; un sujet qui touche ces mots est écarté.
REFUS = re.compile(r"\b(morts?|mortes?|meurt|meurent|d[ée]c[èe]s|d[ée]c[ée]d\w*|disparu\w*|disparition|salue la m[ée]moire|tu[ée]s?|tu[ée]es|victimes?|deuil|fun[ée]railles|"
                   r"obs[èe]ques|posthume|assassin\w*|meurtre|crimes?|criminel\w*|proc[èe]s|condamn\w*|prison|d[ée]tention|gr[âa]ci[ée]\w*|"
                   r"enqu[êe]te|polic\w*|gendarm\w*|attentat|terror\w*|guerres?|arm[ée]e|militaires?|soldats?|missiles?|drones?|bombard\w*|"
                   r"frappes?|chasseurs? bombardiers?|f ?16|f ?35|crash|accident\w*|collision|naufrage|incendies?|explosion|s[ée]isme|inondations?|"
                   r"temp[êe]te|catastrophe|bless[ée]\w*|blessures?|malade|maladies?|cancer|hospitalis\w*|forfait|bronch\w*|[ée]pid[ée]mie|"
                   r"virus|gr[èe]ves?|manifest\w*|s[ée]curit[ée]|menaces?|racis\w*|antiracis\w*|nazi\w*|antis[ée]mit\w*|discrimin\w*|haine|"
                   r"insultes?|injures?|violen\w*|agress\w*|incidents?|rassemblement|bagarres?|hooligan\w*|trump|macron|poutine|pr[ée]sident\w*|ministres?|gouvernement|"
                   r"[ée]lections?|d[ée]put[ée]s?|s[ée]nat\w*|parlement|politique|sanctions?|droits de douane|pol[ée]mique|scandale|controvers\w*)\b",
                   re.I)


# Aucun sujet sensible, SANS EXCEPTION (fondateur, 07/12/2026 : « pas de sujet sensible autorisé, Glory Hole est trop explicite, c'est une
# erreur »). Le fait insolite du 07/12 nommait le déversoir du lac Berryessa, « Glory Hole » : un nom propre vrai, que le modèle n'a pas lu
# comme un double sens. Contrairement à REFUS, que la vidéo de suite d'un succès sportif lève (« forfait », « blessure »), cette liste
# s'applique à TOUT, jusqu'à la dernière légende avant Post for Me. Sexe et double sens (noms de lieux anglais compris), drogue, suicide,
# vulgarité. Les mots voisins restent permis : « au sein de », « sextant », « Essex », « nudibranche », « l'héroïne du roman », « droguerie ».
SENSIBLE = re.compile(r"\b(glory ?holes?|sex(?:e|es|uel|uels|uelle|uelles|ualit[ée]s?|y|isme|istes?|ologues?|toys?)|sex ?toys?|porn\w*|"
                      r"[ée]rotiques?|[ée]rotisme|obsc[èe]nes?|obsc[ée]nit[ée]s?|pr[ée]servatifs?|prostitu\w*|prox[ée]n[èe]t\w*|bordels?|"
                      r"maisons? closes?|strip ?tease\w*|orgasm\w*|orgies?|p[ée]nis|vagin\w*|phalli\w*|testicul\w*|masturb\w*|fellation\w*|"
                      r"sodomi\w*|viols?|violer|viol[ée]e?s?|p[ée]doph\w*|p[ée]docrimin\w*|incestes?|nudis\w*|nudit[ée]s?|seins? nus|libertin\w*|"
                      r"kama ?sutra|aphrodisiaque\w*|godemich\w*|drogues?|drogu[ée]e?s?|cannabis|coca[ïi]ne|overdose|suicid\w*|nichons?|"
                      r"couilles?|putes?|putain|salope\w*|encul\w*|connard\w*|merdes?|fuck\w*|dildos?|intercourse|condoms?|pussy|twat\w*|"
                      r"shit\w*|cocks?|boobs?|nude|naked|horny|anal|anus|blowjob)\b", re.I)


def sensible(texte):
    """Le mot sensible que touche `texte`, ou None. Jamais levé, par aucune série."""
    m = SENSIBLE.search(texte or '')
    return m.group(0) if m else None


def verifier_sensible(*textes):
    """Arrête l'envoi si un texte touche un mot sensible."""
    for t in textes:
        mot = sensible(t if isinstance(t, str) else json.dumps(t, ensure_ascii=False))
        if mot:
            raise RuntimeError(f'sujet sensible (« {mot} ») : rien n’est envoyé')


def refuse(texte):
    """Le mot refusé que touche `texte`, ou None (les sujets sensibles en font partie)."""
    m = REFUS.search(texte or '') or SENSIBLE.search(texte or '')
    return m.group(0) if m else None


def noms_propres(texte):
    """Les noms propres DISTINCTIFS d'un texte (« Orsay », « Marchand », « Calais ») : un mot à majuscule de 4 lettres au moins qui n'ouvre
    pas une phrase, hors mots génériques. Sert à refuser en code un sujet déjà publié (les modèles gratuits ignorent la consigne)."""
    noms = set()
    for m in re.finditer(r"[A-ZÀ-Ý][A-Za-zÀ-ÿ]{3,}", texte or ''):
        avant = (texte[:m.start()].rstrip() or '.')[-1]
        if avant in '.!?:;«»"\n☀️🎉👇' or not (avant.isalnum() or avant in ",'’()-"):
            continue
        n = normaliser(m.group(0))
        if len(n) >= 4 and n not in GENERIQUES:
            noms.add(n)
    return noms


def normaliser(t):
    t = unicodedata.normalize('NFKD', t or '').encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9]', '', t)


def nombres(t):
    """Les nombres d'un texte, écrits sans séparateur (« 100 000 » et « 100.000 » donnent 100000)."""
    t = (t or '').replace(' ', ' ').replace('\xa0', ' ')
    vus = []
    # un groupe de milliers a TROIS chiffres : « 5, 6, 12 et 13 décembre » donne quatre nombres, pas « 5.6.12 » (essai du 06/12)
    for m in re.finditer(r'\d{1,3}(?:[ .]\d{3})+(?:,\d+)?(?!\d)|\d+(?:[.,]\d+)?', t):
        brut = m.group(0)
        if re.fullmatch(r'\d{1,3}(?:[ .]\d{3})+(?:,\d+)?', brut):
            entier, _, decimales = brut.partition(',')
            vus.append(re.sub(r'[ .]', '', entier) + ('.' + decimales if decimales else ''))
        else:
            vus.append(brut.replace(',', '.'))
    return vus


def verifier_chiffres(texte, sources):
    """Les nombres de `texte` absents d'au moins DEUX des `sources` (textes d'articles). Liste vide : tout est recoupé."""
    sans = []
    jeux = [set(nombres(s)) | set(n.split('.')[0] for n in nombres(s)) for s in sources]
    for n in nombres(texte):
        if len(n) == 1 and n in '0123456789':  # « 1 » ou « 2 » isolés : ordinaux, pas des faits
            continue
        if sum(1 for j in jeux if n in j) < 2:
            sans.append(n)
    # une date (« samedi 5 novembre ») doit se lire dans une source au moins : le modèle avait écrit novembre pour décembre (essai du
    # 06/12), et le jour seul (« 5 ») échappe au recoupement des nombres
    mois = ['janvier', 'fevrier', 'mars', 'avril', 'mai', 'juin', 'juillet', 'aout', 'septembre', 'octobre', 'novembre', 'decembre']
    def en_clair(s):
        s = re.sub(r'\b(\d{4})-(\d{2})-(\d{2})\b', lambda m: f'{int(m[3])} {mois[int(m[2]) - 1]} {m[1]}' if 1 <= int(m[2]) <= 12 else m[0], s)
        s = re.sub(r'\b(\d{1,2})/(\d{1,2})/(\d{4})\b', lambda m: f'{int(m[1])} {mois[int(m[2]) - 1]} {m[3]}' if 1 <= int(m[2]) <= 12 else m[0], s)
        return re.sub(r'\s+', ' ', _sans_accents(s.replace('\xa0', ' ').lower())).replace('1er ', '1 ')
    clairs = [en_clair(s) for s in sources]
    for j, m in re.findall(rf"\b(1er|\d{{1,2}})\s+({'|'.join(mois)})\b", en_clair(texte)):
        j = '1' if j == '1er' else str(int(j))
        if not any(re.search(rf'\b0?{j}\s+{m}\b', c) for c in clairs):
            sans.append(f'{j} {m}')
    return sans


# ---------- Gemini (clé gratuite) ----------

# La clé gratuite est celle de l'app, qui l'appelle EN TEMPS RÉEL (fondateur, 05/12/2026 : « tu ne dois pas épuiser le quota par minute,
# l'application tourne dessus »). L'app joue sur gemini-3.5-flash-lite (critique : gemini-3.5-flash) et, à son plafond, se replie sur les
# autres modèles de la clé (FLIT_GEMINI_FREE_TIER_REPLIS). Donc la chaîne :
#  - n'appelle JAMAIS les modèles de l'app (gemini-3.5-flash-lite, gemini-3.5-flash, ni l'alias gemini-flash-lite-latest) ;
#  - espace ses appels d'au moins INTERVALLE secondes (3 par minute au plus, contre 30 permis par modèle Gemma) ;
#  - sur un 429 ou un 503, attend une minute pleine avant de rappeler, sans sauter aussitôt sur un autre modèle.
MODELES = ['gemini-3.1-flash-lite', 'gemma-4-31b-it', 'gemma-4-26b-a4b-it']
# gemini-3.1-flash-lite d'abord : rapide, et ce n'est pas le modèle de l'app (le quota par minute est compté PAR MODÈLE). Gemma seul
# met deux à trois minutes par réponse : un carrousel dépassait deux heures (essai du 05/12, coupé à 110 min).
# Le 05/12 après midi, Google a rendu 503 (« high demand ») sur tous ces modèles pendant plus de 20 minutes : la chaîne PERSÉVÈRE
# (jusqu'à 30 essais par appel, une minute entre deux) au lieu de tomber, sans jamais dépasser 3 appels par minute.
INTERVALLE = 20
_dernier_appel = [0.0]
_ecartes = set()  # modèles au quota du jour épuisé, ou qui refusent la demande : écartés jusqu'à la fin du processus


def lire_json(texte):
    """Gemma ne sait pas forcer le JSON : il l'entoure parfois de texte ou de balises ```json."""
    t = texte.strip()
    try:
        return json.loads(t)
    except json.JSONDecodeError:
        pass
    m = re.search(r'```(?:json)?\s*(\{.*\}|\[.*\])\s*```', t, re.S)
    if m:
        return json.loads(m.group(1))
    a, b = t.find('{'), t.rfind('}')
    if a >= 0 and b > a:
        return json.loads(t[a:b + 1])
    raise json.JSONDecodeError('aucun JSON', t, 0)


def gemini(prompt, images=None, modele=None, temperature=0.5, essais=30, cle_liste=None, video=None):
    n = etat_lire().get('appels_gemini', 0)
    if n >= PLAFOND_GEMINI:
        raise RuntimeError(f'plafond de {PLAFOND_GEMINI} appels Gemini atteint aujourd’hui')
    ordre = ([modele] if modele and modele in MODELES else []) + [m for m in MODELES if m != modele]
    parts = [{'text': prompt}] + [{'inline_data': {'mime_type': 'image/jpeg', 'data': base64.b64encode(i).decode()}} for i in images or []]
    if video:
        # Gemma ne lit pas la vidéo : son refus (400) l'écarterait pour tous les appels suivants du processus
        ordre = [m for m in ordre if not m.startswith('gemma')]
        parts.append({'inline_data': {'mime_type': 'video/mp4', 'data': base64.b64encode(video).decode()}})
    derniere = None
    for k in range(essais):
        dispo = [m for m in ordre if m not in _ecartes]
        if not dispo:
            break
        m = dispo[k % len(dispo)]
        attente = _dernier_appel[0] + INTERVALLE - time.time()
        if attente > 0:
            time.sleep(attente)
        _dernier_appel[0] = time.time()
        config = {'temperature': temperature}
        if not m.startswith('gemma'):
            config['responseMimeType'] = 'application/json'
        corps = {'contents': [{'parts': parts}], 'generationConfig': config}
        try:
            r = urllib.request.Request(f'https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent', data=json.dumps(corps).encode(),
                                       headers={'Content-Type': 'application/json', 'x-goog-api-key': secret('FLIT_GEMINI_FREE_TIER')})
            d = json.loads(urllib.request.urlopen(r, timeout=300).read())
            texte = ''.join(p.get('text', '') for p in d['candidates'][0]['content']['parts'] if not p.get('thought'))
            v = lire_json(texte)
            if isinstance(v, list) and cle_liste:  # « JSON : {"phrases": [...]} » : flash-lite rend parfois la liste seule
                v = {cle_liste: v}
            elif isinstance(v, list) and len(v) == 1 and isinstance(v[0], dict):
                v = v[0]
            if not isinstance(v, dict):  # toutes les demandes attendent un objet : une liste nue part sur un autre modèle
                raise ValueError(f'réponse de forme inattendue ({type(v).__name__})')
            e = etat_lire(); e['appels_gemini'] = e.get('appels_gemini', 0) + 1; e.setdefault('modeles', {})
            e['modeles'][m] = e['modeles'].get(m, 0) + 1; etat_ecrire(e)
            return v
        except urllib.error.HTTPError as ex:
            corps_err = ex.read()[:600]
            derniere = f'{m} {ex.code} {corps_err[:160]!r}'
            if (ex.code == 429 and b'PerDay' in corps_err) or ex.code in (400, 403, 404):
                log(f'Gemini {m} écarté pour aujourd’hui ({ex.code})')
                _ecartes.add(m)
                continue
            if ex.code in (429, 503) and k < essais - 1:  # quota de la minute ou surcharge : on laisse la place à l'app
                log(f'Gemini : {m} {ex.code}, pause d’une minute')
                time.sleep(65)
                continue
        except (KeyError, IndexError, ValueError, urllib.error.URLError, TimeoutError, OSError) as ex:
            derniere = f'{m} {ex!r}'[:200]
        if k < essais - 1:
            log(f'Gemini : {derniere[:70]}, nouvel essai')
            time.sleep(min(90, 15 * (k + 1)))
    raise RuntimeError(f'Gemini n’a pas répondu : {derniere}')


# ---------- réseau ----------

def http(url, donnees=None, entetes=None, methode=None, delai=60):
    h = {'User-Agent': UA}
    h.update(entetes or {})
    r = urllib.request.Request(url, data=donnees, headers=h, method=methode)
    return urllib.request.urlopen(r, timeout=delai).read()


def http_json(url, **k):
    return json.loads(http(url, **k) or b'{}')


# ---------- Post for Me ----------

def pfm(methode, chemin, corps=None):
    h = {'Authorization': f'Bearer {secret("POST_FORME")}', 'Content-Type': 'application/json'}
    try:
        return http_json('https://api.postforme.dev' + chemin, donnees=json.dumps(corps).encode() if corps is not None else None, entetes=h, methode=methode, delai=300)
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'Post for Me {methode} {chemin} : {e.code} {e.read()[:300]!r}')


def pfm_envoyer(fichier):
    up = pfm('POST', '/v1/media/create-upload-url', {})
    type_ = 'image/jpeg' if fichier.endswith('.jpg') else 'video/mp4'
    http(up['upload_url'], donnees=open(fichier, 'rb').read(), entetes={'Content-Type': type_}, methode='PUT', delai=600)
    return up['media_url']


def heure_utc(heure, minute):
    """L'heure de Paris du jour, en UTC ISO ; None si elle est passée (on publie alors tout de suite)."""
    d = aujourdhui()
    quand = datetime.datetime(d.year, d.month, d.day, heure, minute, tzinfo=PARIS)
    if quand <= datetime.datetime.now(PARIS) + datetime.timedelta(minutes=3):
        return None
    return quand.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def sujets_publies(n=40):
    """Règle du fondateur (journal du 03/12) : « vérifier les 40 derniers posts avant de retenir un sujet ». Le début de leur légende."""
    vus = []
    for p in pfm('GET', f'/v1/social-posts?limit={n}').get('data', []):
        debut = re.sub(r'\s+', ' ', (p.get('caption') or '').split('Sources')[0]).strip()[:700]
        if debut and debut not in vus and p.get('status') != 'deleted':
            vus.append(debut)
    return vus


def posts_tiktok_du_jour():
    """Les posts TikTok du jour (heure de Paris) déjà programmés ou publiés, par la chaîne ou à la main : [(heure, id)]."""
    d = aujourdhui()
    sortie = []
    for p in pfm('GET', '/v1/social-posts?limit=100').get('data', []):
        comptes = [s['id'] if isinstance(s, dict) else s for s in p.get('social_accounts') or []]
        if TIKTOK not in comptes or not p.get('scheduled_at') or p.get('status') not in ('scheduled', 'processing', 'processed'):
            continue
        t = datetime.datetime.fromisoformat(p['scheduled_at'].replace('Z', '+00:00')).astimezone(PARIS)
        if t.date() == d:
            sortie.append((t, p['id']))
    return sortie


def creneau_tiktok(preferes, ecart_heures=1):
    """Fondateur, 05/12/2026 : chaque contenu part AUSSI sur TikTok, plus de place sautée (l'ancienne règle des deux posts par jour est levée).
    Le premier créneau préféré à `ecart_heures` des posts TikTok du jour ; sinon le premier quart d'heure libre après lui ; sinon tout de suite.
    Rend (heure UTC ISO, ou None pour tout de suite) et la raison."""
    deja = posts_tiktok_du_jour()
    d = aujourdhui()
    maintenant = datetime.datetime.now(PARIS)

    def libre(q, ecart):
        return q > maintenant + datetime.timedelta(minutes=5) and all(abs((q - t).total_seconds()) >= ecart * 3600 for t, _ in deja)
    for ecart in (ecart_heures, ecart_heures / 2):
        for h, m in preferes:
            q = datetime.datetime(d.year, d.month, d.day, h, m, tzinfo=PARIS)
            if libre(q, ecart):
                return heure_utc(h, m), f'{h} h {m:02d}'
    h, m = preferes[0]
    q = max(datetime.datetime(d.year, d.month, d.day, h, m, tzinfo=PARIS), maintenant + datetime.timedelta(minutes=10))
    fin = datetime.datetime(d.year, d.month, d.day, 23, 50, tzinfo=PARIS)
    while q <= fin:
        if libre(q, 0.5):
            return q.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), f'{q:%H h %M} (créneaux préférés pris)'
        q += datetime.timedelta(minutes=15)
    return None, 'tout de suite (aucun créneau libre ce soir)'

def pfm_publier(compte, medias, legende, conf, quand):
    verifier_sensible(legende, conf)  # la dernière porte avant Post for Me, essai compris
    corps = {'caption': legende, 'social_accounts': [compte], 'media': medias, 'platform_configurations': conf}
    if quand:
        corps['scheduled_at'] = quand
    if os.environ.get('FLIT_PUBLIER', 'oui') != 'oui':
        log('ESSAI : rien n’est envoyé à Post for Me', json.dumps(conf, ensure_ascii=False)[:300])
        return 'essai'
    p = pfm('POST', '/v1/social-posts', corps)
    return p.get('id')


# ---------- Apify (comptes et hashtags) ----------

def apify(acteur, entree, delai=240, essais=2):
    """Les résultats d'un acteur Apify, ou None en cas de panne (une panne ne coûte que les identifications, jamais la publication)."""
    url = f'https://api.apify.com/v2/acts/{acteur.replace("/", "~")}/run-sync-get-dataset-items?timeout={delai}&token={urllib.parse.quote(secret("APIFY_API"))}'
    for essai in range(essais):  # « run-failed » passager vu le 04/12 sur GitHub : une seconde tentative
        try:
            return http_json(url, donnees=json.dumps(entree).encode(), entetes={'Content-Type': 'application/json'}, methode='POST', delai=delai + 30)
        except Exception as e:
            detail = ''
            if isinstance(e, urllib.error.HTTPError):
                try:
                    detail = json.loads(e.read()).get('error', {}).get('type', '')
                except Exception:
                    pass
            log('Apify indisponible :', acteur, type(e).__name__, getattr(e, 'code', ''), detail, '(nouvel essai)' if essai < essais - 1 else '')
            if essai < essais - 1:
                time.sleep(20)
    return None


def chrome():
    for c in [os.environ.get('FLIT_CHROME'), '/usr/bin/google-chrome', '/usr/bin/google-chrome-stable', '/usr/bin/chromium-browser',
              os.path.expanduser('~/Documents/Flit_contenus/flit-reels/node_modules/.remotion/chrome-headless-shell/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell')]:
        if c and os.path.exists(c):
            return c
    sys.exit('Chrome introuvable')


def lancer(cmd, **k):
    subprocess.run(cmd, check=True, **k)
