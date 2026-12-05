"""Gabarit A « Les bonnes nouvelles culture du jour » en HTML/CSS, 1080 x 1350 : la même mise en page que
flit-reels/src/serie/CarrBonnesNouvelles.tsx, pilotée par un JSON par jour (jours/JJMM.json, même forme que JOUR_JJMM).

Une seule source de design pour trois usages (conseil de Fable, 04/12/2026) :
  local/JJMM/NN.html            la page que rendu.mjs photographie (images lues dans flit-reels/public)
  canvas/project/JJMM-NN.dc.html l'artboard du canevas Claude Design (images en /_blob/ via blobs.json)
  et, plus tard, le serveur flit-api, qui n'aura qu'à écrire le JSON.

Usage : python3 -I gabarit.py JJMM [JJMM ...]
Règles : aucun tiret dans les textes, une photo libre et créditée par slide, une seule slide Flit à la fin.
"""
import html, json, os, re, sys

ICI = os.path.dirname(os.path.abspath(__file__))
PUBLIC = os.environ.get('FLIT_PUBLIC') or os.path.join(os.path.dirname(ICI), 'public')
ENCRE, PAPIER, ORANGE, JAUNE, CREME = '#161D33', '#FBF7EF', '#F39B18', '#FAC738', '#F4EFE6'
F = "'Nunito','SF Pro Rounded',system-ui,sans-serif"
W, H = 1080, 1350
POLICES = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Nunito:wght@700;800;900&amp;family=Pacifico&amp;display=block">'
PREMIERE_DU_CANEVAS = ('0412', '01')  # l'artboard d'entrée du canevas « Flit, carrousels du jour »
TIRETS = re.compile(r'[‐‒–—―]| - ')
_HORS_POLICE = re.compile(r'[\u3000-\uffff\U00010000-\U0010ffff\u2600-\u27bf\u2b00-\u2bff\ufe0f\u200d]')


def E(t):  # les polices n'ont ni idéogrammes ni émojis (« NEIRO ▯▯ » vu le 04/12) : ces caractères ne s'affichent pas
    return html.escape(re.sub(r'  +', ' ', _HORS_POLICE.sub('', str(t))))  # jamais strip : la saisie animée passe lettre par lettre, espaces compris


def img(chemin, style):
    """Une image de flit-reels/public, désignée par son chemin relatif (« carrousel/neand_biface.jpg »)."""
    return f'<img src="@img/{chemin}" alt="" style="{style}">'


def fond(photo, pos='50% 50%', zoom=1, ty=0):
    masque = ';-webkit-mask-image:linear-gradient(#000 62%,transparent 99%);mask-image:linear-gradient(#000 62%,transparent 99%)' if ty < 0 else ''
    return img(photo if photo.endswith('.jpg') else f'carrousel/{photo}.jpg', f'position:absolute;left:0;top:0;width:{W}px;height:{H}px;object-fit:cover;object-position:{pos};'
                                          f'transform:translateY({ty}px) scale({zoom});filter:saturate(1.1) contrast(1.03){masque}')


def degrade(de=38):
    return (f'<div style="position:absolute;inset:0;background:linear-gradient(rgba(22,29,51,.35),rgba(22,29,51,0) 18%,'
            f'rgba(22,29,51,0) {de}%,rgba(22,29,51,.82) {de + 24}%,{ENCRE} 100%)"></div>')


def logo(taille, gauche, haut, couleur=JAUNE):
    return (f'<div style="position:absolute;left:{gauche}px;top:{haut}px;font-family:Pacifico,cursive;font-size:{taille}px;color:{couleur};'
            f'line-height:1;text-shadow:0 10px 30px rgba(0,0,0,.25)">flit</div>')


def credit(t):
    return (f'<div style="position:absolute;right:26px;top:30px;max-width:560px;text-align:right;font-family:{F};font-weight:700;font-size:17px;'
            f'line-height:1.3;color:rgba(251,247,239,.9);text-shadow:0 1px 4px rgba(0,0,0,.7);background:rgba(11,15,29,.55);padding:5px 12px;'
            f'border-radius:10px">{E(t)}</div>')


