// La bibliothèque de plans du robot des documentaires (fondateur, 25/12/2026). Le robot n'écrit pas de code : il choisit un `type` et le remplit.
//   question : le titre en lettres de papier, l'objet en gravure grise, l'encre qui arrive au mot clé.
//   idee     : l'idée reçue sur une affiche, qui se déchire et laisse voir la réplique.
//   objets   : un à trois objets suspendus ; chacun se retourne et prend sa couleur quand la voix le nomme.
//   mots     : des étiquettes suspendues, chacune se retourne et montre ce qu'elle cache (« septembre », puis « 7 »).
//   preuve   : un vrai document épinglé, sa date tamponnée ; l'appareil s'approche du détail.
//   frise    : une corde à linge de dates ; l'appareil file de l'une à l'autre.
//   decor    : un grand décor gravé que l'encre gagne ; la première chose y entre dès le début, en gris, et prend sa couleur à son mot.
//   chiffre  : un nombre géant qui claque devant un objet.
//   reponse  : l'objet du début en couleurs, la réponse qui se pose mot à mot, les objets de l'histoire autour.
//   fin      : le castor et le nom de l'application.
// Tous les instants (`quand`, `encre`) sont en secondes depuis le début du plan ; le montage les pose sur les mots de la voix.
import * as Th from '/scenes/theatre.js';

const ECRITS = [];                                  // tout ce qui se lit dans le plan : le contrôle vérifie que chaque texte tient à l'écran, hors des sous titres
const CHOSES = [];                                  // tout ce qui se regarde (dessins, étiquettes, affiche, castor) : un plan n'est jamais vide plus de sept dixièmes de seconde
const chose = (m, l, h, bas = 0) => { CHOSES.push([m, l, h, bas]); return m; };          // `bas` : la hauteur du bas de la chose dans son propre repère
const lisible = (m, texte) => { ECRITS.push([texte, m]); return chose(m, m.l, m.h, -m.h / 2); };
const T = {...Th, etiquette: (t, o) => lisible(Th.etiquette(t, o), t), mot: (t, o) => lisible(Th.mot(t, o), t)};

const SOL = -2.55;                                  // le haut du sol : les sous titres se posent dessus, jamais sur un visage
const TONS = {hiver: ['#FBF6EC', '#777C8C'], antique: ['#E3CFA4', '#8E7F86'], campagne: ['#C9CC9A', '#7F93A0'], theatre: ['#D9C3A0', '#7A6F7C'], mer: ['#A9C4C6', '#6F8596']};

// ---------- des lettres et des silhouettes de papier ----------

