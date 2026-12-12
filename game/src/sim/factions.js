// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// The rival factions from Earth, and who holds which planet. A warden's shard is control of its planet.
// Factions race you to the wardens, attack the planets you hold (always announced, always with time to prepare),
// and hold the altars they take until you take them back. Game rules only: no drawing.
import { heartOf, kindOf, POD } from './world.js';
import { DAY_LENGTH, roll, ready, BUILDINGS } from './sim.js';
import { FEUD } from './society.js';
import { daysBetween as journeyDays } from './travel.js';

/** The three groups that left Earth with you, each landed on a world of its own. */
export const FACTIONS = [
  { name: 'Ardent Covenant', color: '#ff6b4a', emblem: 'flame', leader: 'Marshal Ione Vex', motto: 'Earth burned. We will not.' },
  { name: 'Meridian Concord', color: '#9a86ff', emblem: 'ring', leader: 'Speaker Adaeze Kord', motto: 'Order first. Then air.' },
  { name: 'Thornwell Union', color: '#5ad17b', emblem: 'leaf', leader: 'Steward Sabin Roe', motto: 'What grows is ours.' },
];
export const SIEGE = {
  warnDays: 1,          // an attack is never announced less than one game day before it lands
  hold: 60,             // seconds the attackers must hold the altar ring with none of your defenders near
  ring: 8,              // how close to the altar counts as holding it
  guard: 12,            // how close a defender must be to contest it
  giveUp: 300,          // seconds before a stalled assault gives up
  safe: 3600,           // seconds of play a newly claimed planet is protected
  cooldown: 2.5,        // game days between a faction's attacks
  claimDay: [4, 7, 10], // the game day each faction beats its own world's warden, if you have not
  homeless: 2,          // a faction holding no world attacks half as often
};

export const newFactions = (planets) => FACTIONS.map((f, id) => ({ id, home: planets[id + 1] ? planets[id + 1].id : 0, standing: -20, status: 'rival', strength: 4,
  claimAt: SIEGE.claimDay[id] * DAY_LENGTH, nextAttack: (SIEGE.claimDay[id] + 2) * DAY_LENGTH, attacks: 0, wins: 0 }));
export const newControl = (planets) => Object.fromEntries(planets.map((p) => [p.id, { owner: null, since: 0, safeUntil: 0 }]));

export const ownerOf = (s, planet = s.planet) => (s.control && s.control[planet] ? s.control[planet].owner : null);
export const youHold = (s, planet = s.planet) => ownerOf(s, planet) === 'you';
export const factionOf = (s, id) => (typeof id === 'number' ? { ...FACTIONS[id], ...s.factions[id] } : null);
export const heldBy = (s, owner) => s.planets.filter((p) => ownerOf(s, p.id) === owner).map((p) => p.id);
/** The days a journey between two planets takes (as travel does): the gap between their orbits, at least one. */
// an army flies the jump route (never a wormhole), so the warning is the whole journey, and never less than a day
const daysBetween = (s, a, b) => Math.max(SIEGE.warnDays, journeyDays(s.planets, a, b));
const altarOf = (seed) => heartOf(seed);                     // the altar, or on Earth the Engine
const worldOf = (s, planet) => (planet === s.planet ? s : s.worlds[planet]);

// ---------------------------------------------------------------- claiming
/** You took the shard: the planet is yours, protected for an hour of play. */
export function claim(s, planet = s.planet) {
  s.control[planet] = { owner: 'you', since: s.time, safeUntil: s.played + SIEGE.safe };
  const w = worldOf(s, planet);
  if (w) for (const b of w.buildings) delete b.seized;
  const kind = s.planets[planet].kind;
  if (s.planets[planet].star !== 'sol' && !s.story.fragments.includes(kind)) s.story.fragments.push(kind);      // Earth has no shard: holding it is the prize
  s.events.push({ type: 'claimed', planet, count: s.story.fragments.length });
}

/** A faction took the planet: its shard goes to them, and what you built there stops working until you take it back. */
function lose(s, planet, fid) {
  s.control[planet] = { owner: fid, since: s.time, safeUntil: 0 };
  const kind = s.planets[planet].kind;
  s.story.fragments = s.story.fragments.filter((k) => k !== kind);
  if (s.story.step === 'assemble') s.story.step = 'signal';
  const w = worldOf(s, planet);
  if (w) {
    for (const b of w.buildings) if (b.type !== 'rocket') b.seized = true;
    if (w.boss) Object.assign(w.boss, { state: 'dead', hp: 0, under: false, attack: null });
  }
  s.factions[fid].wins++;
  s.factions[fid].strength += 2;
  s.events.push({ type: 'planetlost', planet, faction: fid, name: FACTIONS[fid].name });
}

