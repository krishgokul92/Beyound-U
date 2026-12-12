# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Woolback: the ice planet's herd animal. A great mound of layered wool slabs on six short
legs with snow-shoe feet, a small dark face low at the front with two long pale tusks.
Rig, Idle, Walk, Flee and Graze."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

import kit
from kit import Rx, Ry, Rz, T

PAIRS = {1: -0.70, 2: 0.08, 3: 0.86}          # leg pair -> hip Y (1 = front)
HIP_X = {1: 0.35, 2: 0.39, 3: 0.35}
FOOT_X = {1: 0.40, 2: 0.56, 3: 0.40}          # middle feet stand wider, so the big pads never meet
BIAS = {1: -0.04, 2: 0.0, 3: 0.04}
HIP_Z, ANKLE_Z = 0.78, 0.12
L1, L2 = 0.36, 0.38
TOE, HEEL = 0.27, 0.22
PARENT = {1: 'chest', 2: 'spine', 3: 'hips'}
REVIEW = dict(size=3.7, target_z=0.95)
SPINE_M = Rx(-math.pi / 2)                    # loft axis -> +Y; side 5 is the top, side 1 the belly

# the mound: height -> front Y, back Y, half width
MOUND = [(0.20, -1.10, 1.28, 0.68), (0.60, -1.15, 1.36, 0.74), (0.90, -1.12, 1.32, 0.73), (1.20, -1.00, 1.18, 0.66),
         (1.50, -0.82, 0.90, 0.52), (1.75, -0.60, 0.50, 0.35), (1.97, -0.32, 0.0, 0.09)]
TIERS = [  # top Z, bottom Z, slabs round, turn, slabs left out at the front, colours
    (1.70, 1.22, 9, 0.5, 0, ('#EBDCC6', '#E2CBA2')),
    (1.38, 0.90, 12, 0.0, 0, ('#D9B98C', '#C9A27C', '#E2CBA2')),
    (1.06, 0.60, 14, 0.5, 1, ('#BC8A58', '#C9A27C', '#A9683C')),
    (0.76, 0.34, 15, 0.0, 2, ('#9A4A2E', '#853C2A', '#A9683C')),
]
WOOL_TOP = Vector((0, -0.15, 1.9))            # the wool bones hang from here, so the skirt swings like a bell
WOOL_DK, CORE = '#6A2E28', '#58282A'
FACE, FACE_LT, NOSE_C, LEG, LEG_DK, PAD = '#40283A', '#5C3A4A', '#2E2230', '#6E3A30', '#4A2A34', '#3A2634'

NECK_P = Vector((0, -0.80, 0.95))
HEAD_P = Vector((0, -1.10, 0.82))
SKULL = [  # Y, centre Z, half width, half height
    (-1.50, 0.60, 0.15, 0.13), (-1.40, 0.66, 0.19, 0.20), (-1.26, 0.76, 0.22, 0.25), (-1.04, 0.80, 0.21, 0.26)]
TUSK = [((0.14, -1.34, 0.58), 0.075), ((0.24, -1.46, 0.42), 0.07), ((0.31, -1.60, 0.33), 0.058),
        ((0.34, -1.71, 0.36), 0.042), ((0.33, -1.79, 0.47), 0.0)]


def along_y(rings):
    return [(0, -z, y, rx, rz) for (y, z, rx, rz) in rings]


def ring_at(rings, y):
    for (y0, z0, w0, h0), (y1, z1, w1, h1) in zip(rings, rings[1:]):
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0)
            return z0 + (z1 - z0) * t, w0 + (w1 - w0) * t, h0 + (h1 - h0) * t
    r = rings[0] if y < rings[0][0] else rings[-1]
    return r[1], r[2], r[3]


def mound_at(z):
    """Centre Y, half length, half width of the mound at a height."""
    z = min(max(z, MOUND[0][0]), MOUND[-1][0])
    for (z0, f0, b0, w0), (z1, f1, b1, w1) in zip(MOUND, MOUND[1:]):
        if z <= z1:
            t = (z - z0) / (z1 - z0)
            f, b, w = f0 + (f1 - f0) * t, b0 + (b1 - b0) * t, w0 + (w1 - w0) * t
            return (f + b) / 2, (b - f) / 2, w


