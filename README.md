# Beyound-U

Exoplanet survival and colony game. Planning and decisions: `docs/DESIGN.md`. Art rules: `docs/MODELING_GUIDE.md`.

## Run the game

    cd game
    npm install
    npm run dev        # then open http://localhost:5183

Add `?new` to the address to start a fresh game, `?q=low` for the low-quality mode.

Controls: WASD or arrows to move (Shift to walk), drag to turn the camera, wheel to zoom,
hold E to harvest or mine, 1 / 2 / 3 / 4 to use whatever you carry for air, food, water and healing (each planet has its own plants), C to craft, E to place a
building (Esc cancels), F to fire the blaster, R to get in or out of the rover, T to talk to a colonist or the trader (or, at your rocket, to open the star map), V for the colony view (move pans it, click the ground to place a building), M for the big map, N to turn sound off or on, H for help (controls and what to do next), B to be guided back to your shelter or landing pod. Storage is in the craft panel while you stand at your shelter. On a phone: left stick, a large Harvest
button with Use, Craft, Map and (once you own a blaster) Fire around it.

## Check it

    cd game
    npm test           # game rules
    npm run build      # production build into game/dist

## Layout

- `game/src/sim` — game rules, no graphics (moves to a server later)
- `game/src/render` — Three.js view
- `game/src/ui` — on-screen display and controls
- `game/public/models` — models exported from Blender
- `art/blender` — Blender scripts that build every model
