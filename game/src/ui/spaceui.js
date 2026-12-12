// Beyound-U · © 2026 Gokulan Krishnamoorthy · Apache-2.0 · keep this line, NOTICE and the in-game credit (see LICENSE and NOTICE).
// The screens over space: the star map's card (what is picked, the routes there and what each needs) and the flight's
// overlay. The 3D is in render/starmap.js and render/flight.js; this file is the words and buttons round it.
import { createStarmap, starById, earthState } from '../render/starmap.js';
import { createFlight } from '../render/flight.js';
import { PALETTES } from '../render/palette.js';
import { KINDS, EARTH, vaelOf } from '../sim/world.js';
import { STAGES } from '../sim/earth.js';
import { BOSSES } from '../sim/story.js';
import { FACTIONS, ownerOf, planetDefence, planetShielded, declareAssault } from '../sim/factions.js';
import { routesTo, wormholes, wormholeState, flown } from '../sim/travel.js';
import { travelProblem, held, DAY_LENGTH } from '../sim/sim.js';
import { POWERS } from '../sim/powers.js';

const span = (t) => { t = Math.max(0, t); const d = Math.floor(t / DAY_LENGTH), h = Math.floor((t % DAY_LENGTH) / DAY_LENGTH * 24); return d ? `${d} d ${h} h` : h ? `${h} h` : `${Math.max(1, Math.round((t % DAY_LENGTH) / DAY_LENGTH * 1440))} min`; };
const days = (d) => (d < 1 ? `${Math.round(d * 24)} hours` : `${d} day${d > 1 ? 's' : ''}`);

