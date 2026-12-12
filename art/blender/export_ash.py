# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Planet 'ash' (volcanic): harvestables and scenery. Builds, checks, exports and renders every model.
blender -b --factory-startup -P export_ash.py -- <out_dir> [render_dir | norender] [only=name,name] [icons]

One GLB per variant, one object each, vertex colours, +Z up, origin at ground centre, base sunk 3-5 cm.
Icons of variant 0 of each harvestable go to game/public/icons/<item key>.png, GLB copies to game/public/models.
icons: build and check, then render and copy the icons only (no GLB export or copy, no review renders)."""
import math, os, random, shutil, sys
import bmesh
import bpy
from mathutils import Vector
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
RENDERS = None if rest[:1] == ['norender'] else (rest[0] if rest else os.path.join(HERE, '..', 'renders', 'ash'))
GAME = os.path.normpath(os.path.join(HERE, '..', '..', 'game', 'public'))
os.makedirs(OUT, exist_ok=True)

FLOOR, FLOOR_LT = '#4C4149', '#63565E'
BLACK, BLACK_2 = '#2E2230', '#3A3038'
ASH, ASH_LT, ASH_DK = '#85767C', '#B9AAAE', '#5E5260'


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


def tube(b, pts, radii, color, sides=4, mat='matte', caps=(False, False), band=None, twist=0.0):
    """A bent limb through pts with a radius at each; radius 0 ends in a point."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    tb = bmesh.new()
    u = (pts[1] - pts[0]).normalized().orthogonal().normalized()
    rings = []
    for i in range(n):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        u = (u - t * u.dot(t)).normalized()
        v = t.cross(u)
        if radii[i] <= 1e-6:
            rings.append([tb.verts.new(pts[i])])
        else:
            rings.append([tb.verts.new(pts[i] + radii[i] * (math.cos(twist * i + 6.2832 * k / sides) * u
                                                            + math.sin(twist * i + 6.2832 * k / sides) * v))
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
    M = m or kit.I4
    return orient(b, part, [M @ Vector(r[:3]) for r in rings])


def stone(b, c, size, n, side=BLACK_2, top=ASH, under=BLACK, floor=-0.04, seed=None, mat='matte'):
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


# ---------------------------------------------------------------- harvestables

MOSS, MOSS_LT = '#FF9A1C', '#FFD44A'


def moss(b, p, s, d):
    """A tuft: a squat lump with two stubby spikes."""
    p = Vector(p)
    b.ball(p, 0.085 * s, MOSS, sides=5, rings=2, squash=(1, 1, 0.8))
    d = Vector(d).normalized()
    side = Vector((-d.y, d.x, 0))
    for dd in ((d * 0.5 + Vector((0, 0, 1))), (side * 0.7 - d * 0.1 + Vector((0, 0, 0.8)))):
        tube(b, [p, p + dd.normalized() * 0.17 * s], [0.045 * s, 0], MOSS_LT, sides=3)


def vent(b, x, y, h, r, sides, lean=(0.0, 0.0)):
    lx, ly = lean
    rings = [(x, y, -0.04, r, r * 0.9), (x + lx * 0.5, y + ly * 0.5, h * 0.5, r * 0.70, r * 0.64),
             (x + lx, y + ly, h, r * 0.46, r * 0.43), (x + lx, y + ly, h * 0.84, r * 0.26, r * 0.26)]
    oloft(b, rings, BLACK, sides=sides, caps=(False, False),
          band=lambda i, k: ((BLACK_2, '#46394A')[k % 2], (ASH, '#9A8A8E')[k % 2], BLACK)[i])
    oloft(b, [(x + lx, y + ly, h * 0.72, r * 0.32, r * 0.32), (x + lx, y + ly, h * 0.93, r * 0.24, r * 0.24),
              (x + lx, y + ly, h * 1.04, 0, 0)], 'amber', sides=sides, caps=(False, False), mat='glow_amber')

    def surf(a, t, inset=0.0):
        """Point on the outside of the cone at angle a, height fraction t."""
        i = 0 if t < 0.5 else 1
        f = (t - 0.5 * i) / 0.5
        r0, r1 = rings[i], rings[i + 1]
        cx, cy, cz = (r0[j] + (r1[j] - r0[j]) * f for j in range(3))
        rx, ry = r0[3] + (r1[3] - r0[3]) * f, r0[4] + (r1[4] - r0[4]) * f
        k = math.cos(math.pi / sides) + 0.04          # between a facet's middle and its corner
        return Vector((cx + (rx * k - inset) * math.cos(a), cy + (ry * k - inset) * math.sin(a), cz))
    return surf


def crack(b, surf, a, t0, t1, w=0.03):
    tube(b, [surf(a, t0, 0.012), surf(a + 0.2, t1, 0.012)], [w, w * 0.7],
         'amber', sides=3, mat='glow_amber', caps=(True, True))


def ventmoss(b, v):
    if v == 0:
        surf = vent(b, 0, 0, 0.44, 0.36, 6, (0.04, 0.01))
        for a, t, s in ((0.3, 1.0, 1.0), (1.7, 1.0, 1.15), (3.0, 0.98, 0.9), (4.5, 1.0, 1.1), (5.4, 0.55, 0.95)):
            moss(b, surf(a, t, 0.02), s, (math.cos(a), math.sin(a), 0))
        crack(b, surf, 3.9, 0.12, 0.8)
        crack(b, surf, 0.9, 0.10, 0.6, 0.026)
    else:
        surf = vent(b, -0.10, 0.0, 0.36, 0.30, 6, (-0.03, 0.02))
        surf2 = vent(b, 0.24, -0.06, 0.58, 0.22, 5, (0.07, -0.03))
        for a, t, s in ((1.6, 1.0, 1.1), (3.9, 1.0, 1.0)):
            moss(b, surf(a, t, 0.02), s, (math.cos(a), math.sin(a), 0))
        moss(b, surf2(5.6, 1.0, 0.02), 0.9, (math.cos(5.6), math.sin(5.6), 0))
        crack(b, surf2, 4.4, 0.10, 0.75, 0.026)


ROOT_HI = '#75626E'


def root(b, pts, radii, hi=0, twist=0.35):
    tube(b, pts, [r * 1.2 for r in radii], BLACK, sides=4, twist=twist,
         band=lambda i, k: ROOT_HI if k == hi else (BLACK if (k + i) % 2 else '#40303E'))


def ember_bulb(b, p, r):
    b.ball(p, r * 0.82, '#B01810', sides=5, rings=3, squash=(1, 1, 1.15), mat='glow_red')


def cinderroot(b, v):
    b.ball((0, 0, 0.10), 0.20, BLACK, sides=5, rings=3, squash=(1.1, 1, 0.8),
           band=lambda i, k: ROOT_HI if (i == 2 and k % 2 == 0) else ('#40303E' if k % 2 else None))
    if v == 0:
        root(b, [(-0.32, -0.06, -0.05), (-0.20, 0.0, 0.24), (0.05, 0.05, 0.31), (0.30, 0.10, -0.05)], [0.06, 0.07, 0.06, 0.045], 0)
        root(b, [(0.06, -0.32, -0.05), (0.0, -0.13, 0.27), (-0.03, 0.12, 0.25), (-0.11, 0.31, -0.05)], [0.055, 0.065, 0.055, 0.04], 1)
        root(b, [(0.23, -0.21, -0.05), (0.13, -0.09, 0.25), (0.0, 0.0, 0.44), (-0.06, 0.07, 0.62)], [0.06, 0.06, 0.045, 0], 2, twist=0.5)
        ember_bulb(b, (-0.20, 0.03, 0.33), 0.12)
        ember_bulb(b, (0.06, 0.15, 0.31), 0.10)
        ember_bulb(b, (0.10, -0.07, 0.40), 0.115)
    else:
        root(b, [(-0.26, 0.16, -0.05), (-0.14, 0.08, 0.22), (0.02, 0.0, 0.40), (0.10, -0.08, 0.66)], [0.065, 0.065, 0.05, 0], 0, twist=0.5)
        root(b, [(0.24, 0.18, -0.05), (0.14, 0.06, 0.20), (-0.02, -0.02, 0.34), (-0.14, 0.0, 0.52)], [0.06, 0.06, 0.05, 0], 1, twist=-0.5)
        root(b, [(-0.10, -0.34, -0.05), (-0.04, -0.16, 0.20), (0.10, -0.02, 0.22), (0.32, -0.12, -0.05)], [0.055, 0.065, 0.055, 0.04], 2)
        ember_bulb(b, (0.05, -0.04, 0.50), 0.125)
        ember_bulb(b, (-0.11, 0.03, 0.40), 0.10)
        ember_bulb(b, (0.14, -0.06, 0.28), 0.105)


CAP, CAP_2, CAP_TOP, CAP_UNDER, STEAM = '#C9C6D0', '#B4AEBC', '#E6E0DC', '#857A8A', '#F0EAE4'


def mineral_cap(b, x, y, z, R, sides, tilt=None):
    m = T(x, y, z) @ (tilt if tilt is not None else kit.I4)
    oloft(b, [(0, 0, -0.05, R * 0.14, R * 0.14), (0, 0, 0.0, R, R * 0.92), (0, 0, R * 0.28, R * 0.80, R * 0.74),
              (0.02, 0, R * 0.47, R * 0.32, R * 0.30)], CAP_TOP, sides=sides, caps=(False, True), m=m,
          band=lambda i, k: (CAP_UNDER, (CAP, CAP_2)[k % 2], (CAP_TOP, CAP)[k % 3 == 0])[i])
    return m


def steamcap(b, v):
    oloft(b, [(0, 0, -0.04, 0.27, 0.25), (0, 0, 0.10, 0.17, 0.16)], BLACK, sides=6, caps=(False, True),
          band=lambda i, k: (BLACK_2, ASH_DK)[k % 2])
    oloft(b, [(0, 0, 0.04, 0.16, 0.16), (0, 0, 0.20, 0.07, 0.07)], 'amber', sides=6, caps=(False, False), mat='glow_amber')
    if v == 0:
        oloft(b, [(0, 0, 0.06, 0.095, 0.095), (0.02, 0, 0.36, 0.075, 0.075)], CAP_2, sides=6, caps=(False, False),
              band=lambda i, k: (CAP_2, CAP_UNDER)[k % 2])
        m = mineral_cap(b, 0.02, 0, 0.32, 0.35, 8, Ry(0.10))
        for p, r in (((0.05, 0.0, 0.55), 0.13), ((0.12, 0.04, 0.68), 0.11), ((0.06, -0.02, 0.80), 0.08)):
            b.ball(p, r, STEAM, sides=5, rings=3, squash=(1, 1, 0.9))
    else:
        oloft(b, [(0, 0, 0.06, 0.10, 0.10), (-0.05, 0.02, 0.46, 0.07, 0.07)], CAP_2, sides=6, caps=(False, False),
              band=lambda i, k: (CAP_2, CAP_UNDER)[k % 2])
        mineral_cap(b, -0.05, 0.02, 0.42, 0.27, 6, Ry(-0.18))
        oloft(b, [(0.06, -0.02, 0.05, 0.07, 0.07), (0.24, -0.10, 0.22, 0.05, 0.05)], CAP_2, sides=4, caps=(False, False),
              band=lambda i, k: (CAP_2, CAP_UNDER)[k % 2])
        mineral_cap(b, 0.24, -0.10, 0.20, 0.20, 5, Ry(0.35))
        b.ball((-0.07, 0.02, 0.60), 0.12, STEAM, sides=5, rings=3, squash=(1, 1, 0.9))
        b.ball((-0.01, 0.06, 0.74), 0.09, STEAM, sides=4, rings=3, squash=(1, 1, 0.9))


VIOLET, VIOLET_LT, CHIP = '#7446CC', '#A27AE8', '#D8CEE8'
OBS, OBS_2 = '#15131A', '#25222C'


def blade(b, n, x, y, yaw, tilt, h, w, t):
    """A flat glass blade with a chisel edge on top."""
    def band(i, k):
        if i == 2 and k == n % 4:
            return VIOLET
        if i == 1 and k == n % 4 and n % 2 == 0:
            return '#46326C'
        if i == 2 and k == (n + 2) % 4:
            return CHIP
        return (OBS, OBS_2)[(k + i) % 2]
    b.loft([(0, 0, -0.12, w * 0.8, t), (0, 0, h * 0.5, w, t * 0.9), (w * 0.25, 0, h * 0.82, w * 0.7, t * 0.6), (w * 0.55, 0, h, w * 0.3, 0)],
           OBS, sides=4, phase=0.0, caps=(True, False), mat='gloss', band=band, m=T(x, y, 0) @ Rz(yaw) @ Ry(tilt))


def obsidian(b, v):
    if v == 0:
        stone(b, (0, 0, 0.06), (0.42, 0.38, 0.16), 9, side=BLACK_2, top=ASH_DK, seed=5)
        for n, s in enumerate(((0.0, 0.0, 0.4, 0.06, 1.20, 0.21, 0.06), (0.17, 0.06, 0.2, 0.42, 0.90, 0.18, 0.055),
                               (-0.14, 0.12, 2.5, 0.38, 0.80, 0.17, 0.05), (-0.06, -0.17, 4.2, 0.50, 0.62, 0.15, 0.05),
                               (0.12, -0.14, 5.6, 0.62, 0.50, 0.14, 0.045))):
            blade(b, n, *s)
    else:
        stone(b, (0, 0, 0.05), (0.50, 0.40, 0.14), 9, side=BLACK_2, top=ASH_DK, seed=9)
        for n, s in enumerate(((-0.10, 0.0, 3.3, 0.30, 0.95, 0.23, 0.06), (0.12, 0.05, 0.5, 0.55, 0.85, 0.20, 0.055),
                               (0.02, -0.18, 5.0, 0.85, 0.60, 0.17, 0.05), (-0.20, 0.16, 2.2, 0.95, 0.55, 0.16, 0.05))):
            blade(b, n + 1, *s)
        # a snapped-off stump
        b.loft([(0, 0, -0.10, 0.17, 0.07), (0.02, 0, 0.26, 0.15, 0.06), (0.07, 0, 0.36, 0.06, 0.035)], CHIP, sides=4, phase=0.0,
               caps=(True, True), mat='gloss', band=lambda i, k: (OBS, OBS_2)[k % 2] if i == 0 else (OBS_2, VIOLET)[k == 1],
               m=T(0.10, 0.24, 0) @ Rz(1.2) @ Ry(0.25))


SULF, SULF_LT, SULF_DK = '#F0E626', '#FFFBA8', '#C9B616'


def sulf_crystal(b, p, yaw, tilt, h, r):
    oloft(b, [(0, 0, 0, r, r), (0, 0, h, r * 0.7, r * 0.7)], SULF_LT, sides=4, caps=(False, True),
          band=lambda i, k: (SULF, SULF_DK)[k % 2], m=T(*p) @ Rz(yaw) @ Ry(tilt) @ Rz(0.5))


def crust(b, c, size, n, seed, crystals):
    """A lumpy yellow crust with stubby crystals (yaw, tilt, height, radius) growing out of it."""
    stone(b, c, size, n, side=SULF, top=SULF_LT, under=SULF_DK, seed=seed)
    for i, (yaw, tilt, h, r) in enumerate(crystals):
        off = 0.25 * size[0] * i
        sulf_crystal(b, (c[0] + math.cos(yaw) * off, c[1] + math.sin(yaw) * off, c[2]), yaw, tilt, size[2] + h * 0.45, r * 1.35)


def sulfur(b, v):
    if v == 0:
        stone(b, (0, 0, 0.17), (0.44, 0.38, 0.27), 10, side=BLACK_2, top=ASH_DK, seed=3)
        crust(b, (0.04, 0.03, 0.34), (0.30, 0.26, 0.17), 8, 51, ((0.3, 0.08, 0.16, 0.10), (1.2, 0.50, 0.12, 0.085), (3.8, 0.55, 0.12, 0.08)))
        crust(b, (-0.30, -0.12, 0.17), (0.20, 0.18, 0.15), 8, 52, ((3.4, 0.35, 0.13, 0.085), (4.6, 0.8, 0.10, 0.07)))
        crust(b, (0.27, -0.22, 0.10), (0.18, 0.16, 0.12), 8, 53, ((5.5, 0.4, 0.12, 0.075), (0.4, 0.2, 0.09, 0.06)))
        crust(b, (-0.06, 0.30, 0.09), (0.16, 0.13, 0.10), 7, 54, ((1.8, 0.45, 0.10, 0.065), (2.6, 0.2, 0.07, 0.055)))
    else:
        stone(b, (0, 0, 0.08), (0.52, 0.40, 0.17), 10, side=BLACK_2, top=ASH_DK, seed=11)
        crust(b, (-0.16, 0.05, 0.22), (0.34, 0.30, 0.22), 8, 61, ((0.0, 0.05, 0.24, 0.12), (0.5, 0.50, 0.18, 0.10), (2.7, 0.55, 0.16, 0.09),
                                                                (4.4, 0.6, 0.14, 0.085)))
        crust(b, (0.28, -0.10, 0.13), (0.22, 0.19, 0.14), 8, 62, ((5.8, 0.45, 0.13, 0.08), (1.0, 0.15, 0.10, 0.065)))
        crust(b, (0.14, 0.28, 0.08), (0.18, 0.15, 0.10), 8, 63, ((1.6, 0.4, 0.11, 0.07), (0.6, 0.1, 0.08, 0.06)))
        crust(b, (0.36, 0.14, 0.05), (0.12, 0.11, 0.08), 7, 64, ((0.3, 0.3, 0.07, 0.05),))


# ---------------------------------------------------------------- scenery

COL_SIDE = ('#3C3642', '#48414E', '#54495A')
COL_TOP, COL_TOP_2, COL_CHAMFER = '#9A8C92', '#857880', '#6C6070'


def column(b, n, x, y, h, r, chamfer=True):
    side = lambda i, k: COL_SIDE[(k + n) % 3] if i == 0 else COL_CHAMFER
    top = COL_TOP if n % 2 == 0 else COL_TOP_2
    c = r * 0.14
    rings = [(x, y, -0.05, r * 1.03, r * 1.03), (x, y, h - c, r, r), (x, y, h, r - c, r - c)] if chamfer else \
            [(x, y, -0.05, r * 1.03, r * 1.03), (x, y, h, r * 0.97, r * 0.97)]
    oloft(b, rings, top, sides=6, caps=(False, True), band=side)


def col_crack(b, x, y, r, a, z0, z1, w=0.045):
    """A glowing jagged crack down the middle of a column face (faces look along a = k*60 deg)."""
    d = r * 0.866 - 0.012
    px, py = -math.sin(a), math.cos(a)
    k = r / 0.3
    at = lambda s, t: (x + d * math.cos(a) + px * s * k, y + d * math.sin(a) + py * s * k, z0 + (z1 - z0) * t)
    tube(b, [at(-0.03, 0), at(0.05, 0.3), at(-0.05, 0.68), at(0.02, 1)], [0, w, w * 0.8, 0], 'amber', sides=3, mat='glow_amber')


def basalt(b, v):
    r = (0.30, 0.36, 0.42)[v]
    d = 1.62 * r
    hexpos = lambda i, j: (d * (i + 0.5 * j), d * 0.866 * j)
    if v == 0:
        cols = [((0, 0), 1.0), ((1, 0), 0.62), ((0, 1), 0.80), ((-1, 1), 0.42), ((-1, 0), 0.55), ((1, -1), 0.34), ((0, -1), 0.20)]
        cracks = [(0, math.radians(300), 0.40, 0.90), (2, math.radians(180), 0.40, 0.72), (1, math.radians(300), 0.12, 0.50)]
    elif v == 1:
        cols = [((0, 0), 2.2), ((1, 0), 1.55), ((-1, 1), 1.85), ((2, -1), 0.95), ((0, -1), 1.15), ((-1, 0), 0.65), ((1, -1), 0.35)]
        cracks = [(0, math.radians(240), 1.2, 2.05), (1, math.radians(300), 0.6, 1.35), (2, math.radians(180), 0.9, 1.6)]
    else:
        cols = [((0, 0), 3.5), ((0, 1), 2.9), ((1, 0), 2.2), ((-1, 0), 1.5), ((1, -1), 1.0), ((-1, 2), 1.9), ((0, -1), 0.5)]
        cracks = [(0, math.radians(300), 2.0, 3.3), (2, math.radians(240), 1.0, 2.0), (5, math.radians(300), 0.9, 1.7)]
    pos = []
    for n, ((i, j), h) in enumerate(cols):
        x, y = hexpos(i, j)
        pos.append((x, y))
        column(b, n, x, y, h, r, chamfer=n < 6)
    for n, a, z0, z1 in cracks:
        col_crack(b, pos[n][0], pos[n][1], r, a, z0, z1, w=0.04 + 0.012 * v)


TWIG, TWIG_DK = '#C6B8B8', '#84747A'


def twig(b, pts, radii):
    tube(b, pts, radii, TWIG, sides=3, band=lambda i, k: TWIG_DK if (i == 0 and k != 0) else (None if k else '#DDD0CC'))


def ember(b, p, d, s=1.0):
    p, d = Vector(p), Vector(d).normalized()
    tube(b, [p - d * 0.07 * s, p, p + d * 0.08 * s], [0, 0.042 * s, 0], '#FF5A3A', sides=3, mat='glow_red')


def ashshrub(b, v):
    if v == 0:      # low and spread
        tips = [(0.24, 0.06, 0.34), (-0.18, 0.16, 0.40), (-0.06, -0.24, 0.30)]
        for n, tp in enumerate(tips):
            tp = Vector(tp)
            mid = Vector((tp.x * 0.45, tp.y * 0.45, tp.z * 0.55))
            twig(b, [(0, 0, -0.04), mid, tp], [0.045, 0.034, 0])
            ember(b, tp, tp - mid)
        twig(b, [(0.05, 0.01, 0.08), (0.20, -0.12, 0.16)], [0.03, 0])
        twig(b, [(-0.04, 0.04, 0.10), (-0.06, 0.22, 0.15)], [0.03, 0])
    elif v == 1:    # forked
        fork = Vector((0.03, 0.0, 0.24))
        twig(b, [(0, 0, -0.04), fork + Vector((0, 0, 0.03))], [0.05, 0.042])
        for tp in ((0.26, 0.05, 0.50), (-0.16, 0.15, 0.62), (-0.05, -0.22, 0.46)):
            tp = Vector(tp)
            mid = fork.lerp(tp, 0.55) + Vector((0, 0, 0.05))
            twig(b, [fork - Vector((0, 0, 0.03)), mid, tp], [0.04, 0.03, 0])
            ember(b, tp, tp - mid, 0.9)
        twig(b, [(0.02, 0, 0.12), (-0.12, -0.04, 0.22)], [0.028, 0])
        twig(b, [(0.02, 0, 0.16), (0.10, 0.12, 0.27)], [0.028, 0])
    else:           # tall and crooked
        twig(b, [(0, 0, -0.04), (0.05, 0.02, 0.30), (-0.02, 0.0, 0.56)], [0.055, 0.05, 0.04])
        for n, (s, mid, tp) in enumerate((((-0.02, 0.0, 0.52), (-0.13, 0.08, 0.72), (-0.10, 0.16, 0.90)),
                                          ((0.05, 0.02, 0.27), (0.22, -0.05, 0.48), (0.31, -0.02, 0.68)),
                                          ((0.02, 0.01, 0.40), (-0.18, -0.15, 0.52), (-0.30, -0.21, 0.60)))):
            twig(b, [s, mid, tp], [0.04, 0.03, 0])
            if n < 2:
                ember(b, tp, Vector(tp) - Vector(mid))
        twig(b, [(0.03, 0.01, 0.18), (0.14, 0.12, 0.26)], [0.03, 0])
        twig(b, [(-0.01, 0.0, 0.50), (0.10, -0.08, 0.60)], [0.028, 0])


SLAG = '#96523E'


def cinder(b, v):
    if v == 0:      # a lump with two pebbles
        stone(b, (0, 0, 0.08), (0.20, 0.17, 0.15), 12, seed=21, top=ASH)
        stone(b, (0.17, 0.07, 0.04), (0.12, 0.10, 0.08), 7, seed=22, top=ASH_LT)
        stone(b, (-0.07, -0.10, 0.02), (0.11, 0.09, 0.07), 7, seed=23, top=SLAG)
    elif v == 1:    # a flat slag plate with a blister
        stone(b, (0, 0, 0.0), (0.28, 0.20, 0.07), 12, seed=31, top=SLAG, side='#5A3440')
        stone(b, (0.06, 0.03, 0.06), (0.13, 0.11, 0.11), 9, seed=32, top=ASH_LT)
    else:           # a tall lump between two stones
        stone(b, (0, 0, 0.15), (0.13, 0.11, 0.26), 10, seed=41, top=ASH_LT)
        stone(b, (0.11, -0.05, 0.05), (0.13, 0.11, 0.09), 8, seed=42, top=ASH)
        stone(b, (-0.10, 0.07, 0.04), (0.11, 0.12, 0.08), 8, seed=43, top=SLAG)


DARK = dict(ao=0.55, fade=0.18)
MODELS = [  # name, builder, variants, triangle budget, shade settings, icon key
    ('ventmoss', ventmoss, 2, 160, dict(ao_dist=0.25, **DARK), 'ventmoss'),
    ('cinderroot', cinderroot, 2, 160, dict(ao_dist=0.2, **DARK), 'cinder'),
    ('steamcap', steamcap, 2, 160, dict(ao=0.6, fade=0.2, ao_dist=0.3), 'steam'),
    ('obsidian', obsidian, 2, 160, dict(ao=0.5, fade=0.15, ao_dist=0.3), 'obsidian'),
    ('sulfur', sulfur, 2, 160, dict(ao=0.6, fade=0.2, ao_dist=0.25), 'sulfur'),
    ('basalt', basalt, 3, 220, dict(ao=0.6, fade=0.25, ao_dist=0.6), None),
    ('ashshrub', ashshrub, 3, 60, dict(ao=0.4, fade=0.2, ao_dist=0.15), None),
    ('cinder', cinder, 3, 40, dict(ao=0.5, fade=0.15, ao_dist=0.15), None),
]

coll = kit.clean_scene()
results, built, failed = [], {}, 0
for name, fn, nv, budget, shade_kw, key in MODELS:
    if ONLY and name not in ONLY:
        continue
    for v in range(nv):
        full = '%s_%d' % (name, v)
        b = kit.Builder(full, seed=300 + v * 13 + len(name))
        fn(b, v)
        for vert in b.bm.verts:                 # flat base, sunk 4 cm
            vert.co.z = max(vert.co.z, -0.04)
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
        path = os.path.join(OUT, full + '.glb')
        if not ICONS_ONLY:
            for o in bpy.data.objects:
                o.select_set(o is ob)
            bpy.context.view_layer.objects.active = ob
            bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_copyright='Beyound-U · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0', export_apply=True,
                                      export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_yup=True)
        tris = kit.tri_count(ob)
        rad = max(math.hypot(c.x, c.y) for c in co)
        ok = tris <= budget and nfloat == 0 and loose == 0 and len(me.materials) <= 3 and -0.055 <= lo[2] <= -0.025
        failed += 0 if ok else 1
        if ok and not ICONS_ONLY:
            os.makedirs(os.path.join(GAME, 'models'), exist_ok=True)
            shutil.copyfile(path, os.path.join(GAME, 'models', full + '.glb'))
        results.append('MODEL %-13s %3d tris (budget %d%s)  parts %2d  floating %d  loose %d  mats %d  size %.2f x %.2f x %.2f  '
                       'minz %.3f  radius %.2f  %s' % (full, tris, budget, '' if tris <= budget else ' OVER', len(isl), nfloat, loose,
                                                       len(me.materials), hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], lo[2], rad,
                                                       'ok' if ok else 'FAIL'))
        built[full] = (ob, lo, hi)

