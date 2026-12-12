// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// The Silent Signal: the crash-landing opening, places to discover and what is in them, the scanner,
// gear that changes how you move, the guardian of each planet, and the ending. Game rules only: no drawing.
import { rng } from './noise.js';
import { heightAt, lavaAt, envOf, kindOf, sites, altarPillars, SITE_TYPES, REGION_HALF, PLAY_RADIUS, POD } from './world.js';
import { ITEMS, HUNTERS, DAY_LENGTH, isNight, dayPhase, hurt, held, spend, itemsFor, nodeReady, sheltered, roll, pickUpPack, nearBuilding, BUILDINGS, ready, callRover, callProblem } from './sim.js';
import { dropTargets, catalogue, checkLogs, PERKS } from './events.js';
import { claim, ownerOf } from './factions.js';
import { hasPower } from './powers.js';
import { onEarth, nextStage, stageProblem, startStage, ENGINE } from './earth.js';

// ---------------------------------------------------------------- the story
/** Steps of the opening and the main quest, in order. */
export const STEPS = ['crash', 'leak', 'beacon', 'prepare', 'signal', 'assemble', 'done'];
export const atLeast = (s, step) => STEPS.indexOf(s.story.step) >= STEPS.indexOf(step);
export const newStory = () => ({ step: 'crash', fragments: [], lore: [], night1: 'waiting', ending: null, t: 0, opening: true, light: 1, n1t: 0 });
/** The pod's floodlight on the first night: it dims over `drain` seconds; a crank (hold E for `time`) puts back `crank`. */
export const LIGHT = { drain: 45, crank: 0.4, time: 1.6, low: 0.65 };
/** A save from before the story: it joins the main quest without replaying the crash. */
export const lateStory = () => ({ ...newStory(), step: 'prepare', night1: 'done', opening: false });

// Logs found in wrecks, outposts and ruins. They tell what happened here, one piece at a time.
export const LORE = [
  ['Halcyon, day 1', 'Four worlds round one small star. Captain Ilse Varn: "We start on the warm one. Earth is behind us now."'],
  ['Halcyon, day 9', 'The surveyors found pillars on every world. Older than anything we know. Someone was here first.'],
  ['Halcyon, day 23', 'A crystal shard at the heart of each altar. Engineer Osei says each one holds a power: heat, water, life, energy.'],
  ['Halcyon, day 31', 'The creatures guarding the altars are not animals. They are wardens. They grow wherever a shard lies.'],
  ['Halcyon, day 40', 'Osei ran the numbers twice: with all four shards together, a dead world could be made to live. Varn said one word: Earth.'],
  ['Halcyon, day 41', 'Not everyone believed it. The Covenant, the Concord and the Union took their shuttles to the other worlds, to take the shards for themselves.'],
  ['Halcyon, day 52', 'We took the shard from the warm world. Its warden is dead. The ground shook for three days.'],
  ['Halcyon, day 58', 'The others are hunting wardens too. Whoever holds the shards holds the worlds, and the way home.'],
  ['Halcyon, day 60', 'Varn ordered the shard hidden back in its altar until we could hold all four. We will not get the chance.'],
  ['Halcyon, day 61', 'The ship is breaking up. Lifepods away. If you are reading this: Earth can still be saved. Take the shards.'],
  ['Pillar carving', 'Six marks round a circle. Four circles joined by lines, and between them a fifth, drawn as a world on fire.'],
  ['Pillar carving', 'A warden curled round a shard, and small figures kneeling. Then the same figures carrying four shards to a burning world, and the world turning green.'],
];

// Records found in Earth's wrecks and outposts: how Earth was left, told by the people who left it (or stayed).
export const EARTH_LOGS = [
  ['Evacuation notice', 'Seed vaults sealed. The last ships lift at dawn. Take water, not things. Earth will keep what you leave.'],
  ['Harbour master', 'The sea pulled back another hundred metres this year. The boats lie on their sides in the salt.'],
  ['A child\'s note', 'Dad says the sky was blue when he was little. I drew it blue anyway.'],
  ['Grid control', 'Last turbine down. The dust gets into everything. We go dark one district at a time.'],
  ['Vault keeper', 'Ten thousand kinds of seed, asleep under the plaza. Wake them when there is rain to wake them into.'],
  ['Final broadcast', 'To whoever comes back: the plaza, the old vault. Bring heat, then water, then life, then light.'],
];

// ---------------------------------------------------------------- gear
export const GEAR = {
  jetpack: { name: 'Jetpack', text: 'Hold Space to fly: cross ridges, cliffs and lava. Refuels on the ground.' },
  heatboots: { name: 'Heat boots', text: 'Walk on lava without harm, and falling embers hurt half as much.' },
  deepscanner: { name: 'Deep scanner', text: 'Scanner reaches twice as far, recharges faster, and shows buried burrowers.' },
  drill: { name: 'Drill', text: 'Mines in half the time of a pickaxe and brings up two more each time.' },
  o2tank: { name: 'Big oxygen tank', text: 'Your air lasts two thirds longer.' },
};
export const JET = { thrust: 16, gravity: 13, max: 7, burn: 0.4, refill: 0.3, jump: 4.6 };
export const SCAN = { range: 130, deep: 260, cooldown: 18, deepCooldown: 9, show: 12 };

