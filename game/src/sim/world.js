// The generated region: ground shape and where things start. Everything comes from the seed.
// Every kind of planet has its own terrain, its own plants and materials, its own animals and its own danger.
import { rng, fbm, noise2, smooth } from './noise.js';

export const PLAY_RADIUS = 215;     // walkable land; a wall of mountains rises beyond it
export const REGION_HALF = 330;
export const LAVA_LEVEL = -1.25;
/** Where your landing pod stands on every planet, a few steps from where you start, its hatch facing you. */
export const POD = { x: -4, z: 6, radius: 1.5, rot: Math.atan2(4, -6) };    // on an ash world, ground lower than this is under lava

// What grows and lies on each kind of planet. A node's type is also the item you get from it.
// cls: what the item is good for (air, food, water) or what it is made of (gem, ore). solid: how wide it blocks the way. slow: seconds to mine by hand.
// How far each model reaches out from its centre near the ground, at scale 1, one number per variant.
// Measured from the exported GLB files (the radius holding 85% of the vertices below 1.2 m; for trees, the trunk).
// Re-measure with `node art/tools/footprint.mjs game/public/models` when a model changes, or collision will not match what is drawn.
export const FOOTPRINT = {
  rock: [0.94, 1.0, 0.88], crystal: [0.65, 0.53], ore: [0.54, 0.39], aquapod: [0.32, 0.42],
  icespire: [0.44, 0.66, 0.96], cryo: [0.32, 0.34], ironice: [0.36, 0.43], icemelt: [0.34, 0.34], mound: [0.76],
  mushtree: [0.45, 0.58, 0.7], resin: [0.41, 0.45], heartwood: [0.65, 0.66], dewvine: [0.45, 0.4],
  basalt: [0.75, 0.92, 1.08], obsidian: [0.53, 0.62], sulfur: [0.43, 0.44], ventmoss: [0.24, 0.38], steamcap: [0.27, 0.28],
};
/** Anything narrower than this can be stepped over or brushed past. */
export const STEP_OVER = 0.4;
/** How wide a harvestable node blocks the way: 0 if you can walk through it. */
export const nodeRadius = (seed, n) => { const def = nodeDef(seed, n.type); return def.solid ? (FOOTPRINT[def.model]?.[n.variant] ?? def.solid) * n.scale : 0; };

const plant = (name, model, cls, restore, count, yieldRange, respawn, solid = 0) => ({ name, model, cls, restore, count, yield: yieldRange, respawn, solid });
const mineral = (name, model, cls, count, yieldRange, respawn, solid, slow = 0) => ({ name, model, cls, restore: 0, count, yield: yieldRange, respawn, solid: solid || 0.5, mined: true, slow });

