// Des artistes se mettent à le dessiner en rouge : un pinceau descend sur la gravure de 1901, l'encre suit sa pointe.
import * as T from '/scenes/theatre.js';
export async function creer(kit, o, M) {
  const {scene, THREE} = kit, encre = o.encre ?? .5, duree = o.peindre ?? 2.4, pose = (g, x, y, z) => { g.position.set(x, y, z); scene.add(g); return g; };
  await T.boite(kit, {jour: true});
  const feuilles = [['c1904', -2.6, 1.9, -4.2, 5, .08], ['c1902', 2.9, 2.6, -4.6, 5, -.07], ['c1905', 3.0, -3.2, -3.6, 5, .06], ['c1901', -3.4, -3.6, -3.4, 5, -.05]];
  for (const [n, x, y, z, h, r] of feuilles) { const d = await T.decoupe(n, {h, ancre: .5, gris: 1, epaisseur: .05, teinte: '#B9B4AC'}); pose(d, x, y, z).rotation.z = r; }
  const toile = T.peinte(5.0, 7.3, (x, W, H) => { x.fillStyle = '#FBF4E6'; x.fillRect(0, 0, W, H); x.strokeStyle = 'rgba(40,34,30,.5)'; x.lineWidth = 3; x.strokeRect(W * .04, H * .028, W * .92, H * .944); }, {epaisseur: .08});
  const g = T.groupe(toile); g.position.set(0, .1, 0); g.rotation.z = -.012; scene.add(g);
  const pn = await T.decoupe('p1901', {h: 6.5, encre: true, gris: 1, epaisseur: .05}); pn.position.set(.1, -3.2, .09); g.add(pn);
  const pin = T.pinceau(6.5), pi = new THREE.Group(); pi.add(pin); pin.rotation.set(.62, 0, -.52); scene.add(pi);
  const enc = T.encrier(1.15); pose(enc, 1.95, -4.75, 1.7); pose(T.neige(12, 1.2, 40, {couleur: '#D9CBB2'}), 0, -5.75, 2.4);
  // la pointe suit le front de l'encre (mesuré sur p1901-encre) : le bonnet, le bras droit, puis le manteau jusqu'aux bottes. [part du geste, avance, x, y]
  const F = [[0, .02, .47, .02], [.1, .1, .40, .08], [.2, .17, .36, .11], [.32, .46, .70, .23], [.42, .54, .60, .30], [.5, .6, .43, .33], [.6, .68, .52, .42], [.7, .74, .42, .51], [.8, .83, .50, .64], [.9, .91, .56, .74], [1, 1.02, .44, .79]];
  const trajet = new THREE.CatmullRomCurve3(F.map(([, , u, v]) => new THREE.Vector3(.1 + (u - .5) * pn.l, -3.1 + 6.5 * (1 - v), .24)), false, 'catmullrom', .4);
  const lire = (p) => { let k = 0; while (k < F.length - 2 && p > F[k + 1][0]) k++; const q = M.borne((p - F[k][0]) / (F[k + 1][0] - F[k][0])); return [M.mele(F[k][1], F[k + 1][1], q), (k + q) / (F.length - 1)]; };
  return {passe: T.cielDeSalle(kit), maj(t) {
    const a = M.part(t, encre, duree), s = a, [av, k] = lire(a); pn.u.avance.value = a <= 0 ? 0 : av; pn.u.reste.value = .85 * M.part(t, encre + duree * .8, .7);
    trajet.getPoint(M.borne(k), pi.position); pi.position.x += .16 * Math.sin(t * 13) * (a > 0 && a < 1);  const v = M.part(t, encre - .42, .4), w = M.part(t, encre + duree, .5); pi.position.z += 1.6 * (1 - M.sortie(v)) + 2 * w; pi.position.x += 2.4 * (1 - M.sortie(v)) + 2.5 * M.entree(w); pi.position.y += .8 * (1 - v) + .8 * w;
    pi.rotation.z = .1 * Math.sin(t * 5) * (a > 0 && a < 1);
    T.appareil(kit, {x: 0, y: M.mele(.35, -.15, s), vue: 9.3 - .22 * t, dx: -1.7 + .75 * t, dy: .4, net: .12});
  }};
}
