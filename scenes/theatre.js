// Le théâtre de papier (fondateur, 25/12/2026) : des gravures découpées, posées en plusieurs plans dans une boîte éclairée. Une découpe est une
// feuille imprimée collée sur du carton (sa tranche se voit quand l'appareil glisse), elle porte une ombre sur celle de derrière, et l'encre peut
// s'y répandre : la carte `<nom>-encre.webp` dit à quel moment l'encre atteint chaque point (rouge), où elle a le droit d'aller (vert) et, si
// besoin, le gris d'origine (bleu). Les images se nomment sans leur dossier : `decoupe('vert')` lit scenes/pere-noel/vert.webp.
import * as THREE from 'three';
import {hasard, borne, doux, sortie, rebond, part} from '/scenes/moteur.js';

const DOSSIER = '/scenes/pere-noel/', EPISODES = '/scenes/episodes/';      // un nom avec une barre (« nouvel-an/consul ») vient du dossier de son épisode
export const PAPIER = '#FBF4E6', NOIR = '#1C1917', ROUGE = '#C4161C';
export const VUE = 10;                       // hauteur vue dans le plan z = 0

const textures = new Map();
function charger(nom, couleur) {
  if (!textures.has(nom)) textures.set(nom, new THREE.TextureLoader().loadAsync((nom.includes('/') ? EPISODES : DOSSIER) + nom + '.webp').then((t) => {
    t.colorSpace = couleur ? THREE.SRGBColorSpace : THREE.NoColorSpace; t.anisotropy = 16; t.generateMipmaps = true; t.minFilter = THREE.LinearMipmapLinearFilter; return t; }));
  return textures.get(nom);
}

// Le grain du papier : un relief léger, le même partout.
let grain = null;
function reliefPapier() {
  if (grain) return grain;
  const n = 512, c = document.createElement('canvas'); c.width = c.height = n;
  const x = c.getContext('2d'), d = x.createImageData(n, n), h = hasard(11), b = new Float32Array(n * n);
  for (const [pas, poids] of [[64, .5], [22, .35], [7, .4], [2, .35]]) {
    const m = Math.ceil(n / pas), v = Array.from({length: m * m}, h);
    for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
      const a = i / pas, e = j / pas, i0 = Math.floor(a), j0 = Math.floor(e), u = doux(a - i0), w = doux(e - j0), g = (p, q) => v[(q % m) * m + p % m];
      b[j * n + i] += poids * ((g(i0, j0) * (1 - u) + g(i0 + 1, j0) * u) * (1 - w) + (g(i0, j0 + 1) * (1 - u) + g(i0 + 1, j0 + 1) * u) * w);
    }
  }
  for (let k = 0; k < n * n; k++) { const s = b[k] / 1.6 * 255; d.data.set([s, s, s, 255], k * 4); }
  x.putImageData(d, 0, 0);
  grain = new THREE.CanvasTexture(c); grain.wrapS = grain.wrapT = THREE.RepeatWrapping; grain.anisotropy = 8;
  return grain;
}

