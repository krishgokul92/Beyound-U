# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Six-legged jungle pack hunter: slim cat-lizard, raised S-neck, four-petal flower jaw, stilt legs
tucked under the body, leaf frills down the spine, whip tail with a leaf tip.
Rig, Idle, Walk, Run, Attack and Death."""
import math

import bpy
from mathutils import Matrix, Vector

import kit
from kit import Rx, Ry, Rz, S, T

C = dict(violet='#5A2E8C', violet_lt='#7648A6', violet_dk='#402264', plum='#3A1C40', plum_dk='#2E2230',
         belly='#8A62A4', leaf='#1E5C3A', leaf_lt='#2F8450', leaf_dk='#18482E', mouth='#EBCDC2', tooth='#EAD6AE',
         glow='#E23ACB')

PAIRS = {1: -0.27, 2: 0.0, 3: 0.26}           # leg pair -> hip Y (1 = front)
HIP_X = {1: 0.075, 2: 0.07, 3: 0.075}
FOOT_X = {1: 0.105, 2: 0.175, 3: 0.115}       # legs stay under the body; the middle pair steps a little wider
BIAS = {1: -0.09, 2: 0.0, 3: 0.10}            # foot Y relative to its hip
POLE = {1: (0.22, 1.0, 0.0), 2: (0.50, 1.0, 0.0), 3: (0.22, 1.0, 0.0)}     # knees point back and a little out
HIP_Z = 0.62
L1, L2 = 0.34, 0.42                           # the shin runs to a point: the leg stands on its tip
PARENT = {1: 'chest', 2: 'spine', 3: 'hips'}
REVIEW = dict(size=2.35, target_z=0.50)

BODY = [  # Y, centre Z, half width, half height: deep chest, tucked waist
    (-0.40, 0.690, 0.060, 0.070), (-0.30, 0.675, 0.115, 0.135), (-0.14, 0.665, 0.115, 0.130), (0.02, 0.665, 0.090, 0.100),
    (0.16, 0.665, 0.100, 0.110), (0.28, 0.660, 0.090, 0.100), (0.38, 0.655, 0.055, 0.060)]
N0 = Vector((0, -0.33, 0.72))                 # neck base
HEAD_P = Vector((0, -0.52, 1.10))             # head pivot, held high
NLEN = (N0 - HEAD_P).length
NDIR = (N0 - HEAD_P) / NLEN
NMID = HEAD_P + NDIR * (NLEN * 0.5)
SPINE_M = Rx(-math.pi / 2)                    # loft axis -> +Y
NECK_M = T(HEAD_P) @ Rx(-math.atan2(-NDIR.z, NDIR.y)) @ SPINE_M      # loft axis runs from the head down to the chest
NECK = [  # loft: throat offset, distance from the head, half width, half height (a gentle S)
    (0.0, -0.05, 0.048, 0.052), (-0.022, 0.27 * NLEN, 0.050, 0.056), (0.026, 0.62 * NLEN, 0.058, 0.066),
    (0.0, 0.95 * NLEN, 0.078, 0.088), (0.0, NLEN + 0.08, 0.080, 0.090)]
HEAD_M = T(HEAD_P) @ Rx(0.30)
SKULL = [(-0.125, 0.0, 0.048, 0.048), (-0.06, 0.0, 0.076, 0.072), (0.02, 0.006, 0.080, 0.076), (0.085, 0.0, 0.052, 0.054)]
PETAL = {'U': 0.0, 'L': math.pi / 2, 'D': math.pi, 'R': -math.pi / 2}       # angle round the muzzle
PETAL_S = {'U': (1.0, 1.0, 1.0), 'D': (1.05, 1.10, 1.08), 'L': (0.95, 0.93, 0.95), 'R': (0.95, 0.93, 0.95)}
HINGE = Vector((0, -0.07, 0.035))
NOSE = HEAD_M @ Vector((0, -0.33 * 1.10, 0))
TAIL = [(0.30, 0.660, 0.070), (0.42, 0.635, 0.052), (0.55, 0.612, 0.040), (0.67, 0.612, 0.032), (0.765, 0.634, 0.026)]
TAIL_TIP = Vector((0, 0.833, 0.668))
FRILL_Z = 0.775                               # the line the back frills sway about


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


def band8(i, k):
    if k == 5:
        return C['plum']
    if k in (4, 6):
        return C['violet_dk'] if i % 2 == 0 else C['violet']
    if k == 1:
        return C['belly']
    return C['violet'] if k in (3, 7) else C['violet_lt']


def band6(i, k):
    if k == 4:
        return C['plum']
    if k in (3, 5):
        return C['violet_dk'] if i % 2 == 0 else C['violet']
    return C['belly'] if k == 1 else C['violet_lt']


def blend(stops, x):
    if x <= stops[0][0]:
        return {stops[0][1]: 1}
    for (x0, b0), (x1, b1) in zip(stops, stops[1:]):
        if x <= x1:
            t = (x - x0) / (x1 - x0)
            return {b0: 1 - t, b1: t}
    return {stops[-1][1]: 1}


def body_weights(co):
    return blend([(PAIRS[1], 'chest'), (0.0, 'spine'), (PAIRS[3], 'hips')], co.y)


def body_bone(y):
    return max(body_weights(Vector((0, y, 0))).items(), key=lambda kv: kv[1])[0]


def neck_weights(co):
    return blend([(0.0, 'head'), (0.28, 'neck2'), (0.65, 'neck1'), (1.0, 'chest')], (co - HEAD_P).dot(NDIR) / NLEN)


def tail_weights(co):
    return blend([(TAIL[0][0], 'hips'), (TAIL[1][0], 'tail1'), (TAIL[2][0], 'tail2'), (TAIL[3][0], 'tail3')], co.y)


# ---------------------------------------------------------------- legs: 2 bones aimed with a pole

def _frame(u, n):
    e1 = u.normalized()
    e3 = e1.cross(n).normalized()
    return Matrix((e1, n, e3)).transposed().to_4x4()


CANON = _frame(Vector((0, 0, -1)), Vector((0, 1, 0)))       # a bone hanging straight down


def solve_leg(hip, tip, pole):
    """Knee, reached tip, thigh frame, shin frame, reachable."""
    d = tip - hip
    d0 = d.length
    dd = min(max(d0, abs(L1 - L2) + 1e-4), L1 + L2 - 1e-4)
    along = d / d0
    a = math.acos(max(-1, min(1, (L1 * L1 + dd * dd - L2 * L2) / (2 * L1 * dd))))
    perp = pole - along * pole.dot(along)
    perp.normalize()
    knee = hip + along * (L1 * math.cos(a)) + perp * (L1 * math.sin(a))
    end = hip + along * dd
    n = along.cross(perp).normalized()
    return knee, end, _frame(knee - hip, n), _frame(end - knee, n), d0 <= L1 + L2


def leg_names():
    for p in PAIRS:
        for s, S_ in ((1, 'L'), (-1, 'R')):
            yield p, s, S_ + str(p)


def pole_of(p, s):
    x, y, z = POLE[p]
    return Vector((s * x, y, z))


def stance_target(p, s):
    return Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p], 0.0))


def rest_leg(p, s):
    hip = Vector((s * HIP_X[p], PAIRS[p], HIP_Z))
    knee, tip, Ft, Fs, _ = solve_leg(hip, stance_target(p, s), pole_of(p, s))
    return hip, knee, tip, Ft, Fs


REST = {n: rest_leg(p, s) for p, s, n in leg_names()}


def frill(b, M, ln, h, bone, tip_bone=None, th=0.022, sink=0.035):
    """A leaf blade standing on M's origin: up is +Z, swept back along +Y. The upper part can follow tip_bone."""
    pts = [(sx * th, y * ln, -sink) for sx in (-1, 1) for y in (-0.16, 0.16)]          # narrow stem
    pts += [(sx * th, 0.04 * ln, 0.42 * h) for sx in (-1, 1)]                           # midrib
    pts += [(0, -0.50 * ln, 0.40 * h), (0, 0.56 * ln, 0.46 * h), (0, 0.30 * ln, h)]     # wide belly, pointed tip
    o = M.translation.copy()
    part = b.hull(pts, lambda f: C['leaf_lt'] if (f.calc_center_median() - o).length > 0.52 * h else C['leaf'], m=M, bone=bone)
    if tip_bone:
        Mi = M.inverted()
        b.weight(part, lambda co: (lambda t: {bone: 1 - t, tip_bone: t})(kit.smooth((Mi @ co).z / (0.42 * h))))
    return part


