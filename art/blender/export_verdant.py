# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Build, check, export and render the plants and scenery of the jungle planet "verdant".
blender -b --factory-startup -P export_verdant.py -- <out_dir> [render_dir | norender] [icon_dir] [only=name,name] [icons]

Every model: one object, vertex colours, +Z up, origin on the ground at its centre, base sunk
3 to 5 cm. Each is checked for floating parts with integrity.py before export.
icons: build and check, then render the icons only (no GLB export, no review renders or sheets)."""
import math, os, sys
import bmesh
import bpy
from bpy_extras.object_utils import world_to_camera_view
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
ICONS_ONLY = 'icons' in ARGS[1:]
rest = [a for a in ARGS[1:] if not a.startswith('only=') and a != 'icons']
RENDERS = None if rest[:1] == ['norender'] else (rest[0] if rest else os.path.join(HERE, '..', 'renders', 'verdant'))
ICONS = rest[1] if len(rest) > 1 else os.path.join(HERE, '..', '..', 'game', 'public', 'icons')
os.makedirs(OUT, exist_ok=True)

FLOOR, FLOOR_LT = '#2E8C74', '#49AA86'
PI = math.pi


# ------------------------------------------------------------------ helpers
def mix(a, b, t):
    return kit.col(a).lerp(kit.col(b), t)


def ramp(cols, t):
    """Colour along a list of colours, t in 0..1."""
    x = max(0.0, min(1.0, t)) * (len(cols) - 1)
    i = min(int(x), len(cols) - 2)
    return mix(cols[i], cols[i + 1], x - i)


def tube(b, pts, radii, color, sides=5, caps=(False, False), band=None, rib=None, roll=0.0, **kw):
    """A loft along any 3D path: rings stand square to the path. Repeated points make flat
    end faces with rings in them. radii: r or (rx, ry). rib(k) scales the radius of side k."""
    tb = bmesh.new()
    P = [Vector(p) for p in pts]
    n = len(P)
    tang = []
    for i in range(n):
        a, c = i, i
        while a > 0 and (P[c] - P[a]).length < 1e-6:
            a -= 1
        while c < n - 1 and (P[c] - P[a]).length < 1e-6:
            c += 1
        if a > 0 and c < n - 1 and (P[i] - P[a]).length > 1e-6 and (P[c] - P[i]).length > 1e-6:
            t = (P[i] - P[a]).normalized() + (P[c] - P[i]).normalized()
        else:
            t = P[c] - P[a]
        tang.append(t.normalized())
    t0 = tang[0]
    ref = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((1, 0, 0))
    nrm = (ref - t0 * ref.dot(t0)).normalized()
    vr = []
    for i in range(n):
        t = tang[i]
        nrm = (nrm - t * nrm.dot(t)).normalized()
        bn = t.cross(nrm)
        r = radii[i]
        rx, ry = r if isinstance(r, tuple) else (r, r)
        rx, ry = max(rx, 1e-5), max(ry, 1e-5)
        ring = []
        for k in range(sides):
            a = roll + 2 * PI * k / sides
            s = rib(k) if rib else 1.0
            ring.append(tb.verts.new(P[i] + (nrm * (math.cos(a) * rx) + bn * (math.sin(a) * ry)) * s))
        vr.append(ring)
    fc = {}
    for i in range(n - 1):
        for k in range(sides):
            j = (k + 1) % sides
            f = tb.faces.new((vr[i][k], vr[i][j], vr[i + 1][j], vr[i + 1][k]))
            if band:
                fc[f] = (i, k)
    if caps[0]:
        tb.faces.new(list(reversed(vr[0])))
    if caps[1]:
        tb.faces.new(vr[-1])
    bmesh.ops.remove_doubles(tb, verts=tb.verts[:], dist=1e-4)
    fc = {f: band(*ik) for f, ik in fc.items() if f.is_valid}
    return b._done(tb, color, facecolors=fc, **kw)


PROFILES = {2: (0.6, 1.0, 0.0), 3: (0.4, 1.0, 0.7, 0.0), 4: (0.34, 0.95, 1.0, 0.72, 0.0)}


def frond(b, root, yaw, length, width, a0, a1, cols, segs=4, fold=0.3, curve=1.0, **kw):
    """A broad blade folded along its midrib like a tent. It leaves the root at elevation a0
    and ends at elevation a1 (radians), so a0 > 0 > a1 rises and then droops."""
    prof = PROFILES[segs]
    tb = bmesh.new()
    mids, left, right = [], [], []
    d = z = 0.0
    sl = length / segs
    for i in range(segs + 1):
        if i:
            a = a0 + (a1 - a0) * ((i - 0.5) / segs) ** curve
            d += sl * math.cos(a)
            z += sl * math.sin(a)
        w = width * prof[i]
        mids.append(tb.verts.new((0, -d, z)))
        left.append(tb.verts.new((-w, -d, z - fold * w)) if w > 0 else None)
        right.append(tb.verts.new((w, -d, z - fold * w)) if w > 0 else None)
    fc = {}
    for i in range(segs):
        for si, side in enumerate((left, right)):
            vs = [v for v in (mids[i], side[i], side[i + 1], mids[i + 1]) if v is not None]
            fc[tb.faces.new(vs)] = ramp(cols, (i + 0.5 + 0.25 * si) / segs)
    return b._done(tb, cols[0], facecolors=fc, m=T(root) @ Rz(yaw), **kw)


def padleaf(b, root, yaw, length, width, cols, lift=0.06, **kw):
    """A broad heart-shaped ground leaf: four triangles round a raised midrib."""
    r, m, t = (0, 0, 0), (0, -length * 0.55, lift), (0, -length, -0.01)
    l, rt = (-width, -length * 0.42, lift * 0.25), (width, -length * 0.42, lift * 0.25)
    tb = bmesh.new()
    r, m, t, l, rt = [tb.verts.new(p) for p in (r, m, t, l, rt)]
    shades = (cols[0], cols[1], mix(cols[0], cols[1], 0.3), mix(cols[0], cols[1], 0.7))
    fc = {tb.faces.new(vs): kit.col(c) for vs, c in zip(((r, l, m), (l, t, m), (r, m, rt), (m, t, rt)), shades)}
    return b._done(tb, cols[0], facecolors=fc, m=T(root) @ Rz(yaw), **kw)


def jitter(b, part, amount, fn=lambda co: True):
    for v in part.verts:
        if fn(v.co):
            v.co += Vector([b.rng.uniform(-a, a) for a in amount])


# ------------------------------------------------------------------ harvestables
def sporepod(b, v):
    """Air spore: pale balloon sacs on thin stalks, each with a glowing crown."""
    sacs = ([(0.4, 0.07, 0.92, 0.170, 5), (2.5, 0.30, 0.66, 0.140, 5), (4.6, 0.27, 0.45, 0.120, 5)],
            [(1.1, 0.34, 0.95, 0.130, 5), (3.3, 0.10, 0.60, 0.185, 5), (5.2, 0.33, 0.40, 0.105, 5)])[v]
    tall = (2.0, 2.5)[v]                       # sac height in radii: round balloons or long ones
    b.loft([(0, 0, -0.04, 0.20, 0.18), (0.01, 0, 0.05, 0.12, 0.11), (0.0, 0.01, 0.11, 0, 0)], '#6A4A8A', sides=5,
           caps=(False, False), band=lambda i, k: '#4E3570' if i == 0 else '#7E5AA0')
    for ang, dist, h, r, sides in sacs:
        x, y = math.cos(ang) * dist, math.sin(ang) * dist
        zc = h - 0.40 * r                      # where the glowing crown starts
        zb = zc - tall * r                     # bottom point of the sac
        tube(b, [(x * 0.1, y * 0.1, 0.0), (x * 0.45 - y * 0.12, y * 0.45 + x * 0.12, zb * 0.55), (x, y, zb + 0.30 * r * tall)],
             [0.034, 0.027, 0.024], '#7E5AA0', sides=3)
        b.loft([(0, 0, zb, 0, 0), (0, 0, zb + 0.42 * tall * r, 0.70 * r, 0.70 * r), (0, 0, zc + 0.01, r, r)], '#EADCD6',
               sides=sides, caps=(False, False), m=T(x, y, 0),
               band=lambda i, k: ('#D9B4CC', '#EADCD6')[(k + i) % 2] if i else '#D2A6C4')
        b.loft([(0, 0, zc - 0.02, r * 1.03, r * 1.03), (0, 0, zc + 0.26 * r, 0.62 * r, 0.62 * r), (0, 0, h, 0, 0)],
               'leaf_tip', sides=sides, caps=(False, False), m=T(x, y, 0), mat='glow_leaf')
    if v == 1:                                 # a bud that has not risen yet
        b.loft([(0, 0, 0.0, 0.07, 0.07), (0, 0, 0.13, 0.085, 0.085), (0, 0, 0.21, 0, 0)], '#EADCD6', sides=4,
               caps=(False, False), m=T(-0.10, -0.10, 0), band=lambda i, k: '#D9B4CC' if i == 0 else None)


def gourd_body(b, neck, end, R, sides, lift=0.0):
    """One ribbed bottle gourd from its neck end to its blunt far end."""
    N, E = Vector(neck), Vector(end)
    st = ((0.0, 0.36), (0.20, 0.42), (0.56, 1.0), (0.88, 0.74), (1.0, 0.0))
    pts = [N.lerp(E, s) + Vector((0, 0, lift * math.sin(PI * s))) for s, _ in st]
    return tube(b, pts, [R * r for _, r in st], '#C46A1C', sides=sides, caps=(True, False),
                rib=lambda k: 1.0 if k % 2 == 0 else 0.84,
                band=lambda i, k: ('#C8E06A' if k % 2 else '#9CC850') if i == 0 else
                (('#F6B23A', '#DE7C20')[k % 2] if i < 3 else ('#E89228', '#C8641C')[k % 2]))


def gourd(b, v):
    """Honey gourd: fat ribbed amber gourds on a low vine with broad dark leaves."""
    leafc = ('#2A3F4E', '#3A6A58')
    if v == 0:
        n1, n2 = (0.10, -0.06, 0.30), (0.14, 0.13, 0.22)
        gourd_body(b, n1, (-0.50, -0.14, 0.17), 0.235, 8)
        gourd_body(b, n2, (0.50, 0.30, 0.12), 0.165, 6)
        vine = [(-0.06, -0.56, -0.05), (0.04, -0.30, 0.07), n1, n2, (0.02, 0.40, 0.06), (-0.12, 0.60, -0.05)]
        leaves = [(1, 1.2, 0.30, 0.15), (1, -1.9, 0.26, 0.14), (4, 1.9, 0.30, 0.16), (4, -1.1, 0.24, 0.13)]
    else:
        n1, n2 = (0.06, 0.02, 0.62), (-0.10, -0.16, 0.20)
        gourd_body(b, n1, (-0.08, 0.10, -0.04), 0.225, 8)                 # stands on its round end, leaning
        gourd_body(b, n2, (-0.52, -0.42, 0.11), 0.155, 6)
        vine = [(0.52, 0.30, -0.05), (0.34, 0.14, 0.10), (0.20, 0.02, 0.50), n1, (-0.02, -0.12, 0.40), n2]
        leaves = [(1, 0.4, 0.30, 0.16), (1, 2.6, 0.26, 0.14), (2, -0.6, 0.28, 0.15), (4, -2.6, 0.24, 0.13)]
    tube(b, vine, [0.036] * len(vine), '#3E6A4A', sides=3, band=lambda i, k: ('#3E6A4A', '#2E5244', '#4E7E52')[k])
    for idx, yaw, ln, wd in leaves:
        p = Vector(vine[idx])
        padleaf(b, (p.x, p.y, p.z), yaw, ln, wd, leafc, lift=0.07)


def dewdrop(b, anchor, r, ln, sides=5):
    """A fat faceted drop hanging from a point inside the vine."""
    x, y, z = anchor
    return b.loft([(0, 0, z - ln, 0, 0), (0, 0, z - ln * 0.74, r, r), (0, 0, z - ln * 0.36, r * 0.50, r * 0.50), (0, 0, z, 0, 0)],
                  'leaf_tip', sides=sides, caps=(False, False), mat='glow_cyan', m=T(x, y, 0))


def dewvine(b, v):
    """Dew vine: a thick violet vine in an arch or a hook, hung with big blue drops."""
    bandc = lambda i, k: ('#8E4A9E', '#6E3486', '#B866B4', '#7A3C92', '#A458AC')[k % 5] if i % 2 == 0 else \
        ('#7A3C92', '#8E4A9E', '#A458AC', '#6E3486', '#8E4A9E')[k % 5]
    if v == 0:
        pts = [(-0.44, 0.02, -0.05), (-0.43, -0.02, 0.36), (-0.25, 0.04, 0.78), (0.06, 0.0, 0.99), (0.36, -0.05, 0.80),
               (0.50, 0.0, 0.42), (0.45, 0.03, -0.05)]
        rad = [0.085, 0.078, 0.070, 0.066, 0.062, 0.062, 0.070]
        drops = [(2, 0.085, 0.36), (3, 0.105, 0.47), (4, 0.075, 0.33)]
        tendril = [(0.50, 0.0, 0.44), (0.68, 0.02, 0.56), (0.78, 0.0, 0.42), (0.70, -0.02, 0.30), (0.62, 0.0, 0.36)]
        leaves = [((-0.40, 0.0, 0.0), 1.57, 0.26, 0.13), ((0.42, 0.0, 0.0), -1.3, 0.24, 0.12)]
    else:
        pts = [(0.14, 0.0, -0.05), (0.20, 0.03, 0.38), (0.12, 0.0, 0.78), (-0.10, -0.04, 1.02), (-0.38, 0.0, 0.96),
               (-0.52, 0.04, 0.72), (-0.40, 0.0, 0.52), (-0.25, -0.02, 0.60)]
        rad = [0.095, 0.085, 0.076, 0.070, 0.064, 0.056, 0.046, 0.0]
        drops = [(3, 0.075, 0.34), (4, 0.110, 0.50), (6, 0.080, 0.34)]
        tendril = [(0.18, 0.02, 0.36), (0.38, 0.0, 0.46), (0.48, 0.02, 0.34), (0.42, 0.0, 0.22), (0.34, 0.0, 0.28)]
        leaves = [((0.14, 0.0, 0.0), 0.2, 0.28, 0.14), ((0.14, 0.0, 0.0), 2.6, 0.24, 0.12), ((0.14, 0.0, 0.0), -1.8, 0.26, 0.13)]
    tube(b, pts, rad, '#8E4A9E', sides=5, band=bandc)
    tube(b, tendril, [0.036, 0.032, 0.028, 0.024, 0.0], '#B866B4', sides=3)
    for idx, r, ln in drops:
        dewdrop(b, pts[idx], r, ln)
    for root, yaw, ln, wd in leaves:
        padleaf(b, root, yaw, ln, wd, ('#5A2E78', '#8E4A9E'), lift=0.06)


def blob(b, center, r, squash=(1, 1, 1), rot=None, sides=5):
    """A faceted lump of amber: glowing facets between glossy darker ones."""
    part = b.ball(center, r, '#F09A22', sides=sides, rings=3, squash=squash, m=rot, mat='gloss',
                  band=lambda i, k: ('#F9A826', '#D86A10', '#EE8A18')[(i + k) % 3])
    b.paint([f for i, f in enumerate(part.faces) if i % 3 == 0], 'amber', 'glow_amber')
    return part


def resin(b, v):
    """Amber resin: a gnarled dark stump or root knot oozing big amber blobs."""
    bark = lambda i, k: ('#4A3040', '#3A2636', '#5C3C48')[(k + i) % 3]
    if v == 0:
        st = b.loft([(0, 0, -0.04, 0.34, 0.31), (0.02, 0, 0.13, 0.24, 0.22), (0.06, 0.02, 0.46, 0.20, 0.19),
                     (0.02, 0.06, 0.74, 0.17, 0.18)], '#6E4A4C', sides=6, caps=(False, True), band=bark)
        jitter(b, st, (0.02, 0.02, 0.07), lambda co: co.z > 0.7)
        for a in (0.5, 2.5, 4.4):
            c, s = math.cos(a), math.sin(a)
            tube(b, [(c * 0.10, s * 0.10, 0.24), (c * 0.40, s * 0.40, 0.09), (c * 0.62, s * 0.62, -0.05)],
                 [0.10, 0.075, 0.035], '#3A2636', sides=4, band=bark)
        blob(b, (0.04, 0.06, 0.80), 0.17, squash=(1, 1, 0.8), rot=Rx(0.3))
        blob(b, (0.22, -0.10, 0.44), 0.14, squash=(0.9, 1, 1.25), rot=Rz(0.6))
        blob(b, (-0.24, 0.16, 0.14), 0.13, squash=(1.1, 1, 0.8), rot=Ry(0.4))
    else:
        tube(b, [(-0.52, -0.10, -0.05), (-0.32, -0.05, 0.34), (0.0, 0.0, 0.54), (0.30, 0.08, 0.38), (0.50, 0.12, -0.05)],
             [0.11, 0.10, 0.11, 0.10, 0.10], '#3A2636', sides=5, band=bark)
        tube(b, [(0.12, -0.50, -0.05), (0.06, -0.30, 0.36), (0.0, -0.05, 0.62), (-0.06, 0.12, 0.86)],
             [0.115, 0.10, 0.09, 0.065], '#6E4A4C', sides=5, caps=(False, True), band=bark)
        blob(b, (0.13, -0.14, 0.50), 0.15, squash=(1, 1, 1.15), rot=Rz(0.4))
        blob(b, (-0.07, 0.14, 0.90), 0.13, squash=(1, 1, 0.85), rot=Rx(-0.3))
        blob(b, (-0.34, -0.06, 0.24), 0.13, squash=(1, 1, 1.3), rot=Ry(-0.3))
        blob(b, (0.46, 0.14, 0.07), 0.11, squash=(1.2, 1, 0.8), sides=4)


def heartwood(b, v):
    """Heartwood: a thick log section, dark bark outside, crimson rings on the cut faces."""
    barkc = ('#3E2C3C', '#56384A', '#48303E', '#2E2230')
    SAP, RED, CORE = '#DDA884', '#B3202E', '#6E1428'

    def ringcol(i, k, nb, first=True, last=True):
        """Bands of a log: crimson and sapwood rings at each cut end, bark between."""
        if first and i == 0 or last and i == nb - 1:
            return ('#B3202E', '#9A1C2E')[k % 2]
        if first and i == 1 or last and i == nb - 2:
            return SAP
        return barkc[(k + i) % 4]

    if v == 0:
        R = 0.30
        rings = [(0, 0, -0.60, 0.11, 0.11), (0, 0, -0.615, 0.24, 0.23), (0, 0, -0.60, R, R * 0.95),
                 (-0.03, 0.03, -0.18, R * 1.10, R * 1.02), (0.02, -0.02, 0.26, R * 0.94, R * 0.96),
                 (0, 0, 0.60, R, R), (0, 0, 0.615, 0.24, 0.24), (0, 0, 0.60, 0.11, 0.11)]
        log = b.loft(rings, CORE, sides=8, band=lambda i, k: ringcol(i, k, 7), m=T(0, 0, 0.25) @ Ry(PI / 2) @ Rz(0.2))
        tube(b, [(0.12, 0.05, 0.36), (0.22, -0.06, 0.66)], [0.105, 0.085], RED, sides=5, caps=(False, True),
             band=lambda i, k: barkc[k % 4])
        tube(b, [(-0.26, -0.12, 0.28), (-0.32, -0.36, 0.38)], [0.085, 0.065], RED, sides=4, caps=(False, True),
             band=lambda i, k: barkc[k % 4])
    else:
        a = 1.05                                                   # lean of the main piece from upright
        rings = [(0, 0, 0.0, 0.33, 0.34), (0.03, 0, 0.45, 0.36, 0.33), (0, 0.02, 1.0, 0.30, 0.31),
                 (0, 0.02, 1.015, 0.24, 0.25), (0, 0.02, 1.0, 0.11, 0.11)]
        log = b.loft(rings, CORE, sides=8, band=lambda i, k: ringcol(i, k, 4, first=False),
                     m=T(-0.52, 0, -0.04) @ Ry(a) @ Rz(0.2))
        e = Vector((-0.24, 0.58, 0.56))
        fork = tube(b, [(-0.16, 0.0, 0.16), (-0.20, 0.34, 0.38), e, e + Vector((-0.002, 0.012, 0.008)), e],
                    [0.19, 0.17, 0.16, 0.125, 0.06], CORE, sides=6, caps=(False, True),
                    band=lambda i, k: (barkc[(k + i) % 4], barkc[(k + i) % 4], SAP, RED)[i])
        b.ball((-0.46, -0.06, 0.10), 0.26, '#48303E', sides=6, rings=3, squash=(1.1, 1.2, 0.8),
               band=lambda i, k: barkc[(k + i) % 4])


# ------------------------------------------------------------------ scenery
FERN = ('#5A3486', '#4E3C84', '#3E8A62', '#B0EC90')


def fern(b, v):
    rng = b.rng
    if v == 0:                                                     # low wide rosette, 1.0 m
        for i in range(7):
            frond(b, (0, 0, -0.03), 0.9 * i + rng.uniform(-0.15, 0.15), rng.uniform(1.75, 2.0), 0.42,
                  rng.uniform(1.36, 1.44), -1.3, FERN, curve=2.0)
        b.loft([(0, 0, -0.04, 0.12, 0.12), (0, 0, 0.14, 0.07, 0.07), (0, 0, 0.26, 0, 0)], '#4A2E6E', sides=5,
               caps=(False, False), band=lambda i, k: '#3A2458' if i == 0 else '#6A4A8A')
    elif v == 1:                                                   # upright vase with a fiddlehead, 1.8 m
        for i in range(6):
            frond(b, (0, 0, -0.03), 1.047 * i + rng.uniform(-0.15, 0.15), rng.uniform(2.2, 2.5), 0.52,
                  rng.uniform(1.25, 1.4), -1.2, FERN, curve=1.6)
        r0, h0 = 0.22, 1.55
        pts = [(0, 0, -0.04), (0.05, 0.03, 0.8), (0.0, 0.0, h0)]
        for th, k in ((0.5 * PI, 0.92), (PI, 0.75), (1.5 * PI, 0.55), (1.95 * PI, 0.40)):
            pts.append((-r0 + r0 * k * math.cos(th), 0.0, h0 + r0 * k * math.sin(th)))
        tube(b, pts, [0.075, 0.062, 0.055, 0.052, 0.050, 0.047, 0.0], '#A8E488', sides=3,
             band=lambda i, k: ramp(FERN, 0.15 + i / 6.0))
    else:                                                          # tree fern on a trunk, 2.5 m
        tube(b, [(-0.14, 0, -0.04), (0.0, 0.06, 1.95)], [0.32, 0.18], '#4A2E6E', sides=5, caps=(False, True),
             band=lambda i, k: ('#3A2458', '#55387A', '#44306A')[(k + i) % 3])
        for i in range(7):
            frond(b, (0.0, 0.06, 1.85), 0.9 * i + rng.uniform(-0.15, 0.15), rng.uniform(1.9, 2.2), 0.50,
                  rng.uniform(0.95, 1.1), -1.35, FERN, curve=1.8)


def mushcap(b, centre, R, neck, profile, cols, sides=8, tilt=None):
    under, rim, main, lite = cols
    rings = [(0, 0, dz * R, (neck if r is None else r * R), (neck if r is None else r * R * 0.96)) for dz, r in profile]
    nb = len(rings) - 1

    def band(i, k):
        if i == 0:
            return (under, mix(under, rim, 0.25))[k % 2]
        if i == 1:
            return rim
        if i == nb - 1:
            return lite
        return (main, mix(main, lite, 0.45))[(k + i) % 2]
    part = b.loft(rings, main, sides=sides, caps=(False, False), band=band, m=T(centre) @ (tilt or kit.I4))
    jitter(b, part, (0.03 * R, 0.03 * R, 0.025 * R), lambda co: True)
    return part


CAP_FLAT = [(-0.03, None), (-0.15, 0.96), (-0.05, 1.0), (0.17, 0.80), (0.33, 0.44), (0.40, 0.0)]
CAP_BELL = [(0.10, None), (-0.50, 0.86), (-0.40, 0.96), (0.10, 0.84), (0.58, 0.50), (0.95, 0.0)]
CAP_DOME = [(-0.03, None), (-0.20, 0.92), (-0.08, 1.0), (0.26, 0.86), (0.52, 0.52), (0.68, 0.0)]
TRUNK = lambda i, k: ('#C9AEB6', '#DCC6BE', '#EBDCC6')[min(i, 2)] if k % 3 else ('#B89AAE', '#CDB4B8', '#DDCABC')[min(i, 2)]


def mushtree(b, v):
    if v == 0:                                                     # 3 m: wide flat umbrella, magenta-violet
        cols = ('#F0C4E4', '#6E2490', '#B03AC0', '#E070D8')
        top = Vector((0.10, 0.05, 2.45))
        tube(b, [(0, 0, -0.05), (0.14, 0.0, 0.9), (0.04, 0.08, 1.8), top], [0.40, 0.29, 0.24, 0.22], 'cream', sides=7, band=TRUNK)
        mushcap(b, (top.x, top.y, top.z - 0.22), 1.45, 0.18, CAP_FLAT, cols, tilt=Rx(0.08))
        t2 = Vector((0.86, -0.34, 0.95))
        tube(b, [(0.14, 0.0, 0.0), (0.56, -0.20, 0.42), t2], [0.17, 0.13, 0.11], 'cream', sides=6, band=TRUNK)
        mushcap(b, (t2.x, t2.y, t2.z - 0.10), 0.50, 0.09, CAP_DOME, cols, sides=6, tilt=Ry(0.25))
    elif v == 1:                                                   # 4.5 m: tall bell, coral, with a skirt
        cols = ('#F8D0AC', '#B8404E', '#F0705A', '#FFA078')
        top = Vector((-0.12, 0.10, 3.5))
        tube(b, [(0, 0, -0.05), (-0.20, 0.0, 1.2), (0.0, 0.12, 2.5), top], [0.52, 0.36, 0.30, 0.26], 'cream', sides=7, band=TRUNK)
        mushcap(b, (top.x, top.y, top.z - 0.25), 1.30, 0.22, CAP_BELL, cols, tilt=Ry(-0.07))
        b.loft([(0, 0, 0.30, 0.25, 0.25), (0, 0, 0.0, 0.62, 0.60), (0, 0, -0.10, 0.66, 0.64)], '#F8D0AC', sides=7,
               caps=(False, False), m=T(-0.14, 0.03, 1.55), band=lambda i, k: ('#F8D0AC', '#E8B49C')[k % 2] if i == 0 else '#B8404E')
        t2 = Vector((0.95, 0.50, 1.25))
        tube(b, [(-0.05, 0.0, 0.0), (0.60, 0.30, 0.50), t2], [0.20, 0.15, 0.12], 'cream', sides=6, band=TRUNK)
        mushcap(b, (t2.x, t2.y, t2.z - 0.12), 0.50, 0.10, CAP_BELL, cols, sides=6, tilt=Ry(0.2))
    else:                                                          # 6 m: two tiers, teal
        cols = ('#B4ECD6', '#17606E', '#2FB5A8', '#74E0C4')
        top = Vector((0.20, -0.10, 5.05))
        tube(b, [(0, 0, -0.05), (0.26, 0.0, 1.6), (0.0, -0.12, 3.4), top], [0.64, 0.44, 0.36, 0.30], 'cream', sides=7, band=TRUNK)
        mushcap(b, (top.x, top.y, top.z - 0.22), 1.75, 0.25, CAP_DOME, cols, tilt=Rx(-0.06))
        t2 = Vector((-1.30, 0.50, 3.30))
        tube(b, [(0.18, -0.03, 2.0), (-0.70, 0.28, 2.50), t2], [0.26, 0.19, 0.16], 'cream', sides=6, band=TRUNK)
        mushcap(b, (t2.x, t2.y, t2.z - 0.16), 0.95, 0.13, CAP_DOME, cols, sides=6, tilt=Ry(-0.18))
        b.loft([(0, 0, 0.0, 0.34, 0.34), (0, 0, 0.10, 0.74, 0.70), (0, 0, 0.22, 0.30, 0.30)], '#2FB5A8', sides=7,
               caps=(False, False), m=T(0.20, -0.03, 1.15), band=lambda i, k: '#B4ECD6' if i == 0 else ('#2FB5A8', '#74E0C4')[k % 2])


MOSS = ('#4E8A3A', '#86BC44', '#BCD85A')
SPROUT = ('#5A3A8A', '#B85AB0', '#F29AC8')


def mound(b, pos, r, h, sides=5):
    """A low cushion of moss; the five-sided one has a flat crown, the four-sided one a blunt peak."""
    x, y = pos
    if sides == 5:
        rings = [(0, 0, -0.04, r, r * 0.86), (r * 0.10, -r * 0.06, h * 0.55, r * 0.70, r * 0.60),
                 (r * 0.16, r * 0.05, h, r * 0.34, r * 0.28)]
    else:
        rings = [(0, 0, -0.04, r, r * 0.85), (-r * 0.1, r * 0.08, h * 0.7, r * 0.66, r * 0.6), (-r * 0.15, r * 0.1, h, 0, 0)]
    part = b.loft(rings, MOSS[2], sides=sides, caps=(False, sides == 5), m=T(x, y, 0) @ Rz(x * 9 + y * 5),
                  band=lambda i, k: (MOSS[0], mix(MOSS[0], MOSS[1], 0.5))[k % 2] if i == 0 else (MOSS[1], mix(MOSS[1], MOSS[2], 0.6))[k % 2])
    jitter(b, part, (r * 0.08, r * 0.08, h * 0.08), lambda co: co.z > 0.02)
    return part


def moss(b, v):
    if v == 0:
        mound(b, (0, 0), 0.18, 0.15)
        mound(b, (0.17, 0.08), 0.11, 0.10, sides=4)
        for yaw, ln in ((0.3, 0.26), (3.4, 0.32)):
            frond(b, (-0.03, -0.02, 0.02), yaw, ln, 0.05, 1.35, 0.5, SPROUT, segs=2, fold=0.5)
    elif v == 1:
        mound(b, (-0.06, 0.0), 0.15, 0.20)
        mound(b, (0.12, 0.06), 0.12, 0.10, sides=4)
        frond(b, (0.12, 0.06, 0.0), 1.0, 0.24, 0.05, 1.3, 0.3, SPROUT, segs=2, fold=0.5)
        frond(b, (-0.06, -0.08, 0.0), 4.2, 0.24, 0.05, 0.9, 0.0, SPROUT, segs=2, fold=0.5)
    else:
        mound(b, (0, 0), 0.14, 0.09)
        for i in range(4):
            frond(b, (0, 0, 0.0), 1.571 * i + 0.3, (0.34, 0.26, 0.38, 0.28)[i], 0.065, 1.2, -0.2, SPROUT, segs=2, fold=0.45)


# ------------------------------------------------------------------ build, check, export, render
SH = dict(ao=0.7, fade=0.22, ao_dist=0.5)
MODELS = [  # name, builder, variant, triangle budget, shade settings, icon key
    ('sporepod_0', sporepod, 0, 160, dict(ao=0.6, fade=0.15, ao_dist=0.3), 'spore'),
    ('sporepod_1', sporepod, 1, 160, dict(ao=0.6, fade=0.15, ao_dist=0.3), None),
    ('gourd_0', gourd, 0, 160, dict(ao=0.6, fade=0.18, ao_dist=0.25), 'gourd'),
    ('gourd_1', gourd, 1, 160, dict(ao=0.6, fade=0.18, ao_dist=0.25), None),
    ('dewvine_0', dewvine, 0, 160, dict(ao=0.6, fade=0.18, ao_dist=0.3), 'dew'),
    ('dewvine_1', dewvine, 1, 160, dict(ao=0.6, fade=0.18, ao_dist=0.3), None),
    ('resin_0', resin, 0, 160, dict(ao=0.7, fade=0.22, ao_dist=0.35), 'resin'),
    ('resin_1', resin, 1, 160, dict(ao=0.7, fade=0.22, ao_dist=0.35), None),
    ('heartwood_0', heartwood, 0, 160, dict(ao=0.65, fade=0.2, ao_dist=0.3), 'heartwood'),
    ('heartwood_1', heartwood, 1, 160, dict(ao=0.65, fade=0.2, ao_dist=0.3), None),
    ('fern_0', fern, 0, 120, dict(ao=0.6, fade=0.0, ao_dist=0.4), None),
    ('fern_1', fern, 1, 120, dict(ao=0.6, fade=0.0, ao_dist=0.6), None),
    ('fern_2', fern, 2, 120, dict(ao=0.6, fade=0.12, ao_dist=0.7), None),
    ('mushtree_0', mushtree, 0, 220, dict(ao=0.7, fade=0.2, ao_dist=0.9, fade_h=1.2), None),
    ('mushtree_1', mushtree, 1, 220, dict(ao=0.7, fade=0.2, ao_dist=1.0, fade_h=1.5), None),
    ('mushtree_2', mushtree, 2, 220, dict(ao=0.7, fade=0.2, ao_dist=1.2, fade_h=1.8), None),
    ('moss_0', moss, 0, 50, dict(ao=0.5, fade=0.0, ao_dist=0.15), None),
    ('moss_1', moss, 1, 50, dict(ao=0.5, fade=0.0, ao_dist=0.15), None),
    ('moss_2', moss, 2, 50, dict(ao=0.5, fade=0.0, ao_dist=0.15), None),
]


def verdant_stage(coll):
    """kit.stage lighting with this planet's violet and pink sky and green ground bounce."""
    kit.stage(coll, mist=(80, 600), moons=False)
    for n in bpy.context.scene.world.node_tree.nodes:
        if n.type == 'VALTORGB':
            for el, hx in zip(sorted(n.color_ramp.elements, key=lambda e: e.position), ('#F6B0C8', '#E090D0', '#A068C8', '#5A3A9A')):
                el.color = (*kit.lin(hx), 1)
    bpy.data.objects['Bounce'].data.color = (0.35, 0.9, 0.65)


