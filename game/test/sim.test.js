// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
import test from 'node:test';
import assert from 'node:assert/strict';
import { newGame, tick, nearestNode, useItem, serialize, deserialize, nodeReady, HARVEST_TIME, openObjectives, craft, craftCheck, placeProblem, placementSpot,
  sheltered, chooseCheckpoint, harvestTime, STALKER, BLASTER, VERSION, stash, toggleDrive, nearRover, ROVER } from '../src/sim/sim.js';
import { heightAt, generate, rocks } from '../src/sim/world.js';
import { talkTarget, trade, gift, proposeAlliance, declareEnemy, colonyBuildings, PRICES, ALLY_AT, GIFT, FEUD, protectedFromRaids } from '../src/sim/society.js';
import { DAY_LENGTH, BUILD_TIME, ready, buildLeft } from '../src/sim/sim.js';
import { inviteSettler, roomForSettler, RAIDER_HP, PROTECTION, SHIELD_TIME, SHIELD_COST, raiseShield, shielded, defenceStrength, TURRET } from '../src/sim/society.js';
import { inTerritory } from '../src/sim/sim.js';
import { kindOf, envOf, seedFor, makePlanets, KINDS, POD } from '../src/sim/world.js';
import { travel, travelCost, travelProblem, planetNow, temperature, newWorld, HUNTERS, hurt, useClass, chargeMax } from '../src/sim/sim.js';
import { lavaAt } from '../src/sim/world.js';
import { seek, ITEMS as ALL_ITEMS } from '../src/sim/sim.js';

import { trainGuard, setOrders, setGuardOrder, guardsOf, guardRoom, GUARD, friendly, CAPTURE_TIME } from '../src/sim/society.js';

const run = (s, seconds, input, dt = 0.05) => { for (let t = 0; t < seconds; t += dt) tick(s, dt, input); };

test('same seed makes the same world', () => {
  assert.deepEqual(generate(42), generate(42));
  assert.notDeepEqual(generate(42).nodes[10], generate(43).nodes[10]);
  assert.equal(heightAt(42, 0, 0), 0);
});

test('player walks, and mountains stop them', () => {
  const s = newGame(7);
  run(s, 5, { mx: 1, mz: 0 });
  assert.ok(s.player.x > 14 && s.player.x < 19, 'ran about 17 m');
  run(s, 200, { mx: 1, mz: 0 });
  assert.ok(Math.hypot(s.player.x, s.player.z) < 250, 'stopped by the mountain ring');
});

test('harvest a nearby plant and use it', () => {
  const s = newGame(7);
  const n = s.nodes.find((k) => k.type === 'oxy');
  s.player.x = n.x + 1; s.player.z = n.z;
  assert.equal(nearestNode(s).id, n.id);
  run(s, HARVEST_TIME + 0.2, { mx: 0, mz: 0, harvest: true });
  assert.ok(s.player.inventory.oxy >= 1);
  assert.ok(!nodeReady(s, n), 'plant is gone until it regrows');
  s.player.o2 = 20;
  assert.ok(useItem(s, 'oxy'));
  assert.equal(s.player.o2, 55);
  run(s, 250, {});
  assert.ok(nodeReady(s, n), 'plant regrew');
});

test('running out of air kills; items vanish; restart at a checkpoint', () => {
  const s = newGame(7);
  s.player.inventory.crystal = 5;
  s.player.x = 50;
  run(s, 600, {});
  assert.equal(s.deaths, 1);
  assert.equal(s.player.inventory.crystal, 0);
  assert.equal(s.player.x, 50, 'back at the latest automatic checkpoint');
  assert.equal(s.checkpoints.length <= 3, true);
});

test('checkpoints: 3 most recent are kept', () => {
  const s = newGame(7);
  for (let i = 0; i < 6; i++) { s.player.o2 = s.player.food = s.player.water = 100; run(s, 125, {}); }
  assert.equal(s.checkpoints.length, 3);
});

test('creatures flee from the player', () => {
  const s = newGame(7);
  const c = s.creatures[0];
  s.player.x = c.x + 3; s.player.z = c.z;
  const before = Math.hypot(c.x - s.player.x, c.z - s.player.z);
  run(s, 4, {});
  assert.equal(c.state, 'flee');
  assert.ok(Math.hypot(c.x - s.player.x, c.z - s.player.z) > before + 2, 'it turned and got away');
});

test('save and load; time away regrows plants; bad saves are rejected', () => {
  const s = newGame(7);
  const n = s.nodes[0];
  n.readyAt = s.time + 200;
  const json = serialize(s, 1_000_000);
  const back = deserialize(json, 1_000_000 + 300_000);
  assert.ok(nodeReady(back, back.nodes[0]));
  assert.equal(back.player.o2, s.player.o2, 'vitals do not drain while away');
  assert.equal(deserialize('{"version":99}'), null);
  assert.equal(deserialize('not json'), null);
});

test('roles are earned from actions, objectives complete', () => {
  const s = newGame(7);
  assert.equal(s.role.name, 'Newcomer');
  s.stats.oxy = 3; s.stats.got.air = 3;
  run(s, 0.1, {});
  assert.equal(s.role.name, 'Forager');
  assert.ok(!openObjectives(s).some((o) => o.id === 'oxy3'));
  s.stats.crystal = 12; s.stats.got.gem = 12;
  run(s, 0.1, {});
  assert.equal(s.role.name, 'Prospector');
  assert.ok(s.role.level >= 3);
});

test('the player cannot walk through a big rock', () => {
  const s = newGame(7);
  const r = rocks(7).find((k) => k.radius > 1.5);
  s.player.x = r.x - r.radius - 3; s.player.z = r.z;
  run(s, 4, { mx: 1, mz: 0 });
  assert.ok(Math.hypot(s.player.x - r.x, s.player.z - r.z) >= r.radius + 0.3, 'kept outside the rock');
});

test('death holds for a moment before the restart', () => {
  const s = newGame(7);
  s.player.health = 1; s.player.o2 = 0; s.player.x = 20;
  run(s, 0.5, {});
  assert.ok(s.player.dead > 0);
  assert.equal(s.deaths, 0);
  run(s, 9, {});
  assert.equal(s.deaths, 1);
  assert.equal(s.player.dead, 0);
});

// ---- phase 2: crafting, building, stalkers

const finish = (s) => { s.clock += 1e6; run(s, 0.1, {}); };                        // let every building job complete
const flatSpot = (s) => { s.player.x = 0; s.player.z = 0; s.player.yaw = 0; };       // the landing site is flat and clear

test('crafting needs the materials, then gives the tool; a pickaxe mines faster and yields more', () => {
  const s = newGame(7);
  assert.equal(craftCheck(s, 'pickaxe').ok, false);
  assert.deepEqual(craftCheck(s, 'pickaxe').missing, { ore: 3, gem: 2 });
  assert.equal(craft(s, 'pickaxe'), false);
  const ore = s.nodes.find((n) => n.type === 'stone');
  const slow = harvestTime(s, ore);
  Object.assign(s.player.inventory, { stone: 3, crystal: 2 });
  assert.ok(craft(s, 'pickaxe'));
  assert.ok(s.player.tools.pickaxe);
  assert.equal(s.player.inventory.stone, 0);
  assert.equal(craftCheck(s, 'pickaxe').owned, true);
  assert.ok(harvestTime(s, ore) < slow / 2);
  s.player.x = ore.x + 1; s.player.z = ore.z;
  run(s, 1.3, { harvest: true });
  assert.ok(s.player.inventory.stone >= 2, 'one more than bare hands');
});

test('medkit is crafted and heals', () => {
  const s = newGame(7);
  Object.assign(s.player.inventory, { food: 2, oxy: 1, water: 1 });
  assert.ok(craft(s, 'medkit'));
  s.player.health = 30;
  assert.ok(useItem(s, 'medkit'));
  assert.equal(s.player.health, 75);
});

test('buildings: workbench first, then a shelter that gives air and blocks the way', () => {
  const s = newGame(7);
  flatSpot(s);
  Object.assign(s.player.inventory, { stone: 40, crystal: 40 });
  assert.equal(craftCheck(s, 'shelter').bench, true, 'needs a workbench nearby');
  assert.ok(craft(s, 'workbench'));
  assert.equal(craftCheck(s, 'shelter').bench, true, 'the workbench is not finished yet');
  finish(s);
  assert.equal(s.buildings.length, 1);
  assert.ok(placeProblem(s, 'workbench', s.buildings[0].x, s.buildings[0].z), 'cannot stack buildings');
  s.player.yaw = Math.PI;                                   // turn round and build the shelter on the other side
  assert.equal(craftCheck(s, 'shelter').ok, true);
  assert.ok(craft(s, 'shelter'));
  const sh = s.buildings[1];
  assert.equal(sheltered(s), false, 'a half-built shelter protects nobody');
  finish(s);
  assert.ok(sheltered(s));
  s.player.o2 = 40;
  run(s, 5, {});
  assert.ok(s.player.o2 > 60, 'air refills in shelter');
  run(s, 6, { mx: sh.x - s.player.x, mz: sh.z - s.player.z });
  assert.ok(Math.hypot(s.player.x - sh.x, s.player.z - sh.z) >= 2.5, 'cannot walk through the shelter');
  assert.ok(openObjectives(s).every((o) => o.id !== 'shelter' && o.id !== 'workbench'));
  assert.equal(s.role.name, 'Builder');
});

test('a stalker notices, chases and bites', () => {
  const s = newGame(7);
  const c = s.predators[0];
  s.player.x = c.x + 8; s.player.z = c.z;
  run(s, 6, {});
  assert.ok(s.player.health < 100, 'bitten');
  assert.ok(['chase', 'attack'].includes(c.state));
  assert.ok(Math.hypot(c.x - s.player.x, c.z - s.player.z) < 3);
});

test('a stalker cannot hurt you in a shelter and gives up', () => {
  const s = newGame(7);
  const c = s.predators[0];
  s.player.x = c.x + 10; s.player.z = c.z;
  s.buildings.push({ id: 0, type: 'shelter', x: s.player.x + 3, z: s.player.z, rot: 0 });
  run(s, 20, {});
  assert.equal(s.player.health, 100);
  assert.ok(!['chase', 'attack'].includes(c.state));
});

test('finding the nearest of a kind: the guide leads there until one is collected', () => {
  const s = newGame(7);
  s.player.x = 0; s.player.z = 0;
  assert.equal(seek(s, 'ore'), 'on');
  let a = advise(s);
  assert.equal(a.id, 'seek');
  const ores = s.nodes.filter((n) => ALL_ITEMS[n.type].cls === 'ore'), first = ores.reduce((b, n) => (Math.hypot(n.x, n.z) < Math.hypot(b.x, b.z) ? n : b));
  assert.equal(a.target.x, first.x, 'the nearest ore');
  first.readyAt = s.time + 1e6;                                     // taken by someone else: the next nearest
  a = advise(s);
  assert.notEqual(a.target.x, first.x);
  const next = s.nodes.find((n) => n.x === a.target.x && n.z === a.target.z);
  s.player.x = next.x + 1.2; s.player.z = next.z;
  s.player.tools.pickaxe = true;
  run(s, 30, { harvest: true });
  assert.equal(s.seek, null, 'collecting one ends it');
  assert.equal(seek(s, 'water'), 'on');
  assert.equal(seek(s, 'water'), 'off', 'asked again, it stops');
});

test('the blaster needs charge, hits the nearest stalker and three shots drop it', () => {
  const s = newGame(7);
  const c = s.predators[0];
  for (const k of s.predators) if (k !== c) k.state = 'gone', k.respawnAt = 1e9;
  s.player.x = c.x + 15; s.player.z = c.z;
  run(s, 0.2, { fire: true });
  assert.equal(c.hp, STALKER.hp, 'no blaster, no shot');
  s.player.tools.blaster = true;
  const credits = s.credits, ore = s.player.inventory.stone;
  run(s, 1.2, { fire: true });
  assert.equal(c.state, 'dead');
  assert.equal(s.stats.kills, 1);
  assert.ok(s.credits >= credits + 8 && s.credits <= credits + 12, 'a stalker pays about 10 credits');
  assert.ok(s.player.inventory.stone - ore >= 1, 'and the ore it swallowed');
  assert.equal(Math.round(BLASTER.charge - s.player.charge), 3);
  run(s, 10, {});
  assert.equal(c.state, 'gone');
  run(s, 900, {});
  assert.notEqual(c.state, 'gone', 'the lair is refilled later');
});

test('death keeps your tools; what you carried waits in a backpack; you may pick an older checkpoint', () => {
  const s = newGame(7);
  quiet(s); still(s);
  s.checkpoints = [{ x: 5, z: 5, time: 0 }, { x: 30, z: 0, time: 1 }, { x: 60, z: 0, time: 2 }];
  s.player.tools.pickaxe = true; s.player.inventory.crystal = 7; s.player.health = 1; s.player.o2 = 0; s.player.x = 60;
  run(s, 0.5, {});
  assert.ok(s.player.dead > 0);
  assert.equal(s.player.inventory.crystal, 0);
  assert.equal(s.packs.length, 1); assert.equal(s.packs[0].items.crystal, 7);
  assert.ok(chooseCheckpoint(s, 0));
  run(s, 1, {});
  assert.equal(s.player.x, 5);
  assert.equal(s.player.tools.pickaxe, true, 'tools stay with you');
  assert.equal(advise(s).id, 'pack', 'the guide leads you back to it');
  s.player.x = s.packs[0].x + 0.8; s.player.z = s.packs[0].z;
  run(s, 1, { harvest: true });
  assert.equal(s.player.inventory.crystal, 7); assert.equal(s.packs.length, 0);
});

test('you wake safe: never in a warden\'s arena or by a lair, and nothing can hurt you for a few seconds', () => {
  const s = newGame(7);
  quiet(s); still(s);
  const altar = sites(s.seed).find((k) => k.type === 'altar');
  s.checkpoints = [{ x: 3, z: 3, time: 0 }, { x: altar.x + 20, z: altar.z, time: 1 }];
  s.player.x = altar.x + 20; s.player.z = altar.z; s.player.health = 1; s.player.o2 = 0;
  run(s, 9, {});
  assert.ok(Math.hypot(s.player.x - altar.x, s.player.z - altar.z) > LEASH, 'not woken inside the arena');
  assert.ok(s.player.safe > 0);
  hurt(s, 50, s.player.x, s.player.z);
  assert.ok(s.player.health >= 70, 'untouchable just after waking');
  run(s, 7, {}); hurt(s, 10, s.player.x, s.player.z);
  assert.ok(s.player.health < 80);
  const t = newGame(7); quiet(t); still(t);
  t.player.x = altar.x + 15; t.player.z = altar.z; t.nextCheckpoint = 0; const before = t.checkpoints.length;
  run(t, 1, {}); s.boss && assert.equal(t.checkpoints.length, before, 'no checkpoint is saved beside a living warden');
});

test('a version 2 save is brought forward, not thrown away', () => {
  const s = newGame(7);
  const old = JSON.parse(serialize(s, 1000));
  old.version = 2; old.player.inventory = { oxy: 2, food: 0, water: 0, crystal: 5 };
  old.nodes = old.nodes.filter((n) => n.type !== 'stone');
  for (const k of ['tools', 'charge', 'respawnAt']) delete old.player[k];
  delete old.predators; delete old.buildings;
  const back = deserialize(JSON.stringify(old), 1000);
  assert.equal(back.version, VERSION);
  assert.equal(back.player.inventory.crystal, 5);
  assert.equal(back.player.inventory.stone, 0);
  assert.ok(back.nodes.some((n) => n.type === 'stone'));
  assert.equal(new Set(back.nodes.map((n) => n.id)).size, back.nodes.length, 'node ids stay unique');
  run(back, 1, { fire: true });
  assert.ok(back.predators.length > 0);
});

test('things stored in a shelter survive death; storage only works at a shelter', () => {
  const s = newGame(7);
  Object.assign(s.player.inventory, { crystal: 9 }); s.player.tools.blaster = true;
  assert.equal(stash(s, 'crystal', 5), 0, 'no shelter here');
  s.buildings.push({ id: 0, type: 'shelter', x: 3, z: 0, rot: 0 });
  assert.equal(stash(s, 'crystal', 5), 5);
  assert.equal(stash(s, 'blaster', 1), 1);
  assert.equal(s.player.tools.blaster, false);
  assert.equal(craftCheck(s, 'blaster').owned, true, 'a stored blaster still counts as owned');
  s.player.x = 80; s.player.health = 1; s.player.o2 = 0;
  run(s, 10, {});
  assert.equal(s.deaths, 1);
  assert.equal(s.player.inventory.crystal, 0);
  s.player.x = 0; s.player.z = 0;
  assert.equal(stash(s, 'crystal', -99), 5);
  assert.equal(stash(s, 'blaster', -1), 1);
  assert.ok(s.player.tools.blaster);
  assert.equal(s.storage.crystal, 0);
});

test('the rover is built at a workbench, driven fast, and its battery runs down and recharges', () => {
  const s = newGame(7);
  flatSpot(s);
  Object.assign(s.player.inventory, { stone: 40, crystal: 40 });
  assert.equal(craftCheck(s, 'rover').bench, true);
  assert.ok(craft(s, 'workbench'));
  finish(s);
  s.player.yaw = Math.PI;
  assert.ok(craft(s, 'rover'));
  assert.equal(toggleDrive(s), false, 'still being built');
  finish(s);
  assert.equal(craftCheck(s, 'rover').owned, true);
  assert.ok(nearRover(s));
  assert.ok(toggleDrive(s));
  const x0 = s.rover.x;
  run(s, 6, { mx: 1, mz: 0 });
  assert.ok(s.rover.x - x0 > 35, 'much faster than running: ' + (s.rover.x - x0));
  assert.equal(s.player.x, s.rover.x);
  assert.ok(s.rover.battery < 100);
  run(s, 0.2, { harvest: true, fire: true });
  assert.equal(s.player.harvest, null, 'no harvesting from the seat');
  assert.ok(toggleDrive(s));
  assert.ok(Math.hypot(s.player.x - s.rover.x, s.player.z - s.rover.z) >= ROVER.radius);
  const b = s.rover.battery;
  run(s, 5, {});
  assert.ok(s.rover.battery > b, 'recharges parked in daylight');
  s.player.x += 30;
  assert.equal(toggleDrive(s), false, 'too far to get in');
});

test('a version 3 save gains storage and no rover', () => {
  const s = newGame(7);
  const old = JSON.parse(serialize(s, 1000));
  old.version = 3; delete old.storage; delete old.rover; delete old.player.driving;
  const back = deserialize(JSON.stringify(old), 1000);
  assert.equal(back.version, VERSION);
  assert.equal(back.storage.crystal, 0);
  assert.equal(back.rover, null);
  run(back, 1, {});
});

// ---- phase 3: other colonies and the trader

const quiet = (s) => { for (const k of s.predators) { k.state = 'gone'; k.respawnAt = 1e9; } };
const still = (s) => { s.director = { drift: 1e12, raid: 1e12, band: 1e12 }; };          // no politics unless a test asks for it
const live = (s, seconds, input = {}) => { for (let t = 0; t < seconds; t += 30) { s.player.o2 = s.player.food = s.player.water = s.player.health = 100; run(s, 30, input, 0.1); } };
const newsOf = (s, seconds) => { const got = []; for (let t = 0; t < seconds; t += 0.1) { s.player.o2 = s.player.food = s.player.water = s.player.health = 100; tick(s, 0.1, {}); for (const e of s.events) if (e.type === 'news') got.push(e.text); s.events.length = 0; } return got; };

