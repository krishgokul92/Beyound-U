// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// A development tool, not part of the game. Plays the whole game in the browser with an autopilot (the opening, the crash,
// the first night, every planet and its warden, the colony, the Earth Engine, the crossing, the four stages, the final
// siege, ruling Earth and an attack after) and checks the screen as it goes:
//   overlaps, things off the edge and cut-off text (layout-check.js), controls covered by something else so they cannot be
//   clicked or tapped, and on touch screens any key the guide or a prompt asks for with no touch control on screen.
// Every 40 game seconds it also opens each menu in turn (craft, map, help, star map, colony view, building panel, faction
// screen, trading) and checks that. Cheats that keep it moving (materials, build timers) are logged.
// Use: load layout-check.js, then this file (eval both), then call __pt.start(seed) once; after every reload between planets
// load both again and call __pt.run(seconds). __pt.report() lists what it found and which states it saw.
// __pt.start(seed, touch, fast): touch plays with the touch controls, fast shortens the long waits (wardens, tours).
// __pt.scenes() then forces the 28 states a run may not reach on its own (driving, trading, the down screen, a raid, the
// final siege, placing a building, a tribute and so on) and checks each; resize the window and call it again for each size.
(() => {
  const KEY = 'beyound-u-playtest';
  const G = () => window.__game;
  let M = null;
  const mods = async () => M || (M = Object.fromEntries(await Promise.all(['sim', 'story', 'guide', 'world', 'factions', 'powers', 'travel', 'earth', 'society']
    .map(async (n) => [n, await import(`/src/sim/${n}.js`)]))));
  let pt = JSON.parse(localStorage.getItem(KEY) || 'null');
  const keep = () => localStorage.setItem(KEY, JSON.stringify(pt));
  let r0 = 1;
  const rnd = () => ((r0 = (r0 * 16807) % 2147483647) / 2147483647);

  // ---------------------------------------------------------------- the extra checks
  const shown = (e) => { for (let x = e; x && x !== document.body; x = x.parentElement) { const cs = getComputedStyle(x); if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity < 0.05) return false; } return true; };
  const nm = (e) => (e.id ? '#' + e.id : typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\s+/).slice(0, 2).join('.') : e.tagName.toLowerCase());
  const lab = (e) => { const t = (e.innerText || e.alt || '').trim().replace(/\s+/g, ' ').slice(0, 26); return nm(e) + (t ? ` "${t}"` : ''); };
  const scroller = (e) => { for (let x = e.parentElement; x && x.id !== 'hud'; x = x.parentElement) { const cs = getComputedStyle(x); if (/(auto|scroll)/.test(cs.overflowY + cs.overflowX)) return x; } return null; };
  /** Controls something else is drawn on: they cannot be clicked or tapped. */
  window.__obscured = () => {
    const out = [];
    for (const c of document.querySelectorAll('#hud button, #hud .round, #hud .mini, #hud #act, #hud .slot, #hud .card, #hud .pw, #hud select, #hud .fl, #hud .centre')) {
      if (!shown(c) || getComputedStyle(c).pointerEvents === 'none') continue;
      const r = c.getBoundingClientRect();
      if (r.width < 6 || r.height < 6) continue;
      const cx = r.left + r.width / 2, cy = r.top + r.height / 2;
      const sc = scroller(c);
      if (sc) { const q = sc.getBoundingClientRect(); if (cy < q.top || cy > q.bottom || cx < q.left || cx > q.right) continue; }
      if (cx < 0 || cy < 0 || cx > innerWidth || cy > innerHeight) { out.push(`${lab(c)} has its middle off the screen`); continue; }
      const hit = document.elementFromPoint(cx, cy);
      if (!hit || c.contains(hit) || hit.contains(c)) continue;
      if (hit.closest('.opening, .story, .space, .rotate, .restveil, .menu.on, #film')) continue;   // a full-screen card, the star map or a menu covers everything on purpose
      if (hit.closest('.craft, .help, .regionmap, .factionpanel, .bpanel') && !c.closest('.craft, .help, .regionmap, .factionpanel, .bpanel')) continue;   // an open menu over the HUD: expected
      out.push(`${lab(c)} is under ${lab(hit)}`);
    }
    return out;
  };
  // the keys a touch player cannot press, and the control that does the same
  const TOUCH = { E: '#act', F: '#t-fire', C: '#t-craft', M: '#t-map', J: '#t-map', T: '#t-talk', V: '#t-colony', R: '#t-drive', Q: '#t-scan', G: '#t-flare', SPACE: '#t-jump', SHIFT: '#t-sprint', B: '#homebtn', H: '#helpbtn', ESC: null,
    1: '.hotbar', 2: '.hotbar', 3: '.hotbar', 4: '.hotbar', 5: '.powers', 6: '.powers', 7: '.powers', 8: '.powers', 'W A S D': '#stick' };
  /** On a touch screen: a key the guide, a prompt or a banner asks for, with no touch control for it on screen. */
  window.__touchGaps = () => {
    if (!document.body.classList.contains('touch-on')) return [];
    const out = [];
    for (const el of document.querySelectorAll('#hud .guide, #hud .tcard, #hud .banner, #hud .story')) {
      if (!shown(el)) continue;
      const text = el.innerText.replace(/\s+/g, ' ');
      const keys = new Set([...el.querySelectorAll('kbd')].filter((k) => shown(k) && !k.classList.contains('tk')).map((k) => k.textContent.trim().toUpperCase()));   // .tk: already a button's name
      for (const m of text.matchAll(/\b(?:[Pp]ress|[Hh]old|key) ([A-Z0-9])\b/g)) keys.add(m[1]);
      for (const k of keys) {
        if (!(k in TOUCH)) { out.push(`${nm(el)} shows the key ${k}, which a touch screen does not have`); continue; }
        const sel = TOUCH[k];
        if (sel === null) { out.push(`${nm(el)} asks for ${k}, which a touch screen does not have`); continue; }
        const t = document.querySelector('#hud ' + sel);
        if (!t || !shown(t)) out.push(`${nm(el)} asks for ${k} ("${text.slice(0, 50)}") but ${sel} is not on screen`);
      }
    }
    return out;
  };

  // ---------------------------------------------------------------- recording
  const KINDS = ['overlap', 'offscreen', 'clipped', 'covered', 'touch'];
  const ctx = (extra) => {
    const s = G().state, a = M.guide.advise(s, {});
    return `${s.planets[s.planet].name} (${s.planets[s.planet].kind}) · ${s.story.step} · day ${Math.floor(s.time / M.sim.DAY_LENGTH) + 1} · guide ${a ? a.id : '-'}${extra ? ' · ' + extra : ''}`;
  };
  const keyOf = (kind, line) => kind + ': ' + line.replace(/"[^"]*"/g, '"…"').replace(/\(\d+×\d+ px\)/, '').replace(/\d+/g, '#');
  function sample(extra) {
    const r = window.__overlap(), c = ctx(extra), add = (kind, list) => { for (const line of list) { const k = keyOf(kind, line); const it = pt.issues[k] || (pt.issues[k] = { n: 0, first: `${line} — ${c}` }); it.n++; } };
    add('overlap', r.overlaps); add('offscreen', r.offscreen); add('clipped', r.clipped); add('covered', window.__obscured()); add('touch', window.__touchGaps());
    for (const u of r.units) pt.cov.units[u] = (pt.cov.units[u] || 0) + 1;
    for (const id of ['clock', 'threat', 'minimap', 'weather', 'battery']) { const e = document.getElementById(id); if (e && shown(e)) pt.cov.units['#' + id] = (pt.cov.units['#' + id] || 0) + 1; }
    const a = M.guide.advise(G().state, {}); if (a) pt.cov.guide[a.id.replace(/^(daily|work|goal|low|mid)-.*/, '$1-*')] = (pt.cov.guide[a.id.replace(/^(daily|work|goal|low|mid)-.*/, '$1-*')] || 0) + 1;
    const b = document.querySelector('#hud .banner'); if (b && shown(b)) pt.cov.banners[b.className] = (pt.cov.banners[b.className] || 0) + 1;
    pt.samples++;
  }
  const note = (text) => { const s = G().state; pt.log.push(`${(s.played / 60).toFixed(1)} min · ${s.planets[s.planet].name} · ${text}`); };
  const cheat = (text) => { pt.cheats.push(text); note('cheat: ' + text); };

  // ---------------------------------------------------------------- the menus, opened in turn
  const key = (code) => { dispatchEvent(new KeyboardEvent('keydown', { code, key: code })); G().frame(0.05); dispatchEvent(new KeyboardEvent('keyup', { code, key: code })); G().frame(0.05); };
  const down = (el) => el && el.dispatchEvent(new PointerEvent('pointerdown', { bubbles: true, pointerType: 'mouse', button: 0 }));
  const frames = (n) => { for (let i = 0; i < n; i++) G().frame(0.05); };
  function closeAll() {
    const st = document.querySelector('.story'); if (st && shown(st)) for (const b of st.querySelectorAll('button')) { down(b); b.click(); }
    for (let i = 0; i < 3; i++) key('Escape');
    if (G().colony) G().toggleColony();
    if (G().space.mapOpen) G().space.closeMap();
    frames(2);
    if (G().menu?.open) G().menu.close();                 // Esc with nothing left to close pauses the game: take the pause menu away again
  }
  const MENUS = {
    craft: () => key('KeyC'),
    map: () => key('KeyM'),
    help: () => key('KeyH'),
    galaxy: () => { key('KeyJ'); frames(4); G().space.focus('galaxy'); frames(6); },
    system: () => { key('KeyJ'); frames(4); G().space.focus('system'); frames(6); },
    world: () => { key('KeyJ'); frames(4); G().space.focus('planet', (G().state.planet + 1) % 4); frames(6); },
    colony: () => { G().toggleColony(); frames(8); },
    building: () => {
      G().toggleColony(); frames(8);
      const s = G().state, b = s.buildings.find((k) => k.type !== 'rocket'); if (!b) return;
      const v = G().view, p = v.project(b.x, v.groundAt(b.x, b.z) + 0.8, b.z), c = document.querySelector('#game canvas') || document.querySelector('canvas');
      const o = { bubbles: true, clientX: p.x, clientY: p.y, pointerType: 'mouse', button: 0, pointerId: 1 };
      c.dispatchEvent(new PointerEvent('pointerdown', o)); c.dispatchEvent(new PointerEvent('pointerup', o)); dispatchEvent(new PointerEvent('pointerup', o)); frames(4);
    },
    faction: () => { G().toggleColony(); frames(8); down(document.querySelector('[data-talkf="0"]')); frames(4); },
    talk: () => key('KeyT'),
  };
  function menuSweep() {
    if (G().view.busy || G().state.player.dead > 0 || G().state.player.resting) return;
    const names = Object.keys(MENUS), name = names[pt.menuI++ % names.length];
    try { MENUS[name](); frames(2); sample('menu ' + name); pt.cov.menus[name] = (pt.cov.menus[name] || 0) + 1; } finally { closeAll(); }
  }

  // ---------------------------------------------------------------- the autopilot
  let stuck = 0, last = [0, 0], detour = null, wander = null, wanderUntil = 0, assaultOn = null, leaving = false;
  function decide(s) {
    const S = M.sim, p = s.player, a = M.guide.advise(s, {}) || { id: 'none', text: '' }, input = {};
    for (const [stat, cls] of [['o2', 'air'], ['water', 'water'], ['food', 'food']]) if (p[stat] < 40 && S.held(s, cls)) S.useClass(s, cls);
    if (p.health < 45 && S.held(s, 'heal')) S.useClass(s, 'heal');
    for (const id of ['pickaxe', 'workbench', 'blaster', 'shelter']) if (S.craftCheck(s, id).ok && !p.tools[id] && !s.buildings.some((b) => b.type === id)) {
      const r = S.RECIPES.find((k) => k.id === id);
      if (r.kind === 'build') { const spot = S.placementSpot(s, id); if (!S.placeProblem(s, id, spot.x, spot.z)) { S.craft(s, id, spot); note('built ' + id); } } else { S.craft(s, id); note('crafted ' + id); }
    }
    let target = a.target;
    const b = s.boss, fighting = b && ['fight', 'attack', 'roar'].includes(b.state);
    const troops = s.colonists.filter((c) => c.state !== 'down' && c.state !== 'away' && M.society.hostileToPlayer(s, c) && Math.hypot(c.x - p.x, c.z - p.z) < 22).length;
    const fight = fighting || ['siege', 'attack-here', 'assault', 'hunter', 'raid'].includes(a.id) || troops > 0;
    if (fight) {
      input.fire = !!S.fireTarget(s);
      if (!p.tools.blaster && a.id === 'hunter') { input.sprint = true; if (p.inventory.flare > 0) input.flare = true; }
      const near = s.colonists.filter((c) => c.state !== 'down' && c.state !== 'away' && M.society.hostileToPlayer(s, c) && Math.hypot(c.x - p.x, c.z - p.z) < 9).length;
      if (near >= 2 && M.powers.hasPower(s, 'ember')) input.power = 'ember';
      else if (p.health < 55 && M.powers.hasPower(s, 'verdant')) input.power = 'verdant';
      else if ((near >= 2 || fighting) && M.powers.hasPower(s, 'frost')) input.power = 'frost';
      else if (fighting && M.powers.hasPower(s, 'ash')) input.power = 'ash';
    }
    if (/Press Q/.test(a.text || '')) input.scan = true;
    const work = M.story.interactTarget(s);
    if (fighting) {                                                     // a warden: step out of red zones, keep distance, keep firing
      let dx = 0, dz = 0;
      for (const h of s.hazards) {
        if (h.shape === 'line') { const ax = Math.sin(h.yaw), az = Math.cos(h.yaw), rx = p.x - h.x, rz = p.z - h.z, along = rx * ax + rz * az, side = rx * az - rz * ax; if (along > -2 && along < h.len + 2 && Math.abs(side) < h.width / 2 + 1.5) { const k = side >= 0 ? 1 : -1; dx += az * k; dz += -ax * k; } continue; }
        const d = Math.hypot(p.x - h.x, p.z - h.z) || 1; if (d < (h.r || 6) + 1.5) { dx += (p.x - h.x) / d; dz += (p.z - h.z) / d; }
      }
      if (dx || dz) input.sprint = true;
      const db = Math.hypot(p.x - b.x, p.z - b.z) || 1;
      if (!dx && !dz) { if (db < 12) { dx = (p.x - b.x) / db; dz = (p.z - b.z) / db; } else { dx = -(p.z - b.z) / db * 0.6; dz = (p.x - b.x) / db * 0.6; } }
      input.mx = dx; input.mz = dz;
    } else if (work && !(fight && troops)) {
      const plant = S.nearestNode(s), dw = Math.hypot(work.x - p.x, work.z - p.z);
      if (plant && Math.hypot(plant.x - p.x, plant.z - p.z) < dw - 1.2) { input.mx = (work.x - p.x) / dw; input.mz = (work.z - p.z) / dw; input.walk = true; }   // a plant is nearer: step up to what we came for
      else input.harvest = true;
    }
    else if (target) {
      const d = Math.hypot(target.x - p.x, target.z - p.z), aim = s.nodes.find((n) => n.x === target.x && n.z === target.z), near = S.nearestNode(s);
      if (near && !fight && (aim ? near === aim : d < 3.2)) input.harvest = true;              // the very thing the guide points at, not a plant beside it
      else if (d > (fight ? 3.5 : aim ? 0.9 : 1.6)) { input.mx = (target.x - p.x) / d; input.mz = (target.z - p.z) / d; if (aim && d < 4) input.walk = true; }
      else if (aim) input.harvest = true;
    } else if (S.nearestNode(s) && !fight) input.harvest = true;
    else if (!fight) {
      if (!wander || s.played > wanderUntil) { const n = s.nodes.filter((k) => S.nodeReady(s, k)).sort((x, y) => Math.hypot(x.x - p.x, x.z - p.z) - Math.hypot(y.x - p.x, y.z - p.z))[Math.floor(rnd() * 3)]; wander = n ? [n.x, n.z] : [p.x + 20, p.z]; wanderUntil = s.played + 20; }
      const d = Math.hypot(wander[0] - p.x, wander[1] - p.z) || 1; input.mx = (wander[0] - p.x) / d; input.mz = (wander[1] - p.z) / d;
    }
    const landing = s.projectiles.find((k) => Math.hypot(k.tx - p.x, k.tz - p.z) < k.radius + 0.6 && k.dur - k.t > 0.15);
    if (landing && !(landing.kind === 'ember' && M.powers.hasPower(s, 'ember'))) { const d = Math.hypot(p.x - landing.tx, p.z - landing.tz) || 1; input.mx = (p.x - landing.tx) / d; input.mz = (p.z - landing.tz) / d; input.sprint = true; input.harvest = false; }
    if (input.mx !== undefined && !p.tools.heatboots && !M.powers.hasPower(s, 'ember')) {
      const ok = (mx, mz) => !M.world.lavaAt(s.seed, p.x + mx * 1.6, p.z + mz * 1.6) && !M.world.lavaAt(s.seed, p.x + mx * 0.8, p.z + mz * 0.8);
      if (!ok(input.mx, input.mz)) for (const t of [0.5, -0.5, 1, -1, 1.5, -1.5, 2.2, -2.2, Math.PI]) { const c = Math.cos(t), sn = Math.sin(t), mx = input.mx * c - input.mz * sn, mz = input.mx * sn + input.mz * c; if (ok(mx, mz)) { input.mx = mx; input.mz = mz; break; } }
    }
    if (input.mx !== undefined && !input.harvest) {
      if (Math.hypot(p.x - last[0], p.z - last[1]) < 0.05) stuck += 0.1; else stuck = Math.max(0, stuck - 0.02);
      if (stuck > 1 && !detour) { const side = rnd() < 0.5 ? 1 : -1; detour = { mx: -input.mz * side, mz: input.mx * side, until: s.played + 2 + rnd() * 4 }; stuck = 0; }
      if (detour) { if (s.played > detour.until) detour = null; else { input.mx = detour.mx; input.mz = detour.mz; } }
    }
    if (p.spent) input.harvest = false;
    last = [p.x, p.z];
    return input;
  }

  // ---------------------------------------------------------------- the plan of the run
  const S_ = () => M.sim;
  const give = (items) => { const inv = G().state.player.inventory; for (const [k, n] of Object.entries(items)) inv[k] = (inv[k] || 0) + n; };
  function build(type, near, rMin, rMax) {
    const s = G().state, S = S_();
    for (let k = 0; k < 400; k++) {
      const a = k * 2.39996, r = rMin + (rMax - rMin) * ((k * 0.618) % 1), x = near.x + Math.sin(a) * r, z = near.z + Math.cos(a) * r;
      if (!S.placeProblem(s, type, x, z)) { const id = s.buildings.length ? Math.max(...s.buildings.map((q) => q.id)) + 1 : 0; s.buildings.push({ id, type, x, z, rot: a, doneAt: s.clock + (S.BUILD_TIME[type] || 60) }); return true; }
    }
    return false;
  }
  function travel(to, kind, next) {
    const s = G().state, S = S_();
    let rk = s.buildings.find((b) => b.type === 'rocket');
    if (!rk) return false;
    if (rk.doneAt && s.clock < rk.doneAt) { s.clock = rk.doneAt + 0.1; cheat('rocket repairs or build skipped'); }
    const cost = S.travelCost(s, to, kind);
    if (s.player.inventory.fuel < cost.fuel) { give({ fuel: cost.fuel - s.player.inventory.fuel + 2 }); cheat('fuel'); }
    if (S.held(s, 'food') < cost.food + 2) { give({ [S.itemsFor(s, 'food')[0]]: cost.food + 3 }); cheat('food for the trip'); }
    s.player.x = rk.x + 2; s.player.z = rk.z + 2;
    const why = S.travelProblem(s, to, kind);
    if (why) { note('cannot travel: ' + why); return false; }
    S.travel(s, to, kind, { hull: 60 + rnd() * 35, salvage: Math.floor(rnd() * 4) });
    const landed = s.events.find((e) => e.type === 'landed');
    s.firstVisit = !!(landed && landed.first); s.arrival = s.events.splice(0).filter((e) => e.type !== 'landed'); s.justLanded = true;
    pt.step = next; note(`flew the ${kind} to ${s.planets[to].name}`); keep(); G().save();
    leaving = true; window.__ptLeaving = true; location.replace(location.pathname);
    return true;
  }
  /** One step of the plan; returns true while it is still on that step. */
  function director() {
    const s = G().state, S = S_(), p = s.player, here = s.planets[s.planet], shard = s.story.fragments.includes(here.kind);
    pt.cov.planets[here.kind] = 1;
    const onPlanet = (s.played - (pt.since || 0));
    if (pt.step === 'opening') {
      if (s.story.step === 'leak' && s.played > 75 && !pt.patched) { pt.patched = true; s.story.step = 'beacon'; s.story.t = 0; p.o2 = Math.max(p.o2, 70); cheat('suit patched (the autopilot was stuck at the pod)'); }
      if (s.story.step !== 'crash' && s.story.step !== 'leak') { pt.step = 'first'; pt.since = s.played; }
      return;
    }
    if (pt.step === 'first') {
      if (onPlanet > 40 * 60 && !p.tools.blaster) { give({ crystal: 10, stone: 10 }); cheat('materials for the blaster'); pt.since = s.played - 30 * 60; }
      if (s.boss && s.boss.state !== 'dead' && onPlanet > 70 * 60) { s.boss.hp = Math.min(s.boss.hp, 40); cheat('warden weakened'); }
      if (shard) { pt.step = 'colony'; note('first shard'); }
      return;
    }
    if (pt.step === 'colony') {                                         // a colony with every kind of building, guards, the rover, the rocket
      give({ crystal: 160, stone: 140, oxy: 4, food: 6, water: 4, part: 3 }); cheat('materials for the colony and rocket');
      const home = s.buildings.find((b) => b.type === 'shelter') || { x: p.x + 4, z: p.z + 10 };
      if (!s.buildings.some((b) => b.type === 'shelter')) build('shelter', { x: p.x, z: p.z }, 8, 16);
      if (!s.buildings.some((b) => b.type === 'workbench')) build('workbench', { x: p.x, z: p.z }, 4, 8);
      s.clock += 1900; G().frame(0.05);
      const sh = s.buildings.find((b) => b.type === 'shelter') || home;
      for (const t of ['turret', 'turret', 'wall', 'wall', 'wall', 'o2gen', 'solar', 'shieldgen', 'storagetank', 'roverbay', 'landingpad', 'rocket']) build(t, sh, t === 'rocket' ? 12 : 6, t === 'rocket' ? 20 : 16);
      if (!s.rover) { const bay = s.buildings.find((b) => b.type === 'roverbay'); s.rover = { x: bay ? bay.x : p.x + 3, z: bay ? bay.z : p.z, yaw: 0, battery: 80, speed: 0 }; }
      for (let i = 0; i < 3; i++) M.society.trainGuard(s);
      s.clock += 2000; cheat('build timers skipped'); frames(4);
      M.society.raiseShield(s);
      pt.step = 'tour1'; pt.since = s.played; note('colony built');
      return;
    }
    const tour = /^tour(\d)$/.exec(pt.step);
    if (tour) {
      const want = +tour[1];
      if (s.planet !== want) { travel(want, 'jump', pt.step); return; }
      const holder = M.factions.ownerOf(s);
      if (typeof holder === 'number' && assaultOn === null && !s.attacks.some((k) => k.by === 'you' && k.state !== 'done')) { const ok = M.factions.declareAssault(s, s.planet); assaultOn = s.planet; note(`assault declared: ${ok}`); }
      if (assaultOn !== null && M.factions.youHold(s)) { note('took it back'); assaultOn = null; }
      const atk = s.attacks.find((k) => k.by === 'you' && k.state !== 'done' && k.target === s.planet);
      if (atk && s.time < atk.arrivesAt - 31 && onPlanet > 60) { s.time = atk.arrivesAt - 30; cheat('waited for the assault to open'); }
      if (s.boss && s.boss.state !== 'dead' && onPlanet > (pt.fast ? 10 : 25) * 60) { s.boss.hp = Math.min(s.boss.hp, 40); cheat('warden weakened'); }
      if (onPlanet > 6 * 60 && !p.tools.blaster) { p.tools.blaster = true; cheat('blaster'); }
      if ((shard || M.factions.youHold(s)) && onPlanet > (pt.fast ? 4 : 8) * 60) { pt.step = want < 3 ? 'tour' + (want + 1) : 'home'; pt.since = s.played; note('done here'); }
      return;
    }
    if (pt.step === 'home') {
      if (s.planet !== 0) { travel(0, 'jump', 'home'); return; }
      if (s.story.ending === 'engine') { pt.step = 'earth'; pt.since = s.played; return; }
      for (const pl of s.planets.slice(0, 4)) if (!s.story.fragments.includes(pl.kind)) { M.factions.claim(s, pl.id); cheat('shard of ' + pl.name); }
      if (s.story.step !== 'assemble' && s.story.fragments.length >= 4) s.story.step = 'assemble';
      if (onPlanet > 4 * 60 && s.story.ending !== 'engine') { M.story.buildEngine(s); cheat('Engine assembled'); }
      return;
    }
    if (pt.step === 'earth') {
      if (s.planet !== M.world.EARTH) { give({ crystal: 8, cryo: 8, resin: 8, heartwood: 6, obsidian: 8 }); cheat('the stage materials from the four worlds'); travel(M.world.EARTH, 'crossing', 'earth'); return; }
      const e = s.earth;
      if (e.work && onPlanet > 90) { s.clock = e.work.doneAt + 0.1; pt.since = s.played - 30; cheat('stage timer skipped'); }
      if (!e.work && !e.alive && /Needs the power/.test(M.earth.stageProblem(s) || '') && onPlanet > 3 * 60) {   // a world lost while here: take it back (a cheat; the guide state was seen)
        const st = M.earth.nextStage(s), pl = s.planets.find((k) => k.kind === M.powers.POWERS[st.power] && false) || s.planets.find((k) => M.powers.ORDER.indexOf(st.power) === M.powers.ORDER.indexOf(k.kind));
        if (pl) { M.factions.claim(s, pl.id); cheat('took back ' + pl.name); pt.since = s.played; }
      }
      if (!e.work && !e.alive) {
        const st = M.earth.nextStage(s), miss = st && Object.entries(st.cost).filter(([k, n]) => S.held(s, k, true) < n);
        if (miss && miss.length && onPlanet > 6 * 60) { give(Object.fromEntries(miss.map(([k, n]) => [k, n]))); cheat('stage materials'); pt.since = s.played; }
      }
      if (e.alive && !e.ruled) {
        const heart = M.world.heartOf(s.seed);
        if (!s.buildings.some((b) => b.type === 'turret' && Math.hypot(b.x - heart.x, b.z - heart.z) < 30)) { give({ seaglass: 40, scrap: 40 }); for (const t of ['turret', 'turret', 'turret', 'wall', 'wall', 'wall', 'wall']) build(t, heart, 6, 12); s.clock += 700; cheat('the Engine fortified'); }
        const next = s.attacks.filter((k) => k.final && k.state === 'enroute').sort((x, y) => x.arrivesAt - y.arrivesAt)[0];
        if (next && onPlanet > 120) { s.time = next.arrivesAt - 20; p.x = heart.x + 3; p.z = heart.z + 3; pt.since = s.played; cheat('waited for the final siege'); }
      }
      if (e.ruled) { pt.step = 'after'; pt.since = s.played; note('ruled Earth'); }
      return;
    }
    if (pt.step === 'after') {                                          // an attack on Earth after ruling it
      const f = s.factions.find((k) => k.status !== 'pact');
      if (!pt.afterSet && f) { s.control[M.world.EARTH].safeUntil = 0; f.nextAttack = s.time; pt.afterSet = true; cheat('an attack on Earth called in'); }
      const a = s.attacks.find((k) => k.by !== 'you' && k.state === 'enroute' && k.target === M.world.EARTH);
      if (a && onPlanet > 60) { s.time = a.arrivesAt - 10; pt.since = s.played; }
      if (onPlanet > 15 * 60 || (pt.afterSet && !s.attacks.some((k) => k.by !== 'you' && k.state !== 'done') && onPlanet > 5 * 60)) { pt.step = 'done'; note('run finished'); }
    }
  }

  // ---------------------------------------------------------------- the loop
  async function run(seconds = 30) {
    await mods();
    if (!pt) return 'not started';
    if (typeof window.__overlap !== 'function') return 'load layout-check.js first';
    r0 = (pt.rng || 12345);
    document.body.classList.toggle('touch-on', !!pt.touch);
    const t0 = performance.now();
    let nextSample = G().state.played + 1.5, nextMenu = G().state.played + 40, evSeen = 0;
    while (performance.now() - t0 < seconds * 1000 && pt.step !== 'done') {
      const s = G().state;
      if (document.querySelector('#hud .opening') && shown(document.querySelector('#hud .opening'))) { sample('opening card'); key('Space'); frames(2); continue; }
      if (G().view.busy) { G().frame(0.05); if (s.played >= nextSample) { sample('cinematic'); nextSample = s.played + 1.5; } continue; }
      director();
      if (leaving) break;
      if (pt.step === 'done') break;
      const input = decide(s);
      const steps = s.player.resting ? 20 : 1;
      for (let i = 0; i < steps; i++) S_().tick(s, 0.1, i ? {} : input);
      for (let i = evSeen; i < s.events.length; i++) { const ev = s.events[i]; pt.cov.events[ev.type] = (pt.cov.events[ev.type] || 0) + 1; if (ev.type === 'death') { pt.deaths++; note('died'); } }
      evSeen = s.events.length;
      if (s.played >= nextSample) {                                    // a frame of the real game: hold E through it if we are holding it, or the hold starts again
        if (input.harvest) dispatchEvent(new KeyboardEvent('keydown', { code: 'KeyE', key: 'e' }));
        G().frame(0.05); evSeen = 0;
        if (input.harvest) dispatchEvent(new KeyboardEvent('keyup', { code: 'KeyE', key: 'e' }));
        sample(); nextSample = s.played + 1.5;
      }
      if (s.played >= nextMenu) { menuSweep(); nextMenu = s.played + 40; }
      if (s.events.length > 400) { G().frame(0.05); evSeen = 0; }
    }
    if (leaving) return 'flying: the page reloads on the new world; load the tools again and run';
    pt.rng = r0; keep();
    const s = G().state;
    return `${pt.step} · ${s.planets[s.planet].name} · ${(s.played / 60).toFixed(1)} game min · ${pt.samples} samples · ${Object.keys(pt.issues).length} distinct issues · ${pt.deaths} deaths`;
  }
  function start(seed = 1337, touch = false, fast = false) { pt = { step: 'opening', seed, touch, fast, issues: {}, cov: { units: {}, guide: {}, events: {}, banners: {}, menus: {}, planets: {} }, log: [], cheats: [], deaths: 0, samples: 0, menuI: 0, since: 0, rng: seed }; keep(); return 'started: now load the page with ?new&seed=' + seed; }
  function report(all) {
    if (!pt) return 'not started';
    const issues = Object.entries(pt.issues).sort((a, b) => b[1].n - a[1].n);
    return { step: pt.step, samples: pt.samples, deaths: pt.deaths, issues: issues.slice(0, all ? 400 : 60).map(([k, v]) => `${v.n}× ${v.first}`), cov: pt.cov, log: pt.log.slice(-40), cheats: pt.cheats.length };
  }
  // ---------------------------------------------------------------- states the run may never reach on its own: set each one up and look
  const tick = (n, inp = {}) => { const s = G().state; for (let i = 0; i < n; i++) S_().tick(s, 0.1, inp); };
  const SCENES = {
    jetpack: (s, p) => { p.tools.jetpack = true; tick(6, { jump: true }); },
    driving: (s, p) => { if (!s.rover) s.rover = { x: p.x + 2, z: p.z, yaw: 0, battery: 12, speed: 0 }; s.rover.doneAt = 0; s.rover.x = p.x + 2; s.rover.z = p.z; s.rover.battery = 12; G().drive(); },
    trading: (s, p) => { if (s.trader) { s.trader.x = p.x + 2; s.trader.z = p.z + 1; s.trader.state = 'wait'; s.trader.timer = 999; } frames(2); key('KeyT'); },
    settler: (s, p) => { const c = s.colonists.find((k) => !k.guard && s.colonies[k.colony] && !s.colonies[k.colony].faction && k.state !== 'away'); if (c) { c.x = p.x + 1.5; c.z = p.z; } },
    faction: (s) => { for (const f of s.factions) f.met = true; MENUS.faction(); },
    resting: (s, p) => { s.time = Math.floor(s.time / M.sim.DAY_LENGTH) * M.sim.DAY_LENGTH + M.sim.DAY_LENGTH * 0.9; const sh = s.buildings.find((b) => b.type === 'shelter'); if (sh) { p.x = sh.x + 3; p.z = sh.z; } p.resting = true; },
    lowair: (s, p) => { p.o2 = 6; },
    down: (s, p) => { p.safe = 0; M.sim.hurt(s, 999, p.x + 1, p.z); },
    backpack: (s, p) => { if (p.dead > 0) { tick(100); } p.o2 = 90; p.health = 90; },
    freezing: (s, p) => { if (s.earth) { s.earth.stage = 0; } s.time = Math.floor(s.time / M.sim.DAY_LENGTH) * M.sim.DAY_LENGTH + M.sim.DAY_LENGTH * 0.05; p.tools.thermal = false; },
    empty: (s, p) => { p.charge = 0; const h = s.predators.find((c) => c.state !== 'dead'); if (h) { h.x = p.x + 6; h.z = p.z; h.state = 'chase'; } },
    lost: (s) => { s.control[s.planet] = { owner: 1, since: s.time, safeUntil: 0 }; s.events.push({ type: 'planetlost', planet: s.planet, faction: 1, name: M.factions.FACTIONS[1].name }); },
    assaultWait: (s) => { M.factions.declareAssault(s, s.planet); },
    assault: (s) => { const a = s.attacks.find((k) => k.by === 'you' && k.state !== 'done'); if (a) s.time = a.arrivesAt + 1; tick(5); },
    waiting: (s) => { s.events.push({ type: 'attackwaiting', faction: 0, name: M.factions.FACTIONS[0].name, planet: s.planets[s.planet].name, arrivesAt: s.time + 600 }); },
    away: (s) => { s.events.push({ type: 'away', seconds: 5400 }, { type: 'awayraids', protectedBy: '', defended: 1, looted: 1, taken: 12, safe: 25 }); },
    raid: (s) => { const col = s.colonies.find((k) => !k.player && !k.raider && k.faction === undefined); if (col && M.society.startRaid) M.society.startRaid(s, col.id, 'player'); else s.events.push({ type: 'raid', to: 'player', name: col ? col.name : 'Raiders', band: !col }); },
    capture: (s) => { const col = s.colonies.find((k) => !k.player && !k.raider && k.faction === undefined); if (col) col.capture = 6; },
    final: (s) => { if (s.earth) { s.earth.siege = true; s.earth.ruled = false; } const f = s.factions[0]; s.attacks.push({ id: 900, by: 0, target: s.planet, strength: 20, launched: s.time, arrivesAt: s.time + 900, state: 'enroute', progress: 0, t: 0, final: true, wave: 0 }); },
    scan: () => { tick(1, { scan: true }); },
    flare: (s, p) => { p.inventory.flare = (p.inventory.flare || 0) + 1; tick(1, { flare: true }); },
    marker: (s, p) => { s.waypoint = { planet: s.planet, x: p.x + 60, z: p.z + 40 }; },
    shield: (s) => { s.storage.crystal = (s.storage.crystal || 0) + 30; M.society.raiseShield(s); },
    training: (s) => { s.storage.crystal += 20; s.storage.stone += 20; M.society.trainGuard(s); },
    landing: (s) => { s.events.push({ type: 'landed', planet: s.planet, flight: { hull: 62, lost: 38, salvage: { crystal: 2 }, repair: 228, from: 0, to: s.planet }, first: false }); },
    home: () => key('KeyB'),
    placing: () => { G().craft('wall'); },
    tribute: (s) => { s.events.push({ type: 'tribute', credits: 80 }, { type: 'rovercalled', d: 120 }, { type: 'codex', key: 'grazer', name: 'Grazer', credits: 15, count: 3 }); },
  };
  function scenes() {
    const out = [];
    for (const [name, set] of Object.entries(SCENES)) {
      const s = G().state, p = s.player;
      try { closeAll(); set(s, p); frames(3); sample('scene ' + name); pt.cov.scenes = pt.cov.scenes || {}; pt.cov.scenes[name] = 1; out.push(name); }
      catch (e) { out.push(name + ' failed: ' + e.message); }
      finally { if (p.driving) G().drive(); p.resting = false; G().state.waypoint = null; closeAll(); if (G().placing) key('Escape'); }
    }
    keep();
    return out.join(', ');
  }
  window.__pt = { start, run, report, scenes: async () => { await mods(); return scenes(); }, decide: async () => { await mods(); return decide(G().state); }, get state() { return pt; }, reset: () => { localStorage.removeItem(KEY); pt = null; return 'cleared'; } };
  return 'playtest ready';
})();
