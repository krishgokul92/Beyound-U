# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Extras used on every planet: a freshly fallen meteorite, the player's dropped backpack, a hand flare and an
emergency distress beacon, plus icon-only models (rocket part, codex, sprint). Builds, checks, exports and renders.
blender -b --factory-startup -P export_extras.py -- <out_dir> [render_dir | norender] [only=name,name] [nocopy]

One GLB per model, one object each, vertex colours, +Z up, front facing -Y, origin at ground centre with the
base sunk 4 cm (the meteorite and the beacon: origin at the centre of the solid part, the rock or the tripod).
GLB copies go to game/public/models, icons to game/public/icons (unless nocopy)."""
import math, os, random, shutil, sys
import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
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
NOCOPY = 'nocopy' in ARGS[1:]
rest = [a for a in ARGS[1:] if not a.startswith('only=') and a != 'nocopy']
RENDERS = None if rest[:1] == ['norender'] else (rest[0] if rest else os.path.join(HERE, '..', 'renders', 'extras'))
GAME = os.path.normpath(os.path.join(HERE, '..', '..', 'game', 'public'))
os.makedirs(OUT, exist_ok=True)
I4 = Matrix.Identity(4)

# meteorite: charcoal fusion crust, rust where it burned hottest, dark iron facets that catch the light
M_CHAR, M_CHAR_2, M_CHAR_DK = '#463E52', '#564C62', '#332B3E'
M_RUST, M_RUST_LT, M_IRON = '#8A4836', '#AE5E3C', '#6C6E86'
# crater: pale ash thrown up on the rim, scorched inside
M_ASH, M_ASH_2, M_ASH_DK = '#A6939A', '#8E7A82', '#6E5A62'
M_SCORCH, M_SCORCH_DK = '#4A3238', '#36262E'
EMBER = '#FFB53A'
# small loose stones
PEBBLE, PEBBLE_TOP, PEBBLE_DK = '#7E6A6E', '#9C878A', '#55444C'
# thermal blanket: gold foil one side, silver the other
FOIL_GOLD, FOIL_GOLD_2, FOIL_SILVER = '#D69E3E', '#B8862E', '#A8A2B8'
CREAM_2 = '#E0CDB2'                     # the rocket's second cream
RED_HOT = '#FF5A4A'
NIGHT = '#1E2238'


# ---------------------------------------------------------------- helpers (as in export_sites.py)

def tube(b, pts, radii, color, sides=4, mat='matte', band=None, caps=True, up=None, phase=0.0):
    """A bent limb through pts with a radius at each; radius 0 ends in a point. Closed."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    tb = bmesh.new()
    u = (pts[1] - pts[0]).normalized().orthogonal().normalized() if up is None else Vector(up)
    rings = []
    for i in range(n):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        u = (u - t * u.dot(t)).normalized()
        v = t.cross(u)
        if radii[i] <= 1e-6:
            rings.append([tb.verts.new(pts[i])])
        else:
            rings.append([tb.verts.new(pts[i] + radii[i] * (math.cos(phase + 6.2832 * k / sides) * u
                                                            + math.sin(phase + 6.2832 * k / sides) * v))
                          for k in range(sides)])
    fc = {}
    for i in range(n - 1):
        A, B = rings[i], rings[i + 1]
        for k in range(sides):
            j = (k + 1) % sides
            if len(A) == 1 and len(B) == 1:
                continue
            if len(A) == 1:
                f = tb.faces.new((A[0], B[k], B[j]))
            elif len(B) == 1:
                f = tb.faces.new((A[k], A[j], B[0]))
            else:
                f = tb.faces.new((A[k], A[j], B[j], B[k]))
            if band:
                c = band(i, k)
                if c is not None:
                    fc[f] = c
    if caps and len(rings[0]) > 1:
        tb.faces.new(list(reversed(rings[0])))
    if caps and len(rings[-1]) > 1:
        tb.faces.new(rings[-1])
    return b._done(tb, color, mat=mat, facecolors=fc)


def skin(b, rings, color, band=None, mat='matte', capcol=(None, None)):
    """Closed skin through rings of points (all rings the same length)."""
    tb = bmesh.new()
    vr = [[tb.verts.new(p) for p in r] for r in rings]
    n = len(vr[0])
    fc = {}
    for i in range(len(vr) - 1):
        for k in range(n):
            j = (k + 1) % n
            f = tb.faces.new((vr[i][k], vr[i][j], vr[i + 1][j], vr[i + 1][k]))
            if band:
                c = band(i, k)
                if c is not None:
                    fc[f] = c
    f0 = tb.faces.new(list(reversed(vr[0])))
    f1 = tb.faces.new(vr[-1])
    for f, c in zip((f0, f1), capcol):
        if c:
            fc[f] = c
    return b._done(tb, color, mat=mat, facecolors=fc)


def beam(b, p0, p1, w, color, ext=0.03, **kw):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    w = w if isinstance(w, tuple) else (w, w)
    return b.box((p0 + p1) / 2, (w[0], w[1], d.length + 2 * ext), color, rot=rot, **kw)


def strap(b, pts, w, t, color, **kw):
    """A flat strap (w wide, t thick) lying along a path, broad side up."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    rings = []
    for i in range(n):
        tg = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        s = tg.cross(Vector((0, 0, 1))).normalized() * (w / 2)
        u = s.cross(tg).normalized() * (t / 2)
        p = pts[i]
        rings.append([p - s - u, p + s - u, p + s + u, p - s + u])
    return skin(b, rings, color, **kw)


def lump_points(c, size, n, rng, rot=I4, zmin=None, rough=(0.86, 1.0)):
    """Evenly spread points on a rough ellipsoid (so the hull's facets are even), optionally cut flat at zmin."""
    pts = []
    for i in range(n):
        uu = max(-1.0, min(1.0, 1 - 2 * (i + 0.5) / n + rng.uniform(-0.1, 0.1)))
        th = i * 2.39996 + rng.uniform(-0.35, 0.35)
        r = math.sqrt(1 - uu * uu)
        p = Vector((r * math.cos(th) * size[0], r * math.sin(th) * size[1], uu * size[2])) * rng.uniform(*rough)
        p = rot.to_3x3() @ p + Vector(c)
        if zmin is not None:
            p.z = max(p.z, zmin)
        pts.append(p)
    return pts


def pebble(b, c, size, n, seed, side=PEBBLE, top=PEBBLE_TOP, under=PEBBLE_DK, **kw):
    rng = random.Random(seed)

    def colour(f):
        f.normal_update()
        return top if f.normal.z > 0.5 else (under if f.normal.z < -0.2 else side)
    return b.hull(lump_points(c, size, n, rng, rough=(0.8, 1.0)), colour, **kw)


def bvh_of(part):
    vid = {v: i for i, v in enumerate(part.verts)}
    faces = [[vid[v] for v in f.verts] for f in part.faces if f.is_valid]
    return BVHTree.FromPolygons([v.co.copy() for v in part.verts], faces)


def view_dir(az, el):
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))