def fleche_main(c=PAPIER, taille=150):
    return (f'<svg aria-hidden="true" width="{taille}" height="{taille * 0.62:.0f}" viewBox="0 0 160 100" fill="none" stroke="{c}" stroke-width="7" '
            f'stroke-linecap="round" stroke-linejoin="round"><path d="M8 70 C 40 92, 92 88, 138 40"></path><path d="M110 38 L 140 36 L 136 66"></path></svg>')


def petite_fleche():
    return (f'<div style="position:absolute;right:52px;bottom:46px;width:64px;height:64px;border-radius:32px;background:rgba(251,247,239,.16);'
            f'display:grid;place-items:center"><svg aria-hidden="true" width="34" height="34" viewBox="0 0 24 24" fill="none" stroke="{PAPIER}" '
            f'stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14"></path><path d="M13 6l6 6-6 6"></path></svg></div>')


def surligne(t, pad='0 14px', rayon=12):
    return (f'<span style="background:{JAUNE};color:{ENCRE};padding:{pad};border-radius:{rayon}px;box-decoration-break:clone;'
            f'-webkit-box-decoration-break:clone">{E(t)}</span>')


def couverture(j):
    c = j['couverture']
    titre = ''.join(surligne(m['t']) if m.get('h') else f'<span>{E(m["t"])}</span>' for m in c['titre'])
    # Ancré par le BAS, juste au dessus de « Et aussi » : un titre de cinq lignes recouvrait la ligne (essai du 06/12) ; il monte sur la photo
    longueur = len(''.join(m['t'] for m in c['titre']))
    taille = 88 if longueur <= 42 else 78 if longueur <= 58 else 70
    return ''.join([
        fond(c['photo'], c.get('pos', '50% 50%'), c.get('zoom', 1), c.get('ty', 0)), degrade(30), logo(78, 56, 40), credit(c['credit']),
        f'<div style="position:absolute;left:60px;right:60px;bottom:{1350 - 1030}px;text-align:center;font-family:{F};font-weight:900;font-size:{taille}px;'
        f'line-height:1.16;color:{PAPIER};letter-spacing:-1px">{titre}</div>',
        f'<div style="position:absolute;left:80px;right:80px;top:1056px;text-align:center;font-family:{F};font-weight:800;font-size:30px;'
        f'color:{CREME}">{E(c["aussi"])}</div>',
        f'<div style="position:absolute;left:64px;bottom:70px;transform:rotate(-4deg);background:{ORANGE};color:{ENCRE};font-family:{F};'
        f'font-weight:900;font-size:32px;letter-spacing:2px;padding:14px 26px;border-radius:10px;box-shadow:0 10px 30px rgba(0,0,0,.35)">{E(j["date"])}</div>',
        f'<div style="position:absolute;right:70px;bottom:64px">{fleche_main()}</div>',
    ])


def actu(a, n):
    return ''.join([
        fond(a['photo'], a.get('pos', '50% 50%'), a.get('zoom', 1), a.get('ty', 0)), degrade(), logo(78, 56, 40), credit(a['credit']),
        f'<div style="position:absolute;left:64px;right:64px;bottom:130px;display:flex;flex-direction:column;gap:22px;align-items:flex-start">',
        f'<div style="display:flex;align-items:center;gap:14px;background:{CREME};border-radius:999px;padding:8px 26px 8px 8px">'
        f'<span style="width:50px;height:50px;border-radius:25px;background:{ORANGE};color:{ENCRE};display:grid;place-items:center;font-family:{F};'
        f'font-weight:900;font-size:30px">{n}</span><span style="font-family:{F};font-weight:900;font-size:28px;letter-spacing:3px;color:{ENCRE}">'
        f'{E(a["rubrique"])}</span></div>',
        f'<div style="font-family:{F};font-weight:900;font-size:60px;line-height:1.08;color:{PAPIER};letter-spacing:-1px;'
        f'text-shadow:0 4px 24px rgba(0,0,0,.35)">{E(a["phrase"])}</div>',
        f'<div style="font-family:{F};font-weight:700;font-size:31px;line-height:1.36;color:{CREME}">{E(a["detail"])}</div>',
        '</div>',
        f'<div style="position:absolute;left:64px;bottom:62px;font-family:{F};font-weight:700;font-size:21px;color:#AEB4C6">{E(a["sources"])}</div>',
        petite_fleche(),
    ])


