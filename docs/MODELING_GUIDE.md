# Blender modeling guide for the exoplanet game

The rules every model in this game is built to. The target is the concept image
`d-3d-lowpoly.png`. Models are written as Blender Python scripts, rendered,
reviewed against this guide, and exported as GLB for the browser game.

## 1. Why the first test looked amateurish

| First test | Concept image |
|---|---|
| Thin parts: stick legs, a ladder, a narrow rocket | Chunky parts: every piece is thick enough to read from far away |
| Sharp boxes and plain cylinders | Every hard edge is chamfered; nothing is a raw primitive |
| One flat colour per material | Every facet is a slightly different shade, and facets fade darker towards the ground |
| Grey-brown shadows | Shadows are saturated maroon and purple |
| "White" is white | "White" is a warm cream; pure white and pure grey never appear |
| Big forms and tiny details only | Big, medium and small forms on every object |
| Empty ground with loud triangles | Quiet ground, then layers of rocks, plants and props |
| Violet crystals that burn to white | Magenta crystals that keep their colour |

## 2. Shape rules

1. **Silhouette first.** Fill the model black and it must still be recognizable.
   Check this in a silhouette render before adding detail.
2. **Chunky proportions.** Nothing thinner than 6% of the object's height,
   except antennas. Hands, feet, heads and backpacks are oversized.
3. **Big, medium, small.** About 70% of the surface is large calm forms, 25%
   medium forms (pads, bands, panels, plates), 5% small accents (lights, bolts,
   straps). A model with only large forms looks unfinished; one with only small
   forms looks noisy.
4. **Chamfer every hard edge.** One flat bevel, 4–8% of the part's size. The
   chamfer catches light and is the main thing that makes a part look made.
5. **No raw primitives.** A cylinder gets a taper and a rim. A box gets a
   chamfer and a taper or a slant. A sphere is built from rings, so its facets
   line up.
6. **6 to 8 sides** for anything round. More sides stop reading as low-poly.
7. **Taper everything.** Limbs narrow toward the joint, towers narrow upward.
8. **Parts overlap.** Every part sinks at least 1 cm into its neighbour. Nothing
   floats and nothing only touches. This must hold while the model moves, so it
   is tested by `integrity.py` on every animation frame, not judged by eye.
9. **Break symmetry once.** One antenna, one shoulder mark, one broken plate.

## 3. Colour rules

Colours live in the vertices, not in textures. One material carries them all.

1. **Palette only.** Every colour comes from the table in `kit.py`.
2. **Facet variation.** Each face shifts its brightness by up to ±5% and its
   hue by up to ±1.5%. This is the "hand-painted facets" look.
3. **Ground fade.** Vertices fade darker and more purple toward the bottom of
   the object, so it sits on the ground.
4. **Baked contact shade.** Creases, undersides and places where parts meet are
   darkened in the vertex colours (ambient occlusion by ray casting).
5. **Shadows shift hue.** Shade moves toward maroon/purple (`#5A3048`), never
   toward grey or black.
6. **No pure white, grey or black.** Lightest: cream `#EBDCC6`. Darkest:
   plum `#2E2230`.
7. **Each object: one main colour, one secondary, one accent.** Equipment is
   cream + warm grey + orange. Glow is the accent's accent.
8. **Glow budget.** Under 5% of an object's surface glows. Glow colours are
   cyan (technology), magenta (crystals), amber (creature eyes, beacons).

Colours measured from the concept: ground `#F57A2F` lit and `#743D34` in
shadow, rock `#8C4A4C`, cliff shadow `#603B4A`, sky `#53AA96`, haze `#73C9A8`,
crystal `#DC34C7` lit and `#6E1678` dark, glow cyan `#3BF3FA`, plant `#436FBF`.

## 4. Materials

| Material | Use |
|---|---|
| `matte` | Everything painted. Vertex colour, roughness 0.8 |
| `gloss` | Visors, glass, wet eyes. Vertex colour, roughness 0.2 |
| `glow_cyan`, `glow_amber` | Small lights. Emission 4–5 |
| `glow_magenta`, `glow_leaf` | Large glowing surfaces (crystals, plant tips). Emission 0.5–1.6, so they keep their colour instead of burning to white |

At most 4 materials per model, so the game draws it in 4 calls or fewer.

