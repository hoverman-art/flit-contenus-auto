"""Gabarit vidéo « montage » en HTML/CSS, 1080 x 1920, sur le modèle de la vidéo de la Lune (V13, 02/12/2026 : 770 vues et 29 j'aime,
le meilleur post du compte ; fondateur, 08/12 : « poster des vidéos montage aussi bien que l'exemple sur la Lune »).

Ce que la Lune avait et que la vidéo automatique d'avant n'avait pas (une scène fixe par phrase, la phrase entière en sous titre) :
  - les sous titres en morceaux de 6 mots au plus, et le mot prononcé qui s'allume au fil de la voix ;
  - des HABILLAGES qui surgissent SUR LE MOT qui les nomme, plusieurs par phrase : chiffre géant, carte (qui, quelle étude), pastilles
    (des noms qui tombent l'un après l'autre), liste cochée (« À l'abri des radiations »), tampon (« 4 CANDIDATS »), et ici une carte de
    France où l'épingle se plante sur le lieu (Flit est un quiz de culture territoriale) ;
  - la photo qui change au milieu d'une phrase, sur le mot qui l'appelle ;
  - la recherche tapée dans Flit, puis l'écran de préparation de l'app qui coche ses étapes (les vrais libellés de ChargementSphereV1).

Toutes les animations sont des @keyframes CSS posées sur le minutage de la voix : capture_video.mjs pose currentTime de chaque animation
image par image. Le temps de chaque mot est tiré du minutage de sa phrase (temps_des_mots) : les pauses mesurées dans la voix (virgules,
deux points) calent chaque morceau de phrase, puis les mots s'y répartissent selon leur longueur. Aucun tiret dans un texte montré.
"""
import html, json, math, os, re, unicodedata

ENCRE, PAPIER, ORANGE, JAUNE, CREME, OR, VERT = '#161D33', '#FBF7EF', '#F39B18', '#FAC738', '#F4EFE6', '#F7C948', '#1F9D55'
F = "'Nunito','SF Pro Rounded',system-ui,sans-serif"
W, H = 1080, 1920
FIN = 3.4      # secondes de carte de fin après la dernière phrase
ENTREE = 0.3   # fondu d'entrée d'une scène
POLICES = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Nunito:wght@700;800;900&amp;family=Pacifico&amp;display=block">'
TIRETS = re.compile(r'[‐‒–—―]| - ')
_HORS_POLICE = re.compile(r'[　-￿\U00010000-\U0010ffff☀-➿⬀-⯿️‍]')
HABILLAGES = ('geant', 'carte', 'pastilles', 'coches', 'tampon', 'carte_france')
# Les étapes que l'app affiche quand elle sert un sujet (ChargementSphereV1, parcours `.base`, et son titre « Ton quiz sur « … » »,
# flit-app 1.8.0) : la vidéo ne montre que ce que l'app fait vraiment.
ETAPES_FLIT = ('Flit choisit tes questions', 'Flit vérifie chaque réponse')
FRANCE = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'france.json')))  # Natural Earth, domaine public


def E(t):  # les polices n'ont ni idéogrammes ni émojis (« NEIRO ▯▯ » vu le 04/12) : ces caractères ne s'affichent pas
    return html.escape(re.sub(r'  +', ' ', _HORS_POLICE.sub('', str(t))))  # jamais strip : la saisie animée passe lettre par lettre