/** On landing (or when a faction takes a world you are not on): the warden of a held world is gone, and its holders stand at the altar. */
export function applyControl(s) {
  const owner = ownerOf(s);
  if (typeof owner === 'number' && s.boss && s.boss.state !== 'dead') Object.assign(s.boss, { state: 'dead', hp: 0, under: false, attack: null });
  if (typeof owner === 'number') garrison(s, owner); else disband(s);
}

// ---------------------------------------------------------------- the faction's people on this planet
/** The colony record standing for a faction's troops on the current planet. Made the first time they are needed. */
function troopsOf(s, fid) {
  let col = s.colonies.find((c) => c.faction === fid);
  if (!col) {
    const altar = altarOf(s.seed), id = s.colonies.length;
    col = { id, name: FACTIONS[fid].name, color: FACTIONS[fid].color, faction: fid, raider: true, x: altar ? altar.x : 0, z: altar ? altar.z : 0, rot: 0, standing: -100, status: 'enemy', met: true, stock: 0, level: 3 };
    s.colonies.push(col);
    for (const row of s.relations) row.push(-100);
    s.relations.push(s.colonies.map((k) => (k === col ? 0 : -100)));
  }
  col.status = s.factions[fid].status === 'pact' ? 'neutral' : 'enemy';
  return col;
}
const members = (s, col) => s.colonists.filter((c) => c.colony === col.id && c.state !== 'away');
const armed = (s, col) => members(s, col).filter((c) => c.state !== 'down');
export const TROOPER_HP = 60;                    // three blaster shots
export const TROOPER = { damage: 5, cooldown: 1.6 };    // what one does to you: many of them hurt, one alone does not
const squad = (strength) => Math.max(2, Math.min(6, Math.round(strength / 2.5)));
// the final siege on Earth is the biggest fight there is: every army comes in full
const finalSquad = (strength) => Math.max(5, Math.min(10, Math.round(strength / 2)));
/** Bring `n` of a faction's people in. `at`: where they land; they walk to their posts round the altar. */
function deploy(s, col, n, at, state) {
  const altar = altarOf(s.seed);
  let made = 0;
  for (const c of s.colonists) if (c.colony === col.id && c.state === 'away' && made < n) { Object.assign(c, place(at, made, altar, state)); made++; }
  while (made < n) { s.colonists.push({ id: s.colonists.length, colony: col.id, name: 'Trooper', ...place(at, made, altar, state), yaw: 0, timer: 0, node: -1, carry: 0, speed: 0, fireCooldown: 0, say: '', sayT: 0, greetT: 0 }); made++; }
}
const place = (at, i, altar, state) => { const a = i * 2.1, r = 3 + (i % 3); return { x: at.x + Math.sin(a) * 2, z: at.z + Math.cos(a) * 2, tx: altar.x + Math.sin(a) * r, tz: altar.z + Math.cos(a) * r, state, hp: TROOPER_HP }; };
/** A held world: its holders keep watch over the altar. */
function garrison(s, fid) {
  const col = troopsOf(s, fid), want = squad(s.factions[fid].strength) + 1;            // a held altar is guarded a little better than an attack party
  const have = armed(s, col).length;
  if (have < want && !s.attacks.some((a) => a.target === s.planet && a.state === 'siege')) { const altar = altarOf(s.seed); deploy(s, col, want - have, { x: altar.x + 3, z: altar.z + 3 }, 'loot'); }
}
function disband(s) { for (const col of s.colonies) if (col.faction !== undefined && !s.attacks.some((a) => a.by === col.faction && a.target === s.planet && a.state === 'siege')) for (const c of s.colonists) if (c.colony === col.id) c.state = 'away'; }