BACK_FRILLS = [  # Y, length, height, sway bone
    (-0.33, 0.20, 0.19, 'frill.C'), (-0.20, 0.24, 0.25, 'frill.C'), (-0.07, 0.21, 0.20, 'frill.S'),
    (0.05, 0.17, 0.15, 'frill.S'), (0.16, 0.20, 0.19, 'frill.H'), (0.27, 0.16, 0.14, 'frill.H')]
COLLAR = [(0.0, 0.19, 0.18), (0.95, 0.16, 0.15), (-0.95, 0.16, 0.15)]       # roll round the head, length, height


def build(collection):
    b = kit.Builder('Lurker', seed=23)

    # ------------------------------------------------ body
    body = b.loft(along_y(BODY), C['violet'], band=band8, m=SPINE_M)
    b.weight(body, body_weights)
    for y, ln, h, sway in BACK_FRILLS:
        frill(b, T(0, y, top_z(y) - 0.012) @ Rx(-0.42), ln, h, body_bone(y), sway)       # leaning back, overlapping
    for s in (-1, 1):
        for y, sz in ((-0.325, 0.036), (-0.235, 0.050), (-0.14, 0.044), (-0.05, 0.036), (0.04, 0.032), (0.125, 0.038),
                      (0.21, 0.034), (0.29, 0.028)):
            zc, hw, hh = ring_at(BODY, y)                     # glowing spots along the flank
            b.box((s * (hw * 0.924 - 0.006), y, zc + 0.012), (0.034, sz, sz), C['glow'], mat='glow_magenta',
                  rot=Rx(math.pi / 4), bone=body_bone(y))

    # ------------------------------------------------ neck
    neck = b.loft([(0, yo, d, rx, ry) for yo, d, rx, ry in NECK], C['violet'], sides=6, phase=0.0, band=band6, m=NECK_M)
    b.weight(neck, neck_weights)
    for i, ln, h, bone in ((1, 0.15, 0.13, 'neck2'), (2, 0.17, 0.15, 'neck1')):
        yo, d, rx, ry = NECK[i]
        frill(b, NECK_M @ T(0, yo - ry * 0.866 + 0.014, d) @ Rx(math.pi / 2 - 0.35), ln, h, bone)

    # ------------------------------------------------ head: a short skull and four jaw petals
    with b.at(HEAD_M, bone='head'):
        b.loft(along_y(SKULL), C['mouth'], m=SPINE_M,
               band=lambda i, k: C['plum'] if k == 5 else C['violet_dk'] if k in (4, 6) else C['belly'] if k == 1 else C['violet'])
        for s in (-1, 1):                                     # eye stripes
            b.box((s * (0.078 * 0.924 - 0.008), -0.018, 0.022), (0.034, 0.125, 0.026), C['glow'], mat='glow_magenta',
                  rot=Rx(-0.30))
    for roll, ln, h in COLLAR:                                # leaf collar behind the head
        frill(b, HEAD_M @ T(0, 0.035, 0) @ Ry(roll) @ T(0, 0, 0.060) @ Rx(-0.35), ln, h, 'head', 'frill.N', sink=0.04)
    for name, ang in PETAL.items():
        M = HEAD_M @ Ry(ang) @ S(*PETAL_S[name])
        out = (M.to_3x3() @ Vector((0, 0, 1))).normalized()
        fwd = (M.to_3x3() @ Vector((0, -1, 0))).normalized()
        tip = M @ Vector((0, -0.33, 0.004))

        def colour(f, out=out, tip=tip):
            if f.normal.dot(out) < -0.25:
                return C['mouth']
            if (f.calc_center_median() - tip).length < 0.115:
                return C['plum_dk']
            return C['violet_dk'] if abs(f.normal.dot(out)) < 0.75 else C['violet']
        with b.at(M, bone='jaw.' + name):
            b.hull([(sx * 0.050, -0.045, 0.062) for sx in (-1, 1)] + [(sx * 0.030, -0.045, 0.012) for sx in (-1, 1)]
                   + [(sx * 0.053, -0.17, 0.056) for sx in (-1, 1)] + [(sx * 0.032, -0.17, 0.010) for sx in (-1, 1)]
                   + [(0, -0.15, 0.076), (0, -0.33, 0.004)], colour)
            for sx in (-1, 1):                                # a fang on each edge
                b.hull([(sx * 0.024 + dx, -0.225 + dy, 0.022) for dx in (-0.011, 0.011) for dy in (-0.016, 0.016)]
                       + [(sx * 0.020, -0.23, -0.030)], C['tooth'])

    # ------------------------------------------------ whip tail with a leaf at the tip
    tail = b.loft(along_y([(y, z, r, r) for y, z, r in TAIL]), C['violet'], sides=6, phase=0.0, band=band6, m=SPINE_M)
    b.weight(tail, tail_weights)
    with b.at(bone='tail3'):
        b.hull([(sx * 0.018, 0.72, z) for sx in (-1, 1) for z in (0.612, 0.644)]
               + [(sx * 0.066, 0.78, 0.650) for sx in (-1, 1)] + [(0, 0.775, 0.672), (0, 0.775, 0.632), tuple(TAIL_TIP)],
               lambda f: C['leaf_lt'] if f.calc_center_median().y > 0.79 else C['leaf'])

    # ------------------------------------------------ six stilt legs
    for p, s, n in leg_names():
        hip, knee, tip, Ft, Fs = REST[n]
        with b.at(T(hip) @ Ft @ CANON.inverted(), bone='thigh.' + n):
            b.loft([(0, 0, -L1 - 0.01, 0.036, 0.042), (0, 0, -0.15, 0.050, 0.062), (0, 0, 0.055, 0.046, 0.058)], C['violet'],
                   sides=6, band=lambda i, k: C['violet_dk'] if i == 0 else None)
        with b.at(T(knee) @ Fs @ CANON.inverted(), bone='shin.' + n):
            b.ball((0, 0, 0), 0.052, C['plum'], sides=6, rings=3)
            b.loft([(0, 0, -L2, 0, 0), (0, 0, -L2 + 0.085, 0.026, 0.030), (0, 0, -0.20, 0.031, 0.036), (0, 0, 0.0, 0.038, 0.044)],
                   C['plum'], sides=6, band=lambda i, k: C['tooth'] if i == 0 else C['plum_dk'] if i == 1 else None)
            b.hull([(dx, 0.0, z) for dx in (-0.020, 0.020) for z in (-0.03, 0.05)] + [(0, 0.045, 0.01), (0, 0.105, 0.085)],
                   lambda f: C['leaf_lt'] if f.calc_center_median().y > 0.05 else C['leaf'])       # leaf spur on the knee

    mesh = b.finish(collection, ao=0.65, fade=0.20)

    bones = [
        ('root', (0, 0, 0), (0, 0.3, 0), None),
        ('spine', (0, 0.10, 0.665), (0, -0.10, 0.665), 'root'),
        ('chest', (0, -0.10, 0.665), (0, -0.33, 0.68), 'spine'),
        ('hips', (0, 0.10, 0.665), (0, 0.33, 0.66), 'spine'),
        ('neck1', N0, NMID, 'chest'),
        ('neck2', NMID, HEAD_P, 'neck1'),
        ('head', HEAD_P, HEAD_M @ Vector((0, -0.12, 0)), 'neck2'),
        ('frill.N', HEAD_M @ Vector((0, 0.05, 0.03)), HEAD_M @ Vector((0, 0.12, 0.18)), 'head'),
        ('frill.C', (0, -0.25, FRILL_Z), (0, -0.25, FRILL_Z + 0.18), 'chest'),
        ('frill.S', (0, 0.0, FRILL_Z - 0.02), (0, 0.0, FRILL_Z + 0.14), 'spine'),
        ('frill.H', (0, 0.22, FRILL_Z - 0.02), (0, 0.22, FRILL_Z + 0.14), 'hips'),
        ('tail1', (0, 0.36, 0.648), (0, 0.48, 0.624), 'hips'),
        ('tail2', (0, 0.48, 0.624), (0, 0.61, 0.612), 'tail1'),
        ('tail3', (0, 0.61, 0.612), TAIL_TIP, 'tail2'),
    ]
    for name, ang in PETAL.items():
        M = HEAD_M @ Ry(ang) @ S(*PETAL_S[name])
        bones.append(('jaw.' + name, M @ HINGE, M @ Vector((0, -0.33, 0.004)), 'head'))
    for p, s, n in leg_names():
        hip, knee, tip, _, _ = REST[n]
        bones += [('thigh.' + n, hip, knee, PARENT[p]), ('shin.' + n, knee, tip, 'thigh.' + n)]
    arm = kit.make_armature('LurkerRig', bones, collection)
    kit.skin(mesh, arm)
    return arm, mesh