TEXTURE = ['carrousel/orsay_horloge', 'carrousel/orsay_nef', 'carrousel/gaia_sat', 'carrousel/voie_lactee', 'carrousel/dune_rum', 'carrousel/biou_vitrail2',
           'carrousel/bassin', 'v15/photos/monet', 'v15/photos/gare_hall', 'v15/photos/seine', 'v13/photos/earthrise', 'v13/photos/artemis']


def etiquette(t, gauche, haut, rot):
    return (f'<div style="position:absolute;left:{gauche}px;top:{haut}px;z-index:5;transform:rotate({rot}deg);background:{ORANGE};color:{ENCRE};'
            f'font-family:{F};font-weight:900;font-size:26px;letter-spacing:2px;padding:8px 16px;border-radius:10px;box-shadow:0 8px 20px rgba(0,0,0,.35)">{E(t)}</div>')


def slide_flit(j):
    mosaique = ''.join(
        img(f'{TEXTURE[(r * 4 + c * 7) % len(TEXTURE)]}.jpg', f'position:absolute;left:{c * 384}px;top:{(-218 if c % 2 else 0) + r * 412}px;width:360px;'
            f'height:388px;border-radius:28px;object-fit:cover;filter:grayscale(1) contrast(1.2) brightness(1.1);opacity:.5')
        for c in range(4) for r in range(6))
    return ''.join([
        f'<div style="position:absolute;left:-240px;top:-375px;width:1560px;height:2100px;transform:rotate(-8deg)">{mosaique}</div>',
        '<div style="position:absolute;inset:0;background:linear-gradient(180deg,rgba(22,29,51,.62) 0%,rgba(22,29,51,.40) 36%,rgba(22,29,51,.80) 70%,rgba(22,29,51,.94) 100%)"></div>',
        img('FlitMiniCheer.png', 'position:absolute;left:64px;top:52px;width:96px;height:96px;object-fit:contain'),
        logo(88, 172, 50),
        f'<div style="position:absolute;left:64px;top:172px;width:952px;font-family:{F};font-weight:900;font-size:84px;line-height:1.1;color:{PAPIER};'
        f'letter-spacing:-1px">La culture, {surligne("ça se joue", "4px 18px", 14)}.</div>',
        f'<div style="position:absolute;left:64px;top:392px;width:600px;height:400px;border-radius:36px;border:4px solid {PAPIER};overflow:hidden;'
        f'transform:rotate(-2deg);box-shadow:0 30px 70px rgba(0,0,0,.5);box-sizing:border-box">'
        + img('MultiHubSalleScene.png', 'width:100%;height:100%;object-fit:cover;object-position:88% 50%')
        + '<div style="position:absolute;left:0;right:0;bottom:0;height:190px;background:linear-gradient(rgba(22,29,51,0),rgba(22,29,51,.92))"></div>'
        f'<div style="position:absolute;left:28px;bottom:26px;width:544px;font-family:{F};font-weight:900;font-size:33px;line-height:1.18;color:{PAPIER}">'
        'La télé pose les questions, ton téléphone est la manette.</div></div>',
        etiquette('SOIRÉE QUIZ', 88, 372, -4),
        f'<div style="position:absolute;left:700px;top:388px;width:312px;height:678px;z-index:3;border-radius:48px;background:#0B0F1D;padding:10px;'
        f'box-sizing:border-box;transform:rotate(5deg);box-shadow:0 40px 90px rgba(0,0,0,.55);border:3px solid rgba(251,247,239,.18)">'
        + img('home.png', 'width:100%;height:100%;object-fit:cover;object-position:50% 0%;border-radius:38px') + '</div>',
        etiquette('L’APPLI', 800, 366, 4),
        f'<div style="position:absolute;left:64px;top:826px;width:600px;font-family:{F};font-weight:800;font-size:32px;line-height:1.25;color:{CREME}">'
        'Tape n’importe quel sujet. Flit lit les sources, écrit tes questions et vérifie chaque réponse.</div>',
        f'<div style="position:absolute;left:64px;top:960px;font-family:{F};font-weight:900;font-size:30px;color:{JAUNE}">Plus de 40 000 questions vérifiées</div>',
        f'<div style="position:absolute;left:64px;top:1060px;width:700px;font-family:{F};font-weight:800;font-size:30px;color:{PAPIER}">'
        'Une bonne nouvelle culture chaque jour</div>',
        f'<div style="position:absolute;left:800px;top:1040px;transform:rotate(55deg);z-index:4">{fleche_main(taille=110)}</div>',
        f'<div style="position:absolute;left:64px;top:1114px;width:952px;height:128px;border-radius:64px;background:{ORANGE};box-shadow:0 14px 0 #B8720C;'
        f'display:flex;align-items:center;padding:0 34px 0 20px;box-sizing:border-box;gap:24px">'
        f'<span style="width:88px;height:88px;border-radius:44px;background:{ENCRE};display:grid;place-items:center;flex:none">'
        f'<svg aria-hidden="true" width="46" height="46" viewBox="0 0 24 24" fill="none" stroke="{JAUNE}" stroke-width="3.6" stroke-linecap="round">'
        '<path d="M12 5v14M5 12h14"></path></svg></span>'
        f'<span style="font-family:{F};font-weight:900;font-size:62px;color:{ENCRE};letter-spacing:1px">S’ABONNER</span>'
        f'<span style="margin-left:auto;font-family:{F};font-weight:800;font-size:32px;color:{ENCRE}">@flitquiz1</span></div>',
        f'<div style="position:absolute;left:0;right:0;top:1268px;text-align:center;font-family:{F};font-weight:800;font-size:28px;color:{PAPIER}">'
        'Flit, sur l’App Store</div>',
        f'<div style="position:absolute;left:64px;top:1312px;width:952px;text-align:center;font-family:{F};font-weight:700;font-size:13px;line-height:1.3;'
        'color:rgba(244,239,230,.55)">Photos des actus vérifiées : NASA (domaine public), ESA (CC BY‑SA 3.0 IGO), NASA/JPL‑Caltech/ESO/R. Hurt et agence '
        'Meurisse (domaine public), Roman Eisele, Daniel Lu, Steffen 962, Espirat et DiscoA340 (CC BY‑SA 4.0), Georgios Liakopoulos (CC BY‑SA 3.0), '
        'Claude Monet (domaine public)</div>',
    ])


