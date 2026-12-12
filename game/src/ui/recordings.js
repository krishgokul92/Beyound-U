// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// Which recorded effect each event plays. Creatures, weapons, impacts, machines and footsteps are recorded;
// beeps, alarms and chimes are not listed here and keep the sounds the game makes itself (CUES in sound.js).

/** What is picked as a plant, and what is pulled out of Earth's scrap. Everything else harvested is rock, crystal or ice. */
const PLANTS = new Set(['oxy', 'food', 'water', 'lichen', 'snowberry', 'spore', 'gourd', 'dew', 'ventmoss', 'cinder', 'steam']);
const METAL = new Set(['aircell', 'seedtin', 'dewtrap', 'scrap']);
/** Each world's hunter has its own voice: the same recordings, deeper for the big ones and higher for the small. */
const VOICE = { ember: 1, frost: 0.8, verdant: 1.3, ash: 0.92, earth: 0.7 };

/**
 * One entry: name (the recording), vol (1), rate (1: speed and pitch), at (seconds to wait), min (the least it is
 * turned down by distance, for a warning that must be heard), plus (the generated sound plays too).
 */
const RECORDINGS = {
  harvest: (ev) => ({ name: PLANTS.has(ev.item) ? 'harvest_plant' : METAL.has(ev.item) ? 'harvest_metal' : 'harvest_rock', vol: ev.by === undefined ? 1 : 0.35 }),
  use: () => ({ name: 'use' }),
  hurt: (ev) => (ev.lava ? { name: 'splash', vol: 0.6 } : { name: 'hurt' }),
  land: (ev) => ev.hard && { name: 'hurt', vol: 0.5, rate: 0.8 },
  // fighting
  shot: (ev) => ({ name: 'shot', vol: ev.by === undefined ? 1 : 0.6 }),
  hit: (ev) => ({ name: 'hit', vol: ev.kill ? 1.2 : 0.9, rate: ev.kill ? 0.85 : 1 }),
  swing: (ev) => [{ name: 'swing' }, ev.parried && { name: 'harvest_metal', vol: 1.2, rate: 1.15, at: 0.05 }],   // a hit is its own event
  flare: () => ({ name: 'flare' }),
  // creatures
  spotted: (ev, kind) => ({ name: 'spotted', rate: VOICE[kind], min: 0.5 }),
  lunge: (ev, kind) => ({ name: 'lunge', rate: VOICE[kind] }),
  kill: (ev, kind) => (ev.colonist === undefined ? { name: 'kill', rate: VOICE[kind] } : { name: 'hurt', vol: 0.8, rate: 0.85 }),
  spit: () => ({ name: 'spit' }),
  splash: (ev) => (ev.kind === 'spit' || ev.kind === 'ember' ? { name: 'splash' } : { name: 'harvest_rock', vol: 1.1, rate: 0.7 }),
  emerge: (ev) => ({ name: ev.kind === 'scrapjaw' ? 'scrapjaw' : 'emerge', min: 0.5 }),
  burrow: () => ({ name: 'dig' }),
  dig: () => ({ name: 'dig', vol: 0.7, rate: 1.2 }),
  // wardens
  bosswake: () => ({ name: 'roar' }),
  enraged: () => ({ name: 'roar', vol: 0.9, rate: 1.15 }),
  bossdown: () => ({ name: 'roar', vol: 0.9, rate: 0.75, plus: true }),
  bossattack: () => ({ name: 'lunge', vol: 1.1, rate: 0.55, min: 0.4 }),
  hazardhit: () => ({ name: 'boom', vol: 0.6, rate: 1.25, min: 0.3 }),
  spines: () => ({ name: 'harvest_rock', vol: 1.2, rate: 0.55 }),
  // machines and big moments
  built: () => ({ name: 'built' }),
  drive: (ev) => ev.on && { name: 'drive' },
  firstnight: () => ({ name: 'howl' }),
  siegestart: () => ({ name: 'boom', at: 1.3 }),
  daily: (ev) => (ev.kind === 'meteor' || ev.kind === 'wreck') && { name: 'boom', rate: 0.8, at: 0.8 },
  // flights
  launch: (ev) => ({ name: 'rocket', rate: ev.landing ? 0.9 : 1 }),
  flaunch: () => ({ name: 'rocket', vol: 0.8 }),
  fjump: () => ({ name: 'jump' }),
  fworm: () => ({ name: 'jump', rate: 0.75 }),
  fexit: () => ({ name: 'boom', vol: 0.5, rate: 1.4 }),
  fhit: () => [{ name: 'boom', vol: 0.6, rate: 1.6 }, { name: 'harvest_metal', vol: 1.2, rate: 0.6 }],
  crash: () => [{ name: 'rocket', vol: 0.8, rate: 1.2 }, { name: 'boom', at: 3.2 }],
};

/** The recordings an event plays on a world of this kind, or an empty list if it keeps its generated sound. */
export function recordingsOf(ev, kind) {
  const pick = RECORDINGS[ev.type] ? RECORDINGS[ev.type](ev, kind) : null;
  return [pick].flat().filter(Boolean);
}
