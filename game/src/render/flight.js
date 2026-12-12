// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// The flight between worlds, flown by the player. Leaving orbit, then for each jump: the jump itself (stars stretch into
// a tunnel of light) and a field of drifting rock at the jump point, with salvage canisters to pick up, ending at the
// next jump gate. A wormhole is one long run down a tunnel crossed by rifts. Arrival is the new world filling the sky.
// Steer with WASD or the arrow keys, the mouse, or a finger. Rocks and rifts cost hull; the sim decides what that means.
import { actionOfEvent, kbd, nameOf, usingPad } from '../ui/controls.js';
import { sticks } from '../ui/pad.js';
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { spaceRenderer, starShell, sprite, makeWorld, swirlTexture, pointCloud } from './space.js';
import { PALETTES } from './palette.js';
import { rng } from '../sim/noise.js';

const C = (hex) => new THREE.Color(hex);
/** Seconds each part of a flight lasts. */
export const LEG = { depart: 4, jump: 5, cruise: 18, wormhole: 24, arrive: 5 };
/** How rough each part is: seconds between rocks or rifts, hull each one costs, seconds between canisters. */
export const ROUGH = { cruise: { every: 0.62, damage: 5, salvage: 2.1, speed: 44 }, wormhole: { every: 1.4, damage: 8, salvage: 5.5, speed: 52 } };   // flown with care: 0 to 2 hits; not steered at all: 46% of the hull on average (32 to 56% in half of all runs, measured 2026-12-11)
const BOUND = { x: 7, y: 4 }, TUNNEL = 4.4, SHIP_R = 0.85;

/** The parts of a flight, in order. */
export function legsFor(plan) {
  if (plan.kind === 'wormhole') return [{ kind: 'depart' }, { kind: 'wormhole' }, { kind: 'arrive' }];
  const legs = [{ kind: 'depart' }];
  for (let i = 0; i < plan.jumps; i++) legs.push({ kind: 'jump', n: i + 1 }, { kind: 'cruise', n: i + 1, last: i === plan.jumps - 1 });
  return [...legs, { kind: 'arrive' }];
}
export const flightLength = (plan) => legsFor(plan).reduce((t, l) => t + LEG[l.kind], 0);

let shipModel = null;
/** The rocket as a ship in space, nose leading along its -Z (made once, then cloned). Also used by the opening's film. */
export async function loadShip(materials) {
  if (shipModel) return shipModel.clone();
  try {
    const gltf = await new GLTFLoader().loadAsync('./models/rocket.glb');
    const m = gltf.scene, mats = materials ? materials(THREE.FrontSide) : null;
    if (mats) { for (const k of Object.values(mats)) k.emissiveIntensity *= 0.3; m.traverse((o) => { if (o.isMesh) o.material = mats[o.material.name] || mats.matte; }); }   // its lights, dimmed: in space they bloom
    const box = new THREE.Box3().setFromObject(m), size = box.getSize(new THREE.Vector3()), mid = box.getCenter(new THREE.Vector3());
    const holder = new THREE.Group(); m.position.sub(mid); holder.add(m);
    holder.scale.setScalar(3.2 / Math.max(size.x, size.y, size.z));
    holder.rotation.x = -Math.PI / 2;                          // the rocket stands nose up; in flight its nose leads
    shipModel = new THREE.Group(); shipModel.add(holder);
  } catch {
    shipModel = new THREE.Group();
    const body = new THREE.Mesh(new THREE.ConeGeometry(0.55, 2.6, 8), new THREE.MeshStandardMaterial({ color: C('#e8e2d6'), flatShading: true }));
    body.rotation.x = -Math.PI / 2; shipModel.add(body);
  }
  return shipModel.clone();
}

