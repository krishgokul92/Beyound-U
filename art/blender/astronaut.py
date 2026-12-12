# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""The player astronaut: chunky suit built in rigid pieces, rig, walk and idle."""
import math

import bpy
from mathutils import Matrix, Vector

import kit
from kit import Rx, Ry, Rz, T

# joint positions (metres, facing -Y)
HIP_X, HIP_Z, KNEE_Z, ANKLE_Z = 0.145, 0.92, 0.52, 0.14
L1, L2 = HIP_Z - KNEE_Z, KNEE_Z - ANKLE_Z
SH_X, SH_Z, UPPER, FORE = 0.33, 1.36, 0.27, 0.24
ARM_OUT = 0.16                       # arms hang slightly away from the body
HEEL, BALL, TOE = -0.13, 0.225, 0.24  # sole points, forward of the ankle


def build(collection):
    b = kit.Builder('Astronaut', seed=11)
    J = {}

    # ------------------------------------------------ pelvis and trunk
    with b.at(bone='pelvis'):
        b.box((0, 0.005, 0.93), (0.40, 0.29, 0.20), 'warm_grey', bevel=0.045, taper=1.06)
        b.box((0, 0.005, 1.025), (0.445, 0.33, 0.075), 'grey_dk', bevel=0.018)          # belt
        b.box((0, -0.168, 1.025), (0.10, 0.03, 0.085), 'orange', bevel=0.012)           # buckle
        for s in (-1, 1):
            b.box((s * 0.215, -0.01, 0.955), (0.07, 0.15, 0.15), 'cream_dk', bevel=0.02)  # hip pouch
            b.box((s * 0.238, -0.01, 0.995), (0.035, 0.16, 0.05), 'grey_dk', bevel=0.01)  # pouch flap
        b.box((0.11, 0.16, 0.95), (0.13, 0.07, 0.13), 'cream_dk', bevel=0.02)           # back pouch (one side)
    with b.at(bone='spine'):
        b.loft([(0, 0.005, 1.04, 0.20, 0.15), (0, 0.005, 1.09, 0.185, 0.14), (0, 0.005, 1.14, 0.20, 0.15)],
               'grey_dk', band=lambda i, k: 'plum' if i == 0 else None)
    with b.at(bone='chest'):
        b.box((0, 0.0, 1.27), (0.43, 0.30, 0.34), 'cream', bevel=0.06, taper=1.18)        # torso
        b.box((0, -0.165, 1.30), (0.31, 0.07, 0.20), 'warm_grey', bevel=0.022, taper=0.9)  # chest unit
        b.box((0, -0.203, 1.335), (0.20, 0.02, 0.05), 'plum', bevel=0.006)
        for i, x in enumerate((-0.06, 0.0, 0.06)):
            b.box((x, -0.214, 1.335), (0.035, 0.012, 0.026), 'cyan' if i != 1 else 'amber',
                  mat='glow_cyan' if i != 1 else 'glow_amber')
        b.box((0, -0.203, 1.255), (0.22, 0.02, 0.035), 'orange', bevel=0.006)
        for s in (-1, 1):                                                                  # pack straps
            b.box((s * 0.165, -0.02, 1.425), (0.085, 0.36, 0.045), 'orange', bevel=0.012,
                  rot=Rx(0.0))
            b.box((s * 0.165, -0.168, 1.36), (0.085, 0.035, 0.14), 'orange', bevel=0.012)
        b.loft([(0, 0, 1.42, 0.20, 0.19), (0, 0, 1.455, 0.185, 0.18), (0, 0, 1.49, 0.165, 0.16)],
               'grey_dk', band=lambda i, k: 'plum' if i == 1 else None)                    # collar
        # backpack
        b.box((0, 0.265, 1.26), (0.46, 0.25, 0.50), 'cream', bevel=0.055, taper=0.9)
        b.box((0, 0.27, 1.545), (0.32, 0.20, 0.10), 'warm_grey', bevel=0.03, taper=0.8)
        panel = b.box((0, 0.392, 1.30), (0.24, 0.03, 0.26), 'grey_dk', bevel=0.012)
        scr = panel.where(lambda f: f.normal.y > 0.9)
        b.inset(scr, 0.035, -0.008, inner='cyan', inner_mat='glow_cyan')
        b.box((0, 0.392, 1.09), (0.26, 0.03, 0.06), 'orange', bevel=0.01)
        for s in (-1, 1):                                                                  # side tanks
            b.loft([(0, 0, -0.20, 0.05, 0.05), (0, 0, -0.16, 0.075, 0.075), (0, 0, 0.14, 0.075, 0.075),
                    (0, 0, 0.19, 0.05, 0.05)], 'warm_grey', m=T(s * 0.262, 0.27, 1.25),
                   band=lambda i, k: 'orange' if i == 2 else None)
            b.loft([(0, 0, 0, 0.06, 0.06), (0, 0, -0.07, 0.075, 0.075)], 'plum', m=T(s * 0.12, 0.29, 1.06))  # thrusters
        b.box((-0.10, 0.29, 1.60), (0.05, 0.05, 0.08), 'grey_dk', bevel=0.008)           # antenna (one side)
        b.box((-0.10, 0.29, 1.78), (0.018, 0.018, 0.38), 'grey_dk')
        b.box((-0.10, 0.29, 1.975), (0.04, 0.04, 0.04), 'amber', mat='glow_amber', bevel=0.01)

    # ------------------------------------------------ helmet
    with b.at(bone='head'):
        hc = Vector((0, -0.015, 1.70))
        helm = b.ball(hc, 0.285, 'cream', sides=10, rings=6, squash=(1.0, 1.04, 0.95), phase=0.0)
        visor = helm.where(lambda f: f.normal.y < -0.5 and abs(f.normal.z) < 0.55)
        rim = b.inset(visor, 0.028, -0.022, inner='visor', rim='warm_grey', inner_mat='gloss')
        hi = [f for f in visor if f.is_valid and f.calc_center_median().x > 0.05 and f.calc_center_median().z > hc.z]
        b.paint(hi[:1], 'visor_hi')
        back = helm.where(lambda f: f.normal.y > 0.55 and abs(f.normal.z) < 0.5)
        b.paint(back, 'cream_dk')
        for s in (-1, 1):                                                                  # ear units
            b.loft([(0, 0, 0, 0.10, 0.10), (0, 0, 0.045, 0.085, 0.085), (0, 0, 0.065, 0.05, 0.05)],
                   'orange', m=T(s * 0.262, 0.0, hc.z - 0.01) @ Ry(s * math.pi / 2),
                   band=lambda i, k: 'grey_dk' if i == 1 else None)
        b.box((0, -0.19, hc.z + 0.215), (0.12, 0.10, 0.05), 'warm_grey', bevel=0.015, rot=Rx(0.75))   # head lamp
        b.box((0, -0.2245, hc.z + 0.183), (0.07, 0.014, 0.026), 'cyan', mat='glow_cyan', rot=Rx(0.75))
        b.box((0, 0.06, hc.z + 0.235), (0.08, 0.30, 0.06), 'orange', bevel=0.015, rot=Rx(-0.2))       # crest stripe

    # ------------------------------------------------ arms
    for s, S_ in ((1, 'L'), (-1, 'R')):
        with b.at(T(s * SH_X, 0, SH_Z) @ Ry(-ARM_OUT * s), bone='upper_arm.' + S_):
            J['upper_arm.' + S_] = (b.stack[-1] @ Vector((0, 0, 0)), b.stack[-1] @ Vector((0, 0, -UPPER)))
            b.ball((0, 0, 0.0), 0.135, 'warm_grey', sides=8, rings=4, squash=(1.0, 1.05, 0.9))     # shoulder pad
            b.box((s * 0.045, 0, 0.055), (0.15, 0.22, 0.06), 'orange', bevel=0.02, rot=Ry(-s * 0.35))
            b.loft([(0, 0, -UPPER + 0.02, 0.082, 0.088), (0, 0, -0.13, 0.098, 0.105), (0, 0, -0.02, 0.092, 0.10)],
                   'cream', band=lambda i, k: 'cream_dk' if (i == 0 and k in (0, 7)) else None)
            if s == 1:
                b.box((s * 0.095, 0, -0.14), (0.02, 0.09, 0.07), 'orange', bevel=0.006)             # arm patch
            with b.at(T(0, 0, -UPPER), bone='forearm.' + S_):
                J['forearm.' + S_] = (b.stack[-1] @ Vector((0, 0, 0)), b.stack[-1] @ Vector((0, 0, -FORE)))
                b.ball((0, 0, 0), 0.088, 'grey_dk', sides=8, rings=4)                               # elbow
                b.loft([(0, 0, -FORE + 0.02, 0.085, 0.09), (0, 0, -FORE + 0.07, 0.10, 0.105),
                        (0, 0, -0.10, 0.092, 0.098), (0, 0, -0.03, 0.078, 0.084)],
                       'cream', band=lambda i, k: 'orange' if i == 0 else None)
                if s == -1:                                                                          # wrist computer
                    b.box((s * 0.10, -0.01, -0.13), (0.035, 0.10, 0.12), 'grey_dk', bevel=0.01)
                    b.box((s * 0.121, -0.01, -0.13), (0.008, 0.07, 0.08), 'cyan', mat='glow_cyan')
                with b.at(T(0, 0, -FORE), bone='hand.' + S_):
                    J['hand.' + S_] = (b.stack[-1] @ Vector((0, 0, 0)), b.stack[-1] @ Vector((0, 0, -0.16)))
                    b.loft([(0, 0, -0.035, 0.085, 0.09), (0, 0, 0.03, 0.095, 0.10)], 'warm_grey')     # cuff
                    b.box((0, -0.005, -0.115), (0.10, 0.155, 0.17), 'grey_dk', bevel=0.035, taper=1.15)
                    b.box((0, -0.095, -0.08), (0.065, 0.065, 0.10), 'grey_dk', bevel=0.02, rot=Rx(-0.5))  # thumb
                    b.box((s * 0.055, 0.0, -0.10), (0.02, 0.11, 0.08), 'orange', bevel=0.006)        # knuckle plate

    # ------------------------------------------------ legs
    for s, S_ in ((1, 'L'), (-1, 'R')):
        with b.at(T(s * HIP_X, 0, HIP_Z), bone='thigh.' + S_):
            b.loft([(0, 0, -L1 + 0.03, 0.108, 0.115), (0, 0.005, -0.21, 0.132, 0.142), (0, 0.005, 0.0, 0.14, 0.15)],
                   'cream', band=lambda i, k: 'cream_dk' if (i == 1 and k in (1, 2)) else None)
            b.box((s * 0.125, 0.0, -0.19), (0.06, 0.15, 0.17), 'warm_grey', bevel=0.018)            # thigh pocket
            b.box((s * 0.15, 0.0, -0.135), (0.02, 0.16, 0.055), 'grey_dk', bevel=0.008)
            b.box((0, -0.125, -0.17), (0.12, 0.03, 0.035), 'orange', bevel=0.008)                   # front stripe
            with b.at(T(0, 0, -L1), bone='shin.' + S_):
                b.ball((0, 0, 0), 0.112, 'grey_dk', sides=8, rings=4)                                # knee joint
                b.box((0, -0.105, 0.0), (0.15, 0.065, 0.17), 'orange', bevel=0.025, taper=0.85)      # knee pad
                b.loft([(0, 0, -L2 + 0.09, 0.105, 0.11), (0, 0.012, -0.20, 0.122, 0.135), (0, 0.005, -0.05, 0.105, 0.112)],
                       'cream', band=lambda i, k: 'cream_dk' if (i == 0 and k in (4, 5, 6)) else None)
                b.loft([(0, 0, -L2 + 0.0, 0.125, 0.135), (0, 0, -L2 + 0.13, 0.135, 0.145)], 'warm_grey')  # boot cuff
                with b.at(T(0, 0, -L2), bone='foot.' + S_):
                    b.box((0, -0.055, -0.105), (0.205, 0.37, 0.07), 'plum', bevel=0.022)            # sole
                    b.box((0, -0.03, -0.005), (0.185, 0.29, 0.16), 'warm_grey', bevel=0.035, taper=(0.9, 0.72),
                          slant=(0, 0.03))
                    b.box((0, -0.175, -0.045), (0.19, 0.12, 0.075), 'orange', bevel=0.022)          # toe cap
                    b.box((0, 0.13, -0.03), (0.13, 0.04, 0.10), 'grey_dk', bevel=0.012)             # heel block

    mesh = b.finish(collection, ao=0.8, fade=0.22)

    bones = [
        ('root', (0, 0, 0), (0, 0.25, 0), None),
        ('pelvis', (0, 0, 0.95), (0, 0, 1.05), 'root'),
        ('spine', (0, 0, 1.05), (0, 0, 1.15), 'pelvis'),
        ('chest', (0, 0, 1.15), (0, 0, 1.45), 'spine'),
        ('head', (0, 0, 1.47), (0, 0, 1.95), 'chest'),
    ]
    for s, S_ in ((1, 'L'), (-1, 'R')):
        for n, parent in (('upper_arm', 'chest'), ('forearm', 'upper_arm.' + S_), ('hand', 'forearm.' + S_)):
            h, t = J[n + '.' + S_]
            bones.append((n + '.' + S_, h, t, parent))
        x = s * HIP_X
        bones += [('thigh.' + S_, (x, 0, HIP_Z), (x, 0, KNEE_Z), 'pelvis'),
                  ('shin.' + S_, (x, 0, KNEE_Z), (x, 0, ANKLE_Z), 'thigh.' + S_),
                  ('foot.' + S_, (x, 0, ANKLE_Z), (x, -0.22, 0.03), 'shin.' + S_)]
    arm = kit.make_armature('AstronautRig', bones, collection)
    kit.skin(mesh, arm)
    return arm, mesh