export const KINDS = {
  ember: { label: 'Ember plain', text: 'Warm orange plains inside a ring of mountains. Stalkers hunt at night.', temp: [17, 15], drain: { o2: 1, water: 1, food: 1 }, hazard: 'cold',
    nodes: {
      oxy: plant('Oxy bloom', 'glowplant', 'air', 35, 150, [1, 2], 240), food: plant('Ember bulb', 'bulb', 'food', 30, 130, [1, 2], 300),
      water: plant('Aqua pod', 'aquapod', 'water', 35, 100, [1, 1], 360, 0.3), crystal: mineral('Crystal', 'crystal', 'gem', 55, [2, 4], 900, 0.5),
      stone: mineral('Ore', 'ore', 'ore', 90, [1, 2], 1200, 0.5, 3.2) },
    big: { model: 'rock', variants: 3, count: 460, radius: 0.8 }, tuft: { model: 'tuft', variants: 3, count: 4200 },
    herd: { kind: 'grazer', herds: 4, size: [3, 5], scale: [0.85, 0.25] }, hunter: { kind: 'stalker', lairs: 6, size: [1, 2] } },
  frost: { label: 'Frost world', text: 'Ice sheets in steps, split by ridges. Blizzards freeze you unless you shelter or stand among woolbacks. Burrowers wait under the snow.',
    temp: [-18, 7], drain: { o2: 1, water: 0.8, food: 1.2 }, hazard: 'blizzard',
    nodes: {
      lichen: plant('Frost lichen', 'lichen', 'air', 30, 85, [1, 2], 300), snowberry: plant('Snowberry', 'snowberry', 'food', 25, 70, [1, 2], 360),
      icemelt: plant('Melt-ice', 'icemelt', 'water', 40, 120, [1, 2], 300, 0.35), cryo: mineral('Cryo crystal', 'cryo', 'gem', 95, [2, 3], 900, 0.5),
      ironice: mineral('Iron-ice', 'ironice', 'ore', 80, [1, 2], 1200, 0.55, 3.2) },
    big: { model: 'icespire', variants: 3, count: 300, radius: 0.7 }, tuft: { model: 'frostgrass', variants: 3, count: 2600 },
    herd: { kind: 'woolback', herds: 5, size: [4, 6], scale: [0.9, 0.2] }, hunter: { kind: 'burrower', lairs: 16, size: [1, 1] } },
  verdant: { label: 'Verdant world', text: 'Jungle hills and mesas, rich in food. After dark the air fills with spores. Lurkers hunt in packs of three, day and night.',
    temp: [24, 6], drain: { o2: 0.7, water: 1, food: 1 }, hazard: 'spores',
    nodes: {
      spore: plant('Air spore', 'sporepod', 'air', 35, 190, [1, 2], 220), gourd: plant('Honey gourd', 'gourd', 'food', 35, 180, [1, 3], 260),
      dew: plant('Dew vine', 'dewvine', 'water', 30, 140, [1, 2], 300, 0.3), resin: mineral('Amber resin', 'resin', 'gem', 45, [1, 3], 1000, 0.45),
      heartwood: mineral('Heartwood', 'heartwood', 'ore', 60, [1, 2], 1200, 0.6, 3.2) },
    big: { model: 'mushtree', variants: 3, count: 380, radius: 0.5 }, tuft: { model: 'fern', variants: 3, count: 1500, extra: { model: 'moss', variants: 3, count: 2600 } },
    herd: { kind: 'hopper', herds: 6, size: [8, 10], scale: [0.9, 0.25] }, hunter: { kind: 'lurker', lairs: 7, size: [3, 3] } },
  ash: { label: 'Ash world', text: 'Craters and lava channels: do not step in the lava. Eruptions rain embers. Spitters keep their distance and spit fire. Water is rare.',
    temp: [38, 9], drain: { o2: 1.1, water: 1.5, food: 1 }, hazard: 'lava',
    nodes: {
      ventmoss: plant('Vent moss', 'ventmoss', 'air', 30, 100, [1, 2], 300, 0.3), cinder: plant('Cinder root', 'cinderroot', 'food', 30, 95, [1, 2], 320),
      steam: plant('Steam cap', 'steamcap', 'water', 25, 45, [1, 1], 420, 0.35), obsidian: mineral('Obsidian', 'obsidian', 'gem', 70, [2, 3], 900, 0.55),
      sulfur: mineral('Sulfur', 'sulfur', 'ore', 170, [1, 3], 1100, 0.5, 3.2) },
    big: { model: 'basalt', variants: 3, count: 360, radius: 0.75 }, tuft: { model: 'ashshrub', variants: 3, count: 1500, extra: { model: 'cinder', variants: 3, count: 2400 } },
    herd: { kind: 'shellback', herds: 5, size: [3, 4], scale: [0.9, 0.2] }, hunter: { kind: 'spitter', lairs: 8, size: [1, 1] } },
};
const KIND_ORDER = ['frost', 'verdant', 'ash', 'ember'];
/** Seeds below 65536 are starting worlds (ember). Above that, bits 16 and 17 name the kind. */
export const kindOf = (seed) => (seed < 65536 ? 'ember' : KIND_ORDER[(seed >>> 16) & 3]);
export const envOf = (seed) => KINDS[kindOf(seed)];
export const seedFor = (kind, n) => ((KIND_ORDER.indexOf(kind) + 4) << 16) | (n & 0xffff);
export const nodeDef = (seed, type) => envOf(seed).nodes[type];
/** Every item that comes out of the ground anywhere, by key: { name, cls, restore, kind }. */
export const NATURAL = Object.fromEntries(Object.entries(KINDS).flatMap(([kind, env]) => Object.entries(env.nodes).map(([key, def]) => [key, { ...def, kind }])));

