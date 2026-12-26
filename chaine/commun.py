"""Socle de la chaîne automatique du contenu Flit (fondateur, 04/12/2026 : « automatise les 7 prochains jours depuis le serveur »).

Tourne dans GitHub Actions (dépôt privé hoverman-art/flit-contenus). Les clés viennent des secrets du dépôt, jamais d'un fichier,
et ne sont jamais écrites dans un journal. Règles du fondateur tenues ici, en code :
  - la chaîne s'arrête d'elle même après FIN, si une date y est posée (prolongée sans fin le 08/12/2026) ;
  - aucun tiret dans un texte montré ou publié ;
  - la voix Gemini est interdite (payante) : la voix est Google Cloud Chirp 3 HD, gratuite (google_tts.py) ;
  - un fait chiffré n'est gardé que si DEUX sources au moins le donnent (verifier_chiffres) ;
  - au moindre doute, on ne publie pas ce contenu là : la vidéo du jour laisse alors sa place à une vidéo de la réserve (reserve.py) ;
  - au plus un mail d'échec par jour (fondateur, 24/12/2026) : une cause attendue (Attendu) finit en vert, un défaut est rouge (passage.py) ;
  - pas de post tous les jours : quatre jours par semaine au plus, un contenu par jour, toujours l'actualité du moment (au_programme) ;
  - le modèle est Gemma 3 sur Cloudflare Workers AI, jamais la clé gratuite Gemini de l'app (ia).
"""
import difflib
import base64, datetime, json, os, re, subprocess, sys, time, unicodedata, urllib.error, urllib.parse, urllib.request
from zoneinfo import ZoneInfo

RACINE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ETAT = os.path.join(RACINE, os.environ.get('FLIT_ETAT', 'etat'))  # essai_local.sh : etat_local, jamais versionné
PARIS = ZoneInfo('Europe/Paris')
# Prévue pour 7 jours (du 05/12 au 11/12), PROLONGÉE sans date de fin par le fondateur le 08/12/2026. Une date ici l'arrête de nouveau.
FIN = None
TIKTOK = 'spc_SqKByie2TVqRd3jF32FV'      # flitquiz1
INSTAGRAM = 'spc_xlJygSf74qcXdApCdW7UI'  # quiz_flit_app
LINKEDIN = 'spc_cvUL4E3YDBoxp3ys5dE'     # page Flitnco (connectée dans Post for Me ; l'autre compte LinkedIn est un profil personnel : jamais)
UA = 'FlitContenus/1.0 (https://flitnco.com)'
MOIS = ['JANVIER', 'FÉVRIER', 'MARS', 'AVRIL', 'MAI', 'JUIN', 'JUILLET', 'AOÛT', 'SEPTEMBRE', 'OCTOBRE', 'NOVEMBRE', 'DÉCEMBRE']
TIRETS = re.compile(r'[‐‒–—―]| - ')
PLAFOND_APPELS = 80  # appels au modèle par jour de publication : un filet, le vrai plafond est celui des Neurons (NEURONES_JOUR)


def secret(nom):
    v = os.environ.get(nom, '').strip()
    if not v:
        sys.exit(f'secret manquant : {nom}')
    return v


class Attendu(RuntimeError):
    """Une cause ATTENDUE pour laquelle un passage ne peut rien faire : quota du modèle épuisé, pas de photo libre, faits non recoupés, aucun
    événement. Le passage finit en vert et la cause va dans l'état du jour (passage.py). Tout le reste (KeyError, jeton refusé, rendu cassé,
    Post for Me en panne) est un défaut et reste rouge : ne lever Attendu que pour une cause nommée ici."""


class QuotaEpuise(Attendu):
    """Le quota gratuit du modèle est épuisé pour aujourd'hui : plus aucun appel ne peut aboutir avant 00:00 UTC (1 h à Paris l'hiver)."""


def maintenant():
    """L'heure de Paris (un seul endroit, pour que les tests la posent)."""
    return datetime.datetime.now(PARIS)


def aujourdhui():
    force = os.environ.get('FLIT_JOUR', '').strip()
    return datetime.date.fromisoformat(force) if force else maintenant().date()


def cle_jour(d=None):
    d = d or aujourdhui()
    return f'{d.day:02d}{d.month:02d}'


def date_longue(d=None):
    d = d or aujourdhui()
    return f'{"1ER" if d.day == 1 else d.day} {MOIS[d.month - 1]}'