/** Movement in the air: a hop on Space, or the jetpack while Space is held. Returns true while airborne. */
export function updateFlight(s, dt, input) {
  const p = s.player;
  p.y = p.y || 0; p.vy = p.vy || 0; p.jet = p.jet ?? 1;
  const ground = p.y <= 0.001;
  if (input.jump && ground && !p.tools.jetpack) { p.vy = JET.jump; s.events.push({ type: 'jump' }); }
  p.thrusting = !!(input.jump && p.tools.jetpack && p.jet > 0 && p.y < JET.max);
  if (p.thrusting) { p.vy = Math.min(6, p.vy + JET.thrust * dt); p.jet = Math.max(0, p.jet - JET.burn * dt); }
  else if (ground) p.jet = Math.min(1, p.jet + JET.refill * dt);
  p.vy -= JET.gravity * dt;
  p.y = Math.max(0, p.y + p.vy * dt);
  if (p.y <= 0) { if (p.vy < -9) s.events.push({ type: 'land', hard: true }); p.vy = 0; }
  return p.y > 0.25;
}

// ---------------------------------------------------------------- places to discover
const GRID = 64, CELL = (REGION_HALF * 2) / GRID;
export const newWorldStory = (seed) => ({ opened: {}, explored: new Array(GRID * GRID).fill(0), known: [], boss: makeBoss(seed), hazards: [] });
const cellOf = (x, z) => [Math.floor((x + REGION_HALF) / CELL), Math.floor((z + REGION_HALF) / CELL)];
/** Share of the walkable land you have seen, 0..1. */
export function explored(s) {
  let seen = 0, all = 0;
  for (let j = 0; j < GRID; j++) for (let i = 0; i < GRID; i++) {
    const x = -REGION_HALF + (i + 0.5) * CELL, z = -REGION_HALF + (j + 0.5) * CELL;
    if (Math.hypot(x, z) > PLAY_RADIUS) continue;
    all++; seen += s.explored[j * GRID + i];
  }
  return all ? seen / all : 0;
}
export const isExplored = (s, x, z) => { const [i, j] = cellOf(x, z); return i >= 0 && j >= 0 && i < GRID && j < GRID && !!s.explored[j * GRID + i]; };
export { GRID, CELL };

function reveal(s, x, z, r) {
  const [ci, cj] = cellOf(x, z), n = Math.ceil(r / CELL);
  for (let j = cj - n; j <= cj + n; j++) for (let i = ci - n; i <= ci + n; i++) {
    if (i < 0 || j < 0 || i >= GRID || j >= GRID) continue;
    const cx = -REGION_HALF + (i + 0.5) * CELL, cz = -REGION_HALF + (j + 0.5) * CELL;
    if (Math.hypot(cx - x, cz - z) <= r + CELL * 0.5) s.explored[j * GRID + i] = 1;
  }
  for (const site of sites(s.seed)) if (!s.known.includes(site.id) && Math.hypot(site.x - x, site.z - z) < r) { s.known.push(site.id); s.events.push({ type: 'found', site: site.id, kind: site.type }); }
}

/** Is a site still worth visiting? Geysers refill two days after you mine them. */
export const siteOpen = (s, site) => { const at = s.opened[site.id]; if (at === undefined) return true; return site.type === 'geyser' && s.time > at + DAY_LENGTH * 2; };

/** The scanner pulse: everything worth finding within range is pinned for a while, and the map fills in around you. */
export function scan(s) {
  const p = s.player, deep = p.tools.deepscanner;
  if ((p.scanCd || 0) > 0 || p.dead > 0) return false;
  p.scanCd = (deep ? SCAN.deepCooldown : SCAN.cooldown) * (s.perks && s.perks.xeno ? PERKS.xeno.scan : 1);
  const range = deep ? SCAN.deep : SCAN.range;
  catalogue(s, range);
  const found = sites(s.seed).filter((site) => siteOpen(s, site) && Math.hypot(site.x - p.x, site.z - p.z) < range).map((site) => site.id);
  for (const id of found) if (!s.known.includes(id)) s.known.push(id);
  const buried = s.predators.filter((c) => c.state === 'buried' && (deep || HUNTERS[c.kind].folds) && Math.hypot(c.x - p.x, c.z - p.z) < range).map((c) => c.id);   // a scan shows which scrap heaps are scrapjaws
  s.events.push({ type: 'scan', x: p.x, z: p.z, range, found, buried, until: s.time + SCAN.show });
  return true;
}

