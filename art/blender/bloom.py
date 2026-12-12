# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Bloom Mother: apex creature of the jungle planet and guardian of a signal shard.
A bulbous body armoured in overlapping bracts, raised on six arching root-legs and
crowned by a heavy six-petal flower with the shard glowing in its heart.
Rig, Idle, Walk, Bloom, Whip, Summon, Roar and Death."""
import math

import bpy
from mathutils import Matrix, Vector

import kit
from kit import Rx, Ry, Rz, T

C = dict(violet='#4E2468', violet_lt='#6E3A8A', violet_dk='#3A1D4E', plum='#5A2448', plum_lt='#7A3A62',
         mauve='#8E5A80', root='#2E5638', root_lt='#3E6E44', root_dk='#233F2C', bark='#3E3A2C',
         petal='#D9408F', petal_dk='#A82C6E', coral='#F2735E', coral_lt='#F58A6E', inner='#F7C0CC',
         inner_lt='#F9D3D6', inner_dk='#E88AA8', pod='#E23ACB', pod_dk='#B02A9E', shard='#3BF3FA',
         shard_lt='#B8FBFF', horn='#EAD6AE', mouth='#3A1E2E')

PAIRS = {1: -0.95, 2: 0.10, 3: 1.00}          # leg pair -> hip Y (1 = front)
HIP_X = {1: 1.00, 2: 1.15, 3: 0.90}
HIP_Z = {1: 1.85, 2: 1.85, 3: 1.95}
FOOT_X = {1: 3.00, 2: 3.25, 3: 3.00}
BIAS = {1: -1.30, 2: 0.0, 3: 1.30}            # foot Y relative to its hip
ANKLE_Z = 0.32
L1, L2 = 1.50, 2.90
UP = 2.2                                      # knees arch high above the hips
TOE = 0.62
PARENT = {1: 'chest', 2: 'body', 3: 'rear'}
REVIEW = dict(size=7.4, target_z=2.3)

BODY = [  # Y, centre Z, half width, half height
    (-1.78, 2.25, 0.30, 0.30), (-1.52, 2.22, 0.90, 0.80), (-0.95, 2.18, 1.28, 1.05), (-0.20, 2.18, 1.42, 1.12),
    (0.55, 2.22, 1.36, 1.08), (1.20, 2.30, 1.10, 0.90), (1.65, 2.40, 0.65, 0.55), (1.92, 2.45, 0.18, 0.18)]
SPINE_M = Rx(-math.pi / 2)                    # loft axis -> +Y; side 5 is the top, side 1 the belly
BODY_P = Vector((0, 0.15, 2.20))              # body pivot
STEM_P = Vector((0, -0.30, 2.70))
FLOWER_P = Vector((0, -0.52, 3.56))           # the flower stands on a short neck above the body
FLOWER_TILT = 0.22
FLOWER_M = T(FLOWER_P) @ Rx(FLOWER_TILT)      # the flower leans a little forward
F3 = FLOWER_M.to_3x3()

# petals: angle round the flower (0 = +X), inner?
PETALS = [(-math.pi / 2, False), (math.pi / 6, False), (5 * math.pi / 6, False),
          (math.pi / 2, True), (7 * math.pi / 6, True), (-math.pi / 6, True)]
# hinge radius, rest lean out from upright, length, width scale, how far the upper petal curls
# outward, and the turn that closes (bud) or opens (wide) it from rest
PET = {False: dict(R=0.80, a=1.05, L=2.10, w=1.0, curl=1.15, close=-1.35, open=0.30),
       True: dict(R=0.60, a=0.85, L=1.85, w=0.82, curl=1.05, close=-1.13, open=0.40)}
# petal cross-sections: fraction of its length, half width, cup, thickness, shift along the normal
PET_ST = [(-0.08, 0.36, 0.00, 0.15, 0.00), (0.22, 0.68, 0.13, 0.09, 0.00), (0.45, 0.84, 0.17, 0.08, 0.02),
          (0.66, 0.80, 0.11, 0.07, 0.00), (0.84, 0.56, 0.05, 0.06, -0.02)]
# the collar under the petals, tapering into the stalk: (z along the flower axis, radius)
COLLAR = [(-1.02, 0.44), (-0.78, 0.48), (-0.55, 0.55), (-0.33, 0.65), (-0.12, 0.77), (0.06, 0.87), (0.20, 0.90),
          (0.33, 0.80)]

PODS = [(-1.30, 1.25, 1.00), (-0.40, 1.70, 1.15), (0.60, 1.62, 0.95)]     # y, angle from the top, size
VINES = {  # name: three points (base inside the body, joint, tip), parent
    'FL': ([(0.42, -1.52, 1.82), (0.95, -2.42, 1.22), (1.40, -3.10, 1.55)], 'chest'),
    'BL': ([(0.40, 1.58, 2.12), (0.85, 2.62, 1.52), (1.25, 3.55, 0.92)], 'rear'),
}


def along_y(rings):
    return [(0, -z, y, rx, rz) for (y, z, rx, rz) in rings]


def ring_at(rings, y):
    for (y0, z0, w0, h0), (y1, z1, w1, h1) in zip(rings, rings[1:]):
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0)
            return z0 + (z1 - z0) * t, w0 + (w1 - w0) * t, h0 + (h1 - h0) * t
    r = rings[0] if y < rings[0][0] else rings[-1]
    return r[1], r[2], r[3]


def surface(y, ang, s=1, inset=0.95):
    """Point on the body at Y, angle from the top (0) down the side, and its outward normal."""
    zc, hw, hh = ring_at(BODY, y)
    p = Vector((s * hw * math.sin(ang) * inset, y, zc + hh * math.cos(ang) * inset))
    n = Vector((s * math.sin(ang) * hh, 0, math.cos(ang) * hw)).normalized()
    return p, n


def body_band(i, k):
    if k == 5:
        return C['violet_dk']
    if k in (4, 6):
        return C['violet'] if i % 2 else C['violet_dk']
    if k in (3, 7):
        return C['plum']
    if k == 1:
        return C['mauve']
    return C['plum_lt']


def body_weights(co):
    y = co.y
    if y <= PAIRS[1]:
        return {'chest': 1}
    if y >= PAIRS[3]:
        return {'rear': 1}
    m = PAIRS[2]
    if y < m:
        t = (m - y) / (m - PAIRS[1])
        return {'chest': t, 'body': 1 - t}
    t = (y - m) / (PAIRS[3] - m)
    return {'rear': t, 'body': 1 - t}


def body_bone(y):
    return max(body_weights(Vector((0, y, 0))).items(), key=lambda kv: kv[1])[0]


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


def pole_for(hip, ankle, s, up=UP):
    h = Vector((ankle.x - hip.x, ankle.y - hip.y, 0)) + Vector((s * 0.4, 0, 0))
    h.normalize()
    return h + Vector((0, 0, up))


def leg_names():
    for p in PAIRS:
        for s, S_ in ((1, 'L'), (-1, 'R')):
            yield p, s, S_ + str(p)


def stance_target(p, s):
    return Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p], ANKLE_Z))


def rest_leg(p, s):
    hip = Vector((s * HIP_X[p], PAIRS[p], HIP_Z[p]))
    ankle = stance_target(p, s)
    knee, ank, Ft, Fs, _ = solve_leg(hip, ankle, pole_for(hip, ankle, s))
    return hip, knee, ank, Ft, Fs


REST = {n: rest_leg(p, s) for p, s, n in leg_names()}


def cone(b, base, direction, r, length, color, sides=5, **kw):
    rot = Vector(direction).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return b.loft([(0, 0, 0, r, r), (0, 0, length, 0, 0)], color, sides=sides, m=T(base) @ rot, **kw)


def petal_frame(ang, inner):
    """Flower space -> petal space: x along the rim, y inward, z along the petal."""
    P = PET[inner]
    r = Vector((math.cos(ang), math.sin(ang), 0))
    t = Vector((-math.sin(ang), math.cos(ang), 0))
    B = Matrix((t, -r, Vector((0, 0, 1)))).transposed().to_4x4()
    hinge = r * P['R'] + Vector((0, 0, 0.20))
    lean = P['a'] + FLOWER_TILT * math.sin(ang)        # undo the flower's forward tilt: rear petals open as far
    return T(hinge) @ B @ Rx(lean), hinge, t


def petal_spine(P, u, steps=48):
    """Petal space: centre of the petal's midline at fraction u of its length, its direction
    and its inward normal. The lower third rises straight and cups the shard; above it the
    petal curls outward, more and more towards the tip, so its pale inside shows from the side."""
    L, curl = P['L'], P['curl']

    def turn(f):
        return curl * max(0.0, (f - 0.30) / 0.70) ** 1.35
    if u <= 0:
        return Vector((0, 0, u * L)), Vector((0, 0, 1)), Vector((0, 1, 0))
    y = z = 0.0
    h = u / steps
    for i in range(steps):
        a = turn((i + 0.5) * h)
        y -= math.sin(a) * h * L
        z += math.cos(a) * h * L
    a = turn(u)
    return Vector((0, y, z)), Vector((0, -math.sin(a), math.cos(a))), Vector((0, math.cos(a), math.sin(a)))


def petal_section(P, u, w, cup, t, yo):
    """The 8 points of a petal cross-section (petal space): edge, outer side, edge, inner side."""
    c, _, n = petal_spine(P, u)
    w *= P['w']
    sec = [(-w, yo + cup)] + [(x * w, yo + cup * x * x - t / 2) for x in (-0.5, 0.0, 0.5)] + [(w, yo + cup)] + \
        [(x * w, yo + cup * x * x + t / 2) for x in (0.5, 0.0, -0.5)]
    return [c + Vector((x, 0, 0)) + n * yy for x, yy in sec]


def petal_tip(P):
    c, _, n = petal_spine(P, 1.0)
    return c - n * 0.03


def petal_sheet(b, P, band, **kw):
    """A heavy cupped petal with a curled-back tip: a crescent cross-section lofted along a
    curving midline, ending in a point. Faces 0-3 are the outer (convex) side, 4-7 the inner
    side. band(i, k) colours band i, face k."""
    import bmesh
    tb = bmesh.new()
    rings = [[tb.verts.new(p) for p in petal_section(P, *st)] for st in PET_ST]
    tip = tb.verts.new(petal_tip(P))
    fc = {}
    for i in range(len(rings) - 1):
        for k in range(8):
            j = (k + 1) % 8
            fc[tb.faces.new((rings[i][k], rings[i][j], rings[i + 1][j], rings[i + 1][k]))] = band(i, k)
    for k in range(8):
        fc[tb.faces.new((rings[-1][k], rings[-1][(k + 1) % 8], tip))] = band(len(rings) - 1, k)
    tb.faces.new(list(reversed(rings[0])))
    return b._done(tb, band(0, 0), facecolors=fc, **kw)


def bow(M, along_local_len, world_dir, amount):
    """Ring-centre offsets that bow a limb loft (built along local -z) towards world_dir."""
    R = M.to_3x3()
    axis = (R @ Vector((0, 0, -1))).normalized()
    w = (world_dir - axis * world_dir.dot(axis)).normalized()
    wl = R.inverted() @ w

    def off(z):
        f = max(0.0, min(1.0, -z / along_local_len))
        return wl * (amount * math.sin(math.pi * f))
    return off


def petal_points():
    """Rest positions of each petal's tip, edges and outer midline (armature space)."""
    out = []
    for ang, inner in PETALS:
        P = PET[inner]
        M, _, _ = petal_frame(ang, inner)
        pts = [petal_tip(P)]
        for st in PET_ST[1:]:
            sec = petal_section(P, *st)
            pts += [sec[0], sec[2], sec[4]]
        out.append([FLOWER_M @ M @ q for q in pts])
    return out