# Le calendrier. Fondateur, 26/12/2026 : « generer le moins de video viral pubs et documentaire en les programmant pour leur publication chaque
# jour avec en plus des carousel ». Un post par jour, UN seul contenu, le même sur chaque réseau (jamais deux posts le même jour sur un réseau).
# Cette décision remplace celle du 08/12 (« il ne faut pas poster tous les jours », quatre à six posts par jour divisaient les vues). Lundi = 0.
#   lundi, mercredi, vendredi, dimanche : un carrousel de l'actu du moment (le vendredi : « 4 bonnes nouvelles culture ») ;
#   mardi, samedi : un film du castor (etat/films_castor.json, castor.py) ;
#   jeudi : le documentaire « D'où ça vient ? » (doc_envoi.py).
# Un film pas prêt : un carrousel prend sa place. Un carrousel impossible : une vidéo de la réserve, à partir de 14 h (jour.py).
# Les vidéos d'actualité montées (video_info, video_evenement) sont sorties de la grille : elles ne se lancent plus qu'à la main.
# Toujours vrai (fondateur, 15/12/2026) : aucun fait insolite, un carrousel ne parle que de l'actualité du moment.
CALENDRIER = {0: 'carrousel', 1: 'castor', 2: 'carrousel', 3: 'documentaire', 4: 'carrousel_vendredi', 5: 'castor', 6: 'carrousel'}
FORMATS = ('carrousel', 'carrousel_vendredi', 'castor', 'documentaire', 'video_info', 'video_evenement', 'video_reserve')  # les trois derniers : à la main seulement


def au_programme(d=None):
    """Le contenu prévu ce jour là, ou None (jour sans post). FLIT_FORMAT force un contenu, pour un essai ou une relance à la main."""
    force = os.environ.get('FLIT_FORMAT', '').strip()
    if force in FORMATS:
        return force
    d = d or aujourdhui()
    return CALENDRIER.get(d.weekday())


def prevu(*formats):
    """Vrai si l'un de ces contenus est au programme aujourd'hui ; sinon le dit dans le journal (le job s'arrête sans rien faire)."""
    p = au_programme()
    if p in formats:
        return True
    log(f'pas de {" ni de ".join(formats)} aujourd’hui (au programme : {p or "rien, jour sans post"})')
    return False


def en_service():
    d = aujourdhui()
    if FIN and d > FIN:
        print(f'La chaîne automatique s’est arrêtée le {FIN:%d/%m/%Y} (date de fin voulue par le fondateur) : rien à faire.')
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


def noter_passage(quoi, cause):
    """Garde dans l'état du jour pourquoi un passage n'a rien publié ; le bilan du soir le dit au fondateur. La même cause ne prend qu'une ligne."""
    e = etat_lire()
    passages = e.setdefault('passages', [])
    heure, cause = f'{maintenant():%H h %M}', str(cause)[:300]
    if passages and (passages[-1]['quoi'], passages[-1]['cause']) == (quoi, cause):
        passages[-1].update(dernier=heure, fois=passages[-1].get('fois', 1) + 1)
    else:
        passages.append({'heure': heure, 'quoi': quoi, 'cause': cause})
    e['passages'] = passages[-40:]
    etat_ecrire(e)


def etape(nom, faire):
    """Résultat d'une étape du jour gardé dans sortie/JJMM/etapes : une relance ne refait (ni ne repaie en appels au modèle) que ce qui manque."""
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

def en_texte(v, sep=' '):
    """Un champ texte rendu par le modèle, quelle que soit sa forme : SEA-LION rend parfois une LISTE de phrases ou de noms à la place
    d'une chaîne (essai GitHub du 08/12 : la rédaction plantait trois fois de suite). Une liste est jointe, un nombre écrit, le reste vide."""
    if isinstance(v, str):
        return v
    if isinstance(v, (list, tuple)):
        return sep.join(en_texte(x, sep) for x in v if isinstance(x, (str, int, float))).strip()
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        return str(v)
    return ''


def sans_tirets(t):
    """Aucun tiret montré (règle du fondateur) : les tirets longs deviennent des virgules, les traits d'union des espaces."""
    if t is None:
        return t
    t = en_texte(t)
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
        raise Attendu('titre absent ou trop long')
    return morceaux