CSS = f"""
*{{box-sizing:border-box}} body{{margin:0;background:{ENCRE}}}
#v{{position:relative;width:{W}px;height:{H}px;overflow:hidden;background:{ENCRE};font-family:{F};color:{PAPIER}}}
.scene{{position:absolute;inset:0;overflow:hidden}}
.photo{{position:absolute;inset:-2px;width:{W + 4}px;height:{H + 4}px;object-fit:cover;filter:saturate(1.18) contrast(1.04) brightness(1.02)}}
.voile{{position:absolute;inset:0;background:linear-gradient(180deg,rgba(8,11,22,.55) 0%,rgba(8,11,22,.08) 32%,rgba(8,11,22,.12) 58%,rgba(8,11,22,.62) 100%)}}
.credit{{position:absolute;left:40px;right:40px;top:1760px;text-align:center;font-weight:700;font-size:22px;color:rgba(255,255,255,.72);
  text-shadow:0 2px 6px rgba(0,0,0,.8);z-index:60}}
.st{{position:absolute;left:50px;right:50px;top:300px;height:0;display:flex;justify-content:center;align-items:center;z-index:1000}}
.st .b{{background:rgba(8,11,22,.74);border-radius:34px;padding:18px 30px;font-weight:900;font-size:70px;line-height:1.12;text-align:center;
  max-width:960px;color:rgba(255,255,255,.5)}}
.st .m{{display:inline-block;margin:0 9px}}
.h{{color:{JAUNE}}}
.sur{{background:{JAUNE};color:{ENCRE};padding:0 16px;border-radius:14px;box-decoration-break:clone;-webkit-box-decoration-break:clone}}
.geant{{position:absolute;left:0;right:0;text-align:center;z-index:40}}
.geant .g{{font-weight:900;line-height:1;letter-spacing:-4px;text-shadow:0 10px 40px rgba(0,0,0,.6)}}
.geant .s{{font-weight:800;font-size:50px;color:{CREME};margin-top:12px;text-shadow:0 4px 20px rgba(0,0,0,.7)}}
.carte{{position:absolute;left:70px;right:70px;background:rgba(8,11,22,.86);border-radius:36px;padding:30px 36px;z-index:40;
  border:2px solid rgba(255,255,255,.12);box-shadow:0 20px 60px rgba(0,0,0,.35)}}
.carte .t{{font-weight:900;font-size:30px;letter-spacing:3px;color:{OR}}}
.carte .x{{font-weight:800;font-size:42px;line-height:1.22;color:#fff;margin-top:10px}}
.pastille{{position:absolute;left:540px;font-weight:900;font-size:56px;padding:20px 40px;border-radius:999px;white-space:nowrap;z-index:42;
  box-shadow:0 16px 40px rgba(0,0,0,.3);transform:translate(-50%,-50%) rotate(var(--r))}}
.coche{{position:absolute;left:120px;right:120px;background:rgba(8,11,22,.85);border-radius:999px;padding:20px 32px;display:flex;align-items:center;
  gap:20px;z-index:42;transform:rotate(var(--r))}}
.coche .o{{width:54px;height:54px;border-radius:27px;background:{VERT};display:grid;place-items:center;flex:none}}
.coche .x{{font-weight:900;font-size:42px;color:#fff;line-height:1.1}}
.tampon{{position:absolute;left:540px;border:8px solid {OR};color:{OR};font-weight:900;font-size:84px;letter-spacing:6px;padding:10px 34px;
  border-radius:18px;background:rgba(0,0,0,.38);white-space:nowrap;z-index:44;transform:translate(-50%,-50%) rotate(-8deg)}}
@keyframes entre{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes cache{{from{{opacity:1}}to{{opacity:0}}}}
@keyframes vie{{0%{{opacity:0;transform:scale(.94)}}40%{{opacity:1;transform:scale(1.02)}}70%{{transform:scale(1)}}100%{{opacity:1;transform:scale(1)}}}}
@keyframes allume{{from{{color:rgba(255,255,255,.5)}}to{{color:#fff}}}}
@keyframes allumeJ{{from{{color:rgba(255,255,255,.5)}}to{{color:{JAUNE}}}}}
@keyframes avance{{from{{transform:scale(1.04) translate(0,0)}}to{{transform:scale(1.16) translate(-1%,-2%)}}}}
@keyframes choc{{0%{{transform:scale(1.38)}}16%{{transform:scale(1.05)}}100%{{transform:scale(1.14)}}}}
@keyframes glisse{{from{{transform:scale(1.22) translateX(-4.5%)}}to{{transform:scale(1.22) translateX(4.5%)}}}}
@keyframes recule{{from{{transform:scale(1.32)}}to{{transform:scale(1.04)}}}}
@keyframes pop{{0%{{opacity:0;transform:translateY(30px) scale(.92)}}70%{{opacity:1;transform:translateY(-4px) scale(1.02)}}100%{{opacity:1;transform:none}}}}
@keyframes geant{{0%{{opacity:0;transform:scale(.78)}}55%{{opacity:1;transform:scale(1.07)}}78%{{transform:scale(.98)}}100%{{opacity:1;transform:scale(1)}}}}
@keyframes monte{{0%{{opacity:0;transform:translateY(520px)}}62%{{opacity:1;transform:translateY(-16px)}}82%{{transform:translateY(5px)}}100%{{opacity:1;transform:none}}}}
@keyframes tombe{{0%{{opacity:0;transform:translate(-50%,calc(-50% - 260px)) rotate(var(--r)) scale(.6)}}
  58%{{opacity:1;transform:translate(-50%,calc(-50% + 16px)) rotate(var(--r)) scale(1.05)}}
  80%{{transform:translate(-50%,calc(-50% - 5px)) rotate(var(--r)) scale(.98)}}100%{{opacity:1;transform:translate(-50%,-50%) rotate(var(--r)) scale(1)}}}}
@keyframes coche{{0%{{opacity:0;transform:rotate(var(--r)) scale(.5)}}60%{{opacity:1;transform:rotate(var(--r)) scale(1.06)}}100%{{opacity:1;transform:rotate(var(--r)) scale(1)}}}}
@keyframes tampon{{0%{{opacity:0;transform:translate(-50%,-50%) rotate(-8deg) scale(2.3)}}42%{{opacity:1;transform:translate(-50%,-50%) rotate(-8deg) scale(.92)}}
  68%{{transform:translate(-50%,-50%) rotate(-8deg) scale(1.05)}}100%{{opacity:1;transform:translate(-50%,-50%) rotate(-8deg) scale(1)}}}}
@keyframes secoue{{0%,100%{{transform:none}}15%{{transform:translate(-16px,7px) rotate(-1.2deg)}}35%{{transform:translate(14px,-9px) rotate(1deg)}}55%{{transform:translate(-9px,5px)}}75%{{transform:translate(6px,-3px)}}}}
@keyframes eclair{{0%{{opacity:.92}}100%{{opacity:0}}}}
@keyframes balaye{{from{{clip-path:inset(0 100% 0 0)}}to{{clip-path:inset(0 0 0 0)}}}}
@keyframes trace{{0%{{stroke-dashoffset:6000;fill-opacity:0}}70%{{fill-opacity:0}}100%{{stroke-dashoffset:0;fill-opacity:1}}}}
@keyframes epingle{{0%{{opacity:0;transform:translate(-50%,-100%) translateY(-320px)}}55%{{opacity:1;transform:translate(-50%,-100%) translateY(14px)}}
  75%{{transform:translate(-50%,-100%) translateY(-8px)}}100%{{opacity:1;transform:translate(-50%,-100%)}}}}
@keyframes onde{{0%{{opacity:.85;transform:translate(-50%,-50%) scale(.2)}}100%{{opacity:0;transform:translate(-50%,-50%) scale(2.4)}}}}
@keyframes lettre{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes curseur{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}
@keyframes appui{{0%{{opacity:0;transform:scale(1.2)}}30%{{opacity:1;transform:scale(1)}}50%{{transform:scale(.82)}}80%{{opacity:1;transform:scale(1)}}100%{{opacity:0;transform:scale(1)}}}}
@keyframes leve{{from{{transform:none}}to{{transform:translateY(-300px)}}}}
@keyframes saute{{0%,100%{{transform:translateY(0) rotate(-3deg)}}50%{{transform:translateY(-26px) rotate(3deg)}}}}
@keyframes flotte{{0%,100%{{transform:translateY(0)}}50%{{transform:translateY(-8px)}}}}
"""
MOUVEMENTS = {'avance': 'linear', 'choc': 'cubic-bezier(.2,.9,.25,1)', 'glisse': 'ease-in-out', 'recule': 'ease-out'}
ENTREES = ('fondu', 'flash', 'balayage', 'secousse')
RESSORT = 'cubic-bezier(.2,.8,.3,1)'
COCHE_SVG = ('<svg width="30" height="30" viewBox="0 0 24 24" fill="none" stroke="#fff" stroke-width="3.4" stroke-linecap="round" '
             'stroke-linejoin="round"><path d="M5 12.5l4.5 4.5L19 7.5"></path></svg>')


