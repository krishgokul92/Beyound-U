// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// The guide: at any moment, the one thing the player most needs to know, how to deal with it, and where to go.
// Pure game logic (no drawing), so it can be tested.
import { envOf, lavaAt, POD } from './world.js';
import { ITEMS, HUNTERS, held, itemsFor, localName, nearestOf, openObjectives, goalText, sheltered, warmed, isNight, dayPhase, chargeMax } from './sim.js';
import { talkTarget, CAPTURE_TIME } from './society.js';
import { interactTarget, bossDef, atLeast } from './story.js';
import { sites, kindOf, SITE_TYPES } from './world.js';
import { craftCheck, isClass, CLASS_NAME } from './sim.js';
import { siteOpen } from './story.js';
import { todays, DAILY } from './events.js';
import { activeAttack, ownerOf, planetDefence, planetShielded, FACTIONS, SIEGE } from './factions.js';
import { DAY_LENGTH, temperature } from './sim.js';
import { heartOf } from './world.js';
import { onEarth, nextStage, stageProblem, stageLeft, costText, FREEZE, STAGES } from './earth.js';
import { hasPower, POWERS } from './powers.js';
import { routesTo } from './travel.js';
/** Game seconds as a clock: m:ss, or h:mm:ss for long waits. */
const clockOf = (t) => { t = Math.max(0, Math.round(t)); const h = Math.floor(t / 3600), m = Math.floor(t % 3600 / 60), sec = String(t % 60).padStart(2, '0'); return h ? `${h}:${String(m).padStart(2, '0')}:${sec}` : `${m}:${sec}`; };
export { clockOf };

const an = (name) => (/^[aeiou]/i.test(name) ? 'an ' : 'a ') + name;
const KEY = { air: '1', food: '2', water: '3', heal: '4' };
const VITAL = [['o2', 'air', 'Oxygen'], ['water', 'water', 'Water'], ['food', 'food', 'Food']];
const carried = (s, cls) => itemsFor(s, cls).find((k) => s.player.inventory[k] > 0 && ITEMS[k].restores);
const home = (s) => s.buildings.find((b) => b.type === 'shelter' && (b.doneAt || 0) <= s.clock);
/** Somewhere nothing can reach you: your shelter, or on the first world your pod until you have one. */
const toHome = (s) => { const h = home(s); return h ? { x: h.x, z: h.z, label: 'Your shelter' } : s.planet === 0 ? { x: POD.x, z: POD.z, label: 'Landing pod' } : null; };
/** What a recipe still needs, and where to get the first missing thing. null when nothing is missing. */
export function needFor(s, id) {
  const c = craftCheck(s, id);
  if (c.owned || !Object.keys(c.missing).length) return null;
  const parts = Object.entries(c.missing).map(([k, n]) => `${n} ${n > 1 ? plural(nameOf(k)) : nameOf(k)}`);
  const [key] = Object.keys(c.missing), p = s.player;
  let how, target = null;
  if (key === 'part') {
    const spots = sites(s.seed).filter((k) => (k.type === 'wreck' || k.type === 'outpost') && s.known.includes(k.id) && siteOpen(s, k)).sort((a, b) => Math.hypot(a.x - p.x, a.z - p.z) - Math.hypot(b.x - p.x, b.z - p.z));
    how = spots.length ? 'Rocket parts are in wrecks and outposts: search the one on your map (hold E).' : 'Rocket parts are in wrecks and outposts. Press Q to scan for them.';
    if (spots.length) target = { x: spots[0].x, z: spots[0].z, label: SITE_TYPES[spots[0].type].name };
  } else if (isClass(key) || (ITEMS[key] && ITEMS[key].kind === kindOf(s.seed))) {
    const cls = isClass(key) ? key : ITEMS[key].cls;
    target = nearestOf(s, cls);
    how = `${cls === 'ore' || cls === 'gem' ? 'Mine' : 'Collect'} ${localName(s, cls).toLowerCase()}: stand beside it and hold E.`;
  } else how = `${ITEMS[key].name} comes from another world: travel there, break open meteorites, or buy it from a trader's caravan.`;
  return { text: `Still needed: ${parts.join(', ')}. ${how}`, target };
}
const nameOf = (k) => (isClass(k) ? CLASS_NAME[k] : ITEMS[k].name.toLowerCase());
const plural = (n) => (/s$|ore$|ice$/.test(n) ? n : n.replace(/y$/, 'ie') + 's');
const RECIPE_FOR = { pickaxe: 'pickaxe', workbench: 'workbench', blaster: 'blaster', shelter: 'shelter', rover: 'rover', turret: 'turret', shield: 'shieldgen', rocket: 'rocket', jetpack: 'jetpack' };

