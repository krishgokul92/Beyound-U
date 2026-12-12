// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// Something new each day: a meteor shower, a ship coming down, a settler in trouble, a trader's caravan.
// Also the codex (every creature you have scanned) and the rewards for finishing a collection. Game rules only: no drawing.
import { envOf, kindOf, lavaAt, standable, sites, PLAY_RADIUS, POD, NATURAL } from './world.js';
import { ITEMS, DAY_LENGTH, dayPhase, roll, ready } from './sim.js';
import { inArena, LORE } from './story.js';
import { roomForSettler, welcome, PEOPLE } from './society.js';

// ---------------------------------------------------------------- the day's event
/** How long each lasts, as a share of a day. A meteorite cools and crumbles; a settler's air runs out; a caravan moves on. */
export const DAILY = {
  meteor: { name: 'Meteor shower', last: 0.4, count: 4, title: 'Meteor shower', text: 'Meteorites came down. Break them open for ore, gems and rare minerals before they cool and crumble.' },
  wreck: { name: 'Fresh wreck', last: 1, title: 'A ship came down', text: 'Something fell from orbit and is burning out on the plain. Search it before the fire takes the rest.' },
  stranded: { name: 'Stranded settler', last: 0.5, title: 'Distress call', text: 'A settler\'s pod came down hard. Reach them before their air runs out.' },
  caravan: { name: 'Trader caravan', last: 0.6, title: 'A caravan has arrived', text: 'Halden brought goods from the other worlds. Talk to him (T) before he moves on.' },
};
const ORDER = ['meteor', 'wreck', 'stranded', 'caravan'];
export const newDaily = (time = 0) => ({ day: Math.floor(time / DAY_LENGTH), kind: null, last: null });

/** A spot for the day's event: some way out, on open ground, away from lava, lairs, altars and places. */
function spotFor(s, near, far) {
  const p = s.player;
  for (let i = 0; i < 80; i++) {
    const a = roll(s) * Math.PI * 2, r = near + roll(s) * (far - near), x = p.x + Math.sin(a) * r, z = p.z + Math.cos(a) * r;
    if (Math.hypot(x, z) > PLAY_RADIUS - 20 || !standable(s.seed, x, z, 2.5) || lavaAt(s.seed, x, z) || inArena(s, x, z)) continue;
    if (sites(s.seed).some((k) => Math.hypot(k.x - x, k.z - z) < 14) || s.predators.some((c) => Math.hypot(c.lairX - x, c.lairZ - z) < 26)) continue;
    if (s.planet === 0 && Math.hypot(POD.x - x, POD.z - z) < 20) continue;
    return { x, z };
  }
  return null;
}

/** The trader's stock while his caravan is in: materials of the other worlds, flares, and now and then a rocket part. */
export function caravanStock(s) {
  const here = kindOf(s.seed), others = Object.keys(NATURAL).filter((k) => NATURAL[k].kind !== here && (NATURAL[k].cls === 'gem' || NATURAL[k].cls === 'ore'));
  const day = s.daily.day, pick = (i) => others[(day * 7 + i * 5) % others.length];
  return [pick(0), pick(1), 'flare', 'part'];
}
export const caravanHere = (s) => !!s.trader && (s.trader.caravanUntil || 0) > s.time;

