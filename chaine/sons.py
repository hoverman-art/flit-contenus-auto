"""Les sons des documentaires, calculés par du code (aucun fichier pris ailleurs) : cloche, tic, éclat, palettes, klaxon, pièces, souffle, mer, nuit, nappes.
Chaque son est fabriqué une fois, puis gardé dans FLIT_DOCUMENTAIRES/sons."""
import array, json, math, os, random, subprocess, wave
import medias
from commun import RACINE

DOSSIER = os.path.join(medias.dossier('sortie/documentaires'), 'sons')
R = 48000
S = lambda f, t: math.sin(2 * math.pi * f * t)


def _bruit(graine, lissage=1.0):
    a, y = random.Random(graine), 0.0
    while True:
        y += (a.uniform(-1, 1) - y) * lissage
        yield y


def _rendre(duree, f):
    return [f(k / R) for k in range(int(duree * R))]


def _notes(evenements, duree, coup):
    """Mélange de petits coups : [(instant, réglage)] ; `coup(réglage)` rend ses échantillons."""
    m = [0.0] * int(duree * R)
    for t, x in evenements:
        for k, v in enumerate(coup(x)):
            i = int(t * R) + k
            if i < len(m):
                m[i] += v
    return m


def cloche():
    part = [(.5, .5, .55), (1, 1, .8), (1.19, .6, 1.0), (1.5, .45, 1.3), (2, .7, 1.2), (2.74, .35, 2.2), (3.76, .2, 3.2), (5.1, .12, 5)]
    b = _bruit(1, .5)
    return _rendre(4.6, lambda t: sum(a * S(174 * r, t) * math.exp(-t * d) for r, a, d in part) * min(1, t * 900) + next(b) * math.exp(-t * 90) * 1.4)


def tic():
    b = _bruit(2, .9)
    return _rendre(.09, lambda t: next(b) * math.exp(-t * 260) + .5 * S(2300, t) * math.exp(-t * 170))


def tocs():
    """Une seconde sur deux : l'horloge qu'on attend."""
    return _notes([(k * .5, 1 if k % 2 else .7) for k in range(8)], 4, lambda g: [g * v for v in tic()])


def eclat():
    b, c = _bruit(3, .7), _bruit(4, .06)
    a = random.Random(5)
    corps = _rendre(1.5, lambda t: next(b) * math.exp(-t * 22) + 2.4 * next(c) * math.exp(-t * 7) + 1.1 * S(62 - 20 * t, t) * math.exp(-t * 9))
    grelons = _notes([(.12 + a.random() ** .7 * 1.2, a.uniform(900, 2600)) for _ in range(46)], 1.5, lambda f: _rendre(.03, lambda t: .28 * S(f, t) * math.exp(-t * 160)))
    return [x + y for x, y in zip(corps, grelons)]


def palettes():
    a = random.Random(6)
    return _notes([(k * .045 + a.random() * .012, a.uniform(.5, 1)) for k in range(16)], .95, lambda g: [g * v for v in _rendre(.03, lambda t: (a.uniform(-1, 1) + S(1150, t)) * math.exp(-t * 190))])


def klaxons():
    def un(x):
        f, d, g = x
        return _rendre(d, lambda t: g * (math.tanh(3 * (S(f, t) + S(f * 1.26, t))) * .5) * min(1, t * 60, (d - t) * 40))
    m = _notes([(0, (392, .28, .8)), (.38, (392, .5, .8)), (.8, (330, .3, .55)), (1.2, (440, .22, .5)), (1.5, (440, .55, .5)), (1.9, (349, .6, .65)), (2.6, (392, .25, .5)), (2.95, (392, .5, .5))], 4, un)
    y, s = 0.0, []
    for v in m:
        y += (v - y) * .22; s.append(y)
    return s


def piece():
    return _notes([(0, 1), (.09, .7), (.2, .5), (.29, .3)], .9, lambda g: _rendre(.5, lambda t: g * (S(2093, t) + .7 * S(3136, t) + .4 * S(4700, t)) * math.exp(-t * 13)))


