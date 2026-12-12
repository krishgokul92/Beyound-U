// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// The map of space, in three levels you zoom through: the galaxy (your star, Earth's star, and the uncharted ones),
// your star system (its four worlds on their orbits, who holds each, the jump routes, the wormholes and the armies on
// their way), and one world up close. Drag to turn, scroll or pinch to zoom, click or tap to pick.
import * as THREE from 'three';
import { spaceRenderer, starShell, pointCloud, sprite, makeWorld, ringTexture, swirlTexture } from './space.js';
import { rng } from '../sim/noise.js';
import { FACTIONS, ownerOf } from '../sim/factions.js';
import { wormholes, wormholeState, jumpsBetween } from '../sim/travel.js';
import { vaelOf, EARTH } from '../sim/world.js';
import { STAGES } from '../sim/earth.js';
/** A word for how Earth is doing, for its label on the map. */
export function earthState(s) {
  const e = s.earth, own = ownerOf(s, EARTH);
  if (!e || !e.landed) return 'dying';
  if (typeof own === 'number') return `held by ${FACTIONS[own].name}`;
  if (e.ruled) return 'yours';
  if (e.siege) return 'the final siege';
  if (e.work) return `${STAGES[e.work.stage].name.toLowerCase()}: the Engine works`;
  return e.stage ? `${e.stage} of 4 stages` : 'dying';
}
import { DAY_LENGTH } from '../sim/sim.js';

const C = (hex) => new THREE.Color(hex);
const GALAXY_R = 420, WIND = 3.4;                       // the galaxy's radius, and how far its arms turn from core to edge
const onArm = (arm, t) => { const a = arm * Math.PI / 2 + t * WIND, r = t * GALAXY_R; return [Math.cos(a) * r, 0, Math.sin(a) * r]; };

/** The named stars. Vael is where the Halcyon came; Sol is Earth's. The rest wait for later journeys. */
export const STARS = [
  { id: 'home', name: 'Vael', at: onArm(0, 0.62), color: '#ffd27a', size: 30 },
  { id: 'sol', name: 'Sol', at: onArm(2, 0.56), color: '#fff1c8', size: 30 },
  ...['Asterion', 'Mirrow', 'Tessaly', 'Corvain', 'Ishra', 'Pellan', 'Haldane', 'Oskeer'].map((name, i) => {
    const r = rng(500 + i), arm = (i + 1) % 4, t = 0.3 + r() * 0.6, [x, , z] = onArm(arm, t);
    return { id: name.toLowerCase(), name, at: [x + (r() - 0.5) * 30, (r() - 0.5) * 8, z + (r() - 0.5) * 30], color: ['#9fc4ff', '#ffb38a', '#ffffff', '#ffd0f0'][i % 4], size: 18, uncharted: true };
  }),
];
export const starById = (id) => STARS.find((k) => k.id === id);
const ORBIT_R = [14, 22, 30, 38], WORLD_R = 1.8;

