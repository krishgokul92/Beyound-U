# Beyound-U — visual GDD

The look and layout of everything the player sees. Each section has a reference
sheet, what we keep from it, what we change, and the numbers to build from.
The reference sheets are targets, not final art: the game is built to match them.

Sheets were generated on 2026-12-09 with GPT image generation; the prompts are in
`gen.sh`. World and model rules are in `../MODELING_GUIDE.md`.

## 0. Rules that apply to every screen

**Panels.** Dark navy `#161A22` at 80% opacity, 1 px border `rgba(255,255,255,0.10)`,
corner radius 10–12 px. Selected or active items get a 2 px cyan border and a soft glow.

**Text.** One bold sans-serif. Cream `#F1E9DC` for values, `#B9B3A8` for labels.
Numbers use fixed-width digits so they don't jitter.

**Colour means something, everywhere** (UI, effects, map markers):

| Colour | Hex | Meaning |
|---|---|---|
| Cyan | `#3BF3FA` | Technology, oxygen, the player's own things, selection |
| Green | `#3FE08A` | Food, gains, "go", allies |
| Blue | `#4AA8FF` | Water, shields |
| Amber | `#FFB53A` | Actions, crafting, rewards, roles, credits |
| Red | `#FF5A6A` | Health, damage, danger, enemies |
| Magenta | `#E23ACB` | Crystals, rivals' territory |

**Corrections that apply to all sheets**
- Creatures have **six legs**. Two sheets drew four.
- The name is spelled **Beyound-U**. The sheets use three different logos; the
  logo is not decided yet.

---

## 1. Survival HUD (PC)

![Survival HUD](ref/hud_survival.png)

**Keep**
- Vitals stack top-left: icon, name, value, thin bar. Order: Oxygen, Food, Water, Health, Temperature.
- Day and clock chip above a circular minimap, top-right.
- Hotbar bottom-centre: 8 slots, key number top-left, count bottom-right, selected slot outlined in cyan.
- Role badge with level (amber outline) above a two-line objective tracker, bottom-left.
- Bracket reticle around the target, and a prompt card beside it with the key and a progress bar.
- Two round buttons bottom-right (Run, Backpack) showing their key.
- The centre of the screen stays empty.

**Change**
- Vitals show a percentage, not "100 / 100". Shorter, and the bar already shows the ratio.
- The prompt card sits beside the target in the world, not at a fixed screen position.

**Numbers** (at 1920 × 1080; everything scales with screen height)

| Element | Size | Position |
|---|---|---|
| Vitals bar | 380 × 46, 8 px gap | 20 px from top-left |
| Minimap | 230 px circle | 20 px from top-right, under the clock chip |
| Hotbar slot | 96 × 96, 8 px gap | 20 px from bottom, centred |
| Role badge | 220 × 46 | bottom-left, above the tracker |
| Round button | 110 px | 20 px from bottom-right |
| Reticle | 4 corner brackets, 3 px, cyan | fits the target's size |

**Behaviour**
- A vital under 25% pulses red. Under 10% the screen edge reddens (section 5).
- Role badge changes when the game grants a new role; a ring burst plays.
- Objectives tick off with a green check and fade after 3 seconds.

---

## 2. Survival HUD (phone)

![Phone HUD](ref/hud_mobile.png)

**Keep**
- Left thumb: move stick. Right thumb: one large Harvest button with three smaller
  buttons fanned around it (Use, Run, Map).
- Vitals as five small icon pills, each with a short bar under the icon.
- Minimap top-right, hotbar of 5 slots bottom-centre.
- The thumb-reach diagram: controls only in the two bottom corners, nothing in the centre.

**Change**
- First pill is Oxygen, not Energy.
- Hotbar shows this game's items, not wood and berries.
- No title bar during play; it wastes height.

**Numbers** (at 844 × 390)