_MOT = r"[A-Za-zÀ-ÖØ-öø-ÿ]+"
# des mots courants qu'un article écrit parfois avec une majuscule (un titre, une citation : « Ton marché », essai du 06/12)
_COURANTS = set('''votre notre leur leurs vous nous elle elles ils chaque toute toutes tous tout cette celui celle ceux comme avec
pour dans sans sous vers chez mais donc puis alors ainsi aussi encore enfin depuis pendant avant apres après entre selon quand
comment pourquoi quel quelle quels quelles voici voila voilà bien plus moins tres très trop rien jamais toujours souvent ville
place grand grande petit petite nouveau nouvelle premier première dernier dernière annee année jour jours fete fête fetes fêtes
marche marché marches marchés musee musée'''.split())
_DEBUTS_NOM = {'le', 'la', 'les', 'un', 'une', 'des', 'du', 'de', 'au', 'aux', 'ce', 'cet', 'cette', 'ces', 'pour', 'en', 'il', 'elle',
               'sa', 'son', 'ses', 'leur', 'et', 'mais', 'avec', 'dans', 'sur', 'apres', 'après', 'avant', 'depuis', 'grâce', 'grace',
               # un titre d'article (« Pourquoi Mercure a un champ magnétique ») n'est pas un nom propre (essai du Short, 11/12/2026)
               'pourquoi', 'comment', 'quand', 'voici', 'voilà', 'quel', 'quelle', 'quels', 'quelles'}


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


ELISIONS = {'l', 'd', 'j', 'm', 'n', 's', 't', 'c', 'qu', 'jusqu', 'lorsqu', 'puisqu', 'presqu', 'quelqu', 'aujourd', 'hui'}
MOTS_PERMIS = {'flit', 'quiz', 'shorts', 'short', 'streaming', 'podcast', 'podcasts', 'blockbuster', 'blockbusters', 'spin', 'biopic', 'biopics',
               'remake', 'remakes', 'reboot', 'thriller', 'thrillers', 'western', 'westerns', 'sitcom', 'showrunner', 'casting', 'box', 'office'}


def mots_inconnus(textes, references):
    """Les mots d'un texte LU que rien ne connaît : ni le dictionnaire français, ni les articles (11/12/2026 : « une sonde s'approché de
    Mercure », lu par la voix du premier Short). Sans dictionnaire, `accentuer` devine les accents d'après les seuls articles, et c'est
    ainsi que la faute est née sur le Mac : cette vérification EXIGE donc le dictionnaire (paquet wfrench des jobs GitHub, ou FLIT_DICO)
    et lève une erreur s'il manque, au lieu de laisser passer. Un mot à majuscule hors début de phrase est un nom propre : pas jugé.
    Un mot accentué par erreur à la place d'un mot courant (« approché » pour « approche ») existe dans le dictionnaire : il est attrapé
    par l'autre règle, un participe passé juste après un pronom réfléchi sans auxiliaire (« s'approché », « se séparé »)."""
    d = dico()
    if not d:
        raise RuntimeError('dictionnaire français absent (paquet wfrench, ou FLIT_DICO) : le texte lu ne peut pas être vérifié')
    connus = {w.lower() for t in references for w in re.findall(r"[A-Za-zÀ-ÿŒœ]+", t or '')}
    fautes = []
    for texte in textes:
        for m in re.finditer(r"[A-Za-zÀ-ÿŒœ]+", texte or ''):
            w = m.group(0)
            debut = not texte[:m.start()].strip(' «"\'’(') or texte[:m.start()].rstrip(' «"(')[-1:] in '.!?:'
            if len(w) < 4 or w.lower() in ELISIONS or w.lower() in MOTS_PERMIS or (w[0].isupper() and not debut):
                continue
            if w.lower() not in d and w.lower() not in connus and w.lower().rstrip('s') not in d:
                fautes.append(w)
        # « s'approché de », « se séparé » : un participe passé en é collé à un pronom réfléchi, sans « est » ni « a » entre les deux
        for m in re.finditer(r"\b(?:s['’]|se |me |m['’]|te |t['’])([a-zà-ÿ]+é)\b(?! par)", texte or ''):
            fautes.append(m.group(0))
    return list(dict.fromkeys(fautes))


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
                      r"shit\w*|cocks?|boobs?|nude|naked|horny|anal|anus|blowjob|"
                      # les jeux d'argent (coordination, 26/12/2026 : une diapo vantait les 3 millions d'un pari gagnant) ; « paris » en minuscules, hors
                      # mot dièse et adresse : la ville garde sa capitale
                      r"casinos?|poker|jackpots?|bookmakers?|loterie|loto|euromillions?|parieu\w+|pari[ée](?:e|s|es|r)?|jeux? d['’]argent|jeux? de hasard|"
                      r"pari (?:gagn\w+|sportif|perdu)|(?:suite d['’]|remport\w+ |gagn\w+ )un pari|(?-i:(?<![#/\w])paris(?= sportifs| en ligne| truqu\w+| gagn\w+))|"
                      r"(?-i:(?<=[Ll]es )paris|(?<=[Dd]es )paris)|mis[ée]\w* (?:une |de l['’])?(?:grosse |forte )?(?:somme|argent|fortune))\b", re.I)