/**
 * What to tell the player now. level: 'danger' (act now), 'warn' (soon), 'tip' (a better way), 'goal' (what to do next), 'intro'.
 * Returns { level, id, title, text, target: {x, z, label} | null }. id stays the same while the advice is about the same thing.
 */
/** Where home is: your shelter if you have one, otherwise the pod you landed in. */
export const homeTarget = (s) => toHome(s) || (s.planet === 0 ? { x: POD.x, z: POD.z, label: 'Landing pod' } : (() => { const r = s.buildings.find((b) => b.type === 'rocket'); return r ? { x: r.x, z: r.z, label: 'Your rocket' } : { x: 0, z: 0, label: 'Landing site' }; })());

export function advise(s, opts = {}) {
  const p = s.player, env = envOf(s.seed);
  if (p.dead > 0) return null;
  if (p.resting) return { level: 'tip', id: 'rest', title: 'Resting until dawn', text: 'Time runs fast while you sleep. Move to get up.', target: null };

  // ---- danger: something will kill you soon
  const st = s.story;
  if (st.step === 'crash') return { level: 'danger', id: 'crash', title: 'Impact!', text: 'Your pod has come down hard.', target: null };
  if (st.step === 'leak') return { level: 'danger', id: 'leak', title: `Your suit is leaking! Air ${Math.round(p.o2)}%`, text: 'Move with W A S D and drag the mouse to look. Run to your pod and hold E at its hatch to patch the suit.', target: { x: POD.x, z: POD.z, label: 'Pod' } };
  const b = s.boss;
  if (b && (b.state === 'fight' || b.state === 'attack' || b.state === 'roar')) {
    const def = bossDef(s), pct = Math.round(b.hp / def.hp * 100);
    return { level: 'danger', id: 'boss', title: `${def.name}${b.enraged ? ' (enraged)' : ''}: ${pct}%`, text: p.tools.blaster ? 'Step out of the red zones before they flash, then keep firing (F). Run far away to escape.' : 'You have no blaster: run! Sprint (Shift). It will not follow you far from the altar.', target: p.tools.blaster ? null : toHome(s) };
  }
  // ---- the planet itself is under attack, or you are taking it
  const atk = activeAttack(s), altarHere = heartOf(s.seed), heart = onEarth(s) ? 'Engine' : 'Altar', heartWord = onEarth(s) ? 'Engine' : 'altar';
  const critical = VITAL.some(([stat]) => p[stat] < 20);           // about to die of thirst, hunger or no air: that comes first, even in a fight
  if (atk && atk.target === s.planet && altarHere && !critical) {
    const name = FACTIONS[atk.by === 'you' ? atk.faction : atk.by].name, left = atk.arrivesAt - s.time, at = { x: altarHere.x, z: altarHere.z, label: heart };
    if (atk.by !== 'you') {
      if (atk.state === 'siege') return { level: 'danger', id: 'siege', title: `${name} are taking the ${heartWord}: ${Math.floor(atk.progress)} / ${SIEGE.hold} s`, text: `Get to the ${heartWord} and stand your ground: while you or your guards are near it they cannot take it. Drive them off (F).`, target: at };
      if (left < DAY_LENGTH * 0.3) return { level: 'danger', id: 'attack-here', title: `${name} land in ${clockOf(left)}`, text: `They will march on the ${heartWord}. Be there, with guards stationed beside it (V), turrets and walls round it${atk.final ? '. No shield holds this army back' : ', or your shield raised'}.`, target: at };
    } else if (s.time >= atk.arrivesAt) return { level: 'danger', id: 'assault', title: `Take the altar: ${Math.floor(atk.progress)} / ${SIEGE.hold} s`, text: `Clear ${name}'s troops from the altar and stand in the ring. It is yours after a minute with none of them near it.`, target: at };
  }
  if (lavaAt(s.seed, p.x, p.z) && !p.driving && !p.tools.heatboots && (p.y || 0) < 0.25) return { level: 'danger', id: 'lava', title: 'You are standing in lava!', text: 'Get out now: walk back the way you came, onto grey ground.', target: null };
  const hunter = s.predators.find((c) => c.state === 'chase' || c.state === 'attack' || c.state === 'spit' || c.state === 'emerge');
  if (hunter && Math.hypot(hunter.x - p.x, hunter.z - p.z) < 30) {
    const name = HUNTERS[hunter.kind].name, armed = p.tools.blaster && p.charge >= 1;
    const refuge = toHome(s), flare = p.inventory.flare > 0 ? 'Throw a flare (G): it will not come into the light. ' : '';
    const how = hunter.kind === 'spitter' ? 'Watch for the red ring and step out of it before the fire lands.' : armed ? 'Press F to fire your blaster; keep moving between shots.'
      : `${flare}Sprint away (hold Shift), or swing at it (F) just as it lunges.${refuge ? ` Your ${refuge.label === 'Landing pod' ? 'pod' : 'shelter'} keeps you safe.` : ''}`;
    return { level: 'danger', id: 'hunter', title: `A ${name.toLowerCase()} is attacking you`, text: armed && hunter.kind === 'spitter' ? how + ' Press F to shoot back.' : how, target: armed ? null : toHome(s) };
  }
  for (const [stat, cls, label] of VITAL) {
    if (p[stat] >= 25) continue;
    const item = carried(s, cls);
    if (item) return { level: 'danger', id: 'low-' + cls, title: `${label} is running out (${Math.round(p[stat])}%)`, text: `Press ${KEY[cls]} to use your ${ITEMS[item].name}.`, target: null };
    if (cls === 'air' && home(s)) return { level: 'danger', id: 'low-air', title: `Oxygen is running out (${Math.round(p.o2)}%)`, text: 'Get to your shelter: its air refills you. Or harvest any glowing air plant on the way.', target: toHome(s) };
    return { level: 'danger', id: 'low-' + cls, title: `${label} is running out (${Math.round(p[stat])}%)`, text: `Find ${an(localName(s, cls))} and hold E beside it, then press ${KEY[cls]} to use it.`, target: nearestOf(s, cls) };
  }
  if (p.health < 30) {
    const kit = carried(s, 'heal');
    return { level: 'danger', id: 'low-health', title: `Health is low (${Math.round(p.health)}%)`,
      text: kit ? `Press 4 to use your ${ITEMS[kit].name}.` : home(s) ? 'Rest in your shelter to heal fast, and keep air, water and food above a third.' : 'Keep air, water and food above a third and you heal slowly. A Medkit (C) heals at once.', target: kit ? null : toHome(s) };
  }
  if (s.weather.storm && env.hazard === 'blizzard' && !sheltered(s) && !p.tools.thermal && !warmed(s) && !p.driving) {
    const herd = s.creatures.reduce((b, c) => (!b || Math.hypot(c.x - p.x, c.z - p.z) < Math.hypot(b.x - p.x, b.z - p.z) ? c : b), null);
    return { level: 'danger', id: 'blizzard', title: 'Blizzard: you are freezing', text: 'Get into a shelter or your rover, or stand right among the woolbacks: their warmth protects you.', target: toHome(s) || (herd && { x: herd.x, z: herd.z, label: 'Woolbacks' }) };
  }
  if (s.weather.storm && env.hazard === 'lava') return { level: 'warn', id: 'eruption', title: 'Eruption: embers are falling', text: 'Keep moving and step out of any red ring on the ground. A shelter keeps you safe.', target: toHome(s) };
  if (onEarth(s) && temperature(s) < FREEZE.below && !sheltered(s) && !p.driving && !p.tools.thermal && !hasPower(s, 'ember'))
    return { level: 'danger', id: 'freezing', title: 'Earth\'s night is killing cold', text: 'Get into a shelter or your rover, or wear a thermal suit. The Engine\'s Warmth stage ends these nights for good.', target: toHome(s) };
  if (s.weather.storm && env.hazard === 'dust' && !sheltered(s) && !p.driving) return { level: 'warn', id: 'dust', title: 'Dust storm: your filters clog', text: 'Air runs out twice as fast out here. Carry air cells, or wait it out in a shelter or the rover.', target: toHome(s) };
  if (s.weather.storm && env.hazard === 'spores' && !sheltered(s)) return { level: 'warn', id: 'spores', title: 'Night spores: your air runs out fast', text: 'Carry spare air plants, or wait for dawn in your shelter.', target: toHome(s) };

  const attack = s.raids.find((r) => r.to === 'player');
  if (attack) return { level: 'danger', id: 'raid', title: `${s.colonies[attack.from].raider ? 'Raiders are' : s.colonies[attack.from].name + ' is'} attacking your shelter`, text: 'Get back and drive them off (F), or they take part of your storage.', target: toHome(s) };
  const taking = s.colonies.find((c) => c.capture > 0);
  if (taking) return { level: 'warn', id: 'capture', title: `Taking ${taking.name}: ${Math.ceil(CAPTURE_TIME - taking.capture)} s`, text: 'Hold their land with nobody of theirs left standing and they surrender.', target: { x: taking.x, z: taking.z, label: taking.name } };

  // ---- warnings: fix this soon
  for (const [stat, cls, label] of VITAL) {
    if (p[stat] >= 45) continue;
    const item = carried(s, cls);
    return { level: 'warn', id: 'mid-' + cls, title: `${label} ${Math.round(p[stat])}%`,
      text: item ? `Press ${KEY[cls]} to use your ${ITEMS[item].name}.` : `Collect ${an(localName(s, cls))} (hold E beside it) before it runs low.`, target: item ? null : nearestOf(s, cls) };
  }
  if (atk && atk.by !== 'you') {                                       // an attack is coming: how long, and how your defence there compares
    const name = FACTIONS[atk.by].name, left = atk.arrivesAt - s.time, here = atk.target === s.planet;
    if (here || left < DAY_LENGTH * 0.5) {
      const def = planetDefence(s, atk.target), shield = planetShielded(s, atk.target);
      return { level: 'warn', id: 'attack', title: `${name} attack ${s.planets[atk.target].name} in ${clockOf(left)}`,
        text: shield && !atk.final ? 'Your shield there is up: they will be turned away.' : here ? `Your standing defence by the ${heartWord}: ${def} against their ${atk.strength}. Build turrets and walls by it, station guards there (V), or be there yourself.` : `Your standing defence there: ${def} against their ${atk.strength}. Go there, or raise its shield, before they land.`,
        target: here && altarHere ? { x: altarHere.x, z: altarHere.z, label: heart } : null };
    }
  }
  const phase = dayPhase(s);
  if (phase > 0.7 && phase < 0.77 && !home(s) && env.hunter.kind === 'stalker')
    return { level: 'warn', id: 'dusk', title: 'Night is coming', text: 'Stalkers roam further after dark and see you from twice as far. Stay in the open where you can see them coming.', target: null };
  if (p.tools.blaster && p.charge < 1 && s.predators.some((c) => c.state === 'chase')) return { level: 'warn', id: 'charge', title: 'Your blaster is empty', text: `It refills by itself (${chargeMax(s)} shots). Get some distance first.`, target: null };

  // ---- asked to go home (B)
  if (opts.home) return { level: 'home', id: 'home', title: 'Back to base', text: 'Follow the arrow and the light. Press B again to stop.', target: homeTarget(s) };

  // ---- something you asked to find (its slot in the hotbar), then a marker you set yourself on the map, before the standing goals
  const sk = s.seek && s.seek.planet === s.planet && st.night1 !== 'active' ? nearestOf(s, s.seek.cls) : null;
  if (sk) return { level: 'goal', id: 'seek', title: `Nearest ${sk.label}`, text: `Hold E beside it to ${['gem', 'ore'].includes(s.seek.cls) ? 'mine' : 'harvest'} it. Choose its slot again to stop.`, target: sk };
  const w = s.waypoint;
  if (w && w.planet === s.planet && st.night1 !== 'active') return { level: 'goal', id: 'waypoint', title: 'Your marker', text: 'You set this on the map (M). Walk there, or click it on the map to take it away.', target: { x: w.x, z: w.z, label: 'Marker' } };
  // ---- the opening and the Silent Signal
  const work = interactTarget(s);
  if (work) return { level: 'tip', id: 'work-' + work.key, title: work.label, text: 'Hold E.', target: null };
  // ---- your backpack, and today's event: both wait for you only so long
  const pack = s.packs.slice().sort((a, b) => Math.hypot(a.x - p.x, a.z - p.z) - Math.hypot(b.x - p.x, b.z - p.z))[0];
  if (pack && st.step !== 'leak' && st.night1 !== 'active') return { level: 'goal', id: 'pack', title: `Your backpack (${Object.values(pack.items).reduce((a, b) => a + b, 0)} things)`, text: 'Everything you carried is in it, where you fell. Hold E beside it to take it all back.', target: { x: pack.x, z: pack.z, label: 'Backpack' } };
  const today = todays(s);
  if (today && st.night1 !== 'active' && Math.hypot(today.x - p.x, today.z - p.z) < 320 && !(today.kind === 'caravan' && s.daily.traded)) {
    const left = Math.max(0, today.until - s.time), mins = `${Math.floor(left / 60)}:${String(Math.floor(left % 60)).padStart(2, '0')}`, D = DAILY[today.kind];
    const text = today.kind === 'meteor' ? 'Break them open (hold E) for ore, gems and rare minerals before they cool and crumble.' : today.kind === 'wreck' ? 'Search it (hold E) before the fire takes the rest: fuel, salvage, and maybe a log.'
      : today.kind === 'stranded' ? `${today.name}'s air is running out. Reach them and hold E to help.` : 'Halden brought goods from the other worlds. Stand by him and press T.';
    return { level: 'goal', id: 'daily-' + today.kind, title: `${today.kind === 'stranded' ? `Distress call: ${today.name}` : D.name} · ${mins} left`, text, target: { x: today.x, z: today.z, label: today.kind === 'stranded' ? today.name : D.name } };
  }
  if (st.step === 'beacon') {
    const ore = held(s, 'ore'), gem = held(s, 'gem'), ready = ore >= 2 && gem >= 1;
    return { level: 'goal', id: 'beacon', title: `Repair the pod's radio (ore ${Math.min(ore, 2)}/2, gem ${Math.min(gem, 1)}/1)`,
      text: ready ? 'Take them to the pod and hold E at the hatch.' : `Mine ${ore < 2 ? 'ore' : 'a gem'}: stand beside it and hold E.`, target: ready ? { x: POD.x, z: POD.z, label: 'Pod' } : nearestOf(s, ore < 2 ? 'ore' : 'gem') };
  }
  if (st.night1 === 'active' && !home(s)) {
    const pct = Math.round(st.light * 100);
    return st.light > 0 ? { level: st.light < 0.3 ? 'danger' : 'warn', id: 'night1', title: `First night: keep the floodlight on (${pct}%)`, text: 'Stalkers will not cross the light. Hold E at the pod to crank it when it dims. Once it is bright you can rest in the pod until dawn.', target: { x: POD.x, z: POD.z, label: 'Pod' } }
      : { level: 'danger', id: 'night1', title: 'The floodlight is out!', text: 'The stalkers are coming in. Hold E at the pod to crank the light back on, or throw a flare (G).', target: { x: POD.x, z: POD.z, label: 'Pod' } };
  }
  const holder = ownerOf(s);
  if (typeof holder === 'number' && !(atk && atk.by === 'you' && atk.target === s.planet)) return { level: 'goal', id: 'held', title: `${FACTIONS[holder].name} hold this world`, text: onEarth(s) ? 'They took the Engine. To take Earth back, declare an assault from the star map (J).' : 'They beat its warden and keep its shard at the altar. To take it back, declare an assault from the star map (J).', target: null };
  if (atk && atk.by === 'you' && atk.target === s.planet && s.time < atk.arrivesAt) return { level: 'goal', id: 'assault-wait', title: `Your assault opens in ${clockOf(atk.arrivesAt - s.time)}`, text: `${FACTIONS[atk.faction].name} have been warned and are reinforcing the ${heartWord}. Get ready: medkits, a full blaster, guards to follow you.`, target: altarHere ? { x: altarHere.x, z: altarHere.z, label: heart } : null };
  if (st.step === 'signal' || (st.step === 'prepare' && p.tools.blaster)) {
    const altar = sites(s.seed).find((k) => k.type === 'altar'), here = kindOf(s.seed), have = st.fragments.includes(here);
    if (!have && b && b.state === 'dead') return { level: 'goal', id: 'shard', title: 'Take the signal shard', text: 'The warden is down. Walk into the altar ring and hold E.', target: { x: altar.x, z: altar.z, label: 'Altar' } };
    if (!have) return { level: 'goal', id: 'signal', title: `Follow the signal (${st.fragments.length} / 4 shards)`, text: `An alien altar holds a shard. Its warden, the ${bossDef(s).name}, wakes when you come close. Bring air, water and a full blaster.`, target: { x: altar.x, z: altar.z, label: 'Signal' } };
    if (st.fragments.length < 4 && !opts.home) {
      const rocket = s.buildings.find((k) => k.type === 'rocket');
      if (rocket) return { level: 'goal', id: 'next', title: `Next shard: another planet (${st.fragments.length} / 4)`, text: 'Make fuel cells, carry food, then stand at your rocket and press T.', target: { x: rocket.x, z: rocket.z, label: 'Rocket' } };
    }
  }
  if (st.step === 'assemble') {
    if (s.planet === 0) return { level: 'goal', id: 'assemble', title: 'All four shards: go home to your pod', text: 'Hold E at the pod to join the shards into the Earth Engine.', target: { x: POD.x, z: POD.z, label: 'Pod' } };
    return { level: 'goal', id: 'assemble', title: 'All four shards: fly home', text: `Your pod is on ${s.planets[0].name}. Stand at your rocket and press T.`, target: null };
  }

  // ---- Earth: take the Engine there, bring it back to life, hold it
  const earth = earthGoal(s, p);
  if (earth) return earth;

  // ---- the first steps
  if (s.stats.distance < 6 && s.played < 120 && !st.opening)
    return { level: 'intro', id: 'move', title: `Welcome to ${s.planets[s.planet].name}`, text: 'Move with W A S D (or the left stick). Drag with the mouse to look around. H shows all controls.', target: null };

  // ---- what to do next
  const who = talkTarget(s);
  if (who && who.kind === 'settler') return { level: 'tip', id: 'settler', title: `${who.name} wants a home`, text: 'Press T to talk, and invite them if you have a shelter with room.', target: null };
  const goal = openObjectives(s)[0];
  if (!goal) return { level: 'goal', id: 'free', title: 'Your planet, your rules', text: 'Explore, grow your colony, trade or fight. H shows all controls.', target: null };
  const value = Math.min(goal.goal, goal.value(s)), need = RECIPE_FOR[goal.id] && needFor(s, RECIPE_FOR[goal.id]);
  return { level: 'goal', id: 'goal-' + goal.id, title: goalText(s, goal) + (goal.goal > 1 ? ` (${value.toLocaleString()} / ${goal.goal.toLocaleString()})` : ''),
    text: need ? need.text : goal.hint ? goal.hint(s) : '', target: need ? need.target : goal.where ? goal.where(s) : null };
}

