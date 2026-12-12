# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Six-legged plains grazer: humped, plated back, club tail. Rig, walk and idle."""
import math

import bpy
from mathutils import Vector

import kit
from kit import Rx, Ry, Rz, T

PAIRS = {1: -0.98, 2: 0.0, 3: 0.98}          # leg pair -> Y (1 = front)
HIP_X = {1: 0.40, 2: 0.47, 3: 0.40}
HIP_Z, KNEE_Z, ANKLE_Z = 1.14, 0.60, 0.13
L1, L2 = HIP_Z - KNEE_Z, KNEE_Z - ANKLE_Z
TOE = 0.17                                    # front edge of the hoof, forward of the ankle
REVIEW = dict(size=4.9, target_z=1.1)

BODY = [  # Y, centre Z, half width, half height
    (-1.50, 1.36, 0.30, 0.34), (-1.18, 1.50, 0.50, 0.54), (-0.78, 1.66, 0.62, 0.70), (-0.25, 1.58, 0.66, 0.64),
    (0.32, 1.50, 0.63, 0.57), (0.88, 1.46, 0.58, 0.55), (1.32, 1.39, 0.45, 0.44), (1.66, 1.30, 0.27, 0.27)]


def top_z(y):
    for (y0, z0, _, h0), (y1, z1, _, h1) in zip(BODY, BODY[1:]):
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0)
            return (z0 + h0 * 0.92) * (1 - t) + (z1 + h1 * 0.92) * t
    return BODY[-1][1]


def along_y(rings):
    """Rings given as (Y, Z, half width, half height) -> loft rings for a body that runs along Y."""
    return [(0, -z, y, rx, rz) for (y, z, rx, rz) in rings]


SPINE_M = Rx(-math.pi / 2)        # loft axis -> +Y; side 5 is the top, side 1 the belly


def hide_band(i, k):
    if k == 5:
        return 'plate'
    if k in (4, 6):                       # stripes only on the upper flanks
        return 'hide_dk' if i % 2 == 0 else 'hide'
    if k == 1:
        return 'belly'
    return 'hide_lt' if k in (0, 2) else 'hide'


def ridge(part, amount=0.30):
    """Narrow the upper half so the back reads as a ridge, not a box."""
    zs = [v.co.z for v in part.verts]
    z0, z1 = min(zs), max(zs)
    for v in part.verts:
        t = (v.co.z - z0) / (z1 - z0)
        v.co.x *= 1 - amount * max(0.0, t - 0.45) / 0.55


def body_weights(co):
    y = co.y
    if y <= -0.98:
        return {'chest': 1}
    if y >= 0.98:
        return {'hips': 1}
    if y < 0:
        t = -y / 0.98
        return {'chest': t, 'spine': 1 - t}
    t = y / 0.98
    return {'hips': t, 'spine': 1 - t}


def tail_weights(co):
    y = co.y
    stops = [(1.55, 'hips'), (1.95, 'tail1'), (2.45, 'tail2'), (2.95, 'tail3')]
    if y <= stops[0][0]:
        return {'hips': 1}
    for (y0, b0), (y1, b1) in zip(stops, stops[1:]):
        if y <= y1:
            t = (y - y0) / (y1 - y0)
            return {b0: 1 - t, b1: t}
    return {'tail3': 1}


