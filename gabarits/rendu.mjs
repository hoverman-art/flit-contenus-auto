// Photographie chaque slide de local/JJMM/ en 1080 x 1350 avec Chrome sans tête (protocole DevTools), puis la convertit en JPEG.
// Usage : node rendu.mjs JJMM   →   rendu/JJMM/01.jpg, 02.jpg…
// ou     : node rendu.mjs JJMM <dossier des pages> <dossier de sortie>   (chaîne automatique ; Chrome lu dans FLIT_CHROME)
import {spawn, execFileSync} from 'child_process';
import fs from 'fs'; import path from 'path'; import os from 'os';

const ICI = path.dirname(new URL(import.meta.url).pathname);
const CHROME = process.env.FLIT_CHROME || path.join(os.homedir(), 'Documents/Flit_contenus/flit-reels/node_modules/.remotion/chrome-headless-shell/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell');
const PORT = 9334, W = 1080, H = 1350;
const cle = process.argv[2];
const dossier = process.argv[4] ? path.resolve(process.argv[3]) : path.join(ICI, 'local', cle);
const pages = fs.readdirSync(dossier).filter((f) => f.endsWith('.html')).sort();
const sortie = process.argv[4] ? path.resolve(process.argv[4]) : path.join(ICI, 'rendu', cle);
fs.mkdirSync(sortie, {recursive: true});

const profil = fs.mkdtempSync(path.join(os.tmpdir(), 'flit-carrousel-'));
const chrome = spawn(CHROME, [`--remote-debugging-port=${PORT}`, '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files', '--force-device-scale-factor=1',
  `--window-size=${W},${H}`, `--user-data-dir=${profil}`, 'about:blank'], {stdio: 'ignore'});
const attendre = (ms) => new Promise((r) => setTimeout(r, ms));
for (let i = 0; i < 150; i++) { try { await (await fetch(`http://127.0.0.1:${PORT}/json/version`)).json(); break; } catch { await attendre(200); } }

const cible = await (await fetch(`http://127.0.0.1:${PORT}/json/new?about:blank`, {method: 'PUT'})).json();
const ws = new WebSocket(cible.webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener('open', r, {once: true}));
let n = 0; const attente = new Map(); const ecoute = [];
ws.addEventListener('message', (m) => {
  const d = JSON.parse(m.data);
  if (d.id && attente.has(d.id)) { const {ok, ko} = attente.get(d.id); attente.delete(d.id); d.error ? ko(new Error(d.error.message)) : ok(d.result); }
  else if (d.method) ecoute.forEach((f) => f(d));
});
const env = (method, params = {}) => new Promise((ok, ko) => { const id = ++n; attente.set(id, {ok, ko}); ws.send(JSON.stringify({id, method, params})); });
const evt = (nom) => new Promise((r) => { const f = (d) => { if (d.method === nom) { ecoute.splice(ecoute.indexOf(f), 1); r(d.params); } }; ecoute.push(f); });

await env('Page.enable');
await env('Emulation.setDeviceMetricsOverride', {width: W, height: H, deviceScaleFactor: 1, mobile: false});
for (const p of pages) {
  const charge = evt('Page.loadEventFired');
  await env('Page.navigate', {url: 'file://' + path.join(dossier, p)});
  await charge;
  const {result} = await env('Runtime.evaluate', {expression: `document.fonts.ready.then(() => Promise.all([...document.images].map((i) => i.complete ? 1 : new Promise((r) => { i.onload = () => r(1); i.onerror = () => r(i.src); }))))
    .then((r) => r.map((x, k) => (x === 1 && document.images[k].naturalWidth === 0 ? document.images[k].src : x)))
    .then((r) => JSON.stringify({manque: r.filter((x) => x !== 1), polices: [...document.fonts].filter((f) => f.status === 'loaded').map((f) => f.family + ' ' + f.weight)}))`, awaitPromise: true});
  const etat = JSON.parse(result.value);
  if (etat.manque.length) { console.error('images manquantes', p, etat.manque); process.exitCode = 1; }
  await env('Runtime.evaluate', {expression: 'new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))', awaitPromise: true});
  const {data} = await env('Page.captureScreenshot', {format: 'png'});
  const png = path.join(sortie, p.replace('.html', '.png'));
  fs.writeFileSync(png, Buffer.from(data, 'base64'));
  execFileSync('ffmpeg', ['-loglevel', 'error', '-y', '-i', png, '-q:v', '2', png.replace('.png', '.jpg')]);
  fs.rmSync(png);
  console.log('ok', cle, p, 'polices :', [...new Set(etat.polices)].join(', '));
}
ws.close(); chrome.kill();
await attendre(600);
try { fs.rmSync(profil, {recursive: true, force: true}); } catch {}