/** Une ligne de lettres de papier dont certains mots sont rouges ; elle tient toujours dans `large`. */
function ligne(texte, {h = .9, cle = [], large = 4.95, epaisseur = .12, couleur = T.NOIR} = {}) {
  const police = '"Abril Fatface"', c0 = document.createElement('canvas').getContext('2d'); c0.font = `400 200px ${police}`;
  const mots = texte.split(' '), esp = 62, long = mots.map((m) => c0.measureText(m).width), somme = long.reduce((a, b) => a + b, 0) + esp * (mots.length - 1);
  h = Math.min(h, (large - .4) / (somme / 200)); const marge = .05 + .09 * h, l = somme / 200 * h, W0 = l + 2 * marge + .16, H0 = h * 1.32 + 2 * marge, plat = (m) => m.toLowerCase().replace(/[.,!?:;«»"]/g, '');
  const rouges = new Set(cle.map(plat));
  return lisible(T.peinte(W0, H0, (x, W) => {
    const k = W / W0; x.font = `400 ${h * k}px ${police}`; x.textBaseline = 'alphabetic'; x.lineJoin = 'round'; const y = (marge + h) * k; let u = (W0 - l) / 2 * k; const pos = long.map((v) => { const r = u; u += (v + esp) / 200 * h * k; return r; });
    x.strokeStyle = x.fillStyle = T.PAPIER; x.lineWidth = 2 * marge * k; mots.forEach((m, i) => { x.strokeText(m, pos[i], y); x.fillText(m, pos[i], y); }); x.fillRect(pos[0], y - h * k * .5, l * k, h * k * .3);
    mots.forEach((m, i) => { x.fillStyle = rouges.has(plat(m)) ? T.ROUGE : couleur; x.fillText(m, pos[i], y); });
  }, {ppu: Math.min(260, 1900 / W0), epaisseur}), texte);
}

/** Coupe un titre en lignes équilibrées de `n` signes au plus. */
function lignes(texte, n = 14, maxi = 4) {
  for (let m = n; ; m++) { const r = ['']; for (const w of texte.replace(/ ([?!:;])/g, '\u00a0$1').replace(/(\d+(?:er)?|\ble|\bla|\bles|\bde|\bdu|\bun|\bune|\bà|\bau|\bd'un|\bd'une|\bet|\ben) (?=\S)/gi, '$1\u00a0').split(' ')) { const i = r.length - 1; if ((r[i] + ' ' + w).trim().length <= m || !r[i]) r[i] = (r[i] + ' ' + w).trim(); else r.push(w); } if (r.length <= maxi) return r; }
}

function hachures(x, W, H, n, sombre, clair, graine) { const r = T.alea(graine); x.lineWidth = Math.max(1, W * .006); for (let i = 0; i < n; i++) { x.strokeStyle = r() > .4 ? sombre : clair; const a = W * r(), b = H * r(); x.beginPath(); x.moveTo(a, b); x.lineTo(a + W * .02, b + H * .09); x.stroke(); } }

/** Une colonne antique, cannelée à la plume. */
function colonne(h, {ton = '#6A655F'} = {}) {
  return T.peinte(h * .26, h, (x, W, H) => {
    const g = x.createLinearGradient(0, 0, W, 0); g.addColorStop(0, '#3E3A38'); g.addColorStop(.35, ton); g.addColorStop(.6, '#B5AC9C'); g.addColorStop(1, '#3A3634'); x.fillStyle = g;
    x.beginPath(); x.moveTo(W * .2, H * .08); x.lineTo(W * .8, H * .08); x.lineTo(W * .86, H * .95); x.lineTo(W * .14, H * .95); x.fill();
    x.lineWidth = W * .022; for (let i = 0; i < 9; i++) { x.strokeStyle = i % 2 ? 'rgba(15,12,12,.65)' : 'rgba(250,242,226,.4)'; x.beginPath(); x.moveTo(W * (.24 + i * .065), H * .09); x.lineTo(W * (.18 + i * .08), H * .94); x.stroke(); }
    for (const [a, b, c] of [[0, 0, .035], [.08, .033, .03], [.14, .06, .022], [.08, .94, .03], [0, .967, .033]]) { x.fillStyle = '#8C8579'; x.fillRect(W * a, H * b, W * (1 - 2 * a), H * c); x.fillStyle = 'rgba(15,12,12,.55)'; x.fillRect(W * a, H * (b + c * .78), W * (1 - 2 * a), H * c * .22); }
  }, {ancre: 0, epaisseur: .1, ppu: Math.min(170, 1500 / h)});
}
/** Un arbre rond, feuillage gravé. */
function arbre(h, graine, {ton = '#4B5140'} = {}) {
  return T.peinte(h * .62, h, (x, W, H) => {
    x.fillStyle = '#2E2723'; x.fillRect(W * .45, H * .5, W * .1, H * .5); const r = T.alea(graine), p = new Path2D();
    for (let i = 0; i < 16; i++) { const a = i / 16 * 6.283, d = i % 2 ? .22 : .16; p.moveTo(W * (.5 + d * 1.35 * Math.cos(a)) + W * .17, H * (.36 + d * Math.sin(a))); p.arc(W * (.5 + d * 1.35 * Math.cos(a)), H * (.36 + d * Math.sin(a)), W * (.15 + .03 * r()), 0, 7); } p.rect(W * .3, H * .24, W * .4, H * .26);
    x.fillStyle = ton; x.fill(p); x.save(); x.clip(p); hachures(x, W, H * .72, 420, 'rgba(12,12,8,.6)', 'rgba(238,232,206,.38)', graine + 5); x.restore();
  }, {ancre: 0, epaisseur: .09, ppu: Math.min(170, 1500 / h)});
}
/** Un pan de rideau de théâtre ; `cote` : -1 à gauche, 1 à droite. */
function rideau(h, cote) {
  return T.peinte(h * .22, h, (x, W, H) => {
    x.beginPath(); x.moveTo(0, 0); x.lineTo(W, 0); for (let i = 0; i <= 30; i++) { const u = i / 30; x.lineTo(W * (.94 - .3 * Math.sin(u * 2.6) + .03 * Math.sin(u * 40)), H * u); } x.lineTo(0, H); x.closePath(); x.fillStyle = '#7C1218'; x.fill(); x.save(); x.clip();
    for (let i = 0; i < 13; i++) { const g = x.createLinearGradient(W * i / 13, 0, W * (i + 1) / 13, 0); g.addColorStop(0, 'rgba(20,0,2,.7)'); g.addColorStop(.5, 'rgba(255,150,130,.16)'); g.addColorStop(1, 'rgba(20,0,2,.7)'); x.fillStyle = g; x.fillRect(W * i / 13, 0, W / 13, H); } x.restore(); if (cote > 0) { x.globalCompositeOperation = 'copy'; x.setTransform(-1, 0, 0, 1, W, 0); x.drawImage(x.canvas, 0, 0); }
  }, {ancre: 0, epaisseur: .08, ppu: 110});
}

// ---------- ce que tous les plans partagent ----------

/** La boîte, la lune, le sol, les côtés et ce qui flotte dans l'air. `long` : la longueur du décor quand l'appareil voyage ; `nu` : sans côtés ni lune. */
async function lieu(kit, o, {lune = {x: 0, y: 1.0, r: 3.7}, long = 0, nu = false, devant = true} = {}) {
  const A = TONS[o.ambiance] ? o.ambiance : 'theatre', [sol, ciel] = TONS[A], {scene} = kit, pose = (g, x, y, z) => { g.position.set(x, y, z); scene.add(g); return g; };
  await T.boite(kit, {lune: nu ? null : lune, large: 1.2 + long / 5}); const milieu = long / 2;
  if (!nu) {
    const X = [[-3.4, -3.4], [3.45, -3.8], [-2.3, -4.6], [2.3, -5]], n = Math.ceil(long / 3.2);
    const P = [...X.map(([x, z]) => [x < 0 ? x : x + long, z]), ...Array.from({length: n}, (_, i) => [(i + .5) * long / Math.max(1, n), -4.4 - (i % 3) * .5])];
    P.forEach(([x, z], i) => { const h = 5.2 + (i * 37 % 26) / 10; pose(A === 'hiver' ? T.sapin(h, i + 1) : A === 'antique' ? colonne(h + .8) : A === 'mer' ? arbre(h * .6, i + 1, {ton: '#49585C'}) : A === 'campagne' ? arbre(h, i + 1) : T.neige(4, h * .7, i + 3, {couleur: '#5F5866'}), x, -3.6, z); });
  }
  pose(T.neige(13 + long * 1.3, 3.2, 61, {couleur: sol}), milieu, -5.7, -1.5);
  if (devant) {
    pose(T.neige(12 + long * 1.3, 1.7, 62, {couleur: sol}), milieu, -5.75, 1.5);
    if (A === 'hiver') { pose(T.sapin(4, 5, {ton: '#2F2C2B'}), -3.35, -5.9, 2.4); pose(T.sapin(4.5, 6, {ton: '#2F2C2B'}), 3.4 + long, -5.9, 2.7); }
    else { const g = pose(rideau(13, -1), -2.95, -6.4, 2.2), d = pose(rideau(13, 1), 2.95 + long, -6.4, 2.2); g.rotation.y = .12; d.rotation.y = -.12; for (const r of [g, d]) r.traverse((m) => { m.castShadow = false; }); }
  }
  const f = T.flocons(Math.round((A === 'hiver' ? 120 : 34) * (1 + long / 8)), {l: 9 + long, graine: o.graine || 5, taille: A === 'hiver' ? .12 : .07, vitesse: A === 'hiver' ? .75 : .22}), g = T.groupe(f); g.position.x = milieu; scene.add(g);
  return {pose, sol, vie: (t) => f.maj(t + 6)};
}

/** Une découpe de l'épisode, ramenée dans hm x lm ; elle entre en gris et prend l'encre. */
async function objet(o, nom, {hm = 5, lm = 4.7, ancre = 0, gris = 1, epaisseur = .12} = {}) {
  const d = await T.decoupe(`${o.id}/${nom}`, {h: hm, ancre, encre: true, gris, epaisseur}), k = Math.min(1, lm / d.l), g = T.groupe(chose(d, d.l, d.h, -ancre * d.h)); d.scale.setScalar(k); d.u.encreTeinte.value.setRGB(1.04, 1, 1);
  return Object.assign(g, {d, l: d.l * k, h: d.h * k, encre(t, q, duree = 1.1) { d.u.avance.value = T.sortie(T.part(t, q - .1, duree)); d.u.reste.value = .94 * T.part(t, q + duree * .55, .6); }});
}
const temps = (o, q) => Math.min(q, (o.duree || 99) - 1.05);               // une étiquette posée sur le dernier mot s'avance : elle doit rester plus d'une demi seconde
const sansOmbre = (g) => { g.traverse((m) => { m.castShadow = false; }); return g; };          // une étiquette posée au dessus d'une tête lui noircissait le visage
const pop = (g, p, r = 0) => { g.visible = p > 0; g.scale.setScalar(Math.max(.01, T.rebond(p))); g.rotation.z = r; };
function titre(texte, cle, haut, {n = 14, h = .92, maxi = 4, z = .7} = {}) {
  let y = haut; return lignes(texte, n, maxi).map((s, i) => { const m = ligne(s.replace(/\u00a0/g, ' '), {h, cle}), g = T.groupe(m); y -= m.h / 2; g.position.set(0, y, z + i * .05); g.y0 = y; g.bas = y - m.h / 2; y -= m.h / 2 - .2; return g; });
}

const DEJA = -.28;                                  // la première chose d'un plan est en chemin avant sa première image : jamais une arche vide au changement de plan

const TYPES = {
  async question(kit, o, M) {
    const L = await lieu(kit, o, {lune: {x: .9, y: 1.9, r: 3.4}}), t0 = titre(o.titre, o.cle || [], 4.15, {maxi: 3}), bas = t0[t0.length - 1].bas, hm = Math.min(6, bas - SOL + 1.7);
    t0.forEach((g, i) => { for (const s of [-1, 1]) g.add(T.fil(s * g.children[0].l * .36, .2, -.16, i ? .7 : 9)); kit.scene.add(g); });
    const n = await objet(o, o.image, {hm, lm: 4.9, epaisseur: .15}); L.pose(n, 0, SOL - 1.45, .1); const q = o.encre ?? 1.2, d = o.duree || 3;
    return (t) => { L.vie(t); n.encre(t, q, 1.4); n.rotation.z = .012 * Math.sin(t * 1.9); n.position.y = SOL - 1.45 + .12 * Math.sin(Math.PI * M.part(t, q - .1, .5));
      t0.forEach((g, i) => { g.rotation.z = .014 * Math.sin(t * 2.1 + i * 1.7) * (1 + 1.5 * Math.exp(-t * 2)); g.position.y = g.y0 + .08 * Math.sin(Math.PI * M.part(t, q + i * .06, .3)); });
      T.appareil(kit, {x: 0, y: -.1 + .1 * t / d, vue: 10.2 - .75 * M.doux(M.borne(t / d)), dx: 1.5 - 2.6 * t / d, dy: .45, net: .15}); };
  },

  async idee(kit, o, M) {
    const L = await lieu(kit, o, {lune: null}), g = T.groupe(), q0 = o.dechire ?? 99; L.pose(g, 0, .75, 0); const W = 4.6, H = 6.0;
    const entiere = chose(T.affiche(W, H), W, H, -H / 2), M2 = [-1, 1].map((m) => T.affiche(W, H, {moitie: m})); g.add(entiere, ...M2);
    const c = await objet(o, o.image, {hm: 3.1, lm: 3.3, ancre: .5, gris: 0}); c.position.set(0, -.55, .3); const nom = T.groupe(...lignes(o.texte, 15, 2).map((s, i, a) => { const m = ligne(s.replace(/\u00a0/g, ' '), {h: a.length > 1 ? .56 : .72, large: 4.5, couleur: T.ROUGE}); m.position.y = -(i - (a.length - 1) / 2) * .98; return m; })); nom.position.set(0, 2.02, .42); g.add(c, nom, T.fil(-1.8, 3, 0), T.fil(1.8, 3, 0));
    const r = titre(o.replique || "C'est faux.", [], 1.3, {h: 1, n: 12, maxi: 2, z: 1.2}); r.forEach((x) => kit.scene.add(x));
    return (t) => { L.vie(t); const k = T.tombe(t, DEJA, 7.5, .42), q = Math.max(0, t - q0), chute = (v) => -v * q - 13 * q * q; g.position.y = .75 + k.y; g.rotation.z = k.r;
      entiere.visible = q <= 0; M2.forEach((m, i) => { const s = i ? 1 : -1; m.visible = q > 0; m.position.set(s * (.3 * M.sortie(M.part(t, q0, .1)) + 1.7 * q), chute(-.6 + i * .8), .1 + i * .1); m.rotation.z = -s * (.05 + 1.1 * q * q * 2); });
      c.position.set(.2 * q, -.55 + chute(-1.8), .3 + 1.5 * q); c.rotation.z = -2.2 * q; nom.position.set(-.5 * q, 2.02 + chute(.3), .42 + q); nom.rotation.z = 1.4 * q; nom.visible = q < .4;
      r.forEach((x, i) => { const p = M.part(t, q0 + .16 + i * .08, .22); x.visible = p > 0; x.scale.setScalar(1.7 - .7 * M.sortie(p)); x.rotation.z = -.035; });
      const s = .07 * Math.exp(-7 * q) * Math.sin(55 * q); T.appareil(kit, {x: s, y: .05 - s, vue: 10 - .12 * t, dx: 1.2 - .5 * t, dy: .3, net: .2}); };
  },

  async objets(kit, o, M) {
    const O = o.objets, n = O.length, Q = O.map((x, i) => x.quand ?? 1 + i * 1.5), E = [], serre = Q.some((q, i) => i && q - Q[i - 1] < 1.3);      // des mots trop proches : la caméra n'aurait pas le temps d'aller de l'un à l'autre, tout se pend en quinconce
    const PAS = serre ? 0 : 4.75, long = (n - 1) * PAS, taille = serre ? (n > 2 ? .46 : .58) : 1, X = (i) => serre ? (i % 2 ? 1.18 : -1.18) : i * PAS, L = await lieu(kit, o, {long, lune: {x: long / 2, y: 1.1, r: 3.9 + long * .1}});
    for (const [i, x] of O.entries()) {
      const d = await objet(o, x.image, {hm: 4.7, lm: 4.35, ancre: .5, epaisseur: .13}), g = T.groupe(d); for (const s of [-1, 1]) g.add(T.fil(s * d.l * .16, d.h * .28, -.14)); g.scale.setScalar(taille); const y = serre ? 2.0 - i * (n > 2 ? 2.05 : 2.5) - (n > 2 ? 0 : .35) : SOL + .45 + d.h / 2 + (4.7 - d.h) * .35; L.pose(g, X(i), y, serre ? i * .3 : 0);
      const e = x.texte ? T.etiquette(x.texte, {h: !serre && x.texte.length < 11 ? .92 : .62, couleur: T.ROUGE}) : null; if (e) { const k = Math.min(1, (serre ? 2.55 : 4.35) / e.l), h = sansOmbre(T.groupe(e)); e.scale.setScalar(k); L.pose(h, X(i) + (serre ? 0 : i % 2 ? .12 : -.12), serre ? Math.min(3.2, y + d.h * taille / 2 + .2) : Math.min(3.34 - e.h * k / 2, y + d.h / 2 + .1 + e.h * k / 2), .75 + i * .3); h.y0 = h.position.y; E.push({d, g, y, e: h, i}); } else E.push({d, g, y, i}); }
    return (t) => { L.vie(t); for (const {d, g, y, e, i} of E) { const c = T.tombe(t, DEJA + i * .13, 8, .55), b = Math.max(0, t - Q[i]); g.position.y = y + c.y + .13 * Math.sin(Math.PI * M.borne(b / .4)); g.rotation.z = c.r + .018 * Math.sin(t * 1.7 + i * 2); const v = Q[i] > 1.5 ? M.part(t, Q[i] - .55, .5) : 0, tour = v <= 0 || v >= 1 ? 0 : v < .5 ? Math.PI * v : Math.PI * (v - 1);      // la carte pivote sans jamais montrer son dos
       g.rotation.y = .1 * Math.sin(t * 1.2 + i) + tour; d.encre(t, Q[i], 1); if (e) pop(e, M.part(t, temps(o, Q[i] + .05), .3), (i % 2 ? .035 : -.035) + .012 * Math.sin(t * 2.2 + i)); }
      let x = n > 1 && !serre && Q[0] > 1.4 ? long / 2 : 0, v = n > 1 && !serre && Q[0] > 1.4 ? 10 + long * .55 : 10, vit = 0; if (!serre) Q.forEach((q, i) => { const p = M.part(t, q - .6, .55); x = M.mele(x, i * PAS, M.doux(p)); v = M.mele(v, 9.5, M.doux(p)); vit = Math.max(vit, i ? Math.sin(Math.PI * p) : 0); });
      T.appareil(kit, {x, y: -.05, vue: v + .5 * vit - .06 * t, dx: 1.3 * Math.sin(t * .75 + .6), dy: .25, net: .1, roule: -.02 * vit}); };
  },

  async mots(kit, o, M) {
    const R = o.lignes, n = R.length, L = await lieu(kit, o, {lune: {x: 0, y: 1.1, r: 4}}), peu = n < 3, seul = n === 1, haut = seul ? 2.75 : peu ? 3.55 : 3.35, pas = peu ? 5.4 / n : Math.min(1.55, 5.2 / n), E = R.map((r, i) => {          // peu de lignes : le mot en grand, ce qu'il cache dessous
      const a = T.etiquette(r.a, {h: r.a.length > 9 ? .86 : seul ? 1.5 : peu ? 1.05 : .86}), b = T.etiquette(r.b, {h: r.b.length > 9 ? .95 : seul ? 2 : peu ? 1.35 : 1.12, couleur: T.ROUGE}), s = T.groupe(), ka = Math.min(1, (seul ? 4.2 : peu ? 3.9 : 2.6) / a.l), kb = Math.min(1, (seul ? 4.2 : peu ? 3.6 : 2.08) / b.l); a.scale.setScalar(ka); b.scale.setScalar(kb); const la = a.l * ka, lb = b.l * kb, tot = la + lb + .25, p = T.groupe(b);
      if (peu) { a.position.set(seul ? -.1 : -.25, 0, 0); p.position.set(seul ? .08 : .32, -a.h * ka / 2 - b.h * kb / 2 + .06, .16); } else { a.position.x = -tot / 2 + la / 2; p.position.x = tot / 2 - lb / 2; }
      s.add(a, p); for (const x of [-.4, .4]) s.add(T.fil(a.position.x + x * la, .3, -.1, i ? pas - .5 : 9)); const y = haut - i * pas - (peu ? .55 : .3); L.pose(s, 0, y, .3 + i * .05); return {s, p, a, y, q: r.quand ?? 1 + i * .8, i}; });
    return (t) => { L.vie(t); E.forEach(({s, p, y, q, i}) => { const c = T.tombe(t, DEJA + i * .1, 8, .5), b = M.part(t, q - .08, .34); s.position.y = y + c.y; s.rotation.z = c.r + .012 * Math.sin(t * 1.9 + i * 1.4); p.visible = b > 0; p.rotation.x = -Math.PI / 2 * (1 - M.rebond(b)); p.scale.setScalar(1 + .16 * Math.sin(Math.PI * M.part(t, q + .15, .3))); });
      T.appareil(kit, {x: 0, y: -.05, vue: 9.7 - .14 * t, dx: 1.4 - .5 * t, dy: .3, net: .3}); };
  },

  async preuve(kit, o, M) {
    const L = await lieu(kit, o, {lune: {x: -.5, y: 1.3, r: 3.6}}), an = o.quand ?? 1.4, g = T.groupe(), c = await objet(o, o.image, {hm: 5.6, lm: 4.5, ancre: .5}); g.add(c); const Y = 3.55 - c.h / 2; L.pose(g, 0, Y, .1);
    for (const s of [-1, 1]) { const p = new kit.THREE.Mesh(new kit.THREE.SphereGeometry(.1, 20, 16), new kit.THREE.MeshStandardMaterial({color: T.ROUGE, roughness: .3})); p.position.set(s * (c.l / 2 - .18), c.h / 2 - .18, .1); p.castShadow = true; g.add(p); }
    const e = o.texte ? T.groupe(T.etiquette(o.texte, {h: .84, couleur: T.ROUGE})) : null; if (e) { const k = Math.min(1, 4.2 / e.children[0].l); e.children[0].scale.setScalar(k); L.pose(e, .35, Math.max(SOL + 1.55, Y - c.h / 2 + .15), .8); }
    const zoom = o.loupe, z0 = o.loupe?.quand ?? 99;
    return (t) => { L.vie(t); const q = T.tombe(t, DEJA, 9, .5), z = M.doux(M.part(t, z0 - .2, .9)); g.position.y = Y + q.y; g.rotation.z = q.r * .8 - .015; g.rotation.y = .15 * Math.sin(t * .9 - .7) * (1 - z); c.encre(t, an, 1.3); if (e) pop(e, M.part(t, temps(o, an), .3) * (1 - z), -.05 + .02 * Math.sin(t * 2));
      T.appareil(kit, {x: M.mele(0, zoom ? (zoom.x - .5) * c.l : 0, z), y: M.mele(0, zoom ? Y + (.5 - zoom.y) * c.h - .5 : 0, z), vue: M.mele(10.1 - .2 * t, 6.4, z), dx: 1.5 - .55 * t, dy: .3, net: .1}); };
  },

  async frise(kit, o, M) {
    if (o.dates.length > 1 && o.dates.some((d, i) => i && d.quand - o.dates[i - 1].quand < 1.5)) return TYPES.liste(kit, o, M);         // dites trop vite pour voyager de l'une à l'autre
    const D = o.dates, n = D.length, PAS = 4.7, long = (n - 1) * PAS, {THREE} = kit, L = await lieu(kit, o, {long, lune: null}), Y = 2.1, Q = D.map((d, i) => d.quand ?? i * 1.6), P = [];
    for (const [i, d] of D.entries()) {
      const dernier = i === n - 1, g = T.groupe(), e = T.etiquette(d.an, {h: 1.1, couleur: dernier ? T.ROUGE : T.NOIR}), ke = Math.min(1, 4.3 / e.l); e.scale.setScalar(ke); e.position.set(0, .95, .22); g.add(e); let c = null;
      if (d.image) { c = await objet(o, d.image, {hm: 4.5, lm: 4.1, ancre: 1}); g.add(c); for (const s of [-1, 1]) { const m = new THREE.Mesh(new THREE.BoxGeometry(.13, .5, .16), new THREE.MeshStandardMaterial({color: '#B98F5A', roughness: .7})); m.position.set(s * c.l * .2, .03, .06); m.castShadow = true; g.add(m); } }
      let x = null; if (d.texte) { x = T.groupe(...lignes(d.texte, 17, 2).map((s, k) => { const m = ligne(s.replace(/\u00a0/g, ' '), {h: .5, large: 4.4}); m.position.y = -k * .62; return m; })); x.position.set(0, c ? Math.max(-Math.min(c.h, 4.1) + .35, -Y - 1.0 + (x.children.length - 1) * .62) : -.75, .55); g.add(x); }
      L.pose(g, i * PAS, Y, 0); P.push({g, c, x, i}); }
    const corde = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(Array.from({length: 50}, (_, i) => { const x = -5 + i * (long + 10) / 49; return new THREE.Vector3(x, Y + .07 * Math.cos(x / PAS * 6.283), -.02); })), 300, .03, 8), new THREE.MeshStandardMaterial({color: '#D9CDB8', roughness: 1})); corde.castShadow = true; kit.scene.add(corde);
    return (t) => { L.vie(t); P.forEach(({g, c, x, i}) => { g.rotation.z = .013 * Math.sin(t * 2.2 + i * 1.3); g.rotation.y = .05 * Math.sin(t * 1.3 + i); if (c) c.encre(t, Q[i], .9); if (x) pop(x, M.part(t, temps(o, Q[i] + .22), .3), -.02); });
      let x = 0, vit = 0; Q.forEach((q, i) => { if (i) { const p = M.part(t, q - .5, .48); x = M.mele(x, i * PAS, M.doux(p)); vit = Math.max(vit, Math.sin(Math.PI * p)); } });
      T.appareil(kit, {x, y: .02, vue: 9.6 + 1.3 * vit - .05 * t, dx: .9 * Math.cos(t * .5), dy: .25, net: .1, roule: -.03 * vit}); };
  },

  /** Des dates dites coup sur coup : l'une sous l'autre, chacune arrive à son mot. */
  async liste(kit, o, M) {
    const D = o.dates, n = D.length, L = await lieu(kit, o, {lune: {x: 0, y: 1.1, r: 4}}), haut = 3.75, pas = Math.min(2.3, (haut - SOL - .8) / n), P = [];
    for (const [i, d] of D.entries()) {
      const g = T.groupe(), f = T.groupe(), s = i % 2 ? 1 : -1, c = d.image ? await objet(o, d.image, {hm: pas * .98, lm: 2.05, ancre: .5}) : null, x = c ? -s * 1.12 : 0; if (c) { c.position.set(s * 1.5, 0, 0); g.add(c); }
      const e = T.etiquette(d.an, {h: Math.min(.95, pas * .46), couleur: T.ROUGE}); e.scale.setScalar(Math.min(1, (c ? 2.6 : 4.4) / e.l)); e.position.set(x, d.texte ? pas * .17 : 0, .3); f.add(e);
      if (d.texte) { const m = ligne(d.texte, {h: .42, large: c ? 2.75 : 4.4}); m.position.set(x, -pas * .26, .42); f.add(m); }
      g.add(f); L.pose(g, 0, haut - pas * (i + .5), i * .05); P.push({g, f, c, s, q: d.quand ?? .5 + i, y: g.position.y}); }
    return (t) => { L.vie(t); P.forEach(({g, f, c, s, q, y}, i) => { const p = M.part(t, q - .22, .42), k = M.rebond(p), h = T.tombe(t, DEJA + i * .14, 8, .5); f.visible = p > 0; f.position.x = -s * 5 * (1 - k); g.position.y = y + h.y; g.rotation.z = h.r + .012 * Math.sin(t * 2.1 + i * 1.5); if (c) { c.encre(t, q + .1, .8); c.rotation.y = .16 * Math.sin(t * 1.3 + i); c.scale.setScalar(1 + .12 * Math.sin(Math.PI * M.part(t, q - .1, .4))); } });
      T.appareil(kit, {x: 0, y: 0, vue: 10 - .14 * t, dx: 1.4 - .6 * t, dy: .3, net: .2}); };
  },

  async decor(kit, o, M) {
    const L = await lieu(kit, o, {nu: true, lune: null}), f = await T.decoupe(`${o.id}/${o.fond}`, {h: 14, ancre: .5, encre: true, gris: 1, epaisseur: 0, teinte: '#E9E4DA'}); L.pose(f, 0, .9, -4.2); f.feuille.castShadow = false; const q = o.encre ?? .5, E = [], O = o.objets || [];
    for (const [i, x] of O.entries()) { const seul = O.length === 1, d = await objet(o, x.image, {hm: seul ? 4.9 : 3.9, lm: seul ? 4.6 : 2.7, epaisseur: .14}), a = T.groupe(d); L.pose(a, seul ? 0 : (i - (O.length - 1) / 2) * 2.44, SOL - .55, .2 + i * .5); let e = null; if (x.texte) { const s = T.etiquette(x.texte, {h: seul && x.texte.length < 11 ? .9 : .58, couleur: T.ROUGE}), k = Math.min(1, (seul ? 4.5 : 2.4) / s.l); s.scale.setScalar(k); e = sansOmbre(T.groupe(s)); L.pose(e, a.position.x, Math.min(4.19 - s.h * k / 2, SOL - .55 + d.h + .21 + s.h * k / 2), 1.0 + i * .5); } E.push({a, d, e, x0: a.position.x, q: x.quand ?? 1 + i * .8, geste: x.geste || 'leve', i}); }
    return (t) => { L.vie(t); f.u.avance.value = M.sortie(M.part(t, q - .1, 1.7)); f.u.reste.value = .9 * M.part(t, q + .9, .8);
      for (const {a, d, e, x0, q: s, geste, i} of E) { const y0 = SOL - .55, la = (avant) => i ? s - avant : Math.min(s - avant, DEJA), p = M.part(t, la(.75), .85); a.visible = p > 0; a.rotation.set(0, 0, .012 * Math.sin(t * 2 + i));
        if (geste === 'marche') { const u = M.sortie(M.part(t, la(1.2), 1.7)); a.visible = u > 0; const pas = t * 9 * (1 - u * .9); a.position.x = x0 - 6.4 * (1 - u); a.position.y = y0 + .13 * Math.abs(Math.sin(pas)) * (1 - .8 * u); a.rotation.z = .035 * Math.sin(pas) * (1 - .7 * u); }
        else if (geste === 'tombe') { const c = T.tombe(t, la(.5), 9, .5); a.visible = t > la(.5); a.position.y = y0 + c.y; a.rotation.z += c.r; }
        else a.rotation.x = -Math.PI / 2 * (1 - M.rebond(p));
        d.encre(t, s + .05, .9); if (e) pop(e, M.part(t, temps(o, s + .12), .3), -.03 + .012 * Math.sin(t * 2.3)); }
      T.appareil(kit, {x: 0, y: .05, vue: 10.3 - .2 * t, dx: 1.9 - .75 * t, dy: .35, net: .1}); };
  },

  async chiffre(kit, o, M) {
    const L = await lieu(kit, o, {}), q = o.quand ?? .8, d = o.image ? await objet(o, o.image, {hm: 5.4, lm: 4.8, epaisseur: .14}) : null; if (d) L.pose(d, 0, SOL - .7, 0);
    const a = ligne(o.nombre[0].toUpperCase() + o.nombre.slice(1), {h: 1.9, large: 4.55, couleur: T.ROUGE, epaisseur: .2}), b = o.texte ? ligne(o.texte, {h: .7, large: 4.4, epaisseur: .14}) : null, g = T.groupe(a); if (b) { b.position.set(.08, -a.h * .5 - b.h * .5 + .08, .12); g.add(b); } L.pose(g, 0, 1.15, .62);
    return (t) => { L.vie(t); if (d) { d.encre(t, Math.min(q - .5, 1), 1.2); d.rotation.x = T.releve(t, DEJA, .5); } const p = M.part(t, q, .2), k = Math.max(0, t - q - .2); g.visible = p > 0; g.scale.setScalar(1.9 - .9 * M.entree(p)); g.rotation.z = -.045 + .012 * Math.sin(t * 2); const s = .06 * Math.exp(-9 * k) * Math.sin(50 * k) * (p >= 1 ? 1 : 0); T.appareil(kit, {x: s, y: -s, vue: 10 - .15 * t, dx: 1.4 - .6 * t, dy: .3, net: .6}); };
  },

  async reponse(kit, o, M) {
    const L = await lieu(kit, o, {lune: {x: 0, y: .6, r: 4}}), K = o.lignes.map((x, i) => { const m = ligne(x.texte, {h: x.fort ? 1.05 : .62, cle: x.fort ? x.texte.split(' ') : x.cle || []}), g = T.groupe(m); return {g, m, q: x.quand ?? .6 + i * .5}; }); let y = 4.15; K.forEach(({g, m}, i) => { y -= m.h / 2; L.pose(g, 0, y, .75 + i * .06); y -= m.h / 2 - .2 * Math.min(1, m.h / 1.1); });
    const hm = Math.min(5.2, y - SOL + 1.35), n = await objet(o, o.image, {hm, lm: 4.4, epaisseur: .15}); L.pose(n, 0, SOL - 1.15 + Math.max(0, Math.min(1.25, hm - n.h)), .1);         // un objet large et bas monte : les sous titres le couvraient
     const q = o.encre ?? .6, C = []; for (const [i, x] of (o.objets || []).slice(0, 2).entries()) { const s = i ? 1 : -1, d = await objet(o, x.image, {hm: 2.7, lm: 2.1, ancre: .5}); L.pose(d, s * 1.55, SOL + 1.55, 1.0 + i * .1); C.push({d, q: x.quand ?? 1.5 + i, s}); }
    return (t) => { L.vie(t); n.encre(t, q, 1.3); n.rotation.x = T.releve(t, DEJA, .5); n.rotation.z = .012 * Math.sin(t * 2); K.forEach(({g, q: a}, i) => pop(g, M.part(t, a - .05, .3), .013 * Math.sin(t * 2 + i))); C.forEach(({d, q: a, s}) => { const p = M.part(t, a - .1, .5); d.visible = p > 0; d.position.y = SOL + 1.55 - 6 * (1 - M.rebond(p)); d.rotation.z = -s * .09 + .015 * Math.sin(t * 2.2 + s); d.encre(t, a + .1, .8); });
      T.appareil(kit, {x: 0, y: -.05, vue: 10.3 - .12 * t, dx: 1.5 - .5 * t, dy: .3, net: .15}); };
  },

  async fin(kit, o, M) {
    const L = await lieu(kit, o, {lune: {x: 0, y: 1.2, r: 3.5}}), {THREE} = kit, q = o.flit ?? 1.2, dec = new ImageDecoder({type: 'image/webp', data: await (await fetch(`/scenes/castor/${o.pose || 'happy'}.webp`)).arrayBuffer()}); await dec.tracks.ready;
    const vues = []; for (let i = 0; i < dec.tracks.selectedTrack.frameCount; i++) { const {image} = await dec.decode({frameIndex: i}), c = document.createElement('canvas'); c.width = c.height = 480; c.getContext('2d').drawImage(image, 0, 0); image.close(); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; vues.push(t); }
    const mat = new THREE.MeshStandardMaterial({map: vues[0], transparent: true, alphaTest: .35, roughness: .8, emissive: '#ffffff', emissiveMap: vues[0], emissiveIntensity: .22}), cas = new THREE.Mesh(new THREE.PlaneGeometry(4.8, 4.8).translate(0, 2.4, 0), mat); cas.castShadow = true; chose(cas, 3, 4.8); L.pose(cas, 0, -2.5, .2);
    const a = T.mot('Flit', {h: 1.75, couleur: T.ROUGE, marge: .17, epaisseur: .2}), b = T.etiquette('Quiz de culture générale', {h: .55}); L.pose(a, 0, 3.05, .5); L.pose(b, 0, 1.42, .75); a.add(T.fil(-1, .8, -.2), T.fil(1, .8, -.2));
    return (t) => { L.vie(t); mat.map = mat.emissiveMap = vues[Math.floor(Math.round(Math.max(0, t) * 30) / 30 * 25) % vues.length]; cas.scale.setScalar(Math.max(.01, M.rebond(M.part(t, DEJA, .45)))); const c = T.tombe(t, q - .4, 6, .5); a.position.y = 3.05 + c.y; a.rotation.z = c.r * 1.4 + .012 * Math.sin(t * 2); pop(b, M.part(t, q + .15, .35), -.02); T.appareil(kit, {x: 0, y: -.1, vue: 10.2 - .15 * t, dx: -1.2 + .45 * t, dy: .3, net: .3}); };
  },
};

