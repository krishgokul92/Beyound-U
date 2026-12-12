# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Build, check, export and render the one-person landing pod (the player's arrival capsule).
blender -b --factory-startup -P export_pod.py -- <out_dir> [render_dir | norender]

pod.glb  one object, origin on the ground at the centre, +Z up, front (the open hatch) facing -Y.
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

CREAM_2 = '#E0CDB2'                     # second cream for panel variation (as on the shelter and rocket)
SCORCH = '#8A3E2C'                      # burnt streak on the heat shield
BUDGET = 900
N = 8
CA = math.cos(math.pi / N)              # corner radius -> flat (face) radius
FOOT_R = 1.10                           # the three foot pads sit on a circle of this radius
PAD_R = 0.22
SINK = 0.04                             # how far ground-touching parts go into the ground
LEGS = (90, 210, 330)                   # leg directions in degrees; the hatch (270) sits between the front two

# hull profile: (z, corner radius). Two rings at one height make a panel-line step.
PROF = [(0.30, 0.62), (0.42, 0.95), (0.70, 0.89),             # heat shield skirt
        (0.70, 0.96), (0.86, 0.96), (0.86, 0.90),             # orange band
        (1.46, 0.77), (1.50, 0.72),                           # lower panels, step
        (1.95, 0.63), (2.14, 0.49), (2.27, 0.30)]             # upper panels, rounded-off blunt top
SKIN = [(0.30, 0.62), (0.42, 0.95), (0.70, 0.89), (0.86, 0.90), (1.46, 0.77), (1.50, 0.72),
        (1.95, 0.63), (2.14, 0.49), (2.27, 0.30)]
TOP = 2.27


def rad(z):
    """Corner radius of the hull skin at height z (ignoring the raised band)."""
    for (z0, r0), (z1, r1) in zip(SKIN, SKIN[1:]):
        if z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return SKIN[-1][1]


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