# =============================================================== animation

FPS = 24
WALK = dict(frames=12, stride=0.341, duty=0.62, drop=0.12, lift=0.075)
WALK['speed'] = WALK['stride'] / (WALK['duty'] * WALK['frames'] / FPS)
PHASE = {'L3': 0.0, 'L2': 0.30, 'L1': 0.60, 'R3': 0.5, 'R2': 0.80, 'R1': 0.10}    # wave runs back to front
RUN = dict(frames=8, stride=0.50, duty=0.30, drop=0.10, lift=0.16)
RUN['speed'] = RUN['stride'] / (RUN['duty'] * RUN['frames'] / FPS)
BOUND = {'L3': 0.0, 'R3': 0.04, 'L2': 0.10, 'R2': 0.14, 'L1': 0.20, 'R1': 0.24}   # pairs land together, back to front


def foot_state(phase, w=WALK):
    """(forward offset, height) of a leg tip, and where it must be on the ground (or None in the air)."""
    S_, duty = w['stride'], w['duty']
    phase %= 1.0
    if phase < duty:
        f = S_ / 2 * (1 - 2 * phase / duty)
        return (f, 0.0), f
    v = (phase - duty) / (1 - duty)
    return (-S_ / 2 + S_ * kit.smooth(v), w['lift'] * math.sin(math.pi * v) ** 1.3), None


