// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// A controller. Its buttons are sent on as the keys they stand for, so the game, the flights and the menus need not know
// about it. Over a menu, a panel or the colony view it moves a pointer instead: the D-pad jumps from button to button,
// the left stick moves freely, A presses what is under it, B goes back.
import { usePad, usingPad } from './controls.js';

const DEAD = 0.18, REPEAT = [0.38, 0.11];
const [A, B, X, Y, LB, RB, LT, RT, VIEW, MENU, L3, R3, UP, DOWN, LEFT, RIGHT] = Array.from({ length: 16 }, (_, i) => i);
const PLAY = { [A]: 'Space', [X]: 'KeyE', [Y]: 'KeyC', [RB]: 'KeyG', [LT]: 'ShiftLeft', [RT]: 'KeyF', [VIEW]: 'KeyM', [MENU]: 'Escape', [L3]: 'KeyX', [R3]: 'KeyV', [UP]: 'Digit1', [RIGHT]: 'Digit2', [DOWN]: 'Digit3', [LEFT]: 'Digit4' };
const WITH_LB = { [A]: 'KeyT', [B]: 'KeyB', [X]: 'KeyR', [Y]: 'KeyJ', [VIEW]: 'KeyH', [UP]: 'Digit5', [RIGHT]: 'Digit6', [DOWN]: 'Digit7', [LEFT]: 'Digit8' };
const CLICKABLE = 'button, input, [data-sel], [data-deal], [data-fact], [data-f], .slot, .round, [data-power]';
/** What can be open over the game, the one on top first. */
const PANELS = ['.menu.on', '.story.open', '.banner', '.space.map', '.regionmap.open', '.craft.open', '.factionpanel.open', '.help.open'];

/** The sticks now, for the game's own reading: move x and y (-1..1), and the camera's turn in pixels since it was last read. */
export const sticks = { x: 0, y: 0, camX: 0, camY: 0 };
const curve = (v) => { const m = Math.abs(v); return m < DEAD ? 0 : Math.sign(v) * ((m - DEAD) / (1 - DEAD)) ** 1.6; };
const send = (type, action) => { const e = new KeyboardEvent(type, { code: action, bubbles: true }); e.padAction = action; dispatchEvent(e); };