def souffle():
    b = _bruit(8, .25)
    return _rendre(.7, lambda t: next(b) * math.sin(math.pi * t / .7) ** 2 * (1 + 2 * t))


def pose():
    b = _bruit(9, .35)
    return _rendre(.22, lambda t: S(150 - 200 * t, t) * math.exp(-t * 26) + next(b) * math.exp(-t * 80) * .8)


def pluie_de_cases():
    a = random.Random(10)
    p = pose()
    return _notes([(k * .028 + a.random() * .02, a.uniform(.35, .8)) for k in range(24)], 1.1, lambda g: [g * v for v in p])


def fusees():
    b = _bruit(12, .12)
    return _notes([(t, g) for t, g in ((0, .8), (.55, 1), (.95, .6), (1.6, .9), (2.2, .7))], 3.6, lambda g: _rendre(1.1, lambda t: g * (3 * next(b) * math.exp(-t * 6) + S(70, t) * math.exp(-t * 11))))


def bougies():
    b = _bruit(13, .3)
    return _notes([(k * .28, 1) for k in range(10)], 3.2, lambda g: _rendre(.24, lambda t: next(b) * math.sin(math.pi * t / .24) ** 2))


# ---------- le théâtre de papier (25/12/2026) ----------

def papier():
    """Une feuille de carton qui claque en se posant."""
    b, c = _bruit(21, .8), _bruit(22, .15)
    return _rendre(.35, lambda t: .7 * next(b) * math.exp(-t * 60) + 1.6 * next(c) * math.exp(-t * 24) + .5 * S(190 - 300 * t, t) * math.exp(-t * 30))


def dechire():
    b, a = _bruit(23, .75), random.Random(24)
    dents = [a.random() for _ in range(400)]
    return _rendre(.62, lambda t: next(b) * (.25 + .75 * dents[int(t * 420) % 400] ** 2) * min(1, t * 60) * math.exp(-max(0, t - .34) * 14) * (.6 + t))


def encre():
    """L'encre qui boit le papier : un souffle grave et mouillé, quelques bulles."""
    b, a = _bruit(25, .05), random.Random(26)
    corps = _rendre(1.5, lambda t: 3 * next(b) * math.sin(math.pi * min(1, t / 1.5)) ** 1.5)
    bulles = _notes([(a.random() * 1.1, a.uniform(260, 700)) for _ in range(16)], 1.5, lambda f: _rendre(.07, lambda t: .16 * S(f + 2600 * t, t) * math.sin(math.pi * t / .07)))
    return [x + y for x, y in zip(corps, bulles)]


def pinceau():
    b = _bruit(27, .35)
    return _notes([(k * .3, g) for k, g in enumerate((.8, 1, .7, 1, .8, .9, .6))], 2.3, lambda g: _rendre(.27, lambda t: g * next(b) * math.sin(math.pi * t / .27) ** 1.6))


def ampoule():
    """Une rampe qui s'allume : un contact sec, puis un grésillement court."""
    b = _bruit(28, .9)
    return _rendre(.5, lambda t: next(b) * math.exp(-t * 220) + .22 * math.tanh(4 * S(100, t)) * math.exp(-t * 9) + .1 * S(3100, t) * math.exp(-t * 30))


NOTES = {n: k for k, n in enumerate('C Db D Eb E F Gb G Ab A Bb B'.split())}
# « Vive le vent » (James Pierpont, 1857, domaine public), le refrain : (note, octave, temps)
VENT = [('E', 5, 1), ('E', 5, 1), ('E', 5, 2), ('E', 5, 1), ('E', 5, 1), ('E', 5, 2), ('E', 5, 1), ('G', 5, 1), ('C', 5, 1.5), ('D', 5, .5), ('E', 5, 4),
        ('F', 5, 1), ('F', 5, 1), ('F', 5, 1.5), ('F', 5, .5), ('F', 5, 1), ('E', 5, 1), ('E', 5, 1), ('E', 5, .5), ('E', 5, .5), ('E', 5, 1), ('D', 5, 1), ('D', 5, 1), ('E', 5, 1), ('D', 5, 2), ('G', 5, 2)]
