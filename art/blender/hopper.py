# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Six-legged jungle herd animal: a small teardrop body, big folded jumping legs at the back, two neat
pairs of small legs in front, swept-back ear antennae and a long tail ending in a glowing leaf paddle.
Rig, Idle, Walk, Flee and Graze. It moves by hopping, so the gaits are built from a ballistic body
path and feet that are pinned to the ground only while they stand on it."""
import math

import bpy
from mathutils import Matrix, Vector

import kit
from kit import Rx, Ry, Rz, T

# ---------------------------------------------------------------- proportions
HIP_Y = {1: -0.24, 2: -0.12, 3: 0.15}          # leg pair -> hip Y (1 = front, 3 = the jumping legs)
HIP_X = {1: 0.07, 2: 0.10, 3: 0.17}
HIP_Z = {1: 0.25, 2: 0.23, 3: 0.34}
FOOT_X = {1: 0.12, 2: 0.15, 3: 0.20}
FOOT_Y = {1: -0.27, 2: -0.13, 3: 0.24}         # ankle Y at rest
LEN = {1: (0.14, 0.15), 2: (0.14, 0.15), 3: (0.25, 0.27)}     # thigh, shin
ANKLE_Z, ANKLE_F = 0.045, 0.034                # ankle height: jumping foot, small foot
TOE, HEEL = 0.22, 0.04                         # the long jumping foot, from its ankle
POLE = {1: (1.0, 0.30, 0.40), 2: (1.0, 0.30, 0.40), 3: (0.30, -1.0, -0.35)}   # which way each knee points (x is per side)
PIVOT = Vector((0, 0.15, 0.34))                # the body turns about the jumping hips
REVIEW = dict(size=1.45, target_z=0.33)

CORAL, CORAL_DK, ORANGE, ROSE, ROSE_DK = '#F26B7A', '#DB5670', '#F7923A', '#B5365E', '#8E2A52'
CREAM, PALE, EYE, LEAF = '#EBDCC6', '#EAD6AE', '#1B1A30', '#7FE3D0'

BODY = [  # Y, centre Z, half width, half height.  Odd bands are the rose stripes.
    (-0.30, 0.345, 0.06, 0.07), (-0.24, 0.34, 0.11, 0.115), (-0.195, 0.335, 0.135, 0.14), (-0.085, 0.33, 0.165, 0.165),
    (-0.035, 0.33, 0.175, 0.172), (0.07, 0.335, 0.20, 0.185), (0.125, 0.335, 0.20, 0.185), (0.215, 0.33, 0.17, 0.16),
    (0.26, 0.325, 0.145, 0.135), (0.33, 0.31, 0.075, 0.075)]
SKULL = [  # head space: Y, centre Z, half width, half height
    (-0.24, -0.015, 0.032, 0.028), (-0.19, -0.01, 0.058, 0.05), (-0.12, 0.03, 0.10, 0.085), (-0.03, 0.05, 0.12, 0.105),
    (0.05, 0.045, 0.10, 0.095), (0.10, 0.03, 0.06, 0.06)]
HEAD_P = Vector((0, -0.28, 0.37))
HEAD_M = T(HEAD_P)
NOSE = HEAD_M @ Vector((0, -0.24, -0.015))
ANT_BASE = {1: Vector((0.055, 0.02, 0.115)), -1: Vector((-0.055, 0.02, 0.115))}      # head space
ANT_DIR = {1: Vector((0.26, 0.72, 0.62)).normalized(), -1: Vector((-0.26, 0.72, 0.62)).normalized()}
ANT_LEN = {1: 0.36, -1: 0.31}                  # the right one is shorter: the break in symmetry
TAIL = [(0.27, 0.33, 0.075), (0.39, 0.36, 0.054), (0.50, 0.41, 0.044), (0.59, 0.48, 0.037), (0.66, 0.555, 0.032)]
PAD_P = Vector((0, 0.635, 0.53))               # where the paddle leaves the tail
PAD_A = 0.72                                   # its upward angle
SPINE_M = Rx(-math.pi / 2)                     # loft axis -> +Y; side 5 is the top, side 1 the belly


def along_y(rings):
    return [(0, -z, y, rx, rz) for (y, z, rx, rz) in rings]


def body_band(i, k):
    if k == 1:
        return CREAM
    if k in (0, 2):
        return CREAM if i < 8 else CORAL
    if i % 2 == 1 and k in (4, 5, 6):
        return ROSE
    if k == 5:
        return ORANGE
    return CORAL if k in (4, 6) else CORAL_DK if i % 2 else CORAL


def skull_band(i, k):
    if k == 1 or (k in (0, 2) and i < 4):
        return CREAM
    if k == 5:
        return ROSE if i == 3 else ORANGE
    return CORAL


def tail_weights(co):
    y = co.y
    stops = [(0.30, 'body'), (0.40, 'tail1'), (0.51, 'tail2'), (0.60, 'tail3')]
    if y <= stops[0][0]:
        return {'body': 1}
    for (y0, b0), (y1, b1) in zip(stops, stops[1:]):
        if y <= y1:
            t = (y - y0) / (y1 - y0)
            return {b0: 1 - t, b1: t}
    return {'tail3': 1}


# ---------------------------------------------------------------- legs: 2 bones aimed with a pole

def _frame(u, n):
    e1 = u.normalized()
    e3 = e1.cross(n).normalized()
    return Matrix((e1, n, e3)).transposed().to_4x4()


CANON = _frame(Vector((0, 0, -1)), Vector((0, 1, 0)))       # a bone hanging straight down


def solve_leg(hip, ankle, pole, l1, l2):
    """Knee, reached ankle, thigh frame, shin frame, reachable."""
    d = ankle - hip
    d0 = d.length
    dd = min(max(d0, abs(l1 - l2) + 1e-4), l1 + l2 - 1e-4)
    along = d / d0
    a = math.acos(max(-1, min(1, (l1 * l1 + dd * dd - l2 * l2) / (2 * l1 * dd))))
    perp = pole - along * pole.dot(along)
    perp.normalize()
    knee = hip + along * (l1 * math.cos(a)) + perp * (l1 * math.sin(a))
    ank = hip + along * dd
    n = along.cross(perp).normalized()
    return knee, ank, _frame(knee - hip, n), _frame(ank - knee, n), abs(l1 - l2) <= d0 <= l1 + l2


def leg_names():
    for p in (1, 2, 3):
        for s, S_ in ((1, 'L'), (-1, 'R')):
            yield p, s, S_ + str(p)


def pole_of(p, s):
    x, y, z = POLE[p]
    return Vector((s * x, y, z))


def hip_of(p, s):
    return Vector((s * HIP_X[p], HIP_Y[p], HIP_Z[p]))


def ankle_of(p, s):
    return Vector((s * FOOT_X[p], FOOT_Y[p], ANKLE_Z if p == 3 else ANKLE_F))


def rest_leg(p, s):
    knee, ank, Ft, Fs, _ = solve_leg(hip_of(p, s), ankle_of(p, s), pole_of(p, s), *LEN[p])
    return hip_of(p, s), knee, ank, Ft, Fs


REST = {n: rest_leg(p, s) for p, s, n in leg_names()}


def build(collection):
    b = kit.Builder('Hopper', seed=23)

    # ------------------------------------------------ body: one teardrop, fat at the haunches
    with b.at(bone='body'):
        b.loft(along_y(BODY), CORAL, band=body_band, m=SPINE_M)
        # three low ridge plates along the back, on the stripes
        for y, w, h in ((-0.06, 0.075, 0.05), (0.10, 0.085, 0.06), (0.24, 0.06, 0.045)):
            z = 0.33 + 0.172 * 0.924 * (1.0 if y < 0.2 else 0.80) - 0.03
            b.hull([(sx * w, y + sy * 0.035, z) for sx in (-1, 1) for sy in (-1, 1)]
                   + [(0, y + 0.03, z + h + 0.03), (0, y - 0.03, z + h * 0.6 + 0.03)], ROSE_DK)

    # ------------------------------------------------ head: round skull, short snout, big eyes
    with b.at(HEAD_M, bone='head'):
        b.loft(along_y(SKULL), CORAL, band=skull_band, m=SPINE_M)
        b.box((0, -0.243, -0.004), (0.04, 0.03, 0.032), ROSE_DK, bevel=0.008)                 # nose
        for s in (-1, 1):
            b.ball((s * 0.083, -0.095, 0.058), 0.047, EYE, sides=6, rings=3, mat='gloss', squash=(0.85, 1, 1))
            b.hull([(s * 0.07, -0.15, 0.085), (s * 0.115, -0.11, 0.105), (s * 0.118, -0.04, 0.115), (s * 0.07, -0.03, 0.135),
                    (s * 0.06, -0.12, 0.06), (s * 0.10, -0.05, 0.07)], ROSE)                    # brow over the eye
    for s, S_ in ((1, 'L'), (-1, 'R')):
        rot = ANT_DIR[s].to_track_quat('Z', 'Y').to_matrix().to_4x4()
        ln = ANT_LEN[s]
        with b.at(HEAD_M @ T(ANT_BASE[s]) @ rot, bone='ant.' + S_):
            b.loft([(0, 0, -0.03, 0.026, 0.02), (0, 0, ln * 0.42, 0.04, 0.02), (0, 0, ln * 0.84, 0.028, 0.016), (0, 0, ln, 0, 0)],
                   CORAL, sides=4, phase=0, band=lambda i, k: ROSE if i == 2 else ORANGE if k == 1 else None)

    # ------------------------------------------------ tail and its leaf paddle
    tail = b.loft(along_y([(y, z, r, r) for y, z, r in TAIL]), CORAL, sides=6, m=SPINE_M,
                  band=lambda i, k: ROSE if i % 2 == 1 else CREAM if k in (1,) else CORAL)
    b.weight(tail, tail_weights)
    with b.at(T(PAD_P) @ Rx(PAD_A), bone='tail3'):
        b.hull([(sx * 0.03, -0.01, sz * 0.022) for sx in (-1, 1) for sz in (-1, 1)]
               + [(sx * 0.095, 0.10, sz * 0.014) for sx in (-1, 1) for sz in (-1, 1)]
               + [(sx * 0.088, 0.13, sz * 0.012) for sx in (-1, 1) for sz in (-1, 1)], ROSE)
        b.hull([(sx * 0.07, 0.09, sz * 0.010) for sx in (-1, 1) for sz in (-1, 1)]
               + [(sx * 0.092, 0.135, sz * 0.013) for sx in (-1, 1) for sz in (-1, 1)]
               + [(sx * 0.06, 0.20, sz * 0.009) for sx in (-1, 1) for sz in (-1, 1)] + [(0, 0.265, 0)],
               LEAF, mat='glow_leaf')

    # ------------------------------------------------ legs
    for p, s, n in leg_names():
        hip, knee, ank, Ft, Fs = REST[n]
        l1, l2 = LEN[p]
        if p == 3:        # the jumping leg: thick haunch, long shin, long flat foot
            with b.at(T(hip) @ Ft @ CANON.inverted(), bone='thigh.' + n):
                b.loft([(0, 0, -l1 + 0.01, 0.056, 0.05), (0, 0, -0.13, 0.092, 0.066), (0, 0, 0.01, 0.105, 0.075),
                        (0, 0, 0.085, 0.06, 0.05)], CORAL, sides=6,
                       band=lambda i, k: ROSE if i == 1 and k in (0, 5) else ORANGE if i == 2 else None)
            with b.at(T(knee) @ Fs @ CANON.inverted(), bone='shin.' + n):
                b.ball((0, 0, 0), 0.062, CORAL_DK, sides=6, rings=3)
                b.loft([(0, 0, -l2 + 0.01, 0.034, 0.034), (0, 0, -0.14, 0.04, 0.04), (0, 0, -0.01, 0.054, 0.05)], CORAL_DK, sides=6,
                       band=lambda i, k: CREAM if i == 0 else None)
            with b.at(T(ank), bone='foot.' + n):
                b.ball((0, 0, 0), 0.044, PALE, sides=6, rings=3)
                b.hull([(sx * 0.032, HEEL, z) for sx in (-1, 1) for z in (-ANKLE_Z, 0.015)]
                       + [(sx * 0.05, -0.10, z) for sx in (-1, 1) for z in (-ANKLE_Z, 0.0)]
                       + [(sx * 0.058, -0.19, z) for sx in (-1, 1) for z in (-ANKLE_Z, -0.018)]
                       + [(0, -TOE, -ANKLE_Z), (0, -TOE + 0.01, -0.028)], PALE)
        else:             # a small neat leg ending in a round pad
            with b.at(T(hip) @ Ft @ CANON.inverted(), bone='thigh.' + n):
                b.loft([(0, 0, -l1 + 0.01, 0.034, 0.034), (0, 0, 0.04, 0.05, 0.05)], CORAL_DK, sides=5)
            with b.at(T(knee) @ Fs @ CANON.inverted(), bone='shin.' + n):
                b.ball((0, 0, 0), 0.042, CORAL_DK, sides=5, rings=3)
                b.loft([(0, 0, -l2 + 0.005, 0.03, 0.03), (0, 0, -0.01, 0.036, 0.036)], CREAM, sides=5)
                b.ball((0, 0, -l2), 0.034, PALE, sides=5, rings=3)

    mesh = b.finish(collection, ao=0.65, fade=0.14)

    bones = [
        ('root', (0, 0, 0), (0, 0.25, 0), None),
        ('body', PIVOT, (0, -0.20, 0.335), 'root'),
        ('head', HEAD_P, NOSE, 'body'),
        ('tail1', (0, 0.30, 0.335), (0, 0.40, 0.365), 'body'),
        ('tail2', (0, 0.40, 0.365), (0, 0.51, 0.415), 'tail1'),
        ('tail3', (0, 0.51, 0.415), (0, 0.66, 0.555), 'tail2'),
    ]
    for s, S_ in ((1, 'L'), (-1, 'R')):
        base = HEAD_M @ ANT_BASE[s]
        bones.append(('ant.' + S_, base, base + ANT_DIR[s] * ANT_LEN[s], 'head'))
    for p, s, n in leg_names():
        hip, knee, ank, _, _ = REST[n]
        bones += [('thigh.' + n, hip, knee, 'body'), ('shin.' + n, knee, ank, 'thigh.' + n)]
        if p == 3:
            bones.append(('foot.' + n, ank, ank + Vector((0, -TOE, -ANKLE_Z + 0.01)), 'shin.' + n))
    arm = kit.make_armature('HopperRig', bones, collection)
    kit.skin(mesh, arm)
    return arm, mesh


# =============================================================== animation

FPS = 24
# A hop: the jumping feet stand for `duty` of the cycle, the body dips and pushes, then flies a parabola `rise`
# high. The dip is set so the body's speed is the same on both sides of take-off and landing.
#   legs[pair] = phase, duty, bias (stance centre, forward of the rest ankle), roll (toe-off angle),
#                keys (flight positions: fraction of flight, offset from the rest ankle, in body space)
WALK = dict(frames=12, speed=1.0, duty=0.40, rise=0.09, zt=0.0, p0=0.0, pa=0.09, pu=0.47, legs={
    1: dict(ph=0.07, duty=0.24, bias=0.0, keys=[(0.5, (0, -0.02, 0.05))]),
    2: dict(ph=0.04, duty=0.29, bias=0.0, keys=[(0.5, (0, -0.01, 0.05))]),
    3: dict(ph=0.0, duty=0.40, bias=0.0, roll=0.50, keys=[(0.32, (0, 0.11, 0.05)), (0.68, (0, -0.07, 0.06))],
            pitch=[(0, None), (0.3, -0.55), (0.7, -0.10), (1, 0)]),
})
FLEE = dict(frames=16, speed=4.5, duty=3 / 16, rise=0.406, zt=0.10, p0=-0.08, pa=0.24, pu=0.26, legs={
    3: dict(ph=0.0, duty=3 / 16, bias=0.04, roll=0.95, keys=[(0.22, (0.02, 0.37, 0.22)), (0.44, (0.02, 0.34, 0.27)),
                                                            (0.74, (0, -0.20, 0.12))],
            pitch=[(0, None), (0.22, -1.35), (0.44, -1.2), (0.74, -0.25), (1, 0)]),
})
for _g in (WALK, FLEE):
    _g['dip'] = _g['rise'] * _g['duty'] / (1 - _g['duty'])
TUCK = {1: Vector((0.0, 0.03, 0.105)), 2: Vector((0.0, 0.0, 0.085))}      # small legs folded under the chest, from rest


def curve(t, pts):
    """Smooth interpolation through (time, value) points."""
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * kit.smooth((t - t0) / (t1 - t0))
    return pts[-1][1]


def hermite(w, keys, m0, m1):
    """Cubic through (w, point) keys with given end tangents, so a foot leaves and meets the ground at speed."""
    tang = [m0]
    for i in range(1, len(keys) - 1):
        tang.append((keys[i + 1][1] - keys[i - 1][1]) / (keys[i + 1][0] - keys[i - 1][0]))
    tang.append(m1)
    for i in range(len(keys) - 1):
        (w0, p0), (w1, p1) = keys[i], keys[i + 1]
        if w <= w1 or i == len(keys) - 2:
            h = w1 - w0
            t = (w - w0) / h
            return ((2 * t ** 3 - 3 * t * t + 1) * p0 + (t ** 3 - 2 * t * t + t) * h * tang[i]
                    + (-2 * t ** 3 + 3 * t * t) * p1 + (t ** 3 - t * t) * h * tang[i + 1])


def hop_body(g, u):
    """Height offset and pitch (negative = nose up) of the body at cycle fraction u."""
    q, d = u % 1.0, g['duty']
    if q < d:
        s = q / d
        z = g['zt'] - 4 * g['dip'] * s * (1 - s)
    else:
        w = (q - d) / (1 - d)
        z = g['zt'] + g['rise'] * (1 - (2 * w - 1) ** 2)
    return z, g['p0'] - g['pa'] * math.cos(2 * math.pi * (q - g['pu']))


def body_m(D, loc):
    return T(PIVOT + Vector(loc)) @ D @ T(-PIVOT)


def hop_m(g, u):
    z, pitch = hop_body(g, u)
    return body_m(Rx(pitch), (0, 0, z))


def stance(g, p, s, sf):
    """A standing foot: ankle, foot pitch, and how far forward of the stance centre its ground contact is.
    sf may run a little outside 0..1; that is used to measure the foot's speed at take-off and landing."""
    c = g['legs'][p]
    S = g['speed'] * c['duty'] * g['frames'] / FPS
    fa = S / 2 * (1 - 2 * sf)
    x, cy = s * FOOT_X[p], FOOT_Y[p] - c['bias']
    if p != 3:
        return Vector((x, cy - fa, ANKLE_F)), 0.0, fa
    B, u0 = c['roll'], 0.45
    if sf > u0:                                         # roll up onto the toes
        a = -B * kit.smooth((sf - u0) / (1 - u0)) ** 1.3
        ax, az = -TOE, ANKLE_Z
        return Vector((x, cy - (fa + TOE + ax * math.cos(a) - az * math.sin(a)), ax * math.sin(a) + az * math.cos(a))), a, fa + TOE
    return Vector((x, cy - fa, ANKLE_Z)), 0.0, fa + TOE


