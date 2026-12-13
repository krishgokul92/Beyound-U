// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// The Windows version: the same game as in the browser (game/dist), in a window of its own. Nothing is fetched from the
// internet. The saved game is in %APPDATA%\Beyound-U. game/tools/pack_windows.py makes the exe from this folder.
const { app, BrowserWindow, Menu, dialog, ipcMain, protocol, session } = require('electron');
const { readFile } = require('node:fs/promises');
const { existsSync, readFileSync, writeFileSync } = require('node:fs');
const path = require('node:path');

const GAME = app.isPackaged ? path.join(__dirname, 'game') : path.join(__dirname, '..', 'game', 'dist');
const HOME = 'game://beyound-u/';                 // the game's own address: what its saved games are kept under. Never change it
const TYPES = { html: 'text/html', js: 'text/javascript', css: 'text/css', json: 'application/json', png: 'image/png', webp: 'image/webp', ico: 'image/x-icon', mp4: 'video/mp4', m4a: 'audio/mp4', glb: 'model/gltf-binary' };
let win = null;

app.commandLine.appendSwitch('force_high_performance_gpu');         // a laptop with two graphics cards: use the fast one
protocol.registerSchemesAsPrivileged([{ scheme: 'game', privileges: { standard: true, secure: true, supportFetchAPI: true, stream: true } }]);

/** One of the game's files, or the part of it that was asked for (the film is read in parts). */
async function serve(request) {
  const file = path.normalize(path.join(GAME, decodeURIComponent(new URL(request.url).pathname).replace(/\/$/, '/index.html')));
  if (!file.startsWith(GAME + path.sep)) return new Response('', { status: 403 });
  let data;
  try { data = await readFile(file); } catch { return new Response('', { status: 404 }); }
  const headers = { 'content-type': TYPES[path.extname(file).slice(1)] || 'application/octet-stream', 'accept-ranges': 'bytes' };
  const part = /^bytes=(\d+)-(\d*)$/.exec(request.headers.get('range') || '');
  if (!part) return new Response(data, { headers: { ...headers, 'content-length': data.length } });
  const from = Number(part[1]), to = Math.min(part[2] ? Number(part[2]) : Infinity, data.length - 1);
  if (from > to) return new Response('', { status: 416, headers: { 'content-range': `bytes */${data.length}` } });
  return new Response(data.subarray(from, to + 1), { status: 206, headers: { ...headers, 'content-length': to - from + 1, 'content-range': `bytes ${from}-${to}/${data.length}` } });
}

// ---- the window: full screen at first, then as the player left it
const PLACE = () => path.join(app.getPath('userData'), 'window.json');
function open() {
  let full = true;
  try { full = JSON.parse(readFileSync(PLACE(), 'utf8')).full !== false; } catch { /* the first time */ }
  win = new BrowserWindow({ width: 1280, height: 720, minWidth: 900, minHeight: 600, fullscreen: full, backgroundColor: '#131422', title: 'Beyound-U',
    webPreferences: { preload: path.join(__dirname, 'preload.js'), autoplayPolicy: 'no-user-gesture-required', spellcheck: false, devTools: !app.isPackaged } });
  const screen = () => {
    const on = win.isFullScreen();
    try { writeFileSync(PLACE(), JSON.stringify({ full: on })); } catch { /* it opens full screen again next time */ }
    win.webContents.send('full', on);
  };
  win.on('enter-full-screen', screen); win.on('leave-full-screen', screen);
  win.on('closed', () => { win = null; });
  const page = win.webContents;
  page.on('before-input-event', (e, key) => {     // the keys every Windows game has for it
    if (key.type === 'keyDown' && !key.isAutoRepeat && (key.key === 'F11' || (key.key === 'Enter' && key.alt))) { e.preventDefault(); win.setFullScreen(!win.isFullScreen()); }
  });
  page.on('will-navigate', (e) => { if (!e.url.startsWith(HOME)) e.preventDefault(); });       // a file dropped on the window, say
  page.setWindowOpenHandler(() => ({ action: 'deny' }));
  page.on('render-process-gone', (_, why) => {    // out of memory, or the graphics driver fell over: the game saves itself every few seconds
    if (why.reason === 'clean-exit' || !win) return;
    const again = dialog.showMessageBoxSync(win, { type: 'error', title: 'Beyound-U', message: 'The game stopped.', detail: 'Your game is saved. Start it again?', buttons: ['Start again', 'Quit'], cancelId: 1 }) === 0;
    if (again) page.reload(); else app.quit();
  });
  win.loadURL(HOME);
}

/** A copy of the saved game goes straight to Downloads, as it does from a browser, and never over another file. */
function keepCopy(_, item) {
  const { name, ext } = path.parse(item.getFilename()), folder = app.getPath('downloads');
  let to = path.join(folder, name + ext);
  for (let n = 1; existsSync(to); n++) to = path.join(folder, `${name} (${n})${ext}`);
  item.setSavePath(to);
}

// two windows would save over each other's game: a second start shows the first
if (!app.requestSingleInstanceLock()) app.quit();
else {
  app.on('second-instance', () => { if (!win) return; if (win.isMinimized()) win.restore(); win.focus(); });
  ipcMain.on('quit', () => app.quit());
  ipcMain.on('set-full', (_, on) => win?.setFullScreen(!!on));
  ipcMain.on('is-full', (e) => { e.returnValue = !!win?.isFullScreen(); });
  app.on('window-all-closed', () => app.quit());
  app.on('will-quit', () => session.defaultSession.flushStorageData());      // the last save reaches the disk
  app.whenReady().then(() => {
    Menu.setApplicationMenu(null);                // no menu bar, and none of its keys (Ctrl+W would close the game)
    protocol.handle('game', serve);
    session.defaultSession.setPermissionRequestHandler((_, what, answer) => answer(what === 'persistent-storage'));
    session.defaultSession.on('will-download', keepCopy);
    open();
  });
}