# Ce que Flit ne dit plus (26/12/2026) : le serveur annonce 5 509 questions, pas 40 000, et des réponses fausses ont été lues dans le stock.
# Refusé à la dernière porte, sur tous les réseaux et pour tous les formats, films et réserve compris.
PERIME = re.compile(r"\b(\d+(?:[   .]\d{3})* questions|\d* ?questions v[ée]rifi[ée]es|v[ée]rifi\w+ (?:chaque|toutes les|tes|les|vos) r[ée]ponses?)\b", re.I)


def sensible(texte):
    """Le mot sensible que touche `texte`, ou None. Jamais levé, par aucune série."""
    m = SENSIBLE.search(texte or '')
    return m.group(0) if m else None


def verifier_sensible(*textes):
    """Arrête l'envoi si un texte touche un mot sensible."""
    for t in textes:
        mot = sensible(t if isinstance(t, str) else json.dumps(t, ensure_ascii=False))
        if mot:
            raise Attendu(f'sujet sensible (« {mot} ») : rien n’est envoyé')
        faux = PERIME.search(t if isinstance(t, str) else json.dumps(t, ensure_ascii=False))
        if faux:
            raise Attendu(f'promesse que Flit ne tient pas (« {faux.group(0)} ») : rien n’est envoyé')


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


# ---------- le modèle : Gemma 3 sur Cloudflare Workers AI ----------

# Fondateur, 08/12/2026 : « utiliser le modèle Cloudflare Gemma 3 à la place de la clé free tier ». La clé gratuite Gemini sert l'app EN
# TEMPS RÉEL (fondateur, 05/12 : « tu ne dois pas épuiser le quota par minute, l'application tourne dessus ») : la chaîne ne l'appelle
# plus jamais, ni pour écrire, ni pour regarder une photo ou la vidéo finie. Elle appelle Gemma sur Workers AI. Essai réel du 08/12 sur
# le compte : `@cf/google/gemma-3-12b-it` est refusé (403, code 5018, « This account is not allowed to access »), retiré du catalogue ;
# le seul Gemma 3 servi est SEA-LION v4 (`@cf/aisingapore/gemma-sea-lion-v4-27b-it`, un Gemma 3 27B d'AI Singapore) : il écrit un
# français correct, mais n'accepte PAS d'image sur Workers AI (400). Le texte va donc à Gemma 3, et les images (choix des photos, relecture
# de la vidéo finie) à Gemma 4 (`@cf/google/gemma-4-26b-a4b-it`), sans sa réflexion (`enable_thinking` coupé : sinon il dépense tous ses
# jetons à réfléchir et rend un contenu vide). Gemma 4 sert aussi de dernier recours au texte. FLIT_CF_MODELES et FLIT_CF_MODELES_IMAGES
# pour changer.
# Workers AI se paie en Neurons : 10 000 gratuits par jour et par COMPTE Cloudflare, remis à zéro à 00:00 UTC. Le serveur de Flit en
# garde 9 000 pour ses joueurs gratuits (le troisième maillon du sujet tapé) sur SON compte : sur le même compte, la chaîne prendrait leur
# place sans que le serveur le sache. D'où un plafond propre à la chaîne (NEURONES_JOUR), compté avec les jetons que Cloudflare rend, et
# le conseil d'un compte Cloudflare à part pour les contenus.
CF_API = 'https://api.cloudflare.com/client/v4/accounts'
GEMMA_3, GEMMA_4 = '@cf/aisingapore/gemma-sea-lion-v4-27b-it', '@cf/google/gemma-4-26b-a4b-it'
MODELES = [m.strip() for m in (os.environ.get('FLIT_CF_MODELES') or f'{GEMMA_3},{GEMMA_4}').split(',') if m.strip()]
MODELES_IMAGES = [m.strip() for m in (os.environ.get('FLIT_CF_MODELES_IMAGES') or GEMMA_4).split(',') if m.strip()]
SANS_REFLEXION = {GEMMA_4}  # modèles qui réfléchissent avant de répondre : la réflexion est coupée
# Neurons par MILLION de jetons (entrée, sortie), page des tarifs de Workers AI relevée le 08/12/2026, recoupée par l'essai réel (SEA-LION :
# 105 et 78 jetons = 7,29 Neurons, comme rendu par Cloudflare). Sert à l'estimation avant l'appel ; le compte retient le chiffre que
# Cloudflare rend (`usage.neurons`). Un modèle sans prix n'est pas appelé.
PRIX = {GEMMA_3: (31876, 50488), GEMMA_4: (9091, 27273), '@cf/google/gemma-3-12b-it': (31371, 50560)}
NEURONES_JOUR = int(os.environ.get('FLIT_CF_NEURONES_JOUR') or 4000)
JETONS_IMAGE = 260   # Gemma 3 lit une image en 256 jetons
SORTIE = 4096        # Workers AI rend 256 jetons si on ne dit rien : un script de vidéo en demande 2 000 à 3 000
INTERVALLE = 3       # secondes entre deux appels (Workers AI en permet 300 par minute)
_dernier_appel = [0.0]
_ecartes = set()      # modèles retirés ou refusés : écartés jusqu'à la fin du processus
_sans_images = [False]  # le modèle a refusé les images : les choix de photos se font sur le nom des fichiers


