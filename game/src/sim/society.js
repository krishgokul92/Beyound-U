// The other people on the planet: rival colonies, their colonists, and a wandering trader.
// They are run by the game for now; the same rules will later apply to real players.
import { rng } from './noise.js';
import { heightAt, rocks, predators, nodeDef, kindOf, envOf, standable, lavaAt, PLAY_RADIUS } from './world.js';
import { roll, turn, alive, targetable, pushOut, hitStalker, hurt, nodeReady, sheltered, isNight, ready, held, spend, canPay, itemsFor, BUILDINGS, BLASTER, ITEMS, DAY_LENGTH, HUNTERS, UPGRADES } from './sim.js';

export const COLONY_COLORS = ['#4fd8c4', '#b892ff', '#ffd166'];
const COLONY_NAMES = ['Kestrel Reach', 'Amber Hollow', 'Vanta Ridge', 'Sol Marrow', 'Tessel Point', 'Orrin Deep'];
export const PEOPLE = ['Ivo', 'Maren', 'Tash', 'Odile', 'Bram', 'Suri', 'Kael', 'Neve', 'Dov', 'Lira', 'Oskar', 'Pim', 'Rhea', 'Jun', 'Mika', 'Anouk', 'Teo', 'Vesna'];
export const LEVELS = [0, 10, 30, 70];                    // stock needed for colony level 2, 3, 4
export const LAND = 22;                                   // nobody else may build this close to a colony's shelter
// What the player pays to buy one, and gets for selling one. Allies give a better price.
// Priced by what a thing is. Gems and ore from another planet are rare here and sell for double.
export const PRICES = { gem: { buy: 9, sell: 6 }, ore: { buy: 5, sell: 3 }, air: { buy: 8, sell: 4 }, food: { buy: 8, sell: 4 }, water: { buy: 8, sell: 4 }, heal: { buy: 30, sell: 15 }, flare: { buy: 12, sell: 5 }, part: { buy: 160, sell: 40 } };
/** What can be bought here: this planet's own five, and medkits. Anything priced can be sold. */
export const forSale = (s) => [...Object.keys(envOf(s.seed).nodes), 'medkit', 'flare', ...(caravanHere(s) ? caravanStock(s) : [])];
import { caravanHere, caravanStock } from './events.js';
import { TROOPER } from './factions.js';
import { hasPower } from './powers.js';
export const tradable = (key) => !!ITEMS[key] && !!PRICES[ITEMS[key].cls];
export const COLONIST = { hp: 60, walk: 1.5, run: 3.3, see: 13, range: 17, damage: 8 };
export const RAIDER_HP = 120, SETTLERS_PER_SHELTER = 2, COLONY_CAP = 5;
export const GUARD = { hp: 110, perShelter: 3, time: 300, cost: { gem: 6, ore: 4, food: 2 } };
/** Allies and colonies you have taken over are both on your side. */
export const friendly = (col) => col.status === 'ally' || col.status === 'vassal';

export function makeSociety(seed) {
  const rand = rng(seed + 131), lairs = predators(seed), colonies = [], colonists = [];
  const names = [...COLONY_NAMES], people = [...PEOPLE];
  const pick = (list) => list.splice(Math.floor(rand() * list.length), 1)[0];
  for (let tries = 0; colonies.length < 3 && tries < 400; tries++) {
    const a = rand() * Math.PI * 2, r = 70 + rand() * 80, x = Math.cos(a) * r, z = Math.sin(a) * r;
    if (colonies.some((c) => Math.hypot(c.x - x, c.z - z) < 75)) continue;
    if (lairs.some((l) => Math.hypot(l.lairX - x, l.lairZ - z) < 50)) continue;
    const hs = [[0, 0], [6, 0], [-6, 0], [0, 6], [0, -6]].map(([dx, dz]) => heightAt(seed, x + dx, z + dz));
    if (Math.max(...hs) - Math.min(...hs) > 1.0) continue;
    if (rocks(seed).some((k) => k.radius && Math.hypot(k.x - x, k.z - z) < k.radius + 9)) continue;
    if (![[0, 0], [9, 4], [-9, 2], [3, 8], [2, 6]].every(([dx, dz]) => standable(seed, x + dx, z + dz, 3))) continue;
    const id = colonies.length;
    colonies.push({ id, name: pick(names), color: COLONY_COLORS[id], x, z, rot: Math.atan2(-x, -z), standing: 0, status: 'neutral', met: false, stock: 0, level: 1 });
    for (let i = 0; i < 3; i++) {
      colonists.push({ id: colonists.length, colony: id, name: pick(people), x: x + (rand() - 0.5) * 10, z: z + 5 + rand() * 5, yaw: rand() * 6.283,
        state: 'idle', timer: 1 + rand() * 8, tx: x, tz: z, node: -1, carry: 0, speed: 0, hp: COLONIST.hp, fireCooldown: 0, say: '', sayT: 0, greetT: 0 });
    }
  }
  // Raiders belong to nobody: a band that comes in from the mountains, takes what it can and leaves.
  const band = colonies.length;
  colonies.push({ id: band, name: 'Raiders', color: '#c0392b', raider: true, x: 0, z: 0, rot: 0, standing: -100, status: 'enemy', met: true, stock: 0, level: 2 });
  for (let i = 0; i < 3; i++) colonists.push({ id: colonists.length, colony: band, name: 'Raider', x: 0, z: 0, yaw: 0, state: 'away', timer: 0, tx: 0, tz: 0, node: -1, carry: 0, speed: 0, hp: RAIDER_HP, fireCooldown: 0, say: '', sayT: 0, greetT: 0 });
  // how each pair of colonies sees each other, -100 to 100
  const relations = colonies.map((a) => colonies.map((b) => (a.raider || b.raider ? -100 : 0)));
  for (let i = 0; i < band; i++) for (let j = i + 1; j < band; j++) relations[i][j] = relations[j][i] = Math.round((rand() - 0.6) * 50);
  const trader = { name: 'Halden the trader', x: 9, z: 7, yaw: 0, state: 'wait', timer: 150, stop: 0, speed: 0, beast: { x: 11.5, z: 8, yaw: 0 }, say: '', sayT: 0, greetT: 0 };
  const society = { colonies, colonists, trader, relations, raids: [], settler: null, director: { drift: 240, raid: 300, band: 700, settler: 520 } };
  addPlayerColony(society);
  return society;
}

/** The player's own people are a colony like any other: it sits at the player's shelter and has no members until settlers join. */
export function addPlayerColony(s) {
  if (s.colonies.some((c) => c.player)) return;
  const id = s.colonies.length;
  s.colonies.push({ id, name: 'Your colony', color: '#3bf3fa', player: true, x: 0, z: 0, rot: 0, standing: 100, status: 'ally', met: true, stock: 0, level: 1 });
  for (const row of s.relations) row.push(s.colonies[s.relations.indexOf(row)].raider ? -100 : 0);
  s.relations.push(s.colonies.map((c) => (c.raider ? -100 : 0)));
}