def hop_foot(g, p, s, u):
    """Ankle, foot pitch and ground contact (None in the air) of one leg at cycle fraction u."""
    c = g['legs'][p]
    q = (u - c['ph']) % 1.0
    d = c['duty']
    if q < d:
        return stance(g, p, s, q / d)
    w = (q - d) / (1 - d)
    u_off, u_on = c['ph'] + d, c['ph'] + 1.0
    e = 0.004
    inv0, inv1 = hop_m(g, u_off).inverted(), hop_m(g, u_on).inverted()
    k0, k1 = inv0 @ stance(g, p, s, 1.0)[0], inv1 @ stance(g, p, s, 0.0)[0]
    m0 = (k0 - hop_m(g, u_off - e).inverted() @ stance(g, p, s, 1.0 - e / d)[0]) / (e / (1 - d))
    m1 = (hop_m(g, u_on + e).inverted() @ stance(g, p, s, e / d)[0] - k1) / (e / (1 - d))
    rest = ankle_of(p, s)
    keys = [(0.0, k0)] + [(kw, rest + Vector((s * o[0], o[1], o[2]))) for kw, o in c['keys']] + [(1.0, k1)]
    pos = hop_m(g, u) @ hermite(w, keys, m0 * 0.35, m1 * 0.5)
    pitch = 0.0
    if p == 3:
        pk = [(kw, -c['roll'] if v is None else v) for kw, v in c['pitch']]
        pitch = curve(w, pk)
    return pos, pitch, None


