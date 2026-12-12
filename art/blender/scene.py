# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Hero shot: the astronaut and a herd of grazers on the planet, built only from the kit.
blender -b --factory-startup -P scene.py -- <out_dir> [preview|final]"""
import math, os, random, sys
import bpy
from mathutils import Vector, Euler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit, astronaut, grazer

argv = sys.argv[sys.argv.index('--') + 1:]
OUT, MODE = argv[0], (argv[1] if len(argv) > 1 else 'preview')
coll = kit.clean_scene()
scene = bpy.context.scene
rng = random.Random(8)


def height(x, y):
    r = math.hypot(x, y - 5)
    amp = 0.5 * kit.smooth((r - 11) / 22) + 2.2 * kit.smooth((y - 45) / 60)
    return amp * (math.sin(x * 0.11 + 1.7) * math.cos(y * 0.09) + 0.5 * math.sin(x * 0.27 + y * 0.21))


# ---------------------------------------------------------------- ground
g = kit.Builder('Ground', 2)
N, SIZE = 96, 300
grid = [[None] * (N + 1) for _ in range(N + 1)]
for i in range(N + 1):
    for j in range(N + 1):
        # denser cells near the camera: warp the grid towards the origin
        u, v = i / N * 2 - 1, j / N
        x = math.copysign(abs(u) ** 1.7, u) * SIZE / 2 + rng.uniform(-.3, .3) * (0.3 + abs(u) * 3)
        y = -14 + (v ** 1.8) * SIZE + rng.uniform(-.3, .3) * (0.3 + v * 3)
        grid[i][j] = g.bm.verts.new((x, y, height(x, y)))
for i in range(N):
    for j in range(N):
        q = (grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])
        tris = ((q[0], q[1], q[2]), (q[0], q[2], q[3])) if (i + j) % 2 else ((q[0], q[1], q[3]), (q[1], q[2], q[3]))
        for tri in tris:
            f = g.bm.faces.new(tri)
            c = f.calc_center_median()
            k = 0.5 + 0.5 * math.sin(c.x * 0.16 + 0.8) * math.cos(c.y * 0.13 + c.x * 0.05)
            base = kit.col('ground_dk').lerp(kit.col('ground_lt'), kit.smooth(k) * 0.75 + rng.uniform(0, 0.10))
            if math.sin(c.x * 0.045 + 2) * math.sin(c.y * 0.06) > 0.55:
                base = base.lerp(kit.col('dust'), 0.6)
            g.paint([f], base, 'matte')
g.finish(coll, shade=False)

# ---------------------------------------------------------------- mountains, spires, arch
m = kit.Builder('Mountains', 9)
for _ in range(26):
    x, y = rng.uniform(-230, 230), rng.uniform(150, 215)
    w = rng.uniform(22, 50)
    hgt = rng.uniform(9, 26)
    m.rock((x, y, hgt * 0.25), (w, w * rng.uniform(0.5, 0.8), hgt), npts=16, flat=0.25, side='mtn_dk', top='mtn', under='mtn_dk')
for _ in range(12):
    x, y = rng.uniform(-150, 150), rng.uniform(105, 170)
    hgt = rng.uniform(7, 17)
    m.rock((x, y, hgt * 0.5), (hgt * 0.16, hgt * 0.14, hgt), npts=11, flat=0.55, side='mtn_dk', top='mtn')
for x, y, s in ((-34, 58, 3.2), (-47, 66, 2.2), (30, 70, 2.6), (52, 52, 3.4), (-16, 84, 2.0)):   # mid-distance mesas
    m.rock((x, y, s * 0.35 + height(x, y)), (s * 2.2, s * 1.6, s), npts=18, flat=0.35)
m.finish(coll, jitter=0.07, fade=0.35, ao=0.5, ao_dist=8)

cl = kit.Builder('Clouds', 3)
for _ in range(9):
    x, y, z = rng.uniform(-150, 150), rng.uniform(150, 200), rng.uniform(55, 100)
    for k in range(3):
        cl.rock((x + k * rng.uniform(10, 16), y, z + rng.uniform(-1.5, 1.5)), (rng.uniform(14, 26), 4, rng.uniform(0.5, 0.9)),
                npts=12, flat=0.6, side='#F2B98C', top='#F7D2A8', under='#D99A7A')
cl.finish(coll, shade=False)

# ---------------------------------------------------------------- foreground rocks and crystals
fgb = kit.Builder('Foreground', 6)
fgb.rock((5.6, -5.2, 0.45), (2.3, 1.8, 1.25), npts=24)
fgb.rock((7.6, -2.4, 0.7), (2.4, 2.0, 2.0), npts=26)
fgb.rock((4.3, -3.6, 0.2), (1.0, 0.8, 0.6))
fgb.rock((-6.3, -6.3, 0.5), (2.6, 1.7, 1.2), npts=24)
fgb.rock((-4.6, -5.0, 0.15), (0.8, 0.6, 0.45))
fgb.rock((-7.5, 3.0, 0.4), (1.6, 1.2, 1.0))
kit.crystal_cluster(fgb, (3.9, -2.2, 0), 1.25)
kit.crystal_cluster(fgb, (5.5, -0.4, 0), 0.8)
kit.crystal_cluster(fgb, (-5.2, 6.0, 0), 0.7)
fgb.finish(coll, ao=0.75, fade=0.3, ao_dist=1.2)

ACTORS = [(-0.9, -2.6, 1.4), (2.6, 7.5, 4.2), (-7.5, 15, 4), (9.5, 20, 4), (-1.5, 27, 4), (14, 31, 4)]


def clear(x, y):
    if any(math.hypot(x - ax_, y - ay_) < r for ax_, ay_, r in ACTORS):
        return True
    if math.hypot(x - 6.2, y + 3.6) < 3.6 or math.hypot(x + 6.3, y + 6.3) < 2.8:
        return True
    return y > 60 or abs(x) > 14 + (y + 14) * 0.9
kit.dress(coll, seed=12, area=60, clear=clear, rocks=70, tufts=900, glow=26, crystals=3, height=height)
near = kit.Builder('NearPlants', 21)                  # hand-placed plants around the path and the camera
for x, y, s in ((-2.6, -3.4, 1.2), (0.9, -1.2, 1.0), (-2.2, 0.8, 0.9), (2.2, -4.6, 1.3), (-3.9, -1.2, 0.8), (1.6, 2.4, 0.9)):
    near.glow_plant((x, y, 0), scale=s)
for _ in range(40):
    x, y = rng.uniform(-6, 6), rng.uniform(-8, 3)
    if not clear(x, y):
        near.tuft((x, y, 0), n=rng.randint(5, 8), length=rng.uniform(0.45, 0.9), width=rng.uniform(0.07, 0.11))
near.finish(coll, ao=0.6, fade=0.0, ao_dist=0.5)

# ---------------------------------------------------------------- actors, frozen mid-stride
hidden = bpy.data.collections.new('Rigs')
scene.collection.children.link(hidden)


def frozen(mod, placements):
    arm, mesh = mod.build(hidden)
    rig, actions = mod.animate(arm)
    arm.animation_data.action = actions['Walk'][0]
    n = actions['Walk'][1]
    for (x, y, rot, phase, scale) in placements:
        scene.frame_set(1 + round(phase * n))
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(mesh.evaluated_get(dg))
        ob = bpy.data.objects.new(mesh.name + '_pose', me)
        coll.objects.link(ob)
        ob.location = (x, y, height(x, y))
        ob.rotation_euler = (0, 0, rot)
        ob.scale = (scale,) * 3
    for o in (arm, mesh):
        o.hide_render = True


frozen(astronaut, [(-0.9, -2.6, math.radians(168), 0.18, 1.0)])
frozen(grazer, [(2.6, 7.5, math.radians(-75), 0.1, 1.0), (-7.5, 15, math.radians(-100), 0.45, 0.92),
                (9.5, 20, math.radians(-60), 0.7, 1.05), (-1.5, 27, math.radians(-95), 0.3, 0.9),
                (14, 31, math.radians(-110), 0.85, 0.85)])

# ---------------------------------------------------------------- light, camera, render
kit.stage(coll, sun_az=-112, sun_el=27, mist=(18, 170), ambient_strength=0.95, moon_list=((-9, 10.5, 4.4, '#D9C79A'), (4, 9.0, 1.5, '#B9C2B0')))
kit.camera(coll, (2.1, -8.9, 2.15), (0.7, 6.0, 1.4), lens=32)
res = (1600, 900) if MODE == 'final' else (960, 540)
kit.render(os.path.join(OUT, 'hero_%s.png' % MODE), res=res, samples=96 if MODE == 'final' else 24)
if MODE == 'final':
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, 'hero_scene.blend'))
tris = sum(kit.tri_count(o) for o in coll.objects if o.type == 'MESH')
print('SCENE triangles: %d in %d meshes' % (tris, sum(1 for o in coll.objects if o.type == 'MESH')))
