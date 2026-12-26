// « La grande roue » : un cadran de pierre dont les cases tournent sous un repère fixe ; quelqu'un la pousse, case après case, jusqu'à la bonne. Pour une date qui
// AVANCE, un rang qui change, un mois qui en remplace un autre. `cases` : les mots du cadran ; `de` et `a` : les cases sous le repère au début et à la fin.
// Au pied, gravé dans la marche : le grand nombre et sa ligne. Tout est réglable, rien n'est écrit ici.
import * as THREE from 'three';
import {decoupe, peinte, appareil, cielDeSalle, PAPIER, NOIR} from '/scenes/theatre.js';
import {trajet, amorti, secousse, fumee, eclats, poussiere, rayon, corps, part, sortie, entree, rebond, borne, doux, hasard} from '/scenes/vivant.js';

const ABRIL = '"Abril Fatface"';
async function image(nom) { const i = new Image(); i.src = `/scenes/episodes/${nom}.webp`; await i.decode(); return i; }

/** Une dalle gravée : la pierre, puis des lettres en creux (`creux` : fonction qui les peint en noir sur blanc). Rend {map, bump, or}. */
function dalle(W, H, pierre, creux, {teinte = null} = {}) {
  const c = document.createElement('canvas'), b = document.createElement('canvas'), e = document.createElement('canvas'); for (const q of [c, b, e]) { q.width = W; q.height = H; } const x = c.getContext('2d'), y = b.getContext('2d'), z = e.getContext('2d');
  const s = Math.min(W, 1100); for (let i = 0; i * s < W; i++) for (let j = 0; j * s < H; j++) { x.save(); x.translate((i + i % 2) * s, (j + j % 2) * s); x.scale(i % 2 ? -1 : 1, j % 2 ? -1 : 1); x.drawImage(pierre, 0, 0, s, s); x.restore(); }          // un carreau sur deux en miroir : aucun raccord ne se voit
  if (teinte) { x.globalCompositeOperation = 'multiply'; x.fillStyle = teinte; x.fillRect(0, 0, W, H); x.globalCompositeOperation = 'source-over'; }
  y.drawImage(c, 0, 0); y.globalCompositeOperation = 'saturation'; y.fillStyle = '#888'; y.fillRect(0, 0, W, H); y.globalCompositeOperation = 'source-over'; y.fillStyle = 'rgba(200,200,200,.62)'; y.fillRect(0, 0, W, H);
  y.filter = 'blur(3px)'; y.fillStyle = y.strokeStyle = '#101010'; creux(y, W, H); y.filter = 'none';
  x.save(); x.translate(2.5, 3.5); x.fillStyle = x.strokeStyle = 'rgba(255,246,222,.75)'; creux(x, W, H); x.restore(); x.fillStyle = x.strokeStyle = '#2A1A12'; creux(x, W, H);
  z.fillStyle = '#000'; z.fillRect(0, 0, W, H);
  const T = (q, srgb) => { const t = new THREE.CanvasTexture(q); if (srgb) t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 16; return t; };
  return {map: T(c, true), bump: T(b, false), x, z, e, or: () => T(e, true)};
}

