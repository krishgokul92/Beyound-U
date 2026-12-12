// The menus: the title screen (over the film's four worlds), the pause menu over the game, and what both open: settings
// (sound, graphics) and the controls. The game itself waits while a menu is open.
const GRAPHICS_KEY = 'beyound-u-graphics';
/** The graphics the player chose: 'full', 'light', or null (not chosen: phones and tablets start light, computers full). */
export const graphicsChoice = () => localStorage.getItem(GRAPHICS_KEY);

/**
 * opts: { hasSave, low (the graphics now), controls ([[key, what]]), volume() and setVolume(part, v) for the sound,
 * onContinue(), onNew(), onMainMenu(), onRestart() (save and load the page again, for a graphics change) }.
 */
export function createMenu(opts) {
  const el = document.createElement('div');
  el.className = 'menu';
  document.body.appendChild(el);
  let mode = null, view = 'main', confirmNew = false;

  const button = (act, label, extra = '') => `<button data-act="${act}" ${extra}>${label}</button>`;
  function draw() {
    el.className = `menu on ${mode}`;
    const back = button('back', 'Back', 'class="back"');
    if (view === 'settings') {
      const v = opts.volume(), choice = graphicsChoice() || (opts.low ? 'light' : 'full'), changed = (choice === 'light') !== opts.low;
      el.innerHTML = `<div class="panel"><h2>Settings</h2>
        <h4>Sound</h4><div class="volumes">${[['music', 'Music'], ['ambience', 'Surroundings'], ['effects', 'Effects']].map(([k, label]) => `<label>${label}<input type="range" min="0" max="100" data-vol="${k}" value="${Math.round((v[k] ?? 0.7) * 100)}"></label>`).join('')}</div>
        <h4>Graphics</h4><div class="choice">${button('gfx-full', 'Full', choice === 'full' ? 'class="picked"' : '')}${button('gfx-light', 'Light', choice === 'light' ? 'class="picked"' : '')}</div>
        <p class="note">Light: no glow and no shadows, for slower graphics. ${changed ? `It takes effect when the game starts again. ${button('restart', 'Restart now', 'class="inline"')}` : ''}</p>
        <div class="row">${back}</div></div>`;
    } else if (view === 'controls') {
      el.innerHTML = `<div class="panel wide"><h2>Controls</h2><div class="keys">${opts.controls.map(([k, what]) => `<kbd>${k}</kbd><span>${what}</span>`).join('')}</div>
        <p class="note">On a touch screen the stick moves you and the buttons round it do the rest. Hold a finger on an item in the hotbar to find the nearest one.</p>
        <div class="row">${back}</div></div>`;
    } else if (confirmNew) {
      el.innerHTML = `<div class="panel"><h2>Start a new game?</h2><p>Your game so far is replaced by the new one.</p>
        <div class="row">${button('new-yes', 'Start a new game', 'class="go"')}${button('new-no', 'Back', 'class="back"')}</div></div>`;
    } else if (mode === 'title') {
      el.innerHTML = `<div class="titleblock"><h1>BEYOUND-U</h1><div class="buttons">
        ${opts.hasSave ? button('continue', 'Continue', 'class="go"') : ''}${button('new', 'New game', opts.hasSave ? '' : 'class="go"')}
        ${button('settings', 'Settings')}${button('controls', 'Controls')}</div></div>`;
    } else {
      el.innerHTML = `<div class="panel"><h2>Paused</h2><div class="buttons">${button('continue', 'Resume', 'class="go"')}${button('settings', 'Settings')}${button('controls', 'Controls')}${button('mainmenu', 'Main menu')}</div></div>`;
    }
    el.querySelector('.go, .buttons button, .back')?.focus({ preventScroll: true });
  }

  el.addEventListener('click', (e) => {
    const b = e.target.closest('button[data-act]'); if (!b) return;
    const act = b.dataset.act;
    if (act === 'continue') { close(); opts.onContinue(); }
    else if (act === 'new') { if (opts.hasSave) { confirmNew = true; draw(); } else { close(); opts.onNew(); } }
    else if (act === 'new-yes') { close(); opts.onNew(); }
    else if (act === 'new-no') { confirmNew = false; draw(); }
    else if (act === 'settings' || act === 'controls') { view = act; draw(); }
    else if (act === 'back') { view = 'main'; draw(); }
    else if (act === 'mainmenu') opts.onMainMenu();
    else if (act === 'gfx-full' || act === 'gfx-light') { localStorage.setItem(GRAPHICS_KEY, act.slice(4)); draw(); }
    else if (act === 'restart') opts.onRestart();
  });
  el.addEventListener('input', (e) => { const k = e.target.dataset.vol; if (k) opts.setVolume(k, e.target.value / 100); });
  addEventListener('keydown', (e) => {
    if (!mode || e.code !== 'Escape') return;
    if (view !== 'main' || confirmNew) { view = 'main'; confirmNew = false; draw(); }
    else if (mode === 'pause') { close(); opts.onContinue(); }
  });

  function open(m) { mode = m; view = 'main'; confirmNew = false; draw(); }
  function close() { mode = null; el.className = 'menu'; el.innerHTML = ''; }
  return {
    title: () => open('title'),
    pause: () => open('pause'),
    close,
    get open() { return !!mode; },
    get mode() { return mode; },
    set hasSave(v) { opts.hasSave = v; },
  };
}
