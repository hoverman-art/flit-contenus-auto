// Rend chaque page de local/ en vidéo 1080 x 1920 à 30 i/s : Chrome sans tête, piloté par le protocole DevTools,
// pose currentTime de toutes les animations CSS image par image, puis ffmpeg assemble.
// Usage : node capture.mjs [id ...]   (sans argument : toutes les pages de liste.json)
import {spawn, execFileSync} from 'child_process';
import fs from 'fs'; import path from 'path'; import os from 'os';

const ICI = path.dirname(new URL(import.meta.url).pathname);
const CHROME = path.join(os.homedir(), 'Documents/Flit_contenus/flit-reels/node_modules/.remotion/chrome-headless-shell/mac-arm64/chrome-headless-shell-mac-arm64/chrome-headless-shell');
const FPS = 30, PORT = 9333, PARALLELE = 3;
const liste = JSON.parse(fs.readFileSync(path.join(ICI, 'liste.json')));
const voulus = process.argv.slice(2);
const pages = voulus.length ? liste.filter((p) => voulus.includes(p.id)) : liste;

const profil = fs.mkdtempSync(path.join(os.tmpdir(), 'flit-capture-'));
const chrome = spawn(CHROME, [`--remote-debugging-port=${PORT}`, '--hide-scrollbars', '--allow-file-access-from-files', '--force-device-scale-factor=1',
  '--window-size=1080,1920', `--user-data-dir=${profil}`, 'about:blank'], {stdio: 'ignore'});
const attendre = (ms) => new Promise((r) => setTimeout(r, ms));
for (let i = 0; i < 150; i++) { try { await (await fetch(`http://127.0.0.1:${PORT}/json/version`)).json(); break; } catch { await attendre(200); } }

async function onglet() {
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
  return {env, evt, fermer: () => ws.close()};
}

async function rendre(p) {
  const o = await onglet();
  await o.env('Page.enable');
  await o.env('Emulation.setDeviceMetricsOverride', {width: 1080, height: 1920, deviceScaleFactor: 1, mobile: false});
  const charge = o.evt('Page.loadEventFired');
  await o.env('Page.navigate', {url: 'file://' + path.join(ICI, 'local', `${p.id}.html`)});
  await charge;
  await o.env('Runtime.evaluate', {expression: 'document.fonts.ready.then(() => Promise.all([...document.images].map((i) => i.decode().catch(() => 0))))', awaitPromise: true});
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), `flit-${p.id}-`));
  const couverture = p.id.startsWith('couv-');
  const total = couverture ? 1 : Math.round(p.duree * FPS);
  for (let k = 0; k < total; k++) {
    const t = (k / FPS) * 1000;
    await o.env('Runtime.evaluate', {expression: `document.getAnimations().forEach((a) => { a.pause(); a.currentTime = ${t}; }); new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)))`, awaitPromise: true});
    const {data} = await o.env('Page.captureScreenshot', couverture ? {format: 'png'} : {format: 'jpeg', quality: 93});
    fs.writeFileSync(path.join(dir, couverture ? 'couverture.png' : `f${String(k).padStart(5, '0')}.jpg`), Buffer.from(data, 'base64'));
  }
  o.fermer();
  fs.mkdirSync(path.join(ICI, 'rendu'), {recursive: true});
  if (couverture) {
    fs.copyFileSync(path.join(dir, 'couverture.png'), path.join(ICI, 'rendu', `${p.id}.png`));
  } else {
    execFileSync('ffmpeg', ['-loglevel', 'error', '-y', '-framerate', String(FPS), '-i', path.join(dir, 'f%05d.jpg'), '-f', 'lavfi', '-i', 'anullsrc=r=44100:cl=stereo', '-shortest',
      '-map', '0:v', '-map', '1:a', '-c:v', 'libx264', '-profile:v', 'high', '-level', '4.1', '-pix_fmt', 'yuv420p', '-crf', '19', '-maxrate', '8M', '-bufsize', '16M',
      '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', '-map_metadata', '-1', path.join(ICI, 'rendu', `${p.id}.mp4`)]);
  }
  fs.rmSync(dir, {recursive: true, force: true});
  console.log('ok', p.id, total, 'images');
}

const file = [...pages];
await Promise.all(Array.from({length: PARALLELE}, async () => { while (file.length) await rendre(file.shift()); }));
chrome.kill();
await attendre(800);
try { fs.rmSync(profil, {recursive: true, force: true}); } catch {}