// ---- the shape of the ground, one function per kind of planet
const ridged = (x, z, f, seed, oct = 3) => 1 - Math.abs(2 * fbm(x * f, z * f, seed, oct) - 1);

const SHAPE = {
  /** Rolling plains. */
  ember: (seed, x, z) => (fbm(x * 0.008, z * 0.008, seed, 4) - 0.5) * 9 + (fbm(x * 0.035, z * 0.035, seed + 7, 2) - 0.5) * 1.1,
  /** Flat ice sheets lying in steps, cut by long sharp ridges you have to walk around. */
  frost: (seed, x, z) => {
    const v = fbm(x * 0.007, z * 0.007, seed, 3) * 9, level = Math.floor(v), edge = smooth((v - level - 0.86) / 0.14);
    const wall = smooth((ridged(x, z, 0.016, seed + 9, 2) - 0.94) / 0.035);
    return (level + edge) * 0.62 - 2.6 + wall * (2.6 + 1.4 * noise2(x * 0.3, z * 0.3, seed + 4));
  },
  /** Close-packed round hills and hollows, with flat-topped mesas standing over them. */
  verdant: (seed, x, z) => {
    const hills = (fbm(x * 0.028, z * 0.028, seed, 2) - 0.5) * 10 + (fbm(x * 0.007, z * 0.007, seed + 2, 2) - 0.5) * 5;
    const mesa = smooth((fbm(x * 0.011, z * 0.011, seed + 5, 2) - 0.64) / 0.025);
    return hills * (1 - mesa * 0.8) + mesa * 5.5;
  },
  /** A field of craters with raised rims, and winding channels that run with lava. */
  ash: (seed, x, z) => {
    let h = (fbm(x * 0.012, z * 0.012, seed, 3) - 0.5) * 4;
    const C = 46, cx = Math.floor(x / C), cz = Math.floor(z / C);
    for (let i = cx - 1; i <= cx + 1; i++) for (let j = cz - 1; j <= cz + 1; j++) {
      const r1 = noise2(i * 7.3, j * 3.1, seed + 31), r2 = noise2(i * 2.7, j * 9.2, seed + 32), r3 = noise2(i * 5.9, j * 6.4, seed + 33);
      if (r3 < 0.42) continue;                                        // not every cell has a crater
      const R = 7 + r3 * 11, d = Math.hypot(x - (i + 0.2 + r1 * 0.6) * C, z - (j + 0.2 + r2 * 0.6) * C) / R;
      if (d < 1) h += -2.6 + 4.4 * d * d; else if (d < 1.7) h += 1.8 * (1 - smooth((d - 1) / 0.7));
    }
    return h - smooth((ridged(x, z, 0.011, seed + 8, 2) - 0.9) / 0.08) * 3.4;
  },
};

export function heightAt(seed, x, z) {
  const r = Math.hypot(x, z), kind = kindOf(seed);
  let h = SHAPE[kind](seed, x, z) * smooth((r - 6) / 30);              // a flat landing site in the middle
  if (kind !== 'ember') h += (1 - smooth((r - 6) / 30)) * 0.02;        // keep the landing site clear of lava and steps
  const ridge = 1 - Math.abs(2 * fbm(x * 0.009, z * 0.009, seed + 3, 3) - 1);                // sharp crests
  h += smooth((r - 222) / 70) * (9 + 80 * ridge * ridge);                                    // the mountain ring
  return h;
}
/** Is this spot under lava? Only on ash worlds, and never at the landing site or in the mountains. */
export const lavaAt = (seed, x, z) => kindOf(seed) === 'ash' && Math.hypot(x, z) < PLAY_RADIUS + 10 && heightAt(seed, x, z) < LAVA_LEVEL;

/** Is this a sensible place to put something: not in lava, not on a wall or a cliff edge. Ember plains are always fine. */
export function standable(seed, x, z, reach = 1.6) {
  if (kindOf(seed) === 'ember') return true;
  const h = heightAt(seed, x, z);
  if (lavaAt(seed, x, z) || (kindOf(seed) === 'ash' && h < LAVA_LEVEL + 0.5)) return false;
  for (const [dx, dz] of [[reach, 0], [-reach, 0], [0, reach], [0, -reach]]) if (Math.abs(heightAt(seed, x + dx, z + dz) - h) > 0.85) return false;
  return true;
}