| Element | Size |
|---|---|
| Move stick | 108 px, 18 px from the bottom-left corner |
| Harvest button | 76 px; small buttons 52 px |
| Vital pill | 34 × 34, 4 px gap |
| Hotbar slot | 46 × 46 |
| Minimap | 84 px |
| Safe margin | 12 px, plus the phone's notch inset |

---

## 3. Icons

![Icons](ref/icons.png)

**Keep**
- One style for all: chunky faceted object, soft gradient, one small highlight, in a rounded dark tile.
- Each icon reads by silhouette alone at 46 px.
- Glow accents follow the colour rule in section 0.

**Change**
- Oxygen, Health and Food as vitals use the flat symbols from the HUD sheet (lungs,
  heart, fork). The detailed canister, kit and bag become the item icons.

**Set**

| Group | Icons |
|---|---|
| Vitals | Oxygen, Food, Water, Health, Temperature, Energy |
| Gathered | Oxy Bloom, Ember Bulb, Aqua Pod, Crystal, Stone, Metal Ore |
| Economy | Fuel, Credits |
| Tools | Pickaxe, Scanner, Blaster, Knife, Backpack |
| Actions | Build, Craft, Map, Trade, Settings |
| Politics | Alliance, War, Shield |
| World | Checkpoint, Rover, Rocket |

**How they get made** (open decision, see the end): cut from this sheet now, or
rendered from our own Blender models so they match the 3D game exactly.

---

## 4. Maps

![Maps](ref/maps.png)

**Keep**
- **Minimap:** the terrain drawn in flat colour, player arrow in the centre, N marker,
  and a marker shape per kind, not only a colour:

| Marker | Shape | Colour |
|---|---|---|
| Plants | four-dot cluster | green |
| Water | drop | blue |
| Crystals | diamond | magenta |
| Creatures | paw | amber |
| Checkpoint | flag | cyan |
| Base | house | cream |
| Rival colonist | person | purple |
| Danger | triangle with ! | red |

- **Region map:** territories tinted and outlined in their owner's colour, with the
  colony name and emblem inside. Fog over unexplored land. Filter switches on the
  right. A distance scale.
- **Planet travel:** planets as low-poly balls joined by dotted routes. A route card
  shows the cost in fuel, food and hours, with one Travel button.

**Change**
- The minimap rotates with the camera, so "up" is where you look. N moves around the rim.
- Travel card also shows what you have, so the player sees at once if they can afford it.

---

## 5. Effects

![Effects](ref/vfx.png)

**Keep**
- Effects are made of faceted shards, simple puffs and soft glow. No smoke textures, no realism.
- Every effect has three beats: start, peak, fade.
- Colour follows section 0.

| Effect | When | Look | Length |
|---|---|---|---|
| Harvest burst | harvest completes | 6–8 shards in the item's colour fly up and fade | 0.5 s |
| Footstep dust | each running footfall | 3 low-poly puffs, ground colour | 0.4 s |
| Oxygen refill | oxygen item used | two cyan rings spiral up the body | 0.8 s |
| Low oxygen | oxygen under 10% | red vignette at screen edges, pulsing | while low |
| Hit flash | damage taken | red-white star at impact, model flashes white 0.1 s | 0.3 s |
| Flee trail | creature flees | dust puffs behind it | while fleeing |
| Crystal shatter | crystal harvested | magenta shards burst outward, fall, fade | 0.7 s |
| Checkpoint beam | checkpoint saved | cyan pillar with two rising rings | 1.5 s |
| Shield dome | base shielded | blue hexagon dome, faint; flashes where hit | constant |
| Blaster | shot and impact | cyan bolt, star burst at impact | 0.25 s |
| Build hologram | placing a building | cyan wireframe of the building on a grid; red if blocked | while placing |
| Role earned | new role granted | amber ring bursts outward, badge icon rises | 1.2 s |

**Change**
- Harvest burst uses the item's colour (cyan for oxy bloom, amber for ember bulb), not always green.

