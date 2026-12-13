// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// What the star map and the flight share: one renderer on its own canvas over the game, glowing sprites, star fields,
// and the worlds themselves as low-poly globes in their own ground colours.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { PALETTES } from './palette.js';
import { rng, fbm } from '../sim/noise.js';

const C = (hex) => new THREE.Color(hex);

/** The renderer for space, made once and kept. `render(scene, camera)` draws with bloom unless the game runs on low; both end in the same tone mapping pass, so both have the same colours. */
let shared = null;
export function spaceRenderer(canvas, low) {
  if (shared) return shared;
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(devicePixelRatio, low ? 1 : 1.75));
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
  let composer = null, pass = null, bloom = null, size = [0, 0];
  const resize = (camera) => {
    const w = canvas.clientWidth || innerWidth, h = canvas.clientHeight || innerHeight;
    if (camera) { camera.aspect = w / h; camera.updateProjectionMatrix(); }
    if (w === size[0] && h === size[1]) return;
    size = [w, h]; renderer.setSize(w, h, false);
    if (composer) { composer.setSize(w, h); bloom?.setSize(w, h); }
  };
  shared = {
    renderer,
    render(scene, camera) {
      resize(camera);
      if (!composer) {
        composer = new EffectComposer(renderer); pass = new RenderPass(scene, camera); composer.addPass(pass);
        if (!low) { bloom = new UnrealBloomPass(new THREE.Vector2(size[0], size[1]), 0.6, 0.45, 0.7); composer.addPass(bloom); }
        composer.addPass(new OutputPass());
        composer.setSize(size[0], size[1]);
      }
      pass.scene = scene; pass.camera = camera;
      composer.render();
    },
  };
  return shared;
}

/** A soft round glow, white, for sprites and points; tinted by the material. */
let glowTex = null;
export function glowTexture() {
  if (glowTex) return glowTex;
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const g = c.getContext('2d'), grd = g.createRadialGradient(64, 64, 0, 64, 64, 64);
  grd.addColorStop(0, 'rgba(255,255,255,1)'); grd.addColorStop(0.18, 'rgba(255,255,255,.75)'); grd.addColorStop(0.45, 'rgba(255,255,255,.18)'); grd.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = grd; g.fillRect(0, 0, 128, 128);
  glowTex = new THREE.CanvasTexture(c); glowTex.colorSpace = THREE.SRGBColorSpace;
  return glowTex;
}
/** A thin ring, white, for markers round a world. */
let ringTex = null;
export function ringTexture() {
  if (ringTex) return ringTex;
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const g = c.getContext('2d'); g.strokeStyle = '#fff'; g.lineWidth = 6; g.beginPath(); g.arc(64, 64, 56, 0, Math.PI * 2); g.stroke();
  ringTex = new THREE.CanvasTexture(c); ringTex.colorSpace = THREE.SRGBColorSpace;
  return ringTex;
}
/** A spiral, for the mouth of a wormhole. */
let swirlTex = null;
export function swirlTexture() {
  if (swirlTex) return swirlTex;
  const c = document.createElement('canvas'); c.width = c.height = 256;
  const g = c.getContext('2d'), grd = g.createRadialGradient(128, 128, 0, 128, 128, 128);
  grd.addColorStop(0, 'rgba(255,255,255,1)'); grd.addColorStop(0.25, 'rgba(210,150,255,.8)'); grd.addColorStop(1, 'rgba(120,60,255,0)');
  g.fillStyle = grd; g.fillRect(0, 0, 256, 256);
  g.globalCompositeOperation = 'lighter'; g.lineCap = 'round';
  for (let arm = 0; arm < 5; arm++) {
    g.beginPath();
    for (let t = 0; t < 1; t += 0.01) { const a = arm * Math.PI * 2 / 5 + t * 5.5, r = 8 + t * 118; g.lineTo(128 + Math.cos(a) * r, 128 + Math.sin(a) * r); }
    g.strokeStyle = 'rgba(190,140,255,.55)'; g.lineWidth = 7; g.stroke();
  }
  swirlTex = new THREE.CanvasTexture(c); swirlTex.colorSpace = THREE.SRGBColorSpace;
  return swirlTex;
}
export const sprite = (hex, size, opacity = 1, tex = glowTexture()) => {
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, color: C(hex), transparent: true, opacity, depthWrite: false, blending: THREE.AdditiveBlending }));
  s.scale.set(size, size, 1);
  return s;
};

/** Points that keep their size on screen, soft and round, added together: stars, dust, the galaxy. */
export function pointCloud(positions, colors, sizes, scale = 300, maxSize = 64) {
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('color', new THREE.Float32BufferAttribute(colors, 3));
  geo.setAttribute('size', new THREE.Float32BufferAttribute(sizes, 1));
  const mat = new THREE.ShaderMaterial({
    uniforms: { scale: { value: scale * Math.min(devicePixelRatio, 1.75) }, fade: { value: 1 }, maxSize: { value: maxSize * Math.min(devicePixelRatio, 1.75) } },
    vertexShader: `attribute float size; varying vec3 vColor; uniform float scale; uniform float maxSize;
      void main() { vColor = color; vec4 mv = modelViewMatrix * vec4(position, 1.0); gl_PointSize = clamp(size * scale / -mv.z, 1.0, maxSize); gl_Position = projectionMatrix * mv; }`,
    fragmentShader: `varying vec3 vColor; uniform float fade;
      void main() { float d = length(gl_PointCoord - 0.5); float a = smoothstep(0.5, 0.0, d); gl_FragColor = vec4(vColor * a * fade, a * fade); }`,
    vertexColors: true, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
  });
  return new THREE.Points(geo, mat);
}