export function generate(seed) {
  const rand = rng(seed), env = envOf(seed);
  const nodes = [];
  const spot = (rMin, rMax) => {
    for (let tries = 0; ; tries++) {
      const a = rand() * Math.PI * 2, r = Math.sqrt(rMin * rMin + rand() * (rMax * rMax - rMin * rMin));
      const x = Math.cos(a) * r, z = Math.sin(a) * r;
      if (tries > 30 || (standable(seed, x, z) && Math.hypot(x - POD.x, z - POD.z) > 3.5)) return [x, z];
    }
  };
  for (const [type, def] of Object.entries(env.nodes)) {
    for (let i = 0; i < def.count; i++) {
      // the first few of each kind are close to the landing site so a new arrival can find them
      const [x, z] = i < 4 ? spot(7, 28) : spot(20, PLAY_RADIUS - 8);
      nodes.push({ id: nodes.length, type, x, z, rot: rand() * 6.283, scale: 0.85 + rand() * 0.4,
        variant: Math.floor(rand() * 2), readyAt: 0 });
    }
  }
  const creatures = [];
  for (let h = 0; h < env.herd.herds; h++) {
    const [hx, hz] = h === 0 ? spot(30, 45) : spot(50, 170);
    const n = env.herd.size[0] + Math.floor(rand() * (env.herd.size[1] - env.herd.size[0] + 1));
    for (let i = 0; i < n; i++) {
      creatures.push({ id: creatures.length, kind: env.herd.kind, herd: h, homeX: hx, homeZ: hz,
        x: hx + (rand() - 0.5) * 22, z: hz + (rand() - 0.5) * 22, yaw: rand() * 6.283,
        state: 'idle', timer: rand() * 6, tx: hx, tz: hz, speed: 0, scale: env.herd.scale[0] + rand() * env.herd.scale[1] });
    }
  }
  return { nodes, creatures };
}

// Big scenery (rocks, ice spires, mushroom trees, basalt columns) is fixed by the seed, so it is worked out when needed and never saved.
const rockCache = new Map();
export function rocks(seed) {
  if (rockCache.has(seed)) return rockCache.get(seed);
  const rand = rng(seed + 5), list = [], big = envOf(seed).big, ember = kindOf(seed) === 'ember';
  for (let i = 0; i < big.count; i++) {
    const a = rand() * Math.PI * 2, r = 9 + Math.sqrt(rand()) * (PLAY_RADIUS + 5), k = rand();
    const scale = ember ? (k > 0.93 ? 1.8 + k * 1.6 : 0.25 + k * 0.9) : 0.7 + k * 0.7;
    const rock = { x: Math.cos(a) * r, z: Math.sin(a) * r, rot: rand() * 6.283, scale, variant: Math.floor(rand() * big.variants),
      radius: 0 };
    const reach = FOOTPRINT[big.model][rock.variant] * scale;
    rock.radius = reach >= STEP_OVER ? reach : 0;                                                  // small stones can be stepped over
    if (ember || standable(seed, rock.x, rock.z, 1)) list.push(rock);
  }
  rockCache.set(seed, list);
  return list;
}

/** The hunters of this planet and where they start. Their own random stream, so adding them moved nothing else. */
export function predators(seed) {
  const rand = rng(seed + 77), list = [], hunter = envOf(seed).hunter;
  for (let l = 0; l < hunter.lairs; l++) {
    let lx = 0, lz = 0;
    for (let tries = 0; tries < 30; tries++) {
      const a = rand() * Math.PI * 2, r = (hunter.kind === 'burrower' ? 45 : 95) + rand() * (hunter.kind === 'burrower' ? 150 : 95);
      lx = Math.cos(a) * r; lz = Math.sin(a) * r;
      if (standable(seed, lx, lz)) break;
    }
    for (let i = 0, n = hunter.size[0] + Math.floor(rand() * (hunter.size[1] - hunter.size[0] + 1)); i < n; i++) {
      list.push({ id: list.length, kind: hunter.kind, lair: l, mate: i, lairX: lx, lairZ: lz, x: lx + (rand() - 0.5) * 10, z: lz + (rand() - 0.5) * 10,
        yaw: rand() * 6.283, state: hunter.kind === 'burrower' ? 'buried' : 'idle', timer: rand() * 5, tx: lx, tz: lz, speed: 0, hp: 60, cooldown: 0, bit: false, chase: 0, respawnAt: 0, scale: 0.95 + rand() * 0.2 });
    }
  }
  return list;
}