# =============================================================== animation

FPS = 24
WALK = dict(frames=28, stride=0.66, duty=0.60, drop=0.045, bob=0.022, lift=0.11,
            strike=math.radians(20), push=math.radians(40))
WALK['speed'] = WALK['stride'] / (WALK['duty'] * WALK['frames'] / FPS)
RUN = dict(frames=16, stride=0.84, duty=0.42, drop=0.14, bob=0.04, lift=0.24, strike=math.radians(12),
           push=math.radians(48), lean=0.20, arm=0.75, elbow=1.1)
RUN['speed'] = RUN['stride'] / (RUN['duty'] * RUN['frames'] / FPS)


def foot_state(phase, w=WALK):
    """Where the ankle is and how the foot is pitched, in (forward, up),
    relative to a point under the hip. Also returns the sole point that must
    not slide: (name, forward position) or None while in the air."""
    S, duty = w['stride'], w['duty']
    A, B = w['strike'], w['push']

    def stance(u):
        fa = S / 2 * (1 - 2 * u)                       # ankle if the foot were flat
        if u < 0.14:                                   # heel strike: roll down over the heel
            p = A * (1 - kit.smooth(u / 0.14))
            x, z = -HEEL, ANKLE_Z
            return (fa + HEEL + x * math.cos(p) - z * math.sin(p), x * math.sin(p) + z * math.cos(p)), p, ('heel', fa + HEEL)
        if u > 0.60:                                   # push off: heel lifts, roll over the ball
            p = -B * kit.smooth((u - 0.60) / 0.40) ** 1.2
            x, z = -BALL, ANKLE_Z
            return (fa + BALL + x * math.cos(p) - z * math.sin(p), x * math.sin(p) + z * math.cos(p)), p, ('ball', fa + BALL)
        return (fa, ANKLE_Z), 0.0, ('flat', fa)
    phase %= 1.0
    if phase < duty:
        return stance(phase / duty)
    v = (phase - duty) / (1 - duty)
    (f0, z0), p0, _ = stance(1.0)
    (f1, z1), p1, _ = stance(0.0)
    e = kit.smooth(v)
    f = f0 + (f1 - f0) * e
    z = z0 + (z1 - z0) * e + w['lift'] * math.sin(math.pi * v) ** 1.5
    p = p0 + (p1 - p0) * kit.smooth(v ** 0.75)
    return (f, z), p, None


