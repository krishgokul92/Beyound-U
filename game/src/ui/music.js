// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// Music and planet ambience, made in the browser: no audio files needed.
// If a recorded track exists (listed in /audio/manifest.json), it is played instead of the generated one.

// Each planet has its own key, mode and pace. Notes are semitones above the root.
const STYLE = {
  ember: { root: 50, scale: [0, 2, 3, 5, 7, 9, 10], chords: [[0, 2, 4], [3, 5, 0], [4, 6, 1], [5, 0, 2]], bar: 8, pluck: 0.55, wave: 'triangle', bright: 1400 },   // D dorian: warm, open
  frost: { root: 52, scale: [0, 2, 4, 6, 7, 9, 11], chords: [[0, 2, 4], [1, 3, 5], [4, 6, 1], [3, 5, 0]], bar: 11, pluck: 0.35, wave: 'sine', bright: 2400 },       // E lydian: glassy, slow
  verdant: { root: 55, scale: [0, 2, 4, 7, 9], chords: [[0, 1, 2], [3, 4, 1], [2, 3, 0], [1, 2, 4]], bar: 6, pluck: 0.8, wave: 'triangle', bright: 1800 },          // G pentatonic: lively
  ash: { root: 45, scale: [0, 1, 3, 5, 7, 8, 10], chords: [[0, 2, 4], [1, 3, 5], [5, 0, 2], [6, 1, 3]], bar: 9, pluck: 0.4, wave: 'sawtooth', bright: 900 },       // A phrygian: dark, heavy
  earth: { root: 48, scale: [0, 2, 3, 5, 7, 8, 10], chords: [[0, 2, 4], [5, 0, 2], [3, 5, 0], [6, 1, 3]], bar: 10, pluck: 0.45, wave: 'triangle', bright: 1100 },  // C aeolian: home, and a long way gone
};
const CALM_AFTER = 5;                                // seconds the danger music goes on once nothing hunts you: a beast that loses you for a moment does not stop it
const hz = (midi) => 440 * 2 ** ((midi - 69) / 12);

