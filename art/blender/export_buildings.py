# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Build, check, export and render the minable ore, the buildings and the hand tools.
blender -b --factory-startup -P export_buildings.py -- <out_dir> [render_dir | norender] [only=name,name]

Every model: origin on the ground at its centre (hand tools: at the grip), +Z up,
front facing -Y. Each is checked for floating parts with integrity.py before export."""
import math, os, sys
import bpy
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit
from kit import T, Rx, Ry, Rz

_argv = sys.argv
sys.argv = ['integrity', '--']          # integrity.py checks the models named on its command line; name none
import integrity
sys.argv = _argv

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT = ARGS[0]
ONLY = next((a[5:].split(',') for a in ARGS[1:] if a.startswith('only=')), None)
rest = [a for a in ARGS[1:] if not a.startswith('only=')]
RENDERS = None if rest[:1] == ['norender'] else (rest[0] if rest else os.path.join(HERE, '..', 'renders', 'buildings'))
os.makedirs(OUT, exist_ok=True)

STEEL, STEEL_LT, STEEL_DK = '#A9C0DA', '#DCE4E2', '#8496B0'      # pale ore metal
CREAM_2 = '#E0CDB2'                                              # a second cream for panel variation


def along(pos, direction):
    """Matrix that puts local +Z along a direction at a position."""
    return T(Vector(pos)) @ Vector(direction).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()


def beam(b, p0, p1, w, color, bevel=0.0, ext=0.03, **kw):
    """A box running from p0 to p1, a little longer at both ends so it sinks into what it joins."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    w = w if isinstance(w, tuple) else (w, w)
    return b.box((p0 + p1) / 2, (w[0], w[1], d.length + 2 * ext), color, rot=rot, bevel=bevel, **kw)


# ---------------------------------------------------------------- ore

def ore(b, v):
    sx, sy, sz = ((0.66, 0.56, 0.54), (0.46, 0.40, 0.40))[v]
    flat = 0.3
    part = b.rock((0, 0, sz * flat - 0.05), (sx, sy, sz), npts=(20, 16)[v], flat=flat)
    # ore chunks grow out of the biggest upward and sideways faces, spread apart
    cands = sorted((f for f in part.faces if f.normal.z > -0.05 and f.calc_center_median().z > 0.08),
                   key=lambda f: -f.calc_area() * (1.2 if f.normal.y < 0 else 1.0))
    picked = []
    for f in cands:
        c = f.calc_center_median()
        if all((c - p[0]).length > sx * 0.55 for p in picked):
            picked.append((c.copy(), f.normal.copy()))
        if len(picked) == (5, 4)[v]:
            break
    rng = b.rng
    for i, (c, n) in enumerate(picked):
        r = sx * rng.uniform(0.20, 0.27) * (1.15 if i == 0 else 1.0)
        tilt = Vector((rng.uniform(-.35, .35), rng.uniform(-.35, .35), 0))
        d = (n + Vector((0, 0, 0.25)) + tilt * 0.6).normalized()
        ox, oy = rng.uniform(-0.3, 0.3) * r, rng.uniform(-0.3, 0.3) * r
        shades = (STEEL, STEEL_LT, STEEL_DK, '#E6DCC8')
        b.loft([(0, 0, -0.75 * r, 0.75 * r, 0.6 * r), (0, 0, 0.30 * r, r, 0.8 * r), (ox, oy, 0.85 * r, 0.42 * r, 0.34 * r)],
               STEEL_LT, sides=4, phase=rng.uniform(0, 1.5), caps=(False, True), mat='gloss',
               band=lambda i_, k, o=i: shades[(k + i_ * 2 + o) % 4], m=along(c, d) @ Rz(rng.uniform(0, 6.28)))


# ---------------------------------------------------------------- workbench

