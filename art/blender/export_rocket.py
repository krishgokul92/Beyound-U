# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Build, check, export and render the one-person lander rocket.
blender -b --factory-startup -P export_rocket.py -- <out_dir> [render_dir | norender]

rocket.glb  one object, origin on the ground at the centre, +Z up, front (the hatch) facing -Y.
Checked for floating parts with integrity.py before export."""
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
RENDERS = None if ARGS[1:2] == ['norender'] else (ARGS[1] if len(ARGS) > 1 else os.path.join(HERE, '..', 'renders', 'buildings'))
os.makedirs(OUT, exist_ok=True)

CREAM_2 = '#E0CDB2'                     # a second cream for panel variation (as on the shelter)
BUDGET = 1500
N = 8
CA = math.cos(math.pi / N)              # corner radius -> flat (face) radius
FOOT_R = 1.85                           # the four foot pads sit on a circle of this radius
PAD_R = 0.46
SINK = 0.04                             # how far ground-touching parts go into the ground

# hull profile: (z, corner radius). Two rings at one height make a panel-line step.
PROF = [(0.72, 0.80), (0.95, 1.16), (1.30, 1.26),             # engine section
        (1.30, 1.37), (1.62, 1.37), (1.67, 1.28),             # orange band above the engines
        (3.30, 1.28), (3.35, 1.19),                           # lower body, step
        (4.75, 1.13), (5.50, 0.80),                           # upper body, shoulder
        (5.50, 0.88), (5.80, 0.82), (5.84, 0.74),             # orange band below the nose
        (6.55, 0.38), (6.80, 0.20)]                           # nose cone, blunt tip


def rad(z):
    """Corner radius of the hull skin at height z (ignoring the raised bands)."""
    pts = [(0.72, 0.80), (0.95, 1.16), (1.30, 1.26), (1.67, 1.28), (3.30, 1.28), (3.35, 1.19), (4.75, 1.13),
           (5.50, 0.80), (5.84, 0.74), (6.55, 0.38), (6.80, 0.20)]
    for (z0, r0), (z1, r1) in zip(pts, pts[1:]):
        if z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return pts[-1][1]


def face_dir(k):
    """Outward direction of hull face k. Face 5 looks at -Y, 1 at +Y, 7 at +X, 3 at -X."""
    a = math.radians(45 * (k + 1))
    return Vector((math.cos(a), math.sin(a), 0)), a


def wall(k, z):
    """Centre and outward normal of hull face k at height z."""
    u, a = face_dir(k)
    dz = 0.01
    slope = (rad(z + dz) - rad(z - dz)) * CA / (2 * dz)
    n = (u - Vector((0, 0, 1)) * slope).normalized()
    return u * rad(z) * CA + Vector((0, 0, z)), n, u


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


INFO = {}


def rocket(b):
    # ---- hull: one loft, bands and steps built in
    def panel(i, k):
        if i == 0:
            return 'plum'
        if i == 1:
            return 'grey_dk' if k % 2 else 'plum'
        if i in (2, 3):
            return 'orange'
        if i == 4:
            return 'orange_dk'
        if i == 5:
            return ('cream', CREAM_2, 'cream', 'cream_dk')[(k * 3) % 4]
        if i == 6:
            return 'cream_dk'
        if i == 7:
            return (CREAM_2, 'cream', 'cream_dk', 'cream')[(k * 3 + 1) % 4]
        if i == 8:
            return ('cream', CREAM_2)[k % 2]
        if i in (9, 10):
            return 'orange'
        if i == 11:
            return 'orange_dk'
        if i == 12:
            return ('cream', CREAM_2, 'cream', 'cream_dk')[k % 4]
        return 'warm_grey'
    b.loft([(0, 0, z, r, r) for z, r in PROF], 'cream', sides=N, band=panel)

    # ---- engines: one big bell and four small ones, each with a glowing lip
    b.loft([(0, 0, 0.84, 0.24, 0.24), (0, 0, 0.62, 0.34, 0.34), (0, 0, 0.26, 0.50, 0.50)], 'grey_dk', sides=8,
           caps=(False, True), band=lambda i, k: 'plum' if i == 0 else None)
    b.loft([(0, 0, 0.34, 0.41, 0.41), (0, 0, 0.21, 0.45, 0.45)], 'amber', sides=8, caps=(False, True), mat='glow_amber')
    for deg in (0, 90, 180, 270):
        a = math.radians(deg)
        m = T(math.cos(a) * 0.62, math.sin(a) * 0.62, 0)
        b.loft([(0, 0, 0.84, 0.13, 0.13), (0, 0, 0.40, 0.27, 0.27)], 'plum', sides=6, caps=(False, True), m=m)
        b.loft([(0, 0, 0.46, 0.20, 0.20), (0, 0, 0.35, 0.23, 0.23)], 'amber', sides=6, caps=(False, True), mat='glow_amber', m=m)

    # ---- landing legs on the diagonals
    for k in (0, 2, 4, 6):
        u, a = face_dir(k)
        hip = u * (rad(2.35) * CA - 0.08) + Vector((0, 0, 2.35))
        foot = u * FOOT_R + Vector((0, 0, 0.22))
        beam(b, hip, foot, (0.36, 0.30), 'grey_dk', bevel=0.055, ext=0.06)
        b.box(hip + u * 0.12, (0.52, 0.50, 0.40), 'orange', rot=Rz(a), taper=(0.8, 0.85))        # shoulder block
        beam(b, u * 0.88 + Vector((0, 0, 1.02)), foot + Vector((0, 0, 0.10)) - u * 0.10, (0.20, 0.20), 'plum', ext=0.05)   # brace
        b.loft([(0, 0, -SINK, PAD_R, PAD_R), (0, 0, 0.10, PAD_R, PAD_R), (0, 0, 0.27, 0.28, 0.28)], 'grey_dk', sides=6,
               m=T(foot.x, foot.y, 0) @ Rz(a), band=lambda i, k_: 'plum' if i == 0 else None)

    # ---- hatch on -Y
    fy = -rad(2.4) * CA                                   # the hull face
    y1 = fy - 0.17                                        # front of the hatch frame
    frame = b.box((0, fy + 0.02, 2.42), (0.96, 0.38, 1.40), 'cream_dk', bevel=0.06, taper=(0.88, 1.0))
    front = frame.where(lambda f: f.normal.y < -0.9)
    b.inset(front, 0.09, -0.05, inner='plum', rim='orange')
    dv = [v.co for f in front if f.is_valid for v in f.verts]
    INFO['hatch'] = 'door panel x %.2f..%.2f, y %.2f, z %.2f..%.2f' % (
        min(p.x for p in dv), max(p.x for p in dv), dv[0].y, min(p.z for p in dv), max(p.z for p in dv))
    b.box((-0.10, y1 + 0.035, 2.72), (0.26, 0.05, 0.20), 'visor', mat='gloss')             # door window
    b.box((0.16, y1 + 0.035, 2.30), (0.10, 0.06, 0.24), 'warm_grey', taper=(0.8, 1.0))     # handle plate
    b.box((0, fy - 0.06, 3.20), (0.98, 0.50, 0.13), 'orange', taper=(0.9, 0.9))            # hood
    b.box((0, fy - 0.30, 3.19), (0.66, 0.06, 0.075), 'cyan', mat='glow_cyan')              # light strip above the hatch
    b.box((0, fy - 0.26, 1.68), (0.96, 0.62, 0.13), 'grey_dk', taper=(0.92, 0.9))          # sill
    # boarding steps: a steep plank with wide treads
    p0, p1 = Vector((0, fy - 0.42, 1.66)), Vector((0, -2.16, 0.005))
    beam(b, p0, p1, (0.56, 0.11), 'grey_dk', ext=0.03)
    d = p1 - p0
    for t in (0.14, 0.38, 0.62, 0.86):
        c = p0 + d * t
        b.box((0, c.y - 0.03, c.z + 0.02), (0.72, 0.22, 0.085), 'orange')
    INFO['steps'] = 'steps from y %.2f z %.2f to y %.2f on the ground' % (p0.y, p0.z, p1.y)

    # ---- cockpit porthole, high on -Y
    c, n, u = wall(5, 4.30)
    m = along(c, n)
    b.loft([(0, 0, -0.10, 0.40, 0.40), (0, 0, 0.07, 0.40, 0.40), (0, 0, 0.11, 0.30, 0.30)], 'orange', sides=8, m=m,
           band=lambda i, k_: 'grey_dk' if i == 1 else None)
    b.loft([(0, 0, 0.02, 0.25, 0.25), (0, 0, 0.125, 0.25, 0.25)], 'cyan', sides=8, caps=(False, True), mat='glow_cyan', m=m)
    INFO['porthole'] = 'porthole centre (%.2f, %.2f, %.2f)' % tuple(c)

    # ---- fuel pods strapped to +X, -X and +Y
    for k in (7, 3, 1):
        u, a = face_dir(k)
        cr = rad(2.5) * CA + 0.22
        b.loft([(0, 0, 1.76, 0.20, 0.20), (0, 0, 1.92, 0.36, 0.36), (0, 0, 3.10, 0.36, 0.36), (0, 0, 3.26, 0.31, 0.31),
                (0, 0, 3.72, 0.09, 0.09)], 'cream', sides=6, m=T(u * cr) @ Rz(a),
               band=lambda i, k_: ('grey_dk', 'cream' if k_ % 2 else CREAM_2, 'warm_grey', 'orange')[i])
        for z in (2.18, 2.86):
            b.box(u * (cr - 0.02) + Vector((0, 0, z)), (0.84, 0.80, 0.12), 'grey_dk', rot=Rz(a))    # strap clamps

    # ---- panel detail on the upper body
    c, n, u = wall(1, 4.15)                                                                 # vent on the back
    vent = b.box(c, (0.56, 0.60, 0.16), 'warm_grey', rot=along((0, 0, 0), n) @ Rz(math.pi / 2), taper=0.85)
    b.inset(vent.where(lambda f: f.normal.y > 0.8), 0.07, -0.03, inner='plum', rim='grey_dk')
    for k in (3, 7):                                                                        # service plates on the sides
        c, n, u = wall(k, 4.0)
        b.box(c, (0.50, 0.66, 0.10), 'cream_dk', rot=along((0, 0, 0), n), taper=0.85)
        b.box(c + n * 0.045 + Vector((0, 0, 0.12)), (0.10, 0.44, 0.05), 'orange', rot=along((0, 0, 0), n))

    # ---- antenna on the nose, off centre, and a small dish on the shoulder
    ax, ay = 0.05, 0.04
    b.box((ax, ay, 6.84), (0.22, 0.22, 0.18), 'grey_dk', taper=0.7)
    b.box((ax, ay, 7.14), (0.06, 0.06, 0.56), 'grey_dk')
    b.box((ax, ay, 7.14), (0.15, 0.15, 0.05), 'orange')
    b.ball((ax, ay, 7.45), 0.09, 'amber', sides=6, rings=3, mat='glow_amber')
    c, n, u = wall(2, 5.12)
    b.loft([(0, 0, -0.08, 0.05, 0.05), (0, 0, 0.12, 0.07, 0.07), (0, 0, 0.26, 0.38, 0.38)], 'cream', sides=6,
           m=along(c, n + Vector((0, 0, 0.9))), band=lambda i, k_: 'grey_dk' if i == 0 else None)


coll = kit.clean_scene()
b = kit.Builder('rocket', seed=91)
rocket(b)
ob = b.finish(coll, ao=0.75, fade=0.22, ao_dist=0.9)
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
        print('  FLOATING part in rocket: centre (%.2f, %.2f, %.2f), %d faces' % (cen.x, cen.y, cen.z, len(isl[i])))
glow = sum(p.area for p in me.polygons if me.materials[p.material_index].name.startswith('glow'))
total = sum(p.area for p in me.polygons)
for o in bpy.data.objects:
    o.select_set(o is ob)
bpy.context.view_layer.objects.active = ob
path = os.path.join(OUT, 'rocket.glb')
bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_copyright='Beyound-U · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0', export_apply=True,
                          export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_yup=True)
tris = kit.tri_count(ob)
report = ['MODEL rocket %d tris (budget %d%s) %.0f KB  parts %d  floating %d  loose verts %d  materials %d (%s)'
          % (tris, BUDGET, '' if tris <= BUDGET else ' OVER', os.path.getsize(path) / 1024, len(isl), nfloat,
             len(me.vertices) - len(used), len(me.materials), ', '.join(m.name for m in me.materials)),
          '  size %.2f x %.2f x %.2f  min (%.2f, %.2f, %.2f) max (%.2f, %.2f, %.2f)'
          % (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], *lo, *hi),
          '  foot pads on a circle of radius %.2f (pad radius %.2f, %.2f across the legs), sunk %.2f'
          % (FOOT_R, PAD_R, 2 * (FOOT_R + PAD_R), SINK),
          '  glow area %.1f%%' % (100 * glow / total)] + ['  ' + v for v in INFO.values()]
if RENDERS:
    os.makedirs(RENDERS, exist_ok=True)
    kit.studio_floor(coll)
    kit.stage(coll, mist=(60, 400))
    tz, dist = 3.7, 14.0
    cam = kit.camera(coll, (0, -5, 1), (0, 0, tz), lens=50)
    for tag, az, el in (('', 32, 14), ('_back', 205, 18)):
        a, e = math.radians(az), math.radians(el)
        cam.location = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist + Vector((0, 0, tz))
        kit.look_at(cam, (0, 0, tz))
        kit.render(os.path.join(RENDERS, 'rocket' + tag + '.png'), res=(800, 800), samples=32)
for r in report:
    print(r)
