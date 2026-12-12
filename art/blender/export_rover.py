# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Build, check, export and render the six-wheeled rover.
blender -b --factory-startup -P export_rover.py -- <out_dir> [render_dir | norender]

One file, rover.glb, with separate objects: `body` (origin on the ground at the centre) and
`wheel_L1` .. `wheel_R3` (1 = front), each with its origin at the wheel centre on its axle so the
game spins it about its local X axis. +Z up, front facing -Y, L is +X (same as the astronaut).
Body and wheels are checked for floating parts with integrity.py, and every wheel hub is measured
against its axle stub, before export."""
import math, os, sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit
from kit import T, Rx, Ry, Rz

_argv = sys.argv
sys.argv = ['integrity', '--']          # integrity.py checks the models named on its command line; name none
import integrity
sys.argv = _argv

CREAM_2 = '#E0CDB2'                     # a second cream for panel variation (as on the shelter)

# ---- layout (metres)
WHEEL_R, WHEEL_W = 0.38, 0.30           # tyre radius at its corners, tyre width
WHEEL_X, WHEEL_Z = 0.78, 0.35           # wheel centre: sideways from the middle, height (tyre sinks 3 cm)
WHEEL_Y = (-0.86, 0.0, 0.86)            # front, middle, rear
FLOOR_Z = 0.22                          # cockpit floor: the seated driver's soles rest here
SEAT = Vector((0.0, 0.20, 0.58))        # centre of the seat cushion's top face
YOKE = Vector((0.0, -0.305, 1.01))      # middle of the yoke bar; the grips are at x = +-GRIP_X
GRIP_X = 0.285
BODY_TRIS, WHEEL_TRIS = 1300, 105


def beam(b, p0, p1, w, color, bevel=0.0, ext=0.03, **kw):
    """A box running from p0 to p1, a little longer at both ends so it sinks into what it joins."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    w = w if isinstance(w, tuple) else (w, w)
    return b.box((p0 + p1) / 2, (w[0], w[1], d.length + 2 * ext), color, rot=rot, bevel=bevel, **kw)


def polys_of(part):
    return [[v.co.copy() for v in f.verts] for f in part.faces if f.is_valid]


# ---------------------------------------------------------------- body

