# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Rime Wyrm: apex creature of the ice planet and guardian of the signal shard.
A ten-metre armoured ice serpent-centipede: nine body segments, each on its own bone, joined by
dark membrane rings; six short clawed legs on the front three segments; a broad horned head with a
three-part jaw; pale ice crystals on the back of every segment; the cyan shard in the head crest.
Rig, Idle, Walk, Burrow, Erupt, Spray, Roar and Death."""
import math

import bpy
from mathutils import Matrix, Vector

import kit
from kit import Rx, Ry, Rz, T

NAVY, NAVY_DK, STEEL, STEEL_LT = '#1D2A4C', '#151D36', '#3A5A8C', '#5F86B4'
FROST, FROST_DK, BELLY, MEMBRANE = '#D8E6EE', '#A8C3D8', '#141A2E', '#10172B'
ICE, ICE_LT, ICE_DK = '#3CCBEB', '#7FE2F5', '#1C94C6'
CLAW, MOUTH, SHARD, SHARD_DK = '#C9DCE8', '#2A1834', '#C8F8FF', '#6FE3F4'

# ---------------------------------------------------------------- body chain
N = 9                                          # body segments, seg1 just behind the head
JY = [-3.55, -2.60, -1.65, -0.70, 0.22, 1.12, 2.00, 2.85, 3.67, 4.47]   # joints J0 (neck) .. J9 (tail end)
JZ = [0.82, 0.80, 0.77, 0.71, 0.60, 0.49, 0.43, 0.37, 0.30, 0.22]
JW = [0.60, 0.66, 0.68, 0.66, 0.62, 0.56, 0.48, 0.40, 0.31, 0.20]       # half width at each joint
JH = [0.46, 0.50, 0.52, 0.50, 0.48, 0.44, 0.38, 0.32, 0.25, 0.17]       # half height at each joint
REST_J = [Vector((0, y, z)) for y, z in zip(JY, JZ)]
SEGL = [0.0] + [(REST_J[i] - REST_J[i - 1]).length for i in range(1, N + 1)]
RISE0 = [0.0] + [math.atan2(JZ[i - 1] - JZ[i], JY[i] - JY[i - 1]) for i in range(1, N + 1)]
SEGS = ['seg%d' % i for i in range(1, N + 1)]
SPINE_M = Rx(-math.pi / 2)                    # loft axis -> +Y; side 5 is the top, side 1 the belly

# ---------------------------------------------------------------- legs (pair p rides on segment p)
PAIRS = {p: (JY[p - 1] + JY[p]) / 2 for p in (1, 2, 3)}
HIP_Z = {p: (JZ[p - 1] + JZ[p]) / 2 - 0.10 for p in (1, 2, 3)}
HIP_X = 0.50
FOOT_X = {1: 1.18, 2: 1.28, 3: 1.22}
BIAS = {1: -0.20, 2: 0.0, 3: 0.20}
POLE_Y = {1: 0.10, 2: 0.0, 3: -0.10}
ANKLE_Z = 0.13
L1, L2 = 0.62, 0.70
TOE, HEEL = 0.32, 0.12
PARENT = {1: 'seg1', 2: 'seg2', 3: 'seg3'}
REVIEW = dict(size=8.0, target_z=1.5)

# ---------------------------------------------------------------- head (head space: origin at J0, nose to -Y)
SKULL = [(-1.42, 0.00, 0.10, 0.07), (-1.22, 0.04, 0.30, 0.15), (-0.86, 0.10, 0.54, 0.24), (-0.46, 0.14, 0.74, 0.31),
         (-0.12, 0.14, 0.78, 0.35), (0.20, 0.02, 0.30, 0.22)]
JAW_B = Vector((0, -0.05, -0.10))
JAW_S = Vector((0.55, -0.20, -0.10))


def along_y(rings):
    return [(0, -z, y, rx, rz) for (y, z, rx, rz) in rings]


def ring_at(rings, y):
    for (y0, z0, w0, h0), (y1, z1, w1, h1) in zip(rings, rings[1:]):
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0)
            return z0 + (z1 - z0) * t, w0 + (w1 - w0) * t, h0 + (h1 - h0) * t
    r = rings[0] if y < rings[0][0] else rings[-1]
    return r[1], r[2], r[3]


def seg_frame(i):
    """Segment i in rest: origin at its front joint, +Y runs along the segment."""
    return T(REST_J[i - 1]) @ Rx(-RISE0[i])


def sec(i, u):
    t = u / SEGL[i]
    return JW[i - 1] + (JW[i] - JW[i - 1]) * t, JH[i - 1] + (JH[i] - JH[i - 1]) * t


def rb(j):
    return 0.82 * JW[j]                         # membrane ball radius at joint j


def shell_rings(i):
    """Armour ring: narrow collars sit inside the membrane balls, a flared lip at the front."""
    L = SEGL[i]
    r0, r1 = rb(i - 1), rb(i)
    rings = [(0.25 * r0, 0.0, 0.72 * r0, 0.72 * r0 * JH[i - 1] / JW[i - 1])]
    for f, sw, sh, dz in ((0.30, 1.07, 1.08, 0.05), (0.56, 1.0, 1.0, 0.03), (0.84, 0.90, 0.90, 0.0)):
        w, h = sec(i, f * L)
        rings.append((f * L, dz * h, sw * w, sh * h))
    rings.append((L - 0.25 * r1, 0.0, 0.72 * r1, 0.72 * r1 * JH[i] / JW[i]))
    return rings


def shell_band(i, k):
    if k == 1:
        return BELLY
    if k in (0, 2):
        return NAVY if i == 1 else NAVY_DK
    if k in (3, 7):
        return STEEL if i in (1, 2) else NAVY
    if k in (4, 6):
        return FROST_DK if i == 0 else STEEL_LT if i == 1 else STEEL
    return FROST if i in (0, 1) else FROST_DK


# ---------------------------------------------------------------- legs: 2 bones aimed with a pole

def _frame(u, n):
    e1 = u.normalized()
    e3 = e1.cross(n).normalized()
    return Matrix((e1, n, e3)).transposed().to_4x4()


CANON = _frame(Vector((0, 0, -1)), Vector((0, 1, 0)))


def solve_leg(hip, ankle, pole):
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


def stance_target(p, s):
    return Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p], ANKLE_Z))


def rest_leg(p, s):
    hip = Vector((s * HIP_X, PAIRS[p], HIP_Z[p]))
    pole = Vector((s * 1.0, POLE_Y[p], 0.9))
    knee, ank, Ft, Fs, _ = solve_leg(hip, stance_target(p, s), pole)
    return hip, knee, ank, Ft, Fs, pole


REST = {n: rest_leg(p, s) for p, s, n in leg_names()}


def cone(b, base, direction, r, length, color, sides=5, **kw):
    rot = Vector(direction).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return b.loft([(0, 0, 0, r, r), (0, 0, length, 0, 0)], color, sides=sides, m=T(base) @ rot, **kw)


def ice_crystal(b, base, direction, radius, height, sides=6, mat='gloss', colors=(ICE_DK, ICE, ICE_LT), **kw):
    rng = b.rng
    d = Vector(direction).normalized()
    rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Rz(rng.uniform(0, 6.28))
    ox, oy = rng.uniform(-0.2, 0.2) * radius, rng.uniform(-0.2, 0.2) * radius
    rings = [(0, 0, -0.3 * height, radius * 0.8, radius * 0.8), (0, 0, 0.62 * height, radius * 1.05, radius * 1.05),
             (ox, oy, height, 0, 0)]

    def band(i, k):
        c0, c1, c2 = colors
        return (c0, c1, c2)[(k + i) % 3] if i == 0 else (c1, c2, c1)[k % 3]
    return b.loft(rings, colors[1], sides=sides, band=band, mat=mat, m=T(base) @ rot, **kw)


def top_or(top, side, under=None, lim=0.45):
    def f(face):
        if face.normal.z > lim:
            return top
        if under is not None and face.normal.z < -0.4:
            return under
        return side
    return f


def build(collection):
    b = kit.Builder('Wyrm', seed=37)

    # ------------------------------------------------ armoured segments, crystals on every back
    for i in range(1, N + 1):
        L = SEGL[i]
        with b.at(seg_frame(i), bone=SEGS[i - 1]):
            b.loft(along_y(shell_rings(i)), STEEL, band=shell_band, m=SPINE_M)
            u = 0.52 * L
            w, h = sec(i, u)
            k = w / 0.68
            top = 0.03 * h + 0.924 * h
            ice_crystal(b, (0, u, top - 0.08), (0, 0.42, 1), 0.14 * k, 0.30 + 0.62 * k)
            sides = (-1, 1) if i % 2 else ((1,) if i % 4 == 2 else (-1,))
            if i == 5:
                sides = (1,)                                   # one crystal broken off
            for s in sides:
                ice_crystal(b, (s * 0.42 * w, u + 0.12, 0.70 * h), (s * 0.60, 0.30, 1), 0.10 * k, 0.18 + 0.40 * k)
            if i >= 4:                                         # side spines on the legless segments
                for s in (-1, 1):
                    cone(b, (s * 0.86 * w, 0.50 * L, -0.12 * h), (s * 1.0, 0.35, -0.45), 0.075 * k + 0.02, 0.26 * k + 0.10,
                         NAVY, band=lambda ii, kk: None)
        if i == N:                                             # ice tail spike and two fins
            with b.at(seg_frame(i), bone=SEGS[i - 1]):
                ice_crystal(b, (0, L - 0.06, 0.0), (0, 1, 0.30), 0.12, 0.80)
                for s in (-1, 1):
                    ice_crystal(b, (s * 0.06, L - 0.18, 0.04), (s * 0.8, 0.8, 0.35), 0.07, 0.42)

    # ------------------------------------------------ membrane rings at every joint (half on each bone)
    for j in range(0, N):
        A = 'head' if j == 0 else SEGS[j - 1]
        B = SEGS[j]
        d = (REST_J[j + 1] - REST_J[j]).normalized()
        if j > 0:
            d = (d + (REST_J[j] - REST_J[j - 1]).normalized()).normalized()
        rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        ball = b.ball(tuple(REST_J[j]), rb(j), MEMBRANE, sides=8, rings=4, squash=(1, JH[j] / JW[j], 0.9), m=rot)
        b.weight(ball, lambda co, A=A, B=B: {A: 0.5, B: 0.5})

    # ------------------------------------------------ broad horned head
    with b.at(T(REST_J[0]), bone='head'):
        b.loft(along_y(SKULL), STEEL, m=SPINE_M,
               band=lambda i, k: FROST if k == 5 else STEEL_LT if k in (4, 6) else STEEL if k in (3, 7)
               else NAVY_DK if k == 1 else NAVY)
        # brow ridge
        b.hull([(sx * 0.30, -0.95, 0.24) for sx in (-1, 1)] + [(sx * 0.52, -0.50, 0.36) for sx in (-1, 1)]
               + [(sx * 0.20, -1.10, 0.14) for sx in (-1, 1)] + [(sx * 0.46, -0.30, 0.30) for sx in (-1, 1)]
               + [(sx * 0.40, -0.62, 0.48) for sx in (-1, 1)],
               top_or(FROST_DK, NAVY, lim=0.6))
        # crest cradling the signal shard
        for s in (-1, 1):
            b.hull([(s * 0.05, -0.70, 0.36), (s * 0.20, -0.62, 0.38), (s * 0.05, 0.02, 0.42), (s * 0.22, -0.04, 0.40),
                    (s * 0.07, -0.46, 0.74), (s * 0.08, -0.14, 0.86), (s * 0.17, -0.32, 0.66)],
                   top_or(FROST, NAVY, STEEL, lim=0.5))
        ice_crystal(b, (0, -0.32, 0.40), (0, 0.22, 1), 0.16, 0.60, mat='glow_cyan', colors=(SHARD_DK, SHARD, SHARD))
        for s in (-1, 1):
            # great swept horns; the left one is broken short
            d = Vector((s * 0.50, 0.70, 0.50)).normalized()
            rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
            tip = (0, 0.12, 0.70, 0.07, 0.07) if s > 0 else (0, 0.22, 1.05, 0, 0)
            rings = [(0, 0, -0.18, 0.17, 0.17), (0, 0, 0.25, 0.14, 0.14), (0, 0.06, 0.55, 0.10, 0.10), tip]
            b.loft(rings, CLAW, sides=6, m=T((s * 0.50, -0.12, 0.30)) @ rot,
                   band=lambda i, k: NAVY if i == 0 else FROST_DK if k % 2 else None)
            cone(b, (s * 0.40, -0.66, 0.30), (s * 0.35, -0.45, 0.85), 0.075, 0.38, CLAW)      # brow horns
            for y, sz in ((-0.72, 0.10), (-0.94, 0.08)):                                       # four eyes
                zc, w, h = ring_at(SKULL, y)
                b.box((s * w * 0.88, y, zc + 0.30 * h), (0.07, sz, 0.065), SHARD, mat='glow_cyan', rot=Rz(-s * 0.35))
        # three-part jaw: lower mandible and two side mandibles, opening like a flower
        with b.at(bone='jaw.B'):
            pts = []
            for sx in (-1, 1):
                pts += [(sx * 0.30, -0.02, -0.02), (sx * 0.26, -0.02, -0.36), (sx * 0.26, -0.62, -0.06),
                        (sx * 0.20, -0.62, -0.36), (sx * 0.08, -1.20, -0.06), (sx * 0.05, -1.12, -0.22)]
            b.hull(pts, top_or(MOUTH, NAVY, BELLY, lim=0.5))
            for sx, y, ln in ((-0.17, -0.45, 0.16), (0.17, -0.50, 0.14), (-0.12, -0.85, 0.13), (0.12, -0.82, 0.15)):
                b.hull([(sx + dx, y + dy, -0.10) for dx in (-0.035, 0.035) for dy in (-0.035, 0.035)]
                       + [(sx, y - 0.02, -0.06 + ln)], CLAW)
        for s, bn in ((1, 'jaw.L'), (-1, 'jaw.R')):
            with b.at(bone=bn):
                pts = [(s * 0.68, -0.22, 0.04), (s * 0.68, -0.22, -0.26), (s * 0.44, -0.16, 0.04), (s * 0.44, -0.16, -0.26),
                       (s * 0.60, -0.78, 0.02), (s * 0.60, -0.78, -0.22), (s * 0.40, -0.78, 0.0), (s * 0.40, -0.78, -0.22),
                       (s * 0.26, -1.38, -0.04), (s * 0.22, -1.38, -0.16), (s * 0.08, -1.56, -0.10)]
                b.hull(pts, lambda f, s=s: MOUTH if f.normal.x * s < -0.6 else FROST_DK if f.normal.z > 0.5
                       else STEEL if f.normal.z > -0.4 else NAVY_DK)
                for y, ln in ((-0.55, 0.20), (-0.86, 0.17), (-1.12, 0.14)):
                    x = s * (0.44 + (0.26 - 0.44) * (-y - 0.55) / 0.83)
                    b.hull([(x + s * dx, y + dy, z) for dx in (0.0, 0.06) for dy in (-0.035, 0.035) for z in (-0.16, -0.08)]
                           + [(x - s * ln, y - 0.03, -0.13)], CLAW)

    # ------------------------------------------------ six short clawed legs
    for p, s, n in leg_names():
        hip, knee, ank, Ft, Fs, pole = REST[n]
        with b.at(T(hip) @ Ft @ CANON.inverted(), bone='thigh.' + n):
            b.ball((0, 0, 0), 0.19, STEEL, sides=8, rings=4)
            b.loft([(0, 0, -L1 + 0.04, 0.11, 0.12), (0, 0, -L1 * 0.5, 0.15, 0.16), (0, 0, -0.02, 0.14, 0.15)], STEEL,
                   sides=6, band=lambda i, k: NAVY if k in (0, 1, 2) else (STEEL_LT if i == 1 else None))
        with b.at(T(knee) @ Fs @ CANON.inverted(), bone='shin.' + n):
            b.ball((0, 0, 0), 0.145, NAVY, sides=6, rings=3)
            b.loft([(0, 0, -L2 + 0.04, 0.08, 0.085), (0, 0, -L2 * 0.45, 0.115, 0.125), (0, 0, 0.0, 0.11, 0.12)], STEEL_LT,
                   sides=6, band=lambda i, k: NAVY if k in (0, 1, 2) else None)
        with b.at(bone='shin.' + n):
            out = (pole - (ank - knee).normalized() * pole.dot((ank - knee).normalized())).normalized()
            cone(b, tuple(knee - out * 0.05), out + Vector((0, 0.25, 0.4)), 0.07, 0.34, FROST, sides=5)     # knee spike
        with b.at(T(ank), bone='foot.' + n):
            b.ball((0, 0, 0), 0.10, NAVY, sides=6, rings=3)
            b.loft([(0, -0.03, -ANKLE_Z, 0.15, 0.16), (0, -0.02, -0.04, 0.12, 0.13), (0, 0, 0.06, 0.075, 0.08)], NAVY_DK, sides=6)
            for dx, ty in ((-0.09, -TOE + 0.05), (0.0, -TOE - 0.01), (0.09, -TOE + 0.05)):
                b.hull([(dx * 0.7 + ex, -0.05, z) for ex in (-0.04, 0.04) for z in (-ANKLE_Z, -ANKLE_Z + 0.10)]
                       + [(dx * 1.3, -0.17, -ANKLE_Z + 0.10), (dx * 1.7, ty, -ANKLE_Z)], CLAW)
            b.hull([(ex, 0.04, z) for ex in (-0.035, 0.035) for z in (-ANKLE_Z, -ANKLE_Z + 0.07)] + [(0, HEEL + 0.01, -ANKLE_Z)],
                   CLAW)

    mesh = b.finish(collection, ao=0.7, fade=0.22)

    J0 = REST_J[0]
    bones = [('root', (0, 0, 0), (0, 0.6, 0), None)]
    prev = 'root'
    for i in range(1, N + 1):
        bones.append((SEGS[i - 1], REST_J[i - 1], REST_J[i], prev))
        prev = SEGS[i - 1]
    bones += [('head', J0, J0 + Vector((0, -1.2, 0)), 'seg1'),
              ('jaw.B', J0 + JAW_B, J0 + Vector((0, -1.0, -0.18)), 'head')]
    for s, bn in ((1, 'jaw.L'), (-1, 'jaw.R')):
        hinge = Vector((s * JAW_S.x, JAW_S.y, JAW_S.z))
        bones.append((bn, J0 + hinge, J0 + Vector((s * 0.2, -1.4, -0.1)), 'head'))
    for p, s, n in leg_names():
        hip, knee, ank, _, _, _ = REST[n]
        bones += [('thigh.' + n, hip, knee, PARENT[p]), ('shin.' + n, knee, ank, 'thigh.' + n),
                  ('foot.' + n, ank, ank + Vector((0, -TOE, -ANKLE_Z + 0.01)), 'shin.' + n)]
    arm = kit.make_armature('WyrmRig', bones, collection)
    kit.skin(mesh, arm)
    return arm, mesh


# =============================================================== posing the chain

def direction(yaw, rise):
    """Unit vector from a segment's front joint to its rear joint. rise > 0 lifts the front."""
    return Vector((-math.sin(yaw) * math.cos(rise), math.cos(yaw) * math.cos(rise), -math.sin(rise)))