def legs(rig, pose, targets, label=''):
    """targets: name -> (ankle, foot pitch). Solves every leg onto its target."""
    world = rig.fk(pose)
    Db = rig.delta(world, 'body')
    for p, s, n in leg_names():
        ankle, pitch = targets[n]
        _, _, _, Ft0, Fs0 = REST[n]
        hip = world['thigh.' + n].translation
        pole = pole_of(p, s) if p == 3 else Db.to_3x3() @ pole_of(p, s)      # small legs keep their knees out from the body
        _, _, Ft, Fs, ok = solve_leg(hip, ankle, pole, *LEN[p])
        Wt, Ws = Ft @ Ft0.inverted(), Fs @ Fs0.inverted()
        pose['thigh.' + n] = (Db.inverted() @ Wt, None)
        pose['shin.' + n] = (Wt.inverted() @ Ws, None)
        if p == 3:
            pose['foot.' + n] = (Ws.inverted() @ kit.swing(pitch), None)
        if not ok:
            print('  leg %s out of reach in %s (%.3f m, hip %s ankle %s)' % (n, label, (ankle - hip).length, tuple(round(v, 2) for v in hip), tuple(round(v, 2) for v in ankle)))
    return pose


def tucked(M, p, s, extra=(0, 0, 0)):
    return M @ (ankle_of(p, s) + TUCK[p] + Vector(extra))