// ---------------------------------------------------------------- your defence of a planet
/** How strong a planet's standing defence is around its altar, with nobody at the controls (for attacks you are not there for). */
export function planetDefence(s, planet) {
  const w = worldOf(s, planet);
  if (!w) return 0;
  const altar = altarOf(w.seed), near = (b, r) => Math.hypot(b.x - altar.x, b.z - altar.z) < r, live = (b) => !b.seized && (w === s ? ready(s, b) : (b.doneAt || 0) <= s.clock);
  const turrets = w.buildings.filter((b) => b.type === 'turret' && live(b) && near(b, 34)).reduce((n, b) => n + 2 + ((b.level || 1) - 1), 0);
  const walls = Math.min(4, w.buildings.filter((b) => b.type === 'wall' && live(b) && near(b, 34)).length * 0.5);
  const pc = w.colonies.find((c) => c.player);
  const guards = w.colonists.filter((c) => c.colony === pc.id && c.guard && c.state !== 'down' && c.state !== 'away' && c.order && c.order.kind === 'hold' && Math.hypot(c.order.x - altar.x, c.order.z - altar.z) < 16).length * 2;
  return turrets + walls + guards;
}
export const planetShielded = (s, planet) => { const w = worldOf(s, planet); return !!w && s.clock < w.shieldUntil && w.buildings.some((b) => b.type === 'shieldgen' && !b.seized && (b.doneAt || 0) <= s.clock); };

// ---------------------------------------------------------------- attacks
/** A faction sets out for one of your planets. Announced now; it lands after the journey, never sooner than a day. */
function launch(s, fid, target) {
  const f = s.factions[fid], days = daysBetween(s, f.home, target);
  const a = { id: (s.attacks.reduce((m, k) => Math.max(m, k.id), -1) + 1), by: fid, target, strength: Math.round(f.strength), launched: s.time, arrivesAt: s.time + days * DAY_LENGTH, state: 'enroute', progress: 0, t: 0 };
  s.attacks.push(a);
  f.attacks++;
  s.events.push({ type: 'attackannounced', faction: fid, name: FACTIONS[fid].name, target, planet: s.planets[target].name, arrivesAt: a.arrivesAt, strength: a.strength });
  return a;
}
/**
 * Earth breathes and every faction not in a pact with you sets out for it at once: the final siege. Announced now, landing
 * `after` game seconds from now (never less than the crossing takes), one army `gap` seconds after another. Returns the attacks.
 */
export function launchFinal(s, target, after, gap) {
  const coming = s.factions.filter((f) => f.status !== 'pact');
  for (const a of s.attacks) if (a.by !== 'you' && a.state === 'enroute') a.state = 'done';          // everything else is called off: Earth is what matters now
  const days = Math.max(after / DAY_LENGTH, ...coming.map((f) => daysBetween(s, f.home, target)));
  return coming.map((f, i) => {
    const a = { id: (s.attacks.reduce((m, k) => Math.max(m, k.id), -1) + 1), by: f.id, target, strength: Math.round(f.strength * 1.25) + 2, launched: s.time,
      arrivesAt: s.time + days * DAY_LENGTH + i * gap, state: 'enroute', progress: 0, t: 0, final: true, wave: i, gap };
    s.attacks.push(a); f.attacks++;
    f.nextAttack = Math.max(f.nextAttack, a.arrivesAt + SIEGE.cooldown * DAY_LENGTH);
    return a;
  });
}
/** You declare an assault on a planet a faction holds. They are warned as you would be, and reinforce. */
export function declareAssault(s, target) {
  const fid = ownerOf(s, target);
  if (typeof fid !== 'number' || s.attacks.some((a) => a.by === 'you' && a.target === target && a.state !== 'done')) return false;
  const f = s.factions[fid];
  f.status = 'war'; f.standing = Math.min(f.standing, -60); f.strength += 1;
  const days = daysBetween(s, s.planet, target);
  s.attacks.push({ id: (s.attacks.reduce((m, k) => Math.max(m, k.id), -1) + 1), by: 'you', target, faction: fid, launched: s.time, arrivesAt: s.time + SIEGE.warnDays * DAY_LENGTH, state: 'enroute', progress: 0, t: 0, days });
  s.events.push({ type: 'assaultdeclared', faction: fid, name: FACTIONS[fid].name, target, planet: s.planets[target].name, opensAt: s.time + SIEGE.warnDays * DAY_LENGTH });
  if (target === s.planet) applyControl(s);
  return true;
}
/** The planet of yours a faction would go for: the one with the weakest defence that is not protected or shielded. */
function weakest(s) {
  return heldBy(s, 'you').filter((p) => s.played >= s.control[p].safeUntil && !planetShielded(s, p))
    .sort((a, b) => planetDefence(s, a) - planetDefence(s, b))[0];
}