def seg_rot(yaw, rise, roll, rise0):
    return Rz(yaw) @ Rx(-rise) @ Ry(roll) @ Rx(rise0)


def chain(p):
    """Joint positions J0..J9 of a body shape, built out from the anchor joint."""
    K, A, segs = p['K'], p['A'], p['segs']
    J = [None] * (N + 1)
    J[K] = Vector(A)
    for i in range(K, 0, -1):
        J[i - 1] = J[i] - direction(*segs[i - 1][:2]) * SEGL[i]
    for i in range(K + 1, N + 1):
        J[i] = J[i - 1] + direction(*segs[i - 1][:2]) * SEGL[i]
    return J


def body_pose(p):
    J = chain(p)
    W = [None] + [seg_rot(y, r, rl, RISE0[i]) for i, (y, r, rl) in enumerate(p['segs'], 1)]
    pose = {'seg1': (W[1], J[0] - REST_J[0])}
    for i in range(2, N + 1):
        pose[SEGS[i - 1]] = (W[i - 1].inverted() @ W[i], None)
    hy, hr, hroll = p['head']
    pose['head'] = (W[1].inverted() @ Rz(hy) @ Rx(-hr) @ Ry(hroll), None)
    j = p['jaw']
    pose['jaw.B'] = (Rx(0.55 * j), None)
    pose['jaw.L'] = (Rz(0.50 * j) @ Rx(0.16 * j), None)
    pose['jaw.R'] = (Rz(-0.50 * j) @ Rx(0.16 * j), None)
    return pose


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


