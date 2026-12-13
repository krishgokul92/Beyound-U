<h1 align="center"><img src="art/logo/logo-wide.png" alt="Beyound-U" width="720"></h1>

Exoplanet survival and colony game. Planning and decisions: `docs/DESIGN.md`. Art rules: `docs/MODELING_GUIDE.md`.

**A game by Gokulan Krishnamoorthy** (India): solo developer and lead technical artist, specialist in AI automation pipeline development.
Design, code, art, worlds and sound by Gokulan Krishnamoorthy. Credits: `CREDITS.md`.

## Run the game

    cd game
    npm install
    npm run dev        # then open http://localhost:5183

The game opens on its title screen, a living picture (`game/src/render/titlescene.js`, its layers made by `art/logo/title_layers.py`): Continue, New game, Settings (sound, camera speed, changing the keys, full screen, Full or Light graphics, and saving or loading a copy of your game as a file), Controls and Credits. A new game plays the opening film (51 seconds: a child's drawing of a blue sky, carried from dying Earth to the crash on Nerith; `art/film/` has its storyboard, its shots and the scripts that make it), then you get up beside your burning pod. Esc or Skip goes straight there. Esc pauses, or the pause button beside the clock (beside Help on a touch screen); the gear opens Settings. Add `?new` to the address to start a fresh game at once, `?q=low` for the low-quality mode.

Controls: WASD or arrows to move (hold Shift to sprint, which uses stamina; X walks on hands-free, and W, S or X stops it), Space to jump (or fly, with a jetpack), drag to turn the camera, wheel to zoom,
hold E to harvest or mine (at a rover bay, hold E to call your rover home; on Earth, hold E at the Engine to wake its next stage), 1 / 2 / 3 / 4 to use whatever you carry for air, food, water and healing (each planet has its own plants), C to craft, E to place a
building (Esc cancels), F to fire the blaster (or, without one, swing your pickaxe: timed as a hunter lunges, it breaks the bite), G to throw a flare, 5 6 7 8 to use the powers of the worlds you hold (Heat, Water, Life, Energy), Q to scan for places and new creatures, R to get in or out of the rover, T to talk to a colonist or the trader (or, at your rocket, to open the star map), J for the star map anywhere (the galaxy, your four worlds, who holds them, the jump routes and wormholes between them, and Sol, where the crossing to Earth goes once the Earth Engine is built; fly from it while you stand at your rocket, then steer the flight with the mouse, WASD or a finger), V for the colony view (move pans it, click the ground to place a building, drag a box to pick guards and click to send them, right-drag to turn), M for the map (click it to set a marker the guide leads you to), N to turn sound off or on, H for help (controls and what to do next), B to be guided back to your shelter or landing pod. Storage is in the craft panel while you stand at your shelter. On a phone: left stick, a large Harvest
button with Use, Craft, Map, Jump, Scan, Sprint, Flare and Fire around it, and a Walk button on the stick that walks on. Click an item in the hotbar to find the nearest one (gems, ore, and anything you have none of; right-click, or hold a finger on it, for the rest): the guide leads you there. A hunter you bring down pays credits and the ore it swallowed, now and then a gem. Add `?skipintro` to start a new game further on, without the film and the leaking suit.

Every key can be changed in Settings. A controller works too: left stick moves, right stick looks, X harvests, A jumps, Y crafts, RT fires, LT sprints, LB scans, RB throws a flare, the D-pad uses air, food, water and healing, and holding LB gives the second set (talk, rover, star map, powers). In menus and panels it moves a pointer. The full list is under Controls, and prompts on screen name the buttons of whatever you used last.

## Check it

    cd game
    npm test           # game rules
    npm run build      # production build into game/dist
    python tools/pack_itch.py    # the build, packed and checked for itch.io: release/beyound-u-web.zip

## Layout

- `game/src/sim` — game rules, no graphics (moves to a server later)
- `game/src/render` — Three.js view
- `game/src/ui` — on-screen display and controls
- `game/public/models` — models exported from Blender
- `art/blender` — Blender scripts that build every model
- `release/itch` — the itch.io page: its text and settings, cover, banner and screenshots

## Credits and licence

Beyound-U is by **Gokulan Krishnamoorthy** (India), solo developer and lead technical artist. You are welcome to play it, study it, change
it and share it, with the credit kept:

- **Code** (`game/src`, `game/tools`, `game/test`, the build files): Apache License 2.0, in `LICENSE`.
- **Art, models, icons, sound and documents** (`art/`, `game/public/`, `docs/`): CC BY-NC 4.0, in `LICENSE-ASSETS.md`:
  share and change them with credit, but not commercially.
- **The credit**: keep `NOTICE`, the copyright line at the top of each file and the game's Credits screen, and credit
  "Beyound-U by Gokulan Krishnamoorthy" in anything made from it. `NOTICE` has the details; `THIRD_PARTY_NOTICES.md` lists three.js.

Using an AI assistant on this code? `AGENTS.md` has the rules it should follow here: keep the credit.