// What each kind of place holds. Rarer finds glow in the colour of their rarity.
export const RARITY = { common: '#f1e9dc', rare: '#4aa8ff', epic: '#b892ff', legendary: '#ffd166' };
function loot(s, site) {
  const r = rng((s.seed * 31 + site.id * 977 + Math.floor(s.time)) | 0), got = {}, local = Object.keys(envOf(s.seed).nodes);
  const add = (k, n) => { got[k] = (got[k] || 0) + n; };
  const pick = (list) => list[Math.floor(r() * list.length)];
  const foreign = Object.keys(ITEMS).filter((k) => ITEMS[k].kind && ITEMS[k].kind !== kindOf(s.seed) && (ITEMS[k].cls === 'gem' || ITEMS[k].cls === 'ore'));
  let rarity = 'common', credits = 0, lore = null;
  if (site.type === 'crate') { for (let i = 0; i < 2 + Math.floor(r() * 3); i++) add(pick(local), 1 + Math.floor(r() * 2)); if (r() < 0.3) { rarity = 'rare'; add(r() < 0.5 ? 'medkit' : 'fuel', 1 + Math.floor(r() * 2)); } }
  else if (site.type === 'wreck') { for (let i = 0; i < 3; i++) add(pick(local), 2 + Math.floor(r() * 3)); credits = 20 + Math.floor(r() * 50); rarity = 'rare'; add('fuel', 2);
    if (r() < 0.55) { rarity = 'epic'; add(pick(foreign), 3 + Math.floor(r() * 4)); } lore = 'ship'; }
  else if (site.type === 'outpost') { add('medkit', 1 + Math.floor(r() * 2)); add('fuel', 1 + Math.floor(r() * 3)); credits = 30 + Math.floor(r() * 40); rarity = 'rare'; lore = 'ship';
    if (r() < 0.4) { rarity = 'epic'; add(pick(foreign), 4); } }
  else if (site.type === 'ruin') { add(itemsFor(s, 'gem')[0], 4 + Math.floor(r() * 4)); rarity = 'epic'; lore = 'carving'; credits = r() < 0.3 ? 100 : 0; if (credits) rarity = 'legendary'; }
  else if (site.type === 'geyser') { add(itemsFor(s, 'gem')[0], 6 + Math.floor(r() * 5)); rarity = 'rare'; if (r() < 0.25) { add(pick(foreign), 3); rarity = 'epic'; } }
  if (site.type === 'wreck' || site.type === 'outpost') {                 // the rocket is built from salvage
    if (!s.buildings.some((b) => b.type === 'rocket') && !s.stats.travels) add('part', 1); else credits += 30;
  }
  return { got, credits, rarity, lore };
}

function openSite(s, site) {
  const p = s.player, { got, credits, rarity, lore } = loot(s, site);
  for (const [k, n] of Object.entries(got)) p.inventory[k] += n;
  s.credits += credits;
  s.opened[site.id] = s.time;
  if (!s.known.includes(site.id)) s.known.push(site.id);
  s.stats.opened = (s.stats.opened || 0) + 1;
  let log = null, record = null;
  if (lore && onEarth(s)) {                                          // on Earth: the records of the people who left it
    s.story.records = s.story.records || [];
    const left = EARTH_LOGS.map((l, i) => i).filter((i) => !s.story.records.includes(i));
    if (left.length) { record = left[0]; s.story.records.push(record); }
  } else if (lore) {                                                 // ship logs in order, carvings from the end of the list
    const pool = LORE.map((l, i) => i).filter((i) => !s.story.lore.includes(i) && (lore === 'carving' ? LORE[i][0] === 'Pillar carving' : LORE[i][0] !== 'Pillar carving'));
    if (pool.length) { log = pool[0]; s.story.lore.push(log); }
  }
  if (site.type === 'ruin') reveal(s, site.x, site.z, 120);           // the carvings are a map of the land around
  s.events.push({ type: 'loot', site: site.id, kind: site.type, x: site.x, z: site.z, got, credits, rarity, log, record });
  checkLogs(s);
}

