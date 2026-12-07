// Capture image par image une page du gabarit vidéo (1080 x 1920, 30 i/s) : Chrome sans tête piloté par le protocole DevTools pose
// currentTime de TOUTES les animations CSS à chaque image (rendu exact, indépendant de la vitesse de la machine), comme pour les stories.
// Usage : node capture_video.mjs page.html durée_en_secondes dossier_des_images     (Chrome lu dans FLIT_CHROME)
import {spawn} from 'child_process';
import fs from 'fs'; import path from 'path'; import os from 'os';

const [page, duree, sortie] = process.argv.slice(2);
const CHROME = process.env.FLIT_CHROME;
const FPS = 30, PORT = 9335, W = 1080, H = 1920;
fs.mkdirSync(sortie, {recursive: true});
const profil = fs.mkdtempSync(path.join(os.tmpdir(), 'flit-video-'));
const chrome = spawn(CHROME, [`--remote-debugging-port=${PORT}`, '--headless=new', '--no-sandbox', '--disable-gpu', '--hide-scrollbars',
  '--allow-file-access-from-files', '--force-device-scale-factor=1', `--window-size=${W},${H}`, `--user-data-dir=${profil}`, 'about:blank'], {stdio: 'ignore'});
const attendre = (ms) => new Promise((r) => setTimeout(r, ms));
for (let i = 0; i < 80; i++) { try { await (await fetch(`http://127.0.0.1:${PORT}/json/version`)).json(); break; } catch { await attendre(250); } }

const cible = await (await fetch(`http://127.0.0.1:${PORT}/json/new?about:blank`, {method: 'PUT'})).json();
const ws = new WebSocket(cible.webSocketDebuggerUrl);
await new Promise((r) => ws.addEventListener('open', r, {once: true}));
let n = 0; const attente = new Map(); const evts = [];
ws.addEventListener('message', (m) => {
  const d = JSON.parse(m.data);
  if (d.id && attente.has(d.id)) { const {ok, ko} = attente.get(d.id); attente.delete(d.id); d.error ? ko(new Error(d.error.message)) : ok(d.result); }
  else if (d.method) evts.forEach((f) => f(d));
});
const env = (method, params = {}) => new Promise((ok, ko) => { const id = ++n; attente.set(id, {ok, ko}); ws.send(JSON.stringify({id, method, params})); });
const evt = (nom) => new Promise((r) => { const f = (d) => { if (d.method === nom) { evts.splice(evts.indexOf(f), 1); r(d.params); } }; evts.push(f); });

await env('Page.enable');
await env('Emulation.setDeviceMetricsOverride', {width: W, height: H, deviceScaleFactor: 1, mobile: false});
const charge = evt('Page.loadEventFired');
await env('Page.navigate', {url: 'file://' + path.resolve(page)});
await charge;
const {result} = await env('Runtime.evaluate', {expression: `document.fonts.ready.then(() => Promise.all([...document.images].map((i) => i.complete ? 1 : new Promise((r) => { i.onload = () => r(1); i.onerror = () => r(i.src); }))))
  .then((r) => r.map((x, k) => (x === 1 && document.images[k].naturalWidth === 0 ? document.images[k].src : x)))
  .then((r) => JSON.stringify({manque: r.filter((x) => x !== 1), polices: [...document.fonts].filter((f) => f.status === 'loaded').length}))`, awaitPromise: true});
const etat = JSON.parse(result.value);
if (etat.manque.length || etat.polices < 2) { console.error('page incomplète', etat); chrome.kill(); process.exit(1); }
const total = Math.round(Number(duree) * FPS);
for (let k = 0; k < total; k++) {
  const t = (k / FPS) * 1000;
  await env('Runtime.evaluate', {expression: `document.getAnimations().forEach((a) => { a.pause(); a.currentTime = ${t}; });
    Promise.all([...document.querySelectorAll('img.clip')].map((i) => {
      const k = Math.min(Number(i.dataset.n) - 1, Number(i.dataset.depart) + Math.max(0, Math.floor((${t / 1000} - Number(i.dataset.debut)) * ${FPS})));
      const src = i.dataset.dossier + '/c' + String(k + 1).padStart(4, '0') + '.jpg';
      if (i.getAttribute('src') === src) return 1;
      i.setAttribute('src', src);
      return i.decode().catch(() => 0);
    })).then(() => new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r))))`, awaitPromise: true});
  const {data} = await env('Page.captureScreenshot', {format: 'jpeg', quality: 92});
  fs.writeFileSync(path.join(sortie, `f${String(k).padStart(5, '0')}.jpg`), Buffer.from(data, 'base64'));
  if (k % 150 === 0) console.log('image', k, '/', total);
}
ws.close(); chrome.kill();
await attendre(600);
try { fs.rmSync(profil, {recursive: true, force: true}); } catch {}
console.log('ok', total, 'images');
