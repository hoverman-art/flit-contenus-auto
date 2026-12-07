"""Gabarit vidéo C/D « l'info du jour » en HTML/CSS, 1080 x 1920, dans le style de la vidéo Téléthon validée le 04/12/2026 :
photo plein cadre qui avance doucement, sous titre en phrase entière dans un cartouche sombre (mots clés en jaune), grand titre
« INFO DU JOUR » à l'ouverture, chiffre géant, carte d'info, recherche « De quoi on parle ? » dans Flit, carte de fin (castor, logo,
« La culture, là où tu es. », « Télécharge Flit sur l'App Store »).

Toutes les animations sont des @keyframes CSS posées sur le minutage EXACT de la voix (une scène par phrase) : capture_video.mjs pose
currentTime de chaque animation image par image, comme pour les stories. Aucun tiret dans un texte montré (vérifié ici).
"""
import html, os, re

ENCRE, PAPIER, ORANGE, JAUNE, CREME = '#161D33', '#FBF7EF', '#F39B18', '#FAC738', '#F4EFE6'
F = "'Nunito','SF Pro Rounded',system-ui,sans-serif"
W, H = 1080, 1920
FIN = 3.4      # secondes de carte de fin après la dernière phrase
ENTREE = 0.35  # fondu d'entrée d'une scène
POLICES = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Nunito:wght@700;800;900&amp;family=Pacifico&amp;display=block">'
TIRETS = re.compile(r'[‐‒–—―]| - ')
_HORS_POLICE = re.compile(r'[\u3000-\uffff\U00010000-\U0010ffff\u2600-\u27bf\u2b00-\u2bff\ufe0f\u200d]')


def E(t):  # les polices n'ont ni idéogrammes ni émojis (« NEIRO ▯▯ » vu le 04/12) : ces caractères ne s'affichent pas
    return html.escape(re.sub(r'  +', ' ', _HORS_POLICE.sub('', str(t))))  # jamais strip : la saisie animée passe lettre par lettre, espaces compris