/** The buildings a colony has at its level: its shelter, then a workbench, then a second shelter. */
export function colonyBuildings(col) {
  const at = (dx, dz, type, turnBy = 0) => { const c = Math.cos(col.rot), s = Math.sin(col.rot); return { type, x: col.x + dx * c + dz * s, z: col.z - dx * s + dz * c, rot: col.rot + turnBy }; };
  if (col.raider || col.player) return [];
  const list = [at(0, 0, 'shelter')];
  if (col.level >= 2) list.push(at(5.4, 3.2, 'workbench', -0.5));
  if (col.level >= 3) list.push(at(-3.5, -7, 'turret', 0));
  if (col.level >= 3) list.push(at(-8.2, 1.5, 'shelter', 0.35));
  if (col.level >= 4) list.push(at(8.6, -3.5, 'shelter', -0.45));
  return list;
}

const say = (c, text, seconds = 3.5) => { c.say = text; c.sayT = seconds; };
const news = (s, text, colony) => s.events.push({ type: 'news', text, colony });
const LINES = {
  haul: ['Good haul.', 'That will do.', 'Back to base.', 'Plenty here.'], stalker: ['Stalker!', 'Run!', 'It saw me!'], fight: ['Hold the line!', 'Bring it down!', 'Firing!'],
  guard: ['Standing watch.', 'Ready on your word.', 'Nothing gets past us.'],
  own: ['All quiet at home.', 'I will keep gathering.', 'Storage is filling up.'], settler: ['Is there room for one more?', 'I can work. I just need a roof.', 'Long trip. Who runs this place?'],
  hello: ['Hello, neighbour.', 'Quiet day so far.', 'Mind the lairs out east.', 'Trading today?'], ally: ['Good to see you, friend.', 'Our shelter is yours.', 'We have your back.'],
  raid: ['Take what you can!', 'For the colony!', 'Move, move!'], truce: ['Enough of this.', 'Fall back!'],
  enemy: ['Stay back!', 'Not one step closer!', 'This is our land!'], trader: ['Fresh stock today.', 'Crystals? I pay fairly.', 'Buy, sell, no questions.'],
};
const line = (s, kind) => LINES[kind][Math.floor(roll(s) * LINES[kind].length)];

function shoot(s, c, target, damage, atPlayer, atPerson) {
  c.fireCooldown = atPlayer ? (s.colonies[c.colony].faction !== undefined ? TROOPER.cooldown : 1.1) : 0.7;
  c.yaw = Math.atan2(target.x - c.x, target.z - c.z);
  c.fireT = 0.4;
  s.events.push({ type: 'shot', x: c.x, z: c.z, tx: target.x, tz: target.z, hit: true, by: c.id });
  if (atPlayer) {
    hurt(s, damage, c.x, c.z);
  } else if (!atPerson) hitStalker(s, target, damage, false);
}

function walkTo(s, c, dt, speed) {
  const dx = c.tx - c.x, dz = c.tz - c.z, d = Math.hypot(dx, dz);
  if (d < 0.9) { c.speed = 0; return true; }
  c.yaw = turn(c.yaw, Math.atan2(dx, dz), dt * 5);
  for (const bend of [0, 0.9, -0.9, 1.7, -1.7]) {              // go round lava and walls rather than into them
    const a = c.yaw + bend, [nx, nz] = pushOut(s, c.x + Math.sin(a) * speed * dt, c.z + Math.cos(a) * speed * dt, 0.35, false);
    if (lavaAt(s.seed, nx, nz) || heightAt(s.seed, nx, nz) - heightAt(s.seed, c.x, c.z) > 0.6) continue;
    c.x = nx; c.z = nz; if (bend) c.yaw = a;
    break;
  }
  c.speed = speed;
  return false;
}

/** What a guard does when nothing is attacking: keep watch at home, stay with the player, or march on an enemy colony. */
function guardDuty(s, c, col, dt) {
  const p = s.player, order = c.order || s.orders || { kind: 'guard' };
  if (order.kind === 'hold') {                                       // stand at a chosen spot and defend it
    c.tx = order.x; c.tz = order.z; c.state = 'hold';
    if (walkTo(s, c, dt, COLONIST.run * 0.85)) c.speed = 0;
    return;
  }
  if (order.kind === 'attack') {
    const enemy = s.colonies[order.colony];
    if (!enemy || enemy.status !== 'enemy') { if (c.order) c.order = null; else s.orders = { kind: 'guard' }; return; }
    c.tx = enemy.x + Math.sin(c.id * 2.1) * 6; c.tz = enemy.z + Math.cos(c.id * 2.1) * 6;
    if (walkTo(s, c, dt, COLONIST.run * 0.85)) c.speed = 0;
    c.state = 'march';
  } else if (order.kind === 'follow' && p.dead <= 0) {
    const d = Math.hypot(p.x - c.x, p.z - c.z);
    c.tx = p.x + Math.sin(c.id * 2.1) * 2.6; c.tz = p.z + Math.cos(c.id * 2.1) * 2.6;
    c.state = 'follow';
    if (d > 3.5) walkTo(s, c, dt, d > 9 || p.driving ? COLONIST.run * (p.driving ? 2.4 : 1) : COLONIST.walk); else c.speed = 0;
  } else {
    if (c.state !== 'patrol' || (c.timer -= dt) <= 0 || walkTo(s, c, dt, COLONIST.walk * 0.8)) {
      if (c.state === 'patrol' && c.timer > 0) { c.speed = 0; return; }
      const a = roll(s) * 6.283, r = 5 + roll(s) * 9;
      c.tx = col.x + Math.sin(a) * r; c.tz = col.z + Math.cos(a) * r; c.timer = 8 + roll(s) * 10; c.state = 'patrol';
    }
  }
}

function pickNode(s, c, col) {
  let best = -1, bd = 1e9;
  for (const n of s.nodes) {
    if (!nodeReady(s, n) || s.colonists.some((k) => k !== c && k.node === n.id)) continue;
    const d = Math.hypot(n.x - col.x, n.z - col.z);
    if (d < 8 || d > 75 || Math.hypot(n.x - s.player.x, n.z - s.player.z) < 6) continue;        // leave the player's own target alone
    const score = d + roll(s) * 30;
    if (score < bd) { bd = score; best = n.id; }
  }
  return best;
}

