# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Planet 'earth' (the dying home world): harvestables, ruins, ground cover, the sapling and the Earth Engine.
Builds, checks, exports and renders every model.
blender -b --factory-startup -P export_earth.py -- <out_dir> [render_dir | norender] [only=name,name] [icons]

One GLB per variant, one object each, vertex colours, +Z up, origin at ground centre, base sunk 4 cm.
Icons of variant 0 of each harvestable go to game/public/icons/<item key>.png, GLB copies to game/public/models.
icons: build and check, then render and copy the icons only (no GLB export or copy, no review renders).

Besides integrity.py's floating test, every part must sink at least 1 cm into a neighbour (measured along its edges,
above the ground), a part that reaches the ground must go at least 2.5 cm under it, and glow stays under 5% of the
surface (the Engine, the game's hero machine, may glow more)."""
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
sys.argv = ['integrity', '--']
import integrity
sys.argv = _argv

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT = ARGS[0]
ONLY = next((a[5:].split(',') for a in ARGS[1:] if a.startswith('only=')), None)
ICONS_ONLY = 'icons' in ARGS[1:]
rest = [a for a in ARGS[1:] if not a.startswith('only=') and a != 'icons']
RENDERS = None if rest[:1] == ['norender'] else (rest[0] if rest else os.path.join(HERE, '..', 'renders', 'earth'))
GAME = os.path.normpath(os.path.join(HERE, '..', '..', 'game', 'public'))
os.makedirs(OUT, exist_ok=True)

# Earth: rust, concrete, faded paint, salt, mud and sea glass; green only where life comes back
RUST, RUST_LT, RUST_DK = '#9A4E30', '#C0703F', '#5E3030'
CONC, CONC_LT, CONC_DK = '#A89A88', '#C8BBA6', '#6E6260'
PAINT_Y, PAINT_Y_DK, PAINT_R = '#D9B44A', '#B8933E', '#B0443A'
GLASS, GLASS_LT, GLASS_DK = '#4FB7A0', '#8FE0C8', '#2E7A78'
GRASS, GRASS_DK, GRASS_LT = '#B59A6A', '#8C7450', '#D8C08A'
SALT, SALT_DK = '#E6DCC8', '#C9BBA8'
MUD, MUD_LT, MUD_DK = '#7A6656', '#97836E', '#56444A'
LEAF, LEAF_LT, LEAF_DK = '#4E9A4A', '#7CC860', '#2F6E3E'
BARK, BARK_DK = '#6A4A3A', '#4E3634'
WOOD, WOOD_LT = '#8C7450', '#B59A6A'
TIN, TIN_LT = '#A89C94', '#C9BEB2'
DEW, DEW_DK = '#6FA89A', '#4E7E78'
WINDOW, WINDOW_2 = '#3A2830', '#4A3038'
STEEL, STEEL_LT, STEEL_DK = '#8E8288', '#B8ACA8', '#4E4450'
FLOOR, FLOOR_LT = '#9A8A78', '#B4A48E'
GROUND = -0.04          # the flat base cut


# ---------------------------------------------------------------- helpers

def orient(b, part, axis):
    """Open tubes: make the faces point away from the axis polyline (the game culls back faces)."""
    axis = [Vector(p) for p in axis]
    s = 0.0
    for f in part.faces:
        c = f.calc_center_median()
        best, bd = None, 1e9
        for i in range(len(axis) - 1):
            a, d = axis[i], axis[i + 1] - axis[i]
            t = max(0.0, min(1.0, (c - a).dot(d) / max(d.length_squared, 1e-12)))
            p = a + d * t
            if (c - p).length < bd:
                bd, best = (c - p).length, p
        s += f.normal.dot(c - best) * f.calc_area()
    if s < 0:
        bmesh.ops.reverse_faces(b.bm, faces=part.faces)
        for f in part.faces:
            f.normal_update()
    return part


def tube(b, pts, radii, color, sides=4, mat='matte', caps=(False, False), band=None, twist=0.0, up=None, phase=0.0):
    """A bent limb through pts with a radius at each; radius 0 ends in a point.
    up: the direction the first side faces (keeps square sections square to the world)."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    tb = bmesh.new()
    u = (pts[1] - pts[0]).normalized().orthogonal().normalized() if up is None else Vector(up).normalized()
    rings = []
    for i in range(n):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        u = (u - t * u.dot(t)).normalized()
        v = t.cross(u)
        if radii[i] <= 1e-6:
            rings.append([tb.verts.new(pts[i])])
        else:
            rings.append([tb.verts.new(pts[i] + radii[i] * (math.cos(phase + twist * i + 6.2832 * k / sides) * u
                                                            + math.sin(phase + twist * i + 6.2832 * k / sides) * v))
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
    if caps[0] and len(rings[0]) > 1:
        tb.faces.new(list(reversed(rings[0])))
    if caps[1] and len(rings[-1]) > 1:
        tb.faces.new(rings[-1])
    part = b._done(tb, color, mat=mat, facecolors=fc)
    return orient(b, part, pts)


def oloft(b, rings, color, m=None, **kw):
    """kit loft with an open end, with the face direction made sure."""
    part = b.loft(rings, color, m=m, **kw)
    M = b.stack[-1] @ (m or kit.I4)
    return orient(b, part, [M @ Vector(r[:3]) for r in rings])


def skin(b, rings, color, band=None, caps=(True, True), capcol=(None, None), mat='matte', m=None):
    """Closed (or bottom-open) skin through rings of points, all rings the same length."""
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
    for end, (on, c) in enumerate(zip(caps, capcol)):
        if on:
            f = tb.faces.new(list(reversed(vr[0])) if end == 0 else vr[-1])
            if c:
                fc[f] = c
    return b._done(tb, color, mat=mat, m=m, facecolors=fc)


def beam(b, p0, p1, w, color, ext=0.03, **kw):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    w = w if isinstance(w, tuple) else (w, w)
    return b.box((p0 + p1) / 2, (w[0], w[1], d.length + 2 * ext), color, rot=rot, **kw)


def plank(b, p0, p1, w, t, color, roll=0.0, ext=0.0, **kw):
    """A board from p0 to p1 lying flat across its slope: width w, thickness t."""
    p0, p1 = Vector(p0), Vector(p1)
    z = (p1 - p0).normalized()
    x = z.cross(Vector((0, 0, 1)))
    x = x.normalized() if x.length > 1e-4 else Vector((1, 0, 0))
    y = z.cross(x)
    rot = Matrix((x, y, z)).transposed().to_4x4() @ Rz(roll)
    return b.box((p0 + p1) / 2, (w, t, (p1 - p0).length + 2 * ext), color, rot=rot, **kw)


def block(b, c, size, color, taper=0.9, ch=0.025, rot=None, band=None, caps=(True, True), **kw):
    """Cheap chamfered block (20 triangles): four tapered sides, the top edges chamfered. c is the middle of the base."""
    sx, sy, sz = size[0] * 0.7071, size[1] * 0.7071, size[2]
    rings = [(0, 0, 0, sx, sy), (0, 0, sz - ch, sx * taper, sy * taper),
             (0, 0, sz, sx * taper - ch * 1.414, sy * taper - ch * 1.414)]
    return b.loft(rings, color, sides=4, phase=math.pi / 4, caps=caps, band=band,
                  m=T(Vector(c)) @ (rot if rot is not None else kit.I4), **kw)


def along(pos, direction, spin=0.0):
    """Matrix that puts local +Z along a direction at a position."""
    return T(Vector(pos)) @ Vector(direction).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Rz(spin)


def by_normal(b, part, top, side, under, tz=0.45, uz=-0.25):
    for f in part.faces:
        if f.is_valid:
            f.normal_update()
            b.paint([f], top if f.normal.z > tz else (under if f.normal.z < uz else side))
    return part


def stone(b, c, size, n, side=MUD, top=MUD_LT, under=MUD_DK, floor=-0.06, seed=None, mat='matte'):
    """Angular lump: hull of n points, at most 2n-4 triangles, flat base at `floor`."""
    rng = random.Random(seed) if seed is not None else b.rng
    pts = []
    for i in range(n):
        uu = max(-1.0, min(1.0, 1 - 2 * (i + 0.5) / n + rng.uniform(-0.12, 0.12)))
        th = i * 2.39996 + rng.uniform(-0.4, 0.4)
        r = math.sqrt(1 - uu * uu)
        p = Vector((r * math.cos(th) * size[0], r * math.sin(th) * size[1], uu * size[2])) * rng.uniform(0.8, 1.0) + Vector(c)
        p.z = max(p.z, floor)
        pts.append(p)

    def colour(f):
        f.normal_update()
        return top if f.normal.z > 0.5 else (under if f.normal.z < -0.2 else side)
    return b.hull(pts, colour, mat=mat)


def chunk(b, c, size, seed, rot=None, chip=(0.12, 0.38), corners=False, top=CONC_LT, side=CONC, under=CONC_DK):
    """Broken concrete: a box with every corner knocked off (or only its corners jittered, for small rubble)."""
    rng = random.Random(seed)
    R = (rot if rot is not None else kit.I4).to_3x3()
    pts = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            for sz in (-1, 1):
                s = (sx, sy, sz)
                corner = Vector([s[a] * size[a] * rng.uniform(0.82, 1.0) for a in range(3)])
                if corners:
                    pts.append(Vector(c) + R @ corner)
                    continue
                k = rng.uniform(*chip)
                for ax in range(3):
                    p = corner.copy()
                    p[ax] -= s[ax] * size[ax] * k * rng.uniform(0.6, 1.0)
                    pts.append(Vector(c) + R @ p)

    def colour(f):
        f.normal_update()
        return top if f.normal.z > 0.55 else (under if f.normal.z < -0.3 else side)
    return b.hull(pts, colour)


def torus(b, M, R, r, color, segs=8, sides=6, band=None, mat='matte'):
    """A closed ring in the local XY plane: segs around, sides in the tube."""
    tb = bmesh.new()
    vs = []
    for i in range(segs):
        a = 2 * math.pi * i / segs
        row = []
        for k in range(sides):
            t = 2 * math.pi * k / sides + math.pi / sides
            rr = R + r * math.cos(t)
            row.append(tb.verts.new((rr * math.cos(a), rr * math.sin(a), r * math.sin(t))))
        vs.append(row)
    fc = {}
    for i in range(segs):
        A, B = vs[i], vs[(i + 1) % segs]
        for k in range(sides):
            j = (k + 1) % sides
            f = tb.faces.new((A[k], A[j], B[j], B[k]))
            if band:
                c = band(i, k)
                if c is not None:
                    fc[f] = c
    return b._done(tb, color, mat=mat, m=M, facecolors=fc)


I_CAPS = ((0, 1, 2, 3, 10, 11), (10, 3, 4, 9), (9, 4, 5, 6, 7, 8))


def ibeam(b, pts, W=0.075, H=0.09, tf=0.024, tw=0.018, up=(0, 1, 0), band=None):
    """A steel I-beam swept along a bent polyline: flanges W wide (half) across `up`, H deep (half)."""
    prof = [(-W, -H), (W, -H), (W, -H + tf), (tw, -H + tf), (tw, H - tf), (W, H - tf), (W, H), (-W, H), (-W, H - tf),
            (-tw, H - tf), (-tw, -H + tf), (-W, -H + tf)]
    pts = [Vector(p) for p in pts]
    n = len(pts)
    tb = bmesh.new()
    u = Vector(up)
    rings = []
    for i in range(n):
        if i == 0:
            t = pts[1] - pts[0]
        elif i == n - 1:
            t = pts[-1] - pts[-2]
        else:
            t = (pts[i] - pts[i - 1]).normalized() + (pts[i + 1] - pts[i]).normalized()
        t.normalize()
        u = (u - t * u.dot(t)).normalized()
        v = t.cross(u)
        rings.append([tb.verts.new(pts[i] + u * pu + v * pv) for pu, pv in prof])

    def side(i, k):       # k: profile edge. 0 and 6 are the flange faces, 3 and 9 the web
        if band:
            c = band(i, k)
            if c is not None:
                return c
        if k in (0, 6):
            return (RUST_LT, RUST)[(i + k // 6) % 2]
        if k in (3, 9):
            return RUST_DK
        return RUST
    fc = {}
    m = len(prof)
    for i in range(n - 1):
        for k in range(m):
            j = (k + 1) % m
            fc[tb.faces.new((rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]))] = side(i, k)
    for end, ring in ((0, rings[0]), (1, rings[-1])):
        for cap in I_CAPS:
            fc[tb.faces.new([ring[q] for q in cap])] = RUST_LT if end else RUST_DK     # a fresh cut shows bright steel
    return b._done(tb, RUST, facecolors=fc)


def rebar(b, pts, r=0.028):
    """Chunky square reinforcing bar, ribbed light and dark along its length."""
    return tube(b, pts, [r] * len(pts), RUST, sides=4, caps=(True, True), up=(0, 0, 1) if abs(Vector(pts[1]).z - Vector(pts[0]).z) < 0.5 * (Vector(pts[1]) - Vector(pts[0])).length else (1, 0, 0),
                band=lambda i, k: (RUST, RUST_DK, RUST_LT)[(i + k) % 3])


def leaf(b, root, yaw, length, width, lean=0.5, curl=0.5, base=LEAF_DK, tip=LEAF_LT):
    """kit.leaf's folded blade as one connected piece (kit.leaf makes every facet its own island)."""
    pts = []
    for i, t in enumerate((0, 0.4, 0.75, 1.0)):
        ang = lean + curl * t
        pts.append((width * (0.55, 1.0, 0.7, 0.0)[i], -length * math.sin(ang) * t, length * math.cos(lean + curl * t * 0.5) * t))
    tb = bmesh.new()
    L, R, Mi = [], [], []
    for w, y, z in pts:
        Mi.append(tb.verts.new((0, y + 0.25 * w, z - 0.02)))
        if w > 0:
            L.append(tb.verts.new((-w, y, z)))
            R.append(tb.verts.new((w, y, z)))
    for i in range(2):
        tb.faces.new((L[i], Mi[i], Mi[i + 1], L[i + 1]))
        tb.faces.new((R[i], R[i + 1], Mi[i + 1], Mi[i]))
    tb.faces.new((L[2], Mi[2], Mi[3]))
    tb.faces.new((R[2], Mi[3], Mi[2]))
    part = b._done(tb, base, m=T(Vector(root)) @ Rz(yaw))
    cb, ct = kit.col(base), kit.col(tip)
    zs = [v.co.z for v in part.verts]
    z0, z1 = min(zs), max(zs)
    for f in part.faces:
        for lp in f.loops:
            t = (lp.vert.co.z - z0) / max(z1 - z0, 1e-6)
            lp[b.col] = (*cb.lerp(ct, t ** 1.3), 1.0)
    return part


# ---------------------------------------------------------------- harvestables

def canister(b, M, h, r, dents=(), rust=2, valve=True, label=True):
    """An old oxygen bottle along local +Z of M: faded yellow, a red band, a dark foot ring, a brass valve and a
    red hand wheel on top. dents: (vertex angle, height, depth) pressed into the body."""
    zs = (-0.12, 0.04, 0.07, 0.30, 0.41, h - 0.16, h - 0.07, h)
    rs = (0.93, 0.93, 1.0, 1.0, 1.0, 1.0, 0.80, 0.38)

    def band(i, k):
        if i == 0:
            return (RUST_DK, CONC_DK)[k % 2]
        if i == 1:
            return RUST_DK
        if i == 3:
            return RUST if k == (rust + 4) % 8 else PAINT_R
        if i in (2, 4):
            if k == rust:
                return RUST
            if i == 4 and k == (rust + 1) % 8:
                return RUST_LT                  # paint flaking off
            return (PAINT_Y, PAINT_Y_DK)[(k + i // 2) % 2]
        if i == 5:
            return (PAINT_Y_DK, PAINT_Y)[k % 2] if k != rust else RUST
        return (RUST, RUST_DK)[k % 2]
    body = b.loft([(0, 0, z, r * s, r * s) for z, s in zip(zs, rs)], RUST, sides=8, band=band, m=M)
    W = b.stack[-1] @ M
    for ang, z, d in dents:
        cen = W @ Vector((r * math.cos(ang), r * math.sin(ang), z))
        inward = (W @ Vector((0, 0, z)) - cen).normalized()
        for vv in body.verts:
            dist = (vv.co - cen).length
            if dist < 0.12:
                vv.co += inward * d * (1 - dist / 0.12)
    if label:
        b.box((0, -r * 0.924, 0.55 * h), (0.13, 0.03, 0.10), CONC_LT, m=M)
    if valve:
        b.loft([(0, 0, h - 0.06, 0.06, 0.06), (0, 0, h + 0.075, 0.052, 0.052), (0, 0, h + 0.085, 0.04, 0.04),
                (0, 0, h + 0.165, 0.036, 0.036)], RUST_LT, sides=6, band=lambda i, k: (RUST_LT, RUST, RUST_DK)[i] if k % 3 else RUST, m=M)
        zw = h + 0.12
        torus(b, M @ T(0, 0, zw), 0.155, 0.030, PAINT_R, segs=6, sides=4,
              band=lambda i, k: RUST if (i == 4 and k == 1) else ('#8E3530' if k == 3 else PAINT_R))
        for a in (0.0, 2.0944, 4.1888):
            beam(b, (0, 0, zw), (0.155 * math.cos(a), 0.155 * math.sin(a), zw), (0.032, 0.026), '#8E3530', ext=0.0, m=M)
    else:   # the valve snapped off: a stub of the brass neck
        b.loft([(0, 0, h - 0.06, 0.06, 0.06), (0.0, 0, h + 0.05, 0.05, 0.05), (0.01, 0, h + 0.065, 0.03, 0.03)], RUST_LT, sides=6,
               band=lambda i, k: (RUST, RUST_LT)[k % 2], m=M)
    return body


def aircell(b, v):
    vx = lambda k: math.radians(22.5 + 45 * k)          # the body's vertex angles
    if v == 0:
        canister(b, Rz(0.35) @ Ry(0.04), 0.86, 0.28, dents=((vx(1), 0.30, 0.04), (vx(4), 0.70, 0.035)), rust=1)
    else:
        ca = Vector((-0.30, 0.15, 0))
        canister(b, T(ca) @ Rz(1.1) @ Ry(-0.05), 0.80, 0.26, dents=((vx(3), 0.41, 0.035),), rust=5)
        d = -0.5
        u = Vector((math.cos(d), math.sin(d), 0))
        base = ca + u * 0.21 + Vector((0, 0, 0.03))
        canister(b, T(base) @ Rz(d) @ Ry(math.pi / 2) @ Rz(0.6), 0.70, 0.24, dents=((vx(3), 0.35, 0.045), (vx(2), 0.60, 0.03)),
                 rust=4, valve=False, label=False)


def tin(b, M, r, h, label, rust=None, seam=0, top=TIN):
    """A sealed ration tin: eight sides, a printed label all round, a pressed rim on top."""
    def band(i, k):
        if i == 0:
            return RUST if k == rust else (TIN if k == seam else label)
        return (TIN_LT, TIN)[k % 2]
    return b.loft([(0, 0, -0.06, r, r), (0, 0, h - 0.028, r, r), (0, 0, h, r * 0.82, r * 0.82)], top, sides=8, band=band, m=M)


def lying(x, y, z, yaw, r, h):
    """Matrix for a tin lying on its side, centred at (x, y, z)."""
    return T(x, y, z) @ Rz(yaw) @ Ry(math.pi / 2) @ T(0, 0, -(h - 0.06) / 2)


def seedtin(b, v):
    if v == 0:      # a heap of tins; the front one has burst and a seedling is coming out
        tin(b, T(-0.10, 0.06, 0) @ Rz(0.2), 0.104, 0.20, LEAF_DK, rust=3)
        tin(b, T(0.09, 0.08, 0) @ Rz(0.1), 0.100, 0.21, PAINT_Y, seam=5)
        tin(b, T(0.01, -0.09, 0) @ Rz(0.5), 0.100, 0.17, PAINT_R, rust=6, seam=2, top=RUST_DK)
        tin(b, T(-0.005, 0.10, 0.225) @ Rx(-0.08) @ Ry(-0.10) @ Rz(0.7), 0.096, 0.20, LEAF_DK, rust=1, seam=4)
        tin(b, lying(-0.20, -0.10, 0.045, 1.25, 0.09, 0.19), 0.09, 0.19, PAINT_Y, rust=5)
        # the lid, prised up and bent over to the right
        b.loft([(0, 0, -0.012, 0.094, 0.094), (0, 0, 0.012, 0.094, 0.094)], TIN_LT, sides=8,
               band=lambda i, k: TIN if k % 2 else TIN_LT, m=T(0.085, -0.09, 0.155) @ Ry(2.35) @ T(-0.074, 0, 0))
        leaf(b, (0.0, -0.10, 0.12), -0.35, 0.25, 0.08, lean=0.30, curl=0.7, base=LEAF)
        leaf(b, (0.01, -0.09, 0.12), 2.6, 0.21, 0.075, lean=0.40, curl=0.6, base=LEAF)
        leaf(b, (0.0, -0.08, 0.12), 1.2, 0.16, 0.06, lean=0.20, curl=0.5, base=LEAF)
        # a broken crate board leaning on the heap from behind
        F = Vector((-0.34, 0.32, -0.07))
        top = Vector((-0.005, 0.10, 0))
        dr = (F - top).normalized()
        dr.z = 0
        P = top + dr.normalized() * 0.08 + Vector((0, 0, 0.405))
        plank(b, F, P + (P - F).normalized() * 0.12, 0.12, 0.05, lambda f: WOOD_LT if abs(f.normal.z) > 0.5 else WOOD,
              taper=(0.55, 1.0), slant=(0.025, 0.0))
    else:           # what is left of a crate: its floor, the back wall, a corner post
        block(b, (0, 0.02, -0.06), (0.68, 0.46, 0.10), WOOD, taper=0.97, ch=0.015,
              band=lambda i, k: (WOOD, BARK)[k % 2])
        for z, c in ((0.09, WOOD_LT), (0.205, WOOD)):
            b.box((0.0, 0.225, z), (0.66, 0.05, 0.13), c)
        b.box((0.25, 0.195, 0.215), (0.16, 0.02, 0.05), PAINT_R)        # stencil on the back wall
        plank(b, (-0.31, 0.24, 0.07), (-0.31, -0.13, 0.10), 0.13, 0.05, WOOD_LT, roll=math.pi / 2, taper=(1.0, 0.5), slant=(0.0, 0.03))
        b.box((-0.31, 0.225, 0.20), (0.07, 0.07, 0.48), BARK, taper=(0.9, 0.6), slant=(0.0, -0.02))
        tin(b, T(-0.13, 0.08, 0.07) @ Rz(0.4), 0.10, 0.20, LEAF_DK, rust=2, seam=6)
        tin(b, T(0.055, 0.09, 0.07) @ Rz(1.3), 0.10, 0.18, PAINT_R, seam=1)
        tin(b, lying(-0.04, 0.07, 0.31, 0.15, 0.092, 0.19), 0.092, 0.19, PAINT_Y, rust=6)
        tin(b, lying(0.20, -0.25, 0.05, -0.6, 0.09, 0.18), 0.09, 0.18, LEAF_DK, rust=3, seam=5)


def dewtrap(b, v):
    """An old fog catcher: two rusted posts on concrete feet, a slatted panel, a gutter and a tank at the foot."""
    X = 0.52
    for sx in (-1, 1):
        block(b, (sx * X, 0, GROUND - 0.04), (0.28, 0.28, 0.26), CONC, taper=0.8, ch=0.03)
    lean = kit.I4 if v == 0 else T(0, 0, 0.12) @ Rx(0.17) @ Ry(-0.05) @ T(0, 0, -0.12)
    slat_col = lambda n: (lambda f: SALT_DK if f.normal.z > 0.5 else (DEW, DEW_DK)[n % 2])
    with b.at(lean):
        for sx in (-1, 1):
            block(b, (sx * X, 0, -0.08), (0.12, 0.12, 1.84), RUST, taper=0.85, ch=0.02,
                  band=lambda i, k: (RUST, RUST_DK)[k % 2] if i == 0 else RUST_LT)
        b.box((0, 0, 1.62), (2 * X + 0.06, 0.08, 0.10), RUST_DK)
        gutter = b.box((0, 0, 0.55), (2 * X + 0.06, 0.16, 0.08), RUST)
        b.inset(gutter.where(lambda f: f.normal.z > 0.9), 0.025, -0.04, inner=GLASS_DK, rim=RUST_DK, inner_mat='gloss')
        for n in range(6):
            if v == 1 and n == 3:
                continue
            b.box((0, 0, 0.70 + n * 0.165), (2 * X + 0.05, 0.04, 0.12), slat_col(n), rot=Rx(0.4))
        if v == 1:      # a slat torn loose at one end, hanging onto the one below
            L, R = Vector((-X + 0.01, 0, 1.19)), Vector((0.32, 0, 0.935))
            a = math.atan2(-(R.z - L.z), R.x - L.x)
            b.box((L + R) / 2, ((R - L).length + 0.03, 0.04, 0.12), slat_col(3), rot=Ry(a) @ Rx(0.4))
    W = b.stack[-1] @ lean
    # tank: an old drum catching the drip
    tx, ty = X + 0.08, -0.34
    tank = b.loft([(tx, ty, -0.10, 0.17, 0.17), (tx, ty, 0.12, 0.176, 0.176), (tx, ty, 0.30, 0.17, 0.17), (tx, ty, 0.40, 0.176, 0.176),
                   (tx, ty, 0.44, 0.15, 0.15)], PAINT_R, sides=8,
                  band=lambda i, k: (RUST_DK, RUST, PAINT_R if k != 2 else RUST, RUST_LT)[i])
    b.inset(tank.where(lambda f: f.normal.z > 0.9), 0.03, -0.04, inner=GLASS, rim=RUST, inner_mat='gloss')
    p0 = W @ Vector((X - 0.14, 0.0, 0.53))
    p1 = W @ Vector((X - 0.14, -0.06, 0.46))
    tube(b, [p0, p1, (tx - 0.02, ty + 0.04, 0.47), (tx - 0.02, ty + 0.02, 0.34)], [0.032] * 4, STEEL_DK, sides=4, caps=(True, True),
         band=lambda i, k: (STEEL_DK, STEEL)[k % 2])
    if v == 0:      # a timber prop behind the left post
        beam(b, (-X - 0.02, 0.62, -0.08), (-X, 0.0, 1.25), (0.08, 0.08), WOOD, ext=0.0)
    else:           # a prop in front, holding the leaning frame up
        beam(b, (-X - 0.04, -0.72, -0.08), W @ Vector((-X, 0.0, 1.25)), (0.09, 0.09), WOOD, ext=0.0)


def glass_lump(b, c, r, sq, rot, sides=6, rings=4, tint=0):
    """A rounded, faceted lump of sea glass: light on top, deep teal underneath."""
    top, side, under = ((GLASS_LT, GLASS, GLASS_DK), ('#B5ECDC', GLASS_LT, GLASS), (GLASS, GLASS_DK, '#246A6A'))[tint]
    part = b.ball(c, r, side, sides=sides, rings=rings, squash=sq, mat='gloss', m=rot)
    return by_normal(b, part, top, side, under, tz=0.5, uz=-0.2)


def seaglass(b, v):
    if v == 0:
        stone(b, (0, 0, 0.0), (0.36, 0.31, 0.15), 10, seed=7, side=MUD_DK, top=MUD)
        glass_lump(b, (0.02, 0.0, 0.11), 0.16, (1.0, 0.85, 0.85), Rz(0.4) @ Ry(0.2))
        glass_lump(b, (0.18, 0.08, 0.045), 0.11, (1.0, 0.9, 0.8), Rz(1.2), tint=1)
        glass_lump(b, (-0.16, 0.07, 0.05), 0.12, (1.0, 0.85, 0.8), Rz(2.0) @ Rx(0.3), tint=2)
        glass_lump(b, (-0.03, -0.17, 0.05), 0.10, (1.1, 0.9, 0.75), Rz(0.7), sides=5, rings=3)
        glass_lump(b, (0.07, 0.03, 0.27), 0.085, (1.0, 1.0, 0.9), Rz(0.3), tint=1)
        b.loft([(0, 0, -0.02, 0.03, 0.03), (0, 0, 0.035, 0, 0)], 'cyan', sides=4, caps=(True, False), mat='glow_cyan',
               m=T(0.07, 0.03, 0.335) @ Ry(0.2))
    else:
        stone(b, (0, 0, 0.0), (0.42, 0.33, 0.15), 10, seed=12, side=MUD_DK, top=MUD)
        glass_lump(b, (-0.06, 0.02, 0.12), 0.18, (1.1, 0.9, 0.8), Rz(1.0) @ Ry(-0.15))
        glass_lump(b, (0.17, -0.06, 0.08), 0.12, (1.0, 0.9, 0.85), Rz(0.2), tint=2)
        glass_lump(b, (-0.25, -0.10, 0.04), 0.10, (1.0, 0.9, 0.8), Rz(2.4), sides=5, rings=3, tint=1)
        glass_lump(b, (0.08, 0.17, 0.06), 0.11, (1.0, 0.95, 0.8), Rz(0.9), tint=1)
        # the neck of a bottle that melted into the lump
        tube(b, [(0.0, 0.02, 0.16), (0.12, 0.06, 0.31), (0.17, 0.08, 0.37), (0.19, 0.085, 0.40)], [0.06, 0.042, 0.042, 0.054],
             GLASS_DK, sides=6, mat='gloss', caps=(True, True), band=lambda i, k: (GLASS_DK, GLASS, GLASS_LT)[i] if k % 2 else (GLASS, GLASS_LT, GLASS_LT)[i])


def scrap(b, v):
    if v == 0:
        chunk(b, (0, 0, 0.10), (0.34, 0.28, 0.20), 3, rot=Rz(0.3) @ Ry(0.08))
        chunk(b, (0.30, -0.20, 0.02), (0.14, 0.12, 0.10), 4, rot=Rz(1.0), corners=True)
        ibeam(b, [(0.06, 0.02, -0.02), (0.09, 0.03, 0.42), (0.34, 0.08, 0.80)])
        rebar(b, [(-0.14, 0.06, 0.08), (-0.18, 0.08, 0.50), (-0.32, 0.14, 0.66)])
        rebar(b, [(-0.05, -0.12, 0.10), (-0.06, -0.20, 0.42), (0.04, -0.27, 0.56), (0.11, -0.25, 0.47)])
        rebar(b, [(0.16, 0.12, 0.12), (0.22, 0.22, 0.38)])
    else:
        chunk(b, (0, 0, 0.06), (0.46, 0.34, 0.14), 8, rot=Rz(-0.4) @ Rx(0.06))
        ibeam(b, [(-0.18, 0.0, 0.0), (-0.22, 0.02, 0.55), (-0.08, 0.04, 0.95)])
        ibeam(b, [(0.14, -0.05, 0.0), (0.30, -0.10, 0.36), (0.50, -0.15, 0.40)], up=(0, 1, 0), W=0.065, H=0.08)
        rebar(b, [(0.05, 0.12, 0.06), (0.10, 0.18, 0.45), (0.0, 0.24, 0.62)])
        rebar(b, [(-0.30, -0.06, 0.05), (-0.40, -0.10, 0.32)])
        rebar(b, [(0.02, -0.14, 0.08), (0.02, -0.26, 0.40), (0.12, -0.33, 0.44)])
        chunk(b, (-0.36, 0.18, 0.02), (0.12, 0.10, 0.09), 9, rot=Rz(0.5), corners=True)


# ---------------------------------------------------------------- scenery

def tower(b):
    """A broken concrete tower: floor ledges, recessed window holes, a shop front, a jagged hollow top with rebar."""
    P = [Vector(p) for p in ((1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1), (1, 0))]
    W0, W1, ZT, TH = 0.74, 0.64, 5.6, 0.2
    hw = lambda z: W0 + (W1 - W0) * max(0.0, z) / ZT
    prof = [(-0.10, 0.06), (0.30, 0.06), (0.36, 0.0)]
    walls = []
    for zf in (1.30, 2.55, 3.80):
        walls.append(len(prof) - 1)
        prof += [(zf - 0.08, 0.0), (zf - 0.03, 0.05), (zf + 0.08, 0.05), (zf + 0.10, 0.0)]
    walls.append(len(prof) - 1)
    topz = (5.60, 4.85, 4.95, 4.15, 4.55, 4.30, 5.30, 5.25)
    shade = (CONC, CONC_LT, CONC, '#9A8C7C')

    def colour(i, k):
        if i == 0:
            return CONC_DK
        if i in walls:
            return shade[(k // 2 + walls.index(i)) % 4]
        return (CONC_LT, CONC)[k % 2] if i < len(prof) - 1 else CONC
    tb = bmesh.new()
    rings = [[tb.verts.new((p.x * (hw(z) + o), p.y * (hw(z) + o), z)) for p in P] for z, o in prof]
    rings.append([tb.verts.new((p.x * hw(zt), p.y * hw(zt), zt)) for p, zt in zip(P, topz)])
    fidx, fc, n = {}, {}, 0
    for i in range(len(rings) - 1):
        for k in range(8):
            j = (k + 1) % 8
            f = tb.faces.new((rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]))
            fc[f] = colour(i, k)
            fidx[(i, k)] = n
            n += 1
    fc[tb.faces.new(list(reversed(rings[0])))] = CONC_DK
    zs = min(topz) - 0.22
    top = rings[-1]
    itop = [tb.verts.new((p.x * (hw(zt) - TH), p.y * (hw(zt) - TH), zt - 0.04)) for p, zt in zip(P, topz)]
    ibot = [tb.verts.new((p.x * (hw(zs) - TH), p.y * (hw(zs) - TH), zs)) for p in P]
    for k in range(8):
        j = (k + 1) % 8
        fc[tb.faces.new((top[k], top[j], itop[j], itop[k]))] = CONC_LT        # the broken rim
        fc[tb.faces.new((itop[k], itop[j], ibot[j], ibot[k]))] = WINDOW_2     # inside, in shadow
    fc[tb.faces.new(ibot)] = WINDOW
    part = b._done(tb, CONC, facecolors=fc)
    for fl, i in enumerate(walls):
        for k in range(8):
            if fl == 3 and min(topz[k], topz[(k + 1) % 8]) < 5.2:
                continue
            if fl == 0 and k in (4, 5):
                continue
            b.inset([part.faces[fidx[(i, k)]]], 0.15, -0.14, inner=(WINDOW, WINDOW_2)[(k + fl) % 2], rim=CONC_DK)
    b.inset([part.faces[fidx[(walls[0], 4)]], part.faces[fidx[(walls[0], 5)]]], 0.13, -0.16, inner=WINDOW, rim=RUST_DK)   # shop front
    # rebar out of the broken top
    for k, t, lean in ((6, 0.5, 0.10), (7, 0.8, 0.14), (0, 0.4, 0.12), (2, 0.3, 0.16), (4, 0.5, 0.2)):
        j = (k + 1) % 8
        zt = topz[k] + (topz[j] - topz[k]) * t
        pp = P[k].lerp(P[j], t)
        out = Vector((pp.x, pp.y, 0)).normalized()
        base = Vector((pp.x * (hw(zt) - TH / 2), pp.y * (hw(zt) - TH / 2), zt - 0.3))
        rebar(b, [base, base + Vector((0, 0, 0.62)), base + Vector((0, 0, 0.78)) + out * lean], r=0.032)
    # a faded shop sign between the windows, and fallen pieces at the foot
    b.box((0.0, -hw(2.6) - 0.045, 2.55), (0.28, 0.14, 1.9), lambda f: PAINT_R if f.normal.y < -0.8 else PAINT_Y, bevel=0.02)
    chunk(b, (0.40, -0.86, 0.06), (0.26, 0.20, 0.16), 21, rot=Rz(0.3) @ Ry(0.15))
    chunk(b, (-0.84, 0.30, 0.05), (0.20, 0.26, 0.14), 22, rot=Rz(1.1))
    chunk(b, (-0.66, -0.80, 0.03), (0.14, 0.12, 0.10), 23, rot=Rz(0.6), corners=True)


def jag_wall(b, M, xs, hs, t, cell_col, rows=(0.85, 2.05), win=()):
    """A broken wall along local x: a column at each xs with its own top height, split into three rows
    (under the windows, the windows, above). win: columns i whose middle cell holds a window, both faces."""
    tb = bmesh.new()
    F, Bk = [], []
    for x, h in zip(xs, hs):
        lv = (-0.10, min(rows[0], h * 0.4), min(rows[1], h * 0.75), h)
        F.append([tb.verts.new((x, -t / 2, z)) for z in lv])
        Bk.append([tb.verts.new((x, t / 2, z)) for z in lv])
    n = len(xs)
    fc, cells, cnt = {}, {}, 0

    def add(vs, c, key=None):
        nonlocal cnt
        f = tb.faces.new(vs)
        fc[f] = c
        if key:
            cells[key] = cnt
        cnt += 1
    for i in range(n - 1):
        for r in range(3):
            add((F[i][r], F[i + 1][r], F[i + 1][r + 1], F[i][r + 1]), cell_col(i, r, 0), ('f', i, r))
            add((Bk[i][r], Bk[i][r + 1], Bk[i + 1][r + 1], Bk[i + 1][r]), cell_col(i, r, 1), ('b', i, r))
        add((F[i][3], F[i + 1][3], Bk[i + 1][3], Bk[i][3]), CONC_LT)
        add((F[i][0], Bk[i][0], Bk[i + 1][0], F[i + 1][0]), CONC_DK)
    for i in (0, n - 1):
        for r in range(3):
            add((F[i][r], F[i][r + 1], Bk[i][r + 1], Bk[i][r]), CONC_DK)
    part = b._done(tb, CONC, m=M, facecolors=fc)
    for i in win:
        for s in 'fb':
            b.inset([part.faces[cells[(s, i, 1)]]], 0.10, -0.11, inner=WINDOW, rim=CONC_DK)
    return part


def lwall(b):
    """An L-shaped wall corner round a concrete column, both arms broken off, rebar sticking out."""
    cx, cy = -0.65, 0.60
    plaster = lambda i, r, s: PAINT_R if (r == 0 and s == 0 and i in (1, 2)) else (CONC, CONC_LT, '#9A8C7C')[(i + r) % 3]
    xa, ha = (0.0, 0.25, 0.6, 0.95, 1.2, 1.45, 1.7), (3.05, 3.0, 2.95, 2.9, 2.2, 2.45, 1.2)
    MA = T(cx, cy, 0)
    jag_wall(b, MA, xa, ha, 0.30, plaster, win=(1, 2))
    xb, hb = (0.0, 0.25, 0.60, 0.95, 1.2, 1.45), (3.1, 3.0, 2.9, 2.1, 2.35, 0.95)
    MB = T(cx, cy, 0) @ Rz(-math.pi / 2)
    jag_wall(b, MB, xb, hb, 0.30, lambda i, r, s: (CONC_LT, CONC, '#9A8C7C')[(i + 2 * r + s) % 3], win=(1,))
    b.box((cx, cy, 1.60), (0.46, 0.46, 3.32), lambda f: CONC_LT if f.normal.z > 0.5 else CONC, bevel=0.03, taper=0.94, slant=(0.04, -0.03))
    for dx, dy, lx, ly in ((0.1, 0.1, 0.10, 0.05), (-0.1, 0.08, -0.06, 0.12), (0.05, -0.12, 0.12, -0.08)):
        p = Vector((cx + dx, cy + dy, 2.98))
        rebar(b, [p, p + Vector((0, 0, 0.5)), p + Vector((lx, ly, 0.68))], r=0.03)
    for z, dz in ((0.55, -0.12), (0.85, -0.05)):          # out of the broken end of arm A
        pts = [MA @ Vector((1.45, 0.0, z)), MA @ Vector((1.90, 0.03, z + 0.02)), MA @ Vector((2.05, 0.06, z + dz))]
        rebar(b, pts, r=0.03)
    pts = [MB @ Vector((1.12, 0.0, 0.62)), MB @ Vector((1.55, -0.04, 0.70)), MB @ Vector((1.70, -0.10, 0.52))]
    rebar(b, pts, r=0.03)
    chunk(b, (-0.25, 0.22, 0.10), (0.30, 0.25, 0.20), 31, rot=Rz(0.4) @ Rx(0.1))
    chunk(b, (0.95, 0.28, 0.06), (0.22, 0.18, 0.13), 32, rot=Rz(1.2))
    chunk(b, (-0.98, -0.55, 0.04), (0.16, 0.20, 0.10), 33, rot=Rz(0.2), corners=True)


def pylon(b):
    """A lattice power pylon buckled over: four legs on concrete feet, braced in zig-zags, its head and
    cross-arm hanging out to one side with glass insulators still on."""
    H = 3.85
    bend = lambda p: Vector((p[0] + 0.25 * p[2] + 0.10 * max(0.0, p[2] - 1.6) ** 2, p[1] - 0.04 * p[2], p[2]))
    half = lambda z: 0.58 - 0.40 * min(max(z, 0.0), H) / H
    corners = ((1, 1), (-1, 1), (-1, -1), (1, -1))
    levels = (1.25, 2.45, 3.45)
    at = lambda c, z: bend((c[0] * half(z), c[1] * half(z), z))
    for n, c in enumerate(corners):
        block(b, (c[0] * 0.58, c[1] * 0.58, GROUND - 0.05), (0.44, 0.44, 0.42), CONC, taper=0.85, ch=0.04,
              rot=(Ry(0.10) @ Rx(-0.06)) if n == 1 else None)
        pts = [bend((c[0] * 0.58, c[1] * 0.58, -0.10))] + [at(c, z) for z in levels] + [bend((c[0] * 0.13, c[1] * 0.13, 3.86))]
        tube(b, pts, [0.12, 0.11, 0.10, 0.09, 0.08], STEEL, sides=4, caps=(True, True), up=(1, 0, 0), phase=math.pi / 4,
             band=lambda i, k: (RUST_DK, RUST, STEEL, STEEL_DK)[min(i, 3)] if k % 2 else (RUST, STEEL_DK, STEEL_LT, STEEL)[min(i, 3)])
    for li, z in enumerate(levels[:2]):
        for n in range(4):
            beam(b, at(corners[n], z), at(corners[(n + 1) % 4], z), (0.10, 0.10), STEEL_DK if n % 2 else RUST, ext=0.0)
    z0s = (0.30,) + levels
    for s in range(3):
        for n in range(4):
            if s == 1 and n == 2:
                continue                 # one brace gone
            c0, c1 = corners[n], corners[(n + 1) % 4]
            lo, hi = (c0, c1) if (s + n) % 2 else (c1, c0)
            beam(b, at(lo, z0s[s]), at(hi, z0s[s + 1]), (0.09, 0.09), (STEEL, RUST, STEEL_DK)[(s + n) % 3], ext=0.0)
    head = bend((0, 0, 3.86))
    b.box(head, (0.42, 0.42, 0.34), lambda f: STEEL_LT if f.normal.z > 0.5 else STEEL_DK, bevel=0.03, rot=Ry(0.45))
    arm0, arm1, arm2 = head + Vector((-0.95, 0.0, 0.18)), head + Vector((0.55, 0.0, -0.18)), head + Vector((1.0, 0.08, -0.72))
    beam(b, arm0, arm1, (0.14, 0.18), STEEL, ext=0.04)
    beam(b, arm1, arm2, (0.13, 0.16), RUST, ext=0.05)
    for p, d in ((arm0 + Vector((0.12, 0, 0)), Vector((0, 0, -1))), (arm1.lerp(arm2, 0.6), Vector((0.15, 0.0, -1)))):
        d = d.normalized()
        for q in range(3):
            c = p + d * (0.10 + q * 0.075)
            b.loft([(0, 0, -0.045, 0.10, 0.10), (0, 0, 0.0, 0.11, 0.11), (0, 0, 0.045, 0.06, 0.06)], GLASS_DK, sides=6, mat='gloss',
                   band=lambda i, k: (GLASS, GLASS_DK)[k % 2] if i == 0 else GLASS_LT, m=along(c, -d))


def cityruin(b, v):
    (tower, lwall, pylon)[v](b)


def grass_blade(b, base, d, h, r, bend=0.2, head=False, cols=(GRASS_DK, GRASS, GRASS_LT)):
    """A dry grass blade: a three-sided spike from under the ground, drooping outward once."""
    base, d = Vector(base), Vector(d).normalized()
    hz = Vector((d.x, d.y, 0))
    hz = hz.normalized() if hz.length > 1e-3 else Vector((1, 0, 0))
    under = Vector((base.x - hz.x * 0.02, base.y - hz.y * 0.02, -0.12))
    tip = base + d * h + hz * bend * h - Vector((0, 0, bend * h * 0.6))
    if head:
        mid = base + d * h * 0.62 + hz * bend * h * 0.2
        mid = base + d * h * 0.52 + hz * bend * h * 0.15
        hd = base + d * h * 0.68 + hz * bend * h * 0.35 - Vector((0, 0, bend * h * 0.1))
        pts, radii, cs = [under, mid, hd, tip], [r, r * 0.55, r * 1.5, 0], (cols[0], cols[1], cols[2])
    elif bend > 0:
        mid = base + d * h * 0.55
        pts, radii, cs = [under, mid, tip], [r, r * 0.6, 0], (cols[0], cols[1], cols[2])
    else:
        pts, radii, cs = [under, tip], [r, 0], (cols[1],)
    return tube(b, pts, radii, cols[1], sides=3, band=lambda i, k: cs[min(i, len(cs) - 1)] if k != 1 else (cs[min(i, len(cs) - 1)] if i else cols[0]))


def tussock(b, r0=0.08):
    b.loft([(0, 0, -0.08, r0, r0), (0, 0, 0.045, r0 * 0.55, r0 * 0.55)], GRASS_DK, sides=4, caps=(False, True),
           band=lambda i, k: (MUD, GRASS_DK)[k % 2])


def polar(az, el):
    return Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))


def deadgrass(b, v):
    tussock(b)
    if v == 0:      # a low star
        for i, (az, el, h, bd) in enumerate(((0.3, 0.75, 0.30, 0.25), (1.6, 0.95, 0.34, 0.2), (2.9, 0.70, 0.28, 0.3), (4.3, 0.85, 0.32, 0.25),
                                              (5.4, 0.55, 0.22, 0.0), (3.6, 1.2, 0.20, 0.0))):
            grass_blade(b, (math.cos(az) * 0.015, math.sin(az) * 0.015, 0.0), polar(az, el), h, 0.032, bend=bd)
    elif v == 1:    # tall stalks with seed heads
        grass_blade(b, (0.01, 0.0, 0.0), polar(0.5, 1.35), 0.50, 0.03, bend=0.08, head=True)
        grass_blade(b, (-0.01, 0.01, 0.0), polar(2.8, 1.25), 0.42, 0.03, bend=0.12, head=True)
        for az, el, h in ((4.2, 0.9, 0.22), (5.6, 0.7, 0.18), (1.7, 0.8, 0.2)):
            grass_blade(b, (math.cos(az) * 0.015, math.sin(az) * 0.015, 0.0), polar(az, el), h, 0.03, bend=0.0)
    else:           # combed over by the wind
        for i, (az, el, h) in enumerate(((-0.5, 0.9, 0.34), (-0.15, 0.7, 0.38), (0.25, 0.95, 0.30), (0.55, 0.65, 0.28), (2.8, 1.1, 0.18))):
            grass_blade(b, (math.cos(az) * 0.015, math.sin(az) * 0.015, 0.0), polar(az, el), h, 0.032, bend=0.35 if i < 4 else 0.15)


def mudplate(b, c, rad, n, seed, tilt, z1, top=SALT_DK, side=MUD):
    """A curled plate of dried mud: an irregular polygon, its top edge chamfered in, the bottom under the ground."""
    rng = random.Random(seed)
    a0 = rng.uniform(0, 6.28)
    pts = []
    for i in range(n):
        a = a0 + 6.2832 * i / n + rng.uniform(-0.25, 0.25)
        rr = rad * rng.uniform(0.82, 1.08)
        pts.append((math.cos(a) * rr, math.sin(a) * rr))
    bot = [Vector((x, y, -0.12)) for x, y in pts]
    tp = [Vector((x * 0.88, y * 0.88, z1)) for x, y in pts]
    return skin(b, [bot, tp], side, band=lambda i, k: (side, MUD_DK)[k % 2], caps=(False, True), capcol=(None, top),
                m=T(c[0], c[1], 0) @ tilt)


def saltcrust(b, v):
    if v == 0:      # cracked, curled mud plates dusted with salt
        mudplate(b, (-0.09, 0.05), 0.16, 5, 1, Rx(0.10) @ Ry(-0.08), 0.05)
        mudplate(b, (0.10, 0.06), 0.15, 5, 2, Rx(0.12) @ Ry(0.10), 0.035, top=SALT)
        mudplate(b, (0.01, -0.11), 0.16, 5, 3, Rx(-0.12), 0.06, top=MUD_LT)
    elif v == 1:    # a salt mound with two cubic crystals
        b.loft([(0, 0, -0.10, 0.20, 0.17), (0, 0, 0.045, 0.14, 0.12)], SALT, sides=6, caps=(False, True),
               band=lambda i, k: (SALT_DK, MUD_LT)[k % 2])
        for p, rot, s in (((0.03, 0.02, 0.075), Rz(0.5) @ Rx(0.35) @ Ry(0.2), 0.10), ((-0.08, -0.04, 0.06), Rz(1.2) @ Ry(0.5), 0.075)):
            b.box(p, (s, s, s), lambda f: SALT if f.normal.z > 0.3 else SALT_DK, rot=rot)
    else:           # one plate split by a salt ridge
        mudplate(b, (0, 0), 0.19, 6, 5, Rx(0.06), 0.04, top=MUD_LT)
        tube(b, [(-0.11, -0.035, 0.03), (0.10, 0.045, 0.035)], [0.035, 0.03], SALT, sides=3, caps=(True, True), up=(0, 0, 1),
             phase=math.pi / 2, band=lambda i, k: (SALT, SALT_DK, SALT)[k])
        b.box((0.06, -0.08, 0.06), (0.07, 0.07, 0.07), lambda f: SALT if f.normal.z > 0.3 else SALT_DK, rot=Rz(0.7) @ Rx(0.4))


def crown(b, c, r, sq, rot, sides=7, rings=4):
    part = b.ball(c, r, LEAF, sides=sides, rings=rings, squash=sq, m=rot)
    return by_normal(b, part, LEAF_LT, LEAF, LEAF_DK, tz=0.4, uz=-0.3)


def sapling(b, v):
    bark = lambda i, k: BARK_DK if k == 0 else (BARK, '#7A5644')[(i + k) % 2]
    if v == 0:
        tube(b, [(0, 0, -0.10), (0.03, 0.0, 0.55), (-0.02, 0.03, 1.05), (0.02, 0.02, 1.50)], [0.075, 0.058, 0.046, 0.036],
             BARK, sides=5, caps=(False, True), band=bark)
        tube(b, [(0.0, 0.02, 0.92), (0.24, -0.05, 1.20), (0.33, -0.09, 1.36)], [0.034, 0.026, 0.02], BARK, sides=4, caps=(True, True), band=bark)
        tube(b, [(-0.01, 0.03, 1.08), (-0.20, 0.10, 1.30), (-0.26, 0.13, 1.44)], [0.03, 0.024, 0.018], BARK, sides=4, caps=(True, True), band=bark)
        crown(b, (0.02, 0.02, 1.72), 0.52, (1.0, 0.95, 0.72), Rz(0.3))
        crown(b, (0.30, -0.10, 1.44), 0.34, (1.0, 1.0, 0.8), Rz(1.0), sides=6)
        crown(b, (-0.27, 0.12, 1.52), 0.36, (1.0, 1.0, 0.78), Rz(0.6), sides=6)
    else:
        tube(b, [(0, 0, -0.10), (-0.02, 0.01, 0.60), (0.03, 0.0, 1.20), (0.0, 0.02, 1.70)], [0.08, 0.062, 0.05, 0.038],
             BARK, sides=5, caps=(False, True), band=bark)
        tube(b, [(0.0, 0.0, 1.10), (0.22, 0.06, 1.38), (0.30, 0.08, 1.52)], [0.034, 0.026, 0.02], BARK, sides=4, caps=(True, True), band=bark)
        crown(b, (0.0, 0.02, 2.05), 0.40, (1.0, 0.95, 0.85), Rz(0.2), sides=6)
        crown(b, (0.06, 0.0, 1.62), 0.52, (1.0, 0.95, 0.62), Rz(0.7))
        crown(b, (0.32, 0.10, 1.50), 0.28, (1.0, 1.0, 0.8), Rz(1.4), sides=6)
        # a survivor's stake and a red cloth tie
        beam(b, (0.13, -0.05, -0.10), (0.11, -0.04, 1.02), (0.06, 0.06), WOOD, ext=0.0)
        b.box((0.06, -0.02, 0.80), (0.20, 0.13, 0.07), PAINT_R, rot=Rz(-0.35))
    for az in (0.4, 2.5, 4.4):
        tube(b, [(0, 0, 0.18), (math.cos(az) * 0.20, math.sin(az) * 0.20, -0.08)], [0.045, 0.022], BARK, sides=4, caps=(True, True),
             band=lambda i, k: (BARK, BARK_DK)[k % 2])


# ---------------------------------------------------------------- the Earth Engine

SHARD_COLS = {'glow_heat': ('#E8641E', '#FF9040', '#B8460F'), 'glow_water': ('#3CA8E8', '#7FD0FF', '#2678C0'),
              'glow_life': ('#2EA850', '#6AD884', '#1C7A3C'), 'glow_energy': ('#E8A81C', '#FFD060', '#B87E0C')}
# front-right, front-left, back-left, back-right (front faces -Y)
SHARD_ORDER = ((315, 'glow_heat'), (225, 'glow_water'), (135, 'glow_life'), (45, 'glow_energy'))


def engine(b, v):
    # a stepped octagonal plinth: concrete, then a metal collar with hazard paint
    b.loft([(0, 0, -0.10, 2.2, 2.2), (0, 0, 0.24, 2.2, 2.2), (0, 0, 0.32, 2.08, 2.08)], CONC, sides=8,
           band=lambda i, k: (CONC_DK, CONC)[k % 2] if i == 0 else CONC_LT)
    step = b.loft([(0, 0, 0.20, 1.62, 1.62), (0, 0, 0.55, 1.62, 1.62), (0, 0, 0.62, 1.52, 1.52)], CONC_LT, sides=8,
                  band=lambda i, k: CONC if i == 0 else CONC_LT)
    for f in step.where(lambda f: abs(f.normal.z) < 0.2):
        b.inset([f], 0.08, -0.035, inner=CONC_DK, rim=CONC)
    b.loft([(0, 0, 0.55, 0.98, 0.98), (0, 0, 0.84, 0.98, 0.98), (0, 0, 0.92, 0.86, 0.86)], STEEL, sides=8,
           band=lambda i, k: (PAINT_Y, STEEL_DK)[k % 2] if i == 0 else STEEL_LT)
    # the core column, its cyan light slots, a maintenance hatch and an emitter tip
    core = b.loft([(0, 0, 0.85, 0.48, 0.48), (0, 0, 1.05, 0.48, 0.48), (0, 0, 1.12, 0.40, 0.40), (0, 0, 3.22, 0.33, 0.33),
                   (0, 0, 3.30, 0.44, 0.44), (0, 0, 3.62, 0.44, 0.44), (0, 0, 3.70, 0.34, 0.34), (0, 0, 4.12, 0.13, 0.13),
                   (0, 0, 4.32, 0.0, 0.0)], STEEL, sides=8,
                  band=lambda i, k: (RUST_LT, STEEL_DK, (STEEL, STEEL_LT)[k % 2], STEEL_DK, (RUST_LT, '#A65E38')[k % 2], STEEL_DK,
                                     (STEEL_LT, STEEL)[k % 2], 'cyan')[i])
    b.paint(core.where(lambda f: f.calc_center_median().z > 4.13), 'cyan', 'glow_cyan')
    for k in range(4):
        a = k * math.pi / 2
        rz = 0.40 - 0.07 * (2.25 - 1.12) / 2.1
        b.box((math.cos(a) * rz * 0.924, math.sin(a) * rz * 0.924, 2.25), (0.05, 0.075, 1.0), 'cyan', rot=Rz(a), mat='glow_cyan')
    b.box((0, -0.36, 1.40), (0.34, 0.08, 0.46), STEEL_DK, bevel=0.015)
    b.box((0.10, -0.405, 1.40), (0.05, 0.04, 0.11), PAINT_Y)
    # four pylons, each holding a shard in a copper claw, each fed to the core
    for deg, mat in SHARD_ORDER:
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        x, y = 1.30 * ca, 1.30 * sa
        b.box((x, y, 1.12), (0.44, 0.44, 1.24), lambda f: STEEL_LT if f.normal.z > 0.5 else STEEL, rot=Rz(a), bevel=0.035, taper=0.72)
        b.loft([(0, 0, 0.50, 0.36, 0.36), (0, 0, 0.80, 0.34, 0.34), (0, 0, 0.84, 0.29, 0.29)], PAINT_Y, sides=4, phase=math.pi / 4,
               band=lambda i, k: (PAINT_Y, STEEL_DK)[k % 2] if i == 0 else STEEL_LT, m=T(x, y, 0) @ Rz(a))
        beam(b, (x * 0.88, y * 0.88, 1.25), (ca * 0.25, sa * 0.25, 1.55), (0.18, 0.14), STEEL_DK, ext=0.0)
        Ms = T(x, y, 1.56) @ Rz(a) @ Ry(0.10)
        c0, c1, c2 = SHARD_COLS[mat]
        b.loft([(0, 0, 0, 0, 0), (0, 0, 0.42, 0.22, 0.22), (0.02, 0, 0.95, 0.25, 0.25), (0.05, 0.01, 1.45, 0, 0)], c0, sides=6,
               caps=(False, False), mat=mat, band=lambda i, k: (c0, c1, c2)[(k + i) % 3], m=Ms)
        for q in range(3):
            g = math.pi / 6 + q * 2 * math.pi / 3
            Wm = b.stack[-1] @ Ms
            claw = [T(x, y, 0) @ Rz(a) @ Vector((0.11 * math.cos(g), 0.11 * math.sin(g), 1.66)),
                    Wm @ Vector((0.31 * math.cos(g), 0.31 * math.sin(g), 0.28)),
                    Wm @ Vector((0.17 * math.cos(g), 0.17 * math.sin(g), 0.58))]
            tube(b, claw, [0.045, 0.045, 0.035], RUST_LT, sides=4, caps=(True, True), band=lambda i, k: (RUST_LT, '#A65E38')[(i + k) % 2])
    # the ring above the shards, held by four struts from the core's top collar
    torus(b, T(0, 0, 3.46), 1.34, 0.10, STEEL, segs=8, sides=6, band=lambda i, k: (STEEL_LT, STEEL, STEEL_DK)[k % 3] if i % 2 else (RUST_LT, STEEL, STEEL_DK)[k % 3])
    for k in range(4):
        a = k * math.pi / 2
        beam(b, (math.cos(a) * 0.20, math.sin(a) * 0.20, 3.46), (math.cos(a) * 1.34, math.sin(a) * 1.34, 3.46), (0.10, 0.12), STEEL_DK, ext=0.0)


# ---------------------------------------------------------------- integrity, by measurement

def sinks(me, isl, need=0.01, step=0.02, cap=0.05):
    """How deep every part sinks into the parts it overlaps, measured at points along its edges above the ground.
    Returns parts not reached from the main part through joins at least `need` deep, the weakest part's best
    join, and parts that reach the ground without going 2.5 cm under it."""
    co = [v.co.copy() for v in me.vertices]
    uses = {}
    for p in me.polygons:
        for ek in p.edge_keys:
            uses[ek] = uses.get(ek, 0) + 1
    n = len(isl)
    trees, samples, closed, lowz = [], [], [], []
    for faces in isl:
        trees.append(BVHTree.FromPolygons(co, [tuple(me.polygons[f].vertices) for f in faces], epsilon=0.002))
        eks = {ek for f in faces for ek in me.polygons[f].edge_keys}
        closed.append(all(uses[ek] == 2 or max(co[ek[0]].z, co[ek[1]].z) < GROUND + 0.006 for ek in eks))
        pts = [me.polygons[f].center.copy() for f in faces]
        for a, c in eks:
            k = max(1, int((co[c] - co[a]).length / step))
            pts.extend(co[a].lerp(co[c], s / k) for s in range(k + 1))
        samples.append([p for p in pts if p.z > 0.0])
        lowz.append(min(co[x].z for f in faces for x in me.polygons[f].vertices))

    def depth(i, j):
        if not closed[j]:
            return 0.0
        best = 0.0
        for p in samples[i]:
            loc, nor, idx, d = trees[j].find_nearest(p)
            if loc is not None and d > best and (p - loc).dot(nor) < 0:
                best = d
                if best >= cap:
                    break
        return best
    deep = {i: {} for i in range(n)}
    for i in range(n):
        for j in range(i + 1, n):
            if trees[i].overlap(trees[j]):
                d = max(depth(i, j), depth(j, i))
                deep[i][j] = deep[j][i] = d
    start = max(range(n), key=lambda i: len(isl[i]))
    seen, todo = {start}, [start]
    while todo:
        a = todo.pop()
        for c, d in deep[a].items():
            if d >= need and c not in seen:
                seen.add(c)
                todo.append(c)
    shallow = [i for i in range(n) if i not in seen]
    weakest = min(max(deep[i].values(), default=0.0) for i in range(n)) if n > 1 else cap
    def buried(i, p):          # inside one of the parts it overlaps
        for j in deep[i]:
            if closed[j]:
                loc, nor, idx, d = trees[j].find_nearest(p)
                if loc is not None and (p - loc).dot(nor) < 0:
                    return True
        return False
    grazing = []
    for i in range(n):
        if -0.025 < lowz[i] < 0.015:
            low = {co[x].freeze() for f in isl[i] for x in me.polygons[f].vertices if co[x].z < lowz[i] + 0.01}
            if not all(buried(i, p) for p in low):
                grazing.append(i)
    return shallow, weakest, grazing


DARK = dict(ao=0.55, fade=0.18)
MODELS = [  # name, builder, variants (0: one model without a number), triangle budget, shade settings, icon key
    ('aircell', aircell, 2, 420, dict(ao_dist=0.25, **DARK), 'aircell'),
    ('seedtin', seedtin, 2, 320, dict(ao_dist=0.2, **DARK), 'seedtin'),
    ('dewtrap', dewtrap, 2, 420, dict(ao=0.55, fade=0.2, ao_dist=0.3), 'dewtrap'),
    ('seaglass', seaglass, 2, 240, dict(ao=0.5, fade=0.15, ao_dist=0.2), 'seaglass'),
    ('scrap', scrap, 2, 320, dict(ao_dist=0.25, **DARK), 'scrap'),
    ('cityruin', cityruin, 3, 800, dict(ao=0.6, fade=0.25, ao_dist=0.7), None),
    ('deadgrass', deadgrass, 3, 60, dict(ao=0.4, fade=0.2, ao_dist=0.15), None),
    ('saltcrust', saltcrust, 3, 44, dict(ao=0.45, fade=0.1, ao_dist=0.12), None),
    ('sapling', sapling, 2, 280, dict(ao=0.55, fade=0.2, ao_dist=0.4), None),
    ('engine', engine, 0, 2500, dict(ao=0.6, fade=0.22, ao_dist=0.8), None),
]
LIMITS = {'engine': (6, 0.25)}      # materials and glowing share of the surface; the rest: (3, 0.05)

coll = kit.clean_scene()
results, built, failed = [], {}, 0
for name, fn, nv, budget, shade_kw, key in MODELS:
    if ONLY and name not in ONLY:
        continue
    for v in range(max(nv, 1)):
        full = '%s_%d' % (name, v) if nv else name
        b = kit.Builder(full, seed=300 + v * 13 + len(name))
        fn(b, v)
        for vert in b.bm.verts:                 # flat base, sunk 4 cm
            vert.co.z = max(vert.co.z, GROUND)
        ob = b.finish(coll, **shade_kw)
        me = ob.data
        isl = integrity.islands_of(me)
        bad, co = integrity.floating(me, isl)
        nfloat = sum(len(c) for c in bad)
        shallow, weakest, grazing = sinks(me, isl)
        used = {i for p in me.polygons for i in p.vertices}
        loose = len(me.vertices) - len(used)
        lo = [min(c[i] for c in co) for i in range(3)]
        hi = [max(c[i] for c in co) for i in range(3)]
        for kind, idx in (('FLOATING', [i for comp in bad for i in comp]), ('SHALLOW', shallow), ('GRAZING', grazing)):
            for i in idx:
                vs = {x for f in isl[i] for x in me.polygons[f].vertices}
                cen = sum((co[x] for x in vs), Vector()) / len(vs)
                print('  %s part in %s: centre (%.2f, %.2f, %.2f), %d faces' % (kind, full, cen.x, cen.y, cen.z, len(isl[i])))
        area = sum(p.area for p in me.polygons)
        glow = sum(p.area for p in me.polygons if me.materials[p.material_index].name.startswith('glow')) / max(area, 1e-9)
        max_mats, max_glow = LIMITS.get(name, (3, 0.05))
        path = os.path.join(OUT, full + '.glb')
        if not ICONS_ONLY:
            for o in bpy.data.objects:
                o.select_set(o is ob)
            bpy.context.view_layer.objects.active = ob
            bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_copyright='Beyound-U · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0', export_apply=True,
                                      export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_yup=True)
        tris = kit.tri_count(ob)
        rad = max(math.hypot(c.x, c.y) for c in co)
        ok = (tris <= budget and nfloat == 0 and not shallow and not grazing and loose == 0 and len(me.materials) <= max_mats
              and glow <= max_glow and -0.055 <= lo[2] <= -0.025)
        failed += 0 if ok else 1
        if ok and not ICONS_ONLY:
            os.makedirs(os.path.join(GAME, 'models'), exist_ok=True)
            shutil.copyfile(path, os.path.join(GAME, 'models', full + '.glb'))
        results.append('MODEL %-12s %4d tris (budget %d%s)  parts %2d  floating %d  shallow %d  weakest sink %.1f cm  grazing %d  '
                       'loose %d  mats %d  glow %4.1f%%  size %.2f x %.2f x %.2f  minz %.3f  radius %.2f  %s'
                       % (full, tris, budget, '' if tris <= budget else ' OVER', len(isl), nfloat, len(shallow), weakest * 100,
                          len(grazing), loose, len(me.materials), glow * 100, hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], lo[2], rad,
                          'ok' if ok else 'FAIL'))
        built[full] = (ob, lo, hi)

