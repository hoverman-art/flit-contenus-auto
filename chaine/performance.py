"""Le post phare et son concept (fondateur, 07/12/2026) : « quand un post TikTok ou Instagram fait plus de likes que les autres, il faut
l'analyser pour suivre son concept sur la vidéo suivante, et suivre une suite logique de posts ».

TikTok range ses vidéos par les mots qu'elles portent : la légende, le texte à l'écran et la voix (transcrite). Un post qui reprend le
concept et le vocabulaire du post qui a plu va vers le même public. Chaque jour :
  1. les likes, partages, enregistrements et commentaires des posts des 7 derniers jours (Post for Me, comptes flitquiz1 et quiz_flit_app) ;
  2. le post phare : parmi les posts qui font au moins DEUX FOIS l'interaction médiane de leur réseau, et au moins 5 (en dessous, c'est du
     bruit), celui qui a pris le plus VITE (interactions par heure de vie, la vie comptée jusqu'à 72 h) : le biathlon du 06/12, 20 likes
     en 13 h, passe devant les tunnels de lave, 28 likes en 5 jours (fondateur, 07/12 : « le post biathlètes françaises a bien marché ») ;
  3. son concept, analysé UNE fois par Gemini (clé gratuite, modèles de la chaîne seulement) en le comparant aux posts qui n'ont pas pris ;
  4. le concept oriente les posts suivants : le choix des histoires du carrousel, l'ordre des événements de la vidéo, l'angle de
     l'accroche et les mots clés (légende, titre, voix). Jamais un fait : un mot clé ne s'écrit que s'il est vrai pour le nouveau sujet.
La suite logique : tant qu'aucun post ne fait mieux, le concept reste et chaque post qui le suit s'ajoute à sa série ; dès qu'un post le
dépasse, c'est lui qui donne le concept. Un post plus vieux que 7 jours sort de la fenêtre et rend la main.
La vidéo de suite (fondateur, 07/12 : « la vidéo peut porter sur ce sujet ») : tant que le succès a moins de 3 jours, la vidéo du soir peut
en donner la SUITE, une fois par succès, si un média au moins en raconte du NEUF depuis le post, recoupé avec une seconde source
(chaine/evenement.py).
Sans Post for Me ou sans Gemini, la chaîne publie comme avant : le concept guide, il ne bloque jamais.
Usage (essai) : python3 chaine/performance.py"""
import datetime, json, os, re, statistics, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from commun import ETAT, INSTAGRAM, TIKTOK, aujourdhui, gemini, log, normaliser, pfm, sans_tirets

FICHIER = os.path.join(ETAT, 'concept.json')
FENETRE_JOURS = 7
AGE_MINI_H = 12       # un post de quelques heures n'a pas encore eu sa chance
SEUIL_ABSOLU = 5      # avec 0 à 3 likes partout, un post à 4 n'est pas un succès, c'est du bruit
SEUIL_RELATIF = 2.0   # « plus de likes que les autres » : au moins deux fois la médiane de son réseau
PLEINE_VIE_H = 72     # TikTok pousse un post surtout ses trois premiers jours : au delà, ses likes ne montent presque plus
SUITE_H = 72          # un succès de plus de trois jours n'appelle plus de vidéo de suite
RESEAUX = {'tiktok': TIKTOK, 'instagram': INSTAGRAM}
VIDES = set('''le la les l un une des du de d au aux a à en et ou sur sous pour par avec dans ce cet cette ces son sa ses leur leurs
qui que quoi dont est sont plus tres tout tous toute toutes jour jours ans annee fete festival exposition edition
francais francaise francaises france monde equipe sport sports victoire record saison'''.split())


def interactions(m):
    """Les likes, et ce qui pèse plus qu'un like (partager, enregistrer, commenter) compté double."""
    m = m or {}
    return (m.get('likes') or 0) + 2 * ((m.get('comments') or 0) + (m.get('shares') or 0) + (m.get('saved') or m.get('favorites') or 0))


