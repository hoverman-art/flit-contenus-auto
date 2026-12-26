// De 1896 à 1931 : une corde à linge de vraies couvertures. L'appareil S'ARRÊTE sur 1901 puis sur 1904 (net, on lit l'année et on voit le manteau rouge),
// puis file jusqu'à l'affiche de 1931.
import * as T from '/scenes/theatre.js';
export async function creer(kit, o, M) {
  const {scene, THREE} = kit, an = o.annee ?? 3, ecart = o.ecart ?? 5, pose = (g, x, y, z) => { g.position.set(x, y, z); scene.add(g); return g; };
  await T.boite(kit, {large: 7}); const PAS = 4.3, A = [1896, 1901, 1902, 1904, 1905], fin = 5 * PAS + 1.0, Y = 2.75;
  const p = []; for (const [i, a] of A.entries()) {
    const c = await T.decoupe('c' + a, {h: 4.7, ancre: 1, gris: 0, epaisseur: .06}), e = T.etiquette(String(a), {h: .85}); e.position.set(0, .85, .1);
    const g = T.groupe(c, e, ...[-1, 1].map((s) => { const m = new THREE.Mesh(new THREE.BoxGeometry(.13, .5, .16), new THREE.MeshStandardMaterial({color: '#B98F5A', roughness: .7})); m.position.set(s * c.l * .36, .05, .03); m.castShadow = true; return m; })); pose(g, i * PAS, Y, 0); p.push({g, i}); }
  const corde = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(Array.from({length: 40}, (_, i) => new THREE.Vector3(-4 + i * .8, Y + .06 * Math.cos(((-4 + i * .8) / PAS) * 6.283), -.02))), 300, .03, 8), new THREE.MeshStandardMaterial({color: '#D9CDB8', roughness: 1})); corde.castShadow = true; scene.add(corde);
  const g = T.groupe(); const af = T.affiche(4.5, 5.9), b = T.bouteille(3.3); b.position.set(0, -2.4, .28); const e31 = T.etiquette('1931', {h: 1.3, couleur: T.ROUGE}); e31.position.set(0, 2.6, .5); const bo = T.bonnet(1.5); bo.position.set(.06, .88, .42); bo.rotation.z = .08; g.add(af, b, bo, e31, T.fil(-1.9, 2.8, 0), T.fil(1.9, 2.8, 0)); pose(g, fin, .3, .6);
  const trente = T.mot('35 ans', {h: 1.35, couleur: T.NOIR, marge: .15, epaisseur: .16}), plus = T.mot('plus tard', {h: .8, couleur: T.NOIR, marge: .11, epaisseur: .12}); const tt = T.groupe(trente, plus); plus.position.set(.1, -1.12, .1); pose(tt, fin, .45, 1.9);
  for (let i = 0; i < 12; i++) pose(T.sapin(5 + (i * 37 % 30) / 10, i + 1), -4 + i * 2.7, -5, -4 - (i % 3)); for (let i = 0; i < 6; i++) pose(T.sapin(3.2 + (i % 3) * .5, i + 20, {ton: '#2F2C2B'}), -2.4 + i * 4.62, -6.6, 2.8);
  pose(T.neige(34, 2.4, 25), 11, -5.7, -2); pose(T.neige(32, 1.4, 26), 11, -5.6, 1.4);
  const f = T.flocons(300, {l: 34, graine: 21}), fg = T.groupe(f); fg.position.x = 11; scene.add(fg);
  return {passe: T.cielDeSalle(kit), maj(t) {
    f.maj(t); p.forEach(({g: q, i}) => { q.rotation.z = .012 * Math.sin(t * 2.2 + i * 1.3); q.rotation.y = .05 * Math.sin(t * 1.3 + i); });
    const pas = [[.2, .4, PAS], [an - 1.95, .45, 3 * PAS], [an - .7, .45, fin]]; let x = 0, vit = 0; for (const [q, d, la] of pas) { const u = M.part(t, q, d); x = M.mele(x, la, M.doux(u)); vit = Math.max(vit, Math.sin(Math.PI * u)); }
    const v = x / fin;
    const c = T.tombe(t, an - .45, 8, .5); g.position.y = .3 + c.y; g.rotation.z = c.r; e31.scale.setScalar(Math.max(.01, M.rebond(M.part(t, an, .3))));
    const a = M.part(t, ecart, .2); tt.visible = a > 0; tt.scale.setScalar(1.9 - .9 * M.entree(a)); tt.rotation.z = -.05;
    T.appareil(kit, {x, y: .05, vue: 9.7 + 1.2 * vit - .25 * M.part(t, an, 3), dx: M.mele(.9, -1.4, v), dy: .25, net: .1, roule: -.03 * vit});
  }};
}