PETAL_PTS = petal_points()


def collar_r(z):
    for (z0, r0), (z1, r1) in zip(COLLAR, COLLAR[1:]):
        if z0 <= z <= z1:
            return r0 + (r1 - r0) * (z - z0) / (z1 - z0)
    return COLLAR[0][1] if z < COLLAR[0][0] else COLLAR[-1][1]


def collar_weights():
    """The collar's lower part follows the stalk and its top the flower, so it bends between them."""
    Mi = FLOWER_M.inverted()

    def fn(co):
        f = kit.smooth(((Mi @ co).z + 0.72) / 0.62)
        return {'flower': f, 'stem': 1 - f}
    return fn


def vine_names():
    for key in VINES:
        for s, S_ in ((1, 'L'), (-1, 'R')):
            yield key, s, 'vine.%s%s' % (key[0], S_)


def vine_pts(key, s):
    pts, _ = VINES[key]
    return [Vector((s * x, y, z)) for x, y, z in pts]


def pod_names():
    for i, (y, ang, sz) in enumerate(PODS):
        for s, S_ in ((1, 'L'), (-1, 'R')):
            yield i, s, 'pod.%s%d' % (S_, i + 1)


# ---------------------------------------------------------------- build

def build(collection):
    b = kit.Builder('Bloom', seed=23)

    # ------------------------------------------------ body: a bulb covered in armoured bracts
    body = b.loft(along_y(BODY), C['plum'], band=body_band, m=SPINE_M)
    b.weight(body, body_weights)
    rows = [(-1.30, 0.70, (-0.95, -0.35, 0.35, 0.95)), (-0.62, 0.95, (-1.25, -0.62, 0.0, 0.62, 1.25)),
            (0.08, 1.0, (-1.30, -0.65, 0.0, 0.65, 1.30)), (0.78, 0.95, (-1.15, -0.50, 0.15, 0.80)),
            (1.40, 0.70, (-0.75, 0.0, 0.75))]
    for y, k, angs in rows:
        for ang in angs:
            if abs(ang) < 0.3 and -0.9 < y < 0.0:          # the flower stalk rises here
                continue
            P, N = surface(y, ang)
            Tn = Vector((math.cos(ang), 0, -math.sin(ang)))
            Yb = Vector((0, 1, 0))
            w, ln = 0.34 * k, 0.78 * k
            pts = [P - N * 0.14 + Tn * w * 0.8, P - N * 0.14 - Tn * w * 0.8,
                   P + N * 0.06 + Tn * w - Yb * 0.08, P + N * 0.06 - Tn * w - Yb * 0.08,
                   P + Yb * ln * 0.45 + N * 0.15 + Tn * w * 1.05, P + Yb * ln * 0.45 + N * 0.15 - Tn * w * 1.05,
                   P + Yb * ln * 0.40 - N * 0.05,
                   P + Yb * ln + N * 0.24, P + Yb * ln * 0.8 + N * 0.06]
            part = b.hull(pts, lambda f, N=N: C['violet_lt'] if f.normal.dot(N) > 0.75 else
                          (C['violet'] if f.normal.dot(N) > 0.2 else C['violet_dk']))
            b.weight(part, body_weights)
    # thorns down the spine ridge, the third one broken short
    for i, (y, h) in enumerate(((-1.05, 0.42), (0.45, 0.55), (0.95, 0.24), (1.45, 0.40))):
        P, N = surface(y, 0.0)
        part = cone(b, P - N * 0.15, (0, 0.45, 1), 0.13, h + 0.2, C['horn'], sides=5)
        b.weight(part, body_weights)

    # ------------------------------------------------ spore pod clusters (one bone each, so they can pulse)
    for i, s, n in pod_names():
        y, ang, sz = PODS[i]
        P, N = surface(y, ang, s)
        with b.at(bone=n):
            b.ball(P - N * 0.04, 0.30 * sz, C['violet_dk'], sides=7, rings=3, squash=(1, 1, 0.8))       # socket
            for (du, dv, r) in ((0.0, 0.0, 0.20), (0.24, 0.12, 0.15), (-0.20, 0.17, 0.14), (0.06, -0.24, 0.13)):
                Tn = Vector((math.cos(ang) * s, 0, -math.sin(ang)))
                c = P + Tn * du * sz + Vector((0, dv * sz, 0)) + N * (r * sz * 0.55)
                b.ball(c, r * sz, C['pod'], sides=6, rings=3, mat='glow_magenta',
                       band=lambda i_, k_: C['pod_dk'] if i_ == 0 else None)

    # ------------------------------------------------ flower stalk, receptacle, petals, shard
    with b.at(bone='stem'):
        b.loft([(0, -0.26, 2.45, 0.60, 0.57), (0, -0.34, 2.90, 0.52, 0.50), (0, -0.44, 3.25, 0.47, 0.46),
                (0, -0.52, 3.60, 0.46, 0.46)], C['root'], sides=7,
               band=lambda i, k: C['root_lt'] if k % 2 else C['root'])
    collar_w = collar_weights()
    with b.at(FLOWER_M, bone='flower'):
        # a tapered collar: the flower's base narrows smoothly into the stalk, bending with it
        cols = (C['root_dk'], C['root'], C['root'], C['root'], C['plum'], C['plum'], C['petal_dk'])
        part = b.loft([(0, 0, z, r, r) for z, r in COLLAR], C['plum'], sides=8,
                      band=lambda i, k: C['root_lt'] if (i in (1, 2, 3) and k % 2) else cols[i])
        b.weight(part, collar_w)
        b.loft([(0, 0, 0.28, 0.76, 0.76), (0, 0, 0.37, 0.64, 0.64)], C['mouth'], sides=8)     # throat
        for j in range(6):              # pointed sepals between the petals, lying along the collar's taper
            a = j * math.pi / 3
            r = Vector((math.cos(a), math.sin(a), 0))
            t = Vector((-math.sin(a), math.cos(a), 0))
            z0, z1, z2 = 0.16, -0.02, -0.30
            pts = [r * (collar_r(z0) - 0.14) + t * sx * 0.18 + Vector((0, 0, z0)) for sx in (-1, 1)]
            pts += [r * (collar_r(z0) + 0.03) + t * sx * 0.20 + Vector((0, 0, z0 - 0.04)) for sx in (-1, 1)]
            pts += [r * (collar_r(z1) + 0.06) + t * sx * 0.15 + Vector((0, 0, z1)) for sx in (-1, 1)]
            pts += [r * (collar_r(z1) - 0.10) + Vector((0, 0, z1)), r * (collar_r(z2) - 0.06) + Vector((0, 0, z2 + 0.05)),
                    r * (collar_r(z2) + 0.07) + Vector((0, 0, z2))]
            part = b.hull(pts, lambda f, r=r: C['root_lt'] if f.normal.dot(r) > 0.8 else C['root'])
            b.weight(part, collar_w)
        for j in range(10):                                                # fangs round the throat
            a = j * math.pi / 5 + math.pi / 10
            r = Vector((math.cos(a), math.sin(a), 0))
            cone(b, r * 0.72 + Vector((0, 0, 0.20)), -r * 0.6 + Vector((0, 0, 1)), 0.08, 0.40, C['horn'])
        # the signal shard
        b.loft([(0, 0, 0.10, 0.26, 0.26), (0, 0, 0.93, 0.32, 0.32), (0.05, 0.02, 1.45, 0, 0)], C['shard'], sides=6,
               mat='glow_cyan', band=lambda i, k: C['shard_lt'] if (k + i) % 2 else C['shard'])
        for a, tilt, h in ((0.6, 0.45, 0.80), (2.9, 0.5, 0.66), (4.6, 0.4, 0.58)):
            d = Vector((math.cos(a) * math.sin(tilt), math.sin(a) * math.sin(tilt), math.cos(tilt)))
            base = Vector((math.cos(a) * 0.16, math.sin(a) * 0.16, 0.18))
            rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
            b.loft([(0, 0, 0, 0.11, 0.11), (0, 0, h * 0.65, 0.13, 0.13), (0, 0, h, 0, 0)], C['shard'], sides=6,
                   mat='glow_cyan', m=T(base) @ rot, band=lambda i, k: C['shard_lt'] if k % 2 else C['shard'])
    for j, (ang, inner) in enumerate(PETALS):
        P = PET[inner]
        M, _, _ = petal_frame(ang, inner)

        def pband(i, k):
            if k >= 4:                                                     # inner face: pale
                return (C['inner_dk'], C['inner'], C['inner_lt'], C['inner_lt'], C['inner_lt'])[i] if k in (5, 6) else \
                    (C['inner_dk'], C['inner_dk'], C['inner'], C['inner'], C['inner_lt'])[i]
            if k in (1, 2):
                return (C['petal_dk'], C['petal'], C['petal'], C['coral'], C['coral_lt'])[i]
            return (C['petal_dk'], C['petal_dk'], C['petal'], C['petal'], C['coral'])[i]
        with b.at(FLOWER_M @ M, bone='petal%d' % (j + 1)):
            petal_sheet(b, P, pband)
            if not inner:                                                  # thorns on the outer midrib
                for u, h in ((0.34, 0.26), (0.60, 0.20)):
                    c, d, n = petal_spine(P, u)
                    cone(b, c - n * 0.02, d * 0.8 - n, 0.07, h + 0.08, C['horn'], sides=4)

    # ------------------------------------------------ vine tendrils (two bones each), violet with a thorned bud
    for key, s, n in vine_names():
        A, B, Cp = vine_pts(key, s)
        for seg, (p0, p1, r0, r1) in enumerate(((A, B, 0.18, 0.13), (B, Cp, 0.13, 0.08))):
            d = p1 - p0
            ln = d.length
            rot = d.normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
            with b.at(T(p0) @ rot, bone='%s%d' % (n, seg + 1)):
                b.loft([(0, 0, -0.18 if seg == 0 else -0.05, r0, r0), (0.06, 0.0, ln * 0.5, (r0 + r1) / 2 * 1.1, (r0 + r1) / 2),
                        (0, 0, ln + (0.06 if seg == 0 else 0.0), r1, r1)], C['violet'], sides=6,
                       band=lambda i, k: C['violet_lt'] if k % 3 == 0 else (C['plum'] if k % 3 == 1 else C['violet']))
                if seg == 1:
                    b.ball((0, 0, 0), 0.16, C['violet_dk'], sides=6, rings=3)
                    # a closed coral bud with a hooked barb at the tip
                    b.ball((0, 0, ln + 0.10), 0.17, C['coral'], sides=6, rings=3, squash=(1, 1, 1.5),
                           band=lambda i, k: C['petal_dk'] if i == 0 else (C['petal'] if k % 2 else None))
                    cone(b, (0, 0, ln + 0.30), (0.5, 0, 1), 0.06, 0.30, C['horn'], sides=4)
                for z, a in ((ln * 0.35, 0.0), (ln * 0.7, 2.4)):
                    rr = r0 + (r1 - r0) * z / ln
                    dirn = Vector((math.cos(a), math.sin(a), 0.6))
                    cone(b, Vector((math.cos(a) * rr * 0.6, math.sin(a) * rr * 0.6, z)), dirn, 0.05, rr + 0.12,
                         C['horn'], sides=4)

    # ------------------------------------------------ six arching root-legs
    for p, s, n in leg_names():
        hip, knee, ank, Ft, Fs = REST[n]
        Mt = T(hip) @ Ft @ CANON.inverted()
        off = bow(Mt, L1, Vector((0, 0, 1)), 0.10)
        with b.at(Mt, bone='thigh.' + n):
            rings = [(-L1 - 0.10, 0.25, 0.24), (-L1 * 0.7, 0.29, 0.28), (-L1 * 0.35, 0.33, 0.31), (0.0, 0.37, 0.35),
                     (0.35, 0.30, 0.30)]
            b.loft([(off(z).x, off(z).y, z, rx, ry) for z, rx, ry in rings], C['root'], sides=6,
                   band=lambda i, k: C['bark'] if (i == 0 and k % 2) else (C['root_lt'] if k % 2 else C['root']))
        Ms = T(knee) @ Fs @ CANON.inverted()
        off = bow(Ms, L2, Vector((s, 0, 0.6)), 0.22)
        with b.at(Ms, bone='shin.' + n):
            rings = [(-L2 - 0.06, 0.18, 0.17), (-L2 * 0.82, 0.19, 0.18), (-L2 * 0.55, 0.22, 0.21), (-L2 * 0.25, 0.25, 0.24),
                     (0.08, 0.27, 0.26)]
            b.loft([(off(z).x, off(z).y, z, rx, ry) for z, rx, ry in rings], C['root'], sides=6,
                   band=lambda i, k: C['root_dk'] if i == 0 else (C['root_lt'] if k % 2 else C['root']))
            for sy, z in ((1, -L2 * 0.62), (-1, -L2 * 0.40)):                   # rootlets
                o = off(z)
                cone(b, (o.x, o.y + sy * 0.12, z), (0, sy, -0.8), 0.09, 0.50, C['root_dk'], sides=5)
        with b.at(T(knee), bone='shin.' + n):
            b.ball((0, 0, 0), 0.33, C['root_dk'], sides=7, rings=4, squash=(1, 1, 0.9),
                   band=lambda i, k: C['bark'] if i in (0, 3) else None)
            cone(b, (0, 0, 0.15), (s * 0.35, -0.2, 1), 0.13, 0.60, C['horn'], sides=5)              # knee thorn
        with b.at(T(ank), bone='foot.' + n):
            g = -ANKLE_Z
            b.loft([(0, 0, g + 0.01, 0.34, 0.34), (0, 0, g + 0.18, 0.26, 0.26), (0, 0, 0.12, 0.19, 0.19)], C['root_dk'],
                   sides=7, band=lambda i, k: C['bark'] if i == 0 else None)
            for a in (-1.35, -0.55, 0.25, 1.05, 2.6):                       # gripping root-toes
                d = Vector((s * math.cos(a), -math.sin(a), 0))
                tn = Vector((-d.y, d.x, 0))
                ln = 0.70 if a < 2 else 0.48
                pts = [d * 0.12 + tn * sx * 0.14 + Vector((0, 0, z)) for sx in (-1, 1) for z in (g, g + 0.26)]
                pts += [d * ln * 0.55 + tn * sx * 0.10 + Vector((0, 0, z)) for sx in (-1, 1) for z in (g, g + 0.15)]
                pts += [d * ln + Vector((0, 0, g + 0.01))]
                b.hull(pts, lambda f: C['root'] if f.normal.z > 0.3 else C['root_dk'])

    mesh = b.finish(collection, ao=0.65, fade=0.24)

    # glow budget
    me = mesh.data
    area = {}
    for poly in me.polygons:
        nm = me.materials[poly.material_index].name
        area[nm] = area.get(nm, 0) + poly.area
    tot = sum(area.values())
    print('GLOW: %s of %.1f m2 -> %.1f%%' % ({k: round(v, 2) for k, v in area.items()}, tot,
          100 * sum(v for k, v in area.items() if k.startswith('glow')) / tot))

    bones = [
        ('root', (0, 0, 0), (0, 0.6, 0), None),
        ('body', BODY_P, BODY_P + Vector((0, -0.6, 0)), 'root'),
        ('chest', BODY_P + Vector((0, -0.6, 0)), (0, -1.7, 2.25), 'body'),
        ('rear', BODY_P, (0, 1.85, 2.42), 'body'),
        ('stem', STEM_P, FLOWER_P, 'body'),
        ('flower', FLOWER_P, FLOWER_M @ Vector((0, 0, 1.0)), 'stem'),
    ]
    for j, (ang, inner) in enumerate(PETALS):
        M, hinge, _ = petal_frame(ang, inner)
        bones.append(('petal%d' % (j + 1), FLOWER_M @ hinge, FLOWER_M @ M @ Vector((0, 0, PET[inner]['L'])), 'flower'))
    for key, s, n in vine_names():
        A, B, Cp = vine_pts(key, s)
        bones += [(n + '1', A, B, VINES[key][1]), (n + '2', B, Cp, n + '1')]
    for i, s, n in pod_names():
        y, ang, sz = PODS[i]
        P, N = surface(y, ang, s)
        bones.append((n, P, P + N * 0.4, body_bone(y)))
    for p, s, n in leg_names():
        hip, knee, ank, _, _ = REST[n]
        bones += [('thigh.' + n, hip, knee, PARENT[p]), ('shin.' + n, knee, ank, 'thigh.' + n),
                  ('foot.' + n, ank, ank + Vector((0, -TOE, -ANKLE_Z + 0.02)), 'shin.' + n)]
    arm = kit.make_armature('BloomRig', bones, collection)
    kit.skin(mesh, arm)
    return arm, mesh