def hop_pose(rig, u, g, label):
    a = 2 * math.pi * u
    z, pitch = hop_body(g, u)
    flee = g is FLEE
    M = body_m(Rx(pitch), (0, 0, z))
    _, lag1 = hop_body(g, u - 0.10)
    _, lag2 = hop_body(g, u - 0.20)
    _, lag3 = hop_body(g, u - 0.30)
    k = 1.0 if flee else 0.6
    sw = 0.22 if flee else 0.10                                    # the tail whips against the body
    air = math.sin(math.pi * kit.smooth(((u % 1.0) - g['duty']) / (1 - g['duty']))) if (u % 1.0) > g['duty'] else 0.0
    pose = {
        'body': (Rx(pitch), Vector((0, 0, z))),
        'head': (Rx(-0.75 * pitch + (0.10 if flee else 0.04) + 0.05 * math.sin(a - 1.0)), None),
        'tail1': (Rx(-0.55 * k * (lag1 - g['p0']) + sw * math.sin(a - 1.9) - (0.10 if flee else 0.0)), None),
        'tail2': (Rx(-0.60 * k * (lag2 - g['p0']) + sw * math.sin(a - 2.6)), None),
        'tail3': (Rx(-0.60 * k * (lag3 - g['p0']) + sw * 1.2 * math.sin(a - 3.3)), None),
    }
    for s, S_ in ((1, 'L'), (-1, 'R')):                            # antennae stream back in the air, flick on landing
        pose['ant.' + S_] = (Rx((-0.50 if flee else -0.16) * air + 0.12 * math.sin(a * 2 + (0.4 if s > 0 else 1.1)) * (1 - air))
                             @ Rz(s * 0.05 * math.sin(a + 0.5)), None)
    targets = {}
    for p, s, n in leg_names():
        if p in g['legs']:
            pos, fp, _ = hop_foot(g, p, s, u)
            targets[n] = (pos, fp)
        else:                                                      # small legs held under the chest, paddling a little
            targets[n] = (tucked(M, p, s, (0, 0.02 * math.sin(a + p), 0.018 * math.sin(a + 1.5 + p))), 0.0)
    return legs(rig, pose, targets, label)


