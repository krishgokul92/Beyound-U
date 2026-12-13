// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// Keyboard, mouse, touch and controller, reduced to one small object the game reads each frame.
import { actionOfEvent, cameraSpeed } from './controls.js';
import { sticks } from './pad.js';

export function createInput(canvas) {
  const keys = new Set();
  const st = { x: 0, y: 0, walk: false, harvest: false, camDX: 0, camDY: 0, zoom: 0, use: [], pressed: [] };
  const touch = { stick: null, sx: 0, sy: 0, act: false, fire: false, jump: false, sprint: false, cam: null };
  const useKeys = { Digit1: 'air', Digit2: 'food', Digit3: 'water', Digit4: 'heal' };       // a class: whichever item of that kind you carry

  addEventListener('keydown', (e) => {
    if (e.ctrlKey || e.altKey || e.metaKey) { keys.clear(); return; }     // a shortcut for the browser or the system: its keys may never come back up here
    if (e.repeat) return;
    const code = actionOfEvent(e);                                       // the control this key works, by the name the game has for it
    if (!code) return;
    keys.add(code);
    if (useKeys[code]) st.use.push(useKeys[code]);
    st.pressed.push(code);
  });
  addEventListener('keyup', (e) => keys.delete(actionOfEvent(e)));
  addEventListener('beyound-keys', (e) => { if (e.detail.moved) keys.clear(); });                  // the keys were changed: nothing stays held under an old one
  addEventListener('blur', () => keys.clear());                            // a key held while the game loses the keyboard would stay held
  document.addEventListener('visibilitychange', () => { if (document.hidden) keys.clear(); });

  // the page round the game (itch.io shows it in a frame) must not scroll when a key or the wheel is meant for the game
  const SCROLLERS = new Set(['Space', 'ArrowUp', 'ArrowDown', 'ArrowLeft', 'ArrowRight', 'PageUp', 'PageDown', 'Home', 'End']);
  const scrolls = (el) => { while (el && el !== document.body && !(el.scrollHeight > el.clientHeight + 4 && /auto|scroll/.test(getComputedStyle(el).overflowY))) el = el.parentElement; return !!el && el !== document.body; };
  addEventListener('keydown', (e) => { if (SCROLLERS.has(e.code) && !e.target.closest?.('button, input, select, textarea, a') && !scrolls(e.target)) e.preventDefault(); });
  addEventListener('wheel', (e) => { if (!e.ctrlKey && !scrolls(e.target)) e.preventDefault(); }, { passive: false });

  let drag = null, down = null, box = null, boxMode = false;     // boxMode (the colony view): the left button draws a selection box, the right one turns the camera
  const pointer = { x: 0, y: 0 };
  canvas.addEventListener('pointerdown', (e) => {
    if (e.pointerType === 'touch') { document.body.classList.add('touch-on'); touch.cam = { id: e.pointerId, x: e.clientX, y: e.clientY }; return; }
    if (boxMode && e.button === 0) { box = { x0: e.clientX, y0: e.clientY, x1: e.clientX, y1: e.clientY }; down = { x: e.clientX, y: e.clientY }; grab(canvas, e); return; }
    drag = { x: e.clientX, y: e.clientY };
    down = { x: e.clientX, y: e.clientY };
    grab(canvas, e);
  });
  canvas.addEventListener('pointermove', (e) => {
    if (e.pointerType === 'touch') {
      if (touch.cam && touch.cam.id === e.pointerId) { st.camDX += e.clientX - touch.cam.x; st.camDY += e.clientY - touch.cam.y; touch.cam.x = e.clientX; touch.cam.y = e.clientY; }
      return;
    }
    pointer.x = e.clientX; pointer.y = e.clientY;
    if (box) { box.x1 = e.clientX; box.y1 = e.clientY; st.box = Math.hypot(box.x1 - box.x0, box.y1 - box.y0) > 6 ? { ...box } : null; return; }
    if (!drag) return;
    st.camDX += e.clientX - drag.x; st.camDY += e.clientY - drag.y;
    drag = { x: e.clientX, y: e.clientY };
  });
  const end = (e) => {
    if (box && e.type === 'pointerup' && Math.hypot(e.clientX - box.x0, e.clientY - box.y0) >= 6) { st.boxDone = { x0: Math.min(box.x0, e.clientX), y0: Math.min(box.y0, e.clientY), x1: Math.max(box.x0, e.clientX), y1: Math.max(box.y0, e.clientY) }; st.pressed.push('Box'); down = null; }
    box = null; st.box = null;
    if (down && e.type === 'pointerup' && Math.hypot(e.clientX - down.x, e.clientY - down.y) < 6) { pointer.x = e.clientX; pointer.y = e.clientY; st.pressed.push('Click'); } down = null; drag = null; if (touch.cam && touch.cam.id === e.pointerId) touch.cam = null; };
  canvas.addEventListener('pointerup', end);
  canvas.addEventListener('pointercancel', end);
  canvas.addEventListener('wheel', (e) => { st.zoom += Math.sign(e.deltaY); e.preventDefault(); }, { passive: false });
  canvas.addEventListener('contextmenu', (e) => e.preventDefault());

  /** Keep a finger's moves even when it slides off the button; some browsers refuse, and the button still works without it. */
  const grab = (el, e) => { try { el.setPointerCapture(e.pointerId); } catch { /* not every pointer can be captured */ } };
  function bindTouch(stickEl, actEl, fireEl, jumpEl, scanEl, sprintEl, flareEl, walkEl) {
    walkEl.addEventListener('pointerdown', (e) => { e.stopPropagation(); st.pressed.push('KeyX'); });   // walk on (or stop): sits on the stick, but is not the stick
    sprintEl.addEventListener('pointerdown', (e) => { touch.sprint = true; grab(sprintEl, e); });
    for (const type of ['pointerup', 'pointercancel']) sprintEl.addEventListener(type, () => { touch.sprint = false; });
    flareEl.addEventListener('pointerdown', () => st.pressed.push('KeyG'));
    jumpEl.addEventListener('pointerdown', (e) => { touch.jump = true; grab(jumpEl, e); });
    for (const type of ['pointerup', 'pointercancel']) jumpEl.addEventListener(type, () => { touch.jump = false; });
    scanEl.addEventListener('pointerdown', () => st.pressed.push('KeyQ'));
    fireEl.addEventListener('pointerdown', (e) => { touch.fire = true; grab(fireEl, e); });
    for (const type of ['pointerup', 'pointercancel']) fireEl.addEventListener(type, () => { touch.fire = false; });
    const knob = stickEl.querySelector('i');
    const move = (e) => {
      const r = stickEl.getBoundingClientRect();
      let dx = (e.clientX - (r.left + r.width / 2)) / (r.width / 2), dy = (e.clientY - (r.top + r.height / 2)) / (r.height / 2);
      const m = Math.hypot(dx, dy);
      if (m > 1) { dx /= m; dy /= m; }
      touch.sx = dx; touch.sy = -dy;
      knob.style.transform = `translate(${dx * 36}px, ${dy * 36}px)`;
    };
    stickEl.addEventListener('pointerdown', (e) => { touch.stick = e.pointerId; grab(stickEl, e); move(e); });
    stickEl.addEventListener('pointermove', (e) => { if (touch.stick === e.pointerId) move(e); });
    const up = () => { touch.stick = null; touch.sx = touch.sy = 0; knob.style.transform = ''; };
    stickEl.addEventListener('pointerup', up);
    stickEl.addEventListener('pointercancel', up);
    actEl.addEventListener('pointerdown', (e) => { touch.act = true; st.pressed.push('KeyE'); grab(actEl, e); });
    actEl.addEventListener('pointerup', () => { touch.act = false; });
    actEl.addEventListener('pointercancel', () => { touch.act = false; });
  }

  function read() {
    const k = (c) => keys.has(c);
    let x = (k('KeyD') || k('ArrowRight') ? 1 : 0) - (k('KeyA') || k('ArrowLeft') ? 1 : 0);
    let y = (k('KeyW') || k('ArrowUp') ? 1 : 0) - (k('KeyS') || k('ArrowDown') ? 1 : 0);
    if (touch.stick !== null) { x = touch.sx; y = touch.sy; }
    else if (sticks.x || sticks.y) { x = sticks.x; y = sticks.y; }
    const turn = cameraSpeed();
    const out = { x, y, walk: false, sprint: k('ShiftLeft') || k('ShiftRight') || touch.sprint, harvest: k('KeyE') || touch.act, jump: k('Space') || touch.jump,
      fire: k('KeyF') || touch.fire, camDX: (st.camDX + sticks.camX) * turn, camDY: (st.camDY + sticks.camY) * turn, zoom: st.zoom, use: st.use, pressed: st.pressed, pointer, box: st.box, boxDone: st.boxDone };
    st.camDX = st.camDY = sticks.camX = sticks.camY = st.zoom = 0; st.use = []; st.pressed = []; st.boxDone = null;
    return out;
  }
  return { read, bindTouch, queueUse: (key) => st.use.push(key), setBoxMode: (on) => { boxMode = on; box = null; st.box = null; } };
}