/** Every tick: factions grow, race you to their wardens, and come for your planets; announced attacks land; sieges are fought. */
export function updateFactions(s, dt) {
  if (!s.factions) return;
  for (const f of s.factions) {
    f.strength += dt / DAY_LENGTH * (0.6 + 0.35 * heldBy(s, f.id).length);
    // the race: a faction beats its own world's warden on its day, unless you are there fighting for it
    if (ownerOf(s, f.home) === null && s.time >= f.claimAt) {
      const w = worldOf(s, f.home);
      if (s.planet === f.home || (w && w.boss && w.boss.state === 'dead')) f.claimAt = s.time + DAY_LENGTH;
      else { s.control[f.home] = { owner: f.id, since: s.time, safeUntil: 0 }; if (w && w.boss) w.boss.state = 'dead'; s.events.push({ type: 'factionclaim', faction: f.id, name: FACTIONS[f.id].name, planet: f.home, world: s.planets[f.home].name }); }
    }
    // attacks: one at a time against you, never while you are protected, never in a pact. A faction with no world of its own
    // still comes, from its ships in orbit over its home world, but less often
    if (f.status !== 'pact' && s.time >= f.nextAttack && !s.attacks.some((a) => a.by !== 'you' && a.state !== 'done')) {
      const target = weakest(s), homeless = !heldBy(s, f.id).length;
      if (target !== undefined) { launch(s, f.id, target); f.nextAttack = s.time + SIEGE.cooldown * DAY_LENGTH * (f.status === 'war' ? 0.7 : 1) * (homeless ? SIEGE.homeless : 1); }
      else f.nextAttack = s.time + DAY_LENGTH * 0.25;
    }
  }
  driftStanding(s, dt);
  for (const a of s.attacks) if (a.state !== 'done') (a.by === 'you' ? updateAssault : updateAttack)(s, a, dt);
  for (let i = s.attacks.length - 1; i >= 0; i--) if (s.attacks[i].state === 'done' && s.time - s.attacks[i].arrivesAt > DAY_LENGTH * 3) s.attacks.splice(i, 1);
  if (typeof ownerOf(s) === 'number' && s.player.dead <= 0) garrison(s, ownerOf(s));
}

function updateAttack(s, a, dt) {
  const f = s.factions[a.by];
  if (a.state === 'enroute') {
    if (s.time < a.arrivesAt) return;
    if (ownerOf(s, a.target) !== 'you') { a.state = 'done'; return; }                     // it is not yours any more: nothing to take
    if (planetShielded(s, a.target) && !a.final) return finish(s, a, true, 'shield');        // a raised shield turns them away; the final siege comes through it
    if (a.target !== s.planet) return finish(s, a, planetDefence(s, a.target) >= a.strength, 'defence');   // a world you are not on: your standing defence decides
    // you are here: they land and march on the altar
    const col = troopsOf(s, a.by), altar = altarOf(s.seed), ang = Math.atan2(s.player.x - altar.x, s.player.z - altar.z) + Math.PI + (a.final ? a.wave * 2.1 : 0);   // the final siege comes from every side
    a.landing = { x: altar.x + Math.sin(ang) * 46, z: altar.z + Math.cos(ang) * 46 };
    deploy(s, col, a.final ? finalSquad(a.strength) : squad(a.strength), { x: a.landing.x - Math.sin(ang) * 3.6, z: a.landing.z - Math.cos(ang) * 3.6 }, 'raid');   // down the lander's ramp, which faces the altar
    a.state = 'siege'; a.t = 0; a.progress = 0;
    s.events.push({ type: 'siegestart', faction: a.by, name: FACTIONS[a.by].name, x: a.landing.x, z: a.landing.z });
    return;
  }
  // the siege at the altar
  if (ownerOf(s, a.target) !== 'you') { a.state = 'done'; return; }                       // someone else took it first (the final siege on Earth)
  if (a.target !== s.planet) return finish(s, a, planetDefence(s, a.target) >= a.strength, 'defence');   // you left mid-fight
  const col = troopsOf(s, a.by), altar = altarOf(s.seed), troops = armed(s, col);
  a.t += dt;
  for (const c of troops) if (c.state === 'raid' && Math.hypot(c.x - altar.x, c.z - altar.z) < SIEGE.ring - 1) c.state = 'loot';
  if (!troops.length) return finish(s, a, true, 'fought');
  if (a.t > SIEGE.giveUp) return finish(s, a, true, 'gaveup');
  const holding = troops.some((c) => Math.hypot(c.x - altar.x, c.z - altar.z) < SIEGE.ring);
  const contested = defendersNear(s, altar);
  a.progress = holding && !contested ? a.progress + dt : Math.max(0, a.progress - dt * 2);
  if (a.progress >= SIEGE.hold) { lose(s, a.target, a.by); a.state = 'done'; for (const c of troops) c.state = 'loot'; }
  void f;
}
/** Anyone of yours close enough to the altar to stop it being taken: you, or your guards. */
function defendersNear(s, altar) {
  const p = s.player, pc = s.colonies.find((c) => c.player);
  if (p.dead <= 0 && !p.driving && Math.hypot(p.x - altar.x, p.z - altar.z) < SIEGE.guard) return true;
  return s.colonists.some((c) => c.colony === pc.id && c.guard && c.state !== 'down' && c.state !== 'away' && Math.hypot(c.x - altar.x, c.z - altar.z) < SIEGE.guard);
}
function finish(s, a, held, how) {
  a.state = 'done';
  const f = s.factions[a.by];
  if (held) {
    f.strength = Math.max(3, f.strength * 0.6);
    for (const c of s.colonists) if (s.colonies[c.colony].faction === a.by && (c.state === 'raid' || c.state === 'loot') && ownerOf(s) !== a.by) c.state = 'away';
    s.stats.repelled = (s.stats.repelled || 0) + 1;
    s.events.push({ type: 'repelled', faction: a.by, name: FACTIONS[a.by].name, planet: s.planets[a.target].name, how });
  } else lose(s, a.target, a.by);
}

