// L'idée reçue : une affiche rouge se déroule dans la rue ; après un silence, elle se déchire et le rouge s'en va.
import * as T from '/scenes/theatre.js';
export async function creer(kit, o, M) {
  const {scene} = kit, dechire = o.dechire ?? 1.7, pose = (g, x, y, z) => { g.position.set(x, y, z); scene.add(g); return g; };
  await T.boite(kit);
  pose(await T.decoupe('rue', {h: 12.4, epaisseur: 0, teinte: '#C9CBD2'}), 1.9, -5.6, -4.6);
  pose(T.neige(12, 2.1, 12), 0, -5.8, -1.6); pose(T.neige(11, 1.3, 31), .3, -5.7, 2.2);
  for (const [x, z, h, g] of [[-3.3, 1.9, 5.4, 5], [3.3, 2.3, 6.2, 6]]) pose(T.sapin(h, g, {ton: '#2F2C2B'}), x, -5.9, z);
  const g = T.groupe(); g.position.set(0, .35, 0); scene.add(g);
  const entiere = T.affiche(4.7, 6.2); g.add(entiere);
  const moities = [-1, 1].map((m) => { const a = T.affiche(4.7, 6.2, {moitie: m}); g.add(a); return a; });
  const btl = T.bouteille(3.5); btl.position.set(0, -2.3, .3); g.add(btl);
  const nom = T.mot('Coca-Cola ?', {h: .76, couleur: T.ROUGE, epaisseur: .1}); nom.position.set(0, 2.18, .42); g.add(nom);
  const barre = new kit.THREE.Mesh(new kit.THREE.CylinderGeometry(.09, .09, 5.1, 20).rotateZ(Math.PI / 2), new kit.THREE.MeshStandardMaterial({color: '#3A332E', roughness: .6})); barre.position.set(0, 3.2, .02); barre.castShadow = true; g.add(barre, T.fil(-2, 3.2, 0), T.fil(2, 3.2, 0));
  const faux = T.mot("C'est faux.", {h: .9, couleur: T.NOIR, marge: .13, epaisseur: .18}); pose(faux, 0, .3, 1.2);
  const f = T.flocons(110, {graine: 8}); scene.add(f);
  return {passe: T.cielDeSalle(kit), maj(t) {
    f.maj(t); const c = T.tombe(t, 0, 7.5, .42), q = Math.max(0, t - dechire), a = M.part(t, dechire, .1);
    g.position.y = .35 + c.y; g.rotation.z = c.r;
    const chute = (v) => -v * q - 13 * q * q;
    entiere.visible = t < dechire; moities.forEach((m, i) => { m.visible = t >= dechire; const s = i ? 1 : -1; m.position.set(s * (.16 * a + 2.4 * q), chute(-1.2) * .8, .08 * s * a + (.4 + 1.6 * i) * q); m.rotation.set(-.8 * q, s * .5 * q, -s * (.05 * a + 1.0 * q)); });
    btl.position.y = -2.3 + chute(-2.4); btl.rotation.z = 1.7 * q; btl.position.x = .5 * q; btl.position.z = .3 + 4.3 * q;
    nom.position.y = 2.18 + chute(-.6); nom.rotation.z = -.9 * q; nom.position.z = .42 + .4 * q;
    const e = M.part(t, dechire + .12, .22); faux.visible = e > 0; faux.scale.setScalar(2.3 - 1.3 * M.entree(e)); faux.position.z = 1.2 + 2.2 * (1 - e); faux.rotation.z = -.05 + .03 * Math.exp(-6 * Math.max(0, t - dechire - .34)) * Math.sin(50 * t) * (e >= 1);
    const k = e >= 1 ? .07 * Math.exp(-9 * (t - dechire - .34)) * Math.sin(70 * t) : 0;
    T.appareil(kit, {x: k, y: .1 + k, vue: 9.9 - .28 * t, dx: -1.4 + .75 * t, dy: .3, net: .2});
  }};
}
