// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// The title screen, alive: the title picture drawn by a shader that moves what would move. Smoke rolls off the burning pod
// and passes behind the lettering, the fires flicker and light what is near them, embers and spores drift, clouds slide,
// stars twinkle, the river glitters, mist crosses the valley, crystals pulse, plants sway, the astronaut breathes, and the
// view leans a little with the mouse. Nothing is recorded, so there is no point where it starts over.
// The layers in public/title/ are made by art/logo/title_layers.py; places below are pixels of the 1536 x 1024 picture.
const W = 1536, H = 1024, DIR = './title/', ZOOM = 1.03, EMBERS = 110, SPORES = 46, DRIFT = 16;

const VERT = `attribute vec2 at; uniform vec4 view; varying vec2 px;
void main() { gl_Position = vec4(at, 0., 1.); px = view.xy + vec2(at.x, -at.y) * view.zw; }`;

const FRAG = `precision highp float;
varying vec2 px; uniform sampler2D back, logo, masks, near, grain; uniform float t, born, soft; uniform vec2 look; uniform vec4 streak;
const vec2 SIZE = vec2(1536., 1024.);
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
/* smooth noise from a small picture of random dots (worked out by hash() it can tear where its squares meet) */
float noise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3. - 2. * f); return texture2D(grain, (i + f + .5) / 256.).r; }
float fbm(vec2 p) { float v = 0., a = .5; for (int i = 0; i < 4; i++) { v += a * noise(p); p = p * 2.03 + vec2(17.1, 9.2); a *= .5; } return v; }
vec3 scene(vec2 p) { return texture2D(back, clamp(p / SIZE, .001, .999)).rgb; }
vec3 upper(vec2 p) { vec2 u = clamp(p / SIZE, .002, .998); return texture2D(masks, vec2(u.x, u.y * .5)).rgb; }
vec3 lower(vec2 p) { vec2 u = clamp(p / SIZE, .002, .998); return texture2D(masks, vec2(u.x, u.y * .5 + .5)).rgb; }
/* The picture carried along a way, for ever: two copies, each starting over while the other is seen. Places start over at different moments, so it never pulses. */
vec3 carried(vec2 p, vec2 way, float every, float seed) {
  float a = fract(t / every + noise(p * .011 + seed) * 1.3), b = fract(a + .5);
  return mix(scene(p - way * (a - .5)), scene(p - way * (b - .5)), abs(a * 2. - 1.));
}
void main() {
  vec2 p = px;
  float deep = lower(p).r;
  p += look * (deep - .28) * vec2(15., 8.);                                   // near things shift more than far ones
  vec3 low = lower(p), fore = texture2D(near, clamp(p / SIZE, .002, .998)).rgb;
  float bend = low.g, gust = .6 + .4 * noise(vec2(t * .35, p.x * .004));
  p.x += bend * gust * (sin(t * 1.15 + p.x * .011 + p.y * .006) * 8. + sin(t * 2.7 + p.y * .03) * 2.);      // plants in the wind
  p.y += bend * sin(t * .9 + p.x * .013) * 2.5;
  float man = fore.b, up = clamp((800. - p.y) / 350., 0., 1.);
  p.y += man * up * sin(t * 1.45) * 1.5; p.x += man * up * up * sin(t * .52) * 1.2;                        // breathing, and the weight going from foot to foot
  p.x += fore.g * sin(p.y * 1.1 + t * 2.6) * 2.4;                                                          // the river
  vec3 top = upper(p); float smoke = top.r, fire = top.g, cloud = top.b;
  vec3 col = scene(p);

  // smoke: up off the pod and away to the left, and a long trail to the right, rolling as it goes
  float flick = .55 + .45 * noise(vec2(t * 6.5, 3.)) + .25 * (noise(vec2(t * 15., 8.)) - .5);
  float rolls = 0.;
  if (smoke > .01) {
    float trail = smoothstep(190., 330., p.x);
    vec2 way = normalize(mix(vec2(-.42, -1.), vec2(1., -.26), trail));
    vec2 swirl = vec2(noise(p * .013 + vec2(0., t * .22)), noise(p * .013 + vec2(40., -t * .19))) - .5;
    vec3 a = carried(p + swirl * 26. * smoke, (way + swirl * .7) * 62. * smoke, 6.5, 1.);
    vec2 q = p * .0105, left = q - vec2(-.39, -.92) * t * .17, right = q - vec2(.97, -.25) * t * .17;       // each stream slides as a whole, so it never shears
    vec2 fold = 1.6 * vec2(fbm(q * .9 + vec2(3.1, -t * .05)), fbm(q * .9 + vec2(t * .04, 7.7)));
    rolls = mix(trail < .99 ? fbm(left + fold) : 0., trail > .01 ? fbm(right + fold) : 0., trail);
    float lit = exp(-distance(p, vec2(205., 520.)) / 150.);
    a *= mix(1., .48 + 1.05 * rolls, smoke * .85);
    a += vec3(1., .42, .1) * lit * rolls * .34 * flick * smoke;                // lit from below by the fire
    col = mix(col, a, smoothstep(0., .25, smoke));
  }
  if (cloud > .01) col = mix(col, carried(p, vec2(46., -2.) * cloud, 22., 5.), smoothstep(0., .3, cloud));
  if (fire > .01) {
    vec2 j = vec2(noise(vec2(p.y * .06 + t * 3.2, p.x * .04)) - .5, 0.) * 13.;
    vec3 f = carried(p + j * fire, vec2(0., -30.) * fire, .85, 9.);
    float tongue = fbm(vec2(p.x * .052, p.y * .03 + t * 2.3) + j * .05);
    f = f * (.72 + .55 * flick) + vec3(1., .5, .12) * smoothstep(.42, .85, tongue) * .85 * fire;
    col = mix(col, f, smoothstep(0., .35, fire));
  }
  // the fires light what is round them
  float warm = clamp(col.r - col.b * .6, 0., 1.);
  col *= 1. + (flick - .6) * (1. - fire) * (.62 * exp(-distance(p, vec2(215., 560.)) / 170.) + .30 * exp(-distance(p, vec2(400., 700.)) / 190.) * warm);

  // the sky: more stars, all of them twinkling, and the sun breathing low over the hills
  float light = dot(col, vec3(.3, .59, .11)), sky = (1. - fore.r) * smoothstep(470., 330., p.y) * (1. - smoke);
  if (sky > .05) {                                                              // the picture's own stars: the small points brighter than what is round them
    vec3 round = (scene(p + vec2(3.5, 0.)) + scene(p - vec2(3.5, 0.)) + scene(p + vec2(0., 3.5)) + scene(p - vec2(0., 3.5))) * .25;
    col = mix(col, round, smoothstep(.06, .2, light - dot(round, vec3(.3, .59, .11))) * sky * (.5 + .5 * sin(t * (1.2 + hash(floor(p / 24.)) * 1.6) + hash(floor(p / 24.) + 4.) * 40.)) * .85);
  }
  vec2 cell = floor(p / 38.), inside = fract(p / 38.) - .5, spot = vec2(hash(cell), hash(cell + 7.7)) - .5;
  float lone = step(.62, hash(cell + 3.3)), blink = .35 + .65 * pow(.5 + .5 * sin(t * (1. + 2.2 * hash(cell + 1.9)) + hash(cell + 5.) * 44.), 2.);
  col += vec3(.85, .9, 1.) * lone * blink * sky * smoothstep(.055, .0, length(inside - spot * .8)) * smoothstep(.3, .08, light) * (.35 + .65 * hash(cell + 9.));
  float sun = distance(p * vec2(1., 1.25), vec2(926., 736.)), angle = atan(p.y - 589., p.x - 926.);
  float rays = noise(vec2(angle * 7., t * .12)) * noise(vec2(angle * 15. + 4., -t * .09));
  col += vec3(1., .46, .12) * (1. - fore.r) * (exp(-sun / 120.) * (.10 + .07 * sin(t * .7)) + exp(-sun / 330.) * rays * .34);

  // the valley: light on the water, and mist going through it, behind all that is near
  col += vec3(1., .72, .3) * fore.g * pow(noise(vec2(p.x * .16 + t * .5, p.y * .9 - t * 1.3)), 7.) * 1.5;
  float valley = smoothstep(600., 700., p.y) * smoothstep(900., 770., p.y) * (1. - fore.r);
  float mist = fbm(vec2(p.x * .0046 - t * .03, p.y * .013 + t * .006) + fbm(p * .006 + t * .02));
  col = mix(col, vec3(.66, .38, .33), valley * smoothstep(.36, .8, mist) * .52);
  float hollow = smoothstep(820., 900., p.y) * smoothstep(900., 1080., p.x) * smoothstep(1536., 1380., p.x);
  col += vec3(.05, .3, .3) * hollow * smoothstep(.4, .85, fbm(vec2(p.x * .007 + t * .035, p.y * .012 - t * .02))) * .7;

  // crystals, mushrooms and bulbs: each pulses in its own time, with a gleam passing through
  float mood = noise(p * .0062 + 2.) * 14.;
  col *= 1. + low.b * (.34 * sin(t * 1.25 + mood) + .42 * pow(.5 + .5 * sin((p.x * .8 + p.y) * .022 - t * 1.5), 10.));
  col += col * low.b * .10;

  // now and then something crosses the sky
  if (streak.w > 0.) { vec2 d = p - streak.xy, along = normalize(vec2(1., .34)); float s = -dot(d, along), n = abs(dot(d, vec2(-along.y, along.x)));
    col += vec3(1., .92, .8) * sky * streak.w * (smoothstep(150., 0., s) * step(0., s) * exp(-n * n / 1.6) + exp(-dot(d, d) / 9.) * 1.4); }

  // the logo and the lettering, over the sky and the smoke
  vec2 lp = px - look * vec2(5., 3.), lu = (lp - vec2(280., 8.)) / vec2(1010., 392.);
  if (lu.x > 0. && lu.x < 1. && lu.y > 0. && lu.y < 1.) {
    vec3 add = texture2D(logo, vec2(lu.x, clamp(lu.y, .003, .997) * .5)).rgb; float solid = texture2D(logo, vec2(lu.x, clamp(lu.y, .003, .997) * .5 + .5)).r;
    float edge = smoothstep(0., .02, lu.x) * smoothstep(1., .98, lu.x) * smoothstep(1., .96, lu.y);
    float words = smoothstep(280., 290., lp.y), r = distance(lp, vec2(766.5, 152.5));
    float show = mix(smoothstep(.2, 1.7, born), smoothstep(0., .7, born - .9 - (lp.x - 300.) / 1000. * 1.1), words);       // the emblem comes first, then the letters one after another
    float fresh = show * (1. - show) * 4.;
    float gleam = exp(-pow((lp.x - lp.y * .5 - (mod(t, 9.) * 420. - 500.)) / 34., 2.));
    float hot = smoothstep(.35, .75, add.r - add.b), cold = smoothstep(.15, .4, min(add.g, add.b) - add.r);
    add *= 1. + fresh * 1.1 + gleam * mix(.35, .9, words) + (1. - solid) * .22 * sin(t * 1.1);
    if (r < 66.) add *= 1. + hot * (.45 * sin(t * 1.9 - r * .06) + .2 * (noise(lp * .05 + t) - .5));                   // the cracks in the Earth
    else if (words < .5) add *= 1. + cold * .9 * pow(.5 + .5 * sin(r * .16 + t * 4.5), 6.) + .14 * sin(t * 1.3 + atan(lp.y - 152., lp.x - 766.));      // power running from the shards into it
    float veil = smoke * smoothstep(.45, .8, rolls) * .38;                                                                // thicker smoke goes in front
    col = mix(col, col * (1. - solid) + add, show * edge * (1. - veil));
    float th = t * .85; vec2 e = vec2(cos(th) * 88., sin(th) * 21.), c = vec2(e.x * .97 + e.y * .24, -e.x * .24 + e.y * .97) + vec2(1143., 347.);
    vec2 dc = lp - c; col += vec3(.35, 1., .85) * show * edge * (exp(-dot(dc, dc) / 26.) * 1.3 + exp(-dot(dc, dc) / 260.) * .3) * (sin(th) < 0. ? 1. - solid : 1.);      // a light going round the ring
  }
  col *= mix(.0, 1., smoothstep(0., 1.1, born));
  col += (hash(gl_FragCoord.xy + fract(t)) - .5) / 255. * soft;
  gl_FragColor = vec4(col, 1.);
}`;