def P(z, th, push=0.0, scale=1.0):
    """A point on the mound outline at height z, angle th (0 = front), pushed out or scaled in."""
    yc, L, w = mound_at(z)
    c, s = math.cos(th), math.sin(th)
    x = w * math.copysign(abs(s) ** 0.8, s) * scale
    y = -L * math.copysign(abs(c) ** 0.8, c) * scale
    d = Vector((x, y, 0))
    if push and d.length > 1e-6:
        d += d.normalized() * push
    return Vector((d.x, yc + d.y, z))


def body_weights(co):
    y = co.y
    if y <= PAIRS[1]:
        return {'chest': 1}
    if y >= PAIRS[3]:
        return {'hips': 1}
    if y < 0:
        t = y / PAIRS[1]
        return {'chest': t, 'spine': 1 - t}
    t = y / PAIRS[3]
    return {'hips': t, 'spine': 1 - t}


def wool_weights(zh, zl, bone, most=0.8):
    """The root of a slab follows the body; its hanging edge follows the wool bone."""
    def fn(co):
        w = most * kit.smooth((zh - co.z) / (zh - zl))
        d = {k: v * (1 - w) for k, v in body_weights(co).items()}
        d[bone] = w
        return d
    return fn


def neck_weights(co):
    t = kit.smooth((-0.78 - co.y) / 0.30)
    return {'chest': 1 - t, 'neck': t}


def tube(b, pts, radii, color, sides=5, **kw):
    """A bent, tapering horn through pts. A radius of 0 ends it in a point."""
    tb = bmesh.new()
    pts = [Vector(p) for p in pts]
    n = len(pts)
    rings = []
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        u = t.cross(Vector((1, 0, 0))).normalized()
        v = t.cross(u)
        if radii[i] < 1e-6:
            rings.append([tb.verts.new(p)])
        else:
            rings.append([tb.verts.new(p + (u * math.cos(2 * math.pi * k / sides) + v * math.sin(2 * math.pi * k / sides)) * radii[i])
                          for k in range(sides)])
    for r0, r1 in zip(rings, rings[1:]):
        for k in range(sides):
            j = (k + 1) % sides
            if len(r1) == 1:
                tb.faces.new((r0[k], r0[j], r1[0]))
            else:
                tb.faces.new((r0[k], r0[j], r1[j], r1[k]))
    tb.faces.new(list(reversed(rings[0])))
    if len(rings[-1]) > 1:
        tb.faces.new(rings[-1])
    return b._done(tb, color, **kw)


# ---------------------------------------------------------------- legs: 2 bones aimed with a pole

def _frame(u, n):
    e1 = u.normalized()
    e3 = e1.cross(n).normalized()
    return Matrix((e1, n, e3)).transposed().to_4x4()


CANON = _frame(Vector((0, 0, -1)), Vector((0, 1, 0)))       # a bone hanging straight down


def solve_leg(hip, ankle, pole):
    """Knee, reached ankle, thigh frame, shin frame, reachable."""
    d = ankle - hip
    d0 = d.length
    dd = min(max(d0, abs(L1 - L2) + 1e-4), L1 + L2 - 1e-4)
    along = d / d0
    a = math.acos(max(-1, min(1, (L1 * L1 + dd * dd - L2 * L2) / (2 * L1 * dd))))
    perp = pole - along * pole.dot(along)
    perp.normalize()
    knee = hip + along * (L1 * math.cos(a)) + perp * (L1 * math.sin(a))
    ank = hip + along * dd
    n = along.cross(perp).normalized()
    return knee, ank, _frame(knee - hip, n), _frame(ank - knee, n), d0 <= L1 + L2


def leg_names():
    for p in PAIRS:
        for s, S_ in ((1, 'L'), (-1, 'R')):
            yield p, s, S_ + str(p)


def rest_leg(p, s):
    hip = Vector((s * HIP_X[p], PAIRS[p], HIP_Z))
    ankle = Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p], ANKLE_Z))
    pole = Vector((s * 0.25, -1.0, 0.1))                    # knees bend forward
    knee, ank, Ft, Fs, _ = solve_leg(hip, ankle, pole)
    return hip, knee, ank, Ft, Fs, pole