function updateColonist(s, c, dt) {
  const col = s.colonies[c.colony], p = s.player;
  c.sayT = Math.max(0, c.sayT - dt); c.greetT = Math.max(0, c.greetT - dt); c.fireCooldown = Math.max(0, c.fireCooldown - dt); c.fireT = Math.max(0, (c.fireT || 0) - dt);
  if (c.state === 'away') return;
  if (c.frozen > 0) { c.speed = 0; return; }                         // held by the frost lock
  if (c.state === 'down') {
    c.speed = 0;
    if ((c.timer -= dt) <= 0) Object.assign(c, col.raider ? { state: 'away', hp: RAIDER_HP } : { state: col.underAttack ? 'defend' : 'idle', timer: 4, x: col.x + 3, z: col.z + 6, hp: c.guard ? GUARD.hp : COLONIST.hp, carry: 0, node: -1 });
    return;
  }
  const busy = c.state === 'raid' || c.state === 'loot' || c.state === 'retreat';
  const armed = col.level >= 2 || !!c.guard;
  const dp = Math.hypot(p.x - c.x, p.z - c.z);
  // danger first
  let threat = null, td = COLONIST.see;
  for (const k of s.predators) { if (!targetable(k)) continue; const d = Math.hypot(k.x - c.x, k.z - c.z); if (d < td) { td = d; threat = k; } }
  if (!threat && friendly(col) && dp < 26) threat = s.predators.find((k) => (k.state === 'chase' || k.state === 'attack') && Math.hypot(k.x - c.x, k.z - c.z) < COLONIST.range) || null;
  if (threat && (threat.state === 'idle' || threat.state === 'prowl')) { threat.state = 'prowl'; threat.tx = c.x; threat.tz = c.z; threat.timer = 6; }   // it comes for them
  const TH = threat && HUNTERS[threat.kind];
  if (threat && TH.bite && td < TH.reach && threat.cooldown <= 0 && !threat.stagger) {
    threat.cooldown = 1.6; s.events.push({ type: 'lunge', id: threat.id });
    hurtPerson(s, c, TH.bite, null);
    if (c.state === 'down') return;
  }
  // people from a colony this one is at war with
  let foe = null, fd = 15;
  for (const k of s.colonists) {
    if (k.colony === c.colony || k.state === 'down' || k.state === 'away' || s.relations[c.colony][k.colony] > FEUD) continue;
    const d = Math.hypot(k.x - c.x, k.z - c.z);
    if (d < fd) { fd = d; foe = k; }
  }
  if (foe && !threat) {
    if (armed) {
      c.speed = 0; c.fought = 1;
      c.yaw = turn(c.yaw, Math.atan2(foe.x - c.x, foe.z - c.z), dt * 8);
      if (c.greetT <= 0) { say(c, line(s, busy ? 'raid' : 'fight')); c.greetT = 9; }
      if (c.fireCooldown <= 0) { shoot(s, c, foe, 0, false, true); hurtPerson(s, foe, 12, c.colony); }
      return;
    }
    if (!busy) { c.state = 'flee'; c.node = -1; c.tx = col.x; c.tz = col.z + 4; walkTo(s, c, dt, COLONIST.run); return; }
  }
  if (threat) {
    if (armed) {                                  // a colony with a workbench has blasters
      c.speed = 0; c.node = -1;
      c.yaw = turn(c.yaw, Math.atan2(threat.x - c.x, threat.z - c.z), dt * 8);
      if (!busy && c.state !== 'fight') { c.state = 'fight'; say(c, line(s, 'fight')); }
      if (c.fireCooldown <= 0) shoot(s, c, threat, BLASTER.damage, false);
      return;
    }
    if (busy) { walkTo(s, c, dt, COLONIST.run); return; }
    if (c.state !== 'flee') { c.state = 'flee'; c.node = -1; say(c, line(s, 'stalker')); }
    c.tx = col.x; c.tz = col.z + 4;
    if (walkTo(s, c, dt, COLONIST.run)) c.speed = 0;
    return;
  }
  if (col.status === 'enemy' && p.dead <= 0 && dp < COLONIST.range && !sheltered(s)) {
    c.speed = 0; c.node = -1; if (!busy) c.state = 'fight';
    c.yaw = turn(c.yaw, Math.atan2(p.x - c.x, p.z - c.z), dt * 8);
    if (c.greetT <= 0) { say(c, line(s, col.raider ? 'raid' : 'enemy')); c.greetT = 8; }
    if (c.fireCooldown <= 0 && col.level >= 2) shoot(s, c, p, col.faction !== undefined ? TROOPER.damage : COLONIST.damage, true);
    return;
  }
  if (c.state === 'fight' || c.state === 'flee') { c.state = 'idle'; c.timer = 2; }
  if (c.state === 'raid') { walkTo(s, c, dt, COLONIST.run * 0.8); return; }
  if (c.state === 'loot') { c.speed = 0; return; }
  if (c.state === 'retreat') {
    if (walkTo(s, c, dt, COLONIST.run * 0.8)) { if (col.raider) c.state = 'away'; else { c.state = 'idle'; c.timer = 5; } }
    return;
  }
  if (dp < 6 && c.greetT <= 0 && p.dead <= 0 && !col.raider) {
    c.greetT = col.player ? 60 : 45; say(c, line(s, c.guard ? 'guard' : col.player ? 'own' : friendly(col) ? 'ally' : 'hello'));
    if (!col.met) { col.met = true; s.stats.met = (s.stats.met || 0) + 1; news(s, `You met ${c.name} of ${col.name}`, col.id); }
  }
  if (c.guard) return guardDuty(s, c, col, dt);
  // the working day: walk out, harvest, carry it home. At night they stay in.
  if (col.underAttack && !col.player && !busy && c.state !== 'down') {   // the colony is attacked: everyone comes home to fight
    c.node = -1; c.carry = 0; c.tx = col.x + Math.sin(c.id * 2.4) * 5; c.tz = col.z + Math.cos(c.id * 2.4) * 5;
    if (c.state !== 'defend') { c.state = 'defend'; say(c, line(s, 'enemy')); }
    if (walkTo(s, c, dt, COLONIST.run)) c.speed = 0;
    return;
  }
  if (c.state === 'defend') { c.state = 'idle'; c.timer = 2; }
  if (c.state === 'idle') {
    c.speed = 0;
    if ((c.timer -= dt) > 0) return;
    if (isNight(s)) { c.timer = 6 + roll(s) * 8; const a = roll(s) * 6.283; c.tx = col.x + Math.sin(a) * 7; c.tz = col.z + Math.cos(a) * 7; c.state = 'stroll'; return; }
    c.node = pickNode(s, c, col);
    if (c.node < 0) { c.timer = 5; return; }
    const n = s.nodes[c.node];
    c.tx = n.x + (c.x < n.x ? -1.2 : 1.2); c.tz = n.z; c.state = 'out';
  } else if (c.state === 'stroll') {
    if (walkTo(s, c, dt, COLONIST.walk * 0.8)) { c.state = 'idle'; c.timer = 4 + roll(s) * 10; }
  } else if (c.state === 'out') {
    const n = s.nodes[c.node];
    if (!n || !nodeReady(s, n)) { c.state = 'idle'; c.timer = 1; c.node = -1; return; }
    if (walkTo(s, c, dt, COLONIST.walk) || Math.hypot(n.x - c.x, n.z - c.z) < 1.6) { c.state = 'harvest'; c.timer = 1.8; c.speed = 0; c.yaw = Math.atan2(n.x - c.x, n.z - c.z); }
  } else if (c.state === 'harvest') {
    c.speed = 0;
    if ((c.timer -= dt) > 0) return;
    const n = s.nodes[c.node];
    if (n && nodeReady(s, n)) { n.readyAt = s.time + nodeDef(s.seed, n.type).respawn; c.carry++; (c.bag = c.bag || []).push(n.type); s.events.push({ type: 'harvest', item: n.type, amount: 0, x: n.x, z: n.z, by: c.id }); }
    c.node = -1;
    if (c.carry >= 2) { c.state = 'home'; c.tx = col.x + 2; c.tz = col.z + 5; say(c, line(s, 'haul')); } else { c.state = 'idle'; c.timer = 0.5; }
  } else if (c.state === 'home') {
    if (!walkTo(s, c, dt, COLONIST.walk)) return;
    if (col.player) { for (const k of c.bag || []) s.storage[k]++; s.stats.gathered = (s.stats.gathered || 0) + c.carry; s.events.push({ type: 'delivery', who: c.name, n: c.carry }); }   // your settlers fill your storage
    else { col.stock += c.carry; if (col.status === 'vassal') { const cut = Math.max(1, Math.floor(c.carry / 2)); s.storage[itemsFor(s, 'gem')[0]] += cut; s.stats.tribute = (s.stats.tribute || 0) + cut; } }   // a vassal pays tribute
    c.carry = 0; c.bag = []; c.state = 'idle'; c.timer = 3 + roll(s) * 6;
    if (col.player) return;
    if (col.level < 4 && col.stock >= LEVELS[col.level]) {
      col.level++;
      news(s, `${col.name} ${col.level === 2 ? 'built a workbench and armed itself' : 'raised another shelter'}`, col.id);
    }
  }
}