for r in results:
    print(r)
print('FAILED %d' % failed)


# ---------------------------------------------------------------- review renders and icons

def earth_floor(radius=16, n=30):
    """A dried seabed: pale cracked mud, lighter where salt has come up."""
    b = kit.Builder('Floor', 3)
    rng, bm = b.rng, b.bm
    grid = [[bm.verts.new(((i - n / 2) * radius * 2 / n + rng.uniform(-.2, .2), (j - n / 2) * radius * 2 / n + rng.uniform(-.2, .2), 0))
             for j in range(n + 1)] for i in range(n + 1)]
    for i in range(n):
        for j in range(n):
            q = (grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])
            for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])) if (i + j) % 2 else ((q[0], q[1], q[3]), (q[1], q[2], q[3])):
                f = bm.faces.new(tri)
                b.paint([f], kit.col(FLOOR).lerp(kit.col(FLOOR_LT), rng.uniform(0, 0.6)), 'matte')
    return b.finish(coll, shade=False)


def view_dir(az, el):
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))


# Icons are drawn with no bloom behind them; the cyan glint would tone-map to white at the game's strength.
ICON_GLOW = {'glow_cyan': ((0.1, 0.85, 1.0), 1.2, 0.4)}      # emission colour, strength, base colour dim


def icon_glow():
    """Emission colour and strength; the lit base colour dimmed (x dim) and no specular sheen, so the emission sets the hue."""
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
    floor = earth_floor()
    kit.stage(coll, mist=(80, 600), moons=False)
    scene = bpy.context.scene
    for node in scene.world.node_tree.nodes:          # this planet's sky: a dusty, smoke-browned dusk
        if node.bl_idname == 'ShaderNodeValToRGB':
            for e, hx in zip(node.color_ramp.elements, ('#E8CFA6', '#C9A27E', '#8A6A6E', '#4A4058')):
                e.color = (*kit.lin(hx), 1)
    for node in scene.node_tree.nodes:                # dusty haze instead of teal
        if node.bl_idname == 'CompositorNodeMixRGB' and node.blend_type == 'MULTIPLY':
            node.inputs[1].default_value = (*kit.lin('#C8B494'), 1)
    bo = bpy.data.objects.get('Bounce')
    if bo:
        bo.data.color = (0.95, 0.72, 0.52)
    cam = kit.camera(coll, (0, -5, 1), (0, 0, 0), lens=50)
    groups = {}
    for full, (ob, lo, hi) in built.items():
        groups.setdefault(full.rsplit('_', 1)[0] if full[-1].isdigit() else full, []).append((ob, lo, hi))

    def show(obs):
        for o, _, _ in built.values():
            o.hide_render = o not in obs

    for name, items in ([] if ICONS_ONLY else groups.items()):
        w = max(max(hi[0] - lo[0], hi[1] - lo[1]) for _, lo, hi in items)
        h = max(hi[2] for _, lo, hi in items)
        step = w * 1.25
        for n, (ob, lo, hi) in enumerate(items):
            ob.location = ((n - (len(items) - 1) / 2) * step, 0, 0)
        show([ob for ob, _, _ in items])
        span = step * (len(items) - 1) + w
        vhalf = math.atan(18 * 560 / 1200 / 50)                    # half the vertical field of view
        dist = max(span * 0.5 / math.tan(math.radians(19.8) * 0.82), h * 2.6, h * 0.66 / math.tan(vhalf))
        tgt = Vector((0, 0, h * 0.42))
        cam.location = tgt + view_dir(28, 20) * dist
        kit.look_at(cam, tgt)
        kit.render(os.path.join(RENDERS, name + '.png'), res=(1200, 560), samples=24)
        cam.location = tgt + view_dir(200, 24) * dist
        kit.look_at(cam, tgt)
        kit.render(os.path.join(RENDERS, name + '_back.png'), res=(1200, 560), samples=16)
        for ob, _, _ in items:
            ob.location = (0, 0, 0)

    if not ICONS_ONLY:
        # everything but the Engine together from 15 m
        x = -6.2
        for name in ('aircell', 'seedtin', 'dewtrap', 'seaglass', 'scrap'):
            for ob, lo, hi in groups.get(name, []):
                w = hi[0] - lo[0]
                ob.location = (x + w / 2 - (lo[0] + hi[0]) / 2, -0.4, 0)
                x += w + 0.25
        for name, places in (('cityruin', ((-4.2, 4.2), (0.2, 4.4), (4.4, 4.0))), ('sapling', ((-2.4, 2.0), (2.6, 2.2))),
                             ('deadgrass', ((-1.4, 1.4), (0.9, 1.3), (3.8, 1.5))), ('saltcrust', ((-0.8, -1.8), (1.4, -1.7), (3.3, -1.9)))):
            for (ob, _, _), (px, py) in zip(groups.get(name, []), places):
                ob.location = (px, py, 0)
        show([o for nm, (o, _, _) in built.items() if nm != 'engine'])
        cam.location = (0, -14.5, 4.2)
        kit.look_at(cam, (0, 0.6, 0.8))
        kit.render(os.path.join(RENDERS, 'all_15m.png'), res=(1600, 720), samples=24)
        # the Engine on a ruined plain
        for ob, _, _ in built.values():
            ob.location = (0, 0, 0)
        if 'engine' in built:
            props = []
            for nm, (px, py) in (('cityruin_0', (-5.8, 4.5)), ('cityruin_2', (5.6, 4.8)), ('sapling_0', (-3.2, -1.6)), ('sapling_1', (3.4, -1.2)),
                                 ('deadgrass_0', (-2.2, -2.6)), ('deadgrass_2', (2.4, -2.9)), ('saltcrust_0', (0.8, -3.0)), ('saltcrust_1', (-1.0, -3.4)),
                                 ('scrap_1', (3.0, 1.8)), ('aircell_1', (-2.9, 1.6))):
                if nm in built:
                    built[nm][0].location = (px, py, 0)
                    props.append(built[nm][0])
            show([built['engine'][0]] + props)
            cam.location = (-2.0, -11.5, 2.6)
            kit.look_at(cam, (0, 0, 1.9))
            kit.render(os.path.join(RENDERS, 'engine_scene.png'), res=(1600, 900), samples=32)
            for ob, _, _ in built.values():
                ob.location = (0, 0, 0)

    # icons: variant 0 alone, transparent, orthographic, filling 80% of the frame
    scene.use_nodes = False
    scene.render.film_transparent = True
    icon_glow()
    floor.hide_render = True
    for light in bpy.data.lights:
        if light.name == 'Sun':
            light.energy = 5.5
    cam.data.type = 'ORTHO'
    for name, fn, nv, budget, shade_kw, key in MODELS:
        if not key or name + '_0' not in built:
            continue
        ob = built[name + '_0'][0]
        show([ob])
        d = view_dir(30, 24)
        right = Vector((math.cos(math.radians(30)), math.sin(math.radians(30)), 0))
        up = d.cross(right).normalized()
        if up.z < 0:
            up = -up
        us = [vtx.co.dot(right) for vtx in ob.data.vertices]
        vs = [vtx.co.dot(up) for vtx in ob.data.vertices]
        cu, cv = (min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2
        cam.data.ortho_scale = max(max(us) - min(us), max(vs) - min(vs)) / 0.8
        tgt = right * cu + up * cv
        cam.location = tgt + d * 10
        kit.look_at(cam, tgt)
        path = os.path.join(RENDERS, 'icon_%s.png' % key)
        kit.render(path, res=(256, 256), samples=32)
        if failed == 0:
            os.makedirs(os.path.join(GAME, 'icons'), exist_ok=True)
            shutil.copyfile(path, os.path.join(GAME, 'icons', key + '.png'))
            print('ICON', os.path.join(GAME, 'icons', key + '.png'))
