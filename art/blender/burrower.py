# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Six-limbed ice ambusher: flat arrowhead body, spade head with a shovel jaw, chevron back
plates with glowing seams, sprawled digging limbs, short spiked tail.
Rig, Idle, Walk, Run, Attack, Death, Emerge and Burrow."""
import math

import bpy
from mathutils import Matrix, Vector

import kit
from kit import Rx, Ry, Rz, T

ICE, ICE2, STEEL, STEEL_DK = '#DDE8F0', '#B7CCDD', '#8FA9C2', '#5C7694'
DARK, DARK_LT, SHARD, MOUTH = '#1B2238', '#2C3656', '#CDE9F4', '#3A1E2E'

PAIRS = {1: -0.50, 2: 0.0, 3: 0.50}           # leg pair -> hip Y (1 = front)
HIP_X = {1: 0.33, 2: 0.40, 3: 0.33}
FOOT_X = {1: 0.72, 2: 0.82, 3: 0.72}          # sprawled: feet far outside the hips
BIAS = {1: -0.12, 2: 0.0, 3: 0.14}            # foot Y relative to its hip
POLE_Y = {1: -0.15, 2: 0.0, 3: 0.15}
HIP_Z, ANKLE_Z = 0.30, 0.07
L1, L2 = 0.31, 0.36
TOE, HEEL = 0.16, 0.06
PARENT = {1: 'chest', 2: 'spine', 3: 'hips'}
REVIEW = dict(size=3.3, target_z=0.30)

BODY = [  # Y, centre Z, half width, half height
    (-0.80, 0.27, 0.20, 0.12), (-0.60, 0.29, 0.34, 0.17), (-0.30, 0.31, 0.44, 0.20), (0.0, 0.32, 0.46, 0.21),
    (0.30, 0.31, 0.42, 0.20), (0.58, 0.29, 0.32, 0.16), (0.80, 0.27, 0.18, 0.11)]
TAIL = [(0.66, 0.28, 0.20, 0.12), (0.82, 0.26, 0.13, 0.085), (0.98, 0.245, 0.08, 0.06), (1.10, 0.235, 0.0, 0.0)]
HEAD_P = Vector((0, -0.68, 0.27))
HEAD_M = T(HEAD_P)
JAW_P = Vector((0, 0.06, -0.03))              # jaw hinge, head space
JAW_REST = 0.12
NOSE = HEAD_M @ Vector((0, -0.56, 0.0))
SKULL = [  # head space: Y, rim half width, crest half width, crest Z
    (0.10, 0.25, 0.14, 0.19), (-0.12, 0.37, 0.17, 0.16), (-0.36, 0.24, 0.10, 0.10), (-0.56, 0.08, 0.04, 0.045)]
PLATE_Y0 = [-0.56, -0.345, -0.13, 0.085, 0.30, 0.515]
PLATE_LEN = 0.160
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


def body_band(i, k):
    if k in (0, 1, 2):
        return DARK
    if k in (3, 7):
        return STEEL_DK
    return STEEL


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
    stops = [(0.70, 'hips'), (0.84, 'tail1'), (1.0, 'tail2')]
    y = co.y
    if y <= stops[0][0]:
        return {'hips': 1}
    for (y0, b0), (y1, b1) in zip(stops, stops[1:]):
        if y <= y1:
            t = (y - y0) / (y1 - y0)
            return {b0: 1 - t, b1: t}
    return {'tail2': 1}


# ---------------------------------------------------------------- legs: 2 bones aimed with a pole

def _frame(u, n):
    e1 = u.normalized()
    e3 = e1.cross(n).normalized()
    return Matrix((e1, n, e3)).transposed().to_4x4()


CANON = _frame(Vector((0, 0, -1)), Vector((0, 1, 0)))       # a bone hanging straight down


def solve_leg(hip, ankle, pole):
    d = ankle - hip
    d0 = max(d.length, 1e-6)
    dd = min(max(d0, abs(L1 - L2) + 1e-3), L1 + L2 - 1e-4)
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
    pole = Vector((s * 0.9, POLE_Y[p], 0.8))
    knee, ank, Ft, Fs, _ = solve_leg(hip, ankle, pole)
    return hip, knee, ank, Ft, Fs, pole


REST = {n: rest_leg(p, s) for p, s, n in leg_names()}


def cone(b, base, direction, r, length, color, sides=4, **kw):
    rot = Vector(direction).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return b.loft([(0, 0, 0, r, r), (0, 0, length, 0, 0)], color, sides=sides, m=T(base) @ rot, **kw)


def top_or(top, side, under=None, lim=0.45):
    def f(face):
        if face.normal.z > lim:
            return top
        if under is not None and face.normal.z < -0.4:
            return under
        return side
    return f


def build(collection):
    b = kit.Builder('Burrower', seed=23)

    # ------------------------------------------------ flat body
    body = b.loft(along_y(BODY), STEEL, band=body_band, m=SPINE_M)
    b.weight(body, body_weights)

    # chevron back plates, each lifting at the rear over the next; plate 3 has a chipped left edge
    for j, y0 in enumerate(PLATE_Y0):
        y1 = y0 + PLATE_LEN
        pts = []
        for y, lift in ((y0, 0.03), (y1, 0.075)):
            zc, hw, hh = ring_at(BODY, y)
            zt = zc + 0.924 * hh
            for s in (-1, 1):
                out = 0.80 if (j == 3 and s == -1 and y == y1) else 1.0
                pts += [(s * 0.42 * hw, y, zt + lift),
                        (s * (hw * out + 0.03), y, zc + 0.36 * hh + lift * 0.5),
                        (s * (0.95 * hw * out + 0.03), y, zc + 0.02),
                        (s * 0.30 * hw, y, zt - 0.07)]
        zc, hw, hh = ring_at(BODY, y1)
        zt1 = zc + 0.924 * hh
        zc, hw, hh = ring_at(BODY, y0)
        pts += [(0, y1 + 0.05, zt1 + 0.13), (0, y1 - 0.03, zt1 + 0.11), (0, y0 - 0.01, zc + 0.924 * hh + 0.045)]
        b.hull(pts, top_or(ICE if j % 2 == 0 else ICE2, STEEL, STEEL_DK), bone=body_bone((y0 + y1) / 2))
    # thin glowing seams in the gaps between plates
    for y0 in PLATE_Y0[:-1]:
        y = y0 + PLATE_LEN + 0.0275
        zc, hw, hh = ring_at(BODY, y)
        pts = []
        for dy in (-0.016, 0.016):
            for fx, fz in ((-0.924, 0.05), (-0.924, 0.383), (-0.383, 0.924), (0.383, 0.924), (0.924, 0.383), (0.924, 0.05)):
                pts.append((fx * hw * 1.05, y + dy, zc + fz * hh + 0.03))
                pts.append((fx * hw * 0.85, y + dy, zc + fz * hh * 0.8))
        seam = b.hull(pts, 'cyan', mat='glow_cyan', bone=body_bone(y))
        cz = zc
        b.paint(seam.where(lambda f: abs(f.normal.y) > 0.5 or f.normal.dot(Vector((f.calc_center_median().x, 0, max(0.0, f.calc_center_median().z - cz)))) < 0),
                DARK, 'matte')

    # ------------------------------------------------ spade head
    with b.at(HEAD_M, bone='head'):
        pts = []
        for y, hw, cw, zt in SKULL:
            zb = -0.05 if y > 0 else -0.03
            for s in (-1, 1):
                pts += [(s * hw, y, 0.03), (s * hw * 0.92, y, zb), (s * cw, y, zt)]
        pts += [(0, 0.14, 0.21), (0, -0.60, 0.0)]
        b.hull(pts, top_or(ICE, STEEL, MOUTH, lim=0.35))
        # brow ridge: a raised wedge down the middle of the skull
        b.hull([(sx * 0.10, 0.12, 0.15) for sx in (-1, 1)] + [(sx * 0.12, -0.10, 0.12) for sx in (-1, 1)]
               + [(sx * 0.05, -0.40, 0.06) for sx in (-1, 1)] + [(0, 0.16, 0.27), (0, -0.08, 0.215), (0, -0.42, 0.115)],
               top_or(ICE2, STEEL_DK, lim=0.2))
        for s in (-1, 1):
            # slit eyes
            b.box((s * 0.232, -0.20, 0.098), (0.05, 0.17, 0.05), 'cyan', mat='glow_cyan',
                  rot=Rz(-s * 0.49) @ Ry(s * 0.55))
            # ice-shard teeth along the rim of the upper jaw
            for i, ln in enumerate((0.10, 0.075, 0.105, 0.07, 0.09)):
                t = (i + 0.5) / 5
                x = s * (0.33 + (0.085 - 0.33) * t) * 0.86
                y = -0.14 + (-0.54 + 0.14) * t
                b.hull([(x + dx, y + dy, 0.02) for dx in (-0.024, 0.024) for dy in (-0.028, 0.028)]
                       + [(x * 1.03, y - 0.012, -0.03 - ln)], SHARD)
        # shovel lower jaw: wider and longer than the skull, lip turned up
        with b.at(T(JAW_P) @ Rx(JAW_REST) @ T(-JAW_P), bone='jaw'):
            jaw = []
            for s in (-1, 1):
                jaw += [(s * 0.22, 0.09, 0.0), (s * 0.20, 0.09, -0.09), (s * 0.36, -0.14, -0.035), (s * 0.30, -0.14, -0.125),
                        (s * 0.28, -0.40, -0.03), (s * 0.20, -0.40, -0.105), (s * 0.13, -0.60, 0.0), (s * 0.10, -0.57, -0.06)]
            b.hull(jaw, top_or(MOUTH, STEEL_DK, DARK, lim=0.5))
            for s in (-1, 1):
                for x, y, ln in ((0.085, -0.555, 0.10), (0.235, -0.40, 0.075)):
                    b.hull([(s * x + dx, y + dy, -0.04) for dx in (-0.024, 0.024) for dy in (-0.026, 0.026)]
                           + [(s * x, y - 0.01, -0.02 + ln)], SHARD)

    # ------------------------------------------------ short spiked tail
    tail = b.loft(along_y(TAIL), STEEL, band=body_band, sides=8, m=SPINE_M)
    b.weight(tail, tail_weights)
    with b.at(bone='tail1'):
        cone(b, (0, 0.80, 0.27), (0, 0.45, 1), 0.06, 0.30, SHARD)
        for s in (-1, 1):
            cone(b, (0, 0.80, 0.26), (s, 0.45, 0.12), 0.06, 0.34, SHARD)
    with b.at(bone='tail2'):
        cone(b, (0, 0.95, 0.25), (0, 0.6, 1), 0.045, 0.21, SHARD)
        for s in (-1, 1):
            cone(b, (0, 0.95, 0.245), (s, 0.7, 0.1), 0.045, 0.24, SHARD)
        cone(b, (0, 1.00, 0.24), (0, 1, 0.08), 0.055, 0.20, SHARD)

    # ------------------------------------------------ six sprawled digging limbs
    for p, s, n in leg_names():
        hip, knee, ank, Ft, Fs, _ = REST[n]
        b.ball(tuple(hip), 0.135, DARK_LT, sides=6, rings=3, bone=PARENT[p])
        with b.at(T(hip) @ Ft @ CANON.inverted(), bone='thigh.' + n):
            b.loft([(0, 0, -L1 + 0.02, 0.08, 0.085), (0, 0, -0.14, 0.10, 0.11), (0, 0, 0.05, 0.09, 0.10)], DARK, sides=6,
                   band=lambda i, k: DARK_LT if i == 1 else None)
            b.hull([(-0.05, sy * 0.095, z) for sy in (-1, 1) for z in (-0.03, -L1 + 0.04)]
                   + [(-0.15, sy * 0.06, z) for sy in (-1, 1) for z in (-0.07, -L1 + 0.07)] + [(-0.18, 0, -L1 - 0.02)],
                   lambda f: ICE2 if f.normal.z > 0.3 else STEEL)                           # shoulder guard
        with b.at(T(knee) @ Fs @ CANON.inverted(), bone='shin.' + n):
            b.ball((0, 0, 0), 0.108, DARK_LT, sides=6, rings=3)
            b.loft([(0, 0, -L2 + 0.02, 0.06, 0.065), (0, 0, -0.20, 0.095, 0.10), (0, 0, -0.02, 0.08, 0.085)], DARK, sides=6,
                   band=lambda i, k: STEEL_DK if i == 0 else None)
        with b.at(T(ank), bone='foot.' + n):
            b.ball((0, 0, 0), 0.07, DARK_LT, sides=6, rings=3)
            b.loft([(0, -0.02, -ANKLE_Z, 0.085, 0.09), (0, -0.01, -0.02, 0.07, 0.072), (0, 0, 0.04, 0.05, 0.052)], DARK, sides=6)
            for dx, ty in ((-0.07, -TOE + 0.025), (0.0, -TOE - 0.01), (0.07, -TOE + 0.025)):
                b.hull([(dx * 0.6 + ex, -0.03, z) for ex in (-0.03, 0.03) for z in (-ANKLE_Z, -ANKLE_Z + 0.075)]
                       + [(dx * 1.25, -0.11, -ANKLE_Z + 0.07), (dx * 1.8, ty, -ANKLE_Z)], SHARD)

    mesh = b.finish(collection, ao=0.7, fade=0.20)

    bones = [
        ('root', (0, 0, 0), (0, 0.3, 0), None),
        ('spine', (0, 0.15, 0.30), (0, -0.15, 0.30), 'root'),
        ('chest', (0, -0.15, 0.30), HEAD_P, 'spine'),
        ('hips', (0, 0.15, 0.30), (0, 0.74, 0.27), 'spine'),
        ('head', HEAD_P, NOSE, 'chest'),
        ('jaw', HEAD_M @ JAW_P, HEAD_M @ Vector((0, -0.58, -0.05)), 'head'),
        ('tail1', (0, 0.74, 0.27), (0, 0.92, 0.25), 'hips'),
        ('tail2', (0, 0.92, 0.25), (0, 1.12, 0.235), 'tail1'),
    ]
    for p, s, n in leg_names():
        hip, knee, ank, _, _, _ = REST[n]
        bones += [('thigh.' + n, hip, knee, PARENT[p]), ('shin.' + n, knee, ank, 'thigh.' + n),
                  ('foot.' + n, ank, ank + Vector((0, -TOE, -ANKLE_Z + 0.01)), 'shin.' + n)]
    arm = kit.make_armature('BurrowerRig', bones, collection)
    kit.skin(mesh, arm)
    return arm, mesh


# =============================================================== animation

FPS = 24
WALK = dict(frames=24, stride=0.65, duty=0.65, drop=0.015, lift=0.07, push=math.radians(16))
WALK['speed'] = WALK['stride'] / (WALK['duty'] * WALK['frames'] / FPS)
PHASE = {'L3': 0.0, 'L2': 0.33, 'L1': 0.66, 'R3': 0.5, 'R2': 0.83, 'R1': 0.16}
RUN = dict(frames=8, stride=0.60, duty=0.40, drop=0.04, lift=0.11, push=math.radians(24), amp=2.0)
RUN['speed'] = RUN['stride'] / (RUN['duty'] * RUN['frames'] / FPS)
TRIPOD = {'L1': 0.0, 'R2': 0.04, 'L3': 0.08, 'R1': 0.5, 'L2': 0.54, 'R3': 0.58}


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
        p0 + (p1 - p0) * kit.smooth(v ** 0.7) + 0.10 * math.sin(math.pi * v), None


def stance_target(p, s):
    return Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p], ANKLE_Z))


def legs(rig, pose, targets, label=''):
    """targets: name -> (ankle, foot pitch or rotation matrix, pole or None)."""
    world = rig.fk(pose)
    for p, s, n in leg_names():
        ankle, pitch, pole = targets[n]
        _, _, _, Ft0, Fs0, pole0 = REST[n]
        hip = world['thigh.' + n].translation
        _, _, Ft, Fs, ok = solve_leg(hip, ankle, pole or pole0)
        Wf = pitch if isinstance(pitch, Matrix) else kit.swing(pitch)
        Wt, Ws = Ft @ Ft0.inverted(), Fs @ Fs0.inverted()
        pose['thigh.' + n] = (rig.delta(world, PARENT[p]).inverted() @ Wt, None)
        pose['shin.' + n] = (Wt.inverted() @ Ws, None)
        pose['foot.' + n] = (Ws.inverted() @ Wf, None)
        if not ok:
            print('  leg %s overstretched in %s' % (n, label))
    return pose


def carried(rig, pose, bone):
    """Matrix that moves a rest-space point along with a bone."""
    return rig.fk(pose)[bone] @ rig.rest[bone].inverted()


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
    sw = 0.13 if not run else 0.10                      # sprawling gait: the body snakes side to side
    pose = {
        'spine': (Ry(0.025 * math.sin(a)) @ Rx(0.012 * k * math.sin(2 * a + 0.3)),
                  Vector((0.02 * math.sin(a), 0, -w['drop'] + 0.008 * k * math.cos(2 * a + 0.6)))),
        'chest': (Rz(sw * math.sin(a + 0.4)) @ Rx(-0.05 if run else 0.0), None),
        'hips': (Rz(-sw * math.sin(a + 0.4)), None),
        'head': (Rz(-sw * 0.8 * math.sin(a + 0.4)) @ Rx(0.03 * math.sin(2 * a - 1.2) - (0.08 if run else 0.0)), None),
        'jaw': (Rx(0.16 + 0.06 * math.sin(2 * a) if run else -0.04 + 0.04 * math.sin(a)), None),
        'tail1': (Rz(0.16 * math.sin(a - 0.9)) @ Rx(-0.10 if run else 0.02 * math.sin(2 * a)), None),
        'tail2': (Rz(0.22 * math.sin(a - 1.7)) @ Rx(0.04 * k * math.sin(2 * a - 0.8)), None),
    }
    return legs(rig, pose, gait_targets(t, w, phase or PHASE), 'Run' if run else 'Walk')


def idle_pose(rig, t):
    """Every term is zero at t = 0, so Idle starts and ends on the rest stance."""
    a = 2 * math.pi * t
    br = 0.5 * (1 - math.cos(2 * a))                    # breathing, 0..1
    pose = {
        'spine': (Rx(0.0), Vector((0, 0, -0.022 * br))),
        'chest': (Rx(0.045 * br) @ Rz(0.03 * math.sin(a)), None),
        'hips': (Rx(-0.045 * br) @ Rz(-0.02 * math.sin(a)), None),
        'head': (Rz(0.34 * math.sin(a) + 0.08 * math.sin(3 * a)) @ Rx(-0.07 * br + 0.03 * math.sin(2 * a)), None),
        'jaw': (Rx(0.07 * 0.5 * (1 - math.cos(3 * a))), None),
        'tail1': (Rz(0.14 * math.sin(a) + 0.04 * math.sin(2 * a)) @ Rx(-0.05 * br), None),
        'tail2': (Rz(0.20 * math.sin(a) + 0.09 * math.sin(2 * a)), None),
    }
    return legs(rig, pose, planted(), 'Idle')


def curve(t, pts):
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * kit.smooth((t - t0) / (t1 - t0))
    return pts[-1][1]


def hop(t, t0, t1):
    v = max(0.0, min(1.0, (t - t0) / (t1 - t0)))
    return kit.smooth(v), math.sin(math.pi * v)


ATTACK_STEPS = {1: (0.16, 0.42, 0.52, 0.62, 0.86), 2: (0.20, 0.44, 0.50, 0.68, 0.92), 3: (0.24, 0.46, 0.46, 0.74, 0.97)}
LUNGE = 0.70


def attack_pose(rig, t):
    """Coil, lunge with the shovel jaw wide, snap shut, pull back to the stance."""
    y = curve(t, [(0, 0), (0.18, 0.10), (0.45, -LUNGE), (0.58, -LUNGE), (1, 0)])
    z = curve(t, [(0, 0), (0.18, -0.03), (0.40, 0.10), (0.55, 0.03), (1, 0)])
    pitch = curve(t, [(0, 0), (0.18, 0.04), (0.42, -0.14), (0.58, 0.02), (1, 0)])       # negative = nose up
    head = curve(t, [(0, 0), (0.16, -0.12), (0.34, -0.46), (0.52, 0.06), (0.66, 0.02), (1, 0)])
    jaw = curve(t, [(0, 0), (0.16, 0.06), (0.40, 0.74), (0.52, -JAW_REST), (0.72, -JAW_REST), (1, 0)])
    tail = curve(t, [(0, 0), (0.2, 0.18), (0.46, -0.12), (0.7, 0.05), (1, 0)])
    pose = {
        'spine': (Rx(pitch), Vector((0, y, z))),
        'chest': (Rx(pitch * 0.6), None),
        'hips': (Rx(-pitch * 0.5), None),
        'head': (Rx(head), None),
        'jaw': (Rx(jaw), None),
        'tail1': (Rx(tail), None),
        'tail2': (Rx(tail * 1.3), None),
    }
    targets = {}
    for p, s, n in leg_names():
        lift, land, far, r0, r1 = ATTACK_STEPS[p]
        d = 0.02 if s < 0 else 0.0
        e1, a1 = hop(t, lift + d, land + d)
        e2, a2 = hop(t, r0 + d, r1 + d)
        tg = stance_target(p, s)
        tg.y -= far * (e1 - e2)
        tg.z += 0.09 * a1 + 0.06 * a2
        targets[n] = (tg, -0.25 * a1 * (1 - e1), None)
    return legs(rig, pose, targets, 'Attack')


DEATH = dict(rest_z=0.03, shift=0.30)


def body_space_targets(M, local, base=None, blend=1.0, foot=None, pole_local=None):
    """Leg targets that ride with the body (matrix M); blend 0 keeps `base` targets."""
    M3 = M.to_3x3()
    out = {}
    for p, s, n in leg_names():
        tg = M @ local(p, s)
        pole0 = REST[n][5]
        pole = M3 @ (pole_local(p, s) if pole_local else pole0)
        if base is not None and blend < 1.0:
            tg = base[n][0].lerp(tg, blend)
            pole = pole0.lerp(pole, blend)
        out[n] = (tg, foot if foot is not None else 0.0, pole)
    return out


def death_pose(rig, t):
    """Thrown over onto its back; the legs curl in over the belly."""
    r = kit.smooth((t - 0.10) / 0.55)
    roll = Ry(math.pi * r)
    z = curve(t, [(0, 0), (0.12, 0.08), (0.40, 0.72), (0.70, DEATH['rest_z'] - 0.02), (0.82, DEATH['rest_z'] + 0.03),
                  (1, DEATH['rest_z'])])
    settle = kit.smooth((t - 0.6) / 0.4)
    tuck = kit.smooth((t - 0.15) / 0.65)
    pose = {
        'spine': (roll, Vector((DEATH['shift'] * r, 0, z))),
        'chest': (Rz(0.10 * settle), None),
        'hips': (Rz(-0.08 * settle), None),
        'head': (Rx(-0.22 * math.sin(math.pi * min(1, t / 0.5))) @ Rz(0.18 * settle), None),
        'jaw': (Rx(0.45 * kit.smooth(t / 0.3)), None),
        'tail1': (Rx(0.12 * settle) @ Rz(0.10 * settle), None),
        'tail2': (Rx(0.16 * settle), None),
    }
    M = carried(rig, pose, 'spine')

    def local(p, s):
        a = stance_target(p, s)
        c = Vector((s * (HIP_X[p] - 0.13), PAIRS[p] + BIAS[p] * 0.4, HIP_Z - 0.30))
        return a.lerp(c, tuck)

    def pole(p, s):
        return Vector((s * 0.9, POLE_Y[p], 0.8)).lerp(Vector((s * 1.0, POLE_Y[p], -0.45)), tuck)
    tg = body_space_targets(M, local, planted(), kit.smooth(t / 0.18), foot=roll @ Rx(0.5 * tuck), pole_local=pole)
    return legs(rig, pose, tg, 'Death')


EMERGE = dict(depth=1.08, back=0.55, pitch=-0.62)
BURROW = dict(depth=1.04, fwd=0.90, pitch=0.62)


def emerge_pose(rig, t):
    """Starts buried, nose up; bursts up and forward, lands in the Idle stance."""
    pitch = curve(t, [(0, EMERGE['pitch']), (0.30, EMERGE['pitch'] * 0.9), (0.62, 0.12), (0.84, 0.04), (1, 0)])
    y = curve(t, [(0, EMERGE['back']), (0.62, -0.06), (1, 0)])
    z = curve(t, [(0, -EMERGE['depth']), (0.48, 0.24), (0.70, 0.07), (0.86, -0.025), (1, 0)])
    burst = math.sin(math.pi * kit.smooth(t / 0.8))
    pose = {
        'root': (Rx(pitch), Vector((0, y, z))),
        'spine': (Rx(0.0), Vector((0, 0, 0))),
        'chest': (Rx(-0.10 * burst), None),
        'hips': (Rx(0.08 * burst), None),
        'head': (Rx(-0.22 * burst), None),
        'jaw': (Rx(curve(t, [(0, 0), (0.40, 0.62), (0.72, 0.10), (1, 0)])), None),
        'tail1': (Rx(-0.15 * burst), None),
        'tail2': (Rx(-0.20 * burst), None),
    }
    M = carried(rig, pose, 'root')
    b = kit.smooth((t - 0.50) / 0.36)

    def local(p, s):
        v = stance_target(p, s)
        v.x -= s * 0.10 * (1 - b)
        v.y += (-0.20 if p == 1 else 0.10 if p == 3 else 0.0) * burst
        v.z += 0.05 * (1 - b)
        return v
    tg = body_space_targets(M, local, foot=Rx(pitch * (1 - b)))
    for p, s, n in leg_names():
        a, f, pole = tg[n]
        land = stance_target(p, s)
        land.z += 0.10 * math.sin(math.pi * b)
        tg[n] = (a.lerp(land, b), f, pole.lerp(REST[n][5], b))
    return legs(rig, pose, tg, 'Emerge')


def burrow_pose(rig, t):
    """From the Idle stance: rears a little, dives nose-first and digs itself under."""
    pitch = curve(t, [(0, 0), (0.14, -0.10), (0.46, BURROW['pitch'] * 0.9), (1, BURROW['pitch'])])
    y = curve(t, [(0, 0), (0.14, 0.05), (1, -BURROW['fwd'])])
    z = curve(t, [(0, 0), (0.14, 0.05), (0.40, -0.10), (1, -BURROW['depth'])])
    dig = kit.smooth(t / 0.3)
    wag = math.sin(2 * math.pi * 3 * t) * dig
    pose = {
        'root': (Rx(pitch), Vector((0, y, z))),
        'spine': (Rx(0.0), Vector((0, 0, 0))),
        'chest': (Rx(0.10 * dig) @ Rz(0.08 * wag), None),
        'hips': (Rx(-0.06 * dig) @ Rz(-0.10 * wag), None),
        'head': (Rx(0.12 * dig) @ Rz(-0.10 * wag), None),
        'jaw': (Rx(0.30 * math.sin(math.pi * kit.smooth(t / 0.5))), None),
        'tail1': (Rz(0.25 * wag) @ Rx(-0.10 * dig), None),
        'tail2': (Rz(0.35 * wag), None),
    }
    M = carried(rig, pose, 'root')

    def local(p, s):
        v = stance_target(p, s)
        ph = 2 * math.pi * 3 * t + (0 if (p + (s > 0)) % 2 else math.pi)
        v.y += 0.16 * math.sin(ph) * dig
        v.z += 0.07 * max(0.0, math.cos(ph)) * dig
        v.x -= s * 0.06 * dig
        return v
    tg = body_space_targets(M, local, planted(), dig, foot=Rx(pitch * dig))
    return legs(rig, pose, tg, 'Burrow')


def animate(arm):
    rig = kit.Rig(arm)
    arm.animation_data_create()
    actions = {}
    for name, n, fn in (('Idle', 96, lambda t: idle_pose(rig, t)),
                        ('Run', RUN['frames'], lambda t: walk_pose(rig, t, RUN, TRIPOD)),
                        ('Attack', 12, lambda t: attack_pose(rig, t)),
                        ('Death', 29, lambda t: death_pose(rig, t)),
                        ('Emerge', 17, lambda t: emerge_pose(rig, t)),
                        ('Burrow', 22, lambda t: burrow_pose(rig, t)),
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


POSE_SHOTS = [('Run', 0.3), ('Attack', 0.42), ('Death', 1.0), ('Emerge', 0.4), ('Burrow', 0.5)]