def carried(rig, world, bone, p):
    """Where a rest-pose point goes when it rides on a bone."""
    return world[bone] @ rig.rest[bone].inverted() @ Vector(p)


def legs(rig, pose, targets, label=''):
    """targets: name -> (tip, pole or None). Solves every leg onto its target."""
    world = rig.fk(pose)
    for p, s, n in leg_names():
        tip, pole = targets[n]
        _, _, _, Ft0, Fs0 = REST[n]
        hip = world['thigh.' + n].translation
        _, _, Ft, Fs, ok = solve_leg(hip, tip, pole or pole_of(p, s))
        Wt, Ws = Ft @ Ft0.inverted(), Fs @ Fs0.inverted()
        pose['thigh.' + n] = (rig.delta(world, PARENT[p]).inverted() @ Wt, None)
        pose['shin.' + n] = (Wt.inverted() @ Ws, None)
        if not ok:
            print('  leg %s overstretched in %s' % (n, label))
    return pose


def planted():
    return {n: (stance_target(p, s), None) for p, s, n in leg_names()}


def jaws(pose, a, only=None):
    """Open the four petals by angle a (or a dict of angles)."""
    for name, ang in PETAL.items():
        R = (HEAD_M @ Ry(ang)).to_3x3().to_4x4()
        v = a[name] if isinstance(a, dict) else a
        pose['jaw.' + name] = (R @ Rx(-v) @ R.inverted(), None)


