// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// All the game's sound. Effects, music and ambience are made in the browser, so the game is never silent;
// any recorded file listed in /audio/manifest.json is played instead of its generated stand-in.
import { createMusic, createAmbience } from './music.js';
import { recordingsOf } from './recordings.js';
import { load, store } from './storage.js';
import { desktop } from './desktop.js';
import { kindOf, envOf, lavaAt, heartOf, LAVA_LEVEL } from '../sim/world.js';
import { isNight } from '../sim/sim.js';
const MUTE_KEY = 'beyound-u-mute', VOLUME_KEY = 'beyound-u-volume';
export const DEFAULT_VOLUME = { music: 0.55, ambience: 0.7, effects: 0.85 };

/** Something is after the player: a hunter on their heels, a raid on their base, a warden awake, or an army at the altar they are standing by. */
export function inDanger(state) {
  const p = state.player, b = state.boss, close = (c, r) => !!c && Math.hypot(c.x - p.x, c.z - p.z) < r;
  return p.dead <= 0 && (state.predators.some((c) => (c.state === 'chase' || c.state === 'attack' || c.state === 'spit') && close(c, 30))
    || state.raids.some((r) => r.to === 'player')
    || !!b && b.state !== 'dormant' && b.state !== 'dead'
    || state.attacks.some((a) => a.state === 'siege' && a.target === state.planet) && close(heartOf(state.seed), 60));
}

