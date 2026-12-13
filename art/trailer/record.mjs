// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// Records the trailer's gameplay. It plays the built game (npm run build first) one frame at a time in a browser without a window,
// with the game's clock in its own hands, so every picture is drawn in full however long it takes. The shots are staged (a saved
// game, a place, a camera move); everything in them is the game itself.
//   node art/trailer/saves.mjs <folder>              the saved games the shots start from
//   node art/trailer/record.mjs draft <folder> [shot ...]   a picture every 0.4 s, to look a shot over
//   node art/trailer/record.mjs full <folder> [shot ...]    every picture, for trailer.py: python art/trailer/trailer.py <folder>/shots <out.mp4>
// The browser is started with sync and sign-in off, so nothing done here can reach the account of whoever runs it.
import http from 'node:http';
import os from 'node:os';
import fs from 'node:fs';
import path from 'node:path';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { CLIPS } from './shots.mjs';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const MIME = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', glb: 'model/gltf-binary', webp: 'image/webp', png: 'image/png', ico: 'image/x-icon', mp4: 'video/mp4', m4a: 'audio/mp4', mp3: 'audio/mpeg', ogg: 'audio/ogg', svg: 'image/svg+xml', woff2: 'font/woff2', txt: 'text/plain' };
function serve(root) {
  const names = new Set(), missing = []; const walk = (d, p) => { for (const f of fs.readdirSync(d, { withFileTypes: true })) f.isDirectory() ? walk(path.join(d, f.name), p + f.name + '/') : names.add(p + f.name); }; walk(root, '');
  const game = http.createServer((q, r) => {
    const name = decodeURIComponent(q.url.split('?')[0]).replace('/html/123/', '');
    if (!names.has(name)) { missing.push(q.url); r.writeHead(403); return r.end(); }
    const file = path.join(root, name), size = fs.statSync(file).size, head = { 'content-type': MIME[name.split('.').pop()] || 'application/octet-stream', 'accept-ranges': 'bytes' };
    const m = /bytes=(\d+)-(\d*)/.exec(q.headers.range || '');
    if (m) { const a = +m[1], b = m[2] ? +m[2] : size - 1; r.writeHead(206, { ...head, 'content-range': `bytes ${a}-${b}/${size}`, 'content-length': b - a + 1 }); return fs.createReadStream(file, { start: a, end: b }).pipe(r); }
    r.writeHead(200, { ...head, 'content-length': size }); fs.createReadStream(file).pipe(r);
  }).listen(6002, '127.0.0.1');
  return { missing, names, close: () => game.close() };
}
async function open({ url, w, h }) {
  const port = 9900 + Math.floor(Math.random() * 90), dir = path.join(os.tmpdir(), 'beyound-u-' + port);
  fs.mkdirSync(dir + '/Default', { recursive: true });
  const edge = spawn(process.env.BROWSER_EXE || 'C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe', ['--headless=new', '--disable-sync', '--disable-extensions', '--disable-features=msImplicitSignin,msEdgeImplicitSignIn', '--remote-debugging-port=' + port, '--user-data-dir=' + dir, `--window-size=${w},${h}`, '--no-first-run', '--mute-audio', '--use-angle=d3d11', '--ignore-gpu-blocklist', url], { stdio: 'ignore' });
  const find = async (ok) => { for (let i = 0; i < 60; i++) { try { const t = (await (await fetch(`http://127.0.0.1:${port}/json`)).json()).find(ok); if (t) return t; } catch {} await wait(500); } throw Error('no target'); };
  const join = async (tab) => {
    const ws = new WebSocket(tab.webSocketDebuggerUrl); await new Promise((r) => { ws.onopen = r; });
    let id = 0; const waiting = new Map(), errors = [];
    ws.onmessage = (m) => { const d = JSON.parse(m.data); if (d.method === 'Runtime.exceptionThrown') errors.push(d.params.exceptionDetails.exception?.description); if (d.method === 'Runtime.consoleAPICalled' && ['error', 'warning'].includes(d.params.type)) errors.push(d.params.args.map((a) => a.value || a.description).join(' ').slice(0, 300)); if (waiting.has(d.id)) { waiting.get(d.id)(d.result || { error: d.error }); waiting.delete(d.id); } };
    const call = (method, params = {}) => new Promise((r) => { waiting.set(++id, r); ws.send(JSON.stringify({ id, method, params })); });
    await call('Runtime.enable');
    const js = async (code) => { const r = await call('Runtime.evaluate', { expression: `(async () => { ${code} })()`, awaitPromise: true, returnByValue: true, userGesture: true }); return r.exceptionDetails ? 'ERR ' + r.exceptionDetails.exception?.description : r.result?.value; };
    const ready = async (code, n = 100) => { for (let i = 0; i < n; i++) { if (await js(`return !!(${code})`) === true) return true; await wait(300); } return false; };
    return { call, js, ready, errors, close: () => ws.close() };
  };
  const page = await join(await find((t) => t.type === 'page'));
  await page.call('Page.enable'); await page.call('Page.bringToFront'); await page.call('Emulation.setFocusEmulationEnabled', { enabled: true });
  const frame = async () => join(await find((t) => t.type === 'iframe' && t.url.includes('6002')));
  const click = async (x, y) => { for (const type of ['mouseMoved', 'mousePressed', 'mouseReleased']) await page.call('Input.dispatchMouseEvent', { type, x, y, button: type === 'mouseMoved' ? 'none' : 'left', clickCount: 1 }); };
  const key = async (code, k = code, vk = 0, hold = 60) => { const p = { code, key: k, windowsVirtualKeyCode: vk }; await page.call('Input.dispatchKeyEvent', { type: 'rawKeyDown', ...p }); await wait(hold); await page.call('Input.dispatchKeyEvent', { type: 'keyUp', ...p }); };
  const shot = async (file, q = 88) => { const r = await page.call('Page.captureScreenshot', { format: 'jpeg', quality: q }); fs.writeFileSync(file, Buffer.from(r.data, 'base64')); };
  const end = async () => { await Promise.race([page.call('Browser.close'), wait(1500)]); await wait(700); edge.kill(); await wait(1500); try { fs.rmSync(dir, { recursive: true, force: true, maxRetries: 6, retryDelay: 400 }); } catch {} };
  return { page, frame, click, key, shot, end };
}

