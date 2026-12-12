# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Sites used on every planet: wrecks, crate, alien ruins, outpost, crystal geyser, signal altar, jetpack,
plus icon-only gear models. Builds, checks, exports and renders every model.
blender -b --factory-startup -P export_sites.py -- <out_dir> [render_dir | norender] [only=name,name] [nocopy]

One GLB per model, one object each, vertex colours, +Z up, front facing -Y, origin at ground centre with the
base sunk 4 cm (the jetpack: origin where it touches the wearer's back). GLB copies go to game/public/models,
icons to game/public/icons (unless nocopy)."""
import math, os, shutil, sys
import bmesh
import bpy
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit
from kit import T, Rx, Ry, Rz

_argv = sys.argv
sys.argv = ['integrity', '--']
import integrity
sys.argv = _argv

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT = ARGS[0]
ONLY = next((a[5:].split(',') for a in ARGS[1:] if a.startswith('only=')), None)
NOCOPY = 'nocopy' in ARGS[1:]
rest = [a for a in ARGS[1:] if not a.startswith('only=') and a != 'nocopy']
RENDERS = None if rest[:1] == ['norender'] else (rest[0] if rest else os.path.join(HERE, '..', 'renders', 'sites'))
GAME = os.path.normpath(os.path.join(HERE, '..', '..', 'game', 'public'))
os.makedirs(OUT, exist_ok=True)

# hull plating: faded cream and grey, scorched orange stripe
HULL, HULL_2, HULL_GREY, HULL_GREY_2 = '#E2D3BC', '#D2C2AA', '#A39794', '#8C807F'
STRIPE, STRIPE_DK, SCORCH, SCORCH_2 = '#D9702E', '#A8542A', '#4A3036', '#5E3E3E'
INNER, RIB, RIB_DK, CABLE = '#3A2834', '#7E7280', '#5E5560', '#2E2230'
# alien stone: pale lavender, smooth
STONE, STONE_2, STONE_TOP, STONE_DK = '#D2C8D6', '#BFB4C6', '#E6DEE6', '#8E8098'
# outpost: player cream and orange, dirty
DIRT_CREAM, DIRT_CREAM_2, DIRT_ORANGE, RUST = '#D6C4A8', '#BCA88E', '#D27434', '#8E5A44'
# geyser rock
GROCK, GROCK_TOP, GROCK_DK = '#7E5A68', '#B08A86', '#4E3646'
SHARD, SHARD_2, BEAM = '#E4FDFF', '#9EEFFF', '#8FF4FF'
STEEL, STEEL_LT = '#A9C0DA', '#DCE4E2'


# ---------------------------------------------------------------- helpers

def tube(b, pts, radii, color, sides=4, mat='matte', band=None, caps=True, up=None, phase=0.0):
    """A bent limb through pts with a radius at each; radius 0 ends in a point. Closed.
    up: a fixed vector the cross-section keeps facing (for flat strips on a face)."""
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


def stone(b, c, size, n, side=GROCK, top=GROCK_TOP, under=GROCK_DK, seed=0):
    import random
    rng = random.Random(seed)
    pts = []
    for i in range(n):
        uu = max(-1.0, min(1.0, 1 - 2 * (i + 0.5) / n + rng.uniform(-0.12, 0.12)))
        th = i * 2.39996 + rng.uniform(-0.4, 0.4)
        r = math.sqrt(1 - uu * uu)
        pts.append(Vector((r * math.cos(th) * size[0], r * math.sin(th) * size[1], uu * size[2])) * rng.uniform(0.8, 1.0) + Vector(c))

    def colour(f):
        f.normal_update()
        return top if f.normal.z > 0.5 else (under if f.normal.z < -0.2 else side)
    return b.hull(pts, colour)


# ---------------------------------------------------------------- wrecks

def wreck(b, v):
    rng = b.rng
    if v == 0:      # a round mid-hull section, buried end down, torn end raised
        A0, A1, rx, ry = Vector((-2.5, 0, -0.9)), Vector((2.0, 0.2, 1.05)), 1.2, 1.05
        ts, rsc = (0.0, 0.3, 0.6, 0.86), (0.8, 1.0, 1.0, 1.0)
    else:           # the nose section, ploughed in torn end first, nose lifted
        A0, A1, rx, ry = Vector((-2.7, 0, 1.25)), Vector((2.3, 0.1, 0.12)), 1.15, 1.0
        ts, rsc = (0.0, 0.14, 0.36, 0.62, 0.86), (0.10, 0.55, 0.88, 1.0, 1.0)
    n = 8
    d = (A1 - A0).normalized()
    w = (Vector((0, 0, 1)) - d * d.z).normalized()
    u = d.cross(w)                        # angle 0 looks to -Y (the front)
    L = (A1 - A0).length
    phase = math.pi / n
    tE = ts[-1]

    def rs(t):
        for (t0, r0), (t1, r1) in zip(zip(ts, rsc), zip(ts[1:], rsc[1:])):
            if t <= t1:
                return r0 + (r1 - r0) * max(0.0, (t - t0) / (t1 - t0))
        return rsc[-1]

    def at(t, a, r=1.0):
        s = rs(t) * r
        return A0 + d * (t * L) + u * (rx * s * math.cos(a)) + w * (ry * s * math.sin(a))

    def frame(p, a):
        tg = -u * math.sin(a) + w * math.cos(a)
        nr = u * math.cos(a) + w * math.sin(a)
        return Matrix(((tg.x, nr.x, d.x, p.x), (tg.y, nr.y, d.y, p.y), (tg.z, nr.z, d.z, p.z), (0, 0, 0, 1)))

    ang = [phase + 2 * math.pi * k / n for k in range(n)]
    rings = [[at(t, a) for a in ang] for t in ts[:-1]]
    tt = [tE + rng.uniform(-0.08, 0.07) for _ in ang]
    rr = [rng.uniform(0.94, 1.04) for _ in ang]
    rings.append([at(tt[k], a, rr[k]) for k, a in enumerate(ang)])        # torn edge, ragged
    rings.append([at(tt[k], a, 0.84) for k, a in enumerate(ang)])         # plating thickness
    rings.append([at(tt[k] - 0.22, a, 0.80) for k, a in enumerate(ang)])  # dark inside
    nh = len(ts) - 1

    def band(i, k):
        if i == nh:
            return (HULL_GREY_2, SCORCH)[k % 2]
        if i > nh:
            return INNER
        if i == nh - 1 and k in (1, 7):
            return SCORCH
        return (HULL, HULL_2, HULL_GREY, HULL)[(k + i) % 4] if k % 3 != 2 else HULL_GREY_2
    skin(b, rings, HULL, band=band, capcol=(HULL_GREY_2, INNER))
    # a narrow orange stripe down each side, scorched toward the torn edge
    for k in (0, 3):
        def mid(t):
            m = (at(t, ang[k]) + at(t, ang[(k + 1) % n])) / 2
            c = A0 + d * (t * L)
            return m - (m - c).normalized() * 0.035
        t0 = 0.05 if v == 0 else 0.2
        beam(b, mid(t0), mid(tE - 0.14), (0.24, 0.24), STRIPE, ext=0.0)
        beam(b, mid(tE - 0.14), mid(tE - 0.09), (0.25, 0.25), SCORCH_2, ext=0.02)
    # spars along the inside wall run out past the torn edge; broken ribs arc between their ends
    spar = [math.radians(x) for x in (40, 90, 140)]
    for j, a in enumerate(spar):
        tube(b, [at(tE - 0.17, a, 0.84), at(tE + 0.10 + 0.04 * (j % 2), a, 0.84)], [0.08, 0.065], RIB, sides=4,
             band=lambda i, k: RIB_DK if k % 2 else None)
    arc = (20, 40, 65, 90, 115, 140, 155) if v == 0 else (40, 65, 90, 115, 140)
    tube(b, [at(tE + 0.10, math.radians(x), 0.84) for x in arc], [0.07] * len(arc), RIB, sides=4,
         band=lambda i, k: RIB_DK if k % 2 else None)
    arc2 = (140, 165, 190, 205) if v == 0 else (90, 65, 40, 20)
    tube(b, [at(tE + 0.02, math.radians(x), 0.86) for x in arc2], [0.065] * len(arc2), RIB_DK, sides=4)
    # torn plates peeling outward from the edge
    for k, c, tilt in ((1, HULL, 0.55), (3, HULL_GREY, 0.4), (6, SCORCH_2, 0.6)):
        if v == 1 and k == 6:
            k = 5
        p = at(tt[k] - 0.02, ang[k], rr[k])
        b.box(p + d * 0.20, (0.62, 0.06, 0.80), c, rot=frame(Vector(), ang[k]) @ Rx(-tilt))
    # dangling cables
    for a, c in ((math.radians(72), CABLE), (math.radians(115), 'orange_dk')):
        p = at(tE + 0.10, a, 0.84)
        g = at(tE + 0.18, a, 1.35)
        g.z = -0.06
        m1 = p.lerp(g, 0.4)
        m1.z = max(p.z * 0.35, 0.15)
        tube(b, [p, m1, g], [0.045, 0.045, 0.045], c, sides=3)
    # one small light still blinking
    a = math.radians(70)
    M = frame(at(0.45 if v == 0 else 0.28, a), a)
    b.box(Vector(), (0.22, 0.12, 0.22), HULL_GREY_2, m=M)
    b.box(Vector((0, 0.07, 0)), (0.12, 0.08, 0.12), 'cyan', m=M, mat='glow_cyan')
    if v == 1:
        for x, c in ((50, 'visor'), (80, 'visor_hi'), (110, 'visor')):          # cockpit windows, one cracked
            a = math.radians(x)
            b.box(Vector(), (0.34, 0.08, 0.30), c, m=frame(at(0.24, a), a), mat='gloss')
        a = math.radians(100)                                                    # broken fin
        M = frame(at(0.58, a, 0.9), a)
        b.loft([(0, 0, -0.1, 0.12, 0.7), (0, 0, 0.75, 0.10, 0.5), (0, 0, 1.05, 0.07, 0.18)], HULL, sides=4,
               band=lambda i, k: (HULL_GREY, STRIPE, SCORCH)[i] if k % 2 == 0 else (HULL_2, STRIPE_DK, SCORCH_2)[i],
               m=M @ Rx(-math.pi / 2) @ Ry(0.0) @ T(0, 0.25, 0))
    else:
        p = at(0.25, math.radians(260), 1.0)                                    # a bent plate against the buried end
        b.box(Vector((p.x + 0.4, p.y - 0.3, 0.04)), (1.0, 0.7, 0.08), HULL_GREY, rot=Rz(0.5) @ Rx(0.12))


# ---------------------------------------------------------------- crate

def crate(b, v, s=1.0):
    W, D, H = 1.0 * s, 0.7 * s, 0.6 * s
    z0 = -0.04
    b.box((0, 0, z0 + H / 2), (W, D, H), 'cream', bevel=0.07 * s)
    b.box((0, 0, z0 + H * 0.62), (W * 1.03, D * 1.04, H * 0.14), 'orange')                     # lid seam band
    for sx in (-1, 1):
        b.box((sx * W * 0.42, 0, z0 + H * 0.46), (W * 0.2, D * 1.06, H * 0.98), 'orange', taper=(1.0, 0.96))   # end panels
        b.box((sx * (W * 0.52 + 0.03 * s), 0, z0 + H * 0.70), (0.08 * s, D * 0.42, 0.08 * s), 'plum')         # handle grip
        b.box((sx * W * 0.25, 0, z0 + 0.03 * s), (0.12 * s, D * 0.96, 0.10 * s), 'grey_dk')                  # skids
    b.box((0, -D * 0.52, z0 + H * 0.40), (W * 0.30, 0.04 * s, 0.07 * s), 'cyan', mat='glow_cyan')     # lock strip
    b.box((0, -D * 0.505, z0 + H * 0.40), (W * 0.40, 0.04 * s, 0.13 * s), 'grey_dk')


# ---------------------------------------------------------------- alien ruins

def monolith(b, x, y, h, wd, th, lean=(0.0, 0.0), yaw=0.0, grooves=(), seed=0, groove=('cyan', 'glow_cyan')):
    """A tall smooth slab with a pinched waist and an off-centre tip; glowing grooves on its front face.
    groove: colour and material of the grooves (the ruins use the dimmer glow_leaf, the altar full cyan)."""
    lx, ly = lean
    zf = (-0.10, 0.22, 0.60, 0.86, 1.0)
    rs = ((0.92, 0.95), (0.70, 0.78), (1.0, 1.0), (0.80, 0.86), (0.22, 0.40))
    rings = []
    for z, (a, c) in zip(zf, rs):
        f = max(z, 0) ** 1.4
        rings.append((lx * f + (0.18 * wd if z == 1.0 else 0), ly * f, z * h, wd * a, th * c))
    m = T(x, y, 0) @ Rz(yaw)
    with b.at(m):
        b.loft(rings, STONE, sides=4, phase=math.pi / 4,
               band=lambda i, k: (STONE_DK, STONE_2, STONE, STONE_TOP)[min(3, i)] if k != 3 else (STONE_DK, STONE_2, STONE_2, STONE)[min(3, i)])

        def fp(s, zz):
            z = zz * h
            for r0, r1 in zip(rings, rings[1:]):
                if z <= r1[2]:
                    break
            t = (z - r0[2]) / (r1[2] - r0[2])
            X, Y, RX, RY = (r0[j] + (r1[j] - r0[j]) * t for j in (0, 1, 3, 4))
            return Vector((X + s * 0.707 * RX, Y - 0.707 * RY + 0.012, z))
        for g in grooves:
            pts = [fp(s, zz) for s, zz in g]
            tube(b, pts, [0.03] * len(pts), groove[0], sides=3, mat=groove[1], up=(0, 1, 0))


RUIN_GROOVE = ('leaf_tip', 'glow_leaf')        # old carvings, dimmer than working tech (cyan family, weaker glow)


def ruin(b, v):
    if v == 0:
        b.loft([(0, 0, -0.08, 2.3, 1.6), (0, 0, 0.16, 2.2, 1.5), (0.1, 0.05, 0.26, 1.7, 1.1)], STONE_2, sides=6,
               band=lambda i, k: (STONE_DK, STONE_2)[i % 2] if i < 2 else None)
        monolith(b, -0.6, 0.15, 5.6, 0.85, 0.42, lean=(0.55, 0.1), yaw=0.15, groove=RUIN_GROOVE,
                 grooves=[((-0.45, 0.12), (-0.45, 0.48), (0.35, 0.56), (0.35, 0.80)), ((0.55, 0.20), (0.55, 0.36))])
        monolith(b, 0.95, -0.2, 3.7, 0.62, 0.34, lean=(-0.35, -0.15), yaw=-0.35, groove=RUIN_GROOVE,
                 grooves=[((0.0, 0.10), (0.0, 0.40), (-0.5, 0.52), (-0.5, 0.75))])
        monolith(b, 0.2, 0.95, 2.2, 0.55, 0.3, lean=(0.7, 0.3), yaw=0.9, groove=RUIN_GROOVE,
                 grooves=[((0.3, 0.15), (0.3, 0.55))])
        stone(b, (-1.7, -0.6, 0.1), (0.5, 0.4, 0.32), 9, side=STONE_2, top=STONE, under=STONE_DK, seed=3)
    else:
        b.loft([(0, 0, -0.08, 2.9, 0.9), (0, 0, 0.14, 2.8, 0.85), (0, 0, 0.22, 2.4, 0.7)], STONE_2, sides=4, phase=math.pi / 4,
               band=lambda i, k: (STONE_DK, STONE_2)[i % 2] if i < 2 else None)
        left = [(-1.95, 0, -0.08), (-1.9, 0, 1.6), (-1.55, 0, 3.3), (-0.85, 0, 4.6), (0.05, 0, 5.2), (0.75, 0, 5.05)]
        lr = [0.48, 0.44, 0.40, 0.36, 0.32, 0.30]
        tube(b, left, lr, STONE, sides=4, up=(0, 1, 0), phase=math.pi / 4,
             band=lambda i, k: (STONE_DK if i == 0 else (STONE_2, STONE, STONE_TOP, STONE)[k]))
        right = [(2.0, 0.08, -0.08), (2.05, 0.08, 1.4), (1.85, 0.08, 2.7), (1.6, 0.08, 3.45)]
        rr = [0.50, 0.46, 0.42, 0.40]
        tube(b, right, rr, STONE, sides=4, up=(0, 1, 0), phase=math.pi / 4,
             band=lambda i, k: (STONE_DK if i == 0 else (STONE_2, STONE, STONE_TOP, STONE)[k]))
        # glowing groove lines along the front faces, in dashes
        for path, radii, idx in ((left, lr, ((0.6, 2.2), (2.6, 4.4))), (right, rr, ((0.4, 2.4),))):
            for t0, t1 in idx:
                pts = []
                for q in range(int(t0 * 2), int(t1 * 2) + 1):
                    t = q / 2
                    i = min(int(t), len(path) - 2)
                    f = t - i
                    p = Vector(path[i]).lerp(Vector(path[i + 1]), f)
                    r = radii[i] + (radii[i + 1] - radii[i]) * f
                    pts.append(p + Vector((0, -0.707 * r + 0.012, 0)))
                tube(b, pts, [0.03] * len(pts), RUIN_GROOVE[0], sides=3, mat=RUIN_GROOVE[1], up=(0, 1, 0))
        # the broken-off top lies at the foot of the right leg
        b.loft([(0, 0, -0.35, 0.38, 0.3), (0.1, 0, 0.6, 0.36, 0.28), (0.15, 0, 0.75, 0.2, 0.16)], STONE, sides=4, phase=math.pi / 4,
               band=lambda i, k: (STONE_2, STONE)[k % 2], m=T(1.75, -0.65, 0.15) @ Rz(0.6) @ Ry(1.25))


# ---------------------------------------------------------------- outpost

def outpost(b, v):
    # stilts on pads, braced
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box((sx * 1.0, sy * 0.82, 0.0), (0.34, 0.34, 0.12), 'grey_dk', taper=0.8)
            b.box((sx * 1.0, sy * 0.82, 0.58), (0.16, 0.16, 1.12), 'warm_grey', taper=0.85)
        beam(b, (sx * 1.0, -0.82, 0.15), (sx * 1.0, 0.82, 1.0), (0.08, 0.08), 'grey_dk')
    beam(b, (-1.0, 0.82, 0.2), (1.0, 0.82, 1.0), (0.08, 0.08), 'grey_dk')
    b.box((0, 0, 1.18), (2.5, 2.05, 0.2), 'grey_dk', taper=1.04)                                  # floor frame
    b.box((0, 0, 1.95), (2.4, 1.95, 1.45), DIRT_CREAM, bevel=0.08, taper=(0.94, 0.94))            # hut
    b.box((0, 0, 2.30), (2.38, 1.94, 0.20), DIRT_ORANGE, taper=(0.98, 0.98))                     # band
    b.box((0.05, 0.05, 2.78), (2.75, 2.3, 0.22), DIRT_ORANGE, bevel=0.06, rot=Ry(0.07) @ Rx(-0.04))   # roof, sagging
    # dents and a rust streak
    b.box((1.13, 0.25, 1.75), (0.10, 0.75, 0.55), DIRT_CREAM_2, rot=Ry(0.18) @ Rz(0.12))
    b.box((-0.25, 0.98, 1.65), (0.8, 0.10, 0.5), DIRT_CREAM_2, rot=Rx(-0.2))
    b.box((0.05, -0.97, 1.75), (0.12, 0.06, 0.85), RUST)
    # door, porch, ladder
    b.box((-0.55, -0.96, 1.80), (0.70, 0.10, 1.05), 'grey_dk')
    b.box((-0.55, -1.30, 1.12), (0.95, 0.70, 0.10), 'warm_grey')
    for x in (-0.82, -0.28):
        beam(b, (x, -1.95, -0.06), (x, -1.45, 1.12), (0.07, 0.07), 'orange_dk')
    for t in (0.22, 0.47, 0.72):
        p0 = Vector((-0.82, -1.95, -0.06)).lerp(Vector((-0.82, -1.45, 1.12)), t)
        beam(b, p0, p0 + Vector((0.54, 0, 0)), (0.06, 0.06), 'warm_grey', ext=0.02)
    # cracked window
    b.box((0.55, -0.955, 1.98), (0.72, 0.08, 0.56), DIRT_ORANGE)
    b.box((0.55, -0.99, 1.98), (0.58, 0.06, 0.42), 'visor', mat='gloss')
    for ang, ln in ((0.3, 0.30), (1.5, 0.16), (2.6, 0.22), (3.9, 0.18), (5.0, 0.26)):     # cracks from one impact
        cx, cz = 0.42 + math.cos(ang) * ln / 2, 2.04 + math.sin(ang) * ln / 2
        b.box((cx, -1.025, cz), (ln, 0.02, 0.022), STEEL_LT, rot=Ry(-ang))
    # collapsed antenna: mast snapped and folded over the roof edge, dish hanging
    beam(b, (0.85, 0.65, 2.75), (0.88, 0.70, 3.42), (0.1, 0.1), 'warm_grey')
    beam(b, (0.88, 0.70, 3.40), (1.55, 1.05, 2.55), (0.08, 0.08), 'warm_grey')
    b.ball((0.88, 0.70, 3.41), 0.08, 'grey_dk', sides=6, rings=3)
    b.loft([(0, 0, -0.04, 0.06, 0.06), (0, 0, 0.12, 0.38, 0.38), (0, 0, 0.08, 0.28, 0.28)], 'cream_dk', sides=7,
           band=lambda i, k: ('grey_dk', 'cream_dk', 'warm_grey')[i], m=T(1.57, 1.06, 2.52) @ Rx(2.4) @ Ry(0.5))
    # a crate beside it, against a stilt pad
    b.box((1.48, -0.78, 0.19), (0.72, 0.52, 0.46), 'cream_dk', bevel=0.04, rot=Rz(0.35))
    b.box((1.48, -0.78, 0.22), (0.76, 0.56, 0.10), DIRT_ORANGE, rot=Rz(0.35))


# ---------------------------------------------------------------- geyser

def geyser(b, v):
    b.loft([(0, 0, -0.06, 1.25, 1.15), (0.02, 0, 0.45, 1.0, 0.95), (0.06, 0.02, 1.0, 0.64, 0.6), (0.08, 0.02, 1.12, 0.52, 0.5),
            (0.08, 0.02, 0.85, 0.30, 0.28)], GROCK, sides=7,
           band=lambda i, k: ((GROCK_DK, GROCK)[k % 2], (GROCK, GROCK_TOP)[k % 2], GROCK_TOP, GROCK_DK)[i])
    # glowing cracks down the cone
    for a, t0 in ((0.4, 0.0), (2.6, 0.1), (4.4, 0.05)):
        pts = []
        for j, z in enumerate((0.05, 0.45, 0.95)):
            r = (1.18, 0.95, 0.62)[j] * math.cos(math.pi / 7) + 0.01
            aa = a + (0.12, -0.1, 0.08)[j]
            pts.append((0.02 + r * math.cos(aa), r * math.sin(aa) * 0.95, z))
        tube(b, pts, [0.06, 0.05, 0.035], 'crystal_lt', sides=3, mat='glow_magenta')
    for c, s, sd in (((1.1, 0.5, 0.05), (0.38, 0.32, 0.28), 1), ((-0.9, -0.7, 0.05), (0.42, 0.34, 0.24), 2), ((-0.4, 1.0, 0.04), (0.3, 0.3, 0.2), 3)):
        stone(b, c, s, 9, seed=sd)
    mouth = Vector((0.08, 0.02, 0.85))
    for dx, dy, r, h in ((0.0, 0.0, 0.26, 1.65), (0.5, 0.2, 0.2, 1.2), (-0.45, 0.3, 0.19, 1.15), (0.1, -0.55, 0.18, 1.05), (-0.3, -0.4, 0.15, 0.9)):
        b.crystal(mouth + Vector((dx * 0.25, dy * 0.25, 0)), (dx, dy, 1.0), r, h)
    b.crystal((0.95, -0.35, 0.05), (0.6, -0.2, 1), 0.13, 0.6)


# ---------------------------------------------------------------- altar

ALTAR_R, ALTAR_PILLAR_H = 5.2, 5.0
SHARD_Z0, SHARD_H = 1.95, 1.35


def shard(b, z0=SHARD_Z0):
    b.loft([(0, 0, z0, 0, 0), (0, 0, z0 + 0.55 * SHARD_H / 1.35, 0.34, 0.30), (0.03, 0, z0 + 0.78 * SHARD_H / 1.35, 0.28, 0.25),
            (0.06, 0.02, z0 + SHARD_H, 0, 0)], SHARD, sides=6, mat='glow_cyan',
           band=lambda i, k: (SHARD_2, SHARD, SHARD)[(k + i) % 3])


def altar(b, v):
    b.loft([(0, 0, -0.06, 5.95, 5.95), (0, 0, 0.06, 5.9, 5.9), (0, 0, 0.1, 5.6, 5.6)], STONE_DK, sides=12,
           band=lambda i, k: (STONE_DK, '#A698AE')[k % 2] if i < 1 else None)
    b.loft([(0, 0, 0.0, 3.2, 3.2), (0, 0, 0.32, 3.2, 3.2), (0, 0, 0.38, 3.0, 3.0)], STONE_2, sides=10,
           band=lambda i, k: (STONE_2, STONE)[k % 2] if i == 0 else STONE_TOP)
    b.loft([(0, 0, 0.3, 2.1, 2.1), (0, 0, 0.66, 2.1, 2.1), (0, 0, 0.72, 1.95, 1.95)], STONE, sides=10,
           band=lambda i, k: (STONE, STONE_2)[k % 2] if i == 0 else STONE_TOP)
    # glowing spokes on the platform top
    for k in range(6):
        a = math.pi / 6 + k * math.pi / 3
        tube(b, [(math.cos(a) * 0.55, math.sin(a) * 0.55, 0.715), (math.cos(a) * 1.75, math.sin(a) * 1.75, 0.715)],
             [0.035, 0.035], 'cyan', sides=3, mat='glow_cyan')
    b.loft([(0, 0, 0.66, 0.45, 0.45), (0, 0, 0.80, 0.36, 0.36)], STONE_TOP, sides=6)                     # beam socket
    b.loft([(0, 0, 0.75, 0.075, 0.075), (0, 0, SHARD_Z0 + 0.12, 0.06, 0.06)], BEAM, sides=6, mat='glow_cyan')
    shard(b)
    for k in range(6):
        a = k * math.pi / 3 + math.pi / 2
        x, y = math.cos(a) * ALTAR_R, math.sin(a) * ALTAR_R
        lean_in = (-0.3 if k % 2 else 0.12)          # local -Y faces the centre
        monolith(b, x, y, ALTAR_PILLAR_H * (1.0 if k != 4 else 0.82), 0.75, 0.42,
                 lean=(0.0, lean_in), yaw=a - math.pi / 2,
                 grooves=[((-0.3, 0.12), (-0.3, 0.5), (0.3, 0.6), (0.3, 0.82))] if k % 2 == 0 else [((0.0, 0.15), (0.0, 0.6))])


# ---------------------------------------------------------------- jetpack (worn; origin at the back contact point)

JET_NOZZLES = ((-0.13, 0.20, -0.33), (0.13, 0.20, -0.33))


def jetpack(b, v):
    b.box((0, 0.06, 0.01), (0.40, 0.12, 0.50), 'cream', bevel=0.03, taper=(0.92, 1.0))           # back plate
    b.box((0, 0.17, 0.0), (0.12, 0.12, 0.40), 'orange', taper=(0.85, 1.0))                        # spine between tanks
    for s in (-1, 1):
        x = s * 0.13
        b.loft([(x, 0.20, -0.21, 0.095, 0.095), (x, 0.20, 0.02, 0.10, 0.10), (x, 0.20, 0.11, 0.10, 0.10),
                (x, 0.20, 0.21, 0.09, 0.09), (x, 0.20, 0.29, 0.0, 0.0)], 'cream', sides=6,
               band=lambda i, k: ('cream_dk' if k % 2 else 'cream', 'orange', 'cream', 'orange_dk')[i])
        b.loft([(x, 0.20, -0.18, 0.065, 0.065), (x, 0.20, -0.26, 0.048, 0.048), (x, 0.20, -0.33, 0.078, 0.078)],
               'grey_dk', sides=6, band=lambda i, k: ('grey_dk', 'plum')[i])
        b.box((s * 0.12, -0.03, 0.24), (0.075, 0.10, 0.07), 'plum', rot=Rx(0.4))                     # shoulder straps
        b.box((s * 0.18, -0.02, -0.19), (0.07, 0.08, 0.06), 'plum')                                   # waist straps
        b.box((s * 0.215, 0.20, 0.07), (0.03, 0.045, 0.045), 'cyan', mat='glow_cyan')                 # side lights
    b.box((0, 0.235, 0.12), (0.05, 0.03, 0.05), 'cyan', mat='glow_cyan')


# ---------------------------------------------------------------- icon-only gear

def heatboots(b, v):
    for s in (-1, 1):
        x, y = s * 0.20, s * 0.07
        b.box((x, y - 0.04, 0.025), (0.29, 0.47, 0.05), 'plum')
        b.box((x, y - 0.04, 0.065), (0.30, 0.48, 0.035), 'amber', mat='glow_amber')
        b.box((x, y - 0.04, 0.15), (0.27, 0.44, 0.15), 'grey_dk', bevel=0.03)
        b.box((x, y - 0.20, 0.16), (0.25, 0.17, 0.15), 'orange', bevel=0.03, taper=(0.95, 0.8))
        b.loft([(x, y + 0.06, 0.16, 0.13, 0.14), (x, y + 0.06, 0.46, 0.12, 0.13), (x, y + 0.06, 0.56, 0.135, 0.145)], 'cream', sides=6,
               band=lambda i, k: ('cream', 'cream', 'plum')[i] if k % 2 else ('cream_dk', 'cream', 'plum')[i])
        b.box((x, y - 0.06, 0.36), (0.17, 0.06, 0.2), 'orange', rot=Rx(-0.1))


def drill(b, v):
    b.box((0, 0, 0.42), (0.42, 0.17, 0.21), 'cream', bevel=0.03, taper=(1.0, 0.9))
    b.box((-0.22, 0, 0.42), (0.08, 0.19, 0.23), 'orange', bevel=0.02)
    b.box((0.02, -0.088, 0.46), (0.06, 0.02, 0.05), 'cyan', mat='glow_cyan')
    beam(b, (-0.06, 0, 0.36), (-0.13, 0, 0.12), (0.10, 0.12), 'grey_dk')
    b.box((-0.14, 0, 0.08), (0.24, 0.18, 0.10), 'orange', bevel=0.02)
    b.box((0.02, 0, 0.29), (0.04, 0.06, 0.08), 'plum')
    b.loft([(0, 0, 0, 0.08, 0.08), (0, 0, 0.10, 0.07, 0.07), (0, 0, 0.13, 0.045, 0.045)], 'grey_dk', sides=6,
           band=lambda i, k: ('grey_dk', 'warm_grey')[i % 2], m=T(0.20, 0, 0.42) @ Ry(math.pi / 2))
    tube(b, [(0.31, 0, 0.42), (0.74, 0, 0.42)], [0.035, 0.0], STEEL, sides=4)
    pts, radii = [], []
    for i in range(17):
        t = i / 16
        th = t * 6.2832 * 3.5
        r = 0.055 * (1 - t) + 0.01
        pts.append((0.31 + 0.42 * t, r * math.cos(th), 0.42 + r * math.sin(th)))
        radii.append(0.026 * (1 - t * 0.6))
    tube(b, pts, radii, STEEL_LT, sides=3)


def o2tank(b, v):
    b.loft([(0, 0, 0.0, 0.13, 0.13), (0, 0, 0.04, 0.17, 0.17), (0, 0, 0.62, 0.17, 0.17), (0, 0, 0.72, 0.12, 0.12),
            (0, 0, 0.78, 0.06, 0.06)], 'cream', sides=8, band=lambda i, k: ('grey_dk', 'cream' if k % 2 else 'cream_dk', 'cream', 'cream_dk')[i])
    for z in (0.14, 0.48):
        b.loft([(0, 0, z, 0.178, 0.178), (0, 0, z + 0.07, 0.178, 0.178)], 'cyan', sides=8, mat='glow_cyan')
    b.loft([(0, 0, 0.75, 0.05, 0.05), (0, 0, 0.88, 0.045, 0.045)], 'grey_dk', sides=6)
    b.box((0, 0, 0.88), (0.18, 0.05, 0.04), 'orange', bevel=0.0)
    b.box((0.0, -0.165, 0.34), (0.10, 0.03, 0.08), 'orange')


# ---------------------------------------------------------------- build, check, export

SCEN = dict(ao=0.6, fade=0.25)
MODELS = [  # file, builder, variant, budget, shade, kind ('ground' | 'worn' | 'icon'), icon key
    ('wreck_0', wreck, 0, 500, dict(ao_dist=0.9, **SCEN), 'ground', None),
    ('wreck_1', wreck, 1, 500, dict(ao_dist=0.9, **SCEN), 'ground', None),
    ('crate', crate, 0, 160, dict(ao_dist=0.25, ao=0.5, fade=0.2), 'ground', 'crate'),
    ('ruin_0', ruin, 0, 450, dict(ao_dist=0.9, **SCEN), 'ground', None),
    ('ruin_1', ruin, 1, 450, dict(ao_dist=0.9, **SCEN), 'ground', None),
    ('outpost', outpost, 0, 600, dict(ao_dist=0.6, **SCEN), 'ground', None),
    ('geyser_0', geyser, 0, 300, dict(ao_dist=0.5, **SCEN), 'ground', None),
    ('altar', altar, 0, 900, dict(ao_dist=1.0, **SCEN), 'ground', None),
    ('jetpack', jetpack, 0, 300, dict(ao_dist=0.12, ao=0.5, fade=0.1, ground=False), 'worn', 'jetpack'),
    ('shard', lambda b, v: shard(b, 0.0), 0, 999, dict(ground=False, fade=0.0), 'icon', 'shard'),
    ('heatboots', heatboots, 0, 999, dict(ao_dist=0.12, ao=0.5, fade=0.1), 'icon', 'heatboots'),
    ('drill', drill, 0, 999, dict(ao_dist=0.12, ao=0.5, fade=0.1, ground=False), 'icon', 'drill'),
    ('o2tank', o2tank, 0, 999, dict(ao_dist=0.15, ao=0.5, fade=0.1), 'icon', 'o2tank'),
]

coll = kit.clean_scene()
results, built, failed = [], {}, 0
for full, fn, v, budget, shade_kw, kind, key in MODELS:
    if ONLY and full not in ONLY and full.split('_')[0] not in ONLY:
        continue
    b = kit.Builder(full, seed=700 + v * 17 + len(full))
    fn(b, v)
    if kind == 'ground':
        xs = [p.co.x for p in b.bm.verts]
        ys = [p.co.y for p in b.bm.verts]
        cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
        if full in ('altar',):
            cx = cy = 0.0
        for p in b.bm.verts:                       # centre on the ground, flat base sunk 4 cm
            p.co.x -= cx
            p.co.y -= cy
            p.co.z = max(p.co.z, -0.04)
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
    rad = max(math.hypot(c.x, c.y) for c in co)
    ok = tris <= budget and nfloat == 0 and loose == 0 and len(me.materials) <= 3 and \
        (kind != 'ground' or -0.055 <= lo[2] <= -0.025)
    if kind != 'icon':
        for o in bpy.data.objects:
            o.select_set(o is ob)
        bpy.context.view_layer.objects.active = ob
        path = os.path.join(OUT, full + '.glb')
        bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_copyright='Beyound-U · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0', export_apply=True,
                                  export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_yup=True)
        failed += 0 if ok else 1
        if ok and not NOCOPY:
            shutil.copyfile(path, os.path.join(GAME, 'models', full + '.glb'))
            print('COPIED', os.path.join(GAME, 'models', full + '.glb'))
    results.append('MODEL %-10s %3d tris (budget %d%s)  parts %2d  floating %d  loose %d  mats %d  size %.2f x %.2f x %.2f  '
                   'z %.3f..%.3f  radius %.2f  %s' % (full, tris, budget, '' if tris <= budget else ' OVER', len(isl), nfloat, loose,
                                                    len(me.materials), hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], lo[2], hi[2], rad,
                                                    'ok' if ok else 'FAIL'))
    built[full] = (ob, lo, hi, kind, key)

for r in results:
    print(r)
print('ALTAR pillar ring radius %.2f, pillar height %.2f, shard from z %.2f to %.2f (centre %.2f)'
      % (ALTAR_R, ALTAR_PILLAR_H, SHARD_Z0, SHARD_Z0 + SHARD_H, SHARD_Z0 + SHARD_H * 0.5))
print('JETPACK nozzle tips', JET_NOZZLES)
print('FAILED %d' % failed)


# ---------------------------------------------------------------- review renders and icons

FLOORS = {'orange': ('#F07A30', '#F59448'), 'charcoal': ('#4C4149', '#63565E'),
          'paleblue': ('#A9C4D6', '#C2D6E2'), 'teal': ('#3E9A84', '#52AE94')}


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


def view_dir(az, el):
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))


# Icons are drawn with no bloom behind them, so red and amber glow at the game's strength tone-maps to pink-white
# and pale peach. For the icon renders only (the GLBs are exported before this), a deeper emission colour at a low
# strength, over a dimmed base colour, keeps them saturated. Same values as export_extras.py.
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


if RENDERS:
    os.makedirs(RENDERS, exist_ok=True)
    floors = {k: make_floor(k, *c) for k, c in FLOORS.items()}
    kit.stage(coll, mist=(80, 600), moons=False)
    cam = kit.camera(coll, (0, -5, 1), (0, 0, 0), lens=50)
    scene = bpy.context.scene

    def show(obs, floor):
        for o, *_ in built.values():
            o.hide_render = o not in obs
        for k, f in floors.items():
            f.hide_render = k != floor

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
            ob.location = ((n - (len(items) - 1) / 2) * step, 0, -lo[2] + 0.02 if name == 'jetpack' else 0)
        span = step * (len(items) - 1) + w
        dist = max(span * 0.75 / math.tan(math.radians(19.8)), h * 5.0)
        tgt = Vector((0, 0, h * 0.42))
        for fl in ('orange', 'charcoal'):
            show([ob for ob, _, _ in items], fl)
            cam.location = tgt + view_dir(30, 20) * dist
            kit.look_at(cam, tgt)
            kit.render(os.path.join(RENDERS, '%s_%s.png' % (name, fl)), res=(1200, 640), samples=24)
        show([ob for ob, _, _ in items], 'paleblue' if name in ('ruin', 'altar') else 'teal')
        cam.location = tgt + view_dir(205, 24) * dist
        kit.look_at(cam, tgt)
        kit.render(os.path.join(RENDERS, '%s_back.png' % name), res=(1200, 640), samples=16)
        for ob, _, _ in items:
            ob.location = (0, 0, 0)

    # everything together from about 15-25 m, on each floor
    place = {'wreck_0': (-8.5, 6.0), 'wreck_1': (-1.5, 9.5), 'ruin_0': (5.5, 8.0), 'ruin_1': (11.0, 11.0), 'outpost': (-4.5, -0.5),
             'geyser_0': (2.0, 1.0), 'crate': (-1.0, -3.0), 'altar': (0.0, 20.0), 'jetpack': (1.2, -4.0)}
    present = [built[k][0] for k in place if k in built]
    for k, (x, y) in place.items():
        if k in built:
            built[k][0].location = (x, y, 0.32 if k == 'jetpack' else 0)
    for fl in FLOORS:
        show(present, fl)
        cam.location = (0, -19.0, 7.5)
        kit.look_at(cam, (0, 7, 1.0))
        kit.render(os.path.join(RENDERS, 'all_%s.png' % fl), res=(1600, 800), samples=24)
    for o, *_ in built.values():
        o.location = (0, 0, 0)

    # icons: alone, transparent, orthographic, filling 80% of the frame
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
        d = view_dir(212 if key == 'jetpack' else 32, 24)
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
        if failed == 0 and not NOCOPY:
            shutil.copyfile(path, os.path.join(GAME, 'icons', key + '.png'))
            print('ICON', os.path.join(GAME, 'icons', key + '.png'))
