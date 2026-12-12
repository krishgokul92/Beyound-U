# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Six-legged fire spitter: squat body low at the back, tall arched neck with a glowing bellows
throat sac, frilled head with a tube snout, heavy dragging tail.
Rig, Idle, Walk, Spit and Death."""
import math

import bpy
from mathutils import Matrix, Vector

import kit
from kit import Rx, Ry, Rz, T

PAIRS = {1: -0.34, 2: 0.0, 3: 0.34}           # leg pair -> hip Y (1 = front)
HIP_X = {1: 0.22, 2: 0.25, 3: 0.21}
HIP_Z = {1: 0.47, 2: 0.44, 3: 0.40}
FOOT_X = {1: 0.45, 2: 0.52, 3: 0.44}
BIAS = {1: -0.08, 2: 0.0, 3: 0.08}            # foot Y relative to its hip
POLE_Y = {1: -0.25, 2: 0.0, 3: 0.25}          # which way each knee leans
ANKLE_Z = 0.09
L1, L2 = 0.28, 0.34
TOE, HEEL = 0.15, 0.10
PARENT = {1: 'chest', 2: 'spine', 3: 'hips'}
REVIEW = dict(size=2.7, target_z=0.85)

CH, CH_LT = '#35303A', '#4C444F'              # charcoal
RUST, RUST_LT, RUST_DK = '#6C2722', '#8E3A2A', '#48202A'
BONE, BONE_DK = '#EAD6AE', '#C9A27C'
SAC, SAC_DK = '#D9642A', '#8E3324'
AMBER = '#FFB53A'

BODY = [  # Y, centre Z, half width, half height
    (-0.56, 0.63, 0.15, 0.16), (-0.40, 0.61, 0.29, 0.27), (-0.14, 0.56, 0.34, 0.27), (0.12, 0.51, 0.33, 0.24),
    (0.36, 0.45, 0.27, 0.20), (0.54, 0.40, 0.17, 0.15)]
NECK = [  # Y, Z, half width, half depth, weights
    (-0.36, 0.60, 0.20, 0.21, {'chest': 1}), (-0.47, 0.84, 0.175, 0.19, {'neck1': 1}),
    (-0.52, 1.05, 0.15, 0.165, {'neck1': 0.5, 'neck2': 0.5}), (-0.50, 1.26, 0.125, 0.14, {'neck2': 1}),
    (-0.45, 1.42, 0.115, 0.13, {'neck2': 0.5, 'head': 0.5}), (-0.43, 1.54, 0.09, 0.10, {'head': 1})]
NECK1_P = Vector((0, -0.40, 0.68))
NECK2_P = Vector((0, -0.52, 1.05))
HEAD_P = Vector((0, -0.44, 1.44))
SKULL = [  # head space: Y, centre Z, half width, half height
    (-0.26, 0.02, 0.10, 0.09), (-0.14, 0.04, 0.15, 0.13), (0.02, 0.05, 0.17, 0.15), (0.14, 0.04, 0.13, 0.12)]
SNOUT_Z = 0.02
SNOUT_END = -0.605                            # head space Y of the muzzle
SNOUT_TIP = HEAD_P + Vector((0, SNOUT_END, SNOUT_Z))
FRILL = [(0.0, 0.05, 0.16, 0.14), (0.15, 0.13, 0.36, 0.24), (0.21, 0.15, 0.41, 0.28), (0.27, 0.13, 0.20, 0.13)]
SAC_C = Vector((0, -0.74, 0.98))
SAC_P = Vector((0, -0.52, 0.98))              # the sac swells from here, inside the neck
SAC_R = 0.28
TAIL = [(0.42, 0.42, 0.175), (0.57, 0.32, 0.15), (0.72, 0.23, 0.125), (0.85, 0.18, 0.105), (0.94, 0.16, 0.08)]
SPINE_M = Rx(-math.pi / 2)                    # loft axis -> +Y; side 5 is the top, side 1 the belly


def along_y(rings):
    return [(0, -z, y, rx, rz) for (y, z, rx, rz) in rings]


def ring_at(rings, y):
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
        return CH
    if k in (4, 6):
        return CH_LT if i % 2 == 0 else CH
    if k in (3, 7):
        return RUST if i % 2 == 0 else CH_LT
    return RUST_DK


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


def neck_weights(co):
    return min(NECK, key=lambda r: abs(r[1] - co.z))[4]


def tail_weights(co):
    y = co.y
    stops = [(TAIL[0][0], 'hips')] + [(TAIL[i][0], 'tail%d' % i) for i in range(1, 4)]
    if y <= stops[0][0]:
        return {'hips': 1}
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
    hip = Vector((s * HIP_X[p], PAIRS[p], HIP_Z[p]))
    ankle = Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p], ANKLE_Z))
    pole = Vector((s * 1.0, POLE_Y[p], 0.55))
    knee, ank, Ft, Fs, _ = solve_leg(hip, ankle, pole)
    return hip, knee, ank, Ft, Fs, pole


REST = {n: rest_leg(p, s) for p, s, n in leg_names()}


def cone(b, base, direction, r, length, color, sides=5, **kw):
    rot = Vector(direction).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return b.loft([(0, 0, 0, r, r), (0, 0, length, 0, 0)], color, sides=sides, m=T(base) @ rot, **kw)


def build(collection):
    b = kit.Builder('Spitter', seed=23)

    # ------------------------------------------------ body: low at the back, rising to the chest
    body = b.loft(along_y(BODY), RUST, band=body_band, m=SPINE_M)
    b.weight(body, body_weights)
    for s in (-1, 1):                                   # two rows of armour scutes along the back
        for j, (y, sz) in enumerate(((-0.24, 0.15), (-0.02, 0.16), (0.20, 0.14), (0.38, 0.11))):
            if s > 0 and j == 2:
                continue                                # one scute is missing
            zc, hw, hh = ring_at(BODY, y)
            x, z = s * hw * 0.52, zc + hh * 0.80
            pts = [(x + dx * sz * 0.7, y + dy * sz, z - 0.05) for dx in (-1, 1) for dy in (-1, 1)]
            pts += [(x + s * 0.02, y + 0.05, z + sz * 0.62), (x + s * 0.02, y - 0.04, z + sz * 0.45)]
            b.hull(pts, lambda f: RUST_LT if f.normal.z > 0.35 else RUST, bone=body_bone(y))
    for x, y, r in ((0, -0.13, 0.07), (0, 0.09, 0.062), (0, 0.29, 0.055), (0.14, -0.33, 0.05)):   # vents on the back
        z = top_z(y) - 0.05 - abs(x) * 0.25
        with b.at(bone=body_bone(y)):
            b.loft([(x, y, z, r, r), (x, y, z + 0.12, r * 0.78, r * 0.78)], CH, sides=6,
                   band=lambda i, k: CH_LT if k % 2 else CH)
            b.loft([(x, y, z + 0.08, r * 0.62, r * 0.62), (x, y, z + 0.15, r * 0.50, r * 0.50)], AMBER, sides=6,
                   mat='glow_amber')

    # ------------------------------------------------ arched neck and the bellows sac
    neck = b.loft([(0, y, z, rx, ry) for y, z, rx, ry, _ in NECK], RUST,
                  band=lambda i, k: (CH if i % 2 else CH_LT) if k in (0, 1, 2) else
                  (RUST_LT if i % 2 else SAC_DK) if k in (4, 5, 6) else RUST)
    b.weight(neck, neck_weights)
    for z, sz in ((0.90, 0.11), (1.12, 0.10), (1.33, 0.09)):                      # nape ridge
        y = min(NECK, key=lambda r: abs(r[1] - z))
        yb = y[0] + y[3] * 0.80
        bone = 'neck1' if z < 1.05 else 'neck2'
        b.hull([(sx * 0.05, yb - 0.04, z + dz) for sx in (-1, 1) for dz in (-sz, sz)]
               + [(0, yb + 0.11, z + sz * 0.9), (0, yb + 0.04, z - sz * 0.4)],
               lambda f: RUST_LT if f.normal.y > 0.2 and f.normal.z > 0 else RUST, bone=bone)
    with b.at(T(SAC_C) @ Rx(math.pi / 2), bone='sac'):
        sac = b.ball((0, 0, 0), SAC_R, SAC, sides=8, rings=8, squash=(1.0, 1.06, 0.94),
                     band=lambda i, k: SAC_DK if i in (1, 3, 5, 7) else SAC)
    lat = lambda f: math.degrees(math.asin(max(-1, min(1, (SAC_C.y - f.calc_center_median().y) / (SAC_R * 0.94)))))
    b.paint(sac.where(lambda f: 0 < lat(f) < 20 or 45 < lat(f) < 62), AMBER, 'glow_amber')   # the bellows folds glow

    # ------------------------------------------------ head: skull, tube snout, bony frill
    with b.at(T(HEAD_P), bone='head'):
        b.loft(along_y(SKULL), RUST, m=SPINE_M,
               band=lambda i, k: CH if k == 5 else CH_LT if k in (4, 6) else RUST_DK if k == 1 else RUST)
        b.loft(along_y([(SNOUT_END + 0.005, SNOUT_Z, 0.10, 0.10), (-0.52, SNOUT_Z, 0.098, 0.098), (-0.495, SNOUT_Z, 0.066, 0.066),
                        (-0.38, SNOUT_Z, 0.068, 0.068), (-0.18, SNOUT_Z + 0.01, 0.09, 0.09)]), CH, sides=6, m=SPINE_M,
               band=lambda i, k: BONE if i == 0 else CH_LT if i == 2 else CH)
        b.loft(along_y([(SNOUT_END, SNOUT_Z, 0.066, 0.066), (SNOUT_END + 0.04, SNOUT_Z, 0.066, 0.066)]), AMBER, sides=6,
               m=SPINE_M, mat='glow_amber')                                      # the hot muzzle
        b.hull([(sx * 0.05, -0.40, SNOUT_Z + 0.04) for sx in (-1, 1)] + [(sx * 0.07, -0.20, SNOUT_Z + 0.05) for sx in (-1, 1)]
               + [(0, -0.36, SNOUT_Z + 0.115), (0, -0.22, SNOUT_Z + 0.14)], CH_LT)   # sight ridge on the barrel
        frill = b.loft(along_y(FRILL), CH, m=SPINE_M,
                       band=lambda i, k: BONE if i == 1 else (CH_LT if k % 2 else CH) if i == 2 else (RUST if k % 2 else RUST_DK))
        y, zc, hw, hh = FRILL[2]
        for j, a in enumerate((-22.5, 22.5, 67.5, 112.5, 157.5, 202.5)):
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            ln = 0.06 if j == 3 else 0.115                                         # one spike is broken short
            cone(b, (hw * ca * 0.90, y - 0.03, zc + hh * sa * 0.90), (ca, 0.55, sa), 0.055, ln, BONE)
        for s in (-1, 1):
            zc, hw, hh = ring_at(SKULL, -0.10)
            b.box((s * (hw * 0.924 - 0.008), -0.10, zc + 0.045), (0.045, 0.085, 0.05), AMBER, mat='glow_amber',
                  rot=Rz(-s * 0.25))                                              # eyes

    # ------------------------------------------------ heavy tail, dragging
    tail = b.loft(along_y([(y, z, r * 1.05, r) for y, z, r in TAIL]), RUST, band=body_band, m=SPINE_M)
    b.weight(tail, tail_weights)
    for i, (y, sz) in enumerate(((0.50, 0.10), (0.65, 0.09), (0.79, 0.08))):
        zc, hw, hh = ring_at([(a, c, r, r) for a, c, r in TAIL], y)
        z = zc + hh * 0.75
        b.hull([(sx * 0.06, y + dy * sz, z - 0.03) for sx in (-1, 1) for dy in (-1, 1)]
               + [(0, y + 0.06, z + sz * 0.8), (0, y - 0.03, z + sz * 0.55)],
               lambda f: RUST_LT if f.normal.z > 0.3 else RUST, bone='tail%d' % (i + 1))
    with b.at(bone='tail3'):                                                      # blunt bone knob
        b.hull([(sx * 0.075, 0.90, 0.16 + dz) for sx in (-1, 1) for dz in (-0.06, 0.07)]
               + [(sx * 0.05, 0.98, 0.15 + dz) for sx in (-1, 1) for dz in (-0.04, 0.05)] + [(0, 1.005, 0.15)],
               lambda f: BONE if f.calc_center_median().y > 0.94 else BONE_DK)

    # ------------------------------------------------ six short thick legs
    for p, s, n in leg_names():
        hip, knee, ank, Ft, Fs, _ = REST[n]
        with b.at(T(hip) @ Ft @ CANON.inverted(), bone='thigh.' + n):
            b.loft([(0, 0, -L1 + 0.02, 0.09, 0.095), (0, 0, -0.12, 0.118, 0.125), (0, 0, 0.08, 0.10, 0.11)], RUST, sides=6,
                   band=lambda i, k: RUST_LT if i == 1 and k % 2 else None)
        with b.at(T(knee) @ Fs @ CANON.inverted(), bone='shin.' + n):
            b.ball((0, 0, 0), 0.112, CH_LT, sides=6, rings=3)
            b.loft([(0, 0, -L2 + 0.02, 0.075, 0.08), (0, 0, -0.17, 0.09, 0.095), (0, 0, -0.02, 0.095, 0.10)], CH, sides=6,
                   band=lambda i, k: RUST_DK if i == 0 else None)
        with b.at(T(ank), bone='foot.' + n):
            b.ball((0, 0, 0.005), 0.088, CH, sides=6, rings=3)
            b.loft([(0, -0.02, -ANKLE_Z, 0.115, 0.125), (0, -0.015, -0.02, 0.10, 0.108), (0, 0, 0.05, 0.07, 0.075)], CH,
                   sides=6, band=lambda i, k: CH_LT if i == 0 and k % 2 else None)
            for dx in (-0.055, 0.055):
                b.hull([(dx + ex, -0.07, z) for ex in (-0.04, 0.04) for z in (-ANKLE_Z, -ANKLE_Z + 0.075)]
                       + [(dx * 1.4, -TOE - 0.01, -ANKLE_Z), (dx * 1.4, -TOE + 0.02, -ANKLE_Z + 0.04)], BONE)
            b.hull([(ex, 0.05, z) for ex in (-0.04, 0.04) for z in (-ANKLE_Z, -ANKLE_Z + 0.06)] + [(0, HEEL + 0.01, -ANKLE_Z)],
                   BONE_DK)

    mesh = b.finish(collection, ao=0.7, fade=0.22)

    bones = [
        ('root', (0, 0, 0), (0, 0.3, 0), None),
        ('spine', (0, 0.12, 0.52), (0, -0.12, 0.55), 'root'),
        ('chest', (0, -0.12, 0.55), (0, -0.45, 0.62), 'spine'),
        ('hips', (0, 0.12, 0.52), (0, 0.42, 0.42), 'spine'),
        ('neck1', NECK1_P, NECK2_P, 'chest'),
        ('neck2', NECK2_P, HEAD_P, 'neck1'),
        ('head', HEAD_P, SNOUT_TIP, 'neck2'),
        ('sac', SAC_P, SAC_C + Vector((0, -SAC_R, 0)), 'neck1'),
    ]
    prev = 'hips'
    for i in range(1, 4):
        y0, z0, _ = TAIL[i - 1]
        y1, z1 = (TAIL[i][0], TAIL[i][1]) if i < 3 else (1.0, 0.15)
        bones.append(('tail%d' % i, (0, y0, z0), (0, y1, z1), prev))
        prev = 'tail%d' % i
    for p, s, n in leg_names():
        hip, knee, ank, _, _, _ = REST[n]
        bones += [('thigh.' + n, hip, knee, PARENT[p]), ('shin.' + n, knee, ank, 'thigh.' + n),
                  ('foot.' + n, ank, ank + Vector((0, -TOE, -ANKLE_Z + 0.01)), 'shin.' + n)]
    arm = kit.make_armature('SpitterRig', bones, collection)
    kit.skin(mesh, arm)
    return arm, mesh


# =============================================================== animation

FPS = 24
WALK = dict(frames=16, stride=0.40, duty=0.60, drop=0.03, lift=0.09, push=math.radians(14))
WALK['speed'] = WALK['stride'] / (WALK['duty'] * WALK['frames'] / FPS)
PHASE = {'L1': 0.0, 'R2': 0.06, 'L3': 0.12, 'R1': 0.5, 'L2': 0.56, 'R3': 0.62}   # two tripods: a waddle
SPIT_N, SPIT_FRAME = 17, 10                    # the head snaps forward on frame index 10
DEATH_N = 29


def foot_state(phase, w=WALK):
    S, duty, B = w['stride'], w['duty'], w['push']

    def stance(u):
        fa = S / 2 * (1 - 2 * u)
        if u > 0.75:                                   # roll over the toes
            p = -B * kit.smooth((u - 0.75) / 0.25) ** 1.2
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
        p0 + (p1 - p0) * kit.smooth(v ** 0.7) + 0.08 * math.sin(math.pi * v), None


def stance_target(p, s):
    return Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p], ANKLE_Z))


def legs(rig, pose, targets, label=''):
    """targets: name -> (ankle, foot pitch or foot rotation matrix, pole or None)."""
    world = rig.fk(pose)
    for p, s, n in leg_names():
        ankle, foot, pole = targets[n]
        _, _, _, Ft0, Fs0, pole0 = REST[n]
        hip = world['thigh.' + n].translation
        _, _, Ft, Fs, ok = solve_leg(hip, ankle, pole or pole0)
        Wt, Ws = Ft @ Ft0.inverted(), Fs @ Fs0.inverted()
        Wf = foot if isinstance(foot, Matrix) else kit.swing(foot)
        pose['thigh.' + n] = (rig.delta(world, PARENT[p]).inverted() @ Wt, None)
        pose['shin.' + n] = (Wt.inverted() @ Ws, None)
        pose['foot.' + n] = (Ws.inverted() @ Wf, None)
        if not ok:
            print('  leg %s overstretched in %s' % (n, label))
    return pose


def planted():
    return {n: (stance_target(p, s), 0.0, None) for p, s, n in leg_names()}


def walk_pose(rig, t):
    a = 2 * math.pi * t
    w = WALK
    sway = math.sin(a + 0.9)                           # towards the tripod that carries the weight
    pose = {
        'spine': (Ry(-0.075 * sway) @ Rx(0.02 * math.sin(2 * a + 0.3)),
                  Vector((0.035 * sway, 0, -w['drop'] + 0.014 * math.cos(2 * a + 0.9)))),
        'chest': (Rz(0.05 * math.sin(a + 0.4)), None),
        'hips': (Rz(-0.06 * math.sin(a + 0.4)), None),
        'neck1': (Ry(0.05 * sway) @ Rx(0.05 + 0.035 * math.sin(2 * a - 0.4)), None),
        'neck2': (Ry(0.035 * sway) @ Rx(-0.03 + 0.03 * math.sin(2 * a - 1.0)), None),
        'head': (Rz(-0.04 * math.sin(a + 0.2)) @ Rx(-0.02 - 0.05 * math.sin(2 * a - 0.8)), None),
        'tail1': (Rz(0.10 * math.sin(a - 0.6)) @ Rx(0.02 * math.sin(2 * a)), None),
        'tail2': (Rz(0.13 * math.sin(a - 1.4)), None),
        'tail3': (Rz(0.16 * math.sin(a - 2.2)), None),
        '_sac': 1.0 + 0.05 * math.sin(2 * a - 1.4),
    }
    targets = {}
    for p, s, n in leg_names():
        (f, z), pitch, _ = foot_state(t + PHASE[n], w)
        targets[n] = (Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p] - f, z)), pitch, None)
    return legs(rig, pose, targets, 'Walk')


def idle_core(t):
    a = 2 * math.pi * t
    breath = 0.5 - 0.5 * math.cos(a)                   # 0 at the ends of the loop, 1 in the middle
    return {
        'spine': (Rx(-0.012 * breath), Vector((0, 0, 0.012 * breath))),
        'neck1': (Rx(-0.07 * breath) @ Rz(0.05 * math.sin(a)), None),
        'neck2': (Rx(0.03 * breath) @ Rz(0.08 * math.sin(a)), None),
        'head': (Ry(0.24 * math.sin(a) + 0.07 * math.sin(2 * a)) @ Rz(0.10 * math.sin(a)) @ Rx(0.04 * breath), None),
        'tail1': (Rz(0.09 * math.sin(a - 0.4)), None),
        'tail2': (Rz(0.13 * math.sin(a - 1.1)), None),
        'tail3': (Rz(0.17 * math.sin(a - 1.8)), None),
        '_sac': 1.0 + 0.20 * breath,
    }


def idle_pose(rig, t):
    return legs(rig, idle_core(t), planted(), 'Idle')


def curve(t, pts):
    """Smooth interpolation through (time, value) points."""
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * kit.smooth((t - t0) / (t1 - t0))
    return pts[-1][1]


def spit_pose(rig, t):
    """Rear the neck back with the sac swelling, snap the head forward and down, recover."""
    k = SPIT_FRAME / SPIT_N                            # the snap
    e = 1.0
    n1 = curve(t, [(0, 0), (0.42, -0.34), (0.50, -0.30), (k, 0.30), (0.72, 0.24), (e, 0)])     # positive = forward
    n2 = curve(t, [(0, 0), (0.42, -0.30), (0.50, -0.26), (k, 0.26), (0.72, 0.18), (e, 0)])
    up = curve(t, [(0, 0), (0.40, -0.22), (0.50, -0.14), (k, 0.0), (e, 0)])                    # net snout pitch; 0 = level
    sac = curve(t, [(0, 1.0), (0.44, 1.42), (0.50, 1.40), (k, 0.80), (0.74, 0.74), (e, 1.0)])
    y = curve(t, [(0, 0), (0.42, 0.05), (k, -0.07), (0.74, -0.05), (e, 0)])
    z = curve(t, [(0, 0), (0.42, 0.02), (k, -0.035), (e, 0)])
    pitch = curve(t, [(0, 0), (0.42, -0.07), (k, 0.06), (0.74, 0.04), (e, 0)])                 # negative = chest up
    tail = curve(t, [(0, 0), (0.42, 0.07), (k + 0.05, 0.12), (e, 0)])                          # positive = raised
    pose = idle_core(0.0)
    pose.update({
        'spine': (Rx(pitch), Vector((0, y, z))),
        'chest': (Rx(pitch * 0.5), None),
        'neck1': (Rx(n1), None),
        'neck2': (Rx(n2), None),
        'head': (Rx(up - n1 - n2 - pitch * 1.5), None),
        '_sac': sac,
    })
    for i in (1, 2, 3):
        D0 = pose['tail%d' % i][0]
        pose['tail%d' % i] = (D0 @ Rx(tail * (0.5 + 0.25 * i)), None)
    return legs(rig, pose, planted(), 'Spit')


DEATH = dict(roll=1.22, drop=-0.15, shift=0.16,
             neck1=(0.30, 0.18), neck2=(0.25, 0.20), head=(0.0, 0.0),       # (sag forward, lean to the ground)
             tail=(-0.14, -0.14, -0.12), low_x=-0.30, low_z=0.12, up_drop=0.22)


def death_pose(rig, t):
    """Neck sags and the sac empties, the legs give way, it topples onto its left side."""
    D = DEATH
    r = kit.smooth((t - 0.22) / 0.50)
    roll = Ry(D['roll'] * r)
    z = curve(t, [(0, 0), (0.10, 0.01), (0.40, D['drop'] * 0.45), (0.72, D['drop'] - 0.0), (1, D['drop'])])
    sag = kit.smooth(t / 0.45)
    settle = kit.smooth((t - 0.40) / 0.50)
    late = kit.smooth((t - 0.50) / 0.45)
    pose = idle_core(0.0)
    pose.update({
        'spine': (roll, Vector((D['shift'] * r, 0.0, z))),
        'chest': (Rz(0.06 * settle), None),
        'hips': (Rz(-0.05 * settle), None),
        'neck1': (Ry(D['neck1'][1] * late) @ Rx(D['neck1'][0] * sag), None),
        'neck2': (Ry(D['neck2'][1] * late) @ Rx(D['neck2'][0] * sag), None),
        'head': (Ry(D['head'][1] * late) @ Rx(D['head'][0] * sag + 0.25 * math.sin(math.pi * sag) * (1 - late)), None),
        '_sac': curve(t, [(0, 1.0), (0.12, 1.08), (0.55, 0.62), (1, 0.58)]),
    })
    for i in (1, 2, 3):
        pose['tail%d' % i] = (Rz(D['tail'][i - 1] * late), None)
    world = rig.fk(pose)
    Mb = world['spine'] @ rig.rest['spine'].inverted()          # where the body has gone
    b = kit.smooth(t / 0.35)
    targets = {}
    for p, s, n in leg_names():
        tg = stance_target(p, s)
        if s > 0:                                      # lower side: the feet slide under and out on the belly side
            u = kit.smooth((t - 0.15) / 0.60)
            end = Vector((D['low_x'], tg.y + BIAS[p] * 0.6, D['low_z']))
            pos = tg.lerp(end, u)
            pos.x += 0.06 * b * (1 - u)
            pole = Vector((1.0, POLE_Y[p], 0.55)).lerp(Vector((-0.5, POLE_Y[p] * 2 or 0.3, 0.25)), u)
            targets[n] = (pos, Ry(D['roll'] * u), pole)
        else:                                          # upper side: the legs go up with the body and hang
            hang = Mb @ (tg + Vector((0.0, BIAS[p] * 0.5, 0.0)))
            hang.z -= D['up_drop'] * r
            pos = tg.lerp(hang, r)
            pos.x -= 0.06 * b * (1 - r)
            targets[n] = (pos, roll.copy(), None if r < 0.02 else Mb.to_3x3().to_4x4() @ Vector((-1.0, POLE_Y[p], 0.55)))
    return legs(rig, pose, targets, 'Death')


def animate(arm):
    rig = kit.Rig(arm)
    arm.animation_data_create()
    actions = {}
    sac = arm.pose.bones['sac']
    for name, n, fn in (('Idle', 72, lambda t: idle_pose(rig, t)),
                        ('Spit', SPIT_N, lambda t: spit_pose(rig, t)),
                        ('Death', DEATH_N, lambda t: death_pose(rig, t)),
                        ('Walk', WALK['frames'], lambda t: walk_pose(rig, t))):
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        arm.animation_data.action = act
        rig._lastq = {}
        for fr in range(n + 1):
            pose = fn(fr / n)
            rig.key(pose, fr + 1)
            k = pose.get('_sac', 1.0)
            sac.scale = (k, k, k)
            sac.keyframe_insert('scale', frame=fr + 1)
        act['speed'] = {'Walk': WALK['speed']}.get(name, 0.0)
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


def snout_tip(arm, rig, frame):
    """Armature-space muzzle position on a frame of the current action."""
    bpy.context.scene.frame_set(frame)
    ev = arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
    M = ev.pose.bones['head'].matrix @ rig.rest['head'].inverted()
    return M @ SNOUT_TIP, (M.to_3x3() @ Vector((0, -1, 0)))


POSE_SHOTS = [('Spit', SPIT_FRAME / SPIT_N), ('Death', 1.0)]      # review.py names shots by int(fraction)
