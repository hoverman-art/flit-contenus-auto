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
    t = re.sub(r'  +', ' ', _HORS_POLICE.sub('', str(t)))
    t = re.sub(r' (?=[:;!?»])', '\u00a0', t).replace('« ', '«\u00a0')  # « Paris / : « Emily » » : un signe ne commence jamais une ligne (26/12/2026)
    return html.escape(t)  # jamais strip : la saisie animée passe lettre par lettre, espaces compris


def img(chemin, style):
    """Une image de flit-reels/public, désignée par son chemin relatif (« carrousel/neand_biface.jpg »)."""
    return f'<img src="@img/{chemin}" alt="" style="{style}">'


def fond(photo, pos='50% 50%', zoom=1, ty=0, large=False):
    if large:  # un poisson, un panorama : la photo entière entre le logo et la pastille, sur elle même floutée (27/12/2026)
        src = photo if photo.endswith('.jpg') else f'carrousel/{photo}.jpg'
        return (img(src, f'position:absolute;left:-60px;top:-60px;width:{W + 120}px;height:{H + 120}px;object-fit:cover;filter:blur(38px) brightness(.55)')
                + img(src, f'position:absolute;left:0;top:150px;width:{W}px;height:540px;object-fit:contain;filter:saturate(1.1) contrast(1.03)'))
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
        fond(c['photo'], c.get('pos', '50% 50%'), c.get('zoom', 1), c.get('ty', 0), c.get('large', False)), degrade(30), logo(78, 56, 40), credit(c['credit']),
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
        fond(a['photo'], a.get('pos', '50% 50%'), a.get('zoom', 1), a.get('ty', 0), a.get('large', False)), degrade(), logo(78, 56, 40), credit(a['credit']),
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


def slide_flit(j):
    """La dernière diapo (26/12/2026) : le castor officiel (image validée du film de la mascotte, fond prolongé), une vraie question de l'app
    d'aujourd'hui, les deux magasins. Aucun chiffre, aucune promesse de vérification. Le texte reste au dessus et au dessous du castor."""
    texte = lambda haut, taille, t, large=952, plus='': (f'<div style="position:absolute;left:64px;top:{haut}px;width:{large}px;font-family:{F};font-weight:900;'
                                                         f'font-size:{taille}px;line-height:1.14;color:{ENCRE};letter-spacing:-1px;{plus}">{t}</div>')
    return ''.join([
        img('castor_fin.jpg', f'position:absolute;left:0;top:0;width:{W}px;height:{H}px'),
        logo(78, 60, 40, ENCRE).replace('text-shadow:0 10px 30px rgba(0,0,0,.25)', ''),
        texte(160, 88, 'La culture, ça se joue.'),
        texte(296, 60, 'Choisis un sujet, invite tes amis, jouez ensemble.', 560),
        f'<div style="position:absolute;left:64px;top:560px;width:540px;height:124px;border-radius:62px;background:{ENCRE};display:flex;align-items:center;'
        f'padding:0 30px 0 18px;box-sizing:border-box;gap:20px"><span style="width:88px;height:88px;border-radius:44px;background:{JAUNE};display:grid;place-items:center;flex:none">'
        f'<svg aria-hidden="true" width="46" height="46" viewBox="0 0 24 24" fill="none" stroke="{ENCRE}" stroke-width="3.6" stroke-linecap="round">'
        '<path d="M12 5v14M5 12h14"></path></svg></span>'
        f'<span style="font-family:{F};font-weight:900;font-size:54px;color:{PAPIER};letter-spacing:1px">S’ABONNER</span></div>',
        f'<div style="position:absolute;left:672px;top:300px;width:352px;height:750px;border-radius:52px;background:#0B0F1D;padding:11px;box-sizing:border-box;'
        f'transform:rotate(3deg);box-shadow:0 30px 60px rgba(80,45,0,.45)">'
        + img('ecran_question.jpg', 'width:100%;height:100%;object-fit:cover;object-position:50% 0%;border-radius:42px') + '</div>',
        texte(1272, 38, 'Sur l’App Store et Google Play', 952, 'text-align:center;letter-spacing:0;'),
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