def walk_pose(rig, t, w=WALK):
    c, s = math.cos(2 * math.pi * t), math.sin(2 * math.pi * (t - 0.05))
    pose = {}
    pz = -w['drop'] - w['bob'] * math.cos(4 * math.pi * (t - 0.07))
    pose['pelvis'] = (Rz(-0.11 * c) @ Ry(-0.04 * s) @ Rx(w.get('lean', 0.05)), Vector((0.024 * s, 0, pz)))
    pose['spine'] = (Rz(0.07 * c) @ Ry(0.025 * s) @ Rx(0.03), None)
    pose['chest'] = (Rz(0.11 * c) @ Ry(0.02 * s) @ Rx(0.03), None)
    pose['head'] = (Rz(-0.06 * c) @ Rx(-0.09 + 0.015 * math.cos(4 * math.pi * t)), None)
    for S_, sg in (('L', 1), ('R', -1)):
        a = -sg * c                                       # arm swings against its own leg
        pose['upper_arm.' + S_] = (kit.swing(w.get('arm', 0.42) * a + 0.03) @ Ry(-sg * 0.05), None)
        pose['forearm.' + S_] = (kit.swing(w.get('elbow', 0.42) + 0.22 * a), None)
        pose['hand.' + S_] = (kit.swing(0.10), None)
    world = rig.fk(pose)
    Wp = rig.delta(world, 'pelvis')
    for S_, sg, off in (('L', 1, 0.0), ('R', -1, 0.5)):
        (f, z), pitch, _ = foot_state(t + off, w)
        hip = world['thigh.' + S_].translation
        ankle = Vector((sg * (HIP_X - 0.02), -f, z))
        dx, dz = ankle.x - hip.x, ankle.z - hip.z
        down = math.hypot(dx, dz)
        t1, t2, ok = kit.ik2((-hip.y, 0.0), (f, -down), L1, L2, bend=1)
        roll = Ry(-math.atan2(dx, -dz))
        Wt, Ws, Wf = roll @ kit.swing(t1), roll @ kit.swing(t2), kit.swing(pitch)
        pose['thigh.' + S_] = (Wp.inverted() @ Wt, None)
        pose['shin.' + S_] = (Wt.inverted() @ Ws, None)
        pose['foot.' + S_] = (Ws.inverted() @ Wf, None)
        if not ok:
            print('  leg overstretched at t=%.2f %s' % (t, S_))
    return pose


