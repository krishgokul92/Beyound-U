// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// Light graphics have no real shadows. A soft dark spot on the ground under everyone who moves keeps them from seeming to
// float, for one draw call: an oval as wide and long as the body, turned with it and lying on the slope.
import * as THREE from 'three';
const MAX = 96, REACH = 70;

/** heightAt(x, z): the ground. add(root, gltf scene): give this one a spot. update(x, z, day): place them, day 0..1. */
export function createSpots(scene, heightAt) {
  const c = document.createElement('canvas'); c.width = c.height = 64;
  const g = c.getContext('2d'), grd = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  grd.addColorStop(0, '#fff'); grd.addColorStop(0.4, '#eee'); grd.addColorStop(0.7, '#777'); grd.addColorStop(1, '#000');
  g.fillStyle = grd; g.fillRect(0, 0, 64, 64);
  const mat = new THREE.MeshBasicMaterial({ color: 0x1a0c12, alphaMap: new THREE.CanvasTexture(c), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -6 });
  const mesh = new THREE.InstancedMesh(new THREE.PlaneGeometry(2, 2).rotateX(-Math.PI / 2), mat, MAX);
  mesh.frustumCulled = false; mesh.count = 0; mesh.renderOrder = 1;
  scene.add(mesh);
  const all = [], sizes = new Map(), box = new THREE.Box3(), M = new THREE.Matrix4(), P = new THREE.Vector3(), S = new THREE.Vector3(), N = new THREE.Vector3(), UP = new THREE.Vector3(0, 1, 0), lean = new THREE.Quaternion(), turn = new THREE.Quaternion();
  return {
    add(root, model) {
      if (!sizes.has(model)) { model.updateMatrixWorld(true); box.setFromObject(model); sizes.set(model, [Math.max(0.35, (box.max.x - box.min.x) / 2), Math.max(0.35, (box.max.z - box.min.z) / 2), (box.max.x + box.min.x) / 2, (box.max.z + box.min.z) / 2]); }
      all.push([root, sizes.get(model)]);
    },
    update(x, z, day) {
      let n = 0;
      for (const [root, [w, l, ox, oz]] of all) {
        if (!root.visible || n >= MAX) continue;
        const p = root.position, k = root.scale.x; if ((p.x - x) ** 2 + (p.z - z) ** 2 > REACH * REACH) continue;
        const a = root.rotation.y, sn = Math.sin(a), cs = Math.cos(a), px = p.x + (ox * cs + oz * sn) * k, pz = p.z + (oz * cs - ox * sn) * k, d = Math.min(w, l) * k;
        const y = heightAt(px, pz), up = Math.max(0, p.y - y), s = k * 1.5 * Math.max(0.35, 1 - up / 9);          // smaller under someone in the air
        const west = heightAt(px - d, pz), east = heightAt(px + d, pz), north = heightAt(px, pz - d), south = heightAt(px, pz + d);
        N.set(west - east, 2 * d, north - south).normalize();
        mesh.setMatrixAt(n++, M.compose(P.set(px, Math.max(y, (west + east) / 2, (north + south) / 2) + 0.05, pz), lean.setFromUnitVectors(UP, N).multiply(turn.setFromAxisAngle(UP, a)), S.set(w * s, 1, l * s)));
      }
      mesh.count = n; mesh.instanceMatrix.needsUpdate = true;
      mat.opacity = 0.45 + 0.3 * day;
    },
  };
}