function start(s, kind) {
  const def = DAILY[kind], until = s.time + def.last * DAY_LENGTH, id = (s.daily.next || 0);
  s.daily.next = id + 10;
  if (kind === 'meteor') {
    const c = spotFor(s, 60, 130); if (!c) return false;
    for (let i = 0; i < def.count; i++) {
      const a = roll(s) * Math.PI * 2, r = i ? 4 + roll(s) * 6 : 0, x = c.x + Math.sin(a) * r, z = c.z + Math.cos(a) * r;
      if (lavaAt(s.seed, x, z)) continue;
      s.drops.push({ id: id + i, kind: 'meteor', x, z, until, variant: i % 2 });
    }
    s.events.push({ type: 'daily', kind, x: c.x, z: c.z, until, falls: s.drops.filter((d) => d.kind === 'meteor' && d.until === until).map((d) => [d.x, d.z]) });
  } else if (kind === 'wreck') {
    const c = spotFor(s, 70, 150); if (!c) return false;
    s.drops.push({ id, kind: 'wreck', x: c.x, z: c.z, until, rot: roll(s) * 6.283 });
    s.events.push({ type: 'daily', kind, x: c.x, z: c.z, until });
  } else if (kind === 'stranded') {
    const c = spotFor(s, 80, 150); if (!c) return false;
    const used = new Set(s.colonists.map((k) => k.name)), free = PEOPLE.filter((n) => !used.has(n) && (!s.settler || s.settler.name !== n));
    const name = free.length ? free[Math.floor(roll(s) * free.length)] : 'Settler';
    s.drops.push({ id, kind: 'stranded', x: c.x, z: c.z, until, name, rot: roll(s) * 6.283 });
    s.events.push({ type: 'daily', kind, x: c.x, z: c.z, until, name });
  } else if (kind === 'caravan') {
    const pad = s.buildings.find((b) => b.type === 'landingpad' && ready(s, b)), home = s.buildings.find((b) => b.type === 'shelter' && ready(s, b)), at = pad ? { x: pad.x + 2, z: pad.z + 2 } : home ? { x: home.x + Math.sin(home.rot) * 9, z: home.z + Math.cos(home.rot) * 9 } : s.planet === 0 ? { x: POD.x + 7, z: POD.z + 5 } : spotFor(s, 20, 40);
    if (!at) return false;
    Object.assign(s.trader, { x: at.x, z: at.z, state: 'wait', timer: def.last * DAY_LENGTH, caravanUntil: until, speed: 0 });
    Object.assign(s.trader.beast, { x: at.x + 2.5, z: at.z + 1 });
    s.drops.push({ id, kind: 'caravan', x: at.x, z: at.z, until });
    s.events.push({ type: 'daily', kind, x: at.x, z: at.z, until });
  }
  return true;
}

/** Once a day, in the morning, something happens. Not on the first day: the crash is enough. */
export function updateDaily(s, dt) {
  const d = s.daily, day = Math.floor(s.time / DAY_LENGTH);
  for (let i = s.drops.length - 1; i >= 0; i--) {
    const k = s.drops[i];
    if (s.time < k.until) continue;
    s.drops.splice(i, 1);
    if (k.kind === 'stranded') s.events.push({ type: 'dailygone', kind: k.kind, name: k.name });
    else if (k.kind !== 'caravan' && !s.drops.some((o) => o.kind === k.kind)) s.events.push({ type: 'dailygone', kind: k.kind });
  }
  if (caravanHere(s) && Math.hypot(s.trader.x - s.player.x, s.trader.z - s.player.z) < 6) d.traded = true;   // you have seen what he brought
  if (day <= d.day || day < 1 || s.player.dead > 0 || (s.story && ['crash', 'leak', 'beacon'].includes(s.story.step))) return;
  const phase = dayPhase(s);
  if (phase < 0.3 || phase > 0.6) return;
  d.day = day; d.traded = false;
  const choices = ORDER.filter((k) => k !== d.last && (k !== 'caravan' || !caravanHere(s)));
  for (let tries = 0; tries < 3; tries++) {
    const kind = choices[Math.floor(roll(s) * choices.length)];
    if (start(s, kind)) { d.kind = kind; d.last = kind; return; }
  }
}

/** What is left of today's event, for the guide and the map: the nearest thing still to do. */
export function todays(s) {
  const p = s.player;
  return s.drops.filter((k) => k.kind !== 'caravan' || caravanHere(s)).sort((a, b) => Math.hypot(a.x - p.x, a.z - p.z) - Math.hypot(b.x - p.x, b.z - p.z))[0] || null;
}

// ---------------------------------------------------------------- working on the day's things (hold E)
const meteorLoot = (s, k) => {
  const r = Math.abs(Math.sin(k.id * 12.9898 + s.seed)) , local = Object.entries(envOf(s.seed).nodes), got = {};
  const ore = local.find(([, d]) => d.cls === 'ore'), gem = local.find(([, d]) => d.cls === 'gem');
  got[ore[0]] = 3; got[gem[0]] = 3;
  let rarity = 'rare';
  if (r > 0.55) { const foreign = Object.keys(NATURAL).filter((n) => NATURAL[n].kind !== kindOf(s.seed) && (NATURAL[n].cls === 'gem' || NATURAL[n].cls === 'ore')); got[foreign[Math.floor(r * 1000) % foreign.length]] = 2; rarity = 'epic'; }
  return { got, rarity, credits: 0 };
};

