// La fin : le castor cube sur la scène de papier, et le nom de l'application.
import * as T from '/scenes/theatre.js';
export async function creer(kit, o, M) {
  const {scene, THREE} = kit, flit = o.flit ?? 1.2, pose = (g, x, y, z) => { g.position.set(x, y, z); scene.add(g); return g; };
  await T.boite(kit, {lune: {x: 0, y: 1.2, r: 3.5}});
  const dec = new ImageDecoder({type: 'image/webp', data: await (await fetch(`/scenes/castor/${o.pose || 'happy'}.webp`)).arrayBuffer()}); await dec.tracks.ready;
  const vues = []; for (let i = 0; i < dec.tracks.selectedTrack.frameCount; i++) { const {image} = await dec.decode({frameIndex: i}), c = document.createElement('canvas'); c.width = c.height = 480; c.getContext('2d').drawImage(image, 0, 0); image.close(); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; vues.push(t); }
  const mat = new THREE.MeshStandardMaterial({map: vues[0], transparent: true, alphaTest: .35, roughness: .8, emissive: '#ffffff', emissiveMap: vues[0], emissiveIntensity: .22}), cas = new THREE.Mesh(new THREE.PlaneGeometry(4.8, 4.8).translate(0, 2.4, 0), mat); cas.castShadow = true; pose(cas, 0, -2.4, .2);
  pose(T.neige(12, 4.4, 61), 0, -5.7, -1.4); pose(T.neige(11, 2.1, 62), 0, -5.6, 1.3);
  for (const [x, z, h, s] of [[-3.3, -3.4, 6.2, 1], [3.3, -3.8, 7, 2], [-2.1, -4.6, 5, 3], [2.0, -5, 5.6, 4], [-3.3, 2.2, 3.8, 5], [3.3, 2.5, 4.2, 6]]) pose(T.sapin(h, s, z > 0 ? {ton: '#2F2C2B'} : {}), x, z > 0 ? -5.9 : -3.4, z);
  const a = T.mot('Flit', {h: 1.75, couleur: T.ROUGE, marge: .17, epaisseur: .2}), b = T.etiquette('Quiz de culture générale', {h: .55}); pose(a, 0, 3.05, .5); pose(b, 0, 1.78, .75); a.add(T.fil(-1, .8, -.2), T.fil(1, .8, -.2));
  const f = T.flocons(130, {graine: 51}); scene.add(f);
  return {passe: T.cielDeSalle(kit), maj(t) {
    f.maj(t); mat.map = mat.emissiveMap = vues[Math.floor(Math.round(Math.max(0, t) * 30) / 30 * 25) % vues.length]; cas.scale.setScalar(Math.max(.01, M.rebond(M.part(t, .05, .45))));
    const c = T.tombe(t, flit - .4, 6, .5); a.position.y = 3.05 + c.y; a.rotation.z = c.r * 1.4 + .012 * Math.sin(t * 2); const p = M.part(t, flit + .15, .35); b.visible = p > 0; b.scale.setScalar(Math.max(.01, M.rebond(p))); b.rotation.z = -.02;
    T.appareil(kit, {x: 0, y: -.1, vue: 10.2 - .15 * t, dx: -1.2 + .45 * t, dy: .3, net: .3});
  }};
}