PADDLE = {'L1': 0.0, 'R1': 0.5, 'L2': 0.33, 'R2': 0.83, 'L3': 0.66, 'R3': 0.16}


FOOT_SOLE = ([Vector((dx * 1.7, ty, -ANKLE_Z)) for dx, ty in ((-0.09, -TOE + 0.05), (0.0, -TOE - 0.01), (0.09, -TOE + 0.05))]
             + [Vector((0, HEEL + 0.01, -ANKLE_Z))]
             + [Vector((0.15 * math.cos(a), -0.03 + 0.16 * math.sin(a), -ANKLE_Z)) for a in
                (math.pi / 6 + k * math.pi / 3 for k in range(6))])    # claw tips, heel spur and sole ring, from the ankle


def leg_local(p, s, tuck):
    """Rest-space ankle target for a leg carried by its segment; tuck pulls the claws in."""
    hip = REST['LR'[s < 0] + str(p)][0]
    return stance_target(p, s).lerp(hip + Vector((s * 0.42, -0.30, -0.42)), tuck)


def shape_pose(rig, p, t=0.0, paddle=0.0, ground=None, splay=0.0, label=''):
    """Pose the body shape p; the legs ride with their segments (paddling, tucked or splayed).
    ground (0..1) pulls the feet down onto Z = 0."""
    pose = body_pose(p)
    world = rig.fk(pose)
    targets = {}
    for pp, s, n in leg_names():
        seg = PARENT[pp]
        M = world[seg] @ rig.rest[seg].inverted()
        R = M.to_3x3().to_4x4()
        ph = 2 * math.pi * (2 * t + PADDLE[n])
        loc = leg_local(pp, s, p['tuck'])
        loc += Vector((s * 0.12 * splay, 0.10 * paddle * math.sin(ph), 0.07 * paddle * math.cos(ph)))
        tg = M @ loc
        pole = R.to_3x3() @ REST[n][5]
        foot = R @ kit.swing(-0.5 * p['tuck'])
        if ground:
            flat = tg.copy()
            flat.z = ANKLE_Z
            tg = tg.lerp(flat, ground)
            yaw = math.atan2(-(R.to_3x3() @ Vector((0, 1, 0))).x, (R.to_3x3() @ Vector((0, 1, 0))).y)
            foot = foot.to_quaternion().slerp(Rz(yaw).to_quaternion(), ground).to_matrix().to_4x4()
            low = min((foot.to_3x3() @ c).z for c in FOOT_SOLE)
            tg.z = max(tg.z, -low)                     # the claws come down onto the ground, never through it
        targets[n] = (tg, foot, pole)
    return legs(rig, pose, targets, label)