export const FEUD = -50, PACT = 50;
/** A colonist is hurt by a stalker (by = null) or by another colony's people. */
function hurtPerson(s, c, damage, by) {
  c.hp -= damage * homeGuard(s, c);
  if (c.hp > 0) return;
  const col = s.colonies[c.colony];
  Object.assign(c, { state: 'down', timer: col.raider ? 5 : col.underAttack ? 60 : 100, speed: 0, carry: 0, node: -1 });
  s.events.push({ type: 'kill', x: c.x, z: c.z, colonist: c.id });
  if (!col.raider && Math.hypot(c.x - s.player.x, c.z - s.player.z) < 60) news(s, `${c.name} of ${col.name} is down`, col.id);
}

/** People fighting on their own colony's land take a third less damage: a home is hard to take. */
const homeGuard = (s, c) => { const col = s.colonies[c.colony]; return !col.raider && !col.player && Math.hypot(col.x - c.x, col.z - c.z) < LAND ? 0.66 : 1; };
export const CAPTURE_TIME = 20;
const real = (s) => s.colonies.filter((c) => !c.raider && !c.player);
const able = (s, id) => s.colonists.filter((c) => c.colony === id && c.state !== 'down' && c.state !== 'away' && c.state !== 'raid' && c.state !== 'loot' && c.state !== 'retreat');
const playerHome = (s) => s.buildings.find((b) => b.type === 'shelter' && ready(s, b)) || null;
/** New players are left alone by raiders for their first two days. */
export const PROTECTION = 48 * 3600, SHIELD_TIME = 8 * 3600, SHIELD_COST = 10;
/** New players are left alone by raiders for their first 48 real hours; a raised shield does the same for as long as it lasts. */
export const protectedFromRaids = (s, at = s.clock) => at < PROTECTION || shielded(s, at);
export const shielded = (s, at = s.clock) => at < s.shieldUntil && s.buildings.some((b) => b.type === 'shieldgen' && at >= (b.doneAt || 0));
export const TURRET = { range: 18, damage: 15, cooldown: 0.8 };

/** Raise the shield for 8 real hours (or add 8 more). Paid in crystals, carried or stored. */
export function raiseShield(s) {
  const p = s.player;
  if (!s.buildings.some((b) => b.type === 'shieldgen' && ready(s, b)) || !spend(s, { gem: SHIELD_COST }, true)) return false;
  const gen = s.buildings.filter((b) => b.type === 'shieldgen' && ready(s, b)).reduce((m, b) => Math.max(m, b.level || 1), 1);
  s.shieldUntil = Math.max(s.shieldUntil, s.clock) + SHIELD_TIME * [1, 1.5, 2][gen - 1] * (hasPower(s, 'ash') ? 1.5 : 1);               // an upgraded generator holds the shield longer
  s.stats.shields = (s.stats.shields || 0) + 1;
  s.events.push({ type: 'shield' });
  return true;
}

/** Turrets pick the nearest thing that means the colony harm and shoot it. */
export function updateDefence(s, dt) {
  // colonies at level 3 have a turret of their own: it shoots hunters, raiders, and you and your guards if you are at war
  for (const col of real(s)) {
    if (col.level < 3) continue;
    const t = colonyBuildings(col).find((b) => b.type === 'turret');
    col.turretCd = Math.max(0, (col.turretCd || 0) - dt);
    let target = null, bd = TURRET.range, isPlayer = false;
    const consider = (c, me = false) => { const d = Math.hypot(c.x - t.x, c.z - t.z); if (d < bd) { bd = d; target = c; isPlayer = me; } };
    for (const c of s.predators) if (targetable(c)) consider(c);
    for (const c of s.colonists) if (c.state !== 'down' && c.state !== 'away' && c.colony !== col.id && s.relations[col.id][c.colony] <= FEUD) consider(c);
    if (col.status === 'enemy' && s.player.dead <= 0 && !s.player.driving) consider(s.player, true);
    if (!target) continue;
    col.turretAim = Math.atan2(target.x - t.x, target.z - t.z);
    if (col.turretCd > 0) continue;
    col.turretCd = TURRET.cooldown * 1.4;
    s.events.push({ type: 'shot', x: t.x, z: t.z, tx: target.x, tz: target.z, hit: true, by: 'turret', high: 1.55 });
    if (isPlayer) hurt(s, 7, t.x, t.z); else if (HUNTERS[target.kind]) hitStalker(s, target, TURRET.damage, false); else hurtPerson(s, target, TURRET.damage, null);
  }
  const powered = s.buildings.some((b) => b.type === 'solar' && ready(s, b));                     // a solar array makes your turrets fire a third faster
  for (const b of s.buildings) {
    if (b.type !== 'turret' || !ready(s, b)) continue;
    b.cooldown = Math.max(0, (b.cooldown || 0) - dt);
    const lv = (b.level || 1) - 1;
    let target = null, bd = UPGRADES.turret.range[lv];
    const consider = (c) => { const d = Math.hypot(c.x - b.x, c.z - b.z); if (d < bd) { bd = d; target = c; } };
    for (const c of s.predators) if (targetable(c)) consider(c);
    for (const c of s.colonists) if (hostileToPlayer(s, c)) consider(c);
    if (!target) continue;
    b.aim = Math.atan2(target.x - b.x, target.z - b.z);
    if (b.cooldown > 0) continue;
    b.cooldown = TURRET.cooldown * (powered ? 0.67 : 1);
    s.events.push({ type: 'shot', x: b.x, z: b.z, tx: target.x, tz: target.z, hit: true, by: 'turret', high: 1.55 });
    const dmg = UPGRADES.turret.damage[lv] * (hasPower(s, 'ash') ? 1.5 : 1);                      // Energy: turrets hit half again as hard
    if (HUNTERS[target.kind]) hitStalker(s, target, dmg, false); else hurtPerson(s, target, dmg, null);
  }
}

