// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// The player's keys. The game knows every control by the key it has at first (KeyE harvests); here the key the player
// chose is turned into that one, so nothing else needs to know. Also the names shown for keys and controller buttons,
// in prompts ("Press E"), on the buttons and in the list of controls; and the camera speed.
const KEYS_KEY = 'beyound-u-keys', CAMERA_KEY = 'beyound-u-camera';
const stored = (key) => { try { return localStorage.getItem(key); } catch { return null; } };
const store = (key, value) => { try { if (value === null) localStorage.removeItem(key); else localStorage.setItem(key, value); } catch { /* blocked: the choice lasts until the game closes */ } };

/** Every control that can be given another key: [its first key, what it does]. Esc always closes and pauses. */
export const ACTIONS = [
  ['KeyW', 'Move forward'], ['KeyS', 'Move back'], ['KeyA', 'Move left'], ['KeyD', 'Move right'], ['ShiftLeft', 'Sprint'], ['Space', 'Jump, jetpack'], ['KeyX', 'Walk on hands-free'],
  ['KeyE', 'Harvest, search, place'], ['KeyF', 'Fire or swing'], ['KeyG', 'Throw a flare'], ['KeyQ', 'Scan'],
  ['Digit1', 'Use air'], ['Digit2', 'Use food'], ['Digit3', 'Use water'], ['Digit4', 'Use healing'],
  ['Digit5', 'Power: Heat'], ['Digit6', 'Power: Water'], ['Digit7', 'Power: Life'], ['Digit8', 'Power: Energy'],
  ['KeyC', 'Craft and build'], ['KeyT', 'Talk and trade'], ['KeyR', 'Rover, turn a building'], ['KeyV', 'Colony view'], ['KeyM', 'Map'], ['KeyJ', 'Star map'], ['KeyB', 'Back to base'], ['KeyH', 'Help'], ['KeyN', 'Sound on or off'],
];
const KNOWN = new Set(ACTIONS.map(([a]) => a));
/** Keys that stay with the game or the browser. */
const RESERVED = /^(Escape|Tab|Enter|NumpadEnter|F\d+|Meta.*|Control.*|Alt.*|ContextMenu|OS.*|CapsLock|PrintScreen|)$/;

/** What was saved, without anything that makes no sense: unknown controls, kept keys, one key for two controls. */
export function readKeys(text) {
  let saved = {};
  try { saved = JSON.parse(text || '{}') || {}; } catch { /* not readable: the first keys */ }
  const out = {};
  for (const [action, key] of Object.entries(saved)) if (KNOWN.has(action) && typeof key === 'string' && !RESERVED.test(key)) out[action] = key;
  const used = ACTIONS.map(([a]) => out[a] || a);
  return new Set(used).size === used.length ? out : {};
}
let custom = readKeys(stored(KEYS_KEY)), back = new Map();
const index = () => { back = new Map(ACTIONS.map(([a]) => [custom[a] || a, a])); };
index();

export const keyOf = (action) => custom[action] || action;
export const keysChanged = () => Object.keys(custom).length > 0;
/** A pressed key, as the control it works: '' when the key was given away and does nothing now. */
export const actionOf = (key) => back.get(key) ?? (KNOWN.has(key) ? '' : key);
/** The same for a keyboard event (a controller sends its buttons as key events that name the control themselves). */
export const actionOfEvent = (e) => e.padAction || actionOf(e.code);

/** Names on screen are drawn again; moved: the keys themselves changed, not only what they are called. */
const changed = (moved = false) => { index(); if (typeof document !== 'undefined') { drawKeyNames(); dispatchEvent(new CustomEvent('beyound-keys', { detail: { moved } })); } };
/** Give a control another key. Returns '' if the key cannot be used; otherwise the control that had it (the two swap), or 'ok'. */
export function setKey(action, key) {
  if (RESERVED.test(key) || !KNOWN.has(action)) return '';
  const other = back.get(key), old = keyOf(action);
  const put = (a, k) => { if (k === a) delete custom[a]; else custom[a] = k; };
  put(action, key);
  if (other && other !== action) put(other, old);
  store(KEYS_KEY, keysChanged() ? JSON.stringify(custom) : null);
  changed(true);
  return other && other !== action ? other : 'ok';
}
export function resetKeys() { custom = {}; store(KEYS_KEY, null); changed(true); }

// ---- names
const NAMES = { Space: 'Space', ShiftLeft: 'Shift', ShiftRight: 'Right Shift', ArrowUp: '↑', ArrowDown: '↓', ArrowLeft: '←', ArrowRight: '→', Escape: 'Esc', Backspace: 'Backspace', Delete: 'Del', Insert: 'Ins', PageUp: 'Page Up', PageDown: 'Page Down',
  Minus: '-', Equal: '=', BracketLeft: '[', BracketRight: ']', Backslash: '\\', Semicolon: ';', Quote: "'", Backquote: '`', Comma: ',', Period: '.', Slash: '/' };
let layout = null;                                  // the letters printed on this keyboard, where the browser can tell (a French one has A where others have Q)
export const keyName = (key) => NAMES[key] && !layout?.get(key) ? NAMES[key] : layout?.get(key)?.toUpperCase() || key.replace(/^Key|^Digit/, '').replace(/^Numpad/, 'Num ');
if (typeof navigator !== 'undefined') navigator.keyboard?.getLayoutMap?.().then((m) => { layout = m; changed(); }).catch(() => {});