CSS = f"""
*{{box-sizing:border-box}} body{{margin:0;background:{ENCRE}}}
#v{{position:relative;width:{W}px;height:{H}px;overflow:hidden;background:{ENCRE};font-family:{F};color:{PAPIER}}}
.scene{{position:absolute;inset:0;overflow:hidden}}
.photo{{position:absolute;inset:-2px;width:{W + 4}px;height:{H + 4}px;object-fit:cover;filter:saturate(1.08) contrast(1.03)}}
.voile{{position:absolute;inset:0;background:linear-gradient(180deg,rgba(22,29,51,.62) 0%,rgba(22,29,51,.12) 30%,rgba(22,29,51,.18) 58%,rgba(22,29,51,.78) 100%)}}
.credit{{position:absolute;left:60px;right:60px;bottom:64px;text-align:center;font-weight:700;font-size:22px;color:rgba(251,247,239,.78);
  text-shadow:0 1px 6px rgba(0,0,0,.7)}}
.st{{position:absolute;left:70px;right:70px;top:200px;display:flex;justify-content:center;z-index:1000}}
.st span.b{{background:rgba(22,29,51,.9);border-radius:30px;padding:22px 34px;font-weight:900;font-size:54px;line-height:1.16;text-align:center;
  color:{PAPIER};box-shadow:0 18px 50px rgba(0,0,0,.35);max-width:940px}}
.h{{color:{JAUNE}}}
.sur{{background:{JAUNE};color:{ENCRE};padding:0 16px;border-radius:14px;box-decoration-break:clone;-webkit-box-decoration-break:clone}}
@keyframes entre{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes avance{{from{{transform:scale(1.0) translate(0,0)}}to{{transform:scale(1.13) translate(-1.2%,-1%)}}}}
@keyframes pop{{0%{{opacity:0;transform:translateY(30px) scale(.92)}}70%{{opacity:1;transform:translateY(-4px) scale(1.02)}}100%{{opacity:1;transform:none}}}}
@keyframes vie{{0%{{opacity:0;transform:translateY(18px) scale(.95)}}7%{{opacity:1;transform:none}}95%{{opacity:1;transform:none}}100%{{opacity:0}}}}
@keyframes lettre{{from{{opacity:0}}to{{opacity:1}}}}
@keyframes curseur{{0%,49%{{opacity:1}}50%,100%{{opacity:0}}}}
@keyframes saute{{0%,100%{{transform:translateY(0) rotate(-3deg)}}50%{{transform:translateY(-26px) rotate(3deg)}}}}
@keyframes choc{{0%{{transform:scale(1.38)}}16%{{transform:scale(1.03)}}100%{{transform:scale(1.12)}}}}
@keyframes glisse{{from{{transform:scale(1.2) translateX(-4.5%)}}to{{transform:scale(1.2) translateX(4.5%)}}}}
@keyframes recule{{from{{transform:scale(1.28)}}to{{transform:scale(1.0)}}}}
@keyframes eclair{{0%{{opacity:.92}}100%{{opacity:0}}}}
@keyframes balaye{{from{{clip-path:inset(0 100% 0 0)}}to{{clip-path:inset(0 0 0 0)}}}}
@keyframes secoue{{0%,100%{{transform:none}}15%{{transform:translate(-16px,7px) rotate(-1.2deg)}}35%{{transform:translate(14px,-9px) rotate(1deg)}}55%{{transform:translate(-9px,5px)}}75%{{transform:translate(6px,-3px)}}}}
"""
# Effets choisis par Gemini pour chaque phrase (fondateur, 05/12/2026 : « des animations plus fulgurantes ») ; un nom inconnu garde
# l'effet d'origine (fondu, photo qui avance), donc un mauvais choix ne casse jamais la vidéo.
MOUVEMENTS = {'avance': 'linear', 'choc': 'cubic-bezier(.2,.9,.25,1)', 'glisse': 'ease-in-out', 'recule': 'ease-out'}
ENTREES = ('fondu', 'flash', 'balayage', 'secousse')


def anim(nom, duree, debut, courbe='ease-out', fois='1'):
    return f'animation:{nom} {duree:.3f}s {courbe} {debut:.3f}s {fois} both'


def marque(t, classe='h'):
    """« [[mot]] » devient un mot en jaune."""
    return re.sub(r'\[\[(.+?)\]\]', lambda m: f'<span class="{classe}">{m.group(1)}</span>', E(t))


def titre_html(morceaux):
    return ''.join(f'<span class="sur">{E(m["t"])}</span>' if m.get('h') else E(m['t']) for m in morceaux)