REST = {n: rest_leg(p, s) for p, s, n in leg_names()}


def build(collection):
    b = kit.Builder('Woolback', seed=23)
    rng = random.Random(5)

    # ------------------------------------------------ core under the wool
    rings = []
    for z in (0.44, 0.62, 0.95, 1.25, 1.52, 1.70, 1.82):
        yc, L, w = mound_at(z)
        k = 0.80 if z < 0.5 else 0.92
        rings.append((0, yc, z, w * k, L * (k + 0.02)))
    core = b.loft(rings, CORE, sides=10)
    b.weight(core, body_weights)

    # ------------------------------------------------ wool: tiers of overlapping slabs, like shingles
    for ti, (zh, zl, n, turn, gap, cols) in enumerate(TIERS):
        bone = 'wool%d' % (ti + 1)
        seg = 2 * math.pi / n
        cuts = [(i + turn) * seg + rng.uniform(-0.14, 0.14) * seg for i in range(n)]
        for i in range(n):
            t0, t1 = cuts[i], cuts[(i + 1) % n] + (2 * math.pi if i == n - 1 else 0)
            tm = (t0 + t1) / 2
            front = abs((tm + math.pi) % (2 * math.pi) - math.pi)
            if front < gap * seg * 0.55:                   # the notch the face looks out of
                continue
            t0 -= 0.13 * seg
            t1 += 0.13 * seg
            lo = zl + rng.uniform(-0.04, 0.05)
            if ti == 3 and i == 9:
                lo += 0.13                                 # one slab torn short
            drop = rng.uniform(0.07, 0.15)
            pts = [P(zh, t0), P(zh, t1), P((zh + lo) / 2 + rng.uniform(-0.05, 0.05), tm, 0.14),
                   P(lo + rng.uniform(0, 0.05), t0, 0.10), P(lo + rng.uniform(0, 0.05), t1, 0.10),
                   P(lo - drop, tm + rng.uniform(-0.2, 0.2) * seg, 0.09),
                   P(zh - 0.02, t0, 0, 0.66), P(zh - 0.02, t1, 0, 0.66), P(lo + 0.09, t0, 0, 0.72), P(lo + 0.09, t1, 0, 0.72)]
            base = cols[rng.randrange(len(cols))] if rng.random() < 0.4 else cols[i % 2]
            slab = b.hull(pts, lambda f, c=base: WOOL_DK if f.normal.z < -0.4 else c)
            b.weight(slab, wool_weights(zh, lo - drop, bone))
    # the crown over the hump
    pts = [P(1.50 + 0.11 * (k % 2), 2 * math.pi * (k + 0.5) / 10, 0.06) for k in range(10)] + [P(1.60, 2 * math.pi * k / 9, 0, 0.5) for k in range(9)]
    pts += [P(1.80, 2 * math.pi * (k + 0.3) / 6, 0.05) for k in range(6)]
    pts += [(0, -0.36, 2.0), (0.05, -0.10, 1.98), (0, 0.10, 1.90), (-0.16, -0.22, 1.94), (0.17, -0.26, 1.93)]
    crown = b.hull(pts, lambda f: WOOL_DK if f.normal.z < -0.4 else '#F0E2CC' if f.normal.z > 0.75 else '#EBDCC6')
    b.weight(crown, wool_weights(2.0, 1.45, 'wool1', most=0.6))

    # ------------------------------------------------ neck and face
    neck = b.loft(along_y([(-1.14, 0.82, 0.25, 0.27), (-0.95, 0.88, 0.28, 0.29), (-0.72, 0.92, 0.30, 0.30)]),
                  WOOL_DK, m=SPINE_M)
    b.weight(neck, neck_weights)
    with b.at(bone='neck'):                                 # ruff behind the head
        for s in (-1, 1):
            b.hull([(s * 0.20, -0.92, 1.02), (s * 0.20, -1.16, 0.98), (s * 0.36, -1.12, 0.84), (s * 0.35, -0.90, 0.80),
                    (s * 0.33, -1.16, 0.56), (s * 0.30, -0.92, 0.60), (s * 0.12, -0.95, 0.80), (s * 0.12, -1.10, 0.70)],
                   lambda f: WOOL_DK if f.normal.z < -0.4 else '#A9683C')
        b.hull([(-0.22, -0.90, 1.00), (0.22, -0.90, 1.00), (-0.24, -1.20, 0.98), (0.24, -1.20, 0.98), (0, -1.24, 1.10),
                (0.02, -0.98, 1.16), (-0.15, -0.95, 0.86), (0.15, -0.95, 0.86), (-0.15, -1.12, 0.88), (0.15, -1.12, 0.88)],
               lambda f: WOOL_DK if f.normal.z < -0.4 else '#C9A27C')
    with b.at(bone='head'):
        b.loft(along_y(SKULL), FACE, m=SPINE_M, band=lambda i, k: FACE_LT if k in (4, 5, 6) else None)
        b.box((0, -1.495, 0.615), (0.27, 0.075, 0.19), NOSE_C, mat='gloss', bevel=0.022, taper=0.8)      # nose pad
        b.hull([(-0.17, -1.38, 0.90), (0.17, -1.38, 0.90), (-0.21, -1.10, 0.98), (0.21, -1.10, 0.98), (0.03, -1.30, 1.07),
                (-0.02, -1.44, 0.94), (-0.15, -1.30, 0.84), (0.15, -1.30, 0.84), (-0.15, -1.10, 0.86), (0.15, -1.10, 0.86)],
               lambda f: FACE if f.normal.z < -0.4 else '#D9B98C')                                        # forelock
        for s in (-1, 1):
            zc, hw, hh = ring_at(SKULL, -1.33)
            b.box((s * (hw * 0.924 - 0.008), -1.33, zc + 0.085), (0.04, 0.07, 0.05), 'amber', mat='glow_amber')   # eye
            b.hull([(s * 0.14, -1.30, 0.60), (s * 0.14, -1.12, 0.62), (s * 0.27, -1.26, 0.58), (s * 0.27, -1.10, 0.62),
                    (s * 0.25, -1.20, 0.40), (s * 0.15, -1.18, 0.44)],
                   lambda f: WOOL_DK if f.normal.z < -0.4 else '#A9683C')                                 # cheek tuft
            pts, rad = [(s * x, y, z) for (x, y, z), _ in TUSK], [r for _, r in TUSK]
            if s < 0:                                       # the right tusk is chipped short
                pts, rad = pts[:4], rad[:3] + [0.034]
            tube(b, pts, rad, 'horn')
            b.loft([(0, 0, -0.035, 0.092, 0.092), (0, 0, 0.035, 0.085, 0.085)], FACE_LT, sides=6,
                   m=T(pts[0]) @ (Vector(pts[1]) - Vector(pts[0])).to_track_quat('Z', 'Y').to_matrix().to_4x4() @ T(0, 0, 0.05))

    # ------------------------------------------------ stubby tail tuft
    with b.at(bone='tail'):
        b.hull([(sx * 0.09, 1.08, z) for sx in (-1, 1) for z in (0.90, 1.10)]
               + [(sx * 0.15, 1.40, z) for sx in (-1, 1) for z in (0.88, 1.10)]
               + [(0, 1.44, 1.18), (0, 1.36, 0.80), (0, 1.54, 0.95), (0, 1.50, 1.08)],
               lambda f: '#EBDCC6' if f.calc_center_median().y > 1.44 else '#853C2A')

    # ------------------------------------------------ six short thick legs, snow-shoe feet
    for p, s, n in leg_names():
        hip, knee, ank, Ft, Fs, _ = REST[n]
        with b.at(T(hip) @ Ft @ CANON.inverted(), bone='thigh.' + n):
            b.loft([(0, 0, -L1 + 0.02, 0.15, 0.16), (0, 0, -0.15, 0.18, 0.19), (0, 0, 0.10, 0.17, 0.18)], LEG, sides=6)
        with b.at(T(knee) @ Fs @ CANON.inverted(), bone='shin.' + n):
            b.ball((0, 0, 0), 0.17, LEG, sides=6, rings=3)
            b.loft([(0, 0, -L2 + 0.01, 0.125, 0.135), (0, 0, -0.20, 0.135, 0.145), (0, 0, -0.02, 0.15, 0.16)], LEG_DK, sides=6)
            b.loft([(0, 0, -L2 + 0.085, 0.185, 0.195), (0, 0, -L2 + 0.15, 0.165, 0.175), (0, 0, -L2 + 0.24, 0.12, 0.13)],
                   '#853C2A', sides=7, band=lambda i, k: '#9A4A2E' if k % 2 else None)                   # shaggy cuff
        with b.at(T(ank), bone='foot.' + n):
            b.ball((0, 0, 0.01), 0.125, LEG_DK, sides=6, rings=3)
            b.loft([(0, -0.02, -ANKLE_Z, 0.235, 0.24), (0, -0.02, -ANKLE_Z + 0.06, 0.225, 0.23), (0, 0, 0.03, 0.11, 0.12)],
                   PAD, sides=8, band=lambda i, k: FACE_LT if i == 1 else None)
            for dx in (-0.13, 0.0, 0.13):                   # three broad pale toes
                y0 = -0.21 + abs(dx) * 0.35
                b.hull([(dx + ex, y0 + 0.06, z) for ex in (-0.055, 0.055) for z in (-ANKLE_Z, -ANKLE_Z + 0.075)]
                       + [(dx * 1.15 + ex, y0 - 0.055, -ANKLE_Z) for ex in (-0.035, 0.035)] + [(dx * 1.1, y0 - 0.02, -ANKLE_Z + 0.055)],
                       'horn')

    mesh = b.finish(collection, ao=0.62, ao_dist=0.38, fade=0.18)

    bones = [
        ('root', (0, 0, 0), (0, 0.4, 0), None),
        ('spine', (0, 0.2, 0.9), (0, -0.2, 0.9), 'root'),
        ('chest', (0, -0.2, 0.9), (0, -0.8, 0.9), 'spine'),
        ('hips', (0, 0.2, 0.9), (0, 0.9, 0.9), 'spine'),
        ('neck', NECK_P, HEAD_P, 'chest'),
        ('head', HEAD_P, (0, -1.5, 0.62), 'neck'),
        ('tail', (0, 1.12, 1.0), (0, 1.5, 0.98), 'hips'),
    ]
    for k in range(1, 5):
        bones.append(('wool%d' % k, WOOL_TOP, WOOL_TOP + Vector((0, 0, -0.3 - 0.1 * k)), 'spine'))
    for p, s, n in leg_names():
        hip, knee, ank, _, _, _ = REST[n]
        bones += [('thigh.' + n, hip, knee, PARENT[p]), ('shin.' + n, knee, ank, 'thigh.' + n),
                  ('foot.' + n, ank, ank + Vector((0, -TOE, -ANKLE_Z + 0.01)), 'shin.' + n)]
    arm = kit.make_armature('WoolbackRig', bones, collection)
    kit.skin(mesh, arm)
    return arm, mesh