def anim(nom, duree, debut, courbe='ease-out', fois='1'):
    return f'animation:{nom} {duree:.3f}s {courbe} {debut:.3f}s {fois} both'


def titre_html(morceaux):
    return ''.join(f'<span class="sur">{E(m["t"])}</span>' if m.get('h') else E(m['t']) for m in morceaux)


# ---------- le temps de chaque mot ----------

def norm(t):
    return re.sub(r'[^a-z0-9]', '', unicodedata.normalize('NFKD', t or '').encode('ascii', 'ignore').decode().lower())


PONCTUATION = re.compile(r'^[,.;:!?…»)]+$')
# Un morceau de sous titre ne finit jamais sur un de ces mots : « cartographié la gravité de » se lit mal (essai Lune du 08/12).
PETITS_MOTS = {'de', 'du', 'des', 'd', 'la', 'le', 'les', 'l', 'un', 'une', 'a', 'au', 'aux', 'et', 'ou', 'en', 'sur', 'dans', 'pour', 'par',
               'qu', 'que', 'qui', 'ce', 'ces', 'cette', 'son', 'sa', 'ses', 'leur', 'leurs', 'avec', 'sans', 'sous', 'plus', 'tres', 'il', 'elle',
               'ils', 'elles', 'on', 'se', 'ne', 'y', 'quun', 'dun', 'dune'}


def mots_de(sous_titre):
    """[(mot affiché, mot clé ?)] d'un sous titre où les mots clés sont entre [[ ]]. Une ponctuation seule (« [[tunnels]]. »,
    « candidats : ») se colle au mot d'avant, un « « » au mot d'après : elle ne fait jamais un mot à elle seule."""
    brut = []
    for k, morceau in enumerate(re.split(r'\[\[|\]\]', sous_titre or '')):
        for w in morceau.split():
            brut.append([w, k % 2 == 1])
    sortie = []
    for w, cle in brut:
        if PONCTUATION.match(w) and sortie:
            sortie[-1][0] += ('\u00a0' if w[0] in ':;!?»' else '') + w
        elif sortie and sortie[-1][0] == '«':
            sortie[-1] = ['«\u00a0' + w, cle]
        else:
            sortie.append([w, cle])
    return [(w, cle) for w, cle in sortie]