FIN = VENT[:17] + [('E', 5, 1), ('E', 5, .5), ('E', 5, .5), ('G', 5, 1), ('G', 5, 1), ('F', 5, 1), ('D', 5, 1), ('C', 5, 4)]


def _freq(n, o):
    return 440 * 2 ** ((NOTES[n] - 9) / 12 + o - 4)


def _lame(x):
    """Une lame de boîte à musique."""
    f, g = x
    return _rendre(1.5, lambda t: g * min(1, t * 700) * (S(f, t) * math.exp(-t * 3.6) + .32 * S(2 * f, t) * math.exp(-t * 6) + .2 * S(5.4 * f, t) * math.exp(-t * 22)))


def _pizz(x):
    f, g = x
    return _rendre(.5, lambda t: g * min(1, t * 500) * sum(S(f * k, t) * math.exp(-t * (5 + 4 * k)) / k for k in (1, 2, 3, 4)))


RESONANCE = 1.4             # secondes : la dernière note d'une boîte à musique s'éteint après la mesure


def _air(melodie, tempo, mineur, basses, octave=0, accords=True):
    pas, t, dessus, dessous = 60 / tempo, 0.0, [], []
    for n, o, d in melodie:
        n = {'E': 'Eb', 'A': 'Ab', 'B': 'Bb'}.get(n, n) if mineur else n
        dessus.append((t * pas, (_freq(n, o + octave), .5))); t += d
    for k, (grave, quinte) in enumerate(basses):
        for j in range(4):
            dessous.append(((k * 4 + j) * pas, (_freq(grave if j % 2 == 0 else quinte, 3 if j % 2 == 0 or not accords else 4), .5 if j % 2 == 0 else .3)))
    duree = t * pas + RESONANCE
    return [a + b for a, b in zip(_notes(dessus, duree, _lame), _notes(dessous, duree, _pizz))]


def boite_mystere():
    """Le refrain en mineur, à la boîte à musique et aux cordes pincées : la question. Deux tours, le second plus haut."""
    basses = [('C', 'G'), ('C', 'G'), ('C', 'G'), ('C', 'Eb'), ('F', 'C'), ('C', 'G'), ('G', 'D'), ('G', 'D')]
    a, b = _air(VENT, 116, True, basses), _air(VENT, 116, True, basses, octave=1)
    n = int(32 * 60 / 116 * R)
    m = a[:n] + [0.0] * len(b)
    for k, v in enumerate(a[n:]):
        m[n + k] += v
    for k, v in enumerate(b):
        m[n + k] += .85 * v
    return m


def boite_joyeuse():
    """Le même refrain en majeur, avec des grelots : la réponse."""
    basses = [('C', 'G'), ('C', 'G'), ('C', 'G'), ('C', 'E'), ('F', 'C'), ('C', 'G'), ('G', 'D'), ('C', 'G')]
    a, b = _air(FIN, 168, False, basses), _bruit(30, .95)
    g = _notes([(k * 60 / 336, .5 if k % 2 else 1) for k in range(66)], len(a) / R, lambda v: _rendre(.09, lambda t: v * (next(b) * .5 + S(5200, t) * .3 + S(6900, t) * .3) * math.exp(-t * 45)))
    return [x + .13 * y for x, y in zip(a, g)]


def _lavfi(expression, duree, chemin):
    subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-f', 'lavfi', '-i', expression, '-t', str(duree), '-ar', str(R), '-ac', '2', chemin], check=True)