# ---------------------------------------------------------------- shapes and keyed blending

def P(K, A, segs, head, jaw=0.0, tuck=0.0):
    return dict(K=K, A=Vector(A), segs=[tuple(s) for s in segs], head=tuple(head), jaw=jaw, tuck=tuck)


def flat(p):
    return list(p['A']) + [v for s in p['segs'] for v in s] + list(p['head']) + [p['jaw'], p['tuck']]


def unflat(v, K):
    return P(K, v[0:3], [v[3 + 3 * i:6 + 3 * i] for i in range(N)], v[3 + 3 * N:6 + 3 * N], v[6 + 3 * N], v[7 + 3 * N])


def keyed(keys, time):
    """Smooth blend between (time, shape) keys; all keys share the anchor joint."""
    if time <= keys[0][0]:
        return keys[0][1]
    for (t0, p0), (t1, p1) in zip(keys, keys[1:]):
        if time <= t1:
            e = kit.smooth((time - t0) / (t1 - t0))
            return unflat([x + (y - x) * e for x, y in zip(flat(p0), flat(p1))], p0['K'])
    return keys[-1][1]


def mod(p, rises=None, yaws=None, rolls=None, head=None, jaw=None, tuck=None, A=None, dA=None):
    segs = [list(s) for s in p['segs']]
    for d, k in ((yaws, 0), (rises, 1), (rolls, 2)):
        for i, v in (d or {}).items():
            segs[i - 1][k] = v
    a = Vector(A) if A is not None else p['A'].copy()
    if dA is not None:
        a += Vector(dA)
    return P(p['K'], a, segs, head if head is not None else p['head'], p['jaw'] if jaw is None else jaw,
             p['tuck'] if tuck is None else tuck)