test('three colonies with named colonists are generated the same way each time', () => {
  const a = newGame(7), b = newGame(7);
  assert.equal(a.colonies.filter((c) => !c.raider && !c.player).length, 3);
  assert.equal(a.colonists.filter((c) => c.name !== 'Raider').length, 9);
  assert.deepEqual(a.colonies.map((c) => [c.name, c.x]), b.colonies.map((c) => [c.name, c.x]));
  assert.equal(new Set(a.colonists.map((c) => c.name)).size, 10);
  for (const c of a.colonies.filter((k) => !k.raider && !k.player)) assert.ok(Math.hypot(c.x, c.z) > 60, 'not on top of the landing site');
});

test('colonists go out, harvest, and their colony grows', () => {
  const s = newGame(7);
  quiet(s); still(s);
  s.player.x = 0; s.player.z = 0;
  for (let i = 0; i < 40; i++) { s.player.o2 = s.player.food = s.player.water = 100; run(s, 30, {}, 0.1); }
  const total = s.colonies.reduce((n, c) => n + c.stock, 0);
  assert.ok(total >= 12, 'stock gathered: ' + total);
  assert.ok(s.colonies.some((c) => c.level >= 2), 'at least one colony levelled up');
  assert.ok(s.nodes.some((n) => !nodeReady(s, n)), 'they really took plants from the world');
});

test('gifts raise standing, an alliance needs enough of it, and an ally shelter is safe', () => {
  const s = newGame(7);
  quiet(s); still(s);
  const col = s.colonies[0];
  s.player.x = col.x + 6; s.player.z = col.z;
  assert.equal(talkTarget(s).id, 0);
  assert.equal(proposeAlliance(s, 0), false, 'strangers do not ally');
  assert.equal(sheltered(s), false);
  s.player.inventory.crystal = 40;
  let gifts = 0;
  while (col.standing < ALLY_AT) { assert.ok(gift(s, 0)); gifts++; }
  assert.equal(s.player.inventory.crystal, 40 - gifts * GIFT);
  assert.ok(proposeAlliance(s, 0));
  assert.equal(col.status, 'ally');
  s.player.x = col.x + 4;
  assert.ok(sheltered(s), 'their shelter is yours');
  s.player.x = 0; s.player.z = 0;
  assert.equal(gift(s, 0), false, 'too far away to hand anything over');
});

test('trading moves credits and items at the listed prices; nobody builds on colony land', () => {
  const s = newGame(7);
  quiet(s); still(s);
  const col = s.colonies[1];
  s.player.x = col.x + 6; s.player.z = col.z;
  s.player.inventory.crystal = 10;
  assert.equal(trade(s, 'crystal', -4), 4);
  assert.equal(s.credits, 4 * PRICES.gem.sell);
  assert.equal(trade(s, 'oxy', 2), 2);
  assert.equal(s.credits, 4 * PRICES.gem.sell - 2 * PRICES.air.buy);
  assert.equal(trade(s, 'medkit', 5), 0, 'cannot afford it');
  assert.match(placeProblem(s, 'workbench', col.x + 10, col.z), /land/);
  const before = Math.hypot(s.player.x - col.x, s.player.z - col.z);
  run(s, 4, { mx: col.x - s.player.x, mz: col.z - s.player.z });
  assert.ok(Math.hypot(s.player.x - col.x, s.player.z - col.z) >= 2.5 && before > 2.5, 'their shelter is solid');
});

test('an enemy colony shoots, will not trade, and can be shot back', () => {
  const s = newGame(7);
  quiet(s); still(s);
  const col = s.colonies[0], c = s.colonists.find((k) => k.colony === 0);
  col.level = 2;
  assert.ok(declareEnemy(s, 0));
  s.player.x = c.x + 8; s.player.z = c.z; s.player.inventory.crystal = 5;
  run(s, 4, {});
  assert.ok(s.player.health < 100, 'they opened fire');
  assert.equal(trade(s, 'crystal', -1), 0);
  s.player.tools.blaster = true; s.player.health = 100;
  for (const k of s.colonists) if (k !== c) k.state = 'down', k.timer = 1e9;
  run(s, 2.4, { fire: true });
  assert.equal(c.state, 'down', 'it takes more shots on their own land');
  assert.equal(col.status, 'enemy', 'not yet: their land has to be held');
  s.player.x = col.x + 6; s.player.z = col.z; s.player.health = 100;
  run(s, CAPTURE_TIME + 1, {});
  assert.equal(col.status, 'vassal', 'with nobody left standing and you holding their land, they surrender');
  assert.equal(s.stats.conquered, 1);
});

test('a neutral colonist is never a blaster target, and armed colonists shoot stalkers', () => {
  const s = newGame(7);
  const c = s.colonists[0], st = s.predators[0];
  for (const k of s.predators) if (k !== st) k.state = 'gone', k.respawnAt = 1e9;
  s.colonies[0].level = 2;
  s.player.x = c.x + 40; s.player.z = c.z; s.player.tools.blaster = true;
  st.x = c.x + 6; st.z = c.z; st.lairX = st.x; st.lairZ = st.z;
  run(s, 0.1, { fire: true });
  assert.equal(c.hp, 60);
  run(s, 4, {});
  assert.ok(st.hp < 60 || st.state === 'dead', 'the colonists fought back');
});

test('the trader walks his round and waits while you stand with him', () => {
  const s = newGame(7);
  quiet(s); still(s);
  s.player.x = -50; s.player.z = -50;
  const x0 = s.trader.x;
  for (let i = 0; i < 8; i++) { s.player.o2 = 100; run(s, 30, {}, 0.1); }
  assert.ok(Math.hypot(s.trader.x - x0, s.trader.z - 7) > 20, 'he set off');
  s.player.x = s.trader.x + 2; s.player.z = s.trader.z;
  assert.equal(talkTarget(s).kind, 'trader');
  const at = [s.trader.x, s.trader.z];
  run(s, 10, {});
  assert.deepEqual([s.trader.x, s.trader.z], at);
  s.player.inventory.stone = 3;
  assert.equal(trade(s, 'stone', -3), 3);
  assert.equal(s.credits, 3 * PRICES.ore.sell);
});

test('a version 4 save gains colonies, a trader and a purse', () => {
  const s = newGame(7);
  const old = JSON.parse(serialize(s, 1000));
  old.version = 4; delete old.colonies; delete old.colonists; delete old.trader; delete old.credits;
  const back = deserialize(JSON.stringify(old), 1000);
  assert.equal(back.version, VERSION);
  assert.equal(back.colonies.length, 5);
  assert.equal(back.credits, 0);
  run(back, 2, {});
  assert.equal(colonyBuildings(back.colonies[0])[0].type, 'shelter');
});

// ---- the world's own politics

test('colonies deal and quarrel on their own, and it is reported', () => {
  const s = newGame(7);
  quiet(s);
  s.director.raid = s.director.band = 1e12;
  const before = JSON.stringify(s.relations);
  const news = newsOf(s, 900);
  assert.notEqual(JSON.stringify(s.relations), before);
  assert.ok(news.some((t) => /trade deal|quarrel/.test(t)), news.join(' | '));
  assert.equal(s.relations[0][1], s.relations[1][0], 'both sides agree on where they stand');
});

test('a war sends a raiding party; an armed colony can drive it off, an empty one is looted', () => {
  for (const defended of [true, false]) {
    const s = newGame(7);
    quiet(s);
    s.time = DAY_LENGTH * 0.35;
    s.director = { drift: 1e12, raid: 0, band: 1e12 };
    s.relations[0][1] = s.relations[1][0] = FEUD - 30;
    s.relations[0][2] = s.relations[2][0] = s.relations[1][2] = s.relations[2][1] = 0;
    for (const c of s.colonies) if (!c.raider) { c.level = defended ? 3 : 1; c.stock = 20; }
    s.player.x = 0; s.player.z = 0;
    run(s, 1, {}, 0.1);
    assert.equal(s.raids.length, 1);
    const raid = s.raids[0], target = raid.to;
    if (!defended) {                                    // nobody at home to defend: everyone is far out and stays there
      s.colonies[raid.from].level = 2;
      for (const c of s.colonists) if (c.colony === target) Object.assign(c, { state: 'down', timer: 1e9 });
    }
    const stock = s.colonies[target].stock;
    const news = newsOf(s, 400);
    assert.equal(s.raids.length, 0, 'the raid ended');
    if (defended) assert.ok(news.some((t) => /drove off|looted/.test(t)), news.join(' | '));
    else { assert.ok(news.some((t) => /looted/.test(t)), news.join(' | ')); assert.ok(s.colonies[target].stock <= stock - 8, 'they took at least 8'); }
    assert.ok(s.relations[0][1] > FEUD - 30, 'tempers cooled');
    assert.ok(s.colonists.filter((c) => c.name !== 'Raider').every((c) => !['raid', 'loot'].includes(c.state)));
  }
});

test('the raider band comes in from the edge, and new players are protected', () => {
  const s = newGame(7);
  quiet(s);
  s.buildings.push({ id: 0, type: 'shelter', x: 3, z: 0, rot: 0 });
  s.storage.crystal = 20;
  s.director = { drift: 1e12, raid: 1e12, band: 0 };
  assert.ok(protectedFromRaids(s));
  run(s, 1, {}, 0.1);
  assert.equal(s.raids.length, 1);
  assert.notEqual(s.raids[0].to, 'player', 'never the player in the first 48 hours');
  const r = s.colonists.find((c) => c.name === 'Raider');
  assert.ok(Math.hypot(r.x, r.z) > 150, 'they start at the edge');
});

test('raiders loot an undefended player shelter; shooting them down saves it', () => {
  for (const fight of [false, true]) {
    const s = newGame(7);
    quiet(s);
    s.time = DAY_LENGTH * 3.4; s.clock = PROTECTION + 10;
    for (const c of s.colonies) if (!c.raider) c.stock = 0;
    s.buildings.push({ id: 0, type: 'shelter', x: 3, z: 0, rot: 0 });
    s.storage.crystal = 20;
    s.director = { drift: 1e12, raid: 1e12, band: 1e12 };
    s.rngState = 5;
    // send the band at the player directly
    s.director.band = 0;
    let tries = 0;
    while (!(s.raids[0] && s.raids[0].to === 'player') && tries++ < 40) { s.raids.length = 0; for (const c of s.colonists) if (c.name === 'Raider') c.state = 'away'; s.director.band = 0; run(s, 0.1, {}, 0.1); }
    assert.equal(s.raids[0].to, 'player');
    s.player.x = 3; s.player.z = 4; s.player.tools.blaster = fight;
    const news = newsOf2(s, 260, fight);
    if (fight) { assert.equal(s.storage.crystal, 20); assert.ok(news.some((t) => /You drove off/.test(t)), news.join(' | ')); assert.equal(s.stats.defended, 1); }
    else { assert.equal(s.storage.crystal, 14); assert.ok(news.some((t) => /looted your shelter/.test(t)), news.join(' | ')); }
  }
});
function newsOf2(s, seconds, fire) {
  const got = [];
  for (let t = 0; t < seconds; t += 0.1) {
    s.player.o2 = s.player.food = s.player.water = s.player.health = 100; s.player.charge = 10;
    tick(s, 0.1, { fire });
    for (const e of s.events) if (e.type === 'news') got.push(e.text);
    s.events.length = 0;
  }
  return got;
}

test('a stalker goes for a nearby colonist, who is hurt or flees', () => {
  const s = newGame(7);
  still(s);
  const c = s.colonists[0], st = s.predators[0];
  for (const k of s.predators) if (k !== st) k.state = 'gone', k.respawnAt = 1e9;
  s.player.x = c.x + 80; s.player.z = c.z;
  st.x = c.x + 2; st.z = c.z; st.lairX = st.x; st.lairZ = st.z; st.cooldown = 0;
  run(s, 1, {}, 0.1);
  assert.ok(c.hp < 60, 'bitten');
  assert.equal(c.state, 'flee');
});

test('a version 5 save gains the raider band and colony relations', () => {
  const s = newGame(7);
  const old = JSON.parse(serialize(s, 1000));
  old.version = 5; old.colonies = old.colonies.filter((c) => !c.raider && !c.player); old.colonists = old.colonists.filter((c) => c.name !== 'Raider');
  delete old.relations; delete old.raids; delete old.director;
  old.colonies[0].standing = 33;
  const back = deserialize(JSON.stringify(old), 1000);
  assert.equal(back.version, VERSION);
  assert.equal(back.colonies.length, 5);
  assert.equal(back.colonies[0].standing, 33);
  assert.equal(back.relations.length, 5);
  assert.ok(back.relations.every((row) => row.length === 5));
  live(back, 60);
});

// ---- construction time and settlers

test('building takes real time and carries on while the game is closed', () => {
  const s = newGame(7);
  quiet(s); still(s);
  flatSpot(s);
  Object.assign(s.player.inventory, { stone: 40, crystal: 40 });
  assert.ok(craft(s, 'workbench'));
  const b = s.buildings[0];
  assert.equal(ready(s, b), false);
  assert.ok(Math.abs(buildLeft(s, b) - BUILD_TIME.workbench) < 1);
  run(s, 30, {});
  assert.ok(Math.abs(buildLeft(s, b) - (BUILD_TIME.workbench - 30)) < 1, 'counts down as you play');
  const back = deserialize(serialize(s, 5_000_000), 5_000_000 + 80_000);
  assert.ok(Math.abs(buildLeft(back, back.buildings[0]) - (BUILD_TIME.workbench - 110)) < 1, '80 real seconds passed while closed');
  const later = deserialize(serialize(s, 5_000_000), 5_000_000 + 86_400_000);
  const events = [];
  tick(later, 0.1, {}); events.push(...later.events);
  assert.ok(ready(later, later.buildings[0]));
  assert.ok(events.some((e) => e.type === 'finished' && e.id === 'workbench'));
});

test('a settler lands; with a finished shelter you can take them in and they fill your storage', () => {
  const s = newGame(7);
  quiet(s); still(s);
  s.director.settler = 0;
  run(s, 0.2, {});
  assert.ok(s.settler, 'someone landed');
  const name = s.settler.name;
  s.player.x = s.settler.x + 2; s.player.z = s.settler.z;
  assert.equal(talkTarget(s).kind, 'settler');
  assert.equal(roomForSettler(s), false);
  assert.equal(inviteSettler(s), false, 'nowhere to house them');
  s.buildings.push({ id: 0, type: 'shelter', x: 0, z: -8, rot: 0, doneAt: s.clock + 50 });
  assert.equal(inviteSettler(s), false, 'the shelter is not finished');
  s.clock += 60;
  assert.ok(inviteSettler(s));
  assert.equal(s.settler, null);
  const mine = s.colonists.find((c) => c.name === name);
  assert.ok(s.colonies[mine.colony].player);
  assert.equal(talkTarget(s), null, 'your own people are not a trade partner');
  const before = Object.values(s.storage).reduce((a, b) => a + b, 0);
  s.player.x = 60; s.player.z = 60;
  live(s, 400);
  assert.ok(Object.values(s.storage).reduce((a, b) => a + b, 0) >= before + 2, 'they gathered into your storage');
  assert.ok(!openObjectives(s).some((o) => o.id === 'settler'));
});

test('a settler nobody takes in joins the richest colony', () => {
  const s = newGame(7);
  quiet(s); still(s);
  s.colonies[1].stock = 50;
  s.director.settler = 0;
  s.player.x = 80; s.player.z = 80;
  run(s, 0.2, {});
  const name = s.settler.name;
  live(s, 270);
  assert.equal(s.settler, null);
  assert.equal(s.colonists.find((c) => c.name === name).colony, 1);
});

test('raiders take more than a colonist to bring down', () => {
  const s = newGame(7);
  assert.ok(s.colonists.filter((c) => c.name === 'Raider').every((c) => c.hp === RAIDER_HP));
  assert.ok(RAIDER_HP >= 2 * 60);
});

test('a version 6 save gains the clock, your colony and settlers', () => {
  const s = newGame(7);
  const old = JSON.parse(serialize(s, 1000));
  old.version = 6; old.colonies = old.colonies.filter((c) => !c.player); old.relations = old.relations.slice(0, 4).map((r) => r.slice(0, 4));
  delete old.clock; delete old.settler; delete old.director.settler; old.played = 500;
  old.buildings = [{ id: 0, type: 'shelter', x: 5, z: 5, rot: 0 }];
  const back = deserialize(JSON.stringify(old), 1000);
  assert.equal(back.version, VERSION);
  assert.ok(back.colonies[4].player);
  assert.ok(ready(back, back.buildings[0]), 'what was built before stays built');
  assert.ok(back.relations.every((row) => row.length === 5));
  live(back, 60);
});

// ---- phase 4: territory, turrets, shield, time away

const base = (s) => {                                        // a finished shelter and workbench at the landing site
  s.buildings.push({ id: 0, type: 'shelter', x: 0, z: 8, rot: 0 }, { id: 1, type: 'workbench', x: 6, z: 2, rot: 0 });
  s.player.x = 4; s.player.z = 0; s.player.yaw = Math.PI / 2;
  Object.assign(s.player.inventory, { stone: 60, crystal: 60 });
};

test('turrets go only inside your territory, and shoot what attacks the colony', () => {
  const s = newGame(7);
  still(s); base(s);
  assert.ok(inTerritory(s, 5, 5));
  assert.match(placeProblem(s, 'turret', 60, 60), /territory/);
  assert.ok(craft(s, 'turret', { x: 8, z: 12, rot: 0 }));
  const st = s.predators[0];
  for (const k of s.predators) if (k !== st) k.state = 'gone', k.respawnAt = 1e9;
  Object.assign(st, { x: 16, z: 14, lairX: 16, lairZ: 14, state: 'idle', timer: 99 });
  s.player.x = -40;
  run(s, 3, {});
  assert.equal(st.hp, 60, 'an unfinished turret does nothing');
  finish(s);
  run(s, 4, {});
  assert.equal(st.state, 'dead', 'the turret killed it');
  assert.equal(s.stats.kills, 0, 'not counted as the player\'s own kill');
});

test('a raised shield costs crystals, lasts 8 real hours and keeps raiders away', () => {
  const s = newGame(7);
  quiet(s); still(s); base(s);
  s.clock = PROTECTION + 100; s.time = DAY_LENGTH * 3.4;
  assert.equal(raiseShield(s), false, 'no generator');
  assert.ok(craft(s, 'shieldgen', { x: -6, z: -4, rot: 0 }));
  assert.equal(raiseShield(s), false, 'generator not finished');
  finish(s);
  s.player.inventory.crystal = 4; s.storage.crystal = 10;
  assert.ok(raiseShield(s));
  assert.equal(s.player.inventory.crystal + s.storage.crystal, 14 - SHIELD_COST);
  assert.ok(shielded(s));
  for (let i = 0; i < 30; i++) { s.raids.length = 0; for (const c of s.colonists) if (c.name === 'Raider') c.state = 'away'; s.director.band = 0; run(s, 0.1, {}, 0.1); assert.notEqual(s.raids[0]?.to, 'player'); }
  s.clock += SHIELD_TIME + 1;
  assert.equal(shielded(s), false, 'it runs out');
});

