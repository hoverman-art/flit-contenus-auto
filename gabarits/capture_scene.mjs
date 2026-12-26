// Calcule les images d'une scène procédurale (scenes/) : Chrome sans tête ouvre moteur.html et rend l'instant exact de chaque image.
// Usage : node capture_scene.mjs demande.json     {scene, reglages, passes, ips, images: [numéros], dossier, logiciel}
// `rythme` : l'horloge de la scène, tant de fois plus lente que le film (1.25 par défaut dans documentaire.py) ; le flou de bougé suit.
// Une image déjà dans le dossier n'est pas recalculée ; elle est écrite sous un autre nom puis renommée : une coupure n'en laisse jamais une
// à moitié. Avec `page` (un HTML) et `fond` (un dossier d'images) au lieu de `scene` : pose l'habillage, l'instant de chaque animation CSS fixé.
// `logiciel` : rendu sur processeur (SwiftShader), celui d'une machine sans carte graphique (GitHub Actions).
import {spawn} from 'child_process';
import fs from 'fs'; import path from 'path'; import os from 'os'; import http from 'http'; import {fileURLToPath} from 'url';

const RACINE = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const d = {passes: 16, ips: 30, largeur: 1080, hauteur: 1920, ...JSON.parse(fs.readFileSync(process.argv[2]))};
const nom = (k) => path.join(d.dossier, `c${String(k + 1).padStart(4, '0')}.jpg`);
fs.mkdirSync(d.dossier, {recursive: true});
const restent = d.images.filter((k) => !fs.existsSync(nom(k)));
if (!restent.length) { console.log(JSON.stringify({faites: 0, deja: d.images.length})); process.exit(0); }