def workbench(b, v):
    # end frames: dark trapezoids on wide feet
    for s in (-1, 1):
        b.box((s * 0.70, 0, 0.42), (0.17, 0.84, 0.94), 'grey_dk', bevel=0.035, taper=(1.0, 0.72))
        b.box((s * 0.70, 0, 0.02), (0.25, 0.92, 0.14), 'plum', taper=(0.8, 0.9))
    b.box((0, 0.05, 0.26), (1.36, 0.46, 0.09), 'plum', taper=(1.0, 0.85))                       # stretcher shelf
    # cabinet under the top
    b.box((0, 0.0, 0.74), (1.46, 0.76, 0.30), 'cream', bevel=0.045, taper=1.04)
    b.box((-0.36, -0.385, 0.735), (0.58, 0.05, 0.20), 'orange', taper=(0.96, 1.0))             # drawer
    b.box((-0.36, -0.415, 0.735), (0.26, 0.03, 0.045), 'plum')
    vent = b.box((0.38, -0.385, 0.735), (0.50, 0.04, 0.20), 'grey_dk')                   # vent panel
    for i in range(2):
        b.box((0.30 + 0.16 * i, -0.409, 0.735), (0.05, 0.016, 0.14), 'plum')
    # worktop
    top = b.box((0, 0, 0.94), (1.70, 0.90, 0.12), 'warm_grey', bevel=0.03)
    b.box((0, -0.445, 0.94), (1.50, 0.04, 0.075), 'orange')                              # front edge stripe
    for s in (-1, 1):
        b.box((s * 0.80, -0.38, 0.945), (0.14, 0.18, 0.15), 'orange', taper=(0.75, 0.8))        # corner bumpers
    # back riser with the screen
    b.box((0, 0.345, 1.21), (1.58, 0.20, 0.46), 'cream', bevel=0.05, taper=(0.93, 0.7), slant=(0, 0.03))
    b.box((0, 0.375, 1.445), (1.30, 0.13, 0.06), 'orange', taper=(0.97, 0.8))
    scr = b.box((-0.40, 0.215, 1.215), (0.56, 0.10, 0.36), 'grey_dk', bevel=0.022, rot=Rx(-0.38))
    face = scr.where(lambda f: f.normal.y < -0.8)
    b.inset(face, 0.035, -0.008, inner='cyan', inner_mat='glow_cyan')
    for i, c in enumerate(('orange', 'cream_dk')):                             # buttons under the riser
        b.box((0.02 + 0.10 * i, 0.20, 1.005), (0.06, 0.06, 0.035), c)
    # jointed tool arm
    p0, p1, p2, p3 = Vector((0.56, 0.16, 1.0)), Vector((0.60, 0.26, 1.50)), Vector((0.44, -0.16, 1.66)), Vector((0.38, -0.27, 1.36))
    b.loft([(0, 0, -0.03, 0.13, 0.13), (0, 0, 0.07, 0.12, 0.12), (0, 0, 0.12, 0.08, 0.08)], 'grey_dk', sides=6, m=T(p0),
           band=lambda i, k: 'plum' if i == 0 else None)
    beam(b, p0 + Vector((0, 0, 0.06)), p1, (0.10, 0.10), 'orange')
    b.ball(p1, 0.095, 'grey_dk', sides=6, rings=3)
    beam(b, p1, p2, (0.085, 0.085), 'cream_dk')
    b.ball(p2, 0.085, 'grey_dk', sides=6, rings=3)
    beam(b, p2, p3, (0.07, 0.07), 'orange', ext=0.02)
    d = (p3 - p2).normalized()
    b.loft([(0, 0, -0.03, 0.055, 0.055), (0, 0, 0.03, 0.05, 0.05), (0, 0, 0.10, 0.0, 0.0)], 'amber', sides=5,
           caps=(True, False), mat='glow_amber', m=along(p3, d))
    # things on the bench
    b.box((-0.50, -0.12, 1.09), (0.34, 0.28, 0.22), 'cream_dk', bevel=0.03, rot=Rz(0.28))
    b.box((-0.50, -0.12, 1.11), (0.37, 0.31, 0.06), 'plum', rot=Rz(0.28))
    b.loft([(0, 0, -0.02, 0.085, 0.085), (0, 0, 0.17, 0.085, 0.085), (0, 0, 0.215, 0.05, 0.05), (0, 0, 0.27, 0.05, 0.05)],
           'warm_grey', sides=6, m=T(0.02, -0.22, 1.0), band=lambda i, k: ('orange', 'grey_dk', 'plum')[i])