// ---------------------------------------------------------------- holding E on something other than a plant
const REACH = 2.2;
/** What the player can work on right now besides plants: a site, the pod, the altar's shard. Closest wins. */
export function interactTarget(s) {
  const p = s.player;
  if (p.dead > 0 || p.driving || (p.y || 0) > 0.3) return null;
  let best = null, bd = Infinity;
  const offer = (t, d) => { if (d < bd) { bd = d; best = t; } };
  for (const site of sites(s.seed)) {
    if (site.type === 'altar' || site.type === 'engine') continue;
    const d = Math.hypot(site.x - p.x, site.z - p.z) - SITE_TYPES[site.type].solid;
    if (d < REACH && siteOpen(s, site)) offer({ key: 'site' + site.id, label: `${SITE_TYPES[site.type].verb} the ${SITE_TYPES[site.type].name.toLowerCase()}`, time: site.type === 'crate' ? 0.8 : 1.6, x: site.x, z: site.z, run: () => openSite(s, site) }, d);
  }
  for (const pack of s.packs) { const d = Math.hypot(pack.x - p.x, pack.z - p.z) - 0.3; if (d < REACH) offer({ key: 'pack' + pack.id, label: 'Pick up your backpack', time: 0.8, x: pack.x, z: pack.z, run: () => pickUpPack(s, pack) }, d); }
  dropTargets(s, offer, REACH);
  if (canRest(s)) {                                                   // a night in a shelter (or the pod) can be slept through
    const shelter = nearBuilding(s, 'shelter', BUILDINGS.shelter.safe);
    if (shelter) offer({ key: 'rest', label: 'Rest until dawn', time: 1.2, x: shelter.x, z: shelter.z, run: () => startRest(s) }, Math.max(0, Math.hypot(shelter.x - p.x, shelter.z - p.z) - BUILDINGS.shelter.radius - 1));
  }
  for (const bay of s.buildings) {                                    // a rover bay: call the rover home
    if (bay.type !== 'roverbay' || !ready(s, bay) || callProblem(s, bay)) continue;
    const d = Math.max(0, Math.hypot(bay.x - p.x, bay.z - p.z) - 3);           // anywhere on or beside its deck
    if (d < REACH) offer({ key: 'bay' + bay.id, label: 'Call your rover home', time: 1, x: bay.x, z: bay.z, run: () => callRover(s, bay) }, d + 0.5);
  }
  const altar = sites(s.seed).find((k) => k.type === 'altar'), b = s.boss;
  if (altar && b && b.state === 'dead' && ownerOf(s) === null && !s.story.fragments.includes(kindOf(s.seed)) && Math.hypot(altar.x - p.x, altar.z - p.z) < 3)
    offer({ key: 'shard', label: 'Take the signal shard', time: 1.2, x: altar.x, z: altar.z, run: () => takeShard(s) }, 0);
  const engine = onEarth(s) && sites(s.seed).find((k) => k.type === 'engine'), stage = nextStage(s);
  if (engine && stage && !stageProblem(s)) {                              // the Earth Engine: run the next stage
    const d = Math.hypot(engine.x - p.x, engine.z - p.z) - SITE_TYPES.engine.solid;
    if (d < ENGINE.reach) offer({ key: 'stage' + s.earth.stage, label: `Wake the Engine: ${stage.name}`, time: 2.5, x: engine.x, z: engine.z, run: () => startStage(s) }, d);
  }
  if (s.planet === 0) {
    const d = Math.hypot(POD.x - p.x, POD.z - p.z) - POD.radius, st = s.story.step;
    if (d < REACH) {
      if (st === 'leak') offer({ key: 'patch', label: 'Patch your suit with the pod\'s repair kit', time: 2.5, x: POD.x, z: POD.z, run: () => advance(s, 'beacon') }, d);
      else if (st === 'beacon' && held(s, 'ore') >= 2 && held(s, 'gem') >= 1) offer({ key: 'radio', label: 'Repair the pod\'s radio (2 ore, 1 gem)', time: 3, x: POD.x, z: POD.z, run: () => { spend(s, { ore: 2, gem: 1 }); advance(s, 'prepare'); } }, d);
      else if (st === 'assemble') offer({ key: 'assemble', label: 'Join the four shards into the Earth Engine', time: 3, x: POD.x, z: POD.z, run: () => buildEngine(s) }, d);
      else if (s.story.night1 === 'active' && s.story.light < LIGHT.low) offer({ key: 'crank', label: 'Crank the floodlight', time: LIGHT.time, x: POD.x, z: POD.z, run: () => crank(s) }, d);
      else if (canRest(s)) offer({ key: 'rest', label: 'Rest in the pod until dawn', time: 1.2, x: POD.x, z: POD.z, run: () => startRest(s) }, d);
    }
  }
  return best;
}

/** Hold E on the current target. Returns true while working on something (so plants are left alone). */
export function updateInteract(s, dt, input) {
  const p = s.player;
  if (!input.harvest) p.spent = false;
  if (p.spent) return true;                                                // let go of E before the next thing: one hold, one action
  const t = input.harvest && p.speed === 0 ? interactTarget(s) : null;
  if (!t) { p.work = null; return false; }
  const node = nearestPlant(s);
  if (node && Math.hypot(node.x - p.x, node.z - p.z) < Math.hypot(t.x - p.x, t.z - p.z) - 1.5) { p.work = null; return false; }
  if (!p.work || p.work.key !== t.key) p.work = { key: t.key, progress: 0, label: t.label };
  p.work.progress += dt / t.time;
  p.yaw += ((((Math.atan2(t.x - p.x, t.z - p.z) - p.yaw + Math.PI * 3) % (Math.PI * 2)) - Math.PI)) * Math.min(1, dt * 10);
  if (p.work.progress >= 1) { p.work = null; p.spent = true; t.run(); }
  return true;
}
const nearestPlant = (s) => s.nodes.find((n) => nodeReady(s, n) && Math.hypot(n.x - s.player.x, n.z - s.player.z) < 2.4) || null;