const DOT_VERT = `attribute vec4 seed; attribute float kind; uniform vec4 view; uniform float t, scale, born; uniform vec2 look; varying vec4 tint;
float wave(float a, float b) { return sin(t * a + b * 6.283); }
void main() {
  vec2 p; float size, life, fade;
  if (kind < .5) {                                              // an ember off the pod: up, then along the smoke's trail
    life = fract(t * (.07 + .09 * seed.y) + seed.x);
    float right = step(.3, seed.z);
    p = vec2(170. + seed.w * 80., 545.) + mix(vec2(-150. * life, -470. * life), vec2((260. + 560. * seed.w) * pow(life, 1.35), -(180. + 250. * seed.y) * pow(life, .72)), right);
    p += vec2(wave(1.7 + seed.y, seed.x), wave(1.3 + seed.x, seed.z)) * (6. + 22. * life);
    size = 1.6 + 2.6 * seed.y * seed.y; fade = smoothstep(0., .08, life) * smoothstep(1., .55, life) * (.55 + .45 * wave(9. + 6. * seed.y, seed.w));
    tint = vec4(mix(vec3(1., .78, .35), vec3(1., .34, .08), life), 1.) * fade;
  } else if (kind < 1.5) {                                      // a spore near the mushrooms
    life = fract(t * (.025 + .03 * seed.y) + seed.x);
    p = vec2(1110. + 426. * seed.z, 960. - 120. * seed.w - 430. * life) + vec2(wave(.5 + .4 * seed.y, seed.x) * 34., wave(.4, seed.w) * 12.);
    size = 1.8 + 2.4 * seed.y; fade = smoothstep(0., .15, life) * smoothstep(1., .6, life) * (.5 + .4 * wave(1.6 + seed.x, seed.z));
    tint = vec4(.3, 1., .88, 1.) * fade;
  } else {                                                      // a spark close to the eye, out of focus
    life = fract(t * (.035 + .03 * seed.y) + seed.x);
    p = vec2(-120. + 1780. * life, 980. - 620. * seed.z * life - 260. * seed.w) + vec2(wave(.7, seed.y) * 40., wave(.9, seed.x) * 50.);
    size = 9. + 15. * seed.y; fade = smoothstep(0., .1, life) * smoothstep(1., .8, life) * (.16 + .06 * wave(2.3, seed.w));
    tint = vec4(1., .48, .14, 1.) * fade;
  }
  p -= look * (kind > 1.5 ? 34. : 9.);
  tint *= smoothstep(.4, 1.6, born);
  vec2 at = (p - view.xy) / view.zw; gl_Position = vec4(at.x, -at.y, 0., 1.); gl_PointSize = max(1.5, size * scale * 2.);
}`;
const DOT_FRAG = `precision mediump float; varying vec4 tint;
void main() { float d = length(gl_PointCoord - .5) * 2.; float a = smoothstep(1., .0, d); gl_FragColor = vec4(tint.rgb * a * a * 1.3, 0.); }`;