FRONT_RISE = {1: 0.28, 2: 1.12, 3: 0.80, 4: 0.20}      # the cobra stance
COIL = [0.0, 0.30, 0.66, 1.06, 1.46]                   # tail yaw, segments 5..9


def idle_params(t):
    a = 2 * math.pi * t
    segs = []
    for i in range(1, N + 1):
        if i <= 4:
            k = 4 - i
            segs.append(((0.06 + 0.05 * k) * math.sin(a - 0.35 * k),
                         FRONT_RISE[i] + 0.035 * math.sin(2 * a - 0.4 * k), 0.0))
        else:
            k = i - 5
            segs.append((COIL[k] * (1 + 0.14 * math.sin(a - 0.6 * k)) + 0.03 * k * math.sin(a), RISE0[i], 0.0))
    head = (0.14 * math.sin(a - 1.7), -0.22 + 0.05 * math.sin(2 * a - 1.4), 0.05 * math.sin(a - 1.0))
    jaw = 0.07 * (1 - math.cos(2 * a))
    return P(4, (0, JY[4], JZ[4] - 0.04), segs, head, jaw, 0.35)


STANCE = idle_params(0.0)


def idle_pose(rig, t):
    return shape_pose(rig, idle_params(t), t, paddle=1.0, label='Idle')


# ---------------------------------------------------------------- walk: serpentine wave plus paddling legs

FPS = 24
WALK = dict(frames=60, steps=4, stride=0.75, duty=0.60, lift=0.16, push=math.radians(20), wave=5.0)
WALK['speed'] = WALK['stride'] / (WALK['duty'] * WALK['frames'] / WALK['steps'] / FPS)
PHASE = {'L3': 0.0, 'L2': 0.33, 'L1': 0.66, 'R3': 0.5, 'R2': 0.83, 'R1': 0.16}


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


def wave_amp(y):
    return 0.05 + 0.27 * kit.smooth((y + 1.2) / 5.5)


def walk_pose(rig, t, w=WALK):
    a = 2 * math.pi * t
    lam = w['wave']
    segs = []
    for i in range(1, N + 1):
        ym = (JY[i - 1] + JY[i]) / 2
        slope = wave_amp(ym) * 2 * math.pi / lam * math.cos(2 * math.pi * (ym / lam - t))
        segs.append((-math.atan(slope), RISE0[i] + (0.012 * math.sin(4 * a) if i <= 3 else 0.0), 0.0))
    x2 = wave_amp(JY[2]) * math.sin(2 * math.pi * (JY[2] / lam - t))
    head = (-0.8 * segs[0][0], -0.04 + 0.025 * math.sin(4 * a - 1.0), 0.0)
    p = P(2, (x2, JY[2], JZ[2] + 0.012 * math.sin(4 * a + 0.6)), segs, head, 0.06 + 0.04 * math.sin(4 * a), 0.0)
    pose = body_pose(p)
    targets = {}
    for pp, s, n in leg_names():
        (f, z), pitch, _ = foot_state(w['steps'] * t + PHASE[n], w)
        targets[n] = (Vector((s * FOOT_X[pp], PAIRS[pp] + BIAS[pp] - f, z)), pitch, None)
    return legs(rig, pose, targets, 'Walk')


# ---------------------------------------------------------------- one-shot clips (times in seconds)

SPRAY_N, SPRAY_HIT = 34, 19
ROAR_N = 38
BURROW_N = 24
ERUPT_N, ERUPT_HIT = 29, 18
DEATH_N = 48


def spray_pose(rig, t):
    """Rear back with the jaws parting, lunge the head forward, hold the three jaws wide."""
    time = t * SPRAY_N / FPS
    hit = SPRAY_HIT / FPS
    wind = mod(STANCE, rises={1: 1.32, 2: 1.32, 3: 1.02, 4: 0.52}, yaws={1: 0, 2: 0, 3: 0, 4: 0},
               head=(0, 0.42, 0), jaw=0.20, tuck=0.75, dA=(0, 0.30, 0))
    lunge = mod(STANCE, rises={1: -0.12, 2: 0.30, 3: 0.56, 4: 0.42}, yaws={1: 0, 2: 0, 3: 0, 4: 0},
                head=(0, -0.24, 0), jaw=1.0, tuck=0.10, dA=(0, -0.40, 0))
    hold = mod(lunge, rises={1: -0.04, 2: 0.34}, head=(0, -0.16, 0), jaw=1.0)
    keys = [(0, STANCE), (0.58, wind), (hit, lunge), (1.12, hold), (SPRAY_N / FPS, STANCE)]
    p = keyed(keys, time)
    shiver = math.exp(-((time - 0.95) / 0.12) ** 2)
    p['head'] = (p['head'][0] + 0.05 * shiver * math.sin(time * 60), p['head'][1], p['head'][2])
    return shape_pose(rig, p, time * 0.5, paddle=0.5, label='Spray')