/** What to do about Earth, once the Engine is built: fly it there, run its stages, hold the plaza, rule. */
function earthGoal(s, p) {
  const e = s.earth;
  if (!e || s.story.ending !== 'engine') return null;
  if (!onEarth(s)) {
    if (e.ruled || e.alive) return null;
    const rocket = s.buildings.find((k) => k.type === 'rocket'), route = routesTo(s, 4)[0], fuel = p.inventory.fuel, food = held(s, 'food');
    const short = fuel < route.fuel ? `${route.fuel - fuel} more fuel cells (C)` : food < route.food ? `${route.food - food} more food` : '';
    return { level: 'goal', id: 'earth-go', title: e.landed ? 'Back to Earth' : 'Take the Engine to Earth',
      text: `Open the star map (J), pick Sol, and fly the crossing from your rocket: ${route.jumps} long jumps, ${route.fuel} fuel cells, ${route.food} food.${short ? ` You still need ${short}.` : ''}`,
      target: rocket ? { x: rocket.x, z: rocket.z, label: 'Rocket' } : null };
  }
  const plaza = heartOf(s.seed), at = plaza && { x: plaza.x, z: plaza.z, label: 'Engine' };
  if (e.siege) {
    const next = s.attacks.filter((a) => a.final && a.state === 'enroute').sort((a, b) => a.arrivesAt - b.arrivesAt)[0];
    if (next) return { level: 'warn', id: 'final', title: `The final siege: ${FACTIONS[next.by].name} land in ${clockOf(next.arrivesAt - s.time)}`, text: 'Every faction is coming for Earth. Ring the Engine with turrets and walls, station your guards there (V), and be there when they land. No shield holds the final siege back.', target: at };
    return null;
  }
  if (e.ruled) return null;
  const st = nextStage(s);
  if (!st) return null;
  if (e.work) return { level: 'goal', id: 'earth-work', title: `The Engine is working: ${STAGES[e.work.stage].name} · ${clockOf(stageLeft(s))}`, text: 'It carries on while you explore, and while you are away. Meanwhile gather what the next stage needs, and search the wrecks for the records of the people who left.', target: null };
  const why = stageProblem(s), n = e.stage + 1;
  if (!why) return { level: 'goal', id: 'earth-stage', title: `Wake the Engine: ${st.name} (stage ${n} of 4)`, text: `Walk to the Engine in the old plaza and hold E. ${st.text}`, target: at };
  if (!hasPower(s, st.power)) return { level: 'goal', id: 'earth-power', title: `${st.name} needs the power of ${POWERS[st.power].name}`, text: `${why}. A faction holds that world now: take it back with an assault from the star map (J).`, target: null };
  const missing = Object.entries(st.cost).filter(([k, c]) => held(s, k, true) < c), [key] = missing[0] || [];
  if (!key) return null;
  const local = ITEMS[key].kind === 'earth', from = s.planets.find((k) => k.kind === ITEMS[key].kind);
  return { level: 'goal', id: 'earth-cost', title: `${st.name} (stage ${n} of 4): ${costText(Object.fromEntries(missing.map(([k, c]) => [k, c - held(s, k, true)])))} still needed`,
    text: local ? `Stage ${n} needs ${costText(st.cost)}. ${ITEMS[key].cls === 'ore' ? 'Mine' : 'Collect'} ${ITEMS[key].name.toLowerCase()} here: hold E beside it.` : `Stage ${n} needs ${costText(st.cost)}. ${ITEMS[key].name} comes from ${from ? from.name : 'another world'}: bring it in your pack.`,
    target: local ? nearestOf(s, ITEMS[key].cls) : at };
}

