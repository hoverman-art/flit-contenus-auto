// Le moteur des plans procéduraux (documentaires, 25/12/2026) : Three.js calcule chaque image à un instant exact `t`, sans horloge ni hasard
// (même épisode, mêmes images). Chaque image est la moyenne de N passes : l'appareil bouge d'une fraction de pixel (bords lisses), le soleil
// se déplace sur un disque (ombres douces), une lumière du ciel change de direction (creux assombris), et le temps avance d'un demi intervalle
// (flou de mouvement réel). Une scène est un module `scenes/<nom>.js` qui exporte `creer(kit, reglages)` et rend {maj(t)}.
import * as THREE from 'three';
import {RoundedBoxGeometry} from '/vendor/three/RoundedBoxGeometry.js';

export const COULEURS = {encre: '#161D33', nuit: '#22305A', papier: '#FBF7EF', orange: '#F39B18', jaune: '#FAC738', sable: '#DCD3AE', vert: '#2F9E6E',
  sapin: '#1F6E52', bleu: '#3E7BD6', mer: '#2A6FB0', rouge: '#E2553D', brique: '#C8743B', gris: '#8C93A8', blanc: '#FFFFFF'};

// ---------- fonctions du temps : toujours les mêmes valeurs pour le même t ----------
export const borne = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x));
export const part = (t, debut, duree) => borne((t - debut) / duree);              // 0 avant, 1 après
export const doux = (x) => x * x * (3 - 2 * x);
export const sortie = (x) => 1 - Math.pow(1 - x, 3);
export const entree = (x) => x * x * x;
export const rebond = (x) => { const c = 1.70158; return x <= 0 ? 0 : x >= 1 ? 1 : 1 + (c + 1) * Math.pow(x - 1, 3) + c * Math.pow(x - 1, 2); };
export const chute = (x) => { const n = 7.5625, d = 2.75; return x < 1 / d ? n * x * x : x < 2 / d ? n * (x -= 1.5 / d) * x + .75 : x < 2.5 / d ? n * (x -= 2.25 / d) * x + .9375 : n * (x -= 2.625 / d) * x + .984375; };
export const mele = (a, b, x) => a + (b - a) * x;
export function hasard(graine) {
  let a = graine >>> 0;
  return () => { a |= 0; a = a + 0x6D2B79F5 | 0; let t = Math.imul(a ^ a >>> 15, 1 | a); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; };
}

// ---------- matières et formes ----------
const matieres = new Map();
export function matiere(couleur, o = {}) {
  const cle = couleur + JSON.stringify(o);
  if (!matieres.has(cle)) {
    matieres.set(cle, new THREE.MeshStandardMaterial({color: couleur, roughness: o.rugueux ?? .62, metalness: o.metal ?? 0,
      emissive: o.lueur ? (o.couleurLueur || couleur) : '#000', emissiveIntensity: o.lueur || 0, transparent: o.opacite != null, opacity: o.opacite ?? 1}));
  }
  return matieres.get(cle);
}
const formes = new Map();
export function forme(l, h, p, r = .08) {
  const cle = [l, h, p, r].join();
  if (!formes.has(cle)) formes.set(cle, r ? new RoundedBoxGeometry(l, h, p, 3, Math.min(r, l / 2.01, h / 2.01, p / 2.01)) : new THREE.BoxGeometry(l, h, p));
  return formes.get(cle);
}
export function cube(l, h, p, couleur, o = {}) {
  const m = new THREE.Mesh(forme(l, h, p, o.r ?? .08), o.matiere || matiere(couleur, o));
  m.castShadow = o.ombre ?? true; m.receiveShadow = true;
  return m;
}
export function groupe(...enfants) { const g = new THREE.Group(); enfants.forEach((e) => g.add(e)); return g; }