def ripple(pose, a, amp, flare=0.0):
    pose['frill.C'] = (Ry(amp * math.sin(a)), None)
    pose['frill.S'] = (Ry(amp * math.sin(a - 1.4)), None)
    pose['frill.H'] = (Ry(amp * math.sin(a - 2.8)), None)
    pose['frill.N'] = (Rx(-flare) @ Ry(amp * 0.6 * math.sin(a + 1.4)), None)


def walk_pose(rig, t):
    a = 2 * math.pi * t
    w = WALK
    pose = {
        'spine': (Ry(0.025 * math.sin(a)) @ Rx(0.04), Vector((0.012 * math.sin(a), 0, -w['drop'] + 0.008 * math.cos(2 * a + 0.6)))),
        'chest': (Rz(0.08 * math.sin(a + 0.4)), None),
        'hips': (Rz(-0.08 * math.sin(a + 0.4)), None),
        'neck1': (Rz(-0.05 * math.sin(a + 0.4)) @ Rx(0.42 + 0.03 * math.sin(2 * a)), None),      # head carried low and forward
        'neck2': (Rz(-0.04 * math.sin(a)) @ Rx(-0.10), None),
        'head': (Rz(-0.03 * math.sin(a - 0.3)) @ Rx(-0.34 - 0.03 * math.sin(2 * a)), None),
        'tail1': (Rz(0.10 * math.sin(a - 0.9)) @ Rx(0.02 * math.sin(2 * a)), None),
        'tail2': (Rz(0.18 * math.sin(a - 1.8)), None),
        'tail3': (Rz(0.26 * math.sin(a - 2.7)), None),
    }
    jaws(pose, 0.05 + 0.03 * math.sin(a))
    ripple(pose, a - 0.6, 0.14)
    targets = {}
    for p, s, n in leg_names():
        (f, z), _ = foot_state(t + PHASE[n], w)
        targets[n] = (stance_target(p, s) + Vector((0, -f, z)), None)
    return legs(rig, pose, targets, 'Walk')