export async function creer(kit, o) {
  const {scene, soleil, ciel, ambiance, developpe} = kit, id = o.id, n = o.cases.length, pas = Math.PI * 2 / n;
  kit.versSoleil.set(-5, 9, 8.5); kit.douceur = .7; kit.rayon = 9; kit.distance = 45; kit.ouverture = .11; soleil.shadow.normalBias = ciel.shadow.normalBias = .014; soleil.shadow.bias = ciel.shadow.bias = -.0009;
  Object.assign(developpe.vignette, {value: .5}); developpe.halo.value = .3; developpe.grain.value = .03; developpe.chaud.value = .75;
  ciel.color.set('#C6D2EC'); ambiance.color.set('#AAB6CE'); ambiance.groundColor.set('#6E5238');
  const pierre = await image(`${id}/pierre`), bronze = await image(`${id}/bronze`), CX = .75, CY = 2.35, R = 2.75;
  const fond = await decoupe(`${id}/${o.fond}`, {h: 24, ancre: .5, epaisseur: 0, gris: 0, teinte: '#8E8272'}); fond.position.set(0, 3.2, -8); fond.feuille.castShadow = false; scene.add(fond);

  // ---------- la marche gravée ----------
  const ML = 18, MH = o.marche || 1.95, chiffres = [...o.nombre], place = (x, W, H, k) => { x.textAlign = 'center'; x.textBaseline = 'alphabetic'; x.font = `400 ${H * .54}px ${ABRIL}`; const l = chiffres.map((c) => x.measureText(c).width + H * .02), tot = l.reduce((a, b) => a + b, 0); let g = W / 2 - tot / 2; chiffres.forEach((c, i) => { if (k == null || k === i) x.fillText(c, g + l[i] / 2, H * .62); g += l[i]; }); };
  const ligne = (x, W, H) => { x.textAlign = 'center'; x.textBaseline = 'alphabetic'; let t = H * .2; x.font = `400 ${t}px ${ABRIL}`; const max = W * .5; const m = x.measureText(o.sous.toUpperCase()).width; if (m > max) { t *= max / m; x.font = `400 ${t}px ${ABRIL}`; } x.fillText(o.sous.toUpperCase(), W / 2, H * .89); };
  const marche = new THREE.Group(); scene.add(marche); const Wm = 4000, Hm = Math.round(Wm * MH / ML);
  const nue = dalle(Wm, Hm, pierre, () => {}, {teinte: '#D8C6A6'}), corpsM = new THREE.Mesh(new THREE.BoxGeometry(ML, MH, 5), new THREE.MeshStandardMaterial({map: nue.map, bumpMap: nue.bump, bumpScale: 3, roughness: .92})); corpsM.position.set(0, .08 - MH / 2, -.55); corpsM.castShadow = corpsM.receiveShadow = true; marche.add(corpsM);
  const nez = new THREE.Mesh(new THREE.BoxGeometry(ML, .2, .3), new THREE.MeshStandardMaterial({map: nue.map, roughness: .9, color: '#E9DDC6'})); nez.position.set(0, .0, 2.05); nez.castShadow = nez.receiveShadow = true; marche.add(nez);
  const graves = [...chiffres.map((_, i) => (x, W, H) => place(x, W, H, i)), ligne].map((f, i) => { const d = dalle(Wm, Hm, pierre, f, {teinte: '#D8C6A6'}); d.z.fillStyle = '#FFB648'; f(d.z, Wm, Hm); const masque = document.createElement('canvas'); masque.width = Wm; masque.height = Hm; const q = masque.getContext('2d'); q.fillStyle = '#000'; q.fillRect(0, 0, Wm, Hm); q.fillStyle = q.strokeStyle = '#fff'; q.lineWidth = 12; f(q, Wm, Hm); q.save(); q.translate(3, 4); f(q, Wm, Hm); q.restore();
    const m = new THREE.Mesh(new THREE.PlaneGeometry(ML, MH), new THREE.MeshStandardMaterial({map: d.map, bumpMap: d.bump, bumpScale: 9, roughness: .9, alphaMap: new THREE.CanvasTexture(masque), alphaTest: .35, emissive: '#fff', emissiveMap: d.or(), emissiveIntensity: 0})); m.position.set(0, .08 - MH / 2, 1.953 + i * .001); m.receiveShadow = true; marche.add(m); return m; });
  const bas = new THREE.Mesh(new THREE.BoxGeometry(ML * 2, 12, 6), new THREE.MeshStandardMaterial({map: nue.map, bumpMap: nue.bump, bumpScale: 2, color: '#B59E80', roughness: .95})); bas.position.set(0, .08 - MH - 6, -.2); bas.castShadow = bas.receiveShadow = true; scene.add(bas);
  for (let i = 0; i < 3; i++) { const d = new THREE.Mesh(new THREE.BoxGeometry(ML * 2, 1.15, 3), new THREE.MeshStandardMaterial({map: nue.map, bumpMap: nue.bump, bumpScale: 2, color: ['#C9B08E', '#B39B7B', '#9C866A'][i], roughness: .95})); d.position.set(0, .08 - MH - 1.0 - i * 1.15, 1.6 + i * .75); d.castShadow = d.receiveShadow = true; scene.add(d); }          // les degrés, sous les bandes du texte

  // ---------- la roue ----------
  const roue = new THREE.Group(); roue.position.set(CX, CY, -.35); scene.add(roue);
  const N = 2048, k = N / 2 / R, police = (x) => { let t = N * .062; x.font = `400 ${t}px ${ABRIL}`; const m = Math.max(...o.cases.map((c) => x.measureText(c).width)), max = N * .205; if (m > max) t *= max / m; x.font = `400 ${t}px ${ABRIL}`; };
  const lettre = (x, i) => { x.save(); x.translate(N / 2, N / 2); x.rotate(i * pas); x.textAlign = 'center'; x.textBaseline = 'middle'; police(x); x.fillText(o.cases[i], 0, -N * .405); x.restore(); };
  const traits = (x) => { x.lineWidth = N * .005; for (const r of [.462, .345, .2, .19]) { x.beginPath(); x.arc(N / 2, N / 2, N * r, 0, 7); x.stroke(); } for (let i = 0; i < n; i++) { const a = (i + .5) * pas - Math.PI / 2; x.beginPath(); x.moveTo(N / 2 + Math.cos(a) * N * .2, N / 2 + Math.sin(a) * N * .2); x.lineTo(N / 2 + Math.cos(a) * N * .462, N / 2 + Math.sin(a) * N * .462); x.stroke(); }
    for (let i = 0; i < n * 5; i++) { const a = i * pas / 5, l = i % 5 ? .012 : .03; x.lineWidth = N * .003; x.beginPath(); x.moveTo(N / 2 + Math.cos(a) * N * .345, N / 2 + Math.sin(a) * N * .345); x.lineTo(N / 2 + Math.cos(a) * N * (.345 - l), N / 2 + Math.sin(a) * N * (.345 - l)); x.stroke(); }
    for (let i = 0; i < 16; i++) { const a = i / 16 * 6.283, r = i % 2 ? .1 : .17; x[i ? 'lineTo' : 'moveTo'](N / 2 + Math.cos(a) * N * r, N / 2 + Math.sin(a) * N * r); if (!i) { x.beginPath(); x.moveTo(N / 2 + N * r, N / 2); } } x.closePath(); x.lineWidth = N * .004; x.stroke(); };
  const face = dalle(N, N, pierre, (x) => { traits(x); o.cases.forEach((_, i) => lettre(x, i)); }, {teinte: '#EBDDC2'});
  const or = document.createElement('canvas'); or.width = or.height = N; const zo = or.getContext('2d'); zo.fillStyle = '#000'; zo.fillRect(0, 0, N, N); zo.save(); zo.translate(N / 2, N / 2); zo.rotate(o.a * pas); zo.beginPath(); zo.arc(0, 0, N * .46, -Math.PI / 2 - pas / 2, -Math.PI / 2 + pas / 2); zo.arc(0, 0, N * .347, -Math.PI / 2 + pas / 2, -Math.PI / 2 - pas / 2, true); zo.closePath(); zo.fillStyle = '#FFA41E'; zo.fill(); zo.restore(); zo.fillStyle = '#000'; lettre(zo, o.a); const tor = new THREE.CanvasTexture(or); tor.colorSpace = THREE.SRGBColorSpace;
  const avant = document.createElement('canvas'); avant.width = avant.height = N; const za = avant.getContext('2d'); za.fillStyle = '#000'; za.fillRect(0, 0, N, N); za.save(); za.translate(N / 2, N / 2); za.rotate((o.de - o.a) * pas); za.drawImage(or, -N / 2, -N / 2); za.restore(); za.save(); za.beginPath(); za.moveTo(N / 2, N / 2); za.arc(N / 2, N / 2, N, o.de * pas - Math.PI / 2 - pas / 2, o.de * pas - Math.PI / 2 + pas / 2); za.clip(); za.fillStyle = '#FFA41E'; za.beginPath(); za.arc(N / 2, N / 2, N * .46, 0, 7); za.arc(N / 2, N / 2, N * .347, 0, 7, true); za.fill(); za.fillStyle = '#000'; lettre(za, o.de); za.restore(); const tavant = new THREE.CanvasTexture(avant); tavant.colorSpace = THREE.SRGBColorSpace;
  const disque = new THREE.Mesh(new THREE.CircleGeometry(R * .94, 128), new THREE.MeshStandardMaterial({map: face.map, bumpMap: face.bump, bumpScale: 8, roughness: .88, emissive: '#fff', emissiveMap: tor, emissiveIntensity: 0})); { const uv = disque.geometry.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setXY(i, .5 + (uv.getX(i) - .5) * .94, .5 + (uv.getY(i) - .5) * .94); } disque.position.z = .3; disque.receiveShadow = true; roue.add(disque);
  const tb = new THREE.CanvasTexture(bronze); tb.colorSpace = THREE.SRGBColorSpace; tb.wrapS = tb.wrapT = THREE.MirroredRepeatWrapping; tb.repeat.set(14, 1.2); const mb = new THREE.MeshStandardMaterial({map: tb, bumpMap: tb, bumpScale: 3, roughness: .42, metalness: .55, color: '#E8BE7A'}), mp = new THREE.MeshStandardMaterial({map: nue.map, color: '#B49A76', roughness: .95});
  const tranche = new THREE.Mesh(new THREE.CylinderGeometry(R * .95, R * .95, .6, 96, 1).rotateX(Math.PI / 2), mp); tranche.position.z = -.005; tranche.castShadow = tranche.receiveShadow = true; roue.add(tranche);
  const cercle = new THREE.Mesh(new THREE.TorusGeometry(R * .955, .115, 20, 160), mb); cercle.position.z = .28; cercle.castShadow = cercle.receiveShadow = true; roue.add(cercle);
  const poignee = new THREE.BoxGeometry(.4, .4, .5).translate(0, .17, 0);
  for (let i = 0; i < n; i++) { const a = (i + .5) * pas + Math.PI / 2, m = new THREE.Mesh(poignee, mp); m.position.set(Math.cos(a) * R * .97, Math.sin(a) * R * .97, .0); m.rotation.z = a - Math.PI / 2; m.castShadow = m.receiveShadow = true; roue.add(m); }
  const moyeu = new THREE.Mesh(new THREE.SphereGeometry(.34, 32, 20), mb); moyeu.scale.z = .5; moyeu.position.z = .34; moyeu.castShadow = true; roue.add(moyeu);

  // ---------- le repère fixe : un étendard rouge et sa pointe ----------
  const PL = 3.5, PH = .92, etendard = peinte(PL, PH + .5, (x, W, H) => { const h = H * PH / (PH + .5); x.fillStyle = '#A8141A'; x.beginPath(); x.moveTo(0, 0); x.lineTo(W, 0); x.lineTo(W * .985, h); x.lineTo(W * .57, h); x.lineTo(W / 2, H); x.lineTo(W * .43, h); x.lineTo(W * .015, h); x.closePath(); x.fill(); x.save(); x.clip(); x.strokeStyle = 'rgba(40,0,4,.28)'; x.lineWidth = 2; for (let i = 0; i < 90; i++) { x.beginPath(); x.moveTo(W * i / 90, 0); x.lineTo(W * (i / 90 + .02), H); x.stroke(); } x.strokeStyle = '#F2C25B'; x.lineWidth = H * .022; x.strokeRect(W * .03, h * .1, W * .94, h * .78); x.restore();
    x.fillStyle = '#FFF3D8'; x.textAlign = 'center'; x.textBaseline = 'middle'; let t = h * .56; x.font = `400 ${t}px ${ABRIL}`; const m = x.measureText(o.repere).width; if (m > W * .84) { t *= W * .84 / m; x.font = `400 ${t}px ${ABRIL}`; } x.fillText(o.repere, W / 2, h * .52); }, {ancre: 1, epaisseur: .06, ppu: 300});
  etendard.position.set(CX, CY + R + 1.62, .42); scene.add(etendard); const barre = new THREE.Mesh(new THREE.CylinderGeometry(.06, .06, PL + .5, 16).rotateZ(Math.PI / 2), mb); barre.position.set(CX, CY + R + 1.64, .4); barre.castShadow = true; scene.add(barre);
  for (const s of [-1, 1]) { const c = new THREE.Mesh(new THREE.CylinderGeometry(.018, .018, 9, 6), mb); c.position.set(CX + s * (PL / 2 + .1), CY + R + 6.1, .4); scene.add(c); }

  // ---------- qui pousse ----------
  const PG = o.pousseur, hp = PG.haut || 4.3, homme = corps(await decoupe(`${id}/${PG.image}`, {h: hp, gris: 0, epaisseur: .06})); if (PG.miroir) homme.scale.x = -1; const gh = new THREE.Group(); gh.add(homme); gh.position.set(PG.x ?? -2.75, .1, .55); scene.add(gh);

  // ---------- l'avant plan, la lumière, l'air ----------
  const cols = []; for (const [x, z, e] of [[-4.7, 6.2, 1.05], [4.9, 7.0, 1.2]]) { const c = new THREE.Mesh(new THREE.CylinderGeometry(.72 * e, .8 * e, 26, 40), new THREE.MeshStandardMaterial({color: '#2A1F1A', roughness: 1})); c.position.set(x, 3, z); scene.add(c); cols.push(c); }
  const tq = o.quand, tp = o.pousse, tf = tp + (o.duree || 1.1), ray = rayon({x0: -4.6, y0: 12.5, x1: CX + .2, y1: -.6, l0: 1.6, l1: 5.2, z: -1.4, force: .34}), ray2 = rayon({x0: CX - 1.2, y0: 12, x1: CX, y1: CY + R * .7, l0: .9, l1: 2.3, z: .95, force: 0, couleur: '#FFC765'}); scene.add(ray, ray2);
  const air = poussiere(170, {l: 9, h: 11, p: 5, y: 3.2, z: .5, taille: .035, lueur: 1.1}); scene.add(air);
  const grav = [...chiffres, 0].map((_, i) => { const l = i < chiffres.length, x = l ? (i - (chiffres.length - 1) / 2) * 1.02 : 0, a = eclats(l ? 26 : 34, {x, y: l ? -.7 : -2.05, z: 2.05, de: tq[i], force: 2.1, gravite: 8, sol: .1 - MH, taille: .055, couleur: '#D9C6A2', lueur: 0, vie: 1.1, graine: 20 + i, vers: [0, .35, .8], ouvert: l ? 1 : 1.5}); scene.add(a); return a; });
  const pou = fumee(kit, [...chiffres.map((_, i) => ({x: (i - (chiffres.length - 1) / 2) * 1.02, y: -.9, z: 2.2, de: tq[i] - .25, n: 4, taille: .3, vent: 0, haut: -.5, jusqua: tq[i] + .15})), {x: CX - 1.6, y: .15, z: .8, de: tp - .05, n: 9, taille: .6, vent: -.4, haut: .7, jusqua: tf}, {x: CX + 1.7, y: .15, z: .8, de: tp - .05, n: 9, taille: .6, vent: .4, haut: .7, jusqua: tf}], {clair: '#EFE2C8', sombre: '#B39C7C', graine: 41, vie: .95}); scene.add(pou);
  const feuOr = eclats(60, {x: CX, y: CY + R * .82, z: .6, de: tf, force: 3.6, gravite: 5, taille: .05, couleur: '#FFD98A', lueur: 2.6, vie: 1.1, graine: 77, vers: [0, .3, .5], ouvert: 1.2}); scene.add(feuOr);

  const J = trajet(o.appareil), tours = ((o.de - o.a) % n + n) % n, sens = tours <= n / 2 ? -1 : 1, crans = tours <= n / 2 ? tours : n - tours;
  /** Le tour de roue : l'effort d'abord (elle résiste, à peine un frémissement), puis cran par cran ; chaque cran freine, et le dernier retombe lourdement. */
  const tour = (t) => { const e = -.035 * doux(part(t, tp - .55, .4)) + .035 * part(t, tp - .02, .1); if (t < tp) return e + .006 * Math.sin(t * 60) * part(t, tp - .5, .2); const d = (tf - tp) / crans; let v = 0; for (let i = 0; i < crans; i++) { const u = part(t, tp + i * d, d); v += i === crans - 1 ? (u < 1 ? Math.pow(u, 1.7) : 1) : doux(Math.pow(u, .8)); } return v + .045 * secousse(t, tf, 1, 26); };
  const maj = (t) => {
    const c = J(t), s = chiffres.reduce((a, _, i) => a + secousse(t, tq[i], .045, 44), secousse(t, tf, .12, 38)); appareil(kit, {x: c.x + s * .4, y: c.y + s, net: c.z ?? 0, vue: c.vue, dx: c.dx, dy: c.dy, roule: (c.r || 0) + s * .06, focale: 30}); kit.cible.set(CX * .5, 1.5, -.5);
    const w = tour(t), j = doux(part(t, tf - .1, .5)); roue.rotation.z = (o.de - tours * 0) * pas + sens * w * pas; soleil.intensity = 3.0 + 1.2 * doux(part(t, tq[0] - .1, .4)) + 1.0 * j; soleil.color.set('#FFDDB0').lerp(new THREE.Color('#FFE9C2'), j); ciel.intensity = .72; ambiance.intensity = .3 + .06 * j; developpe.exposition.value = .9 + .05 * j;
    kit.versSoleil.set(-7 + 3.5 * doux(part(t, 0, tf)), 8.6, 8.5);                       // le soleil tourne dans la salle : les ombres glissent
    graves.forEach((m, i) => { const q = tq[i], p = part(t, q, .05); m.visible = p > 0; m.material.emissiveIntensity = 1.5 * p * Math.exp(-2.2 * Math.max(0, t - q - .05)) + .05 * p; });
    const apres = t > tf - .05; disque.material.emissiveMap = apres ? tor : tavant; disque.material.emissiveIntensity = apres ? .8 * rebond(part(t, tf - .02, .3)) : .6 * (1 - doux(part(t, tp, .35))); ray.u.force.value = .3 + .1 * Math.sin(t * .9) * .3; ray2.u.force.value = .62 * j;
    // il cale ses mains, force (le corps se penche, tremble), et avance d'un appui à chaque cran
    const d = (tf - tp) / crans, dans = t > tp && t < tf ? ((t - tp) % d) / d : 0, force = doux(part(t, tp - .6, .35)), fini = doux(part(t, tf + .05, .5)), dir = PG.miroir ? -1 : 1, allure = t > tp && t < tf ? Math.sin(dans * Math.PI) : 0;
    homme.pose({penche: dir * (.05 + .1 * force * (1 - fini) + .07 * allure), avance: dir * .1 * allure, plie: .5 * force * (1 - fini) - .3 * allure, souffle: Math.sin(t * (force && !fini ? 24 : 4)) * (.3 + force * .5 * (1 - fini))}); gh.position.x = (PG.x ?? -2.75) - .16 * (1 - force) - .22 * fini + .12 * allure;
    etendard.rotation.x = .035 * Math.sin(t * 1.9) + .16 * secousse(t, tf, 1, 11); etendard.rotation.z = .008 * Math.sin(t * 1.3); air.maj(t); ray.maj(t); ray2.maj(t); grav.forEach((g) => g.maj(t)); pou.maj(t); feuOr.maj(t);
  };
  return {maj, passe: cielDeSalle(kit)};
}
