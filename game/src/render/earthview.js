// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// Earth as it comes back to life: the sea filling the old seabed, the dry grass turning green, saplings growing across
// the land and round the Engine plaza, the Engine's four shards lighting one by one, and the sky changing with each stage.
// Draws only: it reads the game state and never changes it.
import * as THREE from 'three';
import { heightAt, PLAY_RADIUS, SEA_LEVEL, standable, heartOf } from '../sim/world.js';
import { rng } from '../sim/noise.js';
import { earthLook } from './palette.js';
export { earthLook };

const C = (hex) => new THREE.Color(hex);
/** The shards on the Engine model, in stage order: the material each one is drawn with, and its colour. */
const SHARDS = [['glow_heat', '#FF8A3A'], ['glow_water', '#7FD8FF'], ['glow_life', '#5AD17B'], ['glow_energy', '#FFD166']];

/**
 * opts: { seed, stage, propParts (the loaded prop meshes by name), propMats, fx, remake(stage) (redraws the ground for a stage),
 * setLook(look, seconds) (moves the sky and light to a stage's colours), addLight(light) (the Engine lamp joins the view's lights) }.
 */
export function createEarthView(scene, opts) {
  const { seed, propParts, propMats, fx } = opts;
  let stage = opts.stage;
  const plaza = heartOf(seed);

  // ---- the sea: one sheet at sea level, in the old seabed and riverbeds, once the Water stage has run
  const seaMat = new THREE.MeshStandardMaterial({ color: C('#2E6E8A'), roughness: 0.12, metalness: 0.05, transparent: true, opacity: 0.84, flatShading: true });
  const sea = new THREE.Mesh(new THREE.CircleGeometry(PLAY_RADIUS + 30, 64), seaMat);
  sea.rotation.x = -Math.PI / 2; sea.receiveShadow = true;
  sea.position.y = SEA_LEVEL; sea.visible = stage >= 2;
  scene.add(sea);
  let seaRise = 0;                                      // seconds of the sea coming up, when it happens in front of you

  // ---- the dry grass: green once Life has run (its colours are changed where they are stored, for every tuft at once)
  const grass = ['deadgrass_0', 'deadgrass_1', 'deadgrass_2'].flatMap((n) => propParts[n] || []);
  const dry = grass.map((part) => { const a = part.geometry.attributes.color; return a ? Float32Array.from({ length: a.count * 3 }, (_, i) => [a.getX, a.getY, a.getZ][i % 3].call(a, Math.floor(i / 3))) : null; });
  function greenGrass(k) {
    grass.forEach((part, j) => {
      const a = part.geometry.attributes.color, o = dry[j];
      if (!a || !o) return;
      for (let i = 0; i < a.count; i++) {
        const r = o[i * 3], g = o[i * 3 + 1], b = o[i * 3 + 2], l = (r + g + b) / 3;
        a.setXYZ(i, r + (l * 0.55 - r) * k, g + (l * 1.35 - g) * k, b + (l * 0.5 - b) * k);
      }
      a.needsUpdate = true;
    });
  }
  if (stage >= 3) greenGrass(1);

  // ---- saplings: scattered over the land and in a ring round the plaza, grown when Life runs
  const spots = [], rand = rng(seed + 303);
  if (plaza) for (let i = 0; i < 10; i++) { const a = plaza.rot + i * Math.PI / 5, r = 11 + (i % 2) * 2.5; spots.push({ x: plaza.x + Math.sin(a) * r, z: plaza.z + Math.cos(a) * r, rot: rand() * 6.28, scale: 0.9 + rand() * 0.3, v: i % 2, at: 0 }); }
  for (let i = 0; spots.length < 240 && i < 900; i++) {
    const a = rand() * Math.PI * 2, r = 12 + Math.sqrt(rand()) * (PLAY_RADIUS - 14), x = Math.cos(a) * r, z = Math.sin(a) * r;
    if (!standable(seed, x, z, 1) || (plaza && Math.hypot(x - plaza.x, z - plaza.z) < 10) || Math.hypot(x, z) < 14) continue;
    spots.push({ x, z, rot: rand() * 6.28, scale: 0.7 + rand() * 0.6, v: Math.floor(rand() * 2), at: rand() * 3 });
  }
  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), V = new THREE.Vector3(), S = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0);
  const trees = [0, 1].map((v) => {
    const mine = spots.filter((p) => p.v === v), parts = propParts[`sapling_${v}`] || [];
    const meshes = parts.map(({ geometry, material }) => { const m = new THREE.InstancedMesh(geometry, material, Math.max(1, mine.length)); m.castShadow = true; m.receiveShadow = true; m.frustumCulled = false; scene.add(m); return m; });
    return { mine, meshes };
  });
  let grow = stage >= 3 ? 99 : -1;                    // seconds since Life ran; -1: not yet
  function placeTrees() {
    for (const { mine, meshes } of trees) {
      mine.forEach((p, i) => {
        const k = grow < 0 ? 0 : Math.min(1, Math.max(0, (grow - p.at) / 4));
        M.compose(V.set(p.x, heightAt(seed, p.x, p.z) - 0.05, p.z), Q.setFromAxisAngle(UP, p.rot), S.setScalar(p.scale * (k * k * (3 - 2 * k)) + 1e-4));
        for (const m of meshes) m.setMatrixAt(i, M);
      });
      for (const m of meshes) { m.instanceMatrix.needsUpdate = true; m.visible = grow >= 0; }
    }
  }
  placeTrees();

  // ---- the Engine's light: its shards, a lamp over it, and once Earth breathes a beam up into the sky
  const lamp = new THREE.PointLight(C('#ffe2a8'), 0, 26, 1.4);
  const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.6, 1.4, 90, 10, 1, true), new THREE.MeshBasicMaterial({ color: new THREE.Color(1.2, 1.6, 1.4), transparent: true, opacity: 0, depthWrite: false, side: THREE.DoubleSide, fog: false, blending: THREE.AdditiveBlending }));
  if (plaza) { const y = heightAt(seed, plaza.x, plaza.z); lamp.position.set(plaza.x, y + 4.5, plaza.z); beam.position.set(plaza.x, y + 47, plaza.z); opts.addLight(lamp); scene.add(beam); }
  let t = 0;
  function shards(s) {
    const e = s.earth, work = e && e.work;
    SHARDS.forEach(([name], i) => {
      const m = propMats[name];
      if (!m) return;
      m.emissiveIntensity = e.stage > i ? 1.5 + 0.2 * Math.sin(t * 2 + i) : work && work.stage === i ? 0.3 + 1.1 * (0.5 + 0.5 * Math.sin(t * 3.2)) : 0.06;
    });
    const lit = e.stage + (work ? 0.5 : 0);
    lamp.intensity = lit * 9 + (work ? 8 * (0.5 + 0.5 * Math.sin(t * 3.2)) : 0);
    lamp.color.set(SHARDS[Math.min(3, Math.max(0, work ? work.stage : e.stage - 1))][1]);
    beam.material.opacity = e.alive ? 0.16 + 0.05 * Math.sin(t * 1.7) : 0;
  }

  /** A stage has just finished while you are on Earth: show the change happening. */
  function reach(n) {
    if (n <= stage) return;
    stage = n;
    opts.remake(stage);
    opts.setLook(earthLook(stage), 6);
    if (plaza) {
      const y = heightAt(seed, plaza.x, plaza.z), color = SHARDS[stage - 1][1];
      fx.shockwave({ position: new THREE.Vector3(plaza.x, y + 0.3, plaza.z) }, color);
      fx.burst(plaza.x, y + 3, plaza.z, color, 40, 9);
      fx.beam({ x: plaza.x, y, z: plaza.z }, color);
    }
    if (stage >= 2 && !sea.visible) { sea.visible = true; seaRise = 0.001; }
    if (stage >= 3 && grow < 0) { grow = 0; greenGrass(1); }
  }

  function update(s, dt) {
    t += dt;
    if (s.earth && s.earth.stage !== stage) reach(s.earth.stage);
    if (seaRise > 0) { seaRise += dt; const k = Math.min(1, seaRise / 9); sea.position.y = SEA_LEVEL - 3.2 * (1 - k * k * (3 - 2 * k)); if (k >= 1) seaRise = 0; }
    if (sea.visible) seaMat.color.setRGB(0.18 + 0.02 * Math.sin(t * 0.7), 0.43 + 0.02 * Math.sin(t * 0.9 + 1), 0.54 + 0.02 * Math.sin(t * 0.6 + 2));
    if (grow >= 0 && grow < 8) { grow += dt; placeTrees(); }
    if (s.earth) shards(s);
  }
  return { update };
}
