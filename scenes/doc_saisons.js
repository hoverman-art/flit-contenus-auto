// « Les saisons d'un pays » : un vrai document s'ouvre comme une porte sur un pays en papier, vu de haut en bas ; à chaque lieu sa saison et sa bannière.
// L'appareil monte de lieu en lieu puis recule pour les montrer tous. Réglages : document (image), ouvre (instant), lieux [{image, h, x, y, z, texte, quand, saison}],
// appareil. Saisons : neige, labour, fleurs.
import * as THREE from 'three';
import {decoupe, appareil, cielDeSalle, flocons} from '/scenes/theatre.js';
import {colline} from '/scenes/doc_ville.js';
import {trajet, secousse, lumiere, fondPeint, banniere, etoffe, confettis, eclats, page, poussiere, part, sortie, entree, rebond, doux, borne, hasard} from '/scenes/vivant.js';

const SOLS = {neige: ['#E9EEF6', '#CFD9E8', {}], labour: ['#A9793F', '#8A9A4C', {sillons: 26}], fleurs: ['#7FA650', '#5F8F48', {fleurs: ['#FFF6F0', '#F6B6C4', '#F2D35B']}]};
export async function creer(kit, o) {
  const {scene} = kit, id = o.id;
  lumiere(kit, {vers: [-5, 9, 9], soleil: ['#FFE6BE', 3.9], ciel: ['#B9CCF5', .9], sol: ['#A9B8DC', '#5F6A3E', .36], halo: .28, vignette: .44, chaud: .5, expo: .93, large: 12});
  // le ciel des enluminures : outremer, étoiles d'or, un arc de cercles
  scene.add(fondPeint(38, 36, (x, W, H) => { const g = x.createLinearGradient(0, 0, 0, H); g.addColorStop(0, '#132B86'); g.addColorStop(.55, '#2F5FBE'); g.addColorStop(1, '#A9C9E8'); x.fillStyle = g; x.fillRect(0, 0, W, H); const r = hasard(15); x.fillStyle = '#F3CC6A'; for (let i = 0; i < 150; i++) { const a = W * r(), b = H * .66 * Math.pow(r(), .8), s = 2.2 + 3.4 * r(); x.beginPath(); for (let k = 0; k < 10; k++) { const q = k / 10 * 6.283, d = k % 2 ? s * .45 : s; x.lineTo(a + Math.cos(q) * d, b + Math.sin(q) * d); } x.fill(); } x.strokeStyle = 'rgba(243,204,106,.8)'; for (const [q, l] of [[.2, 5], [.225, 2], [.27, 2], [.29, 5]]) { x.lineWidth = l; x.beginPath(); x.arc(W / 2, H * .5, W * q, Math.PI, 0); x.stroke(); } }, {z: -16, y: 6, W: 1400}));
  const loin = colline(30, 9, 4, '#5B86A8', {creux: .5}); loin.position.set(0, .4, -12); scene.add(loin); const L = [];
  for (const [i, q] of o.lieux.entries()) { const [c1, c2, op] = SOLS[q.saison] || SOLS.fleurs, s = colline(17, 8, 12 + i * 7, c1, {creux: .16, ...op}); s.position.set(q.x * .6, q.y - 7.55, q.z - .5); scene.add(s); const s2 = colline(16, 6.6, 31 + i * 5, c2, {creux: .2, ...(op.fleurs ? op : {})}); s2.position.set(-q.x, q.y - 7.35, q.z + 1.0); scene.add(s2);
    const d = await decoupe(`${id}/${q.image}`, {h: q.h, gris: 0, epaisseur: .14}); d.position.set(q.x, q.y - .3, q.z + .05); scene.add(d); const l = q.bl || 2.3, b = banniere(l, l * .62, etoffe([[q.texte, 1]], {queue: .14}), {ppu: 300}), bx = q.x + (q.bx ?? 0), by = q.y + (q.by ?? q.h + .75); b.position.set(bx, by, q.z + .9); scene.add(b); const or = new THREE.MeshStandardMaterial({color: '#D9A94A', metalness: .6, roughness: .35}); for (const k of [-1, 1]) { const m = new THREE.Mesh(new THREE.CylinderGeometry(.045, .055, by - q.y + 1.2, 12), or); m.position.set(bx + k * l * .57, (by + q.y - 1.2) / 2, q.z + .88); m.castShadow = true; scene.add(m); }
    const e = eclats(34, {x: bx, y: by - .6, z: q.z + 1.1, de: q.quand + .12, force: 3, gravite: 5, taille: .04, couleur: '#FFD98A', lueur: 2.2, vie: .8, graine: 70 + i, vers: [0, .3, .4], ouvert: 1.3}); scene.add(e);
    const air = q.saison === 'neige' ? flocons(130, {l: 8, h: 8, z0: -1, z1: 4, vitesse: .9, taille: .1}) : confettis(q.saison === 'fleurs' ? 90 : 26, {l: 8, h: 7, p: 4, couleurs: q.saison === 'fleurs' ? ['#FBD3DC', '#FFFFFF', '#F4A9BA'] : ['#8A6A34', '#C49A4A'], taille: .12, vitesse: .7, rond: true, vent: .1, graine: 40 + i}), ga = new THREE.Group(); ga.add(air); ga.position.set(q.x * .4, q.y + 2, q.z + .8); scene.add(ga); L.push({q, d, b, e, air}); }
  const T = await new THREE.TextureLoader().loadAsync(`/scenes/episodes/${id}/${o.document}.webp`); T.colorSpace = THREE.SRGBColorSpace; T.anisotropy = 16; const ph = o.documentH || 9.2, pl = ph * T.image.width / T.image.height, D = page(pl, ph, T, {verso: '#EADDBF', r: .55, angle: .5}); const DG = new THREE.Group(); DG.add(D); const pz = o.documentZ ?? 6.5; DG.position.set(o.documentX || 0, o.documentY || 0, pz); scene.add(DG);
  const po = poussiere(70, {l: 9, h: 14, p: 6, y: 1}); scene.add(po); const J = trajet(o.appareil), to = o.ouvre;
  return {passe: cielDeSalle(kit), maj(t) {
    const c = J(t), s = L.reduce((a, {q}) => a + secousse(t, q.quand + .15, .04, 34), 0); appareil(kit, {x: c.x, y: c.y + s, net: c.z ?? 0, vue: c.vue, dx: c.dx, dy: c.dy, roule: c.r || 0, focale: 30}); kit.cible.set(c.x * .5, c.y, 0); po.maj(t);
    const p = part(t, to, .75), f = entree(part(t, to + .35, .6)); D.rouler(.92 * doux(p)); DG.position.x = (o.documentX || 0) - 8.5 * f; DG.position.y = (o.documentY || 0) + 2.5 * f; DG.rotation.y = -.5 * f; DG.visible = f < 1;
    for (const {q, d, b, e, air} of L) { const u = rebond(part(t, q.quand - .06, .42)); b.maj(t, .03 + .97 * u); b.rotation.z = .03 * secousse(t, q.quand + .3, 1, 9); d.rotation.x = 0; d.scale.set(1, 1 + .06 * secousse(t, q.quand, 1, 16), 1); e.maj(t); air.maj(t); } }};
}