def slides(j):
    return [('Couverture', couverture(j))] + [(f'Actu {i + 1}, {a["rubrique"].capitalize()}', actu(a, i + 1)) for i, a in enumerate(j['actus'])] + [('Slide Flit', slide_flit(j))]


def verifier(j):
    """Garde fous du fondateur, avant tout rendu : aucun tiret visible, un crédit par photo, cinq actus au plus."""
    textes = [j['date'], j['couverture']['aussi'], j['couverture']['credit']] + [m['t'] for m in j['couverture']['titre']]
    for a in j['actus']:
        textes += [a['rubrique'], a['phrase'], a['detail'], a['sources'], a['credit']]
        if not a['credit'].strip():
            sys.exit(f'photo sans crédit : {a["photo"]}')
    fautes = [t for t in textes if TIRETS.search(t)]
    if fautes:
        sys.exit('tiret dans : ' + ' | '.join(fautes))
    if not 1 <= len(j['actus']) <= 5:
        sys.exit('il faut entre une et cinq actus')


def ecrire(cle, blobs):
    j = json.load(open(os.path.join(ICI, 'jours', f'{cle}.json')))
    verifier(j)
    racine = f'position:relative;width:{W}px;height:{H}px;overflow:hidden;background:{ENCRE};font-family:{F};color:{PAPIER}'
    os.makedirs(os.path.join(ICI, 'local', cle), exist_ok=True)
    pages = []
    for k, (titre, corps) in enumerate(slides(j), 1):
        nom = f'{k:02d}'
        local = re.sub(r'@img/([^"]+)', lambda m: 'file://' + os.path.join(PUBLIC, m.group(1)), corps)
        with open(os.path.join(ICI, 'local', cle, f'{nom}.html'), 'w') as f:
            f.write(f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>{cle} {nom}</title>{POLICES}<style>body{{margin:0}}</style></head>'
                    f'<body><div id="slide" style="{racine}">{local}</div></body></html>')
        pages.append(nom)
        if blobs is not None:
            manque = sorted(set(re.findall(r'@img/([^"]+)', corps)) - set(blobs))
            if manque:
                sys.exit('images sans blob : ' + ', '.join(manque))
            dc = re.sub(r'@img/([^"]+)', lambda m: blobs[m.group(1)], corps)
            os.makedirs(os.path.join(ICI, 'canvas', 'project'), exist_ok=True)
            fichier = 'Main' if (cle, nom) == PREMIERE_DU_CANEVAS else f'{cle}-{nom}'
            with open(os.path.join(ICI, 'canvas', 'project', f'{fichier}.dc.html'), 'w') as f:
                f.write(f'''<!doctype html>
<html lang="fr">
<head>
<meta charset="utf-8">
<title>{E(j["date"].capitalize())}, {E(titre)}</title>
<script src="./support.js"></script>
</head>
<body>
<x-dc>
<helmet>
{POLICES}
<style>
body{{margin:0}}
</style>
</helmet>
<div style="{racine}">
{dc}
</div>
</x-dc>
<script type="text/x-dc" data-dc-script data-props='{{"$preview":{{"width":{W},"height":{H}}}}}'>
class Component extends DCLogic {{
renderVals() {{ return {{}}; }}
}}
</script>
</body>
</html>
''')
    return pages


