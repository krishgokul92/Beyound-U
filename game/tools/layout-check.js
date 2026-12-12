// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// A development tool, not part of the game. Paste into the browser console with the game open (or eval it), then call
// __overlap() on any screen: it lists the parts of the HUD that overlap each other, run off the screen edge or cut their
// text off, and counts what an open menu covers (expected). Used for the layout play-test of 2026-12-12 at 1920x1080,
// 1366x768, 1180x820 and 1024x768 iPads (touch, landscape and upright) and a large phone held sideways (932x430).
// Each child of #hud is one unit (a panel, a bar, a button). A unit's footprint is what it actually draws: its
// descendants with a background, a border, an image or their own text, so empty padding never counts as overlap.
window.__overlap = (allow = []) => {
  const W = innerWidth, H = innerHeight, hud = document.getElementById('hud');
  const shown = (e) => { for (let x = e; x && x !== document.body; x = x.parentElement) { const cs = getComputedStyle(x); if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity < 0.05) return false; } return true; };
  const name = (e) => e.id ? '#' + e.id : (typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\s+/).slice(0, 2).join('.') : e.tagName.toLowerCase());
  const draws = (e) => {
    const cs = getComputedStyle(e);
    if (['IMG', 'CANVAS', 'svg', 'BUTTON', 'INPUT'].includes(e.tagName)) return true;
    if (cs.backgroundColor && !/rgba\(0, 0, 0, 0\)|transparent/.test(cs.backgroundColor)) return true;
    if (cs.backgroundImage && cs.backgroundImage !== 'none') return true;
    if (parseFloat(cs.borderTopWidth) + parseFloat(cs.borderLeftWidth) > 0 && !/rgba\(0, 0, 0, 0\)/.test(cs.borderTopColor)) return true;
    return [...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim());
  };
  const WORLD = new Set(['.tags', '.dmg', '.hpbars', '.vignette', '.restveil', '.selbox']);
  const units = [...hud.children].filter((u) => shown(u)).map((u) => {
    const boxes = [u, ...u.querySelectorAll('*')].filter((e) => !(e instanceof SVGElement && e.tagName !== 'svg') && shown(e) && draws(e))
      .map((e) => ({ e, r: e.getBoundingClientRect() })).filter((b) => b.r.width > 1 && b.r.height > 1)
      .map((b) => { for (let x = b.e.parentElement; x && x !== u.parentElement; x = x.parentElement) { const cs = getComputedStyle(x); if (/(auto|scroll|hidden)/.test(cs.overflowY + cs.overflowX)) { const c = x.getBoundingClientRect(); b.r = new DOMRect(Math.max(b.r.left, c.left), Math.max(b.r.top, c.top), Math.min(b.r.right, c.right) - Math.max(b.r.left, c.left), Math.min(b.r.bottom, c.bottom) - Math.max(b.r.top, c.top)); } } return b; })
      .filter((b) => b.r.width > 1 && b.r.height > 1);
    return { u, n: name(u), boxes, world: WORLD.has(name(u)) || [...WORLD].some((w) => u.matches(w)) };
  }).filter((k) => k.boxes.length);
  const kids = [...hud.children], zOf = (u) => { const z = getComputedStyle(u).zIndex; return [z === 'auto' ? 0 : +z, kids.indexOf(u)]; };
  const above = (A, B) => { const [za, ia] = zOf(A.u), [zb, ib] = zOf(B.u); return za !== zb ? za > zb : ia > ib; };
  const MENUS = ['.craft', '.help', '.regionmap', '.space', '.factionpanel', '.bpanel', '.story', '.opening', '.colonypanel'];
  const isMenu = (U) => MENUS.some((m) => U.u.matches(m));
  // inside a panel that scrolls, what is scrolled out of sight is not off the screen
  const scroller = (e, u) => { for (let x = e.parentElement; x && x !== u.parentElement; x = x.parentElement) { const cs = getComputedStyle(x); if (/(auto|scroll)/.test(cs.overflowY + cs.overflowX)) return x; } return null; };
  const label = (e, u) => { const t = (e.innerText || e.alt || '').trim().replace(/\s+/g, ' ').slice(0, 28); return name(e) + (t ? ` "${t}"` : '') + (e === u ? '' : ` in ${name(u)}`); };
  const overlaps = [], world = [], covered = [];
  for (let i = 0; i < units.length; i++) for (let j = i + 1; j < units.length; j++) {
    const A = units[i], B = units[j];
    let worst = null;
    for (const a of A.boxes) for (const b of B.boxes) {
      const w = Math.min(a.r.right, b.r.right) - Math.max(a.r.left, b.r.left), h = Math.min(a.r.bottom, b.r.bottom) - Math.max(a.r.top, b.r.top);
      if (w > 2 && h > 2 && (!worst || w * h > worst.area)) worst = { area: Math.round(w * h), a: label(a.e, A.u), b: label(b.e, B.u), w: Math.round(w), h: Math.round(h) };
    }
    if (!worst) continue;
    const key = `${A.n}|${B.n}`;
    if (allow.some((k) => k === key || k === `${B.n}|${A.n}`)) continue;
    const [T, Bot] = above(A, B) ? [A, B] : [B, A], [ta, tb] = T === A ? [worst.a, worst.b] : [worst.b, worst.a];
    const line = `${ta} drawn over ${tb} (${worst.w}×${worst.h} px)`;
    if (A.world || B.world) world.push(line);
    else if ((isMenu(T) && !isMenu(Bot)) || T.u.matches('.story, .opening, .space, .rotate, .restveil')) covered.push(line);   // a menu over the HUD, or a full-screen card over anything: expected
    else overlaps.push(line);
  }
  const offscreen = [];
  for (const U of units) for (const b of U.boxes) if (!U.world && !scroller(b.e, U.u) && (b.r.left < -1 || b.r.top < -1 || b.r.right > W + 1 || b.r.bottom > H + 1)) { offscreen.push(`${label(b.e, U.u)}: ${Math.round(b.r.left)},${Math.round(b.r.top)} to ${Math.round(b.r.right)},${Math.round(b.r.bottom)}`); break; }
  const clipped = [];
  for (const U of units) if (!U.world) for (const e of U.u.querySelectorAll('*')) {
    if (!shown(e) || !e.childNodes.length || ![...e.childNodes].some((n) => n.nodeType === 3 && n.textContent.trim())) continue;
    const cs = getComputedStyle(e);
    if ((cs.overflow === 'hidden' || cs.overflowX === 'hidden' || cs.textOverflow === 'ellipsis') && (e.scrollWidth > e.clientWidth + 1 || e.scrollHeight > e.clientHeight + 2)) clipped.push(label(e, U.u));
  }
  return { size: `${W}×${H}`, touch: document.body.classList.contains('touch-on'), units: units.filter((k) => !k.world).map((k) => k.n), overlaps, offscreen, clipped: [...new Set(clipped)], covered: covered.length, world };
};
'checker ready';