# ---------------------------------------------------------------- shelter

def shelter(b, v):
    R, N = 2.35, 10
    ca = math.cos(math.pi / N)
    prof = [(-0.05, R), (0.30, R), (1.38, R * 0.90), (2.15, R * 0.63), (2.60, R * 0.30)]   # (z, corner radius)

    def rad(z):
        for (z0, r0), (z1, r1) in zip(prof, prof[1:]):
            if z <= z1:
                return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
        return prof[-1][1]

    def panel(i, k):
        if i == 0:
            return 'grey_dk' if k % 2 else 'plum'
        if i == 1:
            return ('cream', CREAM_2, 'cream', 'cream_dk')[(k * 3) % 4]
        if i == 2:
            return ('cream_dk', 'cream', CREAM_2)[k % 3]
        return ('cream', CREAM_2)[k % 2]
    # phase 0: face k looks toward 18 + 36k degrees, so face 7 looks at -Y (door) and face 2 at +Y (back)
    b.loft([(0, 0, z, r, r) for z, r in prof], 'cream', sides=N, phase=0.0, band=panel)

    def ring(z, h, out, color):
        """A band that stands out of the dome wall and sinks back in above and below."""
        b.loft([(0, 0, z - h * 0.9, rad(z - h * 0.9) - 0.07, rad(z - h * 0.9) - 0.07), (0, 0, z - h * 0.5, rad(z - h * 0.5) + out, rad(z - h * 0.5) + out),
                (0, 0, z + h * 0.5, rad(z + h * 0.5) + out, rad(z + h * 0.5) + out), (0, 0, z + h * 0.9, rad(z + h * 0.9) - 0.07, rad(z + h * 0.9) - 0.07)],
               color, sides=N, phase=0.0, caps=(False, False))
    ring(0.34, 0.26, 0.09, 'orange')
    ring(1.38, 0.13, 0.06, 'warm_grey')
    ring(2.15, 0.11, 0.05, 'warm_grey')
    # top hub
    b.loft([(0, 0, 2.52, 0.80, 0.80), (0, 0, 2.70, 0.80, 0.80), (0, 0, 2.80, 0.66, 0.66), (0, 0, 2.90, 0.42, 0.42)], 'warm_grey', sides=N,
           phase=0.0, band=lambda i, k: ('orange', 'warm_grey', 'grey_dk')[i])

    def wall(k, z):
        """Centre and outward normal of dome face k at height z."""
        a = math.radians(18 + 36 * k)
        u = Vector((math.cos(a), math.sin(a), 0))
        dz = 0.01
        slope = (rad(z + dz) - rad(z - dz)) * ca / (2 * dz)
        n = (u - Vector((0, 0, 1)) * slope).normalized()
        return u * rad(z) * ca + Vector((0, 0, z)), n, u

    # airlock on -Y
    y0, y1 = -1.25, -2.75
    lock = b.box((0, (y0 + y1) / 2, 1.03), (1.72, y0 - y1, 2.16), 'cream_dk', bevel=0.09, taper=(0.86, 1.0))
    front = lock.where(lambda f: f.normal.y < -0.9)
    b.inset(front, 0.15, -0.07, inner='plum', rim='orange')
    dv = [v_.co for f in front if f.is_valid for v_ in f.verts]
    print('SHELTER DOOR panel: x %.2f..%.2f (bottom width %.2f), y %.2f, z %.2f..%.2f' % (
        min(p.x for p in dv), max(p.x for p in dv), max(p.x for p in dv) - min(p.x for p in dv), dv[0].y,
        min(p.z for p in dv), max(p.z for p in dv)))
    b.box((0, y1 + 0.075, 1.02), (0.07, 0.05, 1.56), 'grey_dk')                           # door seam
    b.box((0.30, y1 + 0.07, 1.05), (0.16, 0.06, 0.30), 'warm_grey', taper=(0.8, 1.0))            # door handle plate
    b.box((-0.32, y1 + 0.07, 1.45), (0.30, 0.05, 0.22), 'visor', mat='gloss')              # door window
    b.box((0, y1 - 0.005, 1.985), (0.80, 0.05, 0.085), 'cyan', mat='glow_cyan')            # light strip above the door
    b.box((0, y1 + 0.42, 2.14), (1.30, 1.00, 0.14), 'orange', bevel=0.04, taper=(0.9, 0.95))  # roof plate
    for s in (-1, 1):
        b.box((s * 0.80, y1 + 0.55, 0.95), (0.12, 0.60, 1.30), 'cream', taper=(1.0, 0.7))        # side ribs
    b.box((0, y1 - 0.10, 0.035), (1.40, 0.50, 0.17), 'grey_dk', bevel=0.04, taper=(0.9, 0.75), slant=(0, 0.06))   # step
    b.box((0, y1 - 0.08, 0.125), (1.00, 0.26, 0.03), 'orange')

    # portholes
    for k in (9, 5, 1):
        c, n, u = wall(k, 0.92)
        m = along(c, n)
        b.loft([(0, 0, -0.10, 0.40, 0.40), (0, 0, 0.07, 0.40, 0.40), (0, 0, 0.11, 0.30, 0.30)], 'orange', sides=8, m=m,
               band=lambda i, k_: 'grey_dk' if i == 1 else None)
        b.loft([(0, 0, 0.02, 0.25, 0.25), (0, 0, 0.125, 0.25, 0.25)], 'cyan', sides=8, caps=(False, True), mat='glow_cyan', m=m)

    # landing feet at four corners of the dome
    for deg in (36, 144, 216, 324):
        a = math.radians(deg)
        u = Vector((math.cos(a), math.sin(a), 0))
        hipp, foot = u * (rad(1.0) - 0.05) + Vector((0, 0, 1.0)), u * (R + 0.30) + Vector((0, 0, 0.20))
        beam(b, hipp, foot, (0.30, 0.26), 'warm_grey', bevel=0.045, ext=0.06)
        b.box(hipp + u * 0.10, (0.40, 0.40, 0.34), 'orange', bevel=0.06, rot=Rz(a))        # shoulder block
        b.loft([(0, 0, -0.05, 0.44, 0.44), (0, 0, 0.10, 0.44, 0.44), (0, 0, 0.24, 0.26, 0.26)], 'grey_dk', sides=6,
               m=T(foot.x, foot.y, 0) @ Rz(a), band=lambda i, k: 'plum' if i == 0 else None)

    # back: oxygen tank and vent box
    c, n, u = wall(2, 0.3)
    ty = c.y + 0.24
    b.loft([(0, 0, -0.05, 0.30, 0.30), (0, 0, 0.10, 0.36, 0.36), (0, 0, 1.25, 0.36, 0.36), (0, 0, 1.45, 0.24, 0.24), (0, 0, 1.58, 0.10, 0.10)],
           'cream', sides=8, m=T(0.48, ty, 0), band=lambda i, k: ('grey_dk', 'cream' if k % 2 else CREAM_2, 'orange', 'warm_grey')[i])
    b.box((0.48, ty - 0.22, 1.08), (0.86, 0.50, 0.12), 'grey_dk')             # strap holding the tank to the wall
    beam(b, (0.48, ty, 1.52), (0.30, ty - 0.62, 1.62), (0.09, 0.09), 'grey_dk')           # feed pipe into the dome
    ventb = b.box((-0.52, c.y + 0.05, 0.62), (0.80, 0.62, 0.74), 'warm_grey', bevel=0.06, taper=(0.9, 0.8))
    b.inset(ventb.where(lambda f: f.normal.y > 0.9), 0.07, -0.04, inner='plum', rim='grey_dk')
    b.box((-0.52, c.y + 0.02, 1.01), (0.56, 0.44, 0.10), 'orange', bevel=0.025)

    # antenna, off centre on the hub
    ax, ay = 0.34, 0.22
    b.box((ax, ay, 2.93), (0.26, 0.26, 0.20), 'grey_dk', bevel=0.04, taper=0.7)
    b.box((ax, ay, 3.30), (0.06, 0.06, 0.70), 'grey_dk')
    b.box((ax, ay, 3.36), (0.16, 0.16, 0.05), 'orange')
    b.ball((ax, ay, 3.68), 0.09, 'amber', sides=6, rings=3, mat='glow_amber')
    # small dish beside it
    b.loft([(0, 0, -0.06, 0.05, 0.05), (0, 0, 0.10, 0.07, 0.07), (0, 0, 0.20, 0.30, 0.30)], 'cream_dk', sides=6, caps=(True, True),
           m=along((-0.38, -0.10, 2.88), (-0.45, -0.5, 1.0)), band=lambda i, k: 'grey_dk' if i == 0 else None)


