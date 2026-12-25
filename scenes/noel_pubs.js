// Ce que la marque a vraiment fait : elle a montré ce costume. Des panneaux rouges s'allument l'un après l'autre dans la rue, de 1931 à 1964.
import * as T from '/scenes/theatre.js';
export async function creer(kit, o, M) {
  const {scene, THREE} = kit, montre = o.montre ?? 2, fin = o.trente ?? 4, pose = (g, x, y, z) => { g.position.set(x, y, z); scene.add(g); return g; };
  await T.boite(kit); kit.soleil.intensity = 2.2;
  pose(await T.decoupe('rue', {h: 13, epaisseur: 0, teinte: '#8F939E'}), 2.0, -5.6, -6);
  const P = [[-1.0, 1.0, .3, 1.0], [1.55, .2, -1.4, .92], [-1.9, 3.3, -3.0, .85], [1.0, 3.5, -3.8, .85]].map(([x, y, z, s], i) => {
    const a = T.affiche(3.1, 3.9, {epaisseur: .1}), b = T.bouteille(2.1); b.position.set(0, -1.45, .22); const bo = T.bonnet(.95); bo.position.set(.04, .62, .32); bo.rotation.z = .08; const g = T.groupe(a, b, bo), m = new THREE.MeshStandardMaterial({color: '#25211F', roughness: .8});
    for (const q of [-1, 1]) { const pied = new THREE.Mesh(new THREE.BoxGeometry(.12, 9, .12), m); pied.position.set(q * 1.1, -6.3, -.12); pied.castShadow = true; g.add(pied); }
    const l = new THREE.PointLight('#FFD9A0', 0, 7, 1.6); l.position.set(0, 2.5, 1.5); g.add(l); const bras = new THREE.Mesh(new THREE.CylinderGeometry(.16, .3, .2, 20), m); bras.position.set(0, 2.45, .95); g.add(bras);
    g.scale.setScalar(s); pose(g, x, y, z); return {g, a, b, bo, l, y, q: montre + i * .42}; });
  pose(T.neige(12, 2.2, 33), 0, -5.7, -1); pose(T.neige(11, 1.4, 34), 0, -5.6, 1.8); pose(T.sapin(4.6, 41, {ton: '#2F2C2B'}), 3.2, -5.9, 2.4); pose(T.sapin(4.0, 42, {ton: '#2F2C2B'}), -3.3, -5.9, 2.7);
  const ans = Array.from({length: 34}, (_, i) => { const e = T.etiquette(String(1931 + i), {h: 1.15, couleur: T.ROUGE, l: 2.7}); e.visible = false; return pose(e, 0, -.5, 1.9); });
  const pas = T.mot('pas inventé', {h: .47, epaisseur: .14}); pose(pas, -.98, .3, 1.3);
  const f = T.flocons(110, {graine: 31}); scene.add(f);
  return {passe: T.cielDeSalle(kit), maj(t) {
    f.maj(t); P.forEach(({g, a, b, bo, l, y, q}, i) => { const c = i ? M.part(t, q - .35, .45) : 1, w = M.part(t, i ? q : .15, .1), v = w * (t - q < .35 && i ? .55 + .45 * Math.sign(Math.sin(t * 60)) : 1); g.position.y = y - 11 * (1 - M.rebond(c)); l.intensity = 13 * v; for (const u of [a.u, b.u, bo.u]) { u.reste.value = i ? v : 1; } });
    const z = M.part(t, o.pas ?? .9, .2), w = Math.max(0, t - montre + .45); pas.visible = z > 0 && w < 1; pas.scale.setScalar(2 - M.entree(z)); pas.rotation.z = .1 - 1.2 * w; pas.position.y = .3 - 12 * w * w;
    const n = Math.round(33 * M.doux(M.part(t, montre, fin - montre))), k = M.part(t, montre - .1, .25); ans.forEach((e, i) => { e.visible = i === n && k > 0; }); ans[n].scale.setScalar(Math.max(.01, M.rebond(k))); ans[n].rotation.z = -.03 + (n < 33 ? .02 * Math.sin(n * 2.4) : 0);
    const r = M.doux(M.part(t, montre - .5, 1.2)); T.appareil(kit, {x: M.mele(-1.0, 0, r), y: M.mele(.75, .2, r), vue: M.mele(6.6, 10.6, r) - .12 * t, dx: M.mele(1.2, -1.1, t / 5.5), dy: .2, net: M.mele(.4, -.5, r)});
  }};
}