# =============================================================== animation

FPS = 24
WALK = dict(frames=36, stride=0.525, duty=0.70, drop=0.04, lift=0.09, push=math.radians(16))
WALK['speed'] = WALK['stride'] / (WALK['duty'] * WALK['frames'] / FPS)
PHASE = {'L3': 0.0, 'L2': 0.30, 'L1': 0.60, 'R3': 0.5, 'R2': 0.80, 'R1': 0.10}    # wave runs back to front
FLEE = dict(frames=16, stride=0.56, duty=0.525, drop=0.07, lift=0.14, push=math.radians(24), amp=2.4)
FLEE['speed'] = FLEE['stride'] / (FLEE['duty'] * FLEE['frames'] / FPS)
TRIPOD = {'L1': 0.0, 'R2': 0.04, 'L3': 0.08, 'R1': 0.5, 'L2': 0.54, 'R3': 0.58}   # three legs at a time


def foot_state(phase, w=WALK):
    S, duty, B = w['stride'], w['duty'], w['push']

    def stance(u):
        fa = S / 2 * (1 - 2 * u)
        if u > 0.72:                                   # roll over the toes
            p = -B * kit.smooth((u - 0.72) / 0.28) ** 1.2
            x, z = -TOE, ANKLE_Z
            return (fa + TOE + x * math.cos(p) - z * math.sin(p), x * math.sin(p) + z * math.cos(p)), p, ('toe', fa + TOE)
        return (fa, ANKLE_Z), 0.0, ('flat', fa + TOE)
    phase %= 1.0
    if phase < duty:
        return stance(phase / duty)
    v = (phase - duty) / (1 - duty)
    (f0, z0), p0, _ = stance(1.0)
    (f1, z1), p1, _ = stance(0.0)
    e = kit.smooth(v)
    p = p0 + (p1 - p0) * kit.smooth(v ** 0.7) + 0.10 * math.sin(math.pi * v)
    floor = ANKLE_Z * math.cos(p) + max(-TOE * math.sin(p), HEEL * math.sin(p))     # neither toe nor heel dips under
    return (f0 + (f1 - f0) * e, max(floor, z0 + (z1 - z0) * e + w['lift'] * math.sin(math.pi * v) ** 1.4)), p, None


