// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// Earth, at Sol: the dying home world. The Earth Engine, set down in the old city's plaza, brings it back in four stages,
// each run by one power (so you must hold that power's world to start it) and paid for with Earth's scrap and glass and a
// material from that power's world. Each stage changes Earth for good: warmth, then water, then life, then energy and air.
// When Earth breathes again every faction not in a pact with you comes for it at once: the final siege, announced two
// game days ahead. Hold the Engine and you rule Earth. Game rules only: no drawing.
import { kindOf, heartOf, EARTH, SEA_LEVEL, heightAt, POD } from './world.js';
import { DAY_LENGTH, canPay, spend, ITEMS } from './sim.js';
import { hasPower, POWERS } from './powers.js';
import { launchFinal, ownerOf, FACTIONS, SIEGE } from './factions.js';

export { EARTH };
/** The four stages, in order. time: real seconds the Engine works (it carries on while you are away or the game is closed). */
export const STAGES = [
  { key: 'warmth', power: 'ember', name: 'Warmth', cost: { scrap: 10, crystal: 6 }, time: 480,
    text: 'Heat from the ember shard: the ground thaws and the killing cold of the nights is gone.' },
  { key: 'water', power: 'frost', name: 'Water', cost: { scrap: 10, seaglass: 6, cryo: 6 }, time: 540,
    text: 'Rain, for the first time in years: the dry seas and riverbeds fill, and you can drink from them.' },
  { key: 'life', power: 'verdant', name: 'Life', cost: { seaglass: 8, resin: 6, heartwood: 4 }, time: 600,
    text: 'Seeds wake in the old vaults: grass over the dust, young trees in the plaza, and everything regrows twice as fast.' },
  { key: 'air', power: 'ash', name: 'Energy and air', cost: { scrap: 14, seaglass: 8, obsidian: 6 }, time: 660,
    text: 'The Engine runs at full power: the dust storms die out and the air is good to breathe again.' },
];
/** What Earth is like after n stages: temperature [base, swing], how fast your air, water and food go, and what it has. */
export const CLIMATE = [
  { temp: [-6, 9], drain: { o2: 1.5, water: 1.4, food: 1.1 }, storms: true },                               // dead: freezing nights, thin air, dry
  { temp: [15, 7], drain: { o2: 1.5, water: 1.4, food: 1.1 }, storms: true },                               // warm
  { temp: [16, 6], drain: { o2: 1.4, water: 0.8, food: 1.0 }, storms: true, seas: true },                   // rain: seas and rivers
  { temp: [17, 6], drain: { o2: 1.25, water: 0.8, food: 0.8 }, storms: true, seas: true, life: true },      // green
  { temp: [18, 6], drain: { o2: 0.55, water: 0.8, food: 0.8 }, storms: false, seas: true, life: true, air: true },   // it breathes
];
/** The dead world's nights kill: below this, without warmth (a shelter, the rover, a thermal suit or the power of Heat) you freeze. */
export const FREEZE = { below: -9, damage: 0.6 };
/** The final siege: the factions land this many game days after Earth breathes, a little apart. Ruling Earth pays this a day. */
export const FINAL = { days: 2, gap: 20, tribute: 80, safe: 7200 };
/** The Engine plaza: how close you must be to work the Engine. */
export const ENGINE = { reach: 3.6 };
/** Where the Engine stands beside your pod, from the day it is built until it goes to Earth with you. */
export const ENGINE_AT_POD = { x: POD.x - 7, z: POD.z + 4, radius: 1.9 };
export const engineAtPod = (s) => s.planet === 0 && s.story.ending === 'engine' && !(s.earth && s.earth.landed);

export const newEarth = () => ({ stage: 0, work: null, landed: false, alive: false, siege: false, ruled: false, peace: false, tributeAt: 0 });
export const onEarth = (s) => kindOf(s.seed) === 'earth';
export const engineBuilt = (s) => s.story.ending === 'engine';
/** Earth's climate now, or null on any other world. */
export const climate = (s) => (onEarth(s) && s.earth ? CLIMATE[s.earth.stage] : null);
/** Is this spot under the refilled sea? */
export const wetAt = (s, x, z) => !!climate(s)?.seas && heightAt(s.seed, x, z) < SEA_LEVEL;
/** The stage the Engine can run next, or null when all four are done. */
export const nextStage = (s) => (s.earth && s.earth.stage < STAGES.length ? STAGES[s.earth.stage] : null);