/** Your assault on a held planet: once it opens, hold their altar ring for a minute with none of their people near it. */
function updateAssault(s, a, dt) {
  const fid = a.faction;
  if (ownerOf(s, a.target) !== fid) { a.state = 'done'; return; }
  if (s.time < a.arrivesAt || s.planet !== a.target) return;
  if (a.state === 'enroute') { a.state = 'siege'; s.events.push({ type: 'assaultopen', faction: fid, name: FACTIONS[fid].name, planet: s.planets[a.target].name }); }
  const altar = altarOf(s.seed), col = troopsOf(s, fid), p = s.player;
  const theirs = armed(s, col).some((c) => Math.hypot(c.x - altar.x, c.z - altar.z) < SIEGE.guard);
  const ours = defendersNear(s, altar) && (p.dead <= 0 && Math.hypot(p.x - altar.x, p.z - altar.z) < SIEGE.ring || s.colonists.some((c) => s.colonies[c.colony].player && c.guard && c.state !== 'down' && c.state !== 'away' && Math.hypot(c.x - altar.x, c.z - altar.z) < SIEGE.ring));
  a.progress = ours && !theirs ? a.progress + dt : Math.max(0, a.progress - dt * 2);
  if (a.progress >= SIEGE.hold) {
    a.state = 'done';
    const f = s.factions[fid];
    f.strength = Math.max(3, f.strength * 0.7);
    for (const c of s.colonists) if (c.colony === col.id) c.state = 'away';
    claim(s, a.target);
    s.stats.retaken = (s.stats.retaken || 0) + 1;
    s.events.push({ type: 'retaken', faction: fid, name: FACTIONS[fid].name, planet: s.planets[a.target].name });
  }
}

/** The attack or assault that matters on this planet right now, for the guide and the screen. */
export const activeAttack = (s) => s.attacks.filter((a) => a.state !== 'done').sort((x, y) => (x.target === s.planet ? -1 : 0) - (y.target === s.planet ? -1 : 0) || x.arrivesAt - y.arrivesAt)[0] || null;

/** Coming back after time away: nothing lands while you were gone. Attackers that arrived wait, and the warning starts again. */
export function holdWhileAway(s) {
  for (const a of s.attacks || []) if (a.state === 'enroute' && a.by !== 'you' && a.arrivesAt <= s.time) { a.arrivesAt = s.time + SIEGE.warnDays * DAY_LENGTH + (a.final ? a.wave * (a.gap || 20) : 0); s.events.push({ type: 'attackwaiting', faction: a.by, name: FACTIONS[a.by].name, planet: s.planets[a.target].name, arrivesAt: a.arrivesAt }); }
}
export { FEUD, POD, BUILDINGS, kindOf, roll };