# ---------------------------------------------------------------- hand tools

def pickaxe(b, v):
    b.loft([(0, 0, -0.115, 0.028, 0.032), (0, 0, -0.09, 0.040, 0.045), (0, 0, 0.10, 0.034, 0.039), (0, 0, 0.125, 0.027, 0.031),
            (0, 0, 0.60, 0.025, 0.029)], 'grey_dk', sides=6, band=lambda i, k: ('orange', 'plum', 'plum', 'grey_dk')[i])
    b.loft([(0, 0, 0.47, 0.036, 0.042), (0, 0, 0.50, 0.046, 0.054), (0, 0, 0.585, 0.046, 0.054)], 'orange', sides=6)
    # head: a four-sided spike along -Y with a short blunt back
    b.loft([(0, -0.012, -0.13, 0.024, 0.038), (0, 0.0, -0.06, 0.040, 0.058), (0, 0.0, 0.07, 0.040, 0.058),
            (0, -0.025, 0.21, 0.024, 0.036), (0, -0.085, 0.31, 0, 0)], STEEL, sides=4, phase=0.0, mat='gloss',
           m=T(0, 0, 0.60) @ Rx(math.pi / 2), band=lambda i, k: (STEEL_DK, STEEL, STEEL_LT, STEEL)[(i + k) % 4])


