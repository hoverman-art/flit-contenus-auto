// Ce qui VIT dans le théâtre de papier (fondateur, 26/12/2026 : « les vfx sont problématiques ») : le feu, la fumée, la poussière, les étincelles, une
// marionnette qui respire et qui pousse, un appareil qui suit un trajet. Tout est du papier découpé, et tout ne dépend que de `t` : mêmes images à chaque calcul.
import * as THREE from 'three';
import {hasard, borne, part, sortie, entree, rebond, doux} from '/scenes/moteur.js';

const canevas = (l, h, peindre) => { const c = document.createElement('canvas'); c.width = l; c.height = h; peindre(c.getContext('2d'), l, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; };
export const amorti = (x) => x < 0 ? 0 : 1 - Math.exp(-8 * x) * (Math.cos(7.4 * x) + 8 / 7.4 * Math.sin(7.4 * x));          // une feuille qui se pose : elle part sans à coup, dépasse de 3 %, puis le calme
export const secousse = (t, quand, force = 1, vite = 34) => t < quand ? 0 : force * .5 * Math.exp(-7 * (t - quand)) * Math.sin(vite * (t - quand));

/** Un trajet d'appareil lisse : [[instant, {…nombres}], …]. Courbe d'Hermite monotone : aucune cassure de vitesse, aucun recul imprévu. */
export function trajet(cles) {
  const T = cles.map((c) => c[0]), noms = Object.keys(cles[0][1]), n = T.length;
  const pentes = noms.map((k) => { const v = cles.map((c) => c[1][k]), d = v.slice(1).map((x, i) => (x - v[i]) / (T[i + 1] - T[i]));
    return v.map((_, i) => i === 0 || i === n - 1 ? 0 : d[i - 1] * d[i] <= 0 ? 0 : 2 / (1 / d[i - 1] + 1 / d[i])); });
  return (t) => { const o = {}; let i = 0; while (i < n - 2 && t > T[i + 1]) i++; const h = T[i + 1] - T[i], u = borne((t - T[i]) / h), a = u * u * (3 - 2 * u), b = h * u * (1 - u) * (1 - u), c = h * u * u * (u - 1);
    noms.forEach((k, j) => { o[k] = cles[i][1][k] * (1 - a) + cles[i + 1][1][k] * a + pentes[j][i] * b + pentes[j][i + 1] * c; }); return o; };
}

// ---------- la fumée : des volutes gravées, découpées, qui montent, grossissent et tournent ----------
const volute = (graine, clair, sombre) => canevas(256, 256, (x) => {
  const r = hasard(graine), bosses = Array.from({length: 11}, (_, i) => { const a = i / 11 * 6.283 + r() * .35, d = 58 + 14 * r(); return [128 + Math.cos(a) * d, 128 + Math.sin(a) * d * .92, 34 + 16 * r()]; });
  const chemin = () => { x.beginPath(); for (const [a, b, c] of bosses) { x.moveTo(a + c, b); x.arc(a, b, c, 0, 7); } x.moveTo(200, 128); x.arc(128, 128, 72, 0, 7); };
  x.fillStyle = sombre; chemin(); x.fill(); x.globalCompositeOperation = 'source-atop';
  const g = x.createRadialGradient(100, 84, 10, 128, 128, 126); g.addColorStop(0, clair); g.addColorStop(1, sombre); x.fillStyle = g; x.fillRect(0, 0, 256, 256);
  x.strokeStyle = 'rgba(24,18,16,.62)'; x.lineWidth = 2.6; for (const [a, b, c] of bosses) { x.beginPath(); x.arc(a, b, c - 3, .2, 3.5); x.stroke(); for (let k = 1; k < 6; k++) { x.lineWidth = 1.5; x.beginPath(); x.arc(a, b, c - 3 - k * 4, .3 + k * .1, 2.2 - k * .1); x.stroke(); } x.lineWidth = 2.6; }
});
/** `sources` : [{x, y, z, de, n, taille, vent, haut}] ; chaque volute naît à la source, monte de `haut` en se dilatant, et se déchire en rétrécissant. */
export function fumee(kit, sources, {clair = '#C9BFB2', sombre = '#4A423E', graine = 9, vie = 2.6, lueur = 0} = {}) {
  const r = hasard(graine), geo = new THREE.PlaneGeometry(1, 1), g = new THREE.Group(), varietes = [0, 1, 2].map((k) => {
    const t = volute(graine + k, clair, sombre), l = []; for (const s of sources) for (let i = k; i < s.n; i += 3) l.push({s, p: i / s.n + r() * .5 / s.n, dx: r() - .5, dz: r() - .5, a: r() * 6.3, w: (r() - .5) * 1.2, e: .75 + .5 * r()});
    const m = new THREE.InstancedMesh(geo, new THREE.MeshStandardMaterial({map: t, alphaTest: .5, side: THREE.DoubleSide, roughness: 1, emissive: '#FFB070', emissiveMap: t, emissiveIntensity: lueur}), Math.max(1, l.length)); m.frustumCulled = false; m.castShadow = m.receiveShadow = true; m.l = l; g.add(m); return m; });
  const o = new THREE.Object3D(), q = new THREE.Quaternion(), z = new THREE.Vector3(0, 0, 1);
  g.maj = (t) => { for (const m of varietes) { m.l.forEach((f, i) => { const s = f.s, age = t - s.de, u0 = age / vie - f.p, u = u0 < 0 ? -1 : u0 % 1;
    const plein = s.jusqua && t - u * vie > s.jusqua ? 0 : 1, montee = s.haut * (1 - Math.pow(1 - Math.max(0, u), 1.6)), e = u < 0 ? 0 : plein * s.taille * f.e * sortie(borne(u * 3.2)) * (.45 + .9 * u) * (1 - entree(borne((u - .62) / .38)));
    o.position.set(s.x + s.vent * u * u * 1.3 + f.dx * s.taille * (.35 + u), s.y + montee, s.z + f.dz * s.taille * (.5 + u)); o.quaternion.copy(kit.camera.quaternion).multiply(q.setFromAxisAngle(z, f.a + f.w * t)); o.scale.setScalar(Math.max(1e-4, e)); o.updateMatrix(); m.setMatrixAt(i, o.matrix); }); m.instanceMatrix.needsUpdate = true; } };
  return g;
}

// ---------- le feu : des langues de papier, jaune devant, rouge derrière, qui lèchent et se tordent ----------
const langue = (coul) => canevas(128, 256, (x) => { x.fillStyle = coul; x.beginPath(); x.moveTo(64, 4); x.bezierCurveTo(70, 70, 122, 120, 112, 196); x.bezierCurveTo(106, 240, 84, 254, 64, 254); x.bezierCurveTo(40, 254, 18, 236, 14, 194); x.bezierCurveTo(12, 146, 40, 130, 42, 84); x.bezierCurveTo(52, 104, 60, 60, 64, 4); x.fill();
  x.globalCompositeOperation = 'source-atop'; x.strokeStyle = 'rgba(70,12,4,.4)'; x.lineWidth = 2; for (let k = 0; k < 9; k++) { x.beginPath(); x.moveTo(20 + k * 11, 250); x.quadraticCurveTo(30 + k * 9, 170, 64 + (k - 4) * 4, 70 + Math.abs(k - 4) * 16); x.stroke(); } });
/** `foyers` : [{x, y, z, de, taille}]. Rend un groupe avec `maj(t)` ; chaque foyer porte une vraie lumière qui tremble. */
export function feu(kit, foyers, {graine = 3, lumiere = 9} = {}) {
  const r = hasard(graine), g = new THREE.Group(), geo = new THREE.PlaneGeometry(1, 2); geo.translate(0, 1, 0);
  const couches = [['#8E1408', 1.3, -.06, .55], ['#E04A0E', 1, 0, .95], ['#FFB02E', .58, .06, 1.35]].map(([c, e, dz, lum]) => { const t = langue(c), n = foyers.length * 5; const m = new THREE.InstancedMesh(geo, new THREE.MeshStandardMaterial({map: t, alphaTest: .5, side: THREE.DoubleSide, roughness: 1, emissive: '#ffffff', emissiveMap: t, emissiveIntensity: lum}), n);
    m.frustumCulled = false; m.l = foyers.flatMap((f) => Array.from({length: 5}, (_, i) => ({f, x: (i - 2) * .3, h: (1 - Math.abs(i - 2) * .22) * e, dz: dz + (r() - .5) * .1, a: r() * 6.3, w: 7 + 5 * r()}))); g.add(m); return m; });
  const lampes = foyers.map((f) => { const l = new THREE.PointLight('#FF8A3A', 0, 7, 1.6); l.position.set(f.x, f.y + f.taille * 1.2, f.z + f.taille * .6); g.add(l); return l; }), o = new THREE.Object3D(), cam = new THREE.Vector3();
  g.maj = (t) => { for (const m of couches) { m.l.forEach((q, i) => { const f = q.f, p = rebond(part(t, f.de, .45)), s = f.taille * p; cam.copy(kit.camera.position); const lac = Math.atan2(cam.x - f.x, cam.z - f.z), c = Math.cos(lac), si = Math.sin(lac);
      o.position.set(f.x + (q.x * c + q.dz * si) * s, f.y - .05 * s, f.z + (-q.x * si + q.dz * c) * s); o.rotation.set(0, lac, .16 * Math.sin(t * q.w + q.a) - q.x * .35, 'YXZ'); o.scale.set(Math.max(1e-4, s * .5), Math.max(1e-4, s * q.h * (.62 + .16 * Math.sin(t * q.w * 1.3 + q.a) + .08 * Math.sin(t * q.w * 2.7 + q.a * 2))), 1); o.updateMatrix(); m.setMatrixAt(i, o.matrix); }); m.instanceMatrix.needsUpdate = true; }
    lampes.forEach((l, i) => { l.intensity = lumiere * foyers[i].taille * part(t, foyers[i].de, .3) * (.8 + .14 * Math.sin(t * 17 + i * 2) + .1 * Math.sin(t * 29 + i)); }); };
  return g;
}

/** Des éclats projetés d'un point à l'instant `de` : étincelles (`lueur`), gravier, poussière. Balistique, et chacun rebondit une fois au sol. */
export function eclats(n, {x = 0, y = 0, z = 0, de = 0, force = 4, gravite = 9, sol = -99, taille = .05, couleur = '#FFC76A', lueur = 3, vie = .8, graine = 2, vers = [0, 1, 0], ouvert = 1, plat = false} = {}) {
  const r = hasard(graine), m = new THREE.InstancedMesh(plat ? new THREE.PlaneGeometry(1, 1) : new THREE.BoxGeometry(1, 1, 1), new THREE.MeshStandardMaterial({color: couleur, emissive: couleur, emissiveIntensity: lueur, roughness: .9, side: THREE.DoubleSide}), n); m.frustumCulled = false; m.castShadow = !lueur;
  const f = Array.from({length: n}, () => { const a = r() * 6.283, b = Math.sqrt(r()) * ouvert, v = force * (.35 + .9 * r()); return {vx: v * (vers[0] + b * Math.cos(a)), vy: v * (vers[1] + b * Math.sin(a) * .8), vz: v * (vers[2] + (r() - .5) * ouvert), e: taille * (.5 + r()), l: vie * (.5 + .7 * r()), w: (r() - .5) * 20}; }), o = new THREE.Object3D(), d = new THREE.Vector3();
  m.maj = (t) => { f.forEach((p, i) => { const u = t - de; if (u <= 0 || u > p.l) { o.scale.setScalar(1e-5); o.position.set(x, y, z); } else { let h = y + p.vy * u - gravite * u * u / 2; if (h < sol) h = sol + Math.abs(h - sol) * .22; o.position.set(x + p.vx * u, h, z + p.vz * u); d.set(p.vx, p.vy - gravite * u, 0); o.rotation.set(lueur ? 0 : p.w * u, lueur ? 0 : p.w * u * .7, lueur ? Math.atan2(d.y, d.x) : p.w * u); const k = p.e * (1 - entree(u / p.l)); lueur ? o.scale.set(k * (1.5 + d.length() * .35), k * .55, k * .55) : o.scale.setScalar(k); }
      o.updateMatrix(); m.setMatrixAt(i, o.matrix); }); m.instanceMatrix.needsUpdate = true; };
  return m;
}

/** La poussière dans un rayon de lumière : des grains lents, toujours là. */
export function poussiere(n, {l = 8, h = 10, p = 6, x = 0, y = 0, z = 0, graine = 8, taille = .025, couleur = '#FFE9BE', lueur = .9, camera = null} = {}) {
  const r = hasard(graine), m = new THREE.InstancedMesh(new THREE.CircleGeometry(.5, 8), new THREE.MeshStandardMaterial({color: couleur, emissive: couleur, emissiveIntensity: lueur, side: THREE.DoubleSide}), n); m.frustumCulled = false;
  const f = Array.from({length: n}, () => [r(), r(), r(), r() * 6.3, .4 + r(), .5 + r()]), o = new THREE.Object3D();
  m.maj = (t) => { f.forEach(([a, b, c, q, w, e], i) => { o.position.set(x + (a - .5) * l + .25 * Math.sin(t * w + q), y + (((b - t * .018 * w) % 1 + 1) % 1 - .5) * h, z + (c - .5) * p + .2 * Math.cos(t * w * .8 + q)); o.scale.setScalar(taille * e * (camera ? Math.min(1, Math.max(1e-3, camera.position.distanceTo(o.position) - 2.5) / 3) : 1)); o.updateMatrix(); m.setMatrixAt(i, o.matrix); }); m.instanceMatrix.needsUpdate = true; };
  return m;
}

/** Un rayon de lumière : un voile additif, plus dense près de sa source. (x0, y0) → (x1, y1), large de l0 puis l1. */
export function rayon({x0 = 0, y0 = 8, x1 = 0, y1 = -3, l0 = .8, l1 = 3, z = 0, couleur = '#FFD48A', force = .5} = {}) {
  const geo = new THREE.BufferGeometry(), a = Math.atan2(y1 - y0, x1 - x0) + Math.PI / 2, c = Math.cos(a), s = Math.sin(a), n = 12, P = [], U = [], I = [];
  for (let i = 0; i <= n; i++) { const u = i / n, x = x0 + (x1 - x0) * u, y = y0 + (y1 - y0) * u, l = (l0 + (l1 - l0) * u) / 2; P.push(x - c * l, y - s * l, z, x + c * l, y + s * l, z); U.push(0, u, 1, u); if (i < n) { const k = i * 2; I.push(k, k + 2, k + 1, k + 1, k + 2, k + 3); } }
  geo.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); geo.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2)); geo.setIndex(I);
  const u = {force: {value: force}, temps: {value: 0}, teinte: {value: new THREE.Color(couleur)}};
  const m = new THREE.Mesh(geo, new THREE.ShaderMaterial({uniforms: u, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, vertexShader: 'varying vec2 v; void main(){ v = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
    fragmentShader: 'uniform float force, temps; uniform vec3 teinte; varying vec2 v; void main(){ float b = smoothstep(0., .32, v.x) * smoothstep(1., .68, v.x); float s = .78 + .14 * sin(v.x * 21. + temps * .5) + .08 * sin(v.x * 47. - temps * .8); gl_FragColor = vec4(teinte * force * b * s * (1. - .72 * v.y) * smoothstep(0., .04, v.y), 1.); }'}));
  m.frustumCulled = false; m.u = u; m.maj = (t) => { u.temps.value = t; }; return m;
}