export function createMusic(ctx, out, files) {
  // a soft hall: a decaying noise burst used as reverb
  const ir = ctx.createBuffer(2, ctx.sampleRate * 3, ctx.sampleRate);
  for (let c = 0; c < 2; c++) { const d = ir.getChannelData(c); for (let i = 0; i < d.length; i++) d[i] = (Math.random() * 2 - 1) * (1 - i / d.length) ** 2.5; }
  const hall = ctx.createConvolver(); hall.buffer = ir;
  const wet = ctx.createGain(); wet.gain.value = 1.3;
  const dry = ctx.createGain(); dry.gain.value = 1.9;
  const tone = ctx.createBiquadFilter(); tone.type = 'lowpass'; tone.frequency.value = 1400;
  const bus = ctx.createGain(); bus.gain.value = 1;
  bus.connect(tone); tone.connect(dry).connect(out); tone.connect(hall).connect(wet).connect(out);
  const echo = ctx.createDelay(1); echo.delayTime.value = 0.42;
  const fb = ctx.createGain(); fb.gain.value = 0.32;
  echo.connect(fb).connect(echo); echo.connect(bus);

  let style = STYLE.ember, mood = { kind: 'ember', night: false, danger: false }, nextBar = 0, nextNote = 0, bar = 0, nextBeat = 0;
  let recorded = null, recordedUrl = '', dangerTill = 0;
  const places = {}, ready = {};                                     // where each file was left, to go on from there; danger's file, decoded ahead of time
  const decode = async (url) => ready[url] || ctx.decodeAudioData(await (await fetch(url)).arrayBuffer());
  const failed = new Set();                                          // files that would not load: the generated music plays instead

  function voice(freq, t, dur, vol, type, attack, to = bus) {
    const o = ctx.createOscillator(), g = ctx.createGain();
    o.type = type; o.frequency.value = freq;
    g.gain.setValueAtTime(0.0001, t);
    g.gain.linearRampToValueAtTime(vol, t + attack);
    g.gain.setValueAtTime(vol, t + Math.max(attack, dur - attack));
    g.gain.exponentialRampToValueAtTime(0.0001, t + dur + attack);
    o.connect(g).connect(to);
    o.start(t); o.stop(t + dur + attack + 0.1);
  }
  const note = (degree, octave = 0) => { const n = style.scale.length, d = ((degree % n) + n) % n; return style.root + style.scale[d] + 12 * (octave + Math.floor(degree / n)); };

  function schedule() {
    const now = ctx.currentTime, slow = mood.night ? 1.35 : 1, danger = mood.danger;
    if (nextBar < now - 1) nextBar = nextNote = now;                   // the first time, or after a wait: go on from here, not through all that was missed
    while (nextBar < now + 0.3) {                                      // a chord: pad and bass
      const chord = style.chords[bar % style.chords.length], len = style.bar * slow * (danger ? 0.6 : 1);
      for (const d of chord) for (const detune of [-4, 4]) { const o = hz(note(d, 0)) * 2 ** (detune / 1200); voice(o, nextBar, len, 0.028, style.wave, len * 0.35); }
      voice(hz(note(chord[0], -1)), nextBar, len, danger ? 0.08 : 0.05, 'sine', 1.5);
      bar++; nextBar += len;
    }
    while (nextNote < now + 0.3) {                                     // a sparse melody that echoes
      const gap = (danger ? 0.28 : 0.6) * slow;
      if (Math.random() < style.pluck * (mood.night ? 0.5 : 1) * (danger ? 1.4 : 1)) {
        const chord = style.chords[(bar + style.chords.length - 1) % style.chords.length];
        const deg = Math.random() < 0.6 ? chord[Math.floor(Math.random() * 3)] : Math.floor(Math.random() * style.scale.length);
        const f = hz(note(deg, Math.random() < 0.3 ? 2 : 1)), t = nextNote;
        voice(f, t, 0.05, 0.06, 'sine', 0.005, echo); voice(f * 2, t, 0.03, 0.02, 'triangle', 0.005, echo);
      }
      nextNote += gap * (1 + Math.floor(Math.random() * 3));
    }
    heartbeat(danger);
  }

  function heartbeat(on) {                                             // danger: a low heartbeat drum
    const now = ctx.currentTime;
    if (!on || nextBeat < now - 1) nextBeat = now;
    if (!on) return;
    while (nextBeat < now + 0.3) {
      const o = ctx.createOscillator(), g = ctx.createGain();
      o.frequency.setValueAtTime(95, nextBeat); o.frequency.exponentialRampToValueAtTime(42, nextBeat + 0.18);
      g.gain.setValueAtTime(0.22, nextBeat); g.gain.exponentialRampToValueAtTime(0.0001, nextBeat + 0.3);
      o.connect(g).connect(out); o.start(nextBeat); o.stop(nextBeat + 0.32);
      nextBeat += 0.45;
    }
  }

  /**
   * By file, so worlds that share a track keep it playing. whole: from its first note, else it rises from where it was last left.
   * wait: how long before it begins, fade: how fast the one before goes.
   */
  async function playFile(url, { whole = false, wait = 0, fade = 1.2 } = {}) {
    if (recordedUrl === url) return;
    recordedUrl = url;
    const after = ctx.currentTime + wait;
    if (recorded) {
      const old = recorded; recorded = null;
      places[old.url] = Math.max(0, ctx.currentTime - old.from) % old.src.buffer.duration;
      old.gain.gain.cancelScheduledValues(ctx.currentTime); old.gain.gain.setTargetAtTime(0, ctx.currentTime, fade); setTimeout(() => old.src.stop(), 5000 + fade * 2000);
    }
    if (!url) return;
    try {
      const buf = await decode(url);
      if (recordedUrl !== url) return;
      const src = ctx.createBufferSource(), gain = ctx.createGain(), at = Math.max(after, ctx.currentTime), place = whole ? 0 : places[url] || 0;
      src.buffer = buf; src.loop = true; gain.gain.value = whole ? 0.9 : 0; if (!whole) gain.gain.setTargetAtTime(0.9, at, 1.5);
      src.connect(gain).connect(out); src.start(at, place);
      recorded = { src, gain, url, from: at - place };
    } catch { failed.add(url); recordedUrl = ''; }
  }

  return {
    title() { const url = files.music.title; bus.gain.value = 0; playFile(url && !failed.has(url) ? url : '', { whole: true, wait: recorded ? 2 : 0.3 }); },
    stop() { playFile('', { fade: 0.25 }); bus.gain.value = 0; },
    set(next) {
      if (next.kind !== mood.kind) { style = STYLE[next.kind] || STYLE.ember; bar = 0; }
      mood = next;
      tone.frequency.setTargetAtTime(style.bright * (mood.night ? 0.55 : 1) * (mood.danger ? 1.3 : 1), ctx.currentTime, 2);
    },
    update() {
      // danger, else night or day; a world without that track plays the calmer one it has, and danger keeps its heartbeat over it
      const now = ctx.currentTime, calm = `${mood.kind}_${mood.night ? 'night' : 'day'}`, alarm = files.music[`${mood.kind}_danger`];
      if (alarm && !(alarm in ready)) { ready[alarm] = null; decode(alarm).then((b) => { ready[alarm] = b; }).catch(() => {}); }      // it must strike at once, so it is kept ready
      if (mood.danger) dangerTill = now + CALM_AFTER;
      const danger = now < dangerTill, key = danger ? `${mood.kind}_danger` : calm;
      const file = [key, calm, `${mood.kind}_day`].find((k) => files.music[k] && !failed.has(files.music[k]));
      if (file) {
        const url = files.music[file];
        playFile(url, url === alarm ? { whole: true, fade: 0.35 } : recordedUrl && recordedUrl === alarm ? { fade: 2 } : {});
        bus.gain.value = 0; heartbeat(mood.danger && file !== key);
      } else { if (recordedUrl) playFile(''); bus.gain.value = 1; schedule(); }
    },
  };
}