def roar_pose(rig, t):
    """Crouch, rear up tall with the jaws flared, shake the head, settle back."""
    time = t * ROAR_N / FPS
    zero = {1: 0, 2: 0, 3: 0, 4: 0}
    crouch = mod(STANCE, rises={1: 0.42, 2: 0.85, 3: 0.62, 4: 0.26}, yaws=zero, head=(0, -0.38, 0), jaw=0.08,
                 tuck=0.55, dA=(0, 0.12, 0))
    rear = mod(STANCE, rises={1: 1.30, 2: 1.45, 3: 1.20, 4: 0.62}, yaws=zero, head=(0, 0.68, 0), jaw=1.0, tuck=0.85)
    keys = [(0, STANCE), (0.32, crouch), (0.68, rear), (0.86, mod(rear, head=(0.17, 0.60, 0.12))),
            (1.03, mod(rear, head=(-0.17, 0.64, -0.12))), (1.20, mod(rear, jaw=0.85)), (ROAR_N / FPS, STANCE)]
    return shape_pose(rig, keyed(keys, time), time * 0.6, paddle=0.8, label='Roar')


# ---------------------------------------------------------------- travelling along a path (Burrow, Erupt)
# The head tip runs along a path and every joint follows it: J0 sits LEAD behind the head tip on the
# path, and each joint one segment length behind the one before, so each segment goes where the head went.

LEAD = 1.40                                    # head tip ahead of the neck joint J0, along the head
ZUP = Vector((0, 0, 1))


def head_dir(hy, hr):
    """Unit vector from J0 to the head tip for head yaw hy and rise hr (rise > 0 lifts the nose)."""
    return Vector((math.sin(hy) * math.cos(hr), -math.cos(hy) * math.cos(hr), math.sin(hr)))


def joints_of(p):
    J = chain(p)
    return J, J[0] + head_dir(*p['head'][:2]) * LEAD


def to_params(d, ref=None):
    """(yaw, rise) whose direction() is d, on the branch nearest ref: a segment leaning back past upright
    keeps its yaw instead of flipping round."""
    r = math.asin(max(-1.0, min(1.0, -d.z)))
    y = math.atan2(-d.x, d.y) if d.x * d.x + d.y * d.y > 1e-12 else (ref[0] if ref else 0.0)
    if ref is None:
        return y, r
    best = None
    for yy, rr in ((y, r), (y + math.pi, math.pi - r), (y + math.pi, -math.pi - r)):
        yy = ref[0] + (yy - ref[0] + math.pi) % (2 * math.pi) - math.pi
        c = abs(yy - ref[0]) + abs(rr - ref[1])
        if best is None or c < best[0]:
            best = (c, yy, rr)
    return best[1], best[2]


def _cr(p0, p1, p2, p3, u):
    """Centripetal Catmull-Rom between p1 and p2."""
    t1 = max((p1 - p0).length ** 0.5, 1e-4)
    t2 = t1 + max((p2 - p1).length ** 0.5, 1e-4)
    t3 = t2 + max((p3 - p2).length ** 0.5, 1e-4)
    t = t1 + (t2 - t1) * u
    a1 = p0 * ((t1 - t) / t1) + p1 * (t / t1)
    a2 = p1 * ((t2 - t) / (t2 - t1)) + p2 * ((t - t1) / (t2 - t1))
    a3 = p2 * ((t3 - t) / (t3 - t2)) + p3 * ((t - t2) / (t3 - t2))
    b1 = a1 * ((t2 - t) / t2) + a2 * (t / t2)
    b2 = a2 * ((t3 - t) / (t3 - t1)) + a3 * ((t - t1) / (t3 - t1))
    return b1 * ((t2 - t) / (t2 - t1)) + b2 * ((t - t1) / (t2 - t1))


class Path:
    """A smooth curve through control points, from the tail end (s = 0) to the far end of the head's run."""

    def __init__(self, ctrl, n=12):
        ctrl = [Vector(c) for c in ctrl]
        ext = [ctrl[0] * 2 - ctrl[1]] + ctrl + [ctrl[-1] * 2 - ctrl[-2]]
        self.p = []
        for i in range(1, len(ext) - 2):
            self.p += [_cr(ext[i - 1], ext[i], ext[i + 1], ext[i + 2], k / n) for k in range(n)]
        self.p.append(ctrl[-1].copy())
        self.s = [0.0]
        for a, b in zip(self.p, self.p[1:]):
            self.s.append(self.s[-1] + (b - a).length)
        self.knots = []                            # arc length of every control point
        k = 0
        for c in ctrl:
            while (self.p[k] - c).length > 1e-6:
                k += 1
            self.knots.append(self.s[k])
        self.ref, prev = [], None                  # (yaw, rise) of the path, kept continuous along it
        for k in range(len(self.p)):
            d = self.p[max(k - 1, 0)] - self.p[min(k + 1, len(self.p) - 1)]
            prev = to_params(d.normalized(), prev)
            self.ref.append(prev)

    def _k(self, s):
        lo, hi = 0, len(self.s) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if self.s[mid] <= s:
                lo = mid
            else:
                hi = mid
        return lo

    def at(self, s):
        k = self._k(s)
        u = (s - self.s[k]) / (self.s[k + 1] - self.s[k])    # outside 0..1 past the ends: straight on
        return self.p[k].lerp(self.p[k + 1], u)

    def ref_at(self, s):
        return self.ref[min(max(self._k(s), 0), len(self.ref) - 1)]

    def back(self, q, s0, length, pt):
        """Largest s below s0 whose point pt(s) is `length` from q."""
        k = self._k(s0)
        hi, lo = s0, None
        while k >= 0:
            if (pt(self.s[k]) - q).length >= length:
                lo = self.s[k]
                break
            hi = min(hi, self.s[k])
            k -= 1
        if lo is None:                             # off the start: carry on straight
            lo = hi - length - 1.0
            while (pt(lo) - q).length < length:
                lo -= length
        for _ in range(40):
            mid = (lo + hi) / 2
            if (pt(mid) - q).length >= length:
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2