const TYPES = {'.webp': 'image/webp', '.js': 'text/javascript', '.html': 'text/html', '.json': 'application/json', '.png': 'image/png', '.jpg': 'image/jpeg'};
const serveur = http.createServer((q, r) => {
  const u = decodeURIComponent(new URL(q.url, 'http://x').pathname), demande = d.page && (u === '/page.html' ? d.page : /^\/fond\/c\d+\.jpg$/.test(u) ? path.join(d.fond, u.slice(6)) : null);
  const f = demande || path.normalize(path.join(RACINE, u));
  if (demande ? !fs.existsSync(f) : !/^(scenes|vendor)\//.test(path.relative(RACINE, f)) || !fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, {'Content-Type': TYPES[path.extname(f)] || 'application/octet-stream'}); fs.createReadStream(f).pipe(r);
});
await new Promise((r) => serveur.listen(0, '127.0.0.1', r));
const profil = fs.mkdtempSync(path.join(os.tmpdir(), 'flit-scene-'));
const chrome = spawn(process.env.FLIT_CHROME, ['--remote-debugging-port=0', '--headless=new', '--no-sandbox', '--hide-scrollbars', '--force-device-scale-factor=1',
  '--force-color-profile=srgb', ...(d.logiciel ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader'] : process.platform === 'darwin' ? ['--use-angle=metal'] : ['--enable-unsafe-swiftshader']),
  `--window-size=${d.largeur},${d.hauteur}`, `--user-data-dir=${profil}`, 'about:blank'], {stdio: ['ignore', 'ignore', 'pipe']});
const fermer = (code) => { chrome.kill(); serveur.close(); setTimeout(() => { try { fs.rmSync(profil, {recursive: true, force: true}); } catch {} process.exit(code); }, 500); };
const port = await new Promise((ok, ko) => { let s = ''; chrome.stderr.on('data', (b) => { s += b; const m = s.match(/DevTools listening on ws:\/\/[^:]+:(\d+)/); if (m) ok(m[1]); }); chrome.on('exit', () => ko(new Error('Chrome est tombé : ' + s.slice(-400)))); });
const cible = await (await fetch(`http://127.0.0.1:${port}/json/new?about:blank`, {method: 'PUT'})).json();
const ws = new WebSocket(cible.webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener('open', r, {once: true}));
let n = 0; const attente = new Map();
ws.addEventListener('message', (m) => { const x = JSON.parse(m.data); if (x.id && attente.has(x.id)) { const {ok, ko} = attente.get(x.id); attente.delete(x.id); x.error ? ko(new Error(x.error.message)) : ok(x.result); } });
const env = (method, params = {}) => new Promise((ok, ko) => { const id = ++n; attente.set(id, {ok, ko}); ws.send(JSON.stringify({id, method, params})); });
const evaluer = async (expression) => { const r = await env('Runtime.evaluate', {expression, awaitPromise: true, returnByValue: true}); if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text); return r.result.value; };
await env('Page.enable');
await env('Emulation.setDeviceMetricsOverride', {width: d.largeur, height: d.hauteur, deviceScaleFactor: 1, mobile: false});
const POSE = `window.pret = null; (async () => {
  await document.fonts.ready; await Promise.all(['700','800','900'].map((g) => document.fonts.load(g + ' 60px Nunito')));
  const boucles = [];
  for (const c of document.querySelectorAll('canvas.boucle')) {
    const dec = new ImageDecoder({type: 'image/webp', data: await (await fetch(c.dataset.src)).arrayBuffer()}); await dec.tracks.ready;
    boucles.push({c, dec, n: dec.tracks.selectedTrack.frameCount, debut: +c.dataset.debut});
  }
  const fond = document.getElementById('fond');
  window.rendre = async (k) => {
    const t = ${Number(d.debut) || 0} + k / ${d.ips};
    fond.src = '/fond/c' + String(k + 1).padStart(4, '0') + '.jpg'; await fond.decode();
    for (const a of document.getAnimations({subtree: true})) { a.pause(); a.currentTime = t * 1000; }
    for (const b of boucles) { const {image} = await b.dec.decode({frameIndex: Math.floor(Math.max(0, t - b.debut) * 25) % b.n}); const x = b.c.getContext('2d'); x.clearRect(0, 0, 480, 480); x.drawImage(image, 0, 0); image.close(); }
    await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  };
  for (const a of document.getAnimations({subtree: true})) a.pause();
  window.pret = 'ok page';
})().catch((e) => { window.pret = 'erreur ' + e.message; })`;
const reglage = encodeURIComponent(JSON.stringify({scene: d.scene, reglages: d.reglages, passes: d.passes, largeur: d.largeur, hauteur: d.hauteur, ips: d.ips * (d.rythme || 1)}));
await env('Page.navigate', {url: `http://127.0.0.1:${serveur.address().port}${d.page ? '/page.html' : '/scenes/moteur.html#' + reglage}`});
if (d.page) { await new Promise((r) => setTimeout(r, 600)); for (let i = 0; i < 80 && !(await evaluer("document.readyState === 'complete' && !!document.getElementById('v')").catch(() => false)); i++) await new Promise((r) => setTimeout(r, 250)); await evaluer(POSE + '; 1'); }
let pret = null;
for (let i = 0; i < 480 && !pret; i++) { await new Promise((r) => setTimeout(r, 250)); pret = await evaluer('window.pret || null').catch(() => null); }
if (!pret || pret.startsWith('erreur')) { console.error(d.page || 'scène ' + d.scene, ':', pret || 'jamais prête'); fermer(1); await new Promise(() => {}); }
const debut = Date.now(); let premiere = 0; const textes = [], choses = [];                       // `textes` : où se trouve chaque texte de la scène, à chaque image demandée
const bandes = d.page ? await evaluer(`[...document.querySelectorAll('.st .b')].map((b) => ({l: b.offsetWidth, h: b.offsetHeight, texte: b.textContent.trim()}))`) : [];
try {
  for (const k of restent) {
    if (d.page) await evaluer(`rendre(${k})`);
    const data = d.page ? (await env('Page.captureScreenshot', {format: 'jpeg', quality: 93, optimizeForSpeed: true})).data : await evaluer(`(rendre(${k / d.ips / (d.rythme || 1)}), document.querySelector('canvas').toDataURL('image/jpeg', .94).slice(23))`);
    if (d.textes) { textes.push(await evaluer('window.textes ? textes() : []')); choses.push(await evaluer('window.choses ? choses() : []')); }
    fs.writeFileSync(nom(k) + '.tmp', Buffer.from(data, 'base64')); fs.renameSync(nom(k) + '.tmp', nom(k));
    premiere ||= Date.now() - debut;
  }
} catch (e) { console.error(d.page || 'scène ' + d.scene, ':', e.message); fermer(1); await new Promise(() => {}); }
const ms = Date.now() - debut;
console.log(JSON.stringify({faites: restent.length, deja: d.images.length - restent.length, ms_par_image: Math.round((ms - premiere) / Math.max(1, restent.length - 1)), premiere_ms: premiere, rendu: pret.slice(3), ...(d.textes ? {textes, choses} : {}), ...(d.page ? {bandes} : {})}));
fermer(0);