/** The sound of the place: wind, insects, rumbling ground. Louder in storms, quieter at night. */
export function createAmbience(ctx, out, noise, files) {
  const src = ctx.createBufferSource(); src.buffer = noise; src.loop = true;
  const band = ctx.createBiquadFilter(); band.type = 'bandpass'; band.frequency.value = 500; band.Q.value = 0.7;
  const wind = ctx.createGain(); wind.gain.value = 0;
  const lfo = ctx.createOscillator(), depth = ctx.createGain(); lfo.frequency.value = 0.09; depth.gain.value = 0;
  lfo.connect(depth).connect(wind.gain); lfo.start();
  src.connect(band).connect(wind).connect(out); src.start();
  const rumbleF = ctx.createBiquadFilter(); rumbleF.type = 'lowpass'; rumbleF.frequency.value = 90;
  const rumble = ctx.createGain(); rumble.gain.value = 0;
  src.connect(rumbleF).connect(rumble).connect(out);
  let mood = { kind: 'ember', night: false, storm: false, nearLava: 0 }, nextCritter = 0;
  let recorded = null, recordedKey = '';

  const chirp = (t, f0, f1, dur, vol) => { const o = ctx.createOscillator(), g = ctx.createGain(); o.frequency.setValueAtTime(f0, t); o.frequency.exponentialRampToValueAtTime(f1, t + dur);
    g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol, t + 0.01); g.gain.exponentialRampToValueAtTime(0.0001, t + dur); o.connect(g).connect(out); o.start(t); o.stop(t + dur + 0.02); };
  const crackle = (t, vol) => { const s = ctx.createBufferSource(), f = ctx.createBiquadFilter(), g = ctx.createGain(); s.buffer = noise; f.type = 'highpass'; f.frequency.value = 2500;
    g.gain.setValueAtTime(vol, t); g.gain.exponentialRampToValueAtTime(0.0001, t + 0.05); s.connect(f).connect(g).connect(out); s.start(t, Math.random() * 0.5, 0.06); };

  async function playFile(key) {
    if (recordedKey === key) return;
    recordedKey = key;
    if (recorded) { const old = recorded; old.gain.gain.setTargetAtTime(0, ctx.currentTime, 1); setTimeout(() => old.src.stop(), 4000); recorded = null; }
    if (!key) return;
    try {
      const buf = await ctx.decodeAudioData(await (await fetch(files.amb[key])).arrayBuffer());
      if (recordedKey !== key) return;
      const s = ctx.createBufferSource(), g = ctx.createGain(); s.buffer = buf; s.loop = true; g.gain.value = 0; g.gain.setTargetAtTime(0.8, ctx.currentTime, 1.5);
      s.connect(g).connect(out); s.start(); recorded = { src: s, gain: g };
    } catch { recordedKey = ''; }
  }

  return {
    set(next) { mood = next; },
    update() {
      const t = ctx.currentTime, k = mood.kind, night = mood.night ? 0.6 : 1, storm = mood.storm;
      const file = files.amb[k] ? k : '';
      playFile(file);
      const synth = file ? 0.35 : 1;                                  // with a recording, the generated wind only adds storms and lava
      // wind: every planet has some; frost has the most, and a blizzard howls
      const windLevel = ({ ember: 0.16, frost: 0.26, verdant: 0.08, ash: 0.12, earth: 0.2 }[k] ?? 0.14) * night * (storm && (k === 'frost' || k === 'earth') ? 3.2 : 1) * synth + (storm && (k === 'frost' || k === 'earth') && file ? 0.15 : 0);
      wind.gain.setTargetAtTime(windLevel, t, 1.5); depth.gain.setTargetAtTime(windLevel * 0.6, t, 1.5);
      band.frequency.setTargetAtTime(k === 'frost' ? (storm ? 900 : 650) : k === 'ash' ? 300 : k === 'earth' ? (storm ? 700 : 420) : 480, t, 2);
      rumble.gain.setTargetAtTime(k === 'ash' ? (0.35 + 0.9 * mood.nearLava + (storm ? 0.6 : 0)) * synth : 0, t, 1);
      if (file || t < nextCritter) return;
      // little life: insects on verdant, crackling rock on ash, ice ticking on frost, distant calls on ember
      if (k === 'verdant') { const n = mood.night ? 3 : 1; for (let i = 0; i < n; i++) { const f = 3200 + Math.random() * 2600; for (let j = 0; j < 3; j++) chirp(t + i * 0.3 + j * 0.06, f, f * 1.05, 0.04, 0.03); } nextCritter = t + 0.6 + Math.random() * (mood.night ? 1 : 3); }
      else if (k === 'ash') { for (let i = 0; i < 4; i++) crackle(t + Math.random() * 0.8, 0.05 + 0.15 * mood.nearLava); nextCritter = t + 0.8 + Math.random() * 1.5; }
      else if (k === 'frost') { chirp(t, 5200 + Math.random() * 1500, 4000, 0.03, 0.02); nextCritter = t + 2 + Math.random() * 5; }
      else if (k === 'earth') { for (let i = 0; i < 3; i++) crackle(t + Math.random() * 0.6, 0.03); nextCritter = t + 4 + Math.random() * 6; }   // grit and loose metal in the wind
      else { const f = 160 + Math.random() * 60; chirp(t, f, f * 0.7, 1.1, 0.035 * night); nextCritter = t + 9 + Math.random() * 14; }
    },
  };
}