def pod(b):
    # ---- hull: one loft, scorched skirt, orange band, cream panels, blunt top
    def panel(i, k):
        if i == 0:
            return SCORCH if k == 6 else 'plum'
        if i == 1:
            return 'orange_dk' if k in (0, 4) else (SCORCH if k in (1, 6) else ('grey_dk', 'plum')[k % 2])
        if i in (2, 3):
            return 'orange'
        if i == 4:
            return 'orange_dk'
        if i == 5:
            return ('cream', CREAM_2, 'cream_dk', 'cream')[(k * 3) % 4]
        if i == 6:
            return 'cream_dk'
        if i == 7:
            return (CREAM_2, 'cream', 'cream', 'cream_dk')[(k * 3 + 1) % 4]
        if i == 8:
            return ('cream_dk', CREAM_2)[k % 2]
        return 'warm_grey'
    hull = b.loft([(0, 0, z, r, r) for z, r in PROF], 'grey_dk', sides=N, band=panel)
    b.paint(hull.where(lambda f: f.normal.z > 0.99 and f.calc_center_median().z > 2), 'grey_dk')    # top cap
    b.paint(hull.where(lambda f: f.normal.z < -0.99), 'plum')                                        # heat shield base

    # ---- three splayed landing legs
    for deg in LEGS:
        a = math.radians(deg)
        u = Vector((math.cos(a), math.sin(a), 0))
        hip = u * (rad(1.14) * CA - 0.07) + Vector((0, 0, 1.14))
        foot = u * FOOT_R + Vector((0, 0, 0.14))
        beam(b, hip, foot, (0.18, 0.16), 'grey_dk', bevel=0.03, ext=0.05)
        b.box(hip + u * 0.07, (0.30, 0.30, 0.26), 'orange', rot=Rz(a), taper=(0.8, 0.85))          # hip block
        knee = hip.lerp(foot, 0.62)
        beam(b, u * 0.42 + Vector((0, 0, 0.42)), knee, (0.11, 0.11), 'plum', ext=0.04)              # brace
        b.loft([(0, 0, -SINK, PAD_R, PAD_R), (0, 0, 0.07, PAD_R, PAD_R), (0, 0, 0.16, 0.13, 0.13)], 'grey_dk',
               sides=6, caps=(False, True), m=T(foot.x, foot.y, 0) @ Rz(a), band=lambda i, k_: 'plum' if i == 0 else None)

    # ---- hatch collar on -Y, door open
    fy = -rad(1.15) * CA
    frame = b.box((0, -0.86, 1.15), (0.80, 0.44, 0.86), 'cream_dk', bevel=0.05, taper=(0.9, 1.0), slant=(0, 0.16))
    front = frame.where(lambda f: f.normal.y < -0.8)
    b.inset(front, 0.09, -0.14, inner='plum', rim='grey_dk')
    dv = [v.co for f in front if f.is_valid for v in f.verts]
    ztop = max(p.z for p in dv)
    ytop = max((p for p in dv), key=lambda p: p.z).y
    INFO['doorway'] = 'doorway x %.2f..%.2f, z %.2f..%.2f' % (min(p.x for p in dv), max(p.x for p in dv),
                                                             min(p.z for p in dv), ztop)
    b.box((0, ytop - 0.01, ztop - 0.09), (0.46, 0.08, 0.06), 'cyan', mat='glow_cyan')               # interior light strip
    b.box((0, -0.93, 1.62), (0.90, 0.40, 0.12), 'orange', taper=(0.9, 0.85), slant=(0, 0.05))        # hood over the hatch
    # the door panel, hinged at the sill and lying open as a ramp
    p0, p1 = Vector((0, -1.04, 0.77)), Vector((0, -1.92, 0.0))
    ramp = beam(b, p0, p1, (0.66, 0.08), 'cream', bevel=0.025, ext=0.03)
    b.paint(ramp.where(lambda f: f.normal.z > 0.5), 'grey_dk')
    d = p1 - p0
    nrm = Vector((0, -d.z, d.y)).normalized()                 # ramp top normal (points up and forward)
    if nrm.z < 0:
        nrm = -nrm
    for t in (0.35, 0.70):
        c = p0 + d * t + nrm * 0.04
        b.box(c, (0.56, 0.06, 0.11), 'orange', rot=d.to_track_quat('Z', 'Y').to_matrix().to_4x4())
    for x in (-0.25, 0.25):                                   # hinges
        b.box((x, -1.05, 0.76), (0.12, 0.14, 0.12), 'orange_dk')
    end = p1 + d.normalized() * 0.03
    INFO['ramp'] = 'ramp from y %.2f z %.2f to its end at y %.2f z %.2f (x %.2f..%.2f)' % (
        p0.y, p0.z, end.y, end.z, -0.33, 0.33)

    # ---- round porthole, front right
    c, n, u = wall(6, 1.74)
    m = along(c, n)
    b.loft([(0, 0, -0.08, 0.23, 0.23), (0, 0, 0.05, 0.23, 0.23), (0, 0, 0.08, 0.17, 0.17)], 'orange', sides=8, m=m,
           caps=(False, True), band=lambda i, k_: 'grey_dk' if i == 1 else None)
    b.loft([(0, 0, 0.02, 0.15, 0.15), (0, 0, 0.095, 0.15, 0.15)], 'cyan', sides=8, caps=(False, True), mat='glow_cyan', m=m)
    INFO['porthole'] = 'porthole centre (%.2f, %.2f, %.2f)' % tuple(c)

    # ---- folded parachute pack on the top, strapped down
    b.loft([(0.04, -0.02, TOP - 0.06, 0.24, 0.20), (0.04, -0.02, TOP + 0.08, 0.27, 0.23), (0.04, -0.02, TOP + 0.17, 0.17, 0.14)],
           'orange_dk', sides=8, caps=(False, True), band=lambda i, k_: ('orange_dk', 'orange')[i] if k_ % 2 else 'orange_dk')
    b.box((0.04, -0.02, TOP + 0.10), (0.10, 0.52, 0.16), 'grey_dk', taper=(1.0, 0.75))               # strap

    # ---- antenna mast with the amber beacon, on the back-left shoulder
    u, a = face_dir(2)
    base = u * 0.36 + Vector((0, 0, 2.12))
    b.box(base, (0.20, 0.20, 0.24), 'grey_dk', rot=Rz(a), taper=0.7)
    b.box(base + Vector((0, 0, 0.72)), (0.065, 0.065, 1.30), 'grey_dk', rot=Rz(a), taper=0.7)
    b.box(base + Vector((0, 0, 0.62)), (0.15, 0.15, 0.06), 'orange', rot=Rz(a))
    b.box(base + Vector((0, 0, 1.12)), (0.24, 0.05, 0.04), 'orange', rot=Rz(a))                     # crossbar
    beacon = base + Vector((0, 0, 1.42))
    b.ball(beacon, 0.11, 'amber', sides=6, rings=3, mat='glow_amber')
    INFO['beacon'] = 'beacon centre (%.2f, %.2f, %.2f), top %.2f' % (beacon.x, beacon.y, beacon.z, beacon.z + 0.11)

    # ---- back and side detail
    c, n, u = wall(1, 1.78)                                                                   # vent on the back
    vent = b.box(c, (0.40, 0.34, 0.12), 'warm_grey', rot=along((0, 0, 0), n), taper=0.85)
    b.inset(vent.where(lambda f: f.normal.dot(n) > 0.8), 0.05, -0.03, inner='plum', rim='grey_dk')
    for k in (3, 0):                                                                          # thruster blocks
        c, n, u = wall(k, 1.82)
        b.box(c, (0.20, 0.24, 0.18), 'grey_dk', rot=along((0, 0, 0), n), taper=0.75)