def _petit(w):
    return norm(w) in PETITS_MOTS or len(norm(w)) <= 1


def _poids(w):
    """La place d'un mot dans la voix : ses lettres, une espace, et une pause après un point (la virgule a son propre morceau de voix)."""
    return len(norm(w)) + 2 + (5 if re.search(r'[.!?…]$', w) else 0)


def temps_des_mots(mots, m):
    """L'instant (secondes) où chaque mot commence. `m` : {'debut', 'fin', 'segments'?} de la phrase ; `segments` (google_tts) sont les
    morceaux de voix entre deux pauses mesurées. Quand la phrase a autant de morceaux que la voix (coupés aux , ; : . ? !), chacun est calé
    sur le sien ; sinon les mots se répartissent sur toute la voix, au prorata de leur longueur."""
    if not mots:
        return []
    segments = [s for s in (m.get('segments') or []) if s[1] - s[0] > .08]
    groupes, cur = [], []
    for k, w in enumerate(mots):
        cur.append(k)
        if re.search(r'[,;:.!?…]$', w) and k < len(mots) - 1:
            groupes.append(cur); cur = []
    groupes.append(cur)
    if segments and len(segments) == len(groupes):
        reperes = [(g, s[0], s[1]) for g, s in zip(groupes, segments)]
    elif segments:
        reperes = [(list(range(len(mots))), segments[0][0], segments[-1][1])]
    else:
        reperes = [(list(range(len(mots))), m['debut'] + .04, max(m['debut'] + .3, m['fin'] - .1))]
    temps = [0.0] * len(mots)
    for g, a, b in reperes:
        total = sum(_poids(mots[k]) for k in g) or 1
        t = a
        for k in g:
            temps[k] = round(t, 3)
            t += (b - a) * _poids(mots[k]) / total
    return temps


def instant_du_mot(mot, mots, temps, defaut):
    """L'instant où la voix dit `mot` (un mot ou le début d'une expression) ; `defaut` s'il n'est pas dans la phrase."""
    cible = [norm(x) for x in (mot or '').split() if norm(x)]
    if not cible:
        return defaut
    nm = [norm(w) for w, _ in mots]

    def pareil(a, b):  # « kilomètre » retrouve « kilomètres », « Lune » retrouve « lunaire » (racine de 4 lettres)
        return a == b or (len(b) >= 4 and len(a) >= 4 and (a.startswith(b[:max(4, len(b) - 2)]) or b.startswith(a[:max(4, len(a) - 2)])))
    for k in range(len(nm)):
        if pareil(nm[k], cible[0]) and all(k + j < len(nm) and pareil(nm[k + j], c) for j, c in enumerate(cible[1:], 1)):
            return temps[k]
    return defaut


def morceaux_de_sous_titres(mots, temps, fin_phrase):
    """Les sous titres de la Lune : 6 mots au plus, coupés à la ponctuation, jamais un morceau de moins de 0,5 s seul à l'écran.
    Rend [(indices des mots, début, fin)]."""
    brut, cur = [], []
    for k, (w, _) in enumerate(mots):
        cur.append(k)
        if re.search(r'[.:!?;…»]$', w) or (re.search(r',$', w) and len(cur) >= 3) or k == len(mots) - 1:
            brut.append(cur); cur = []
        elif len(cur) >= 6:  # coupé à la longueur : les petits mots de la fin passent au morceau suivant
            reste = []
            while len(cur) > 3 and _petit(mots[cur[-1]][0]):
                reste.insert(0, cur.pop())
            brut.append(cur); cur = reste
    out = []
    for g in brut:
        if out and temps[g[0]] - temps[out[-1][0]] < .5 and len(out[-1]) + len(g) <= 7:
            out[-1] += g
        else:
            out.append(list(g))
    return [(g, temps[g[0]], temps[out[i + 1][0]] if i + 1 < len(out) else fin_phrase) for i, g in enumerate(out)]


# ---------- les morceaux du montage ----------

def fond_photo(s, debut, duree):
    mouvement = s.get('mouvement') if s.get('mouvement') in MOUVEMENTS else 'avance'
    if s.get('clip'):  # un vrai plan filmé (plans.py) : la capture pose l'image du plan qui correspond à chaque instant
        c = s['clip']
        return (f'<img class="photo clip" src="{E(c["dossier"])}/c{c["depart"] + 1:04d}.jpg" data-dossier="{E(c["dossier"])}" '
                f'data-debut="{debut:.3f}" data-depart="{c["depart"]}" data-n="{c["n"]}">')
    if s.get('photo'):
        return f'<img class="photo" src="{E(s["photo"])}" style="{anim(mouvement, duree + 1.2, debut, MOUVEMENTS[mouvement])}">'
    # une scène sans photo a un fond PLEIN : transparente, elle laissait voir la photo et le crédit de la scène d'avant (essai du 07/12)
    return f'<div style="position:absolute;inset:0;background:radial-gradient(120% 80% at 50% 45%,#2A3A6E 0%,{ENCRE} 70%)"></div>'