# =============================================================== animation

FPS = 24
WALK = dict(frames=48, stride=1.20, duty=0.75, drop=0.06, lift=0.40)
WALK['speed'] = WALK['stride'] / (WALK['duty'] * WALK['frames'] / FPS)
PHASE = {'L3': 0.0, 'L2': 1 / 3, 'L1': 2 / 3, 'R3': 0.5, 'R2': 5 / 6, 'R1': 1 / 6}
CLIPS = dict(Idle=96, Walk=WALK['frames'], Bloom=43, Whip=29, Summon=36, Roar=38, Death=48)
STRIKE = dict(Bloom=25, Whip=17, Summon=24)           # frame (from 0) when the effect lands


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


def foot_state(phase, w=WALK):
    """Forward offset of the ankle from its stance spot, height, and whether it is planted."""
    S, duty = w['stride'], w['duty']
    phase %= 1.0
    if phase < duty:
        u = phase / duty
        return S / 2 * (1 - 2 * u), ANKLE_Z, True
    v = (phase - duty) / (1 - duty)
    e = kit.smooth(v)
    return -S / 2 + S * e, ANKLE_Z + w['lift'] * math.sin(math.pi * v) ** 1.2, False


def legs(rig, pose, targets, label=''):
    """targets: name -> (ankle, foot rotation or None, knee lift or None). The knee lift may also be
    a Vector, added to the usual knee direction."""
    world = rig.fk(pose)
    for p, s, n in leg_names():
        ankle, Wf, up = targets[n]
        _, _, _, Ft0, Fs0 = REST[n]
        hip = world['thigh.' + n].translation
        if isinstance(up, Vector):
            pole = pole_for(hip, ankle, s) + up
        else:
            pole = pole_for(hip, ankle, s, UP if up is None else up)
        _, _, Ft, Fs, ok = solve_leg(hip, ankle, pole)
        Wt, Ws = Ft @ Ft0.inverted(), Fs @ Fs0.inverted()
        Wf = Wf if Wf is not None else Matrix.Identity(4)
        pose['thigh.' + n] = (rig.delta(world, PARENT[p]).inverted() @ Wt, None)
        pose['shin.' + n] = (Wt.inverted() @ Ws, None)
        pose['foot.' + n] = (Ws.inverted() @ Wf, None)
        if not ok:
            print('  leg %s overstretched in %s' % (n, label))
    return pose