coll = kit.clean_scene()
b = kit.Builder('pod', seed=37)
pod(b)
ob = b.finish(coll, ao=0.75, fade=0.22, ao_dist=0.6)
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
        print('  FLOATING part in pod: centre (%.2f, %.2f, %.2f), %d faces' % (cen.x, cen.y, cen.z, len(isl[i])))
glow = sum(p.area for p in me.polygons if me.materials[p.material_index].name.startswith('glow'))
total = sum(p.area for p in me.polygons)
reach = max(math.hypot(c.x, c.y) for c in co)
legr = max(math.hypot(c.x, c.y) for c in co if not (c.y < -1.0 and abs(c.x) < 0.4))   # body and legs, not the ramp
for o in bpy.data.objects:
    o.select_set(o is ob)
bpy.context.view_layer.objects.active = ob
path = os.path.join(OUT, 'pod.glb')
bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_copyright='Beyound-U · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0', export_apply=True,
                          export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_yup=True)
tris = kit.tri_count(ob)
report = ['MODEL pod %d tris (budget %d%s) %.0f KB  parts %d  floating %d  loose verts %d  materials %d (%s)'
          % (tris, BUDGET, '' if tris <= BUDGET else ' OVER', os.path.getsize(path) / 1024, len(isl), nfloat,
             len(me.vertices) - len(used), len(me.materials), ', '.join(m.name for m in me.materials)),
          '  size %.2f x %.2f x %.2f  min (%.2f, %.2f, %.2f) max (%.2f, %.2f, %.2f)'
          % (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], *lo, *hi),
          '  foot pads on a circle of radius %.2f (pad radius %.2f), sunk %.2f; body+legs reach radius %.2f, all parts %.2f'
          % (FOOT_R, PAD_R, SINK, legr, reach),
          '  glow area %.1f%%' % (100 * glow / total)] + ['  ' + v for v in INFO.values()]
if RENDERS:
    os.makedirs(RENDERS, exist_ok=True)
    kit.studio_floor(coll)
    kit.stage(coll, mist=(60, 400))
    tz, dist = 1.5, 8.2
    cam = kit.camera(coll, (0, -5, 1), (0, 0, tz), lens=50)
    for tag, az, el in (('', 32, 14), ('_back', 205, 18)):
        a, e = math.radians(az), math.radians(el)
        cam.location = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist + Vector((0, 0, tz))
        kit.look_at(cam, (0, 0, tz))
        kit.render(os.path.join(RENDERS, 'pod' + tag + '.png'), res=(800, 800), samples=32)
for r in report:
    print(r)