def blaster(b, v):
    b.box((0, 0.025, -0.02), (0.052, 0.075, 0.16), 'plum', bevel=0.014, slant=(0, -0.04))             # grip
    b.box((0, -0.055, 0.105), (0.080, 0.29, 0.115), 'cream', bevel=0.022, taper=(0.8, 0.92))          # body
    b.box((0, 0.045, 0.108), (0.092, 0.055, 0.125), 'orange')                                         # stripe band
    b.box((0, -0.06, 0.168), (0.03, 0.17, 0.022), 'orange')                                           # top rail
    m = T(0, -0.17, 0.10) @ Rx(math.pi / 2)
    b.loft([(0, 0, 0, 0.040, 0.040), (0, 0, 0.09, 0.050, 0.050), (0, 0, 0.125, 0.036, 0.036)], 'grey_dk', sides=6,
           caps=(False, True), m=m, band=lambda i, k: 'plum' if i == 1 else None)
    b.loft([(0, 0, 0.10, 0.024, 0.024), (0, 0, 0.142, 0.024, 0.024)], 'cyan', sides=6, caps=(False, True), mat='glow_cyan', m=m)
    b.box((0.041, -0.07, 0.10), (0.02, 0.085, 0.04), 'cyan', mat='glow_cyan')                         # energy cell
    beam(b, (0, -0.105, 0.055), (0, -0.02, -0.035), (0.018, 0.018), 'grey_dk', ext=0.02)              # trigger guard