def planted():
    return {n: (stance_target(p, s), None, None) for p, s, n in leg_names()}


def petals(pose, c, jitter=0.0, t=0.0, inner_c=None):
    """c: -1 closed tight, 0 half open (rest), 1 wide open. inner_c, if given, is the inner whorl's."""
    for j, (ang, inner) in enumerate(PETALS):
        P = PET[inner]
        cj = inner_c if (inner and inner_c is not None) else c
        # petals over the body's back open less, so they never fold down onto it
        d = cj * P['open'] * (1 - 0.65 * max(0.0, math.sin(ang))) if cj >= 0 else -cj * P['close']
        d += jitter * math.sin(37 * t + 1.7 * j)
        axis = F3 @ Vector((-math.sin(ang), math.cos(ang), 0))
        pose['petal%d' % (j + 1)] = (Matrix.Rotation(d, 4, axis), None)


def vines(pose, front=(0, 0, 0, 0), back=(0, 0, 0, 0)):
    """Per group: (yaw 1, lift 1, yaw 2, lift 2); positive lift raises the tendril, positive yaw swings it outward."""
    for key, s, n in vine_names():
        y1, l1, y2, l2 = front if key == 'FL' else back
        lift_sign = 1 if key == 'FL' else -1        # front tendrils point forward, rear ones back
        pose[n + '1'] = (Rz(s * y1 * lift_sign) @ Rx(-l1 * lift_sign), None)
        pose[n + '2'] = (Rz(s * y2 * lift_sign) @ Rx(-l2 * lift_sign), None)


