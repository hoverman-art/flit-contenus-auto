// Le Pacifique Sud en cubes, et la ligne de changement de date qui se déplace à l'est des Samoa. Terres : Natural Earth (domaine public), réduites
// à une grille (pacifique.json). Le tracé de la ligne est simplifié : l'épisode l'écrit à l'écran.
// La mer change de couleur avec le jour : claire à l'ouest de la ligne (demain), sombre à l'est (aujourd'hui).
// Réglages : ligne (instant où elle s'allume, null = déjà là), bouge (instant du déplacement, null = jamais), retour (la ligne part de l'est et revient à l'ouest), etiquettes
// [{texte, lon, lat, t, l, fond, couleur, h, vers, tVers}], cadre {lon, lat, largeurVue, tour, haut}, cadreFin, duree.
const donnees = await (await fetch('/scenes/pacifique.json')).json();
export function creer(kit, r, M) {
  const {THREE, scene} = kit, C = M.COULEURS, {ligne = null, bouge = null, dureeBouge = 1.1, retour = false, etiquettes = [], duree = 5, cadre = {}, cadreFin = {}} = r;
  const O = 166, E = 199, S = -48, N = -8.5, LON0 = 187, LAT0 = -20, K = .5;      // K : unités par degré ; au delà des bords, la plaque s'arrête
  const X = (lon) => (lon - LON0) * K * .95, Z = (lat) => -(lat - LAT0) * K;
  scene.background = new THREE.Color('#141E3E'); kit.versSoleil.set(-8, 12, 4); kit.soleil.intensity = 2.7; kit.ciel.intensity = 1.25;
  const AVANT = [[175.5, N], [186.55, -13.6], [187.05, -14.6], [187.5, -15.4], [187.5, -45], [182.6, -48]], APRES = [[188.7, N], [188.75, -13.2], [188.72, -14.7], [187.5, -15.9], [187.5, -45], [182.6, -48]];
  AVANT[0] = [184.2, N];
  const plus = (p, n) => { const d = [0]; for (let i = 1; i < p.length; i++) d.push(d[i - 1] + Math.hypot(p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1])); const out = []; for (let k = 0; k < n; k++) { const s = k / (n - 1) * d.at(-1); let i = 1; while (i < p.length - 1 && d[i] < s) i++; const q = (s - d[i - 1]) / (d[i] - d[i - 1]); out.push([M.mele(p[i - 1][0], p[i][0], q), M.mele(p[i - 1][1], p[i][1], q)]); } return out; };
  const NB = 190, a = plus(AVANT, NB), b = plus(APRES, NB);
  const etat = (q) => a.map((p, k) => { const v = M.borne(q * 1.5 - Math.abs(p[1] + 14) * .035), e = M.doux(v); return [M.mele(p[0], b[k][0], e), M.mele(p[1], b[k][1], e), Math.sin(v * Math.PI)]; });
  const lonDe = (l, lat) => { for (let k = 1; k < l.length; k++) if (l[k][1] <= lat) return l[k][0]; return l.at(-1)[0]; };

  const plaque = M.cube(X(E) - X(O) + .3, .9, Z(S) - Z(N) + .3, '#C8743B', {r: .15}); plaque.position.set((X(O) + X(E)) / 2, -.62, (Z(S) + Z(N)) / 2); scene.add(plaque);
  const pasMer = .5, mer = []; for (let lon = O + pasMer / 2; lon < E; lon += pasMer) for (let lat = S + pasMer / 2; lat < N; lat += pasMer) mer.push([lon, lat]);
  const eau = M.essaim(mer.length, M.forme(pasMer * K * .95 - .008, .4, pasMer * K - .008, .025), new THREE.MeshStandardMaterial({roughness: .38})); scene.add(eau);
  const relief = (cs, pas, mat, haut) => { const m = M.essaim(cs.length, M.forme(pas * K * .95, 1, pas * K, Math.min(.03, pas * .08)), mat), alea = M.hasard(3); cs.forEach(([lon, lat, k], i) => { const h = .2 + haut * (k + alea() * .8), c = k > 4 ? '#F4F0E4' : k > 2 ? '#7FA65A' : k > 1 ? '#2F9E6E' : ['#3BAA78', '#46B582'][i % 2]; m.poser(i, {x: X(lon), y: h / 2, z: Z(lat), e: [1, h, 1], c}); }); m.fini(); scene.add(m); return m; };
  relief(donnees.terres.filter((c) => c[0] > O && c[0] < E && c[1] > S && c[1] < N), .3, new THREE.MeshStandardMaterial({roughness: .75}), .055);
  relief(donnees.samoa, .08, new THREE.MeshStandardMaterial({roughness: .75}), .022);
  const trait = M.essaim(NB, M.forme(.13, .2, .13, .04), M.matiere(C.orange, {lueur: .85, couleurLueur: '#FFB020'})); scene.add(trait);
  const cartons = etiquettes.map((e) => {
    const g = new THREE.Group(), face = (t, fond, couleur) => { const p = M.texte(t, {l: e.l || 3, ratio: e.ratio || 3.4, taille: .62, fond, couleur}); p.material.emissive.set('#fff'); p.material.emissiveMap = p.material.map; p.material.emissiveIntensity = .42; return p; };
    const f1 = face(e.texte, e.fond || C.papier, e.couleur || C.encre); g.add(f1); let f2 = null; if (e.vers) { f2 = face(e.vers, e.fondVers || C.jaune, C.encre); f2.rotation.x = Math.PI; g.add(f2); }
    const pied = M.cube(.045, 1, .045, C.papier, {r: 0}); scene.add(pied); scene.add(g); return {e, g, f1, f2, pied};
  });
  const cadreMonde = (c) => { const {lon = 187, lat = -18, ...x} = c; return {x: X(lon), z: Z(lat), ...x}; };
  return {maj(t) {
    const q = bouge == null ? (retour ? 1 : 0) : retour ? 1 - M.part(t, bouge, dureeBouge) : M.part(t, bouge, dureeBouge), l = etat(q), nait = ligne == null ? 1 : M.part(t, ligne, .9);
    l.forEach(([lon, lat, saut], k) => { const v = M.rebond(M.borne(nait * 1.6 - k / NB * .6)); trait.poser(k, {x: X(lon), y: .42 + saut * .75 + Math.sin(t * 5 + k * .35) * .03, z: Z(lat), e: v}); }); trait.fini();
    const vire = ligne == null ? 1 : M.doux(M.part(t, ligne + .5, .7)); const c1 = new THREE.Color(), c2 = new THREE.Color(), clair = new THREE.Color('#58B7E0'), sombre = new THREE.Color('#24417F'), neutre = new THREE.Color('#2F78B5');
    const lons = new Map();
    mer.forEach(([lon, lat], i) => { if (!lons.has(lat)) lons.set(lat, lonDe(l, lat)); const d = lon - lons.get(lat); c1.copy(clair).lerp(sombre, M.doux(M.borne(d * 1.6 + .5))); c2.copy(neutre).lerp(c1, vire);
      const vague = Math.sin(lon * 1.5 + t * 1.7) * .035 + Math.sin(lat * 1.9 - t * 1.3 + lon * .6) * .03, remous = q > 0 && q < 1 ? Math.exp(-d * d * 1.2) * .16 : 0; eau.poser(i, {x: X(lon), y: -.17 + vague + remous, z: Z(lat), c: c2}); }); eau.fini();
    for (const {e, g, f1, f2, pied} of cartons) { const v = M.rebond(M.part(t, e.t || 0, .45)), h = e.h || 1.6; g.visible = pied.visible = v > .01; g.scale.setScalar(Math.max(.001, v)); g.position.set(X(e.lon), h + (e.l || 3) / (e.ratio || 3.4) / 2 + Math.sin(t * 2 + e.lon) * .03, Z(e.lat)); g.quaternion.copy(kit.camera.quaternion);
      if (f2) { const w = M.part(t, e.tVers, .42), an = M.doux(w) * Math.PI; g.rotateX(an); f1.visible = an < Math.PI / 2; f2.visible = an >= Math.PI / 2; }
      pied.position.set(X(e.lon), h / 2 * v, Z(e.lat)); pied.scale.y = Math.max(.001, h * v); }
    const A = cadreMonde({largeurVue: 18, tour: 8, haut: 52, ...cadre}), B = {...A, ...cadreMonde({lon: cadre.lon, lat: cadre.lat, ...cadreFin})}, z = M.doux(M.part(t, 0, duree)), c = {};
    for (const k of Object.keys(B)) c[k] = M.mele(A[k] ?? 0, B[k], z); kit.rayon = Math.max(5, c.largeurVue * .95); kit.cadrer(c);
  }};
}