const PLANET_NAMES = ['Kessari', 'Vohl', 'Tarn', 'Ysolde', 'Brakka', 'Nerith', 'Oru', 'Calder'];
/** The star system a game is played in: the starting world and three others, one of each other kind. Orbit decides how far apart they are. */
export function makePlanets(seed) {
  const rand = rng(seed + 4242), names = [...PLANET_NAMES];
  const pick = () => names.splice(Math.floor(rand() * names.length), 1)[0];
  const others = [['verdant', 2], ['frost', 3], ['ash', 0]];
  return [{ id: 0, name: pick(), seed, kind: kindOf(seed), orbit: 1 },
    ...others.map(([kind, orbit], i) => ({ id: i + 1, name: pick(), seed: seedFor(kind, Math.floor(rand() * 60000) + 1), kind, orbit }))];
}

// ---- places to discover. Fixed by the seed (never saved); what you have opened is saved.
// solid: how wide each blocks the way. The altar has a ring of pillars instead of one solid middle.
export const SITE_TYPES = {
  wreck: { name: 'Wreck', count: 6, solid: 2.2, verb: 'Search' },
  crate: { name: 'Supply crate', count: 14, solid: 0.6, verb: 'Open' },
  ruin: { name: 'Ruins', count: 4, solid: 1.6, verb: 'Study' },
  outpost: { name: 'Abandoned outpost', count: 3, solid: 2.2, verb: 'Search' },
  geyser: { name: 'Crystal geyser', count: 5, solid: 1.3, verb: 'Mine' },
  altar: { name: 'Signal altar', count: 1, solid: 0, verb: 'Take the shard', ring: 5.2, pillar: 0.6 },
};
const siteCache = new Map();
export function sites(seed) {
  if (siteCache.has(seed)) return siteCache.get(seed);
  const rand = rng(seed + 9001), list = [], lairs = predators(seed);
  const clear = (x, z, gap) => standable(seed, x, z, 2.5) && Math.hypot(x - POD.x, z - POD.z) > 12 && Math.hypot(x, z) > 25
    && !list.some((s) => Math.hypot(s.x - x, s.z - z) < gap) && !lairs.some((l) => Math.hypot(l.lairX - x, l.lairZ - z) < 18)
    && !rocks(seed).some((k) => (k.radius || gap === 30) && Math.hypot(k.x - x, k.z - z) < (gap === 30 ? 16 + (k.radius || 1) : k.radius + 3));   // the altar gets an open arena for its fight
  for (const [type, def] of Object.entries(SITE_TYPES)) {
    for (let i = 0; i < def.count; i++) {
      for (let tries = 0; tries < (type === 'altar' ? 400 : 60); tries++) {
        const far = type === 'altar', a = rand() * Math.PI * 2, r = far ? 150 + rand() * 40 : 30 + Math.sqrt(rand()) * (PLAY_RADIUS - 45);
        const x = Math.cos(a) * r, z = Math.sin(a) * r;
        if (!clear(x, z, far ? 30 : 24)) continue;
        list.push({ id: list.length, type, x, z, rot: rand() * 6.283, variant: Math.floor(rand() * 2) });
        break;
      }
    }
  }
  siteCache.set(seed, list);
  return list;
}
/** The altar's pillars, which block the way; its middle is open so you can reach the shard. */
export const altarPillars = (site) => Array.from({ length: 6 }, (_, i) => { const a = site.rot + i * Math.PI / 3; return { x: site.x + Math.sin(a) * SITE_TYPES.altar.ring, z: site.z + Math.cos(a) * SITE_TYPES.altar.ring }; });