/** Donne un corps à une découpe : elle se penche depuis les pieds (`pose.penche`), avance l'épaule, respire. À appeler une fois ; puis `corps.maj({penche, avance, souffle})`. */
export function corps(d, {nx = 14, ny = 22} = {}) {
  const geo = new THREE.PlaneGeometry(d.l, d.h, nx, ny); geo.translate(0, d.h / 2, 0); const base = geo.attributes.position.array.slice(); d.children.forEach((c) => { if (c.isMesh) c.geometry = geo; });
  d.pose = ({penche = 0, avance = 0, souffle = 0, plie = 0}) => { const p = geo.attributes.position; for (let i = 0; i < p.count; i++) { const x = base[i * 3], y = base[i * 3 + 1], v = y / d.h, k = v * v; p.setXYZ(i, x + penche * d.h * k + avance * Math.sin(v * Math.PI * .5) + .006 * souffle * d.h * Math.sin(v * 9), y * (1 - plie * .12 * v) - Math.abs(penche) * d.h * k * v * .28 + souffle * .008 * d.h * v, base[i * 3 + 2]); } p.needsUpdate = true; geo.computeVertexNormals(); };
  return d;
}
export {doux, part, sortie, entree, rebond, borne, hasard};

/** L'air d'un lieu en une ligne : le soleil, le ciel, le sol, le développement. */
export function lumiere(kit, {vers = [-6, 9, 9], soleil = ['#FFE2BC', 3.6], ciel = ['#C6D2EC', .8], sol = ['#AAB6CE', '#6E5238', .34], halo = .26, vignette = .46, chaud = .6, expo = .92, ouverture = .1, large = 10, fond = null} = {}) {
  kit.versSoleil.set(...vers); kit.douceur = .7; kit.rayon = large; kit.distance = 45; kit.ouverture = ouverture; for (const l of [kit.soleil, kit.ciel]) { l.shadow.normalBias = .014; l.shadow.bias = -.0009; }
  kit.soleil.color.set(soleil[0]); kit.soleil.intensity = soleil[1]; kit.ciel.color.set(ciel[0]); kit.ciel.intensity = ciel[1]; kit.ambiance.color.set(sol[0]); kit.ambiance.groundColor.set(sol[1]); kit.ambiance.intensity = sol[2];
  const d = kit.developpe; Object.assign(d.vignette, {value: vignette}); d.halo.value = halo; d.grain.value = .03; d.chaud.value = chaud; d.exposition.value = expo; if (fond) kit.scene.background = new THREE.Color(fond);
}
export const toile = (l, h, peindre) => canevas(l, h, peindre);
/** Un grand fond peint (ciel, mur), sans ombre ni lumière : il se voit tel quel. */
export function fondPeint(l, h, peindre, {z = -12, x = 0, y = 0, W = 1024} = {}) { const m = new THREE.Mesh(new THREE.PlaneGeometry(l, h), new THREE.MeshBasicMaterial({map: canevas(W, Math.round(W * h / l), peindre), fog: false})); m.position.set(x, y, z); return m; }