const picture = (name) => new Promise((yes, no) => { const i = new Image(); i.onload = () => yes(i); i.onerror = () => no(new Error('missing ' + name)); i.src = DIR + name; });
/** The layers, fetched while the game loads, so the title screen opens on them. */
const layers = Promise.all(['back.webp', 'logo.webp', 'masks.webp', 'near.webp'].map(picture));
layers.catch(() => {});                                // told to whoever asks for them below

/** Draw the title screen on this canvas until dispose(). low: fewer pixels and half the frames. Throws where it cannot be drawn: the still picture is shown then. */
export async function createTitleScene(canvas, { low = false } = {}) {
  const images = await layers;
  const gl = canvas.getContext('webgl2', { alpha: false, antialias: false, powerPreference: 'low-power' }) || canvas.getContext('webgl', { alpha: false, antialias: false });
  if (!gl) throw new Error('no WebGL');
  const program = (vert, frag) => {
    const p = gl.createProgram();
    for (const [type, text] of [[gl.VERTEX_SHADER, vert], [gl.FRAGMENT_SHADER, frag]]) { const s = gl.createShader(type); gl.shaderSource(s, text); gl.compileShader(s); gl.attachShader(p, s); if (!gl.getShaderParameter(s, gl.COMPILE_STATUS) && !gl.isContextLost()) throw new Error(gl.getShaderInfoLog(s)); }
    gl.linkProgram(p); if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw new Error(gl.getProgramInfoLog(p) || 'link');
    const at = {}; return { p, u: (name) => (at[name] ??= gl.getUniformLocation(p, name)), a: (name) => gl.getAttribLocation(p, name) };
  };
  const paint = program(VERT, FRAG), dots = program(DOT_VERT, DOT_FRAG);
  const buffer = (data) => { const b = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, b); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW); return b; };
  const quad = buffer([-1, -1, 3, -1, -1, 3]);
  let n = 7; const rand = () => (n = (n * 16807) % 2147483647) / 2147483647;
  const count = EMBERS + SPORES + DRIFT, cloud = buffer(Array.from({ length: count }, (_, i) => [rand(), rand(), rand(), rand(), i < EMBERS ? 0 : i < EMBERS + SPORES ? 1 : 2]).flat());
  images.forEach((image, i) => {
    gl.activeTexture(gl.TEXTURE0 + i); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, image);
    for (const k of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T]) gl.texParameteri(gl.TEXTURE_2D, k, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
  });
  gl.activeTexture(gl.TEXTURE4); gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
  gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, 256, 256, 0, gl.RGBA, gl.UNSIGNED_BYTE, Uint8Array.from({ length: 256 * 256 * 4 }, () => rand() * 256));
  for (const k of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER]) gl.texParameteri(gl.TEXTURE_2D, k, gl.LINEAR);
  gl.useProgram(paint.p); ['back', 'logo', 'masks', 'near', 'grain'].forEach((name, i) => gl.uniform1i(paint.u(name), i));
  gl.blendFunc(gl.ONE, gl.ONE);

  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;       // asked for less motion: one finished frame, drawn again only when the window changes
  const aim = { x: 0, y: 0 }, look = { x: 0, y: 0 };
  const lean = (e) => { aim.x = (e.clientX / innerWidth) * 2 - 1; aim.y = (e.clientY / innerHeight) * 2 - 1; };
  addEventListener('pointermove', lean, { passive: true });
  let frame = 0, time = 40, born = 0, last = 0, owed = 0, gone = false, pace = 16, crisp = low ? 0.8 : Math.min(devicePixelRatio || 1, 1.5), star = { at: time + 6, x: 0, y: 0, until: 0 }, drawn = '';

  function draw(dt) {
    // the same place as the still picture (style.css): as wide as the screen or as tall, from the top; on a narrow screen as large as lets the whole title show
    const w = innerWidth, h = innerHeight, tall = w / h <= 1.1 ? Math.max((w * 2) / 3, Math.min(w, h * 0.62)) : Math.max(h, (w * 2) / 3), shown = Math.min(h, tall), s = (tall / H) * ZOOM;
    const cw = Math.max(2, Math.round(w * crisp)), ch = Math.max(2, Math.round(shown * crisp));
    if (canvas.width !== cw || canvas.height !== ch) { canvas.width = cw; canvas.height = ch; canvas.style.height = shown + 'px'; }
    const cx = W / 2, cy = 380 - 380 / ZOOM + shown / 2 / s, view = [cx, cy, w / 2 / s, shown / 2 / s];         // the middle of what is seen, and half its size, in the picture's pixels
    const ease = 1 - Math.exp(-dt * 2.2), sway = [Math.sin(time * 0.13) * 0.45, Math.sin(time * 0.17 + 1) * 0.35];
    look.x += (aim.x * 0.75 + sway[0] - look.x) * ease; look.y += (aim.y * 0.6 + sway[1] - look.y) * ease;
    if (time > star.at) { star = { at: time + 9 + Math.random() * 9, x: 120 + Math.random() * 800, y: 30 + Math.random() * 110, from: time }; }
    const age = star.from === undefined ? 9 : time - star.from;
    gl.viewport(0, 0, cw, ch);
    gl.useProgram(paint.p); gl.disable(gl.BLEND);
    gl.bindBuffer(gl.ARRAY_BUFFER, quad); const a = paint.a('at'); gl.enableVertexAttribArray(a); gl.vertexAttribPointer(a, 2, gl.FLOAT, false, 0, 0);
    gl.uniform4f(paint.u('view'), ...view); gl.uniform1f(paint.u('t'), time); gl.uniform1f(paint.u('born'), born); gl.uniform1f(paint.u('soft'), 1.5); gl.uniform2f(paint.u('look'), look.x, look.y);
    gl.uniform4f(paint.u('streak'), star.x + age * 620, star.y + age * 211, 0, age < 0.9 ? Math.sin((age / 0.9) * Math.PI) : 0);
    gl.drawArrays(gl.TRIANGLES, 0, 3); gl.disableVertexAttribArray(a);
    gl.useProgram(dots.p); gl.enable(gl.BLEND);
    gl.bindBuffer(gl.ARRAY_BUFFER, cloud); const sa = dots.a('seed'), ka = dots.a('kind');
    gl.enableVertexAttribArray(sa); gl.vertexAttribPointer(sa, 4, gl.FLOAT, false, 20, 0); gl.enableVertexAttribArray(ka); gl.vertexAttribPointer(ka, 1, gl.FLOAT, false, 20, 16);
    gl.uniform4f(dots.u('view'), ...view); gl.uniform1f(dots.u('t'), time); gl.uniform1f(dots.u('born'), born); gl.uniform1f(dots.u('scale'), s * crisp); gl.uniform2f(dots.u('look'), look.x, look.y);
    gl.drawArrays(gl.POINTS, 0, count); gl.disableVertexAttribArray(sa); gl.disableVertexAttribArray(ka);
  }
  function tick(now) {
    if (gone) return; frame = requestAnimationFrame(tick);
    const dt = last ? Math.min(0.1, (now - last) / 1000) : 0.016; last = now; owed += dt;
    if (still) { born = 9; const size = innerWidth + 'x' + innerHeight; if (size !== drawn) { drawn = size; draw(0); } return; }
    if (low && owed < 0.031) return;
    time += owed; born += owed; draw(owed);
    pace += (owed * 1000 - pace) * 0.04; owed = 0;
    if (born > 4 && pace > 27 && !low && crisp > 0.6) { crisp = Math.max(0.6, crisp * 0.8); pace = 16; born = Math.max(born, 4); }       // a slow machine: fewer pixels rather than fewer frames
  }
  draw(0); frame = requestAnimationFrame(tick);
  return {
    /** For checks: how long it has run, and to set it. */
    get time() { return time; }, at(v, b = 9) { time = v; born = b; draw(0.016); }, get crisp() { return crisp; },
    dispose() { gone = true; cancelAnimationFrame(frame); removeEventListener('pointermove', lean); gl.getExtension('WEBGL_lose_context')?.loseContext(); },
  };
}
