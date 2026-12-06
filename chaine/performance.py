"""Le post phare et son concept (fondateur, 07/12/2026) : « quand un post TikTok ou Instagram fait plus de likes que les autres, il faut
l'analyser pour suivre son concept sur la vidéo suivante, et suivre une suite logique de posts ».

TikTok range ses vidéos par les mots qu'elles portent : la légende, le texte à l'écran et la voix (transcrite). Un post qui reprend le
concept et le vocabulaire du post qui a plu va vers le même public. Chaque jour :
  1. les likes, partages, enregistrements et commentaires des posts des 7 derniers jours (Post for Me, comptes flitquiz1 et quiz_flit_app) ;
  2. le post phare : celui qui fait au moins DEUX FOIS l'interaction médiane de son réseau, et au moins 5 (en dessous, c'est du bruit) ;
  3. son concept, analysé UNE fois par Gemini (clé gratuite, modèles de la chaîne seulement) en le comparant aux posts qui n'ont pas pris ;
  4. le concept oriente les posts suivants : le choix des histoires du carrousel, l'ordre des événements de la vidéo, l'angle de
     l'accroche et les mots clés (légende, titre, voix). Jamais un fait : un mot clé ne s'écrit que s'il est vrai pour le nouveau sujet.
La suite logique : tant qu'aucun post ne fait mieux, le concept reste et chaque post qui le suit s'ajoute à sa série ; dès qu'un post le
dépasse, c'est lui qui donne le concept. Un post plus vieux que 7 jours sort de la fenêtre et rend la main.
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
RESEAUX = {'tiktok': TIKTOK, 'instagram': INSTAGRAM}
VIDES = set('''le la les l un une des du de d au aux a à en et ou sur sous pour par avec dans ce cet cette ces son sa ses leur leurs
qui que quoi dont est sont plus tres tout tous toute toutes jour jours ans annee fete festival exposition edition'''.split())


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
    phare = next((p for p in juges if p['score'] >= SEUIL_ABSOLU and p['rapport'] >= SEUIL_RELATIF), None)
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
"mots_cles": ["5 à 8 mots ou expressions que les gens tapent sur TikTok pour trouver ce genre de post, en minuscules"],
"suite": "ce que doivent faire les prochains posts pour suivre ce concept logiquement, sans redire le même sujet, une phrase",
"a_eviter": "ce qui, dans la FORME ou l'ANGLE, distingue les posts qui n'ont pas pris, une phrase"}}""", temperature=0.3, essais=6)
    c = {k: sans_tirets(d.get(k) or '') if isinstance(d.get(k), str) else d.get(k) for k in
         ('famille', 'angle', 'accroche', 'lieu', 'suite', 'a_eviter')}
    c['mots_cles'] = [sans_tirets(str(m)).lower() for m in (d.get('mots_cles') or []) if str(m).strip()][:8]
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


def consigne(c=None):
    """Le paragraphe ajouté aux demandes de choix et d'écriture. Vide sans concept."""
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
Suis ce concept : à intérêt égal, préfère le sujet le plus proche de cette famille, reprends cet angle dans l'accroche, et écris ses mots
clés dans la légende, le titre et les hashtags SEULEMENT quand ils sont vrais pour le nouveau sujet. Jamais le même sujet que ce post,
jamais un fait qui n'est pas dans les textes."""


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