// ---------------------------------------------------------------- the opening
function advance(s, step) {
  s.story.step = step; s.story.t = 0;
  s.events.push({ type: 'story', step });
}

function updateOpening(s, dt) {
  const st = s.story, p = s.player;
  st.t += dt;
  if (st.step === 'crash' && st.t > 4.5 && !st.hold) advance(s, 'leak');   // the crash itself is shown by the view (hold: you are still climbing out); then the alarm starts
  // the first night: stalkers come to look at the pod, but cannot reach you beside it
  if (s.planet === 0 && st.night1 !== 'done') {
    const phase = dayPhase(s);
    if (st.night1 === 'waiting' && phase > 0.74 && s.time < DAY_LENGTH * 1.2) { st.night1 = 'active'; st.light = 1; st.n1t = 0; st.testT = 6; s.events.push({ type: 'firstnight' }); }
    if (st.night1 === 'active') {
      st.n1t = (st.n1t || 0) + dt;
      const was = st.light ?? 1;
      if (!p.resting) st.light = Math.max(0, was - dt / LIGHT.drain);
      if (was > 0 && st.light <= 0) s.events.push({ type: 'lightout' });
      // the stalkers keep to the edge of the light; as it dims they come closer, and in the dark they come in
      const ring = st.light > 0.3 ? 13 : 9;
      const near = s.predators.filter((c) => c.kind === 'stalker' && c.state !== 'dead' && c.state !== 'gone').sort((a, b) => Math.hypot(a.x - POD.x, a.z - POD.z) - Math.hypot(b.x - POD.x, b.z - POD.z)).slice(0, 2);
      for (const [i, c] of near.entries()) if ((c.state === 'idle' || c.state === 'prowl' || c.state === 'return') && st.light > 0 && !(c.testing > s.time)) {
        if (!c.lair0) c.lair0 = [c.lairX, c.lairZ];                         // remember the real lair: they go back there at dawn
        const a = Math.atan2(c.x - POD.x, c.z - POD.z) + (i ? -0.35 : 0.35);   // walk round the ring from where it stands, never across it
        Object.assign(c, { state: 'prowl', timer: 10, tx: POD.x + Math.sin(a) * ring, tz: POD.z + Math.cos(a) * ring, lairX: POD.x, lairZ: POD.z });
      }
      if (st.light > 0 && (st.testT = (st.testT ?? 6) - dt) <= 0) {      // now and then one tests the edge of the light, then thinks better of it
        st.testT = 7 + roll(s) * 5;
        const c = near[Math.floor(roll(s) * near.length)];
        if (c && c.state === 'prowl') { const a = Math.atan2(c.x - POD.x, c.z - POD.z); Object.assign(c, { tx: POD.x + Math.sin(a) * 6.5, tz: POD.z + Math.cos(a) * 6.5, timer: 4, testing: s.time + 4 }); s.events.push({ type: 'lighttest', id: c.id, x: c.x, z: c.z }); }
      }
      if (phase > 0.24 && phase < 0.5) { st.night1 = 'done'; st.light = 1; p.inventory.medkit++; s.events.push({ type: 'dawn1' }); for (const c of s.predators) if (c.lair0) { Object.assign(c, { state: 'return', timer: 30, lairX: c.lair0[0], lairZ: c.lair0[1] }); delete c.lair0; } }
    }
  }
  if (st.step === 'prepare' && p.tools.blaster) advance(s, 'signal');
  if (st.step === 'signal' && st.fragments.length >= 4) advance(s, 'assemble');
}
/** While the suit leaks, air runs out four times as fast. */
export const leakFactor = (s) => (s.story.step === 'leak' ? 4 : 1);
/** Your crashed pod shelters you until you have a real shelter: air refills beside it, and nothing can reach you there. */
export const podShelters = (s) => s.planet === 0 && Math.hypot(POD.x - s.player.x, POD.z - s.player.z) < 3.6 && s.story.step !== 'leak' && !(s.story.night1 === 'active' && s.story.light <= 0);

function crank(s) {
  const st = s.story, was = st.light;
  st.light = Math.min(1, st.light + LIGHT.crank);
  s.events.push({ type: 'crank', light: st.light, relit: was <= 0 });
}

