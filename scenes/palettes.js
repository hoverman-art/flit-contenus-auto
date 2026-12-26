// Le tableau à palettes d'une gare, qui tourne lettre par lettre. Chaque palette bascule vraiment : la moitié haute tombe sur la moitié basse.
// Réglages : etapes [{t, mot, nombre}] (la première est affichée au départ), titre, tremble (instant d'une secousse), cadre, cadreFin, duree.
export function creer(kit, r, M) {
  const {THREE, scene} = kit, C = M.COULEURS, {etapes, titre = '', tremble = null, duree = 4, cadre = {}, cadreFin = {}, colonnes = 8} = r;
  scene.background = new THREE.Color('#22305A'); kit.versSoleil.set(-4, 7, 10); kit.rayon = 8; kit.soleil.intensity = 3.3; kit.ciel.intensity = .7; kit.ambiance.intensity = .35;
  const ALPHABET = ' ABCDEFGHIJKLMNOPQRSTUVWXYZÉ0123456789', L = 1, H = 1.62, PAS = 1.08;
  const tableau = new THREE.Group(); scene.add(tableau);
  const mur = M.cube(60, 60, 1, '#3E63B8', {r: 0, ombre: false}); mur.position.z = -1.6; scene.add(mur);
  const cadre3d = M.cube(colonnes * PAS + .8, 5.6, .7, '#26335F', {r: .22}); cadre3d.position.z = -.5; tableau.add(cadre3d);
  const bord = M.cube(colonnes * PAS + 1.15, 5.95, .5, C.jaune, {r: .3}); bord.position.z = -.62; tableau.add(bord);
  const texture = new Map();
  const moitie = (car, haut, jaune) => {
    const cle = car + haut + jaune; if (texture.has(cle)) return texture.get(cle);
    const c = document.createElement('canvas'); c.width = 200; c.height = 162; const x = c.getContext('2d');
    x.fillStyle = haut ? '#1B2036' : '#20263F'; x.fillRect(0, 0, 200, 162);
    x.fillStyle = jaune ? C.jaune : '#FBF7EF'; x.font = '900 262px Nunito'; x.textAlign = 'center'; x.textBaseline = 'middle'; x.fillText(car, 100, haut ? 176 : 14);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    const m = new THREE.MeshStandardMaterial({map: t, roughness: .55, side: THREE.FrontSide}); texture.set(cle, m); return m;
  };
  const geo = new THREE.PlaneGeometry(L, H / 2 - .02), noir = M.matiere('#0C1122', {});
  const cellules = [];
  const cellule = (x, y, jaune, suite) => {
    const g = new THREE.Group(); g.position.set(x, y, 0); tableau.add(g);
    const dos = M.cube(L + .02, H + .04, .22, '#0C1122', {r: .05}); dos.position.z = -.16; g.add(dos);
    const haut = new THREE.Mesh(geo), bas = new THREE.Mesh(geo); haut.position.y = H / 4 + .005; bas.position.y = -H / 4 - .005; haut.position.z = bas.position.z = -.03; g.add(haut, bas);
    const axe = new THREE.Group(); axe.position.z = 0; g.add(axe);
    const devant = new THREE.Mesh(geo), derriere = new THREE.Mesh(geo); devant.position.y = H / 4 + .005; derriere.position.y = H / 4 + .005; derriere.rotation.set(Math.PI, 0, 0); axe.add(devant, derriere);
    for (const m of [haut, bas, devant]) m.receiveShadow = true; devant.castShadow = true;
    // la suite des caractères : de l'étape k à la k+1, la palette passe par quelques lettres
    const pas = [];
    for (let k = 1; k < suite.length; k++) {
      const a = ALPHABET.indexOf(suite[k - 1].c), b = ALPHABET.indexOf(suite[k].c); if (a === b) continue;
      const n = 3 + Math.floor(suite[k].alea * 3), debut = suite[k].t + suite[k].retard;
      for (let j = 0; j < n; j++) { const de = j ? pas[pas.length - 1].vers : suite[k - 1].c; const vers = j === n - 1 ? suite[k].c : ALPHABET[1 + Math.floor((a * 7 + b * 3 + j * 11) % 26)]; pas.push({t: debut + j * .075, d: j === n - 1 ? .13 : .075, de, vers}); }
    }
    cellules.push({haut, bas, devant, derriere, axe, pas, premier: suite[0].c, jaune});
  };
  const alea = M.hasard(5), centre = (m, n) => { const v = Math.floor((n - m.length) / 2); return (' '.repeat(v) + m).padEnd(n); };
  for (let i = 0; i < colonnes; i++) cellule((i - (colonnes - 1) / 2) * PAS, 1.12, false, etapes.map((e) => ({t: e.t || 0, c: centre(e.mot, colonnes)[i], alea: alea(), retard: i * .035})));
  for (let i = 0; i < 2; i++) cellule((i - .5) * PAS, -1.12, true, etapes.map((e) => ({t: e.t || 0, c: String(e.nombre)[i], alea: alea(), retard: .12 + i * .05})));
  if (titre) { const t = M.texte(titre, {l: 7, ratio: 9, taille: .8, couleur: C.papier}); t.position.set(0, 3.55, .3); scene.add(t); }
  return {maj(t) {
    for (const c of cellules) {
      const j = c.pas.findLastIndex((p) => t >= p.t), p = c.pas[j];
      const de = p ? p.de : c.premier, vers = p ? p.vers : c.premier, q = p ? M.entree(M.part(t, p.t, p.d)) : 1;
      c.haut.material = moitie(vers, true, c.jaune); c.bas.material = moitie(q >= 1 ? vers : de, false, c.jaune);
      c.axe.visible = q < 1; if (q < 1) { c.devant.material = moitie(de, true, c.jaune); c.derriere.material = moitie(vers, false, c.jaune); c.axe.rotation.x = q * Math.PI; }
    }
    const s = tremble == null ? 0 : Math.max(0, 1 - Math.abs(t - tremble - .1) / .32) * (t > tremble - .05 ? 1 : 0);
    tableau.rotation.z = Math.sin(t * 71) * .022 * s; tableau.position.set(Math.sin(t * 83) * .12 * s, Math.cos(t * 67) * .1 * s, 0);
    const q = M.doux(M.part(t, 0, duree)), a = {largeurVue: 10.4, tour: -14, haut: 6, x: 0, y: 0, z: 0, ...cadre}, b = {...a, ...cadreFin}, c = {};
    for (const k of Object.keys(b)) c[k] = M.mele(a[k] ?? 0, b[k], q); kit.cadrer(c);
  }};
}