/** Offer what can be worked on near the player. `offer(target, distance)`, as interactTarget does. */
export function dropTargets(s, offer, reach) {
  const p = s.player;
  for (const k of s.drops) {
    const d = Math.hypot(k.x - p.x, k.z - p.z) - (k.kind === 'meteor' ? 0.8 : k.kind === 'wreck' ? 2.2 : 0.6);
    if (d >= reach || k.kind === 'caravan') continue;
    if (k.kind === 'meteor') offer({ key: 'drop' + k.id, label: 'Break open the meteorite', time: p.tools.drill ? 0.6 : p.tools.pickaxe ? 1.2 : 2.6, x: k.x, z: k.z, run: () => breakMeteor(s, k) }, d);
    else if (k.kind === 'wreck') offer({ key: 'drop' + k.id, label: 'Search the burning wreck', time: 1.8, x: k.x, z: k.z, run: () => searchWreck(s, k) }, d);
    else if (k.kind === 'stranded') offer({ key: 'drop' + k.id, label: `Help ${k.name} up`, time: 1.6, x: k.x, z: k.z, run: () => rescue(s, k) }, d);
  }
}

function give(s, got, credits) { for (const [k, n] of Object.entries(got)) s.player.inventory[k] = (s.player.inventory[k] || 0) + n; s.credits += credits; }
function breakMeteor(s, k) {
  const { got, rarity, credits } = meteorLoot(s, k);
  give(s, got, credits);
  s.drops.splice(s.drops.indexOf(k), 1);
  s.stats.meteors = (s.stats.meteors || 0) + 1;
  s.events.push({ type: 'loot', kind: 'meteor', x: k.x, z: k.z, got, credits, rarity, log: null });
}
function searchWreck(s, k) {
  const local = Object.entries(envOf(s.seed).nodes).filter(([, d]) => d.cls === 'gem' || d.cls === 'ore').map(([n]) => n);
  const foreign = Object.keys(NATURAL).filter((n) => NATURAL[n].kind !== kindOf(s.seed) && (NATURAL[n].cls === 'gem' || NATURAL[n].cls === 'ore'));
  const got = { fuel: 3, flare: 2, medkit: 1 };
  for (const n of local) got[n] = 4;
  got[foreign[k.id % foreign.length]] = 4;
  const credits = 60 + (k.id % 5) * 10;
  if (!s.buildings.some((b) => b.type === 'rocket') && !s.stats.travels) got.part = 1;
  give(s, got, credits);
  let log = null;
  const pool = LORE.map((l, i) => i).filter((i) => !s.story.lore.includes(i) && LORE[i][0] !== 'Pillar carving');
  if (pool.length) { log = pool[0]; s.story.lore.push(log); }
  s.drops.splice(s.drops.indexOf(k), 1);
  s.stats.opened = (s.stats.opened || 0) + 1;
  s.events.push({ type: 'loot', kind: 'wreck', x: k.x, z: k.z, got, credits, rarity: 'epic', log });
  checkLogs(s);
}
function rescue(s, k) {
  s.drops.splice(s.drops.indexOf(k), 1);
  s.stats.rescued = (s.stats.rescued || 0) + 1;
  if (roomForSettler(s)) { welcome(s, k.name, k.x, k.z); s.events.push({ type: 'rescued', name: k.name, joined: true, x: k.x, z: k.z }); return; }
  const got = { medkit: 2, flare: 2 }, credits = 80;               // no room for them: they pay you back and find another home
  give(s, got, credits);
  s.events.push({ type: 'rescued', name: k.name, joined: false, got, credits, x: k.x, z: k.z });
}