def run_pose(rig, t):
    """Bounding sprint: the back folds as the legs gather and stretches as they push off."""
    a = 2 * math.pi * t
    w = RUN
    arch = math.sin(a - 0.5)                           # +1 = stretched out in the air
    pose = {
        'spine': (Rx(0.07 * math.sin(a + 0.9)), Vector((0, 0, -w['drop'] + 0.045 * math.sin(a - 1.3)))),
        'chest': (Rx(-0.13 * arch), None),
        'hips': (Rx(0.13 * arch), None),
        'neck1': (Rx(0.62 + 0.08 * arch), None),
        'neck2': (Rx(0.05 - 0.05 * arch), None),
        'head': (Rx(-0.62 - 0.07 * math.sin(a + 0.9)), None),
        'tail1': (Rx(0.10 + 0.10 * math.sin(a - 1.0)), None),
        'tail2': (Rx(0.08 + 0.14 * math.sin(a - 1.9)), None),
        'tail3': (Rx(0.06 + 0.18 * math.sin(a - 2.8)), None),
    }
    jaws(pose, 0.10 + 0.05 * math.sin(a))
    ripple(pose, a, 0.10, flare=-0.25)                 # frills swept flat by the wind
    for k in ('frill.C', 'frill.S', 'frill.H'):
        pose[k] = (pose[k][0] @ Rx(-0.22), None)
    targets = {}
    for p, s, n in leg_names():
        (f, z), _ = foot_state(t + BOUND[n], w)
        targets[n] = (stance_target(p, s) + Vector((0, -f, z)), None)
    return legs(rig, pose, targets, 'Run')


IDLE_DROP = 0.17


def idle_pose(rig, t):
    a = 2 * math.pi * t
    pose = {
        'spine': (Rx(0.03), Vector((0, 0.01 * math.sin(a), -IDLE_DROP + 0.010 * math.sin(2 * a)))),
        'chest': (Rz(0.05 * math.sin(a)) @ Rx(0.03 * math.sin(2 * a)), None),
        'hips': (Rz(-0.03 * math.sin(a)), None),
        'neck1': (Rz(0.30 * math.sin(a)) @ Rx(0.12 + 0.10 * math.sin(2 * a + 0.8)), None),
        'neck2': (Rz(0.30 * math.sin(a - 1.1)) @ Rx(-0.06 * math.sin(2 * a + 0.2)), None),
        'head': (Rz(-0.38 * math.sin(a - 0.5)) @ Rx(-0.10 - 0.06 * math.sin(2 * a + 0.8)), None),
        'tail1': (Rz(0.10 * math.sin(a + 0.4)) @ Rx(-0.04 * math.sin(2 * a)), None),
        'tail2': (Rz(0.20 * math.sin(a - 0.5)), None),
        'tail3': (Rz(0.32 * math.sin(a - 1.4)) @ Rx(0.08 * math.sin(2 * a - 1.0)), None),
    }
    jaws(pose, 0.035 + 0.03 * math.sin(2 * a - 0.6))
    ripple(pose, 3 * a, 0.24, flare=0.10 * math.sin(2 * a))
    return legs(rig, pose, planted(), 'Idle')