/** La matière d'une feuille imprimée. `encre` : la carte d'arrivée ; sans elle, `gris` de 0 (couleurs d'origine) à 1 (noir et blanc). */
function feuille(map, {encre = null, grisOrigine = false, gris = 0, teinte = '#ffffff', lueur = 0, seuil = .5} = {}) {
  const m = new THREE.MeshStandardMaterial({map, alphaTest: seuil, roughness: .93, side: THREE.DoubleSide, color: teinte, bumpMap: reliefPapier(), bumpScale: 1.1});
  const u = {carte: {value: encre}, avance: {value: 0}, reste: {value: 1 - gris}, contraste: {value: 1.12}, lueur: {value: lueur}, encreTeinte: {value: new THREE.Color(1.18, .98, .98)}};
  m.userData.u = u;
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, u);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
      uniform float avance, reste, contraste, lueur; uniform vec3 encreTeinte; ${encre ? 'uniform sampler2D carte;' : ''} float mouille = 0.;`)
      .replace('#include <map_fragment>', `vec4 feuil = texture2D(map, vMapUv);
        float lg = dot(feuil.rgb, vec3(.2126, .7152, .0722)); lg = pow(clamp(lg, 0., 1.), contraste);
        vec3 gr = lg * vec3(1., .965, .91); vec3 cou = feuil.rgb;
        ${encre ? `vec4 ca = texture2D(carte, vMapUv);
          ${grisOrigine ? 'gr = pow(ca.b, 2.2) * vec3(1., .965, .91);' : ''}
          float av = avance * 1.1 - .04, d = av - ca.r, front = smoothstep(-.006, .012, d) * ca.g;
          float bord = smoothstep(-.004, .008, d) * (1. - smoothstep(.02, .09, d)) * ca.g * step(.001, avance);
          mouille = front * (1. - smoothstep(.05, .38, d));
          vec3 vif = min(cou * encreTeinte, vec3(1.)) * (1. - .42 * bord);
          cou = mix(mix(gr, cou, reste), vif, front);` : 'cou = mix(gr, cou, reste);'}
        diffuseColor *= vec4(cou, feuil.a);`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = mix(roughness, .22, mouille);')
      .replace('#include <emissivemap_fragment>', '#include <emissivemap_fragment>\n totalEmissiveRadiance += diffuseColor.rgb * lueur;');
  };
  m.customProgramCacheKey = () => `feuille${encre ? 1 : 0}${grisOrigine ? 1 : 0}`;
  return m;
}

/** Les couches de carton derrière une feuille : sa tranche. */
function carton(g, geometrie, map, epaisseur, couleur, seuil) {
  const n = Math.max(2, Math.round(epaisseur / .018)), m = new THREE.MeshStandardMaterial({map, alphaTest: seuil, roughness: 1, side: THREE.DoubleSide, color: couleur});
  m.onBeforeCompile = (s) => { s.fragmentShader = s.fragmentShader.replace('#include <map_fragment>', 'diffuseColor.a *= texture2D(map, vMapUv).a;'); };
  m.customProgramCacheKey = () => 'carton';
  for (let k = 1; k <= n; k++) { const c = new THREE.Mesh(geometrie, m); c.position.z = -epaisseur * k / n; c.castShadow = k === n; c.receiveShadow = true; g.add(c); }
}

/** Une gravure découpée de hauteur `h` ; son pied est à l'origine du groupe (`ancre` : 0 pied, .5 milieu, 1 tête). */
export async function decoupe(nom, {h = 4, ancre = 0, epaisseur = .09, encre = false, avec = null, grisOrigine = false, gris = 1, teinte, bombe = 0, miroir = false, lueur = 0, contraste, seuil = .5} = {}) {
  const map = await charger(nom, true), carte = encre ? await charger((avec || nom) + '-encre', false) : null;
  const l = h * map.image.width / map.image.height, geo = new THREE.PlaneGeometry(l, h, bombe ? 24 : 1, 1);
  if (bombe) { const p = geo.attributes.position; for (let i = 0; i < p.count; i++) p.setZ(i, bombe * (1 - Math.pow(p.getX(i) / l * 2, 2))); geo.computeVertexNormals(); }
  geo.translate(0, h * (.5 - ancre), 0);
  const mat = feuille(map, {encre: carte, grisOrigine, gris, teinte, lueur, seuil}); if (contraste) mat.userData.u.contraste.value = contraste;
  const g = new THREE.Group(), f = new THREE.Mesh(geo, mat);
  f.castShadow = f.receiveShadow = true; g.add(f);
  if (epaisseur) carton(g, geo, map, epaisseur, '#B9A68A', seuil);
  if (miroir) g.scale.x = -1;
  return Object.assign(g, {feuille: f, u: mat.userData.u, l, h});
}

/** Une feuille dessinée sur un canevas (texte, étiquette, bouteille) : `peindre(x, W, H)`. */
export function peinte(l, h, peindre, {ppu = 170, epaisseur = .07, ancre = .5, seuil = .5, lueur = 0, carte = '#B9A68A'} = {}) {
  const c = document.createElement('canvas'); c.width = Math.round(l * ppu); c.height = Math.round(h * ppu);
  peindre(c.getContext('2d'), c.width, c.height);
  const map = new THREE.CanvasTexture(c); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 16;
  const geo = new THREE.PlaneGeometry(l, h); geo.translate(0, h * (.5 - ancre), 0);
  const mat = feuille(map, {seuil, lueur}), g = new THREE.Group(), f = new THREE.Mesh(geo, mat);
  f.castShadow = f.receiveShadow = true; g.add(f);
  if (epaisseur) carton(g, geo, map, epaisseur, carte, seuil);
  return Object.assign(g, {feuille: f, u: mat.userData.u, l, h});
}

/** Un mot en lettres de papier : l'imprimé, une marge de papier coupée aux ciseaux, le carton derrière. */
export function mot(texte, {h = 1, couleur = NOIR, papier = PAPIER, police = '"Abril Fatface"', marge = .1, epaisseur = .1, lueur = 0} = {}) {
  const x0 = document.createElement('canvas').getContext('2d'); x0.font = `400 200px ${police}`; x0.wordSpacing = '32px';
  const l = x0.measureText(texte).width / 200 * h, L = l + 2 * marge + .16, H = h * 1.32 + 2 * marge;
  return peinte(L, H, (x, W, Hc) => {
    const k = W / L; x.font = `400 ${h * k}px ${police}`; x.wordSpacing = `${h * k * .16}px`; x.textAlign = 'center'; x.textBaseline = 'alphabetic'; x.lineJoin = 'round';
    const y = (marge + h * 1.0) * k;
    x.strokeStyle = x.fillStyle = papier; x.lineWidth = 2 * marge * k; x.strokeText(texte, W / 2, y); x.fillText(texte, W / 2, y);
    x.fillStyle = couleur; x.fillText(texte, W / 2, y);
  }, {ppu: Math.min(260, 1900 / L), epaisseur, lueur});
}

/** Une étiquette de papier (année, légende) : un rectangle aux bords coupés à la main. */
export function etiquette(texte, {h = .7, couleur = NOIR, papier = PAPIER, police = '"Abril Fatface"', epaisseur = .06, l = null} = {}) {
  const x0 = document.createElement('canvas').getContext('2d'); x0.font = `400 200px ${police}`; x0.wordSpacing = '32px';
  const L = l || x0.measureText(texte).width / 200 * h * .66 + h * .8, r = hasard(texte.length * 7 + 3);
  return peinte(L, h, (x, W, H) => {
    x.fillStyle = papier; x.beginPath(); const p = [[0, 0], [1, 0], [1, 1], [0, 1]].map(([a, b]) => [(a ? 1 - .015 * r() : .015 * r()) * W, (b ? 1 - .06 * r() : .06 * r()) * H]); p.forEach(([a, b], i) => i ? x.lineTo(a, b) : x.moveTo(a, b)); x.closePath(); x.fill();
    x.strokeStyle = couleur; x.lineWidth = H * .022; x.strokeRect(W * .02 + H * .07, H * .13, W * .96 - H * .14, H * .74);
    x.fillStyle = couleur; x.textAlign = 'center'; x.textBaseline = 'middle'; x.font = `400 ${H * .6}px ${police}`; x.wordSpacing = `${H * .096}px`; x.fillText(texte, W / 2, H * .54); x.lineWidth = H * .014; x.strokeText(texte, W / 2, H * .54);
  }, {epaisseur, ppu: Math.min(300, 1800 / L)});
}

/** Une dune de neige en papier : le bord du haut ondule. */
export function neige(l, h, graine, {creux = .35, couleur = '#FBF6EC', epaisseur = .1} = {}) {
  const r = hasard(graine), a = r() * 6, b = r() * 6, c = r() * 6;
  return peinte(l, h, (x, W, H) => {
    x.beginPath(); x.moveTo(0, H);
    for (let i = 0; i <= 120; i++) { const u = i / 120; x.lineTo(u * W, H * creux * (.5 + .28 * Math.sin(u * 5.1 + a) + .16 * Math.sin(u * 11.3 + b) + .06 * Math.sin(u * 27 + c))); }
    x.lineTo(W, H); x.closePath(); x.fillStyle = couleur; x.fill();
    x.globalCompositeOperation = 'source-atop'; const g = x.createLinearGradient(0, 0, 0, H); g.addColorStop(0, 'rgba(120,110,100,0)'); g.addColorStop(1, 'rgba(70,66,72,.55)'); x.fillStyle = g; x.fillRect(0, 0, W, H);
  }, {ancre: 0, epaisseur, ppu: 90});
}

/** Un sapin de papier, haut de `h` : ses branches en dents, hachurées à la plume, la neige posée dessus. */
export function sapin(h, graine, {ton = '#4A4744', neige: n = '#F6F0E4', epaisseur = .08} = {}) {
  const l = h * .56;
  return peinte(l, h, (x, W, H) => {
    const r = hasard(graine), etages = 7, p = [];
    for (let i = 0; i < etages; i++) { const y = H * (.02 + .84 * i / etages), b = H * (.02 + .84 * (i + 1) / etages) + H * .035, d = W * (.09 + .4 * (i + 1) / etages); p.push([y, b, d]); }
    x.fillStyle = '#2B2725'; x.fillRect(W * .46, H * .84, W * .08, H * .16);
    for (const [y, b, d] of p.reverse()) {
      const g = new Path2D(); g.moveTo(W / 2, y - H * .02); const m = 6, bord = [];
      for (let k = 0; k <= m; k++) bord.push([W / 2 + d * (1 - 2 * k / m), b - (k % 2 ? H * .035 : 0) + (r() - .5) * H * .012]);
      bord.forEach(([a, c]) => g.lineTo(a, c)); g.closePath(); x.fillStyle = ton; x.fill(g);
      x.save(); x.clip(g); x.lineWidth = Math.max(1, W * .004);
      for (let k = 0; k < 70; k++) { const a = (k / 69 * 2 - 1), c = r(); x.strokeStyle = c > .45 ? 'rgba(246,240,228,.42)' : 'rgba(12,10,10,.6)'; x.beginPath(); x.moveTo(W / 2 + a * d * .12, y); x.lineTo(W / 2 + a * d * 1.05, b + (r() - .5) * H * .02); x.stroke(); }
      x.lineWidth = W * .034; x.strokeStyle = n; x.lineJoin = 'round'; x.beginPath(); bord.forEach(([a, c], i) => i ? x.lineTo(a, c + H * .004) : x.moveTo(a, c)); x.stroke(); x.restore();
    }
  }, {ancre: 0, epaisseur, ppu: Math.min(170, 1500 / h)});
}

/** Les flocons : de petits papiers découpés qui tombent en tournant ; toujours les mêmes, à tout instant. */
export function flocons(n, {l = 9, h = 13, z0 = -7, z1 = 8, vitesse = .75, graine = 5, taille = .12} = {}) {
  const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'); x.translate(64, 64); x.fillStyle = '#FFFDF7';
  x.beginPath(); for (let i = 0; i < 24; i++) { const a = i / 24 * Math.PI * 2, r = [58, 26, 40, 26][i % 4]; x.lineTo(Math.cos(a) * r, Math.sin(a) * r); } x.fill();
  x.globalCompositeOperation = 'destination-out'; for (let i = 0; i < 6; i++) { x.rotate(Math.PI / 3); x.beginPath(); x.ellipse(0, 24, 4, 9, 0, 0, 7); x.fill(); }
  const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace;
  const m = new THREE.InstancedMesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshStandardMaterial({map: t, alphaTest: .5, side: THREE.DoubleSide, roughness: .9, emissive: '#FFF6E4', emissiveIntensity: .4}), n);
  m.frustumCulled = false; m.castShadow = true;
  const r = hasard(graine), f = Array.from({length: n}, () => ({x: (r() - .5) * l, y: r() * h, z: z0 + r() * (z1 - z0), v: vitesse * (.7 + .6 * r()), a: r() * 6.3, b: r() * 6.3, w: .6 + 1.6 * r(), s: taille * (.6 + .9 * r())})), o = new THREE.Object3D();
  m.maj = (t_) => { f.forEach((p, i) => { const y = ((p.y - p.v * t_) % h + h) % h - h / 2; o.position.set(p.x + .22 * Math.sin(p.w * t_ + p.a), y, p.z); o.rotation.set(p.w * t_ + p.a, p.w * .8 * t_ + p.b, p.a); o.scale.setScalar(p.s); o.updateMatrix(); m.setMatrixAt(i, o.matrix); }); m.instanceMatrix.needsUpdate = true; };
  return m;
}

/** Un fil qui descend du cintre jusqu'au point (x, y, z). */
export function fil(x, y, z, haut = 9) {
  const m = new THREE.Mesh(new THREE.CylinderGeometry(.008, .008, haut, 5), new THREE.MeshStandardMaterial({color: '#D9CDB8', roughness: 1})); m.position.set(x, y + haut / 2, z); return m;
}

/** La boîte : lumière chaude de projecteur, ciel froid très faible, profondeur de champ, grain. `fond` : le ciel gravé et la lune. */
export async function boite(kit, {jour = false, lune = null, ouverture = .085, large = 1.15} = {}) {
  const {scene, soleil, ciel, ambiance, developpe} = kit;
  kit.versSoleil.set(-7, 8.5, 13); kit.douceur = .85; kit.rayon = 11; kit.distance = 45; kit.ouverture = ouverture;
  soleil.color.set('#FFE9CB'); soleil.intensity = jour ? 4.4 : 4.1; soleil.shadow.normalBias = ciel.shadow.normalBias = .012; soleil.shadow.bias = ciel.shadow.bias = -.0009;
  ciel.color.set('#DCE2F2'); ciel.intensity = jour ? 1.6 : 1.1; ambiance.color.set('#C3CAD9'); ambiance.groundColor.set('#6E5A48'); ambiance.intensity = jour ? .55 : .3;
  Object.assign(developpe.vignette, {value: .42}); developpe.halo.value = .16; developpe.grain.value = .035; developpe.chaud.value = .5; developpe.exposition.value = .82;
  const g = new THREE.Group(); scene.add(g);
  const fond = await decoupe('ciel', {h: 5.4, epaisseur: 0, teinte: jour ? '#E9DFCB' : '#777C8C'}); fond.scale.set(large, 3.6, 1); fond.position.set(0, -8.5, -11); fond.feuille.castShadow = false; g.add(fond);
  if (lune) {
    const m = new THREE.Mesh(new THREE.CircleGeometry(lune.r, 72), new THREE.MeshStandardMaterial({color: '#FFF3D6', emissive: '#FFE9C6', emissiveIntensity: .3, roughness: 1, bumpMap: reliefPapier(), bumpScale: 2}));
    m.position.set(lune.x, lune.y, -10); g.add(m);
  }
  return g;
}

/** Le ciel de la boîte : une direction par passe, prise du côté de la salle, pour que les creux entre deux feuilles s'assombrissent. */
export function cielDeSalle(kit) {
  return (k, n) => { const z = Math.sqrt(1 - (k + .5) / n * .85), r = Math.sqrt(1 - z * z), g = k * 2.39996 + 1.1; kit.ciel.position.copy(kit.cible).add(new THREE.Vector3(Math.cos(g) * r, Math.sin(g) * r * .8 + .35, z).multiplyScalar(kit.distance)); };
}

/** L'appareil : regarde (x, y) dans le plan z = `net`, de face, avec un pas de côté (dx, dy) qui fait glisser les plans. */
export function appareil(kit, {x = 0, y = 0, net = 0, vue = VUE, dx = 0, dy = 0, focale = 27, roule = 0} = {}) {
  const d = vue / 2 / Math.tan(THREE.MathUtils.degToRad(focale) / 2), c = kit.camera;
  c.fov = focale; c.near = .5; c.far = 90; c.up.set(Math.sin(roule), Math.cos(roule), 0); c.position.set(x + dx, y + dy, net + d); c.lookAt(x, y, net); kit.cible.set(x, y, net - 2); kit.mise = Math.hypot(dx, dy, d);
}

/** L'arrivée d'une feuille : elle tombe du cintre et se balance ; rend {y, r} à ajouter. */
export function tombe(t, quand, haut = 7, duree = .55) {
  const p = part(t, quand, duree), q = Math.max(0, t - quand - duree * .7);
  return {y: haut * (1 - sortie(p)), r: q > 0 ? .05 * Math.exp(-2.6 * q) * Math.sin(9 * q) : 0};
}
/** L'arrivée d'une feuille couchée qui se relève sur son pied, comme dans un livre animé. */
export const releve = (t, quand, duree = .6) => -Math.PI / 2 * (1 - rebond(part(t, quand, duree)));
export {borne, sortie, part, rebond, hasard as alea};

// ---------- les objets dessinés pour l'histoire : rien d'une marque, une affiche et une bouteille à nous ----------

const dents = (graine, W, H) => { const r = hasard(graine); return Array.from({length: 23}, (_, i) => [W * (.5 + .1 * Math.sin(i * .9) + (r() - .5) * .09), H * i / 22]); };
/** L'affiche rouge ; `moitie` : -1 ou 1 pour un des deux morceaux déchirés, 0 entière. */
export function affiche(l, h, {moitie = 0, graine = 3, epaisseur = .05, ancre = .5} = {}) {
  return peinte(l, h, (x, W, H) => {
    if (moitie) { const d = dents(graine, W, H); x.beginPath(); d.forEach(([a, b], i) => i ? x.lineTo(a, b) : x.moveTo(a, b)); x.lineTo(moitie < 0 ? 0 : W, H); x.lineTo(moitie < 0 ? 0 : W, 0); x.closePath(); x.clip(); }
    x.fillStyle = PAPIER; x.fillRect(0, 0, W, H); const b = W * .035; x.fillStyle = ROUGE; x.fillRect(b, b, W - 2 * b, H - 2 * b);
    x.save(); x.beginPath(); x.rect(b, b, W - 2 * b, H - 2 * b); x.clip(); x.translate(W / 2, H * .56); x.fillStyle = 'rgba(255,214,190,.13)';
    for (let i = 0; i < 24; i += 1) { x.rotate(Math.PI / 12); x.beginPath(); x.moveTo(0, 0); x.lineTo(H, -H * .065); x.lineTo(H, H * .065); x.fill(); }
    x.beginPath(); x.arc(0, 0, W * .36, 0, 7); x.fillStyle = PAPIER; x.fill(); x.restore();
    if (moitie) { x.lineWidth = W * .03; x.strokeStyle = '#FFFDF6'; x.beginPath(); dents(graine, W, H).forEach(([a, c], i) => i ? x.lineTo(a, c) : x.moveTo(a, c)); x.stroke(); }
  }, {epaisseur, ancre, ppu: 200});
}
/** Une bouteille de soda toute simple : épaules droites, capsule, étiquette vide. */
export function bouteille(h, {epaisseur = .1} = {}) {
  const l = h * .34;
  return peinte(l, h, (x, W, H) => {
    const c = (m) => { x.beginPath(); x.moveTo(W * .36 - m, H * .02 - m * .3); x.lineTo(W * .64 + m, H * .02 - m * .3); x.lineTo(W * .64 + m, H * .24); x.quadraticCurveTo(W * .66 + m, H * .33, W * .9 + m * .9, H * .42); x.lineTo(W * .9 + m * .9, H * .985 + m * .3); x.lineTo(W * .1 - m * .9, H * .985 + m * .3); x.lineTo(W * .1 - m * .9, H * .42); x.quadraticCurveTo(W * .34 - m, H * .33, W * .36 - m, H * .24); x.closePath(); };
    x.fillStyle = PAPIER; c(W * .08); x.fill(); x.save(); c(0); x.clip();
    const g = x.createLinearGradient(0, 0, W, 0); g.addColorStop(0, '#2A120B'); g.addColorStop(.3, '#6A2E19'); g.addColorStop(.5, '#3A190F'); g.addColorStop(1, '#170A07'); x.fillStyle = g; x.fillRect(0, 0, W, H);
    x.lineWidth = W * .012; for (let i = 0; i < 40; i++) { x.strokeStyle = i % 2 ? 'rgba(255,230,200,.16)' : 'rgba(0,0,0,.35)'; x.beginPath(); x.moveTo(W * i / 40, H * .2); x.lineTo(W * i / 40, H); x.stroke(); }
    x.fillStyle = 'rgba(255,245,225,.55)'; x.fillRect(W * .18, H * .45, W * .07, H * .5); x.fillStyle = PAPIER; x.fillRect(0, H * .55, W, H * .2); x.fillStyle = NOIR; x.fillRect(0, H * .565, W, H * .008); x.fillRect(0, H * .727, W, H * .008); x.restore();
    x.fillStyle = '#8E8A84'; x.fillRect(W * .32, H * .008, W * .36, H * .05); x.fillStyle = NOIR; for (let i = 0; i < 9; i++) x.fillRect(W * (.33 + i * .04), H * .012, W * .012, H * .042);
  }, {ancre: 0, epaisseur, ppu: 240});
}
/** Un bonnet rouge à nous, à poser sur la bouteille : l'affiche évoque un Père Noël sans copier celui de la marque. */
export function bonnet(l, {epaisseur = .08} = {}) {
  return peinte(l, l * .86, (x, W, H) => {
    x.lineJoin = x.lineCap = 'round'; const c = () => { x.beginPath(); x.moveTo(W * .16, H * .74); x.quadraticCurveTo(W * .26, H * .12, W * .56, H * .1); x.quadraticCurveTo(W * .84, H * .14, W * .87, H * .46); x.quadraticCurveTo(W * .74, H * .3, W * .68, H * .34); x.quadraticCurveTo(W * .76, H * .54, W * .78, H * .74); x.closePath(); };
    x.strokeStyle = x.fillStyle = PAPIER; x.lineWidth = W * .1; c(); x.stroke(); x.fillStyle = '#A81218'; c(); x.fill();
    x.save(); c(); x.clip(); x.lineWidth = W * .007; for (let i = 0; i < 26; i++) { x.strokeStyle = 'rgba(40,0,4,.5)'; x.beginPath(); x.moveTo(W * (.22 + i * .03), H * .1); x.quadraticCurveTo(W * (.2 + i * .03), H * .4, W * (.14 + i * .03), H * .78); x.stroke(); } x.restore();
    x.fillStyle = '#FFFDF6'; x.beginPath(); x.roundRect(W * .08, H * .7, W * .8, H * .24, H * .12); x.fill(); x.beginPath(); x.arc(W * .87, H * .52, W * .1, 0, 7); x.fill();
    x.strokeStyle = 'rgba(40,34,30,.55)'; x.lineWidth = W * .008; const r = hasard(4); for (let i = 0; i < 70; i++) { const a = W * (.12 + .72 * r()), b = H * (.74 + .15 * r()); x.beginPath(); x.moveTo(a, b); x.lineTo(a + W * .03 * (r() - .5), b + H * .05); x.stroke(); }
  }, {ancre: 0, epaisseur, ppu: 300});
}
/** Le pinceau, pointe à l'origine, manche vers le haut. */
export function pinceau(h = 5) {
  const g = new THREE.Group(), m = (c, r = .6, k = 0) => new THREE.MeshStandardMaterial({color: c, roughness: r, metalness: k}), a = (geo, mat, y) => { const o = new THREE.Mesh(geo, mat); o.position.y = y; o.castShadow = o.receiveShadow = true; g.add(o); };
  const poil = [[0, 0], [.035, .06], [.1, .22], [.145, .42], [.14, .62], [.11, .74]].map(([r, y]) => new THREE.Vector2(r, y));
  a(new THREE.LatheGeometry(poil, 28), m('#B3121A', .28), 0); a(new THREE.CylinderGeometry(.105, .125, .55, 28), m('#C9B27C', .32, .75), 1.0);
  const manche = [[.1, 0], [.125, .5], [.11, 1.4], [.06, h - 1.6], [.035, h - 1.3], [0, h - 1.27]].map(([r, y]) => new THREE.Vector2(r, y)); a(new THREE.LatheGeometry(manche, 28), m('#1E1A18', .35), 1.27);
  return g;
}
/** L'encrier : verre épais, encre rouge. */
export function encrier(t = 1) {
  const g = new THREE.Group(), a = (geo, o, y) => { const q = new THREE.Mesh(geo, new THREE.MeshStandardMaterial(o)); q.position.y = y; q.castShadow = q.receiveShadow = true; g.add(q); };
  a(new THREE.CylinderGeometry(.62, .7, .8, 40), {color: '#7A0D13', roughness: .12}, .4); a(new THREE.CylinderGeometry(.34, .42, .28, 40), {color: '#2B2725', roughness: .3}, .94); a(new THREE.TorusGeometry(.35, .06, 12, 40).rotateX(Math.PI / 2), {color: '#C9B27C', roughness: .3, metalness: .7}, 1.08);
  g.scale.setScalar(t); return g;
}
export function groupe(...e) { const g = new THREE.Group(); g.add(...e); return g; }
