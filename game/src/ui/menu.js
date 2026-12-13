// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// The menus: the title screen (over its living picture, render/titlescene.js), the pause menu over the game, and what both open: settings
// (sound, camera, screen, graphics, the saved game), the controls and changing their keys, and the credits. The game
// itself waits while a menu is open.
import { maker } from '../credits.js';
import { createTitleScene } from '../render/titlescene.js';
import { load, store } from './storage.js';
import { desktop } from './desktop.js';
import { ACTIONS, PAD_CONTROLS, actionOfEvent, controlRows, keyName, keyOf, keysChanged, resetKeys, setKey, cameraSpeed, setCameraSpeed, usingPad } from './controls.js';
const GRAPHICS_KEY = 'beyound-u-graphics';
const TITLE_PIC = './title.webp';                 // the title screen as a still picture: shown only where the living one cannot be drawn
/** The graphics the player chose: 'full', 'light', or null (not chosen: phones and tablets start light, computers full). */
export const graphicsChoice = () => load(GRAPHICS_KEY);

/**
 * opts: { hasSave, low (the graphics now), controls ([[key, what]]), volume() and setVolume(part, v) for the sound,
 * muted() and setMuted(on), canBackup() (there is a game to copy), keeps() (the browser has the game when it is closed), onContinue(), onNew(), onMainMenu(),
 * onRestart() (save and load the page again, for a graphics change; a game being played goes on), backup() (a copy of the game, as a file),
 * readBackup(text) (what a copy holds, or null if it is not one), onRestore(text) }.
 */
