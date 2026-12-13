<h1 align="center"><img src="art/logo/logo-wide.png" alt="Beyound-U" width="760"></h1>

<p align="center"><b>Crash on an alien world, survive four planets, and bring Earth back to life.</b><br>
A free 3D survival, colony and strategy game for the browser and Windows, made by one person.</p>

<h3 align="center"><a href="https://krishgokul.itch.io/beyound-u">▶&nbsp; Play it now on itch.io</a></h3>
<p align="center">Free · nothing to install · best on a computer, in Chrome or Edge<br>
<b><a href="https://github.com/krishgokul92/Beyound-U/releases/latest/download/beyound-u-windows.zip">Download it for Windows</a></b> (187 MB): unzip it and open <code>Beyound-U.exe</code>. It plays without internet.</p>

<p align="center"><a href="media/trailer.mp4"><img src="media/trailer.gif" alt="The trailer: the opening film, five worlds, a colony, the wardens, a wormhole, and Earth turning green" width="760"></a><br>
<a href="media/trailer.mp4">Watch the one-minute trailer</a></p>

## The game

Earth is dying. You left it on one of the last ships, and the ship broke apart over an alien world. You wake beside a burning pod, with a leaking suit and a child's drawing of a blue sky.

| | |
|---|---|
| **Survive five worlds.** Red plains, a mushroom forest, a frozen waste, a land of lava and the ruins of Earth. Each has its own ground, plants, animals, weather and dangers. | <img src="release/itch/screenshot-4-ysolde-snowfield.jpg" alt="The snow world Ysolde, with a herd of woolbacks" width="420"> |
| **Build a colony.** Shelter, power, walls and turrets. Invite settlers, train guards, drive a rover. | <img src="release/itch/screenshot-5-colony.jpg" alt="A colony with a shelter, solar panel and rocket" width="420"> |
| **Face the wardens.** A giant guards the shard of each world. Beat it and the world's power is yours. | <img src="release/itch/screenshot-2-vohl-magma-colossus.jpg" alt="The Magma Colossus on the lava world Vohl" width="420"> |
| **Hold what you win.** Three rival factions, run by the computer, want the same planets. Trade, make a pact, or fight. | <img src="release/itch/screenshot-6-colony-view.jpg" alt="The colony seen from above, with guards and the build bar" width="420"> |
| **Fly between the stars.** Steer your rocket through asteroid fields and wormholes. | <img src="release/itch/screenshot-7-wormhole.jpg" alt="A rocket heading into a wormhole" width="420"> |
| **Bring Earth back.** Heat, water, life and air, one stage at a time. Then defend it. | <img src="release/itch/screenshot-8-earth-alive.jpg" alt="Earth, green again, with the Earth Engine at work" width="420"> |

## How it is made

No game engine: the game is JavaScript on [three.js](https://threejs.org), about 8,700 lines, with its rules kept apart from its graphics.

- **The rules** (`game/src/sim`) know nothing about the screen. The same seed always makes the same world, so they can be tested without a browser: 124 tests play through survival, fights, colonies, factions, travel and saved games. An autopilot (`game/tools/playtest.js`) plays the whole game and checks every screen for overlaps at nine sizes.
- **The worlds** are made from a seed: each planet has its own ground, plants, creatures and weather, never a recoloured copy of another.
- **The models** (141 of them) are all built by 35 Blender scripts in `art/blender`, then measured for floating parts and bad geometry before they go into the game.
- **The pictures** use flat-shaded low-poly colours, real shadows and a glow pass. Light graphics keep the same colours and run about three times as fast on a laptop's built-in graphics. The game measures its own speed and offers them when it runs slowly.
- **It works on** keyboard and mouse, touch screens and controllers, with every key open to change. It saves by itself, and a saved game can be kept as a file.

The design decisions are in [docs/DESIGN.md](docs/DESIGN.md), and the rules for the models in [docs/MODELING_GUIDE.md](docs/MODELING_GUIDE.md).

**Made with AI tools.** I designed and directed the game, and built the pipeline that makes it. AI tools were used to write the code, the Blender scripts and the text, and to generate the title art, the opening film, the music and many of the sound effects. Every piece was reviewed, tested and often sent back before it went in.

## Run it yourself

You need [Node.js](https://nodejs.org).

    cd game
    npm install
    npm run dev                  # then open http://localhost:5183
    npm test                     # the game's rules
    npm run build                # the finished game, in game/dist
    python tools/pack_itch.py    # the finished game as one zip, checked against itch.io's limits

The Windows version is the same game in a window of its own ([Electron](https://www.electronjs.org)). To make it, on Windows:

    cd desktop
    npm install
    python ../game/tools/pack_windows.py

A version tag, such as `v1.0.0`, makes GitHub run the tests, build the Windows version from the code and publish it as a release ([windows.yml](.github/workflows/windows.yml)).

Add `?new` to the address to start a fresh game at once, or `?q=low` for Light graphics.

<details><summary><b>Controls</b></summary>

| | |
|---|---|
| Move, sprint, jump (or fly, with a jetpack) | W A S D or arrows, Shift, Space |
| Look, zoom | drag the mouse, wheel |
| Harvest, mine, use | hold E |
| Fire, or swing the pickaxe | F |
| Throw a flare | G |
| Use air, food, water, healing | 1 2 3 4 |
| Use the worlds' powers | 5 6 7 8 |
| Craft and build | C |
| Scan | Q |
| Rover, talk | R, T |
| Map, star map, colony view | M, J, V |
| Walk on hands-free, guide me home | X, B |
| Sound, help, pause | N, H, Esc |

Every key can be changed in Settings. On a touch screen a stick and buttons take their place, and a controller works too: the full list is under Controls in the game.
</details>

<details><summary><b>What is where</b></summary>

- `game/src/sim`: the rules of the game, with no graphics
- `game/src/render`: the view, in three.js
- `game/src/ui`: the screens, controls, sound and menus
- `game/public`: models, icons, sound and the film, as the game loads them
- `game/test`, `game/tools`: the tests, the autopilot and the packers for itch.io and Windows
- `desktop`: the window of the Windows version
- `art/blender`: the scripts that build every model
- `art/film`, `art/music`, `art/sfx`, `art/trailer`: the opening film, the music, the sound effects and the trailer, with the scripts that cut them
- `docs`: the design, the art rules and screenshots
- `release/itch`: the itch.io page
</details>

## Credits and licence

**Beyound-U is a game by Gokulan Krishnamoorthy**, solo developer and lead technical artist, India, specialist in AI automation pipeline development. See [CREDITS.md](CREDITS.md).

You are welcome to play it, study it, change it and share it, with the credit kept:

- **Code** (`game/src`, `game/tools`, `game/test`, `desktop`, the build files): [Apache License 2.0](LICENSE).
- **Art, models, icons, sound and documents** (`art/`, `game/public/`, `docs/`, `media/`): [CC BY-NC 4.0](LICENSE-ASSETS.md). Share and change them with credit, but not commercially.
- **The credit**: keep [NOTICE](NOTICE), the copyright line at the top of each file and the game's Credits screen, and credit "Beyound-U by Gokulan Krishnamoorthy" in anything made from it. [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) lists three.js and Electron.

Using an AI assistant on this code? [AGENTS.md](AGENTS.md) has the rules it should follow here: keep the credit.