def follow(path, s_lead, lift, base):
    """The body shape whose head tip is at s_lead and whose joints all lie on the path.
    lift(who, s) raises the path for one joint (who = -1 for the head tip, 0..9 for J0..J9).
    base supplies jaw, tuck and head roll."""
    def pt(who):
        return lambda s: path.at(s) + ZUP * lift(who, s)
    tip = pt(-1)(s_lead)
    J, ss = [], []
    q, sq = tip, s_lead
    for i in range(N + 1):
        s = path.back(q, sq, LEAD if i == 0 else SEGL[i], pt(i))
        q, sq = pt(i)(s), s
        J.append(q)
        ss.append(s)
    hy, hr = to_params((J[0] - tip).normalized(), path.ref_at((s_lead + ss[0]) / 2))
    segs = []
    for i in range(1, N + 1):
        y, r = to_params((J[i] - J[i - 1]).normalized(), path.ref_at((ss[i - 1] + ss[i]) / 2))
        segs.append((y, r, 0.0))
    return P(0, J[0], segs, (hy, hr, base['head'][2]), base['jaw'], base['tuck']), ss


def ride(path, run):
    """lift(who, s) that keeps each joint at its own resting height while it slides along the stretch
    of path lying on the ground (run = (s0, s1, s2, s3): ramps in over s0..s1, out over s2..s3).
    Along that stretch the path height belongs to whichever joint rests there."""
    zs = [JZ[N - k] for k in range(N + 1)]        # resting height of J9 .. J0
    s0, s1, s2, s3 = run

    def zref(s):
        ks = path.knots_j
        if s <= ks[0]:
            return zs[0]
        for (a, za), (b, zb) in zip(zip(ks, zs), zip(ks[1:], zs[1:])):
            if s <= b:
                return za + (zb - za) * (s - a) / (b - a)
        return zs[-1]

    def lift(who, s):
        w = kit.smooth((s - s0) / max(s1 - s0, 1e-6)) * (1 - kit.smooth((s - s2) / max(s3 - s2, 1e-6)))
        return w * (JZ[max(who, 0)] - zref(s)) if w > 0 else 0.0
    return lift


_PATHS = {}


def burrow_path():
    """The Idle body line, then the head's run: up, turning to its left, over and head first into a hole
    in the ice beside the front of the body."""
    if 'burrow' not in _PATHS:
        J, tip = joints_of(STANCE)
        hole = BURROW['hole']
        over = [tip + Vector(v) for v in ((0.12, -0.18, 0.90), (0.50, -0.30, 1.75), (1.20, -0.08, 2.15))] + \
               [hole + Vector(v) for v in ((-0.62, -0.50, 3.45), (-0.33, -0.27, 2.45), (-0.15, -0.12, 1.45),
                                           (-0.05, -0.04, 0.68), (0, 0, 0))]
        down, q, d = [], hole, Vector((0.30, 0.25, -1)).normalized()
        for k in range(9):                         # down through the ice, levelling out deep below
            d = (d + Vector((0.06, 0.05, 0.035))).normalized()
            q = q + d * 0.9
            down.append(q)
        tail = J[N] + (J[N] - J[N - 1]).normalized() * 0.9
        path = Path([tail] + J[::-1] + [tip] + over + down)
        path.knots_j = path.knots[1:N + 2]         # J9 .. J0
        path.tip = path.knots[N + 2]
        path.hole = path.knots[N + 2 + len(over)]
        _PATHS['burrow'] = path
    return _PATHS['burrow']


BURROW = dict(hole=Vector((2.15, -3.05, 0.0)), sink=1.15)     # sink: how far J9 ends beyond the hole


def burrow_pose(rig, t):
    """Rear up, arc the front over and dive head first into the ice; every segment follows the head
    down the same hole."""
    time = t * BURROW_N / FPS
    path = burrow_path()
    if 'burrow_end' not in _PATHS:              # head-tip travel that leaves J9 `sink` beyond the hole
        lift = ride(path, (path.knots_j[0] - 1, path.knots_j[0], path.knots_j[N - 4], path.knots_j[N - 3]))
        s_end = path.tip + path.hole + BURROW['sink'] - path.knots_j[0]
        for _ in range(6):
            _, ss = follow(path, s_end, lift, STANCE)
            s_end += path.hole + BURROW['sink'] - ss[N]
        _PATHS['burrow_end'] = (s_end, lift)
    s_end, lift = _PATHS['burrow_end']
    # the path places the body; these keys only give the jaw, the tucked claws and the head roll
    wind = mod(STANCE, head=(0, 0.45, 0), jaw=0.35, tuck=0.8)
    over = mod(STANCE, head=(0, -1.25, 0), jaw=0.15, tuck=1.0)
    under = mod(STANCE, head=(0, -1.50, 0), jaw=0.0, tuck=1.0)
    base = keyed([(0, STANCE), (0.30, wind), (0.54, over), (BURROW_N / FPS, under)], time)
    u = time / (BURROW_N / FPS)
    e = u * u * (2 - u)                          # gathers speed, still diving at the end
    p, _ = follow(path, path.tip + (s_end - path.tip) * e, lift, base)
    return shape_pose(rig, p, time, paddle=0.6, label='Burrow')


ERUPT = dict(hole=0.95, rise=2.0, under=0.55)   # hole: beyond J9 along the tail; rise: height of the burst arc;
                                                # under: how far down the shaft the head tip starts


def erupt_shapes():
    zero = {1: 0, 2: 0, 3: 0, 4: 0}
    tall = mod(STANCE, rises={1: 1.75, 2: 1.62, 3: 1.52, 4: 1.42}, yaws=zero, head=(0, 1.10, 0), jaw=0.45, tuck=0.9)
    peak = mod(tall, rises={1: 1.55, 2: 1.60, 3: 1.50, 4: 1.40}, head=(0, 0.60, 0), jaw=1.0)
    slam = mod(STANCE, rises={1: -0.74, 2: -0.10, 3: 0.75, 4: 1.15}, yaws=zero, head=(0, -0.95, 0), jaw=0.0, tuck=0.5,
               dA=(0, -0.20, 0))
    buried = mod(tall, jaw=0.0, tuck=1.0)
    return buried, tall, peak, slam