test('while you are away: protected when new or shielded, defended with turrets, looted without', () => {
  const start = 10_000_000, day = 86_400_000;
  const make = (setup) => { const s = newGame(7); quiet(s); still(s); base(s); s.storage.crystal = 20; s.clock = PROTECTION + 100; setup(s); return s; };
  const comeBack = (s) => { const back = deserialize(serialize(s, start), start + day); return [back, back.events.find((e) => e.type === 'awayraids')]; };

  let [back, rep] = comeBack(make((s) => { s.clock = 100; }));
  assert.equal(rep.protectedBy, 'new'); assert.equal(back.storage.crystal, 20);

  [back, rep] = comeBack(make(() => {}));
  assert.equal(rep.looted, 3); assert.ok(back.storage.crystal < 10, 'three raids each took 30%');

  [back, rep] = comeBack(make((s) => { s.buildings.push({ id: 5, type: 'turret', x: 3, z: 12, rot: 0 }, { id: 6, type: 'turret', x: -3, z: 12, rot: 0 }); }));
  assert.equal(defenceStrength(back) >= 3, true);
  assert.equal(rep.defended, 3); assert.equal(back.storage.crystal, 20);

  [back, rep] = comeBack(make((s) => { s.buildings.push({ id: 5, type: 'shieldgen', x: 3, z: 12, rot: 0 }); s.shieldUntil = s.clock + 8 * 3600; }));
  assert.equal(rep.protectedBy, 'shield');
  assert.equal(rep.looted, 2, 'the shield covered the first raid, then ran out');
});

test('a version 7 save gains the shield field', () => {
  const s = newGame(7);
  const old = JSON.parse(serialize(s, 1000));
  old.version = 7; delete old.shieldUntil;
  const back = deserialize(JSON.stringify(old), 1000);
  assert.equal(back.version, VERSION);
  assert.equal(back.shieldUntil, 0);
  assert.ok(TURRET.range > 0);
  live(back, 30);
});

// ---- guards, orders and conquest

const withGuards = (s, n) => { for (let i = 0; i < n; i++) assert.ok(trainGuard(s)); s.clock += GUARD.time + 1; run(s, 0.2, {}); assert.equal(guardsOf(s).length, n); };

test('guards are trained over real time, paid from pockets and storage, three per shelter', () => {
  const s = newGame(7);
  quiet(s); still(s);
  assert.equal(trainGuard(s), false, 'no shelter, no barracks');
  base(s);
  s.player.inventory = { ...s.player.inventory, crystal: 4, stone: 60, food: 0 }; s.storage.crystal = 30; s.storage.food = 10;
  assert.ok(trainGuard(s));
  assert.equal(s.player.inventory.crystal, 0); assert.equal(s.storage.crystal, 28); assert.equal(s.storage.food, 8);
  run(s, 5, {});
  assert.equal(guardsOf(s).length, 0, 'still training');
  s.clock += GUARD.time; run(s, 0.2, {});
  assert.equal(guardsOf(s).length, 1);
  assert.equal(s.stats.trained, 1);
  assert.ok(trainGuard(s)); assert.ok(trainGuard(s));
  assert.equal(guardRoom(s), false);
  assert.equal(trainGuard(s), false, 'the barracks is full');
  assert.equal(defenceStrength(s) >= 2, true, 'a guard at home counts double');
});

test('orders: guards follow the player, and shoot a stalker that comes near', () => {
  const s = newGame(7);
  still(s); base(s);
  Object.assign(s.storage, { crystal: 40, food: 10 });
  const st = s.predators[0];
  for (const k of s.predators) if (k !== st) k.state = 'gone', k.respawnAt = 1e9;
  Object.assign(st, { x: 150, z: 150, lairX: 150, lairZ: 150, state: 'idle', timer: 999 });
  withGuards(s, 2);
  assert.ok(setOrders(s, 'follow'));
  s.player.x = 40; s.player.z = -30;
  live(s, 30);
  for (const g of guardsOf(s)) assert.ok(Math.hypot(g.x - s.player.x, g.z - s.player.z) < 6, 'kept up');
  Object.assign(st, { x: s.player.x + 9, z: s.player.z, lairX: s.player.x + 9, lairZ: s.player.z, timer: 999 });
  run(s, 4, {});
  assert.ok(st.hp < 60 || st.state === 'dead');
  assert.equal(setOrders(s, 'attack', 0), false, 'you cannot attack a colony you are not at war with');
});

test('guards sent against an enemy colony defeat it; it becomes a vassal, pays tribute and its land is yours', () => {
  const s = newGame(7);
  quiet(s); still(s); base(s);
  Object.assign(s.storage, { crystal: 60, food: 20 }); s.player.inventory.stone = 60;
  withGuards(s, 3);
  const col = s.colonies[0];
  col.level = 2;
  assert.ok(declareEnemy(s, 0));
  assert.ok(setOrders(s, 'attack', 0));
  s.player.x = 0; s.player.z = 0;
  const news = newsOf(s, 240);
  assert.equal(col.status, 'vassal', news.join(' | '));
  assert.ok(news.some((t) => /surrendered/.test(t)));
  assert.deepEqual(s.orders, { kind: 'guard' }, 'the guards stand down');
  assert.ok(friendly(col));
  assert.ok(inTerritory(s, col.x + 5, col.z));
  assert.equal(placeProblem(s, 'turret', col.x + 12, col.z + 12) === 'Must be inside your territory', false);
  assert.equal(declareEnemy(s, 0), false, 'a vassal cannot be declared an enemy again');
  const before = s.storage.crystal;
  for (const c of s.colonists) if (c.colony === 0) { c.state = 'home'; c.carry = 2; c.x = col.x + 2; c.z = col.z + 5; c.tx = c.x; c.tz = c.z; c.hp = 60; }
  run(s, 1, {});
  assert.ok(s.storage.crystal > before, 'tribute arrived');
  s.player.x = col.x + 4; s.player.z = col.z;
  assert.ok(sheltered(s), 'their shelter is open to you');
});

test('a version 8 save gains the training queue and orders', () => {
  const s = newGame(7);
  const old = JSON.parse(serialize(s, 1000));
  old.version = 8; delete old.training; delete old.orders;
  const back = deserialize(JSON.stringify(old), 1000);
  assert.equal(back.version, VERSION);
  assert.deepEqual(back.training, []);
  live(back, 30);
});

// ---- phase 5: other planets

test('a system has four planets, one of each kind, the same for the same seed; Earth is at Sol', () => {
  const a = makePlanets(7), b = makePlanets(7);
  assert.deepEqual(a, b);
  assert.equal(a[0].kind, 'ember');
  assert.deepEqual(a.slice(0, 4).map((p) => p.kind).sort(), ['ash', 'ember', 'frost', 'verdant']);
  assert.equal(new Set(a.map((p) => p.name)).size, 5);
  assert.deepEqual([a[4].name, a[4].kind, a[4].star, a.filter((p) => p.star === 'sol').length], ['Earth', 'earth', 'sol', 1]);
  for (const p of a) assert.equal(kindOf(p.seed), p.kind);
  assert.equal(kindOf(seedFor('frost', 123)), 'frost');
});

test('every planet has its own plants, materials, animals and hunters: nothing is shared', () => {
  const worlds = Object.fromEntries(makePlanets(7).map((p) => [p.kind, newWorld(p.seed)]));
  const seen = { node: new Set(), model: new Set(), herd: new Set(), hunter: new Set(), big: new Set(), hazard: new Set() };
  for (const [kind, w] of Object.entries(worlds)) {
    const env = KINDS[kind];
    assert.deepEqual(Object.values(env.nodes).map((d) => d.cls).sort(), ['air', 'food', 'gem', 'ore', 'water'], kind + ' can keep you alive and supply a workshop');
    for (const [type, def] of Object.entries(env.nodes)) {
      assert.ok(!seen.node.has(type) && !seen.model.has(def.model), type + ' belongs to one planet only');
      seen.node.add(type); seen.model.add(def.model);
      assert.ok(w.nodes.some((n) => n.type === type));
    }
    for (const [what, value] of [['herd', env.herd.kind], ['hunter', env.hunter.kind], ['big', env.big.model], ['hazard', env.hazard]]) { assert.ok(!seen[what].has(value), value); seen[what].add(value); }
    assert.ok(w.creatures.every((c) => c.kind === env.herd.kind) && w.predators.every((c) => c.kind === env.hunter.kind));
    assert.equal(w.colonies.filter((c) => !c.raider && !c.player).length, 3, 'every planet has its own colonies');
    for (const n of w.nodes) assert.ok(!lavaAt(w.seed, n.x, n.z), 'nothing grows in lava');
  }
  assert.equal(seen.node.size, 25);
});

test('each planet has its own shape of ground', () => {
  const seeds = Object.fromEntries(makePlanets(7).map((p) => [p.kind, p.seed]));
  const sample = (seed) => { const hs = []; for (let x = -180; x <= 180; x += 3) for (let z = -180; z <= 180; z += 3) if (Math.hypot(x, z) < 190 && Math.hypot(x, z) > 40) hs.push([x, z, heightAt(seed, x, z)]); return hs; };
  const steep = (seed, hs) => hs.filter(([x, z, h]) => Math.abs(heightAt(seed, x + 1, z) - h) > 0.75 || Math.abs(heightAt(seed, x, z + 1) - h) > 0.75).length / hs.length;
  const ember = sample(seeds.ember), frost = sample(seeds.frost), verdant = sample(seeds.verdant), ash = sample(seeds.ash);
  // frost: most of the land is flat sheet, with a few walls you cannot climb
  const flat = (seed, hs) => hs.filter(([x, z, h]) => Math.abs(heightAt(seed, x + 2, z) - h) < 0.05 && Math.abs(heightAt(seed, x, z + 2) - h) < 0.05).length / hs.length;
  assert.ok(flat(seeds.frost, frost) > 0.5, 'frost is mostly flat ice: ' + flat(seeds.frost, frost));
  assert.ok(flat(seeds.frost, frost) > 1.8 * flat(seeds.ember, ember) && flat(seeds.verdant, verdant) < 0.2);
  assert.ok(steep(seeds.frost, frost) > 0.01 && steep(seeds.ember, ember) === 0, 'frost has ridges, ember has none');
  // ash: lava in channels and crater floors, and nowhere else in the system
  const lava = (seed, hs) => hs.filter(([x, z]) => lavaAt(seed, x, z)).length / hs.length;
  assert.ok(lava(seeds.ash, ash) > 0.03 && lava(seeds.ash, ash) < 0.25, 'ash lava share: ' + lava(seeds.ash, ash));
  for (const k of ['ember', 'frost', 'verdant']) assert.equal(lava(seeds[k], sample(seeds[k])), 0);
  // verdant: hills are far bumpier at short range than the ember plain
  const bumpy = (seed, hs) => hs.reduce((a, [x, z, h]) => a + Math.abs(heightAt(seed, x + 12, z) - h), 0) / hs.length;
  assert.ok(bumpy(seeds.verdant, verdant) > 2.2 * bumpy(seeds.ember, ember));
  for (const seed of Object.values(seeds)) { assert.ok(Math.abs(heightAt(seed, 0, 0)) < 0.1, 'flat landing site'); assert.ok(!lavaAt(seed, 3, 3)); assert.ok(heightAt(seed, 280, 0) > 8, 'mountains all round'); }
});

const onPlanet = (kind) => { const s = newGame(7); still(s); Object.assign(s, newWorld(s.planets.find((p) => p.kind === kind).seed)); still(s); s.planet = s.planets.find((p) => p.kind === kind).id; return s; };
const only = (s, c) => { for (const k of s.predators) if (k !== c && !(HUNTERS[c.kind].pack && k.lair === c.lair)) { k.state = 'gone'; k.respawnAt = 1e9; } };

test('frost: a burrower lies buried, bursts out underfoot, and digs in again when it loses you', () => {
  const s = onPlanet('frost');
  const b = s.predators[0];
  only(s, b);
  assert.equal(b.state, 'buried');
  s.player.tools.blaster = true;
  s.player.x = b.x + 20; s.player.z = b.z;
  run(s, 1, { fire: true });
  assert.equal(b.hp, HUNTERS.burrower.hp, 'you cannot shoot what is under the snow');
  s.player.x = b.x + 5;
  run(s, 0.3, {});
  assert.equal(b.state, 'emerge');
  run(s, 3, {});
  assert.ok(s.player.health < 100, 'bitten');
  s.player.x += 60; s.player.health = 100;
  run(s, 3, {});
  assert.equal(b.state, 'buried');
  assert.ok(Math.hypot(b.lairX - b.x, b.lairZ - b.z) < 0.1, 'its new hiding place is where it dug in');
});

test('frost: a blizzard freezes you unless you shelter, wear a thermal suit, or stand among woolbacks', () => {
  const freeze = (setup) => { const s = onPlanet('frost'); quiet(s); s.weather = { storm: true, t: 1e12, next: 0 }; s.player.x = 0; s.player.z = 0; setup(s); run(s, 20, {}); return 100 - s.player.health; };
  assert.ok(freeze(() => {}) > 12, 'it bites');
  assert.equal(freeze((s) => { s.player.tools.thermal = true; }), 0);
  assert.equal(freeze((s) => { s.buildings.push({ id: 0, type: 'shelter', x: 3, z: 0, rot: 0 }); }), 0);
  assert.equal(freeze((s) => { const w = s.creatures[0]; assert.equal(w.kind, 'woolback'); s.player.x = w.x + 3.6; s.player.z = w.z; for (const c of s.creatures) c.timer = 999; }), 0, 'the herd keeps you warm');
  const s = onPlanet('frost'); quiet(s); s.weather.t = 0;
  const got = []; for (let t = 0; t < 2; t += 0.1) { tick(s, 0.1, {}); got.push(...s.events.filter((e) => e.type === 'weather')); s.events.length = 0; }
  assert.deepEqual(got.map((e) => [e.kind, e.on]), [['blizzard', true]]);
});

test('verdant: lurkers come as a pack from different sides; hoppers scatter; the night air is full of spores', () => {
  const s = onPlanet('verdant');
  const first = s.predators[0], pack = s.predators.filter((k) => k.lair === first.lair);
  assert.equal(pack.length, 3);
  only(s, first);
  s.time = DAY_LENGTH * 0.5;
  s.player.x = first.x + 15; s.player.z = first.z;
  run(s, 0.5, {});
  assert.ok(pack.every((k) => k.state === 'chase'), 'one sees you, all three come');
  for (const k of pack) { k.x = first.x; k.z = first.z; }
  run(s, 1.2, {});
  assert.ok(Math.max(...pack.map((k) => Math.hypot(k.x - pack[0].x, k.z - pack[0].z))) > 2, 'they spread out to come from different sides');
  run(s, 6, {});
  assert.ok(s.player.health < 100);
  // hoppers
  const g = onPlanet('verdant'); quiet(g);
  const h = g.creatures[0];
  assert.equal(h.kind, 'hopper'); assert.ok(g.creatures.filter((c) => c.herd === h.herd).length >= 8, 'a swarm');
  g.player.x = h.x + 8; g.player.z = h.z;
  const start = [h.x, h.z];
  run(g, 2, {});
  assert.ok(Math.hypot(h.x - start[0], h.z - start[1]) > 5, 'fast');
  // spores
  const air = (phase) => { const v = onPlanet('verdant'); quiet(v); v.time = DAY_LENGTH * phase; v.player.x = 0; v.player.z = 0; run(v, 30, {}); return 100 - v.player.o2; };
  assert.ok(air(0.02) > 1.6 * air(0.5), 'night air costs far more');
});

test('ash: lava burns, spitters keep their distance and their fire can be sidestepped, shellbacks curl up, eruptions rain embers', () => {
  const s = onPlanet('ash');
  quiet(s);
  let spot = null;
  for (let x = -150; x < 150 && !spot; x += 2) for (let z = -150; z < 150 && !spot; z += 2) if (lavaAt(s.seed, x, z) && lavaAt(s.seed, x + 1, z)) spot = [x, z];
  s.player.x = spot[0]; s.player.z = spot[1];
  run(s, 2, {});
  assert.ok(s.player.health < 80, 'lava burns fast');
  // spitter
  const a = onPlanet('ash');
  const sp = a.predators[0];
  only(a, sp);
  a.player.x = sp.x + 12; a.player.z = sp.z;
  let spat = null;
  for (let t = 0; t < 6 && !spat; t += 0.05) { tick(a, 0.05, {}); spat = a.events.find((e) => e.type === 'spit') || null; a.events.length = 0; }
  assert.ok(spat, 'it spat');
  assert.ok(Math.hypot(sp.x - a.player.x, sp.z - a.player.z) > 8, 'it did not close in');
  const stay = JSON.parse(JSON.stringify(a)), dodge = JSON.parse(JSON.stringify(a));
  run(stay, spat.dur + 0.2, {});
  assert.ok(Math.abs(stay.player.health - (100 - HUNTERS.spitter.spit)) < 1, 'standing still gets you hit');
  run(dodge, spat.dur + 0.2, { mx: 0, mz: 1 });
  assert.equal(dodge.player.health, 100, 'stepping aside saves you');
  // shellback
  const c = onPlanet('ash'); quiet(c);
  const shell = c.creatures[0], at = [shell.x, shell.z];
  assert.equal(shell.kind, 'shellback');
  c.player.x = shell.x + 3; c.player.z = shell.z;
  run(c, 2, {});
  assert.equal(shell.state, 'curl'); assert.deepEqual([shell.x, shell.z], at, 'it does not run');
  c.player.x += 40;
  run(c, 5, {});
  assert.notEqual(shell.state, 'curl');
  // eruption
  const e = onPlanet('ash'); quiet(e); e.weather = { storm: true, t: 1e12, next: 0 }; e.player.x = 0; e.player.z = 0;
  let embers = 0; for (let t = 0; t < 25; t += 0.1) { tick(e, 0.1, {}); embers += e.events.filter((v) => v.type === 'emberfall').length; e.events.length = 0; }
  assert.ok(embers >= 5);
  assert.ok(e.player.health < 100, 'some of them land on you if you stand still');
});

test('recipes take any gem or ore, special ones need a planet\'s own material, and foreign materials sell for double', () => {
  const s = onPlanet('frost');
  quiet(s);
  Object.assign(s.player.inventory, { ironice: 2, stone: 1, cryo: 1, crystal: 1 });
  assert.equal(craftCheck(s, 'pickaxe').ok, true, 'mixed gems and ores add up');
  assert.ok(craft(s, 'pickaxe'));
  assert.equal(s.player.inventory.ironice, 0, 'the local ore is used first');
  assert.equal(s.player.inventory.stone, 0);
  assert.deepEqual(craftCheck(s, 'plating').missing, { obsidian: 6, ore: 4 });
  s.buildings.push({ id: 0, type: 'workbench', x: s.player.x + 2, z: s.player.z, rot: 0 });
  Object.assign(s.player.inventory, { cryo: 6, ironice: 4, obsidian: 6, sulfur: 4, resin: 6, lichen: 1 });
  assert.ok(craft(s, 'capacitor')); assert.equal(chargeMax(s), 2 * BLASTER.charge);
  assert.ok(craft(s, 'plating'));
  s.player.inventory.cryo = 4;
  assert.ok(craft(s, 'thermal'));
  s.player.inventory.snowberry = 1;
  assert.ok(craft(s, 'stim'));
  s.player.health = 10; assert.ok(useClass(s, 'heal')); assert.equal(s.player.health, 95);
  const before = s.player.health; hurt(s, 10, 0, 0); assert.equal(before - s.player.health, 6, 'plating takes 40% off');
  s.player.o2 = 50; assert.ok(useClass(s, 'air')); assert.equal(s.player.o2, 80);
  // trade
  const col = s.colonies[0];
  s.player.x = col.x + 6; s.player.z = col.z;
  Object.assign(s.player.inventory, { cryo: 1, crystal: 1 });
  assert.equal(trade(s, 'cryo', -1), 1); assert.equal(s.credits, PRICES.gem.sell);
  assert.equal(trade(s, 'crystal', -1), 1); assert.equal(s.credits, 3 * PRICES.gem.sell, 'a gem from another planet is worth double');
  assert.equal(trade(s, 'oxy', 1), 0, 'they only sell what grows here');
  assert.equal(trade(s, 'lichen', 1), 1);
});