for r in results:
    print(r)
print('FAILED %d' % failed)


# ---------------------------------------------------------------- review renders and icons

def ash_floor(radius=16, n=30):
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


# Icons are drawn with no bloom behind them, so red and amber glow at the game's strength tone-maps to pink-white
# and pale peach. For the icon renders only (the GLBs are exported before this), a deeper emission colour at a low
# strength, over a dimmed base colour, keeps them saturated. Same values as export_extras.py and export_sites.py.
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
    floor = ash_floor()
    kit.stage(coll, mist=(80, 600), moons=False)
    for node in bpy.context.scene.world.node_tree.nodes:          # this planet's sky: dark red to orange
        if node.bl_idname == 'ShaderNodeValToRGB':
            els = node.color_ramp.elements
            for e, hx in zip(els, ('#F08A3A', '#D8562A', '#8E2A26', '#4A1820')):
                e.color = (*kit.lin(hx), 1)
    cam = kit.camera(coll, (0, -5, 1), (0, 0, 0), lens=50)
    groups = {}
    for full, (ob, lo, hi) in built.items():
        groups.setdefault(full.rsplit('_', 1)[0], []).append((ob, lo, hi))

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
        dist = max(span * 0.5 / math.tan(math.radians(19.8) * 0.82), h * 2.6)
        tgt = Vector((0, 0, h * 0.42))
        cam.location = tgt + view_dir(28, 20) * dist
        kit.look_at(cam, tgt)
        kit.render(os.path.join(RENDERS, name + '.png'), res=(1200, 560), samples=24)
        cam.location = tgt + view_dir(200, 24) * dist
        kit.look_at(cam, tgt)
        kit.render(os.path.join(RENDERS, name + '_back.png'), res=(1200, 560), samples=16)
        for ob, _, _ in items:
            ob.location = (0, 0, 0)

    # everything together from 15 m
    if not ICONS_ONLY:
        row = [n for n in ('ventmoss', 'cinderroot', 'steamcap', 'obsidian', 'sulfur') if n in groups]
        x = -4.6
        for name in row:
            for ob, _, _ in groups[name]:
                ob.location = (x, 0, 0)
                x += 1.02
        for name, places in (('basalt', ((-3.6, 3.2), (-0.6, 3.4), (2.8, 3.6))), ('ashshrub', ((-2.2, 1.5), (0.6, 1.4), (4.6, 1.6))),
                             ('cinder', ((-1.2, -1.2), (1.0, -1.3), (3.0, -1.1)))):
            for (ob, _, _), (px, py) in zip(groups.get(name, []), places):
                ob.location = (px, py, 0)
        show([o for o, _, _ in built.values()])
        cam.location = (0, -14.5, 4.2)
        kit.look_at(cam, (0, 0.6, 0.5))
        kit.render(os.path.join(RENDERS, 'all_15m.png'), res=(1600, 720), samples=24)
        for ob, _, _ in built.values():
            ob.location = (0, 0, 0)

    # icons: variant 0 alone, transparent, orthographic, filling 80% of the frame
    scene = bpy.context.scene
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
        right = Vector((0, 0, 1)).cross(d).normalized() * -1
        right = Vector((d.y, -d.x, 0)).normalized() * -1 if right.length == 0 else Vector((math.cos(math.radians(30)), math.sin(math.radians(30)), 0))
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
