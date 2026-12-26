// Le mois en cubes. Des jours éclatent (ou sont avalés par la plaque) ; un jour se répète.
// Attention au sens : en 1582, la semaine a continué (dimanche 9, lundi 20), les jours suivants glissent donc pour refermer le trou (`ferme`). Aux
// Samoa en 2011, le 31 est resté un samedi : le trou reste ouvert, jamais de `ferme`. En 1892, le lundi 4 s'est répété et le 5 est resté un mardi :
// le double se pose SUR le 4, rien ne se décale.
// Réglages : titre, premier (0 = lundi), jours, efface [jours], aDire (instants d'éclat, un par jour ou un seul), ferme (instant), double, tDouble,
//            allume (jour surligné au début), entree (durée de la pose des cases), cadre {largeurVue, tour, haut}, cadreFin, avale (instant où le jour effacé s'enfonce au lieu d'éclater), pieces (instant où des pièces tombent dans le trou).
export function creer(kit, r, M) {
  const {THREE, scene} = kit, C = M.COULEURS;
  const {titre = 'DÉCEMBRE 2011', premier = 3, jours = 31, efface = [], instants = [1.6], ferme = 999, double = null, tDouble = 1.4, allume = null,
         entree = .9, duree = 5, cadre = {}, cadreFin = {}, nuit = false, pieces = null, avale = null} = r;
  scene.background = new THREE.Color(nuit ? '#18233F' : '#8FC1EA');
  kit.versSoleil.set(-7, 13, 5); kit.rayon = 9;
  if (nuit) { kit.soleil.color.set('#BFD0FF'); kit.soleil.intensity = 1.3; kit.ciel.intensity = .8; kit.ambiance.intensity = .35; }
  const sol = M.cube(200, 1, 200, nuit ? '#24345F' : '#A9D0EF', {r: 0, ombre: false}); sol.position.y = -1.06; scene.add(sol);
  const rangees = Math.ceil((premier + jours + (double ? 1 : 0)) / 7), pas = 1.12;
  const place = (n) => { const k = premier + n - 1; return [(k % 7 - 3) * pas, 0, (Math.floor(k / 7) - (rangees - 1) / 2) * pas]; };
  const socle = M.cube(7 * pas + .5, .5, rangees * pas + 2.7, C.brique, {r: .16}); socle.position.set(0, -.3, -.85); scene.add(socle);
  const dessus = M.cube(7 * pas + .2, .12, rangees * pas + 2.4, C.papier, {r: .06}); dessus.position.set(0, -.04, -.85); scene.add(dessus);
  const t0 = M.texte(titre, {l: 7.2, ratio: 6, taille: .92, couleur: C.encre}); t0.rotation.x = -Math.PI / 2; t0.position.set(0, .035, -rangees * pas / 2 - 1.12); scene.add(t0);
  const alea = M.hasard(7);
  const COTE = 5, N = COTE ** 3, geoEclat = M.forme(.19, .19, .19, .03);
  const cases = [];
  for (let n = 1; n <= jours; n++) {
    const parti = efface.includes(n);
    const g = M.cube(1, .72, 1, n === allume || parti ? C.jaune : (premier + n - 1) % 7 >= 5 ? '#F0E3C0' : C.blanc, {r: .1});
    const c = M.texte(n, {l: .84, taille: .74, couleur: parti || n === allume ? C.encre : (premier + n - 1) % 7 >= 5 ? C.brique : C.encre}); c.rotation.x = -Math.PI / 2; c.position.y = .365; g.add(c);
    const recule = efface.filter((e) => e < n).length, fin = (premier + n - 1 - recule) % 7 >= 5, avant7 = (premier + n - 1) % 7 >= 5; let autre = null;
    if (ferme < 900 && !parti && fin !== avant7) { autre = M.texte(n, {l: .84, taille: .74, couleur: fin ? C.brique : C.encre}); autre.rotation.x = -Math.PI / 2; autre.position.y = .365; autre.visible = false; g.add(autre); }
    scene.add(g);
    const k = efface.indexOf(n);
    const o = {n, g, c, autre, mat: autre && M.matiere(fin ? '#F0E3C0' : C.blanc), mat0: g.material, parti, t: parti ? (instants[k] ?? instants[0] + k * .14) : null, retard: alea() * .25, avant: efface.filter((e) => e < n).length};
    if (parti) {
      o.eclats = M.essaim(N, geoEclat, new THREE.MeshStandardMaterial({roughness: .6})); scene.add(o.eclats); o.v = [];
      for (let i = 0; i < N; i++) {
        const x = (i % COTE - 2) * .195, y = (Math.floor(i / COTE) % COTE - 2) * .14, z = (Math.floor(i / COTE / COTE) - 2) * .195;
        const a = Math.atan2(z, x) + (alea() - .5), f = 1.2 + alea() * 3.4;
        o.v.push({x, y, z, vx: Math.cos(a) * f, vy: 4.2 + alea() * 6.5, vz: Math.sin(a) * f, rx: (alea() - .5) * 14, rz: (alea() - .5) * 14, c: alea() < .7 ? C.jaune : alea() < .5 ? C.orange : C.encre});
      }
    }
    cases.push(o);
  }
  let copie = null;
  if (double) { copie = M.cube(1, .72, 1, C.orange, {r: .1}); const c = M.texte(double, {l: .84, taille: .74}); c.rotation.x = -Math.PI / 2; c.position.y = .365; copie.add(c); scene.add(copie); }
  let sous = null, chutes = [];
  if (pieces != null) { sous = M.essaim(26, new THREE.CylinderGeometry(.2, .2, .07, 28), new THREE.MeshStandardMaterial({color: '#F7B52C', roughness: .28, metalness: .55, emissive: '#7A4A00', emissiveIntensity: .5})); scene.add(sous);
    const [x, , z] = place(efface[0]); for (let i = 0; i < 26; i++) { const an = alea() * 6.28, d = Math.sqrt(alea()) * .27; chutes.push({x: x + Math.cos(an) * d, z: z + Math.sin(an) * d, y: .06 + Math.floor(i / 3.4) * .078, t: pieces + i * .062, r: alea() * 6}); } }
  return {maj(t) {
    chutes.forEach((p, i) => { const q = M.part(t, p.t, .5), h = (1 - M.chute(q)) * 6.5; sous.poser(i, {x: p.x, y: p.y + h, z: p.z, rx: (1 - q) * p.r, rz: (1 - q) * p.r * .6 + Math.sin(i * 7) * .08, e: q > 0 ? 1 : 0}); }); if (sous) sous.fini();
    for (const o of cases) {
      const e = M.part(t, (o.n % 7) * .03 + Math.floor((premier + o.n - 1) / 7) * .05 + o.retard * .4 - (1 - entree), .5);
      let [x, , z] = place(o.n), y = .38 + (1 - M.chute(e)) * 7;
      if (o.parti) {
        const s = t - o.t, tremble = M.part(t, o.t - .7, .7);
        o.g.visible = s < 0; o.eclats.visible = s >= 0 && s < 3;
        if (avale != null) { const v = M.part(t, avale - .55, .55), w = M.entree(M.part(t, avale, .5)); o.eclats.visible = false; o.g.visible = w < 1; o.g.rotation.set(0, Math.sin(t * 47) * .07 * v * (1 - w), 0); y += Math.sin(v * Math.PI / 2) * .45 * (1 - w) - w * 1.35; }
        else if (s < 0) { o.g.rotation.set(Math.sin(t * 61) * .09 * tremble, 0, Math.cos(t * 53) * .09 * tremble); y += tremble * .35 + Math.abs(Math.sin(t * 40)) * .06 * tremble; }
        else if (s < 3) {
          o.v.forEach((p, i) => {
            const fin = M.part(s, 1.1, 1.1);
            let py = .75 + p.y + p.vy * s - 9 * s * s, bas = -.42 + .1; if (Math.abs(x + p.x + p.vx * s) < 4.1 && Math.abs(z + p.z + p.vz * s + .5) < rangees * pas / 2 + 1) bas = .12;
            const sol_ = py < bas; o.eclats.poser(i, {x: x + p.x + p.vx * Math.min(s, 1.4), y: Math.max(py, bas), z: z + p.z + p.vz * Math.min(s, 1.4), rx: sol_ ? 0 : p.rx * s, rz: sol_ ? 0 : p.rz * s, e: 1 - M.entree(fin), c: p.c});
          }); o.eclats.fini();
        }
      } else if (o.avant) {                                     // le trou se referme : la case saute jusqu'à la place du jour disparu
        const q = M.doux(M.part(t, ferme + (o.n - efface[efface.length - 1] - 1) * .1, .55)), [x2, , z2] = place(o.n - o.avant);
        x = M.mele(x, x2, q); z = M.mele(z, z2, q); y += Math.sin(q * Math.PI) * .9;
        if (o.autre) { o.autre.visible = q > .5; o.c.visible = q <= .5; o.g.material = q > .5 ? o.mat : o.mat0; }
      }
      o.g.position.set(x, y, z);
      if (double && o.n === double) {
        const q = M.part(t, tDouble, .6), h = q < .45 ? M.sortie(q / .45) * 1.9 : 1.9 - (1.9 - .74) * M.entree((q - .45) / .55), tasse = Math.exp(-Math.max(0, t - tDouble - .6) * 14) * (t > tDouble + .6 ? .16 : 0);
        copie.visible = q > 0; copie.position.set(x, y + h - tasse * .5, z); copie.rotation.y = M.doux(q) * Math.PI * 2; o.g.scale.y = 1 - tasse;
      }
    }
    const q = M.doux(M.part(t, 0, duree)), a = {largeurVue: 9.6, tour: 24, haut: 48, x: 0, z: 0, ...cadre}, b = {...a, ...cadreFin};
    const c = {}; for (const k of Object.keys(b)) c[k] = M.mele(a[k] ?? 0, b[k], q);
    const choc = efface.length ? Math.max(0, 1 - Math.abs(t - instants[0] - .12) / .22) : 0;
    c.x += Math.sin(t * 90) * .05 * choc; c.y = (c.y || 0) + Math.cos(t * 77) * .05 * choc;
    kit.cadrer(c);
  }};
}