function buildGalaxy(low) {
  const scene = new THREE.Scene(), r = rng(4242), N = low ? 6000 : 16000;
  const gauss = () => { let u = 0; for (let i = 0; i < 4; i++) u += r(); return (u - 2) / 0.58; };
  const pos = [], col = [], size = [], c = new THREE.Color(), inner = C('#ffdcae'), outer = C('#8fb0ff');
  for (let i = 0; i < N; i++) {
    if (r() < 0.2) {                                         // the bright core
      const rr = Math.abs(gauss()) * 48, a = r() * Math.PI * 2;
      pos.push(Math.cos(a) * rr, gauss() * (14 - rr * 0.12), Math.sin(a) * rr);
      c.copy(inner).lerp(C('#fff4e0'), r() * 0.6); size.push(1.6 + r() * 2.4);
    } else {                                                 // four arms winding out
      const arm = i % 4, t = 0.07 + Math.pow(r(), 0.8) * 0.93, [x, , z] = onArm(arm, t + gauss() * 0.025), spread = 10 + t * 16;
      pos.push(x + gauss() * spread, gauss() * (9 * (1 - t) + 2.5), z + gauss() * spread);
      c.copy(inner).lerp(outer, Math.min(1, t * 1.3));
      const roll = r();
      if (roll < 0.03) { c.set('#ff7ab8'); size.push(4 + r() * 4); c.multiplyScalar(0.3); }       // pink clouds where stars are born
      else if (roll < 0.1) { c.set('#cfe4ff'); size.push(3 + r() * 2.5); }
      else size.push(1.1 + r() * 1.8);
    }
    c.multiplyScalar(0.55 + r() * 0.45); col.push(c.r, c.g, c.b);
  }
  const disc = pointCloud(pos, col, size, 650, 6); disc.frustumCulled = false; scene.add(disc);
  scene.add(starShell(low ? 700 : 1600, 3000, 77));
  const core = sprite('#ffd9a0', 260, 0.55); scene.add(core);
  scene.add(sprite('#fff2d8', 90, 0.9));
  const stars = new Map();
  for (const st of STARS) {
    const g = new THREE.Group(); g.position.set(...st.at);
    g.add(sprite(st.color, st.size, st.uncharted ? 0.55 : 1)); g.add(sprite(st.color, st.size * 0.3, 1));
    if (!st.uncharted) { const ring = sprite(st.id === 'home' ? '#3bf3fa' : '#ffb53a', st.size * 0.55, 0.8, ringTexture()); g.add(ring); g.userData.ring = ring; }
    if (st.id === 'sol') {                                   // Earth beside its sun, small and brown
      const earth = makeWorld('earth', 2.4, 3, 3); earth.position.set(8.5, 1, -5.5); g.add(earth); g.userData.earth = earth;
      g.add(new THREE.PointLight(C('#fff1c8'), 900, 0, 1.6)); scene.add(new THREE.AmbientLight(C('#8a90b8'), 0.7));   // Earth sits to the side of Sol as you first see it: half in light
    }
    scene.add(g); stars.set(st.id, g);
  }
  // the Halcyon's course: from Sol, round the core, to Vael
  const a = new THREE.Vector3(...starById('sol').at), b = new THREE.Vector3(...starById('home').at);
  const mid = a.clone().add(b).multiplyScalar(0.5); mid.setLength(170); mid.y = 30;
  const course = new THREE.Line(new THREE.BufferGeometry().setFromPoints(new THREE.QuadraticBezierCurve3(a, mid, b).getPoints(80)),
    new THREE.LineDashedMaterial({ color: C('#ffb53a'), dashSize: 6, gapSize: 7, transparent: true, opacity: 0.55 }));
  course.computeLineDistances(); scene.add(course);
  scene.userData = { stars, mid };
  return scene;
}

function buildSystem(s, low) {
  const scene = new THREE.Scene();
  scene.add(starShell(low ? 600 : 1400, 900, 13));
  scene.add(new THREE.AmbientLight(C('#8a90b8'), 0.45));
  const sunLight = new THREE.PointLight(C('#ffe2b0'), 2600, 0, 1.6); scene.add(sunLight);
  const sun = new THREE.Mesh(new THREE.IcosahedronGeometry(3.6, 2), new THREE.MeshBasicMaterial({ color: C('#ffd27a') }));
  scene.add(sun, sprite('#ffcf7a', 13, 0.8), sprite('#ff9a4a', 30, 0.16));
  for (const R of ORBIT_R) {
    const pts = []; for (let i = 0; i <= 128; i++) { const a = i / 128 * Math.PI * 2; pts.push(new THREE.Vector3(Math.cos(a) * R, 0, Math.sin(a) * R)); }
    scene.add(new THREE.Line(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: C('#f1e9dc'), transparent: true, opacity: 0.13 })));
  }
  {                                                          // a thin belt of rock between the second and third orbits
    const r = rng(31), pos = [], col = [], size = [];
    for (let i = 0; i < (low ? 500 : 1400); i++) { const a = r() * Math.PI * 2, rr = 25.5 + (r() + r() - 1) * 1.6; pos.push(Math.cos(a) * rr, (r() - 0.5) * 0.6, Math.sin(a) * rr); const k = 0.25 + r() * 0.3; col.push(k, k * 0.92, k * 0.85); size.push(0.6 + r() * 0.9); }
    const belt = pointCloud(pos, col, size, 220); scene.add(belt);
  }
  const worlds = vaelOf(s.planets).map((pl) => {
    const g = makeWorld(pl.kind, WORLD_R, pl.seed, low ? 3 : 4);
    const own = sprite('#ffffff', WORLD_R * 3.3, 0, ringTexture()), here = sprite('#3bf3fa', WORLD_R * 4.4, 0, ringTexture()), pick = sprite('#ffb53a', WORLD_R * 5.2, 0, ringTexture());
    const shard = new THREE.Mesh(new THREE.OctahedronGeometry(0.45, 0), new THREE.MeshBasicMaterial({ color: C('#3bf3fa') }));
    shard.position.y = WORLD_R + 1.2; shard.scale.y = 1.6;
    g.add(own, here, pick, shard);
    g.userData = { ...g.userData, own, here, pick, shard, id: pl.id };
    scene.add(g);
    return g;
  });
  scene.userData = { worlds, sun, links: new THREE.Group(), routes: new THREE.Group() };
  scene.add(scene.userData.links, scene.userData.routes);
  return scene;
}
const worldAt = (s, pl) => { const a = pl.id * 2.3 + 0.9 + (s.time / DAY_LENGTH) * 0.04 / (1 + pl.orbit), R = ORBIT_R[pl.orbit] ?? 14 + pl.orbit * 8; return new THREE.Vector3(Math.cos(a) * R, 0, Math.sin(a) * R); };