/** Un texte peint sur un plan transparent (chiffre d'une case, nom d'un lieu). `l` : largeur du plan ; la hauteur suit `ratio`. */
export function texte(t, {l = 1, ratio = 1, taille = .62, couleur = '#161D33', graisse = 900, lueur = 0, fond = null} = {}) {
  const W = 512, H = Math.round(512 / ratio);
  const c = document.createElement('canvas'); c.width = W; c.height = H;
  const x = c.getContext('2d');
  if (fond) { x.fillStyle = fond; x.beginPath(); x.roundRect(0, 0, W, H, H * .28); x.fill(); }
  x.fillStyle = couleur; x.textAlign = 'center'; x.textBaseline = 'middle';
  const lignes = String(t).split('\n');
  let px = taille * H / Math.max(1, lignes.length * .92);
  x.font = `${graisse} ${px}px Nunito`;
  const large = Math.max(...lignes.map((s) => x.measureText(s).width));
  if (large > W * .9) { px *= W * .9 / large; x.font = `${graisse} ${px}px Nunito`; }
  lignes.forEach((s, i) => x.fillText(s, W / 2, H / 2 + (i - (lignes.length - 1) / 2) * px * .98 + px * .05));
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
  const m = new THREE.MeshStandardMaterial({map: tex, transparent: true, roughness: .7, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2,
    emissive: lueur ? '#fff' : '#000', emissiveMap: lueur ? tex : null, emissiveIntensity: lueur});
  const p = new THREE.Mesh(new THREE.PlaneGeometry(l, l / ratio), m);
  p.receiveShadow = true;
  return p;
}

/** Beaucoup de cubes identiques (mer, foule, éclats) : `poser(i, {x,y,z, rx,ry,rz, e | [ex,ey,ez], c})` à chaque image. */
export function essaim(n, geometrie, mat, {ombre = true} = {}) {
  const m = new THREE.InstancedMesh(geometrie, mat, n);
  m.castShadow = ombre; m.receiveShadow = true; m.frustumCulled = false;
  const o = new THREE.Object3D(), c = new THREE.Color();
  m.poser = (i, p) => {
    o.position.set(p.x || 0, p.y || 0, p.z || 0); o.rotation.set(p.rx || 0, p.ry || 0, p.rz || 0);
    Array.isArray(p.e) ? o.scale.set(...p.e) : o.scale.setScalar(p.e ?? 1);
    o.updateMatrix(); m.setMatrixAt(i, o.matrix);
    if (p.c) m.setColorAt(i, c.set(p.c));
  };
  m.fini = () => { m.instanceMatrix.needsUpdate = true; if (m.instanceColor) m.instanceColor.needsUpdate = true; };
  return m;
}

// ---------- le rendu ----------
const PLEIN = `varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }`;