/** Une feuille qui se roule depuis son coin, comme une page qu'on arrache. `rouler(0..1)` ; le centre est à l'origine. */
export function page(l, h, texture, {verso = '#E9DCC0', n = 56, angle = .95, r = .3} = {}) {
  const geo = new THREE.PlaneGeometry(l, h, n, n), base = geo.attributes.position.array.slice(), g = new THREE.Group(), dx = -Math.cos(angle), dy = Math.sin(angle), D = Math.abs(dx) * l / 2 + Math.abs(dy) * h / 2;
  const a = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({map: texture, roughness: .92})), b = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({color: verso, roughness: .95, side: THREE.BackSide})); for (const m of [a, b]) { m.castShadow = m.receiveShadow = true; g.add(m); } a.material.shadowSide = THREE.DoubleSide;
  g.rouler = (p, onde = 0) => { const s = -D + p * (2 * D + .2), q = geo.attributes.position; for (let i = 0; i < q.count; i++) { const x = base[i * 3], y = base[i * 3 + 1], d = x * dx + y * dy, u = s - d; let z = onde * Math.sin(x * 2.1 + y * 1.3 + onde * 9) * .5, e = d;
    if (u > 0 && p > 0) { const w = u / r; if (w < Math.PI) { e = s - r * Math.sin(w); z += r * (1 - Math.cos(w)); } else { e = s + u - Math.PI * r; z += 2 * r; } } q.setXYZ(i, x + (e - d) * dx, y + (e - d) * dy, z); } q.needsUpdate = true; geo.computeVertexNormals(); };
  return g;
}