def build(collection):
    b = kit.Builder('Grazer', seed=5)

    # ------------------------------------------------ body, back plates
    body = b.loft(along_y(BODY), 'hide', band=hide_band, m=SPINE_M)
    ridge(body)
    b.weight(body, body_weights)
    for y, ln, h in ((-1.25, 0.34, 0.30), (-0.85, 0.50, 0.52), (-0.35, 0.50, 0.46), (0.15, 0.46, 0.38),
                     (0.62, 0.42, 0.30), (1.05, 0.36, 0.24), (1.42, 0.30, 0.17)):
        z = top_z(y) - 0.08
        pts = [(sx * 0.07, y + sy * ln / 2, z) for sx in (-1, 1) for sy in (-1, 1)]
        pts += [(0, y + ln * 0.28, z + h + 0.08), (0, y - ln * 0.05, z + h * 0.8 + 0.08)]
        w = max(body_weights(Vector((0, y, 0))).items(), key=lambda kv: kv[1])[0]
        b.hull(pts, lambda f: 'plate_lt' if f.normal.z > 0.2 or f.calc_center_median().z > z + h * 0.55 else 'plate', bone=w)
    for s in (-1, 1):                                  # shoulder and hip shields: flat plates hugging the leg tops
        for p, sz in ((1, 0.62), (2, 0.54), (3, 0.60)):
            y = PAIRS[p]
            bone = {1: 'chest', 2: 'spine', 3: 'hips'}[p]
            outline = [(-0.9, 0.5), (-0.3, 1.0), (0.5, 0.95), (1.0, 0.35), (0.55, -0.75), (-0.1, -1.0), (-0.75, -0.5)]
            x0 = HIP_X[p] + 0.17
            pts = [(s * (x0 + 0.05 - 0.10 * (dz < 0)), y + dy * sz * 0.5, HIP_Z + 0.22 + dz * sz * 0.5) for dy, dz in outline]
            pts += [(s * (x0 - 0.12), y + dy * sz * 0.42, HIP_Z + 0.22 + dz * sz * 0.42) for dy, dz in outline]
            pts += [(s * (x0 + 0.10), y - 0.02, HIP_Z + 0.30)]
            b.hull(pts, lambda f: 'plate_lt' if abs(f.normal.x) > 0.6 and f.normal.z > -0.1 else 'plate', bone=bone)

    # ------------------------------------------------ neck and head
    with b.at(bone='neck'):
        b.loft(along_y([(-2.06, 1.10, 0.20, 0.22), (-1.74, 1.23, 0.25, 0.28), (-1.38, 1.36, 0.31, 0.35)]),
               'hide', band=hide_band, m=SPINE_M)
        for y, h in ((-1.62, 0.20), (-1.86, 0.15)):
            z = 1.36 + (y + 1.38) * 0.38 + 0.24
            b.hull([(sx * 0.05, y + sy * 0.11, z - 0.06) for sx in (-1, 1) for sy in (-1, 1)] + [(0, y + 0.07, z + h)],
                   'plate_lt')
    with b.at(T(0, -2.02, 1.12) @ Rx(0.42) @ kit.S(1.28), bone='head'):
        b.loft(along_y([(-1.02, -0.10, 0.10, 0.085), (-0.86, -0.085, 0.145, 0.13), (-0.52, -0.03, 0.20, 0.185),
                        (-0.24, 0.03, 0.26, 0.25), (0.06, 0.0, 0.22, 0.22)]),
               'hide', m=SPINE_M,
               band=lambda i, k: 'plate' if k == 5 else ('hide_dk' if k in (4, 6) else ('belly' if k == 1 else 'hide_lt' if k in (0, 2) else 'hide')))
        b.box((0, -0.60, -0.17), (0.22, 0.52, 0.09), 'hide_dk', bevel=0.03, taper=0.8)          # jaw
        b.box((0, -1.02, -0.11), (0.15, 0.04, 0.10), 'mouth', bevel=0.012)                      # nose pad
        b.hull([(-0.19, -0.30, 0.20), (0.19, -0.30, 0.20), (-0.27, 0.10, 0.25), (0.27, 0.10, 0.25),
                (-0.20, 0.0, 0.10), (0.20, 0.0, 0.10), (0, 0.22, 0.44), (0, -0.20, 0.27)],
               lambda f: 'plate_lt' if f.normal.z > 0.5 else 'plate')                           # brow crest
        for s in (-1, 1):
            b.loft([(0, 0, 0, 0.075, 0.075), (0.0, 0.03, 0.22, 0.05, 0.05), (0, 0.10, 0.46, 0, 0)], 'horn',
                   sides=6, m=T(s * 0.20, -0.02, 0.16) @ Ry(s * 0.55) @ Rx(-0.75),
                   band=lambda i, k: 'hide_dk' if i == 0 else None)                             # horns
            b.hull([(s * 0.14, -0.10, 0.12), (s * 0.14, 0.10, 0.04), (s * 0.14, -0.04, -0.14), (s * 0.46, 0.20, 0.02),
                    (s * 0.12, 0.14, 0.0), (s * 0.40, 0.14, -0.10)], lambda f: 'plate_lt' if f.normal.y < 0 else 'plate')  # cheek frill
            b.box((s * 0.212, -0.36, 0.085), (0.03, 0.085, 0.05), 'amber', mat='glow_amber', rot=Rz(-s * 0.22))
            b.box((s * 0.178, -0.52, 0.045), (0.03, 0.055, 0.035), 'amber', mat='glow_amber', rot=Rz(-s * 0.22))
            b.box((s * 0.09, -0.985, -0.03), (0.035, 0.03, 0.03), 'mouth')                      # nostril

    # ------------------------------------------------ tail with club
    tail = b.loft(along_y([(1.52, 1.31, 0.27, 0.27), (1.95, 1.22, 0.19, 0.19), (2.45, 1.12, 0.135, 0.135),
                           (2.95, 1.05, 0.09, 0.09)]), 'hide', band=hide_band, m=SPINE_M)
    b.weight(tail, tail_weights)
    with b.at(T(0, 3.05, 1.04), bone='tail3'):
        b.ball((0, 0, 0), 0.19, 'plate', sides=8, rings=4, squash=(1.0, 1.25, 0.8),
               band=lambda i, k: 'plate_lt' if i >= 2 else None)
        for s in (-1, 1):
            b.loft([(0, 0, 0, 0.07, 0.07), (0, 0, 0.26, 0, 0)], 'horn', sides=5, m=Ry(s * 1.15) @ T(0, 0.03, 0.10))
        b.loft([(0, 0, 0, 0.07, 0.07), (0, 0, 0.24, 0, 0)], 'horn', sides=5, m=Rx(-1.2) @ T(0, 0, 0.14))

    # ------------------------------------------------ six legs
    for p, y in PAIRS.items():
        for s, S_ in ((1, 'L'), (-1, 'R')):
            n = S_ + str(p)
            with b.at(T(s * HIP_X[p], y, HIP_Z), bone='thigh.' + n):
                b.loft([(0, 0, -L1 + 0.04, 0.155, 0.175), (0, -0.01, -0.28, 0.20, 0.245), (s * -0.03, 0, 0.10, 0.25, 0.32)],
                       'hide', band=lambda i, k: 'hide_dk' if i == 0 else ('hide_lt' if k in (1, 2) else None))
                with b.at(T(0, 0, -L1), bone='shin.' + n):
                    b.ball((0, 0, 0), 0.165, 'hide_dk', sides=8, rings=4, squash=(1, 1.1, 1))
                    b.box((0, -0.15, 0.0), (0.20, 0.08, 0.20), 'plate', bevel=0.03, taper=0.75)          # knee plate
                    b.loft([(0, 0, -L2 + 0.06, 0.125, 0.14), (0, 0.01, -0.22, 0.15, 0.17), (0, 0, -0.04, 0.14, 0.155)],
                           'hide_dk', band=lambda i, k: 'hide' if i == 1 else None)
                    with b.at(T(0, 0, -L2), bone='foot.' + n):
                        b.loft([(0, -0.02, -ANKLE_Z, 0.19, 0.20), (0, -0.01, -0.02, 0.15, 0.165), (0, 0, 0.07, 0.125, 0.14)],
                               'hoof', band=lambda i, k: 'plate' if i == 1 else None)
                        for dx in (-0.09, 0.0, 0.09):                                                   # toes
                            b.box((dx, -0.175 + abs(dx) * 0.25, -ANKLE_Z + 0.05), (0.075, 0.11, 0.10), 'horn',
                                  bevel=0.022, taper=0.6)

    mesh = b.finish(collection, ao=0.85, fade=0.28)

    bones = [
        ('root', (0, 0, 0), (0, 0.4, 0), None),
        ('spine', (0, 0.30, 1.48), (0, -0.30, 1.52), 'root'),
        ('chest', (0, -0.45, 1.52), (0, -1.30, 1.45), 'spine'),
        ('hips', (0, 0.45, 1.46), (0, 1.40, 1.36), 'spine'),
        ('neck', (0, -1.38, 1.36), (0, -2.02, 1.12), 'chest'),
        ('head', (0, -2.02, 1.12), (0, -2.95, 0.72), 'neck'),
        ('tail1', (0, 1.55, 1.30), (0, 2.05, 1.20), 'hips'),
        ('tail2', (0, 2.05, 1.20), (0, 2.55, 1.10), 'tail1'),
        ('tail3', (0, 2.55, 1.10), (0, 3.20, 1.03), 'tail2'),
    ]
    for p, y in PAIRS.items():
        par = {1: 'chest', 2: 'spine', 3: 'hips'}[p]
        for s, S_ in ((1, 'L'), (-1, 'R')):
            n, x = S_ + str(p), s * HIP_X[p]
            bones += [('thigh.' + n, (x, y, HIP_Z), (x, y, KNEE_Z), par),
                      ('shin.' + n, (x, y, KNEE_Z), (x, y, ANKLE_Z), 'thigh.' + n),
                      ('foot.' + n, (x, y, ANKLE_Z), (x, y - 0.2, 0.03), 'shin.' + n)]
    arm = kit.make_armature('GrazerRig', bones, collection)
    kit.skin(mesh, arm)
    return arm, mesh