def fit(cam, ob, az, el, fill):
    """Aim the camera at the model from az/el and back off until it fills `fill` of the frame."""
    scene = bpy.context.scene
    co = [ob.matrix_world @ v.co for v in ob.data.vertices]
    lo = Vector([min(c[i] for c in co) for i in range(3)])
    hi = Vector([max(c[i] for c in co) for i in range(3)])
    cen = (lo + hi) / 2
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    dist = (hi - lo).length * 2.5
    cam.data.shift_x = cam.data.shift_y = 0.0
    for _ in range(8):
        cam.location = cen + d * dist
        kit.look_at(cam, cen)
        bpy.context.view_layer.update()
        uv = [world_to_camera_view(scene, cam, c) for c in co]
        us, vs = [p.x for p in uv], [p.y for p in uv]
        span = max(max(us) - min(us), max(vs) - min(vs))
        dist *= span / fill
    cam.data.shift_x = (max(us) + min(us)) / 2 - 0.5
    cam.data.shift_y = (max(vs) + min(vs)) / 2 - 0.5


# Icons are drawn with no bloom behind them, so red and amber glow at the game's strength tone-maps to pink-white
# and pale peach. For the icon render only (the GLB is exported before it), a deeper emission colour at a low
# strength, over a dimmed base colour, keeps them saturated. Same values as export_extras.py and export_sites.py.
ICON_GLOW = {'glow_red': ((1.0, 0.08, 0.04), 0.6, 0.3),       # emission colour, strength, base colour dim
             'glow_amber': ((1.0, 0.45, 0.05), 0.8, 0.3)}