/** The controller's button for each control (the names on an Xbox controller, which Steam uses too). */
export const PAD_NAME = { Space: 'A', KeyE: 'X', KeyC: 'Y', Escape: 'B', KeyF: 'RT', ShiftLeft: 'LT', KeyQ: 'LB', KeyG: 'RB', Digit1: 'D-pad ↑', Digit2: 'D-pad →', Digit3: 'D-pad ↓', Digit4: 'D-pad ←',
  KeyT: 'LB+A', KeyB: 'LB+B', KeyR: 'LB+X', KeyJ: 'LB+Y', Digit5: 'LB+D-pad ↑', Digit6: 'LB+D-pad →', Digit7: 'LB+D-pad ↓', Digit8: 'LB+D-pad ←', KeyM: 'View', KeyH: 'LB+View', KeyX: 'L3', KeyV: 'R3' };
let onPad = false;
export const usingPad = () => onPad;
/** A controller was touched last (true), or the keyboard, the mouse or a finger was (false): prompts name that one's buttons. */
export function usePad(on) { if (on === onPad) return; onPad = on; document.body.classList.toggle('pad-on', on); changed(); }

/** What to call a control now: the player's key for it, or the controller's button while one is used. */
export const nameOf = (action) => (onPad && PAD_NAME[action]) || keyName(keyOf(action));
const escaped = (t) => t.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]);
/** A key on screen that keeps up when the player changes it. */
export const kbd = (action, tag = 'kbd', cls = '') => `<${tag}${cls ? ` class="${cls}"` : ''} data-kb="${action}">${escaped(nameOf(action))}</${tag}>`;
export function drawKeyNames() { for (const el of document.querySelectorAll('[data-kb]')) { const name = nameOf(el.dataset.kb); if (el.textContent !== name) el.textContent = name; } }

const tokenAction = (t) => (t === 'Shift' ? 'ShiftLeft' : t === 'Space' ? 'Space' : t === 'Esc' ? 'Escape' : /^\d$/.test(t) ? 'Digit' + t : 'Key' + t);
const MOVE = ['KeyW', 'KeyA', 'KeyS', 'KeyD'];
const SPOKEN = /\bW A S D\b( \(or the left stick\))?|\b(press|Press) 1 2 3\b|\b(Press|press|Hold|hold|holding) (Shift|Space|Esc|[A-Z]|\d)\b(?!'| A S D)|\b(with) ([A-Z])\b(?!'| A S D)|\((hold |press )?([A-Z])\)|\bH(?= shows all controls)/g;
/** The game's texts name controls by their first keys; this says the player's own. wrap puts each name in its box. */
export function keyText(text, wrap = escaped) {
  const name = (t) => wrap(nameOf(tokenAction(t)));
  return (onPad ? text.replace(/\b(d|D)rag (with )?the mouse/g, (m, d) => `${d === 'D' ? 'Use' : 'use'} the right stick`) : text).replace(SPOKEN, (m, stick, use, verb, key, withWord, withKey, paren, parenKey) => {
    if (m.startsWith('W A S D')) return onPad ? 'the left stick' : wrap(MOVE.map(nameOf).join(' ')) + (stick || '');
    if (use) return `${use} ${['1', '2', '3'].map(name).join(' ')}`;
    if (verb) return `${verb} ${name(key)}`;
    if (withWord) return `${withWord} ${name(withKey)}`;
    if (parenKey) return `(${paren || ''}${name(parenKey)})`;
    return name('H');
  });
}
/** The list of controls with the player's own keys: entries that are not keys (Drag mouse) stay as they are. */
export const controlRows = (list) => list.map(([keys, what]) => [/^((Shift|Space|Esc|[A-Z]|\d)( |$))+$/.test(keys) ? keys.split(' ').map((t) => keyName(keyOf(tokenAction(t)))).join(' ') : keys, what]);
/** The same for a controller. */
export const PAD_CONTROLS = [['Left stick', 'Move'], ['Right stick', 'Look around'], ['A', 'Jump · fly with a jetpack'], ['X', 'Harvest, mine, search (hold) · place a building'], ['Y', 'Craft and build'], ['B', 'Close or cancel'],
  ['RT', 'Fire the blaster, or swing your pickaxe'], ['LT', 'Sprint'], ['LB', 'Scan (tap)'], ['RB', 'Throw a flare'], ['D-pad', 'Use air ↑ food → water ↓ healing ←'], ['LB + A', 'Talk and trade'], ['LB + X', 'Rover · turn a building'],
  ['LB + Y', 'Star map'], ['LB + B', 'Back to base'], ['LB + D-pad', 'Powers: Heat ↑ Water → Life ↓ Energy ←'], ['View', 'Map'], ['LB + View', 'Help'], ['L3', 'Walk on hands-free'], ['R3', 'Colony view'], ['Menu', 'Pause'],
  ['In menus', 'Left stick or D-pad moves · A picks · B goes back · right stick scrolls'], ['In the colony view', 'Left stick pans · right stick points · LT and RT turn · hold A and move to pick guards']];

// ---- the camera
let camera = Math.min(2, Math.max(0.2, Number(stored(CAMERA_KEY)) || 1));
export const cameraSpeed = () => camera;
export function setCameraSpeed(v) { camera = Math.min(2, Math.max(0.2, v)); store(CAMERA_KEY, camera === 1 ? null : String(camera)); }