# =============================================================== animation

FPS = 24
WALK = dict(frames=36, stride=0.70, duty=0.68, drop=0.14, lift=0.17, push=math.radians(30))
WALK['speed'] = WALK['stride'] / (WALK['duty'] * WALK['frames'] / FPS)
PHASE = {'L3': 0.0, 'L2': 0.30, 'L1': 0.60, 'R3': 0.5, 'R2': 0.80, 'R1': 0.10}    # wave runs back to front
PARENT = {1: 'chest', 2: 'spine', 3: 'hips'}
FLEE = dict(frames=20, stride=1.02, duty=0.50, drop=0.20, lift=0.26, push=math.radians(40), amp=2.0)
FLEE['speed'] = FLEE['stride'] / (FLEE['duty'] * FLEE['frames'] / FPS)
TRIPOD = {'L1': 0.0, 'R2': 0.04, 'L3': 0.08, 'R1': 0.5, 'L2': 0.54, 'R3': 0.58}      # three legs at a time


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
    return (f0 + (f1 - f0) * e, z0 + (z1 - z0) * e + w['lift'] * math.sin(math.pi * v) ** 1.4), \
        p0 + (p1 - p0) * kit.smooth(v ** 0.7) + 0.12 * math.sin(math.pi * v), None


def legs(rig, pose, t, moving=True, w=None, phase=None):
    w, phase = w or WALK, phase or PHASE
    world = rig.fk(pose)
    for p, y in PAIRS.items():
        for s, S_ in ((1, 'L'), (-1, 'R')):
            n = S_ + str(p)
            if moving:
                (f, z), pitch, _ = foot_state(t + phase[n], w)
            else:
                (f, z), pitch = ((0.05 if p == 1 else -0.04 if p == 3 else 0.0), ANKLE_Z), 0.0
            ankle = Vector((s * (HIP_X[p] + 0.05), y - f, z))
            ok = kit.leg_pose(rig, pose, world, PARENT[p], ('thigh.' + n, 'shin.' + n, 'foot.' + n), ankle, pitch, L1, L2)
            if not ok:
                print('  leg %s overstretched at t=%.2f' % (n, t))
    return pose