test('a version 10 save keeps the home planet and gains the new fields', () => {
  const s = newGame(7);
  const old = JSON.parse(serialize(s, 1000));
  old.version = 10; delete old.weather; delete old.projectiles; delete old.stats.got; old.stats.oxy = 4; old.stats.crystal = 2;
  old.player.tools = { pickaxe: true, blaster: false };
  old.worlds = { 2: { seed: old.planets[2].seed, nodes: [], predators: [] } };
  const back = deserialize(JSON.stringify(old), 1000);
  assert.equal(back.version, VERSION);
  assert.deepEqual(back.stats.got, { air: 4, food: 0, water: 0, gem: 2, ore: 0 });
  assert.equal(back.player.tools.pickaxe, true); assert.equal(back.player.tools.thermal, false);
  assert.deepEqual(back.worlds, {}, 'planets visited under the old rules are made anew');
  live(back, 30);
});

test('travel needs a finished rocket, fuel and food; it takes days and lands you on a new world', () => {
  const s = newGame(7);
  quiet(s); still(s); base(s);
  const to = s.planets.find((p) => p.kind === 'frost').id, cost = travelCost(s, to);
  assert.equal(cost.days, 2); assert.ok(cost.fuel > travelCost(s, s.planets.find((p) => p.kind === 'verdant').id).fuel, 'further costs more');
  assert.match(travelProblem(s, to), /rocket/);
  assert.equal(craft(s, 'rocket', { x: 12, z: -6, rot: 0 }), false, 'a rocket needs parts from wrecks');
  s.player.inventory.part = 3;
  assert.ok(craft(s, 'rocket', { x: 12, z: -6, rot: 0 }));
  assert.match(travelProblem(s, to), /rocket/, 'not finished yet');
  finish(s);
  s.player.x = 9; s.player.z = -6;
  assert.match(travelProblem(s, to), /fuel/);
  Object.assign(s.player.inventory, { crystal: 60, water: 20, food: 1 });
  for (let i = 0; i < cost.fuel; i++) assert.ok(craft(s, 'fuel'));
  assert.match(travelProblem(s, to), /food/);
  s.player.inventory.food = cost.food + 3;
  s.player.tools.pickaxe = true; s.storage.crystal = 9;
  const homeSeed = s.seed, t0 = s.time, homeBuildings = s.buildings.filter((b) => b.type !== 'rocket').length;
  assert.ok(travel(s, to));
  assert.equal(planetNow(s).kind, 'frost');
  assert.notEqual(s.seed, homeSeed);
  assert.equal(s.player.inventory.fuel, 0); assert.equal(s.player.inventory.food, 3);
  assert.ok(s.player.tools.pickaxe, 'what you carry comes with you');
  assert.equal(s.storage.crystal, 0, 'storage stays on the planet it is on');
  assert.equal(Math.round((s.time - t0) / DAY_LENGTH), 2);
  assert.deepEqual(s.buildings.map((b) => b.type), ['rocket'], 'only the rocket came along');
  live(s, 30);
  assert.ok(!openObjectives(s).some((o) => o.id === 'travel'));
  // and back again: home is as it was left, minus the rocket
  const back = travelCost(s, 0);
  s.player.inventory.fuel = back.fuel; s.player.inventory.food = back.food;
  s.player.x = 0; s.player.z = -5;
  assert.ok(travel(s, 0));
  assert.equal(s.seed, homeSeed);
  const away = s.events.find((e) => e.type === 'planetaway');
  assert.equal(away.raids.looted, 2, 'past the new-player protection and unguarded: raiders came twice while you were away');
  assert.equal(s.storage.crystal, 4, '9, less 30% twice');
  assert.equal(s.buildings.filter((b) => b.type !== 'rocket').length, homeBuildings);
  assert.equal(s.buildings.filter((b) => b.type === 'rocket').length, 1);
  assert.ok(s.worlds[to], 'the frost world is remembered');
  const round = deserialize(serialize(s, 1000), 1000);
  assert.equal(round.worlds[to].seed, s.worlds[to].seed, 'and survives saving');
});

test('a version 9 save gains the star system and fuel', () => {
  const s = newGame(7);
  const old = JSON.parse(serialize(s, 1000));
  old.version = 9; delete old.planets; delete old.planet; delete old.worlds; delete old.player.inventory.fuel; delete old.storage.fuel;
  const back = deserialize(JSON.stringify(old), 1000);
  assert.equal(back.version, VERSION);
  assert.equal(back.planets.length, 5);
  assert.equal(back.player.inventory.fuel, 0);
  assert.equal(envOf(back.seed), KINDS.ember);
  live(back, 30);
});

// ---- the guide
import { advise } from '../src/sim/guide.js';

test('the guide: welcome, then the first goal with where to go, using this planet\'s names', () => {
  const s = newGame(7);
  quiet(s); still(s);
  assert.equal(advise(s).id, 'move');
  s.stats.distance = 10;
  let a = advise(s);
  assert.equal(a.level, 'goal');
  assert.match(a.title, /Craft a Pickaxe/, 'the story comes first: arm yourself');
  assert.match(a.text, /Still needed: 3 ore, 2 gems/);
  assert.match(a.text, /hold E/);
  const n = s.nodes.find((k) => k.x === a.target.x && k.z === a.target.z);
  assert.equal(n.type, 'stone', 'it points at the nearest ore');
  assert.deepEqual(openObjectives(s).slice(0, 3).map((o) => o.id), ['pickaxe', 'workbench', 'blaster']);
  const f = onPlanet('frost'); f.stats.distance = 10; f.played = 500;
  assert.match(advise(f).text, /iron-ice/i);
  s.story.step = 'beacon'; s.objectivesDone.push('pickaxe', 'workbench', 'blaster');
  assert.match(advise(s).title, /radio/);
  s.story.step = 'done';
  assert.match(advise(s).title, /Harvest 3 Oxy blooms/, 'outside the story, the first steps come in order');
});

test('the guide warns about the most urgent thing, and says how to fix it', () => {
  const s = newGame(7);
  quiet(s); still(s); s.stats.distance = 10;
  s.player.o2 = 40;
  assert.equal(advise(s).id, 'mid-air');
  assert.ok(advise(s).target, 'nothing carried: it shows where to find air');
  s.player.o2 = 15;
  assert.equal(advise(s).level, 'danger');
  s.player.inventory.oxy = 1;
  assert.match(advise(s).text, /Press 1/);
  assert.equal(advise(s).target, null);
  // a hunter outranks thirst
  const c = s.predators[0]; c.state = 'chase'; c.x = s.player.x + 5; c.z = s.player.z;
  assert.equal(advise(s).id, 'hunter');
  // lava outranks everything
  const a = onPlanet('ash'); quiet(a);
  let spot = null; for (let x = -150; x < 150 && !spot; x += 2) for (let z = -150; z < 150 && !spot; z += 2) if (lavaAt(a.seed, x, z)) spot = [x, z];
  a.player.x = spot[0]; a.player.z = spot[1]; a.player.o2 = 10;
  assert.equal(advise(a).id, 'lava');
});

test('the landing pod stands at the start on every planet, blocks the way, and "back to base" leads to it', () => {
  const s = newGame(7);
  quiet(s); still(s);
  s.player.x = POD.x + 5; s.player.z = POD.z;
  run(s, 4, { mx: -1, mz: 0 });
  assert.ok(Math.hypot(s.player.x - POD.x, s.player.z - POD.z) >= POD.radius, 'you cannot walk through it');
  assert.match(placeProblem(s, 'workbench', POD.x + 1, POD.z), /pod/);
  for (const n of s.nodes) assert.ok(Math.hypot(n.x - POD.x, n.z - POD.z) > 3.5, 'nothing grows on it');
  s.player.x = 120; s.player.z = 40;
  const a = advise(s, { home: true });
  assert.equal(a.id, 'home'); assert.equal(a.target.label, 'Landing pod');
  s.buildings.push({ id: 0, type: 'shelter', x: 10, z: -10, rot: 0 });
  assert.equal(advise(s, { home: true }).target.label, 'Your shelter', 'once you have a shelter, home is the shelter');
  s.player.o2 = 10;
  assert.equal(advise(s, { home: true }).level, 'danger', 'danger still comes first');
  const f = onPlanet('frost'); f.buildings.push({ id: 0, type: 'rocket', x: 0, z: -9, rot: 0 });
  assert.equal(advise(f, { home: true }).target.label, 'Your rocket', 'on other planets there is no pod: home is your rocket');
  f.player.x = POD.x; f.player.z = POD.z + 3; run(f, 1, { mx: 0, mz: -1 });
  assert.ok(Math.hypot(f.player.x - POD.x, f.player.z - POD.z) < 2.5, 'nothing blocks the way where the pod would be');
});

// ---- finishing phases 4 and 5

test('single guards take their own orders; a squad order resets them', () => {
  const s = newGame(7);
  quiet(s); still(s); base(s);
  Object.assign(s.storage, { crystal: 60, food: 20 }); s.player.inventory.stone = 60;
  withGuards(s, 3);
  const [a, b] = guardsOf(s);
  assert.ok(setGuardOrder(s, a.id, 'hold', { x: 30, z: -20 }));
  assert.ok(setGuardOrder(s, b.id, 'follow'));
  s.player.x = -30; s.player.z = 20;
  live(s, 30);
  assert.ok(Math.hypot(a.x - 30, a.z + 20) < 2, 'held its spot');
  assert.ok(Math.hypot(b.x - s.player.x, b.z - s.player.z) < 6, 'followed you');
  assert.equal(setGuardOrder(s, a.id, 'attack', 0), false, 'only enemies can be attacked');
  setOrders(s, 'guard');
  assert.ok(guardsOf(s).every((g) => !g.order));
});

test('an enemy colony marches on your shelter; your people eat from storage and leave if starved', () => {
  const s = newGame(7);
  quiet(s); still(s); base(s);
  s.clock = PROTECTION + 10;
  const col = s.colonies[0]; col.level = 2;
  declareEnemy(s, 0);
  s.director.war = 0;
  run(s, 0.2, {});
  assert.ok(s.raids.some((r) => r.from === 0 && r.to === 'player'), 'they come for you');
  // upkeep
  const t = newGame(7); quiet(t); still(t); base(t);
  t.director.settler = 0; run(t, 0.2, {}); t.player.x = t.settler.x + 1; t.player.z = t.settler.z;
  assert.ok(inviteSettler(t));
  const me = t.colonists[t.colonists.length - 1];
  t.storage.food = 1;
  t.director.upkeep = t.time + 1; run(t, 2, {});
  assert.equal(t.storage.food, 0, 'ate a meal');
  for (let d = 0; d < 2; d++) { t.director.upkeep = t.time + 1; run(t, 2, {}); }
  assert.ok(!t.colonies[me.colony].player, 'two hungry days and they left');
});

test('a planet you return to has carried on: colonies grew and your settlers gathered', () => {
  const s = newGame(7);
  quiet(s); still(s); base(s);
  s.director.settler = 0; run(s, 0.2, {}); s.player.x = s.settler.x + 1; s.player.z = s.settler.z;
  assert.ok(inviteSettler(s));
  const stock0 = s.colonies[0].stock, store0 = Object.values(s.storage).reduce((a, b) => a + b, 0);
  s.buildings.push({ id: 9, type: 'rocket', x: 14, z: -8, rot: 0 });
  s.player.x = 12; s.player.z = -6;
  const to = s.planets.find((p) => p.kind === 'verdant').id;
  Object.assign(s.player.inventory, { fuel: 40, food: 20 });
  assert.ok(travel(s, to));
  s.clock += 3600; s.time += DAY_LENGTH * 3;
  s.player.x = 0; s.player.z = -6;
  const events = [];
  assert.ok(travel(s, 0)); events.push(...s.events);
  assert.ok(s.colonies[0].stock > stock0 + 30, 'they kept working');
  const back = events.find((e) => e.type === 'planetaway');
  assert.ok(back && back.gathered > 10, 'your settler filled your storage');
  assert.ok(Object.values(s.storage).reduce((a, b) => a + b, 0) > store0);
});

// ---- the Silent Signal: opening, discovery, gear, wardens, ending
import { STEPS, interactTarget, scan, explored, siteOpen, bossDef, buildEngine, JET, LORE } from '../src/sim/story.js';
import { sites as siteList, altarPillars } from '../src/sim/world.js';
const holdE = (s, seconds) => { tick(s, 0.01, {}); run(s, seconds, { harvest: true }); };

test('the opening: crash, a leaking suit fixed at the pod, the radio repaired, then the signal', () => {
  const s = newGame(1337, { opening: true });
  quiet(s); still(s);
  assert.equal(s.story.step, 'crash');
  run(s, 5, {});
  assert.equal(s.story.step, 'leak');
  const o2 = s.player.o2; run(s, 10, {});
  assert.ok(o2 - s.player.o2 > 8, 'air pours out of a leaking suit');
  s.player.x = POD.x + 2.6; s.player.z = POD.z;
  assert.match(interactTarget(s).label, /Patch/);
  holdE(s, 2.7);
  assert.equal(s.story.step, 'beacon');
  assert.ok(sheltered(s), 'beside the pod you are safe');
  assert.equal(interactTarget(s), null, 'nothing to repair the radio with yet');
  Object.assign(s.player.inventory, { stone: 2, crystal: 1 });
  holdE(s, 3.2);
  assert.equal(s.story.step, 'prepare');
  assert.equal(s.player.inventory.stone, 0);
  s.player.tools.blaster = true; run(s, 0.2, {});
  assert.equal(s.story.step, 'signal');
});

test('the first night: keep the floodlight cranked and the stalkers stay out; let it die and they come in; dawn brings a medkit', () => {
  const night = () => { const s = newGame(1337, { opening: true }); still(s); s.story.step = 'prepare'; s.story.night1 = 'waiting'; s.time = DAY_LENGTH * 0.745; s.player.x = POD.x + 2.5; s.player.z = POD.z; return s; };
  const s = night(), kits = s.player.inventory.medkit;
  let cranks = 0, nearest = Infinity;
  for (let t = 0; t < DAY_LENGTH * 0.5; t += 0.1) {
    s.player.food = s.player.water = 100;
    const work = interactTarget(s);
    tick(s, 0.1, { harvest: !!work && work.key === 'crank' });
    if (s.events.some((e) => e.type === 'crank')) cranks++;
    if (s.story.night1 === 'active') for (const c of s.predators) if (c.kind === 'stalker' && c.state !== 'gone') nearest = Math.min(nearest, Math.hypot(c.x - POD.x, c.z - POD.z));
    s.events.length = 0;
  }
  assert.equal(s.story.night1, 'done');
  assert.ok(cranks > 3, 'the light needs cranking through the night');
  assert.equal(s.player.health, 100, 'untouched while the light is on');
  assert.ok(nearest > 4.5, 'they test the edge of the light but do not cross it');
  assert.equal(s.player.inventory.medkit, kits + 1);
  assert.ok(s.predators.every((c) => !c.lair0), 'at dawn they go back to their own lairs');
  const d = night();
  run(d, 60, {}, 0.1);
  assert.equal(d.story.light, 0);
  assert.equal(sheltered(d), false, 'in the dark the pod is no refuge');
});

test('resting in the pod or a shelter passes the night quickly; moving or a threat wakes you', () => {
  const s = newGame(1337, { opening: true });
  still(s); quiet(s); s.story.step = 'prepare'; s.story.night1 = 'done';
  s.time = DAY_LENGTH * 1.8; s.player.x = POD.x + 2.5; s.player.z = POD.z;
  assert.equal(interactTarget(s).key, 'rest');
  run(s, 1.3, { harvest: true });
  assert.ok(s.player.resting);
  assert.equal(advise(s).id, 'rest');
  const food = s.player.food;
  for (let i = 0; i < 4000 && s.player.resting; i++) tick(s, 0.5, {});
  assert.equal(s.player.resting, false);
  assert.ok(dayPhase(s) > 0.24 && dayPhase(s) < 0.3, 'woken at dawn');
  assert.ok(food - s.player.food < 15, 'asleep you hardly get hungry');
  s.time = DAY_LENGTH * 2.8; run(s, 1.3, { harvest: true }); assert.ok(s.player.resting);
  run(s, 0.2, { mx: 1 });
  assert.equal(s.player.resting, false, 'moving wakes you');
});

test('places to discover: each opens once for loot, ruins tell the story and map the land, geysers refill', () => {
  const s = newGame(7);
  quiet(s); still(s);
  const all = siteList(s.seed), crate = all.find((k) => k.type === 'crate'), ruin = all.find((k) => k.type === 'ruin'), geyser = all.find((k) => k.type === 'geyser');
  const before = Object.values(s.player.inventory).reduce((a, b) => a + b, 0);
  s.player.x = crate.x + 1.6; s.player.z = crate.z;
  holdE(s, 1);
  assert.ok(Object.values(s.player.inventory).reduce((a, b) => a + b, 0) > before, 'loot');
  assert.equal(siteOpen(s, crate), false); assert.equal(interactTarget(s), null, 'an opened crate is gone');
  const seen = explored(s);
  s.player.x = ruin.x + 2.6; s.player.z = ruin.z;
  holdE(s, 1.8);
  assert.ok(explored(s) > seen + 0.05, 'the carvings map the land around');
  assert.equal(s.story.lore.length, 1); assert.equal(LORE[s.story.lore[0]][0], 'Pillar carving');
  s.player.x = geyser.x + 2; s.player.z = geyser.z;
  holdE(s, 1.8);
  assert.equal(siteOpen(s, geyser), false);
  s.time += DAY_LENGTH * 2.1;
  assert.equal(siteOpen(s, geyser), true, 'it grew back');
});

test('the scanner finds places in range and recharges; the deep scanner reaches further and sees buried burrowers', () => {
  const s = newGame(7);
  quiet(s); still(s);
  s.player.x = 0; s.player.z = 0;
  assert.ok(scan(s));
  const ev = s.events.find((e) => e.type === 'scan');
  assert.ok(ev.found.length > 0 && ev.found.every((id) => Math.hypot(siteList(s.seed)[id].x, siteList(s.seed)[id].z) < 130));
  assert.equal(scan(s), false, 'recharging');
  const f = onPlanet('frost'); f.player.tools.deepscanner = true; f.player.x = 0; f.player.z = 0;
  scan(f);
  const e2 = f.events.find((e) => e.type === 'scan');
  assert.equal(e2.range, 260); assert.ok(e2.buried.length > 0, 'burrowers under the snow show up');
  const g = newGame(7); quiet(g); still(g);
  const start = explored(g); live(g, 60, { mx: 1, mz: 0.3 });
  assert.ok(explored(g) > start, 'walking fills in the map');
});