def scene(k, s, debut, fin):
    duree = fin - debut
    mouvement = s.get('mouvement') if s.get('mouvement') in MOUVEMENTS else 'avance'
    entree = s.get('entree') if s.get('entree') in ENTREES else 'fondu'
    if s.get('clip'):  # un vrai plan filmé (plans.py) : la capture pose l'image du plan qui correspond à chaque instant
        c = s['clip']
        fond = (f'<img class="photo clip" src="{E(c["dossier"])}/c{c["depart"] + 1:04d}.jpg" data-dossier="{E(c["dossier"])}" '
                f'data-debut="{debut:.3f}" data-depart="{c["depart"]}" data-n="{c["n"]}">')
    else:
        # une scène sans photo (photo_juste n'a trouvé aucune image qui ne trompe pas) a un fond PLEIN : transparente, elle laissait voir
        # la photo et le crédit de la scène d'avant, donc le visage d'une autre personne (essai du 07/12)
        fond = (f'<img class="photo" src="{E(s["photo"])}" style="{anim(mouvement, duree + 1.2, debut, MOUVEMENTS[mouvement])}">' if s.get('photo')
                else f'<div style="position:absolute;inset:0;background:radial-gradient(120% 80% at 50% 45%,#2A3A6E 0%,{ENCRE} 70%)"></div>')
    morceaux = [fond, '<div class="voile"></div>' if s.get('photo') or s.get('clip') else '']
    t = s['type']
    if t == 'titre':
        morceaux.append(
            f'<div style="position:absolute;left:70px;right:70px;top:760px;{anim("pop", .6, debut + .15)}">'
            f'<div style="display:inline-block;background:{ORANGE};color:{ENCRE};font-weight:900;font-size:34px;letter-spacing:3px;padding:10px 22px;'
            f'border-radius:12px;transform:rotate(-3deg);box-shadow:0 10px 30px rgba(0,0,0,.35)">{E(s.get("etiquette") or "INFO DU JOUR")}</div>'
            f'<div style="margin-top:26px;font-weight:900;font-size:86px;line-height:1.24;letter-spacing:-1px;text-shadow:0 6px 30px rgba(0,0,0,.45)">'
            f'{titre_html(s["titre"])}</div>'
            + (f'<div style="margin-top:22px;font-weight:900;font-size:48px;color:{JAUNE};text-shadow:0 4px 18px rgba(0,0,0,.6)">{E(s["sous_ligne"])}</div>'
               if s.get('sous_ligne') else '') + '</div>')
    elif t == 'chiffre':
        morceaux.append(
            f'<div style="position:absolute;left:40px;right:40px;top:700px;text-align:center;{anim("pop", .55, debut + .2)}">'
            f'<div style="font-weight:900;font-size:{190 if len(s["chiffre"]) <= 8 else 150}px;line-height:1;color:{JAUNE};letter-spacing:-3px;'
            f'text-shadow:0 10px 40px rgba(0,0,0,.55)">{E(s["chiffre"])}</div>'
            f'<div style="margin-top:22px;font-weight:800;font-size:48px;color:{PAPIER};text-shadow:0 4px 18px rgba(0,0,0,.7)">{E(s.get("legende", ""))}</div></div>')
    elif t == 'carte':
        morceaux.append(
            f'<div style="position:absolute;left:70px;right:70px;top:1220px;background:rgba(22,29,51,.92);border-radius:28px;padding:30px 36px;'
            f'box-shadow:0 20px 60px rgba(0,0,0,.4);{anim("pop", .55, debut + .25)}">'
            f'<div style="font-weight:900;font-size:30px;letter-spacing:2px;color:{JAUNE}">{E(s.get("carte_titre", "").upper())}</div>'
            f'<div style="margin-top:10px;font-weight:800;font-size:44px;line-height:1.2;color:{PAPIER}">{E(s.get("carte_texte", ""))}</div></div>')
    elif t == 'flit':
        lettres = list(s['sujet'])
        pas = min(.11, 1.3 / max(1, len(lettres)))
        tape = ''.join(f'<span style="{anim("lettre", .01, debut + .55 + i * pas, "step-end")}">{E(c) if c != " " else "&nbsp;"}</span>' for i, c in enumerate(lettres))
        morceaux.append(
            f'<div style="position:absolute;inset:0;background:radial-gradient(120% 80% at 50% 45%,#2A3A6E 0%,{ENCRE} 70%)"></div>'
            f'<div style="position:absolute;left:90px;right:90px;top:760px;background:{PAPIER};border-radius:40px;padding:38px 40px 46px;'
            f'box-shadow:0 30px 80px rgba(0,0,0,.5);{anim("pop", .5, debut + .1)}">'
            f'<div style="font-weight:900;font-size:44px;color:{ENCRE}">De quoi on parle ?</div>'
            f'<div style="margin-top:26px;height:116px;border:5px solid {ENCRE};border-radius:58px;display:flex;align-items:center;gap:18px;padding:0 34px">'
            f'<svg aria-hidden="true" width="46" height="46" viewBox="0 0 24 24" fill="none" stroke="{ENCRE}" stroke-width="3" stroke-linecap="round">'
            '<circle cx="11" cy="11" r="7"></circle><path d="M20 20l-4.2-4.2"></path></svg>'
            f'<span style="font-weight:800;font-size:50px;color:{ENCRE};white-space:nowrap">{tape}</span>'
            f'<span style="width:5px;height:58px;background:{ORANGE};border-radius:3px;{anim("curseur", .9, debut, "linear", "infinite")}"></span></div></div>'
            f'<img src="{E(s["castor"])}" style="position:absolute;left:770px;top:610px;width:200px;height:200px;object-fit:contain;'
            f'{anim("pop", .5, debut + .35)}">')
    if s.get('credit') and (s.get('photo') or s.get('clip')):
        morceaux.append(f'<div class="credit">{E(s["credit"])}</div>')
    if entree == 'flash':
        morceaux.append(f'<div style="position:absolute;inset:0;background:#FFF8E6;{anim("eclair", .35, debut)}"></div>')
    effet = {'balayage': f'animation:balaye .42s cubic-bezier(.7,0,.2,1) {debut:.3f}s 1 both',
             'secousse': f'animation:entre {ENTREE:.3f}s ease-out {debut:.3f}s 1 both,secoue .5s ease-out {debut + .05:.3f}s 1 both'}.get(entree)
    return f'<div class="scene" style="z-index:{10 + k};{effet or anim("entre", ENTREE, debut)}">{"".join(morceaux)}</div>'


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
            f'box-shadow:0 12px 0 #B8720C">Télécharge Flit sur l’App Store</span></div></div>')