def planted(p, s):
    return ankle_of(p, s)


def flick(t, at, width=0.02):
    """A quick twitch and its smaller rebound."""
    return math.exp(-((t - at) / width) ** 2) - 0.5 * math.exp(-((t - at - width * 2.2) / (width * 1.5)) ** 2)


SIT = -0.46


def idle_pose(rig, t):
    """Sits back on its haunches, small legs tucked up, looking around in quick snaps."""
    a = 2 * math.pi * t
    br = math.sin(2 * a)
    Db = Rx(SIT + 0.015 * br)
    loc = Vector((0, 0.01, -0.045 + 0.006 * br))
    M = body_m(Db, loc)
    yaw = curve(t, [(0, 0), (0.08, 0), (0.115, 0.62), (0.34, 0.62), (0.375, -0.55), (0.56, -0.55), (0.59, -0.20),
                    (0.74, -0.20), (0.775, 0.30), (0.90, 0.30), (0.94, 0), (1, 0)])
    nod = curve(t, [(0, 0), (0.08, 0), (0.115, -0.10), (0.34, -0.06), (0.375, 0.05), (0.56, 0.02), (0.59, -0.12),
                    (0.74, -0.10), (0.775, 0.0), (0.94, 0), (1, 0)])
    tilt = curve(t, [(0, 0), (0.56, 0), (0.59, 0.16), (0.74, 0.16), (0.775, 0), (1, 0)])
    aL = flick(t, 0.20) + 0.8 * flick(t, 0.47) + flick(t, 0.83, 0.016)
    aR = 0.9 * flick(t, 0.235) + flick(t, 0.66) + 0.7 * flick(t, 0.85, 0.016)
    pose = {
        'body': (Db, loc),
        'head': (Db.inverted() @ Rz(yaw) @ Ry(tilt) @ Rx(0.02 + nod), None),
        'ant.L': (Rx(0.30 + 0.34 * aL) @ Rz(0.10 * aL), None),
        'ant.R': (Rx(0.30 + 0.34 * aR) @ Rz(-0.10 * aR), None),
        'tail1': (Rx(0.36 + 0.02 * br) @ Rz(0.05 * math.sin(a)), None),
        'tail2': (Rx(0.10) @ Rz(0.08 * math.sin(a - 0.7)), None),
        'tail3': (Rx(0.02 + 0.03 * math.sin(2 * a - 1.0)) @ Rz(0.12 * math.sin(a - 1.4)), None),
    }
    targets = {}
    for p, s, n in leg_names():
        if p == 3:
            targets[n] = (planted(p, s), 0.0)
        else:
            paw = 0.012 * math.sin(2 * a + p + (0.6 if s > 0 else 0.0))
            targets[n] = (tucked(M, p, s, (0, -0.01, -0.015 + paw)), 0.0)
    return legs(rig, pose, targets, 'Idle')