// ---------------------------------------------------------------- dealing with a faction
// Standing runs from -100 (war to the end) to 100. A pact (at 50 or more) stops their attacks while it lasts; it wears thin
// over time, and ends if standing falls below 20. A war you declare (or an assault) makes them come sooner; a truce ends it.
import { ITEMS, NATURAL_OF, PRICES_OF } from './factions_trade.js';
export const DEAL = { gift: 50, giftStanding: 12, pactAt: 50, pactHolds: 20, truceAt: 0, drift: 2 };
const clampStanding = (v) => Math.max(-100, Math.min(100, Math.round(v)));
export function giftFaction(s, fid) {
  const f = s.factions[fid];
  if (!f || s.credits < DEAL.gift) return false;
  s.credits -= DEAL.gift; f.standing = clampStanding(f.standing + DEAL.giftStanding);
  s.events.push({ type: 'factiondeal', faction: fid, what: 'gift', standing: f.standing });
  return true;
}
export function proposePact(s, fid) {
  const f = s.factions[fid];
  if (!f || f.status !== 'rival' || f.standing < DEAL.pactAt) return false;
  f.status = 'pact';
  for (const a of s.attacks) if (a.by === fid && a.state === 'enroute') { a.state = 'done'; s.events.push({ type: 'repelled', faction: fid, name: FACTIONS[fid].name, planet: s.planets[a.target].name, how: 'pact' }); }
  s.events.push({ type: 'factiondeal', faction: fid, what: 'pact', standing: f.standing });
  return true;
}
export function declareWar(s, fid) {
  const f = s.factions[fid];
  if (!f || f.status === 'war') return false;
  f.status = 'war'; f.standing = clampStanding(Math.min(f.standing, -60)); f.nextAttack = Math.min(f.nextAttack, s.time + 1.2 * DAY_LENGTH);
  s.events.push({ type: 'factiondeal', faction: fid, what: 'war', standing: f.standing });
  return true;
}
export function offerTruce(s, fid) {
  const f = s.factions[fid];
  if (!f || f.status !== 'war' || f.standing < DEAL.truceAt || s.attacks.some((a) => a.by === 'you' && a.faction === fid && a.state !== 'done')) return false;
  f.status = 'rival';
  s.events.push({ type: 'factiondeal', faction: fid, what: 'truce', standing: f.standing });
  return true;
}
/** What a faction trades: its own world's gem and ore, flares and rocket parts. */
export const factionStock = (s, fid) => [...NATURAL_OF(s.planets[s.factions[fid].home].kind), 'flare', 'part'];
/** The value of goods in credits: what they would pay you for yours (give) and charge you for theirs (take). Better standing, better rate. */
export function barterValue(s, fid, give, take) {
  const f = s.factions[fid], rate = 1 + f.standing / 200;
  const worth = (k, side) => { const p = PRICES_OF(k); if (!p) return 0; const foreign = ITEMS[k].kind && ITEMS[k].kind !== s.planets[f.home].kind && (ITEMS[k].cls === 'gem' || ITEMS[k].cls === 'ore'); return p[side] * (foreign && side === 'sell' ? 2 : 1); };
  const offer = Object.entries(give).reduce((n, [k, c]) => n + worth(k, 'sell') * c, 0) * rate, ask = Object.entries(take).reduce((n, [k, c]) => n + worth(k, 'buy') * c, 0);
  return { offer: Math.round(offer), ask: Math.round(ask), ok: ask > 0 && offer >= ask };
}
/** Swap goods with a faction. They take it if what you offer is worth what you ask for. Not while at war. */
export function barter(s, fid, give, take) {
  const f = s.factions[fid], p = s.player;
  if (!f || f.status === 'war') return false;
  if (Object.entries(give).some(([k, n]) => (p.inventory[k] || 0) < n) || Object.keys(take).some((k) => !factionStock(s, fid).includes(k))) return false;
  if (!barterValue(s, fid, give, take).ok) return false;
  for (const [k, n] of Object.entries(give)) p.inventory[k] -= n;
  for (const [k, n] of Object.entries(take)) p.inventory[k] = (p.inventory[k] || 0) + n;
  f.standing = clampStanding(f.standing + 2);
  s.stats.trades = (s.stats.trades || 0) + 1;
  s.events.push({ type: 'factiondeal', faction: fid, what: 'barter', standing: f.standing });
  return true;
}
/** Each day standing drifts: a pact wears thin, rivals cool back to rivalry. */
export function driftStanding(s, dt) {
  for (const f of s.factions) {
    const k = DEAL.drift * dt / DAY_LENGTH;
    if (f.status === 'pact') { f.standing -= k; if (f.standing < DEAL.pactHolds) { f.status = 'rival'; s.events.push({ type: 'factiondeal', faction: f.id, what: 'pactend', standing: Math.round(f.standing) }); } }
    else if (f.status === 'rival' && f.standing > -20) f.standing -= k;
  }
}