def cam_basis(az=32, el=24):
    """The icon camera's direction (towards the camera), image right and image up."""
    d = view_dir(az, el)
    right = (-d).cross(Vector((0, 0, 1))).normalized()
    return d, right, right.cross(-d).normalized()


def frame_from(z_axis, x_hint):
    """Rotation that puts local +Z along z_axis and local +X as close to x_hint as it can."""
    z = Vector(z_axis).normalized()
    x = (Vector(x_hint) - z * Vector(x_hint).dot(z)).normalized()
    return Matrix((x, z.cross(x), z)).transposed().to_4x4()


# ---------------------------------------------------------------- meteorite

ROCK = {0: dict(c=(0.0, 0.0, 0.42), size=(0.74, 0.64, 0.50), rot=Rz(0.3), n=18, seed=11)}   # meteorite 1: SHARDS
# glowing cracks on the rock, as (azimuth, elevation) seen from the rock centre; azimuth 0 = +X, -90 = front (-Y)
CRACKS = {0: [[(-50, -40), (-42, -18), (-56, 2), (-44, 22), (-60, 42)],
              [(128, -40), (120, -15), (138, 8), (124, 32)],
              [(-44, 22), (-18, 34), (-2, 58)],
              [(-105, -38), (-98, -12), (-114, 12), (-100, 34)]]}
# glowing fissures in the crater floor, running out from under the rock (azimuth in degrees)
FISSURES = {0: (-55, 75, 190), 1: (-62, 20, 150)}
# ejected fragments on the rim: (azimuth, size, glowing)
EJECTA = {0: ((35, 0.13, False), (155, 0.11, False), (285, 0.10, True), (240, 0.08, False)),
          1: ((5, 0.14, False), (-28, 0.08, True), (32, 0.10, False), (205, 0.09, False))}
CRATER_N = 10
CRATER_FR = (1.0, 0.86, 0.74, 0.64, 0.54)        # ring radii as fractions of the outer radius


def rock_colour(rng):
    def colour(f):
        f.normal_update()
        nz, r = f.normal.z, rng.random()
        if nz < -0.25:
            return M_CHAR_DK
        if nz > 0.55:
            return (M_CHAR_2, M_CHAR, M_RUST, M_CHAR_2)[int(r * 4)]
        return (M_CHAR, M_CHAR_2, M_CHAR, M_RUST, M_CHAR_DK)[int(r * 5)]
    return colour


# meteorite 1 is a tall jagged shard instead: it came in low from -X, went in nose first, and its tail stands tilted
# out of the crater back the way it came, a splinter of it jutting the other way. Rings along each axis: (t along it,
# offset across, offset towards +Y, half-width across, half-thickness); 5 sides, each ring twisted and its corners
# chipped at random.
SHARDS = (dict(base=(0.26, 0.0, -0.14), axis=(-0.62, 0.12, 1.0), length=1.66,
               rings=((0.0, 0.0, 0.0, 0.34, 0.21), (0.2, 0.05, 0.0, 0.37, 0.22), (0.38, -0.07, 0.02, 0.26, 0.17),
                      (0.52, 0.07, 0.0, 0.30, 0.16), (0.74, 0.10, 0.01, 0.16, 0.11)), tip=(1.0, 0.17, 0.02)),
          dict(base=(0.40, -0.16, -0.06), axis=(0.45, -0.42, 1.0), length=0.56,
               rings=((0.0, 0.0, 0.0, 0.15, 0.10), (0.45, 0.02, 0.0, 0.11, 0.075)), tip=(1.0, 0.04, 0.0)))
SHARD_SEED = 23
# glowing cracks on the main shard as (angle round the axis, t along it); angle 0 = the side facing up and +X,
# -90 = front (-Y)
SHARD_CRACKS = [[(-72, 0.16), (-60, 0.30), (-80, 0.45), (-62, 0.60), (-74, 0.76)],
                [(12, 0.17), (28, 0.31), (10, 0.47)],
                [(-132, 0.16), (-120, 0.28), (-140, 0.39)],
                [(150, 0.18), (162, 0.32), (146, 0.44)]]


def shard_axes(S):
    D = Vector(S['axis']).normalized()
    E1 = (Vector((1, 0, 0)) - D * D.x).normalized()      # across the shard: its upper side, towards +X
    return D, E1, D.cross(E1)                           # ... and towards +Y


def shard_point(S, t, o1=0.0, o2=0.0):
    D, E1, E2 = shard_axes(S)
    return Vector(S['base']) + D * (t * S['length']) + E1 * o1 + E2 * o2


def shard(b, S, rng):
    """One tilted 5-sided shard, chipped and twisted, ending in an off-centre point."""
    D, E1, E2 = shard_axes(S)
    tb = bmesh.new()
    rings = []
    for t, o1, o2, hw, ht in S['rings']:
        p, tw = shard_point(S, t, o1, o2), rng.uniform(-0.25, 0.25)
        rings.append([tb.verts.new(p + (E1 * (math.cos(a) * hw) + E2 * (math.sin(a) * ht)) * rng.uniform(0.85, 1.12))
                      for a in (2 * math.pi * k / 5 + tw for k in range(5))])
    tip = tb.verts.new(shard_point(S, *S['tip']))
    for A, B in zip(rings, rings[1:]):
        for k in range(5):
            tb.faces.new((A[k], A[(k + 1) % 5], B[(k + 1) % 5], B[k]))
    for k in range(5):
        tb.faces.new((rings[-1][k], rings[-1][(k + 1) % 5], tip))
    tb.faces.new(list(reversed(rings[0])))
    return b._done(tb, rock_colour(rng))