def neurones(modele, entree, sortie):
    e, s = PRIX[modele]
    return (max(0, entree) * e + max(0, sortie) * s) / 1_000_000


def _registre():
    return os.path.join(ETAT, 'neurones.json')


def neurones_du_jour():
    """Les Neurons que la chaîne a dépensés aujourd'hui (jour UTC, celui de Cloudflare)."""
    p = _registre()
    jour = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    return float((json.load(open(p)) if os.path.exists(p) else {}).get(jour, 0.0))


def _quota():
    return os.path.join(ETAT, 'quota.json')


def noter_quota(raison, plafond=None):
    """Le quota du jour est épuisé : les passages suivants ne refont pas un travail voué à l'échec (24/12/2026 : cinq passages de dix minutes).
    Jour UTC, celui de Cloudflare. `plafond` : le plafond de la chaîne qui a arrêté l'appel ; le relever (FLIT_CF_NEURONES_JOUR) rouvre le jour."""
    os.makedirs(ETAT, exist_ok=True)
    json.dump({'jour': datetime.datetime.now(datetime.timezone.utc).date().isoformat(), 'raison': raison, 'plafond': plafond,
               'heure': f'{maintenant():%H h %M}', 'quand': maintenant().isoformat()}, open(_quota(), 'w'), ensure_ascii=False, indent=1)


REDEMANDER = datetime.timedelta(hours=3)


def quota_epuise():
    """La raison pour laquelle le modèle ne répondra plus aujourd'hui, ou None. Un refus de Cloudflare se redemande trois heures après (25/12/2026 : un
    seul refus à 6 h 49 a fermé la journée) ; le plafond propre à la chaîne tient jusqu'à minuit UTC."""
    if not os.path.exists(_quota()):
        return None
    q = json.load(open(_quota()))
    if q.get('jour') != datetime.datetime.now(datetime.timezone.utc).date().isoformat() or q.get('plafond') not in (None, NEURONES_JOUR):
        return None
    if q.get('plafond') is None and q.get('quand') and maintenant() - datetime.datetime.fromisoformat(q['quand']) >= REDEMANDER:
        return None
    return q.get('raison')


def _plus_de_quota(raison, plafond=None):
    noter_quota(raison, plafond)
    return QuotaEpuise(raison)


def _compter(n, modele):
    p = _registre()
    jour = datetime.datetime.now(datetime.timezone.utc).date().isoformat()
    r = json.load(open(p)) if os.path.exists(p) else {}
    r[jour] = round(r.get(jour, 0.0) + n, 2)
    os.makedirs(ETAT, exist_ok=True)
    json.dump(dict(sorted(r.items())[-30:]), open(p, 'w'), indent=1)
    e = etat_lire(); e['appels_ia'] = e.get('appels_ia', 0) + 1; e.setdefault('modeles', {})
    e['modeles'][modele] = e['modeles'].get(modele, 0) + 1; e['neurones'] = round(e.get('neurones', 0) + n, 2); etat_ecrire(e)


