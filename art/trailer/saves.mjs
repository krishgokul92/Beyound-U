// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// The saved games the trailer's shots start from, made with the game's own rules: node art/trailer/saves.mjs <folder>
import fs from 'node:fs';
import path from 'node:path';
const out = path.join(process.argv[2], 'saves'); fs.mkdirSync(out, { recursive: true });
const sim = (n) => import(`../../game/src/sim/${n}.js`);
const { newGame, serialize, travel, travelProblem, tick } = await sim('sim'), { claim } = await sim('factions'), so = await sim('society');
const base = (opening = false) => newGame(1337, { opening }); const put = (n, s) => { s.events.length = 0; s.savedAt = Date.now(); fs.writeFileSync(path.join(out, n + '.json'), serialize(s)); console.log(n, s.planet, s.planets[s.planet].name, serialize(s).length); };
const gear = (s) => { Object.assign(s.player.tools, { pickaxe: true, blaster: true }); s.player.charge = 10; s.story.step = 'prepare'; s.story.night1 = 'done'; s.weather.t = s.time + 9e5; };
const go = (to, earth) => { const s = base(); gear(s); if (earth) { s.story.fragments = ['ember', 'frost', 'verdant', 'ash']; for (const pl of s.planets.slice(0, 4)) claim(s, pl.id); s.story.ending = 'engine'; s.story.step = 'done'; s.player.tools.jetpack = true; }
  if (to) { s.buildings.push({ id: 90, type: 'rocket', x: s.player.x + 3, z: s.player.z, rot: 0, doneAt: 0 }); s.player.inventory.fuel = 90; s.player.inventory.food = 90; const ok = travel(s, to, earth ? 'crossing' : 'jump'); if (!ok) throw Error(travelProblem(s, to, 'jump')); delete s.justLanded; s.weather.storm = false; s.weather.t = s.time + 9e5; } return s; };
const wake = base(true); wake.played = 1; put('wake', wake);
put('nerith', go(0)); put('calder', go(1)); put('ysolde', go(2)); put('vohl', go(3)); const e = go(4, true); e.earth.landed = true; put('earth', e);
const c = go(0), X = -56, Z = 26; let id = 100; c.rover = { x: X + 5, z: Z + 13, yaw: 0.7, battery: 90, speed: 0, doneAt: 0 };
for (const [type, x, z, rot] of [['shelter',0,0,0],['workbench',7,4,0.4],['solar',-8,3,0.3],['o2gen',-7,-6,0],['storagetank',8,-5,0],['shieldgen',0,-10,0],['landingpad',14,12,0],['roverbay',-15,9,0.5],['rocket',19,-6,0],['turret',-14,-8,0],['turret',14,-15,0],...[-3,-2,-1,0,1,2,3].map((i) => ['wall', i * 4, -19, 0])]) c.buildings.push({ id: id++, type, x: X + x, z: Z + z, rot, doneAt: 0 });
for (const [k, n] of Object.entries({ oxy: 12, food: 18, water: 14, crystal: 60, stone: 90, part: 3, fuel: 9, medkit: 4, flare: 6 })) if (k in c.storage) c.storage[k] = n;
for (let i = 0; i < 3; i++) so.trainGuard(c); c.clock += 3000; const mine = c.colonies.find((k) => k.player); c.colonists.filter((k) => !c.colonies[k.colony].raider && !k.guard).slice(0, 2).forEach((k, i) => { k.colony = mine.id; k.x = X + [5, -5][i]; k.z = Z + [8, 7][i]; });
c.player.x = X + 2; c.player.z = Z + 11; c.player.inventory.fuel = 60; c.player.inventory.food = 40; for (let i = 0; i < 30; i++) tick(c, 0.05, {}); put('colony', c);
