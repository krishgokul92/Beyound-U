# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Shellback: six-legged armoured herd animal of the volcanic planet. A heavy dome of
six overlapping basalt shell bands that slide over each other around one cross axis,
so the dome can close down to the ground. Rig, Idle, Walk, Graze, Curl and Uncurl."""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import kit
from kit import Rx, Ry, Rz, T

# ---------------------------------------------------------------- shell
ZC = 0.36                      # height of the shell axis (and of the belly and shell rim) when standing
R = 0.95                       # shell radius at a band's flared lip
A = 0.78                       # half width of the shell at radius R
LIFT, DELTA, TH = 0.06, 0.03, 0.07     # lip flare, slope of a band, band thickness
RO = R - LIFT                  # radius of a band's flat part
RC = RO - 0.045                # core dome: runs through the thickness of every band
EDGES = [0, 30, 60, 96, 124, 152, 180]         # band limits when the dome is closed (degrees from the front rim)
KEY = 2                        # the top band; the others tuck under it, front and back
OV, GLOW_W, KNEE = 8.0, 5.0, 9.0
OFF = [20.0, 8.0, 0.0, -3.0, -6.0, -12.0]      # standing: how far each band is slid up from its closed place
LATS = [-72, -48, -24, 0, 24, 48, 72]
AXIS = Vector((0, 0, ZC))

BONE, ASH, ASH_DK, LIPC, INNER = '#EBDCC6', '#C4BCB4', '#A39A9C', '#5E4C54', '#54454E'
CORE, CORE_HUB, BELLY = '#3B2F3A', '#7C6F6E', '#4A3A44'
LEG, LEG_LT, HEADC, HEAD_DK = '#3E3340', '#5C4C54', '#8C7B74', '#5A4A50'
AMBER = '#FF9A22'


def ell(theta, lat, r):
    """Point on the shell: theta along the back from the front rim, lat across, r radius."""
    th, la = math.radians(theta), math.radians(lat)
    rho = r * math.cos(la)
    return Vector((A * r / R * math.sin(la), -rho * math.cos(th), ZC + rho * math.sin(th)))


def half(th_from, r_from, th_lip, ledge, mid=True):
    """Profile of a band from its tucked edge to its flared lip: (theta out, r out, theta in, r in)."""
    s = 1 if th_lip > th_from else -1
    knee = th_lip - s * KNEE
    pts = [(th_from, r_from, th_from, r_from - TH)]
    if mid:
        m, rm = (th_from + knee) / 2, (r_from + RO) / 2
        pts.append((m, rm, m, rm - TH))
    pts.append((knee, RO, knee, RO - TH))
    if ledge:       # the glowing membrane shows as a ledge under the lip, lying on the next band
        pts += [(th_lip, R, th_lip - s * 3, RO - 0.05), (th_lip, RO + 0.015, th_lip, RO - 0.05),
                (th_lip + s * GLOW_W, RO + 0.015, th_lip + s * GLOW_W, RO - 0.05)]
    else:
        pts.append((th_lip, R, th_lip, RO - TH))
    return pts


def band_chain(i):
    lo, hi = EDGES[i], EDGES[i + 1]
    if i == KEY:
        c = (lo + hi) / 2
        return list(reversed(half(c, RO + 0.012, lo, True, mid=False))) + half(c, RO + 0.012, hi, True, mid=False)[1:]
    if i < KEY:
        return half(hi + OV, RO - DELTA, lo, i > 0)
    return half(lo - OV, RO - DELTA, hi, i < len(OFF) - 1)


def band_solid(b, i):
    chain = band_chain(i)
    plate = ASH if i % 2 else ASH_DK
    tb = bmesh.new()
    vo = [[tb.verts.new(ell(p[0], la, p[1])) for la in LATS] for p in chain]
    vi = [[tb.verts.new(ell(p[2], la, p[3])) for la in LATS] for p in chain]
    fc = {}
    n, m = len(chain), len(LATS)
    for k in range(n - 1):
        p, q = chain[k], chain[k + 1]
        if abs(p[0] - q[0]) < 1e-6:
            c = LIPC
        elif abs(p[1] - q[1]) < 1e-6 and abs(p[1] - (RO + 0.015)) < 1e-6:
            c = AMBER
        elif max(p[1], q[1]) > R - 1e-6:
            c = BONE
        else:
            c = plate
        for j in range(m - 1):
            fc[tb.faces.new((vo[k][j], vo[k + 1][j], vo[k + 1][j + 1], vo[k][j + 1]))] = c
            fc[tb.faces.new((vi[k][j + 1], vi[k + 1][j + 1], vi[k + 1][j], vi[k][j]))] = INNER
        for j in (0, m - 1):
            fc[tb.faces.new((vo[k][j], vo[k + 1][j], vi[k + 1][j], vi[k][j]))] = LIPC
    for k in (0, n - 1):
        for j in range(m - 1):
            fc[tb.faces.new((vo[k][j], vo[k][j + 1], vi[k][j + 1], vi[k][j]))] = LIPC
    part = b._done(tb, plate, facecolors=fc, bone='band%d' % i)
    amber = kit.col(AMBER)
    glow = part.where(lambda f: (Vector(f.loops[0][b.col][:3]) - amber).length < 1e-4)
    b.paint(glow, AMBER, 'glow_amber')
    return part


def knob(b, i, theta, lat, h=0.09, w=4.5):
    pts = [ell(theta + dt * w, lat + dl * w * 1.3, RO - 0.035) for dt in (-1, 1) for dl in (-1, 1)]
    pts.append(ell(theta, lat, RO + h))
    return b.hull(pts, lambda f: BONE if f.normal.z > 0.3 else ASH_DK, bone='band%d' % i)


def core_solid(b):
    """The dark body under the bands: a closed half dome with a flat belly at the rim."""
    tb = bmesh.new()
    ths = list(range(0, 181, 18))
    grid = [[tb.verts.new(ell(th, la, RC)) for la in LATS] for th in ths]
    poles = [tb.verts.new(ell(90, -90, RC)), tb.verts.new(ell(90, 90, RC))]
    for k in range(len(ths) - 1):
        for j in range(len(LATS) - 1):
            tb.faces.new((grid[k][j], grid[k + 1][j], grid[k + 1][j + 1], grid[k][j + 1]))
        tb.faces.new((poles[0], grid[k + 1][0], grid[k][0]))
        tb.faces.new((poles[1], grid[k][-1], grid[k + 1][-1]))
    cen = tb.verts.new(AXIS)
    rim = [poles[0]] + grid[0] + [poles[1]] + list(reversed(grid[-1]))
    for k in range(len(rim)):
        tb.faces.new((cen, rim[k], rim[(k + 1) % len(rim)]))

    def colour(f):
        if f.normal.z < -0.9:
            return BELLY
        return CORE_HUB if abs(f.calc_center_median().x) > 0.56 else CORE
    return b._done(tb, colour, bone='body')


# ---------------------------------------------------------------- head, tail
HEAD_P = Vector((0, -0.80, ZC + 0.12))
NECK_P = Vector((0, -0.42, ZC + 0.12))
TAIL_P = Vector((0, 0.841, ZC + 0.08))
SKULL = [(-0.36, -0.035, 0.06, 0.04), (-0.24, -0.01, 0.115, 0.075), (-0.06, 0.02, 0.155, 0.11), (0.06, 0.02, 0.12, 0.10)]
SPINE_M = Rx(-math.pi / 2)


def along_y(rings):
    return [(0, -z, y, rx, rz) for (y, z, rx, rz) in rings]


# ---------------------------------------------------------------- legs: 2 bones aimed with a pole
PAIRS = {1: -0.48, 2: 0.0, 3: 0.48}            # leg pair -> hip Y (1 = front)
HIP_X = {1: 0.22, 2: 0.25, 3: 0.22}
FOOT_X = {1: 0.60, 2: 0.72, 3: 0.60}
BIAS = {1: -0.14, 2: 0.0, 3: 0.14}
POLE_Y = {1: -0.15, 2: 0.0, 3: 0.15}
HIP_Z, ANKLE_Z = ZC + 0.04, 0.08
L1, L2 = 0.27, 0.37
TOE, HEEL = 0.15, 0.08
REVIEW = dict(size=2.7, target_z=0.6)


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
    return knee, ank, _frame(knee - hip, n), _frame(ank - knee, n), abs(L1 - L2) <= d0 <= L1 + L2


def leg_names():
    for p in PAIRS:
        for s, S_ in ((1, 'L'), (-1, 'R')):
            yield p, s, S_ + str(p)


def stance_target(p, s):
    return Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p], ANKLE_Z))


def rest_pole(p, s):
    return Vector((s * 1.0, POLE_Y[p], 0.7))


def rest_leg(p, s):
    hip = Vector((s * HIP_X[p], PAIRS[p], HIP_Z))
    pole = rest_pole(p, s)
    knee, ank, Ft, Fs, _ = solve_leg(hip, stance_target(p, s), pole)
    return hip, knee, ank, Ft, Fs, pole


REST = {n: rest_leg(p, s) for p, s, n in leg_names()}


def cone(b, base, direction, r, length, color, sides=5, tip=0.0, **kw):
    rot = Vector(direction).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return b.loft([(0, 0, 0, r, r), (0, 0, length, tip, tip)], color, sides=sides, m=T(base) @ rot, **kw)


def build(collection):
    b = kit.Builder('Shellback', seed=23)

    # ------------------------------------------------ shell, built closed so the contact shade is baked
    # where the bands overlap in every pose, then slid open to the standing pose
    moved = {}
    for i in range(len(OFF)):
        part = band_solid(b, i)
        moved[i] = list(part.verts)
        ch = band_chain(i)
        th = (EDGES[i] + EDGES[i + 1]) / 2 if i == KEY else ch[-2][0] if ch[-1][1] > R - 1e-6 else ch[-4][0]
        moved[i] += knob(b, i, th, 0, h=0.05 if i == 4 else 0.10).verts          # one knob is worn down
        if i in (1, 2, 4):
            for la in (-38, 38):
                moved[i] += knob(b, i, th, la, h=0.075, w=4.0).verts
    core_solid(b)
    with b.at(bone='body'):
        for s in (-1, 1):                                   # side bosses on the hubs the bands turn about
            pts = [ell(th, s * 78, RC - 0.03) for th in (0, 45, 90, 135, 180)]
            pts += [Vector((s * (A * RC / R + 0.105), 0, ZC + 0.05)), Vector((s * (A * RC / R + 0.06), 0, ZC))]
            b.hull(pts, lambda f: BONE if f.normal.z > 0.2 else ASH_DK)
        # keel the neck slides through, and a socket for each hip
        b.box((0, NECK_P.y, ZC + 0.115), (0.10, 0.06, 0.26), CORE)
        for p, s, n in leg_names():
            hip = REST[n][0]
            b.hull([hip + Vector(v) for v in ((0.09, 0, 0), (-0.09, 0, 0), (0, 0.09, 0), (0, -0.09, 0),
                                              (0, 0, 0.055), (0, 0, -0.055))], LEG)

    # ------------------------------------------------ neck and wedge head
    with b.at(bone='neck'):
        b.loft(along_y([(-0.92, HEAD_P.z, 0.075, 0.075), (-0.22, HEAD_P.z, 0.075, 0.075)]), HEAD_DK, sides=6, m=SPINE_M)
    with b.at(T(HEAD_P), bone='head'):
        b.loft(along_y(SKULL), lambda f: HEADC if f.normal.z > 0.1 else HEAD_DK, sides=6, m=SPINE_M)
        for s in (-1, 1):
            broken = s > 0
            cone(b, (s * 0.075, -0.10, 0.085), (s * 0.25, -1.0, 0.45), 0.045, 0.10 if broken else 0.19, 'horn',
                 tip=0.022 if broken else 0.0)
            b.box((s * 0.126, -0.11, 0.05), (0.05, 0.09, 0.06), 'plum', mat='gloss', rot=Rz(-s * 0.2))

    # ------------------------------------------------ short flat tail plate
    with b.at(bone='tail'):
        z = ZC
        pts = [(sx * 0.11, 0.815, z + dz) for sx in (-1, 1) for dz in (0.055, 0.105)]
        pts += [(sx * 0.19, 1.00, z + dz) for sx in (-1, 1) for dz in (0.06, 0.10)]
        pts += [(sx * 0.10, 1.09, z + dz) for sx in (-1, 1) for dz in (0.068, 0.095)]
        b.hull(pts, lambda f: ASH if f.normal.z > 0.3 else LIPC)

    # ------------------------------------------------ six stubby legs
    for p, s, n in leg_names():
        hip, knee, ank, Ft, Fs, _ = REST[n]
        with b.at(T(hip) @ Ft @ CANON.inverted(), bone='thigh.' + n):
            b.loft([(0, 0, -L1 + 0.02, 0.07, 0.075), (0, 0, -0.13, 0.085, 0.09), (0, 0, 0.0, 0.07, 0.07)], LEG, sides=6)
        with b.at(T(knee) @ Fs @ CANON.inverted(), bone='shin.' + n):
            b.ball((0, 0, 0), 0.09, LEG_LT, sides=6, rings=3)
            b.loft([(0, 0, -L2 + 0.01, 0.06, 0.065), (0, 0, -0.20, 0.08, 0.085), (0, 0, -0.02, 0.07, 0.075)], LEG, sides=6)
        with b.at(T(ank), bone='foot.' + n):
            b.loft([(0, -0.02, -ANKLE_Z, 0.085, 0.09), (0, -0.01, -0.02, 0.08, 0.085), (0, 0, 0.05, 0.055, 0.06)],
                   LEG_LT, sides=6)
            for dx in (-1, 1):                              # two blunt toes
                b.hull([(dx * 0.045 + ex, -0.03, zz) for ex in (-0.04, 0.04) for zz in (-ANKLE_Z, -ANKLE_Z + 0.075)]
                       + [(dx * 0.06 + ex, -TOE, zz) for ex in (-0.034, 0.034) for zz in (-ANKLE_Z, -ANKLE_Z + 0.045)],
                       'horn')

    b.shade(ao=0.7, fade=0.22)
    for i, verts in moved.items():                          # slide the bands open to the standing pose
        M = T(AXIS) @ Rx(-math.radians(OFF[i])) @ T(-AXIS)
        for v in verts:
            v.co = M @ v.co
    mesh = b.finish(collection, shade=False)

    bones = [
        ('root', (0, 0, 0), (0, 0.3, 0), None),
        ('body', (0, 0, ZC + 0.3), (0, -0.4, ZC + 0.3), 'root'),
        ('neck', NECK_P, HEAD_P, 'body'),
        ('head', HEAD_P, HEAD_P + Vector((0, -0.36, -0.03)), 'neck'),
        ('tail', TAIL_P, TAIL_P + Vector((0, 0.25, 0)), 'body'),
    ]
    for i in range(len(OFF)):
        th = (EDGES[i] + EDGES[i + 1]) / 2 + OFF[i]
        bones.append(('band%d' % i, AXIS, ell(th, 0, 0.5), 'body'))
    for p, s, n in leg_names():
        hip, knee, ank, _, _, _ = REST[n]
        bones += [('thigh.' + n, hip, knee, 'body'), ('shin.' + n, knee, ank, 'thigh.' + n),
                  ('foot.' + n, ank, ank + Vector((0, -TOE, -ANKLE_Z + 0.01)), 'shin.' + n)]
    arm = kit.make_armature('ShellbackRig', bones, collection)
    kit.skin(mesh, arm)
    return arm, mesh


# =============================================================== animation

FPS = 24
WALK = dict(frames=24, stride=0.39, duty=0.65, drop=0.02, lift=0.07)
WALK['speed'] = WALK['stride'] / (WALK['duty'] * WALK['frames'] / FPS)
PHASE = {'L3': 0.0, 'L2': 0.30, 'L1': 0.60, 'R3': 0.5, 'R2': 0.80, 'R1': 0.10}    # wave runs back to front
DROP = ZC - 0.005                                # how far the body sinks to put the rim on the ground
NECK_IN = 0.40


def foot_state(phase, w=WALK):
    S, duty = w['stride'], w['duty']
    phase %= 1.0
    if phase < duty:
        fa = S / 2 * (1 - 2 * phase / duty)
        return (fa, ANKLE_Z), 0.0, ('flat', fa + TOE)
    v = (phase - duty) / (1 - duty)
    return (-S / 2 + S * kit.smooth(v), ANKLE_Z + w['lift'] * math.sin(math.pi * v) ** 1.4), 0.15 * math.sin(math.pi * v), None


def planted():
    return {n: (stance_target(p, s), 0.0, rest_pole(p, s)) for p, s, n in leg_names()}


def params(**kw):
    """One pose, as numbers that can be blended."""
    P = dict(z=0.0, x=0.0, pitch=0.0, roll=0.0, bands=[0.0] * len(OFF), neck_y=0.0, neck_rx=0.0, neck_rz=0.0,
             head_rx=0.0, head_rz=0.0, tail_rx=0.0, tail_rz=0.0, feet=planted())
    P.update(kw)
    return P


def mix(a, b, k):
    return a + (b - a) * k


def make_pose(rig, P, label=''):
    pose = {
        'body': (Ry(P['roll']) @ Rx(P['pitch']), Vector((P['x'], 0, P['z']))),
        'neck': (Rz(P['neck_rz']) @ Rx(P['neck_rx']), Vector((0, P['neck_y'], 0))),
        'head': (Rz(P['head_rz']) @ Rx(P['head_rx']), None),
        'tail': (Rz(P['tail_rz']) @ Rx(P['tail_rx']), None),
    }
    for i, d in enumerate(P['bands']):
        pose['band%d' % i] = (Rx(-math.radians(d)), None)      # positive slides the band toward the tail
    world = rig.fk(pose)
    for p, s, n in leg_names():
        ankle, pitch, pole = P['feet'][n]
        _, _, _, Ft0, Fs0, _ = REST[n]
        hip = world['thigh.' + n].translation
        _, _, Ft, Fs, ok = solve_leg(hip, ankle, pole)
        Wt, Ws, Wf = Ft @ Ft0.inverted(), Fs @ Fs0.inverted(), kit.swing(pitch)
        pose['thigh.' + n] = (rig.delta(world, 'body').inverted() @ Wt, None)
        pose['shin.' + n] = (Wt.inverted() @ Ws, None)
        pose['foot.' + n] = (Ws.inverted() @ Wf, None)
        if not ok:
            print('  leg %s out of reach in %s' % (n, label))
    return pose


def flex(a, amp, step=0.7):
    """Bands breathe: the front ones and the back ones slide away from the top band and back."""
    return [amp * math.sin(a - step * abs(i - KEY)) * (-1 if i < KEY else 1 if i > KEY else 0.0) for i in range(len(OFF))]


def idle_P(t):
    a = 2 * math.pi * t
    look = math.sin(a) + 0.35 * math.sin(2 * a + 0.8)
    return params(z=0.012 * math.sin(2 * a), pitch=0.008 * math.sin(2 * a + 0.6), bands=flex(2 * a, 1.6),
                  neck_rz=0.26 * look, neck_rx=0.05 * math.sin(2 * a + 1.0) - 0.03,
                  head_rz=0.24 * math.sin(a - 0.5), head_rx=0.07 * math.sin(2 * a + 0.3),
                  tail_rx=0.07 * math.sin(2 * a + 1.4), tail_rz=0.10 * math.sin(a + 0.4))


def walk_P(t, w=WALK):
    a = 2 * math.pi * t
    feet = {}
    for p, s, n in leg_names():
        (f, z), pitch, _ = foot_state(t + PHASE[n], w)
        feet[n] = (Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p] - f, z)), pitch, rest_pole(p, s))
    return params(z=-w['drop'] + 0.008 * math.cos(2 * a + 0.6), x=0.018 * math.sin(a), roll=0.028 * math.sin(a + 0.3),
                  pitch=0.012 * math.sin(2 * a + 0.5), bands=flex(2 * a - 0.8, 0.9),
                  neck_rz=-0.06 * math.sin(a + 0.3), neck_rx=0.04 + 0.03 * math.sin(2 * a - 0.5),
                  head_rz=-0.04 * math.sin(a - 0.3), head_rx=0.05 * math.sin(2 * a - 1.2),
                  tail_rx=0.06 * math.sin(2 * a - 1.0), tail_rz=0.14 * math.sin(a - 1.2), feet=feet)


def graze_P(t):
    a = 2 * math.pi * t
    return params(z=-0.025 + 0.006 * math.sin(2 * a), pitch=0.05 + 0.008 * math.sin(2 * a + 0.5),
                  bands=flex(2 * a, 1.2),
                  neck_rx=0.30 + 0.03 * math.sin(4 * a), neck_rz=0.30 * math.sin(a),
                  head_rx=0.36 + 0.06 * math.sin(4 * a + 1.0), head_rz=0.22 * math.sin(a - 0.6),
                  tail_rx=0.05 * math.sin(2 * a), tail_rz=0.12 * math.sin(a + 1.0))


def curl_feet(p, s):
    return Vector((s * (HIP_X[p] + 0.17), PAIRS[p] * 0.90, ANKLE_Z))


def curl_P(u):
    """u 0 -> 1: head pulls in, legs fold under, body sinks to the ground, bands slide shut."""
    P0 = idle_P(0.0)
    kh = kit.smooth(u / 0.36)
    kd = kit.smooth((u - 0.22) / 0.60)
    kb = kit.smooth((u - 0.34) / 0.66)
    settle = 0.012 * math.sin(math.pi * kit.smooth((u - 0.80) / 0.20))      # the rim lands, gives, rests
    feet = {}
    for p, s, n in leg_names():
        kl = kit.smooth((u - 0.06 - 0.05 * (p - 1) - (0.03 if s < 0 else 0)) / 0.50)
        tg = stance_target(p, s).lerp(curl_feet(p, s), kl)
        tg.z += 0.05 * math.sin(math.pi * kl)
        feet[n] = (tg, 0.0, rest_pole(p, s).lerp(Vector((s * 0.25, 0, 1.0)), kl))
    return params(z=mix(P0['z'], -DROP, kd) + settle, pitch=mix(P0['pitch'], 0, kd),
                  bands=[mix(P0['bands'][i], -OFF[i], kb) for i in range(len(OFF))],
                  neck_y=NECK_IN * kh, neck_rx=mix(P0['neck_rx'], 0.0, kh), neck_rz=mix(P0['neck_rz'], 0, kh),
                  head_rx=mix(P0['head_rx'], -0.04, kh), head_rz=mix(P0['head_rz'], 0, kh),
                  tail_rx=mix(P0['tail_rx'], 1.95, kit.smooth((u - 0.1) / 0.45)), tail_rz=mix(P0['tail_rz'], 0, kh),
                  feet=feet)


CLIPS = (('Idle', 96, idle_P), ('Graze', 72, graze_P), ('Curl', 19, curl_P),
         ('Uncurl', 24, lambda t: curl_P(1 - t)), ('Walk', WALK['frames'], walk_P))


def animate(arm):
    rig = kit.Rig(arm)
    arm.animation_data_create()
    actions = {}
    for name, n, fn in CLIPS:
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        arm.animation_data.action = act
        rig._lastq = {}
        for fr in range(n + 1):
            rig.key(make_pose(rig, fn(fr / n), name), fr + 1)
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
            _, _, contact = foot_state(fr / n + PHASE[name])
            if contact:
                worst_slide = max(worst_slide, abs((y - toe.y) - contact[1]), abs(toe.z))
    return worst_slide * 100, worst_sink * 100


POSE_SHOTS = [('Graze', 0.25), ('Curl', 1.0), ('Uncurl', 0.5)]