def lire_json(texte):
    """Gemma ne sait pas forcer le JSON : il l'entoure parfois de texte ou de balises ```json, ou laisse une virgule avant } ou ]."""
    t = texte.strip()
    for essai in (t, re.sub(r',\s*([}\]])', r'\1', t)):
        try:
            return json.loads(essai)
        except json.JSONDecodeError:
            pass
        m = re.search(r'```(?:json)?\s*(\{.*\}|\[.*\])\s*```', essai, re.S)
        if m:
            try:
                return json.loads(m.group(1))
            except json.JSONDecodeError:
                pass
        a, b = essai.find('{'), essai.rfind('}')
        if a >= 0 and b > a:
            try:
                return json.loads(essai[a:b + 1])
            except json.JSONDecodeError:
                pass
    raise json.JSONDecodeError('aucun JSON', t, 0)


def _texte_de(d):
    """Le texte d'une réponse de Workers AI (deux formes : `response`, ou `choices` comme l'API d'OpenAI) et ses jetons comptés."""
    res = d.get('result') if isinstance(d.get('result'), dict) else d
    texte = res.get('response')
    if texte is None:
        texte = (((res.get('choices') or [{}])[0]).get('message') or {}).get('content')
    usage = res.get('usage') or d.get('usage') or {}
    return texte, usage


def _demander(modele, contenu, temperature, sortie):
    url = f"{CF_API}/{urllib.parse.quote(secret('CLOUDFLARE_ACCOUNT_ID'))}/ai/run/{modele}"
    corps = {'messages': [{'role': 'user', 'content': contenu}], 'max_tokens': sortie, 'temperature': temperature}
    if modele in SANS_REFLEXION:
        corps['chat_template_kwargs'] = {'enable_thinking': False}
    r = urllib.request.Request(url, data=json.dumps(corps).encode(), headers={
        'Content-Type': 'application/json', 'Authorization': f"Bearer {secret('CLOUDFLARE_AI_TOKEN')}", 'User-Agent': UA})
    return json.loads(urllib.request.urlopen(r, timeout=300).read())