def geant(h, t, y):
    taille = 230 if len(h['texte']) <= 5 else 180 if len(h['texte']) <= 8 else 136
    return (f'<div class="geant" style="top:{y}px;{anim("geant", .55, t, RESSORT)}">'
            f'<div class="g" style="font-size:{taille}px;color:{OR}">{E(h["texte"])}</div>'
            + (f'<div class="s">{E(h["sous"])}</div>' if h.get('sous') else '') + '</div>')


def carte(h, t, y):
    return (f'<div class="carte" style="top:{y}px;{anim("monte", .7, t, RESSORT)}">'
            f'<div class="t">{E(h.get("titre", "").upper())}</div><div class="x">{E(h["texte"])}</div></div>')


def pastilles(h, y0):
    pas = 165 if len(h['items']) <= 3 else 150
    return ''.join(f'<div class="pastille" style="top:{y0 + i * pas}px;--r:{-4 if i % 2 == 0 else 4}deg;background:{JAUNE if i % 2 == 0 else ORANGE};'
                   f'color:{ENCRE};{anim("tombe", .6, it["t"], RESSORT)}">{E(it["texte"])}</div>' for i, it in enumerate(h['items']))


def coches(h, y0):
    return ''.join(f'<div class="coche" style="top:{y0 + i * 150}px;--r:{(-3, 3, -2, 2)[i % 4]}deg;{anim("coche", .45, it["t"], RESSORT)}">'
                   f'<span class="o">{COCHE_SVG}</span><span class="x">{E(it["texte"])}</span></div>' for i, it in enumerate(h['items']))


def tampon(h, t, y):
    return f'<div class="tampon" style="top:{y}px;{anim("tampon", .5, t, RESSORT)}">{E(h["texte"])}</div>'


def point_sur_la_france(lat, lon):
    """La position (x, y) d'un lieu sur le contour de france.json (1000 de large), ou None hors de la France métropolitaine."""
    try:
        lat, lon = float(lat), float(lon)
    except (TypeError, ValueError):
        return None
    x = (lon * math.cos(math.radians(FRANCE['lat0'])) - FRANCE['minx']) * FRANCE['echelle']
    y = (-lat - FRANCE['miny']) * FRANCE['echelle']
    return (x, y) if 0 <= x <= FRANCE['largeur'] and 0 <= y <= FRANCE['hauteur'] else None


def carte_france(h, t):
    p = point_sur_la_france(h.get('lat'), h.get('lon'))
    if not p:
        return ''
    k, gauche, haut = .74, 170, 640  # 740 px de large, posée sous les sous titres
    x, y = gauche + p[0] * k, haut + p[1] * k
    etiquette_y = y + 80 if y < haut + 520 else y - 200
    return (f'<div style="position:absolute;inset:0;background:rgba(8,11,22,.58);z-index:38;{anim("entre", .3, t)}"></div>'
            f'<svg style="position:absolute;left:{gauche}px;top:{haut}px;z-index:39;overflow:visible" width="{FRANCE["largeur"] * k:.0f}" '
            f'height="{FRANCE["hauteur"] * k:.0f}" viewBox="0 0 {FRANCE["largeur"]} {FRANCE["hauteur"]}">'
            f'<path d="{FRANCE["chemin"]}" fill="rgba(251,247,239,.16)" stroke="{PAPIER}" stroke-width="7" stroke-linejoin="round" '
            f'stroke-dasharray="6000" style="{anim("trace", 1.1, t, "ease-in-out")}"></path></svg>'
            + ''.join(f'<div style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;width:120px;height:120px;border-radius:60px;'
                      f'border:6px solid {JAUNE};z-index:40;{anim("onde", 1.4, t + .9 + i * .7, "ease-out", "infinite")}"></div>' for i in range(2))
            + f'<div style="position:absolute;left:{x:.0f}px;top:{y:.0f}px;z-index:41;{anim("epingle", .6, t + .7, RESSORT)}">'
            f'<svg width="84" height="112" viewBox="0 0 24 32"><path d="M12 0C5.4 0 0 5.2 0 11.7 0 20.4 12 32 12 32s12-11.6 12-20.3C24 5.2 18.6 0 12 0z" '
            f'fill="{ORANGE}" stroke="#fff" stroke-width="1.6"></path><circle cx="12" cy="11.5" r="4.6" fill="#fff"></circle></svg></div>'
            f'<div class="pastille" style="top:{etiquette_y:.0f}px;left:{min(max(x, 280), 800):.0f}px;--r:-3deg;background:{JAUNE};color:{ENCRE};'
            f'z-index:42;{anim("tombe", .55, t + 1.0, RESSORT)}">{E(h.get("texte") or "")}</div>')