FONDS = {   # longs, faits par ffmpeg : bruit filtré qui respire, ou accord tenu
    'vent': ("anoisesrc=c=pink:r=48000:a=.7:seed=9,bandpass=f=520:w=420,volume='.45+.4*sin(2*PI*t/5.3)*sin(2*PI*t/3.1)':eval=frame", 22),
    'mer': ("anoisesrc=c=brown:r=48000:a=.8:seed=3,lowpass=f=900,volume='.55+.45*sin(2*PI*t/6.4)':eval=frame", 25.6),
    'nuit': ("aevalsrc='.05*sin(2*PI*4300*t)*(.5+.5*sin(2*PI*17*t))*gt(sin(2*PI*1.3*t),.2)+.04*sin(2*PI*3900*t)*(.5+.5*sin(2*PI*23*t))*gt(sin(2*PI*.9*t+1),.3)+.09*(random(0)-.5)':s=48000,lowpass=f=6000", 20),
    'tension': ("aevalsrc='(.3*sin(2*PI*55*t)+.22*sin(2*PI*82.4*t+.6*sin(2*PI*.11*t))+.14*sin(2*PI*110.3*t)+.10*sin(2*PI*130.8*t+sin(2*PI*.07*t))+.05*sin(2*PI*261.9*t))*(.8+.2*sin(2*PI*.125*t))':s=48000,aecho=.8:.7:90|170:.3|.2", 48),
    'clair': ("aevalsrc='(.24*sin(2*PI*73.4*t)+.18*sin(2*PI*110*t)+.14*sin(2*PI*146.8*t+.5*sin(2*PI*.13*t))+.12*sin(2*PI*185*t)+.08*sin(2*PI*293.7*t+sin(2*PI*.09*t))+.05*sin(2*PI*440.5*t))*(.8+.2*sin(2*PI*.125*t))':s=48000,aecho=.8:.7:110|210:.3|.2", 48),
}
def armes():
    """Deux troupes qui se heurtent : le choc sourd des corps et des boucliers, puis une volée de lames."""
    b, c, a = _bruit(41, .5), _bruit(42, .05), random.Random(43)
    corps = _rendre(1.6, lambda t: 1.5 * next(b) * math.exp(-t * 30) + 3.2 * next(c) * math.exp(-t * 9) + 1.2 * S(74 - 22 * t, t) * math.exp(-t * 11))
    lames = _notes([(0, 1)] + [(.05 + a.random() * .95, a.uniform(.25, .7)) for _ in range(13)], 1.6, lambda g: [g * v for v in (lambda k: _rendre(.42, lambda t: .5 * math.exp(-t * 13) * sum(S(k * r, t) * p for r, p in ((1, .5), (1.52, .4), (2.31, .35), (3.17, .22), (4.6, .12)))))(a.uniform(1500, 2700))])
    return [x + y for x, y in zip(corps, lames)]


def brasier():
    """Le feu qui prend : un souffle grave, et le bois qui claque."""
    b, a = _bruit(44, .035), random.Random(45)
    fond = _rendre(2.6, lambda t: 5 * next(b) * min(1, t * 6) * math.exp(-t * .9))
    claque = _notes([(a.random() ** .8 * 2.4, a.uniform(.2, 1)) for _ in range(60)], 2.6, lambda g: [g * v for v in _rendre(.022, lambda t: a.uniform(-1, 1) * math.exp(-t * 330))])
    return [x + y for x, y in zip(fond, claque)]


def meule():
    """Une lourde pierre qui tourne : elle racle, par à-coups."""
    b, c = _bruit(46, .16), _bruit(47, .03)
    return _rendre(1.35, lambda t: (2.2 * next(b) * (.55 + .45 * abs(S(7.3, t))) + 3.4 * next(c)) * min(1, t * 9) * min(1, (1.35 - t) * 7))


def coup_de_pierre():
    """La pierre tombe à sa place : un coup profond, et une cloche lointaine."""
    b, c = _bruit(48, .3), _bruit(49, .05)
    return _rendre(2.4, lambda t: 1.6 * next(b) * math.exp(-t * 38) + 3 * next(c) * math.exp(-t * 10) + 1.8 * S(52 - 9 * t, t) * math.exp(-t * 6) + .28 * sum(S(392 * r, t) * p * math.exp(-t * d) for r, p, d in ((1, 1, 1.9), (2, .5, 2.6), (2.99, .3, 3.6))) * min(1, t * 200))


def burin():
    """Un coup de ciseau dans la pierre, et ses éclats."""
    b, a = _bruit(50, .8), random.Random(51)
    return [x + y for x, y in zip(_rendre(.6, lambda t: 1.3 * next(b) * math.exp(-t * 75) + .8 * S(190, t) * math.exp(-t * 34) + .3 * S(2350, t) * math.exp(-t * 60)), _notes([(.05 + a.random() * .4, a.uniform(1200, 3000)) for _ in range(14)], .6, lambda f: _rendre(.02, lambda t: .2 * S(f, t) * math.exp(-t * 220))))]


