// « La ville en fête » : l'aube derrière un monument, des collines en papier, une foule qui se lève, une troupe qui passe au premier plan, et une bannière
// qui se déroule sur le mot attendu. Réglages : monument {image, h}, foule, passants, banniere {lignes, quand, l, h, y}, ciel [haut, bas], petales, appareil.
import * as THREE from 'three';
import {decoupe, peinte, appareil, cielDeSalle} from '/scenes/theatre.js';
import {trajet, amorti, secousse, lumiere, fondPeint, banniere, etoffe, confettis, corps, poussiere, rayon, part, sortie, rebond, doux, borne, hasard} from '/scenes/vivant.js';

/** Une colline de papier hachurée à la plume. */
export function colline(l, h, graine, couleur, {creux = .4, sillons = 0, fleurs = null} = {}) {
  const r = hasard(graine), a = r() * 6, b = r() * 6;
  return peinte(l, h, (x, W, H) => { const f = (u) => H * creux * (.5 + .34 * Math.sin(u * 4.3 + a) + .14 * Math.sin(u * 9.7 + b)); x.beginPath(); x.moveTo(0, H); for (let i = 0; i <= 90; i++) x.lineTo(W * i / 90, f(i / 90)); x.lineTo(W, H); x.closePath(); x.fillStyle = couleur; x.fill(); x.save(); x.clip();
    const g = x.createLinearGradient(0, 0, 0, H); g.addColorStop(0, 'rgba(255,240,200,.22)'); g.addColorStop(1, 'rgba(30,20,20,.42)'); x.fillStyle = g; x.fillRect(0, 0, W, H); x.lineWidth = Math.max(1, W * .0014);
    for (let i = 0; i < 420; i++) { const u = r(), y = f(u) + (H - f(u)) * Math.pow(r(), 1.5); x.strokeStyle = r() > .4 ? 'rgba(28,20,12,.34)' : 'rgba(255,244,214,.28)'; x.beginPath(); x.moveTo(W * u, y); x.quadraticCurveTo(W * (u + .012), y - H * .02, W * (u + .026), y + H * .006); x.stroke(); }
    if (sillons) for (let i = 0; i < sillons; i++) { x.strokeStyle = 'rgba(44,22,8,.5)'; x.lineWidth = W * .004; x.beginPath(); x.moveTo(W * (i / sillons), H); x.quadraticCurveTo(W * (.35 + .3 * i / sillons), H * .7, W * (.42 + .16 * i / sillons), H * creux * .7); x.stroke(); }
    if (fleurs) for (let i = 0; i < 260; i++) { x.fillStyle = fleurs[i % fleurs.length]; const u = r(), y = f(u) + (H - f(u)) * r(); x.beginPath(); x.arc(W * u, y, W * (.002 + .003 * r()), 0, 7); x.fill(); }
    x.restore(); x.lineWidth = W * .004; x.strokeStyle = 'rgba(24,16,10,.75)'; x.beginPath(); for (let i = 0; i <= 90; i++) x[i ? 'lineTo' : 'moveTo'](W * i / 90, f(i / 90) + 2); x.stroke(); }, {ancre: 0, epaisseur: .1, ppu: Math.min(150, 1800 / l)});
}