// ---------------------------------------------------------------- the codex: every creature you have scanned
export const CODEX = {
  grazer: ['Grazer', 'Ember plains. A six-legged grazer that bolts at anything that moves fast. Herds drift with the shade.'],
  stalker: ['Stalker', 'Ember plains. Hunts from a lair at dusk, sees twice as far in the dark. A lunge comes a breath before the bite.'],
  matriarch: ['Ridgeback Matriarch', 'Warden of the ember shard. Paws the ground before it charges. The plates on its back carry the shard.'],
  woolback: ['Woolback', 'Frost world. Slow and shaggy; a herd packs together in a blizzard, and their warmth is enough to live through it.'],
  burrower: ['Burrower', 'Frost world. Lies under the snow with only a mound showing, and bursts out under whoever walks over it.'],
  wyrm: ['Rime Wyrm', 'Warden of the frost shard. Dives under the ice and erupts beneath you; spits shards of ice in a fan.'],
  hopper: ['Hopper', 'Verdant world. Small, quick and never alone. A startled swarm scatters in zigzag hops.'],
  lurker: ['Lurker', 'Verdant world. Hunts in threes and comes at you from three sides, by day and by night.'],
  bloom: ['Bloom Mother', 'Warden of the verdant shard. Opens its petals to rain spores; its root-legs sweep everything near it.'],
  shellback: ['Shellback', 'Ash world. Too armoured to run: it curls into its shell and waits for the danger to pass.'],
  spitter: ['Spitter', 'Ash world. Keeps its distance and spits fire where you stand. Watch for the ring and step out.'],
  colossus: ['Magma Colossus', 'Warden of the ash shard. Pounds the ground into lava and breathes fire in a line.'],
  scarab: ['Scarab', 'Earth. A dune beetle that outlived everything. Herds walk in single file behind one leader, and dig into the dust when startled.'],
  scrapjaw: ['Scrapjaw', 'Earth. Folds itself into a heap that looks like scrap steel and waits. It wakes when you come close, or start mining beside it. A scan shows which heaps are alive.'],
};
export const CODEX_REWARD = { creature: 25, warden: 100, all: 500 };
const WARDEN_KINDS = ['matriarch', 'wyrm', 'bloom', 'colossus'];          // the wardens' kinds, as in story.js BOSSES
/** Scanning catalogues every kind of creature in range you have not seen yet. */
export function catalogue(s, range) {
  const p = s.player, seen = [];
  const add = (key) => { if (CODEX[key] && !s.codex.includes(key) && !seen.includes(key)) seen.push(key); };
  for (const c of s.creatures) if (Math.hypot(c.x - p.x, c.z - p.z) < range) add(c.kind);
  for (const c of s.predators) if (c.state !== 'gone' && (c.state !== 'buried' || p.tools.deepscanner) && Math.hypot(c.x - p.x, c.z - p.z) < range) add(c.kind);
  if (s.boss && Math.hypot(s.boss.x - p.x, s.boss.z - p.z) < range) add(s.boss.kind);
  for (const key of seen) {
    s.codex.push(key);
    const credits = WARDEN_KINDS.includes(key) ? CODEX_REWARD.warden : CODEX_REWARD.creature;
    s.credits += credits;
    s.events.push({ type: 'codex', key, name: CODEX[key][0], credits, count: s.codex.length });
  }
  if (seen.length && s.codex.length === Object.keys(CODEX).length && !s.perks.xeno) {
    s.perks.xeno = true; s.credits += CODEX_REWARD.all;
    s.events.push({ type: 'collection', kind: 'codex', credits: CODEX_REWARD.all });
  }
}

// ---------------------------------------------------------------- what a finished collection gives you
export const PERKS = {
  xeno: { name: 'Field biologist', text: 'Your scanner recharges twice as fast.', scan: 0.5 },
  halcyon: { name: 'Halcyon codes', text: 'Captain Varn\'s codes tune your blaster: it hits a quarter harder.', damage: 1.25 },
};
export const LOGS_REWARD = 400;
/** All of the Halcyon's logs: the captain's last message, her cache of credits, and her blaster codes. */
export function checkLogs(s) {
  if (s.story.lore.length < LORE.length || s.perks.halcyon) return;
  s.perks.halcyon = true; s.credits += LOGS_REWARD;
  s.events.push({ type: 'collection', kind: 'logs', credits: LOGS_REWARD });
}