/** How well the colony can defend itself with nobody at the controls: turrets count double, armed settlers once. */
export function defenceStrength(s) {
  const pc = s.colonies.find((c) => c.player);
  const mine = s.colonists.filter((c) => c.colony === pc.id), home = !s.orders || s.orders.kind === 'guard';
  return s.buildings.filter((b) => b.type === 'turret' && ready(s, b)).length * 2 + (pc.level >= 2 ? mine.filter((c) => !c.guard).length : 0) + (home ? mine.filter((c) => c.guard).length * 2 : 0);
}
export const RAID_STRENGTH = 3;

/** What raiders did to the player's colony during `real` seconds away (game time `away`). Returns a report event, or null if nothing came. */
export function awayRaids(s, away, real) {
  if (!playerHome(s)) return null;
  const visits = Math.min(3, Math.floor(away / 1000)), before = s.clock - real;
  const report = { type: 'awayraids', protectedBy: '', defended: 0, looted: 0, taken: 0 };
  for (let i = 0; i < visits; i++) {
    const at = before + (i + 1) * real / (visits + 1);
    if (at < PROTECTION) { report.protectedBy = 'new'; continue; }
    if (shielded(s, at)) { report.protectedBy = 'shield'; continue; }
    if (defenceStrength(s) >= RAID_STRENGTH) { report.defended++; s.stats.defended = (s.stats.defended || 0) + 1; continue; }
    report.looted++;
    for (const k of Object.keys(s.storage)) { const n = Math.ceil(s.storage[k] * 0.3); s.storage[k] -= n; report.taken += n; }
  }
  return visits ? report : null;
}

function setRelation(s, a, b, v) {
  const before = s.relations[a][b], A = s.colonies[a], B = s.colonies[b];
  v = Math.max(-100, Math.min(100, v));
  s.relations[a][b] = s.relations[b][a] = v;
  if (before > FEUD && v <= FEUD) news(s, `${A.name} and ${B.name} are now at war`, a);
  else if (before <= FEUD && v > FEUD) news(s, `${A.name} and ${B.name} agreed a truce`, a);
  else if (before < PACT && v >= PACT) news(s, `${A.name} and ${B.name} signed a pact`, a);
}

function startRaid(s, from, to, members) {
  const target = to === 'player' ? playerHome(s) : s.colonies[to];
  if (!target || !members.length) return false;
  const a = Math.atan2(members[0].x - target.x, members[0].z - target.z);
  for (const [i, c] of members.entries()) { c.state = 'raid'; c.node = -1; c.carry = 0; c.fought = 0; c.tx = target.x + Math.sin(a + (i - 1) * 0.5) * 6.5; c.tz = target.z + Math.cos(a + (i - 1) * 0.5) * 6.5; }
  s.raids.push({ from, to, members: members.map((c) => c.id), phase: 'go', timer: 0, x: target.x, z: target.z });
  const who = s.colonies[from].name, whom = to === 'player' ? 'your shelter' : s.colonies[to].name;
  news(s, to === 'player' && !s.colonies[from].raider ? `${who} is marching on your shelter` : `${who} ${s.colonies[from].raider ? 'are' : 'is'} raiding ${whom}`, from);
  s.events.push({ type: 'raid', from, to, x: target.x, z: target.z, name: s.colonies[from].name, band: !!s.colonies[from].raider });
  if (to !== 'player' && !s.colonies[from].raider) {                      // your friends' wars are partly yours
    const A = s.colonies[from], B = s.colonies[to];
    for (const [friend, other] of [[A, B], [B, A]]) if (friendly(friend) && other.status === 'neutral') { other.standing = Math.max(-100, other.standing - 8); news(s, `${other.name} resents your alliance with ${friend.name}`, other.id); }
  }
  return true;
}

function endRaid(s, raid, won) {
  const A = s.colonies[raid.from], members = raid.members.map((id) => s.colonists[id]);
  const whom = raid.to === 'player' ? 'your shelter' : s.colonies[raid.to].name;
  if (won) {
    let taken = 0;
    if (raid.to === 'player') { for (const k of Object.keys(s.storage)) { const n = Math.ceil(s.storage[k] * 0.3); s.storage[k] -= n; taken += n; } }
    else { const B = s.colonies[raid.to]; taken = Math.min(8, B.stock); B.stock -= taken; }
    A.stock += taken;
    news(s, taken ? `${A.name} looted ${whom}: ${taken} taken` : `${A.name} found nothing to take at ${whom}`, raid.from);
    if (raid.to === 'player') s.stats.looted = (s.stats.looted || 0) + 1;
  } else {
    news(s, `${raid.to === 'player' ? 'You' : whom} drove off ${A.name}`, raid.from);
    if (raid.to === 'player') s.stats.defended = (s.stats.defended || 0) + 1;
  }
  if (!A.raider && raid.to !== 'player') setRelation(s, raid.from, raid.to, s.relations[raid.from][raid.to] + 22);   // tempers cool after a raid
  const out = raidEdge(s, raid);
  for (const c of members) if (c.state === 'raid' || c.state === 'loot') { c.state = 'retreat'; c.tx = A.raider ? out.x : A.x + 2; c.tz = A.raider ? out.z : A.z + 5; say(c, line(s, 'truce')); }
  if (raid.to === 'player' && !A.raider && !won) A.stock = Math.max(0, A.stock - 6);              // a failed attack costs them
  s.raids.splice(s.raids.indexOf(raid), 1);
}
const raidEdge = (s, raid) => { const a = Math.atan2(raid.x, raid.z), r = PLAY_RADIUS - 8; return { x: Math.sin(a) * r, z: Math.cos(a) * r }; };

function updateRaids(s, dt) {
  for (const raid of [...s.raids]) {
    const members = raid.members.map((id) => s.colonists[id]).filter((c) => c.state === 'raid' || c.state === 'loot');
    if (!members.length) { endRaid(s, raid, false); continue; }
    if (raid.phase === 'go') {
      if (members.some((c) => Math.hypot(c.x - raid.x, c.z - raid.z) < 9)) { raid.phase = 'loot'; raid.timer = 22; for (const c of members) c.state = 'loot'; }
    } else if ((raid.timer -= dt) <= 0) endRaid(s, raid, true);
  }
}