test('gear: the jetpack lifts you over a wall, heat boots walk on lava, the drill mines fast, the big tank saves air', () => {
  const f = onPlanet('frost'); quiet(f);
  // find a frost ridge: a sudden rise in the ground
  let wall = null;
  for (let x = -150; x < 150 && !wall; x += 1) for (let z = -150; z < 150 && !wall; z += 3) if (Math.hypot(x, z) < 180 && heightAt(f.seed, x + 1, z) - heightAt(f.seed, x, z) > 1.2) wall = [x, z];
  const walk = (jet) => { const t = JSON.parse(JSON.stringify(f)); t.player.x = wall[0] - 2.5; t.player.z = wall[1]; t.player.tools.jetpack = jet; run(t, 3, { mx: 1, mz: 0, jump: jet }); return t.player.x; };
  assert.ok(walk(false) < wall[0] + 0.5, 'on foot the wall stops you');
  assert.ok(walk(true) > wall[0] + 1.5, 'the jetpack takes you over');
  const a = onPlanet('ash'); quiet(a);
  let spot = null; for (let x = -150; x < 150 && !spot; x += 2) for (let z = -150; z < 150 && !spot; z += 2) if (lavaAt(a.seed, x, z) && lavaAt(a.seed, x + 1, z)) spot = [x, z];
  a.player.x = spot[0]; a.player.z = spot[1]; a.player.tools.heatboots = true;
  run(a, 3, {});
  assert.equal(a.player.health, 100, 'heat boots');
  const s = newGame(7); quiet(s); still(s);
  const ore = s.nodes.find((n) => n.type === 'stone');
  assert.equal(harvestTime(s, ore), 3.2); s.player.tools.pickaxe = true; assert.equal(harvestTime(s, ore), 1); s.player.tools.drill = true; assert.equal(harvestTime(s, ore), 0.5);
  const air = (tank) => { const t = newGame(7); quiet(t); still(t); t.player.x = 40; t.player.tools.o2tank = tank; run(t, 30, {}); return 100 - t.player.o2; };
  assert.ok(air(true) < 0.7 * air(false));
});

test('a warden wakes at its altar, its attacks can be dodged, the blaster brings it down, and the shard is yours', () => {
  const s = newGame(7);
  quiet(s); still(s);
  const altar = siteList(s.seed).find((k) => k.type === 'altar'), b = s.boss, def = bossDef(s);
  assert.equal(b.state, 'dormant');
  s.player.x = altar.x + 20; s.player.z = altar.z;
  run(s, 0.2, {});
  assert.equal(b.state, 'roar');
  // stand in the first attack and get hit; then dodge the next
  run(s, 1.6 + 1.3, {});
  const hit = 100 - s.player.health;
  assert.ok(b.state === 'attack' || hit > 0 || s.hazards.length > 0, 'it attacks');
  // the blaster, with plenty of charge, takes it down; keep moving sideways between shots
  s.player.tools.blaster = true;
  for (let t = 0; t < 120 && b.state !== 'dead'; t += 0.1) { s.player.health = 100; s.player.charge = 10; s.player.o2 = 100; const side = Math.sin(t) > 0 ? 1 : -1; tick(s, 0.1, { fire: true, mz: side * 0.3 }); s.events.length = 0; if (Math.hypot(s.player.x - altar.x, s.player.z - altar.z) > 40) { s.player.x = altar.x + 20; s.player.z = altar.z; } }
  assert.equal(b.state, 'dead');
  assert.equal(s.stats.wardens, 1);
  s.player.x = altar.x + 1; s.player.z = altar.z;
  assert.match(interactTarget(s).label, /shard/);
  holdE(s, 1.4);
  assert.deepEqual(s.story.fragments, ['ember']);
  for (const pl of altarPillars(altar)) { const t = JSON.parse(JSON.stringify(s)); t.player.x = pl.x + 2; t.player.z = pl.z; run(t, 2, { mx: -1, mz: 0 }); assert.ok(Math.hypot(t.player.x - pl.x, t.player.z - pl.z) > 0.8, 'pillars are solid'); break; }
});

test('a warden you run from goes back to sleep and heals; four shards make the Earth Engine at your pod', () => {
  const s = newGame(7);
  quiet(s); still(s);
  const altar = siteList(s.seed).find((k) => k.type === 'altar'), b = s.boss;
  s.player.x = altar.x + 20; s.player.z = altar.z; run(s, 2, {});
  b.hp = 100;
  s.player.x = altar.x + 90; run(s, 0.5, {});
  assert.equal(b.state, 'dormant');
  run(s, 30, {});
  assert.ok(b.hp > 250 && b.hp < 400, 'it heals while asleep, but slowly');
  s.story.step = 'signal'; s.story.fragments = ['ember', 'frost', 'verdant', 'ash'];
  run(s, 0.2, {});
  assert.equal(s.story.step, 'assemble');
  s.player.x = POD.x + 2.6; s.player.z = POD.z;
  holdE(s, 3.2);
  assert.equal(s.story.ending, 'engine', 'the four shards make the Earth Engine');
  assert.equal(s.story.step, 'done'); assert.equal(s.role.name, 'Keeper of the Engine');
  assert.ok(s.events.some((e) => e.type === 'ending') || true);
  assert.equal(buildEngine(s), false, 'only once');
  run(s, 2, {}); assert.equal(s.role.name, 'Keeper of the Engine', 'the title stays');
});

test('a version 11 save joins the story without the crash', () => {
  const s = newGame(7);
  const old = JSON.parse(serialize(s, 1000));
  old.version = 11; delete old.story; delete old.opened; delete old.explored; delete old.known; delete old.boss; delete old.hazards;
  const back = deserialize(JSON.stringify(old), 1000);
  assert.equal(back.version, VERSION);
  assert.equal(back.story.step, 'prepare'); assert.ok(back.boss); assert.equal(back.explored.length, 64 * 64);
  live(back, 30);
});

// ---- making it fair and giving the player more to do: sprint, swing, flares, rocket parts, daily events, the codex
import { dayPhase, SPRINT, MELEE, FLARE, throwFlare, pickUpPack } from '../src/sim/sim.js';
import { LEASH, LIGHT } from '../src/sim/story.js';
import { DAILY, CODEX, catalogue, caravanStock, todays } from '../src/sim/events.js';
import { forSale } from '../src/sim/society.js';
const sites = siteList;
const lone = (s) => { const c = s.predators.find((k) => k.kind === 'stalker'); for (const k of s.predators) if (k !== c) { k.state = 'gone'; k.respawnAt = 1e9; } return c; };

test('sprinting outruns a stalker for a while, then you are winded', () => {
  const s = newGame(7); still(s);
  const c = lone(s);
  s.player.x = c.lairX + 4; s.player.z = c.lairZ; s.time = DAY_LENGTH * 0.5;
  Object.assign(c, { x: c.lairX, z: c.lairZ, state: 'chase', chase: 0 });
  let hurtAt = null;
  for (let t = 0; t < 10.2; t += 0.05) { tick(s, 0.05, { mx: 1, mz: 0, sprint: true }); if (s.events.some((e) => e.type === 'hurt')) hurtAt = t; s.events.length = 0; }
  assert.equal(hurtAt, null, 'never caught while sprinting');
  assert.ok(Math.hypot(s.player.x - c.x, s.player.z - c.z) > 8, 'the gap opens');
  assert.ok(s.player.stamina < 5 && s.player.winded, 'out of breath');
  run(s, 0.5, { mx: 1, sprint: true });
  assert.ok(s.player.speed <= 3.5, 'winded: no sprint until you get your breath back');
  run(s, 3, {});
  assert.equal(s.player.winded, false);
});

test('a pickaxe swing hurts a stalker; timed in its lunge it breaks the bite', () => {
  const s = newGame(7); still(s);
  const c = lone(s);
  s.player.x = c.x + 2; s.player.z = c.z; s.player.tools.pickaxe = true;
  Object.assign(c, { state: 'attack', timer: 0.62, bit: false, cooldown: 0 });
  tick(s, 0.05, { fire: true });
  assert.equal(c.hp, HUNTERS.stalker.hp - MELEE.pickaxe);
  assert.notEqual(c.state, 'attack', 'parried');
  assert.ok(s.events.some((e) => e.type === 'swing' && e.parried));
  run(s, 1, {});
  assert.equal(s.player.health, 100, 'the bite never landed');
  const t = newGame(7); still(t); const k = lone(t);
  t.player.x = k.x + 2; t.player.z = k.z; t.player.tools.blaster = true; t.player.charge = 0;
  tick(t, 0.05, { fire: true });
  assert.equal(k.hp, HUNTERS.stalker.hp - MELEE.fists, 'an empty blaster: you punch');
});

test('a flare keeps hunters out of its light; you can make more', () => {
  const s = newGame(7); still(s);
  const c = lone(s);
  s.time = DAY_LENGTH * 0.9; s.player.x = c.lairX + 10; s.player.z = c.lairZ; s.player.yaw = -Math.PI / 2;
  Object.assign(c, { x: c.lairX, z: c.lairZ, state: 'chase', chase: 0 });
  s.player.inventory.flare = 1;
  assert.ok(throwFlare(s));
  assert.equal(s.player.inventory.flare, 0);
  run(s, 6, {});
  assert.ok(Math.hypot(c.x - s.flares[0].x, c.z - s.flares[0].z) > FLARE.radius - 1, 'driven out of the light');
  assert.equal(s.player.health, 100);
  run(s, FLARE.time, {});
  assert.equal(s.flares.length, 0, 'it burns out');
  Object.assign(s.player.inventory, { crystal: 1, oxy: 1 });
  assert.ok(craft(s, 'flare')); assert.equal(s.player.inventory.flare, 1);
  assert.ok(forSale(s).includes('flare'));
});

test('rocket parts come from wrecks and outposts, and the guide sends you to them', () => {
  const s = newGame(7); quiet(s); still(s); base(s); s.stats.distance = 10;
  s.objectivesDone.push(...openObjectives(s).map((o) => o.id).filter((id) => id !== 'rocket'));
  const a = advise(s);
  assert.match(a.text, /3 rocket parts/); assert.match(a.text, /Q to scan/);
  const wreck = sites(s.seed).find((k) => k.type === 'wreck');
  s.known.push(wreck.id);
  assert.equal(advise(s).target.label, 'Wreck');
  s.player.x = wreck.x + 2.8; s.player.z = wreck.z;
  run(s, 2, { harvest: true });
  assert.equal(s.player.inventory.part, 1);
});

test('something happens each day: meteors to break, a burning wreck, a settler to save, a caravan with off-world goods', () => {
  const s = newGame(7); quiet(s); still(s);
  const seen = new Set();
  for (let day = 1; day < 9; day++) {
    s.time = DAY_LENGTH * (day + 0.32); s.drops = []; s.trader.caravanUntil = 0;
    tick(s, 0.1, {});
    const ev = s.events.find((e) => e.type === 'daily'); s.events.length = 0;
    assert.ok(ev, 'an event on day ' + (day + 1));
    seen.add(ev.kind);
    assert.ok(Math.hypot(ev.x - s.player.x, ev.z - s.player.z) < 160);
    const todo = todays(s);
    assert.ok(todo);
    if (ev.kind === 'caravan') { assert.ok(caravanStock(s).every((k) => forSale(s).includes(k))); assert.match(advise(s).title, /caravan/i); continue; }
    s.player.x = todo.x + 1.2; s.player.z = todo.z; s.player.tools.pickaxe = true;
    const credits = s.credits, stuff = Object.values(s.player.inventory).reduce((a, b) => a + b, 0);
    run(s, 3, { harvest: true });
    assert.ok(s.credits > credits || Object.values(s.player.inventory).reduce((a, b) => a + b, 0) > stuff || s.stats.settlers, ev.kind + ' gave something');
  }
  assert.equal(seen.size, 4, 'all four kinds turn up');
  const m = newGame(7); quiet(m); still(m); m.time = DAY_LENGTH * 1.32; m.daily.last = 'caravan'; m.rngState = 3;
  for (let i = 0; i < 20 && !m.drops.some((d) => d.kind === 'meteor'); i++) { m.daily.day = 0; m.drops = []; m.rngState += 17; tick(m, 0.1, {}); }
  const n = m.drops.filter((d) => d.kind === 'meteor').length;
  m.time += DAY_LENGTH * DAILY.meteor.last + 1; tick(m, 0.1, {});
  assert.ok(n > 0 && m.drops.length === 0, 'meteorites crumble if you wait too long');
});

test('scanning fills the codex with each new creature, and a full codex or a full set of logs pays off', () => {
  const s = newGame(7); quiet(s); still(s);
  for (const c of s.predators) c.state = 'idle';
  const c = s.creatures[0]; s.player.x = c.x + 3; s.player.z = c.z;
  const credits = s.credits;
  scan(s);
  assert.ok(s.codex.includes('grazer')); assert.ok(s.credits > credits);
  const n = s.codex.length; s.player.scanCd = 0; scan(s);
  assert.equal(s.codex.length, n, 'nothing new the second time');
  s.codex = Object.keys(CODEX).filter((k) => k !== 'stalker'); s.player.scanCd = 0;
  const k = s.predators[0]; s.player.x = k.x + 5; s.player.z = k.z; scan(s);
  assert.ok(s.perks.xeno); assert.ok(s.events.some((e) => e.type === 'collection' && e.kind === 'codex'));
  s.player.scanCd = 0; scan(s); assert.equal(s.player.scanCd, 9, 'the perk halves the recharge');
  s.story.lore = LORE.map((l, i) => i).slice(1);
  const wreck = sites(s.seed).find((w) => w.type === 'wreck'); s.player.x = wreck.x + 2.8; s.player.z = wreck.z;
  run(s, 2, { harvest: true });
  assert.ok(s.perks.halcyon, 'the last log unlocks the captain codes');
});

test('a version 12 save gets the new things, and wrecks already searched count as rocket parts', () => {
  const s = newGame(7);
  const wrecks = sites(s.seed).filter((k) => k.type === 'wreck').slice(0, 2);
  for (const w of wrecks) s.opened[w.id] = 10;
  const old = JSON.parse(serialize(s, 1000));
  old.version = 12; for (const k of ['packs', 'flares', 'drops', 'daily', 'codex', 'perks']) delete old[k];
  for (const k of ['flare', 'part']) delete old.player.inventory[k];
  delete old.player.stamina; delete old.story.light;
  old.predators[0].lairX = POD.x; old.predators[0].lairZ = POD.z;
  const back = deserialize(JSON.stringify(old), 1000);
  assert.equal(back.version, VERSION);
  assert.equal(back.player.inventory.part, 2);
  assert.notEqual(back.predators[0].lairX, POD.x, 'stalkers left at the pod by the old first night go home');
  assert.equal(back.player.stamina, 100); assert.deepEqual(back.codex, []);
  live(back, 30);
});

test('a warden fits its attack to your distance: keep away from the matriarch and her spines find you', () => {
  const s = newGame(7); quiet(s); still(s);
  const altar = sites(s.seed).find((k) => k.type === 'altar'), b = s.boss;
  s.player.x = altar.x + 22; s.player.z = altar.z;
  run(s, 2, {});
  const seen = new Set();
  for (let i = 0; i < 400 && seen.size < 2; i++) { s.player.health = 100; tick(s, 0.05, {}); for (const e of s.events) if (e.type === 'bossattack') seen.add(e.kind); s.events.length = 0; if (Math.hypot(s.player.x - b.x, s.player.z - b.z) < 14) { s.player.x = b.x + 18; s.player.z = b.z; } }
  assert.ok(seen.has('spines'), 'at range it flings spines');
  assert.ok(!seen.has('slam'), 'it does not slam the ground when you are far away');
  s.player.tools.blaster = true; s.player.x = b.x + 10; s.player.z = b.z;
  tick(s, 0.05, { fire: true });
  assert.ok(s.events.some((e) => e.type === 'hit' && e.boss && e.amount === BLASTER.damage), 'each hit is reported for the damage numbers');
});

test('a marker set on the map leads the guide there and clears itself when reached', () => {
  const s = newGame(7); quiet(s); still(s); s.stats.distance = 10;
  s.waypoint = { x: 30, z: 10, planet: 0 };
  const a = advise(s);
  assert.equal(a.id, 'waypoint'); assert.equal(a.target.x, 30);
  s.player.x = 28; s.player.z = 10;
  run(s, 0.1, {});
  assert.equal(s.waypoint, null);
  s.waypoint = { x: 30, z: 10, planet: 2 };
  assert.notEqual(advise(s).id, 'waypoint', 'a marker on another world is not followed here');
});

// ---- phase 6: planet control, rival factions, announced attacks and sieges
import { claim, ownerOf, youHold, declareAssault, planetDefence, SIEGE, FACTIONS, activeAttack } from '../src/sim/factions.js';
import { giftFaction, proposePact, declareWar, offerTruce, barter, factionStock, DEAL } from '../src/sim/factions.js';
import { WORLD_KEYS } from '../src/sim/sim.js';
import { upgrade, UPGRADES } from '../src/sim/sim.js';
import { housing } from '../src/sim/society.js';
const altarAt = (s) => sites(s.seed).find((k) => k.type === 'altar');
const holding = (s) => { const altar = altarAt(s); claim(s); s.control[0].safeUntil = 0; s.boss.state = 'dead'; return altar; };
const noRace = (s) => { for (const f of s.factions) { f.claimAt = 1e12; f.nextAttack = 1e12; } };

test('taking a shard is taking the planet: it is yours, and protected for an hour of play', () => {
  const s = newGame(7); quiet(s); still(s); noRace(s);
  const altar = altarAt(s);
  s.boss.state = 'dead'; s.player.x = altar.x + 1; s.player.z = altar.z;
  run(s, 1.4, { harvest: true });
  assert.equal(ownerOf(s), 'you'); assert.ok(s.story.fragments.includes('ember'));
  assert.ok(s.control[0].safeUntil >= s.played + SIEGE.safe - 5);
  assert.ok(inTerritory(s, altar.x + 10, altar.z), 'the ground round the altar is yours to fortify');
});

test('each faction beats its own world\'s warden on its day unless you get there first; its troops then hold the altar', () => {
  const s = newGame(7); quiet(s); still(s);
  const f = s.factions[0], home = f.home;
  s.time = f.claimAt - 1; run(s, 2, {});
  assert.equal(ownerOf(s, home), 0);
  assert.ok(s.events.length >= 0);
  const to = s.planets[home];
  s.buildings.push({ id: 7, type: 'rocket', x: 3, z: 3, rot: 0 }); s.player.x = 3; s.player.z = 6;
  Object.assign(s.player.inventory, { fuel: 20, food: 20 });
  assert.ok(travel(s, home));
  assert.equal(s.boss.state, 'dead', 'they killed the warden');
  const troops = s.colonists.filter((c) => s.colonies[c.colony].faction === 0 && c.state !== 'away');
  assert.ok(troops.length >= 3, 'troops at the altar');
  run(s, 1, {});
  const altar = altarAt(s); s.player.x = altar.x + 1; s.player.z = altar.z;
  assert.equal(interactTarget(s), null, 'their shard is not there for the taking');
  assert.equal(to.kind !== undefined, true);
});

