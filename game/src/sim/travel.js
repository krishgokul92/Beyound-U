// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// Travel between the worlds. Every rocket can fly the jump route: one jump for each orbit between the two worlds, a game
// day each. Two wormholes, fixed by the seed, join worlds far apart: a quarter of a day and little fuel, but they open
// only two days in three and the flight through is rough. What a flight does to you (hull lost, salvage picked up) is
// decided by how it was flown; a flight you skip comes through clean on the jump route and takes an average beating in
// a wormhole. Attacks never use wormholes: an army takes the jump route, so its warning time is always the full journey.
// Earth is at Sol, across the galaxy: the only way there is the crossing, three long jumps the Earth Engine makes possible.
import { rng } from './noise.js';
import { DAY_LENGTH, itemsFor, isClass } from './sim.js';
import { atSol, vaelOf } from './world.js';

export const JUMP = { fuel: 4, fuelEach: 3, food: 2, foodEach: 2 };            // fuel 4 + 3 a jump; food 2 + 2 a jump
export const WORMHOLE = { period: 3, open: 2, days: 0.25, fuel: 3, food: 1 };  // open 2 days in every 3
/** Between Vael and Sol, either way: three jumps across the core, two game days. Only with the Earth Engine aboard. */
export const CROSSING = { jumps: 3, days: 2, fuel: 12, food: 4 };
/** How a flight lands on you. hurt: health lost for each point of hull lost. repair: real seconds of repairs for each point. */
export const FLIGHT = { hurt: 0.4, repair: 6, minDamage: 5, skipWormhole: [45, 85],
  salvage: [['ore', 2, 30], ['gem', 2, 30], ['fuel', 1, 20], ['flare', 1, 10], ['medkit', 1, 10]] };   // [what, how many, weight]

/** Is the way between these two worlds the crossing between the stars? */
export const crossing = (planets, a, b) => atSol(planets[a]) !== atSol(planets[b]);
/** Jumps between two worlds: one for each orbit apart, at least one; the crossing to Sol is three. */
export const jumpsBetween = (planets, a, b) => (crossing(planets, a, b) ? CROSSING.jumps : Math.max(1, Math.abs(planets[a].orbit - planets[b].orbit)));
/** Game days a journey takes by the way an army flies it (never a wormhole). */
export const daysBetween = (planets, a, b) => (crossing(planets, a, b) ? CROSSING.days : jumpsBetween(planets, a, b));

/** The system's two wormholes. One always joins the two worlds furthest apart; the other joins a pair two orbits apart. */
export function wormholes(planets) {
  planets = vaelOf(planets);
  const r = rng(planets[0].seed + 9191), pairs = [];
  for (let a = 0; a < planets.length; a++) for (let b = a + 1; b < planets.length; b++) pairs.push([a, b, Math.abs(planets[a].orbit - planets[b].orbit)]);
  const far = Math.max(...pairs.map((p) => p[2])), first = pairs.find((p) => p[2] === far);
  const second = pairs.filter((p) => p !== first && p[2] === far - 1);
  const pick = second.length ? second[Math.floor(r() * second.length)] : pairs.find((p) => p !== first);
  return [first, pick].map(([a, b], i) => ({ id: i, a, b, phase: r() * WORMHOLE.period }));
}
/** Is a wormhole open now, and how many seconds until that changes. */
export function wormholeState(s, w) {
  const t = (s.time / DAY_LENGTH + w.phase) % WORMHOLE.period;
  return t < WORMHOLE.open ? { open: true, change: (WORMHOLE.open - t) * DAY_LENGTH } : { open: false, change: (WORMHOLE.period - t) * DAY_LENGTH };
}
export const wormholeBetween = (s, a, b) => wormholes(s.planets).find((w) => (w.a === a && w.b === b) || (w.a === b && w.b === a)) || null;

/** The ways to fly from here to `to`: always the jump route, and a wormhole if one joins the two. */
export function routesTo(s, to, from = s.planet) {
  if (crossing(s.planets, from, to)) return [{ kind: 'crossing', ...CROSSING }];
  const jumps = jumpsBetween(s.planets, from, to);
  const list = [{ kind: 'jump', jumps, days: jumps, fuel: JUMP.fuel + JUMP.fuelEach * jumps, food: JUMP.food + JUMP.foodEach * jumps }];
  const w = wormholeBetween(s, from, to);
  if (w) list.push({ kind: 'wormhole', jumps: 0, days: WORMHOLE.days, fuel: WORMHOLE.fuel, food: WORMHOLE.food, ...wormholeState(s, w) });
  return list;
}
export const routeKey = (a, b, kind) => `${Math.min(a, b)}-${Math.max(a, b)}-${kind}`;
/** A route you have flown once can be skipped after that. */
export const flown = (s, a, b, kind) => (s.stats.routes || []).includes(routeKey(a, b, kind));

/** Your rocket where you stand, finished or not. */
export const rocketHere = (s, dist = 8) => s.buildings.find((b) => b.type === 'rocket' && Math.hypot(b.x - s.player.x, b.z - s.player.z) < dist) || null;

/**
 * What a flight did, put to the world you landed on: hull lost hurts you and keeps the rocket in repair for a while
 * (6 real seconds for each point); salvage from the jump fields comes into your pack. `flight` is what the flight
 * sequence reports ({ hull, salvage, skipped }); null or skipped means the flight was not flown.
 */
export function applyFlight(s, route, flight, rocket, rand) {
  const flewIt = flight && !flight.skipped;
  const [lo, hi] = FLIGHT.skipWormhole;
  let hull = flewIt ? flight.hull : route.kind === 'wormhole' ? lo + rand() * (hi - lo) : 100;
  hull = Math.max(0, Math.min(100, Math.round(hull)));
  const lost = 100 - hull, repair = lost >= FLIGHT.minDamage ? Math.round(lost * FLIGHT.repair) : 0;
  if (lost) s.player.health = Math.max(5, Math.round(s.player.health - lost * FLIGHT.hurt));
  if (repair && rocket) { rocket.doneAt = s.clock + repair; rocket.repair = true; }
  const got = {}, total = FLIGHT.salvage.reduce((n, k) => n + k[2], 0);
  for (let i = 0; i < (flewIt ? Math.max(0, Math.floor(flight.salvage || 0)) : 0); i++) {
    let roll = rand() * total, entry = FLIGHT.salvage[0];
    for (const k of FLIGHT.salvage) { if ((roll -= k[2]) < 0) { entry = k; break; } }
    const key = isClass(entry[0]) ? itemsFor(s, entry[0])[0] : entry[0];
    s.player.inventory[key] = (s.player.inventory[key] || 0) + entry[1];
    got[key] = (got[key] || 0) + entry[1];
  }
  return { route: route.kind, hull, lost, repair, got, skipped: !flewIt };
}
