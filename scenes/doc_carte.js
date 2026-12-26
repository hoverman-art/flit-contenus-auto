// « La carte vivante » : une vraie carte ancienne prend du relief sous l'appareil. À un endroit la guerre éclate (deux troupes se jettent l'une sur l'autre,
// des villes brûlent) ; d'un autre part un départ (un chef désigne la route, des navires la suivent). Tout est réglable : aucun lieu n'est écrit ici.
// `relief` et `relief-haut` : la carte, puis (bleu) la mer, (vert) la hauteur, (rouge) la distance à la côte. Les lieux sont en fractions de la carte.
import * as THREE from 'three';
import {decoupe, peinte, cielDeSalle, NOIR, PAPIER} from '/scenes/theatre.js';
import {trajet, amorti, secousse, fumee, feu, eclats, poussiere, corps, part, sortie, entree, rebond, borne, doux, hasard} from '/scenes/vivant.js';

const LARGE = 15;

async function lire(nom) {
  const i = new Image(); i.src = `/scenes/episodes/${nom}.webp`; await i.decode(); const c = document.createElement('canvas'); c.width = i.width; c.height = i.height; const x = c.getContext('2d', {willReadFrequently: true}); x.drawImage(i, 0, 0);
  return {l: i.width, h: i.height, d: x.getImageData(0, 0, i.width, i.height).data};
}