TRAIL_LAG = {1: 0.0, -1: 0.55}                # the right trailing tendril runs a little behind the left


def trail(pose, s, y1, l1, y2, l2):
    """Pose one trailing (rear) tendril. Yaw in world terms (+ swings it towards +X, the same way
    on both sides), lift raises it; segment 2 is relative to segment 1."""
    n = 'vine.B%s' % ('L' if s > 0 else 'R')
    pose[n + '1'] = (Rz(-y1) @ Rx(l1), None)
    pose[n + '2'] = (Rz(-y2) @ Rx(l2), None)


def sway(pose, a, lag, side=1.0, bob=1.0, lift=0.0):
    """Looping secondary sway of the trailing tendrils: they swing after the body's side-to-side
    motion (a, one swing per cycle) and its bob (two per cycle), the tip later than the base."""
    for s in (1, -1):
        ph = a - lag - TRAIL_LAG[s]
        trail(pose, s, side * 0.11 * math.sin(ph), lift + bob * 0.05 * math.sin(2 * ph - 0.5),
              side * 0.19 * math.sin(ph - 0.8), bob * 0.08 * math.sin(2 * ph - 1.4))


def follow(drive, T_, w, zeta=0.32, dt=1 / 240):
    """Follow-through of a two-segment tendril whose base is turned by the angle drive(t):
    returns each segment's angle relative to its parent. The tendril swings late, overshoots
    and settles, the tip later and further than the base."""
    x1 = v1 = x2 = v2 = 0.0
    h = 1e-3
    w2 = w * 1.35
    for i in range(int(round(T_ / dt))):
        t = i * dt
        acc = (drive(t + h) - 2 * drive(t) + drive(t - h)) / (h * h)
        a1 = -w * w * x1 - 2 * zeta * w * v1 - acc
        a2 = -w2 * w2 * x2 - 2 * zeta * w2 * v2 - 0.8 * (acc + a1)
        v1 += a1 * dt
        x1 += v1 * dt
        v2 += a2 * dt
        x2 += v2 * dt
    return x1, x2