def meteor_shard(b):
    """Meteorite 1's rock: the shard and its splinter, with glowing cracks. Returns (rock part, rock centre)."""
    rng = random.Random(SHARD_SEED)
    main, splinter = (shard(b, S, rng) for S in SHARDS)
    rock = kit.Part(main.verts + splinter.verts, main.faces + splinter.faces)
    side = [f for f in rock.faces if f.is_valid and -0.2 < f.normal.z < 0.75]
    rng.shuffle(side)
    b.paint(side[:max(2, len(side) // 4)], M_IRON, 'gloss')
    S = SHARDS[0]
    D, E1, E2 = shard_axes(S)
    bvh = bvh_of(main)
    for path in SHARD_CRACKS:
        pts = []
        for ang, t in path:
            a = math.radians(ang)
            e = E1 * math.cos(a) + E2 * math.sin(a)
            loc, nrm, _, _ = bvh.ray_cast(shard_point(S, t) + e * 3, -e)
            pts.append(loc + nrm * 0.012)
        tube(b, pts, [0.0] + [0.024] * (len(pts) - 2) + [0.0], EMBER, sides=3, mat='glow_amber')
    return rock, shard_point(S, 0.3)


def meteor_rock(b, v, zmin=-0.02):
    """The rock itself with its glowing cracks. Returns (rock part, rock centre)."""
    if v == 1:
        return meteor_shard(b)
    R = ROCK[v]
    rng = random.Random(R['seed'])
    c = Vector(R['c'])
    rock = b.hull(lump_points(c, R['size'], R['n'], rng, rot=R['rot'], zmin=zmin), rock_colour(rng))
    # a few dark iron facets that shine: what makes it read as worth picking up
    side = [f for f in rock.faces if f.is_valid and -0.2 < f.normal.z < 0.75]
    rng.shuffle(side)
    b.paint(side[:max(2, len(side) // 4)], M_IRON, 'gloss')
    bvh = bvh_of(rock)
    for path in CRACKS[v]:
        pts = []
        for az, el in path:
            a, e = math.radians(az), math.radians(el)
            d = Vector((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
            loc, nrm, _, _ = bvh.ray_cast(c + d * 4, -d)
            pts.append(loc + nrm * 0.012)
        radii = [0.0] + [0.031] * (len(pts) - 2) + [0.0]
        tube(b, pts, radii, EMBER, sides=3, mat='glow_amber')
    return rock, c


def crater(b, v):
    rng = random.Random(40 + v)
    n = CRATER_N
    sx, sy = (1.30, 1.30) if v == 0 else (1.32, 1.07)
    angs = [2 * math.pi * k / n + rng.uniform(-0.1, 0.1) for k in range(n)]
    jr = [rng.uniform(0.90, 1.07) for _ in range(n)]
    jo = [rng.uniform(0.95, 1.05) for _ in range(n)]       # the outer foot is ragged on its own
    if v == 0:
        hs = [0.12 + rng.uniform(-0.012, 0.02) for _ in angs]
    else:                                # came in from -X: the rim is piled higher downrange
        hs = [0.10 + 0.045 * max(0.0, math.cos(a)) + rng.uniform(-0.006, 0.006) for a in angs]
    rings = []
    for i, f in enumerate(CRATER_FR):
        rings.append([Vector((math.cos(a) * sx * f * jr[k] * (jo[k] if i < 2 else 1.0),
                              math.sin(a) * sy * f * jr[k] * (jo[k] if i < 2 else 1.0),
                              (-0.04, 0.04, hs[k], hs[k] - 0.04, 0.035)[i])) for k, a in enumerate(angs)])

    def band(i, k):                      # scorched halo, ash-streaked slope, pale ash crest, burnt bowl
        if i == 0:
            return M_SCORCH_DK if k % 2 else M_SCORCH
        if i == 1:
            return (M_ASH_2, M_SCORCH, M_ASH_DK)[k % 3]
        if i == 2:
            return M_ASH if k % 4 else M_ASH_2
        return M_SCORCH
    part = skin(b, rings, M_ASH, band=band, capcol=(M_SCORCH_DK, M_SCORCH_DK))
    return part, sx, sy


def meteor(b, v):
    cr, sx, sy = crater(b, v)
    rock, c = meteor_rock(b, v)
    floor = bvh_of(cr)

    def drop(x, y, lift):
        loc, nrm, _, _ = floor.ray_cast(Vector((x, y, 3.0)), Vector((0, 0, -1)))
        return loc + nrm * lift
    # glowing fissures from under the rock out to the rim
    for deg in FISSURES[v]:
        pts = []
        for j, f in enumerate((0.23, 0.50, 0.64, 0.75)):
            a = math.radians(deg + (0, 7, -6, 4)[j])
            pts.append(drop(c.x * (1 - f) + math.cos(a) * sx * f, c.y * (1 - f) + math.sin(a) * sy * f, 0.012))
        tube(b, pts, [0.04, 0.036, 0.03, 0.0], EMBER, sides=3, mat='glow_amber')
    # fragments thrown onto the rim
    rng = random.Random(60 + v)
    for deg, s, hot in EJECTA[v]:
        a = math.radians(deg)
        p = drop(math.cos(a) * sx * 0.80, math.sin(a) * sy * 0.80, 0.0)
        pts = lump_points(p + Vector((0, 0, s * 0.25)), (s, s * 0.85, s * 0.7), 7, rng, rough=(0.8, 1.0))
        if hot:
            b.hull(pts, EMBER, mat='glow_amber')
        else:
            b.hull(pts, rock_colour(rng))
    if v == 1:                           # a piece broke off on impact; its fresh break still glows
        p = drop(-0.30, -0.60, 0.0)
        frag = b.hull(lump_points(p + Vector((0, 0, 0.07)), (0.24, 0.19, 0.17), 9, rng, rot=Rz(0.5)), rock_colour(rng))
        to_rock = (c - p).normalized()
        brk = max((f for f in frag.faces if f.is_valid), key=lambda f: f.normal.dot(to_rock))
        b.paint([brk], EMBER, 'glow_amber')
    return {'solid': [rock]}


# ---------------------------------------------------------------- dropped backpack (lying on its side)

# Built upright in the pack's own axes (x across, y back to front with the harness at +y, z up the spine), then laid
# on its side: top towards +X, its right side up, the harness towards the front (-Y) and tipped a little up, so the
# upper shoulder strap shows; the lower strap has flopped out onto the ground.
PACK_LAY = Matrix(((0, 0, 1, 0), (0, -1, 0, 0), (1, 0, 0, 0), (0, 0, 0, 1)))
PACK_ROLL, PACK_Z = -0.2, 0.095
# body rings (x, y, z, half-width, half-depth): wider at the bottom, the harness side flat, the outer face bulging
# low down; then the top flap, its lip overhanging the outer face
PACK_BODY = [(0, -0.015, -0.21, 0.10, 0.10), (0, -0.025, -0.175, 0.128, 0.135), (0, -0.008, 0.135, 0.117, 0.117),
             (0, -0.032, 0.135, 0.132, 0.146), (0, -0.024, 0.19, 0.126, 0.138), (0, -0.014, 0.215, 0.10, 0.11)]
PACK_TANK = (0.085, -0.115, 0.042)                   # side tanks: across, back, radius; their tops tuck under the flap
# the upper shoulder strap keeps its padded S-curve: (back, up) points in the pack's axes, out from the harness
PACK_STRAP = ((0.09, 0.08), (0.15, 0.05), (0.185, -0.03), (0.175, -0.11), (0.09, -0.17))


def backpack(b, v):
    M = T(0, 0, PACK_Z) @ Rx(PACK_ROLL) @ PACK_LAY

    def body_band(i, k):                 # k = 1 harness, 3 left side, 5 outer face, 7 right side
        if i == 0:
            return 'cream_dk'
        if i == 1:
            return 'grey_dk' if k == 1 else ('cream', CREAM_2)[k % 2]
        return ('warm_grey', '#8C807F')[k % 2]
    b.loft(PACK_BODY, 'warm_grey', sides=8, band=body_band, m=M)
    tx, ty, tr = PACK_TANK
    for s in (-1, 1):
        b.loft([(s * tx, ty, -0.17, tr * 0.7, tr * 0.7), (s * tx, ty, -0.14, tr, tr), (s * tx, ty, 0.14, tr, tr)],
               'warm_grey', sides=6, band=lambda i, k: ('orange', ('warm_grey', '#8C807F')[k % 2])[i], m=M)
    b.box((0.116, 0.0, -0.04), (0.018, 0.042, 0.20), 'cyan', mat='glow_cyan', m=M)                     # status strip
    def strap_band(i, k):                # orange padding, dark edges
        return 'orange' if k == 2 else 'plum'
    # upper shoulder strap: arched out from the harness, broad side outwards
    xs, w, t = 0.052, 0.03, 0.012
    rings = []
    for i, (y, z) in enumerate(PACK_STRAP):
        (y0, z0), (y1, z1) = PACK_STRAP[max(i - 1, 0)], PACK_STRAP[min(i + 1, len(PACK_STRAP) - 1)]
        n = Vector((0, -(z1 - z0), y1 - y0)).normalized() * t       # in-plane normal, away from the harness
        p = Vector((xs, y, z))
        rings.append([M @ (p + Vector((dx, 0, 0)) + n * dn) for dx, dn in ((-w, -1), (w, -1), (w, 1), (-w, 1))])
    skin(b, rings, 'orange', band=strap_band)
    # lower shoulder strap: flopped out of the harness, lying in a loop on the ground in front and past the bottom
    top, bot = M @ Vector((-xs, 0.09, 0.08)), M @ Vector((-xs * 1.3, 0.09, -0.17))
    strap(b, [top, Vector((top.x - 0.02, -0.19, 0.03)), Vector((top.x - 0.10, -0.32, 0.012)),
              Vector((bot.x - 0.10, -0.29, 0.012)), Vector((bot.x - 0.15, -0.14, 0.012)), bot], 0.06, 0.024, 'orange',
          band=strap_band)
    return {}


# ---------------------------------------------------------------- hand flare

FLARE_PROF = [(0.0, 0.023), (0.125, 0.027), (0.14, 0.036), (0.16, 0.025), (0.27, 0.025)]
FLARE_TIP = [(0.26, 0.028), (0.322, 0.028), (0.338, 0.0)]
FLARE_TILT = math.radians(9.0)


def flare_body(b, m=I4):
    """The flare along local +Z: dark grip, guard, orange casing, red burning tip."""
    def band(i, k):
        return (('grey_dk', 'plum')[k % 2], 'grey_dk', 'orange_dk', ('orange', 'orange_dk')[k % 3 == 0])[i]
    b.loft([(0, 0, z, r, r) for z, r in FLARE_PROF], 'orange', sides=6, band=band, m=m)
    b.loft([(0, 0, z, r, r) for z, r in FLARE_TIP], RED_HOT, sides=6, mat='glow_red', m=m)


def flare(b, v):
    # grip end on the ground, the tip propped on a pebble so the flame is clear of the dirt
    s, c = math.sin(FLARE_TILT), math.cos(FLARE_TILT)
    zg = -0.020 + FLARE_PROF[0][1] * c                       # grip end's lower edge 2 cm into the ground
    flare_body(b, T(0, 0, zg) @ Ry(math.pi / 2 - FLARE_TILT))
    tip_x = 0.30 * c
    tip_bottom = zg + 0.30 * s - FLARE_TIP[0][1] * c
    pebble(b, (tip_x, 0.005, tip_bottom - 0.026), (0.055, 0.045, 0.042), 7, seed=5)
    return {}


# ---------------------------------------------------------------- distress beacon

BEACON_HUB = 1.02
BEACON_FOOT_R = 0.50
BEACON_LEGS = (-90, 30, 150)


def beacon(b, v):
    solid = []
    hub = BEACON_HUB
    for k, deg in enumerate(BEACON_LEGS):
        a = math.radians(deg)
        u = Vector((math.cos(a), math.sin(a), 0))
        foot = u * BEACON_FOOT_R
        top = u * 0.06 + Vector((0, 0, hub))
        solid.append(beam(b, foot + Vector((0, 0, 0.03)), top, (0.08, 0.08), 'grey_dk', taper=0.75))   # leg
        d = (top - foot).normalized()
        cl = foot.lerp(top, 0.40)
        solid.append(beam(b, cl - d * 0.05, cl + d * 0.05, (0.115, 0.115), 'orange', ext=0.0))           # leg clamp
        solid.append(b.box((foot.x, foot.y, 0.01), (0.17, 0.17, 0.10), 'plum', rot=Rz(a), taper=0.7))   # foot pad
    solid.append(b.loft([(0, 0, hub - 0.08, 0.11, 0.11), (0, 0, hub + 0.05, 0.095, 0.095)], 'warm_grey', sides=6))
    # the transmitter
    bz = hub + 0.14
    solid.append(b.box((0, 0, bz + 0.01), (0.32, 0.22, 0.24), 'cream', bevel=0.025, taper=(0.92, 0.92)))
    b.box((0, 0, bz - 0.06), (0.336, 0.236, 0.05), 'orange')                                           # band
    b.box((0.045, -0.11, bz + 0.04), (0.15, 0.03, 0.08), 'plum')                                       # speaker grille
    top_z = bz + 0.13
    b.loft([(-0.03, 0, top_z - 0.03, 0.095, 0.095), (-0.03, 0, top_z + 0.035, 0.085, 0.085)], 'grey_dk', sides=6)  # lamp base
    b.loft([(-0.03, 0, top_z + 0.02, 0.075, 0.075), (-0.03, 0, top_z + 0.115, 0.075, 0.075), (-0.03, 0, top_z + 0.165, 0.0, 0.0)],
           RED_HOT, sides=6, mat='glow_red')                                                           # red light
    b.box((0.115, 0.06, top_z + 0.17), (0.024, 0.024, 0.42), 'grey_dk')                                # whip antenna
    b.box((0.115, 0.06, top_z + 0.38), (0.045, 0.045, 0.045), 'orange')
    b.box((0.115 + 0.078, 0.06, top_z + 0.30), (0.11, 0.022, 0.18), 'orange', rot=Ry(math.pi / 2), taper=(0.2, 1.0))  # pennant
    # folded thermal blanket beside it, one edge pinned under the foot at 30 degrees
    a = math.radians(BEACON_LEGS[1])
    u = Vector((math.cos(a), math.sin(a), 0))
    w = Vector((-u.y, u.x, 0))
    bc = u * (BEACON_FOOT_R + 0.20) + w * 0.06
    yaw = a + 0.25
    low = b.box((bc.x, bc.y, 0.0), (0.36, 0.48, 0.08), FOIL_GOLD, rot=Rz(yaw), taper=0.95)
    b.paint(low.where(lambda f: abs(f.normal.z) < 0.6), FOIL_SILVER, 'gloss')
    tc = bc + w * 0.03 + u * 0.02
    up = b.box((tc.x, tc.y, 0.05), (0.30, 0.38, 0.05), FOIL_GOLD_2, rot=Rz(yaw + 0.06), taper=0.92)
    b.paint(up.where(lambda f: abs(f.normal.z) < 0.6), FOIL_SILVER, 'gloss')
    sc = tc - w * 0.06 + u * 0.03
    pebble(b, (sc.x, sc.y, 0.095), (0.085, 0.07, 0.055), 8, seed=9)                                   # a stone on it
    return {'solid': solid}


# ---------------------------------------------------------------- icon-only models

def part(b, v):
    """A rocket engine segment: cream body with an orange band, a bolted flange and the nozzle bell."""
    bell = b.loft([(0, 0, 0.30, 0.16, 0.16), (0, 0, 0.16, 0.22, 0.22), (0, 0, -0.04, 0.34, 0.34), (0, 0, -0.04, 0.295, 0.295),
                   (0, 0, 0.14, 0.18, 0.18), (0, 0, 0.24, 0.10, 0.10)], 'plum', sides=8,
                  band=lambda i, k: ('grey_dk', ('grey_dk', '#4E4652')[k % 2], 'amber', 'plum', 'plum')[i])
    b.paint(bell.where(lambda f: f.calc_center_median().z < -0.035 and abs(f.normal.z) > 0.9), 'amber', 'glow_amber')

    def band(i, k):
        return ('cream_dk', ('cream', CREAM_2)[k % 2], 'orange_dk', 'orange', 'orange_dk', 'cream_dk')[i]
    body = b.loft([(0, 0, 0.26, 0.30, 0.30), (0, 0, 0.32, 0.36, 0.36), (0, 0, 0.58, 0.36, 0.36), (0, 0, 0.58, 0.378, 0.378),
                   (0, 0, 0.68, 0.378, 0.378), (0, 0, 0.68, 0.34, 0.34), (0, 0, 0.76, 0.27, 0.27)], 'cream', sides=8, band=band)
    b.paint(body.where(lambda f: f.normal.z > 0.95), 'plum')
    b.loft([(0, 0, 0.20, 0.44, 0.44), (0, 0, 0.29, 0.44, 0.44)], 'warm_grey', sides=8,
           band=lambda i, k: ('warm_grey', '#8C807F')[k % 2])                                        # flange
    for k in range(8):
        a = math.pi / 8 + k * math.pi / 4
        b.box((math.cos(a) * 0.405, math.sin(a) * 0.405, 0.30), (0.055, 0.055, 0.05), 'grey_dk', rot=Rz(a))   # bolts
    b.loft([(0, 0, 0.74, 0.13, 0.13), (0, 0, 0.83, 0.11, 0.11)], 'warm_grey', sides=6)               # coupler
    b.box((0.36, 0, 0.45), (0.08, 0.15, 0.17), 'grey_dk', rot=Rz(math.pi / 8))                       # valve box
    tube(b, [(0.38, 0.02, 0.40), (0.44, 0.02, 0.33), (0.42, 0.02, 0.27)], [0.032, 0.032, 0.032], 'orange_dk', sides=6)
    d, R, U = cam_basis()
    return {'post': frame_from(U * 0.80 + R * 0.42 - d * 0.24, R)}


def codex(b, v):
    """A rugged field tablet with a creature silhouette on its screen. Built screen up, then stood up."""
    b.box((0, 0, 0), (0.62, 0.44, 0.06), 'orange', bevel=0.02)                                       # shell
    b.box((0, 0, 0.03), (0.57, 0.39, 0.025), 'grey_dk', taper=0.97)                                  # face
    b.box((0.035, 0, 0.042), (0.45, 0.31, 0.012), '#2FC8D8', mat='glow_cyan')                        # screen
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box((sx * 0.29, sy * 0.20, 0.0), (0.085, 0.085, 0.074), 'plum', bevel=0.015)           # bumpers
    for i, y in enumerate((0.09, 0.0, -0.09)):
        b.box((-0.245, y, 0.046), (0.045, 0.05, 0.02), 'orange' if i == 0 else 'cream')              # buttons
    b.box((0, 0.235, 0.0), (0.20, 0.05, 0.035), 'plum')                                              # strap loop
    o = Vector((0.045, -0.005, 0))

    def poly(pts):                     # a thin dark plate sunk into the screen
        skin(b, [[Vector((x, y, z)) + o for x, y in pts] for z in (0.044, 0.0505)], NIGHT)
    poly([(-0.05, 0.0), (-0.03, 0.04), (0.03, 0.06), (0.10, 0.055), (0.155, 0.02), (0.15, -0.02), (0.08, -0.045), (-0.02, -0.04)])
    poly([(-0.03, 0.025), (-0.10, 0.005), (-0.145, -0.005), (-0.16, -0.04), (-0.125, -0.052), (-0.09, -0.03), (-0.03, -0.03)])
    poly([(0.14, 0.022), (0.23, -0.005), (0.14, -0.012)])
    for x0, x1, top in ((0.0, 0.02, -0.03), (0.06, 0.08, -0.04), (0.115, 0.135, -0.03)):
        poly([(x0, top), (x1, top), (x1 - 0.003, -0.115), (x0 - 0.006, -0.115)])
    for x0, x1, x2, h in ((0.0, 0.02, 0.04, 0.09), (0.045, 0.07, 0.092, 0.105), (0.097, 0.117, 0.135, 0.085)):
        poly([(x0, 0.045), (x1, h), (x2, 0.05)])
    poly([(-0.17, -0.12), (0.22, -0.12), (0.22, -0.128), (-0.17, -0.128)])                           # ground line
    for x0, w in ((-0.18, 0.12), (-0.18, 0.07)):
        poly([(x0, 0.12 - (0.025 if w < 0.1 else 0)), (x0 + w, 0.12 - (0.025 if w < 0.1 else 0)),
              (x0 + w, 0.108 - (0.025 if w < 0.1 else 0)), (x0, 0.108 - (0.025 if w < 0.1 else 0))])
    d, R, U = cam_basis()
    n = (d - R * 0.38 + Vector((0, 0, 0.10))).normalized()
    return {'post': frame_from(n, R * math.cos(-0.16) + U * math.sin(-0.16))}


def sprint(b, v):
    """A suited figure in full stride with speed streaks behind. Built running along +X, then turned to run right."""
    with b.at(T(0.02, 0, 0.90) @ Ry(0.30)):                                                         # leaning torso
        b.box((0, 0, 0.24), (0.27, 0.38, 0.44), 'cream', bevel=0.05, taper=1.1)
        b.box((-0.20, 0, 0.27), (0.17, 0.36, 0.40), 'cream_dk', bevel=0.04, taper=0.9)               # backpack
        b.box((-0.285, 0, 0.28), (0.03, 0.16, 0.15), 'cyan', mat='glow_cyan')
        b.box((0.135, 0, 0.30), (0.04, 0.22, 0.12), 'orange')                                       # chest unit
        b.box((0, 0, 0.0), (0.29, 0.40, 0.08), 'grey_dk')                                            # belt
        helm = b.ball((0.07, 0, 0.66), 0.215, 'cream', sides=8, rings=5)
        fwd = (b.stack[-1].to_3x3() @ Vector((1, 0, 0))).normalized()
        upv = (b.stack[-1].to_3x3() @ Vector((0, 0, 1))).normalized()
        vis = helm.where(lambda f: f.normal.dot(fwd) > 0.5 and abs(f.normal.dot(upv)) < 0.6)
        b.inset(vis, 0.022, -0.016, inner='visor', rim='warm_grey', inner_mat='gloss')
    b.box((0.0, 0, 0.86), (0.25, 0.34, 0.18), 'warm_grey', bevel=0.04)                              # pelvis
    legs = (((0.02, -0.11, 0.88), (0.31, -0.12, 0.76), (0.24, -0.12, 0.42), (0.43, -0.12, 0.40)),     # near leg forward
            ((-0.02, 0.11, 0.88), (-0.17, 0.12, 0.54), (-0.46, 0.12, 0.36), (-0.55, 0.12, 0.19)))     # far leg pushing off
    for hip, knee, ankle, toe in legs:
        tube(b, [hip, knee, ankle], [0.10, 0.085, 0.075], 'cream', sides=6, band=lambda i, k: (None, 'cream_dk')[i])
        b.ball(knee, 0.092, 'orange', sides=6, rings=3)
        beam(b, ankle, toe, (0.15, 0.13), 'grey_dk', ext=0.05, bevel=0.025)
        tt = Vector(toe) + (Vector(toe) - Vector(ankle)).normalized() * 0.01
        b.box(tt, (0.10, 0.155, 0.10), 'orange', rot=(Vector(toe) - Vector(ankle)).to_track_quat('X', 'Z').to_matrix().to_4x4())
    arms = (((0.16, -0.22, 1.25), (-0.06, -0.25, 1.06), (-0.21, -0.24, 1.20)),                       # near arm back
            ((0.16, 0.22, 1.25), (0.36, 0.25, 1.08), (0.50, 0.22, 1.25)))                            # far arm forward
    for sh, el, hand in arms:
        tube(b, [sh, el, hand], [0.075, 0.066, 0.058], 'cream', sides=6, band=lambda i, k: (None, 'cream_dk')[i])
        b.ball(sh, 0.10, 'orange', sides=6, rings=3)
        b.ball(hand, 0.08, 'grey_dk', sides=6, rings=3)
    for z, x0, x1 in ((1.30, -0.98, -0.42), (0.98, -1.12, -0.50), (0.66, -0.92, -0.56)):
        tube(b, [(x0, 0.0, z), (x1, 0.0, z)], [0.0, 0.05], 'cyan', sides=4, mat='glow_cyan')          # speed streaks
    d, R, U = cam_basis()
    return {'post': Rz(math.atan2(R.y, R.x)), 'detached_ok': True}


def flare_icon(b, v):          # sparks fly free of the flare: icon only
    flare_body(b)
    if v == 1:                      # painted flame tongues: glow would wash out to cream without bloom
        b.loft([(0, 0, 0.318, 0.026, 0.026), (0.004, 0, 0.355, 0.06, 0.055), (0.016, 0, 0.405, 0.052, 0.048), (0.034, 0, 0.455, 0.026, 0.024),
                (0.026, 0, 0.51, 0.0, 0.0)], 'orange', sides=6,
               band=lambda i, k: ('#FFE06A', '#FFB53A', '#F58A2A', '#E85A2A')[i])
        b.loft([(-0.01, 0, 0.33, 0.024, 0.024), (-0.035, 0, 0.38, 0.032, 0.03), (-0.06, 0, 0.44, 0.0, 0.0)], 'orange', sides=6,
               band=lambda i, k: ('#FFB53A', '#F58A2A')[i])
    for x, y, z, r in ((0.075, 0.0, 0.40, 0.016), (-0.065, 0.02, 0.44, 0.013), (0.06, -0.02, 0.49, 0.012), (-0.02, 0.0, 0.52, 0.01)):
        b.ball((x, y, z), r, EMBER, sides=4, rings=2, mat='glow_amber')                                # sparks
    d, R, U = cam_basis()
    return {'post': frame_from(R * 0.72 + U * 0.69 - d * 0.10, -d), 'detached_ok': True}


def meteor_icon(b, v):
    meteor_rock(b, 0, zmin=None)
    return {}


# ---------------------------------------------------------------- build, check, export

GROUND = dict(ao=0.6, fade=0.25)
GEAR = dict(ao_dist=0.12, ao=0.5, fade=0.1, ground=False)
MODELS = [  # file, builder, variant, budget, shade, kind ('ground' | 'icon'), icon key, centre on bbox
    ('meteor_0', meteor, 0, 320, dict(ao_dist=0.5, **GROUND), 'ground', None, False),
    ('meteor_1', meteor, 1, 320, dict(ao_dist=0.5, **GROUND), 'ground', None, False),
    ('backpack', backpack, 0, 260, dict(ao_dist=0.15, ao=0.5, fade=0.15), 'ground', None, True),
    ('flare', flare, 0, 90, dict(ao_dist=0.06, ao=0.45, fade=0.1), 'ground', None, True),
    ('beacon', beacon, 0, 320, dict(ao_dist=0.3, ao=0.6, fade=0.2), 'ground', None, False),
    ('flare_icon', flare_icon, 1, 999, dict(GEAR), 'icon', 'flare', False),
    ('part_icon', part, 0, 999, dict(GEAR), 'icon', 'part', False),
    ('meteor_icon', meteor_icon, 0, 999, dict(ao_dist=0.3, ao=0.5, fade=0.1, ground=False), 'icon', 'meteor', False),
    ('codex_icon', codex, 0, 999, dict(GEAR), 'icon', 'codex', False),
    ('sprint_icon', sprint, 0, 999, dict(GEAR), 'icon', 'sprint', False),
]
NEW_MODELS = {'meteor_0', 'meteor_1', 'backpack', 'flare', 'beacon'}
NEW_ICONS = {'flare', 'part', 'meteor', 'codex', 'sprint'}

coll = kit.clean_scene()
results, notes, built, failed = [], [], {}, 0
for full, fn, v, budget, shade_kw, kind, key, centre in MODELS:
    if ONLY and full not in ONLY and full.split('_')[0] not in ONLY:
        continue
    b = kit.Builder(full, seed=900 + v * 17 + len(full))
    info = fn(b, v) or {}
    if 'post' in info:
        bmesh.ops.transform(b.bm, matrix=info['post'], verts=b.bm.verts[:])
    if kind == 'ground':
        if centre:
            xs = [p.co.x for p in b.bm.verts]
            ys = [p.co.y for p in b.bm.verts]
            cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
            for p in b.bm.verts:
                p.co.x -= cx
                p.co.y -= cy
        for p in b.bm.verts:                       # flat base sunk 4 cm, nothing deeper
            p.co.z = max(p.co.z, -0.04)
    solid_r = None
    if info.get('solid'):
        solid_r = max(math.hypot(p.co.x, p.co.y) for prt in info['solid'] for p in prt.verts if p.is_valid)
    ob = b.finish(coll, **shade_kw)
    me = ob.data
    isl = integrity.islands_of(me)
    bad, co = integrity.floating(me, isl)
    nfloat = sum(len(c) for c in bad)
    used = {i for p in me.polygons for i in p.vertices}
    loose = len(me.vertices) - len(used)
    lo = [min(c[i] for c in co) for i in range(3)]
    hi = [max(c[i] for c in co) for i in range(3)]
    for comp in bad:
        for i in comp:
            vs = {x for f in isl[i] for x in me.polygons[f].vertices}
            cen = sum((co[x] for x in vs), Vector()) / len(vs)
            print('  FLOATING part in %s: centre (%.2f, %.2f, %.2f), %d faces' % (full, cen.x, cen.y, cen.z, len(isl[i])))
    tris = kit.tri_count(ob)
    glow = [p for p in me.polygons if me.materials[p.material_index].name.startswith('glow')]
    gfrac = sum(p.area for p in glow) / max(1e-9, sum(p.area for p in me.polygons))
    loose_ok = nfloat == 0 or info.get('detached_ok')       # icon-only speed streaks are meant to stand apart
    ok = tris <= budget and loose_ok and loose == 0 and len(me.materials) <= 3 and \
        (kind != 'ground' or -0.05 <= lo[2] <= -0.03)
    if kind != 'icon':
        for o in bpy.data.objects:
            o.select_set(o is ob)
        bpy.context.view_layer.objects.active = ob
        path = os.path.join(OUT, full + '.glb')
        bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_copyright='Beyound-U · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0', export_apply=True,
                                  export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_yup=True)
        failed += 0 if ok else 1
        if ok and not NOCOPY and full in NEW_MODELS:
            shutil.copyfile(path, os.path.join(GAME, 'models', full + '.glb'))
            print('COPIED', os.path.join(GAME, 'models', full + '.glb'))
    if glow and kind != 'icon':
        gv = {i for p in glow for i in p.vertices if me.materials[p.material_index].name == 'glow_red'}
        if gv:
            gl = [min(co[i][j] for i in gv) for j in range(3)]
            gh = [max(co[i][j] for i in gv) for j in range(3)]
            far = max(gv, key=lambda i: co[i].x)
            notes.append('%s red glow centre (%.3f, %.3f, %.3f), box %.3f x %.3f x %.3f, furthest +X point (%.3f, %.3f, %.3f)' % (
                full, *[(gl[j] + gh[j]) / 2 for j in range(3)], *[gh[j] - gl[j] for j in range(3)], *co[far]))
    results.append('MODEL %-11s %3d tris (budget %d%s)  parts %2d  floating %d  loose %d  mats %d (%s)  size %.2f x %.2f x %.2f  '
                   'z %.3f..%.3f  bbox centre (%.2f, %.2f)  glow %.1f%%  %s%s' % (
                       full, tris, budget, '' if tris <= budget else ' OVER', len(isl), nfloat, loose, len(me.materials),
                       ','.join(m.name for m in me.materials), hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], lo[2], hi[2],
                       (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 100 * gfrac,
                       ('solid radius %.2f  ' % solid_r) if solid_r else '', 'ok' if ok else 'FAIL'))
    built[full] = (ob, lo, hi, kind, key)

for r in results:
    print(r)
for n_ in notes:
    print('NOTE', n_)
print('FAILED %d' % failed)


# ---------------------------------------------------------------- review renders and icons

FLOORS = {'orange': ('#F07A30', '#F59448'), 'charcoal': ('#4C4149', '#63565E'),
          'paleblue': ('#A9C4D6', '#C2D6E2'), 'teal': ('#3E9A84', '#52AE94')}

# Icons are drawn with no bloom behind them, so red and amber glow at the game's strength tone-maps to pink-white
# and pale peach. For the icon renders only (the GLBs are exported before this), a deeper emission colour at a low
# strength, over a dimmed base colour, keeps them saturated. Same values as export_sites.py.
ICON_GLOW = {'glow_red': ((1.0, 0.08, 0.04), 0.6, 0.3),       # emission colour, strength, base colour dim
             'glow_amber': ((1.0, 0.45, 0.05), 0.8, 0.3)}


def icon_glow():
    """Emission colour and strength; the lit base colour dimmed (x dim) and no specular sheen (a glossy face
    picks up the pale ambient), so the emission sets the hue."""
    for name, (rgb, strength, dim) in ICON_GLOW.items():
        m = bpy.data.materials.get(name)
        if not m:
            continue
        nt = m.node_tree
        bsdf = nt.nodes['Principled BSDF']
        bsdf.inputs['Emission Color'].default_value = (*rgb, 1)
        bsdf.inputs['Emission Strength'].default_value = strength
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
        mul = nt.nodes.new('ShaderNodeMix')
        mul.data_type, mul.blend_type = 'RGBA', 'MULTIPLY'
        mul.inputs['Factor'].default_value = 1.0
        mul.inputs[7].default_value = (dim, dim, dim, 1)
        vc = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeVertexColor')
        nt.links.new(vc.outputs['Color'], mul.inputs[6])
        nt.links.new(mul.outputs[2], bsdf.inputs['Base Color'])


def make_floor(name, c0, c1, radius=20, n=34):
    b = kit.Builder('Floor_' + name, 3)
    rng, bm = b.rng, b.bm
    grid = [[bm.verts.new(((i - n / 2) * radius * 2 / n + rng.uniform(-.2, .2), (j - n / 2) * radius * 2 / n + rng.uniform(-.2, .2), 0))
             for j in range(n + 1)] for i in range(n + 1)]
    for i in range(n):
        for j in range(n):
            q = (grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])
            for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])) if (i + j) % 2 else ((q[0], q[1], q[3]), (q[1], q[2], q[3])):
                f = bm.faces.new(tri)
                b.paint([f], kit.col(c0).lerp(kit.col(c1), rng.uniform(0, 0.6)), 'matte')
    return b.finish(coll, shade=False)


if RENDERS:
    os.makedirs(RENDERS, exist_ok=True)
    floors = {k: make_floor(k, *c) for k, c in FLOORS.items()}
    kit.stage(coll, mist=(80, 600), moons=False)
    cam = kit.camera(coll, (0, -5, 1), (0, 0, 0), lens=50)
    scene = bpy.context.scene
    # ordinary rocks and the astronaut, for comparison and scale in the lineup; the supply crate, which the dropped
    # backpack must not be mistaken for
    extra = []
    for fname in ('rock_0.glb', 'rock_1.glb', 'Astronaut.glb', 'crate.glb'):
        p = os.path.join(GAME, 'models', fname)
        if os.path.exists(p):
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=p)
            new = [o for o in bpy.data.objects if o not in before]
            roots = [o for o in new if o.parent is None]
            extra.append((fname, roots, new))
    for _, _, new in extra:
        for o in new:
            o.hide_render = True

    def show(obs, floor, extras=()):
        for o, *_ in built.values():
            o.hide_render = o not in obs
        for k, f in floors.items():
            f.hide_render = k != floor
        for fname, _, new in extra:
            for o in new:
                o.hide_render = fname not in extras

    groups = {}
    for full, (ob, lo, hi, kind, key) in built.items():
        if kind == 'icon':
            continue
        groups.setdefault(full.rsplit('_', 1)[0] if full[-2] == '_' else full, []).append((ob, lo, hi))
    for name, items in groups.items():
        w = max(max(hi[0] - lo[0], hi[1] - lo[1]) for _, lo, hi in items)
        h = max(hi[2] - min(0, lo[2]) for _, lo, hi in items)
        step = w * 1.15
        for n, (ob, lo, hi) in enumerate(items):
            ob.location = ((n - (len(items) - 1) / 2) * step, 0, 0)
        span = step * (len(items) - 1) + w
        dist = max(span * 0.75 / math.tan(math.radians(19.8)), h * 5.0)
        tgt = Vector((0, 0, h * 0.42))
        for fl in FLOORS:
            show([ob for ob, _, _ in items], fl)
            cam.location = tgt + view_dir(30, 20) * dist
            kit.look_at(cam, tgt)
            kit.render(os.path.join(RENDERS, '%s_%s.png' % (name, fl)), res=(1200, 640), samples=24)
        show([ob for ob, _, _ in items], 'teal')
        cam.location = tgt + view_dir(205, 24) * dist
        kit.look_at(cam, tgt)
        kit.render(os.path.join(RENDERS, '%s_back.png' % name), res=(1200, 640), samples=16)
        for ob, _, _ in items:
            ob.location = (0, 0, 0)

    # everything together, about 8-16 m away, beside two ordinary rocks and the astronaut
    place = {'meteor_0': (-3.2, 5.0, 0.4), 'meteor_1': (3.6, 7.5, -0.5), 'beacon': (0.6, 3.2, 0.0), 'backpack': (-1.4, 0.2, 0.6),
             'flare': (1.6, 0.0, 0.3)}
    present = [built[k][0] for k in place if k in built]
    for k, (x, y, rz) in place.items():
        if k in built:
            built[k][0].location = (x, y, 0)
            built[k][0].rotation_euler = (0, 0, rz)
    for fname, roots, _ in extra:
        loc = {'rock_0.glb': (-6.0, 9.0), 'rock_1.glb': (6.5, 3.5), 'Astronaut.glb': (-0.3, 1.6)}.get(fname)
        for o in roots if loc else ():
            o.location = (loc[0], loc[1], 0)
    for fl in FLOORS:
        show(present, fl, extras=('rock_0.glb', 'rock_1.glb', 'Astronaut.glb'))
        cam.location = (0, -9.5, 4.2)
        kit.look_at(cam, (0, 4, 0.5))
        kit.render(os.path.join(RENDERS, 'all_%s.png' % fl), res=(1600, 800), samples=24)
    show(present, 'orange', extras=('rock_0.glb', 'rock_1.glb', 'Astronaut.glb'))
    kit.silhouette(present, True)
    kit.render(os.path.join(RENDERS, 'all_silhouette.png'), res=(1600, 800), samples=8)
    kit.silhouette(present, False)

    # the dropped backpack between two supply crates, 8 m and 16 m from the game's camera (3.1 m up, 50 degree
    # view), the pack turned two ways: from there it must not be mistaken for a crate
    crate = next((roots for fname, roots, _ in extra if fname == 'crate.glb'), None)
    if 'backpack' in built and crate:
        pack, copies = built['backpack'][0], []
        for y, dx in ((8.0, 1.3), (16.0, 2.0)):
            for src, x, rz in [(pack, -dx, 0.5), (pack, 0.0, 3.7)] + [(o, dx, 0.3) for o in crate] + \
                              [(o, -2 * dx, 2.0) for o in crate]:
                o = src.copy()
                coll.objects.link(o)
                o.rotation_mode, o.location, o.rotation_euler, o.hide_render = 'XYZ', (x, y, 0), (0, 0, rz), False
                copies.append(o)
        cam.data.sensor_fit, cam.data.angle_y = 'VERTICAL', math.radians(50)
        cam.location = (0, 0, 3.15)
        kit.look_at(cam, (0, 12, 0.3))
        for fl in FLOORS:
            show([], fl)
            kit.render(os.path.join(RENDERS, 'pack_vs_crate_%s.png' % fl), res=(1600, 800), samples=24)
        show([], 'orange')
        kit.silhouette([pack] + crate, True)
        kit.render(os.path.join(RENDERS, 'pack_vs_crate_silhouette.png'), res=(1600, 800), samples=8)
        kit.silhouette([pack] + crate, False)
        for o in copies:
            bpy.data.objects.remove(o)
        cam.data.sensor_fit, cam.data.lens = 'AUTO', 50
    for o, *_ in built.values():
        o.location = (0, 0, 0)
        o.rotation_euler = (0, 0, 0)

    # icons: alone, transparent, orthographic, filling 80% of the frame (as export_sites.py)
    scene.use_nodes = False
    scene.render.film_transparent = True
    icon_glow()
    for f in floors.values():
        f.hide_render = True
    for light in bpy.data.lights:
        if light.name == 'Sun':
            light.energy = 5.5
    cam.data.type = 'ORTHO'
    for full, (ob, lo, hi, kind, key) in built.items():
        if not key:
            continue
        show([ob], None)
        d = view_dir(32, 24)
        right = (-d).cross(Vector((0, 0, 1))).normalized()
        up = right.cross(-d).normalized()
        us = [vtx.co.dot(right) for vtx in ob.data.vertices]
        vs = [vtx.co.dot(up) for vtx in ob.data.vertices]
        cu, cv = (min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2
        cam.data.ortho_scale = max(max(us) - min(us), max(vs) - min(vs)) / 0.8
        tgt = right * cu + up * cv + d * ((min(vtx.co.dot(d) for vtx in ob.data.vertices) + max(vtx.co.dot(d) for vtx in ob.data.vertices)) / 2)
        cam.location = tgt + d * 20
        kit.look_at(cam, tgt)
        path = os.path.join(RENDERS, 'icon_%s.png' % key)
        kit.render(path, res=(256, 256), samples=32)
        if failed == 0 and not NOCOPY and key in NEW_ICONS:
            shutil.copyfile(path, os.path.join(GAME, 'icons', key + '.png'))
            print('ICON', os.path.join(GAME, 'icons', key + '.png'))