def curve(t, pts):
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * kit.smooth((t - t0) / (t1 - t0))
    return pts[-1][1]


ATTACK = dict(lunge=0.38, n1=0.80, n2=0.12, head=-0.96, gape=1.15)


def attack_pose(rig, t):
    """Neck coils back, whips forward with the four petals spread, snaps shut, returns. Feet stay planted."""
    A = ATTACK
    y = curve(t, [(0, 0), (0.27, 0.07), (0.50, -A['lunge']), (0.66, -A['lunge']), (1, 0)])
    z = curve(t, [(0, 0), (0.27, -0.07), (0.50, -0.11), (0.66, -0.11), (1, 0)])
    n1 = curve(t, [(0, 0), (0.27, -0.50), (0.50, A['n1']), (0.66, A['n1']), (1, 0)])        # positive = forward and down
    n2 = curve(t, [(0, 0), (0.27, 0.62), (0.50, A['n2']), (0.66, A['n2']), (1, 0)])
    head = curve(t, [(0, 0), (0.27, 0.10), (0.50, A['head']), (0.66, A['head'] + 0.06), (1, 0)])
    gape = curve(t, [(0, 0), (0.20, 0.15), (0.46, A['gape']), (0.54, A['gape']), (0.64, 0.0), (1, 0)])
    pitch = curve(t, [(0, 0), (0.27, -0.06), (0.50, 0.10), (0.66, 0.08), (1, 0)])
    tail = curve(t, [(0, 0), (0.27, -0.18), (0.50, 0.28), (0.70, 0.10), (1, 0)])            # positive = raised
    flare = curve(t, [(0, 0), (0.27, 0.15), (0.50, 0.75), (0.66, 0.55), (1, 0)])
    pose = {
        'spine': (Rx(pitch), Vector((0, y, z))),
        'chest': (Rx(pitch * 0.6), None),
        'hips': (Rx(-pitch * 0.5), None),
        'neck1': (Rx(n1), None),
        'neck2': (Rx(n2), None),
        'head': (Rx(head), None),
    }
    for i in (1, 2, 3):
        pose['tail%d' % i] = (Rx(tail * (0.6 + 0.2 * i)), None)
    jaws(pose, gape)
    ripple(pose, 0.0, 0.0, flare=flare)
    for k in ('frill.C', 'frill.S', 'frill.H'):
        pose[k] = (Rx(-0.30 * flare), None)
    return legs(rig, pose, planted(), 'Attack')


DEATH = dict(roll=1.50, drop=-0.52, shift=0.10)
SKIN = {}                                           # rest vertices and weights, for keeping the corpse on the ground


def lowest(rig, pose):
    """Lowest point of the skinned mesh in a pose."""
    world = rig.fk(pose)
    M = {n: world[n] @ rig.rest[n].inverted() for n in world}
    low = 9.0
    for co, ws in SKIN['verts']:
        z = sum(w * (M[n] @ co).z for n, w in ws)
        low = min(low, z)
    return low