def etoffe():
    """Une bannière qui se déroule et claque au bout de sa course."""
    b, c = _bruit(60, .3), _bruit(61, .5)
    return _rendre(.75, lambda t: 1.3 * next(b) * math.sin(math.pi * min(1, t / .42)) ** 2 * (.6 + .4 * S(19, t)) + 1.8 * next(c) * math.exp(-max(0, t - .4) * 34) * (t > .4))


def foule():
    """Une foule qui acclame, au loin : trente voix sans mots, qui montent puis retombent."""
    a, b = random.Random(62), _bruit(63, .2)
    voix = [(a.uniform(150, 420), a.uniform(0, .35), a.uniform(4, 7), a.uniform(.02, .05), a.uniform(0, 6)) for _ in range(30)]
    def v(t):
        x = 0.0
        for f, d, w, m, q in voix:
            u = t - d
            if u > 0:
                p = 2 * math.pi * f * (u + .12 * math.sin(min(1.57, u * 2.4)) + m / w * math.sin(w * u + q))
                x += (math.sin(p) + .6 * math.sin(2 * p) + .5 * math.sin(3 * p) + .25 * math.sin(5 * p)) * min(1, u * 9) * math.exp(-u * 1.5)
        return .06 * x + .5 * next(b) * min(1, t * 6) * math.exp(-t * 1.5)
    return _rendre(2.2, v)


def eboulis():
    """Des blocs qui dégringolent : trois chocs de plus en plus sourds, et du gravier."""
    a, b = random.Random(64), _bruit(65, .3)
    return [x + y for x, y in zip(_notes([(.12, 1), (.3, .8), (.47, .95), (.72, .5), (.9, .3)], 1.4, lambda g: _rendre(.3, lambda t: g * (1.2 * next(b) * math.exp(-t * 34) + 1.3 * S(96 - 40 * t, t) * math.exp(-t * 18)))),
                                      _notes([(.2 + a.random() * 1.0, a.uniform(500, 1500)) for _ in range(40)], 1.4, lambda f: _rendre(.02, lambda t: .22 * S(f, t) * math.exp(-t * 200))))]


def jeton():
    """Un jeton de bronze qui se pose."""
    return _rendre(.3, lambda t: math.exp(-t * 17) * sum(S(f, t) * g for f, g in ((1180, .6), (1770, .35), (2960, .2))) * min(1, t * 900) + .8 * S(210, t) * math.exp(-t * 60))


def chaine():
    """Une lourde chaîne lancée qui se tend d'un coup."""
    a, b = random.Random(66), _bruit(67, .5)
    maillons = _notes([(k * .021 + a.random() * .012, a.uniform(900, 2300)) for k in range(16)] + [(.36 + a.random() * .7, a.uniform(700, 1800)) for _ in range(9)], 1.4, lambda f: _rendre(.12, lambda t: .32 * math.exp(-t * 38) * (S(f, t) + .6 * S(f * 1.53, t) + .4 * S(f * 2.7, t))))
    choc = _notes([(.3, 1)], 1.4, lambda g: _rendre(.8, lambda t: 1.4 * next(b) * math.exp(-t * 28) + 1.3 * S(88 - 20 * t, t) * math.exp(-t * 9) + .3 * S(640, t) * math.exp(-t * 8)))
    return [x + y for x, y in zip(maillons, choc)]


def sceau():
    """Le sceau qui s'abat : bois, table, et la cire qui s'écrase."""
    b, c = _bruit(68, .4), _bruit(69, .12)
    return _rendre(1.3, lambda t: 1.5 * next(b) * math.exp(-t * 48) + 2.0 * S(74 - 24 * t, t) * math.exp(-t * 8) + 1.0 * S(232, t) * math.exp(-t * 26) + 1.8 * next(c) * math.exp(-t * 11))