/** Une bannière d'étoffe qui se déroule d'une hampe : `maj(t, p)`, p de 0 (roulée) à 1. Le haut est à l'origine. */
export function banniere(l, h, peindre, {ppu = 220, hampe = '#8A5A2B', vent = 1} = {}) {
  const t = canevas(Math.round(l * ppu), Math.round(h * ppu), peindre), geo = new THREE.PlaneGeometry(l, h, 24, 36).translate(0, -h / 2, 0), base = geo.attributes.position.array.slice(), g = new THREE.Group();
  const m = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({map: t, side: THREE.DoubleSide, roughness: .85, alphaTest: .5})), bois = new THREE.MeshStandardMaterial({color: hampe, roughness: .5}), cyl = (r, L) => { const c = new THREE.Mesh(new THREE.CylinderGeometry(r, r, L, 20).rotateZ(Math.PI / 2), bois); c.castShadow = c.receiveShadow = true; g.add(c); return c; };
  m.castShadow = m.receiveShadow = true; g.add(m); cyl(l * .022, l * 1.14); const rouleau = new THREE.Mesh(new THREE.CylinderGeometry(1, 1, l, 28).rotateZ(Math.PI / 2), new THREE.MeshStandardMaterial({color: '#8E1016', roughness: .9})); rouleau.castShadow = true; g.add(rouleau);
  g.maj = (temps, p) => { const q = geo.attributes.position, L = h * p; for (let i = 0; i < q.count; i++) { const x = base[i * 3], y = Math.max(base[i * 3 + 1], -L), v = -y / h; q.setXYZ(i, x, y, .06 * vent * v * l * (Math.sin(x * 2.4 / l + temps * 2.6 + v * 3) + .5 * Math.sin(v * 7 - temps * 3.4)) + .05); } q.needsUpdate = true; geo.computeVertexNormals(); const r = Math.sqrt(Math.max(0, 1 - p)) * h * .055 + .001; rouleau.scale.set(1, r, r); rouleau.position.set(0, -L, r + .04); rouleau.visible = p < .985; };
  return g;
}
/** L'étoffe rouge brodée d'or, un ou deux mots : la même partout. */
export const etoffe = (lignes, {fond = '#A8141A', encre = '#FFF3D8', or = '#F2C25B', queue = .1} = {}) => (x, W, H) => {
  const b = H * (1 - queue); x.fillStyle = fond; x.beginPath(); x.moveTo(0, 0); x.lineTo(W, 0); x.lineTo(W, H); x.lineTo(W / 2, b); x.lineTo(0, H); x.closePath(); x.fill(); x.save(); x.clip();
  x.lineWidth = Math.max(1.5, W * .004); for (let i = 0; i < 80; i++) { x.strokeStyle = i % 2 ? 'rgba(40,0,4,.22)' : 'rgba(255,190,150,.08)'; x.beginPath(); x.moveTo(W * i / 80, 0); x.lineTo(W * i / 80, H); x.stroke(); }
  x.strokeStyle = or; x.lineWidth = Math.max(3, W * .016); x.strokeRect(W * .055, H * .03 + W * .02, W * .89, b * .9 - W * .03); x.restore(); x.fillStyle = encre; x.textAlign = 'center'; x.textBaseline = 'middle';
  const tot = lignes.reduce((a, q) => a + (q[1] || 1), 0); let y = b * .5 - 0; const T = lignes.map(([s, e = 1]) => { let t = b * .62 * e / tot; x.font = `400 ${t}px "Abril Fatface"`; const m = x.measureText(s).width; if (m > W * .78) t *= W * .78 / m; return [s, t]; }), hT = T.reduce((a, [, t]) => a + t * 1.12, 0); y -= hT / 2; for (const [s, t] of T) { x.font = `400 ${t}px "Abril Fatface"`; x.fillText(s, W / 2, y + t * .58); y += t * 1.12; } };

