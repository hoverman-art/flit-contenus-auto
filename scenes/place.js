// La place de l'horloge d'Apia, la nuit : la tour blanche à galerie jaune (d'après des photos libres de 1991 et 2016, forme simplifiée), la foule,
// les voitures qui tournent (circulation à gauche, donc dans le sens des aiguilles d'une montre vu du ciel), les feux d'artifice.
// Réglages : minuit (instant où les aiguilles se rejoignent, null = déjà passé), fete (instant où la foule saute), voitures, feux, cadre, cadreFin, duree.
export function creer(kit, r, M) {
  const {THREE, scene} = kit, C = M.COULEURS, {minuit = null, fete = null, voitures = 0, feux = false, foule = 150, duree = 4, cadre = {}, cadreFin = {}} = r;
  const alea = M.hasard(21), PI = Math.PI;
  scene.background = new THREE.Color('#1C2A55'); scene.fog = new THREE.Fog('#1C2A55', 42, 95);
  kit.versSoleil.set(-6, 11, 7); kit.rayon = 13; kit.soleil.color.set('#A9BFFF'); kit.soleil.intensity = 1.25; kit.ciel.color.set('#7F9BFF'); kit.ciel.intensity = .75; kit.ambiance.intensity = .5;
  kit.developpe.halo.value = .6;
  const sol = M.cube(160, 1, 160, '#33456F', {r: 0, ombre: false}); sol.position.y = -.62; scene.add(sol);
  const disque = (rayon, h, y, couleur) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(rayon, rayon, h, 72), M.matiere(couleur)); m.position.y = y; m.receiveShadow = true; m.castShadow = true; scene.add(m); return m; };
  disque(10.6, .3, -.12, '#8E8AA0'); disque(7.4, .3, -.08, '#3A3F57'); disque(3.7, .3, .08, '#D9D2BC'); disque(3.45, .3, .13, '#2F7F55');
  const tirets = M.essaim(28, M.forme(.7, .03, .1, 0), M.matiere('#E9E4D2'), {ombre: false}); for (let i = 0; i < 28; i++) { const a = i / 28 * 2 * PI; tirets.poser(i, {x: Math.cos(a) * 5.55, y: .085, z: Math.sin(a) * 5.55, ry: -a + PI / 2}); } tirets.fini(); scene.add(tirets);

  // la tour
  const tour = new THREE.Group(); scene.add(tour); const blanc = '#F4F0E4', jaune = '#F2C14A';
  const fut = (haut, bas, h, y, couleur) => { const m = new THREE.Mesh(new THREE.CylinderGeometry(haut * Math.SQRT1_2, bas * Math.SQRT1_2, h, 4).toNonIndexed(), M.matiere(couleur)); m.geometry.computeVertexNormals(); m.rotation.y = PI / 4; m.position.y = y; m.castShadow = m.receiveShadow = true; tour.add(m); return m; };
  const bloc = (l, h, y, couleur, o) => { const m = M.cube(l, h, l, couleur, o); m.position.y = y; tour.add(m); return m; };
  bloc(2.5, .35, .42, blanc); fut(1.42, 2.15, 5.2, 3.15, blanc); fut(2.15, 1.42, .55, 6.0, blanc); bloc(2.3, .62, 6.55, jaune, {r: .04});
  for (let c = 0; c < 4; c++) for (let i = 0; i < 9; i++) { const b = M.cube(.07, .5, .05, '#C9922A', {r: 0}); const g = new THREE.Group(); g.rotation.y = c * PI / 2; b.position.set((i - 4) * .25, 6.55, 1.16); g.add(b); tour.add(g); }
  bloc(1.5, 1.35, 7.5, blanc, {r: .05}); fut(1.35, 1.95, .34, 8.32, blanc); bloc(.86, .75, 8.8, blanc, {r: .04}); fut(.5, 1.12, .22, 9.27, blanc);
  const dome = new THREE.Mesh(new THREE.SphereGeometry(.36, 24, 12, 0, 2 * PI, 0, PI / 2), M.matiere(blanc)); dome.position.y = 9.36; dome.castShadow = true; tour.add(dome);
  const mat = new THREE.Mesh(new THREE.CylinderGeometry(.03, .04, 1.5, 8), M.matiere('#9AA2B8')); mat.position.y = 10.4; tour.add(mat);
  const aiguilles = [];
  for (let c = 0; c < 4; c++) {
    const g = new THREE.Group(); g.rotation.y = c * PI / 2; tour.add(g);
    for (const y of [2.4, 4.3]) { const f = M.cube(.3, .85, .06, '#3B466C', {r: .03}), e = M.cube(.44, 1.0, .05, jaune, {r: .05}); const z = 1.075 - (y - .55) / 5.2 * .365 + .03; for (const [m, dz] of [[e, 0], [f, .02]]) { m.position.set(0, y, z + dz); m.rotation.x = -.07; g.add(m); } }
    const l = M.cube(.34, .5, .04, '#3B466C', {r: .03}); l.position.set(0, 8.8, .43); g.add(l);
    const cadran = new THREE.Mesh(new THREE.CylinderGeometry(.6, .6, .07, 48), M.matiere('#FFF6DC', {lueur: .28, couleurLueur: '#FFE3A0'})); cadran.rotation.x = PI / 2; cadran.position.set(0, 7.5, .77); g.add(cadran);
    const cercle = new THREE.Mesh(new THREE.TorusGeometry(.6, .05, 10, 48), M.matiere(C.encre)); cercle.position.set(0, 7.5, .81); g.add(cercle);
    for (let i = 0; i < 12; i++) { const b = M.cube(i % 3 ? .035 : .06, i % 3 ? .1 : .16, .03, C.encre, {r: 0, ombre: false}), a = i * PI / 6; b.position.set(Math.sin(a) * .48, 7.5 + Math.cos(a) * .48, .815); b.rotation.z = -a; g.add(b); }
    const aig = (l_, e_, z) => { const p = new THREE.Group(), m = M.cube(e_, l_, .03, C.encre, {r: .01}); m.position.y = l_ / 2 - .05; p.add(m); p.position.set(0, 7.5, z); g.add(p); return p; };
    aiguilles.push([aig(.34, .075, .83), aig(.5, .05, .85), aig(.52, .018, .87)]);
    g.children.at(-1).children[0].material = M.matiere(C.rouge);
  }
  const phare = (x, z, vise, force) => { const s = new THREE.SpotLight('#FFD79A', force, 24, .42, .7, 1.2); s.position.set(x, .7, z); s.target.position.set(0, vise, 0); scene.add(s, s.target); };
  phare(3.1, 3.1, 6, 26); phare(-3.1, 3.1, 6, 21); phare(3.1, -3.1, 6, 17);

  // lampadaires, maisons basses à toit rouge, collines
  for (let i = 0; i < 6; i++) { const a = i / 6 * 2 * PI + .45, x = Math.cos(a) * 8.1, z = Math.sin(a) * 8.1; const p = M.cube(.1, 3.2, .1, '#59648A', {r: .02}); p.position.set(x, 1.6, z); const b = M.cube(.5, .16, .3, '#FFE2A0', {lueur: 3, couleurLueur: '#FFC870', ombre: false}); b.position.set(x * .95, 3.2, z * .95); scene.add(p, b);
    const l = new THREE.PointLight('#FFBE6B', 16, 9, 1.6); l.position.set(x * .9, 2.9, z * .9); scene.add(l); }
  for (let i = 0; i < 13; i++) { const a = i / 13 * 2 * PI + .2, d = 14.2 + alea() * 1.5, l = 3.2 + alea() * 2, h = 1.9 + alea() * 1.8, g = new THREE.Group(); g.position.set(Math.cos(a) * d, 0, Math.sin(a) * d); g.rotation.y = -a - PI / 2;
    const m = M.cube(l, h, 2.6, ['#E9DFC6', '#C9D6E8', '#F0C9A0', '#DDE5D0'][i % 4]); m.position.y = h / 2; const t = M.cube(l + .5, .4, 3.1, i % 3 ? '#B5483A' : '#7C3B3B', {r: .1}); t.position.y = h + .15; g.add(m, t);
    for (let k = 0; k < Math.floor(l / .95); k++) for (let e = 0; e < (h > 2.7 ? 2 : 1); e++) { const f = M.cube(.5, .62, .06, alea() < .72 ? '#FFD27A' : '#2B365E', {lueur: 0, r: .02}); if (alea() < .7) f.material = M.matiere('#FFD27A', {lueur: 1.3, couleurLueur: '#FFB34D'}); f.position.set((k - (Math.floor(l / .95) - 1) / 2) * .95, .85 + e * 1.35, 1.32); g.add(f); }
    scene.add(g); }
  const colline = M.essaim(900, M.forme(1.9, 1, 1.9, .1), M.matiere('#24406B'), {ombre: false}); for (let i = 0; i < 900; i++) { const a = alea() * 2 * PI, d = 25 + alea() * 22, h = .5 + 5.2 * Math.pow(Math.max(0, Math.sin((d - 24) / 26 * PI)), 1.1) * (.3 + .7 * Math.sin(a * 1.5 + 1) ** 2); colline.poser(i, {x: Math.cos(a) * d, y: h / 2 - .5, z: Math.sin(a) * d, e: [1.25, h, 1.25], c: ['#24507A', '#285A80', '#204870'][i % 3]}); } colline.material = new THREE.MeshStandardMaterial({roughness: .9}); colline.fini(); scene.add(colline);
  // palmiers : un tronc en tronçons, huit palmes qui plient
  const palmiers = [];
  const palmier = (x, z, h, s) => { const g = new THREE.Group(); g.position.set(x, .1, z); g.scale.setScalar(s); const tete = new THREE.Group(); tete.position.y = h; for (let k = 0; k < 6; k++) { const b = M.cube(.24 - k * .015, h / 6 + .02, .24 - k * .015, k % 2 ? '#8A6B4A' : '#9A7A56', {r: .04}); b.position.y = (k + .5) * h / 6; g.add(b); }
    for (let k = 0; k < 9; k++) { const f = new THREE.Group(); f.rotation.y = k / 9 * 2 * PI + alea() * .3; let p = f; for (let j = 0; j < 5; j++) { const b = M.cube(.46, .06, .5 - j * .085, j % 2 ? '#2F9E6E' : '#26885D', {r: .02}); b.position.x = .22; const q = new THREE.Group(); q.position.x = j ? .43 : .05; q.rotation.z = j ? -.3 : .42; q.add(b); p.add(q); p = q; } tete.add(f); }
    g.add(tete); scene.add(g); palmiers.push({g, tete, p: alea() * 6}); };
  palmier(2.2, -1.7, 3.0, 1); palmier(-2.3, -1.5, 3.4, 1); palmier(-2.2, 1.9, 2.4, .9); for (let i = 0; i < 7; i++) { const a = i / 7 * 2 * PI + .9; palmier(Math.cos(a) * 9.7, Math.sin(a) * 9.7, 4 + alea() * 1.6, 1.15); }

  // la foule : corps, tête, deux bras
  const gens = []; const HABITS = ['#E2553D', '#F39B18', '#FAC738', '#2F9E6E', '#3E7BD6', '#FBF7EF', '#B65FA8', '#4FB6C4'], PEAUX = ['#8A5A3B', '#9C6843', '#7A4E33', '#B07B52'];
  for (let i = 0; i < foule; i++) { const dehors = i % 5 < 3, a = dehors ? alea() * 2 * PI : alea() * 2 * PI, d = dehors ? 7.75 + alea() * 1.9 : 1.95 + alea() * 1.25; gens.push({x: Math.cos(a) * d, z: Math.sin(a) * d, a, e: .82 + alea() * .34, p: alea() * 6.28, v: 1.7 + alea() * .8, c: HABITS[Math.floor(alea() * 8)], s: PEAUX[Math.floor(alea() * 4)], dr: alea() < .75, r: alea() * .35}); }
  const brut = () => new THREE.MeshStandardMaterial({roughness: .7}); const corps = M.essaim(foule, M.forme(.36, .62, .26, .1), brut()), tetes = M.essaim(foule, M.forme(.27, .27, .27, .11), brut()), cheveux = M.essaim(foule, M.forme(.29, .13, .29, .05), M.matiere('#1D1A22')), bras = M.essaim(foule * 2, M.forme(.09, .5, .09, .04), brut()), jambes = M.essaim(foule, M.forme(.3, .34, .2, .05), M.matiere('#2C3357'));
  scene.add(corps, tetes, cheveux, bras, jambes);

  // les voitures
  const autos = []; const COUL = ['#E9E6DC', '#C94B3B', '#3E7BD6', '#D8D9E2', '#2F9E6E', '#F39B18', '#8790A8'];
  for (let i = 0; i < voitures; i++) { const bus = i === 2, g = new THREE.Group(), l = bus ? 2.9 : 1.75, cc = bus ? '#F2C14A' : COUL[i % 7];
    const b = M.cube(l, .42, .86, cc, {r: .12, rugueux: .35}); b.position.y = .42; const k = M.cube(bus ? 2.6 : .98, bus ? .85 : .4, .78, bus ? '#E2553D' : cc, {r: .12, rugueux: .35}); k.position.set(bus ? 0 : -.08, bus ? .98 : .78, 0); g.add(b, k);
    const v = M.cube(bus ? 2.66 : 1.02, bus ? .4 : .26, .8, '#27325A', {r: .05, rugueux: .2}); v.position.set(bus ? 0 : -.08, bus ? 1.02 : .79, 0); g.add(v); if (bus) { const t = M.cube(2.75, .14, .92, blanc, {r: .05}); t.position.y = 1.46; g.add(t); }
    for (const [x, z] of [[-1, -1], [-1, 1], [1, -1], [1, 1]]) { const w = new THREE.Mesh(new THREE.CylinderGeometry(.19, .19, .14, 20), M.matiere('#171B2E')); w.rotation.x = PI / 2; w.position.set(x * l * .31, .2, z * .39); w.castShadow = true; g.add(w); }
    for (const z of [-.28, .28]) { const f = M.cube(.05, .13, .18, '#FFF3C8', {lueur: 6, couleurLueur: '#FFE9B0', ombre: false}), a = M.cube(.05, .12, .16, '#FF4530', {lueur: 3, couleurLueur: '#FF2A18', ombre: false}); f.position.set(l / 2 + .01, .45, z); a.position.set(-l / 2 - .01, .45, z); g.add(f, a); }
    const br = M.cube(.09, .55, .09, PEAUX[i % 4], {r: .04}); br.position.set(-.05, 1.0, -.5); g.add(br); g.userData.bras = br;
    const s = new THREE.SpotLight('#FFE6B0', 16, 7, .5, .8, 1.3); s.position.set(l / 2, .5, 0); s.target.position.set(l / 2 + 3, -.1, 0); if (i < 7) g.add(s, s.target);
    scene.add(g); autos.push({g, a: i / voitures * 2 * PI, d: i % 3 === 1 ? 6.35 : 4.75, bus}); }

  // les feux d'artifice : chaque fusée monte, éclate en 90 étincelles qui retombent
  const N = 90, bouquets = []; if (feux) for (let i = 0; i < 9; i++) bouquets.push({t: i * .5 - .7 + alea() * .2, x: (alea() - .5) * 17, y: 13.5 + alea() * 6, z: -9 - alea() * 7, c: ['#FFC93C', '#FF6B4A', '#6FD0FF', '#FFF0C0', '#8CFFB0', '#FF8AD0'][i % 6]});
  const etincelles = M.essaim(N * Math.max(1, bouquets.length), M.forme(.13, .13, .13, 0), new THREE.MeshBasicMaterial({color: new THREE.Color(3.2, 3.2, 3.2), fog: false}), {ombre: false}); scene.add(etincelles); etincelles.visible = feux;
  const lueur = new THREE.PointLight('#FFC070', 0, 60, 1.1); scene.add(lueur);

  return {maj(t) {
    // les aiguilles : la grande finit son tour à `minuit`, d'un cran à chaque seconde (trotteuse)
    const s = minuit == null ? 40 + t : t - minuit, cran = Math.floor(s) + M.rebond(M.part(s - Math.floor(s), 0, .18)) - 1;
    for (const [h, m, sec] of aiguilles) { const min = cran / 60; m.rotation.z = -min * 2 * PI / 60; h.rotation.z = -min * 2 * PI / 720; sec.rotation.z = -cran * 2 * PI / 60; }
    palmiers.forEach(({tete, g, p}) => { tete.rotation.z = Math.sin(t * 1.7 + p) * .07; tete.rotation.x = Math.cos(t * 1.3 + p) * .05; g.rotation.z = Math.sin(t * 1.1 + p) * .015; });
    gens.forEach((p, i) => {
      const j = fete == null ? 0 : M.part(t, fete + p.r, .25), h = j * Math.abs(Math.sin((t - (fete ?? 0)) * p.v * PI + p.p)) * .42, bal = Math.sin(t * 1.6 + p.p) * .05 * (1 - j), ry = -p.a + (p.dr ? -PI / 2 : PI / 2) * 0 - PI / 2, y = .16 + h;
      const penche = Math.atan2(p.z, p.x), ec = p.e, cx = p.x + bal * Math.sin(penche), cz = p.z - bal * Math.cos(penche);
      jambes.poser(i, {x: cx, y: y + .16 * ec, z: cz, ry, e: ec}); corps.poser(i, {x: cx, y: y + .6 * ec, z: cz, ry, e: ec, c: p.c});
      tetes.poser(i, {x: cx, y: y + 1.06 * ec, z: cz, ry, e: ec, c: p.s}); cheveux.poser(i, {x: cx, y: y + 1.18 * ec, z: cz, ry, e: ec});
      for (const c of [0, 1]) { const cote = (c ? 1 : -1) * .235 * ec, leve = j * (.75 + .25 * Math.sin(t * 7 + p.p + c)), ang = leve * PI * (c ? -.92 : .92); const px = cx + Math.cos(ry) * cote, pz = cz - Math.sin(ry) * cote; // l'épaule, puis le bras qui se lève
        bras.poser(i * 2 + c, {x: px + Math.cos(ry) * Math.sin(-ang) * -.2 * (c ? 1 : 1) * 0, y: y + (.8 - .2 * Math.cos(leve * PI)) * ec, z: pz, ry, rz: leve > .02 ? (c ? -.22 : .22) * j : (c ? .1 : -.1), e: ec, c: leve > .1 ? p.s : p.c}); }
    }); for (const m of [corps, tetes, cheveux, bras, jambes]) m.fini();
    for (const v of autos) { const a = v.a + (t + 4) * (.42 - (v.d > 5 ? .07 : 0)); v.g.position.set(Math.cos(a) * v.d, .07 + Math.abs(Math.sin(t * 9 + v.a * 5)) * .015, Math.sin(a) * v.d); v.g.rotation.y = -a - PI / 2; v.g.userData.bras.rotation.x = Math.sin(t * 9 + v.a * 3) * .5 - .5; }
    if (feux) { let force = 0; bouquets.forEach((b, k) => { const s2 = t - b.t; for (let i = 0; i < N; i++) { const y = 1 - 2 * (i + .5) / N, rr = Math.sqrt(1 - y * y), g = i * 2.39996, idx = k * N + i;
        if (s2 < 0 || s2 > 2.2) { const m = s2 + .55; if (s2 < 0 && m > 0 && i < 7) etincelles.poser(idx, {x: b.x, y: M.mele(2, b.y, M.sortie(m / .55)) - i * .28, z: b.z, e: 1 - i * .12, c: '#FFE6A8'}); else etincelles.poser(idx, {e: 0}); continue; }
        const d = 4.6 * (1 - Math.exp(-s2 * 3.2)) * (.8 + .2 * ((i * 7919) % 10) / 10); etincelles.poser(idx, {x: b.x + Math.cos(g) * rr * d, y: b.y + y * d - 1.15 * s2 * s2, z: b.z + Math.sin(g) * rr * d, e: Math.max(0, 1.5 - s2 * .7) * (s2 > 1.2 && (i + Math.floor(t * 30)) % 3 === 0 ? .2 : 1), c: b.c}); }
        if (s2 >= 0 && s2 < .8) { force = Math.max(force, 1 - s2 / .8); lueur.color.set(b.c); lueur.position.set(b.x, b.y, b.z + 4); } }); etincelles.fini(); lueur.intensity = 75 * force; }
    const q = M.doux(M.part(t, 0, duree)), a = {largeurVue: 14, tour: 32, haut: 24, x: 0, y: 4, z: 0, focale: 30, ...cadre}, b = {...a, ...cadreFin}, c = {}; for (const k of Object.keys(b)) c[k] = M.mele(a[k] ?? 0, b[k], q);
    if (minuit != null && t > minuit) { const u = Math.exp(-(t - minuit) * 7); c.y += Math.sin(t * 95) * .05 * u; c.x += Math.cos(t * 81) * .05 * u; }
    kit.cadrer(c);
  }};
}
