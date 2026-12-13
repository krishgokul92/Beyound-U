# Beyound-U — design decisions

Working name: **Beyound-U**. Solo developer project.
Status: in development. Phases 0 to 9 are built and playable: survival, the colony, the rival factions and the powers, the galaxy and its flights, and the master goal through to reviving and ruling Earth. Phase 10, the free release on itch.io, has begun.

## The game in one paragraph

Earth is dying and its people have fled into space. You crash on an exoplanet and have to stay alive: air, food, water,
temperature, creatures. You gather, hunt, craft and trade until you can build vehicles, equipment, weapons and an army.
You beat the warden that guards each planet, take its shard and with it control of the planet, and defend it against
rival factions who want it too. The powers of the shards, together, can bring Earth back to life: revive it, rule it,
and hold it against everyone who comes for it. The world keeps running when you are away.

## Decided

| Topic | Decision |
|---|---|
| World | Continuous and endless. It keeps running while the player is offline |
| Offline defence | A base can be attacked while its owner is away. The owner protects it with a shield (bought or earned) or with a standing defence force that fights automatically |
| New players | Protected for 48 hours by default |
| Death | Tools stay with you; what you carried drops in a backpack where you fell. The player wakes at a safe checkpoint (changed 2026-12-10) |
| Planets | All generated, none hand-designed. Generation must produce planets that are strategically interesting, each with its own ecosystem |
| Roles | Not chosen from a menu. Earned from what the player actually does |
| Scale | No player limit. Planets can be any size. One strong player holding a whole planet is allowed |
| Liveliness | The world is full of computer-controlled inhabitants: creatures, traders, settlers, raiders and rival colonists that behave like players |
| Timers | Real hours, as in most online games |
| Look | Chunky low-poly 3D, following `MODELING_GUIDE.md`. Close camera for survival, zoomed-out camera for colony and strategy |
| Assets | Made with Blender scripts only. Every model must pass `integrity.py`. The logo and title screen are the exception: made with GPT Image. The title screen is drawn live from that picture's layers (smoke, fire, clouds, river, mist, crystals, plants, embers; `game/src/render/titlescene.js`), with its menu in the middle under the title (2026-12-13) |
| Opening film | A 51-second film, replacing the four cards over globes (2026-12-13). Its thread is a child's crayon drawing of a blue sky, from the note found in Earth's ruins (`EARTH_LOGS`): given to the astronaut on the last day, carried to Nerith, picked out of the sand after the crash. The astronaut's face is never shown, so it can be any player. Six shots are video made with OpenArt (Kling 3.0) from GPT Image storyboard pictures, three are moved from their pictures (`art/film/calm_shots.py`); `art/film/film.py --game` cuts them and the sound, and writes `game/public/film/`. `game/src/ui/film.js` plays it and writes its words, so they can be translated. Idea kept for later: the drawing again when Earth's sky turns blue. Its music is the title theme: the melody alone under the farewell, one unbroken run from the launch to the altars, cut off by the disaster, and the melody again for the drawing in the sand. AI-generated: declared on the itch.io page |
| Music | Four tracks: the title theme (2026-12-13: one short melody in D minor, first on a felt piano; the title screen and the opening film) and, for the planets, Ember's day, night and danger, made with OpenArt from a written brief and each approved before the next (2026-12-12). Every planet, Earth included, plays them for now (decided 2026-12-13); music of each world's own (day, night, danger) can follow, a world's own track replacing the shared one. `art/music/loop.py` blends a track's ending into its opening so it repeats with no gap, and lists the tracks in `game/public/audio/manifest.json`. Danger (2026-12-13) strikes at once when a hunter is on your heels, raiders come for your base, a warden wakes or an army is at the altar beside you (`inDanger` in `game/src/ui/sound.js`); it holds for five seconds after the last of them, then the calm music goes on from where it stopped. A world whose danger track is missing keeps its calm music, with a heartbeat drum over it. A world with no track, or a file that will not load, gets the game's own generated music. The logo, title screen, music and recorded sound effects are AI-generated: declared on the itch.io page |
| Sound effects | 29 recordings made with OpenArt (2026-12-13) cover 33 of the game's 90 event sounds and the five worlds' footsteps: creatures, weapons, impacts, machines, harvesting, wardens and flights. Decided the same day not to overdo it: beeps, alarms and reward chimes keep the sounds the game makes itself, and one recording serves several events at a different pitch (each world's hunter has its own voice this way). `game/src/ui/recordings.js` says which event plays what; `art/sfx/effects.py` cuts and levels the takes and lists them in `game/public/audio/manifest.json`. An effect that will not load plays the game's own sound |
| Platforms | PC first, tested in the browser. Phones work with touch controls, held sideways |
| Release | Free, single-player, played in the browser on itch.io, with a Windows version to download there and on GitHub, and the source on GitHub, the same day (decided 2026-12-13; Steam, planned until then, asks 100 dollars a game). First launch: four planets and Earth (decided 2026-12-10). Multiplayer is not planned for now: it is costly |
| Graphics settings | Full and Light, chosen in Settings; computers start on Full, phones and tablets on Light. Light has no shadows, no glow, unsmoothed edges and less scenery, in the same colours (2026-12-13: both end in the same tone mapping pass), with a soft round shadow under everyone who moves (`game/src/render/spots.js`). On this laptop's Intel UHD graphics at 1920×1080: about 21 frames a second on Full, 55 to 71 on Light. A game that stays under 28 frames a second on Full for two stretches of 12 seconds (`game/src/ui/pace.js`) offers Light once, at a quiet moment; switching goes on from the same place, and Keep Full is remembered |
| Trailer | One minute, 2026-12-13: the opening film to the crash, then the game itself (the five worlds, a colony, two wardens, a wormhole, Earth coming back), cut on the beat of the title theme. `art/trailer/record.mjs` plays the built game one frame at a time and keeps every picture, `art/trailer/trailer.py` cuts it; `media/trailer.mp4` and the looping preview `media/trailer.gif` are what it makes |
| Engine | Three.js in the browser, as long as performance and results hold up |
| Windows version | 2026-12-13, version 1.0.0: the same built game in a window of its own, with Electron (`desktop/main.js`), made by `game/tools/pack_windows.py` as one zip for itch.io and the GitHub release. Chosen over the browser part built into Windows because it brings its own browser: the game looks and runs the same on every PC, with no internet. It starts full screen and remembers the choice (F11, Alt+Enter or Settings), has Quit on the title screen, plays its sound at once, saves in `%APPDATA%\Beyound-U`, and puts copies of the game in Downloads. It uses the faster card in a laptop with two: on this one about 52 frames a second on Full at 1920×1080, where the browser gets 21 from the Intel graphics. Not signed, as a certificate costs money: Windows warns the first time. A version tag makes GitHub build and publish it (`.github/workflows/windows.yml`), and that same file goes to itch.io |
| Price | Free. In-app purchases may be added later; nothing is designed around them yet |
| Checkpoints | The game keeps the player's 3 most recent checkpoints, made automatically |
| Diplomacy | Rival colonists can become allies or enemies. Politics is part of the strategy: alliances, betrayal, war |
| Mobile target | High-end Android and iPhone. No real phone available yet, so testing uses the browser's phone mode and an Android emulator |

## What the decisions mean for the build

1. **Rival colonists are the multiplayer stand-in.** In single-player, the
   other "players" are computer-controlled colonists who gather, build, trade
   and raid under the same rules as the player. When real multiplayer arrives,
   real players join the same world beside them.
2. **The game rules run separately from the graphics.** The world simulation is
   written as its own module that the screen only displays. Later that same
   module moves to a server without being rewritten.
3. **The world catches up when the player returns.** In single-player nothing
   runs while the game is closed, so on start the game works out what happened
   in the hours away: timers finished, crops grown, raids fought.
4. **Planets come from a seed number.** The same seed always makes the same
   planet, so worlds can be shared and saved cheaply.
5. **Roles are tracked from actions.** The game counts what the player does
   (hunting, trading, building, fighting, exploring) and grants role titles and
   bonuses from those counts.

## The master goal: revive Earth (decided 2026-12-10)

Earth has become unliveable and its people have left for the planets. Each group, you among them, is after the same thing:
the shards held by the planets' wardens. A shard gives control of its planet and a power; all the powers together can
revive Earth. Reviving Earth and ruling it is the final goal, and it makes you the winner, but then Earth has to be defended.

- **A warden's shard is control of its planet.** Beat the warden, take the shard: the planet is yours. Each shard also
  gives a power, an ability you can use (to be designed; for example Heat from the ember world, Water from frost, Life from
  verdant, Energy from ash). A power works only while you hold its planet.
- **Rival factions** (other groups from Earth, run by the computer) hunt wardens too, race you to unclaimed planets, and
  attack planets you hold. They grow stronger over time, so you must keep improving your defence.
- **Earth** is a planet of its own. With all four powers it can be revived in stages, each one visible on the planet
  (warmth, then water, then life, then energy and air). Once revived, everyone comes for it: a final siege, then ruling it,
  with attacks to hold off from time to time.
- **The Silent Signal becomes this story.** The Halcyon was one of the ships that left Earth; its logs tell what happened.
  The current ending (call the fleet or stay silent) is replaced by Earth.

### Losing and taking planets: fair and competitive

- **Every attack is announced** when the attackers set out: who, how strong, which planet, and when they arrive. The time
  to arrive is the travel time between the planets (the same days a journey costs you), and never less than one game day,
  so the defender always has time to prepare: build, train guards, raise a shield, or fly there.
- **Control is never lost while you are offline.** Attackers who arrive while you are away wait in orbit; when you come back
  you are told, and the warning time starts again. (Raids on stored goods still happen while you are away and are fought by
  your standing defences, as now.)
- **A siege is won at the altar.** Attackers must hold the altar ring for 60 seconds with none of your defenders standing near
  it. Turrets, walls, guards and the shield all count, and you can fight there yourself.
- **Losing a planet** gives its shard to the rival. What you built there stays standing but stops working until you take it
  back.
- **Taking it back** works the same way in reverse: you announce the attack, they get the same warning time.
- **Fair limits:** a planet you have just claimed is protected for a while; a faction attacks only one of your planets at a
  time; attacks go for your weakest planet, so defence everywhere matters. A faction that holds no world still attacks, from its
  ships, half as often. Exact numbers are tuned in play-tests.

### Travel and the galaxy

- Travel is not instant. Journeys take time and pass through jumps and wormholes, with a flight sequence (launch, the jump,
  the wormhole, arrival). Each jump is kept short (about 30 to 60 seconds) and can be skipped once you have flown that route;
  routes offer choices (a wormhole that saves fuel but has its risks).
- The map of space is a 3D galaxy you can zoom through, from the galaxy to a star system to a planet. At first launch the
  Vael system (four planets) can be visited, and Earth at Sol by the crossing once the Earth Engine is built; the rest of the galaxy is there to
  see, for later phases.

## Phases

| Phase | Result |
|---|---|
| 0. Design lock | This document complete (done 2026-12-09) |
| 1. Survival slice | One generated region, one player: move, survive, harvest, creatures, day and night, save |
| 2. Craft and build | Inventory, crafting, shelter, tools, weapons, rover, hostile creatures, checkpoints. Built so far: ore, 5 recipes (pickaxe, medkit, workbench, blaster, shelter), building placement, stalkers, blaster, checkpoint choice. Shelter storage (kept on death) and a solar rover are built too. Still to do: more recipes |
| 3. Living world | Traders, settlers, raiders and rival colonists; trading and money; real-hour timers; catch-up after time away. Built so far: 3 rival colonies of named colonists who harvest, grow their base, fight stalkers and talk; standing, gifts, alliance and enemy status; credits and trading; a wandering trader. Colonies now deal, quarrel, go to war and raid each other on their own; a raider band attacks the richest colony or (after two days of protection) the player's shelter; stalkers hunt colonists. Settlers land and either join you (two per finished shelter, gathering into your storage) or the richest colony. Building takes real time and continues while the game is closed (workbench 2 min, rover 15 min, shelter 30 min; tunable). Phase 3 is complete |
| 4. Colony and conflict | Strategy camera, territory, army, offline defence, shields, 48-hour protection, roles, alliances and war with rival colonists. Built so far: colony view from above with its panel and click-to-place building; territory 22 m around each finished shelter; turrets; a shield raised for 8 real hours at a time; 48 real hours of new-colony protection; raids resolved while away from turrets and armed settlers. Guards are trained at a shelter (three each, five real minutes) and ordered as a squad to guard home, follow the player or attack an enemy colony. A colony with nobody left standing and your people on its land surrenders: it becomes a vassal, pays tribute in crystals, opens its shelters to you, and its land counts as your territory. Finished 2026-12-10: each guard can take its own order (guard, follow, attack, or hold a spot clicked on the ground); colonies at war with you march on your shelter; a colony fights harder on its own land, calls its people home when attacked, gets a turret at level 3, and surrenders only after its land is held empty for 20 seconds; settlers and guards each eat one food a day from storage and leave after two hungry days. Phase 4 is complete |
| 5. More planets | Planet generator with different environments; travel that costs fuel, food and time. Built: each game has a system of four planets (ember, verdant, frost, ash) generated from the seed, each with its own terrain, climate, resources, stalkers, colonies and look; fuel cells; a rocket (20 real minutes to build; it was an hour until 2026-12-10); a star map; journeys that cost fuel and food and take game days. What you build stays on its planet and is kept. Rebuilt 2026-12-09 so that no planet shares its terrain generator, plants, materials, herd animal, hunter or danger with another (see the table below). Finished 2026-12-10: a planet you return to has carried on (colonies grew, settlers gathered and ate, raids were resolved, with a report on landing); launch, journey and landing are shown; the landing pod stands only on the first planet, the rocket is home elsewhere. Phase 5 is complete. More than four planets is a content task: each needs its own terrain, plants, animals and hunter |
| 6. Planet control and rivals | A warden's shard is control of its planet. Rival factions that hunt wardens and attack your planets with announced, fair sieges; retaking planets. The colony work this needs: building upgrades, walls and the other base buildings, a resource bar, a diplomacy screen per faction. Built 2026-12-10: three factions (Ardent Covenant, Meridian Concord, Thornwell Union) that take their own worlds on days 4, 7 and 10 unless you get there first; attacks announced with at least a day's warning and held while you are offline; sieges at the altar (troops hold the ring a minute), decided by your standing defence on worlds you are not on; shields turn attacks away; lost worlds stop your buildings; assaults to take them back; walls, oxygen generator, solar array, landing pad; upgrades for shelters, turrets and shield generators; resource bar, build bar and building panel in the colony view; faction screen with barter, gifts, pact, truce and war. Added 2026-12-11, left out at first: the storage tank (raiders cannot touch the first 25 of each thing in storage, 50 and 100 when upgraded; tanks add up) and the rover bay (the rover charges in it day and night, three times as fast; hold E at the bay, or use its panel, to call the rover home, and it drives itself back and backs in); walls snap end to end when set near another wall's end, with a post on every joint and free end; you stand on the landing pad's deck instead of sinking into it; the rival lander reworked to look like the threat it is |
| 7. Powers and the new opening | Shards give powers (abilities). The opening and the logs retold as the Earth exodus. The old ending replaced. Built 2026-12-10: Heat, Water, Life and Energy, each a passive and an ability (keys 5 to 8) that works while you hold its world; four title cards before the crash; the Halcyon's logs retold; the four shards build the Earth Engine at your pod (the road to Earth follows in phases 8 and 9) |
| 8. Galaxy and travel | The 3D galaxy map (galaxy, system, planet), jumps and wormholes, the flight sequence. Built 2026-12-11: a star map (J, or T at the rocket) you zoom through from the galaxy (Vael, your star; Sol, Earth's; eight uncharted stars; the Halcyon's course) to the Vael system (who holds each world, the jump routes, two wormholes with their open and closed times, armies on their way) to one world with its routes and what each needs. The jump route is one jump per orbit apart, a day each, and always works; the two wormholes (one always joins the two worlds furthest apart) take a quarter of a day and 3 fuel but open only two days in three and are rough. Flights are flown: leaving orbit, the jump tunnel, a field of rock with salvage canisters at each jump point and a gate to the next jump, or one run down the wormhole dodging rifts, then the new world filling the sky. Hull lost hurts you and keeps the rocket in repair (6 real seconds a point); a route flown once can be skipped (clean on the jump route, an average beating in a wormhole). Armies never use wormholes, so the warning before an attack is always the whole jump route |
| 9. Earth | Earth as a planet of its own: revival in stages with the four powers, the final siege, ruling it. Built 2026-12-11: Earth is the fifth planet, at Sol, reached only by the crossing (three long jumps, two days, 12 fuel cells and 4 food, gold jump tunnels) once the Earth Engine is built; armies take the crossing too, so an attack on Earth is always announced two days ahead. Earth has its own ground (a dry sea floor with dunes, dry riverbeds and ruined city towers), its own things (air cells, seed tins, dew traps, sea glass, scrap steel), its own animals (scarabs, scrapjaws), its own records of the people who left (six, in its wrecks and outposts) and no warden. The Engine comes down with you to the plaza of the old city and runs four stages there, each started with E, needing its power's world held and Earth's scrap and glass plus a material from that world, and taking 8 to 11 real minutes that carry on while you are away: Warmth (no more freezing nights), Water (rain; the seabed and riverbeds fill, and wading refills your water), Life (green ground, saplings everywhere, everything regrows twice as fast) and Energy and air (the air is good to breathe and the dust storms end). Each stage is seen happening: the sky, the light and the ground change, the sea rises, the trees grow, a shard lights on the Engine. When Earth breathes, every faction not in a pact with you sets out for it at once (anything else they had planned is called off), landing two game days later, 45 seconds apart; they fight each other as well as you. Hold the Engine and you rule Earth: the ending card, the title Ruler of Earth, 80 credits a day while you hold it, and attacks from time to time after. Lose it and Earth stays alive but theirs, until an assault takes it back. If every faction is in a pact with you, nobody comes and Earth is yours in peace. Finished 2026-12-11 after a full-length play-test by an autopilot: the final siege is the biggest fight in the game (every army comes in full, 5 to 10 troopers each, 20 seconds apart and from different sides of the Engine, and no shield holds it back); the ground round the Engine is yours to fortify from the day it lands; a faction with no world of its own still attacks your worlds from orbit, half as often, so Earth is attacked from time to time after you rule it; ordinary crafting spends what you have to spare before the materials the Engine's stages still need |
| 10. Free release (single-player) | itch.io, in the browser; then the source on GitHub. First launch: four planets and Earth. Ready, 2026-12-13: `game/tools/pack_itch.py` builds the game and packs `release/beyound-u-web.zip`, checked against itch.io's limits (286 files, 58 MB; about 10 MB before the title screen); `release/itch/` has the page: its text and settings (`page.html`), cover, banner and eight screenshots. The game now runs in a frame on another site: where the browser refuses it storage (a player who blocks third-party cookies) or has no room, `game/src/ui/storage.js` carries the game over the flights between planets, and the game says it is not kept and to save a copy; keys and the wheel no longer scroll the page round it. Public since 2026-12-13 at https://krishgokul.itch.io/beyound-u, and the source at https://github.com/krishgokul92/Beyound-U. First uploaded as a draft and played there: the film, the keys and the saved game all work on itch.io. On this laptop's Intel UHD graphics at 1896×906 it ran at about 20 frames a second on Full graphics and 63 on Light, with another program taking 40% of the chip. Still to do: a test page for friends, a real phone, Firefox and Safari, and cleaning the files that name folders of the author's computer before the source goes public. Built early, 2026-12-13: the settings (all sound on or off, three volumes, camera speed, every key can be changed, full screen, graphics, and a copy of the game saved to or loaded from a file) and controller support (`game/src/ui/controls.js` names the keys and buttons, `pad.js` reads the controller). Still to do for the controller: try it with a real one |
| Later | More stars and planets (each one unique). Multiplayer is not planned for now |

## Planets: each one is its own place

Decided 2026-12-09: a planet is never a recolour of another. Each has its own terrain shape, plants, materials, creatures (with their own behaviour) and danger.
All creatures in the game keep six limbs; everything else differs.

| | Ember (start) | Frost | Verdant | Ash | Earth (at Sol) |
|---|---|---|---|---|---|
| Terrain | Rolling plains inside a mountain ring | Flat ice sheets on stepped levels, cut by sharp crevasse ridges | Close-packed round hills and basins with flat mesas | Crater field with raised rims and lava channels | A dry sea floor: the old seabed white with salt, long dunes driven by one wind, dry riverbeds, ruined city towers. The seabed and rivers fill again at the Water stage |
| Air / food / water | Oxy bloom, Ember bulb, Aqua pod | Frost lichen, Snowberry, Melt-ice | Air spore, Honey gourd, Dew vine | Vent moss, Cinder root, Steam cap | Air cell, Seed tin, Dew trap (left behind in the ruins) |
| Gem / ore | Crystal, Ore | Cryo crystal, Iron-ice | Amber resin, Heartwood | Obsidian, Sulfur | Sea glass, Scrap steel |
| Herd animal | Grazer: flees | Woolback: slow, huddles; standing with the herd keeps you warm | Hopper: small, big swarms, scatters in hops | Shellback: armoured, curls up instead of fleeing | Scarab: walks in single file behind one leader; when startled it digs into the dust and waits |
| Predator | Stalker: night hunter from a lair | Burrower: lies buried and bursts out when you walk over it | Lurkers: packs of three that surround you, day and night | Spitter: keeps its distance and spits fire you can sidestep | Scrapjaw: lies folded among the ruins looking like a scrap heap; it wakes when you come close or mine beside it; a scan shows which heaps are alive |
| Danger | Cold nights | Blizzards: you freeze unless sheltered, in the rover or among woolbacks | Night spores: air runs out much faster after dark | Lava underfoot, and ember-fall during eruptions | The dying world itself: freezing nights, thin air, dust storms that clog your filters. The Engine's stages lift them one by one |
| Only made from here | | Cryo capacitor: blaster holds twice the charge | Resin stim: heals far more than a medkit | Obsidian plating: you take less damage | Nothing to craft: Earth's scrap and glass pay for the Engine's stages |

Any gem or ore works for ordinary recipes, so you can settle anywhere. The special recipes need that planet's own material, and the Thermal suit needs both
cryo crystal and amber resin, so it rewards travelling.

## The Silent Signal: what pulls you through

Built 2026-12-10 and retold as the Earth story in phase 7: the opening cards tell the exodus, the logs tell how the Halcyon found the altars and the powers, and the four shards now build the Earth Engine instead of a beacon. The fleet-or-silence choice below is gone.


- **Crash opening.** The pod comes down hard and your suit leaks. You patch it at the pod (hold E), fix the radio with 2 ore and a gem, and survive the first night beside the pod while stalkers circle. At dawn the pod's locker gives you a medkit.
- **Main story.** The radio picks up a signal from an alien altar. Each planet has one altar with a shard, guarded by a warden boss: the Ridgeback Matriarch (ember), the Rime Wyrm (frost), the Bloom Mother (verdant) and the Magma Colossus (ash). Wardens telegraph attacks with red ground, enrage below half health, and go back to sleep and heal if you run. With all four shards you join the beacon at your pod and choose: call the colony fleet (Beacon Keeper) or stay silent and rule (Founder).
- **Places to discover.** Wrecks, supply crates, ruins, outposts and geysers, opened once for loot with a rarity (common, rare, epic, legendary). Ruins carry logs from the colony ship Halcyon and map the land around them. The scanner (Q) finds places within 130 m. The map stays dark until you see it, and shows how much you have explored.
- **Gear that changes play.** Jetpack (Space, flies over ridges), heat boots (walk on lava), deep scanner (260 m, sees buried burrowers), drill (mines twice as fast, more yield) and a big O2 tank. Each needs materials from more than one planet.

## What keeps it fair, and what keeps it moving

Added 2026-12-10 after a play-test in which a guide-following player died 22 times in 90 minutes and took an hour to make a blaster.
The same play-test afterwards, on two seeds: no deaths in 90 minutes, a blaster in 4 minutes, the first warden down within 15 minutes.

- **Fair deaths.** Tools stay with you. What you carried drops in a backpack where you fell (marked on the map; hold E to take it back).
  You never wake inside a warden's arena or beside a hunters' lair, and nothing can hurt you for 6 seconds after waking.
  On the first night you wake in the pod, with its floodlight relit. A warden you flee heals slowly (100 seconds), so every try wears it down.
- **A chance without a blaster.** Shift sprints faster than any hunter for 10 seconds of stamina. F with no blaster swings the pickaxe (or a fist);
  a swing that lands while a hunter lunges, before the bite, breaks the attack. Flares (G; one gem and one air plant, or found) keep hunters out of their light for 20 seconds.
- **A guide that says what is missing.** Build and craft goals list exactly what is still needed and point to the nearest source. While you arm yourself
  the goals are pickaxe, workbench, blaster; after a shard the rocket comes first. Hunted with no shelter, it points to the pod.
- **The first night is an event.** The pod's floodlight dims over 45 seconds; hold E at the pod to crank it. Stalkers circle at its edge and test it,
  and when it dies they come in. Once it is bright you can rest until dawn. A night in any shelter can be slept through (time runs fast; moving wakes you).
- **Exploring builds the rocket.** It needs 16 ore, 16 gems and 3 rocket parts, found in wrecks and outposts.
- **Something new each day** (from day 2, each morning): a meteor shower (break the meteorites before they crumble), a ship coming down in flames
  (a rich wreck with a rocket part and a log), a stranded settler (save them in time and they join you, or pay you back), or the trader's caravan with off-world minerals, flares and rocket parts.
- **Collecting.** Scanning a creature kind for the first time adds it to the codex (+25 credits, a warden +100). All fourteen (Earth's scarab and scrapjaw joined the twelve in phase 9): +500 and a scanner that recharges twice as fast.
  All twelve Halcyon logs: the captain's last message, +400 credits, and a blaster that hits a quarter harder.

- **Combat feel.** A hard hit (a kill, a parry, a big blow to you, a warden falling) freezes the world for a few frames; damage numbers rise where hits land; the camera shakes on kills and hard hits.
- **Warden difficulty**, measured 2026-12-10 against a simulated player who reacts 0.35 to 0.7 s late, 24 fights each: Ridgeback Matriarch always won, losing 14 to 27% health
  (she flings spine plates at range and closes the gap, so keeping away is no hiding place); Rime Wyrm 92 to 100% won; Bloom Mother 79 to 83%; Magma Colossus 71 to 83%
  (its fire breath and lava splashes now warn half a second longer). Each warden picks the next attack that fits how far away you are.
- **Phones** are played sideways; a phone held upright is asked to turn.

## Release plan

Decided 2026-12-13: the game is free, on itch.io in the browser first, with the source on GitHub the same day. (Steam was the plan from 2026-12-09.)
Decided 2026-12-10: the first launch has four planets and Earth, with the master goal complete (phases 6 to 9), then the
release (phase 10). More stars and planets come in a later phase. Multiplayer is not planned for now: it is costly.

## Open questions

None blocking phase 1. To settle before the phase that needs them:

1. ~~What a checkpoint saves and what triggers one.~~ Built in phase 2, changed 2026-12-10 (see "What keeps it fair"):
   a checkpoint saves the place only (tools stay with you; carried items drop in a backpack you can recover; buildings stay); one is saved every
   2 minutes while the player is healthy and not being hunted, and at once on reaching a shelter; the 3 most recent
   are kept; on death the player has 8 seconds to pick one, otherwise the latest is used.
2. What in-app purchases may sell, and whether they may affect combat. The free release sells nothing (2026-12-13); to settle only if that changes.
3. For the master goal (before phase 6 starts): how many rival factions, and where they come from; what each power does;
   how long a newly claimed planet is protected; what Earth is like (its own terrain, plants and creatures, as every planet).
   Settled in phases 6 to 9: three factions, the four powers, an hour of protection, and Earth as described in the planet table.