// ---------------------------------------------------------------- resting through the night
/** You can sleep through a night in a shelter or the pod, if nothing is after you (and on the first night, once the light is up). */
export function canRest(s) {
  const p = s.player, phase = dayPhase(s);
  if (p.resting || p.dead > 0 || !(phase > 0.72 || phase < 0.2) || !sheltered(s)) return false;
  if (s.predators.some((c) => (c.state === 'chase' || c.state === 'attack') && Math.hypot(c.x - p.x, c.z - p.z) < 30)) return false;
  if (s.story.night1 === 'active' && (s.story.light < LIGHT.low || (s.story.n1t || 0) < 25)) return false;
  return true;
}
function startRest(s) { s.player.resting = true; s.player.work = null; s.events.push({ type: 'rest' }); }
/** Resting goes on until dawn, and only while you stay sheltered. */
export const isResting = (s) => { const phase = dayPhase(s); return sheltered(s) && !(phase > 0.25 && phase < 0.7); };

/** Inside a warden's reach, while it lives: no place to wake up or save. */
export function inArena(s, x, z) {
  const b = s.boss;
  if (!b || b.state === 'dead') return false;
  const altar = sites(s.seed).find((k) => k.type === 'altar');
  return !!altar && Math.hypot(altar.x - x, altar.z - z) < LEASH + 5;
}

// ---------------------------------------------------------------- the wardens
export const BOSSES = {
  ember: { kind: 'matriarch', name: 'Ridgeback Matriarch', hp: 700, speed: 1.4, body: 3.2, attacks: ['charge', 'slam', 'spines'] },
  frost: { kind: 'wyrm', name: 'Rime Wyrm', hp: 640, speed: 2.0, body: 2.2, attacks: ['erupt', 'spray'] },
  verdant: { kind: 'bloom', name: 'Bloom Mother', hp: 760, speed: 0.8, body: 3.0, attacks: ['bloom', 'whip'] },
  ash: { kind: 'colossus', name: 'Magma Colossus', hp: 820, speed: 1.2, body: 3.0, attacks: ['pound', 'breath'] },
};
export const WAKE = 26, LEASH = 60;
/** How near (min) and far (max) each attack is used from: a warden picks the next attack in its rotation that fits where you stand, so keeping your distance is no hiding place. */
const RANGE = { charge: [6, 26], slam: [0, 10], spines: [9, 30], erupt: [0, 30], spray: [0, 20], bloom: [0, 30], whip: [0, 11], pound: [0, 12], breath: [0, 17] };
function makeBoss(seed) {
  const altar = sites(seed).find((k) => k.type === 'altar'), def = BOSSES[kindOf(seed)];
  if (!altar || !def) return null;                                        // Earth has no warden
  return { kind: def.kind, x: altar.x + 2, z: altar.z + 2, yaw: 0, hp: def.hp, state: 'dormant', t: 0, cd: 3, attack: null, speed: 0, enraged: false, under: false, step: 0 };
}
export const bossDef = (s) => BOSSES[kindOf(s.seed)];
export const bossTargetable = (b) => !!b && (b.state === 'fight' || b.state === 'attack') && !b.under;

/** A warning drawn on the ground, then damage there when it runs out. linger: it keeps hurting for that long afterwards. */
function hazard(s, h) { s.hazards.push({ t: 0, linger: 0, hit: false, ...h }); s.events.push({ type: 'hazard', ...h }); }
const inside = (h, x, z) => {
  if (h.shape === 'circle') return Math.hypot(x - h.x, z - h.z) < h.r;
  const dx = x - h.x, dz = z - h.z, along = dx * Math.sin(h.yaw) + dz * Math.cos(h.yaw), side = dx * Math.cos(h.yaw) - dz * Math.sin(h.yaw);
  return along > 0 && along < h.len && Math.abs(side) < h.width / 2;
};