export function createSpaceUi(root, { low = false, materials = null, sound = () => {}, openFaction = () => {}, onFly = () => {} } = {}) {
  const el = document.createElement('div');
  el.className = 'space';
  el.innerHTML = `<canvas></canvas><div class="smlabels"></div><div class="smveil"></div>
    <div class="smui"><nav class="crumbs"></nav><button class="x" title="Close (Esc)">×</button><div class="card"></div><div class="smhint">Drag to turn · scroll or pinch to zoom · click a star or a world</div></div>
    <div class="flightui"></div>`;
  root.appendChild(el);
  const card = el.querySelector('.card'), crumbs = el.querySelector('.crumbs');
  let map = null, state = null, open = false, key = '', armed = null;
  const fly = createFlight(el, { low, materials, sound });

  function openMap(s) {
    state = s;
    if (!map) { map = createStarmap(el, { low }); map.onChange(() => { key = ''; armed = null; }); }
    el.classList.add('on', 'map'); open = true; key = '';
    if (s.planet === EARTH || (s.story.ending === 'engine' && s.earth && !s.earth.landed)) map.open(s, 'galaxy', 'sol');   // on Earth, or on the way there: open on Sol
    else map.open(s, 'system');
  }
  function closeMap() { if (!open) return false; open = false; el.classList.remove('on', 'map'); map?.clear(); return true; }

  el.querySelector('.x').addEventListener('pointerdown', closeMap);
  el.querySelector('.smui').addEventListener('pointerdown', (e) => {
    const b = e.target.closest('[data-focus],[data-fly],[data-assault],[data-talkf]'); if (!b || b.disabled) return;
    e.stopPropagation();
    if (b.dataset.focus) { const [level, id] = b.dataset.focus.split(':'); map.focus(level, level === 'planet' ? Number(id) : id || null); }
    else if (b.dataset.fly) { closeMap(); onFly(Number(b.dataset.fly), b.dataset.route); }
    else if (b.dataset.assault) { const id = Number(b.dataset.assault); if (armed === id) { declareAssault(state, id); armed = null; } else armed = id; key = ''; }
    else if (b.dataset.talkf) { closeMap(); openFaction(Number(b.dataset.talkf)); }
  });

  const row = (icon, label, have, need) => `<div class="need ${have >= need ? 'have' : 'short'}"><img src="./icons/${icon}.png" alt=""><span>${label}</span><b>${have} / ${need}</b></div>`;
  const ownerLine = (s, id) => {
    const own = ownerOf(s, id);
    if (own === 'you') return `<div class="need have"><img src="./icons/shield.png" alt=""><span>Yours: the power of ${POWERS[s.planets[id].kind].name}</span><b>defence ${planetDefence(s, id)}${planetShielded(s, id) ? ' · shield up' : ''}</b></div>`;
    if (typeof own === 'number') return `<div class="need short"><img src="./icons/war.png" alt=""><span>Held by <b style="color:${FACTIONS[own].color}">${FACTIONS[own].name}</b></span><b>strength ${Math.round(s.factions[own].strength)}</b></div>`;
    return `<div class="need"><img src="./icons/war.png" alt=""><span>${BOSSES[s.planets[id].kind].name}</span><b>${s.story.fragments.includes(s.planets[id].kind) ? 'shard taken' : 'unclaimed: shard waiting'}</b></div>`;
  };

  /** The crossing between the stars, as a route on a card: what it is, what it needs, and the button to fly it. */
  function routeCard(s, to, r) {
    const why = travelProblem(s, to, 'crossing'), skip = flown(s, s.planet, to, 'crossing'), name = s.planets[to].name;
    return `<div class="route crossing"><header><b>The crossing · ${r.jumps} long jumps</b><em>${days(r.days)}</em></header>
      <small>Between the stars, past the core, with the Earth Engine aboard. Dense jump fields: steer well.${skip ? ' You have flown this: you can skip the flight.' : ''}</small>
      ${row('fuel', 'Fuel cells', s.player.inventory.fuel, r.fuel)}${row('food', 'Food', held(s, 'food'), r.food)}
      <button class="go" data-fly="${to}" data-route="crossing" ${why ? 'disabled' : ''}>${why || `Fly the crossing to ${name}`}</button></div>`;
  }
  /** Sol, and Earth beside it: how it is doing, and the way there (or, from Earth, the way back). */
  function solCard(s) {
    const e = s.earth, own = ownerOf(s, EARTH), here = s.planet === EARTH;
    let html = `<h4>Sol <span>· Earth${here ? ' · you are here' : ''}</span></h4><small>${!e || !e.landed ? 'Earth\'s star. Earth is dying: thin air, dry seas, nothing growing. Only the Earth Engine can make the crossing from Vael and bring it back.' : e.ruled ? 'Earth breathes again, and it is yours to hold.' : 'Home, coming back one stage at a time.'}</small>`;
    if (e && e.landed) html += `<div class="need ${e.alive ? 'have' : ''}"><img src="./icons/temperature.png" alt=""><span>Earth</span><b>${earthState(s)}</b></div>`
      + STAGES.map((st, i) => `<div class="need ${e.stage > i ? 'have' : 'short'}"><img src="./icons/${['temperature', 'water', 'food', 'energy'][i]}.png" alt=""><span>${st.name}</span><b>${e.stage > i ? 'done' : e.work && e.work.stage === i ? 'working' : 'waiting'}</b></div>`).join('');
    if (typeof own === 'number') html += `<div class="need short"><img src="./icons/war.png" alt=""><span>Held by <b style="color:${FACTIONS[own].color}">${FACTIONS[own].name}</b></span><b>strength ${Math.round(s.factions[own].strength)}</b></div>`;
    for (const a of s.attacks.filter((x) => x.state !== 'done' && x.target === EARTH)) { const fid = a.by === 'you' ? a.faction : a.by; html += `<div class="need short"><img src="./icons/war.png" alt=""><span>${a.by === 'you' ? 'Your assault' : `<b style="color:${FACTIONS[fid].color}">${FACTIONS[fid].name}</b>`}</span><b>${s.time < a.arrivesAt ? (a.by === 'you' ? 'opens in ' : 'land in ') + span(a.arrivesAt - s.time) : 'now'}</b></div>`; }
    if (here) return html + '<small>To fly back, open the Vael system and pick a world.</small><button class="go" data-focus="system">The Vael system</button>';
    if (s.story.ending !== 'engine') return html + `<div class="need short"><img src="./icons/rocket.png" alt=""><span>The way to Earth</span><b>needs the Earth Engine</b></div><small>Take all four shards and join them into the Earth Engine at your pod.</small>`;
    html += routeCard(s, EARTH, routesTo(s, EARTH)[0]);
    if (typeof own === 'number') { const assault = s.attacks.find((k) => k.by === 'you' && k.target === EARTH && k.state !== 'done'); html += `<div class="acts"><button data-talkf="${own}">Talk to ${FACTIONS[own].name}</button>${assault ? `<span class="note">Your assault ${s.time < assault.arrivesAt ? `opens in ${span(assault.arrivesAt - s.time)}` : 'is open'}</span>` : `<button class="assault${armed === EARTH ? ' armed' : ''}" data-assault="${EARTH}">${armed === EARTH ? `Confirm: go to war with ${FACTIONS[own].name}` : 'Declare an assault on Earth'}</button>`}</div>`; }
    return html;
  }

  function draw(s) {
    const sel = map.sel, here = s.planets[s.planet];
    const k = JSON.stringify([sel.level, sel.star, sel.planet, armed, s.control, s.attacks.map((a) => [a.id, a.state]), s.player.inventory.fuel, held(s, 'food'), Math.floor(s.time / 60), Math.floor(s.clock / 5), s.earth]);
    if (k === key) return;
    key = k;
    const sys = 'Vael';
    crumbs.innerHTML = `<button data-focus="galaxy" class="${sel.level === 'galaxy' ? 'on' : ''}">Galaxy</button>` + (sel.level !== 'galaxy' || sel.star === 'home' ? `<i>›</i><button data-focus="system" class="${sel.level === 'system' ? 'on' : ''}">${sys}</button>` : sel.star ? `<i>›</i><button class="on">${starById(sel.star).name}</button>` : '')
      + (sel.level === 'planet' ? `<i>›</i><button class="on">${s.planets[sel.planet].name}</button>` : '');
    let html = '';
    if (sel.level === 'galaxy') {
      const st = starById(sel.star);
      if (!st || sel.star === null) html = `<h4>The galaxy</h4><small>Your worlds are at Vael. Earth is at Sol, across the core: the Halcyon's course is marked.</small>`;
      else if (st.id === 'home') html = `<h4>Vael</h4><small>A small yellow star and four worlds round it, each with an altar and a warden. Where the Halcyon came, and where you landed.</small><button class="go" data-focus="system">Enter the Vael system</button>`;
      else if (st.id === 'sol') html = solCard(s);
      else html = `<h4>${st.name} <span>· uncharted</span></h4><small>No one from the Halcyon came this way. Too far for your rocket.</small>`;
    } else if (sel.level === 'system') {
      html = `<h4>The Vael system</h4><small>Four worlds. Each warden's shard is control of its world and one of the four powers.</small><div class="worlds">${vaelOf(s.planets).map((pl) => { const own = ownerOf(s, pl.id), color = own === 'you' ? '#3bf3fa' : typeof own === 'number' ? FACTIONS[own].color : 'var(--dim)';
        return `<button data-focus="planet:${pl.id}"><i style="background:${PALETTES[pl.kind].ground}"></i><b>${pl.name}</b><em style="color:${color}">${pl.id === s.planet ? 'you are here · ' : ''}${own === 'you' ? 'yours' : typeof own === 'number' ? FACTIONS[own].name : 'unclaimed'}</em></button>`; }).join('')}</div>`;
      for (const w of wormholes(s.planets)) { const st = wormholeState(s, w); html += `<div class="need"><img src="./icons/rocket.png" alt=""><span>Wormhole ${s.planets[w.a].name} – ${s.planets[w.b].name}</span><b>${st.open ? `open · closes in ${span(st.change)}` : `closed · opens in ${span(st.change)}`}</b></div>`; }
      for (const a of s.attacks.filter((x) => x.state !== 'done')) { const fid = a.by === 'you' ? a.faction : a.by; html += `<div class="need short"><img src="./icons/war.png" alt=""><span>${a.by === 'you' ? 'Your assault on' : `<b style="color:${FACTIONS[fid].color}">${FACTIONS[fid].name}</b> attack`} ${s.planets[a.target].name}</span><b>${s.time < a.arrivesAt ? (a.by === 'you' ? 'opens in ' : 'lands in ') + span(a.arrivesAt - s.time) : 'now'}</b></div>`; }
    } else {
      const pl = s.planets[sel.planet], own = ownerOf(s, pl.id);
      html = `<h4>${pl.id === s.planet ? `${pl.name} <span>· you are here</span>` : `${here.name} <span>→</span> ${pl.name}`}</h4><small>${KINDS[pl.kind].label}${(s.stats.seen || [0]).includes(pl.id) ? ' · visited' : ''}. ${KINDS[pl.kind].text}</small>${ownerLine(s, pl.id)}`;
      if (pl.id !== s.planet) {
        for (const r of routesTo(s, pl.id)) {
          const why = travelProblem(s, pl.id, r.kind), skip = flown(s, s.planet, pl.id, r.kind);
          html += r.kind === 'crossing' ? routeCard(s, pl.id, r) : `<div class="route ${r.kind}"><header><b>${r.kind === 'jump' ? `Jump route · ${r.jumps} jump${r.jumps > 1 ? 's' : ''}` : 'Wormhole'}</b><em>${days(r.days)}${r.kind === 'wormhole' ? ` · ${r.open ? `open, closes in ${span(r.change)}` : `closed, opens in ${span(r.change)}`}` : ''}</em></header>
            <small>${r.kind === 'jump' ? 'Safe and steady. Salvage drifts at the jump points.' : 'Fast and cheap, but rough: rifts cross the tunnel, and every hit costs hull. A damaged rocket needs repairs before it flies again.'}${skip ? ' You have flown this: you can skip the flight.' : ''}</small>
            ${row('fuel', 'Fuel cells', s.player.inventory.fuel, r.fuel)}${row('food', 'Food', held(s, 'food'), r.food)}
            <button class="go" data-fly="${pl.id}" data-route="${r.kind}" ${why ? 'disabled' : ''}>${why || (r.kind === 'jump' ? `Fly to ${pl.name}` : `Take the wormhole to ${pl.name}`)}</button></div>`;
        }
        const assault = s.attacks.find((k) => k.by === 'you' && k.target === pl.id && k.state !== 'done');
        if (typeof own === 'number') html += `<div class="acts"><button data-talkf="${own}">Talk to ${FACTIONS[own].name}</button>${assault ? `<span class="note">Your assault ${s.time < assault.arrivesAt ? `opens in ${span(assault.arrivesAt - s.time)}` : 'is open'}</span>` : `<button class="assault${armed === pl.id ? ' armed' : ''}" data-assault="${pl.id}">${armed === pl.id ? `Confirm: go to war with ${FACTIONS[own].name}` : 'Declare an assault'}</button>`}</div>`;
      } else if (typeof own === 'number') html += `<div class="acts"><button data-talkf="${own}">Talk to ${FACTIONS[own].name}</button></div>`;
    }
    card.innerHTML = html;
  }

  return {
    openMap, closeMap, get mapOpen() { return open; },
    focus: (level, id) => map && map.focus(level, id),
    update(s, dt) { if (!open) return; state = s; map.update(s, dt); draw(s); },
    /** Fly a journey: resolves with what the flight did ({ hull, salvage } or { skipped }). The screen stays dark after, for the landing. */
    async fly(plan) { el.classList.add('on', 'fly'); const result = await fly(plan); return result; },
    hide() { el.classList.remove('on', 'fly', 'map'); },
  };
}