def erupt_path():
    """Up out of a hole just past the tail end, along the line the tail and body will lie on, and up
    into the reared column of the peak pose."""
    if 'erupt' not in _PATHS:
        _, _, peak, _ = erupt_shapes()
        J, tip = joints_of(peak)
        out = J[N] - J[N - 1]
        out.z = 0
        out.normalize()
        hole = J[N] + out * ERUPT['hole']
        hole.z = 0.0
        tunnel, q = [], hole
        for k in range(15):                        # the shaft it comes up, steepening with depth
            a = math.radians(min(48 + 5 * k, 80))
            q = q + (out * math.cos(a) - ZUP * math.sin(a)) * 0.8
            tunnel.append(q)
        path = Path(tunnel[::-1] + [hole] + J[::-1] + [tip])
        path.hole = path.knots[len(tunnel)]
        path.knots_j = path.knots[len(tunnel) + 1:len(tunnel) + N + 2]
        path.tip = path.knots[-1]
        _PATHS['erupt'] = path
    return _PATHS['erupt']


def erupt_pose(rig, t):
    """Bursts up out of the ice head first, the body pouring out of the same hole after it along the
    line it will lie on, rears up tall, arcs over and slams the head down, then settles into Idle."""
    time = t * ERUPT_N / FPS
    buried, tall, peak, slam = erupt_shapes()
    t_peak = 0.54
    if time >= t_peak:
        keys = [(t_peak, peak), (ERUPT_HIT / FPS, slam), (ERUPT_N / FPS, STANCE)]
        return shape_pose(rig, keyed(keys, time), time, paddle=0.7, label='Erupt')
    path = erupt_path()
    ks = path.knots_j
    on_ground = ride(path, (path.hole, path.hole + 0.5, ks[N - 4], ks[N - 3]))
    s_hole = path.hole
    arc = ERUPT['rise'] * (1 - kit.smooth((time - 0.10) / 0.34))

    def lift(who, s):
        return on_ground(who, s) + arc * kit.smooth((s - s_hole) / 1.8)
    u = time / t_peak
    e = 1.2 * u + 0.6 * u * u - 0.8 * u ** 3      # bursts out fast, slows into the reared pose
    s0 = s_hole - ERUPT['under']
    base = keyed([(0, buried), (0.42, tall), (t_peak, peak)], time)
    p, _ = follow(path, s0 + (path.tip - s0) * e, lift, base)
    return shape_pose(rig, p, time, paddle=0.7, label='Erupt')


def dead_params():
    """Lying flat on the ground in a loose curve, rolled a little onto its side."""
    yaws = [-0.62, -0.46, -0.28, -0.12] + COIL
    rolls = [0.30, 0.30, 0.26, 0.20, 0.14, 0.10, 0.06, 0.03, 0.0]
    zs = []
    for j in range(N + 1):
        r = rolls[min(j, N - 1)]
        zs.append(math.sqrt((JH[j] * math.cos(r)) ** 2 + (JW[j] * math.sin(r)) ** 2) + 0.03)
    segs = []
    for i in range(1, N + 1):
        segs.append((yaws[i - 1], math.asin(max(-1, min(1, (zs[i - 1] - zs[i]) / SEGL[i]))), rolls[i - 1]))
    return P(4, (0.0, JY[4], zs[4]), segs, (-0.75, 0.02, 0.45), 0.30, 0.0)


DEAD = dead_params()


def death_pose(rig, t):
    """Recoils with the jaws wide, sways, topples sideways and lies still."""
    time = t * DEATH_N / FPS
    recoil = mod(STANCE, rises={1: 1.00, 2: 1.32, 3: 1.02, 4: 0.50}, yaws={1: 0.18, 2: 0.14, 3: 0.08, 4: 0.03},
                 head=(0.25, 0.55, 0.20), jaw=0.95, tuck=0.8)
    sway = mod(STANCE, rises={1: 0.40, 2: 0.72, 3: 0.62, 4: 0.30}, yaws={1: -0.50, 2: -0.40, 3: -0.24, 4: -0.10},
               rolls={1: 0.20, 2: 0.18, 3: 0.12}, head=(-0.60, -0.20, 0.40), jaw=0.60, tuck=0.6)
    impact = mod(DEAD, dA=(0, 0, 0.10))
    bounce = mod(DEAD, rises={1: DEAD['segs'][0][1] + 0.10, 2: DEAD['segs'][1][1] + 0.06}, head=(-0.70, 0.10, 0.40),
                 jaw=0.7)
    keys = [(0, STANCE), (0.30, recoil), (0.78, sway), (1.22, impact), (1.42, bounce), (1.75, DEAD), (DEATH_N / FPS, DEAD)]
    p = keyed(keys, time)
    g = kit.smooth((time - 0.85) / 0.45)
    return shape_pose(rig, p, time * 0.4, paddle=0.6 * (1 - g), ground=g, splay=g, label='Death')


def animate(arm):
    rig = kit.Rig(arm)
    arm.animation_data_create()
    actions = {}
    for name, n, fn in (('Idle', 96, lambda t: idle_pose(rig, t)),
                        ('Spray', SPRAY_N, lambda t: spray_pose(rig, t)),
                        ('Roar', ROAR_N, lambda t: roar_pose(rig, t)),
                        ('Burrow', BURROW_N, lambda t: burrow_pose(rig, t)),
                        ('Erupt', ERUPT_N, lambda t: erupt_pose(rig, t)),
                        ('Death', DEATH_N, lambda t: death_pose(rig, t)),
                        ('Walk', WALK['frames'], lambda t: walk_pose(rig, t))):
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        arm.animation_data.action = act
        rig._lastq = {}
        for fr in range(n + 1):
            rig.key(fn(fr / n), fr + 1)
        act['speed'] = WALK['speed'] if name == 'Walk' else 0.0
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
            _, _, contact = foot_state(WALK['steps'] * fr / n + PHASE[name])
            if contact:
                worst_slide = max(worst_slide, abs((y - toe.y) - contact[1]), abs(toe.z))
    return worst_slide * 100, worst_sink * 100


POSE_SHOTS = [('Spray', SPRAY_HIT / SPRAY_N), ('Roar', 0.5), ('Burrow', 0.5), ('Erupt', 0.4), ('Death', 1.0)]