**Budget:** at most 60 shards or puffs alive at once on a phone, 200 on PC.

---

## 6. Animations

![Animations](ref/anims.png)

**Astronaut clips**

| Clip | Loop | Notes | Status |
|---|---|---|---|
| Idle | yes | breathing, small head turns | done |
| Walk | yes | | done |
| Run | yes | forward lean, big arm swing | done |
| Harvest | yes | one knee down, reaching forward | next |
| Use item | no | raise canister to the helmet port | next |
| Hit react | no | knocked back half a step | next |
| Death | no | collapse forward and stay down | next |
| Mine | yes | two-handed pickaxe swing | phase 2 |
| Shoot | yes | braced stance, blaster forward | phase 2 |
| Carry | yes | walk holding a crate | phase 2 |
| Jetpack hop | no | short boosted jump | phase 2 |
| Wave | no | greeting for diplomacy | phase 3 |

**Grazer clips:** Idle (done), Walk (done), Flee (a faster, longer-stride gait: next),
Graze (head down at a plant: next).

**Rules** (from the modeling guide): feet never slide, no part detaches in any
frame, and every clip passes `integrity.py`.

**Change**
- Our astronaut and grazer models stay as they are. The sheet's grazer has a smooth
  back with plate rows; ours has tall back plates and a club tail, which you approved.

---

## 7. Colony mode

![Colony mode](ref/colony.png)

**Keep**
- Zoomed-out angled camera over the base. The same world and models as survival mode.
- Territory shown as a glowing border in the owner's colour: cyan for the player,
  magenta for a rival. Red arrows mark an incoming raid.
- Resource bar across the top with the amount and the change per hour:
  Crystals, Metal, Fuel, Food, Credits, Population.
- Protection chip under the logo showing the time left ("48h protection").
- Build bar across the bottom: Build / Manage / Research tabs, then cards with a
  picture, name and cost.
- Selected building panel on the right: what it does, current and next-level
  numbers, an upgrade bar with the real time left, one Upgrade button.
- Round buttons top-right: Map, Diplomacy, Army.

**Buildings in the first set:** Landing Pod, Habitat Dome, O₂ Generator, Solar Panel,
Storage Tank, Landing Pad, Defence Turret, Rover Bay, Low Wall.

**Change**
- No logo during play. The space goes to the protection chip.
- Costs that the player cannot afford show in red.

---

## 8. Menus: inventory, crafting, diplomacy

![Menus](ref/menus.png)

**Keep**
- Inventory grid with the used and total space in the header.
- Crafting: recipe list on the left, selected recipe on the right with its
  materials shown as "have / need" (green when enough), and one amber Craft button
  that shows the real time the craft takes.
- Diplomacy: the rival's portrait in their own suit colours, colony name and emblem,
  a relation meter from Enemy through Neutral to Ally with a marker.
- Trade: "Our offer" and "Their request" slots side by side.
- Three buttons, colour-coded: Trade (blue), Propose Alliance (green), Declare War (red).

**Change**
- "Have / need" turns red when the player does not have enough.
- Declare War asks for confirmation. It cannot be undone quickly.
- Each rival colony gets its own two suit colours and emblem, generated from its seed.

---

## Status against this document (updated 2026-12-12)