def stance_target(p, s):
    return Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p], ANKLE_Z))


def legs(rig, pose, targets, label=''):
    """targets: name -> (ankle, foot pitch). Solves every leg onto its target."""
    world = rig.fk(pose)
    for p, s, n in leg_names():
        ankle, pitch = targets[n]
        _, _, _, Ft0, Fs0, pole = REST[n]
        hip = world['thigh.' + n].translation
        _, _, Ft, Fs, ok = solve_leg(hip, ankle, pole)
        Wt, Ws, Wf = Ft @ Ft0.inverted(), Fs @ Fs0.inverted(), kit.swing(pitch)
        pose['thigh.' + n] = (rig.delta(world, PARENT[p]).inverted() @ Wt, None)
        pose['shin.' + n] = (Wt.inverted() @ Ws, None)
        pose['foot.' + n] = (Ws.inverted() @ Wf, None)
        if not ok:
            print('  leg %s overstretched in %s' % (n, label))
    return pose


def planted():
    return {n: (stance_target(p, s), 0.0) for p, s, n in leg_names()}


def wool(pose, a, bounce, sway, beat=2, lag=0.55):
    """The wool tiers hang from the top of the hump: each lags the one above."""
    for k in range(1, 5):
        ph = lag * k
        pose['wool%d' % k] = (Ry(sway * math.sin(a - ph)) @ Rx(0.6 * sway * math.sin(beat * a - ph + 0.8)),
                              Vector((0, 0, bounce * (0.45 + 0.18 * k) * math.sin(beat * a - ph))))
    return pose


