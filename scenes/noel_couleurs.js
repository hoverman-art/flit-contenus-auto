// Autrefois : trois découpes suspendues, en noir et blanc ; chacune prend sa vraie couleur quand la voix la dit (o.couleurs : trois instants).
import * as T from '/scenes/theatre.js';
export async function creer(kit, o, M) {
  const {scene} = kit, C = o.couleurs || [3.4, 5.6, 6.8], pose = (g, x, y, z) => { g.position.set(x, y, z); scene.add(g); return g; };
  await T.boite(kit, {lune: {x: 0, y: 1.2, r: 4.6}, large: 3});
  const PAS = 4.35, L = [['brun', 4.1, -2.0], ['vert', 6.0, -2.9], ['violet', 6.0, -2.9]];
  const p = []; for (const [i, [n, h, y]] of L.entries()) {
    const d = await T.decoupe(n, {h, encre: true, gris: 1, epaisseur: .13}), g = T.groupe(d); for (const s of [-1, 1]) g.add(T.fil(s * d.l * .1 + (i === 2 ? -.35 : i ? .15 : 0), h * .72, -.12)); d.position.y = 0; pose(g, (i - 1) * PAS, y, 0); d.u.encreTeinte.value.setRGB(...(i ? [1, 1, 1] : [.84, .74, .7])); p.push({d, g, y, i}); }
  for (const [x, z, h, g] of [[-8, -4, 7, 1], [-5.4, -5, 5.4, 2], [-2.4, -4.4, 6.2, 3], [2.2, -5, 5.6, 4], [5, -4.2, 7, 5], [8, -4.6, 6.4, 6], [-6.9, 2.6, 4.4, 7], [2.45, 2.9, 3.4, 8], [-2.3, 2.9, 3.2, 9], [7.2, 2.6, 4.6, 10]]) pose(T.sapin(h, g, z > 0 ? {ton: '#2F2C2B'} : {}), x, z > 0 ? -6.3 : -5, z);
  pose(T.neige(24, 2.3, 14), 0, -5.7, -2); pose(T.neige(22, 1.5, 15), 0, -5.5, 1.4); pose(T.neige(24, 4, 16), 0, -8.2, 2.2);
  const f = T.flocons(220, {l: 20, graine: 12}); scene.add(f);
  return {passe: T.cielDeSalle(kit), maj(t) {
    f.maj(t + 9);
    for (const {d, g, y, i} of p) { const c = T.tombe(t, .05 + i * .14, 8, .6), b = Math.max(0, t - C[i]); g.position.y = y + c.y + .12 * Math.sin(Math.PI * M.borne(b / .4)); g.rotation.z = c.r + .018 * Math.sin(t * 1.7 + i * 2); g.rotation.y = .1 * Math.sin(t * 1.2 + i) + 2 * Math.PI * M.doux(M.part(t, C[0] - 1.75 + i * .16, .95)); d.u.avance.value = M.sortie(M.part(t, C[i] - .12, 1.0)); d.u.reste.value = .9 * M.part(t, C[i] + .5, .6); }
    const e = (k) => M.doux(M.part(t, C[k] - .55, .55)), x = M.mele(M.mele(M.mele(0, -PAS + .1, e(0)), 0, e(1)), PAS - .1, e(2)), v = M.mele(M.mele(13.2, 9.3, e(0)), 9.7, e(1));
    T.appareil(kit, {x, y: M.mele(-.2, -.35, e(0)), vue: v - .1 * t * (t < C[0] ? 1 : 0), dx: 1.3 * Math.sin(t * .75 + .6), dy: .25, net: .1});
  }};
}