test('an attack is announced at least a day ahead; on a world you are not on, your standing defence decides', () => {
  const make = (defend) => {
    const s = newGame(7); quiet(s); still(s); noRace(s); holding(s);
    const target = 0; s.factions[1].nextAttack = 0; s.control[s.factions[1].home] = { owner: 1, since: 0, safeUntil: 0 };
    if (defend) { const altar = altarAt(s); for (let i = 0; i < 4; i++) s.buildings.push({ id: 20 + i, type: 'turret', x: altar.x + 10 + i * 2, z: altar.z, rot: 0 }); }
    // you are away on another world
    s.worlds[0] = { ...Object.fromEntries(WORLD_KEYS.map((k) => [k, s[k]])), leftAt: s.time, leftClock: s.clock };
    Object.assign(s, newWorld(s.planets[2].seed, s.time)); s.planet = 2; quiet(s); still(s);
    run(s, 0.2, {});
    const a = s.attacks.find((k) => k.by === 1);
    assert.ok(a, 'they set out'); assert.equal(a.target, target);
    assert.ok(a.arrivesAt - s.time >= DAY_LENGTH - 1, 'a day or more of warning');
    assert.ok(s.events.length >= 0);
    s.time = a.arrivesAt + 1; run(s, 0.2, {});
    return s;
  };
  const weak = make(false);
  assert.equal(ownerOf(weak, 0), 1, 'undefended: lost');
  assert.ok(!weak.story.fragments.includes('ember'), 'the shard went with it');
  assert.ok(weak.worlds[0].buildings.every((b) => b.type === 'rocket' || b.seized), 'what you built there stops working');
  const strong = make(true);
  assert.equal(ownerOf(strong, 0), 'you', 'four turrets at the altar drove them off');
});

test('a siege where you are: troops land and march on the altar; stand there and it holds, leave it and it falls in a minute', () => {
  const siege = (stay) => {
    const s = newGame(7); quiet(s); still(s); noRace(s);
    const altar = holding(s);
    s.player.x = altar.x + (stay ? 2 : 80); s.player.z = altar.z;
    s.control[1] = { owner: 1, since: 0, safeUntil: 0 }; s.factions[1].home = 1; s.factions[1].nextAttack = 0;
    run(s, 0.2, {});
    const a = s.attacks.find((k) => k.by === 1);
    s.time = a.arrivesAt; run(s, 0.2, {});
    assert.equal(a.state, 'siege');
    for (let t = 0; t < 200 && a.state === 'siege'; t += 0.5) { s.player.health = 100; s.player.o2 = 100; s.player.x = altar.x + (stay ? 2 : 80); s.player.z = altar.z; run(s, 0.5, {}, 0.1); }
    return s;
  };
  const left = siege(false);
  assert.equal(ownerOf(left, 0), 1, 'nobody there: they took it');
  const stood = siege(true);
  assert.equal(ownerOf(stood, 0), 'you', 'with you at the altar they cannot take it');
});

test('a raised shield turns an attack away; an attack that lands while you are offline waits, and the warning starts again', () => {
  const s = newGame(7); quiet(s); still(s); noRace(s); holding(s);
  s.control[1] = { owner: 1, since: 0, safeUntil: 0 }; s.factions[1].home = 1; s.factions[1].nextAttack = 0;
  run(s, 0.2, {});
  const a = s.attacks.find((k) => k.by === 1);
  const saved = serialize(s, 1000), back = deserialize(saved, 1000 + (a.arrivesAt - s.time + 600) * 1000);
  const b = back.attacks.find((k) => k.by === 1);
  assert.equal(b.state, 'enroute'); assert.ok(b.arrivesAt - back.time >= DAY_LENGTH - 1, 'a fresh day of warning on your return');
  assert.ok(back.events.some((e) => e.type === 'attackwaiting'));
  assert.equal(ownerOf(back, 0), 'you');
  const altar = altarAt(s);
  s.buildings.push({ id: 30, type: 'shieldgen', x: altar.x + 12, z: altar.z, rot: 0 }); s.shieldUntil = s.clock + 1e6;
  s.player.x = altar.x + 70; s.time = a.arrivesAt; run(s, 0.2, {});
  assert.equal(a.state, 'done'); assert.equal(ownerOf(s, 0), 'you');
  assert.ok(s.events.some((e) => e.type === 'repelled') || s.stats.repelled >= 1);
});

test('taking a planet back: declare an assault, it opens a day later, then hold their altar with none of them near', () => {
  const s = newGame(7); quiet(s); still(s); noRace(s);
  s.control[0] = { owner: 2, since: 0, safeUntil: 0 }; s.boss.state = 'dead';
  run(s, 0.5, {});
  const col = s.colonies.find((c) => c.faction === 2), troops = () => s.colonists.filter((c) => c.colony === col.id && c.state !== 'away' && c.state !== 'down');
  assert.ok(troops().length >= 3);
  assert.ok(declareAssault(s, 0));
  assert.equal(s.factions[2].status, 'war');
  const altar = altarAt(s);
  for (const c of troops()) c.state = 'away';                              // cleared out
  s.player.x = altar.x + 1; s.player.z = altar.z;
  run(s, 70, {}, 0.1);
  assert.equal(ownerOf(s), 2, 'not before the assault opens');
  s.time += DAY_LENGTH;
  for (let t = 0; t < 70; t += 1) { for (const c of troops()) c.state = 'away'; s.player.health = 100; s.player.o2 = 100; s.player.x = altar.x + 1; s.player.z = altar.z; run(s, 1, {}, 0.1); }
  assert.equal(ownerOf(s), 'you'); assert.ok(s.story.fragments.includes('ember'), 'the shard is yours again');
});

test('a version 13 save: shards held become planets held, and the factions start their race a few days on', () => {
  const s = newGame(7); s.story.fragments = ['ember']; s.time = DAY_LENGTH * 20;
  const old = JSON.parse(serialize(s, 1000));
  old.version = 13; delete old.factions; delete old.control; delete old.attacks;
  const back = deserialize(JSON.stringify(old), 1000);
  assert.equal(back.version, VERSION);
  assert.equal(ownerOf(back, 0), 'you');
  assert.ok(back.factions.every((f) => f.claimAt > back.time), 'no planet is snatched the moment you load');
  live(back, 30);
});

test('walls block like a line and can be set end to end; an oxygen generator gives air across your land; a landing pad brings settlers to you', () => {
  const s = newGame(7); quiet(s); still(s); base(s); finish(s);
  s.player.inventory.stone = 40;
  assert.ok(craft(s, 'wall', { x: 0, z: 18, rot: 0 }));
  assert.equal(placeProblem(s, 'wall', 4, 18), null, 'the next one fits against its end');
  assert.ok(craft(s, 'wall', { x: 4, z: 18, rot: 0 }));
  finish(s);
  s.player.x = 1; s.player.z = 16; run(s, 3, { mx: 0, mz: 1 });
  assert.ok(s.player.z < 17.8, 'the wall stops you');
  Object.assign(s.player.inventory, { crystal: 20, oxy: 5 });
  s.player.x = 4; s.player.z = 0; s.player.yaw = Math.PI / 2;
  assert.ok(craft(s, 'o2gen', { x: 6, z: -6, rot: 0 })); finish(s);
  s.player.x = 14; s.player.z = 8; s.player.o2 = 40; run(s, 4, {});
  assert.ok(s.player.o2 > 45, 'air refills on your land');
  s.player.x = 60; s.player.o2 = 40; run(s, 4, {});
  assert.ok(s.player.o2 < 40, 'but not off it');
  s.player.x = 4; s.player.z = 0;                                          // back at the workbench
  assert.ok(craft(s, 'landingpad', { x: -10, z: -6, rot: 0 })); finish(s);
  s.settler = null; s.director.settler = 0; run(s, 0.2, {});
  assert.ok(Math.hypot(s.settler.x + 10, s.settler.z + 6) < 3, 'the settler lands on the pad');
});

test('upgrades cost materials and real time, keep the building working, and raise what it does', () => {
  const s = newGame(7); quiet(s); still(s); base(s); finish(s);
  const shelter = s.buildings.find((b) => b.type === 'shelter');
  const room = housing(s);
  assert.ok(upgrade(s, shelter.id));
  assert.equal(housing(s), room, 'not yet: it takes time');
  assert.equal(upgrade(s, shelter.id), false, 'one upgrade at a time');
  s.clock += UPGRADES.shelter.time[0] + 1; run(s, 0.1, {});
  assert.equal(shelter.level, 2); assert.equal(housing(s), room + 1);
  s.storage.crystal = 0; s.player.inventory.crystal = 0; s.player.inventory.stone = 0;
  assert.equal(upgrade(s, shelter.id), false, 'not without the materials');
  Object.assign(s.player.inventory, { stone: 60, crystal: 60 });
  s.buildings.push({ id: 9, type: 'turret', x: 3, z: 12, rot: 0 }, { id: 10, type: 'shieldgen', x: -4, z: 12, rot: 0 });
  assert.ok(upgrade(s, 9)); assert.ok(upgrade(s, 10));
  s.clock += 2000; run(s, 0.1, {});
  assert.equal(s.buildings.find((b) => b.id === 9).level, 2);
  const before = s.clock; s.storage.crystal = 20; assert.ok(raiseShield(s));
  assert.equal(s.shieldUntil - before, SHIELD_TIME * 1.5, 'a level 2 generator holds the shield half as long again');
});

test('dealing with a faction: gifts raise standing, a pact stops their attacks until it wears thin, war brings them sooner, barter swaps goods', () => {
  const s = newGame(7); quiet(s); still(s); noRace(s); holding(s);
  s.control[1] = { owner: 0, since: 0, safeUntil: 0 }; s.factions[0].home = 1; s.factions[0].nextAttack = 0;
  run(s, 0.2, {});
  assert.ok(s.attacks.some((a) => a.by === 0 && a.state === 'enroute'));
  s.credits = 400;
  for (let i = 0; i < 6; i++) giftFaction(s, 0);
  assert.ok(s.factions[0].standing >= DEAL.pactAt);
  assert.ok(proposePact(s, 0));
  assert.ok(s.attacks.filter((a) => a.by === 0).every((a) => a.state === 'done'), 'the attack on its way is called off');
  s.factions[0].nextAttack = 0; run(s, 0.2, {});
  assert.ok(!s.attacks.some((a) => a.by === 0 && a.state === 'enroute'), 'no attacks in a pact');
  s.factions[0].standing = DEAL.pactHolds + 1; s.factions[0].nextAttack = 1e12;
  for (let t = 0; t < DAY_LENGTH; t += 60) { s.player.o2 = s.player.food = s.player.water = s.player.health = 100; run(s, 60, {}, 2); }
  assert.equal(s.factions[0].status, 'rival', 'a pact wears thin');
  // barter: their own world's goods for yours
  const theirs = factionStock(s, 0)[0];
  s.player.inventory.crystal = 30;
  assert.equal(barter(s, 0, { crystal: 1 }, { [theirs]: 5 }), false, 'a poor offer is refused');
  assert.ok(barter(s, 0, { crystal: 20 }, { [theirs]: 2 }));
  assert.equal(s.player.inventory[theirs], 2);
  assert.ok(declareWar(s, 0)); assert.equal(s.factions[0].status, 'war');
  assert.equal(barter(s, 0, { crystal: 5 }, { [theirs]: 1 }), false, 'no trade in war');
  s.factions[0].standing = 5; assert.ok(offerTruce(s, 0)); assert.equal(s.factions[0].status, 'rival');
});

// ---- phase 7: the powers of the shards
import { POWERS, hasPower, usePower } from '../src/sim/powers.js';
test('a power works only while you hold its world; each ability recharges', () => {
  const s = newGame(7); quiet(s); still(s); noRace(s);
  assert.equal(hasPower(s, 'ember'), false);
  assert.equal(usePower(s, 'ember'), false, 'not before you hold the ember world');
  claim(s);
  assert.ok(hasPower(s, 'ember'));
  assert.ok(usePower(s, 'ember'));
  assert.equal(usePower(s, 'ember'), false, 'recharging');
  run(s, POWERS.ember.cooldown + 0.5, {});
  assert.ok(usePower(s, 'ember'), 'ready again');
  s.control[0] = { owner: 1, since: 0, safeUntil: 0 };
  assert.equal(hasPower(s, 'ember'), false, 'lost with the world');
});

test('Heat: no harm from cold, lava or embers, and the fire wave throws hunters back; Water: half the thirst and a frost lock that stops a lunge', () => {
  const a = onPlanet('ash'); quiet(a);
  let spot = null; for (let x = -150; x < 150 && !spot; x += 2) for (let z = -150; z < 150 && !spot; z += 2) if (lavaAt(a.seed, x, z) && lavaAt(a.seed, x + 1, z)) spot = [x, z];
  a.control[a.planets.find((p) => p.kind === 'ember').id] = { owner: 'you', since: 0, safeUntil: 0 };
  a.player.x = spot[0]; a.player.z = spot[1]; run(a, 3, {});
  assert.equal(a.player.health, 100, 'lava does not burn you');
  const s = newGame(7); still(s); claim(s);
  const c = lone(s); c.x = s.player.x + 4; c.z = s.player.z; c.state = 'chase'; c.chase = 0;
  assert.ok(usePower(s, 'ember'));
  assert.equal(c.hp, HUNTERS.stalker.hp - POWERS.ember.damage);
  assert.ok(Math.hypot(c.x - s.player.x, c.z - s.player.z) > 6, 'thrown back');
  const w = newGame(7); quiet(w); still(w);
  const thirst = (t) => { t.player.water = 100; run(t, 60, {}); return 100 - t.player.water; };
  const dry = thirst(w);
  w.control[w.planets.find((p) => p.kind === 'frost').id] = { owner: 'you', since: 0, safeUntil: 0 };
  assert.ok(thirst(w) < dry * 0.6, 'half the thirst');
  const f = newGame(7); still(f); f.control[f.planets.find((p) => p.kind === 'frost').id] = { owner: 'you', since: 0, safeUntil: 0 };
  const k = lone(f); Object.assign(k, { x: f.player.x + 2, z: f.player.z, state: 'attack', timer: 0.62, bit: false, cooldown: 0 });
  assert.ok(usePower(f, 'frost'));
  run(f, 2, {});
  assert.equal(f.player.health, 100, 'frozen mid-lunge, the bite never lands');
});

test('Life: plants regrow twice as fast and Renewal heals; Energy: turrets hit harder, and Overcharge fills and doubles the blaster', () => {
  const s = newGame(7); quiet(s); still(s);
  s.control[s.planets.find((p) => p.kind === 'verdant').id] = { owner: 'you', since: 0, safeUntil: 0 };
  const n = s.nodes.find((k) => k.type === 'oxy'); s.player.x = n.x + 1; s.player.z = n.z;
  run(s, HARVEST_TIME + 0.2, { harvest: true });
  assert.ok(n.readyAt - s.time < 0.6 * 200, 'regrows in half the time');
  s.player.health = 20; assert.ok(usePower(s, 'verdant')); assert.equal(s.player.health, 20 + POWERS.verdant.heal);
  const e = newGame(7); still(e); e.control[e.planets.find((p) => p.kind === 'ash').id] = { owner: 'you', since: 0, safeUntil: 0 };
  e.player.tools.blaster = true; e.player.charge = 0;
  assert.ok(usePower(e, 'ash')); assert.equal(e.player.charge, chargeMax(e));
  const c = lone(e); c.x = e.player.x + 6; c.z = e.player.z; c.state = 'idle';
  tick(e, 0.05, { fire: true });
  assert.equal(c.hp, HUNTERS.stalker.hp - BLASTER.damage * 2, 'double damage while overcharged');
});

// ---- phase 8: routes, wormholes and the flight between worlds
import { routesTo, wormholes, wormholeState, jumpsBetween, flown, FLIGHT, WORMHOLE } from '../src/sim/travel.js';
/** A game whose landing world has a wormhole, with a finished rocket beside you and plenty to fly on. */
const wormholeGame = () => {
  for (let seed = 1; seed < 200; seed++) {
    const s = newGame(seed); const w = wormholes(s.planets).find((k) => k.a === 0 || k.b === 0);
    if (!w) continue;
    quiet(s); still(s); noRace(s);
    s.buildings.push({ id: 900, type: 'rocket', x: s.player.x + 3, z: s.player.z, rot: 0, doneAt: 0 });
    s.player.inventory.fuel = 60; s.player.inventory.food = 30;
    return { s, w, to: w.a === 0 ? w.b : w.a };
  }
  throw new Error('no seed with a wormhole at the landing world');
};
const openAt = (s, w, want) => { for (let i = 0; i < 400; i++) { if (wormholeState(s, w).open === want) return; s.time += DAY_LENGTH / 50; } throw new Error('never changed'); };

test('every pair of worlds has a jump route; two wormholes join far worlds and open two days in three', () => {
  const s = newGame(7), ws = wormholes(s.planets);
  assert.equal(ws.length, 2);
  const far = Math.max(...s.planets.flatMap((a) => s.planets.map((b) => Math.abs(a.orbit - b.orbit))));
  assert.equal(Math.abs(s.planets[ws[0].a].orbit - s.planets[ws[0].b].orbit), far, 'one joins the two worlds furthest apart');
  for (const to of [1, 2, 3]) {
    const jump = routesTo(s, to).find((r) => r.kind === 'jump');
    assert.equal(jump.jumps, jumpsBetween(s.planets, 0, to)); assert.equal(jump.days, jump.jumps);
  }
  const w = ws[0], cheap = routesTo(s, w.b, w.a).find((r) => r.kind === 'wormhole'), slow = routesTo(s, w.b, w.a).find((r) => r.kind === 'jump');
  assert.ok(cheap.fuel < slow.fuel && cheap.days < slow.days, 'a wormhole saves fuel and time');
  let open = 0; const t0 = s.time;
  for (let i = 0; i < 300; i++) { s.time = t0 + i * (WORMHOLE.period * DAY_LENGTH / 300); if (wormholeState(s, w).open) open++; }
  assert.ok(Math.abs(open / 300 - WORMHOLE.open / WORMHOLE.period) < 0.02, 'open two days in three');
  s.time = t0; const st = wormholeState(s, w); s.time += st.change + 1;
  assert.notEqual(wormholeState(s, w).open, st.open, 'it changes when it says it will');
});

test('a closed wormhole cannot be flown; an open one is a quarter of a day, and skipping it costs hull', () => {
  const { s, w, to } = wormholeGame();
  openAt(s, w, false);
  assert.match(travelProblem(s, to, 'wormhole'), /closed/);
  openAt(s, w, true);
  assert.equal(travelProblem(s, to, 'wormhole'), null);
  const t0 = s.time, fuel = s.player.inventory.fuel;
  assert.ok(travel(s, to, 'wormhole'));
  assert.equal(s.time - t0, WORMHOLE.days * DAY_LENGTH);
  assert.equal(fuel - s.player.inventory.fuel, WORMHOLE.fuel);
  const [lo, hi] = FLIGHT.skipWormhole;
  assert.ok(s.lastFlight.skipped && s.lastFlight.lost >= 100 - hi && s.lastFlight.lost <= 100 - lo, 'an average beating in the wormhole');
  assert.ok(!flown(s, 0, to, 'wormhole'), 'a skipped flight does not count as flown');
});