def walk_pose(rig, t, w=WALK, phase=None):
    a = 2 * math.pi * t
    k = w.get('amp', 1.0)
    run = k > 1.5
    pose = {
        'spine': (Ry(0.03 * math.sin(a)) @ Rx(0.012 * k * math.sin(2 * a + 0.3)),
                  Vector((0.025 * math.sin(a), 0, -w['drop'] + 0.014 * k * math.cos(2 * a + 0.6)))),
        'chest': (Rz(0.04 * math.sin(a + 0.4)) @ Ry(-0.02 * math.sin(a)), None),
        'hips': (Rz(-0.04 * math.sin(a + 0.4)) @ Ry(0.02 * math.sin(a)), None),
        'neck': (Rz(-0.05 * math.sin(a + 0.4)) @ Rx(0.04 * k * math.sin(2 * a - 0.5) - (0.10 if run else 0)), None),
        'head': (Rz(-0.03 * math.sin(a - 0.3)) @ Rx(0.04 * k * math.sin(2 * a - 1.2) - (0.08 if run else 0)), None),
        'tail': (Rz(0.25 * math.sin(a - 0.9)) @ Rx(-0.25 + 0.12 * math.sin(2 * a) if run else 0.08 * math.sin(2 * a)), None),
    }
    wool(pose, a, 0.085 if run else 0.022, 0.055 if run else 0.028)
    tg = {}
    ph = phase or PHASE
    for p, s, n in leg_names():
        (f, z), pitch, _ = foot_state(t + ph[n], w)
        tg[n] = (Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p] - f, z)), pitch)
    return legs(rig, pose, tg, 'Flee' if run else 'Walk')