def aim(rig, pose, bone, parent, direction):
    """Point a bone along a world direction."""
    world = rig.fk(pose)
    Pd = rig.delta(world, parent)
    cur = (Pd.to_3x3() @ (rig.rest[bone].to_3x3() @ Vector((0, 1, 0)))).normalized()
    q = cur.rotation_difference(direction.normalized()).to_matrix().to_4x4()
    pose[bone] = ((Pd.inverted() @ q @ Pd), None)


# ---------------------------------------------------------------- clips

def idle_pose(rig, t):
    a = 2 * math.pi * t
    pose = {
        'body': (Rx(0.012 * math.sin(2 * a)) @ Ry(0.015 * math.sin(a)), Vector((0, 0, 0.05 * math.sin(2 * a)))),
        'chest': (Rx(-0.02 * math.sin(2 * a + 0.4)), None),
        'rear': (Rx(0.015 * math.sin(2 * a + 0.4)), None),
        'stem': (Rz(0.07 * math.sin(a - 0.4)) @ Rx(0.04 * math.sin(2 * a - 0.8)), None),
        'flower': (Rz(0.05 * math.sin(a - 1.0)) @ Rx(0.03 * math.sin(2 * a - 1.4)), None),
    }
    petals(pose, 0.07 * math.sin(2 * a - 1.0))
    vines(pose, (0.12 * math.sin(a), 0.08 * math.sin(2 * a), 0.18 * math.sin(a - 0.8), 0.10 * math.sin(2 * a - 0.9)))
    sway(pose, a, 0.9)
    return legs(rig, pose, planted(), 'Idle'), 1 + 0.08 * math.sin(2 * a)


def walk_pose(rig, t):
    w = WALK
    a = 2 * math.pi * t
    pose = {
        'body': (Ry(0.035 * math.sin(a)) @ Rz(0.035 * math.sin(a + 0.5)) @ Rx(0.015 * math.sin(2 * a + 0.3)),
                 Vector((0.05 * math.sin(a), 0, -w['drop'] + 0.035 * math.cos(2 * a + 0.6)))),
        'chest': (Rz(0.03 * math.sin(a + 0.9)), None),
        'rear': (Rz(-0.03 * math.sin(a + 0.9)), None),
        'stem': (Rz(-0.06 * math.sin(a - 0.3)) @ Rx(0.05 * math.sin(2 * a - 0.9)), None),
        'flower': (Rz(-0.05 * math.sin(a - 1.0)) @ Rx(0.04 * math.sin(2 * a - 1.6)), None),
    }
    petals(pose, 0.05 * math.sin(2 * a - 1.8))
    vines(pose, (-0.14 * math.sin(a - 0.6), 0.10 + 0.06 * math.sin(2 * a - 0.8), -0.2 * math.sin(a - 1.2), 0.08 * math.sin(2 * a - 1.4)))
    sway(pose, a, 1.2, side=1.35, bob=1.3, lift=-0.03)
    targets = {}
    for p, s, n in leg_names():
        f, z, _ = foot_state(t + PHASE[n], w)
        tg = stance_target(p, s)
        tg.y -= f
        tg.z = z
        targets[n] = (tg, None, None)
    return legs(rig, pose, targets, 'Walk'), 1 + 0.05 * math.sin(2 * a)


def bloom_pose(rig, t):
    """Petals clamp shut, the body sinks and trembles, then the flower bursts wide open."""
    T_ = t * CLIPS['Bloom'] / FPS
    ts = STRIKE['Bloom'] / FPS
    c = curve(T_, [(0, 0), (0.45, -1.0), (ts - 0.16, -1.04), (ts, 1.0), (ts + 0.12, 1.12), (ts + 0.36, 1.0), (1.79, 0)])
    shake = (math.sin(60 * T_) * 0.5 + math.sin(41 * T_)) * kit.smooth((T_ - 0.3) / 0.3) * (1 - kit.smooth((T_ - ts + 0.2) / 0.15))
    z = curve(T_, [(0, 0), (0.6, -0.30), (ts - 0.16, -0.34), (ts + 0.04, 0.12), (ts + 0.4, 0.02), (1.79, 0)]) + 0.012 * shake
    stem = curve(T_, [(0, 0), (0.6, 0.16), (ts - 0.16, 0.18), (ts, -0.17), (ts + 0.4, -0.09), (1.79, 0)])
    pose = {
        'body': (Rx(0.03 * shake * 0.3), Vector((0.008 * shake, 0, z))),
        'stem': (Rx(stem) @ Rz(0.015 * shake), None),
        'flower': (Rx(stem * 0.6), None),
    }
    petals(pose, c, jitter=0.03 * abs(shake), t=T_)
    curl = curve(T_, [(0, 0), (0.6, 0.35), (ts - 0.16, 0.38), (ts + 0.04, -0.20), (ts + 0.4, -0.1), (1.79, 0)])
    vines(pose, (0.0, curl, 0.0, curl * 1.2), (0.0, curl * 0.5, 0.0, curl * 0.7))
    pod = 1 + curve(T_, [(0, 0), (ts - 0.16, 0.08), (ts, 0.42), (ts + 0.4, 0.05), (1.79, 0)])
    return legs(rig, pose, planted(), 'Bloom'), pod


def whip_yaw(T_):
    ts = STRIKE['Whip'] / FPS
    return curve(T_, [(0, 0), (0.50, 0.45), (ts, 0.0), (0.92, -0.50), (1.21, 0)])