/** The world's own politics: deals and quarrels between colonies, wars that send raiding parties, and the raider band. */
function direct(s, dt) {
  const d = s.director, cols = real(s);
  if (s.time >= d.drift && cols.length > 1) {
    d.drift = s.time + 90 + roll(s) * 70;
    const a = cols[Math.floor(roll(s) * cols.length)], b = cols.filter((c) => c !== a)[Math.floor(roll(s) * (cols.length - 1))];
    const good = roll(s) < 0.42, v = s.relations[a.id][b.id];
    if (good) { a.stock += 2; b.stock += 2; news(s, `${a.name} and ${b.name} struck a trade deal`, a.id); } else news(s, `${a.name} and ${b.name} quarrel over harvest grounds`, a.id);
    setRelation(s, a.id, b.id, v + (good ? 11 : -15));
  }
  if (s.time >= d.raid && !isNight(s)) {
    d.raid = s.time + 60;
    for (const a of cols) for (const b of cols) {
      if (a.id >= b.id || s.relations[a.id][b.id] > FEUD || s.raids.some((r) => r.from === a.id || r.from === b.id)) continue;
      const [from, to] = roll(s) < 0.5 ? [a, b] : [b, a], party = able(s, from.id).slice(0, 2);
      if (party.length === 2 && startRaid(s, from.id, to.id, party)) { d.raid = s.time + 220; return; }
    }
  }
  if (s.time >= (d.war ?? 0)) {                                     // a colony at war with you comes for your shelter in force
    d.war = s.time + DAY_LENGTH * (0.55 + roll(s) * 0.3);
    const home = playerHome(s);
    const foe = cols.filter((c) => c.status === 'enemy' && c.level >= 2 && !s.raids.some((r) => r.from === c.id)).sort((a, b) => b.level - a.level)[0];
    if (home && foe && !protectedFromRaids(s)) { const party = able(s, foe.id).slice(0, 3); if (party.length >= 2) startRaid(s, foe.id, 'player', party); }
  }
  if (s.time >= d.band) {
    d.band = s.time + 650 + roll(s) * 400;
    const band = s.colonies.find((c) => c.raider), members = s.colonists.filter((c) => c.colony === band.id);
    if (members.some((c) => c.state !== 'away')) return;
    const rich = [...cols].sort((x, y) => y.stock - x.stock)[0], home = playerHome(s);
    const to = home && !protectedFromRaids(s) && roll(s) < 0.45 ? 'player' : rich.id, target = to === 'player' ? home : rich;
    const edge = raidEdge(s, { x: target.x, z: target.z });
    for (const [i, c] of members.entries()) Object.assign(c, { x: edge.x + i * 1.5, z: edge.z + i * 1.5, hp: RAIDER_HP, yaw: Math.atan2(-edge.x, -edge.z) });
    startRaid(s, band.id, to, members);
  }
}

const settlersOf = (s, id) => s.colonists.filter((c) => c.colony === id && !c.guard).length;
export const guardsOf = (s) => { const pc = s.colonies.find((c) => c.player); return s.colonists.filter((c) => c.colony === pc.id && c.guard); };
const homesOf = (s) => s.buildings.filter((b) => b.type === 'shelter' && ready(s, b)).length;
/** Room in your shelters: two settlers a shelter, one more for each level it has been upgraded. */
export const housing = (s) => s.buildings.filter((b) => b.type === 'shelter' && ready(s, b)).reduce((n, b) => n + SETTLERS_PER_SHELTER + (b.level || 1) - 1, 0);
export const roomForSettler = (s) => { const pc = s.colonies.find((c) => c.player); return housing(s) > 0 && settlersOf(s, pc.id) < housing(s); };

/** Someone you saved joins your colony on the spot. */
export function welcome(s, name, x, z) {
  const waiting = s.settler, pc = s.colonies.find((c) => c.player);
  s.settler = { name, x, z, yaw: 0, state: 'landed', timer: 1, speed: 0, say: '', sayT: 0, greetT: 0 };
  news(s, `${name} has joined your colony`, pc.id);
  join(s, pc.id);
  s.stats.settlers = (s.stats.settlers || 0) + 1;
  s.events.push({ type: 'settled' });
  s.settler = waiting;
}

function join(s, colonyId) {
  const st = s.settler, col = s.colonies[colonyId];
  s.colonists.push({ id: s.colonists.length, colony: colonyId, name: st.name, x: st.x, z: st.z, yaw: st.yaw, state: 'home', timer: 0, tx: col.x + 2, tz: col.z + 5, node: -1, carry: 0, speed: 0,
    hp: COLONIST.hp, fireCooldown: 0, say: '', sayT: 0, greetT: 30 });
  s.settler = null;
}

/** Once a day each of your people eats one food from shelter storage. Go hungry two days running and they leave for another colony. */
function feed(s, pc) {
  const mine = s.colonists.filter((c) => c.colony === pc.id);
  if (!mine.length) return;
  let hungry = 0;
  for (const c of mine) {
    const food = itemsFor(s, 'food').find((k) => s.storage[k] > 0);
    if (food) { s.storage[food]--; c.hunger = 0; continue; }
    c.hunger = (c.hunger || 0) + 1; hungry++;
    if (c.hunger < 2) continue;
    const to = real(s).filter((k) => k.status !== 'enemy').sort((a, b) => b.stock - a.stock)[0];
    if (!to) continue;
    news(s, `${c.name} went hungry too long and left for ${to.name}`, pc.id);
    Object.assign(c, { colony: to.id, guard: false, order: null, state: 'home', tx: to.x + 2, tz: to.z + 5, hunger: 0 });
  }
  if (hungry) { news(s, `${hungry} of your people went hungry: put food in your shelter storage`, pc.id); s.events.push({ type: 'hungry', n: hungry }); }
}
export const canAfford = (s, cost) => canPay(s, cost, true);
export const guardRoom = (s) => guardsOf(s).length + (s.training || []).length < s.buildings.filter((b) => b.type === 'shelter' && ready(s, b)).reduce((n, b) => n + GUARD.perShelter + (b.level || 1) - 1, 0);

/** Start training a guard. Takes five real minutes; needs a finished shelter with room in its barracks. */
export function trainGuard(s) {
  if (!guardRoom(s) || !spend(s, GUARD.cost, true)) return false;
  (s.training = s.training || []).push({ doneAt: s.clock + GUARD.time });
  s.events.push({ type: 'training' });
  return true;
}

/** Tell every guard what to do: 'guard' the colony, 'follow' the player, or 'attack' an enemy colony. */
export function setOrders(s, kind, colony) {
  if (kind === 'attack' && s.colonies[colony]?.status !== 'enemy') return false;
  if (!['guard', 'follow', 'attack'].includes(kind)) return false;
  s.orders = kind === 'attack' ? { kind, colony } : { kind };
  for (const g of guardsOf(s)) g.order = null;                     // a squad order overrides single ones
  s.events.push({ type: 'orders', kind });
  return true;
}

/** Give one guard its own order: 'guard', 'follow', 'attack' (with a colony id) or 'hold' (with a spot {x, z}). 'squad' puts it back under the squad order. */
export function setGuardOrder(s, id, kind, arg) {
  const g = guardsOf(s).find((k) => k.id === id);
  if (!g) return false;
  if (kind === 'squad') g.order = null;
  else if (kind === 'attack') { if (s.colonies[arg]?.status !== 'enemy') return false; g.order = { kind, colony: arg }; }
  else if (kind === 'hold') { if (!arg || !Number.isFinite(arg.x)) return false; g.order = { kind, x: arg.x, z: arg.z }; }
  else if (kind === 'guard' || kind === 'follow') g.order = { kind };
  else return false;
  s.events.push({ type: 'orders', kind, id });
  return true;
}

/** Take the waiting settler in. Needs a finished shelter with room, and the player beside them. */
export function inviteSettler(s) {
  const st = s.settler, p = s.player;
  if (!st || Math.hypot(st.x - p.x, st.z - p.z) > 4 || !roomForSettler(s)) return false;
  const pc = s.colonies.find((c) => c.player);
  news(s, `${st.name} has joined your colony`, pc.id);
  join(s, pc.id);
  s.stats.settlers = (s.stats.settlers || 0) + 1;
  s.events.push({ type: 'settled' });
  return true;
}

