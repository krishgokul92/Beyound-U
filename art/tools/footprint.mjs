// Reads every GLB in a folder and prints how wide each model is near the ground:
// max = farthest vertex from the centre in plan; core = the radius that holds 85% of the vertices below 1.2 m.
import fs from 'node:fs';
import path from 'node:path';
const dir = process.argv[2];
const out = {};
for (const f of fs.readdirSync(dir).filter((f) => f.endsWith('.glb'))) {
  const buf = fs.readFileSync(path.join(dir, f));
  const jsonLen = buf.readUInt32LE(12), json = JSON.parse(buf.slice(20, 20 + jsonLen).toString());
  const binStart = 20 + jsonLen + 8;
  const nodeOf = new Map(); (json.nodes || []).forEach((n, i) => { if (n.mesh !== undefined) nodeOf.set(n.mesh, n); });
  const pts = [];
  (json.meshes || []).forEach((m, mi) => {
    const node = nodeOf.get(mi) || {}, t = node.translation || [0, 0, 0];
    for (const p of m.primitives) {
      const acc = json.accessors[p.attributes.POSITION], view = json.bufferViews[acc.bufferView];
      const off = binStart + (view.byteOffset || 0) + (acc.byteOffset || 0), stride = view.byteStride || 12;
      for (let i = 0; i < acc.count; i++) pts.push([buf.readFloatLE(off + i * stride) + t[0], buf.readFloatLE(off + i * stride + 4) + t[1], buf.readFloatLE(off + i * stride + 8) + t[2]]);
    }
  });
  const low = pts.filter((p) => p[1] < 1.2).map((p) => Math.hypot(p[0], p[2])).sort((a, b) => a - b);
  const all = pts.map((p) => Math.hypot(p[0], p[2]));
  out[f.replace('.glb', '')] = { max: +Math.max(...all).toFixed(2), core: +(low[Math.floor(low.length * 0.85)] || 0).toFixed(2), h: +Math.max(...pts.map((p) => p[1])).toFixed(2) };
}
console.log(JSON.stringify(out));