def whip_pose(rig, t):
    """The body twists back, then sweeps the front legs and tendrils across the ground."""
    T_ = t * CLIPS['Whip'] / FPS
    ts = STRIKE['Whip'] / FPS
    yaw = whip_yaw(T_)
    roll = curve(T_, [(0, 0), (0.50, 0.06), (ts, -0.02), (0.92, -0.07), (1.21, 0)])
    z = curve(T_, [(0, 0), (0.50, 0.12), (ts, -0.12), (0.92, -0.05), (1.21, 0)])
    pose = {
        'body': (Rz(yaw) @ Ry(roll), Vector((0, 0, z))),
        'chest': (Rx(curve(T_, [(0, 0), (0.5, -0.06), (ts, 0.06), (1.21, 0)])), None),
        'stem': (Rz(-yaw * 0.35) @ Rx(curve(T_, [(0, 0), (0.5, -0.08), (ts, 0.1), (1.21, 0)])), None),
        'flower': (Rz(-yaw * 0.25), None),
    }
    petals(pose, curve(T_, [(0, 0), (0.5, -0.35), (ts, 0.35), (1.21, 0)]))
    lag1 = whip_yaw(T_ - 0.07) - yaw
    lag2 = whip_yaw(T_ - 0.14) - whip_yaw(T_ - 0.07)
    lift = curve(T_, [(0, 0), (0.5, 0.45), (ts, -0.10), (0.92, 0.05), (1.21, 0)])
    for key, s, n in vine_names():
        if key == 'FL':
            pose[n + '1'] = (Rz(lag1 * 1.6) @ Rx(-lift), None)
            pose[n + '2'] = (Rz(lag2 * 2.0) @ Rx(-lift * 0.6), None)
    # the trailing tendrils are flung by the body's turn: late, overshooting, settling by the end
    fade = 1 - kit.smooth((T_ - 0.98) / 0.23)
    for s in (1, -1):
        x1, x2 = follow(whip_yaw, T_, 7.2 if s > 0 else 8.4)
        trail(pose, s, -0.8 * x1 * fade, 0.55 * abs(x1) * fade, -0.8 * x2 * fade, 0.30 * abs(x2) * fade)   # rises as it swings wide
    targets = planted()
    up = curve(T_, [(0, 0), (0.30, 0.65), (0.50, 0.75), (ts, 0.10), (0.92, 0.18), (1.21, 0)])
    reach = curve(T_, [(0, 0), (0.5, -0.1), (ts, 0.45), (0.92, 0.2), (1.21, 0)])
    for p, s, n in leg_names():
        if p != 1:
            continue
        tg = Rz(yaw * 1.3) @ stance_target(p, s)
        tg.y -= reach
        tg.z += up
        targets[n] = (tg, Rz(yaw * 1.3), None)
    pod = 1 + 0.12 * kit.smooth(T_ / 0.5) * (1 - kit.smooth((T_ - ts) / 0.4))
    return legs(rig, pose, targets, 'Whip'), pod


def summon_pose(rig, t):
    """Crouch low, the spore pods pulse harder and harder, then the flower lifts and calls."""
    T_ = t * CLIPS['Summon'] / FPS
    ts = STRIKE['Summon'] / FPS
    z = curve(T_, [(0, 0), (0.50, -0.55), (ts - 0.1, -0.60), (ts + 0.15, -0.25), (1.5, 0)])
    pose = {
        'body': (Rx(curve(T_, [(0, 0), (0.5, 0.06), (ts, -0.08), (1.5, 0)])), Vector((0, 0, z))),
        'stem': (Rx(curve(T_, [(0, 0), (0.5, 0.20), (ts, -0.20), (ts + 0.2, -0.16), (1.5, 0)])), None),
        'flower': (Rz(0.04 * math.sin(28 * T_) * kit.smooth((T_ - 0.6) / 0.2) * (1 - kit.smooth((T_ - 1.2) / 0.2))), None),
    }
    petals(pose, curve(T_, [(0, 0), (0.5, -0.4), (ts, 0.6), (ts + 0.25, 0.55), (1.5, 0)]))
    curl = curve(T_, [(0, 0), (0.5, 0.45), (ts, 0.75), (ts + 0.2, 0.6), (1.5, 0)])
    vines(pose, (0.15 * curl, curl, 0.1 * curl, curl * 0.8), (0.1 * curl, curl * 0.6, 0.0, curl * 0.6))
    pulse = 0.0
    for tc, amp in ((0.42, 0.18), (0.72, 0.28), (ts, 0.48)):
        pulse += amp * math.exp(-((T_ - tc) / 0.09) ** 2)
    return legs(rig, pose, planted(), 'Summon'), 1 + pulse


ROAR = dict(pitch=0.58, lift=0.50, back=0.42, paw=0.32)   # body rear (rad, m, m), paw stroke period (s)


def roar_rear(T_):
    return curve(T_, [(0, 0), (0.42, 1.0), (1.12, 1.0), (CLIPS['Roar'] / FPS, 0)])


def roar_pose(rig, t):
    """Rear up high on the back legs with the front root-legs raised and clawing the air; the flower
    is thrown back, then flung fully open towards the front and shaken; then settle to the stance."""
    T_ = t * CLIPS['Roar'] / FPS
    end = CLIPS['Roar'] / FPS
    rear = roar_rear(T_)
    on = kit.smooth((T_ - 0.40) / 0.12) * (1 - kit.smooth((T_ - 1.02) / 0.14))
    shake = (math.sin(36 * T_) + 0.45 * math.sin(23 * T_ + 1.0)) * on
    throw = curve(T_, [(0, 0), (0.28, -0.32), (0.52, 0.24), (1.10, 0.18), (end, 0)])   # back, then flung forward
    pose = {
        'body': (Rx(-ROAR['pitch'] * rear), Vector((0, ROAR['back'] * rear, ROAR['lift'] * rear))),
        'chest': (Rx(-0.10 * rear), None),
        'stem': (Rx(throw) @ Rz(0.05 * shake), None),
        'flower': (Rx(0.45 * throw) @ Rz(0.09 * shake) @ Ry(0.05 * math.sin(29 * T_) * on), None),
    }
    # the whole flower is flung open; the inner whorl a little less, clear of the raised knees
    petals(pose, curve(T_, [(0, 0), (0.24, -0.45), (0.50, 1.15), (1.10, 1.05), (end, 0)]), jitter=0.07 * abs(shake), t=T_,
           inner_c=curve(T_, [(0, 0), (0.24, -0.45), (0.50, 0.75), (1.10, 0.68), (end, 0)]))
    vines(pose, (0.30 * rear, 0.30 * rear + 0.10 * shake, 0.2 * rear, 0.4 * rear))
    # trailing tendrils: lifted clear of the ground as the body tips back, lagging its rise and fall
    fade = 1 - kit.smooth((T_ - (end - 0.30)) / 0.30)
    for s in (1, -1):
        x1, x2 = follow(lambda u: -ROAR['pitch'] * roar_rear(u), T_, 7.0 if s > 0 else 8.0)
        trail(pose, s, 0.07 * shake, 0.62 * rear + x1 * fade, 0.06 * shake, 0.40 * rear + x2 * fade)
    targets = planted()
    lift = curve(T_, [(0, 0), (0.10, 0), (0.42, 1.0), (1.12, 1.0), (1.42, 0), (end, 0)])
    for p, s, n in leg_names():
        if p != 1:
            continue
        # each raised foot rakes the air: forward and up, then down and back, the two out of step
        ph = 2 * math.pi * (T_ - 0.42) / ROAR['paw'] + (0 if s > 0 else math.pi)
        rake, dip = math.sin(ph) * on, math.cos(ph) * on
        tg = stance_target(p, s) + Vector((s * 0.55, -0.65, 3.15)) * lift + Vector((0, -0.40 * rake, 0.45 * dip))
        claw = 0.55 * lift + 0.50 * on * (0.5 - 0.5 * math.cos(ph + 0.6))       # toes curl down on the stroke
        targets[n] = (tg, Rx(claw), Vector((s * 1.5, 0, -0.5)) * lift)    # raised knees swing out, clear of the petals
    pod = 1 + 0.30 * rear + 0.05 * abs(shake)
    return legs(rig, pose, targets, 'Roar'), pod