def icon_glow(ob):
    """Swap the object's red and amber glow materials for copies with the emission colour and strength above, the
    lit base colour dimmed (x dim) and no specular sheen (a glossy face picks up the pale ambient), so the emission
    sets the hue. Returns the original materials, to put back before the review render."""
    saved = [s.material for s in ob.material_slots]
    for s in ob.material_slots:
        if s.material is None or s.material.name not in ICON_GLOW:
            continue
        rgb, strength, dim = ICON_GLOW[s.material.name]
        m = s.material.copy()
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
        s.material = m
    return saved


def sheet(paths, cols, out):
    """Paste equal-sized PNGs into one contact sheet, row by row from the top left."""
    import numpy as np
    tiles = []
    for p in paths:
        im = bpy.data.images.load(p)
        w, h = im.size
        px = np.empty(w * h * 4, dtype=np.float32)
        im.pixels.foreach_get(px)
        tiles.append(px.reshape(h, w, 4))
        bpy.data.images.remove(im)
    h, w = tiles[0].shape[:2]
    rows = (len(tiles) + cols - 1) // cols
    canvas = np.zeros((rows * h, cols * w, 4), dtype=np.float32)
    canvas[..., 3] = 1
    for i, t in enumerate(tiles):
        r, c = i // cols, i % cols
        canvas[(rows - 1 - r) * h:(rows - r) * h, c * w:(c + 1) * w] = t
    im = bpy.data.images.new('sheet', cols * w, rows * h, alpha=True)
    im.pixels.foreach_set(canvas.ravel())
    im.filepath_raw, im.file_format = out, 'PNG'
    im.save()
    bpy.data.images.remove(im)


