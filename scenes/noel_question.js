// « Pourquoi le Père Noël est rouge ? » : le dessin de 1881, en noir et blanc, et l'encre rouge qui gagne le manteau au mot « rouge ».
import * as T from '/scenes/theatre.js';
export async function creer(kit, o, M) {
  const {scene} = kit;
  await T.boite(kit, {lune: {x: 1.2, y: 2.6, r: 3.3}});
  const pose = (g, x, y, z) => { g.position.set(x, y, z); scene.add(g); return g; };
  pose(await T.decoupe('toits', {h: 6.4, teinte: '#E4E4E6'}), -2.7, -4.6, -5.5);
  for (const [x, y, z, h, g] of [[-3.6, -5, -4.2, 6.2, 1], [3.5, -5, -4.4, 7.4, 2], [2.4, -5, -3.4, 5.2, 3], [-2.6, -5.2, -2.8, 4.6, 4]]) pose(T.sapin(h, g), x, y, z);
  pose(T.neige(12, 2.8, 4), 0, -5.7, -2.2);
  const noel = pose(await T.decoupe('n1881', {h: 6.0, encre: true, grisOrigine: true, gris: 1, epaisseur: .14}), .05, -4.85, 0);
  pose(T.neige(11, 1.5, 9), .4, -5.5, 1.0);
  const ag = pose(T.sapin(7.5, 8, {ton: '#2F2C2B'}), -3.35, -6.0, 2.6), ad = pose(T.sapin(6.6, 9, {ton: '#2F2C2B'}), 3.05, -5.9, 3.0);
  pose(T.neige(9, 1.25, 21), -.6, -5.3, 3.4);
  const lignes = [['Pourquoi le', .56, 3.62, T.NOIR], ['Père Noël', .86, 2.83, T.NOIR], ['est rouge ?', .86, 1.86, T.ROUGE]].map(([t, h, y, c], i) => {
    const g = new kit.THREE.Group(), m = T.mot(t, {h, couleur: c, epaisseur: .12}); g.add(m); for (const s of [-1, 1]) { const f = T.fil(s * m.l * .36, m.h * .2, -.16, i ? 1.1 : 9); g.add(f); } g.position.set(0, y, .55 + i * .04); scene.add(g); return {g, y, i}; });
  const f = T.flocons(110, {}); scene.add(f);
  const passe = T.cielDeSalle(kit), encre = o.encre ?? 1.2;
  return {passe, maj(t) {
    f.maj(t + 3);
    const d = o.duree || 3, u = t / d;
    noel.u.avance.value = M.sortie(M.part(t, encre, 1.5)) * .97 + .03 * M.part(t, encre + 1, 1.5);
    noel.u.reste.value = 0;
    noel.rotation.z = .012 * Math.sin(t * 1.9); noel.position.y = -4.85 + .1 * Math.sin(Math.PI * M.part(t, encre - .1, .5));
    for (const l of lignes) { l.g.rotation.z = .014 * Math.sin(t * 2.1 + l.i * 1.7) * (1 + 1.5 * Math.exp(-t * 2)); l.g.position.y = l.y + (l.i === 2 ? .12 * Math.sin(Math.PI * M.part(t, encre, .3)) : 0); }
    ag.rotation.z = .006 * Math.sin(t); ad.rotation.z = -.006 * Math.sin(t * 1.1);
    T.appareil(kit, {x: 0, y: -.15 + .1 * u, vue: 10.2 - .75 * M.doux(u), dx: 1.5 - 2.6 * u, dy: .5 - .2 * u, net: .15});
  }};
}