def habillages_html(hs, temps_de):
    """Les habillages d'une phrase, chacun à l'instant de son mot. Une carte monte en haut quand un autre habillage occupe le bas."""
    types = [h['type'] for h in hs]
    sortie, geants = [], 0
    for h in hs:
        t = temps_de(h)
        if h['type'] == 'geant':
            sortie.append(geant(h, t, 900 if geants == 0 else 1270)); geants += 1
        elif h['type'] == 'carte':
            sortie.append(carte(h, t, 560 if any(x in types for x in ('pastilles', 'coches', 'tampon', 'geant')) else 1250))
        elif h['type'] == 'pastilles':
            sortie.append(pastilles(h, 1150 if 'carte' in types or 'geant' in types else 760))
        elif h['type'] == 'coches':
            sortie.append(coches(h, 1130 if len(h['items']) <= 3 else 1000))
        elif h['type'] == 'tampon':
            sortie.append(tampon(h, t, 1500 if 'geant' in types else 1000))
        elif h['type'] == 'carte_france':
            sortie.append(carte_france(h, t))
    return ''.join(sortie)


def scene_titre(s, debut):
    return (f'<div style="position:absolute;left:70px;right:70px;top:760px;{anim("pop", .6, debut + .15)}">'
            f'<div style="display:inline-block;background:{ORANGE};color:{ENCRE};font-weight:900;font-size:34px;letter-spacing:3px;padding:12px 26px;'
            f'border-radius:999px;transform:rotate(-3deg);box-shadow:0 10px 30px rgba(0,0,0,.35)">{E(s.get("etiquette") or "INFO DU JOUR")}</div>'
            f'<div style="margin-top:26px;font-weight:900;font-size:86px;line-height:1.24;letter-spacing:-1px;text-shadow:0 6px 30px rgba(0,0,0,.45)">'
            f'{titre_html(s["titre"])}</div>'
            + (f'<div style="margin-top:22px;font-weight:900;font-size:48px;color:{JAUNE};text-shadow:0 4px 18px rgba(0,0,0,.6)">{E(s["sous_ligne"])}</div>'
               if s.get('sous_ligne') else '') + '</div>')


def scene_flit(s, debut, fin):
    """La recherche tapée dans Flit (« De quoi on parle ? »), puis l'écran de préparation de l'app qui coche ses étapes."""
    lettres = list(s['sujet'])
    duree = fin - debut
    frappe = debut + .55
    pas = min(.09, 1.0 / max(1, len(lettres)))
    prepa = min(frappe + len(lettres) * pas + .35, debut + max(1.2, duree - 1.6))
    tape = ''.join(f'<span style="{anim("lettre", .01, frappe + i * pas, "step-end")}">{E(c) if c != " " else "&nbsp;"}</span>' for i, c in enumerate(lettres))
    fond = (f'<img class="photo" src="{E(s["photo"])}" style="filter:blur(14px) brightness(.62) saturate(1.1);transform:scale(1.2)">'
            if s.get('photo') else f'<div style="position:absolute;inset:0;background:radial-gradient(120% 80% at 50% 45%,#2A3A6E 0%,{ENCRE} 70%)"></div>')
    etapes = ''.join(
        f'<div style="display:flex;align-items:center;gap:22px;margin-top:26px">'
        f'<span style="position:relative;width:58px;height:58px;border-radius:29px;flex:none;border:4px solid #C9C2B4">'
        f'<span style="position:absolute;inset:-4px;border-radius:29px;background:{VERT};display:grid;place-items:center;'
        f'{anim("geant", .4, prepa + .45 + i * .55)}">{COCHE_SVG}</span></span>'
        f'<span style="font-weight:900;font-size:40px;color:{ENCRE}">{E(t)}</span></div>' for i, t in enumerate(ETAPES_FLIT))
    return (fond +
            f'<div style="position:absolute;left:70px;right:70px;top:860px;z-index:32;{anim("pop", .5, debut + .05)}">'
            f'<div style="background:{PAPIER};border-radius:44px;padding:30px 36px;box-shadow:0 24px 60px rgba(0,0,0,.45);{anim("leve", .45, prepa - .1, RESSORT)}">'
            f'<div style="font-weight:900;font-size:40px;color:{ENCRE};margin-bottom:18px">De quoi on parle ?</div>'
            f'<div style="display:flex;align-items:center;gap:18px;background:#fff;border-radius:999px;border:4px solid #1E3FD6;padding:22px 30px">'
            '<svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="#161D33" stroke-width="2.6" stroke-linecap="round">'
            '<circle cx="11" cy="11" r="7"></circle><path d="M16.5 16.5L21 21"></path></svg>'
            f'<span style="font-weight:800;font-size:46px;color:{ENCRE};white-space:nowrap">{tape}</span>'
            f'<span style="width:4px;height:50px;background:{ORANGE};border-radius:2px;{anim("curseur", .9, debut, "linear", "infinite")}"></span>'
            '</div></div></div>'
            f'<div style="position:absolute;left:490px;top:960px;width:100px;height:100px;border-radius:50px;background:rgba(255,255,255,.55);'
            f'border:5px solid rgba(255,255,255,.95);z-index:70;{anim("appui", .7, debut + .15)}"></div>'
            f'<div style="position:absolute;left:90px;right:90px;top:880px;z-index:33;{anim("monte", .6, prepa, RESSORT)}">'
            f'<div style="background:{PAPIER};border-radius:48px;padding:44px 44px 50px;box-shadow:0 30px 80px rgba(0,0,0,.5)">'
            f'<div style="display:flex;align-items:center;gap:22px"><img src="{E(s["castor"])}" style="width:120px;height:120px;object-fit:contain;'
            f'{anim("flotte", 1.0, prepa, "ease-in-out", "infinite")}">'
            f'<div style="font-weight:900;font-size:46px;color:{ENCRE};line-height:1.1">Ton quiz sur «&nbsp;{E(s["sujet"])}&nbsp;»</div></div>'
            f'{etapes}</div></div>')