function startAttack(s, b, def) {
  const p = s.player, dp = Math.hypot(p.x - b.x, p.z - b.z), n = def.attacks.length;
  let kind = def.attacks[b.step % n];
  for (let i = 0; i < n; i++) { const k = def.attacks[(b.step + i) % n], [lo, hi] = RANGE[k]; if (dp >= lo && dp <= hi) { kind = k; b.step += i; break; } }
  b.step++;
  const toward = Math.atan2(p.x - b.x, p.z - b.z);
  b.yaw = toward; b.attack = kind; b.state = 'attack'; b.t = 0;
  s.events.push({ type: 'bossattack', kind });
  if (kind === 'charge') { b.dur = 1.6; hazard(s, { shape: 'line', x: b.x, z: b.z, yaw: toward, len: 24, width: 3.4, dur: 1.1, damage: 30, kind }); b.dashFrom = [b.x, b.z]; b.dashYaw = toward; }
  else if (kind === 'spines') {                                          // it rears and shakes loose its back plates: they come down where you stand and where you are heading
    b.dur = 1.6;
    const lead = p.speed * 1.2, shots = [];
    for (let i = 0; i < 6; i++) { const a = roll(s) * 6.283, r = i === 0 ? 0 : i === 1 ? lead : 1.5 + roll(s) * 3.5, ax = i === 1 ? Math.sin(p.yaw) : Math.sin(a), az = i === 1 ? Math.cos(p.yaw) : Math.cos(a);
      const shot = { kind: 'spine', x: b.x, z: b.z, tx: p.x + ax * r, tz: p.z + az * r, t: -0.35, dur: 0.75, damage: 14, radius: 1.8 }; s.projectiles.push(shot); shots.push(shot); }
    s.events.push({ type: 'spines', x: b.x, z: b.z, shots: shots.map((k) => [k.tx, k.tz]), delay: 0.35, dur: 0.75, radius: 1.8 });
  }
  else if (kind === 'slam') { b.dur = 1.5; hazard(s, { shape: 'circle', x: b.x, z: b.z, r: 7.5, dur: 0.95, damage: 26, kind }); }
  else if (kind === 'erupt') { b.dur = 2.4; b.under = true; b.target = [p.x, p.z]; hazard(s, { shape: 'circle', x: p.x, z: p.z, r: 4.2, dur: 1.4, damage: 30, kind }); }
  else if (kind === 'spray') { b.dur = 1.4; for (const off of [-0.32, 0, 0.32]) { const a = toward + off, d = Math.min(18, Math.hypot(p.x - b.x, p.z - b.z) + 2);
    s.projectiles.push({ kind: 'ice', x: b.x, z: b.z, tx: b.x + Math.sin(a) * d, tz: b.z + Math.cos(a) * d, t: -0.79, dur: 0.75, damage: 12, radius: 1.7 }); }
    s.events.push({ type: 'spray', x: b.x, z: b.z, yaw: toward }); }
  else if (kind === 'bloom') { b.dur = 1.8; for (let i = 0; i < 5; i++) { const a = roll(s) * 6.283, r = i ? 3 + roll(s) * 6 : 0; hazard(s, { shape: 'circle', x: p.x + Math.sin(a) * r, z: p.z + Math.cos(a) * r, r: 3.4, dur: 1.1, damage: 8, linger: 4, kind }); } }
  else if (kind === 'whip') { b.dur = 1.2; hazard(s, { shape: 'circle', x: b.x, z: b.z, r: 8.5, dur: 0.75, damage: 22, kind }); }
  else if (kind === 'pound') { b.dur = 1.6; hazard(s, { shape: 'circle', x: b.x, z: b.z, r: 8, dur: 1.0, damage: 28, kind });
    for (let i = 0; i < 3; i++) { const a = roll(s) * 6.283, r = 9 + roll(s) * 5; hazard(s, { shape: 'circle', x: b.x + Math.sin(a) * r, z: b.z + Math.cos(a) * r, r: 2.2, dur: 1.35, damage: 10, linger: 7, kind: 'lava' }); } }   // the splashes land a moment after the fists
  else if (kind === 'breath') { b.dur = 2.5; hazard(s, { shape: 'line', x: b.x, z: b.z, yaw: toward, len: 17, width: 4.4, dur: 1.3, damage: 28, kind }); }   // it draws breath for half a second first (the view holds the clip back)
}

function updateBoss(s, dt) {
  const b = s.boss;
  if (!b || b.state === 'dead') return;
  const p = s.player, def = bossDef(s), altar = sites(s.seed).find((k) => k.type === 'altar');
  const dp = Math.hypot(p.x - b.x, p.z - b.z), fromAltar = Math.hypot(p.x - altar.x, p.z - altar.z);
  if (b.state === 'dormant') {
    b.hp = Math.min(def.hp, b.hp + def.hp * 0.01 * dt);                    // it heals, but slowly: each try wears it down a little more
    if (p.dead <= 0 && fromAltar < WAKE) { b.state = 'roar'; b.t = 0; b.yaw = Math.atan2(p.x - b.x, p.z - b.z); s.events.push({ type: 'bosswake', name: def.name }); }
    return;
  }
  if (p.dead > 0 || fromAltar > LEASH) {                                      // you fled or fell: it goes back to sleep and heals
    Object.assign(b, { state: 'dormant', under: false, attack: null, x: altar.x + 2, z: altar.z + 2, enraged: false });
    s.hazards.length = 0; s.events.push({ type: 'bossreset', name: def.name });
    return;
  }
  if (b.frozen > 0) { b.speed = 0; return; }                               // held by the frost lock
  b.t += dt;
  if (b.state === 'roar') { if (b.t > 1.6) { b.state = 'fight'; b.cd = 1.2; } return; }
  if (!b.enraged && b.hp < def.hp * 0.5) { b.enraged = true; s.events.push({ type: 'enraged', name: def.name }); }
  if (b.state === 'attack') {
    if (b.attack === 'charge' && b.t > 1.1 && b.t < 1.5) {                   // the dash itself, on the animation's strike
      const k = (b.t - 1.1) / 0.4; b.x = b.dashFrom[0] + Math.sin(b.dashYaw) * 22 * k; b.z = b.dashFrom[1] + Math.cos(b.dashYaw) * 22 * k; b.speed = 9;
    } else b.speed = 0;
    if (b.attack === 'erupt' && b.under && b.t > 1.0) { b.under = false; [b.x, b.z] = b.target; }
    if (b.t >= b.dur) { b.state = 'fight'; b.attack = null; b.cd = (2.6 + roll(s) * 1.2) * (b.enraged ? 0.6 : 1); }
    return;
  }
  // between attacks: close in, turn to face you
  b.yaw += ((((Math.atan2(p.x - b.x, p.z - b.z) - b.yaw + Math.PI * 3) % (Math.PI * 2)) - Math.PI)) * Math.min(1, dt * 2.5);
  const want = def.kind === 'bloom' ? 16 : 7;
  b.speed = dp > want ? def.speed * (b.enraged ? 1.4 : 1) * (def.kind === 'matriarch' && dp > 16 ? 1.7 : 1) : 0;      // the matriarch closes the gap when you keep away
  if (b.speed) { const nx = b.x + Math.sin(b.yaw) * b.speed * dt, nz = b.z + Math.cos(b.yaw) * b.speed * dt; if (Math.hypot(nx - altar.x, nz - altar.z) < LEASH - 8) { b.x = nx; b.z = nz; } }
  if ((b.cd -= dt) <= 0 && dp < 26) startAttack(s, b, def);
}