export function createSound() {
  let ctx = null, master = null, noise = null, meter = null, bus = {}, music = null, ambience = null;
  let muted = load(MUTE_KEY) === '1';
  let volume = { ...DEFAULT_VOLUME };
  try { volume = { ...volume, ...JSON.parse(load(VOLUME_KEY) || '{}') }; } catch { /* keep defaults */ }
  const files = { music: {}, amb: {}, sfx: {} }, buffers = {};
  fetch('./audio/manifest.json').then((r) => (r.ok && (r.headers.get('content-type') || '').includes('json') ? r.json() : null)).then((m) => { if (m) { Object.assign(files, m); loadEffects(); } }).catch(() => {});

  /** Browsers only allow sound after the player does something. What was already set going waits until then. */
  function start() { make(); if (ctx && ctx.state === 'suspended') ctx.resume(); }
  function make() {
    if (ctx) return;
    const AC = window.AudioContext || window.webkitAudioContext;
    if (!AC) return;
    ctx = new AC();
    master = ctx.createGain();
    master.gain.value = muted ? 0 : 1;
    const limiter = ctx.createDynamicsCompressor(); limiter.threshold.value = -10; limiter.ratio.value = 6;
    meter = ctx.createAnalyser(); meter.fftSize = 2048;
    master.connect(limiter).connect(meter); meter.connect(ctx.destination);
    for (const k of ['music', 'ambience', 'effects']) { bus[k] = ctx.createGain(); bus[k].gain.value = volume[k]; bus[k].connect(master); }
    noise = ctx.createBuffer(1, ctx.sampleRate, ctx.sampleRate);
    const data = noise.getChannelData(0);
    for (let i = 0; i < data.length; i++) data[i] = Math.random() * 2 - 1;
    music = createMusic(ctx, bus.music, files);
    ambience = createAmbience(ctx, bus.ambience, noise, files);
    loadEffects();
  }
  /** Fetch the recorded effects ahead of time, so each plays the moment it is needed. One that will not load keeps its generated sound. */
  function loadEffects() {
    if (!ctx) return;
    for (const url of Object.values(files.sfx).flat()) {
      if (url in buffers) continue;
      buffers[url] = null;                             // on its way
      fetch(url).then((r) => r.arrayBuffer()).then((b) => ctx.decodeAudioData(b)).then((buf) => { buffers[url] = buf; }).catch(() => {});
    }
  }
  for (const type of ['pointerdown', 'pointerup', 'keydown', 'touchstart', 'touchend']) addEventListener(type, start, { passive: true });      // a finger counts only once it is lifted
  if (desktop) start();                              // the Windows version's window has no such rule: the title theme plays at once

  /** One tone: from f0 to f1 Hz over `dur` seconds. */
  function tone(f0, f1, dur, vol = 0.3, type = 'sine', delay = 0) {
    if (!ctx || vol <= 0.004) return;
    vol = Math.min(0.9, vol * 1.6);
    const t = ctx.currentTime + delay, o = ctx.createOscillator(), g = ctx.createGain();
    o.type = type;
    o.frequency.setValueAtTime(f0, t);
    o.frequency.exponentialRampToValueAtTime(Math.max(20, f1), t + dur);
    g.gain.setValueAtTime(0.0001, t);
    g.gain.exponentialRampToValueAtTime(vol, t + 0.012);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    o.connect(g).connect(bus.effects);
    o.start(t); o.stop(t + dur + 0.02);
  }
  /** A burst of filtered noise: thuds, growls, dust. */
  function hiss(freq, dur, vol = 0.3, delay = 0, q = 1) {
    if (!ctx || vol <= 0.004) return;
    const t = ctx.currentTime + delay, src = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain();
    src.buffer = noise;
    f.type = 'bandpass'; f.frequency.value = freq; f.Q.value = q;
    g.gain.setValueAtTime(vol, t);
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur);
    src.connect(f).connect(g).connect(bus.effects);
    src.start(t, Math.random() * 0.5, dur + 0.05);
  }
  const chime = (notes, vol = 0.22, gap = 0.1, type = 'triangle') => notes.forEach((f, i) => tone(f, f, 0.32, vol * 1.6, type, i * gap));

  /** How loud something at (x, z) is for the player: full volume beside them, silent beyond 55 m. */
  const near = (state, ev) => (ev.x === undefined ? 1 : Math.max(0, 1 - Math.hypot(ev.x - state.player.x, ev.z - state.player.z) / 55));

  const CUES = {
    harvest: (v, ev) => { if (ev.item === 'crystal' || ev.item === 'stone') { hiss(2600, 0.12, 0.35 * v, 0, 3); tone(1400, 2200, 0.14, 0.14 * v, 'triangle', 0.03); } else tone(420, 880, 0.13, 0.22 * v); },
    use: () => tone(300, 620, 0.35, 0.16),
    crafted: () => chime([660, 880]),
    built: (v) => { hiss(140, 0.3, 0.5 * v, 0, 0.8); tone(110, 60, 0.3, 0.3 * v); },
    finished: (v) => chime([523, 659, 784], 0.22 * Math.max(v, 0.4)),
    shot: (v, ev) => { const k = ev.by === undefined ? 1 : 0.6; tone(1500, 240, 0.16, 0.2 * v * k, 'sawtooth'); hiss(3000, 0.08, 0.14 * v * k, 0, 2); },
    hurt: () => { tone(160, 70, 0.22, 0.4, 'square'); hiss(300, 0.2, 0.3); },
    kill: (v) => tone(300, 60, 0.5, 0.25 * v, 'sawtooth'),
    lunge: (v) => hiss(520, 0.28, 0.5 * v, 0, 4),
    spotted: (v) => { hiss(180, 0.6, 0.5 * Math.max(v, 0.5), 0, 5); tone(90, 70, 0.6, 0.2, 'sawtooth'); },
    death: () => { tone(330, 55, 1.4, 0.3, 'triangle'); },
    respawn: () => chime([392, 523], 0.16, 0.18),
    checkpoint: () => chime([784, 1047], 0.14, 0.16, 'sine'),
    objective: () => chime([880, 1175], 0.14, 0.09, 'sine'),
    role: () => chime([523, 659, 784, 1047], 0.2, 0.11),
    trade: () => chime([1568, 2093], 0.12, 0.06, 'sine'),
    gift: () => chime([659, 988], 0.14),
    alliance: () => chime([523, 784, 1047, 1319], 0.2, 0.13),
    war: () => { tone(196, 185, 0.6, 0.3, 'sawtooth'); tone(147, 139, 0.6, 0.3, 'sawtooth', 0.05); },
    raid: (v, ev) => { const k = ev.to === 'player' ? 1 : 0.35; for (let i = 0; i < 3; i++) tone(740, 740, 0.16, 0.26 * k, 'square', i * 0.26); },
    settled: () => chime([587, 740, 880], 0.18),
    spit: (v) => { hiss(900, 0.35, 0.4 * v, 0, 2); tone(500, 160, 0.35, 0.2 * v, 'sawtooth'); },
    emberfall: (v) => tone(1800, 400, 1.5, 0.06 * v, 'sine'),
    splash: (v) => { hiss(220, 0.4, 0.6 * v, 0, 0.8); tone(140, 50, 0.4, 0.3 * v); },
    emerge: (v, ev) => { if (ev.kind === 'scrapjaw') { tone(1100, 320, 0.4, 0.2 * Math.max(v, 0.5), 'square'); tone(640, 180, 0.5, 0.16 * Math.max(v, 0.5), 'sawtooth', 0.06); hiss(2600, 0.3, 0.3 * Math.max(v, 0.5), 0, 3); return; }   // steel unfolding
      hiss(1400, 0.5, 0.6 * Math.max(v, 0.5), 0, 0.8); tone(80, 220, 0.3, 0.3, 'sawtooth'); },
    burrow: (v) => hiss(700, 0.6, 0.35 * v, 0, 0.8),
    weather: (v, ev) => { if (ev.on) for (let i = 0; i < 2; i++) tone(520, 390, 0.5, 0.22, 'triangle', i * 0.5); else chime([523, 659], 0.14); },
    landed: () => chime([392, 494, 587, 784], 0.2, 0.16),
    // the flight between worlds
    flaunch: () => { hiss(90, 3, 0.5, 0, 0.5); tone(60, 120, 3, 0.25, 'sawtooth'); },
    fjump: () => { tone(80, 900, 1.2, 0.3, 'sawtooth'); hiss(2400, 1.4, 0.35, 0.1, 0.7); tone(1200, 60, 3.6, 0.18, 'sine', 1.2); },
    fexit: () => { hiss(300, 0.9, 0.8, 0, 0.5); tone(160, 40, 0.8, 0.4, 'triangle'); },
    fworm: () => { tone(55, 70, 6, 0.3, 'sawtooth'); tone(110, 92, 6, 0.18, 'square'); hiss(700, 6, 0.25, 0, 3); },
    fsalvage: () => chime([784, 1175], 0.18, 0.07, 'sine'),
    fhit: () => { hiss(180, 0.5, 1.0, 0, 0.6); tone(90, 30, 0.45, 0.5, 'square'); },
    launch: (v, ev) => { hiss(120, ev.landing ? 3.6 : 4, 0.9, 0, 0.6); hiss(60, ev.landing ? 3.6 : 4, 0.8, 0, 0.5); tone(ev.landing ? 140 : 70, ev.landing ? 60 : 160, 4, 0.35, 'sawtooth'); },
    spines: () => { hiss(300, 0.7, 0.5, 0, 2); tone(220, 90, 0.6, 0.25, 'sawtooth', 0.55); },
    power: (v, ev) => ({ ember: () => { tone(120, 60, 0.9, 0.45, 'sawtooth'); hiss(900, 0.8, 0.5, 0, 1.2); }, frost: () => { tone(1800, 600, 0.9, 0.18, 'sine'); hiss(4000, 0.6, 0.25, 0, 4); }, verdant: () => chime([523, 659, 784, 1047], 0.18, 0.08, 'sine'), ash: () => { tone(200, 1200, 0.5, 0.25, 'square'); tone(1200, 1200, 0.4, 0.1, 'sine', 0.5); } })[ev.kind](),
    attackannounced: () => { for (const d of [0, 0.5, 1.0]) { tone(330, 440, 0.35, 0.22, 'sawtooth', d); tone(220, 220, 0.4, 0.15, 'square', d + 0.05); } },
    attackwaiting: () => [0, 0.4].forEach((d) => tone(330, 440, 0.3, 0.18, 'sawtooth', d)),
    siegestart: () => { tone(70, 40, 2.2, 0.5, 'sawtooth', 1.3); hiss(200, 1.6, 0.6, 1.3, 1.5); },
    repelled: () => chime([392, 523, 659, 784, 1047], 0.22, 0.11, 'triangle'),
    planetlost: () => { tone(220, 110, 1.6, 0.35, 'sawtooth'); tone(165, 82, 1.8, 0.25, 'triangle', 0.2); },
    claimed: () => { for (const [i, f] of [392, 494, 587, 784].entries()) tone(f, f, 1.4, 0.12, 'sine', i * 0.1); },
    retaken: () => { for (const [i, f] of [392, 494, 587, 784, 988].entries()) tone(f, f, 1.6, 0.13, 'sine', i * 0.1); },
    factionclaim: () => { tone(196, 147, 1.2, 0.25, 'sawtooth'); },
    assaultdeclared: () => { for (const d of [0, 0.25]) tone(262, 392, 0.3, 0.2, 'square', d); },
    assaultopen: () => { tone(392, 523, 0.25, 0.22, 'square'); tone(523, 659, 0.35, 0.22, 'square', 0.25); },
    hit: (v, ev) => { tone(ev.kill ? 140 : 260, ev.kill ? 50 : 160, ev.kill ? 0.35 : 0.09, ev.kill ? 0.4 : 0.18, 'sine'); if (ev.kill) hiss(700, 0.25, 0.25, 0, 1); },
    swing: (v, ev) => { hiss(1800, 0.12, 0.22, 0, 1.4); if (ev.hit) { tone(ev.parried ? 1500 : 180, ev.parried ? 900 : 90, ev.parried ? 0.25 : 0.14, ev.parried ? 0.22 : 0.4, ev.parried ? 'triangle' : 'sine', 0.06); } },
    flare: () => { hiss(2600, 0.5, 0.35, 0, 0.6); tone(220, 180, 0.6, 0.08, 'sawtooth'); },
    scared: () => tone(520, 900, 0.18, 0.08, 'square'),
    pack: () => chime([523, 659, 784], 0.16, 0.08),
    crank: () => { for (let i = 0; i < 5; i++) tone(140 + i * 18, 120 + i * 18, 0.07, 0.16, 'square', i * 0.11); },
    lightout: () => { tone(320, 60, 0.9, 0.3, 'sawtooth'); hiss(400, 0.4, 0.3, 0, 2); },
    lighttest: () => { hiss(500, 0.5, 0.35, 0, 3); tone(150, 110, 0.5, 0.2, 'sawtooth'); },
    rest: () => chime([392, 330, 262], 0.25, 0.22, 'sine'),
    rested: (v, ev) => { if (!ev.early) chime([523, 659, 784, 1047], 0.2, 0.16, 'sine'); },
    daily: (v, ev) => (ev.kind === 'stranded' ? [0, 0.3, 0.6].forEach((d) => tone(990, 990, 0.18, 0.18, 'square', d)) : ev.kind === 'meteor' || ev.kind === 'wreck' ? (tone(90, 30, 2.6, 0.5, 'sawtooth', 0.8), hiss(160, 2.2, 0.7, 0.9, 2)) : chime([392, 494, 587, 784], 0.2, 0.14)),
    dailygone: () => tone(330, 220, 0.5, 0.14, 'triangle'),
    rescued: () => chime([392, 523, 659, 784, 1047], 0.2, 0.12, 'sine'),
    codex: () => { tone(1320, 1760, 0.12, 0.12, 'sine'); tone(1760, 1760, 0.2, 0.1, 'sine', 0.12); },
    collection: () => { for (const [i, f] of [523, 659, 784, 1047, 1319].entries()) tone(f, f, 1.6, 0.11, 'sine', i * 0.12); },
    scan: () => { tone(1200, 2400, 0.5, 0.16, 'sine'); tone(600, 1200, 0.9, 0.1, 'triangle', 0.1); },
    found: () => chime([988, 1319], 0.12, 0.08, 'sine'),
    loot: (v, ev) => ({ common: () => chime([660, 880], 0.16), rare: () => chime([660, 880, 1175], 0.2), epic: () => chime([523, 784, 1047, 1568], 0.22, 0.09), legendary: () => chime([523, 659, 784, 1047, 1319, 1568], 0.24, 0.08) }[ev.rarity])(),
    story: (v, ev) => (ev.step === 'leak' ? [0, 0.4, 0.8].forEach((d) => tone(880, 660, 0.3, 0.25, 'square', d)) : chime([392, 523, 659], 0.18, 0.15)),
    firstnight: () => { tone(110, 82, 2.2, 0.3, 'sawtooth'); hiss(300, 1.5, 0.3, 0.4, 3); },
    dawn1: () => chime([523, 659, 784, 1047], 0.2, 0.18, 'sine'),
    bosswake: () => { tone(70, 40, 2.4, 0.55, 'sawtooth'); hiss(160, 2.2, 0.8, 0, 2); tone(140, 90, 1.8, 0.3, 'square', 0.2); },
    hazard: () => tone(620, 620, 0.12, 0.14, 'square'),
    hazardhit: (v) => { hiss(90, 0.6, 0.9 * Math.max(v, 0.3), 0, 0.7); tone(90, 35, 0.5, 0.45 * Math.max(v, 0.3)); },
    bossattack: (v) => hiss(240, 0.6, 0.5 * Math.max(v, 0.4), 0, 3),
    enraged: () => { tone(90, 60, 1.4, 0.4, 'sawtooth'); hiss(220, 1.2, 0.5, 0, 3); },
    bossdown: () => { tone(160, 40, 2.6, 0.5, 'sawtooth'); chime([392, 523, 659, 784], 0.22, 0.25, 'sine'); },
    shard: () => { for (const f of [523, 659, 784, 988]) tone(f, f, 2.4, 0.12, 'sine'); tone(1568, 1568, 2.4, 0.06, 'triangle', 0.3); },
    ending: () => { for (const f of [262, 392, 523, 659]) tone(f, f, 4, 0.1, 'sine'); },
    earthwork: () => { tone(60, 120, 2.4, 0.35, 'sawtooth'); hiss(300, 2, 0.4, 0.2, 1.5); chime([262, 392], 0.5, 0.12, 'sine'); },
    earthstage: () => { tone(80, 40, 2.8, 0.4, 'sine'); for (const [i, f] of [392, 523, 659, 784].entries()) tone(f, f, 2.6, 0.1, 'sine', 0.3 + i * 0.18); },
    earthalive: () => { for (const [i, f] of [262, 330, 392, 523, 659, 784].entries()) tone(f, f, 4.5, 0.09, 'sine', i * 0.22); tone(110, 82, 3, 0.25, 'sawtooth', 1.6); },
    tribute: () => chime([784, 988], 0.14, 0.08, 'sine'),
    dig: (v) => hiss(700, 0.8, 0.25 * v, 0, 1.5),
    jump: () => hiss(900, 0.12, 0.2, 0, 1),
    land: (v, ev) => { if (ev.hard) { hiss(200, 0.25, 0.4, 0, 0.8); tone(100, 50, 0.2, 0.3); } },
    alert: () => { tone(880, 880, 0.12, 0.22, 'square'); tone(660, 660, 0.16, 0.22, 'square', 0.15); },
    trained: () => chime([392, 523, 659], 0.2, 0.09, 'square'),
    conquered: () => chime([392, 523, 659, 784, 1047], 0.24, 0.14),
    orders: () => tone(660, 990, 0.12, 0.14, 'square'),
    shield: () => { tone(200, 900, 0.7, 0.2, 'sine'); tone(300, 1350, 0.7, 0.1, 'sine', 0.05); },
    news: () => tone(980, 980, 0.06, 0.07),
    drive: (v, ev) => tone(ev.on ? 120 : 240, ev.on ? 240 : 120, 0.3, 0.2, 'sawtooth'),
  };

  /** Play a recorded effect if one is ready (several takes are picked at random). Returns false if there is none. */
  function recordedCue(name, vol, rate = 1, at = 0) {
    const ready = (files.sfx[name] || []).map((url) => buffers[url]).filter(Boolean);
    if (!ready.length) return false;
    const s = ctx.createBufferSource(), g = ctx.createGain();
    s.buffer = ready[Math.floor(Math.random() * ready.length)]; s.playbackRate.value = rate * (0.95 + Math.random() * 0.1); g.gain.value = vol;
    s.connect(g).connect(bus.effects); s.start(ctx.currentTime + at);
    return true;
  }
  let lastStep = 0, lastMood = '', away = false;        // away: on the title screen, where nothing of the world is heard
  function leave(on) { if (away !== on) { away = on; bus.ambience.gain.setTargetAtTime(on ? 0 : volume.ambience, ctx.currentTime, on ? 0.4 : 0.05); } }
  return {
    /** The title screen is up: its theme plays. Called for as long as it is. */
    title() { make(); if (ctx) { leave(true); music.title(); } },
    /** Let the music go, soon: the opening film brings its own. */
    hush() { if (ctx) music.stop(); },
    handle(ev, state) {
      const cue = CUES[ev.type];
      if (!ctx || !cue) return;
      // a bite names only who bites: it is as far away as they are
      const at = ev.type === 'lunge' ? state.predators.find((c) => c.id === ev.id) || ev : ev, v = near(state, at);
      let played = false;
      for (const r of recordingsOf(ev, kindOf(state.seed))) {
        const vol = Math.max(v, r.min || 0) * (r.vol ?? 1);
        if (vol > 0.02 && recordedCue(r.name, vol, r.rate, r.at)) played = !r.plus;
        else if (vol <= 0.02) return;                                   // too far away to hear
      }
      if (played) return;
      if (ev.by !== undefined && ev.type === 'harvest') return void tone(420, 700, 0.1, 0.08 * v);   // someone else's work, faintly
      cue(v, ev);
    },
    /** Footsteps and the rover's motor, driven by how the player is moving. */
    update(state) {
      if (!ctx) return;
      leave(false);
      const p = state.player, now = ctx.currentTime, kind = kindOf(state.seed);
      const hunted = inDanger(state);
      const night = isNight(state), storm = !!state.weather.storm && envOf(state.seed).hazard !== 'spores';
      let nearLava = 0;
      if (kind === 'ash') for (const [dx, dz] of [[0, 0], [6, 0], [-6, 0], [0, 6], [0, -6]]) if (lavaAt(state.seed, p.x + dx, p.z + dz)) nearLava += 0.2;
      const moodKey = kind + night + hunted;
      if (moodKey !== lastMood) { lastMood = moodKey; music.set({ kind, night, danger: hunted }); }
      ambience.set({ kind, night, storm, nearLava });
      music.update(); ambience.update();
      // footsteps: crunching snow, soft moss, gritty ash, dusty ground
      const STEP = { ember: [700, 1.2, 0.16], frost: [2400, 0.8, 0.2], verdant: [380, 1.5, 0.12], ash: [1300, 2.5, 0.18], earth: [1000, 1.8, 0.17] }[kind] || [700, 1.2, 0.16];
      if (p.thrusting && now - lastStep > 0.06) { lastStep = now; hiss(1400 + Math.random() * 400, 0.1, 0.18, 0, 0.9); }
      else if (p.driving && state.rover.speed > 1) { if (now - lastStep > 0.11) { lastStep = now; hiss(90 + state.rover.speed * 12, 0.12, 0.22, 0, 2); } }
      else if (p.speed > 0 && p.dead <= 0 && now - lastStep > (p.speed > 2 ? 0.3 : 0.52)) { lastStep = now; if (!recordedCue('step_' + kind, 0.5)) hiss(STEP[0] * (0.9 + Math.random() * 0.2), 0.09, STEP[2], 0, STEP[1]); }
    },
    /** Volume of one part of the sound, 0..1: music, ambience or effects. Saved for next time. */
    setVolume(part, v) { volume[part] = v; store(VOLUME_KEY, JSON.stringify(volume)); if (bus[part] && !(away && part === 'ambience')) bus[part].gain.setTargetAtTime(v, ctx.currentTime, 0.05); },
    get volume() { return { ...volume }; },
    toggle() { return this.setMuted(!muted); },
    setMuted(on) {
      muted = on;
      store(MUTE_KEY, muted ? '1' : '0');
      if (master) master.gain.value = muted ? 0 : 1;
      return muted;
    },
    get muted() { return muted; },
    get running() { return !!ctx && ctx.state === 'running'; },
    /** How loud the output is right now (0 = silent): for testing that sound really plays. */
    level() { if (!meter) return 0; const d = new Float32Array(meter.fftSize); meter.getFloatTimeDomainData(d); return Math.sqrt(d.reduce((a, v) => a + v * v, 0) / d.length); },
    state: () => (ctx ? ctx.state : 'not started'),
  };
}