kit.COLORS['ground_dk'], kit.COLORS['ground_lt'] = FLOOR, FLOOR_LT          # this run only: the review floor
results, shots = [], []
for name, fn, v, budget, shade_kw, icon in MODELS:
    if ONLY and name not in ONLY and name.rsplit('_', 1)[0] not in ONLY:
        continue
    coll = kit.clean_scene()
    b = kit.Builder(name, seed=90 + v * 13 + len(name))
    fn(b, v)
    for vert in b.bm.verts:                              # nothing reaches deeper than 5 cm under the ground
        vert.co.z = max(vert.co.z, -0.05)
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
    path = os.path.join(OUT, name + '.glb')
    if not ICONS_ONLY:
        for o in bpy.data.objects:
            o.select_set(o is ob)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_copyright='Beyound-U · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0', export_apply=True,
                                  export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_yup=True)
    tris = kit.tri_count(ob)
    results.append('MODEL %-12s %4d tris (budget %d%s) %3.0f KB  parts %d  floating %d  loose verts %d  materials %d  '
                   'size %.2f x %.2f x %.2f  min z %.3f  max z %.2f'
                   % (name, tris, budget, '' if tris <= budget else ' OVER', 0 if ICONS_ONLY else os.path.getsize(path) / 1024,
                      len(isl), nfloat, len(me.vertices) - len(used), len(me.materials), hi[0] - lo[0], hi[1] - lo[1],
                      hi[2] - lo[2], lo[2], hi[2]))
    if RENDERS:
        os.makedirs(RENDERS, exist_ok=True)
        scene = bpy.context.scene
        verdant_stage(coll)
        cam = kit.camera(coll, (0, -5, 1), (0, 0, 0.5), lens=50)
        if icon:
            os.makedirs(ICONS, exist_ok=True)
            scene.render.resolution_x = scene.render.resolution_y = 256
            scene.use_nodes = False                      # no sky or haze behind: a transparent background
            scene.render.film_transparent = True
            scene.render.image_settings.color_mode = 'RGBA'
            fit(cam, ob, 32, 20, 0.80)
            saved = icon_glow(ob)
            kit.render(os.path.join(ICONS, icon + '.png'), res=(256, 256), samples=48)
            for slot, m in zip(ob.material_slots, saved):
                slot.material = m
            scene.use_nodes = True
        if ICONS_ONLY:
            continue
        kit.studio_floor(coll)
        scene.render.resolution_x = scene.render.resolution_y = 480
        fit(cam, ob, 32, 20, 0.72)
        shot = os.path.join(RENDERS, name + '.png')
        kit.render(shot, res=(480, 480), samples=24)
        shots.append(shot)
if RENDERS and not ONLY and not ICONS_ONLY:
    sheet(shots[:10], 5, os.path.join(RENDERS, 'sheet_harvest.png'))
    sheet(shots[10:], 3, os.path.join(RENDERS, 'sheet_scenery.png'))
for r in results:
    print(r)