def mesurer(limite=50):
    """Les posts des deux comptes avec leurs chiffres : [{reseau, date (UTC), likes, vues, partages, enregistrements, commentaires,
    score, legende, url}]."""
    posts = []
    for reseau, compte in RESEAUX.items():
        try:
            flux = pfm('GET', f'/v1/social-account-feeds/{compte}?expand=metrics&limit={limite}').get('data') or []
        except Exception as x:
            log(f'chiffres {reseau} illisibles :', str(x)[:160])
            continue
        for p in flux:
            if not p.get('posted_at'):
                continue
            m = p.get('metrics') or {}
            posts.append({'reseau': reseau, 'date': p['posted_at'], 'likes': m.get('likes') or 0,
                          'vues': m.get('video_views') or m.get('views') or 0, 'partages': m.get('shares') or 0,
                          'enregistrements': m.get('saved') or m.get('favorites') or 0, 'commentaires': m.get('comments') or 0,
                          'score': interactions(m), 'legende': re.sub(r'\s+', ' ', p.get('caption') or '').strip()[:600],
                          'url': p.get('platform_url') or ''})
    return posts


def _date(p):
    return datetime.datetime.fromisoformat(p['date'].replace('Z', '+00:00'))


def classer(posts, maintenant):
    """Règle pure : par réseau, les posts de la fenêtre (assez vieux pour être jugés), chacun avec son rapport à la médiane de son
    réseau. Rend (le post phare ou None, {réseau: médiane}, les posts jugés triés du meilleur au moins bon)."""
    juges, medianes = [], {}
    for reseau in RESEAUX:
        fen = [p for p in posts if p['reseau'] == reseau
               and datetime.timedelta(hours=AGE_MINI_H) <= maintenant - _date(p) <= datetime.timedelta(days=FENETRE_JOURS)]
        if len(fen) < 3:  # deux posts ne font pas une médiane
            continue
        med = statistics.median(p['score'] for p in fen)
        medianes[reseau] = med
        juges += [{**p, 'rapport': round(p['score'] / max(med, 1), 2)} for p in fen]
    juges.sort(key=lambda p: (p['rapport'], p['score']), reverse=True)
    succes = [p for p in juges if p['score'] >= SEUIL_ABSOLU and p['rapport'] >= SEUIL_RELATIF]
    vie = lambda p: min(max((maintenant - _date(p)).total_seconds() / 3600, AGE_MINI_H), PLEINE_VIE_H)
    phare = max(succes, key=lambda p: (p['score'] / vie(p), p['date']), default=None)  # le plus vite monté, à égalité le plus récent
    return phare, medianes, juges


def cle_post(p):
    return f"{p['reseau']}:{p['date'][:16]}"