def body(b):
    """Returns the axle stubs as lists of polygons, keyed by wheel name, for the hub check."""
    hp = math.pi / 2
    # chassis pan and bumpers
    b.box((0, 0, 0.17), (0.98, 2.46, 0.10), 'plum', taper=(1.04, 1.0))
    b.box((0, -1.25, 0.25), (0.98, 0.13, 0.13), 'plum', taper=(0.94, 0.8))
    b.box((0, 1.27, 0.25), (0.98, 0.10, 0.13), 'plum', taper=(0.94, 0.8))
    for s in (-1, 1):
        b.box((s * 0.36, -1.285, 0.25), (0.16, 0.08, 0.16), 'orange', taper=0.8)            # bumper blocks

    # hood: a wedge that drops toward the nose (the box's top face is the nose)
    hood = b.box((0, -0.94, 0.49), (1.04, 0.62, 0.64), 'cream', rot=Rx(hp), bevel=0.05, taper=(0.85, 0.56), slant=(0, -0.08))
    b.paint(hood.where(lambda f: f.normal.y < -0.8), 'cream_dk')
    b.box((0, -0.93, 0.70), (0.30, 0.50, 0.05), 'orange', rot=Rx(0.326), taper=(0.9, 0.96))      # hood stripe
    b.box((-0.30, -0.80, 0.745), (0.16, 0.14, 0.05), 'grey_dk', rot=Rx(0.326))                   # hatch (one side)
    for s in (-1, 1):                                                                           # headlights
        m = T(s * 0.29, -1.25, 0.42) @ Rx(hp)
        b.loft([(0, 0, -0.08, 0.115, 0.115), (0, 0, 0.03, 0.115, 0.115), (0, 0, 0.055, 0.09, 0.09)], 'grey_dk', sides=6, m=m,
               caps=(False, True), band=lambda i, k: 'plum' if i == 1 else None)
        b.loft([(0, 0, 0.0, 0.072, 0.072), (0, 0, 0.072, 0.072, 0.072)], 'cyan', sides=6, caps=(False, True), mat='glow_cyan', m=m)

    # dash console with the screen (facing the driver), buttons, steering column and yoke
    b.box((0, -0.68, 0.86), (0.86, 0.22, 0.22), 'grey_dk', bevel=0.03, taper=(0.9, 0.7), slant=(0, -0.03))
    scr = b.box((0.23, -0.585, 0.865), (0.26, 0.07, 0.15), 'plum', rot=Rx(0.30))
    b.inset(scr.where(lambda f: f.normal.y > 0.8), 0.022, -0.006, inner='cyan', inner_mat='glow_cyan')
    for i, c in enumerate(('orange', 'cream_dk')):
        b.box((-0.30 + 0.11 * i, -0.585, 0.875), (0.07, 0.06, 0.06), c, rot=Rx(0.30))
    beam(b, (0, -0.66, 0.90), YOKE + Vector((0, -0.02, -0.01)), (0.075, 0.075), 'grey_dk')
    b.box(YOKE, (0.17, 0.10, 0.12), 'orange', taper=0.8)
    b.box(YOKE + Vector((0, 0.005, -0.005)), (2 * GRIP_X + 0.04, 0.055, 0.055), 'grey_dk')
    for s in (-1, 1):
        b.box(YOKE + Vector((s * GRIP_X, 0.005, 0.02)), (0.075, 0.075, 0.20), 'plum', taper=0.85)

    # cockpit side walls with orange rails
    for s in (-1, 1):
        b.box((s * 0.45, -0.03, 0.42), (0.14, 1.24, 0.46), 'cream' if s > 0 else CREAM_2, taper=(0.86, 1.0))
        b.box((s * 0.45, -0.03, 0.665), (0.16, 1.26, 0.055), 'orange', taper=(0.8, 0.98))
    b.box((0, -0.36, FLOOR_Z - 0.01), (0.62, 0.44, 0.03), 'grey_dk', taper=0.92)                # tread plate under the feet

    # seat: pedestal, cushion (top centre = SEAT), low back
    b.box((0, 0.22, 0.35), (0.48, 0.46, 0.28), 'plum', taper=1.1)
    b.box((SEAT.x, SEAT.y, SEAT.z - 0.055), (0.58, 0.48, 0.11), 'warm_grey', bevel=0.03)
    b.box((0, 0.485, 0.62), (0.58, 0.13, 0.24), 'grey_dk', taper=(0.9, 0.7))
    b.box((0, 0.485, 0.735), (0.44, 0.09, 0.035), 'orange')

    # rear deck with a vent panel on the back
    deck = b.box((0, 0.90, 0.39), (1.04, 0.72, 0.42), 'cream', bevel=0.05, taper=(0.94, 0.97))
    b.inset(deck.where(lambda f: f.normal.y > 0.9), 0.07, -0.03, inner='grey_dk', rim='cream_dk')
    for i in range(2):
        b.box((-0.12 + 0.24 * i, 1.235, 0.39), (0.09, 0.03, 0.16), 'plum')

    # roll bar: two posts, top bar, orange corner blocks, an amber lamp (one side)
    for s in (-1, 1):
        beam(b, (s * 0.46, 0.74, 0.50), (s * 0.40, 0.78, 1.84), (0.12, 0.12), 'grey_dk')
        b.box((s * 0.40, 0.78, 1.835), (0.19, 0.17, 0.19), 'orange', bevel=0.035)
    b.box((0, 0.78, 1.84), (0.80, 0.12, 0.12), 'grey_dk')
    b.box((0.22, 0.745, 1.915), (0.13, 0.13, 0.07), 'warm_grey', taper=0.8)
    b.ball((0.22, 0.745, 1.975), 0.07, 'amber', sides=6, rings=3, mat='glow_amber')

    # solar panel carried by the roll bar: pale frame, dark blue cells, two struts down to the posts
    tilt = -0.30
    with b.at(T(0, 1.07, 1.815) @ Rx(tilt)):
        b.box((0, 0, 0), (0.98, 0.52, 0.06), 'cream', taper=(0.97, 0.94))
        for i in range(3):
            for j in range(2):
                b.box((-0.30 + 0.30 * i, -0.115 + 0.23 * j, 0.022), (0.27, 0.20, 0.03),
                      ('visor', 'night_lt', 'night', 'visor', 'night', 'night_lt')[i * 2 + j], mat='gloss')
    for s in (-1, 1):
        beam(b, (s * 0.425, 0.765, 1.30), (s * 0.40, 1.18, 1.755), (0.07, 0.07), 'grey_dk')

    # cargo crate strapped on the deck, turned a little
    with b.at(T(0.04, 1.03, 0) @ Rz(0.07)):
        b.box((0, 0, 0.80), (0.60, 0.38, 0.42), 'cream_dk', bevel=0.04)
        b.box((0, 0, 0.965), (0.64, 0.42, 0.07), 'warm_grey')
        for x in (-0.17, 0.17):
            b.box((x, 0, 0.79), (0.07, 0.44, 0.47), 'orange')
        b.box((0.17, -0.225, 0.84), (0.10, 0.03, 0.08), 'plum')                                 # strap buckle

    # mudguards: one stepped guard per side over the three wheels, with a dark inner wall at each wheel
    path = [(-1.27, 0.60), (-1.10, 0.80), (-0.62, 0.80), (-0.46, 0.62), (-0.40, 0.62), (-0.24, 0.80), (0.24, 0.80),
            (0.40, 0.62), (0.46, 0.62), (0.62, 0.80), (1.10, 0.80), (1.27, 0.60)]
    for s in (-1, 1):
        b.loft([(0, -z, y, 0.346, 0.05) for y, z in path], 'orange', sides=4, m=T(s * 0.715, 0, 0) @ Rx(-hp),
               band=lambda i, k: ('orange', CREAM_2 if i == 5 else 'cream', 'orange', 'orange_dk')[i % 4])
        for y in WHEEL_Y:
            b.box((s * 0.52, y, 0.63), (0.10, 0.56, 0.34), 'grey_dk', taper=(1.0, 0.9))

    # axle stubs
    stubs = {}
    for s, side in ((1, 'L'), (-1, 'R')):
        for i, y in enumerate(WHEEL_Y):
            part = b.loft([(0, 0, 0, 0.12, 0.12), (0, 0, 0.28, 0.075, 0.075)], 'grey_dk', sides=6,
                          caps=(False, False), m=T(s * 0.44, y, WHEEL_Z) @ Ry(s * hp), band=lambda i_, k: 'plum' if k % 2 else None)
            stubs['wheel_%s%d' % (side, i + 1)] = polys_of(part)
    return stubs