/** The far stars on a shell round everything: a backdrop that never gets closer. */
export function starShell(count, radius, seed = 7) {
  const r = rng(seed), pos = [], col = [], size = [], c = new THREE.Color();
  const tints = ['#ffffff', '#cfe0ff', '#ffe6c4', '#ffd0d0', '#d8ccff'];
  for (let i = 0; i < count; i++) {
    const u = r() * 2 - 1, a = r() * Math.PI * 2, s = Math.sqrt(1 - u * u);
    pos.push(Math.cos(a) * s * radius, u * radius, Math.sin(a) * s * radius);
    c.set(tints[Math.floor(r() * tints.length)]).multiplyScalar(0.35 + r() * 0.65); col.push(c.r, c.g, c.b);
    size.push(r() < 0.04 ? 7 + r() * 5 : 2 + r() * 3.2);
  }
  const pts = pointCloud(pos, col, size, radius * 0.9);
  pts.frustumCulled = false;
  return pts;
}

/**
 * A world as seen from space: a bumpy low-poly globe in its own ground and mountain colours, with ice caps on the frost
 * world, lava on the ash world, and a thin glow of air round it. Earth is a dead brown and grey world until it is revived.
 */
export function makeWorld(kind, radius, seed = 1, detail = 3) {
  const P = PALETTES[kind] || EARTH;
  const geo = new THREE.IcosahedronGeometry(radius, detail), pos = geo.attributes.position, v = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {                       // the same point always moves the same way, so faces stay joined
    v.fromBufferAttribute(pos, i).normalize();
    const h = (fbm(v.x * 2.2 + seed % 97, v.y * 2.2 + v.z * 1.7, seed, 4) - 0.5) * 2.6;     // about -1 to 1
    v.multiplyScalar(radius * (1 + h * 0.06));
    pos.setXYZ(i, v.x, v.y, v.z);
  }
  const col = [], c = new THREE.Color(), lava = C('#ff5a1f'), ice = C('#f4fbff'), water = C('#2a5f9e');
  for (let i = 0; i < pos.count; i += 3) {
    const cx = (pos.getX(i) + pos.getX(i + 1) + pos.getX(i + 2)) / 3, cy = (pos.getY(i) + pos.getY(i + 1) + pos.getY(i + 2)) / 3, cz = (pos.getZ(i) + pos.getZ(i + 1) + pos.getZ(i + 2)) / 3;
    const h = Math.hypot(cx, cy, cz) / radius - 1, lat = Math.abs(cy) / radius, n = 0.5 + (fbm(cx * 3 / radius + 11, cz * 3 / radius - cy / radius, seed + 5, 3) - 0.5) * 2.4;
    if (h > 0.022) c.set(n > 0.5 ? P.mtn : P.mtnDk);
    else if (h < -0.018) c.set(P.groundDk);
    else c.set(n > 0.55 ? P.groundLt : P.ground);
    if (kind === 'frost' && (lat > 0.62 || h > 0.03 || n > 0.75)) c.copy(ice);
    if (kind === 'ash' && h < -0.02 && n > 0.58) c.copy(lava);
    if (kind === 'verdant' && h < -0.026) c.copy(C('#2f7fa0'));
    if (kind === 'earth' && h < -0.022) c.copy(water).lerp(C('#4a4038'), 0.75);              // the seas are mostly gone
    if (kind === 'earthAlive' && h < -0.012) c.copy(water);                                    // brought back: blue seas again
    if (kind === 'earthAlive' && lat > 0.8) c.copy(ice);
    c.offsetHSL(0, 0, (n - 0.5) * 0.06);
    for (let k = 0; k < 3; k++) col.push(c.r, c.g, c.b);
  }
  geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
  geo.computeVertexNormals();
  const globe = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, roughness: 0.9, metalness: 0,
    emissive: kind === 'ash' ? C('#ff4a10') : C('#000000'), emissiveIntensity: 0 }));
  if (kind === 'ash') {                                       // the lava glows: an emissive copy of only its faces
    const hot = [], hp = [];
    for (let i = 0; i < col.length; i += 9) if (col[i] > 0.9 && col[i + 1] < 0.5) for (let k = 0; k < 9; k++) hp.push(pos.array[i + k] * 1.002);
    if (hp.length) { const hg = new THREE.BufferGeometry(); hg.setAttribute('position', new THREE.Float32BufferAttribute(hp, 3)); hot.push(new THREE.Mesh(hg, new THREE.MeshBasicMaterial({ color: C('#ff6a20') }))); globe.add(...hot); }
  }
  const group = new THREE.Group();
  group.add(globe);
  const air = new THREE.Mesh(new THREE.SphereGeometry(radius * 1.12, 32, 20), new THREE.ShaderMaterial({
    uniforms: { color: { value: C(P.horizon) } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.BackSide,
    vertexShader: 'varying vec3 vN; varying vec3 vV; void main() { vec4 mv = modelViewMatrix * vec4(position, 1.0); vN = normalize(normalMatrix * normal); vV = normalize(-mv.xyz); gl_Position = projectionMatrix * mv; }',
    fragmentShader: 'uniform vec3 color; varying vec3 vN; varying vec3 vV; void main() { float f = pow(max(0.0, 1.0 - abs(dot(vN, vV))), 1.6); gl_FragColor = vec4(color * f * 0.9, f); }',
  }));
  group.add(air);
  group.userData = { globe, air, radius, kind };
  return group;
}
/** Earth, dying: dust browns, grey seas, a thin sick haze. */
export const EARTH = { ground: '#7a6450', groundLt: '#94785c', groundDk: '#5e4c3e', mtn: '#6b6058', mtnDk: '#4a423e', horizon: '#a08a70' };