def ia(prompt, images=None, temperature=0.5, essais=8, cle_liste=None, sortie=SORTIE):
    """Un objet JSON écrit par Gemma 3 (Workers AI). `images` : des JPEG (octets), lus par le modèle s'il les accepte ; sinon il juge sur
    le texte (les consignes nomment chaque image par son fichier). Lève une erreur si le modèle ne répond pas : rien n'est publié."""
    if quota_epuise():
        raise QuotaEpuise(quota_epuise())
    e = etat_lire()
    if e.get('appels_ia', 0) >= PLAFOND_APPELS:
        raise QuotaEpuise(f'plafond de {PLAFOND_APPELS} appels au modèle atteint aujourd’hui')
    consigne = prompt + '\n\nRéponds UNIQUEMENT par l’objet JSON demandé, sans texte autour.'
    derniere = None
    for k in range(essais):
        avec_images = bool(images) and not _sans_images[0]
        dispo = [m for m in (MODELES_IMAGES if avec_images else MODELES) if m not in _ecartes and m in PRIX]
        if not dispo and avec_images:  # aucun modèle qui lit les images : le choix se fait sur le nom des fichiers
            _sans_images[0], avec_images = True, False
            dispo = [m for m in MODELES if m not in _ecartes and m in PRIX]
        if not dispo:
            break
        m = dispo[0]
        texte_prompt = consigne if avec_images or not images else (
            consigne + '\n\n(Les images ne sont pas jointes : décide d’après le nom de chaque fichier, et ne garde que ce qu’il nomme clairement.)')
        contenu = ([{'type': 'text', 'text': texte_prompt}] + [{'type': 'image_url', 'image_url': {
            'url': 'data:image/jpeg;base64,' + base64.b64encode(i).decode()}} for i in images]) if avec_images else texte_prompt
        estime = neurones(m, len(texte_prompt) // 3 + (JETONS_IMAGE * len(images) if avec_images else 0), 1200)
        if neurones_du_jour() + estime > NEURONES_JOUR:
            raise _plus_de_quota(f'plafond de {NEURONES_JOUR} Neurons du jour atteint (Cloudflare) : rien de plus aujourd’hui', NEURONES_JOUR)
        attente = _dernier_appel[0] + INTERVALLE - time.time()
        if attente > 0:
            time.sleep(attente)
        _dernier_appel[0] = time.time()
        try:
            d = _demander(m, contenu, temperature, sortie)
        except urllib.error.HTTPError as ex:
            corps_err = ex.read()[:800].decode('utf-8', 'replace')
            derniere = f'{m} {ex.code} {corps_err[:200]}'
            bas = corps_err.lower()
            if ex.code in (401, 403) and ('not allowed to access' in bas or '5018' in bas):  # le modèle est fermé au compte, pas le jeton
                log(f'{m} fermé à ce compte Cloudflare ({ex.code}) : modèle suivant')
                _ecartes.add(m)
                continue
            if ex.code in (401, 403):
                raise RuntimeError(f'Cloudflare refuse le jeton ({ex.code}) : vérifier CLOUDFLARE_ACCOUNT_ID et CLOUDFLARE_AI_TOKEN')
            if ex.code == 429 and ('neuron' in bas or 'allocation' in bas or 'daily' in bas):
                raise _plus_de_quota('Neurons gratuits du jour épuisés sur ce compte Cloudflare : rien de plus aujourd’hui')
            if avec_images and ex.code in (400, 413, 422):
                log(f'{m} refuse les images ({ex.code}) : modèle suivant, sinon choix sur le nom des fichiers ;', ' '.join(corps_err.split())[:200])
                if len([x for x in MODELES_IMAGES if x not in _ecartes]) > 1:
                    _ecartes.add(m)
                else:
                    _sans_images[0] = True
                continue
            if ex.code in (400, 422) and 'max_tokens' in bas and sortie > 2048:
                sortie = 2048
                continue
            if ex.code == 404 or (ex.code == 400 and ('model' in bas and ('not found' in bas or 'no such' in bas or 'deprecat' in bas))):
                log(f'{m} indisponible chez Cloudflare ({ex.code}) : modèle suivant')
                _ecartes.add(m)
                continue
            if ex.code in (429, 500, 502, 503, 504) and k < essais - 1:
                log(f'Cloudflare : {m} {ex.code}, pause d’une minute')
                time.sleep(60)
                continue
            if ex.code in (400, 422):
                raise RuntimeError(f'demande refusée par Cloudflare : {derniere}')
        except (urllib.error.URLError, TimeoutError, OSError, json.JSONDecodeError) as ex:
            derniere = f'{m} {ex!r}'[:200]
        else:
            texte, usage = _texte_de(d)
            entree = usage.get('prompt_tokens') if isinstance(usage.get('prompt_tokens'), int) else len(texte_prompt) // 3
            sortis = usage.get('completion_tokens') if isinstance(usage.get('completion_tokens'), int) else len(str(texte or '')) // 3
            n = usage.get('neurons')
            _compter(float(n) if isinstance(n, (int, float)) else neurones(m, entree, sortis), m)
            try:
                v = texte if isinstance(texte, (dict, list)) else lire_json(str(texte or ''))
                if isinstance(v, list) and cle_liste:  # « JSON : {"phrases": [...]} » : le modèle rend parfois la liste seule
                    v = {cle_liste: v}
                elif isinstance(v, list) and len(v) == 1 and isinstance(v[0], dict):
                    v = v[0]
                if not isinstance(v, dict):
                    raise ValueError(f'réponse de forme inattendue ({type(v).__name__})')
                return v
            except (ValueError, json.JSONDecodeError) as ex:
                derniere = f'{m} JSON illisible : {str(texte)[:120]!r}'
                temperature = max(0.1, temperature - 0.15)  # une réponse illisible se redemande plus sage
        if k < essais - 1:
            log(f'modèle : {derniere[:90]}, nouvel essai')
            time.sleep(min(60, 10 * (k + 1)))
    raise Attendu(f'le modèle n’a pas répondu : {derniere}')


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
    if quand <= maintenant() + datetime.timedelta(minutes=3):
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


def posts_du_jour():
    """Tous les posts du jour (heure de Paris) déjà programmés ou publiés sur Post for Me, par la chaîne ou à la main : [(heure, id, comptes)]."""
    d = aujourdhui()
    sortie = []
    for p in pfm('GET', '/v1/social-posts?limit=100').get('data', []):
        quand = p.get('scheduled_at') or p.get('created_at')      # un post parti tout de suite n'a pas d'heure programmée
        if not quand or p.get('status') not in ('scheduled', 'processing', 'processed'):
            continue
        t = datetime.datetime.fromisoformat(quand.replace('Z', '+00:00')).astimezone(PARIS)
        if t.date() == d:
            sortie.append((t, p['id'], [s['id'] if isinstance(s, dict) else s for s in p.get('social_accounts') or []]))
    return sortie


def posts_tiktok_du_jour():
    """Les posts TikTok du jour : [(heure, id)]."""
    return [(t, i) for t, i, comptes in posts_du_jour() if TIKTOK in comptes]


def posts_depuis(iso):
    """Les posts de la chaîne créés sur Post for Me depuis cet instant (UTC, ISO) : un envoi coupé en route a peut être tout de même abouti."""
    depuis = datetime.datetime.fromisoformat(iso.replace('Z', '+00:00')) - datetime.timedelta(minutes=1)
    return [p for p in pfm('GET', '/v1/social-posts?limit=50').get('data', []) if p.get('created_at') and p.get('status') != 'deleted'
            and datetime.datetime.fromisoformat(p['created_at'].replace('Z', '+00:00')) >= depuis]


def creneau_tiktok(preferes, ecart_heures=1):
    """Fondateur, 05/12/2026 : chaque contenu part AUSSI sur TikTok, plus de place sautée (l'ancienne règle des deux posts par jour est levée).
    Le premier créneau préféré à `ecart_heures` des posts TikTok du jour ; sinon le premier quart d'heure libre après lui ; sinon tout de suite.
    Rend (heure UTC ISO, ou None pour tout de suite) et la raison."""
    deja = posts_tiktok_du_jour()
    d = aujourdhui()
    a_present = maintenant()

    def libre(q, ecart):
        return q > a_present + datetime.timedelta(minutes=5) and all(abs((q - t).total_seconds()) >= ecart * 3600 for t, _ in deja)
    for ecart in (ecart_heures, ecart_heures / 2):
        for h, m in preferes:
            q = datetime.datetime(d.year, d.month, d.day, h, m, tzinfo=PARIS)
            if libre(q, ecart):
                return heure_utc(h, m), f'{h} h {m:02d}'
    h, m = preferes[0]
    q = max(datetime.datetime(d.year, d.month, d.day, h, m, tzinfo=PARIS), a_present + datetime.timedelta(minutes=10))
    fin = datetime.datetime(d.year, d.month, d.day, 23, 50, tzinfo=PARIS)
    while q <= fin:
        if libre(q, 0.5):
            return q.astimezone(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), f'{q:%H h %M} (créneaux préférés pris)'
        q += datetime.timedelta(minutes=15)
    if a_present.date() < d:      # un jour à venir : « tout de suite » publierait aujourd'hui le post d'un autre jour
        raise Attendu(f'aucun créneau TikTok libre le {d:%d/%m} au soir')
    return None, 'tout de suite (aucun créneau libre ce soir)'

def tenter(erreurs, reseau, faire):
    """Un réseau qui refuse ne bloque pas les autres (fondateur, 15/12/2026 : chaque post part sur Instagram, TikTok, YouTube ET LinkedIn).
    Rend le résultat de `faire()`, ou None après avoir noté l'erreur dans `erreurs[reseau]` (journal puis rapport du bilan)."""
    try:
        return faire()
    except Exception as x:
        erreurs[reseau] = str(x)[:300]
        log(f'{reseau} : REFUSÉ, les autres réseaux continuent :', erreurs[reseau])
        return None


def reseaux_voulus():
    """Les réseaux d'un lancement À LA MAIN limité à certains d'entre eux (FLIT_RESEAUX, « youtube » ou « youtube,linkedin ») ; vide : aucune
    limite. Fondateur, 15/12/2026 : le premier montage vidéo part sur YouTube SEUL le jour où le carrousel est déjà sur les trois autres."""
    return {r.strip().lower() for r in os.environ.get('FLIT_RESEAUX', '').split(',') if r.strip()}


def reseau_voulu(nom):
    voulus = reseaux_voulus()
    return not voulus or nom in voulus


def parti(pub):
    """Vrai si ce contenu est VRAIMENT parti (ou programmé) sur un réseau : ni un essai, ni un réseau éteint, ni rien. Un lancement limité à
    des réseaux ne regarde que ceux-là : une vidéo partie sur YouTube seul est publiée (« un sujet déjà publié ne repasse pas »)."""
    return any(en_ligne((pub or {}).get(r)) not in (None, 'essai', 'eteint') for r in ('tiktok', 'instagram', 'youtube', 'linkedin') if reseau_voulu(r))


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