const NOT_KEPT = '<b class="bad">This browser is not keeping your game.</b> It is gone when you close this page. Save a copy first (in Settings), and load it when you come back.';
const escaped = (t) => t.replace(/&/g, '&amp;').replace(/</g, '&lt;');
export function createMenu(opts) {
  const el = document.createElement('div');
  el.className = 'menu';
  document.body.appendChild(el);
  let mode = null, view = 'main', confirmNew = false, waiting = '', said = '', copy = null, refused = false;      // waiting: the control that takes the next key pressed; said: what just happened; copy: a saved copy, read and waiting for a yes

  const button = (act, label, extra = '') => `<button data-act="${act}" ${extra}>${label}</button>`;
  const choice = (label, options) => `<div class="pick"><span>${label}</span><div class="choice">${options.map(([act, name, on]) => button(act, name, on ? 'class="picked" aria-pressed="true"' : 'aria-pressed="false"')).join('')}</div></div>`;
  const slider = (label, data, value, min = 0, max = 100) => `<label>${label}<input type="range" min="${min}" max="${max}" ${data} value="${Math.round(value)}"></label>`;
  const full = () => (desktop ? desktop.isFull() : !!document.fullscreenElement);
  let drawn = '';
  /** focus: the button to stay on, when only part of a page changed. */
  function draw(focus = '') {
    const page = mode + view + confirmNew + !!copy, kept = page === drawn ? el.querySelector('.panel')?.scrollTop || 0 : 0; drawn = page;
    el.className = `menu on ${mode}`;
    showStill();
    const back = button('back', 'Back', 'class="back"');
    if (copy) {
      el.innerHTML = `<div class="panel"><h2>Load this copy?</h2><p>${copy.about}</p><p>It replaces the game you have now. To keep that one too, go back and save a copy of it first.</p>
        <div class="row">${button('restore-yes', 'Load the copy', 'class="go"')}${button('restore-no', 'Back', 'class="back"')}</div></div>`;
    } else if (view === 'slow') {
      el.innerHTML = `<div class="panel"><h2>The game is running slowly</h2><p>Light graphics run much faster on this computer. The worlds stay the same: only the long shadows and the glow go.</p>
        <p class="note">Switching takes a few seconds, and you go on from here. You can change it back at any time in Settings.</p>
        <div class="buttons">${button('slow-light', 'Switch to Light', 'class="go"')}${button('slow-keep', 'Keep Full')}</div></div>`;
    } else if (view === 'settings') {
      const v = opts.volume(), gfx = graphicsChoice() || (opts.low ? 'light' : 'full'), changed = (gfx === 'light') !== opts.low;
      el.innerHTML = `<div class="panel settings"><h2>Settings</h2>
        <h4>Sound</h4>${choice('All sound', [['sound-on', 'On', !opts.muted()], ['sound-off', 'Off', opts.muted()]])}
        <div class="volumes${opts.muted() ? ' off' : ''}">${[['music', 'Music'], ['ambience', 'Surroundings'], ['effects', 'Effects']].map(([k, label]) => slider(label, `data-vol="${k}"`, (v[k] ?? 0.7) * 100)).join('')}</div>
        <h4>Camera and controls</h4><div class="volumes">${slider('Camera speed', 'data-camera', cameraSpeed() * 100, 20, 200)}</div>
        <div class="row keysrow">${button('keys', 'Change keys')}</div>
        <h4>Screen</h4>${desktop || document.fullscreenEnabled ? choice('Show the game', [['screen-full', 'Full screen', full()], ['screen-window', 'In a window', !full()]]) : ''}
        ${refused ? '<p class="note"><b class="bad">Full screen is not allowed here.</b> Open the game in your own browser to use it.</p>' : ''}
        ${choice('Graphics', [['gfx-full', 'Full', gfx === 'full'], ['gfx-light', 'Light', gfx === 'light']])}
        <p class="note">Light: no glow and no shadows, for slower graphics. ${changed ? `It takes effect when the game starts again. ${button('restart', 'Restart now', 'class="inline"')}` : ''}</p>
        <h4>Saved game</h4><div class="row two">${button('backup', 'Save a copy', opts.canBackup() ? '' : 'disabled')}${button('restore', 'Load a copy')}</div>
        <p class="note">${said || (!opts.keeps() ? NOT_KEPT : desktop ? 'The game saves itself on this computer. A copy is a file you keep. It also moves your game to another computer, or to and from the browser version.' : 'The game saves itself in this browser. A copy is a file you keep: clearing the browser does not touch it, and it moves your game to another computer.')}</p>
        <input type="file" accept=".json,application/json" hidden>
        <div class="row">${back}</div></div>`;
    } else if (view === 'keys') {
      el.innerHTML = `<div class="panel wide"><h2>Change keys</h2><p class="note" role="status">${said || (waiting ? 'Press the new key. Esc keeps the old one.' : 'Choose a control, then press the key you want for it. The arrow keys also move, and Esc always closes and pauses.')}</p>
        <div class="binds">${ACTIONS.map(([a, what]) => `<button data-act="bind" data-bind="${a}" class="${waiting === a ? 'waiting' : ''}"><span>${what}</span><kbd class="${keyOf(a) === a ? '' : 'own'}">${waiting === a ? '…' : escaped(keyName(keyOf(a)))}</kbd></button>`).join('')}</div>
        <div class="row">${button('keys-reset', 'Back to the first keys', keysChanged() ? '' : 'disabled')}${button('back', 'Done', 'class="back"')}</div></div>`;
    } else if (view === 'credits') {
      const m = maker();
      el.innerHTML = `<div class="panel credits"><h2>Credits</h2>
        <div class="head"><p class="game">${m.game.toUpperCase()}</p><p class="by">A game by</p><h3>${m.by}</h3><p class="job">${[...m.roles, m.from].join(' · ')}</p></div>
        <h4>${m.made}</h4><p>${m.by}</p>
        <h4>Built with</h4><p>${m.built}</p>
        ${m.thanks.length ? `<h4>Special thanks</h4><p>${m.thanks.join(' · ')}</p>` : ''}
        <p class="note">${m.licence} · © ${m.year} ${m.by}</p>
        <div class="row">${back}</div></div>`;
    } else if (view === 'controls') {
      el.innerHTML = `<div class="panel wide"><h2>Controls</h2>${[['Keyboard and mouse', controlRows(opts.controls)], ['Controller', PAD_CONTROLS]].sort((a, b) => (usingPad() ? (a[0] === 'Controller' ? -1 : 1) : 0))
        .map(([title, rows]) => `<h4>${title}</h4><div class="keys">${rows.map(([k, what]) => `<kbd>${escaped(k)}</kbd><span>${what}</span>`).join('')}</div>`).join('')}
        <p class="note">On a touch screen the stick moves you and the buttons round it do the rest. Hold a finger on an item in the hotbar to find the nearest one.</p>
        <div class="row">${button('keys', 'Change keys')}${back}</div></div>`;
    } else if (confirmNew) {
      el.innerHTML = `<div class="panel"><h2>Start a new game?</h2><p>Your game so far is replaced by the new one.</p>
        <div class="row">${button('new-yes', 'Start a new game', 'class="go"')}${button('new-no', 'Back', 'class="back"')}</div></div>`;
    } else if (mode === 'title') {
      el.innerHTML = `<div class="titleblock${desktop && opts.hasSave ? ' six' : ''}"><h1>BEYOUND-U</h1><div class="buttons">
        ${opts.hasSave ? button('continue', 'Continue', 'class="go"') : ''}${button('new', 'New game', opts.hasSave ? '' : 'class="go"')}<i class="line"></i>
        ${button('settings', 'Settings')}${button('controls', 'Controls')}${button('credits', 'Credits')}${desktop ? button('quit', 'Quit') : ''}</div></div>`;
    } else {
      el.innerHTML = `<div class="panel"><h2>Paused</h2><div class="buttons">${button('continue', 'Resume', 'class="go"')}${button('settings', 'Settings')}${button('controls', 'Controls')}${button('credits', 'Credits')}${button('mainmenu', 'Main menu')}</div>${opts.keeps() ? '' : `<p class="note">${NOT_KEPT}</p>`}</div>`;
    }
    if (canvas) el.prepend(canvas);                                      // the living picture stays behind every page of the title screen
    const panel = el.querySelector('.panel'); if (panel && kept) panel.scrollTop = kept;
    (focus && el.querySelector(focus) || el.querySelector('.go, .buttons button') || el.querySelector('.picked, [data-bind]') || el.querySelector('.back'))?.focus({ preventScroll: true });
  }
  // the title screen's living picture: made when the title opens, let go when it closes
  let canvas = null, scene = null, noScene = false;
  const showStill = () => { const on = mode === 'title' && noScene; el.classList.toggle('still', on); el.style.backgroundImage = on ? `url(${TITLE_PIC})` : ''; };
  function showScene() {
    if (canvas || noScene) return;
    const mine = canvas = document.createElement('canvas'); mine.id = 'titlescene'; mine.setAttribute('aria-hidden', 'true');
    createTitleScene(mine, { low: opts.low }).then((s) => {
      if (canvas !== mine) return s.dispose();
      scene = s; mine.classList.add('on');
    }).catch((e) => { console.warn('The title screen is shown as a still picture', e); if (canvas === mine) { mine.remove(); canvas = null; } noScene = true; showStill(); });
  }
  function dropScene() { scene?.dispose(); canvas?.remove(); scene = canvas = null; }
  const leave = () => { waiting = said = ''; copy = null; refused = false; };
  /** Back from a page: changing keys goes back to the page it was opened from. */
  let keysFrom = 'settings';
  const goBack = () => { const to = view === 'keys' ? keysFrom : 'main'; leave(); view = to; confirmNew = false; draw(); };
  /** A copy of the game, saved as a file. */
  function saveCopy() {
    const { name, text } = opts.backup(), a = document.createElement('a');
    a.href = URL.createObjectURL(new Blob([text], { type: 'application/json' })); a.download = name; a.click();
    setTimeout(() => URL.revokeObjectURL(a.href), 10000);
    said = `Saved as ${name}, ${desktop ? 'in your Downloads folder' : 'where your browser puts downloads'}.`; draw('[data-act="backup"]');
  }
  async function openCopy(file) {
    const text = await file.text().catch(() => ''), about = opts.readBackup(text);
    if (about) copy = { text, about }; else said = '<b class="bad">That file is not a Beyound-U game, or it is damaged. Nothing was changed.</b>';
    draw('[data-act="restore"]');
  }
  function screen(on) {
    refused = false;
    if (desktop) return desktop.setFull(on);
    (on ? document.documentElement.requestFullscreen() : full() ? document.exitFullscreen() : Promise.resolve())?.catch?.(() => {});
    if (on) setTimeout(() => { if (!full() && mode && view === 'settings') { refused = true; draw('[data-act="screen-full"]'); } }, 900);       // some browsers say no, some say nothing at all
  }

  /** Stay on full graphics: a choice like one made in Settings, so it is not offered again. */
  function keepFull() { store(GRAPHICS_KEY, 'full'); close(); opts.onContinue(); }

  el.addEventListener('click', (e) => {
    const b = e.target.closest('button[data-act]'); if (!b) return;
    const act = b.dataset.act;
    if (act === 'continue') { close(); opts.onContinue(); }
    else if (act === 'new') { if (opts.hasSave) { confirmNew = true; draw(); } else { close(); opts.onNew(); } }
    else if (act === 'new-yes') { close(); opts.onNew(); }
    else if (act === 'new-no') { confirmNew = false; draw(); }
    else if (act === 'settings' || act === 'controls' || act === 'credits') { leave(); view = act; draw(); }
    else if (act === 'back') goBack();
    else if (act === 'sound-on' || act === 'sound-off') { opts.setMuted(act === 'sound-off'); draw(`[data-act="${act}"]`); }
    else if (act === 'screen-full' || act === 'screen-window') screen(act === 'screen-full');
    else if (act === 'keys') { keysFrom = view; leave(); view = 'keys'; draw(); }
    else if (act === 'bind') { said = ''; waiting = waiting === b.dataset.bind ? '' : b.dataset.bind; draw(`[data-bind="${b.dataset.bind}"]`); }
    else if (act === 'keys-reset') { leave(); resetKeys(); said = 'Every control has its first key again.'; draw('.back'); }
    else if (act === 'backup') saveCopy();
    else if (act === 'restore') { said = ''; el.querySelector('input[type=file]').click(); }
    else if (act === 'restore-yes') opts.onRestore(copy.text);
    else if (act === 'restore-no') { copy = null; draw('[data-act="restore"]'); }
    else if (act === 'mainmenu') opts.onMainMenu();
    else if (act === 'quit') desktop.quit();
    else if (act === 'gfx-full' || act === 'gfx-light') { store(GRAPHICS_KEY, act.slice(4)); draw(`[data-act="${act}"]`); }
    else if (act === 'restart') opts.onRestart();
    else if (act === 'slow-light') { store(GRAPHICS_KEY, 'light'); opts.onRestart(); }
    else if (act === 'slow-keep') keepFull();
  });
  el.addEventListener('input', (e) => { const k = e.target.dataset.vol; if (k) opts.setVolume(k, e.target.value / 100); if ('camera' in e.target.dataset) setCameraSpeed(e.target.value / 100); });
  el.addEventListener('change', (e) => { if (e.target.type === 'file' && e.target.files[0]) openCopy(e.target.files[0]); });
  const turned = () => { if (mode && view === 'settings' && !copy) draw(full() ? '[data-act="screen-full"]' : '[data-act="screen-window"]'); };
  document.addEventListener('fullscreenchange', turned); addEventListener('beyound-full', turned);
  addEventListener('beyound-keys', () => { if (mode && view === 'controls') draw(); });
  // the new key for a control: taken before anything else hears it
  addEventListener('keydown', (e) => {
    if (!mode || !waiting || e.repeat) return;
    e.preventDefault(); e.stopImmediatePropagation();
    const a = waiting, name = (x) => ACTIONS.find(([k]) => k === x)[1];
    if (e.code === 'Escape' || e.padAction) { waiting = ''; return draw(`[data-bind="${a}"]`); }
    const got = setKey(a, e.code);
    if (!got) { said = '<b class="bad">That key cannot be used. Press another one.</b>'; return draw(`[data-bind="${a}"]`); }
    waiting = ''; said = got === 'ok' ? `${name(a)}: ${escaped(keyName(keyOf(a)))}.` : `${name(a)}: ${escaped(keyName(keyOf(a)))}. ${name(got)} used that key and has ${escaped(keyName(keyOf(got)))} now.`;
    draw(`[data-bind="${a}"]`);
  }, true);
  addEventListener('keydown', (e) => {
    if (!mode || actionOfEvent(e) !== 'Escape') return;
    if (copy) { copy = null; draw('[data-act="restore"]'); }
    else if (view === 'slow') keepFull();
    else if (view !== 'main' || confirmNew) goBack();
    else if (mode === 'pause') { close(); opts.onContinue(); }
  });
  // up and down (or the player's own keys for walking) go through a menu's buttons, as in any game; Enter picks
  addEventListener('keydown', (e) => {
    if (!mode || waiting) return;
    const code = actionOfEvent(e), step = code === 'ArrowDown' || code === 'KeyS' ? 1 : code === 'ArrowUp' || code === 'KeyW' ? -1 : 0, list = [...el.querySelectorAll('.buttons button')];
    if (!step || !list.length) return;
    e.preventDefault(); list[(list.indexOf(document.activeElement) + step + list.length) % list.length].focus();
  });

  function open(m, page = 'main') { leave(); if (m === 'title') showScene(); else dropScene(); mode = m; view = page; confirmNew = false; draw(); }
  function close() { leave(); dropScene(); mode = null; drawn = ''; el.className = 'menu'; el.innerHTML = ''; el.style.backgroundImage = ''; }
  return {
    title: () => open('title'),
    pause: (page) => open('pause', page),
    close,
    get open() { return !!mode; },
    get mode() { return mode; },
    get scene() { return scene; },
    set hasSave(v) { opts.hasSave = v; },
  };
}