MODELS = [  # name, builder, variant, triangle budget, shade settings, render (camera target z, distance, lift)
    ('ore_0', ore, 0, 160, dict(ao=0.7, fade=0.25, ao_dist=0.5), (0.3, 2.5, 0)),
    ('ore_1', ore, 1, 160, dict(ao=0.7, fade=0.25, ao_dist=0.4), (0.22, 1.9, 0)),
    ('workbench', workbench, 0, 700, dict(ao=0.75, fade=0.22, ao_dist=0.45), (0.85, 4.3, 0)),
    ('shelter', shelter, 0, 1600, dict(ao=0.75, fade=0.22, ao_dist=0.9), (1.5, 11.5, 0)),
    ('pickaxe', pickaxe, 0, 120, dict(ao=0.6, fade=0.0, ao_dist=0.08, ground=False), (0.57, 1.6, 0.3)),
    ('blaster', blaster, 0, 180, dict(ao=0.6, fade=0.0, ao_dist=0.06, ground=False), (0.36, 0.95, 0.3)),
]

results = []
for name, fn, v, budget, shade_kw, (tz, dist, lift) in MODELS:
    if ONLY and name not in ONLY:
        continue
    coll = kit.clean_scene()
    b = kit.Builder(name, seed=70 + v * 13 + len(name))
    fn(b, v)
    ob = b.finish(coll, **shade_kw)
    me = ob.data
    isl = integrity.islands_of(me)
    bad, co = integrity.floating(me, isl)
    nfloat = sum(len(c) for c in bad)
    used = {i for p in me.polygons for i in p.vertices}
    lo = [min(c[i] for c in co) for i in range(3)]
    hi = [max(c[i] for c in co) for i in range(3)]
    for comp in bad:
        for i in comp:
            vs = {x for f in isl[i] for x in me.polygons[f].vertices}
            cen = sum((co[x] for x in vs), Vector()) / len(vs)
            print('  FLOATING part in %s: centre (%.2f, %.2f, %.2f), %d faces' % (name, cen.x, cen.y, cen.z, len(isl[i])))
    for o in bpy.data.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(OUT, name + '.glb')
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_copyright='Beyound-U · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0', export_apply=True,
                              export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_yup=True)
    tris = kit.tri_count(ob)
    results.append('MODEL %-10s %4d tris (budget %d%s) %3.0f KB  parts %d  floating %d  loose verts %d  materials %d  '
                   'size %.2f x %.2f x %.2f  min (%.2f, %.2f, %.2f) max (%.2f, %.2f, %.2f)'
                   % (name, tris, budget, '' if tris <= budget else ' OVER', os.path.getsize(path) / 1024, len(isl), nfloat,
                      len(me.vertices) - len(used), len(me.materials), hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], *lo, *hi))
    if RENDERS:
        os.makedirs(RENDERS, exist_ok=True)
        ob.location.z = lift
        kit.studio_floor(coll)
        kit.stage(coll, mist=(60, 400))
        cam = kit.camera(coll, (0, -5, 1), (0, 0, tz), lens=50)
        for tag, az, el in (('', 32, 16), ('_back', 205, 20)):
            a, e = math.radians(az), math.radians(el)
            cam.location = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist + Vector((0, 0, tz))
            kit.look_at(cam, (0, 0, tz))
            kit.render(os.path.join(RENDERS, name + tag + '.png'), res=(800, 800), samples=32)
for r in results:
    print(r)