export async function creer(kit, o, M) {
  if (!TYPES[o.type]) throw new Error('type de plan inconnu : ' + o.type);
  const place = (m, l, h, bas) => {                   // le rectangle d'une feuille à l'écran, et si elle est montrée
    let vu = true, echelle = 1; for (let p = m; p; p = p.parent) { vu &&= p.visible; echelle = Math.min(echelle, Math.abs(p.scale.x)); }
    const X = [], Y = [], v = new kit.THREE.Vector3(); for (const a of [-.5, .5]) for (const b of [0, 1]) { v.set(a * l, bas + b * h, 0).applyMatrix4(m.matrixWorld).project(kit.camera); X.push((v.x + 1) / 2 * kit.largeur); Y.push((1 - v.y) / 2 * kit.hauteur); }
    return {vu, echelle, x0: Math.min(...X), x1: Math.max(...X), y0: Math.min(...Y), y1: Math.max(...Y)};
  };
  window.textes = () => ECRITS.map(([texte, m]) => { const p = place(m, m.l, m.h, -m.h / 2); return {...p, texte, vu: p.vu && p.echelle > .5}; });
  window.choses = () => CHOSES.map((c) => { const p = place(...c); return {...p, vu: p.vu && p.echelle > .05}; });
  const maj = await TYPES[o.type](kit, o, M); return {passe: T.cielDeSalle(kit), maj};
}