/** A glowing tube along a curve, with light running along it: a wormhole (purple) or an army's road (its colour). */
function flowTube(curve, hex, radius, opacity) {
  return new THREE.Mesh(new THREE.TubeGeometry(curve, 64, radius, 8, false), new THREE.ShaderMaterial({
    uniforms: { color: { value: C(hex) }, time: { value: 0 }, opacity: { value: opacity } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
    fragmentShader: 'uniform vec3 color; uniform float time; uniform float opacity; varying vec2 vUv; void main() { float band = 0.45 + 0.55 * pow(0.5 + 0.5 * sin((vUv.x * 40.0 - time * 3.0) + vUv.y * 6.283), 3.0); gl_FragColor = vec4(color * band * opacity, band * opacity); }',
  }));
}
const arc = (a, b, lift) => { const m = a.clone().add(b).multiplyScalar(0.5); m.y += lift; return new THREE.QuadraticBezierCurve3(a, m, b); };

export function createStarmap(host, { low = false } = {}) {
  const canvas = host.querySelector('canvas'), labels = host.querySelector('.smlabels'), veil = host.querySelector('.smveil');
  const space = spaceRenderer(canvas, low);
  const camera = new THREE.PerspectiveCamera(50, 1, 0.1, 8000);
  const galaxy = buildGalaxy(low);
  let system = null, systemFor = null, state = null;
  const sel = { level: 'system', star: 'home', planet: null };
  const cam = { target: new THREE.Vector3(), dist: 90, yaw: 0.6, pitch: 0.75 }, want = { target: new THREE.Vector3(), dist: 90, yaw: 0.6, pitch: 0.75 };
  const LIMITS = { galaxy: [36, 1300], system: [12, 170], planet: [4.2, 26] };
  let swap = null, listeners = [], spin = 0, clock = 0;

  // ---- labels: plain HTML pinned to points in space
  const tags = new Map();
  const tag = (key, html, cls) => { let el = tags.get(key); if (!el) { el = document.createElement('div'); el._key = key; labels.appendChild(el); tags.set(key, el); } if (el._html !== html) { el.innerHTML = html; el._html = html; } el.className = 'smtag ' + (cls || ''); el._seen = true; return el; };
  const place = (el, v) => { const p = v.clone().project(camera); const on = p.z < 1 && Math.abs(p.x) < 1.2 && Math.abs(p.y) < 1.2; el.style.display = on ? '' : 'none'; if (on) { el._x = Math.round((p.x + 1) / 2 * canvas.clientWidth); el._y = Math.round((1 - p.y) / 2 * canvas.clientHeight); el.style.transform = `translate(${el._x}px, ${el._y}px)`; } return el; };
  /** Labels that land on each other (a wormhole and an army on the same two worlds): the lesser one steps down below the other. */
  function spread() {
    const rank = (el) => (el._key.startsWith('pl') ? 0 : el._key.startsWith('at') ? 1 : el._key.startsWith('wh') ? 2 : 3);
    const shown = [...tags.values()].filter((el) => el._seen && el.style.display !== 'none' && el._x !== undefined).sort((a, b) => rank(a) - rank(b));
    const done = [];
    for (const el of shown) {
      let r = el.getBoundingClientRect();
      for (let k = 0; k < 6; k++) {
        const hit = done.find((q) => r.left < q.right - 1 && r.right > q.left + 1 && r.top < q.bottom - 1 && r.bottom > q.top + 1);
        if (!hit) break;
        el._y += Math.ceil(hit.bottom - r.top) + 3; el.style.transform = `translate(${el._x}px, ${el._y}px)`; r = el.getBoundingClientRect();
      }
      done.push(r);
    }
  }

  function focus(level, id, instant) {
    const from = sel.level;
    sel.level = level;
    if (level === 'galaxy') { if (id) sel.star = id; const st = starById(sel.star); want.target.set(...(id ? st.at : [0, 0, 0])); want.dist = id ? 52 : 760; want.pitch = id ? 0.62 : 0.95; }
    else if (level === 'system') { sel.star = 'home'; want.target.set(0, 0, 0); want.dist = 92; want.pitch = 0.82; }
    else { sel.planet = id; want.dist = 8.5 / Math.min(1, (canvas.clientWidth / Math.max(1, canvas.clientHeight)) * 1.25); want.pitch = 0.35; }   // further back on a tall, narrow screen
    if ((from === 'galaxy') !== (level === 'galaxy') && !instant) {           // the galaxy and the system are separate scenes: fade between
      veil.classList.add('on'); swap = 0.28;
      if (level === 'galaxy') { cam.target.set(...starById('home').at); cam.dist = 40; } else { cam.target.set(0, 0, 0); cam.dist = 165; }
    }
    if (instant) { cam.target.copy(want.target); cam.dist = want.dist; cam.pitch = want.pitch; }
    listeners.forEach((f) => f(sel));
  }

  // ---- input: drag turns, wheel and pinch zoom, a click picks
  const ptrs = new Map(); let down = null, pinch = 0;
  const live = () => host.classList.contains('map');
  canvas.addEventListener('pointerdown', (e) => { if (!live()) return; try { canvas.setPointerCapture(e.pointerId); } catch { /* not every pointer can be captured */ } ptrs.set(e.pointerId, [e.clientX, e.clientY]); down = { x: e.clientX, y: e.clientY, moved: 0 }; if (ptrs.size === 2) { const [a, b] = [...ptrs.values()]; pinch = Math.hypot(a[0] - b[0], a[1] - b[1]); } });
  canvas.addEventListener('pointermove', (e) => {
    const was = ptrs.get(e.pointerId); if (!was) return;
    const dx = e.clientX - was[0], dy = e.clientY - was[1]; ptrs.set(e.pointerId, [e.clientX, e.clientY]);
    if (down) down.moved += Math.abs(dx) + Math.abs(dy);
    if (ptrs.size === 2) { const [a, b] = [...ptrs.values()], d = Math.hypot(a[0] - b[0], a[1] - b[1]); if (pinch) zoom(pinch / d); pinch = d; return; }
    want.yaw -= dx * 0.006; want.pitch = Math.max(0.08, Math.min(1.45, want.pitch + dy * 0.005));
  });
  const up = (e) => { ptrs.delete(e.pointerId); if (ptrs.size < 2) pinch = 0; if (down && down.moved < 7 && e.type === 'pointerup' && ptrs.size === 0) pick(e.clientX, e.clientY); if (!ptrs.size) down = null; };
  canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up);
  canvas.addEventListener('wheel', (e) => { if (!live()) return; e.preventDefault(); zoom(Math.exp(e.deltaY * 0.0012)); }, { passive: false });
  function zoom(k) {
    const [lo, hi] = LIMITS[sel.level];
    const d = want.dist * k;
    if (k > 1 && d > hi * 1.04) { if (sel.level === 'planet') focus('system'); else if (sel.level === 'system') focus('galaxy', 'home'); return; }    // out past the edge: up a level
    if (k < 1 && d < lo && sel.level === 'galaxy' && sel.star === 'home' && want.target.distanceTo(new THREE.Vector3(...starById('home').at)) < 5) { focus('system'); return; }   // into your star: its system
    want.dist = Math.max(lo, Math.min(hi, d));
  }
  function pick(x, y) {
    const rect = canvas.getBoundingClientRect(), ndc = new THREE.Vector2((x - rect.left) / rect.width * 2 - 1, -((y - rect.top) / rect.height) * 2 + 1);
    if (sel.level === 'galaxy') {
      let best = null, bd = 34;
      for (const st of STARS) { const p = new THREE.Vector3(...st.at).project(camera); const d = Math.hypot((p.x - ndc.x) * rect.width / 2, (p.y - ndc.y) * rect.height / 2); if (p.z < 1 && d < bd) { bd = d; best = st; } }
      if (best) { if (best.id === 'home' && sel.star === 'home' && want.dist < 140) focus('system'); else focus('galaxy', best.id); }
      return;
    }
    const ray = new THREE.Raycaster(); ray.setFromCamera(ndc, camera);
    const hit = ray.intersectObjects(system.userData.worlds.map((w) => w.userData.globe), false)[0];
    if (hit) { const w = system.userData.worlds.find((k) => k.userData.globe === hit.object); focus('planet', w.userData.id); return; }
    // a world is small from far away: the nearest one on screen within reach of the tap counts too
    let best = null, bd = 30;
    for (const w of system.userData.worlds) { const p = w.position.clone().project(camera); const d = Math.hypot((p.x - ndc.x) * rect.width / 2, (p.y - ndc.y) * rect.height / 2); if (d < bd) { bd = d; best = w; } }
    if (best) focus('planet', best.userData.id);
  }

  /** Rebuild what changes with the game: who holds what, the routes, the wormholes and the armies on the way. */
  function dress(s) {
    const { worlds, links, routes } = system.userData;
    for (const w of worlds) {
      const pl = s.planets[w.userData.id], own = ownerOf(s, pl.id), u = w.userData;
      w.position.copy(worldAt(s, pl));
      u.own.material.color.set(own === 'you' ? '#3bf3fa' : typeof own === 'number' ? FACTIONS[own].color : '#ffffff'); u.own.material.opacity = own === null ? 0 : 0.95;
      u.shard.visible = s.story.fragments.includes(pl.kind);
    }
    for (const g of [links, routes]) { for (const o of [...g.children]) { g.remove(o); o.geometry?.dispose(); } }
    for (const w of wormholes(s.planets)) {
      const A = worlds[w.a].position, B = worlds[w.b].position, st = wormholeState(s, w);
      const curve = arc(A.clone(), B.clone(), -9);
      const tube = flowTube(curve, '#b46bff', 0.32, st.open ? 0.85 : 0.18); tube.userData = { flow: true, w };
      links.add(tube);
      for (const end of [0.12, 0.88]) { const m = sprite('#c79bff', 2.4, st.open ? 0.9 : 0.25, swirlTexture()); m.position.copy(curve.getPoint(end)); m.userData.swirl = true; links.add(m); }
    }
    for (const a of s.attacks.filter((k) => k.state !== 'done')) {
      const fid = a.by === 'you' ? a.faction : a.by, color = a.by === 'you' ? '#3bf3fa' : FACTIONS[fid].color;
      const from = (a.by === 'you' ? worlds[s.planet] : worlds[s.factions[fid].home])?.position, to = worlds[a.target]?.position;
      if (!from || !to || from === to) continue;                                     // Earth is not in this system: its armies are on the galaxy map
      const curve = arc(from.clone(), to.clone(), 5);
      const tube = flowTube(curve, color, 0.12, 0.9); tube.userData = { flow: true, attack: a }; routes.add(tube);
      const k = Math.max(0, Math.min(1, (s.time - (a.launched ?? s.time)) / Math.max(1, a.arrivesAt - (a.launched ?? s.time))));
      const ship = sprite(color, 2.2, 1); ship.position.copy(curve.getPoint(k)); ship.userData = { attackShip: a }; routes.add(ship);
    }
    routes.userData.route = null;
    if (sel.planet !== null && sel.planet !== s.planet && sel.level === 'planet' && worlds[s.planet]) {              // the jump route to the world you picked
      const A = worlds[s.planet].position, B = worlds[sel.planet].position, n = jumpsBetween(s.planets, s.planet, sel.planet), curve = arc(A.clone(), B.clone(), 6);
      const line = flowTube(curve, '#ffb53a', 0.1, 0.9); line.userData = { flow: true }; routes.add(line);
      for (let i = 1; i < n; i++) { const d = sprite('#ffd27a', 1.6, 1); d.position.copy(curve.getPoint(i / n)); routes.add(d); }
      routes.userData.route = { n, at: curve.getPoint(0.5).add(new THREE.Vector3(0, 1.2, 0)) };
    }
  }
  let dressed = '';

  function update(s, dt) {
    state = s; clock += dt;
    if (!system || systemFor !== s) { system = buildSystem(s, low); systemFor = s; dressed = ''; }
    if (swap !== null) { swap -= dt; if (swap <= 0) { swap = null; veil.classList.remove('on'); } }
    const scene = sel.level === 'galaxy' ? galaxy : system;
    if (sel.level === 'planet' && system) want.target.copy(system.userData.worlds[sel.planet].position);
    const k = 1 - Math.exp(-dt * 5);
    cam.target.lerp(want.target, k); cam.dist += (want.dist - cam.dist) * k; cam.pitch += (want.pitch - cam.pitch) * k; cam.yaw += (want.yaw - cam.yaw) * k;
    if (!ptrs.size) want.yaw += dt * (sel.level === 'galaxy' ? 0.02 : 0.012);
    camera.position.set(cam.target.x + Math.sin(cam.yaw) * Math.cos(cam.pitch) * cam.dist, cam.target.y + Math.sin(cam.pitch) * cam.dist, cam.target.z + Math.cos(cam.yaw) * Math.cos(cam.pitch) * cam.dist);
    camera.lookAt(cam.target);
    const w = canvas.clientWidth, h = canvas.clientHeight;                       // on a wide screen the card sits right: centre the view in what is left
    if (w > 760) camera.setViewOffset(w, h, 185, 0, w, h); else camera.setViewOffset(w, h, 0, h * 0.2, w, h);   // on a phone the card is below: lift the view
    for (const el of tags.values()) el._seen = false;
    spin += dt;
    if (scene === galaxy) {
      for (const st of STARS) {
        const g = galaxy.userData.stars.get(st.id);
        if (g.userData.ring) g.userData.ring.material.opacity = (st.id === sel.star ? 0.95 : 0.35) * (0.75 + 0.25 * Math.sin(spin * 3));
        if (g.userData.earth) {
          if (s.earth && s.earth.stage >= 3 && g.userData.earth.userData.kind !== 'earthAlive') {       // Earth, green again
            const old = g.userData.earth, e = makeWorld('earthAlive', 2.4, 3, 3); e.position.copy(old.position); g.remove(old); g.add(e); g.userData.earth = e;
          }
          const e = g.userData.earth; e.rotation.y += dt * 0.3; e.visible = cam.dist < 200;
          if (e.visible) place(tag('earth', `Earth<small>${s.planet === EARTH ? 'you are here' : earthState(s)}</small>`, 'sol'), e.getWorldPosition(new THREE.Vector3()).add(new THREE.Vector3(0, 3.4, 0)));
        }
        const near = cam.dist < 320 || !st.uncharted;
        if (near) place(tag('st' + st.id, st.uncharted ? `${st.name}<small>uncharted</small>` : st.id === 'home' ? `${st.name}<small>your worlds</small>` : `${st.name}<small>Earth</small>`, st.uncharted ? 'far' : st.id === 'home' ? 'home' : 'sol'), new THREE.Vector3(...st.at).add(new THREE.Vector3(0, 6, 0)));
      }
      if (cam.dist > 300) place(tag('course', "The Halcyon's course", 'course'), galaxy.userData.mid);
    } else {
      const key = JSON.stringify([s.control, s.attacks.map((a) => [a.id, a.state]), s.story.fragments, Math.floor(s.time / 30), s.planet, sel.level, sel.planet]);
      if (key !== dressed) { dressed = key; dress(s); }
      const { worlds, links, routes } = system.userData;
      for (const w of worlds) {
        const u = w.userData, pl = s.planets[u.id], here = pl.id === s.planet, picked = pl.id === sel.planet && sel.level !== 'system';
        u.globe.rotation.y += dt * 0.12;
        u.here.material.opacity = here ? 0.55 + 0.4 * Math.sin(spin * 3) : 0;
        u.pick.material.opacity = pl.id === sel.planet ? 0.95 : 0;
        u.shard.rotation.y += dt * 1.5;
        const own = ownerOf(s, pl.id);
        place(tag('pl' + pl.id, `${pl.name}${here ? '<small>you are here</small>' : own === 'you' ? '<small>yours</small>' : typeof own === 'number' ? `<small style="color:${FACTIONS[own].color}">${FACTIONS[own].name}</small>` : '<small>unclaimed</small>'}`, (picked ? 'picked ' : '') + (here ? 'here' : '')), w.position.clone().add(new THREE.Vector3(0, WORLD_R + 1.6, 0)));
      }
      for (const o of [...links.children, ...routes.children]) {
        if (o.userData.flow) o.material.uniforms.time.value = clock;
        if (o.userData.swirl) o.material.rotation -= dt * 1.8;
      }
      for (const w of wormholes(s.planets)) {
        const st = wormholeState(s, w), m = worlds[w.a].position.clone().add(worlds[w.b].position).multiplyScalar(0.5); m.y -= 4.5;
        if (sel.level === 'system' || sel.planet === w.a || sel.planet === w.b) place(tag('wh' + w.id, `Wormhole<small>${st.open ? 'open' : 'closed'} · ${st.open ? 'closes' : 'opens'} in ${fmt(st.change)}</small>`, 'wh' + (st.open ? '' : ' shut')), m);
      }
      for (const o of routes.children) if (o.userData.attackShip) { const a = o.userData.attackShip, fid = a.by === 'you' ? a.faction : a.by; place(tag('at' + a.id, `${a.by === 'you' ? 'Your assault' : FACTIONS[fid].name}<small>${s.time < a.arrivesAt ? (a.by === 'you' ? 'opens in ' : 'lands in ') + fmt(a.arrivesAt - s.time) : 'at ' + s.planets[a.target].name}</small>`, 'army'), o.position.clone().add(new THREE.Vector3(0, 1.6, 0))).style.color = a.by === 'you' ? '#3bf3fa' : FACTIONS[fid].color; }
      const rt = routes.userData.route;
      if (rt) place(tag('route', `${rt.n} jump${rt.n > 1 ? 's' : ''}`, 'route'), rt.at);
    }
    spread();
    for (const [key, el] of tags) if (!el._seen) { el.remove(); tags.delete(key); }
    space.render(scene, camera);
  }
  const fmt = (t) => { t = Math.max(0, t); const d = Math.floor(t / DAY_LENGTH), h = Math.floor((t % DAY_LENGTH) / DAY_LENGTH * 24); return d ? `${d} d ${h} h` : h ? `${h} h` : `${Math.max(1, Math.round((t % DAY_LENGTH) / DAY_LENGTH * 1440))} min`; };

  return {
    /** Open on your system with this world picked, or on a level and id you name. */
    open(s, level = 'system', id = null) { state = s; dressed = ''; if (!system || systemFor !== s) { system = buildSystem(s, low); systemFor = s; } sel.planet = level === 'planet' ? id ?? s.planet : s.planet === EARTH ? null : s.planet; focus(level, level === 'planet' ? sel.planet : level === 'galaxy' ? id || 'home' : null, true); if (level === 'planet') { cam.target.copy(worldAt(s, s.planets[sel.planet])); } },
    focus, update, sel, onChange: (f) => listeners.push(f),
    clear() { for (const el of tags.values()) el.remove(); tags.clear(); },
  };
}