/** Un feu d'artifice : chaque bouquet {x, y, z, de, r, couleur} s'ouvre, retombe et s'éteint ; il éclaire vraiment la scène. */
export function artifice(bouquets, {n = 90, graine = 5, taille = .05} = {}) {
  const r = hasard(graine), g = new THREE.Group(), o = new THREE.Object3D(), L = bouquets.map((b) => { const m = new THREE.InstancedMesh(new THREE.BoxGeometry(1, 1, 1), new THREE.MeshBasicMaterial({color: new THREE.Color(b.couleur).multiplyScalar(b.force || 1.9)}), n); m.frustumCulled = false; g.add(m); const l = new THREE.PointLight(b.couleur, 0, 30, 1.1); l.position.set(b.x, b.y, b.z + 1.5); g.add(l);
    return {b, m, l, f: Array.from({length: n}, () => { const a = r() * 6.283, c = 2 * r() - 1, s = Math.sqrt(1 - c * c); return [s * Math.cos(a), c, s * Math.sin(a) * .5, .78 + .3 * r(), .8 + .5 * r()]; })}; });
  g.maj = (t) => { for (const {b, m, l, f} of L) { const u = t - b.de; l.intensity = u < 0 ? 0 : 60 * b.r * Math.exp(-4.5 * u) * Math.min(1, u * 30); f.forEach(([x, y, z, e, vie], i) => { const v = u / (vie * (b.vie || 1.3)); if (v <= 0 || v >= 1) o.scale.setScalar(1e-5); else { const k = b.r * e * (1 - Math.exp(-4.2 * u)), vy = 4.2 * y * Math.exp(-4.2 * u) * b.r - .9 * u, vx = 4.2 * x * Math.exp(-4.2 * u) * b.r; o.position.set(b.x + x * k, b.y + y * k - .45 * u * u, b.z + z * k); o.rotation.set(0, 0, Math.atan2(vy, vx)); const q = taille * (1 - v * v) * (v > .55 ? .55 + .45 * Math.sin(i * 7 + t * 40) : 1); o.scale.set(q * (1 + Math.hypot(vx, vy) * 1.6), q, q); } o.updateMatrix(); m.setMatrixAt(i, o.matrix); }); m.instanceMatrix.needsUpdate = true; } };
  return g;
}