def scene(k, s, debut, fin, mots, temps):
    duree = fin - debut
    entree = s.get('entree') if s.get('entree') in ENTREES else 'fondu'
    if s['type'] == 'flit':
        morceaux = [scene_flit(s, debut, fin)]
    else:
        morceaux = [fond_photo(s, debut, duree)]
        bascule = None
        if s.get('photo2'):  # la photo qui change au milieu de la phrase, sur le mot qui l'appelle (Artemis puis le puits lunaire, V13)
            bascule = instant_du_mot(s.get('photo2_mot'), mots, temps, debut + duree * .5)
            if debut + .8 <= bascule <= fin - .8:
                mouvement = 'recule' if s.get('mouvement') != 'recule' else 'avance'
                morceaux.append(f'<img class="photo" src="{E(s["photo2"])}" style="animation:entre .25s ease-out {bascule:.3f}s 1 both,'
                                f'{mouvement} {fin - bascule + 1:.3f}s {MOUVEMENTS[mouvement]} {bascule:.3f}s 1 both">')
            else:
                bascule = None
        if s.get('photo') or s.get('clip') or bascule:
            morceaux.append('<div class="voile"></div>')
        if s['type'] == 'titre':
            morceaux.append(scene_titre(s, debut))

        def temps_de(h):
            t0 = instant_du_mot(h.get('mot'), mots, temps, debut + min(.6, duree * .3))
            prec = t0
            for i, it in enumerate(h.get('items') or []):  # un élément sans mot retrouvé tombe juste après le précédent
                t = instant_du_mot(it.get('mot'), mots, temps, None)
                it['t'] = t if t is not None and t >= prec else prec + (.35 if i else 0)
                prec = it['t']
            return t0
        morceaux.append(habillages_html([h for h in s.get('habillages') or [] if h.get('type') in HABILLAGES], temps_de))
        if bascule and s.get('credit2'):
            morceaux.append(f'<div class="credit" style="animation:cache .01s step-end {bascule:.3f}s 1 forwards">{E(s.get("credit") or "")}</div>'
                            f'<div class="credit" style="{anim("entre", .2, bascule)}">{E(s["credit2"])}</div>')
        elif s.get('credit'):
            morceaux.append(f'<div class="credit">{E(s["credit"])}</div>')
    if entree == 'flash':
        morceaux.append(f'<div style="position:absolute;inset:0;background:#FFF8E6;z-index:80;{anim("eclair", .35, debut)}"></div>')
    effet = {'balayage': f'animation:balaye .42s cubic-bezier(.7,0,.2,1) {debut:.3f}s 1 both',
             'secousse': f'animation:entre {ENTREE:.3f}s ease-out {debut:.3f}s 1 both,secoue .5s ease-out {debut + .05:.3f}s 1 both'}.get(entree)
    return f'<div class="scene" style="z-index:{10 + k};{effet or anim("entre", ENTREE, debut)}">{"".join(morceaux)}</div>'


def sous_titres(mots, temps, fin_phrase):
    """Chaque morceau s'affiche à son premier mot, s'efface à l'arrivée du suivant ; chaque mot s'allume quand la voix le dit."""
    sortie = []
    for g, a, b in morceaux_de_sous_titres(mots, temps, fin_phrase):
        spans = ''.join(f'<span class="m" style="{anim("allumeJ" if mots[i][1] else "allume", .01, max(a, temps[i] - .03), "step-end")}">'
                        f'{E(mots[i][0])}</span>' for i in g)
        # il s'efface à l'instant même où le suivant entre (60 ms avant son premier mot) : décalés, ils se superposaient (essai Lune, 08/12)
        sortie.append(f'<div class="st" style="animation:entre .01s step-end {a - .06:.3f}s 1 both,cache .01s step-end {b - .06:.3f}s 1 forwards">'
                      f'<span class="b" style="{anim("vie", .45, a - .06, RESSORT)}">{spans}</span></div>')
    return ''.join(sortie)