# ---------------------------------------------------------------- wheel

def wheel(b, s):
    """Built around its own origin, axle along X, outer side toward s. Returns the hub's polygons."""
    w = WHEEL_W / 2
    with b.at(Ry(s * math.pi / 2)):              # local +Z points outward along the axle
        b.loft([(0, 0, -w, 0.30, 0.30), (0, 0, -w + 0.04, WHEEL_R, WHEEL_R), (0, 0, w - 0.04, WHEEL_R, WHEEL_R), (0, 0, w, 0.30, 0.30)],
               'grey_dk', sides=8, phase=0.0, band=lambda i, k: ('plum', 'hoof')[k % 2] if i == 1 else None)
        hub = b.loft([(0, 0, -0.10, 0.21, 0.21), (0, 0, 0.17, 0.19, 0.19)], 'cream', sides=8, phase=0.0,
                     band=lambda i, k: ('cream', 'cream_dk')[k % 2])
        b.box((0.075, 0, 0.175), (0.23, 0.10, 0.05), 'orange', taper=(0.9, 0.8))     # hub cap: an off-centre bar, so spin shows
    return polys_of(hub)


# ---------------------------------------------------------------- build and check

def float_report(ob):
    me = ob.data
    isl = integrity.islands_of(me)
    bad, co = integrity.floating(me, isl)
    for comp in bad:
        for i in comp:
            vs = {x for f in isl[i] for x in me.polygons[f].vertices}
            cen = sum((co[x] for x in vs), Vector()) / len(vs)
            print('  FLOATING part in %s: centre (%.2f, %.2f, %.2f), %d faces' % (ob.name, cen.x, cen.y, cen.z, len(isl[i])))
    used = {i for p in me.polygons for i in p.vertices}
    return len(isl), sum(len(c) for c in bad), len(me.vertices) - len(used)