def graze_pose(rig, t):
    """Front down, nibbling at the ground, tail held up."""
    a = 2 * math.pi * t
    nib = math.sin(4 * a)                                   # four nibbles a loop
    Db = Rx(0.30 + 0.012 * math.sin(a))
    loc = Vector((0, -0.01, -0.02 + 0.004 * math.sin(a)))
    pose = {
        'body': (Db, loc),
        'head': (Rz(0.10 * math.sin(a)) @ Rx(0.44 + 0.07 * nib), None),
        'ant.L': (Rx(-0.10 + 0.06 * math.sin(4 * a - 0.8) + 0.25 * flick(t, 0.30)), None),
        'ant.R': (Rx(-0.10 + 0.06 * math.sin(4 * a - 1.4) + 0.25 * flick(t, 0.72)), None),
        'tail1': (Rx(0.10 + 0.03 * math.sin(a)), None),
        'tail2': (Rx(0.22 + 0.04 * math.sin(a - 0.6)) @ Rz(0.06 * math.sin(a)), None),
        'tail3': (Rx(0.26 + 0.06 * math.sin(a - 1.2)) @ Rz(0.10 * math.sin(a - 0.6)), None),
    }
    targets = {}
    for p, s, n in leg_names():
        tg = planted(p, s)
        if p != 3:
            tg.y -= 0.03                                    # small feet set a little forward under the lowered chest
            tg.x += s * 0.02
        targets[n] = (tg, 0.0)
    return legs(rig, pose, targets, 'Graze')