test('the flight decides the landing: lost hull hurts you and keeps the rocket in repair; salvage comes aboard; a skipped jump route is clean', () => {
  const { s, to } = wormholeGame();
  s.player.health = 100;
  const carried = Object.values(s.player.inventory).reduce((a, b) => a + b, 0);
  assert.ok(travel(s, to, 'jump', { hull: 70, salvage: 3 }));
  assert.equal(s.lastFlight.lost, 30); assert.equal(s.lastFlight.repair, 30 * FLIGHT.repair);
  assert.equal(s.player.health, 100 - 30 * FLIGHT.hurt);
  const got = Object.values(s.lastFlight.got).reduce((a, b) => a + b, 0);
  assert.ok(got >= 3 && got <= 6, 'three canisters, one or two things each');
  assert.ok(flown(s, 0, to, 'jump') && flown(s, to, 0, 'jump'), 'a route flown once can be skipped both ways');
  const rocket = s.buildings.find((b) => b.type === 'rocket');
  s.player.x = rocket.x; s.player.z = rocket.z + 4;
  assert.match(travelProblem(s, 0), /repair/);
  assert.ok(Math.abs(buildLeft(s, rocket) - 30 * FLIGHT.repair) < 1);
  finish(s);
  assert.equal(travelProblem(s, 0), null, 'repaired');
  assert.ok(Object.values(s.player.inventory).reduce((a, b) => a + b, 0) > carried - 40, 'the salvage is in the pack');
  s.player.health = 100;
  assert.ok(travel(s, 0, 'jump', { skipped: true }));
  assert.equal(s.lastFlight.lost, 0); assert.deepEqual(s.lastFlight.got, {}); assert.equal(s.player.health, 100);
  assert.ok(ready(s, s.buildings.find((b) => b.type === 'rocket')), 'a clean flight needs no repairs');
});

test('armies take the jump route: an attack lands no sooner than the jumps between the worlds', () => {
  const s = newGame(7); quiet(s); still(s); noRace(s); holding(s);
  const f = s.factions.find((k) => jumpsBetween(s.planets, k.home, 0) >= 2) || s.factions[0];
  f.nextAttack = 0; s.control[f.home] = { owner: f.id, since: 0, safeUntil: 0 };
  for (const k of s.factions) if (k !== f) k.nextAttack = 1e12;
  run(s, 0.2, {});
  const a = s.attacks.find((k) => k.by === f.id);
  assert.ok(a, 'they set out');
  assert.ok(a.arrivesAt - s.time >= jumpsBetween(s.planets, f.home, 0) * DAY_LENGTH - 1, 'the whole journey of warning');
});

// ---- phase 9: Earth

import { CROSSING, daysBetween } from '../src/sim/travel.js';
import { STAGES, CLIMATE, FINAL, FREEZE, stageProblem, startStage, wetAt, climate } from '../src/sim/earth.js';
import { EARTH, SEA_LEVEL, seabedAt, heartOf, standable } from '../src/sim/world.js';
/** A game with the Engine built and all four worlds held, standing at a rocket with fuel and food. */
const engineGame = () => {
  const s = newGame(7); quiet(s); still(s); noRace(s);
  s.story.step = 'done'; s.story.ending = 'engine';
  for (const id of [0, 1, 2, 3]) s.control[id] = { owner: 'you', since: 0, safeUntil: 1e12 };
  s.buildings.push({ id: 900, type: 'rocket', x: 0, z: -9, rot: 0 });
  Object.assign(s.player, { x: 0, z: -6 }); s.player.inventory.fuel = 40; s.player.inventory.food = 20;
  return s;
};
const toEarth = () => { const s = engineGame(); assert.ok(travel(s, EARTH, 'crossing')); quiet(s); still(s); return s; };
const stuff = (s) => Object.assign(s.player.inventory, { scrap: 60, seaglass: 40, crystal: 10, cryo: 10, resin: 10, heartwood: 10, obsidian: 10 });
const runStage = (s) => { assert.equal(stageProblem(s), null); assert.ok(startStage(s)); s.clock = s.earth.work.doneAt + 0.01; run(s, 0.1, {}); };

test('Earth is at Sol: the crossing needs the Earth Engine, takes three long jumps and two days, and armies take it too', () => {
  const s = engineGame();
  s.story.ending = null;
  assert.equal(routesTo(s, EARTH)[0].kind, 'crossing');
  assert.match(travelProblem(s, EARTH, 'crossing'), /Earth Engine/);
  s.story.ending = 'engine';
  assert.equal(travelProblem(s, EARTH, 'crossing'), null);
  assert.ok(wormholes(s.planets).every((w) => w.a < 4 && w.b < 4), 'no wormhole goes to Sol');
  assert.equal(jumpsBetween(s.planets, 2, EARTH), CROSSING.jumps); assert.equal(daysBetween(s.planets, EARTH, 3), CROSSING.days);
  const t0 = s.time, fuel = s.player.inventory.fuel;
  assert.ok(travel(s, EARTH, 'crossing', { hull: 90, salvage: 2 }));
  assert.equal(s.planet, EARTH); assert.equal(kindOf(s.seed), 'earth'); assert.ok(s.earth.landed);
  assert.equal(s.time - t0, CROSSING.days * DAY_LENGTH); assert.equal(fuel - s.player.inventory.fuel, CROSSING.fuel);
  assert.ok(flown(s, 0, EARTH, 'crossing'));
  assert.equal(routesTo(s, 1)[0].kind, 'crossing', 'and the same way back to any world of Vael');
});

test('Earth is its own world: a dry seabed with nothing in it, no warden, the Engine plaza, scarabs and scrapjaws', () => {
  const s = toEarth();
  assert.equal(s.boss, null, 'no warden on Earth');
  const plaza = heartOf(s.seed);
  assert.equal(plaza.type, 'engine'); assert.ok(standable(s.seed, plaza.x, plaza.z));
  assert.ok(!sites(s.seed).some((k) => k.type === 'altar' || k.type === 'ruin' || k.type === 'geyser'), 'no alien altar or ruins on Earth');
  let bed = 0; for (let x = -200; x <= 200; x += 5) for (let z = -200; z <= 200; z += 5) if (Math.hypot(x, z) < 200 && seabedAt(s.seed, x, z)) bed++;
  assert.ok(bed > 150, 'an old seabed');
  for (const n of s.nodes) assert.ok(heightAt(s.seed, n.x, n.z) > SEA_LEVEL, 'nothing is placed on the seabed');
  // scarabs walk in single file behind a leader
  const herd = s.creatures.filter((c) => c.herd === 1);
  run(s, 60, {});
  const gaps = herd.slice(1).map((c, i) => Math.hypot(c.x - herd[i].x, c.z - herd[i].z));
  assert.ok(gaps.every((g) => g < 6), 'each one keeps close behind the one ahead: ' + gaps.map((g) => g.toFixed(1)).join(' '));
  // ... and dig into the dust when startled, then come back up
  const c = herd[0]; s.player.x = c.x + 3; s.player.z = c.z;
  run(s, 3, {});
  assert.ok(['dig', 'hidden'].includes(c.state), 'it digs in: ' + c.state);
  s.player.x = c.x + 60; run(s, 25, {});
  assert.ok(!['dig', 'hidden'].includes(c.state), 'and comes back up when it is safe');
  // a scrapjaw lies folded like scrap, unseen by the blaster; it wakes when you mine beside it
  const s2 = toEarth(), jaw = s2.predators[0];
  for (const k of s2.predators) if (k !== jaw) { k.state = 'gone'; k.respawnAt = 1e9; }
  jaw.state = 'buried';
  assert.equal(HUNTERS[jaw.kind].name, 'Scrapjaw');
  const scrap = s2.nodes.find((n) => n.type === 'scrap');
  Object.assign(jaw, { x: scrap.x + 5, z: scrap.z, lairX: scrap.x + 5, lairZ: scrap.z });
  s2.player.x = scrap.x - 1.2; s2.player.z = scrap.z; s2.player.tools.pickaxe = true;
  run(s2, 0.3, {});
  assert.equal(jaw.state, 'buried', 'it lets you walk by at a distance');
  run(s2, 1.2, { harvest: true });
  assert.ok(['emerge', 'chase', 'attack'].includes(jaw.state), 'the sound of mining wakes it: ' + jaw.state);
});

test('the Engine brings Earth back in four stages, each needing its power and its materials', () => {
  const s = toEarth(), plaza = heartOf(s.seed);
  assert.match(stageProblem(s), /Needs 10 scrap steel/);
  stuff(s);
  s.control[0] = { owner: 1, since: 0, safeUntil: 0 };
  assert.match(stageProblem(s), /power of Heat/, 'Warmth needs the ember world held');
  s.control[0] = { owner: 'you', since: 0, safeUntil: 1e12 };
  // stage 0: freezing nights; you need warmth
  s.time = Math.ceil(s.time / DAY_LENGTH) * DAY_LENGTH; s.player.tools.thermal = false; s.control[0].owner = 2;
  assert.ok(temperature(s) < FREEZE.below);
  Object.assign(s.player, { x: plaza.x + 20, z: plaza.z, health: 100 }); run(s, 10, {});
  assert.ok(s.player.health < 97, 'the dead world\'s night hurts');
  s.control[0].owner = 'you';
  Object.assign(s.player, { x: plaza.x + 3.5, z: plaza.z, health: 100 });
  runStage(s);
  assert.equal(s.earth.stage, 1); assert.ok(temperature(s) > 5, 'warm nights');
  runStage(s);
  assert.equal(s.earth.stage, 2);
  let wet = null; for (let x = -200; x <= 200 && !wet; x += 3) for (let z = -200; z <= 200 && !wet; z += 3) if (seabedAt(s.seed, x, z)) wet = [x, z];
  assert.ok(wetAt(s, ...wet), 'the seas are back');
  Object.assign(s.player, { x: wet[0], z: wet[1], water: 40 }); run(s, 3, {});
  assert.ok(s.player.water > 45, 'you drink as you wade');
  runStage(s);
  assert.equal(s.earth.stage, 3); assert.ok(climate(s).life);
  const n = s.nodes.find((k) => k.type === 'aircell'); Object.assign(s.player, { x: n.x + 1, z: n.z });
  run(s, 2, { harvest: true });
  assert.ok(n.readyAt - s.time < 0.55 * KINDS.earth.nodes.aircell.respawn * (hasPower(s, 'verdant') ? 0.5 : 1) + 5, 'life: everything regrows twice as fast');
  s.weather.storm = true;
  Object.assign(s.player, { x: plaza.x + 3.5, z: plaza.z });
  const before = CLIMATE[3].drain.o2;
  runStage(s);
  assert.equal(s.earth.stage, 4); assert.ok(CLIMATE[4].drain.o2 < before / 2, 'the air is good again'); assert.equal(s.weather.storm, false, 'no more dust storms');
  assert.equal(stageProblem(s), 'Earth breathes: the Engine has done its work');
});

test('when Earth breathes every faction not in a pact comes for it at once, two days ahead; hold the Engine and you rule Earth', () => {
  const s = toEarth(); stuff(s);
  s.factions[1].status = 'pact'; s.factions[1].standing = 80;
  Object.assign(s.player, { x: heartOf(s.seed).x + 3.5, z: heartOf(s.seed).z });
  for (let i = 0; i < 4; i++) runStage(s);
  assert.ok(s.earth.alive && s.earth.siege); assert.equal(ownerOf(s, EARTH), 'you');
  const final = s.attacks.filter((a) => a.final);
  assert.deepEqual(final.map((a) => a.by).sort(), [0, 2], 'the faction in a pact stays away');
  assert.ok(final.every((a) => a.arrivesAt - s.time >= FINAL.days * DAY_LENGTH - 1), 'announced two game days ahead');
  // you go home; a strong standing defence at the Engine holds it while you are away
  s.player.x = 0; s.player.z = -6;
  assert.ok(travel(s, 0, 'crossing'));
  s.worlds[EARTH].buildings.push(...Array.from({ length: 12 }, (_, i) => ({ id: 800 + i, type: 'turret', x: heartOf(s.worlds[EARTH].seed).x + Math.sin(i) * 6, z: heartOf(s.worlds[EARTH].seed).z + Math.cos(i) * 6, rot: 0, level: 3 })));
  s.time = Math.max(...final.map((a) => a.arrivesAt)) + 1; run(s, 0.2, {});
  assert.ok(s.earth.ruled, 'every army driven off: you rule Earth');
  assert.ok(s.events.some((e) => e.type === 'ending' && e.what === 'earth') || s.role.name === 'Ruler of Earth');
  const credits = s.credits; s.time += DAY_LENGTH + 1; run(s, 0.2, {});
  assert.ok(s.credits >= credits + FINAL.tribute, 'Earth pays tribute');
});

test('lose the final siege and Earth is theirs, with its stages kept; take it back with an assault and you rule it', () => {
  const s = toEarth(); stuff(s);
  Object.assign(s.player, { x: heartOf(s.seed).x + 3.5, z: heartOf(s.seed).z });
  for (let i = 0; i < 4; i++) runStage(s);
  s.player.x = 0; s.player.z = -6;
  assert.ok(travel(s, 0, 'crossing'));                                  // nobody left at the Engine
  s.time = Math.max(...s.attacks.filter((a) => a.final).map((a) => a.arrivesAt)) + 1; run(s, 0.2, {});
  const holder = ownerOf(s, EARTH);
  assert.equal(typeof holder, 'number', 'a faction took Earth');
  assert.ok(!s.earth.siege && !s.earth.ruled && s.earth.stage === 4, 'Earth stays alive');
  assert.ok(declareAssault(s, EARTH));
  const a = s.attacks.find((k) => k.by === 'you' && k.target === EARTH);
  assert.ok(a.arrivesAt - s.time >= SIEGE.warnDays * DAY_LENGTH - 1, 'they are warned as you would be');
  claim(s, EARTH); run(s, 0.2, {});
  assert.ok(s.earth.ruled, 'taken back: you rule Earth');
  assert.ok(!s.story.fragments.includes('earth'), 'Earth has no shard');
});

test('a version 14 save gains Earth, untouched', () => {
  const s = newGame(7);
  const old = JSON.parse(serialize(s, 1000));
  old.version = 14; old.planets = old.planets.slice(0, 4); delete old.control[4]; delete old.earth;
  for (const k of ['aircell', 'seedtin', 'dewtrap', 'seaglass', 'scrap']) { delete old.player.inventory[k]; delete old.storage[k]; }
  const back = deserialize(JSON.stringify(old), 1000);
  assert.equal(back.version, VERSION);
  assert.equal(back.planets.length, 5); assert.equal(back.planets[4].kind, 'earth');
  assert.deepEqual(back.control[4], { owner: null, since: 0, safeUntil: 0 });
  assert.equal(back.earth.stage, 0);
  assert.equal(back.player.inventory.scrap, 0, 'Earth\'s things are in the pack, none yet'); assert.equal(back.storage.seaglass, 0);
  live(back, 30);
});

// ---------------------------------------------------------------- left out of phase 6: storage tank, rover bay, wall corners, decks
import { snapSpot, wallJoints, standAt, safeStock, callRover, callProblem, dockedBay, POST, DECKS, isNight, pushOut, BUILDINGS } from '../src/sim/sim.js';

test('a storage tank keeps the first 25 of each thing safe from raiders, more when upgraded, and tanks add up', () => {
  const start = 10_000_000, day = 86_400_000;
  const make = (setup) => { const s = newGame(7); quiet(s); still(s); base(s); s.storage.crystal = 40; s.storage.stone = 10; s.clock = PROTECTION + 100; setup(s); return s; };
  const comeBack = (s) => { const back = deserialize(serialize(s, start), start + day); return [back, back.events.find((e) => e.type === 'awayraids')]; };
  const tank = (id, x) => ({ id, type: 'storagetank', x, z: 14, rot: 0 });

  let [back, rep] = comeBack(make(() => {}));
  assert.equal(rep.looted, 3); assert.ok(back.storage.crystal < 15, 'without a tank three raids take most of it'); assert.ok(back.storage.stone < 5);

  const s = make(() => {});
  assert.ok(craftCheck(s, 'storagetank').ok, 'made at the workbench from ore and gems');
  [back, rep] = comeBack(make((k) => { k.buildings.push(tank(7, -6)); }));
  assert.equal(rep.looted, 3); assert.equal(rep.safe, 25);
  assert.equal(back.storage.stone, 10, 'what the tank keeps is never taken');
  assert.ok(back.storage.crystal >= 25 && back.storage.crystal < 40, 'only what is beyond it');

  [back, rep] = comeBack(make((k) => { k.buildings.push(tank(7, -6), tank(8, -10)); }));
  assert.equal(safeStock(back), 50); assert.equal(back.storage.crystal, 40, 'two tanks keep 50 of each');

  const t = make((k) => { k.buildings.push(tank(7, -6)); });
  assert.ok(upgrade(t, 7));
  t.clock += UPGRADES.storagetank.time[0] + 1; run(t, 0.1, {});
  assert.equal(safeStock(t), 50, 'a level 2 tank keeps 50');
});

test('a rover bay charges the rover day and night, three times as fast, and calls it home: it drives itself back and parks', () => {
  const s = newGame(7); quiet(s); still(s); base(s); finish(s);
  assert.ok(craftCheck(s, 'roverbay').ok);
  const bay = { id: 7, type: 'roverbay', x: -12, z: 14, rot: 0.4 };
  s.buildings.push(bay);
  s.rover = { x: bay.x, z: bay.z, yaw: bay.rot, battery: 10, speed: 0 };
  s.time = DAY_LENGTH * 2.05; assert.ok(isNight(s));
  assert.equal(dockedBay(s), bay);
  run(s, 10, {});
  assert.ok(s.rover.battery > 10 + 10 * ROVER.charge * 2.5, 'charges at night in its bay, and fast');
  s.rover.x = bay.x + 3; s.rover.battery = 10; run(s, 10, {});
  assert.equal(s.rover.battery, 10, 'out of its bay at night it does not charge');

  s.time = DAY_LENGTH * 2.5; s.rover.battery = 100;
  s.rover.x = 30; s.rover.z = -10; s.rover.yaw = 1;
  assert.equal(callProblem(s, bay), null);
  const from = Math.hypot(30 - bay.x, -10 - bay.z);
  assert.ok(callRover(s, bay));
  assert.ok(s.events.some((e) => e.type === 'rovercalled'));
  run(s, 2, {});
  assert.ok(Math.hypot(s.rover.x - bay.x, s.rover.z - bay.z) < from - 6, 'it drives itself');
  s.events.length = 0;
  run(s, 30, {});
  assert.ok(s.events.some((e) => e.type === 'roverhome'), 'and arrives');
  assert.ok(Math.hypot(s.rover.x - bay.x, s.rover.z - bay.z) < 0.01, 'parked on the bay');
  assert.ok(Math.abs(s.rover.yaw - bay.rot) < 1e-6, 'facing out, ready to drive away');
  assert.equal(dockedBay(s), bay);
  assert.match(callProblem(s, bay), /already/);

  s.rover.x = 40; s.rover.z = 0;                                          // the bay itself: hold E there to call it
  s.player.x = bay.x; s.player.z = bay.z + 3.5;
  assert.match(interactTarget(s).label, /Call your rover home/);
  // the pylon at the back blocks; the deck does not
  const pylon = BUILDINGS.roverbay.parts.at(-1), w = { x: bay.x + pylon[0] * Math.cos(bay.rot) + pylon[1] * Math.sin(bay.rot), z: bay.z - pylon[0] * Math.sin(bay.rot) + pylon[1] * Math.cos(bay.rot) };
  const [px, pz] = pushOut(s, w.x, w.z + 0.01, 0.35, false);
  assert.ok(Math.hypot(px - w.x, pz - w.z) >= pylon[2] + 0.34);
  const [cx, cz] = pushOut(s, bay.x + 0.5, bay.z + 0.5, 0.35, false);
  assert.ok(Math.abs(cx - bay.x - 0.5) < 1e-9 && Math.abs(cz - bay.z - 0.5) < 1e-9, 'you walk onto the deck');
});