def walk_pose(rig, t, w=WALK, phase=None):
    a = 2 * math.pi * t
    k = w.get('amp', 1.0)
    pose = {
        'spine': (Ry(0.035 * math.sin(a)) @ Rx(0.012 * math.sin(2 * a)),
                  Vector((0.03 * math.sin(a), 0, -w['drop'] + 0.022 * k * math.cos(2 * a + 0.6)))),
        'chest': (Rz(0.06 * math.sin(a + 0.4)) @ Ry(-0.03 * math.sin(a)), None),
        'hips': (Rz(0.06 * math.sin(a + 0.4)) @ Ry(0.03 * math.sin(a)), None),
        'neck': (Rz(-0.05 * math.sin(a + 0.1)) @ Rx(-0.05 * k * math.sin(2 * a - 0.5) - 0.22 * (k - 1)), None),
        'head': (Rz(-0.04 * math.sin(a - 0.3)) @ Rx(0.07 * k * math.sin(2 * a - 1.2) - 0.20 * (k - 1)), None),
        'tail1': (Rz(0.13 * math.sin(a - 0.9)) @ Rx(0.04 * math.sin(2 * a)), None),
        'tail2': (Rz(0.20 * math.sin(a - 1.8)), None),
        'tail3': (Rz(0.26 * math.sin(a - 2.7)), None),
    }
    return legs(rig, pose, t, w=w, phase=phase)


def graze_pose(rig, t):
    """Head down at a plant, chewing. Loops."""
    a = 2 * math.pi * t
    pose = idle_pose(rig, t)
    pose['chest'] = (Rx(0.05), None)
    pose['neck'] = (Rx(0.30 + 0.03 * math.sin(2 * a)) @ Rz(0.05 * math.sin(a)), None)
    pose['head'] = (Rx(0.28 + 0.06 * math.sin(4 * a)), None)
    return pose


def idle_pose(rig, t):
    a = 2 * math.pi * t
    pose = {
        'spine': (Rx(0.0), Vector((0, 0, -0.06 + 0.012 * math.sin(2 * a)))),
        'chest': (Rx(-0.012 * math.sin(2 * a)), None),
        'neck': (Rz(0.10 * math.sin(a)) @ Rx(0.08 * math.sin(a + 1.0)), None),
        'head': (Rz(0.12 * math.sin(a - 0.5)) @ Rx(0.06 * math.sin(2 * a)), None),
        'tail1': (Rz(0.10 * math.sin(a)), None),
        'tail2': (Rz(0.20 * math.sin(a - 0.8)), None),
        'tail3': (Rz(0.30 * math.sin(a - 1.6)), None),
    }
    return legs(rig, pose, t, moving=False)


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
        for p, y in PAIRS.items():
            for s, S_ in ((1, 'L'), (-1, 'R')):
                name = S_ + str(p)
                M = ev.pose.bones['foot.' + name].matrix @ rig.rest['foot.' + name].inverted()
                x = s * HIP_X[p]
                toe = M @ Vector((x, y - TOE, 0))
                heel = M @ Vector((x, y + 0.17, 0))
                worst_sink = max(worst_sink, -toe.z, -heel.z)
                _, _, contact = foot_state(fr / n + PHASE[name])
                if contact:
                    worst_slide = max(worst_slide, abs((y - toe.y) - contact[1]), abs(toe.z))
    return worst_slide * 100, worst_sink * 100
POSE_SHOTS = [('Graze', 0.3), ('Flee', 0.1), ('Flee', 0.35)]