def animate(arm):
    rig = kit.Rig(arm)
    arm.animation_data_create()
    actions = {}
    for name, n, fn in (('Idle', 72, lambda t: idle_pose(rig, t)),
                        ('Flee', FLEE['frames'], lambda t: hop_pose(rig, t, FLEE, 'Flee')),
                        ('Graze', 48, lambda t: graze_pose(rig, t)),
                        ('Walk', WALK['frames'], lambda t: hop_pose(rig, t, WALK, 'Walk'))):
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        arm.animation_data.action = act
        rig._lastq = {}
        for fr in range(n + 1):
            rig.key(fn(fr / n), fr + 1)
        act['speed'] = {'Walk': WALK['speed'], 'Flee': FLEE['speed']}.get(name, 0.0)
        actions[name] = (act, n)
    return rig, actions


def check_gait(arm, rig, g, action):
    """Worst slide of a standing foot and worst ground penetration, in cm, plus how many frames each jumping
    foot stands. A foot counts as standing on exactly the frames whose cycle fraction lies inside that leg's
    stance window (phase .. phase + duty); in the air nothing is pinned, so only ground penetration is measured."""
    scene = bpy.context.scene
    prev = arm.animation_data.action
    arm.animation_data.action = action
    n = g['frames']
    worst_slide = worst_sink = 0.0
    standing = 0
    for fr in range(n):
        scene.frame_set(fr + 1)
        ev = arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
        for p, s, name in leg_names():
            bone = ('foot.' if p == 3 else 'shin.') + name
            M = ev.pose.bones[bone].matrix @ rig.rest[bone].inverted()
            x, y = s * FOOT_X[p], FOOT_Y[p]
            if p == 3:
                pt = M @ Vector((x, y - TOE, 0))
                heel = M @ Vector((x, y + HEEL, 0))
                worst_sink = max(worst_sink, -pt.z, -heel.z)
                floor = 0.0
            else:
                pt = M @ Vector((x, y, ANKLE_F))
                worst_sink = max(worst_sink, ANKLE_F - pt.z)
                floor = ANKLE_F
            c = g['legs'].get(p)
            if c and ((fr / n - c['ph']) % 1.0) < c['duty']:
                _, _, contact = hop_foot(g, p, s, fr / n)
                cy = FOOT_Y[p] - c['bias']
                worst_slide = max(worst_slide, abs((cy - pt.y) - contact), abs(pt.z - floor), abs(pt.x - x))
                standing += p == 3 and s == 1
    arm.animation_data.action = prev
    return worst_slide * 100, worst_sink * 100, standing


def check_walk(arm, rig):
    slide, sink, _ = check_gait(arm, rig, WALK, bpy.data.actions['Walk'])
    return slide, sink


POSE_SHOTS = [('Flee', 0.5), ('Graze', 0.3), ('Walk', 0.7)]      # review.py names shots by clip