const mode = process.argv[2], out = path.resolve(process.argv[3]), only = process.argv.slice(4), FPS = 30, W = 1920, H = 1080; 
const KEEP = { wake: [[0, 4.2]], run: [[0.2, 2.8]], harvest: [[0, 2.3]], calder: [[1.2, 3.6]], ysolde: [[0, 2.4]], vohl: [[0, 2.4]], night: [[1, 3.4]], colony: [[0.2, 2.8]], rover: [[0.2, 2.8]], above: [[0.2, 2.8]], colossus: [[1.8, 4.2]], wyrm: [[2.5, 4.9]], flight: [[0.2, 2.7], [7.7, 10.2]], dying: [[0, 2.4]], alive: [[0, 14]] }, SKIP = { alive: 2 };
const VT = `(() => { const R = window.requestAnimationFrame.bind(window), P = performance.now.bind(performance), q = new Map(); let id = 1e6, now = 1000; window.__vt = { step(ms) { now += ms; const f = [...q.values()]; q.clear(); for (const k of f) k(now); } }; window.requestAnimationFrame = (f) => { q.set(++id, f); return id; }; window.cancelAnimationFrame = (i) => q.delete(i); performance.now = () => now; })();`;
const s = serve(path.join(ROOT, 'game/dist')), U = 'http://127.0.0.1:6002/html/123/index.html', fails = [];
for (const [name, c] of Object.entries(CLIPS)) {
  if (only.length && !only.includes(name)) continue;
  const b = await open({ url: 'http://127.0.0.1:6002/html/123/favicon.ico', w: W, h: H }), p = b.page; const t0 = Date.now();
  try {
    await p.call('Emulation.setDeviceMetricsOverride', { width: W, height: H, deviceScaleFactor: 1, mobile: false });
    const put = `localStorage.setItem('beyound-u-save-v1', ${JSON.stringify(JSON.stringify({ ...JSON.parse(fs.readFileSync(path.join(out, 'saves', c.save + '.json'), 'utf8')), savedAt: Date.now() }))}); localStorage.setItem('beyound-u-graphics', 'full')`;
    for (let k = 0; k < 20; k++) { if (await p.js(`if (location.origin !== 'http://127.0.0.1:6002') return 0; ${put}; return localStorage.getItem('beyound-u-save-v1').length`) > 1000) break; await wait(400); if (k === 19) throw Error('save not stored'); }
    await p.call('Page.addScriptToEvaluateOnNewDocument', { source: VT }); await p.call('Page.navigate', { url: U + '?play' });
    if (!await p.ready('window.__game')) throw Error('no game'); await wait(1200); if (await p.js(`return !!document.querySelector('.film')`)) throw Error('started a new game');
    await p.js(`const G = __game, s = G.state, p = s.player, C = G.view.cam; const st = document.createElement('style'); st.textContent = '${c.hud === 'space' ? '#hud > *:not(.space), #loading' : c.hud ? '.toasts, .guide, .banner' : '#hud, #loading'} { visibility: hidden !important; }'; document.head.append(st); window.__key = (code, on = true) => dispatchEvent(new KeyboardEvent(on ? 'keydown' : 'keyup', { code, key: code, bubbles: true })); for (const k of s.predators) if (k.state !== 'buried') { k.state = 'idle'; k.timer = 999; } s.weather.storm = false; s.weather.t = s.time + 9e5; window.__smooth = (x) => x * x * (3 - 2 * x); ${c.setup || ''}; window.__each = (t) => { p.health = 100; p.o2 = 96; p.food = p.water = 95; p.stamina = 100; ${c.each || ''} };`);
    const step = (t) => p.js(`__each(${t}); __vt.step(${1000 / FPS});`);
    for (let i = 0; i < Math.round((c.warm ?? 1) * FPS); i++) await step((i - (c.warm ?? 1) * FPS) / FPS);
    const n = Math.round(c.seconds * FPS), dir = path.join(out, mode === 'full' ? 'shots' : 'draft', name); fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
    const last = mode === 'full' && KEEP[name] ? Math.min(n, Math.ceil(KEEP[name].at(-1)[1] * FPS)) : n; for (let i = 0; i < last; i++) { await step(i / FPS); if (mode === 'full' ? (KEEP[name] || [[0, 99]]).some(([x, y]) => i / FPS >= x && i / FPS < y) && i % (SKIP[name] || 1) === 0 : i % 12 === 0) await b.shot(`${dir}/${String(i).padStart(4, '0')}.jpg`, mode === 'full' ? 95 : 70); }
    console.log(name, n, 'frames', ((Date.now() - t0) / 1000).toFixed(0) + ' s', p.errors.filter((e) => !/PCFSoft/.test(e)).slice(0, 2));
  } catch (e) { fails.push(name); console.log(name, 'FAILED', e.message); } finally { await b.end().catch(() => {}); }
}
console.log('failed:', fails); s.close(); process.exit(0);