def analyser(phare, juges):
    """Le concept du post phare, comparé aux posts qui n'ont pas pris (UN appel Gemini)."""
    flops = [p for p in reversed(juges) if p is not phare and cle_post(p) != cle_post(phare)][:4]
    d = gemini(f"""Tu es le stratège des réseaux sociaux de Flit, une application mobile de quiz de culture TERRITORIALE (les lieux, les villes,
les régions, leurs fêtes, leurs champions et leur histoire), sourcée et écrite avec l'IA. Ses comptes TikTok et Instagram publient
chaque jour un carrousel d'actus culture positives et une vidéo sur un événement culturel du moment.

Ce post a fait nettement plus de likes que les autres ({phare['reseau']}, {phare['likes']} likes, {phare['partages']} partages,
{phare['enregistrements']} enregistrements, {phare['vues']} vues ; {phare['rapport']} fois l'interaction médiane du compte) :
« {phare['legende'][:500]} »

Ceux là n'ont presque pas pris :
{chr(10).join(f"- ({p['reseau']}, {p['likes']} likes) « {p['legende'][:200]} »" for p in flops)}

TikTok range les vidéos par les mots qu'elles portent (légende, texte à l'écran, voix transcrite) et les montre au public qui a aimé
des vidéos proches. Dis ce qui a fait la différence, pour que les posts SUIVANTS suivent ce concept sans reprendre le même sujet.

Ce qui NE change PAS (décisions du fondateur) : la vidéo présente toujours un événement culturel du moment, situé dans une ville ou une
région ; le carrousel, les actus culture positives du jour ; Flit n'est jamais présenté comme un quiz de culture générale. Le concept dit
COMMENT traiter ces sujets (l'angle, l'accroche, le vocabulaire) et quelle famille préférer quand on a le choix ; il ne propose jamais
de changer de format ni de sortir de cette ligne. Aucun superlatif creux (incroyable, magique, fascinant, célèbre).

Réponds en JSON, en français correct avec ses accents, SANS aucun tiret :
{{"famille": "la famille de sujet qui a plu, 3 à 8 mots (ex. « exploit sportif de championnes françaises »)",
"angle": "ce qui accroche dans ce post, une phrase (un chiffre record, une première, un nom connu, la fierté d'une région…)",
"accroche": "la forme de la première phrase à reprendre, applicable à un autre sujet, une phrase",
"lieu": "le territoire du post (ville, région, pays) ou vide",
"sujet": "le sujet précis de la PREMIÈRE histoire du post (celle de son titre et de sa première phrase), 1 à 4 mots, jamais une catégorie large (pas « résultats sportifs », mais « biathlon féminin »)",
"mot_sujet": "LE mot qu'un titre de presse sur ce sujet contient forcément, en minuscules (ex. « biathlon », « lumières »)",
"noms": ["les noms propres de CETTE première histoire seulement : personnes, lieux, équipes, œuvres, 1 à 6"],
"mots_cles": ["5 à 8 mots ou expressions que les gens tapent sur TikTok pour trouver ce genre de post, en minuscules"],
"suite": "ce que doivent faire les prochains posts pour suivre ce concept logiquement, sans redire le même sujet, une phrase",
"a_eviter": "ce qui, dans la FORME ou l'ANGLE, distingue les posts qui n'ont pas pris, une phrase"}}""", temperature=0.3, essais=6)
    c = {k: sans_tirets(d.get(k) or '') if isinstance(d.get(k), str) else d.get(k) for k in
         ('famille', 'angle', 'accroche', 'lieu', 'suite', 'a_eviter')}
    c['mots_cles'] = [sans_tirets(str(m)).lower() for m in (d.get('mots_cles') or []) if str(m).strip()][:8]
    c['sujet'] = sans_tirets(str(d.get('sujet') or '')).strip()
    c['noms'] = [sans_tirets(str(m)).strip() for m in (d.get('noms') or []) if len(str(m).strip()) >= 4][:6]
    c['mot_sujet'] = normaliser(str(d.get('mot_sujet') or '').split(' ')[0])
    if not c.get('famille') or not c['mots_cles']:
        raise ValueError('analyse du concept incomplète')
    return c


def lire():
    return json.load(open(FICHIER)) if os.path.exists(FICHIER) else {}


def ecrire(c):
    os.makedirs(ETAT, exist_ok=True)
    with open(FICHIER + '.tmp', 'w') as f:
        json.dump(c, f, ensure_ascii=False, indent=1)
    os.replace(FICHIER + '.tmp', FICHIER)


def concept_du_jour():
    """Le concept que suivent les posts du jour, calculé une fois par jour (le carrousel de 4 h 10 le calcule, la vidéo le relit).
    Rend le concept ({post, concept, serie…}) ou None quand aucun post ne se détache."""
    c = lire()
    j = aujourdhui().isoformat()
    if c.get('jour') == j:
        return c if c.get('concept') else None
    try:
        posts = mesurer()
        phare, medianes, juges = classer(posts, datetime.datetime.now(datetime.timezone.utc))
    except Exception as x:
        log('post phare introuvable aujourd’hui :', str(x)[:160])
        return None
    neuf = {'jour': j, 'medianes': medianes, 'meilleurs': juges[:3], 'moins_bons': juges[-3:][::-1],
            'historique': (c.get('historique') or [])[-30:]}
    if not phare:
        log('aucun post ne se détache des autres : la chaîne publie sans concept imposé')
        ecrire(neuf)
        return None
    if c.get('post') and cle_post(c['post']) == cle_post(phare) and c.get('concept'):
        neuf.update(post={**phare}, concept=c['concept'], serie=c.get('serie') or [], depuis=c.get('depuis') or j)  # même post phare : la série continue
        log('le concept continue :', neuf['concept']['famille'], f"({len(neuf['serie'])} posts l’ont déjà suivi)")
    else:
        try:
            concept = analyser(phare, juges)
        except Exception as x:
            log('concept non analysé :', str(x)[:160])
            ecrire(neuf)
            return None
        if c.get('concept'):
            neuf['historique'].append({'depuis': c.get('depuis'), 'jusqu_au': j, 'famille': c['concept']['famille'],
                                       'post': (c.get('post') or {}).get('legende', '')[:120], 'serie': c.get('serie') or []})
        neuf.update(post=phare, concept=concept, serie=[], depuis=j)
        log('NOUVEAU post phare :', phare['reseau'], phare['likes'], 'likes,', phare['rapport'], '× la médiane ; concept :', concept['famille'])
    ecrire(neuf)
    return neuf


