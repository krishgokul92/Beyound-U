# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Six-legged night predator: low, lean, arched legs, dorsal spines, whip tail with a blade.
Rig, Idle, Walk, Run, Attack and Death."""
import math

import bpy
from mathutils import Matrix, Vector

import kit
from kit import Rx, Ry, Rz, T

PAIRS = {1: -0.36, 2: 0.0, 3: 0.36}           # leg pair -> hip Y (1 = front)
HIP_X = {1: 0.13, 2: 0.09, 3: 0.11}
FOOT_X = {1: 0.52, 2: 0.62, 3: 0.52}          # wide stance: feet well outside the hips
BIAS = {1: -0.22, 2: 0.0, 3: 0.24}            # foot Y relative to its hip
POLE_Y = {1: 0.10, 2: 0.0, 3: -0.10}          # which way each knee leans
HIP_Z, ANKLE_Z = 0.56, 0.07
L1, L2 = 0.36, 0.66
TOE, HEEL = 0.14, 0.10
PARENT = {1: 'chest', 2: 'spine', 3: 'hips'}
REVIEW = dict(size=2.9, target_z=0.45)

BODY = [  # Y, centre Z, half width, half height
    (-0.58, 0.60, 0.10, 0.11), (-0.36, 0.61, 0.20, 0.21), (-0.16, 0.62, 0.21, 0.20), (0.0, 0.63, 0.16, 0.15),
    (0.18, 0.62, 0.15, 0.14), (0.36, 0.60, 0.17, 0.16), (0.50, 0.58, 0.11, 0.11)]
SKULL = [  # head space: Y, centre Z, half width, half height
    (-0.52, -0.03, 0.035, 0.03), (-0.38, -0.02, 0.06, 0.045), (-0.16, 0.01, 0.10, 0.07), (0.0, 0.03, 0.125, 0.095),
    (0.10, 0.03, 0.10, 0.09)]
NECK_P = Vector((0, -0.52, 0.60))
HEAD_P = Vector((0, -0.76, 0.57))
HEAD_M = T(HEAD_P) @ Rx(0.06)
JAW_P = Vector((0, 0.0, -0.045))              # jaw hinge, head space
JAW_REST = 0.15                               # the mouth hangs a little open at rest
NOSE = HEAD_M @ Vector((0, -0.52, -0.03))
TAIL = [(0.42, 0.585, 0.105), (0.58, 0.60, 0.075), (0.76, 0.625, 0.058), (0.94, 0.655, 0.046), (1.08, 0.68, 0.038)]
SPINE_M = Rx(-math.pi / 2)                    # loft axis -> +Y; side 5 is the top, side 1 the belly


def along_y(rings):
    return [(0, -z, y, rx, rz) for (y, z, rx, rz) in rings]


def ring_at(rings, y):
    """Interpolated (centre Z, half width, half height) of a ring list at Y."""
    for (y0, z0, w0, h0), (y1, z1, w1, h1) in zip(rings, rings[1:]):
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0)
            return z0 + (z1 - z0) * t, w0 + (w1 - w0) * t, h0 + (h1 - h0) * t
    r = rings[0] if y < rings[0][0] else rings[-1]
    return r[1], r[2], r[3]


def top_z(y):
    z, _, h = ring_at(BODY, y)
    return z + h * 0.924


def body_band(i, k):
    if k == 5:
        return 'night'
    if k in (4, 6):
        return 'night_lt' if i % 2 == 0 else 'night'
    if k == 1:
        return 'hide_dk'
    return 'plate' if k in (3, 7) else 'plate_lt'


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


def body_bone(y):
    return max(body_weights(Vector((0, y, 0))).items(), key=lambda kv: kv[1])[0]


def tail_weights(co):
    y = co.y
    stops = [(TAIL[0][0], 'hips')] + [(TAIL[i][0], 'tail%d' % i) for i in range(1, 5)]
    if y <= stops[0][0]:
        return {'hips': 1}
    for (y0, b0), (y1, b1) in zip(stops, stops[1:]):
        if y <= y1:
            t = (y - y0) / (y1 - y0)
            return {b0: 1 - t, b1: t}
    return {'tail4': 1}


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
    pole = Vector((s * 1.0, POLE_Y[p], 0.75))
    knee, ank, Ft, Fs, _ = solve_leg(hip, ankle, pole)
    return hip, knee, ank, Ft, Fs, pole


REST = {n: rest_leg(p, s) for p, s, n in leg_names()}


def cone(b, base, direction, r, length, color, sides=5, **kw):
    rot = Vector(direction).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return b.loft([(0, 0, 0, r, r), (0, 0, length, 0, 0)], color, sides=sides, m=T(base) @ rot, **kw)


def build(collection):
    b = kit.Builder('Stalker', seed=11)

    # ------------------------------------------------ body
    body = b.loft(along_y(BODY), 'plate', band=body_band, m=SPINE_M)
    b.weight(body, body_weights)
    # dorsal spines, swept back; the fourth is broken short
    for y, h in ((-0.46, 0.15), (-0.31, 0.29), (-0.15, 0.34), (0.02, 0.13), (0.17, 0.24), (0.32, 0.17), (0.44, 0.10)):
        z = top_z(y) - 0.07
        ln = 0.13
        pts = [(sx * 0.045, y + sy * ln / 2, z) for sx in (-1, 1) for sy in (-1, 1)]
        pts += [(0, y + 0.05 + h * 0.45, z + h + 0.07), (0, y - 0.01, z + h * 0.62 + 0.07)]
        b.hull(pts, lambda f, zz=z + h * 0.6: 'blood' if f.calc_center_median().z > zz else 'night', bone=body_bone(y))
    for s in (-1, 1):
        # shoulder shields over each hip
        for p, sz in ((1, 0.30), (2, 0.24), (3, 0.28)):
            y = PAIRS[p]
            outline = [(-0.9, 0.5), (-0.3, 1.0), (0.5, 0.95), (1.0, 0.35), (0.55, -0.75), (-0.1, -1.0), (-0.75, -0.5)]
            x0 = HIP_X[p] + 0.085
            zc = HIP_Z + 0.07
            pts = [(s * (x0 + 0.02 - 0.05 * (dz < 0)), y + dy * sz * 0.5, zc + dz * sz * 0.5) for dy, dz in outline]
            pts += [(s * (x0 - 0.11), y + dy * sz * 0.42, zc + dz * sz * 0.42) for dy, dz in outline]
            pts += [(s * (x0 + 0.055), y - 0.01, zc + 0.03)]
            b.hull(pts, lambda f: 'night_lt' if abs(f.normal.x) > 0.6 and f.normal.z > -0.1 else 'night', bone=PARENT[p])
        # glowing slits along the flank
        for y in (-0.275, -0.205, -0.135, 0.15, 0.225):
            zc, hw, hh = ring_at(BODY, y)
            b.box((s * (hw * 0.924 - 0.004), y, zc + 0.01), (0.05, 0.034, min(0.13, hh * 0.72)), 'blood', mat='glow_red',
                  rot=Rx(0.45), bone=body_bone(y))

    # ------------------------------------------------ neck and head
    with b.at(bone='neck'):
        b.loft(along_y([(-0.80, 0.575, 0.09, 0.09), (-0.66, 0.585, 0.10, 0.105), (-0.50, 0.60, 0.12, 0.13)]),
               'plate', band=body_band, m=SPINE_M)
        b.hull([(sx * 0.04, -0.64 + sy * 0.06, 0.65) for sx in (-1, 1) for sy in (-1, 1)] + [(0, -0.56, 0.80), (0, -0.62, 0.74)],
               lambda f: 'blood' if f.calc_center_median().z > 0.73 else 'night')
    with b.at(HEAD_M, bone='head'):
        b.loft(along_y(SKULL), 'plate', m=SPINE_M,
               band=lambda i, k: 'night' if k == 5 else 'night_lt' if k in (4, 6) else 'mouth' if k == 1 else 'plate')
        # brow plate
        b.hull([(-0.07, -0.26, 0.075), (0.07, -0.26, 0.075), (-0.135, 0.02, 0.105), (0.135, 0.02, 0.105),
                (-0.10, 0.0, 0.04), (0.10, 0.0, 0.04), (0, 0.12, 0.175), (0, -0.16, 0.115), (-0.06, -0.2, 0.03), (0.06, -0.2, 0.03)],
               lambda f: 'night_lt' if f.normal.z > 0.5 else 'night')
        for s in (-1, 1):
            cone(b, (s * 0.07, 0.0, 0.06), (s * 0.42, 0.80, 0.42), 0.042, 0.27, 'horn',
                 band=lambda i, k: None)                                                     # swept-back horn
            cone(b, (s * 0.075, -0.13, -0.02), (s * 0.30, -0.80, -0.52), 0.034, 0.22, 'horn')  # mandible
            for y, ln in ((-0.47, 0.055), (-0.40, 0.035), (-0.33, 0.045), (-0.26, 0.035), (-0.19, 0.04)):   # upper teeth
                zc, hw, hh = ring_at(SKULL, y)
                x, zb = s * hw * 0.55, zc - hh * 0.2
                b.hull([(x + dx, y + dy, zb) for dx in (-0.016, 0.016) for dy in (-0.02, 0.02)] + [(x, y - 0.005, zc - hh - ln)],
                       'horn')
            for y, sz, dz in ((-0.09, (0.05, 0.095, 0.05), 0.032), (-0.215, (0.05, 0.06, 0.036), 0.024)):   # eyes
                zc, hw, hh = ring_at(SKULL, y)
                b.box((s * (hw * 0.924 - 0.006), y, zc + dz), sz, 'blood', mat='glow_red', rot=Rz(-s * 0.15))
        with b.at(T(JAW_P) @ Rx(JAW_REST) @ T(-JAW_P), bone='jaw'):
            b.hull([(sx * 0.065, 0.04, z) for sx in (-1, 1) for z in (-0.01, -0.10)]
                   + [(sx * 0.06, -0.15, z) for sx in (-1, 1) for z in (-0.052, -0.118)]
                   + [(sx * 0.026, -0.46, z) for sx in (-1, 1) for z in (-0.05, -0.088)],
                   lambda f: 'blood_dk' if f.normal.z > 0.5 else 'plate')
            for s in (-1, 1):
                for y, x in ((-0.40, 0.014), (-0.30, 0.026)):
                    b.hull([(s * x + dx, y + dy, -0.075) for dx in (-0.013, 0.013) for dy in (-0.018, 0.018)]
                           + [(s * x, y, -0.005)], 'horn')

    # ------------------------------------------------ whip tail with a blade
    tail = b.loft(along_y([(y, z, r, r) for y, z, r in TAIL]), 'plate', band=body_band, m=SPINE_M)
    b.weight(tail, tail_weights)
    with b.at(bone='tail4'):
        b.hull([(sx * 0.03, 1.00, z) for sx in (-1, 1) for z in (0.645, 0.705)]
               + [(sx * 0.034, 1.10, z) for sx in (-1, 1) for z in (0.635, 0.775)]
               + [(0, 1.32, 0.80), (0, 1.16, 0.80), (0, 1.14, 0.625)],
               lambda f: 'horn' if f.calc_center_median().y > 1.13 else 'blood_dk')            # blade
        b.hull([(sx * 0.026, y, z) for sx in (-1, 1) for y, z in ((1.03, 0.69), (1.10, 0.74), (1.10, 0.66))]
               + [(0, 0.97, 0.86)], 'horn')                                                     # back barb

    # ------------------------------------------------ six arched legs
    for p, s, n in leg_names():
        hip, knee, ank, Ft, Fs, _ = REST[n]
        with b.at(T(hip) @ Ft @ CANON.inverted(), bone='thigh.' + n):
            b.loft([(0, 0, -L1 + 0.02, 0.06, 0.065), (0, 0, -0.16, 0.08, 0.09), (0, 0, 0.07, 0.075, 0.085)], 'plate', sides=6,
                   band=lambda i, k: 'night' if i == 1 else None)
        with b.at(T(knee) @ Fs @ CANON.inverted(), bone='shin.' + n):
            b.ball((0, 0, 0), 0.088, 'night', sides=6, rings=3)
            b.loft([(0, 0, -L2 + 0.02, 0.036, 0.04), (0, 0, -0.32, 0.05, 0.056), (0, 0, -0.02, 0.062, 0.07)], 'night', sides=6,
                   band=lambda i, k: 'plate' if i == 0 else None)
            b.hull([(dx, dy, -0.04) for dx in (-0.035, 0.035) for dy in (-0.035, 0.035)] + [(0, 0, 0.20)], 'night_lt')  # knee spur
        with b.at(T(ank), bone='foot.' + n):
            b.ball((0, 0, 0), 0.056, 'plate', sides=6, rings=3)
            b.loft([(0, -0.02, -ANKLE_Z, 0.075, 0.085), (0, -0.01, -0.02, 0.06, 0.066), (0, 0, 0.04, 0.044, 0.05)], 'hoof', sides=6)
            for dx in (-0.04, 0.04):
                b.hull([(dx + ex, -0.05, z) for ex in (-0.026, 0.026) for z in (-ANKLE_Z, -ANKLE_Z + 0.06)]
                       + [(dx * 1.5, -TOE - 0.01, -ANKLE_Z)], 'horn')
            b.hull([(ex, 0.04, z) for ex in (-0.024, 0.024) for z in (-ANKLE_Z, -ANKLE_Z + 0.05)] + [(0, HEEL + 0.01, -ANKLE_Z)],
                   'horn')

    mesh = b.finish(collection, ao=0.7, fade=0.22)

    jaw_w = HEAD_M @ JAW_P
    bones = [
        ('root', (0, 0, 0), (0, 0.3, 0), None),
        ('spine', (0, 0.12, 0.60), (0, -0.12, 0.60), 'root'),
        ('chest', (0, -0.12, 0.60), (0, -0.52, 0.60), 'spine'),
        ('hips', (0, 0.12, 0.60), (0, 0.42, 0.585), 'spine'),
        ('neck', NECK_P, HEAD_P, 'chest'),
        ('head', HEAD_P, NOSE, 'neck'),
        ('jaw', jaw_w, HEAD_M @ Vector((0, -0.46, -0.07)), 'head'),
    ]
    prev = 'hips'
    for i in range(1, 5):
        y0, z0, _ = TAIL[i - 1]
        y1, z1 = (TAIL[i][0], TAIL[i][1]) if i < 4 else (1.32, 0.72)
        bones.append(('tail%d' % i, (0, y0, z0), (0, y1, z1), prev))
        prev = 'tail%d' % i
    for p, s, n in leg_names():
        hip, knee, ank, _, _, _ = REST[n]
        bones += [('thigh.' + n, hip, knee, PARENT[p]), ('shin.' + n, knee, ank, 'thigh.' + n),
                  ('foot.' + n, ank, ank + Vector((0, -TOE, -ANKLE_Z + 0.01)), 'shin.' + n)]
    arm = kit.make_armature('StalkerRig', bones, collection)
    kit.skin(mesh, arm)
    return arm, mesh


# =============================================================== animation

FPS = 24
WALK = dict(frames=20, stride=0.60, duty=0.60, drop=0.04, lift=0.10, push=math.radians(26))
WALK['speed'] = WALK['stride'] / (WALK['duty'] * WALK['frames'] / FPS)
PHASE = {'L3': 0.0, 'L2': 0.30, 'L1': 0.60, 'R3': 0.5, 'R2': 0.80, 'R1': 0.10}    # wave runs back to front
RUN = dict(frames=9, stride=0.75, duty=0.40, drop=0.09, lift=0.17, push=math.radians(36), amp=2.2)
RUN['speed'] = RUN['stride'] / (RUN['duty'] * RUN['frames'] / FPS)
TRIPOD = {'L1': 0.0, 'R2': 0.04, 'L3': 0.08, 'R1': 0.5, 'L2': 0.54, 'R3': 0.58}   # three legs at a time


def foot_state(phase, w=WALK):
    S, duty, B = w['stride'], w['duty'], w['push']

    def stance(u):
        fa = S / 2 * (1 - 2 * u)
        if u > 0.72:                                   # roll over the claws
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
    return (f0 + (f1 - f0) * e, z0 + (z1 - z0) * e + w['lift'] * math.sin(math.pi * v) ** 1.4), \
        p0 + (p1 - p0) * kit.smooth(v ** 0.7) + 0.12 * math.sin(math.pi * v), None


def stance_target(p, s):
    return Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p], ANKLE_Z))


def legs(rig, pose, targets, label=''):
    """targets: name -> (ankle, foot pitch, pole or None). Solves every leg onto its target."""
    world = rig.fk(pose)
    for p, s, n in leg_names():
        ankle, pitch, pole = targets[n]
        _, _, _, Ft0, Fs0, pole0 = REST[n]
        hip = world['thigh.' + n].translation
        _, _, Ft, Fs, ok = solve_leg(hip, ankle, pole or pole0)
        Wt, Ws, Wf = Ft @ Ft0.inverted(), Fs @ Fs0.inverted(), kit.swing(pitch)
        pose['thigh.' + n] = (rig.delta(world, PARENT[p]).inverted() @ Wt, None)
        pose['shin.' + n] = (Wt.inverted() @ Ws, None)
        pose['foot.' + n] = (Ws.inverted() @ Wf, None)
        if not ok:
            print('  leg %s overstretched in %s' % (n, label))
    return pose


def gait_targets(t, w, phase):
    out = {}
    for p, s, n in leg_names():
        (f, z), pitch, _ = foot_state(t + phase[n], w)
        out[n] = (Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p] - f, z)), pitch, None)
    return out


def planted():
    return {n: (stance_target(p, s), 0.0, None) for p, s, n in leg_names()}


def walk_pose(rig, t, w=WALK, phase=None):
    a = 2 * math.pi * t
    k = w.get('amp', 1.0)
    run = k > 1.5
    pose = {
        'spine': (Ry(0.03 * math.sin(a)) @ Rx(0.02 * k * math.sin(2 * a + 0.3)),
                  Vector((0.02 * math.sin(a), 0, -w['drop'] + 0.012 * k * math.cos(2 * a + 0.6)))),
        'chest': (Rz(0.09 * math.sin(a + 0.4)) @ Ry(-0.03 * math.sin(a)), None),
        'hips': (Rz(-0.09 * math.sin(a + 0.4)) @ Ry(0.03 * math.sin(a)), None),
        'neck': (Rz(-0.07 * math.sin(a + 0.4)) @ Rx(0.06 + 0.03 * k * math.sin(2 * a - 0.5) - (0.10 if run else 0)), None),
        'head': (Rz(-0.03 * math.sin(a - 0.3)) @ Rx(0.04 * math.sin(2 * a - 1.2) + (0.06 if run else 0.04)), None),
        'jaw': (Rx(0.22 + 0.06 * math.sin(2 * a) if run else -0.05 + 0.04 * math.sin(a)), None),
        'tail1': (Rz(0.12 * math.sin(a - 0.9)) @ Rx(-0.10 if run else 0.03 * math.sin(2 * a)), None),
        'tail2': (Rz(0.18 * math.sin(a - 1.7)) @ Rx(0.05 * k * math.sin(2 * a - 0.8)), None),
        'tail3': (Rz(0.24 * math.sin(a - 2.5)) @ Rx(0.06 * k * math.sin(2 * a - 1.6)), None),
        'tail4': (Rz(0.28 * math.sin(a - 3.3)) @ Rx(0.07 * k * math.sin(2 * a - 2.4)), None),
    }
    return legs(rig, pose, gait_targets(t, w, phase or PHASE), 'Run' if run else 'Walk')


def idle_pose(rig, t):
    a = 2 * math.pi * t
    flick = math.exp(-((t - 0.62) / 0.045) ** 2) - 0.6 * math.exp(-((t - 0.70) / 0.06) ** 2)
    pose = {
        'spine': (Rx(0.0), Vector((0, 0, 0.012 * math.sin(2 * a)))),
        'chest': (Rx(-0.02 * math.sin(2 * a)), None),
        'neck': (Rz(0.24 * math.sin(a)) @ Rx(0.05 * math.sin(2 * a + 1.0)), None),
        'head': (Rz(0.30 * math.sin(a - 0.5)) @ Rx(0.04 * math.sin(2 * a)), None),
        'jaw': (Rx(0.05 * math.sin(2 * a - 0.6)), None),
        'tail1': (Rz(0.08 * math.sin(a) + 0.10 * flick) @ Rx(-0.04 * math.sin(2 * a)), None),
        'tail2': (Rz(0.14 * math.sin(a - 0.8) + 0.25 * flick), None),
        'tail3': (Rz(0.20 * math.sin(a - 1.6) + 0.40 * flick) @ Rx(-0.10 * abs(flick)), None),
        'tail4': (Rz(0.24 * math.sin(a - 2.4) + 0.50 * flick) @ Rx(-0.15 * abs(flick)), None),
    }
    return legs(rig, pose, planted(), 'Idle')


def curve(t, pts):
    """Smooth interpolation through (time, value) points."""
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * kit.smooth((t - t0) / (t1 - t0))
    return pts[-1][1]


def hop(t, t0, t1):
    v = max(0.0, min(1.0, (t - t0) / (t1 - t0)))
    return kit.smooth(v), math.sin(math.pi * v)


ATTACK_STEPS = {1: (0.24, 0.44, 0.70, 0.62, 0.80), 2: (0.28, 0.46, 0.70, 0.70, 0.88), 3: (0.33, 0.50, 0.62, 0.78, 0.96)}
LUNGE = 0.83


def attack_pose(rig, t):
    """Rear back, pounce forward with the jaws wide, snap, step back to the stance."""
    y = curve(t, [(0, 0), (0.22, 0.15), (0.46, -LUNGE), (0.60, -LUNGE), (1, 0)])
    z = curve(t, [(0, 0), (0.22, -0.07), (0.38, 0.03), (0.50, -0.07), (0.62, -0.06), (1, 0)])
    pitch = curve(t, [(0, 0), (0.22, -0.16), (0.46, 0.08), (0.62, 0.04), (1, 0)])       # negative = nose up
    neck = curve(t, [(0, 0), (0.22, -0.28), (0.44, 0.06), (0.62, 0.05), (1, 0)])
    head = curve(t, [(0, 0), (0.22, 0.16), (0.40, -0.18), (0.50, 0.08), (0.62, 0.04), (1, 0)])
    jaw = curve(t, [(0, 0), (0.20, 0.25), (0.42, 0.62), (0.52, -JAW_REST), (0.70, -JAW_REST), (1, 0)])
    tail = curve(t, [(0, 0), (0.22, 0.20), (0.46, -0.16), (0.70, 0.06), (1, 0)])        # positive = raised
    pose = {
        'spine': (Rx(pitch), Vector((0, y, z))),
        'chest': (Rx(pitch * 0.5), None),
        'hips': (Rx(-pitch * 0.4), None),
        'neck': (Rx(neck), None),
        'head': (Rx(head), None),
        'jaw': (Rx(jaw), None),
    }
    for i in range(1, 5):
        pose['tail%d' % i] = (Rx(tail * (0.5 + 0.25 * i)), None)
    targets = {}
    for p, s, n in leg_names():
        lift, land, far, r0, r1 = ATTACK_STEPS[p]
        d = 0.015 if s < 0 else 0.0
        e1, a1 = hop(t, lift + d, land + d)
        e2, a2 = hop(t, r0 + d, r1 + d)
        tg = stance_target(p, s)
        tg.y -= far * (e1 - e2)
        tg.z += 0.13 * a1 + 0.08 * a2
        targets[n] = (tg, -0.35 * a1 * (1 - e1), None)
    return legs(rig, pose, targets, 'Attack')


DEATH = dict(roll=1.22, drop=-0.335, shift=0.10, neck=-0.05)


def death_pose(rig, t):
    """Legs buckle, the body drops, rolls onto its left side, the tail falls last."""
    r = kit.smooth((t - 0.22) / 0.50)
    roll = Ry(DEATH['roll'] * r)
    ri = roll.inverted()
    z = curve(t, [(0, 0), (0.08, 0.02), (0.34, DEATH['drop'] + 0.03), (0.5, DEATH['drop'] + 0.12), (0.8, DEATH['drop']), (1, DEATH['drop'])])
    settle = kit.smooth((t - 0.55) / 0.40)
    late = kit.smooth((t - 0.45) / 0.50)
    whip = math.sin(math.pi * kit.smooth(t / 0.55)) * (1 - late)          # the tail lags, then falls

    def world_x(a):                                   # pitch about the world X axis, whatever the roll
        return ri @ Rx(a) @ roll
    pose = {
        'spine': (roll, Vector((DEATH['shift'] * r, 0, z))),
        'chest': (Rz(0.10 * settle), None),
        'hips': (Rz(-0.08 * settle), None),
        'neck': (world_x(-0.25 * math.sin(math.pi * min(1, t / 0.4)) * (1 - settle) + DEATH['neck'] * settle), None),
        'head': (world_x(0.0), None),
        'jaw': (Rx(0.40 * kit.smooth(t / 0.3)), None),
    }
    final = (0.03, 0.05, 0.06, 0.07)
    for i in range(1, 5):
        pose['tail%d' % i] = (world_x(0.16 * whip * (0.6 + 0.2 * i) - final[i - 1] * late), None)
    b = kit.smooth(t / 0.34)
    targets = {}
    for p, s, n in leg_names():
        tg = stance_target(p, s)
        tg.x += s * 0.07 * b                           # feet splay as the legs give way
        tg.y += BIAS[p] * 0.5 * b
        py = POLE_Y[p] or 0.3
        if s > 0:                                      # lower side: knees fold flat along the ground
            pole = Vector((1.0, py, 0.75)).lerp(Vector((0.1, py * 3, 0.42)), kit.smooth(t / 0.6))
        else:                                          # upper side: legs hang limp over the belly
            pole = Vector((-1.0, py, 0.75)).lerp(Vector((-1.0, py * 2, 0.55)), kit.smooth((t - 0.2) / 0.6))
        targets[n] = (tg, 0.0, pole)
    return legs(rig, pose, targets, 'Death')


def animate(arm):
    rig = kit.Rig(arm)
    arm.animation_data_create()
    actions = {}
    for name, n, fn in (('Idle', 96, lambda t: idle_pose(rig, t)),
                        ('Run', RUN['frames'], lambda t: walk_pose(rig, t, RUN, TRIPOD)),
                        ('Attack', 14, lambda t: attack_pose(rig, t)),
                        ('Death', 29, lambda t: death_pose(rig, t)),
                        ('Walk', WALK['frames'], lambda t: walk_pose(rig, t))):
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        arm.animation_data.action = act
        rig._lastq = {}
        for fr in range(n + 1):
            rig.key(fn(fr / n), fr + 1)
        act['speed'] = {'Walk': WALK['speed'], 'Run': RUN['speed']}.get(name, 0.0)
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


POSE_SHOTS = [('Run', 0.3), ('Attack', 0.43), ('Death', 1.0)]      # review.py names shots by int(fraction)