/** Des papiers qui tombent en tournant (confettis, pétales, cendres). `de` : l'instant où ils arrivent du haut. */
export function confettis(n, {l = 8, h = 14, p = 5, x = 0, y = 0, z = 0, de = -99, couleurs = ['#C4161C', '#F2C25B', '#FBF4E6', '#2F6DB5'], taille = .11, vitesse = 1.7, graine = 13, rond = false, vent = 0} = {}) {
  const r = hasard(graine), m = new THREE.InstancedMesh(rond ? new THREE.CircleGeometry(.5, 9).scale(1, .72, 1) : new THREE.PlaneGeometry(1, .62), new THREE.MeshStandardMaterial({side: THREE.DoubleSide, roughness: .8, emissive: '#fff', emissiveIntensity: .05}), n), o = new THREE.Object3D(), c = new THREE.Color(); m.frustumCulled = false; m.castShadow = true;
  const f = Array.from({length: n}, (_, i) => { m.setColorAt(i, c.set(couleurs[i % couleurs.length])); return [r(), r(), r(), r() * 6.3, 1 + 2.4 * r(), .7 + .7 * r(), .6 + .8 * r()]; });
  m.maj = (t) => { f.forEach(([a, b, d, q, w, v, e], i) => { const u = t - de, chute = vitesse * v * u, y0 = de < -50 ? b * h : h + b * h, k = y0 - chute; let yy = de < -50 ? ((k % h) + h) % h : k; o.position.set(x + (a - .5) * l + .3 * Math.sin(w * t + q) + vent * u, y - h / 2 + yy, z + (d - .5) * p); o.rotation.set(w * 1.7 * t + q, w * t, q); o.scale.setScalar(u < 0 || yy < 0 ? 1e-5 : taille * e); o.updateMatrix(); m.setMatrixAt(i, o.matrix); }); m.instanceMatrix.needsUpdate = true; };
  return m;
}