DEATH = dict(drop=-1.08, roll=0.08)


def death_z(T_):
    return curve(T_, [(0, 0), (0.25, 0.08), (0.85, DEATH['drop'] + 0.02), (1.05, DEATH['drop'] + 0.12),
                      (1.35, DEATH['drop']), (2.0, DEATH['drop'])])


def death_pose(rig, t):
    """The root-legs give way and splay, the body thuds onto the ground, the flower wilts forward."""
    T_ = t * CLIPS['Death'] / FPS
    z = death_z(T_)
    r = kit.smooth((T_ - 0.3) / 0.9)
    droop = kit.smooth((T_ - 0.7) / 1.0)
    pose = {
        'body': (Ry(DEATH['roll'] * r) @ Rx(0.05 * r), Vector((0, 0, z))),
        'chest': (Rx(0.05 * r), None),
        'stem': (Rx(-0.15 * math.sin(math.pi * min(1, T_ / 0.8)) + 0.75 * droop), None),
        'flower': (Rx(0.30 * droop), None),
    }
    petals(pose, curve(T_, [(0, 0), (0.3, -0.4), (1.0, 0.6), (2.0, 1.15)]))
    pod_s = 1 - 0.18 * kit.smooth((T_ - 0.6) / 1.0)
    b = kit.smooth(T_ / 0.9)
    targets = {}
    for p, s, n in leg_names():
        tg = stance_target(p, s)
        tg.x += s * 1.25 * b
        tg.y += BIAS[p] * 0.35 * b
        targets[n] = (tg, None, UP - 0.7 * b)
    pose = legs(rig, pose, targets, 'Death')
    # a petal wilting onto the ground comes to rest on it instead of sinking in
    world = rig.fk(pose)
    for j, (ang, inner) in enumerate(PETALS):
        name = 'petal%d' % (j + 1)
        D0 = pose[name][0]
        axis = F3 @ Vector((-math.sin(ang), math.cos(ang), 0))

        Fm = world['flower'] @ rig.rest['flower'].inverted()
        hinge = rig.rest[name].translation

        def lowest(extra, D0=D0, axis=axis, Fm=Fm, hinge=hinge, j=j):
            D = (Matrix.Rotation(-extra, 4, axis) @ D0).to_3x3()
            return min((Fm @ (hinge + D @ (q - hinge))).z for q in PETAL_PTS[j])
        if lowest(0.0) < 0.06:
            lo, hi = 0.0, 2.0
            for _ in range(18):
                mid = (lo + hi) / 2
                lo, hi = (lo, mid) if lowest(mid) >= 0.06 else (mid, hi)
            pose[name] = (Matrix.Rotation(-hi, 4, axis) @ D0, None)
    # tendrils fall to the ground: aim them along it. The trailing pair lag the body's drop, are
    # flung up as it falls, slap down when it lands, bounce once and settle.
    fall = kit.smooth((T_ - 0.4) / 1.0)
    fade = 1 - kit.smooth((T_ - 1.55) / 0.40)
    up = Vector((0, 0, 1))
    for key, s, n in vine_names():
        A, B, Cp = vine_pts(key, s)
        par = VINES[key][1]
        d1r, d2r = (B - A).normalized(), (Cp - B).normalized()
        flat1 = Vector((d1r.x * 1.6, d1r.y, -0.12)).normalized()
        flat2 = Vector((d2r.x * 1.4, d2r.y, -0.02)).normalized()
        d1, d2 = d1r.lerp(flat1, fall), d2r.lerp(flat2, fall)
        if key == 'BL':
            x1, x2 = follow(lambda u: death_z(u) / 1.3, T_, 7.0 if s > 0 else 8.0, zeta=0.28)
            x1, x12 = max(0.0, x1) * fade, max(0.0, x1 + x2) * fade       # lifted, never pressed into the ground
            d1 = Matrix.Rotation(x1, 3, d1.cross(up).normalized()) @ d1
            d2 = Matrix.Rotation(x12, 3, d2.cross(up).normalized()) @ d2
        aim(rig, pose, n + '1', par, d1)
        aim(rig, pose, n + '2', n + '1', d2)
    return pose, pod_s


def animate(arm):
    rig = kit.Rig(arm)
    arm.animation_data_create()
    actions = {}
    fns = dict(Idle=idle_pose, Walk=walk_pose, Bloom=bloom_pose, Whip=whip_pose, Summon=summon_pose,
               Roar=roar_pose, Death=death_pose)
    for name in ('Idle', 'Bloom', 'Whip', 'Summon', 'Roar', 'Death', 'Walk'):
        n = CLIPS[name]
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        arm.animation_data.action = act
        rig._lastq = {}
        for fr in range(n + 1):
            pose, pod = fns[name](rig, fr / n)
            rig.key(pose, fr + 1)
            for _, _, pn in pod_names():
                pb = arm.pose.bones[pn]
                pb.scale = (pod, pod, pod)
                pb.keyframe_insert('scale', frame=fr + 1)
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
            for off in (Vector((0, -TOE, -ANKLE_Z)), Vector((s * 0.5, 0, -ANKLE_Z)), Vector((0, 0.3, -ANKLE_Z))):
                pt = M @ (Vector((x, y, ANKLE_Z)) + off)
                worst_sink = max(worst_sink, -pt.z)
                f, _, contact = foot_state(fr / n + PHASE[name])
                if contact:
                    exp = Vector((x, y - f, ANKLE_Z)) + off
                    worst_slide = max(worst_slide, (pt - exp).length)
    return worst_slide * 100, worst_sink * 100


POSE_SHOTS = [('Bloom', STRIKE['Bloom'] / CLIPS['Bloom']), ('Whip', STRIKE['Whip'] / CLIPS['Whip']),
              ('Summon', 0.4), ('Roar', 0.6), ('Death', 1.0)]