def verifier(plan):
    textes = [p['sous_titre'] for p in plan['phrases']] + [m['t'] for m in plan['titre']] + [plan.get('sous_ligne', '')]
    textes += [p.get(c, '') for p in plan['phrases'] for c in ('chiffre', 'legende', 'carte_titre', 'carte_texte', 'credit')]
    fautes = [t for t in textes if t and TIRETS.search(t)]
    if fautes:
        raise ValueError('tiret dans : ' + ' | '.join(fautes))


def ecrire(plan, minutage, chemin, castor):
    """plan : {'titre': [...], 'sous_ligne': str, 'sujet': str, 'phrases': [{'sous_titre', 'type', 'photo', 'credit', 'chiffre', ...}]}
    minutage : [{'debut', 'fin'}] de la voix, une entrée par phrase. Rend la durée totale de la vidéo (secondes)."""
    verifier(plan)
    phrases = plan['phrases']
    assert len(phrases) == len(minutage)
    fin_voix = minutage[-1]['fin']
    total = round(fin_voix + FIN, 2)
    corps, sous_titres = [], []
    debut_fin = None
    for k, (p, m) in enumerate(zip(phrases, minutage)):
        debut = 0 if k == 0 else m['debut'] - .08
        fin = minutage[k + 1]['debut'] if k + 1 < len(minutage) else total
        if p['type'] == 'fin':
            debut_fin = debut
        else:
            s = dict(p, titre=plan['titre'], sous_ligne=plan.get('sous_ligne'), sujet=plan['sujet'], castor=castor, etiquette=plan.get('etiquette'))
            corps.append(scene(k, s, debut, fin))
        fin_st = m['fin'] + (.25 if k + 1 < len(minutage) else .9)
        if k + 1 < len(minutage):
            fin_st = min(fin_st, minutage[k + 1]['debut'] - .02)
        sous_titres.append(f'<div class="st" style="{anim("vie", fin_st - m["debut"] + .1, m["debut"] - .1)}"><span class="b">{marque(p["sous_titre"])}</span></div>')
    corps.append(carte_fin(debut_fin if debut_fin is not None else fin_voix + .2, castor))
    with open(chemin, 'w') as f:
        f.write(f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>vidéo</title>{POLICES}<style>{CSS}</style></head>'
                f'<body><div id="v">{"".join(corps)}{"".join(sous_titres)}</div></body></html>')
    return total