export async function creer(kit, o) {
  const {scene, camera, soleil, ciel, ambiance, developpe} = kit, id = o.id, H = await lire(`${id}/relief-haut`), P = LARGE * H.h / H.l, EL = 1.15;
  const pt = (u, v) => { const x = borne(u) * (H.l - 1), y = borne(v) * (H.h - 1), k = (Math.round(y) * H.l + Math.round(x)) * 4; return H.d[k + 1] / 255 * EL; };
  const X = (u) => (u - .5) * LARGE, Z = (v) => (v - .5) * P, lieu = ([u, v]) => new THREE.Vector3(X(u), pt(u, v), Z(v));
  // ---------- la lumière : un soir de guerre, froid dans l'ombre, braise sur les reliefs ----------
  kit.versSoleil.set(-8, 6.4, 6.5); kit.douceur = .7; kit.rayon = 9.5; kit.distance = 45; kit.ouverture = .1;
  soleil.shadow.bias = ciel.shadow.bias = -.0012; soleil.shadow.normalBias = ciel.shadow.normalBias = .02;
  Object.assign(developpe.vignette, {value: .55}); developpe.halo.value = .34; developpe.grain.value = .03; developpe.chaud.value = .85;
  const HOR = new THREE.Color('#6B3F2A'); scene.background = HOR; scene.fog = new THREE.Fog(HOR, 9, 24);
  // ---------- la carte ----------
  const T = await new THREE.TextureLoader().loadAsync(`/scenes/episodes/${id}/relief.webp`); T.colorSpace = THREE.SRGBColorSpace; T.anisotropy = 16;
  const C = await new THREE.TextureLoader().loadAsync(`/scenes/episodes/${id}/relief-haut.webp`); C.colorSpace = THREE.NoColorSpace;
  const NX = 640, NZ = Math.round(NX * H.h / H.l), geo = new THREE.PlaneGeometry(LARGE, P, NX, NZ); geo.rotateX(-Math.PI / 2); const p = geo.attributes.position, haut = new Float32Array(p.count);
  for (let i = 0; i < p.count; i++) { const x = p.getX(i) / LARGE + .5, z = p.getZ(i) / P + .5; haut[i] = pt(x, z); }
  const mat = new THREE.MeshStandardMaterial({map: T, roughness: .95}), u = {carte: {value: C}, temps: {value: 0}, pousse: {value: 1}, feuA: {value: new THREE.Vector4(0, 0, 0, 0)}};
  mat.onBeforeCompile = (s) => { Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vMonde;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvMonde = position;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nuniform sampler2D carte; uniform float temps; uniform vec4 feuA; varying vec3 vMonde; float merIci = 0.;')
      .replace('#include <map_fragment>', `#include <map_fragment>
        vec3 ca = texture2D(carte, vMapUv).rgb; merIci = ca.b;
        diffuseColor.rgb = mix(diffuseColor.rgb * vec3(1.04, .98, .88), diffuseColor.rgb * vec3(.40, .60, .74), merIci);
        float ourlet = smoothstep(.5, 1., sin(ca.r * 26. - temps * 3.2)) * (1. - smoothstep(.0, .42, ca.r)) * smoothstep(.55, .95, merIci); diffuseColor.rgb += ourlet * vec3(.24, .27, .26);
        float brule = feuA.w * (1. - smoothstep(.15, 1., length((vMonde.xz - feuA.xy) / feuA.z) + .22 * sin(vMonde.x * 9.) * sin(vMonde.z * 11.))); diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(.34, .22, .17), brule * (1. - merIci));`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = mix(roughness, .28, merIci);')
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
        { vec2 q = vMonde.xz; float a = sin(q.x * 9. + temps * 1.7 + 1.3 * sin(q.y * 5.)) + .6 * sin(q.y * 14. - temps * 2.1 + q.x * 6.) + .4 * sin((q.x + q.y) * 27. + temps * 3.); float b = cos(q.y * 10. + temps * 1.5 + 1.1 * sin(q.x * 6.)) + .5 * sin(q.x * 19. - temps * 2.6);
          normal = normalize(normal + merIci * .10 * (viewMatrix * vec4(a, 0., b, 0.)).xyz); }`); };
  const carte = new THREE.Mesh(geo, mat); carte.castShadow = carte.receiveShadow = true; scene.add(carte);
  const table = new THREE.Mesh(new THREE.PlaneGeometry(90, 90).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({color: '#2A3A42', roughness: 1})); table.position.y = -.12; table.receiveShadow = true; scene.add(table);

  // ---------- la guerre ----------
  const G = lieu(o.guerre.lieu), tg = o.guerre.quand, taille = o.guerre.taille || 1.5, face = o.guerre.regarde || 0;
  const troupe = async (nom, cote, miroir) => { const d = corps(await decoupe(`${id}/${nom}`, {h: taille, gris: 0, epaisseur: .05, miroir: false})); const g = new THREE.Group(); if (miroir) d.scale.x = -1; d.position.y = 0; g.add(d); g.rotation.y = face; scene.add(g); return {g, d, cote}; };
  const A = await troupe(o.guerre.a, -1, o.guerre.miroirA), B = await troupe(o.guerre.b, 1, o.guerre.miroirB), rangs = [];
  for (const [t, dz, dx, q] of [[A, -.42, -.35, 1], [B, -.42, .35, 1]]) { const r = await troupe(t === A ? o.guerre.a : o.guerre.b, t.cote, t === A ? o.guerre.miroirA : o.guerre.miroirB); rangs.push({...r, dz, dx}); }
  const villes = (o.guerre.villes || []).map((q) => lieu(q)), F = feu(kit, villes.map((q, i) => ({x: q.x, y: q.y, z: q.z, de: tg - .1 + i * .16, taille: [.42, .34, .3, .26][i % 4]})), {lumiere: 11}); scene.add(F);
  const fu = fumee(kit, villes.map((q, i) => ({x: q.x, y: q.y + .35, z: q.z, de: tg - .05 + i * .16, n: 30, taille: [.8, .66, .58, .5][i % 4], vent: 1.1, haut: 3.1})), {clair: '#D8C3AC', sombre: '#6A564A', vie: 2.3, lueur: .22}); scene.add(fu);
  const choc = tg + .42, bas = G.clone(); bas.y += taille * .55;
  const E = eclats(90, {x: bas.x, y: bas.y, z: bas.z + .1, de: choc, force: 3.4, gravite: 7, taille: .02, couleur: '#FFA048', lueur: 2.4, vie: .8, ouvert: 1.1, vers: [0, .5, .3]}), pous = fumee(kit, [{x: G.x, y: G.y + .05, z: G.z - .1, de: choc - .06, n: 10, taille: .3, vent: 0, haut: .3, jusqua: choc + .5}], {clair: '#E9DBC0', sombre: '#A48F72', graine: 31, vie: 1.1}); scene.add(E, pous);

  // ---------- le départ : la ville, le chef, la route, les navires ----------
  const D = lieu(o.depart.lieu), td = o.depart.quand, ch = o.depart.chef; let temple = null, chef = null;
  if (o.depart.image) { temple = await decoupe(`${id}/${o.depart.image}`, {h: 1.15, gris: 0, epaisseur: .08}); temple.position.copy(D).add(new THREE.Vector3(.42, 0, -.2)); temple.traverse((m) => { m.receiveShadow = false; }); scene.add(temple); }
  if (ch) { chef = corps(await decoupe(`${id}/${ch.image}`, {h: 1.75, gris: 0, epaisseur: .05})); const g = new THREE.Group(); if (ch.miroir) chef.scale.x = -1; g.add(chef); g.position.copy(D).add(new THREE.Vector3(-.25, 0, .42)); scene.add(g); chef.g = g; }
  const route = new THREE.CatmullRomCurve3((o.depart.route || []).map(([a, b]) => new THREE.Vector3(X(a), .045, Z(b)))), nt = 34, tirets = new THREE.InstancedMesh(new THREE.BoxGeometry(1, .035, .085), new THREE.MeshStandardMaterial({color: '#C4161C', roughness: .8, emissive: '#C4161C', emissiveIntensity: .35}), nt); tirets.castShadow = tirets.receiveShadow = true; tirets.frustumCulled = false; scene.add(tirets);
  const nav = []; for (const [k, dt, dz, e] of [[0, 0, 0, 1], [1, .42, .46, .8], [2, .62, -.34, .7]]) { if (!o.depart.navire) break; const d = await decoupe(`${id}/${o.depart.navire}`, {h: (o.depart.navireH || .95) * e, gris: 0, epaisseur: .05, seuil: .4}); const g = new THREE.Group(); g.add(d); scene.add(g); nav.push({g, dt, dz, e, k}); }
  const V = 4, sill = new THREE.InstancedMesh(new THREE.CircleGeometry(.5, 20).rotateX(-Math.PI / 2), new THREE.MeshStandardMaterial({color: '#EAF0EC', roughness: .6, transparent: true, opacity: .3, depthWrite: false}), nav.length * 26); sill.frustumCulled = false; scene.add(sill);
  const J = trajet(o.appareil), po = poussiere(70, {l: 10, h: 5, p: 8, y: 2.6, taille: .02, couleur: '#FFB070', lueur: .8, camera}); scene.add(po);
  const q = new THREE.Object3D(), av = (t, n) => borne(doux(part(t, td + .25 + n.dt, o.depart.duree || 2.6)) * .97);

  const maj = (t) => {
    const c = J(t), sec = secousse(t, choc, .1) + secousse(t, choc, .05, 57), a = THREE.MathUtils.degToRad(c.tour), h = THREE.MathUtils.degToRad(c.haut);
    camera.fov = c.focale || 30; camera.near = .3; camera.far = 120; camera.up.set(Math.sin(c.roule || 0), 1, 0);
    const cx = X(c.u) , cz = Z(c.v), cy = c.y || 0; camera.position.set(cx + c.d * Math.sin(a) * Math.cos(h) + sec, cy + c.d * Math.sin(h) + sec * .7, cz + c.d * Math.cos(a) * Math.cos(h)); camera.lookAt(cx + sec * .5, cy, cz); kit.cible.set(cx, 0, cz); kit.mise = c.d * (c.net || 1);
    scene.fog.near = c.d * .95; scene.fog.far = c.d * 1.05 + 11;
    u.temps.value = t; u.feuA.value.set(G.x, G.z, 2.3, sortie(part(t, tg - .1, 1.4)));
    HOR.set('#8C8578').lerp(new THREE.Color('#5A2A18'), doux(part(t, tg - .25, .5)) * (1 - doux(part(t, td - .35, .8)))).lerp(new THREE.Color('#B98A55'), doux(part(t, td - .35, .8))); scene.fog.color.copy(HOR);
    const nuit = doux(part(t, tg - .25, .5)), jour = doux(part(t, td - .35, .8));                // la lumière change deux fois : la braise de la guerre, puis l'or du départ
    soleil.color.set('#FFE7C4').lerp(new THREE.Color('#FF9A5A'), nuit * (1 - .8 * jour)); soleil.intensity = 4.2 - 1.7 * nuit + 1.9 * jour; ciel.color.set('#AFC2E6'); ciel.intensity = 1.0 - .3 * nuit + .1 * jour; ambiance.color.set('#9FB0D0'); ambiance.groundColor.set('#5A4638'); ambiance.intensity = .38; developpe.exposition.value = .92 * (1 + .5 * Math.max(0, secousse(t, choc, .5, 3)));
    // les troupes se dressent, reculent d'un pas, puis se jettent l'une sur l'autre ; après le choc elles tiennent, épaule contre épaule
    const lever = (k) => -Math.PI / 2 * (1 - rebond(part(t, tg - .04 + k, .3)));
    for (const r of [A, B, ...rangs]) { const k = r.dz ? .08 : 0, elan = doux(part(t, tg - .02 + k, .22)), charge = entree(part(t, tg + .18 + k, .26)), tient = t > choc ? .07 * Math.sin((t - choc) * 7 + r.cote + k * 20) * Math.exp(-.35 * (t - choc)) : 0, recul = secousse(t, choc, .16, 15), s = r.cote, ec = taille * (o.guerre.ecart || .5);
      const loin = s * (ec + 1.15 + .22 * elan - 1.37 * charge) + (r.dx || 0) + s * Math.abs(recul) + tient, cs = Math.cos(face), sn = Math.sin(face), dz = r.dz || 0, x = G.x + loin * cs + dz * sn, z = G.z - loin * sn + dz * cs;
      r.g.position.set(x, pt(x / LARGE + .5, z / P + .5) - .03, z); r.g.rotation.set(0, face, 0); r.g.rotateX(lever(k)); r.g.visible = t > tg - .04 + k; const sens = r.d.scale.x < 0 ? -1 : 1;
      r.d.pose({penche: -s * sens * (.16 * charge - .07 * elan * (1 - charge) + .05 * tient), souffle: Math.sin(t * 9 + s)}); r.d.position.y = Math.abs(Math.sin(t * 15 + k * 30)) * .05 * charge * (t < choc ? 1 : .35); }
    F.maj(t); fu.maj(t); E.maj(t); pous.maj(t); po.maj(t);
    if (temple) { temple.rotation.x = -Math.PI / 2 * (1 - amorti(part(t, td, .9) * 1.4)); temple.visible = t > td; }
    if (chef) { const tc = ch.quand; chef.g.rotation.x = -Math.PI / 2 * (1 - amorti(part(t, tc - .3, .9) * 1.4)); chef.g.visible = t > tc - .3; chef.pose({penche: .05 * Math.sin(t * 2.2), avance: .12 * sortie(part(t, tc + .1, .35)) * (chef.scale.x < 0 ? 1 : -1), souffle: Math.sin(t * 5)}); }
    for (let i = 0; i < nt; i++) { const w = (i + .5) / nt, v = rebond(part(t, td + .12 + w * (o.depart.trace || 1.3), .22)); const a_ = route.getPointAt(w), b_ = route.getTangentAt(w); q.position.copy(a_); q.position.y = Math.max(.05, pt(a_.x / LARGE + .5, a_.z / P + .5) + .04) + .5 * (1 - v) * (v > 0 ? 1 : 0); q.rotation.set(0, Math.atan2(-b_.z, b_.x), 0); q.scale.set(Math.max(1e-4, v * route.getLength() / nt * .6), v || 1e-4, v || 1e-4); q.updateMatrix(); tirets.setMatrixAt(i, q.matrix); } tirets.instanceMatrix.needsUpdate = true;
    nav.forEach((n) => { const w = av(t, n), a_ = route.getPointAt(borne(w * .84 + .08)), app = amorti(part(t, td + n.dt - .05, .7) * 1.3); n.g.position.set(a_.x, -.05 + .035 * Math.sin(t * 6 + n.k * 2), a_.z + n.dz); n.g.scale.setScalar(Math.max(1e-4, app)); const vers = Math.atan2(camera.position.x - a_.x, camera.position.z - a_.z); n.g.rotation.set(0, vers * .7, .07 * Math.sin(t * 5 + n.k * 1.7) - .05, 'YXZ');
      for (let i = 0; i < 26; i++) { const ne = part(t, td + n.dt, .1) * 1, age = ((t * 1.9 + i / 26) % 1), w2 = av(t - age * .95, n), b_ = route.getPointAt(borne(w2 * .84 + .08)); q.position.set(b_.x + .18 * n.e, .02 + i * .0004, b_.z + n.dz + (i % 2 ? 1 : -1) * age * .16); q.rotation.set(0, 0, 0); const s = ne * n.e * (.1 + .3 * age) * (1 - age) * 1.5; q.scale.set(Math.max(1e-4, s * 1.7), 1, Math.max(1e-4, s * .5)); q.updateMatrix(); sill.setMatrixAt(n.k * 26 + i, q.matrix); } }); sill.instanceMatrix.needsUpdate = true;
  };
  return {maj, passe: (k, n) => { const z = Math.sqrt(1 - (k + .5) / n * .9), r = Math.sqrt(1 - z * z), g = k * 2.39996 + 1.1; ciel.position.copy(kit.cible).add(new THREE.Vector3(Math.cos(g) * r, z, Math.sin(g) * r + .2).multiplyScalar(kit.distance)); }};
}