| Item | Status |
|---|---|
| Icon set | Done (56 icons in `game/public/icons`; newer ones rendered from our own models) |
| Minimap with terrain, marker shapes, N marker | Done |
| Bracket reticle and prompt card beside the target | Done |
| Hotbar: 9 slots on PC | Done: 4 usable items, flares, gem, ore, pickaxe, blaster with its charge |
| Role badge and objective tracker | Done (5 roles, 13 objectives) |
| Effects: harvest burst, crystal shatter, footstep dust, flee trail, item swirl, checkpoint beam, role ring, low-oxygen vignette | Done |
| Effects: hit flash, blaster bolt, build preview and build ring | Done |
| Effects: shield dome | Done (colony mode) |
| Astronaut clips: Harvest, Use item, Death | Done |
| Astronaut clips: Mine, Shoot (with held pickaxe and blaster) | Done |
| Astronaut clips: Hit react, Carry (with a crate of rocket parts), Hop, Fly (jetpack), Wave | Done |
| Grazer clips: Flee, Graze | Done |
| Capped glowing oxy bloom | Done |
| Phone layout | Done, held sideways (a phone held upright is asked to turn). Thumb buttons: Harvest, Use, Craft, Map, Fire, Jump, Scan, Sprint, Flare |
| Planet travel map | Done: a drawn star chart at the rocket (worlds on their orbits, a dotted route, a route card with have / need, the warden and its shard) |
| Region map | Done (M): north-up, fog, territories in their owners' colours, filters, distance scale, zoom and drag, a marker of your own that the guide follows |
| Crafting menu | Done as a grid: recipe tiles by group, the picked recipe with have / need per material and one Craft button with its build time |
| Shelter storage panel, rover with Drive clip and battery chip | Done |
| Big map (M) | Replaced by the region map |
| Stalker: Idle, Walk, Run, Attack, Death | Done |
| Diplomacy and trade panel, name tags, speech bubbles, credits purse | Done as a list panel (the sheet's full diplomacy screen comes with phase 4) |
| Construction frame with countdown, settler invite, raid banner and map pulse | Done |
| Sound | Generated in the browser: effects for every game event (louder now), music for each planet with day, night and danger moods, planet ambience (wind, blizzard howl, insects, lava rumble and crackle), footsteps by ground type, volume sliders in the help screen. Recorded files listed in `game/public/audio/manifest.json` replace any generated part, cue by cue |
| Per-planet art: 3 planets x (5 harvestables, scenery, ground cover, herd animal, hunter), 15 item icons rendered from the models | Done; all pass the floating-parts check |
| Weather: blizzard snow, night spores, eruption embers with warning rings, lava | Done |
| Guide: what to do now at the top (warnings in red with the fix, goals in amber with a how-to), direction arrow and distance, beacon in the world, ring or rim arrow on the minimap, help screen (H) | Done. The bracket box was replaced by a small arrow over the target |
| Layout v2 (agreed from mockups, 2026-12-10): ring gauges for air, food, water and health with a temperature scale and money under them; compact goals box with the role at the bottom left; info strip above the minimap; round buttons fold into a 2 x 2 block below 1220 px wide; on phones the goals box gives way to the top guide card. Mockup: `game/mockups/layout.html` | Done; no panels overlap at 1366, 1024 and 900 px wide or on a sideways phone |
| Landing pod at the start of every planet, always pinned on the minimap with its distance; B leads you back to your shelter or the pod | Done |
| Layout play-test, 2026-12-12 | Every screen (HUD in a siege, craft and storage, help, region map, star map at all three levels, colony view, building panel, faction screen, trading, placing, driving, the down screen, story cards, the flight, the opening) measured for overlaps at 1920×1080, 1366×768, iPad 1180×820 and 1024×768 in touch mode, iPad upright 820×1180 and a large phone held sideways (932×430): no part of the HUD overlaps another, runs off the screen or cuts its text off. Fixed along the way: banners now go behind open menus; the rover battery sits under the minimap; touch screens got a Colony button (there was none) and the colony view puts away the survival buttons; the build bar, guard chip, siege bar and building panel keep clear of each other; on tablets the help and home buttons, messages, hotbar and touch buttons were rearranged, upright included; on phones the clock wraps and the map's Star map button stays on screen; star map labels step apart when they land on each other. Screenshots in `docs/screenshots/layout-test`; the checker is `game/tools/layout-check.js` |
| Full-game play-test, 2026-12-12 | An autopilot played the whole game, from the crash on Nerith through all four worlds and their wardens, the colony, the Earth Engine, the crossing and the four stages to ruling Earth and an attack after, at 1920×1080, 1366×768, 1280×720, iPad 1180×820, 1366×1024 and 1024×768 in touch mode, iPad upright 820×1180 and two phones held sideways (932×430, 844×390). It checked the screen every 1.5 game seconds and every menu every 40 game seconds, then 28 forced states each run may miss (driving, trading, the down screen, a raid, an assault, the final siege, placing, a tribute and more) at all nine sizes: overlaps, parts off the screen, cut-off text, controls covered so they cannot be tapped, and touch prompts that name a key with no button for it. All nine sizes end clean. Fixed along the way: messages piled up off the top of the screen (the cap of four never ran); the warden bar overlapped the guide card and, upright, the gauges; the jetpack bar sat on the thermometer; touch players were told to press keys, and now see the button's name (also when a touch-screen laptop switches to touch with text already on screen); touch screens without a blaster had no swing button; the Talk button sat on the Drive button; menus could open over a story card; world name tags and health bars drew over HUD chips and now go under the HUD; minimap rim labels ran off the circle and under the N; banners and story cards show keys as amber pills like the guide; upright tablets put banners under the guide card instead of over the player, and messages above the stick; the warden and siege bar titles have a backing; and on phones the weather chip, warden bar, siege bar, banners, resource bar, guard chip, clock and minimap were moved or trimmed so none of them meet. Screenshots of each planet in `docs/screenshots/full-playtest`; the autopilot is `game/tools/playtest.js`. Late Earth, the heaviest scene, was then measured on this laptop's Intel UHD graphics (the browser uses it, not the GTX 1650 Ti beside it): 575 draw calls, 859k triangles, about 42 ms a frame at 1366×768. Now 405 draw calls, 730k triangles, about 33 ms: the game's five point lights (four of them usually off, yet paid for on every pixel) share two real ones, the two that matter most near the camera; characters are culled off screen and outside the shadow map (each body part against its rest sphere half again as big, measured to hold every animation); and the canvas no longer multisamples, as the glow effect's buffer already smooths the edges. Nothing looks different. What is left costs the look: the glow (bloom) is about 8 ms and the 4× smoothed half-float scene buffer about 8 ms |
| Start-up, menus and the opening, 2026-12-12 | The game opens on a title screen over the four worlds turning round their small sun (Continue, New game, Settings, Controls); Esc pauses (Resume, Settings, Controls, Main menu), and on a touch screen the help panel has a Menu button. Settings: the sound, and Full or Light graphics (Light: no glow and no shadows; it was only reachable by the address before). A new game plays the opening as a film of four shots under its four cards, made from the star map's globes and the rocket: Earth dying, the arks leaving it, the Halcyon reaching four worlds round one small sun, and the Halcyon breaking apart over Nerith while your pod falls burning; a white flash cuts to the crash, and after it you climb out of the pod's open hatch and walk out before the suit alarm. Click or Space moves to the next card, Esc or Skip skips. Screenshots in `docs/screenshots/startup` |
| Buildings in the first set (section 7) | All nine done. The Storage Tank and Rover Bay came last (2026-12-12): the tank is a belted octagonal tank with a glowing fill gauge, the bay an open deck under a solar roof with a charging pylon at the back; both have icons rendered from the models, pass the floating-parts check, and the bay's posts and pylon are measured for collision |
| Colony mode | First version: high camera, colony panel (protection, defence, people, storage, build list), click the ground to place, territory ring, shield dome. Squad orders (guard, follow, attack) are in the panel; drag a box to pick guards, then click open ground, an enemy colony or your shelter to send them |

## Open decisions

1. **Logo:** to be curated later.
2. **Icons:** cut from the generated sheet for now. Replace with renders of our own
   models later if the style difference bothers.