def consigne(c=None, suite=False):
    """Le paragraphe ajouté aux demandes de choix et d'écriture. Vide sans concept. suite : la vidéo qui donne la suite du post."""
    c = c if c is not None else concept_du_jour()
    if not c or not c.get('concept'):
        return ''
    k = c['concept']
    return f"""

CONCEPT À SUIVRE (le post qui a fait le plus de likes ces derniers jours, {c['post']['likes']} likes, {c['post']['rapport']} fois la médiane
du compte : « {c['post']['legende'][:220]} »)
- famille de sujet qui plaît : {k['famille']} ; ce qui accroche : {k['angle']}{(' ; territoire : ' + k['lieu']) if k.get('lieu') else ''}
- la suite logique : {k['suite']}
- ce qui ne prend pas : {k['a_eviter']}
- mots clés de ce public : {', '.join(k['mots_cles'])}
""" + ("""Cette vidéo est la SUITE de ce post : le MÊME SUJET, avec ce qui est NOUVEAU depuis (dans les textes). Reprends cet angle dans
l'accroche et ses mots clés dans la légende, le titre et les hashtags ; ne redis pas ce que le post disait déjà ; jamais un fait qui n'est
pas dans les textes.""" if suite else """Suis ce concept : à intérêt égal, préfère le sujet le plus proche de cette famille, reprends cet angle dans l'accroche, et écris ses mots
clés dans la légende, le titre et les hashtags SEULEMENT quand ils sont vrais pour le nouveau sujet. Jamais le même sujet que ce post,
jamais un fait qui n'est pas dans les textes.""")


def proches(evenements, c=None):
    """Règle pure : les événements dans l'ordre, celui qui partage le plus de mots distinctifs avec le concept (famille, lieu, mots clés)
    remonte en tête ; sans mot commun, l'ordre ne bouge pas (l'événement du jour de l'app reste devant)."""
    if not c or not c.get('concept'):
        return evenements
    k = c['concept']
    mots = lambda t: {normaliser(w) for w in re.findall(r"[A-Za-zÀ-ÿ]{4,}", t or '')} - {normaliser(v) for v in VIDES}
    cible = mots(' '.join([k.get('famille') or '', k.get('lieu') or ''] + list(k.get('mots_cles') or [])))
    notes = [len(mots(f"{e.get('titre')} {e.get('resume')} {e.get('ville') or ''}") & cible) for e in evenements]
    if not any(notes):
        return evenements
    return [e for _, e in sorted(zip(notes, evenements), key=lambda x: -x[0])]  # tri stable : à égalité, l'ordre de l'app


def suite_possible(c, maintenant):
    """Règle pure : le succès est assez frais (moins de 3 jours) pour une vidéo de suite, et il n'en a pas encore eu."""
    if not c or not c.get('post') or not c.get('concept') or not (c['concept'].get('sujet') or c['concept'].get('noms')):
        return False
    if maintenant - _date(c['post']) > datetime.timedelta(hours=SUITE_H):
        return False
    return not any(s.get('quoi') == 'vidéo (suite)' for s in c.get('serie') or [])


CATEGORIES = set("""sport sports sportif sportifs sportive sportives resultat resultats direct actualite actualites culture culturel musique
cinema film films serie series science sciences histoire match matchs competition competitions victoire victoires""".split())


