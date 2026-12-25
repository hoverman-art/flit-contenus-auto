// La réponse : le dessin de 1881 au milieu de la scène, l'encre rouge, les couvertures derrière lui, puis l'affiche qui s'incline à côté.
import * as T from '/scenes/theatre.js';
export async function creer(kit, o, M) {
  const {scene} = kit, rouge = o.rouge ?? .8, art = o.artistes ?? 2, marque = o.marque ?? 3.5, pose = (g, x, y, z) => { g.position.set(x, y, z); scene.add(g); return g; };
  await T.boite(kit, {lune: {x: 0, y: .6, r: 4.0}});
  const E = []; for (const [i, [n, x, y, r]] of [['c1902', -2.05, 1.3, .14], ['c1904', 2.05, 1.5, -.13], ['c1905', -2.3, -2.1, .06], ['c1896', 2.3, -1.9, -.07]].entries()) { const d = await T.decoupe(n, {h: 3.6, ancre: .5, gris: 0, epaisseur: .06}); pose(d, x, y, -2.4 - i * .12); E.push({d, y, r, i}); }
  const n = await T.decoupe('n1881', {h: 5.7, encre: true, grisOrigine: true, gris: 1, epaisseur: .15}); pose(n, 0, -4.55, 0);
  pose(T.neige(12, 2.2, 51), 0, -5.7, -1.6); pose(T.neige(11, 1.35, 52), 0, -5.6, 1.2);
  for (const [x, z, h, s] of [[-3.4, 2.2, 4.0, 5], [3.4, 2.5, 4.4, 6]]) pose(T.sapin(h, s, {ton: '#2F2C2B'}), x, -5.9, z);
  const T1 = T.groupe(T.mot('Grâce à des', {h: .56})), T2 = T.groupe(T.mot('artistes', {h: 1.02, couleur: T.ROUGE})), T3 = T.groupe(T.mot('américains', {h: .74}));
  [[T1, 3.55], [T2, 2.68], [T3, 1.78]].forEach(([g, y], i) => pose(g, 0, y, .7 + i * .05));
  const ap = T.groupe(T.affiche(2.5, 3.3, {epaisseur: .08}), T.bouteille(1.7), T.bonnet(.8)); ap.children[1].position.set(0, -1.3, .2); ap.children[2].position.set(.03, .4, .3); ap.scale.setScalar(.74); pose(ap, 1.72, -.6, 1.05);
  const f = T.flocons(120, {graine: 41}); scene.add(f);
  return {passe: T.cielDeSalle(kit), maj(t) {
    f.maj(t); n.u.avance.value = M.sortie(M.part(t, rouge, 1.3)); n.rotation.x = T.releve(t, 0, .5); n.rotation.z = .012 * Math.sin(t * 2);
    E.forEach(({d, y, r, i}) => { const p = M.rebond(M.part(t, art + i * .1, .45)); d.position.y = y - 9 * (1 - p); d.rotation.z = r * p + .01 * Math.sin(t * 2 + i); });
    [T1, T2, T3].forEach((g, i) => { const p = M.part(t, art - .45 + i * .3, .3); g.visible = p > 0; g.scale.setScalar(Math.max(.01, M.rebond(p))); g.rotation.z = .015 * Math.sin(t * 2 + i); });
    const q = M.part(t, marque, .5); ap.visible = q > 0; ap.position.y = -.6 - 6 * (1 - M.rebond(q)); ap.rotation.z = -.09 + .015 * Math.sin(t * 2.2);
    T.appareil(kit, {x: 0, y: -.1, vue: 10.4 - .13 * t, dx: 1.5 - .5 * t, dy: .3, net: .15});
  }};
}