def idle_pose(rig, t):
    br = math.sin(2 * math.pi * t)
    pose = {
        'pelvis': (Rx(0.01), Vector((0.012 * math.sin(2 * math.pi * t * 0.5), 0, -0.012 + 0.004 * br))),
        'spine': (Rx(0.015 * br), None),
        'chest': (Rx(0.02 * br) @ Rz(0.03 * math.sin(math.pi * t)), None),
        'head': (Rz(0.10 * math.sin(math.pi * t + 0.4)) @ Rx(-0.03 * br), None),
    }
    for S_, sg in (('L', 1), ('R', -1)):
        pose['upper_arm.' + S_] = (kit.swing(0.04 + 0.02 * br) @ Ry(-sg * (0.05 + 0.02 * br)), None)
        pose['forearm.' + S_] = (kit.swing(0.28 + 0.03 * br), None)
    world = rig.fk(pose)
    Wp = rig.delta(world, 'pelvis')
    for S_, sg in (('L', 1), ('R', -1)):
        hip = world['thigh.' + S_].translation
        f = 0.03 * sg
        ankle = Vector((sg * (HIP_X + 0.02), -f, ANKLE_Z))
        dx, dz = ankle.x - hip.x, ankle.z - hip.z
        t1, t2, _ = kit.ik2((-hip.y, 0.0), (f, -math.hypot(dx, dz)), L1, L2)
        roll = Ry(-math.atan2(dx, -dz))
        Wt, Ws = roll @ kit.swing(t1), roll @ kit.swing(t2)
        pose['thigh.' + S_] = (Wp.inverted() @ Wt, None)
        pose['shin.' + S_] = (Wt.inverted() @ Ws, None)
        pose['foot.' + S_] = (Ws.inverted(), None)
    return pose


def harvest_pose(rig, t):
    """Kneeling on the right knee, both hands working at a plant in front. Loops."""
    br = math.sin(2 * math.pi * t)
    pose = {
        'pelvis': (Rx(0.50), Vector((0, -0.04, -0.41 + 0.008 * br))),
        'spine': (Rx(0.20), None),
        'chest': (Rx(0.16 + 0.03 * br), None),
        'head': (Rx(-0.30 + 0.03 * br), None),
    }
    for S_, sg in (('L', 1), ('R', -1)):
        k = br * sg
        pose['upper_arm.' + S_] = (kit.swing(0.25 + 0.14 * k) @ Ry(sg * 0.10), None)
        pose['forearm.' + S_] = (kit.swing(0.55 - 0.18 * k), None)
        pose['hand.' + S_] = (kit.swing(0.25 + 0.2 * k), None)
    world = rig.fk(pose)
    kit.leg_pose(rig, pose, world, 'pelvis', ('thigh.L', 'shin.L', 'foot.L'), Vector((HIP_X, -0.34, ANKLE_Z)), 0.0, L1, L2)
    kit.leg_pose(rig, pose, world, 'pelvis', ('thigh.R', 'shin.R', 'foot.R'), Vector((-HIP_X, 0.34, 0.20)), -1.15, L1, L2)
    return pose


def use_pose(rig, t):
    """Raise the right hand to the helmet port, hold, lower. Plays once."""
    k = kit.smooth(t / 0.3) if t < 0.5 else kit.smooth((1 - t) / 0.3)
    pose = idle_pose(rig, 0.0)
    pose['upper_arm.R'] = (kit.swing(0.04 + 1.45 * k) @ Ry(0.05 + 0.30 * k), None)
    pose['forearm.R'] = (kit.swing(0.28 + 1.35 * k), None)
    pose['hand.R'] = (kit.swing(0.3 * k), None)
    pose['head'] = (Rx(-0.10 * k) @ Rz(-0.12 * k), None)
    pose['chest'] = (Rz(-0.08 * k), None)
    return pose


