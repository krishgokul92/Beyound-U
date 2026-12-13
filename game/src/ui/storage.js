// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// Where the saved game and the settings are kept: the browser's storage. It can be full (on itch.io every game a player
// tries shares it), and a browser can refuse it altogether, above all when the game runs in a frame on another site and the
// player blocks third-party cookies. Then what would be lost is kept for as long as the page stays open: in the tab's own
// storage, or, where that is refused too, in the name of the window. Both live through the game loading its page again,
// which is how it changes planets. So the game always plays, and says when it cannot keep anything.
const MARK = 'beyound-u-note:';
let refused = false;                              // the browser has no storage for us at all
/** The note in the window's name. Another site can write one too, so it is read only where there is no storage to protect, and never with page code in it. */
function readNote() {
  try { if (window.name.startsWith(MARK) && !/<[a-z!/]/i.test(window.name)) return JSON.parse(window.name.slice(MARK.length)) || {}; } catch { /* not one of ours */ }
  return {};
}
const inTab = (key) => { try { return sessionStorage.getItem(key); } catch { return null; } };
let passing = new Set();                          // what is kept only until the page is closed

/** What was stored under this name, or null. */
export function load(key) {
  const here = inTab(key);
  if (here !== null) { passing.add(key); return here; }                        // only there because the storage had no room: newer than what it holds
  try { return localStorage.getItem(key); } catch { refused = true; }
  const noted = readNote()[key];
  return typeof noted === 'string' ? noted : null;
}
/** Store text under a name; null forgets it. True if the browser will still have it after the game is closed. */
export function store(key, text) {
  try {
    if (text === null) localStorage.removeItem(key); else localStorage.setItem(key, text);
    if (passing.delete(key)) sessionStorage.removeItem(key);
    refused = false;
    return true;
  } catch { if (text !== null) passing.add(key); else passing.delete(key); }
  try { if (text === null) sessionStorage.removeItem(key); else sessionStorage.setItem(key, text); return false; } catch { /* refused as well */ }
  try { refused = true; window.name = MARK + JSON.stringify({ ...readNote(), [key]: text }); } catch { /* it lasts until the page is loaded again */ }
  return false;
}
/** False while the browser keeps nothing for the game: a game ends when its page is closed, unless the player saves a copy. */
export const keeps = () => !refused && !passing.size;