def idle_pose(rig, t):
    a = 2 * math.pi * t
    breath = math.sin(2 * a)                           # a breath every two seconds
    pose = {
        'spine': (Rx(0.006 * breath), Vector((0, 0, -0.02 + 0.014 * breath))),
        'chest': (Rx(-0.012 * breath), None),
        'neck': (Rz(0.13 * math.sin(a)) @ Rx(0.04 * math.sin(2 * a + 1.0)), None),
        'head': (Rz(0.12 * math.sin(a - 0.5)) @ Rx(0.04 * math.sin(2 * a + 0.4)), None),
        'tail': (Rz(0.22 * math.sin(2 * a + 0.5)) @ Rx(0.06 * math.sin(a)), None),
    }
    wool(pose, a, 0.020, 0.012)
    return legs(rig, pose, planted(), 'Idle')


GRAZE = dict(neck=0.10, head=0.05, pitch=0.05, fwd=-0.08, drop=-0.05)


def graze_pose(rig, t):
    """Head down, raking the ground with the tusks from side to side. Loops."""
    a = 2 * math.pi * t
    pose = {
        'spine': (Rx(GRAZE['pitch'] + 0.008 * math.sin(2 * a)),
                  Vector((0.012 * math.sin(a), GRAZE['fwd'], GRAZE['drop'] + 0.008 * math.sin(2 * a)))),
        'chest': (Rx(0.04) @ Rz(0.05 * math.sin(a)), None),
        'neck': (Rz(0.20 * math.sin(a)) @ Rx(GRAZE['neck'] + 0.03 * math.cos(2 * a)), None),
        'head': (Rz(0.20 * math.sin(a - 0.5)) @ Ry(-0.10 * math.sin(a - 0.3)) @ Rx(GRAZE['head'] - 0.04 * math.cos(2 * a)), None),
        'tail': (Rz(0.18 * math.sin(2 * a)) @ Rx(-0.08), None),
    }
    wool(pose, a, 0.012, 0.016, beat=1)
    return legs(rig, pose, planted(), 'Graze')


def animate(arm):
    rig = kit.Rig(arm)
    arm.animation_data_create()
    actions = {}
    for name, n, fn in (('Idle', 96, lambda t: idle_pose(rig, t)), ('Graze', 72, lambda t: graze_pose(rig, t)),
                        ('Flee', FLEE['frames'], lambda t: walk_pose(rig, t, FLEE, TRIPOD)),
                        ('Walk', WALK['frames'], lambda t: walk_pose(rig, t))):
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        arm.animation_data.action = act
        rig._lastq = {}
        for fr in range(n + 1):
            rig.key(fn(fr / n), fr + 1)
        act['speed'] = {'Walk': WALK['speed'], 'Flee': FLEE['speed']}.get(name, 0.0)
        actions[name] = (act, n)
    return rig, actions


def check_walk(arm, rig):
    scene = bpy.context.scene
    n = WALK['frames']
    worst_slide = worst_sink = 0.0
    for fr in range(n):
        scene.frame_set(fr + 1)
        ev = arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
        for p, s, name in leg_names():
            M = ev.pose.bones['foot.' + name].matrix @ rig.rest['foot.' + name].inverted()
            x, y = s * FOOT_X[p], PAIRS[p] + BIAS[p]
            toe = M @ Vector((x, y - TOE, 0))
            heel = M @ Vector((x, y + HEEL, 0))
            worst_sink = max(worst_sink, -toe.z, -heel.z)
            _, _, contact = foot_state(fr / n + PHASE[name])
            if contact:
                worst_slide = max(worst_slide, abs((y - toe.y) - contact[1]), abs(toe.z))
    return worst_slide * 100, worst_sink * 100


POSE_SHOTS = [('Flee', 0.3), ('Graze', 0.25)]