function updateHazards(s, dt) {
  const p = s.player;
  for (const h of [...s.hazards]) {
    h.t += dt;
    const live = h.t >= h.dur;
    if (live && !h.hit) {
      h.hit = true;
      s.events.push({ type: 'hazardhit', kind: h.kind, x: h.x, z: h.z, shape: h.shape, yaw: h.yaw, len: h.len, r: h.r });
      const fireproof = h.kind === 'lava' && (p.tools.heatboots || hasPower(s, 'ember'));
      if (p.dead <= 0 && (p.y || 0) < 1.2 && inside(h, p.x, p.z) && !fireproof) hurt(s, h.damage, h.x, h.z);
    } else if (live && h.linger && p.dead <= 0 && (p.y || 0) < 1.2 && inside(h, p.x, p.z) && !(h.kind === 'lava' && (p.tools.heatboots || hasPower(s, 'ember')))) {
      p.health = Math.max(0, p.health - h.damage * dt); p.hurtTimer = 0.3;
    }
    if (h.t >= h.dur + h.linger + 0.05) s.hazards.splice(s.hazards.indexOf(h), 1);
  }
}

/** The player's blaster hit the warden. */
export function hitBoss(s, damage) {
  const b = s.boss, def = bossDef(s);
  b.hp -= damage;
  s.events.push({ type: 'hit', x: b.x, z: b.z, amount: damage, kill: b.hp <= 0, boss: true, high: 4 });
  if (b.hp > 0) return;
  Object.assign(b, { state: 'dead', hp: 0, speed: 0, attack: null, under: false });
  s.hazards.length = 0;
  s.stats.wardens = (s.stats.wardens || 0) + 1;
  s.events.push({ type: 'bossdown', name: def.name, x: b.x, z: b.z });
}

function takeShard(s) {
  const kind = kindOf(s.seed);
  if (s.story.fragments.includes(kind)) return;
  claim(s);                                                             // the shard is control of the planet
  s.events.push({ type: 'shard', count: s.story.fragments.length });
}

/** The four shards joined at your pod: the Earth Engine, the machine that can make a dead world breathe. The way to Earth opens from here. */
export function buildEngine(s) {
  if (s.story.step !== 'assemble') return false;
  s.story.ending = 'engine'; s.story.step = 'done';
  s.role = { name: 'Keeper of the Engine', level: Math.max(5, s.role.level) };
  s.events.push({ type: 'ending', what: 'engine' });
  return true;
}

// ---------------------------------------------------------------- each frame
export function updateStory(s, dt, input) {
  const p = s.player;
  p.scanCd = Math.max(0, (p.scanCd || 0) - dt);
  if (input.scan) scan(s);
  if ((s._revealAt === undefined || Math.hypot(p.x - s._rx, p.z - s._rz) > 4) && p.dead <= 0) { reveal(s, p.x, p.z, 38); s._rx = p.x; s._rz = p.z; s._revealAt = 1; }
  updateOpening(s, dt);
  updateBoss(s, dt);
  updateHazards(s, dt);
}
/** Story parts that are not saved (worked out again after loading). */
export const TRANSIENT = ['_revealAt', '_rx', '_rz'];
export { kindOf, isNight, HUNTERS, lavaAt, heightAt, altarPillars };