def death_pose(rig, t):
    """Sag, then fall forward and stay down. Plays once and holds."""
    a, b = kit.smooth(t / 0.25), kit.smooth((t - 0.2) / 0.5)
    pose = {
        'pelvis': (Rx(0.15 * a + 1.33 * b), Vector((0, -0.62 * b, -0.10 * a - 0.60 * b))),
        'spine': (Rx(0.10 * a - 0.05 * b), None),
        'chest': (Rx(0.12 * a - 0.07 * b), None),
        'head': (Rx(0.25 * a - 0.55 * b) @ Rz(0.35 * b), None),
    }
    for S_, sg in (('L', 1), ('R', -1)):
        pose['upper_arm.' + S_] = (kit.swing(0.1 * a + (1.25 if sg > 0 else 0.5) * b) @ Ry(-sg * 0.35 * b), None)
        pose['forearm.' + S_] = (kit.swing(0.3 + 0.5 * b), None)
        pose['thigh.' + S_] = (kit.swing(0.35 * a * (1 - b) + (0.10 if sg > 0 else -0.05) * b) @ Ry(-sg * 0.06 * b), None)
        pose['shin.' + S_] = (kit.swing(-0.6 * a * (1 - b) - (0.25 if sg < 0 else 0.05) * b), None)
        pose['foot.' + S_] = (kit.swing(-0.9 * b), None)
    return pose