export function ouvrir({largeur = 1080, hauteur = 1920, passes = 16} = {}) {
  const renderer = new THREE.WebGLRenderer({antialias: false, preserveDrawingBuffer: true, powerPreference: 'high-performance'});
  renderer.setPixelRatio(1); renderer.setSize(largeur, hauteur);
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFShadowMap;
  document.body.appendChild(renderer.domElement);
  const opt = {type: THREE.HalfFloatType, depthBuffer: true};
  const passe = new THREE.WebGLRenderTarget(largeur, hauteur, opt);
  const cumul = new THREE.WebGLRenderTarget(largeur, hauteur, {type: THREE.FloatType, depthBuffer: false});
  const ortho = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), plan = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), scenePlan = new THREE.Scene();
  plan.frustumCulled = false; scenePlan.add(plan);
  const ajoute = new THREE.ShaderMaterial({uniforms: {i: {value: passe.texture}, k: {value: 1}}, vertexShader: PLEIN, depthTest: false, depthWrite: false,
    transparent: true, blending: THREE.CustomBlending, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, blendEquation: THREE.AddEquation,
    fragmentShader: `uniform sampler2D i; uniform float k; varying vec2 vUv; void main(){ gl_FragColor = vec4(min(texture2D(i, vUv).rgb, vec3(12.)) * k, 1.); }`});
  // Développement : exposition, halo des lumières fortes, courbe douce qui garde les couleurs franches, coins un peu plus sombres.
  // Le halo se calcule sur une image huit fois plus petite, floutée en deux sens : quarante points pris au hasard laissaient une trame visible.
  const petit = () => new THREE.WebGLRenderTarget(largeur >> 3, hauteur >> 3, {type: THREE.HalfFloatType, depthBuffer: false}), haloA = petit(), haloB = petit();
  const clair = new THREE.ShaderMaterial({uniforms: {i: {value: cumul.texture}, exposition: {value: 1}, taille: {value: new THREE.Vector2(largeur, hauteur)}}, vertexShader: PLEIN, depthTest: false, depthWrite: false,
    fragmentShader: `uniform sampler2D i; uniform float exposition; uniform vec2 taille; varying vec2 vUv;
      void main(){ vec3 s = vec3(0.); for (int a = 0; a < 8; a++) for (int b = 0; b < 8; b++) s += min(max(texture2D(i, vUv + (vec2(float(a), float(b)) - 3.5) / taille).rgb * exposition - .95, 0.), vec3(1.6)); gl_FragColor = vec4(s / 64., 1.); }`});
  const flou = new THREE.ShaderMaterial({uniforms: {i: {value: null}, pas: {value: new THREE.Vector2()}}, vertexShader: PLEIN, depthTest: false, depthWrite: false,
    fragmentShader: `uniform sampler2D i; uniform vec2 pas; varying vec2 vUv; void main(){ vec3 s = vec3(0.); float w = 0.; for (int a = -14; a <= 14; a++) { float x = float(a), g = exp(-x * x / 60.) + .25 * exp(-x * x / 12.); s += texture2D(i, vUv + pas * x).rgb * g; w += g; } gl_FragColor = vec4(s / w, 1.); }`});
  const developpe = new THREE.ShaderMaterial({uniforms: {i: {value: cumul.texture}, lueur: {value: haloA.texture}, exposition: {value: 1}, halo: {value: .35}, vignette: {value: .28}, grain: {value: 0}, graine: {value: 0}, chaud: {value: 0}},
    vertexShader: PLEIN, depthTest: false, depthWrite: false,
    fragmentShader: `uniform sampler2D i, lueur; uniform float exposition, halo, vignette, grain, graine, chaud; varying vec2 vUv;
      vec3 courbe(vec3 c){ vec3 d = max(c - .72, 0.); return min(c, vec3(.72)) + .28 * (1. - exp(-d / .28)); }
      vec3 srgb(vec3 c){ return mix(c * 12.92, 1.055 * pow(max(c, vec3(0.)), vec3(1. / 2.4)) - .055, step(.0031308, c)); }
      void main(){ vec3 c = texture2D(i, vUv).rgb * exposition + texture2D(lueur, vUv).rgb * halo * 2.;
        vec2 v = vUv - .5; c *= 1. - vignette * smoothstep(.35, .85, length(v * vec2(.8, 1.)));
        vec3 f = srgb(courbe(c));
        if (chaud > 0.) { float l = dot(f, vec3(.3, .59, .11)); f = mix(f, f * mix(vec3(.86, .95, 1.12), vec3(1.05, 1.0, .9), smoothstep(.05, .75, l)), chaud); }   // ombres froides, lumières chaudes
        if (grain > 0.) { vec2 p = floor(gl_FragCoord.xy / 1.6) + graine * vec2(37., 17.); float n = fract(sin(dot(p, vec2(12.9898, 78.233))) * 43758.5453) + fract(sin(dot(p, vec2(39.346, 11.135))) * 24634.6345) - 1.; f += n * grain * (1. - .6 * dot(f, vec3(.333))); }
        gl_FragColor = vec4(f, 1.); }`});

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(24, largeur / hauteur, .5, 400);
  const soleil = new THREE.DirectionalLight('#FFF1D6', 2.6), ciel = new THREE.DirectionalLight('#CFE0FF', 1.5), ambiance = new THREE.HemisphereLight('#DCE8FF', '#C9B48A', .55);
  for (const l of [soleil, ciel]) { l.castShadow = true; l.shadow.mapSize.set(l === soleil ? 2048 : 1024, l === soleil ? 2048 : 1024); l.shadow.bias = -.0006; l.shadow.normalBias = .03; scene.add(l, l.target); }
  scene.add(ambiance);
  const kit = {THREE, scene, camera, renderer, soleil, ciel, ambiance, largeur, hauteur, developpe: developpe.uniforms,
    cible: new THREE.Vector3(0, 0, 0), ouverture: 0, mise: 20, rayon: 12, versSoleil: new THREE.Vector3(-6, 12, 8), douceur: .9, distance: 60,
    /** Cadre : l'appareil regarde `cible` depuis l'angle isométrique de Flit (tourné de `tour`, levé de `haut` degrés) à la bonne distance. */
    cadrer({x = 0, y = 0, z = 0, tour = 45, haut = 32, largeurVue = 12, focale = 24} = {}) {
      camera.fov = focale; const d = largeurVue / (2 * Math.tan(THREE.MathUtils.degToRad(focale) / 2) * camera.aspect);
      const a = THREE.MathUtils.degToRad(tour), h = THREE.MathUtils.degToRad(haut);
      camera.position.set(x + d * Math.sin(a) * Math.cos(h), y + d * Math.sin(h), z + d * Math.cos(a) * Math.cos(h));
      camera.near = Math.max(.5, d - 60); camera.far = d + 160; camera.up.set(0, 1, 0); camera.lookAt(x, y, z); kit.cible.set(x, y, z);
    }};
  const v = new THREE.Vector3();
  function lumieres(k, n) {
    const r = Math.sqrt((k + .5) / n) * kit.douceur, g = k * 2.39996;
    soleil.target.position.copy(kit.cible);
    v.copy(kit.versSoleil).normalize().multiplyScalar(kit.distance);
    soleil.position.copy(kit.cible).add(v).add(new THREE.Vector3(Math.cos(g) * r * 5, 0, Math.sin(g) * r * 5));
    const y = Math.sqrt(1 - (k + .5) / n * .92), rr = Math.sqrt(1 - y * y), g2 = k * 2.39996 + 1.1;   // une direction du ciel par passe
    ciel.target.position.copy(kit.cible);
    ciel.position.copy(kit.cible).add(new THREE.Vector3(Math.cos(g2) * rr, y, Math.sin(g2) * rr).multiplyScalar(kit.distance));
    for (const l of [soleil, ciel]) { const c = l.shadow.camera; c.left = c.bottom = -kit.rayon; c.right = c.top = kit.rayon; c.near = 1; c.far = kit.distance * 2; c.updateProjectionMatrix(); }
  }
  let courante = null;
  const van = (i, b) => { let f = 1, r = 0; while (i) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
  return {kit, installer(s) { courante = s; },
    rendre(t, ips = 30) {
      renderer.setRenderTarget(cumul); renderer.setClearColor('#000', 0); renderer.clear();
      for (let k = 0; k < passes; k++) {
        courante.maj(t + (passes > 1 ? (van(k + 1, 2) - .5) * .5 / ips : 0));
        lumieres(k, passes); courante.passe?.(k, passes);
        camera.setViewOffset(largeur, hauteur, van(k + 1, 2) - .5, van(k + 1, 3) - .5, largeur, hauteur); camera.updateProjectionMatrix();
        const net = camera.position.clone();
        if (kit.ouverture) {    // profondeur de champ : l'appareil glisse sur un disque, le plan de mise au point ne bouge pas
          const r = Math.sqrt((k + .5) / passes) * kit.ouverture, g = k * 2.39996 + .7, dx = r * Math.cos(g), dy = r * Math.sin(g), e = camera.projectionMatrix.elements;
          camera.updateMatrixWorld(); camera.position.add(v.setFromMatrixColumn(camera.matrixWorld, 0).multiplyScalar(dx)).add(v.setFromMatrixColumn(camera.matrixWorld, 1).multiplyScalar(dy));
          e[8] -= dx * e[0] / kit.mise; e[9] -= dy * e[5] / kit.mise; camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
        }
        renderer.setRenderTarget(passe); renderer.setClearColor('#000', 1); renderer.clear(); renderer.render(scene, camera); camera.position.copy(net);
        ajoute.uniforms.k.value = 1 / passes; plan.material = ajoute; renderer.setRenderTarget(cumul); renderer.autoClear = false; renderer.render(scenePlan, ortho); renderer.autoClear = true;
      }
      const passer = (m, cible) => { plan.material = m; renderer.setRenderTarget(cible); renderer.render(scenePlan, ortho); };
      clair.uniforms.exposition.value = developpe.uniforms.exposition.value; passer(clair, haloA);
      for (let k = 0; k < 2; k++) { flou.uniforms.i.value = haloA.texture; flou.uniforms.pas.value.set(8 / largeur, 0); passer(flou, haloB); flou.uniforms.i.value = haloB.texture; flou.uniforms.pas.value.set(0, 8 / hauteur); passer(flou, haloA); }
      developpe.uniforms.graine.value = Math.round(t * ips) % 97; plan.material = developpe; renderer.setRenderTarget(null); renderer.render(scenePlan, ortho);
    }};
}