/** opts: { colony() (the colony view is open), canClose() (B has something to cancel besides a panel) }. Call poll() once a frame. */
export function createPad({ colony, canClose }) {
  const dot = document.createElement('div'); dot.className = 'padpoint'; document.body.appendChild(dot);
  const at = { x: innerWidth / 2, y: innerHeight / 2 };
  let was = [], sent = {}, where = '', scanArmed = false, held = null, drag = null, wait = 0, dir = '', last = 0, index = -1;

  const shown = (el) => { const r = el.getBoundingClientRect(); return r.width > 4 && r.height > 4 && getComputedStyle(el).visibility !== 'hidden'; };
  const panel = () => PANELS.map((s) => document.querySelector(s)).find((el) => el && (!el.matches('.banner') || (el.style.display !== 'none' && el.querySelector('button')))) || null;
  const fire = (el, type, more = {}) => el.dispatchEvent(new PointerEvent(type, { bubbles: true, cancelable: true, clientX: at.x, clientY: at.y, button: type === 'pointermove' ? -1 : 0, buttons: type === 'pointerup' ? 0 : 1, pointerId: 1, pointerType: 'mouse', isPrimary: true, ...more }));
  const under = () => document.elementFromPoint(at.x, at.y);
  const place = (x, y) => {
    at.x = Math.max(6, Math.min(innerWidth - 6, x)); at.y = Math.max(6, Math.min(innerHeight - 6, y));
    dot.style.transform = `translate(${at.x}px, ${at.y}px)`;
    const el = held || under(); if (el) fire(el, 'pointermove', { buttons: held ? 1 : 0 });
  };
  const centre = (el) => { const r = el.getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; };
  const choices = (root) => [...root.querySelectorAll(CLICKABLE)].filter((el) => !el.disabled && shown(el) && (el.closest('.panel, .body, .list, .card') || root.matches('.menu, .story, .banner') || (() => { const [x, y] = centre(el), top = document.elementFromPoint(x, y); return top && (el.contains(top) || top.contains(el)); })()));
  const goTo = (el) => { el.scrollIntoView({ block: 'nearest', inline: 'nearest' }); place(...centre(el)); if (el.matches('button, input')) el.focus({ preventScroll: true }); };
  /** To the nearest button that way: straight ahead counts for more than to the side. */
  function jump(root, dx, dy) {
    const now = under(), slider = now?.closest?.('input[type=range]');
    if (slider && dx) { slider.value = Number(slider.value) + dx * 5; slider.dispatchEvent(new Event('input', { bubbles: true })); return; }
    let best = null, bestD = Infinity;
    for (const el of choices(root)) {
      const [x, y] = centre(el), r = el.getBoundingClientRect(), ahead = (x - at.x) * dx + (y - at.y) * dy;
      const side = dy ? Math.max(0, r.left - at.x, at.x - r.right) : Math.max(0, r.top - at.y, at.y - r.bottom);      // nothing to the side while it lies straight that way
      if (ahead < 6 || (now && el.contains(now))) continue;
      const d = ahead + side * 2.4 + (dy ? Math.abs(x - at.x) : Math.abs(y - at.y)) * 0.05;
      if (d < bestD) { bestD = d; best = el; }
    }
    if (best) goTo(best);
  }
  function press() { held = under(); if (held) fire(held, 'pointerdown'); }
  function release(click = true) {
    const el = held; held = null; if (!el) return;
    fire(el, 'pointerup');
    if (click && el.isConnected && under() && (el === under() || el.contains(under()))) (el.closest('button, input') || el).click?.();
  }
  /** A menu's page changed: its own choice of where to start is under the pointer. */
  const follow = () => { const menu = document.querySelector('.menu.on'), el = document.activeElement; if (menu && menu.contains(el) && el !== under()?.closest('button, input')) goTo(el); };
  function goBack(root) {
    if (!root.matches('.menu')) return send('keydown', 'Escape'), send('keyup', 'Escape');
    const b = root.querySelector('[data-act="back"], [data-act="new-no"], [data-act="restore-no"]');
    if (b) b.click(); else if (root.matches('.pause')) { send('keydown', 'Escape'); send('keyup', 'Escape'); }
  }
  /** Let go of everything: the screen changed under the buttons. */
  function letGo() { for (const a of Object.values(sent)) send('keyup', a); sent = {}; release(false); scanArmed = false; endDrag(); }
  function endDrag() { if (!drag) return; fire(drag.el, 'pointerup', { clientX: drag.x, clientY: drag.y }); drag = null; }
  /** The right stick over a panel: scrolls it, or turns the star map and slides the map. */
  function scroll(root, rx, ry, dt) {
    let el = under(); while (el && el !== document.body && !(el.scrollHeight > el.clientHeight + 4 && /auto|scroll/.test(getComputedStyle(el).overflowY))) el = el.parentElement;
    if (el && el !== document.body) { el.scrollTop += ry * 900 * dt; return; }
    const map = root.matches('.space, .regionmap') && root.querySelector('canvas');
    if (!map || (!rx && !ry)) return endDrag();
    if (!drag) { const [x, y] = centre(map); drag = { el: map, x, y }; fire(map, 'pointerdown', { clientX: x, clientY: y }); }
    drag.x -= rx * 420 * dt; drag.y -= ry * 420 * dt;
    fire(map, 'pointermove', { clientX: drag.x, clientY: drag.y, buttons: 1 });
  }

  function poll(now = performance.now()) {
    const dt = Math.min(0.05, (now - last) / 1000); last = now;
    const all = [...(navigator.getGamepads?.() || [])].filter((g) => g && g.connected && g.buttons.length >= 10);
    const busy = (g) => g.buttons.some((b) => b.pressed || b.value > 0.4) || g.axes.slice(0, 4).some((v) => Math.abs(v) > 0.45);
    const active = all.find((g) => g.index !== index && busy(g)) || all.find((g) => g.index === index);
    if (!active) { if (index >= 0) { letGo(); was = []; index = -1; sticks.x = sticks.y = 0; usePad(false); } dot.classList.remove('on'); return; }
    index = active.index;
    if (busy(active)) usePad(true);
    const on = Array.from({ length: 16 }, (_, i) => { const b = active.buttons[i]; return !!b && (b.pressed || b.value > 0.4); });
    const [lx, ly, rx, ry] = [0, 1, 2, 3].map((i) => curve(active.axes[i] || 0));
    const down = (i) => on[i] && !was[i], up = (i) => !on[i] && was[i];

    const root = panel(), over = root || (colony() ? document.getElementById('hud') : null), key = root ? PANELS.find((s) => root.matches(s)) : over ? 'colony' : '';
    if (key !== where) {                                                 // a panel opened or closed: its first button is under the pointer
      letGo(); where = key; was = on.map(() => true);                    // a button still down from before does nothing here until it is let go
      if (root) { const all = choices(root), first = root.querySelector('.go:not(:disabled)') || all.find((el) => !el.matches('.x, .menubtn, .crumbs button')) || all[0]; if (first) goTo(first); } else if (over) place(innerWidth / 2, innerHeight / 2);
    }
    dot.classList.toggle('on', !!over && usingPad());
    const acts = on.map((v, i) => (down(i) ? 1 : up(i) ? -1 : 0));
    was = on;

    if (over) {
      sticks.x = root ? 0 : lx; sticks.y = root ? 0 : -ly;               // the colony view still pans with the left stick
      const [px, py] = root ? [lx, ly] : [rx, ry];
      if (px || py) place(at.x + px * 1100 * dt, at.y + py * 1100 * dt);
      if (root) {
        scroll(root, rx, ry, dt);
        if (root.matches('.space, .regionmap') && (on[LT] || on[RT])) root.querySelector('canvas').dispatchEvent(new WheelEvent('wheel', { bubbles: true, cancelable: true, deltaY: root.matches('.space') ? (on[LT] ? 1 : -1) * 900 * dt : (wait -= dt) < 0 ? ((wait = 0.12), on[LT] ? 1 : -1) : 0 }));
      } else sticks.camX += ((on[RT] ? 1 : 0) - (on[LT] ? 1 : 0)) * 420 * dt;
      const way = on[UP] ? 'u' : on[DOWN] ? 'd' : on[LEFT] ? 'l' : on[RIGHT] ? 'r' : '';
      if (way !== dir) { dir = way; wait = REPEAT[0]; if (way) jump(over, ...{ u: [0, -1], d: [0, 1], l: [-1, 0], r: [1, 0] }[way]); }
      else if (way && (wait -= dt) <= 0) { wait = REPEAT[1]; jump(over, ...{ u: [0, -1], d: [0, 1], l: [-1, 0], r: [1, 0] }[way]); }
      if (acts[A] === 1) press(); if (acts[A] === -1) { release(); follow(); }
      if (acts[B] === 1) { goBack(over); follow(); }
      const also = root ? { '.craft.open': [Y, 'KeyC'], '.regionmap.open': [VIEW, 'KeyM'] }[key] : [R3, 'KeyV'];      // the button that opened it closes it
      if (also && acts[also[0]] === 1) { send('keydown', also[1]); send('keyup', also[1]); }
      if (acts[MENU] === 1 && root?.matches('.menu.pause')) goBack(root);
      if (!root && acts[MENU] === 1) goBack(over);
      return;
    }
    sticks.x = lx; sticks.y = -ly; sticks.camX += rx * 900 * dt; sticks.camY += ry * 620 * dt;
    if (acts[LB] === 1) scanArmed = true;
    for (let i = 0; i < 16; i++) {
      if (acts[i] === 1 && i !== LB) {
        const action = on[LB] ? WITH_LB[i] : i === B ? (canClose() ? 'Escape' : '') : PLAY[i];
        if (on[LB]) scanArmed = false;
        if (action) { sent[i] = action; send('keydown', action); }
      } else if (acts[i] === -1 && sent[i]) { send('keyup', sent[i]); delete sent[i]; }
    }
    if (acts[LB] === -1 && scanArmed) { scanArmed = false; send('keydown', 'KeyQ'); send('keyup', 'KeyQ'); }      // LB alone, let go: scan
  }

  // the keyboard, the mouse or a finger again: prompts name keys again and the pointer goes away
  for (const type of ['keydown', 'pointerdown', 'mousemove']) addEventListener(type, (e) => { if (e.isTrusted && (type !== 'mousemove' || Math.abs(e.movementX) + Math.abs(e.movementY) > 2)) usePad(false); }, { passive: true, capture: true });
  return { poll };
}
