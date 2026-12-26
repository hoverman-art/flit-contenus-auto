// La preuve : la vraie couverture de Puck, Noël 1896. `o.detail` : le deuxième plan, le personnage se soulève et trois étiquettes le montrent.
import * as T from '/scenes/theatre.js';
export async function creer(kit, o, M) {
  const {scene, THREE} = kit, pose = (g, x, y, z) => { g.position.set(x, y, z); scene.add(g); return g; }, H = o.detail ? 6.6 : 5.5;
  await T.boite(kit, {lune: o.detail ? null : {x: -.6, y: 1.4, r: 3.6}});
  const g = T.groupe(); scene.add(g); g.position.set(0, o.detail ? .15 : .75, 0);
  const c = await T.decoupe('c1896', {h: H, ancre: .5, encre: true, gris: 1, epaisseur: .12}); g.add(c);
  const at = (u, v, z) => new THREE.Vector3((u - .5) * c.l, (.5 - v) * H, z);
  for (const [x, z, h, s] of [[-3.5, -3.6, 6.4, 1], [3.4, -4, 7.2, 2], [-3.2, 2.2, 3.8, 5], [3.3, 2.5, 4.2, 6]]) pose(T.sapin(h, s, z > 0 ? {ton: '#2F2C2B'} : {}), x, z > 0 ? -5.9 : -5, z);
  pose(T.neige(12, 2.3, 17), 0, -5.7, -1.8); pose(T.neige(11, 1.4, 18), 0, -5.6, 1.5);
  const f = T.flocons(100, {graine: 14}); scene.add(f);
  if (!o.detail) {
    const an = o.annee ?? 2.6, e = T.etiquette('Noël 1896', {h: .8, couleur: T.ROUGE}); pose(e, .95, 3.98, .6);
    return {passe: T.cielDeSalle(kit), maj(t) {
      f.maj(t); const q = T.tombe(t, 0, 9, .5); g.position.y = .75 + q.y; g.rotation.z = q.r * .8; g.rotation.y = .16 * Math.sin(t * .9 - .7);
      c.u.avance.value = M.sortie(M.part(t, an - .35, 1.3)); c.u.reste.value = M.doux(M.part(t, an + .15, 1.0));
      const p = M.part(t, an, .3); e.visible = p > 0; e.scale.setScalar(M.rebond(p)); e.rotation.z = -.05 + .02 * Math.sin(t * 2);
      T.appareil(kit, {x: 0, y: .1, vue: 10.2 - .2 * t, dx: 1.5 - .6 * t, dy: .3, net: .1});
    }};
  }
  c.u.reste.value = 1; c.u.avance.value = 1; c.feuille.material.color.set('#8F8A84');
  const n = await T.decoupe('p1896', {h: H, ancre: .5, gris: 0, epaisseur: .1}); g.add(n);
  const Q = o.quand || [.2, 1.1, 2.0], P = [['manteau rouge', .40, .43, .28, -.62], ['fourrure blanche', .235, .192, .08, 2.72], ['grosse ceinture', .262, .318, -1.05, -.95]].map(([t, u, v, ex, ey], i) => {
    const e = T.etiquette(t, {h: .45, couleur: i ? T.NOIR : T.ROUGE}), a = at(u, v, .62), b = new THREE.Vector3(ex, ey, .8); e.position.set(ex, ey, 1.05);  // le fil s'arrête DERRIÈRE l'étiquette, jamais sur ses lettres
    const trait = new THREE.Mesh(new THREE.CylinderGeometry(.022, .022, 1, 8).translate(0, .5, 0), new THREE.MeshStandardMaterial({color: T.PAPIER, roughness: .9})); trait.castShadow = true; trait.position.copy(a); trait.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), b.clone().sub(a).normalize());
    const pt = new THREE.Mesh(new THREE.SphereGeometry(.09, 20, 16), new THREE.MeshStandardMaterial({color: T.ROUGE, roughness: .3})); pt.position.copy(a); pt.castShadow = true;
    g.add(e, trait, pt); return {e, trait, pt, q: Q[i], long: b.clone().sub(a).length(), cible: a}; });
  return {passe: T.cielDeSalle(kit), maj(t) {
    f.maj(t + 4); const l = M.doux(M.part(t, 0, .7)); n.position.z = .16 + .4 * l; n.scale.setScalar(1 + .012 * l); g.rotation.y = -.1 + .07 * t; n.rotation.z = .006 * Math.sin(t * 2);
    P.forEach(({e, trait, pt, q, long}, i) => { const a = M.part(t, q - .1, .16), b = M.part(t, q, .3); pt.visible = a > 0; pt.scale.setScalar(Math.max(.01, M.rebond(a))); trait.visible = a > .2; trait.scale.y = Math.max(.01, long * M.sortie(M.part(t, q - .04, .2))); e.visible = b > 0; e.scale.setScalar(Math.max(.01, M.rebond(b))); e.rotation.z = (i - 1) * .04 + .015 * Math.sin(t * 2.4 + i); });
    T.appareil(kit, {x: M.mele(-.5, -.35, M.part(t, 0, 4)), y: M.mele(.25, .0, M.doux(M.part(t, 0, 3.4))), vue: 8.0 - .16 * t, dx: -.9 + .5 * t, dy: .25, net: .4});
  }};
}