def _keys(t, keys):
    """Looping value through (time, value, ease) keys; ease 2 accelerates into the key."""
    t %= 1.0
    pts = keys + [(keys[0][0] + 1.0,) + tuple(keys[0][1:])]
    if t < pts[0][0]:
        t += 1.0
    for (t0, v0, _), (t1, v1, ease) in zip(pts, pts[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0)
            return v0 + (v1 - v0) * (u ** ease if ease != 1 else kit.smooth(u))
    return pts[-1][1]


def mine_pose(rig, t):
    """Swing a pick with the right arm: wind up over the shoulder, strike down in front, recover. Loops."""
    w = _keys(t, [(0.0, 0.40, 1), (0.30, 1.0, 1), (0.47, 0.0, 2.2), (0.56, -0.10, 1), (0.72, 0.0, 1)])   # 1 = wound up, 0 = impact
    d = 1 - w
    lean, twist = 0.34 * d - 0.10 * w, 0.24 * d - 0.26 * w          # twist > 0: right shoulder forward
    pose = {
        'pelvis': (Rz(0.25 * twist) @ Rx(0.08 + 0.10 * d), Vector((0.01 * w, -0.02 - 0.05 * d, -0.12 - 0.06 * d))),
        'spine': (Rz(0.30 * twist) @ Rx(0.45 * lean), None),
        'chest': (Rz(0.45 * twist) @ Rx(0.55 * lean), None),
        'head': (Rz(-0.8 * twist) @ Rx(-0.55 * lean + 0.06), None),
        'upper_arm.R': (kit.swing(0.80 + 1.95 * w) @ Ry(0.10 + 0.18 * w), None),
        'forearm.R': (kit.swing(0.38 + 0.72 * w), None),
        'hand.R': (kit.swing(0.25 - 0.50 * w), None),
        'upper_arm.L': (kit.swing(0.50 - 0.30 * w) @ Ry(-0.20 - 0.08 * w), None),
        'forearm.L': (kit.swing(0.95 - 0.25 * w), None),
        'hand.L': (kit.swing(0.20), None),
    }
    world = rig.fk(pose)
    kit.leg_pose(rig, pose, world, 'pelvis', ('thigh.L', 'shin.L', 'foot.L'), Vector((HIP_X + 0.06, -0.15, ANKLE_Z)), 0.0, L1, L2)
    kit.leg_pose(rig, pose, world, 'pelvis', ('thigh.R', 'shin.R', 'foot.R'), Vector((-HIP_X - 0.06, 0.13, ANKLE_Z)), 0.0, L1, L2)
    return pose


def shoot_pose(rig, t):
    """Right arm straight out, aiming along -Y, with a small recoil kick each loop."""
    k = kit.smooth(t / 0.15) if t < 0.15 else 1 - kit.smooth((t - 0.15) / 0.65)
    pose = {
        'pelvis': (Rz(0.07), Vector((0, 0.012 * k, -0.035 - 0.006 * k))),
        'spine': (Rz(0.06) @ Rx(-0.02 * k), None),
        'chest': (Rz(0.11) @ Rx(0.03 - 0.05 * k), None),
        'head': (Rz(-0.24) @ Rx(-0.01 + 0.07 * k), None),
        'forearm.R': (kit.swing(0.03 + 0.08 * k), None),
        'hand.R': (kit.swing(0.02 + 0.05 * k), None),
        'upper_arm.L': (kit.swing(0.12 - 0.05 * k) @ Ry(-0.30 - 0.04 * k), None),
        'forearm.L': (kit.swing(0.55), None),
        'hand.L': (kit.swing(0.15), None),
    }
    world = rig.fk(pose)
    # the arm is aimed in world axes, so the turned chest does not turn the aim
    aim = kit.swing(math.pi / 2 - 0.02 + 0.07 * k) @ Ry(-ARM_OUT)
    pose['upper_arm.R'] = (rig.delta(world, 'chest').inverted() @ aim, None)
    world = rig.fk(pose)
    kit.leg_pose(rig, pose, world, 'pelvis', ('thigh.L', 'shin.L', 'foot.L'), Vector((HIP_X + 0.04, -0.12, ANKLE_Z)), 0.0, L1, L2)
    kit.leg_pose(rig, pose, world, 'pelvis', ('thigh.R', 'shin.R', 'foot.R'), Vector((-HIP_X - 0.04, 0.10, ANKLE_Z)), 0.0, L1, L2)
    return pose


DRIVE = dict(drop=0.42, foot=0.52)     # hips this far below standing; ankles this far in front of the hips


def drive_pose(rig, t):
    """Seated at a yoke: thighs level, shins down, both hands forward at chest height. Loops."""
    sway, bob = math.sin(2 * math.pi * t), math.sin(4 * math.pi * t)
    st = math.sin(4 * math.pi * t + 0.9) * 0.6 + math.sin(2 * math.pi * t + 2.1) * 0.4      # small steering corrections
    pose = {
        'pelvis': (Rx(-0.05), Vector((0.006 * sway, 0, -DRIVE['drop'] + 0.004 * bob))),
        'spine': (Rz(0.015 * sway) @ Rx(0.02), None),
        'chest': (Rz(0.03 * st) @ Ry(0.015 * sway) @ Rx(0.06 + 0.01 * bob), None),
        'head': (Rz(0.07 * sway - 0.03 * st) @ Rx(-0.03 - 0.01 * bob), None),
    }
    for S_, sg in (('L', 1), ('R', -1)):
        k = sg * st                                        # one hand pushes while the other pulls
        pose['upper_arm.' + S_] = (kit.swing(0.80 + 0.07 * k) @ Ry(sg * 0.31), None)
        pose['forearm.' + S_] = (kit.swing(0.92 - 0.10 * k), None)
        pose['hand.' + S_] = (kit.swing(-0.15), None)
    world = rig.fk(pose)
    for S_, sg in (('L', 1), ('R', -1)):
        kit.leg_pose(rig, pose, world, 'pelvis', ('thigh.' + S_, 'shin.' + S_, 'foot.' + S_),
                     Vector((sg * (HIP_X + 0.02), -DRIVE['foot'], ANKLE_Z)), 0.0, L1, L2)
    return pose


def _bump(t, t0, t1):
    """0 outside [t0, t1], a smooth hump inside."""
    return math.sin(math.pi * min(1.0, max(0.0, (t - t0) / (t1 - t0))))


def _feet(rig, pose, ankles, pitches=(0.0, 0.0)):
    """Solve both legs to ankle targets (armature space) once the upper body is posed."""
    world = rig.fk(pose)
    for S_, ank, p in (('L', ankles[0], pitches[0]), ('R', ankles[1], pitches[1])):
        kit.leg_pose(rig, pose, world, 'pelvis', ('thigh.' + S_, 'shin.' + S_, 'foot.' + S_), ank, p, L1, L2)
    return pose


IDLE_ANKLE = (Vector((HIP_X + 0.02, -0.03, ANKLE_Z)), Vector((-HIP_X - 0.02, 0.03, ANKLE_Z)))   # where idle_pose stands


def hit_pose(rig, t):
    """A blow from the front: torso and head snap back, arms fly out, the right foot catches half a step
    back, then the body recovers to the Idle pose. Plays once."""
    k = kit.smooth(t / 0.16) * (1 - kit.smooth((t - 0.30) / 0.70))               # the knock
    h = kit.smooth(t / 0.24) * (1 - kit.smooth((t - 0.38) / 0.62))               # the head lags the body
    back = kit.smooth((t - 0.05) / 0.27) * (1 - kit.smooth((t - 0.50) / 0.42))    # right foot out and home again
    pose = {
        'pelvis': (Rz(0.05 * k) @ Rx(0.01 - 0.10 * k), Vector((0, 0.11 * k, -0.012 - 0.05 * k))),
        'spine': (Rx(-0.12 * k), None),
        'chest': (Rz(0.06 * k) @ Rx(-0.20 * k), None),
        'head': (Rx(-0.34 * h) @ Rz(-0.06 * h), None),
    }
    for S_, sg in (('L', 1), ('R', -1)):
        pose['upper_arm.' + S_] = (kit.swing(0.04 + 0.45 * k) @ Ry(-sg * (0.05 + 0.85 * k)), None)
        pose['forearm.' + S_] = (kit.swing(0.28 + 0.45 * h), None)
        pose['hand.' + S_] = (kit.swing(0.25 * h), None)
    lift = 0.05 * _bump(t, 0.05, 0.32) + 0.04 * _bump(t, 0.50, 0.92)
    right = IDLE_ANKLE[1] + Vector((0, 0.22 * back, lift))
    return _feet(rig, pose, (IDLE_ANKLE[0], right), (0.0, -3.0 * lift))


def _track(t, keys):
    """One-shot value through (time, value) keys, eased between them and held at the ends."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * kit.smooth((t - t0) / (t1 - t0))
    return keys[-1][1]


def _roll(p):
    """Ankle (forward, up) offset when the foot pivots on the ball by pitch p (< 0: heel up)."""
    return BALL - BALL * math.cos(p) - ANKLE_Z * math.sin(p), -BALL * math.sin(p) + ANKLE_Z * math.cos(p) - ANKLE_Z


HOP_PUSH = (0.22, 0.38)        # crouched at the first time, toes leave the ground at the second


def hop_pose(rig, t):
    """A short jump in place: crouch, push off with the arms swinging up, tuck, reach down for the
    landing. The game lifts the body; here only the pose changes. Plays once and holds the reach."""
    c0, c1 = HOP_PUSH
    lean = _track(t, [(0, 0.01), (c0, 0.30), (c1, -0.06), (0.62, 0.16), (1.0, 0.06)])
    bend = _track(t, [(0, 0.0), (c0, 0.12), (c1, -0.04), (0.62, 0.10), (1.0, 0.03)])
    pose = {
        'pelvis': (Rx(lean), Vector((0, _track(t, [(0, 0), (c0, 0.06), (c1, -0.02), (0.62, 0.0)]),
                                     _track(t, [(0, -0.012), (c0, -0.17), (c1, 0.04), (0.62, 0.03), (1.0, -0.01)])))),
        'spine': (Rx(bend), None),
        'chest': (Rx(bend), None),
        'head': (Rx(-0.75 * (lean + 2 * bend) + 0.04), None),
    }
    swing = _track(t, [(0, 0.04), (c0, -0.55), (c1, 2.3), (0.62, 1.0), (1.0, 0.55)])
    out = _track(t, [(0, 0.05), (c1, 0.12), (0.62, 0.30), (1.0, 0.60)])
    for S_, sg in (('L', 1), ('R', -1)):
        pose['upper_arm.' + S_] = (kit.swing(swing) @ Ry(-sg * out), None)
        pose['forearm.' + S_] = (kit.swing(_track(t, [(0, 0.28), (c0, 0.30), (c1, 0.35), (0.62, 0.95), (1.0, 0.45)])), None)
        pose['hand.' + S_] = (kit.swing(_track(t, [(0, 0.0), (c0, -0.2), (c1, 0.25), (1.0, 0.1)])), None)
    if t <= c1:                                         # on the ground: flat, then rolling up onto the balls
        p = -0.8 * kit.smooth((t - c0) / (c1 - c0))
        f, z = _roll(p)
    else:                                               # in the air: tuck, then reach down
        f0, z0 = _roll(-0.8)
        p = _track(t, [(c1, -0.8), (0.62, -0.35), (1.0, -0.12)])
        f = _track(t, [(c1, f0), (0.62, -0.06), (1.0, 0.05)])
        z = _track(t, [(c1, z0), (0.62, 0.30), (1.0, 0.03)])
    ank = [a + Vector((0, -f, z)) for a in IDLE_ANKLE]
    return _feet(rig, pose, ank, (p, p))


def fly_pose(rig, t):
    """Hovering on the jetpack: legs together, a little bent and trailing, a gentle bob, arms a little out
    for balance, eyes ahead. Loops."""
    w = 2 * math.pi * t
    bob, lag = math.sin(w), math.sin(w - 1.0)          # the legs and arms follow the body a beat late
    pose = {
        'pelvis': (Rz(0.03 * math.sin(w + 0.6)) @ Rx(0.12 + 0.015 * lag), Vector((0, 0, 0.05 + 0.022 * bob))),
        'spine': (Rx(-0.02), None),
        'chest': (Rx(-0.03 + 0.01 * lag) @ Rz(-0.02 * math.sin(w + 0.6)), None),
        'head': (Rz(0.04 * math.sin(w + 1.6)) @ Rx(-0.08 - 0.02 * lag), None),
    }
    for S_, sg in (('L', 1), ('R', -1)):
        k = math.sin(w - 1.0 + sg * 0.5)
        pose['upper_arm.' + S_] = (kit.swing(0.16 + 0.04 * k) @ Ry(-sg * (0.42 + 0.05 * k)), None)
        pose['forearm.' + S_] = (kit.swing(0.48 + 0.06 * lag), None)
        pose['hand.' + S_] = (kit.swing(0.22), None)
    dz = 0.02 + 0.026 * lag
    ank = (Vector((0.125, 0.25, 0.27 + dz)), Vector((-0.125, 0.30, 0.31 + dz)))
    return _feet(rig, pose, ank, (-0.45 + 0.05 * lag, -0.55 + 0.05 * lag))


def wave_pose(rig, t):
    """A friendly greeting from Idle: the right arm goes up and out, the forearm waves twice with the palm
    to the front, the head tilts, then back to Idle. Plays once."""
    k = kit.smooth(t / 0.25) * (1 - kit.smooth((t - 0.78) / 0.22))
    u = min(1.0, max(0.0, (t - 0.25) / 0.53))
    wave = 0.40 * math.sin(4 * math.pi * u) * kit.smooth(u / 0.2) * kit.smooth((1 - u) / 0.2)
    pose = idle_pose(rig, 0.0)
    pose['chest'] = (Ry(0.04 * k) @ Rz(-0.05 * k), None)
    pose['head'] = (Ry(0.13 * k + 0.03 * wave) @ Rz(0.10 * math.sin(0.4) - 0.14 * k) @ Rx(-0.05 * k), None)
    pose['upper_arm.R'] = (kit.swing(0.04 * (1 - k)) @ Rx(0.30 * k) @ Ry(0.05 + 2.15 * k), None)
    pose['forearm.R'] = (kit.swing(0.28 * (1 - k)) @ Ry(k * (0.85 + wave)), None)
    hand = rig.rest['hand.R'].to_3x3() @ Vector((0, 1, 0))            # turn the palm to the front
    pose['hand.R'] = (Matrix.Rotation(k * math.pi / 2, 4, hand) @ Ry(0.15 * wave), None)
    pose['upper_arm.L'] = (kit.swing(0.04 + 0.05 * k) @ Ry(-0.05 - 0.06 * k), None)
    return pose


# Carry: Walk's feet (same cycle, stride and timing, so the same speed), a crate held against the chest.
CARRY = dict(WALK, drop=0.06, bob=0.026, lift=0.09, lean=-0.03)
# the carried crate (carry_crate.py builds it to this size), its centre in armature space with the chest at
# rest; it rides on the chest bone, and so do the arms, so it stays between the hands in every frame
CRATE = dict(size=(0.50, 0.355, 0.355), centre=Vector((0, -0.41, 1.13)))
GRIP = Vector((0.305, -0.43, 1.08))      # left palm centre, chest at rest (the right one mirrored)


def _aim(d0, x0, d1, x1):
    """Rotation taking direction d0 to d1, with side x0 turned towards x1."""
    def frame(d, x):
        d = d.normalized()
        x = (x - d * x.dot(d)).normalized()
        return Matrix((d, x, d.cross(x))).transposed()
    return (frame(d1, x1) @ frame(d0, x0).transposed()).to_4x4()


def carry_arms(rig):
    """Arm rotations (relative to the chest) that put the palms on the crate's sides, elbows bent down and out."""
    pose = {}
    X = Vector((1, 0, 0))
    for S_, sg in (('L', 1), ('R', -1)):
        S = rig.rest['upper_arm.' + S_].translation
        hand = Vector((-sg * 0.03, -1.0, -0.12)).normalized()            # fingers forward along the side
        W = Vector((sg * GRIP.x, GRIP.y, GRIP.z)) - hand * 0.115
        n = (W - S).normalized()
        d = (W - S).length
        pole = Vector((sg * 0.7, 0.35, -1.0))
        p = (pole - n * pole.dot(n)).normalized()
        a = math.acos(max(-1.0, min(1.0, (UPPER ** 2 + d * d - FORE ** 2) / (2 * UPPER * d))))
        E = S + (n * math.cos(a) + p * math.sin(a)) * UPPER
        du, df = (E - S).normalized(), (W - E).normalized()
        hinge = du.cross(df)
        hinge = hinge if hinge.x > 0 else -hinge
        rest = {b: rig.rest[b + '.' + S_].to_3x3() @ Vector((0, 1, 0)) for b in ('upper_arm', 'forearm', 'hand')}
        Wu = _aim(rest['upper_arm'], X, du, hinge)
        Wf = _aim(rest['forearm'], X, df, hinge)
        Wh = _aim(rest['hand'], X, hand, X)
        pose['upper_arm.' + S_] = (Wu, None)
        pose['forearm.' + S_] = (Wu.inverted() @ Wf, None)
        pose['hand.' + S_] = (Wf.inverted() @ Wh, None)
    return pose


def carry_pose(rig, t):
    """Walking with a crate hugged to the chest: elbows bent, a slight backward lean, the chest kept square."""
    c, s = math.cos(2 * math.pi * t), math.sin(2 * math.pi * (t - 0.05))
    step = math.cos(4 * math.pi * (t - 0.07))
    pose = walk_pose(rig, t, CARRY)
    pose['spine'] = (Rz(0.06 * c) @ Ry(0.025 * s) @ Rx(-0.03), None)
    pose['chest'] = (Rz(0.07 * c) @ Ry(0.02 * s) @ Rx(-0.04 + 0.012 * step), None)
    pose['head'] = (Rz(-0.03 * c) @ Rx(0.08 - 0.012 * step), None)
    pose.update(carry_arms(rig))
    return pose


def animate(arm):
    rig = kit.Rig(arm)
    arm.animation_data_create()
    actions = {}
    for name, n, fn in (('Idle', 72, lambda t: idle_pose(rig, t * 2)), ('Run', RUN['frames'], lambda t: walk_pose(rig, t, RUN)),
                        ('Harvest', 36, lambda t: harvest_pose(rig, t)), ('Use', 24, lambda t: use_pose(rig, t)),
                        ('Death', 40, lambda t: death_pose(rig, t)),
                        ('Mine', 19, lambda t: mine_pose(rig, t)), ('Shoot', 10, lambda t: shoot_pose(rig, t)),
                        ('Drive', 36, lambda t: drive_pose(rig, t)),
                        ('HitReact', 11, lambda t: hit_pose(rig, t)), ('Hop', 15, lambda t: hop_pose(rig, t)),
                        ('Fly', 24, lambda t: fly_pose(rig, t)), ('Wave', 29, lambda t: wave_pose(rig, t)),
                        ('Carry', CARRY['frames'], lambda t: carry_pose(rig, t)),
                        ('Walk', WALK['frames'], lambda t: walk_pose(rig, t))):
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        arm.animation_data.action = act
        rig._lastq = {}
        for fr in range(n + 1):
            rig.key(fn(fr / n), fr + 1)
        act['speed'] = {'Walk': WALK['speed'], 'Run': RUN['speed'], 'Carry': CARRY['speed']}.get(name, 0.0)
        actions[name] = (act, n)
    return rig, actions


def check_walk(arm, rig, clips=(('Walk', WALK), ('Carry', CARRY))):
    """Measure foot slide and ground penetration on the evaluated rig (cm), worst over the walking clips."""
    scene = bpy.context.scene
    was = arm.animation_data.action
    worst_slide = worst_sink = 0.0
    pts = {'heel': Vector((0, -HEEL, 0)), 'ball': Vector((0, -BALL, 0)), 'toe': Vector((0, -TOE, 0.01))}
    for name, w in clips:
        arm.animation_data.action = bpy.data.actions[name]
        n = w['frames']
        slide = sink = 0.0
        for fr in range(n):
            scene.frame_set(fr + 1)
            dg = bpy.context.evaluated_depsgraph_get()
            ev = arm.evaluated_get(dg)
            for S_, sg, off in (('L', 1, 0.0), ('R', -1, 0.5)):
                pb = ev.pose.bones['foot.' + S_]
                M = pb.matrix @ rig.rest['foot.' + S_].inverted()
                x = sg * HIP_X
                got = {k: M @ (Vector((x, 0, 0)) + p) for k, p in pts.items()}
                sink = max(sink, -min(g.z for g in got.values()))
                _, _, contact = foot_state(fr / n + off, w)
                if contact:
                    kind, fpos = contact
                    p = got['heel'] if kind == 'heel' else got['ball']
                    want_f = fpos if kind != 'flat' else fpos + BALL
                    slide = max(slide, abs(-p.y - want_f), abs(p.z))
        print('  %s: foot slide %.2f cm, ground penetration %.2f cm, speed %.3f m/s' % (name, slide * 100, sink * 100, w['speed']))
        worst_slide, worst_sink = max(worst_slide, slide), max(worst_sink, sink)
    arm.animation_data.action = was
    return worst_slide * 100, worst_sink * 100
REVIEW = dict(size=1.95, target_z=1.0)
POSE_SHOTS = [('Harvest', 0.25), ('Use', 0.5), ('Death', 0.3), ('Death', 1.0), ('Run', 0.2), ('Mine', 0.3), ('Shoot', 0.15), ('Drive', 0.25),
              ('HitReact', 0.27), ('Carry', 0.25), ('Hop', 0.5), ('Fly', 0.25), ('Wave', 0.45)]