/** Le castor cube, dans une de ses poses animées. Le pied est à l'origine ; `maj(t)` choisit la vue. */
export async function castor(pose = 'happy', h = 4.8) {
  const dec = new ImageDecoder({type: 'image/webp', data: await (await fetch(`/scenes/castor/${pose}.webp`)).arrayBuffer()}); await dec.tracks.ready; const vues = [];
  for (let i = 0; i < dec.tracks.selectedTrack.frameCount; i++) { const {image} = await dec.decode({frameIndex: i}); vues.push(canevas(480, 480, (x) => x.drawImage(image, 0, 0))); image.close(); }
  const mat = new THREE.MeshStandardMaterial({map: vues[0], transparent: true, alphaTest: .35, roughness: .8, emissive: '#ffffff', emissiveMap: vues[0], emissiveIntensity: .24}), m = new THREE.Mesh(new THREE.PlaneGeometry(h, h).translate(0, h / 2, 0), mat); m.castShadow = true;
  m.maj = (t) => { mat.map = mat.emissiveMap = vues[Math.floor(Math.round(Math.max(0, t) * 30) / 30 * 25) % vues.length]; }; return m;
}

/** Un brasero de bronze sur pied : la vasque est à `h` au dessus du sol ; le feu se pose dedans. */
export function brasero(x, y, z, h = 1.2, e = 1) { const g = new THREE.Group(), m = new THREE.MeshStandardMaterial({color: '#8A5A2B', metalness: .6, roughness: .4}), a = (geo, dy) => { const o = new THREE.Mesh(geo, m); o.position.y = dy; o.castShadow = o.receiveShadow = true; g.add(o); }; a(new THREE.CylinderGeometry(.44 * e, .18 * e, .34 * e, 26), h - .17 * e); a(new THREE.CylinderGeometry(.06 * e, .1 * e, h - .3 * e, 14), (h - .3 * e) / 2); a(new THREE.CylinderGeometry(.3 * e, .36 * e, .1, 24), .05); g.position.set(x, y, z); return g; }