function updateSettlers(s, dt) {
  const pc = s.colonies.find((c) => c.player), home = playerHome(s);
  if (home) { pc.x = home.x + Math.sin(home.rot) * 2; pc.z = home.z + Math.cos(home.rot) * 2; pc.rot = home.rot; }
  pc.level = s.buildings.some((b) => b.type === 'workbench' && ready(s, b)) ? 2 : 1;        // a workbench arms your settlers
  if (s.director.upkeep === undefined) s.director.upkeep = s.time + DAY_LENGTH;
  if (s.time >= s.director.upkeep) { s.director.upkeep = s.time + DAY_LENGTH; feed(s, pc); }
  for (const col of real(s)) s.relations[pc.id][col.id] = s.relations[col.id][pc.id] = col.status === 'enemy' ? -100 : 0;   // your people fight whoever you are at war with
  // recruits finish training
  for (const job of [...(s.training || [])]) {
    if (s.clock < job.doneAt || !home) continue;
    s.training.splice(s.training.indexOf(job), 1);
    const used = new Set(s.colonists.map((c) => c.name)), free = PEOPLE.filter((n) => !used.has(n));
    const name = free.length ? free[Math.floor(roll(s) * free.length)] : 'Guard ' + (guardsOf(s).length + 1);
    s.colonists.push({ id: s.colonists.length, colony: pc.id, guard: true, name, x: pc.x + 1, z: pc.z + 3, yaw: 0, state: 'patrol', timer: 0, tx: pc.x, tz: pc.z, node: -1, carry: 0, speed: 0,
      hp: GUARD.hp, fireCooldown: 0, say: '', sayT: 0, greetT: 20 });
    s.stats.trained = (s.stats.trained || 0) + 1;
    news(s, `${name} has finished training as a guard`, pc.id);
    s.events.push({ type: 'trained' });
  }
  // who is under attack, and an enemy colony held empty for CAPTURE_TIME seconds by your people is yours
  for (const col of real(s)) {
    const attackers = [...(s.player.dead <= 0 ? [s.player] : []), ...guardsOf(s).filter((g) => g.state !== 'down')];
    const present = col.status === 'enemy' && attackers.some((a) => Math.hypot(a.x - col.x, a.z - col.z) < LAND);
    col.underAttack = col.status === 'enemy' && attackers.some((a) => Math.hypot(a.x - col.x, a.z - col.z) < LAND + 12);
    if (col.status !== 'enemy') { col.capture = 0; continue; }
    const members = s.colonists.filter((c) => c.colony === col.id);
    const standing = members.some((c) => c.state !== 'down');
    col.capture = present && !standing ? (col.capture || 0) + dt : Math.max(0, (col.capture || 0) - dt * 2);
    if (col.capture < CAPTURE_TIME) continue;
    col.capture = 0;
    col.status = 'vassal'; col.standing = 0;
    s.stats.conquered = (s.stats.conquered || 0) + 1;
    for (const c of members) c.timer = Math.min(c.timer, 20);
    for (const other of real(s)) if (other !== col && other.status === 'neutral') other.standing = Math.max(-100, other.standing - 12);    // the others take note
    news(s, `${col.name} has surrendered and now answers to you`, col.id);
    s.events.push({ type: 'conquered', colony: col.id, x: col.x, z: col.z });
    if (s.orders && s.orders.kind === 'attack' && s.orders.colony === col.id) s.orders = { kind: 'guard' };
  }
  const st = s.settler;
  if (!st) {
    if (s.time < s.director.settler) return;
    s.director.settler = s.time + DAY_LENGTH * (0.9 + roll(s) * 0.6) * (hasPower(s, 'verdant') ? 0.6 : 1);   // Life brings settlers sooner
    const used = new Set(s.colonists.map((c) => c.name)), free = PEOPLE.filter((n) => !used.has(n));
    const name = free.length ? free[Math.floor(roll(s) * free.length)] : 'Settler ' + s.colonists.length;
    const pad = s.buildings.find((b) => b.type === 'landingpad' && ready(s, b));
    s.settler = { name, x: pad ? pad.x + 1 : -6 + roll(s) * 4, z: pad ? pad.z + 1 : 8 + roll(s) * 4, yaw: 0, state: 'landed', timer: 240, speed: 0, say: '', sayT: 0, greetT: 0 };
    news(s, `A settler, ${name}, has landed ${pad ? 'on your landing pad' : 'at the landing site'}`, pc.id);
    return;
  }
  st.sayT = Math.max(0, st.sayT - dt); st.greetT = Math.max(0, st.greetT - dt);
  if (Math.hypot(s.player.x - st.x, s.player.z - st.z) < 6 && st.greetT <= 0) { st.greetT = 25; say(st, line(s, 'settler')); }
  if ((st.timer -= dt) > 0) return;
  // nobody took them in: they go to the colony that is doing best and still has room
  const open = real(s).filter((c) => settlersOf(s, c.id) < COLONY_CAP).sort((a, b) => b.stock - a.stock)[0];
  if (open) { news(s, `${st.name} has gone to join ${open.name}`, open.id); join(s, open.id); } else s.settler = null;
}

function traderStops(s) {
  const stops = [{ x: 8, z: 6 }];
  for (const col of real(s)) stops.push({ x: col.x + Math.sin(col.rot) * 8, z: col.z + Math.cos(col.rot) * 8 });
  const home = s.buildings.find((b) => b.type === 'shelter');
  if (home) stops.push({ x: home.x + Math.sin(home.rot) * 7, z: home.z + Math.cos(home.rot) * 7 });
  return stops;
}

function updateTrader(s, dt) {
  const t = s.trader, p = s.player;
  t.sayT = Math.max(0, t.sayT - dt); t.greetT = Math.max(0, t.greetT - dt);
  if (Math.hypot(p.x - t.x, p.z - t.z) < 6 && t.greetT <= 0 && p.dead <= 0) { t.greetT = 40; say(t, line(s, 'trader')); }
  const talking = Math.hypot(p.x - t.x, p.z - t.z) < 4;                         // he waits while you are at his side
  if (caravanHere(s)) t.speed = 0;                                                // his caravan stays put until it moves on
  else if (t.state === 'wait') {
    t.speed = 0;
    if (!talking && (t.timer -= dt) <= 0) { const stops = traderStops(s); t.stop = (t.stop + 1) % stops.length; t.state = 'walk'; }
  } else {
    const stops = traderStops(s), to = stops[t.stop % stops.length];
    t.tx = to.x; t.tz = to.z;
    if (talking) t.speed = 0;
    else if (walkTo(s, t, dt, 1.25)) { t.state = 'wait'; t.timer = 90; t.speed = 0; }
  }
  const b = t.beast, bx = t.x - Math.sin(t.yaw) * 3.0, bz = t.z - Math.cos(t.yaw) * 3.0, d = Math.hypot(bx - b.x, bz - b.z);   // the pack beast trails behind
  b.speed = 0;
  if (d > 0.6) { b.yaw = turn(b.yaw, Math.atan2(bx - b.x, bz - b.z), dt * 3); const v = Math.min(1.6, d); b.x += Math.sin(b.yaw) * v * dt; b.z += Math.cos(b.yaw) * v * dt; b.speed = v; }
}