def galop():
    """Des chevaux qui partent : trois temps, encore et encore, qui s'éloignent."""
    b = _bruit(70, .3)
    pas = [(k * .4 + d + h, g * (1 - .3 * k / 5)) for k in range(5) for d, g in ((0, .7), (.095, .85), (.19, 1)) for h in (0, .053)]
    return _notes(pas, 2.3, lambda g: _rendre(.11, lambda t: g * (.7 * next(b) * math.exp(-t * 75) + S(168 - 260 * t, t) * math.exp(-t * 36))))


def pouf():
    """Quelqu'un surgit : un bouchon qui saute, un petit accord joyeux."""
    b = _bruit(71, .5)
    return _rendre(1.1, lambda t: 1.2 * next(b) * math.exp(-t * 40) + 1.1 * S(320 + 900 * t, t) * math.exp(-t * 24) + sum(.3 * S(f, max(0, t - d)) * math.exp(-max(0, t - d) * 6) * (t > d) for f, d in ((659.3, .05), (830.6, .12), (987.8, .19), (1318.5, .26))))


def bouquet():
    """Un seul bouquet de feu d'artifice : le départ sourd, puis le crépitement."""
    b, a = _bruit(72, .12), random.Random(73)
    return [x + y for x, y in zip(_rendre(1.5, lambda t: 3 * next(b) * math.exp(-t * 6) + 1.2 * S(66, t) * math.exp(-t * 10)), _notes([(.18 + a.random() ** 1.3 * 1.1, a.uniform(.1, .5)) for _ in range(70)], 1.5, lambda g: [g * v for v in _rendre(.015, lambda t: a.uniform(-1, 1) * math.exp(-t * 420))]))]


COURTS = {f.__name__: f for f in (cloche, tic, tocs, eclat, palettes, klaxons, piece, souffle, pose, pluie_de_cases, fusees, bougies, papier, dechire, encre, pinceau, ampoule, boite_mystere, boite_joyeuse, armes, brasier, meule, coup_de_pierre, burin, etoffe, foule, eboulis, jeton, chaine, sceau, galop, pouf, bouquet)}


# ---------- les bruitages : de vrais enregistrements libres (bruitages/), rangés avec leur auteur, leur page et leur licence ----------

BANQUE = os.path.join(RACINE, 'bruitages')
SOUS_LA_VOIX = 9            # décibels : un bruitage s'entend sans jamais disputer la phrase


def banque():
    return json.load(open(os.path.join(BANQUE, 'fiches.json'), encoding='utf-8'))


def _fenetres(f, taux=16000):
    """Le niveau du fichier toutes les 50 ms, en décibels."""
    x = array.array('f', subprocess.run(['ffmpeg', '-v', 'error', '-i', f, '-ac', '1', '-ar', str(taux), '-f', 'f32le', '-'], capture_output=True, check=True).stdout); w = taux // 20
    return [10 * math.log10(sum(v * v for v in x[i:i + w]) / w + 1e-12) for i in range(0, max(1, len(x) - w + 1), w // 5 if len(x) < 4 * taux else w)]


def niveau(f):
    """Le moment le plus fort d'un bruitage."""
    return max(_fenetres(f))


def niveau_parle(f):
    """Le niveau moyen d'une voix quand elle parle : les silences ne comptent pas."""
    e = [x for x in _fenetres(f) if x > -42]
    return 10 * math.log10(sum(10 ** (x / 10) for x in e) / len(e)) if e else -20.0


def gain_du_son(nom, niveau_voix, ecart=0):
    return round(niveau_voix - SOUS_LA_VOIX + ecart - niveau(chemin(nom)), 2)


def chemin(nom):
    if os.path.exists(os.path.join(BANQUE, nom + '.flac')):
        return os.path.join(BANQUE, nom + '.flac')
    f = os.path.join(DOSSIER, nom + '.wav')
    if os.path.exists(f):
        return f
    os.makedirs(DOSSIER, exist_ok=True)
    if nom in FONDS:
        _lavfi(*FONDS[nom], f)
        return f
    x = COURTS[nom]()
    k = .85 * 32767 / max(1e-9, max(map(abs, x)))
    with wave.open(f, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(R)
        w.writeframes(array.array('h', (int(v * k) for v in x)).tobytes())
    return f