def articles_de_suite(items, c):
    """Règle pure : les articles (collecte des flux) PARUS APRÈS le post qui parlent de son sujet, hors sujets refusés. Ne comptent que le
    mot du sujet (« biathlon », jamais une catégorie : « résultats sportifs en direct » ramenait Futura et un film, essai du 07/12) et le
    nom COMPLET d'une personne (deux mots au moins : un lieu seul ramène toute l'actu de la ville)."""
    from commun import refuse
    depuis = _date(c['post'])
    racine, noms = _cles_de_suite(c)
    garde = []
    for x in items:
        q = x.get('quand')
        if q is None or (q if q.tzinfo else q.replace(tzinfo=datetime.timezone.utc)) <= depuis:
            continue
        texte = f"{x['titre']} {x.get('resume') or ''}"
        if refuse(texte):
            continue
        if _parle_du_sujet(texte, racine, noms):
            garde.append(x)
    return garde


def _cles_de_suite(c):
    k = c['concept']
    mot = normaliser(k.get('mot_sujet') or '')
    racine = mot[:6] if len(mot) >= 5 and mot not in CATEGORIES and mot not in {normaliser(v) for v in VIDES} else None
    return racine, {normaliser(n) for n in k.get('noms') or [] if len(n.split()) >= 2} - {''}


def _parle_du_sujet(texte, racine, noms):
    plat = normaliser(texte)
    return any(n in plat for n in noms) or bool(racine and racine in {normaliser(w)[:6] for w in re.findall(r"[A-Za-zÀ-ÿ]{4,}", texte)})


def extrait_du_sujet(texte, c):
    """Règle pure : d'un article qui parle de plusieurs sujets (le récapitulatif sport du matin), les seules phrases du sujet suivi, chacune
    avec la phrase qui la suit (« Elle devance… »). Le reste faisait dériver la vidéo (records de natation, essai du 07/12)."""
    racine, noms = _cles_de_suite(c)
    phrases = re.split(r'(?<=[.!?»])\s+(?=[A-ZÀ-Ý«])', texte or '')
    garde = set()
    for i, ph in enumerate(phrases):
        if _parle_du_sujet(ph, racine, noms):
            garde |= {i, i + 1}
    return ' '.join(phrases[i] for i in sorted(garde) if i < len(phrases))


def assez_de_sources(articles):
    """Règle pure : une suite se recoupe comme les vidéos d'événement, deux sources au moins dont un média (Wikipédia donne le fond, le
    territoire des champions, jamais la nouvelle)."""
    sources = {a['source'] for a in articles}
    return len(sources) >= 2 and bool(sources - {'Wikipédia'})


def noter_suite(quoi, sujet):
    """Un post qui a suivi le concept rejoint sa série (le rapport du soir la montre)."""
    c = lire()
    if c.get('jour') == aujourdhui().isoformat() and c.get('concept'):
        c.setdefault('serie', []).append({'jour': c['jour'], 'quoi': quoi, 'sujet': sujet})
        ecrire(c)


def rapport(c):
    """Les lignes du rapport du jour sur le post phare."""
    if not c or c.get('jour') != aujourdhui().isoformat():
        return ''
    ligne = lambda p: f"- {p['reseau']} {p['date'][:10]} : {p['likes']} likes, {p['partages']} partages, {p['enregistrements']} enregistrements, " \
                      f"{p['vues']} vues ({p.get('rapport', '?')} × la médiane) « {p['legende'][:90]} » {p['url']}"
    t = '\n## Post phare et concept suivi\n\n'
    t += 'Médianes d’interactions sur 7 jours : ' + ', '.join(f'{r} {m}' for r, m in (c.get('medianes') or {}).items()) + '\n\n'
    t += 'Meilleurs :\n' + '\n'.join(ligne(p) for p in c.get('meilleurs') or []) + '\n\nMoins bons :\n' + '\n'.join(ligne(p) for p in c.get('moins_bons') or []) + '\n'
    if c.get('concept'):
        k = c['concept']
        t += (f"\nConcept suivi depuis le {c.get('depuis')} : {k['famille']}. Accroche : {k['angle']} Suite : {k['suite']}\n\nMots clés : "
              f"{', '.join(k['mots_cles'])}\n\nPosts qui l’ont suivi : " + (', '.join(f"{s['quoi']} « {s['sujet']} »" for s in c.get('serie') or []) or 'aucun encore') + '\n')
    else:
        t += '\nAucun post ne fait deux fois la médiane avec 5 interactions au moins : pas de concept imposé aujourd’hui.\n'
    return t


if __name__ == '__main__':
    c = concept_du_jour()
    print(json.dumps(c or lire(), ensure_ascii=False, indent=1))