def tree_of(polys, offset=Vector((0, 0, 0))):
    verts, faces = [], []
    for poly in polys:
        faces.append(list(range(len(verts), len(verts) + len(poly))))
        verts.extend(p + offset for p in poly)
    return BVHTree.FromPolygons(verts, faces, epsilon=0.0), verts


def build(coll):
    """Returns (body object, [wheel objects], result lines, ok)."""
    lines, ok = [], True
    b = kit.Builder('body', seed=83)
    stubs = body(b)
    body_ob = b.finish(coll, ao=0.75, fade=0.22, ao_dist=0.45)
    parts, nfloat, loose = float_report(body_ob)
    tris = kit.tri_count(body_ob)
    co = [v.co for v in body_ob.data.vertices]
    lo = [min(c[i] for c in co) for i in range(3)]
    hi = [max(c[i] for c in co) for i in range(3)]
    ok &= nfloat == 0 and tris <= BODY_TRIS and len(body_ob.data.materials) <= 4
    lines.append('OBJECT body      %4d tris (budget %d%s)  parts %d  floating %d  loose verts %d  materials %d  '
                 'min (%.2f, %.2f, %.2f) max (%.2f, %.2f, %.2f)' % (tris, BODY_TRIS, '' if tris <= BODY_TRIS else ' OVER', parts, nfloat,
                                                                   loose, len(body_ob.data.materials), *lo, *hi))
    body_tree = BVHTree.FromPolygons([c.copy() for c in co], [tuple(p.vertices) for p in body_ob.data.polygons], epsilon=0.0)
    wheels = []
    for s, side in ((1, 'L'), (-1, 'R')):
        for i, y in enumerate(WHEEL_Y):
            name = 'wheel_%s%d' % (side, i + 1)
            wb = kit.Builder(name, seed=40 + i + (0 if s > 0 else 3))
            hub = wheel(wb, s)
            ob = wb.finish(coll, ao=0.6, fade=0.0, ao_dist=0.25, ground=False)       # no ground fade: the wheel turns
            origin = Vector((s * WHEEL_X, y, WHEEL_Z))
            ob.location = origin
            parts, nfloat, loose = float_report(ob)
            tris = kit.tri_count(ob)
            wco = [v.co + origin for v in ob.data.vertices]
            radius = max(math.hypot(v.co.y, v.co.z) for v in ob.data.vertices)
            # hub against axle stub: do the surfaces cut each other, and how deep is the stub inside the hub
            stub_tree, stub_v = tree_of(stubs[name])
            hub_tree, hub_v = tree_of(hub, origin)
            cuts = len(stub_tree.overlap(hub_tree))
            depth = max(s * v.x for v in stub_v) - min(s * v.x for v in hub_v)
            axis_off = max(math.hypot(sum(v.y for v in stub_v) / len(stub_v) - origin.y, sum(v.z for v in stub_v) / len(stub_v) - origin.z), 0.0)
            hub_r = min(math.hypot(v.y - origin.y, v.z - origin.z) for v in hub_v)
            stub_r = max(math.hypot(v.y - origin.y, v.z - origin.z) for v in stub_v if s * v.x > min(s * h.x for h in hub_v) - 1e-6) \
                if depth > 0 else 0.0
            # nothing else on the body may reach into the space the turning wheel sweeps
            wheel_tree = BVHTree.FromPolygons(wco, [tuple(p.vertices) for p in ob.data.polygons], epsilon=0.0)
            other = set()
            for bi, _ in body_tree.overlap(wheel_tree):
                if any(math.hypot(co[v].y - y, co[v].z - WHEEL_Z) > 0.13 for v in body_ob.data.polygons[bi].vertices):
                    other.add(bi)
            x0, x1 = min(s * c.x for c in wco), max(s * c.x for c in wco)
            clear = min((math.hypot(c.y - y, c.z - WHEEL_Z) for c in co
                         if x0 - 0.01 < s * c.x < x1 + 0.01 and math.hypot(c.y - y, c.z - WHEEL_Z) > 0.13), default=9.0)
            good = nfloat == 0 and cuts > 0 and depth >= 0.01 and axis_off < 1e-4 and not other and clear > radius
            ok &= good and tris <= WHEEL_TRIS
            lines.append('OBJECT %-9s %4d tris  parts %d  floating %d  loose verts %d  origin (%.3f, %.3f, %.3f)  radius %.3f  bottom z %.3f  '
                         'width %.2f | axle: stub cuts hub in %d face pairs, stub is %.3f deep inside the hub (stub radius %.3f < hub radius %.3f), '
                         'axis offset %.4f; other body faces touching the wheel %d; nearest other body vertex to the axle %.3f  %s'
                         % (name, tris, parts, nfloat, loose, *origin, radius, min(c.z for c in wco), x1 - x0, cuts, depth, stub_r, hub_r,
                            axis_off, len(other), clear, 'OK' if good else 'FAIL'))
            wheels.append(ob)
    allco = co + [v.co + w.location for w in wheels for v in w.data.vertices]
    lo = [min(c[i] for c in allco) for i in range(3)]
    hi = [max(c[i] for c in allco) for i in range(3)]
    lines.append('ROVER size %.2f wide (X) x %.2f long (Y) x %.2f tall (Z)   min (%.2f, %.2f, %.2f) max (%.2f, %.2f, %.2f)'
                 % (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], *lo, *hi))
    lines.append('SEAT cushion top centre (%.3f, %.3f, %.3f)   floor z %.3f   YOKE bar centre (%.3f, %.3f, %.3f), grips at x = +-%.3f'
                 % (*SEAT, FLOOR_Z, *YOKE, GRIP_X))
    return body_ob, wheels, lines, ok


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    out = args[0]
    renders = None if args[1:2] == ['norender'] else (args[1] if args[1:] else os.path.join(HERE, '..', 'renders', 'buildings'))
    os.makedirs(out, exist_ok=True)
    coll = kit.clean_scene()
    body_ob, wheels, lines, ok = build(coll)
    for o in bpy.data.objects:
        o.select_set(o is body_ob or o in wheels)
    bpy.context.view_layer.objects.active = body_ob
    path = os.path.join(out, 'rover.glb')
    # objects stay separate and keep their own origins; export_apply only applies modifiers
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_copyright='Beyound-U · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0', export_apply=True,
                              export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_yup=True)
    if renders:
        os.makedirs(renders, exist_ok=True)
        kit.studio_floor(coll)
        kit.stage(coll, mist=(60, 400))
        tz, dist = 0.85, 6.2
        cam = kit.camera(coll, (0, -5, 1), (0, 0, tz), lens=50)
        for tag, az, el in (('', 32, 16), ('_back', 205, 20)):
            a, e = math.radians(az), math.radians(el)
            cam.location = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist + Vector((0, 0, tz))
            kit.look_at(cam, (0, 0, tz))
            kit.render(os.path.join(renders, 'rover' + tag + '.png'), res=(800, 800), samples=32)
    for r in lines:
        print(r)
    print('GLB %s %.0f KB   %s' % (path, os.path.getsize(path) / 1024, 'ALL CHECKS OK' if ok else 'CHECKS FAILED'))


if __name__ == '__main__':
    main()