/** Every control, for the help screen. */
export const CONTROLS = [
  ['W A S D', 'Move'], ['Shift', 'Sprint (uses stamina)'], ['X', 'Walk on hands-free · press it again, or walk forward or back, to stop'], ['Right-click an item', 'Find the nearest: the guide leads you there (gems, ore and empty slots: a plain click)'], ['Drag mouse', 'Look around · wheel zooms'], ['E', 'Harvest or mine (hold) · place a building · call the rover home at its bay · wake the Engine on Earth'],
  ['1 2 3 4', 'Use air, food, water, healing'], ['C', 'Craft and build · shelter storage'], ['F', 'Fire the blaster, or swing your pickaxe'], ['T', 'Talk, trade, star map at your rocket'], ['G', 'Throw a flare: hunters keep out of its light'], ['J', 'Star map: the galaxy, your worlds, the routes and wormholes between them'], ['5 6 7 8', 'Powers of the worlds you hold: fire wave, frost lock, renewal, overcharge'], ['Q', 'Scan for places and new creatures'], ['Space', 'Jump · fly with a jetpack'],
  ['R', 'Get in or out of the rover'], ['V', 'Colony view · drag a box to pick guards, click to send them, right-drag to turn'], ['M', 'Map · click it to set a marker the guide leads you to'], ['N', 'Sound on or off'], ['H', 'This help'], ['Esc', 'Close or cancel'],
];
export { isNight };
