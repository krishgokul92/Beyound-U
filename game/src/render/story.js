// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// The opening as a short film, and the title screen behind the menu. Four shots tell the story the cards speak:
// Earth dying; the arks leaving it, each for a different star; the Halcyon reaching four worlds round one small sun; the
// Halcyon breaking apart over Nerith while your pod falls. The title screen is the fifth: the four worlds turning.
// Everything here is the game's own: the worlds are the star map's globes, the ships are the rocket. Draws only.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { makeWorld, starShell, sprite } from './space.js';
import { loadShip } from './flight.js';

const C = (hex) => new THREE.Color(hex);
const ease = (k) => k * k * (3 - 2 * k);
const clamp01 = (k) => Math.max(0, Math.min(1, k));
const lerp = (a, b, k) => a + (b - a) * k;

/** How long each shot runs, in seconds; the cards are timed to them. */
export const SHOTS = { earth: 7, exodus: 7, halcyon: 7.5, fall: 8 };

/**
 * canvas: its own canvas, over the game's. planets: the game's worlds (kind and seed), so the four globes are the four
 * worlds you will walk on. Returns { show(shot), update(dt), render(), dispose() }.
 */
export async function createStory(canvas, { low = false, materials = null, planets = [] } = {}) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: !low, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio || 1, low ? 1 : 1.5));
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(42, 1, 0.5, 9000);
  let composer = null, size = [0, 0];
  if (!low) {
    composer = new EffectComposer(renderer);
    composer.addPass(new RenderPass(scene, camera));
    composer.addPass(new UnrealBloomPass(new THREE.Vector2(256, 256), 0.75, 0.5, 0.62));
    composer.addPass(new OutputPass());
  }
  function resize() {
    const w = canvas.clientWidth || innerWidth, h = canvas.clientHeight || innerHeight;
    if (w === size[0] && h === size[1]) return;
    size = [w, h]; renderer.setSize(w, h, false); composer?.setSize(w, h);
    camera.aspect = w / h; camera.updateProjectionMatrix();
  }

  const stars = starShell(2400, 4000, 11); scene.add(stars);           // kept round the camera, wherever the shot is
  scene.add(new THREE.AmbientLight(C('#8a90b8'), 0.45));
  const SUN = new THREE.Vector3(6000, 0, 0);                    // the small sun of the Halcyon's four worlds; Earth's lies far off the same way
  const sunLight = new THREE.PointLight(C('#ffe2b0'), 3.2, 0, 0); sunLight.position.copy(SUN); scene.add(sunLight);
  const earthLight = new THREE.DirectionalLight(C('#ffd9a8'), 2.4); earthLight.position.set(500, 160, 220); scene.add(earthLight, earthLight.target);

  // ---- Earth, dying: dust browns and grey seas
  const earth = makeWorld('earth', 60, 4242, 4);
  scene.add(earth);

  // ---- the small sun and its four worlds, on their rings
  const sunCore = new THREE.Mesh(new THREE.IcosahedronGeometry(18, 2), new THREE.MeshBasicMaterial({ color: new THREE.Color(2.2, 1.7, 1.1) }));
  sunCore.position.copy(SUN); scene.add(sunCore);
  const sunGlow = sprite('#ffcf8a', 260, 0.9); sunGlow.position.copy(SUN); scene.add(sunGlow);
  const ORBITS = [170, 260, 360, 470], SIZES = [17, 21, 19, 23];
  const worlds = [0, 1, 2, 3].map((i) => {
    const pl = planets[i] || { kind: ['ember', 'verdant', 'frost', 'ash'][i], seed: 100 + i };
    const w = makeWorld(pl.kind, SIZES[i], pl.seed, 3);
    const ring = new THREE.Mesh(new THREE.RingGeometry(ORBITS[i] - 0.5, ORBITS[i] + 0.5, 160), new THREE.MeshBasicMaterial({ color: C('#9aa4d8'), transparent: true, opacity: 0.14, side: THREE.DoubleSide, depthWrite: false }));
    ring.rotation.x = -Math.PI / 2; ring.position.copy(SUN); scene.add(ring, w);
    return { w, a: 2.2 + i * 1.7, r: ORBITS[i] };
  });
  const placeWorlds = (t) => worlds.forEach((o, i) => { const a = o.a + t * (0.012 / (i + 1)); o.w.position.set(SUN.x + Math.cos(a) * o.r, 0, SUN.z + Math.sin(a) * o.r); o.w.rotation.y = t * 0.06; });
  placeWorlds(0);

  // ---- ships: the rocket, with an engine glow and a fading trail behind it
  const base = await loadShip(materials);
  const glow = (hex, size, opacity) => { const s = sprite(hex, size, opacity); s.renderOrder = 2; return s; };
  function makeShip(scale) {
    const g = new THREE.Group(), m = base.clone();
    m.scale.multiplyScalar(scale); g.add(m);
    const engine = glow('#ffb46a', 3.4 * scale, 0.95); engine.position.set(0, 0, 1.75 * scale); g.add(engine);
    const trail = Array.from({ length: 8 }, (_, i) => { const s = glow('#ff8a3a', (2.6 - i * 0.22) * scale, 0.5 - i * 0.055); scene.add(s); return s; });
    scene.add(g);
    return { g, engine, trail, past: [] };
  }
  const tmp = new THREE.Vector3();
  /** Point a ship's nose (its -Z) along a direction. */
  const aim = (ship, dir) => ship.g.lookAt(tmp.copy(ship.g.position).sub(dir));
  /** The trail: glows dropped behind the engine, spaced by distance travelled. */
  function trailOf(ship, spacing) {
    const at = ship.g.position, last = ship.past[0];
    if (!last || last.distanceTo(at) > spacing) { ship.past.unshift(at.clone()); ship.past.length = Math.min(ship.past.length, ship.trail.length); }
    ship.trail.forEach((s, i) => { const p = ship.past[i]; s.visible = !!p && ship.g.visible; if (p) s.position.copy(p); });
  }
  const arks = Array.from({ length: 7 }, () => makeShip(1));
  const halcyon = makeShip(2.4);

  // ---- the breaking up: flashes and debris, and your pod falling
  const flashes = Array.from({ length: 6 }, () => { const s = glow('#fff1d8', 1, 0); scene.add(s); return s; });
  const debris = Array.from({ length: 14 }, () => { const s = glow('#ffb070', 1.2, 0); scene.add(s); return { s, v: new THREE.Vector3() }; });
  const pod = { g: new THREE.Group(), past: [] };
  pod.core = glow('#ffffff', 2.2, 1); pod.fire = glow('#ff7a2a', 5.5, 0.85); pod.g.add(pod.core, pod.fire); scene.add(pod.g);
  pod.trail = Array.from({ length: 14 }, (_, i) => { const s = glow('#ff6a20', 4.4 - i * 0.26, 0.6 - i * 0.04); scene.add(s); return s; });

  const all = [earth, sunCore, sunGlow, ...worlds.map((o) => o.w)];
  let shot = 'title', t = 0;
  const hideMoving = () => {
    for (const s of [...arks, halcyon]) { s.g.visible = false; s.past = []; s.trail.forEach((k) => (k.visible = false)); }
    pod.g.visible = false; pod.past = []; pod.trail.forEach((k) => (k.visible = false));
    flashes.forEach((f) => (f.visible = false)); debris.forEach((d) => (d.s.visible = false));
  };
  const ARK_DIRS = [[0.2, 0.25, 1], [0.7, 0.1, 0.8], [-0.5, 0.35, 0.9], [0.45, 0.6, 0.6], [-0.15, -0.3, 1], [0.95, -0.15, 0.45], [-0.75, -0.05, 0.7]].map((d) => new THREE.Vector3(...d).normalize());
  const N = () => worlds[0].w.position;                       // Nerith
  let podFrom = new THREE.Vector3(), podTo = new THREE.Vector3();

  const SHOT = {
    // the title screen: the four worlds round their sun, slowly turning
    title(dt) {
      placeWorlds(t);
      const a = 2.6 + t * 0.02;
      camera.position.set(SUN.x + Math.cos(a) * 980, 330, SUN.z + Math.sin(a) * 980);
      camera.lookAt(SUN.x + Math.cos(a + 1.9) * 160, -40, SUN.z + Math.sin(a + 1.9) * 160);
    },
    // Earth: a hundred years of thinning air and rising seas, then nothing would grow
    earth() {
      earth.rotation.y = 0.6 + t * 0.05;
      const k = ease(clamp01(t / SHOTS.earth));
      camera.position.set(lerp(-80, -58, k), lerp(46, 30, k), lerp(300, 236, k));
      camera.lookAt(lerp(10, 6, k), lerp(-14, -10, k), 0);
    },
    // the exodus: the last of us leave in arks, each for a different star
    exodus() {
      earth.rotation.y = 0.95 + t * 0.05;
      arks.forEach((s, i) => {
        const go = Math.max(0, t - i * 0.38), d = ARK_DIRS[i];
        s.g.visible = true;
        s.g.position.copy(d).multiplyScalar(62 + 6 * go + 7.5 * go * go);
        aim(s, d); trailOf(s, 1.4);
      });
      const k = ease(clamp01(t / SHOTS.exodus));
      camera.position.set(lerp(70, 120, k), lerp(55, 95, k), lerp(230, 330, k));
      camera.lookAt(lerp(10, 30, k), lerp(8, 30, k), lerp(40, 110, k));
    },
    // the Halcyon: four worlds round one small sun, and on every world an altar older than us
    halcyon() {
      placeWorlds(40 + t);
      const k = t / SHOTS.halcyon, from = tmp.set(SUN.x - 760, 140, SUN.z + 640), to = new THREE.Vector3(SUN.x - 430, 70, SUN.z + 330);
      halcyon.g.visible = true;
      halcyon.g.position.copy(from).lerp(to, k);
      aim(halcyon, to.clone().sub(from)); trailOf(halcyon, 6);
      const p = halcyon.g.position;
      camera.position.set(p.x - 36 + 10 * k, p.y + 16, p.z + 44 - 6 * k);
      camera.lookAt(lerp(p.x + 40, SUN.x - 60, ease(clamp01(k * 1.2))), lerp(p.y, 0, k), lerp(p.z - 40, SUN.z + 40, ease(clamp01(k * 1.2))));
    },
    // something went wrong: the Halcyon breaks apart over Nerith, and your pod goes down
    fall(dt) {
      placeWorlds(48);
      const n = N(), R = SIZES[0];
      const shipAt = new THREE.Vector3(n.x - 34 + 4.5 * t, n.y + 30 - 0.6 * t, n.z + 18);
      halcyon.g.visible = true; halcyon.g.position.copy(shipAt);
      halcyon.g.lookAt(tmp.copy(shipAt).add(new THREE.Vector3(-1, 0.02, 0)));
      if (t > 2.4) { halcyon.g.rotateZ((t - 2.4) * 0.55); halcyon.g.rotateX((t - 2.4) * 0.14); }    // it tumbles
      halcyon.engine.visible = t < 2.4; halcyon.trail.forEach((s) => (s.visible = false));
      // flashes along the hull, then the big one
      flashes.forEach((f, i) => {
        const at = i < 5 ? 1.0 + i * 0.32 : 2.4, life = (t - at) / (i < 5 ? 0.5 : 0.9);
        f.visible = life > 0 && life < 1;
        if (f.visible) { f.position.copy(shipAt).add(tmp.set((i - 2) * 1.1, 0.4 * Math.sin(i * 2.1), 0.6 * Math.cos(i))); const s = (i < 5 ? 5 : 26) * (0.4 + life); f.scale.set(s, s, 1); f.material.opacity = 1 - life; }
      });
      debris.forEach((d, i) => {
        const life = t - 2.45;
        d.s.visible = life > 0 && life < 4;
        if (life > 0 && life < dt * 1.5) { d.s.position.copy(shipAt); d.v.set(Math.sin(i * 2.4), Math.cos(i * 1.7) * 0.6, Math.cos(i * 2.4)).multiplyScalar(4 + (i % 4) * 2.2); }
        if (d.s.visible) { d.s.position.addScaledVector(d.v, dt); d.s.material.opacity = 0.8 * (1 - life / 4); }
      });
      // your pod: out of the wreck, down into the air of Nerith, burning
      if (t > 2.7) {
        if (!pod.g.visible) {
          pod.g.visible = true; podFrom.copy(shipAt);
          podTo.copy(camera.position).sub(n).normalize().multiplyScalar(R * 0.96).add(n).add(tmp.set(4, -3, 0));
        }
        const k = clamp01((t - 2.7) / 4.6), e = k * k;
        pod.g.position.copy(podFrom).lerp(podTo, e);
        const heat = clamp01((k - 0.25) * 2);
        pod.fire.material.opacity = 0.35 + 0.6 * heat; const fs = 3 + 6 * heat; pod.fire.scale.set(fs, fs, 1);
        const at = pod.g.position, last = pod.past[0];
        if (!last || last.distanceTo(at) > 0.8) { pod.past.unshift(at.clone()); pod.past.length = Math.min(pod.past.length, pod.trail.length); }
        pod.trail.forEach((s, i) => { const p = pod.past[i]; s.visible = !!p; if (p) s.position.copy(p); });
      }
      const k = ease(clamp01(t / SHOTS.fall)), look = pod.g.visible ? pod.g.position : shipAt;
      camera.position.set(n.x - 8 + 14 * k, n.y + lerp(32, 20, k), n.z + lerp(70, 50, k));
      camera.lookAt(lerp(shipAt.x, look.x, clamp01((t - 2.7) / 2)), lerp(shipAt.y, look.y, clamp01((t - 2.7) / 2)) - 4, look.z);
    },
  };
  const lightFor = (name) => { earthLight.visible = name === 'earth' || name === 'exodus'; };

  return {
    /** Cut to a shot: 'title', 'earth', 'exodus', 'halcyon' or 'fall'. */
    show(name) { shot = name; t = 0; hideMoving(); lightFor(name); all.forEach((o) => (o.visible = true)); if (name === 'fall') worlds.slice(1).forEach((o) => (o.w.visible = false)); },   // over Nerith: Nerith alone
    update(dt) { t += dt; SHOT[shot](dt); },
    render() { resize(); stars.position.copy(camera.position); composer ? composer.render() : renderer.render(scene, camera); },
    /** Let the GPU go: the film's own renderer and context (the glow texture and the ship are shared with the star map, so they stay). */
    dispose() { composer?.dispose?.(); renderer.dispose(); renderer.forceContextLoss(); },
  };
}