def carte_fin(debut, castor):
    return (f'<div class="scene" style="z-index:950;background:radial-gradient(120% 70% at 50% 40%,#22305A 0%,{ENCRE} 72%);{anim("entre", .3, debut)}">'
            f'<div style="position:absolute;left:390px;top:520px;width:300px;height:300px;{anim("pop", .5, debut + .1)}">'
            f'<img src="{E(castor)}" style="width:300px;height:300px;object-fit:contain;{anim("saute", 1.1, debut + .6, "ease-in-out", "infinite")}"></div>'
            f'<div style="position:absolute;left:0;right:0;top:800px;text-align:center;font-family:Pacifico,cursive;font-size:250px;line-height:1.1;color:{JAUNE};'
            f'text-shadow:0 12px 40px rgba(0,0,0,.45);{anim("pop", .5, debut + .25)}">flit</div>'
            f'<div style="position:absolute;left:0;right:0;top:1200px;text-align:center;font-weight:900;font-size:56px;{anim("pop", .5, debut + .5)}">'
            f'La culture, <span class="h">là où tu es.</span></div>'
            f'<div style="position:absolute;left:0;right:0;top:1330px;display:flex;justify-content:center;{anim("pop", .5, debut + .8)}">'
            f'<span style="background:{ORANGE};color:{ENCRE};font-weight:900;font-size:44px;padding:22px 44px;border-radius:60px;'
            f'box-shadow:0 12px 0 #B8720C">Télécharge Flit, iPhone et Android</span></div></div>')


def textes_montres(plan):
    """Tous les textes que la vidéo montre (sous titres, titre, habillages, crédits) : sans tiret, et relus par le contrôle."""
    textes = [p['sous_titre'] for p in plan['phrases']] + [m['t'] for m in plan['titre']] + [plan.get('sous_ligne', ''), plan.get('sujet', '')]
    for p in plan['phrases']:
        textes += [p.get('credit', ''), p.get('credit2', '')]
        for h in p.get('habillages') or []:
            textes += [h.get('texte', ''), h.get('sous', ''), h.get('titre', '')] + [it.get('texte', '') for it in h.get('items') or []]
    return [re.sub(r'\[\[|\]\]', '', t) for t in textes if t]


def verifier(plan):
    fautes = [t for t in textes_montres(plan) if TIRETS.search(t)]
    if fautes:
        raise ValueError('tiret dans : ' + ' | '.join(fautes))


def ecrire(plan, minutage, chemin, castor):
    """plan : {'titre': [...], 'sous_ligne', 'sujet', 'etiquette', 'phrases': [{'type' (titre, photo, flit, fin), 'sous_titre', 'photo',
    'credit', 'photo2', 'photo2_mot', 'credit2', 'mouvement', 'entree', 'clip', 'habillages': [...]}]}.
    minutage : [{'debut', 'fin', 'segments'?}] de la voix, une entrée par phrase. Rend la durée totale de la vidéo (secondes)."""
    verifier(plan)
    phrases = plan['phrases']
    assert len(phrases) == len(minutage)
    fin_voix = minutage[-1]['fin']
    total = round(fin_voix + FIN, 2)
    corps, st = [], []
    debut_fin = None
    for k, (p, m) in enumerate(zip(phrases, minutage)):
        debut = 0 if k == 0 else m['debut'] - .08
        fin = minutage[k + 1]['debut'] if k + 1 < len(minutage) else total
        mots = mots_de(p['sous_titre'])
        temps = temps_des_mots([w for w, _ in mots], m)
        if p['type'] == 'fin':
            debut_fin = debut
        else:
            s = dict(p, titre=plan['titre'], sous_ligne=plan.get('sous_ligne'), sujet=plan['sujet'], castor=castor, etiquette=plan.get('etiquette'))
            corps.append(scene(k, s, debut, fin, mots, temps))
        fin_st = m['fin'] + (.25 if k + 1 < len(minutage) else .9)
        if k + 1 < len(minutage):
            fin_st = min(fin_st, minutage[k + 1]['debut'] - .02)
        st.append(sous_titres(mots, temps, fin_st))
    corps.append(carte_fin(debut_fin if debut_fin is not None else fin_voix + .2, castor))
    with open(chemin, 'w') as f:
        f.write(f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>vidéo</title>{POLICES}<style>{CSS}</style></head>'
                f'<body><div id="v">{"".join(corps)}{"".join(st)}</div></body></html>')
    return total