export function createFlight(host, { low = false, materials = null, sound = () => {} } = {}) {
  const canvas = host.querySelector('canvas'), ui = host.querySelector('.flightui');
  const space = spaceRenderer(canvas, low);
  const q = (sel) => ui.querySelector(sel);

  return async function fly(plan) {
    const r = rng((plan.from + 1) * 977 + (plan.to + 1) * 131 + (plan.trip || 0));
    const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(62, 1, 0.1, 6000);
    scene.add(new THREE.AmbientLight(C('#9aa3c8'), 0.7));
    const sun = new THREE.DirectionalLight(C('#ffe2b8'), 2.4); sun.position.set(-40, 30, 20); scene.add(sun);
    const shell = starShell(low ? 900 : 2200, 2500, 99); scene.add(shell);
    const sunGlow = sprite('#ffd27a', 260, 0.9); sunGlow.position.set(-900, 500, -1800); scene.add(sunGlow);
    const nebula = [0, 1, 2].map((i) => { const n = sprite('#8f6bff', 1400 + i * 400, 0.12); n.position.set((r() - 0.5) * 2600, (r() - 0.5) * 900, -2200 - i * 200); scene.add(n); return n; });
    const tint = (kind) => { const P = PALETTES[kind]; nebula.forEach((n, i) => n.material.color.set(i ? P.horizon : P.skyTop)); };
    tint(plan.fromKind);

    // ---- the ship, its flame, and the dust that streams past to show the speed
    const ship = new THREE.Group(); ship.add(await loadShip(materials));
    const flame = new THREE.Mesh(new THREE.ConeGeometry(0.3, 1.5, 10, 1, true), new THREE.MeshBasicMaterial({ color: C('#e0702a'), transparent: true, opacity: 0.45, blending: THREE.AdditiveBlending, depthWrite: false }));
    flame.rotation.x = Math.PI / 2; flame.position.z = 2.35;      // wide at the nozzle, a point behind ship.add(flame);
    const flameGlow = sprite('#c8601e', 1.0, 0.4); flameGlow.position.z = 1.8; ship.add(flameGlow);
    scene.add(ship);
    const dustN = low ? 220 : 520, dustPos = [], dustCol = [], dustSize = [];
    for (let i = 0; i < dustN; i++) { dustPos.push((r() - 0.5) * 60, (r() - 0.5) * 36, -r() * 200); dustCol.push(0.7, 0.75, 0.85); dustSize.push(0.25 + r() * 0.35); }
    const dust = pointCloud(dustPos, dustCol, dustSize, 260); dust.frustumCulled = false; scene.add(dust);

    // ---- what fills each part of the flight
    const fromWorld = makeWorld(plan.fromKind, 60, plan.fromSeed, low ? 3 : 4), toWorld = makeWorld(plan.toKind, 60, plan.toSeed, low ? 3 : 4);
    scene.add(fromWorld, toWorld); toWorld.visible = false;
    const tunnelMat = (a, b) => new THREE.ShaderMaterial({
      uniforms: { time: { value: 0 }, a: { value: C(a) }, b: { value: C(b) }, fade: { value: 0 } }, side: THREE.BackSide, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: 'varying vec2 vUv; void main() { vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }',
      fragmentShader: `uniform float time; uniform vec3 a; uniform vec3 b; uniform float fade; varying vec2 vUv;
        float hash(float n) { return fract(sin(n * 91.7) * 43758.5453); }
        void main() {
          float lane = floor(vUv.x * 90.0), h = hash(lane), w = abs(fract(vUv.x * 90.0) - 0.5);
          float st = fract(vUv.y * (3.0 + h * 4.0) + time * (1.2 + h * 1.8) + h * 7.0);
          float streak = smoothstep(0.75, 0.98, st) * smoothstep(0.5, 0.1, w) * step(0.45, h);
          float glow = 0.18 + 0.12 * sin(vUv.x * 12.566 + time * 2.0);
          vec3 c = mix(a, b, streak) * (glow + streak * 2.2);
          gl_FragColor = vec4(c * fade, fade * (glow + streak)); }`,
    });
    const tunnel = new THREE.Mesh(new THREE.CylinderGeometry(9, 9, 420, 24, 1, true), plan.kind === 'crossing' ? tunnelMat('#ffb53a', '#fff1c8') : tunnelMat('#3bb8ff', '#ffffff'));   // the crossing runs past the core: gold
    tunnel.rotation.x = Math.PI / 2; tunnel.position.z = -170; tunnel.visible = false; scene.add(tunnel);
    const worm = new THREE.Mesh(new THREE.CylinderGeometry(TUNNEL + 1.6, TUNNEL + 1.6, 420, 28, 1, true), tunnelMat('#8a3bff', '#ff4fd8'));
    worm.rotation.x = Math.PI / 2; worm.position.z = -170; worm.visible = false; scene.add(worm);
    const mouth = sprite('#c79bff', 30, 0, swirlTexture()); mouth.position.set(0, 0, -120); scene.add(mouth);
    const gate = new THREE.Group();
    gate.add(new THREE.Mesh(new THREE.TorusGeometry(6.2, 0.45, 8, 36), new THREE.MeshStandardMaterial({ color: C('#6d7488'), flatShading: true, roughness: 0.5, metalness: 0.4 })));
    for (let i = 0; i < 8; i++) { const l = sprite('#3bf3fa', 1.4, 1); const a = i / 8 * Math.PI * 2; l.position.set(Math.cos(a) * 6.2, Math.sin(a) * 6.2, 0.4); gate.add(l); }
    gate.visible = false; scene.add(gate);

    // rocks, canisters and rifts: each kept in a pool and sent at the ship
    const rockGeos = [0, 1, 2, 3].map((k) => { const g = new THREE.IcosahedronGeometry(1, 0), p = g.attributes.position, v = new THREE.Vector3(); for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i); const n = 0.75 + Math.abs(Math.sin(v.x * 3.1 + k * 1.7) * Math.cos(v.y * 2.3 + k)) * 0.55; p.setXYZ(i, v.x * n, v.y * n * 0.85, v.z * n); } g.computeVertexNormals(); return g; });
    const rockMat = new THREE.MeshStandardMaterial({ color: C('#7d746c'), flatShading: true, roughness: 0.95 });
    const canGeo = new THREE.CylinderGeometry(0.42, 0.42, 1.1, 8), canMat = new THREE.MeshStandardMaterial({ color: C('#d9d2c6'), flatShading: true, roughness: 0.5 });
    const bandGeo = new THREE.CylinderGeometry(0.46, 0.46, 0.18, 8), bandMat = new THREE.MeshBasicMaterial({ color: C('#3bf3fa') });
    const riftMat = new THREE.MeshBasicMaterial({ color: C('#ff6a2a'), transparent: true, opacity: 0.9, blending: THREE.AdditiveBlending, depthWrite: false });
    const things = [];
    const send = (kind, x, y, extra = {}) => {
      let o;
      if (kind === 'rock') { o = new THREE.Mesh(rockGeos[Math.floor(r() * 4)], rockMat); const s = 0.6 + r() * 1.1; o.scale.setScalar(s); o.userData.r = s; }
      else if (kind === 'can') { o = new THREE.Group(); o.add(new THREE.Mesh(canGeo, canMat)); const b = new THREE.Mesh(bandGeo, bandMat); o.add(b); o.add(sprite('#3bf3fa', 2.6, 0.7)); o.userData.r = 1.0; }
      else { o = new THREE.Group(); const bar = new THREE.Mesh(new THREE.BoxGeometry(TUNNEL * 2.6, 0.55, 0.55), riftMat); o.add(bar); for (const x of [-3, 0, 3]) { const glow = sprite('#ff7a3a', 2.6, 0.75); glow.position.x = x; o.add(glow); } o.rotation.z = extra.angle; o.userData.r = 0.28; }
      o.position.set(x, y, -170); o.userData.kind = kind; o.userData.spin = (r() - 0.5) * 2; Object.assign(o.userData, extra);
      scene.add(o); things.push(o);
    };

    // ---- steering
    const keys = new Set(), aim = { x: 0, y: 0 }, vel = { x: 0, y: 0 };
    let touchAt = null;
    const kd = (e) => { const code = actionOfEvent(e); keys.add(code); if (code === 'Escape' && plan.canSkip) skip(); };
    const ku = (e) => keys.delete(actionOfEvent(e));
    const pm = (e) => {
      if (e.pointerType === 'mouse') { const rc = canvas.getBoundingClientRect(); aim.x = ((e.clientX - rc.left) / rc.width * 2 - 1) * BOUND.x * 1.15; aim.y = -((e.clientY - rc.top) / rc.height * 2 - 1) * BOUND.y * 1.25; return; }
      if (!touchAt) return;
      aim.x += (e.clientX - touchAt[0]) * 0.035; aim.y -= (e.clientY - touchAt[1]) * 0.035; touchAt = [e.clientX, e.clientY];
    };
    const pd = (e) => { if (e.pointerType !== 'mouse') touchAt = [e.clientX, e.clientY]; };
    const pu = () => { touchAt = null; };
    addEventListener('keydown', kd); addEventListener('keyup', ku);
    canvas.addEventListener('pointermove', pm); canvas.addEventListener('pointerdown', pd); addEventListener('pointerup', pu);

    // ---- the screen over it
    const legs = legsFor(plan), total = flightLength(plan), jumps = legs.filter((l) => l.kind === 'jump').length;
    ui.innerHTML = `<div class="ftop"><b>${plan.fromName} <span>→</span> ${plan.toName}</b><em class="fleg"></em><div class="fbar"><i></i></div></div>
      <div class="fhull"><span>Hull</span><div><i></i></div><b>100%</b></div><div class="fsalv"><img src="./icons/crate.png" alt=""><b>0</b><span>salvage</span></div>
      <div class="fhint">${matchMedia('(pointer: coarse)').matches ? 'Drag to steer' : usingPad() ? 'Steer with the left stick' : `Steer with the mouse, or ${['KeyW', 'KeyA', 'KeyS', 'KeyD'].map(nameOf).join(' ')}`} · pick up the glowing canisters · ${plan.kind === 'wormhole' ? 'dodge the orange rifts' : 'miss the rocks'}</div>
      ${plan.canSkip ? '<button class="fskip">Skip flight ' + kbd('Escape') + '</button>' : '<small class="fnoskip">Fly this route once to be able to skip it</small>'}<div class="fflash"></div><div class="ffade"></div>`;
    const skipBtn = q('.fskip'); let skipped = false;
    const skip = () => { skipped = true; };
    if (skipBtn) skipBtn.addEventListener('pointerdown', (e) => { e.stopPropagation(); skip(); });
    const flash = (color, k = 1) => { const f = q('.fflash'); f.style.background = color; f.style.opacity = k; };

    let hull = 100, salvage = 0, t = 0, legI = 0, legT = 0, shake = 0, spawnT = 0, canT = 1.2, fov = 62, last = performance.now();
    const say = (text) => { q('.fleg').textContent = text; };
    const cross = plan.kind === 'crossing';
    const legName = (l) => ({ depart: `Leaving ${plan.fromName}`, jump: cross ? `The crossing: jump ${l.n} of ${jumps}` : `Jump ${l.n} of ${jumps}`, cruise: l.last ? `Jump point ${l.n} of ${jumps} · ${cross ? (plan.toName === 'Earth' ? 'Sol and Earth' : 'Vael and ' + plan.toName) : plan.toName} ahead` : cross ? `Across the core · jump point ${l.n} of ${jumps}` : `Jump point ${l.n} of ${jumps}`, wormhole: 'Through the wormhole', arrive: `Arriving at ${plan.toName}` })[l.kind];
    say(legName(legs[0]));
    sound('flaunch');

    await new Promise((resolve) => {
      const step = () => {
        if (skipped) return resolve();
        const now = performance.now(), dt = Math.min(0.05, (now - last) / 1000); last = now;
        t += dt; legT += dt;
        let leg = legs[legI];
        if (legT >= LEG[leg.kind]) {
          legT -= LEG[leg.kind]; legI++;
          if (legI >= legs.length) return resolve();
          leg = legs[legI]; say(legName(leg)); spawnT = 0.8; canT = 1.4;
          for (const o of things.splice(0)) scene.remove(o);
          if (leg.kind === 'jump') sound('fjump');
          if (leg.kind === 'cruise') { flash('#ffffff', 0.9); sound('fexit'); shell.rotation.set(r() * 6, r() * 6, 0); tint(leg.last ? plan.toKind : ['ember', 'frost', 'verdant', 'ash'][Math.floor(r() * 4)]); }
          if (leg.kind === 'wormhole') sound('fworm');
          if (leg.kind === 'arrive') { flash(leg.kind === 'arrive' && legs[legI - 1].kind === 'wormhole' ? '#e0b8ff' : '#ffffff', 0.5); tint(plan.toKind); }
        }
        const k = legT / LEG[leg.kind];
        // steering, inside the lane (or the tunnel)
        const kx = (keys.has('KeyD') || keys.has('ArrowRight') ? 1 : 0) - (keys.has('KeyA') || keys.has('ArrowLeft') ? 1 : 0), ky = (keys.has('KeyW') || keys.has('ArrowUp') ? 1 : 0) - (keys.has('KeyS') || keys.has('ArrowDown') ? 1 : 0);
        aim.x += (kx || sticks.x) * 13 * dt; aim.y += (ky || sticks.y) * 10 * dt;
        aim.x = Math.max(-BOUND.x, Math.min(BOUND.x, aim.x)); aim.y = Math.max(-BOUND.y, Math.min(BOUND.y, aim.y));
        if (leg.kind === 'wormhole') { const d = Math.hypot(aim.x, aim.y); if (d > TUNNEL) { aim.x *= TUNNEL / d; aim.y *= TUNNEL / d; } }
        const ax = (aim.x - ship.position.x) * 9 - vel.x * 5.2, ay = (aim.y - ship.position.y) * 9 - vel.y * 5.2;
        vel.x += ax * dt; vel.y += ay * dt; ship.position.x += vel.x * dt; ship.position.y += vel.y * dt;
        ship.rotation.z = -vel.x * 0.09; ship.rotation.x = vel.y * 0.05;
        const flick = 0.85 + Math.sin(t * 40) * 0.1 + r() * 0.08; flame.scale.set(flick, flick * (leg.kind === 'jump' ? 2.2 : 1), flick); flameGlow.material.opacity = 0.25 + r() * 0.15;

        // the world rushes past
        const rough = ROUGH[leg.kind], speed = rough ? rough.speed : leg.kind === 'jump' ? 160 : 30;
        const dp = dust.geometry.attributes.position;
        for (let i = 0; i < dustN; i++) { let z = dp.getZ(i) + speed * dt; if (z > 10) z -= 210; dp.setZ(i, z); }
        dp.needsUpdate = true;
        if (rough) {
          spawnT -= dt; canT -= dt;
          const quiet = leg.kind === 'cruise' && legT > LEG.cruise - 3.4;               // the run to the gate is clear
          if (spawnT <= 0 && !quiet && legT < LEG[leg.kind] - 2.2) {
            spawnT = rough.every * (0.7 + r() * 0.6);
            if (leg.kind === 'cruise') send('rock', (r() * 2 - 1) * BOUND.x * 1.2, (r() * 2 - 1) * BOUND.y * 1.25, { drift: (r() - 0.5) * 1.2 });
            else { const a = r() * Math.PI, off = (r() * 2 - 1) * TUNNEL * 0.8; send('rift', -Math.sin(a) * off, Math.cos(a) * off, { angle: a, off, spinZ: (r() - 0.5) * 0.6 }); }
          }
          if (canT <= 0 && !quiet && legT < LEG[leg.kind] - 2.2) {
            canT = rough.salvage * (0.75 + r() * 0.5);
            const a = r() * Math.PI * 2, rr = leg.kind === 'wormhole' ? r() * TUNNEL * 0.85 : 0;
            if (leg.kind === 'wormhole') send('can', Math.cos(a) * rr, Math.sin(a) * rr); else send('can', (r() * 2 - 1) * BOUND.x, (r() * 2 - 1) * BOUND.y);
          }
        }
        for (let i = things.length - 1; i >= 0; i--) {
          const o = things[i], u = o.userData, z0 = o.position.z;
          o.position.z += speed * dt;
          if (u.kind === 'rock') { o.rotation.x += u.spin * dt; o.rotation.y += u.spin * 0.7 * dt; o.position.x += u.drift * dt; }
          else if (u.kind === 'can') o.rotation.y += dt * 2;
          else { o.rotation.z += u.spinZ * dt; u.angle = o.rotation.z; }
          if (z0 < 0 && o.position.z >= 0) {                                              // it reaches the ship's line
            const sx = ship.position.x, sy = ship.position.y;
            let hit;
            if (u.kind === 'rift') { const nx = -Math.sin(u.angle), ny = Math.cos(u.angle), off = sx * nx + sy * ny; const along = Math.abs(sx * Math.cos(u.angle) + sy * Math.sin(u.angle)); hit = Math.abs(off - (o.position.x * nx + o.position.y * ny)) < u.r + SHIP_R && along < TUNNEL * 1.3; }
            else hit = Math.hypot(o.position.x - sx, o.position.y - sy) < u.r + SHIP_R;
            if (hit && u.kind === 'can') { salvage++; sound('fsalvage'); flash('#3bf3fa', 0.35); q('.fsalv b').textContent = salvage; scene.remove(o); things.splice(i, 1); continue; }
            if (hit) { hull = Math.max(0, hull - ROUGH[leg.kind === 'wormhole' ? 'wormhole' : 'cruise'].damage); shake = 0.45; sound('fhit'); flash('#ff3a3a', 0.55); if (u.kind === 'rock') { scene.remove(o); things.splice(i, 1); continue; } }
          }
          if (o.position.z > 14) { scene.remove(o); things.splice(i, 1); }
        }

        // what each part looks like
        tunnel.visible = leg.kind === 'jump'; worm.visible = leg.kind === 'wormhole';
        if (leg.kind === 'jump') { const f = k < 0.24 ? k / 0.24 : k > 0.9 ? (1 - k) / 0.1 : 1; tunnel.material.uniforms.fade.value = f; tunnel.material.uniforms.time.value = t; shake = Math.max(shake, k < 0.24 ? 0.12 : 0.05); }
        if (leg.kind === 'wormhole') { worm.material.uniforms.fade.value = 0.7 * Math.min(1, legT / 1.6) * (k > 0.94 ? (1 - k) / 0.06 : 1); worm.material.uniforms.time.value = t; worm.rotation.y += dt * 0.6; }   // dimmer, so the rifts stand out
        mouth.material.opacity = leg.kind === 'depart' && plan.kind === 'wormhole' ? Math.max(0, (k - 0.3) / 0.7) : leg.kind === 'wormhole' && legT < 1.6 ? 1 - legT / 1.6 : 0;
        mouth.material.rotation -= dt * 2.2; mouth.scale.setScalar(30 + (leg.kind === 'depart' ? k * 50 : 80 + legT * 60));
        fov = leg.kind === 'jump' ? (k < 0.24 ? 62 - k * 30 : k > 0.9 ? 62 : 98) : leg.kind === 'wormhole' ? 80 : 62;
        fromWorld.visible = leg.kind === 'depart';
        if (leg.kind === 'depart') { fromWorld.position.set(0, -72 - k * k * 80, -30 + k * 150); fromWorld.rotation.y += dt * 0.05; }
        toWorld.visible = (leg.kind === 'cruise' && leg.last) || leg.kind === 'arrive';
        if (leg.kind === 'cruise' && leg.last) { toWorld.position.set(40, 10, -1500 + k * 500); }
        if (leg.kind === 'arrive') { toWorld.position.set(40 * (1 - k), 10 - k * 60, -1000 + k * 905); toWorld.rotation.y += dt * 0.08; }
        toWorld.rotation.y += dt * 0.02;
        gate.visible = leg.kind === 'cruise' && legT > LEG.cruise - 3.4 && !leg.last;
        if (gate.visible) gate.position.set(0, 0, -150 + (legT - (LEG.cruise - 3.4)) / 3.4 * 152);
        q('.ffade').style.opacity = leg.kind === 'arrive' ? Math.max(0, (k - 0.7) / 0.3) : leg.kind === 'depart' ? Math.max(0, 1 - legT / 0.8) : 0;
        const fl = q('.fflash'); fl.style.opacity = Math.max(0, Number(fl.style.opacity || 0) - dt * 2.5);

        // the camera rides behind
        shake = Math.max(0, shake - dt);
        const sh = shake * shake * 2.2;
        camera.fov += (fov - camera.fov) * Math.min(1, dt * 4); camera.updateProjectionMatrix();
        camera.position.set(ship.position.x * 0.6 + (r() - 0.5) * sh, ship.position.y * 0.6 + 3.4 + (r() - 0.5) * sh, 6.4);      // above and behind: the rocket shows its length
        camera.lookAt(ship.position.x * 0.8, ship.position.y * 0.8 - 0.4, -10);
        q('.fbar i').style.width = `${Math.min(100, t / total * 100)}%`;
        q('.fhull i').style.width = `${hull}%`; q('.fhull i').style.background = hull > 60 ? '#3fe08a' : hull > 30 ? '#ffb53a' : '#ff5a6a'; q('.fhull b').textContent = `${Math.round(hull)}%`;
        space.render(scene, camera);
        requestAnimationFrame(step);
      };
      requestAnimationFrame(step);
    });

    removeEventListener('keydown', kd); removeEventListener('keyup', ku);
    canvas.removeEventListener('pointermove', pm); canvas.removeEventListener('pointerdown', pd); removeEventListener('pointerup', pu);
    scene.traverse((o) => { if (o.geometry && !rockGeos.includes(o.geometry)) o.geometry.dispose(); });
    return skipped ? { skipped: true } : { hull, salvage, skipped: false };
  };
}