def death_pose(rig, t):
    """Legs give way, the body drops and rolls onto its left side, then curls up nose to tail."""
    D = DEATH
    r = kit.smooth((t - 0.12) / 0.50)
    z0 = curve(t, [(0, 0), (0.08, 0.015), (0.42, D['drop'] + 0.03), (0.56, D['drop'] + 0.07), (0.74, D['drop']), (1, D['drop'])])
    c = kit.smooth((t - 0.30) / 0.60)                  # the curl
    sag = math.sin(math.pi * kit.smooth(t / 0.5)) * (1 - c)
    e = kit.smooth((t - 0.04) / 0.42)
    g = kit.smooth(t / 0.3)
    settle = kit.smooth((t - 0.50) / 0.25)

    def make(z):
        pose = {
            'spine': (Ry(D['roll'] * r), Vector((D['shift'] * r, 0, z))),
            'chest': (Rx(0.50 * c), None),
            'hips': (Rx(-0.55 * c), None),
            'neck1': (Rx(-0.30 * sag + 0.85 * c), None),
            'neck2': (Rx(0.60 * c), None),
            'head': (Rx(0.20 * sag + 0.40 * c), None),
            'tail1': (Rx(0.25 * sag - 0.60 * c), None),
            'tail2': (Rx(0.30 * sag - 0.75 * c), None),
            'tail3': (Rx(0.30 * sag - 0.85 * c), None),
        }
        jaws(pose, {'U': 0.30 * g, 'D': 0.42 * g, 'L': 0.0, 'R': 0.34 * g})
        ripple(pose, 0.0, 0.0, flare=-0.30 * c)
        for k in ('frill.C', 'frill.S', 'frill.H'):
            pose[k] = (Rx(-0.25 * c), None)
        world = rig.fk(pose)
        targets = {}
        for p, s, n in leg_names():
            # limp legs: the lower ones lie along the ground, the upper ones droop across them
            local = (0.10, PAIRS[p] * 0.80 - 0.02, HIP_Z - (0.44 if s > 0 else 0.54))
            fold = carried(rig, world, PARENT[p], local)
            R = rig.delta(world, PARENT[p]).to_3x3()
            pole = pole_of(p, s).lerp(R @ Vector((-0.12 if s > 0 else -0.30, 1.0, 0.15)), e)
            targets[n] = (stance_target(p, s).lerp(fold, e), pole)
        return legs(rig, pose, targets, 'Death')
    z = z0
    pose = make(z)
    for _ in range(4):                                 # never under the ground, and at rest exactly on it
        low = lowest(rig, pose)
        fix = -low if low < 0 else -low * settle
        if abs(fix) < 1e-4:
            break
        z += fix
        pose = make(z)
    return pose


CLIPS = (('Idle', 96, idle_pose), ('Run', RUN['frames'], run_pose), ('Attack', 11, attack_pose), ('Death', 24, death_pose),
         ('Walk', WALK['frames'], walk_pose))


def animate(arm):
    rig = kit.Rig(arm)
    mesh = [o for o in arm.children if o.type == 'MESH'][0]
    names = [g.name for g in mesh.vertex_groups]
    SKIN['verts'] = []
    for v in mesh.data.vertices:
        tot = sum(g.weight for g in v.groups) or 1.0
        SKIN['verts'].append((v.co.copy(), [(names[g.group], g.weight / tot) for g in v.groups if g.weight > 0]))
    arm.animation_data_create()
    actions = {}
    for name, n, fn in CLIPS:
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        arm.animation_data.action = act
        rig._lastq = {}
        for fr in range(n + 1):
            rig.key(fn(rig, fr / n), fr + 1)
        act['speed'] = {'Walk': WALK['speed'], 'Run': RUN['speed']}.get(name, 0.0)
        actions[name] = (act, n)
    return rig, actions


def tip_slide(arm, rig, action, n, w, phase):
    """Worst drift of a planted leg tip from where the ground carries it, and worst dip below the ground (m)."""
    scene = bpy.context.scene
    arm.animation_data.action = action
    slide = sink = 0.0
    for fr in range(n):
        scene.frame_set(fr + 1)
        ev = arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
        for p, s, name in leg_names():
            tip = ev.pose.bones['shin.' + name].matrix @ rig.rest['shin.' + name].inverted() @ stance_target(p, s)
            sink = max(sink, -tip.z)
            _, contact = foot_state(fr / n + phase[name], w)
            if contact is not None:
                want = stance_target(p, s) + Vector((0, -contact, 0))
                slide = max(slide, (tip - want).length)
    return slide, sink


def check_walk(arm, rig):
    act = bpy.data.actions['Walk']
    slide, sink = tip_slide(arm, rig, act, WALK['frames'], WALK, PHASE)
    return slide * 100, sink * 100


POSE_SHOTS = [('Run', 0.25), ('Attack', 0.5), ('Death', 1.0)]      # review.py names shots by int(fraction)