/** Un mur peint à la pompéienne : panneaux rouge cinabre bordés d'or, frise de rinceaux, soubassement noir. */
export function fresque(l, h, {z = 0, y = 0, sol = .3} = {}) {
  const m = new THREE.Mesh(new THREE.PlaneGeometry(l, h), new THREE.MeshStandardMaterial({roughness: .92, map: toile(Math.round(l * 110), Math.round(h * 110), (x, W, H) => {
    const r = hasard(31), n = Math.round(l / 3.4), w = W / n, bas = H * (1 - sol); x.fillStyle = '#8E1D16'; x.fillRect(0, 0, W, H); x.fillStyle = '#1E1512'; x.fillRect(0, bas, W, H - bas); x.fillStyle = '#C9902F'; x.fillRect(0, bas - 10, W, 12); x.fillRect(0, H * .16, W, 9); x.fillStyle = '#22342F'; x.fillRect(0, 0, W, H * .16);
    x.lineCap = 'round'; for (let i = 0; i < n * 4; i++) { const a = (i + .5) * w / 4, s = i % 2 ? 1 : -1, b = H * .09; x.strokeStyle = '#D9A441'; x.lineWidth = 6; x.beginPath(); x.arc(a, b, w * .085, 0, Math.PI * 1.6 * s, s < 0); x.stroke(); x.fillStyle = '#C64B2C'; x.beginPath(); x.arc(a, b, 11, 0, 7); x.fill(); }
    for (let i = 0; i < n; i++) { const a = i * w; x.strokeStyle = '#E3B04C'; x.lineWidth = 7; x.strokeRect(a + w * .1, H * .2, w * .8, bas - H * .25); x.lineWidth = 2.5; x.strokeRect(a + w * .145, H * .2 + w * .045, w * .71, bas - H * .25 - w * .09); x.fillStyle = '#132320'; x.fillRect(a - w * .035, H * .17, w * .07, bas - H * .18); x.strokeStyle = '#D9A441'; x.lineWidth = 3; for (let k = 0; k < 16; k++) { const v = H * .2 + (bas - H * .25) * k / 16; for (const s of [-1, 1]) { x.beginPath(); x.moveTo(a, v + 22); x.quadraticCurveTo(a + s * 15, v + 14, a + s * 18, v - 6); x.stroke(); } } x.strokeStyle = 'rgba(227,176,76,.55)'; x.strokeRect(a + w * .14, bas + (H - bas) * .16, w * .72, (H - bas) * .6); }
    for (let i = 0; i < 5200; i++) { x.fillStyle = r() > .5 ? `rgba(255,214,170,${.02 + .05 * r()})` : `rgba(20,4,2,${.03 + .07 * r()})`; const e = 2 + 26 * r() * r(); x.fillRect(r() * W, r() * H, e, e * (.4 + r())); } x.strokeStyle = 'rgba(25,8,4,.4)'; for (let i = 0; i < 16; i++) { let a = r() * W, b = r() * H; x.lineWidth = 1 + 1.6 * r(); x.beginPath(); x.moveTo(a, b); for (let k = 0; k < 9; k++) x.lineTo(a += (r() - .5) * 70, b += r() * 46); x.stroke(); } })}));
  m.position.set(0, y, z); m.receiveShadow = true; return m;
}
