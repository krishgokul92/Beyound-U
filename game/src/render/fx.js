// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// Visual effects (visual GDD section 5): faceted shards, low-poly dust puffs, rings and a beam.
import * as THREE from 'three';

const GRAV = -9;
export function createFx(scene, low) {
  const MAX_SHARDS = low ? 60 : 200, MAX_PUFFS = low ? 30 : 90;
  const shardMesh = new THREE.InstancedMesh(new THREE.TetrahedronGeometry(1), new THREE.MeshBasicMaterial({ fog: false }), MAX_SHARDS);
  const puffMesh = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1, 0),
    new THREE.MeshStandardMaterial({ flatShading: true, roughness: 1, transparent: true, opacity: 0.6 }), MAX_PUFFS);
  for (const m of [shardMesh, puffMesh]) { m.frustumCulled = false; m.count = 0; m.setColorAt(0, new THREE.Color(1, 1, 1)); scene.add(m); }
  const shards = [], puffs = [], rings = [];
  const M = new THREE.Matrix4(), Q = new THREE.Quaternion(), E = new THREE.Euler(), P = new THREE.Vector3(), S = new THREE.Vector3(), C = new THREE.Color();

  const ringGeo = new THREE.TorusGeometry(1, 0.045, 5, 18);
  function ring(follow, color, opts) {
    const mesh = new THREE.Mesh(ringGeo, new THREE.MeshBasicMaterial({ color: C.set(color).multiplyScalar(1.5).clone(), transparent: true, fog: false, depthWrite: false }));
    mesh.rotation.x = Math.PI / 2;
    scene.add(mesh);
    rings.push({ mesh, follow, t: -(opts.delay || 0), max: opts.life, y0: opts.y0, y1: opts.y1, r0: opts.r0, r1: opts.r1 });
  }
  const beamMesh = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.42, 14, 6, 1, true),
    new THREE.MeshBasicMaterial({ color: new THREE.Color(0.4, 2.4, 2.6), transparent: true, opacity: 0, side: THREE.DoubleSide, fog: false, depthWrite: false }));
  beamMesh.visible = false;
  scene.add(beamMesh);
  let beamT = 0;
  const globGeo = new THREE.IcosahedronGeometry(0.28, 0), warnGeo = new THREE.RingGeometry(0.86, 1, 28), lobs = [], warns = [];
  const boltGeo = new THREE.CylinderGeometry(0.06, 0.06, 1, 5, 1, true), bolts = [], UPV = new THREE.Vector3(0, 1, 0);

  const api = {
    /** Faceted shards fly up and out, then fall and fade. */
    burst(x, y, z, color, count = 8, speed = 3.2) {
      for (let i = 0; i < count && shards.length < MAX_SHARDS; i++) {
        const a = Math.random() * 6.283, up = 2.5 + Math.random() * 2.5, out = speed * (0.4 + Math.random() * 0.6);
        shards.push({ x, y, z, vx: Math.cos(a) * out, vy: up, vz: Math.sin(a) * out, t: 0, max: 0.5 + Math.random() * 0.3,
          size: 0.07 + Math.random() * 0.09, rot: Math.random() * 6, spin: 4 + Math.random() * 8, color: new THREE.Color(color).multiplyScalar(2.4) });
      }
    },
    /** A low-poly dust puff that swells and fades. */
    puff(x, y, z, color = '#F2B890', size = 0.22) {
      if (puffs.length >= MAX_PUFFS) return;
      puffs.push({ x: x + (Math.random() - 0.5) * 0.3, y, z: z + (Math.random() - 0.5) * 0.3, vy: 0.5 + Math.random() * 0.4, t: 0, max: 0.45 + Math.random() * 0.2,
        size: size * (0.7 + Math.random() * 0.6), rot: Math.random() * 6, color: new THREE.Color(color) });
    },
    /** Two rings spiral up a body (item used). */
    swirl(follow, color) {
      ring(follow, color, { life: 0.8, y0: 0.15, y1: 1.9, r0: 0.75, r1: 0.5 });
      ring(follow, color, { life: 0.8, y0: 0.15, y1: 1.9, r0: 0.75, r1: 0.5, delay: 0.22 });
    },
    /** A flat ring bursts outward on the ground (role earned). */
    shockwave(follow, color) {
      ring(follow, color, { life: 1.1, y0: 0.15, y1: 0.15, r0: 0.4, r1: 3.6 });
      ring(follow, color, { life: 1.1, y0: 0.15, y1: 1.2, r0: 0.4, r1: 2.2, delay: 0.15 });
    },
    /** Checkpoint beacon: a pillar of light with rising rings. */
    beam(pos, color) {
      beamMesh.material.color.set(color || '#3BF3FA').multiplyScalar(1.6);
      beamMesh.position.set(pos.x, pos.y + 7, pos.z);
      beamMesh.visible = true; beamT = 1.5;
      const anchor = { position: new THREE.Vector3(pos.x, pos.y, pos.z) };
      ring(anchor, '#3BF3FA', { life: 1.3, y0: 0.2, y1: 5, r0: 1.3, r1: 0.9 });
      ring(anchor, '#3BF3FA', { life: 1.3, y0: 0.2, y1: 5, r0: 1.3, r1: 0.9, delay: 0.35 });
    },
    /** A short bright bolt from one point to another (blaster shot). */
    bolt(x0, y0, z0, x1, y1, z1, color) {
      const from = new THREE.Vector3(x0, y0, z0), to = new THREE.Vector3(x1, y1, z1), len = from.distanceTo(to);
      const mesh = new THREE.Mesh(boltGeo, new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(2.6), transparent: true, fog: false, depthWrite: false }));
      mesh.position.copy(from).lerp(to, 0.5);
      mesh.quaternion.setFromUnitVectors(UPV, to.sub(from).normalize());
      mesh.scale.set(1, len, 1);
      scene.add(mesh);
      bolts.push({ mesh, t: 0 });
    },
    /** A glowing glob thrown in an arc (arc = how high it rises); it vanishes when it lands. */
    lob(x0, y0, z0, x1, y1, z1, dur, color, arc) {
      const mesh = new THREE.Mesh(globGeo, new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(2.6), fog: false }));
      scene.add(mesh);
      lobs.push({ mesh, from: new THREE.Vector3(x0, y0, z0), to: new THREE.Vector3(x1, y1, z1), t: 0, dur, arc });
    },
    /** A red ring on the ground that closes in on where something is about to land. */
    warn(x, y, z, dur, radius) {
      const mesh = new THREE.Mesh(warnGeo, new THREE.MeshBasicMaterial({ color: new THREE.Color(2.4, 0.3, 0.3), transparent: true, opacity: 0.9, side: THREE.DoubleSide, fog: false, depthWrite: false }));
      mesh.rotation.x = -Math.PI / 2; mesh.position.set(x, y, z);
      scene.add(mesh);
      warns.push({ mesh, t: 0, dur, radius });
    },
    /** A red strip on the ground that brightens until something hits along it. */
    warnRect(x, y, z, yaw, len, width, dur) {
      const mesh = new THREE.Mesh(new THREE.PlaneGeometry(width, len), new THREE.MeshBasicMaterial({ color: new THREE.Color(2.2, 0.25, 0.25), transparent: true, opacity: 0.35, side: THREE.DoubleSide, fog: false, depthWrite: false }));
      mesh.rotation.set(-Math.PI / 2, 0, yaw + Math.PI); mesh.position.set(x + Math.sin(yaw) * len / 2, y, z + Math.cos(yaw) * len / 2);
      scene.add(mesh); warns.push({ mesh, t: 0, dur, rect: true });
    },
    /** A patch of ground that stays dangerous for a while: spores, lava. */
    zone(x, y, z, r, dur, color) {
      const mesh = new THREE.Mesh(new THREE.CircleGeometry(r, 24), new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(1.3), transparent: true, opacity: 0.4, fog: false, depthWrite: false }));
      mesh.rotation.x = -Math.PI / 2; mesh.position.set(x, y, z);
      scene.add(mesh); warns.push({ mesh, t: 0, dur, zone: true });
    },
    /** The scanner sweep: a thin ring racing out to the scanner's range. */
    pulse(x, y, z, range, color) {
      const mesh = new THREE.Mesh(new THREE.RingGeometry(0.96, 1, 64), new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(1.4), transparent: true, opacity: 0.8, side: THREE.DoubleSide, fog: false, depthWrite: false }));
      mesh.rotation.x = -Math.PI / 2; mesh.position.set(x, y, z);
      scene.add(mesh); warns.push({ mesh, t: 0, dur: 1.4, pulse: range });
    },
    update(dt) {
      for (let i = lobs.length - 1; i >= 0; i--) {
        const l = lobs[i];
        l.t += dt;
        if (l.t >= l.dur) { scene.remove(l.mesh); l.mesh.material.dispose(); lobs.splice(i, 1); continue; }
        const k = l.t / l.dur;
        l.mesh.position.copy(l.from).lerp(l.to, k); l.mesh.position.y += Math.sin(k * Math.PI) * l.arc;
        l.mesh.rotation.x += dt * 9; l.mesh.rotation.y += dt * 6;
        if (Math.random() < 0.5) api.puff(l.mesh.position.x, l.mesh.position.y, l.mesh.position.z, '#FF9A4A', 0.1);
      }
      for (let i = warns.length - 1; i >= 0; i--) {
        const w = warns[i];
        w.t += dt;
        if (w.t >= w.dur) { scene.remove(w.mesh); w.mesh.material.dispose(); warns.splice(i, 1); continue; }
        const k = w.t / w.dur;
        if (w.pulse) { w.mesh.scale.setScalar(2 + w.pulse * k); w.mesh.material.opacity = 0.8 * (1 - k); }
        else if (w.zone) w.mesh.material.opacity = 0.42 * Math.min(1, (1 - k) * 4) * (0.8 + 0.2 * Math.sin(w.t * 6));
        else if (w.rect) w.mesh.material.opacity = 0.25 + 0.45 * k + 0.15 * Math.sin(w.t * (8 + 14 * k));
        else { w.mesh.scale.setScalar(w.radius * (1.6 - 0.6 * k)); w.mesh.material.opacity = 0.5 + 0.4 * Math.sin(w.t * 18); }
      }
      for (let i = bolts.length - 1; i >= 0; i--) {
        const b = bolts[i];
        b.t += dt;
        if (b.t > 0.2) { scene.remove(b.mesh); b.mesh.material.dispose(); bolts.splice(i, 1); continue; }
        b.mesh.material.opacity = 1 - b.t / 0.2; b.mesh.scale.x = b.mesh.scale.z = 1 + b.t * 9;
      }
      let n = 0;
      for (let i = shards.length - 1; i >= 0; i--) {
        const s = shards[i];
        s.t += dt;
        if (s.t >= s.max) { shards.splice(i, 1); continue; }
        s.vy += GRAV * dt; s.x += s.vx * dt; s.y += s.vy * dt; s.z += s.vz * dt;
      }
      for (const s of shards) {
        const k = 1 - s.t / s.max;
        M.compose(P.set(s.x, s.y, s.z), Q.setFromEuler(E.set(s.rot + s.t * s.spin, s.t * s.spin * 0.7, 0)), S.setScalar(s.size * Math.min(1, k * 2.5)));
        shardMesh.setMatrixAt(n, M); shardMesh.setColorAt(n, s.color); n++;
      }
      shardMesh.count = n; shardMesh.instanceMatrix.needsUpdate = true; if (shardMesh.instanceColor) shardMesh.instanceColor.needsUpdate = true;
      n = 0;
      for (let i = puffs.length - 1; i >= 0; i--) { puffs[i].t += dt; if (puffs[i].t >= puffs[i].max) puffs.splice(i, 1); }
      for (const p of puffs) {
        const k = p.t / p.max, size = p.size * (0.5 + 1.4 * k) * (k > 0.6 ? 1 - (k - 0.6) / 0.4 : 1);
        M.compose(P.set(p.x, p.y + p.vy * p.t, p.z), Q.setFromEuler(E.set(p.rot, p.rot + p.t, 0)), S.setScalar(Math.max(0.001, size)));
        puffMesh.setMatrixAt(n, M); puffMesh.setColorAt(n, p.color); n++;
      }
      puffMesh.count = n; puffMesh.instanceMatrix.needsUpdate = true; if (puffMesh.instanceColor) puffMesh.instanceColor.needsUpdate = true;
      for (let i = rings.length - 1; i >= 0; i--) {
        const r = rings[i];
        r.t += dt;
        if (r.t >= r.max) { scene.remove(r.mesh); r.mesh.material.dispose(); rings.splice(i, 1); continue; }
        const k = Math.max(0, r.t / r.max);
        r.mesh.visible = r.t >= 0;
        r.mesh.position.copy(r.follow.position); r.mesh.position.y += r.y0 + (r.y1 - r.y0) * k;
        r.mesh.scale.setScalar(r.r0 + (r.r1 - r.r0) * k);
        r.mesh.rotation.z += dt * 5;
        r.mesh.material.opacity = Math.min(1, (1 - k) * 2.2);
      }
      if (beamT > 0) { beamT -= dt; beamMesh.material.opacity = Math.max(0, Math.min(0.55, beamT)); beamMesh.rotation.y += dt * 2; if (beamT <= 0) beamMesh.visible = false; }
    },
    count: () => shards.length + puffs.length + rings.length + bolts.length,
  };
  return api;
}