def images_utilisees(cles):
    vues = set()
    for cle in cles:
        j = json.load(open(os.path.join(ICI, 'jours', f'{cle}.json')))
        for _, corps in slides(j):
            vues |= set(re.findall(r'@img/([^"]+)', corps))
    return sorted(vues)


if __name__ == '__main__':
    cles = sys.argv[1:] or sorted(f[:-5] for f in os.listdir(os.path.join(ICI, 'jours')) if f.endswith('.json'))
    bf = os.path.join(ICI, 'blobs.json')
    blobs = json.load(open(bf)) if os.path.exists(bf) else None
    for cle in cles:
        print(cle, len(ecrire(cle, blobs)), 'slides', 'avec canevas' if blobs is not None else 'sans canevas')


def ecrire_jour(j, dossier):
    """La chaîne automatique : écrit les pages du jour `j` (dict) dans `dossier`, images lues dans PUBLIC. Rend la liste des pages."""
    verifier(j)
    racine = f'position:relative;width:{W}px;height:{H}px;overflow:hidden;background:{ENCRE};font-family:{F};color:{PAPIER}'
    os.makedirs(dossier, exist_ok=True)
    pages = []
    for k, (titre, corps) in enumerate(slides(j), 1):
        local = re.sub(r'@img/([^"]+)', lambda m: 'file://' + os.path.join(PUBLIC, m.group(1)), corps)
        chemin = os.path.join(dossier, f'{k:02d}.html')
        with open(chemin, 'w') as f:
            f.write(f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>{k:02d}</title>{POLICES}<style>body{{margin:0}}</style></head>'
                    f'<body><div id="slide" style="{racine}">{local}</div></body></html>')
        pages.append(chemin)
    return pages