Shadow colour comes from the ambient light, not the sky: a lavender ambient
(`#B99AD0`) on orange ground gives the concept's maroon shadows. In the game this
is a hemisphere light.

## 5. How to build hard-surface things (pods, vehicles, machines, gear)

1. Main body from rings (a "loft"), 8 sides, tapered.
2. Thick bands at each change of angle.
3. Panels: inset a face, push it in, colour the inside darker.
4. Structural parts: chamfered boxes, thick, braced in triangles.
5. Functional detail: hinges, pistons, vents, handles, tanks, hoses.
6. One or two lights. Then stop.

## 6. How to build natural things (rocks, plants, creatures)

- **Rocks:** convex hull of scattered points, flat base sunk into the ground,
  dusty lighter top faces, plum underside.
- **Plants:** wide leaf blades made of 4–6 faces, bent once, dark at the root
  and bright at the tip. Never single triangles.
- **Creatures:** one body built from rings along the spine with a clear arch,
  then a head with a strong shape, then legs. Add one feature that makes the
  silhouette: back plates, a hump, horns or a club tail. Lighter belly, darker
  back, stripes across the back.

## 7. Characters

- **Astronaut proportions:** about 4.5 heads tall. Helmet 26% of the height.
  Boots and gloves oversized. Backpack as wide as the torso.
- **Built in rigid pieces.** Each piece follows exactly one bone. Joints are
  covered by a ball or a pad that overlaps both pieces, so bending never opens
  a gap and never stretches a face.
- **Creature bodies** bend smoothly: body rings blend between the spine bones.
- **Rest pose:** facing −Y in Blender (forward in the game), feet at Z = 0,
  origin on the ground between the feet.
- **Bone names:** `pelvis`, `spine`, `chest`, `head`, `upper_arm.L`,
  `forearm.L`, `hand.L`, `thigh.L`, `shin.L`, `foot.L`, and `.R` for the other
  side. Creature legs are numbered front to back: `thigh.L1` … `thigh.R3`.

## 8. Animation

1. Animations play in place. The game moves the character.
2. **Feet never slide.** A foot on the ground moves backward at exactly the
   walk speed. Leg angles are solved from where the foot must be, not guessed.
   The script measures the slide and the build fails the review if it is over
   1 cm.
3. **Weight.** The hips drop after each footfall and rise over the standing
   leg. The hips shift toward the standing leg.
4. **Counter-motion.** Chest turns against the hips. Arms swing against legs.
   The head stays steady.
5. **Follow-through.** Tails, antennas and heads lag behind the body.
6. The first and last frames match so the cycle loops.
7. Every clip exports with its speed in metres per second, so the game can
   match movement to the feet.

## 9. Lighting for review renders (and later the game)

- Warm low sun, `#FFC285`, from the side and slightly in front.
- Teal sky light from above, warm orange bounce from the ground. This is what
  colours the shadows.
- A cool rim light from behind to separate the model from the background.
- Teal distance haze. Khronos PBR Neutral tone mapping, same as Three.js.
- Bloom only above brightness 1.0, low strength.

## 10. Budgets

| Model | Triangles | Bones |
|---|---|---|
| Player character | up to 3,000 | up to 20 |
| Large creature | up to 3,000 | up to 30 |
| Small creature | up to 1,000 | up to 15 |
| Building or vehicle | up to 2,500 | — |
| Rock, plant, crystal | 40–400 | — |

## 11. Review loop

For every model: build → render the silhouette and three views → score each
line → fix the lowest score → repeat until every line is 7 or more.

| Check | Question |
|---|---|
| Silhouette | Recognizable when filled black? |
| Chunkiness | Any part thinner than the rule? |
| Form levels | Big, medium and small forms all present? |
| Edges | Any raw primitive or unchamfered hard edge? |
| Colour | Palette only? Facet variation and ground fade visible? |
| Shadows | Purple-maroon, not grey? |
| Glow | Under 5%, and still coloured, not white? |
| Contact | Anything floating or only touching? `integrity.py` must report 0 loose vertices, 0 unbound vertices and 0 floating parts, in the rest pose and in every frame of every clip |
| Motion | Foot slide under 1 cm? Loop seamless? Weight visible? |
| Budget | Inside the triangle, material and bone limits? |