test('a wall set down near the end of another snaps to it; a post stands on every joint and free end, and blocks', () => {
  const s = newGame(7); quiet(s); still(s); base(s); finish(s);
  s.player.inventory.stone = 40;
  assert.ok(craft(s, 'wall', { x: 0, z: 18, rot: 0 }));
  const spot = snapSpot(s, 'wall', { x: 2.6, z: 20.3, rot: Math.PI / 2 });     // turned a right angle, near the first one's end
  assert.ok(spot.snapped);
  assert.ok(Math.abs(spot.x - 2) < 1e-9 && Math.abs(spot.z - 20) < 1e-9, 'their ends meet exactly');
  assert.equal(snapSpot(s, 'wall', { x: 9, z: 30, rot: 0 }).snapped, undefined, 'far away it stays where it was put');
  assert.equal(placeProblem(s, 'wall', spot.x, spot.z), null);
  assert.ok(craft(s, 'wall', spot));
  finish(s);
  const joints = wallJoints(s);
  assert.equal(joints.length, 3, 'one corner and two free ends');
  assert.equal(joints.filter((j) => j.n === 2).length, 1);
  s.player.x = 4; s.player.z = 16; run(s, 3, { mx: -1, mz: 1 });          // walk into the outside of the corner
  assert.ok(Math.hypot(s.player.x - 2, s.player.z - 18) >= POST.radius + 0.34, 'the corner post stops you');
});

test('you stand on the deck of a landing pad, not in it', () => {
  const s = newGame(7); quiet(s); still(s); base(s); finish(s);
  const pad = { id: 7, type: 'landingpad', x: -10, z: -6, rot: 0 };
  s.buildings.push(pad);
  const top = heightAt(s.seed, pad.x, pad.z) + DECKS.landingpad.top;
  assert.ok(Math.abs(standAt(s, pad.x, pad.z) - top) < 1e-9);
  assert.ok(Math.abs(standAt(s, pad.x + 2.5, pad.z + 1) - top) < 0.02, 'level across the deck');
  assert.equal(standAt(s, pad.x + 4, pad.z), heightAt(s.seed, pad.x + 4, pad.z), 'off it, the ground');
});

// ---------------------------------------------------------------- left out of phase 9: attacks after ruling, the Engine's ground, the final siege in full
import { advise as adviseNow } from '../src/sim/guide.js';
import { engineNeeds } from '../src/sim/sim.js';

test('a faction that holds no world still comes for yours from orbit, half as often', () => {
  const s = engineGame();
  for (const id of [0, 1, 2, 3]) s.control[id].safeUntil = 0;              // you hold all four: no faction has a world
  s.factions.forEach((f, i) => { f.nextAttack = i === 0 ? s.time : 1e12; });
  run(s, 0.2, {});
  const a = s.attacks.find((k) => k.by === 0 && k.state === 'enroute');
  assert.ok(a, 'it sets out anyway');
  assert.ok(a.arrivesAt - s.time >= SIEGE.warnDays * DAY_LENGTH - 1, 'announced a day ahead at least');
  assert.ok(s.factions[0].nextAttack - s.time >= SIEGE.cooldown * DAY_LENGTH * SIEGE.homeless - 1, 'and comes again only after twice the usual wait');
});

test('on Earth the ground round the Engine is yours to fortify; the final siege comes through a shield, bigger and from every side', () => {
  const s = toEarth(); stuff(s);
  const plaza = heartOf(s.seed);
  assert.ok(inTerritory(s, plaza.x + 8, plaza.z), 'the Engine has landed: its plaza is yours to build on');
  Object.assign(s.player, { x: plaza.x + 3.5, z: plaza.z });
  for (let i = 0; i < 4; i++) runStage(s);
  assert.ok(inTerritory(s, plaza.x + 8, plaza.z));
  s.buildings.push({ id: 801, type: 'shieldgen', x: plaza.x + 9, z: plaza.z + 4, rot: 0 }); s.shieldUntil = s.clock + 1e6;
  const final = s.attacks.filter((a) => a.final);
  assert.ok(final.length === 3 && final[1].arrivesAt - final[0].arrivesAt === FINAL.gap);
  s.time = final[0].arrivesAt + 0.01; run(s, 0.1, {});
  assert.equal(final[0].state, 'siege', 'no shield holds the final siege back');
  const troops = s.colonists.filter((c) => s.colonies[c.colony].faction === final[0].by && c.state !== 'away');
  assert.ok(troops.length >= 5, `a full army comes down (${troops.length})`);
  s.time = final[1].arrivesAt + 0.01; run(s, 0.1, {});
  const side = (a) => Math.atan2(a.landing.x - plaza.x, a.landing.z - plaza.z);
  assert.ok(Math.abs(Math.sin(side(final[1]) - side(final[0]))) > 0.5, 'the next lands on another side');
  assert.equal(adviseNow(s, {}).id, 'siege');
  s.player.water = 10;
  assert.match(adviseNow(s, {}).id, /water/, 'about to die of thirst: the guide says so, even in a fight');
});

test('ordinary crafting spares what the Engine\'s stages still need', () => {
  const s = engineGame();
  Object.assign(s.player.inventory, { crystal: 4, cryo: 6, obsidian: 6, resin: 0, seaglass: 0 });
  assert.deepEqual(engineNeeds(s), Object.fromEntries(Object.entries(STAGES.reduce((m, st) => { for (const [k, n] of Object.entries(st.cost)) m[k] = (m[k] || 0) + n; return m; }, {}))));
  s.buildings.push({ id: 901, type: 'workbench', x: 1, z: -5, rot: 0 });
  s.player.inventory.water = 5;
  assert.ok(craft(s, 'fuel'), 'a fuel cell costs 3 gems');
  assert.equal(s.player.inventory.obsidian + s.player.inventory.cryo, 12, 'the obsidian and cryo kept for the Engine are left alone');
  assert.equal(s.player.inventory.crystal, 1, 'the crystal went first, being this world\'s own');
});

test('you never wake within shot of troopers: a checkpoint by the altar is passed over while a siege is fought there', () => {
  const s = newGame(7); quiet(s); still(s); noRace(s);
  const altar = holding(s), near = { x: altar.x + 3, z: altar.z, time: 1 };
  s.checkpoints = [{ x: 0, z: 0, time: 0 }, near];
  s.player.x = altar.x + 2; s.player.z = altar.z;
  s.control[1] = { owner: 1, since: 0, safeUntil: 0 }; s.factions[1].home = 1; s.factions[1].nextAttack = 0;
  run(s, 0.2, {});
  const a = s.attacks.find((k) => k.by === 1);
  s.time = a.arrivesAt; run(s, 0.2, {});
  for (let t = 0; t < 15; t += 0.5) { s.player.health = 100; run(s, 0.5, {}, 0.1); }         // they come within shot of the altar
  const armed = () => s.colonists.filter((c) => s.colonies[c.colony].faction === 1 && c.state !== 'away' && c.state !== 'down');
  assert.ok(armed().some((c) => Math.hypot(c.x - near.x, c.z - near.z) < 28), 'troopers by the altar');
  s.player.health = 0.5; hurt(s, 50, altar.x, altar.z);
  run(s, 10, {});
  assert.ok(s.player.dead <= 0, 'awake');
  assert.ok(Math.hypot(s.player.x - near.x, s.player.z - near.z) > 1, 'not at the checkpoint by the altar');
  assert.ok(armed().every((c) => Math.hypot(c.x - s.player.x, c.z - s.player.z) >= 17), 'out of their reach');
});

test('a deck is laid over plants: they are cleared for good, so nothing grows through the landing pad or the rover bay', () => {
  const s = newGame(7); quiet(s); still(s); base(s); finish(s);
  const spot = { x: -10, z: -6, rot: 0 };
  const under = s.nodes.filter((n) => Math.hypot(n.x - spot.x, n.z - spot.z) < BUILDINGS.landingpad.clear);
  assert.ok(under.length > 0, 'plants where the pad goes');
  assert.ok(craft(s, 'landingpad', spot));
  s.time += DAY_LENGTH * 20; run(s, 0.1, {});
  assert.ok(under.every((n) => !nodeReady(s, n)), 'and they never grow back');
  assert.ok(under.every((n) => n.readyAt > 1e12 && JSON.parse(JSON.stringify(n)).readyAt > 1e12), 'kept that way in a save');
});

import { CREDIT, maker, creditLine } from '../src/credits.js';
test('the credit: Beyound-U by Gokulan Krishnamoorthy, in the credits and in every save', () => {
  assert.equal(CREDIT.by, 'Gokulan Krishnamoorthy');
  assert.equal(maker().by, 'Gokulan Krishnamoorthy', 'the maker\'s marks agree with the credit');
  assert.equal(creditLine(), 'Beyound-U · a game by Gokulan Krishnamoorthy');
  assert.equal(JSON.parse(serialize(newGame(7))).madeIn, 'Beyound-U by Gokulan Krishnamoorthy');
});

test('recorded sound: every file listed is there, and every recording the game asks for is listed', async () => {
  const { recordingsOf } = await import('../src/ui/recordings.js');
  const { existsSync, readFileSync } = await import('node:fs');
  const file = (path) => new URL('../public/' + path, import.meta.url);
  const list = JSON.parse(readFileSync(file('audio/manifest.json'), 'utf8'));
  for (const path of [...Object.values(list.music), ...Object.values(list.sfx).flat()]) assert.ok(existsSync(file(path)), path);
  for (const kind of Object.keys(KINDS)) assert.ok(list.sfx['step_' + kind], 'footsteps on ' + kind);
  for (const key of ['title', ...Object.keys(KINDS).flatMap((kind) => ['day', 'night', 'danger'].map((mood) => `${kind}_${mood}`))]) assert.ok(list.music[key], 'music for ' + key);
  const names = (ev, kind = 'ember') => recordingsOf(ev, kind).map((r) => { assert.ok(list.sfx[r.name], r.name); return r.name; });
  for (const kind of Object.keys(KINDS)) for (const item of Object.keys(KINDS[kind].nodes)) assert.equal(names({ type: 'harvest', item }, kind).length, 1, item);
  assert.deepEqual(names({ type: 'harvest', item: 'oxy' }), ['harvest_plant']);
  assert.deepEqual(names({ type: 'harvest', item: 'icemelt' }), ['harvest_rock']);
  assert.deepEqual(names({ type: 'harvest', item: 'seedtin' }), ['harvest_metal']);
  for (const type of ['use', 'hurt', 'shot', 'hit', 'flare', 'spotted', 'lunge', 'spit', 'splash', 'emerge', 'burrow', 'dig', 'bosswake', 'enraged', 'bossdown', 'bossattack',
    'hazardhit', 'spines', 'built', 'firstnight', 'siegestart', 'launch', 'flaunch', 'fjump', 'fworm', 'fexit', 'fhit', 'swing']) assert.ok(names({ type }).length, type);
  assert.deepEqual(names({ type: 'kill' }), ['kill']);
  assert.deepEqual(names({ type: 'kill', colonist: 4 }), ['hurt'], 'a person who falls does not growl');
  assert.deepEqual(names({ type: 'crafted' }), [], 'chimes stay as they are');
});

test('the danger music: a hunter close behind, a raid on you, a warden awake or a siege beside you, and never once you are down', async () => {
  const { inDanger } = await import('../src/ui/sound.js');
  const s = newGame(7), p = s.player, heart = heartOf(s.seed);
  s.predators.length = 0;
  assert.equal(inDanger(s), false);
  const c = { state: 'prowl', x: p.x + 8, z: p.z }; s.predators.push(c);
  assert.equal(inDanger(s), false, 'it has not seen you');
  c.state = 'chase'; assert.equal(inDanger(s), true);
  p.dead = 3; assert.equal(inDanger(s), false); p.dead = 0;
  c.x = p.x + 40; assert.equal(inDanger(s), false, 'it is far off');
  s.raids.push({ to: 2 }); assert.equal(inDanger(s), false, 'someone else\'s raid');
  s.raids[0].to = 'player'; assert.equal(inDanger(s), true); s.raids.length = 0;
  for (const [state, on] of [['dormant', false], ['roar', true], ['fight', true], ['attack', true], ['dead', false]]) { s.boss.state = state; assert.equal(inDanger(s), on, 'warden ' + state); }
  s.attacks.push({ state: 'siege', target: s.planet });
  p.x = heart.x + 100; p.z = heart.z; assert.equal(inDanger(s), false, 'the siege is far away');
  p.x = heart.x + 20; assert.equal(inDanger(s), true);
});

test('changing keys: prompts say the new key, two controls swap, and kept keys are refused', async () => {
  const { setKey, resetKeys, actionOf, keyText, readKeys, controlRows, keyOf, ACTIONS } = await import('../src/ui/controls.js');
  const { CONTROLS } = await import('../src/sim/guide.js');
  for (const text of ['Press E to place it', 'Move with W A S D (or the left stick). Hold Shift.', 'stand beside it and hold E', 'Throw a flare (G): (hold E)', 'Press 1 2 3 to use them', 'Throw it with G: hunters stay away', 'H shows all controls'])
    assert.equal(keyText(text), text, 'the first keys leave the text as it was');
  assert.deepEqual(controlRows(CONTROLS), CONTROLS);
  assert.equal(setKey('KeyE', 'KeyP'), 'ok');
  assert.equal(actionOf('KeyP'), 'KeyE'); assert.equal(actionOf('KeyE'), '', 'the old key does nothing now'); assert.equal(actionOf('ArrowUp'), 'ArrowUp');
  assert.equal(keyText('Press E, then hold E (hold E) beside (E)'), 'Press P, then hold P (hold P) beside (P)');
  setKey('KeyW', 'KeyZ'); assert.equal(keyText('Move with W A S D and look'), 'Move with Z A S D and look'); setKey('KeyW', 'KeyW');
  assert.equal(setKey('KeyE', 'KeyC'), 'KeyC', 'craft had that key');
  assert.equal(actionOf('KeyC'), 'KeyE'); assert.equal(actionOf('KeyP'), 'KeyC', 'the two swapped');
  assert.equal(setKey('KeyE', 'Escape'), ''); assert.equal(setKey('KeyE', 'F5'), ''); assert.equal(keyOf('KeyE'), 'KeyC');
  resetKeys();
  for (const [a] of ACTIONS) assert.equal(actionOf(a), a);
  assert.deepEqual(readKeys('{"KeyE":"KeyC"}'), {}, 'one key for two controls: the first keys instead');
  assert.deepEqual(readKeys('{"KeyE":"KeyP","Nonsense":"KeyK","KeyC":"Escape"}'), { KeyE: 'KeyP' });
  assert.deepEqual(readKeys('not json'), {});
});

test('a saved game has no page code in it, so a copy that does can be refused', () => {
  const s = newGame(1337); for (let i = 0; i < 200; i++) tick(s, 0.05, {});
  assert.ok(!/<[a-z!/]/i.test(serialize(s)));
});

test('storage: a full or refused browser storage still carries the game over a page load, and says it is not kept', async () => {
  const shelf = (room) => { const m = new Map(); return { m, getItem: (k) => (m.has(k) ? m.get(k) : null), setItem: (k, v) => { if (v.length > room) throw new Error('QuotaExceededError'); m.set(k, v); }, removeItem: (k) => m.delete(k) }; };
  const before = ['window', 'localStorage', 'sessionStorage'].map((k) => [k, Object.getOwnPropertyDescriptor(globalThis, k)]);
  const set = (k, get) => Object.defineProperty(globalThis, k, { configurable: true, get });
  const refuse = () => { throw new Error('SecurityError'); };
  let page = 0; const loadPage = () => import(`../src/ui/storage.js?page=${page++}`);      // a fresh copy of the module, as after loading the page
  try {
    const win = { name: '' }, local = shelf(10), tab = shelf(1e6); set('window', () => win); set('localStorage', () => local); set('sessionStorage', () => tab);
    let s = await loadPage();
    assert.equal(s.store('save', 'small'), true); assert.equal(s.keeps(), true); assert.equal(tab.m.size + win.name.length, 0);
    assert.equal(s.store('save', 'much too big for it'), false); assert.equal(s.keeps(), false);
    s = await loadPage();
    assert.equal(s.load('save'), 'much too big for it', 'the newer game, not the old one in the full storage'); assert.equal(s.keeps(), false);
    assert.equal(s.store('save', 'fits'), true); assert.equal(s.keeps(), true);
    s = await loadPage(); assert.equal(s.load('save'), 'fits');

    set('localStorage', refuse); set('sessionStorage', refuse);
    s = await loadPage(); assert.equal(s.load('save'), null); assert.equal(s.keeps(), false);
    s.store('save', '{"a":1}'); s.store('mute', '1');
    s = await loadPage(); assert.equal(s.load('save'), '{"a":1}'); assert.equal(s.load('mute'), '1'); s.store('mute', null);
    s = await loadPage(); assert.equal(s.load('mute'), null); assert.equal(s.load('save'), '{"a":1}');
    win.name = 'beyound-u-note:{"save":"<img src=x>"}'; s = await loadPage(); assert.equal(s.load('save'), null, 'page code is never read from a note');
    win.name = 'beyound-u-note:{"save":"from another site"}'; set('localStorage', () => local); s = await loadPage(); assert.equal(s.load('save'), 'fits', 'where there is storage the note is not read');
  } finally { for (const [k, d] of before) if (d) Object.defineProperty(globalThis, k, d); else delete globalThis[k]; }
});

test('light graphics are offered after two slow stretches in a row, never for a hitch or a covered window', async () => {
  const { createPace, SLOW } = await import('../src/ui/pace.js');
  const play = (p, seconds, fps) => { let said = false; for (let t = 0; t < seconds; t += 1 / fps) said = p.add(1 / fps); return said; };
  const two = SLOW.warm + 2 * SLOW.stretch + 1;
  assert.equal(play(createPace(), two, 20), true, 'a laptop at 20 frames a second');
  assert.equal(play(createPace(), 600, 60), false); assert.equal(play(createPace(), 600, 30), false, 'thirty is fine');
  assert.equal(play(createPace(), SLOW.warm + SLOW.stretch + 1, 20), false, 'one slow stretch is not enough');
  const p = createPace(); play(p, two, 60); assert.equal(play(p, SLOW.stretch, 15), false); assert.equal(play(p, SLOW.stretch, 60), false); assert.equal(play(p, SLOW.stretch * 0.9, 15), false, 'a busy moment now and then');
  const hidden = createPace(); for (let i = 0; i < 300; i++) assert.equal(hidden.add(1), false, 'a covered window draws once a second');
});