export const costText = (cost) => Object.entries(cost).map(([k, n]) => `${n} ${ITEMS[k] ? ITEMS[k].name.toLowerCase() : k}`).join(', ');
/** Why the next stage cannot be started right now (null when it can). Spending comes from your pack and this world's storage. */
export function stageProblem(s) {
  const e = s.earth, st = nextStage(s);
  if (!st) return 'Earth breathes: the Engine has done its work';
  if (e.work) return 'The Engine is already working';
  if (!hasPower(s, st.power)) { const pl = s.planets.find((k) => k.kind === st.power); return `Needs the power of ${POWERS[st.power].name}: hold ${pl ? pl.name : 'its world'}`; }
  if (!canPay(s, st.cost, true)) return 'Needs ' + costText(st.cost);
  return null;
}
/** Start the next stage at the Engine. */
export function startStage(s) {
  if (stageProblem(s) || !onEarth(s)) return false;
  const st = nextStage(s);
  spend(s, st.cost, true);
  s.earth.work = { stage: s.earth.stage, doneAt: s.clock + st.time, time: st.time };
  s.events.push({ type: 'earthwork', stage: s.earth.stage, name: st.name, doneAt: s.earth.work.doneAt });
  return true;
}
export const stageLeft = (s) => (s.earth && s.earth.work ? Math.max(0, s.earth.work.doneAt - s.clock) : 0);

/** Earth breathes: it is yours, and everyone comes for it. Factions in a pact with you stay away; if all do, it is yours in peace. */
function breathe(s) {
  const e = s.earth;
  e.alive = true;
  s.control[EARTH] = { owner: 'you', since: s.time, safeUntil: 0 };
  if (s.weather && onEarth(s) && s.weather.storm) { s.weather.storm = false; s.events.push({ type: 'weather', kind: 'dust', on: false }); }
  const coming = launchFinal(s, EARTH, FINAL.days * DAY_LENGTH, FINAL.gap);
  s.events.push({ type: 'earthalive', coming: coming.map((a) => ({ faction: a.by, name: FACTIONS[a.by].name, strength: a.strength, arrivesAt: a.arrivesAt })) });
  if (coming.length) e.siege = true; else rule(s, true);
}
/** You rule Earth: the end of the story, and the start of holding it. */
function rule(s, peace = false) {
  const e = s.earth;
  Object.assign(e, { siege: false, ruled: true, peace, tributeAt: s.time + DAY_LENGTH });
  s.control[EARTH] = { owner: 'you', since: s.time, safeUntil: s.played + FINAL.safe };
  s.role = { name: 'Ruler of Earth', level: Math.max(6, s.role.level) };
  s.stats.ruledAt = s.time;
  s.events.push({ type: 'ending', what: 'earth', peace });
}

/** Each tick, wherever you are: the Engine's work finishes on the real clock, the final siege is decided, a ruler is paid. */
export function updateEarth(s) {
  const e = s.earth;
  if (!e) return;
  if (e.work && s.clock >= e.work.doneAt) {
    e.stage = e.work.stage + 1; e.work = null;
    s.events.push({ type: 'earthstage', stage: e.stage, name: STAGES[e.stage - 1].name, here: onEarth(s) });
    if (e.stage === STAGES.length) breathe(s);
  }
  if (e.siege && !s.attacks.some((a) => a.final && a.state !== 'done')) {                  // every army that came has been dealt with
    if (ownerOf(s, EARTH) === 'you') rule(s);
    else e.siege = false;                                                                   // they took it: take it back with an assault
  }
  if (e.alive && !e.ruled && !e.siege && ownerOf(s, EARTH) === 'you') rule(s);            // taken back after losing the final siege
  if (e.ruled && ownerOf(s, EARTH) === 'you' && s.time >= e.tributeAt) {                   // Earth's people pay their ruler
    e.tributeAt = s.time + DAY_LENGTH; s.credits += FINAL.tribute;
    s.events.push({ type: 'tribute', credits: FINAL.tribute });
  }
}

/** The Engine plaza on Earth, where the final siege is fought. */
export const enginePlaza = (s) => (onEarth(s) ? heartOf(s.seed) : null);
export { SIEGE };
