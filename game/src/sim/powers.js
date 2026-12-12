// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// The powers of the shards. Each warden's shard carries one, and it works only while you hold the shard's planet.
// Each power changes how you live (a passive) and gives you one thing to do (an ability on keys 5 to 8). Game rules only.
import { HUNTERS, DAY_LENGTH, chargeMax, hitStalker, targetable, pushOut } from './sim.js';
import { ownerOf } from './factions.js';

export const POWERS = {
  ember: { name: 'Heat', key: '5', color: '#ff8a3a', passive: 'Cold, lava and falling embers no longer hurt you.',
    ability: 'Fire wave', text: 'Everything near you burns and is thrown back.', cooldown: 40, radius: 9, damage: 35 },
  frost: { name: 'Water', key: '6', color: '#7fd8ff', passive: 'You thirst half as fast and heal twice as fast.',
    ability: 'Frost lock', text: 'Hunters, troopers and even a warden near you freeze for a few seconds.', cooldown: 50, radius: 13, time: 4 },
  verdant: { name: 'Life', key: '7', color: '#5ad17b', passive: 'Plants regrow twice as fast, and settlers come more often.',
    ability: 'Renewal', text: 'Heals you and every guard of yours nearby, and fills your air.', cooldown: 60, heal: 60, radius: 22 },
  ash: { name: 'Energy', key: '8', color: '#ffd166', passive: 'Your turrets hit half again as hard and your shields last longer.',
    ability: 'Overcharge', text: 'Your blaster fills at once and hits twice as hard for eight seconds.', cooldown: 60, time: 8 },
};
export const ORDER = ['ember', 'frost', 'verdant', 'ash'];

/** Do you hold the planet whose shard carries this power? */
export const hasPower = (s, kind) => !!s.planets && s.planets.some((pl) => pl.kind === kind && ownerOf(s, pl.id) === 'you');
export const powersHeld = (s) => ORDER.filter((k) => hasPower(s, k));

/** Use a power's ability, if you hold it and it has recharged. */
export function usePower(s, kind) {
  const p = s.player, P = POWERS[kind];
  p.powerCd = p.powerCd || {};
  if (!P || !hasPower(s, kind) || p.dead > 0 || p.driving || (p.powerCd[kind] || 0) > 0) return false;
  p.powerCd[kind] = P.cooldown;
  const near = (x, z, r) => Math.hypot(x - p.x, z - p.z) < r;
  const foes = (r) => [...s.predators.filter((c) => targetable(c) && near(c.x, c.z, r)), ...s.colonists.filter((c) => c.state !== 'down' && c.state !== 'away' && s.colonies[c.colony].status === 'enemy' && near(c.x, c.z, r))];
  if (kind === 'ember') {
    for (const c of foes(P.radius)) {
      if (HUNTERS[c.kind]) hitStalker(s, c, P.damage, true); else { c.hp -= P.damage; if (c.hp <= 0) Object.assign(c, { state: 'down', timer: 5, speed: 0 }); }
      if (c.state !== 'dead' && c.state !== 'down') { const a = Math.atan2(c.x - p.x, c.z - p.z); [c.x, c.z] = pushOut(s, c.x + Math.sin(a) * 3, c.z + Math.cos(a) * 3, 0.5, false); }
    }
    if (s.boss && s.boss.state !== 'dead' && !s.boss.under && near(s.boss.x, s.boss.z, P.radius + 3)) s.boss.hp -= P.damage;
  } else if (kind === 'frost') {
    for (const c of foes(P.radius)) { c.stagger = P.time; c.frozen = P.time; if (c.state === 'attack' && !c.bit) { c.state = 'chase'; c.cooldown = P.time; } c.fireCooldown = Math.max(c.fireCooldown || 0, P.time); }
    const b = s.boss;
    if (b && (b.state === 'fight' || b.state === 'attack') && near(b.x, b.z, P.radius + 4)) { b.frozen = P.time / 2; b.cd = Math.max(b.cd || 0, P.time / 2); }
  } else if (kind === 'verdant') {
    p.health = Math.min(100, p.health + P.heal); p.o2 = Math.min(100, p.o2 + 40);
    const pc = s.colonies.find((c) => c.player);
    for (const c of s.colonists) if (pc && c.colony === pc.id && c.state !== 'away' && near(c.x, c.z, P.radius)) { c.hp = Math.max(c.hp, c.guard ? 110 : 60); if (c.state === 'down') Object.assign(c, { state: 'idle', timer: 2 }); }
  } else if (kind === 'ash') {
    p.charge = chargeMax(s); p.overcharge = P.time;
  }
  s.events.push({ type: 'power', kind, x: p.x, z: p.z, radius: P.radius || 0 });
  return true;
}

/** Each tick: abilities recharge, a frozen warden thaws, an overcharge runs down. */
export function updatePowers(s, dt) {
  const p = s.player;
  if (p.powerCd) for (const k of Object.keys(p.powerCd)) p.powerCd[k] = Math.max(0, p.powerCd[k] - dt);
  p.overcharge = Math.max(0, (p.overcharge || 0) - dt);
  if (s.boss && s.boss.frozen) s.boss.frozen = Math.max(0, s.boss.frozen - dt);
  for (const c of s.predators) if (c.frozen) c.frozen = Math.max(0, c.frozen - dt);
  for (const c of s.colonists) if (c.frozen) { c.frozen = Math.max(0, c.frozen - dt); c.speed = 0; }
}
export { DAY_LENGTH };