export async function creer(kit, o) {
  const {scene} = kit, id = o.id, [haut, bas] = o.ciel || ['#4E86B8', '#FFD9A0'], B = o.banniere, tb = B.quand;
  lumiere(kit, {vers: [5.5, 7.5, 8], soleil: ['#FFDDA8', 4.0], ciel: ['#BFD6FF', .85], halo: .32, vignette: .4, chaud: .6, expo: .92, large: 11});
  scene.add(fondPeint(34, 30, (x, W, H) => { const g = x.createLinearGradient(0, 0, 0, H); g.addColorStop(0, haut); g.addColorStop(.62, bas); g.addColorStop(1, bas); x.fillStyle = g; x.fillRect(0, 0, W, H); const r = hasard(8); for (let i = 0; i < 260; i++) { const y = H * r(); x.strokeStyle = 'rgba(40,40,70,.12)'; x.lineWidth = 1; x.beginPath(); x.moveTo(W * r(), y); x.lineTo(W * r(), y + 2); x.stroke(); } }, {z: -13, y: 3}));
  const astre = new THREE.Group(); astre.position.set(-.3, -4, -11); scene.add(astre); const disque = new THREE.Mesh(new THREE.CircleGeometry(2.7, 64), new THREE.MeshBasicMaterial({color: '#FFE7AE'})); astre.add(disque);
  const rais = Array.from({length: 18}, (_, i) => { const s = new THREE.Shape(); s.moveTo(-.12, 2.9); s.lineTo(.12, 2.9); s.lineTo(1.1, 15); s.lineTo(-1.1, 15); const m = new THREE.Mesh(new THREE.ShapeGeometry(s), new THREE.MeshBasicMaterial({color: '#FFE3A6', transparent: true, opacity: .26, depthWrite: false})); m.rotation.z = i / 18 * 6.283; m.position.z = -.1; astre.add(m); return m; });
  for (const [l, h, g, c, y, z, x] of [[26, 7, 3, '#8FA7A0', -2.6, -9.4, 0], [24, 6.4, 9, '#8B9A5E', -3.6, -7.6, 1], [22, 6, 5, '#A8964E', -4.7, -5.6, -1]]) { const m = colline(l, h, g, c); m.position.set(x, y, z); scene.add(m); }
  const M = await decoupe(`${id}/${o.monument.image}`, {h: o.monument.h || 5.6, gris: 0, epaisseur: .18}); M.position.set(o.monument.x || 0, -1.3, -3.6); scene.add(M);
  const sol = colline(22, 7.4, 21, '#C39A5C', {creux: .1}); sol.position.set(0, -8.4, -3.2); scene.add(sol); const sol2 = colline(20, 7, 33, '#A97C42', {creux: .12}); sol2.position.set(0, -9.6, .6); scene.add(sol2);
  const F = []; for (const [x, y, z, h, mir, k] of [[-2.3, -2.5, -1.9, 2.15, 0, 0], [2.5, -2.6, -1.6, 2.2, 1, 1], [-1.9, -3.9, .9, 2.5, 1, 2], [2.0, -4.0, 1.3, 2.55, 0, 3]]) { const d = corps(await decoupe(`${id}/${o.foule}`, {h, gris: 0, epaisseur: .05})); if (mir) d.scale.x = -1; d.position.set(x, y, z); scene.add(d); F.push({d, y, k, z}); }
  const P = []; if (o.passants) for (const [x, k] of [[-2.2, 0], [2.6, 1], [7.4, 2]]) { const d = corps(await decoupe(`${id}/${o.passants}`, {h: 3.7, gris: 0, epaisseur: .05, teinte: '#A58A78'})); d.position.set(x, -7.2, 4.6); scene.add(d); P.push({d, x, k}); }
  const V = banniere(B.l || 3.1, B.h || 3.4, etoffe(B.lignes), {}); V.position.set(B.x || 0, B.y ?? 4.4, -1.2); scene.add(V); const or = new THREE.MeshStandardMaterial({color: '#D9A94A', metalness: .6, roughness: .35}); for (const s of [-1, 1]) { const c = new THREE.Mesh(new THREE.CylinderGeometry(.075, .09, 11, 16), or); c.position.set((B.x || 0) + s * ((B.l || 3.1) * .57), (B.y ?? 4.4) - 5.3, -1.25); c.castShadow = true; scene.add(c); const b = new THREE.Mesh(new THREE.SphereGeometry(.17, 20, 14), or); b.position.set((B.x || 0) + s * ((B.l || 3.1) * .57), (B.y ?? 4.4) + .3, -1.25); scene.add(b); }
  const C = confettis(120, {l: 9, h: 14, p: 6, z: .5, couleurs: ['#F6C6CF', '#FFF1EC', '#F2A7B5', '#FFFFFF'], taille: .13, vitesse: .8, rond: true, vent: .15}), po = poussiere(80, {l: 9, h: 12, p: 6}), ray = rayon({x0: 4.2, y0: 9, x1: -1.6, y1: -4, l0: 1.2, l1: 5, z: -.6, force: .26}); scene.add(C, po, ray);
  const J = trajet(o.appareil);
  return {passe: cielDeSalle(kit), maj(t) {
    const c = J(t), s = secousse(t, tb + .42, .05, 30); appareil(kit, {x: c.x, y: c.y + s, net: c.z ?? -1, vue: c.vue, dx: c.dx, dy: c.dy, roule: c.r || 0, focale: 30}); kit.cible.set(0, -1, -1);
    astre.position.y = -3.4 + 6.4 * doux(borne((t + .3) / ((o.duree || 2.4) + .3))); rais.forEach((m, i) => { m.rotation.z = i / 18 * 6.283 + t * .12; m.material.opacity = .2 + .08 * Math.sin(t * 2 + i); });
    const j = rebond(part(t, tb - .05, .55)); V.maj(t, .03 + .97 * j); V.rotation.z = .02 * secousse(t, tb + .4, 1, 9); C.maj(t); po.maj(t); ray.maj(t);
    F.forEach(({d, y, k}) => { const fete = doux(part(t, tb - .1 + k * .05, .3)); d.position.y = y + .22 * fete * Math.abs(Math.sin(t * 8.5 + k * 1.4)); d.pose({penche: .02 * Math.sin(t * 3 + k * 2), souffle: Math.sin(t * 6 + k)}); });
    P.forEach(({d, x, k}) => { d.position.x = x - 2.1 * t; d.position.y = -7.2 + .1 * Math.abs(Math.sin(t * 8 + k)); d.scale.x = -1; d.pose({penche: .02, souffle: Math.sin(t * 8 + k)}); });
  }};
}