export function updateSociety(s, dt) {
  direct(s, dt);
  updateRaids(s, dt);
  updateSettlers(s, dt);
  for (const c of s.colonists) updateColonist(s, c, dt);
  updateTrader(s, dt);
}

// ---- talking, trading and politics
/** Who the player can talk to right now: the trader, or the colony of a nearby colonist or base. */
export function talkTarget(s) {
  const p = s.player;
  if (p.dead > 0 || p.driving) return null;
  if (s.settler && Math.hypot(s.settler.x - p.x, s.settler.z - p.z) < 4) return { kind: 'settler', name: s.settler.name };
  if (s.buildings.some((b) => b.type === 'rocket' && ready(s, b) && Math.hypot(b.x - p.x, b.z - p.z) < 5.5)) return { kind: 'rocket', name: 'Star map' };
  if (Math.hypot(s.trader.x - p.x, s.trader.z - p.z) < 4) return { kind: 'trader', name: s.trader.name };
  for (const c of s.colonists) if (c.state !== 'down' && c.state !== 'away' && !s.colonies[c.colony].raider && !s.colonies[c.colony].player && Math.hypot(c.x - p.x, c.z - p.z) < 4) return { kind: 'colony', id: c.colony, name: s.colonies[c.colony].name, who: c.name };
  for (const col of real(s)) if (Math.hypot(col.x - p.x, col.z - p.z) < 9) return { kind: 'colony', id: col.id, name: col.name, who: '' };
  return null;
}

const priceFor = (s, target, key, side) => {
  const foreign = ITEMS[key].kind && ITEMS[key].kind !== kindOf(s.seed) && (ITEMS[key].cls === 'gem' || ITEMS[key].cls === 'ore');
  const exotic = foreign ? (side === 'sell' ? 2 : 2.5) : 1;                       // off-world goods: worth more, and dear to buy
  const base = PRICES[ITEMS[key].cls][side] * exotic, ally = target.kind === 'colony' && friendly(s.colonies[target.id]);
  return ally ? Math.round(base * (side === 'buy' ? 0.8 : 1.2)) : base;
};
export { priceFor };

/** Buy (n > 0) or sell (n < 0) one kind of item with whoever the player is talking to. Returns how many changed hands. */
export function trade(s, key, n) {
  const target = talkTarget(s), p = s.player;
  if (!target || target.kind === 'settler' || target.kind === 'rocket' || !tradable(key) || (n > 0 && !forSale(s).includes(key)) || (target.kind === 'colony' && s.colonies[target.id].status === 'enemy')) return 0;
  let moved = 0;
  if (n > 0) { const price = priceFor(s, target, key, 'buy'); moved = Math.min(n, Math.floor(s.credits / price)); s.credits -= moved * price; p.inventory[key] += moved; }
  else { moved = Math.min(-n, p.inventory[key]); s.credits += moved * priceFor(s, target, key, 'sell'); p.inventory[key] -= moved; }
  if (moved) {
    s.stats.trades = (s.stats.trades || 0) + 1;
    if (target.kind === 'colony') { const col = s.colonies[target.id]; col.standing = Math.min(100, col.standing + 1); if (n < 0) col.stock += moved; }
    if (target.kind === 'trader' && caravanHere(s)) s.daily.traded = true;
    s.events.push({ type: 'trade', key, n: n > 0 ? moved : -moved });
  }
  return moved;
}

export const GIFT = 5;          // crystals in one gift
/** Give a colony crystals. Raises how they see you; a big enough gift ends a feud. */
export function gift(s, id) {
  const col = s.colonies[id], p = s.player, target = talkTarget(s);
  if (!col || !target || target.id !== id || !spend(s, { gem: GIFT })) return false;
  col.stock += GIFT;
  col.standing = Math.min(100, col.standing + 12);
  s.stats.gifts = (s.stats.gifts || 0) + 1;
  if (col.status === 'enemy' && col.standing >= 0) { col.status = 'neutral'; news(s, `${col.name} accepts your peace`, id); }
  s.events.push({ type: 'gift', colony: id });
  return true;
}

export const ALLY_AT = 40;
export function proposeAlliance(s, id) {
  const col = s.colonies[id], target = talkTarget(s);
  if (!col || !target || target.id !== id || col.status !== 'neutral' || col.standing < ALLY_AT) return false;
  col.status = 'ally';
  s.stats.allies = (s.stats.allies || 0) + 1;
  news(s, `You and ${col.name} are now allies`, id);
  s.events.push({ type: 'alliance', colony: id });
  return true;
}

export function declareEnemy(s, id) {
  const col = s.colonies[id];
  if (!col || col.status === 'enemy' || col.status === 'vassal' || col.raider || col.player) return false;
  if (col.status === 'ally') s.stats.allies = Math.max(0, (s.stats.allies || 0) - 1);
  col.status = 'enemy'; col.standing = Math.min(col.standing, -40);
  news(s, `${col.name} is now your enemy`, id);
  s.events.push({ type: 'war', colony: id });
  return true;
}

/** The player's blaster hit a colonist (only enemies can be targeted). */
export function hitColonist(s, c) {
  const col = s.colonies[c.colony];
  c.hp -= BLASTER.damage * homeGuard(s, c);
  col.standing = Math.max(-100, col.standing - 6);
  if (c.hp <= 0 && col.raider) for (const k of real(s)) if (k.status !== 'enemy' && Math.hypot(k.x - c.x, k.z - c.z) < 40) k.standing = Math.min(100, k.standing + 8);   // defending a colony earns thanks
  if (c.hp <= 0) { c.state = 'down'; c.timer = col.raider ? 5 : 60; c.speed = 0; c.carry = 0; c.node = -1; s.stats.downed = (s.stats.downed || 0) + 1; s.events.push({ type: 'kill', x: c.x, z: c.z, colonist: c.id }); news(s, `${c.name} of ${col.name} is down`, col.id); }
}

/** Helping a colony against stalkers near its land earns goodwill. */
export function stalkerKilledNear(s, x, z) {
  for (const col of real(s)) if (col.status !== 'enemy' && Math.hypot(col.x - x, col.z - z) < 45) col.standing = Math.min(100, col.standing + 6);
}
export const itemName = (k) => ITEMS[k].name;
export const landOwner = (s, x, z, pad = 0) => real(s).find((col) => Math.hypot(col.x - x, col.z - z) < LAND + pad) || null;
export const colonyShelterNear = (s, x, z, dist) => s.colonies.some((col) => friendly(col) && !col.player && colonyBuildings(col).some((b) => b.type === 'shelter' && Math.hypot(b.x - x, b.z - z) < dist));
export { BUILDINGS };
/** May the player's blaster target this colonist? Declared enemies, raiders, and anyone raiding the player or an ally. */
export function hostileToPlayer(s, c) {
  if (c.state === 'down' || c.state === 'away') return false;
  if (s.colonies[c.colony].status === 'enemy') return true;
  const raid = s.raids.find((r) => r.members.includes(c.id));
  return !!raid && (raid.to === 'player' || (s.colonies[raid.to] && friendly(s.colonies[raid.to])));
}
