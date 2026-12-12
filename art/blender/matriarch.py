# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Ridgeback Matriarch: apex charger of the ember planet. A colossal front-heavy six-legged
body under layered maroon armour, a low wide ram-plate head with two forward tusks, a ridge
of tall jagged spine-plates with the cyan signal shard wedged between the shoulders, pillar
legs on three-toed feet and a segmented tail ending in a spiked club.
Rig, Idle, Walk, Run, Charge, Slam, Roar and Death."""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import kit
from kit import Rx, Ry, Rz, T

PAIRS = {1: -1.60, 2: -0.20, 3: 1.20}         # leg pair -> hip Y (1 = front)
HIP_X = {1: 0.82, 2: 0.86, 3: 0.76}
HIP_Z = {1: 2.05, 2: 1.92, 3: 1.74}
FOOT_X = {1: 1.22, 2: 1.32, 3: 1.18}
BIAS = {1: -0.10, 2: 0.0, 3: 0.15}            # foot Y relative to its hip
POLE = {1: (0.45, 1.0, 0.0), 2: (1.0, 0.15, 0.2), 3: (0.45, -1.0, 0.0)}   # knee direction (x is outward)
ANKLE_Z = 0.32
L1, L2 = 0.98, 0.98
TOE, HEEL = 0.50, 0.40
PARENT = {1: 'chest', 2: 'spine', 3: 'hips'}
REVIEW = dict(size=9.4, target_z=2.0)

HIDE, HIDE_LT, HIDE_DK, BELLY = '#D88E55', '#E6A86E', '#A8603E', '#E9C497'
MAROON, MAROON_LT, PLUM, PLUM_DK = '#6E2838', '#8A3646', '#4C2A46', '#36223A'
BONE, BONE_DK = '#EAD6AE', '#CDB79E'
HOOF, MOUTH = '#3A2634', '#3A1E2E'
AMBER, CYAN = '#FFB53A', '#3BF3FA'

BODY = [  # Y, centre Z, half width, half height
    (-2.35, 2.36, 0.80, 0.78), (-1.70, 2.72, 1.30, 1.28), (-0.90, 2.68, 1.34, 1.20), (-0.10, 2.38, 1.18, 1.00),
    (0.70, 2.10, 1.02, 0.84), (1.40, 1.93, 0.88, 0.72), (2.05, 1.90, 0.60, 0.53)]
NECK_P = Vector((0, -2.00, 2.25))
HEAD_P = Vector((0, -2.75, 1.95))
JAW_P = Vector((0, -2.75, 1.18))
TAIL = [(1.90, 1.92, 0.56), (2.45, 1.82, 0.45), (2.95, 1.70, 0.37), (3.40, 1.58, 0.30), (3.74, 1.50, 0.27)]
CLUB = Vector((0, 3.94, 1.46))
SPINE_M = Rx(-math.pi / 2)                    # loft axis -> +Y; side 5 is the top, side 1 the belly
SPINE_H = Vector((0, 0.40, 2.30))             # head of the spine bone: what the body turns about

# ram plate slope, in (Y, Z): top-back to front-bottom
RAM0, RAM1 = Vector((-2.42, 2.58)), Vector((-3.98, 0.98))
RAM_D = (RAM1 - RAM0).normalized()
RAM_N = Vector((RAM_D.y, -RAM_D.x))           # outward: up and forward
if RAM_N.y > 0:
    RAM_N = -RAM_N


def along_y(rings):
    return [(0, -z, y, rx, rz) for (y, z, rx, rz) in rings]


def ring_at(rings, y):
    for (y0, z0, w0, h0), (y1, z1, w1, h1) in zip(rings, rings[1:]):
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0)
            return z0 + (z1 - z0) * t, w0 + (w1 - w0) * t, h0 + (h1 - h0) * t
    r = rings[0] if y < rings[0][0] else rings[-1]
    return r[1], r[2], r[3]


def surf(y, ang, out=0.0):
    """Point on the body surface at Y, angle from the top (radians, + to the left), pushed out by out."""
    zc, hw, hh = ring_at(BODY, y)
    return Vector(((hw + out) * math.sin(ang), y, zc + (hh + out) * math.cos(ang)))


def body_band(i, k):
    if k == 5:
        return PLUM
    if k in (4, 6):
        return MAROON if i % 2 else PLUM
    if k == 1:
        return BELLY
    if k in (0, 2):
        return HIDE_LT
    return HIDE


def body_weights(co):
    y = co.y
    if y <= PAIRS[1]:
        return {'chest': 1}
    if y >= PAIRS[3]:
        return {'hips': 1}
    if y < SPINE_H.y - 0.4:
        t = min(1.0, (y - (SPINE_H.y - 0.4)) / (PAIRS[1] - (SPINE_H.y - 0.4)))
        return {'chest': t, 'spine': 1 - t}
    t = max(0.0, (y - (SPINE_H.y - 0.4)) / (PAIRS[3] - (SPINE_H.y - 0.4)))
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


def pole_of(p, s):
    x, y, z = POLE[p]
    return Vector((s * x, y, z))


def rest_leg(p, s):
    hip = Vector((s * HIP_X[p], PAIRS[p], HIP_Z[p]))
    ankle = Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p], ANKLE_Z))
    pole = pole_of(p, s)
    knee, ank, Ft, Fs, _ = solve_leg(hip, ankle, pole)
    return hip, knee, ank, Ft, Fs, pole


REST = {n: rest_leg(p, s) for p, s, n in leg_names()}

# one continuous column per leg, hip to ankle: distance down the leg (thigh, then shin), radius across the
# knee's bend, radius along the knee axis. The knee is a ring cut on the slant and skinned half to each bone.
LEG_RINGS = [(-0.35, 0.46, 0.48), (0.08, 0.49, 0.50), (0.46, 0.47, 0.48), (L1 - 0.26, 0.43, 0.44), (L1, 0.42, 0.43),
             (L1 + 0.26, 0.40, 0.41), (L1 + 0.60, 0.37, 0.38), (L1 + L2 - 0.12, 0.34, 0.35), (L1 + L2 + 0.04, 0.30, 0.31)]
LEG_BAND = (HIDE, HIDE, HIDE, HIDE_DK, HIDE_DK, HIDE_DK, PLUM, PLUM)
KNEE_SPAN = 0.40                                  # the bend is shared out over this far above and below the knee


def leg_rings(n):
    """The column's rings in the rest pose: (centre, axis, across, knee axis, r across, r knee axis, shin weight)."""
    hip, knee, ank, Ft, _, _ = REST[n]
    hinge = Ft.col[1].xyz.normalized()            # the knee's hinge axis, shared by thigh and shin
    dt, ds = (knee - hip).normalized(), (ank - knee).normalized()
    out = []
    for d, r0, r1 in LEG_RINGS:
        if abs(d - L1) < 1e-6:                    # cut on the bisector, widened so the slant cut keeps the thickness
            ax, c, r0 = (dt + ds).normalized(), knee, r0 / math.cos(dt.angle(ds) / 2)
        elif d < L1:
            ax, c = dt, hip + dt * d
        else:
            ax, c = ds, knee + ds * (d - L1)
        w = max(0.0, min(1.0, (d - L1 + KNEE_SPAN) / (2 * KNEE_SPAN)))
        out.append((c, ax, ax.cross(hinge).normalized(), hinge, r0, r1, w))
    return out


def tube(b, rings, color, sides=7, band=None, **kw):
    """Loft through rings that each carry their own frame: (centre, across, side, r across, r side)."""
    tb = bmesh.new()
    ph = math.pi / sides
    vr = [[tb.verts.new(c + u * (ru * math.cos(ph + 2 * math.pi * k / sides)) + v * (rv * math.sin(ph + 2 * math.pi * k / sides)))
           for k in range(sides)] for c, u, v, ru, rv in rings]
    fc = {}
    for i in range(len(vr) - 1):
        for k in range(sides):
            f = tb.faces.new((vr[i][k], vr[i][(k + 1) % sides], vr[i + 1][(k + 1) % sides], vr[i + 1][k]))
            c = band(i, k) if band else None
            if c is not None:
                fc[f] = c
    tb.faces.new(list(reversed(vr[0])))
    tb.faces.new(vr[-1])
    return b._done(tb, color, facecolors=fc, **kw)


# rest-pose vertices of the head, jaw and feet, gathered by build(), so poses can keep them off the ground
LOW = {}


def gather_low(mesh):
    names = {g.index: g.name for g in mesh.vertex_groups}
    LOW.clear()
    for v in mesh.data.vertices:
        g = max(v.groups, key=lambda e: e.weight, default=None)
        bn = names[g.group] if g else ''
        if bn in ('head', 'jaw'):
            LOW.setdefault(bn, []).append(v.co.copy())
        elif bn.startswith('foot.') and v.co.z < 0.12:
            LOW.setdefault(bn, []).append(v.co - REST[bn[5:]][2])      # relative to the ankle


def cone(b, base, direction, r, length, color, sides=6, **kw):
    rot = Vector(direction).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return b.loft([(0, 0, 0, r, r), (0, 0, length, 0, 0)], color, sides=sides, m=T(base) @ rot, **kw)


def rod(b, p0, p1, r0, r1, color, sides=6, **kw):
    """Tapered rod from p0 to p1 (radius r0 to r1)."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    rot = d.normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return b.loft([(0, 0, 0, r0, r0), (0, 0, d.length, r1, r1)], color, sides=sides, m=T(p0) @ rot, **kw)


def ram(u, off, x):
    """Point on the ram slope: fraction u from top-back, offset off along the outward normal."""
    p = RAM0.lerp(RAM1, u) + RAM_N * off
    return Vector((x, p.x, p.y))


def ram_w(u):
    return 0.80 + 0.40 * u


def build(collection):
    b = kit.Builder('Matriarch', seed=23)

    # ------------------------------------------------ body
    body = b.loft(along_y(BODY), HIDE, band=body_band, m=SPINE_M)
    b.weight(body, body_weights)

    # saddle armour: overlapping transverse plates, each back edge lifted and rimmed in bone
    edges = [-2.30, -1.92, -1.50, -1.06, -0.62, -0.18, 0.26, 0.70, 1.12, 1.52, 1.90]
    for i, (y0, y1) in enumerate(zip(edges, edges[1:])):
        y1 += 0.12
        span = 1.02 if y0 < -0.5 else 0.95
        pts = []
        for y, lift in ((y0, 0.10), (y1, 0.20)):
            for a in (-span, -span * 0.5, 0.0, span * 0.5, span):
                pts.append(surf(y, a, lift))
                pts.append(surf(y, a * 0.92, -0.22))
        c = MAROON if i % 2 == 0 else PLUM
        b.hull(pts, lambda f, c=c: BONE_DK if f.normal.y > 0.55 else (MAROON_LT if f.normal.z > 0.75 and c == MAROON else c),
               bone=body_bone((y0 + y1) / 2))
    # shoulder pauldrons over the front legs: three layers each side
    for s in (-1, 1):
        for k, (y0, y1, a0, a1) in enumerate(((-2.10, -1.05, 0.95, 1.55), (-1.95, -1.25, 1.35, 1.85),
                                               (-1.85, -1.40, 1.70, 2.10))):
            pts = []
            for y, lift in ((y0, 0.12), (y1, 0.20)):
                for a in (a0, (a0 + a1) / 2, a1):
                    pts.append(surf(y, s * a, lift + 0.04 * k))
                    pts.append(surf(y, s * a, -0.25))
            b.hull(pts, lambda f, k=k: BONE_DK if f.normal.z < -0.5 else (PLUM if k == 1 else MAROON), bone='chest')
        # haunch plate over the back legs
        pts = []
        for y, lift in ((0.70, 0.12), (1.65, 0.18)):
            for a in (1.05, 1.40, 1.75):
                pts.append(surf(y, s * a, lift))
                pts.append(surf(y, s * a, -0.25))
        b.hull(pts, lambda f: BONE_DK if f.normal.z < -0.5 else PLUM, bone='hips')

    # ridge of tall jagged spine-plates (the sixth is broken short)
    ridge = [(-2.08, 0.52), (-1.72, 0.86), (-0.98, 0.92), (-0.50, 0.78), (-0.04, 0.60), (0.42, 0.36),
             (0.84, 0.44), (1.26, 0.36), (1.66, 0.28)]
    for j, (y, h) in enumerate(ridge):
        zb = surf(y, 0.0)[2] - 0.18
        tip = h * 0.62 + zb
        ln = 0.34 if h > 0.5 else 0.28
        base = [(sx * 0.15, y + sy * ln, zb) for sx in (-1, 1) for sy in (-1, 1)]
        if j == 5:              # broken plate: flat, chipped top
            pts = base + [(sx * 0.08, y + sy * 0.2, zb + h + 0.18) for sx in (-1, 1) for sy in (-1, 0.6)] + [(0, y + 0.05, zb + h + 0.28)]
        else:
            pts = base + [(0, y + ln * 0.9, zb + h * 0.45), (0, y + 0.18, zb + h + 0.18), (0, y - ln * 0.6, zb + h * 0.55)]
            pts += [(sx * 0.07, y + 0.02, zb + h * 0.5) for sx in (-1, 1)]
        b.hull(pts, lambda f, zt=tip: BONE if f.calc_center_median().z > zt else MAROON, bone=body_bone(y))
        if j not in (5,) and h > 0.4:        # forward prong makes the edge jagged
            yp = y - ln * 0.55
            pr = [(sx * 0.10, yp + sy * 0.16, zb + 0.1) for sx in (-1, 1) for sy in (-1, 1)]
            pr += [(0, yp - 0.12, zb + h * 0.72 + 0.12)] + [(sx * 0.05, yp, zb + h * 0.4) for sx in (-1, 1)]
            b.hull(pr, lambda f, zt=zb + h * 0.55: BONE if f.calc_center_median().z > zt else PLUM, bone=body_bone(y))

    # the signal shard, wedged between the shoulder spine-plates, leaning forward
    sz = surf(-1.34, 0.0)[2]
    b.loft([(0, 0, -0.45, 0.20, 0.17), (0, 0, 0.55, 0.27, 0.23), (0.04, 0.0, 1.05, 0.0, 0.0)], CYAN, sides=6,
           mat='glow_cyan', m=T(0, -1.34, sz) @ Rx(0.22) @ Ry(-0.10), bone='chest',
           band=lambda i, k: ('#3BF3FA', '#9AF8F0', '#2BC8D8')[k % 3])
    b.loft([(0, 0, -0.30, 0.12, 0.12), (0, 0, 0.30, 0.13, 0.12), (0, 0, 0.55, 0.0, 0.0)], CYAN, sides=6,
           mat='glow_cyan', m=T(0.20, -1.18, sz - 0.05) @ Rx(-0.15) @ Ry(0.55), bone='chest')
    # broken stone collar the shard sits in
    b.hull([(sx * 0.36, -1.34 + sy * 0.30, sz - 0.25) for sx in (-1, 1) for sy in (-1, 1)]
           + [(sx * 0.30, -1.34 + sy * 0.24, sz + 0.14) for sx in (-1, 1) for sy in (-1, 1)], PLUM_DK, bone='chest')

    # ------------------------------------------------ neck, head and jaw
    with b.at(bone='neck'):
        b.loft(along_y([(-1.95, 2.30, 0.86, 0.84), (-2.45, 2.06, 0.80, 0.76), (-2.92, 1.74, 0.70, 0.62)]),
               HIDE, band=lambda i, k: PLUM if k in (4, 5, 6) else (BELLY if k == 1 else HIDE), m=SPINE_M)
        pts = []
        for y, z, lift in ((-2.00, 2.30, 0.10), (-2.70, 1.90, 0.18)):
            for a in (-0.95, -0.45, 0, 0.45, 0.95):
                for out in (lift, -0.24):
                    zc, hw, hh = (2.30, 0.86, 0.84) if y > -2.3 else (1.90, 0.76, 0.70)
                    pts.append(Vector(((hw + out) * math.sin(a), y, zc + (hh + out) * math.cos(a))))
        b.hull(pts, lambda f: BONE_DK if f.normal.y > 0.55 else MAROON)
    with b.at(bone='head'):
        # skull core under the ram plate
        core = [ram(u, -0.10, sx * (ram_w(u) - 0.10)) for u in (0.0, 0.5, 1.0) for sx in (-1, 1)]
        core += [Vector((sx * 0.70, -2.50, 1.05)) for sx in (-1, 1)] + [Vector((sx * 0.78, -3.72, 0.86)) for sx in (-1, 1)]
        core += [Vector((sx * 0.62, -2.40, 1.60)) for sx in (-1, 1)] + [Vector((sx * 0.92, -3.25, 1.22)) for sx in (-1, 1)]
        b.hull(core, lambda f: PLUM_DK if f.normal.z < -0.4 else PLUM)
        # three layered ram plates, upper ones over lower ones, bone rim on each lower edge
        for k, (u0, u1) in enumerate(((-0.04, 0.42), (0.30, 0.74), (0.62, 1.06))):
            o = 0.30 - 0.07 * k
            pts = []
            for u in (u0, u1):
                w = ram_w(u) + 0.06
                pts += [ram(u, o, -w), ram(u, o, w), ram(u, o + 0.14, 0.0)]
                pts += [ram(u, o - 0.36, -w * 0.88), ram(u, o - 0.36, w * 0.88)]
            pts += [ram((u0 + u1) / 2, o + 0.08, sx * (ram_w((u0 + u1) / 2) + 0.12)) for sx in (-1, 1)]
            c = (MAROON, PLUM, MAROON)[k]

            def colour(f, c=c):
                d = f.normal.y * RAM_D.x + f.normal.z * RAM_D.y
                return BONE if d > 0.6 else (MAROON_LT if c == MAROON and f.normal.z > 0.3 else c)
            b.hull(pts, colour)
        lip = []
        for u in (0.96, 1.10):
            w = ram_w(u) + 0.10
            lip += [ram(u, 0.20, -w), ram(u, 0.20, w), ram(u, 0.30, 0.0), ram(u, -0.15, -w * 0.9), ram(u, -0.15, w * 0.9)]
        b.hull(lip, lambda f: BONE if f.normal.z > -0.3 else BONE_DK)
        for s in (-1, 1):
            # forward-sweeping tusks: out of the cheek, forward, then up
            base, bend, tip = Vector((s * 0.76, -3.20, 1.00)), Vector((s * 1.16, -4.22, 1.00)), Vector((s * 1.10, -4.76, 1.74))
            rod(b, base, bend, 0.27, 0.22, BONE)
            b.ball(bend, 0.22, BONE, sides=6, rings=3)
            rod(b, bend, tip, 0.22, 0.0, BONE)
            b.box((s * 0.84, -3.10, 1.06), (0.26, 0.50, 0.36), BONE_DK, bevel=0.04)        # tusk socket
            # small glowing amber eyes under the plate edge
            b.box((s * 0.84, -3.02, 1.42), (0.14, 0.17, 0.10), AMBER, mat='glow_amber', rot=Rz(-s * 0.25))
    with b.at(bone='jaw'):
        b.hull([Vector((sx * 0.62, -2.55, z)) for sx in (-1, 1) for z in (1.28, 0.86)]
               + [Vector((sx * 0.55, -3.55, z)) for sx in (-1, 1) for z in (1.14, 0.80)]
               + [Vector((sx * 0.30, -3.80, z)) for sx in (-1, 1) for z in (1.08, 0.86)],
               lambda f: MOUTH if f.normal.z > 0.5 else (HIDE_DK if f.normal.z < -0.5 else HIDE))
        for s in (-1, 1):
            for y in (-3.45, -3.10):
                b.hull([(s * 0.40 + dx, y + dy, 1.05) for dx in (-0.06, 0.06) for dy in (-0.06, 0.06)]
                       + [(s * 0.40, y, 1.34)], BONE)

    # ------------------------------------------------ segmented tail with a spiked club
    tail = b.loft(along_y([(y, z, r, r * 0.92) for y, z, r in TAIL]), HIDE, m=SPINE_M,
                  band=lambda i, k: (PLUM if i % 2 == 0 else MAROON) if k in (4, 5, 6) else (BELLY if k == 1 else HIDE))
    b.weight(tail, tail_weights)
    for i in range(1, 4):
        y, z, r = TAIL[i]
        b.hull([(sx * 0.10, y + sy * 0.16, z + r * 0.6) for sx in (-1, 1) for sy in (-1, 1)]
               + [(0, y + 0.18, z + r + 0.28)], lambda f, zt=z + r + 0.05: BONE if f.calc_center_median().z > zt else MAROON,
               bone='tail%d' % i)
    with b.at(bone='tail4'):
        b.ball(CLUB, 0.52, MAROON, sides=7, rings=4, squash=(1.0, 1.15, 0.85),
               band=lambda i, k: PLUM if (i + k) % 2 else MAROON)
        for d in ((1, 0.15, 0.2), (-1, 0.15, 0.2), (0.4, 0.1, 1), (-0.4, 0.1, 1), (0, 1, 0.25), (0.75, 0.6, -0.35),
                  (-0.75, 0.6, -0.35), (0, 0.55, 0.85)):
            dv = Vector(d).normalized()
            off = Vector((dv.x * 0.48, dv.y * 0.55, dv.z * 0.40))
            cone(b, CLUB + off * 0.7, dv, 0.15, 0.36 if dv.y > 0.9 else 0.52, BONE, sides=5)

    # ------------------------------------------------ six pillar legs on three-toed feet
    for p, s, n in leg_names():
        hip, knee, ank, _, _, _ = REST[n]
        rings = leg_rings(n)                      # one column from inside the body to the ankle, bending at the knee
        column = tube(b, [r[:1] + r[2:6] for r in rings], HIDE, band=lambda i, k: LEG_BAND[i])

        def leg_weight(co, rings=rings, n=n):
            w = min(rings, key=lambda r: abs((co - r[0]).dot(r[1])))[6]
            return {'thigh.' + n: 1 - w, 'shin.' + n: w}
        b.weight(column, leg_weight)
        out = Vector((s, 0, 0))
        pts = []
        for t, w, o in ((-0.05, 0.50, 0.50), (0.55, 0.40, 0.44)):
            c = hip.lerp(knee, t)
            for dy in (-w, w):
                pts += [c + out * o + Vector((0, dy, 0)), c + out * (o - 0.30) + Vector((0, dy * 0.9, 0))]
            pts.append(c + out * (o + 0.10))
        b.hull(pts, lambda f: BONE_DK if f.normal.z < -0.55 else (MAROON if p != 2 else PLUM), bone='thigh.' + n)
        if p == 1:              # knee guard on the front legs, on the outer front of the knee (built right, mirrored left)
            W = T(REST['R1'][1]) @ REST['R1'][4] @ CANON.inverted()
            g = [W @ Vector((dx, dy, dz)) for dx in (-0.24, 0.24) for dy in (-0.48, -0.14) for dz in (-0.44, 0.18)]
            g += [W @ Vector((0, -0.61, -0.12))]
            b.hull([Vector((-q.x, q.y, q.z)) if s > 0 else q for q in g],
                   lambda f: BONE_DK if f.normal.z > 0.6 else MAROON, bone='shin.' + n)
        with b.at(T(ank), bone='foot.' + n):
            b.ball((0, 0, 0.02), 0.32, HIDE_DK, sides=7, rings=3)
            b.loft([(0, 0.02, -ANKLE_Z, 0.50, 0.50), (0, 0.0, -0.10, 0.46, 0.46), (0, 0, 0.16, 0.34, 0.34)], HOOF, sides=7)
            for a in (-0.55, 0.0, 0.55):
                dx, dy = math.sin(a) * s, -math.cos(a)
                r0 = 0.30
                bx, by = dx * r0, dy * r0
                px, py = -dy, dx
                b.hull([(bx + ex * px * 0.14, by + ex * py * 0.14, z) for ex in (-1, 1) for z in (-ANKLE_Z, -ANKLE_Z + 0.20)]
                       + [(bx + dx * 0.22, by + dy * 0.22, -ANKLE_Z + 0.03), (bx + dx * 0.15, by + dy * 0.15, -ANKLE_Z + 0.16)], BONE)

    mesh = b.finish(collection, ao=0.65, fade=0.22)
    gather_low(mesh)

    bones = [
        ('root', (0, 0, 0), (0, 0.8, 0), None),
        ('spine', SPINE_H, (0, -0.40, 2.42), 'root'),
        ('chest', (0, -0.40, 2.42), (0, -2.00, 2.30), 'spine'),
        ('hips', SPINE_H, (0, 1.90, 2.00), 'spine'),
        ('neck', NECK_P, HEAD_P, 'chest'),
        ('head', HEAD_P, (0, -3.95, 1.15), 'neck'),
        ('jaw', JAW_P, (0, -3.75, 0.95), 'head'),
    ]
    prev = 'hips'
    for i in range(1, 5):
        y0, z0, _ = TAIL[i - 1]
        y1, z1 = (TAIL[i][0], TAIL[i][1]) if i < 4 else (CLUB.y + 0.5, CLUB.z)
        bones.append(('tail%d' % i, (0, y0, z0), (0, y1, z1), prev))
        prev = 'tail%d' % i
    for p, s, n in leg_names():
        hip, knee, ank, _, _, _ = REST[n]
        bones += [('thigh.' + n, hip, knee, PARENT[p]), ('shin.' + n, knee, ank, 'thigh.' + n),
                  ('foot.' + n, ank, ank + Vector((0, -TOE, -ANKLE_Z + 0.01)), 'shin.' + n)]
    arm = kit.make_armature('MatriarchRig', bones, collection)
    kit.skin(mesh, arm)
    return arm, mesh


# =============================================================== animation

FPS = 24
WALK = dict(frames=36, duty=0.65, drop=0.10, lift=0.34, push=math.radians(18), amp=1.0)
WALK['stride'] = 1.4 * WALK['duty'] * WALK['frames'] / FPS
WALK['speed'] = WALK['stride'] / (WALK['duty'] * WALK['frames'] / FPS)
PHASE = {'L3': 0.0, 'L2': 0.30, 'L1': 0.60, 'R3': 0.5, 'R2': 0.80, 'R1': 0.10}    # wave runs back to front
RUN = dict(frames=16, duty=0.30, drop=0.22, lift=0.62, push=math.radians(30), amp=2.4)
RUN['stride'] = 9.0 * RUN['duty'] * RUN['frames'] / FPS
RUN['speed'] = RUN['stride'] / (RUN['duty'] * RUN['frames'] / FPS)
GALLOP = {'L1': 0.0, 'R1': 0.10, 'L2': 0.30, 'R2': 0.40, 'L3': 0.55, 'R3': 0.65}  # front pair, middle, back: a rolling charge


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


def stance_target(p, s):
    return Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p], ANKLE_Z))


def legs(rig, pose, targets, label='', floor=False):
    """targets: name -> (ankle, foot pitch, pole or None). Solves every leg onto its target.
    floor: raise an ankle where its pitched foot would dip below the ground."""
    world = rig.fk(pose)
    for p, s, n in leg_names():
        ankle, pitch, pole = targets[n]
        if floor and 'foot.' + n in LOW:
            R = kit.swing(pitch).to_3x3()
            need = -min((R @ q).z for q in LOW['foot.' + n])
            if ankle.z < need:
                ankle = Vector((ankle.x, ankle.y, need))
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


def clear_head(rig, pose, floor=0.015):
    """Lift the neck just enough that no part of the head or jaw dips below floor (the chin meets the ground)."""
    for _ in range(5):
        world = rig.fk(pose)
        low, at = floor, None
        for bn in ('head', 'jaw'):
            M = world[bn] @ rig.rest[bn].inverted()
            for q in LOW.get(bn, ()):
                z = (M @ q).z
                if z < low:
                    low, at = z, M @ q
        if at is None:
            break
        arm = max(0.6, abs(at.y - world['neck'].translation.y))
        D, loc = pose.get('neck', (None, None))
        pose['neck'] = (Rx(-1.05 * (floor - low) / arm) @ (D if D is not None else Matrix.Identity(4)), loc)
    return pose


def gait_targets(t, w, phase):
    out = {}
    for p, s, n in leg_names():
        (f, z), pitch, _ = foot_state(t + phase[n], w)
        out[n] = (Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p] - f, z)), pitch, None)
    return out


def planted():
    return {n: (stance_target(p, s), 0.0, None) for p, s, n in leg_names()}


def pivot(D, P, extra=(0, 0, 0)):
    """Spine pose that turns the body by D about point P (armature space), then moves it by extra."""
    P = Vector(P)
    r = P - SPINE_H
    return (D, r - D.to_3x3() @ r + Vector(extra))


def walk_pose(rig, t, w=WALK, phase=None):
    a = 2 * math.pi * t
    k = w.get('amp', 1.0)
    run = k > 1.5
    lean = 0.04 if run else 0.0
    pose = {
        'spine': (Rx(lean) @ Ry(0.025 * math.sin(a)) @ Rx(0.015 * k * math.sin(2 * a + 0.3)),
                  Vector((0.06 * math.sin(a), 0, -w['drop'] + 0.035 * k * math.cos(2 * a + 0.6)))),
        'chest': (Rz(0.05 * math.sin(a + 0.4)) @ Ry(-0.02 * math.sin(a)), None),
        'hips': (Rz(-0.05 * math.sin(a + 0.4)) @ Ry(0.02 * math.sin(a)), None),
        'neck': (Rz(-0.05 * math.sin(a + 0.4)) @ Rx(0.03 * k * math.sin(2 * a - 0.5) - (0.06 if run else 0.0)), None),
        'head': (Rz(-0.03 * math.sin(a - 0.3)) @ Rx(0.03 * math.sin(2 * a - 1.2) - (0.12 if run else 0.0)), None),
        'jaw': (Rx(0.10 + 0.05 * math.sin(2 * a) if run else 0.02 + 0.02 * math.sin(a)), None),
        'tail1': (Rz(0.08 * math.sin(a - 0.9)) @ Rx(-0.12 if run else 0.02 * math.sin(2 * a)), None),
        'tail2': (Rz(0.12 * math.sin(a - 1.7)) @ Rx(0.04 * k * math.sin(2 * a - 0.8)), None),
        'tail3': (Rz(0.16 * math.sin(a - 2.5)) @ Rx(0.05 * k * math.sin(2 * a - 1.6)), None),
        'tail4': (Rz(0.20 * math.sin(a - 3.3)) @ Rx(0.06 * k * math.sin(2 * a - 2.4)), None),
    }
    return legs(rig, pose, gait_targets(t, w, phase or PHASE), 'Run' if run else 'Walk')


def idle_pose(rig, t):
    a = 2 * math.pi * t
    br = math.sin(3 * a)                               # three slow heavy breaths per loop
    pose = {
        'spine': (Rx(0.012 * br), Vector((0, 0, 0.035 * br))),
        'chest': (Rx(-0.018 * br), None),
        'neck': (Rz(0.26 * math.sin(a)) @ Rx(0.04 * math.sin(3 * a + 1.0)), None),
        'head': (Rz(0.18 * math.sin(a - 0.6)) @ Rx(-0.03 * math.sin(3 * a)), None),
        'jaw': (Rx(0.06 + 0.06 * math.sin(3 * a - 0.6)), None),
        'tail1': (Rz(0.10 * math.sin(a)) @ Rx(-0.03 * br), None),
        'tail2': (Rz(0.13 * math.sin(a - 0.8)), None),
        'tail3': (Rz(0.17 * math.sin(a - 1.6)), None),
        'tail4': (Rz(0.20 * math.sin(a - 2.4)), None),
    }
    return legs(rig, pose, planted(), 'Idle')


def curve(t, pts):
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * kit.smooth((t - t0) / (t1 - t0))
    return pts[-1][1]


def tail_pose(pose, up, side=0.0):
    for i, k in zip(range(1, 5), (1.0, 0.3, 0.2, 0.15)):
        pose['tail%d' % i] = (Rz(side * (0.4 + 0.2 * i)) @ Rx(up * k), None)


def lifted(world, n, w, fwd=0.35, drop=1.45, pitch=-0.5):
    """Blend a leg's ground target toward a tucked position hanging under its hip."""
    p = int(n[1])
    s = 1 if n[0] == 'L' else -1
    tg = stance_target(p, s)
    hip = world['thigh.' + n].translation
    up = hip + Vector((s * 0.25, -fwd, -drop))
    return tg.lerp(up, w), pitch * w


# ---- Charge: paws the ground with the head down, then gallops in place while the game carries it 22 m forward
#      (the dash, 1.1 s to 1.5 s), brakes hard and settles. The body never leaves the root: it only rocks back
#      on the wind-up and the brake, and comes forward again after each.
CHARGE_N = 38
CHARGE_HIT = 27                                       # strike frame (1.125 s): first full stride of the dash
CHARGE_GO, CHARGE_RUN, CHARGE_BRAKE, CHARGE_STOP = 0.87, 1.05, 1.36, 1.50     # seconds
CHARGE_CYCLE = 0.32                                   # seconds per galloping stride
CHARGE_LAUNCH = 0.80                                  # feet start leaving the ground from here, each on its beat
CHARGE_BRACE = {1: 0.45, 2: 0.22, 3: 0.30}            # how far ahead each pair plants its feet to brake


def paw_target(p, s, n, t):
    """Wind-up feet: planted, except the right front paws the ground twice."""
    tg, pitch_f = stance_target(p, s), 0.0
    if n == 'R1':                                     # pawing: two scrapes, lift forward, drag back on the ground
        for t0 in (0.06, 0.28):
            v = (t - t0) / 0.22
            if 0 <= v <= 1:
                if v < 0.4:
                    q = kit.smooth(v / 0.4)
                    tg.y += -0.55 * q
                    tg.z += 0.50 * math.sin(math.pi * q * 0.5)
                else:
                    q = kit.smooth((v - 0.4) / 0.6)
                    tg.y += -0.55 + 0.85 * q
                    tg.z += 0.50 * (1 - kit.smooth(min(1, q * 2.2)))
                pitch_f = -0.4 * math.sin(math.pi * min(1.0, v / 0.4)) if v < 0.4 else 0.0
        v = (t - 0.50) / 0.08                         # step back under the shoulder after the last scrape
        if 0 <= v <= 1:
            tg.y += 0.30 * (1 - kit.smooth(v))
            tg.z += 0.14 * math.sin(math.pi * v)
    return tg, pitch_f


def charge_pose(rig, t):
    sec = t * CHARGE_N / FPS
    end = CHARGE_N / FPS
    ga = kit.smooth((sec - CHARGE_GO) / (CHARGE_RUN - CHARGE_GO))          # wind-up -> gallop
    wb = kit.smooth((sec - CHARGE_BRAKE) / 0.08)                          # gallop -> brake
    a = 2 * math.pi * ((sec - CHARGE_RUN) / CHARGE_CYCLE + 0.72)
    k = RUN['amp']

    def mix(wind, gallop, brake):
        return (wind * (1 - ga) + gallop * ga) * (1 - wb) + brake * wb

    def brk(*vals):     # brake keys: braking starts, feet bite, the dash stops, lurch onto the front legs, settled
        return curve(sec, list(zip((CHARGE_BRAKE, CHARGE_BRAKE + 0.08, CHARGE_STOP, (CHARGE_STOP + end) / 2, end), vals)))

    wpitch = curve(t, [(0, 0), (0.42, 0.035), (0.55, 0.04)])
    paw = math.sin(2 * math.pi * min(1.0, max(0.0, (t - 0.08) / 0.40)) * 2) * (0.04 < t < 0.52)
    rock = math.sin(2 * a + 0.3)                      # the gallop rocks the body; the neck takes it out so the head runs level
    pitch = mix(wpitch, 0.06 + 0.015 * rock, brk(0.06, -0.06, -0.03, 0.03, 0))
    loc = Vector((mix(0, 0.06 * math.sin(a), 0),
                  mix(curve(t, [(0, 0), (0.42, 0.30), (0.55, 0.32)]), -0.04, brk(-0.04, 0.16, 0.12, 0.03, 0)),
                  mix(curve(t, [(0, 0), (0.42, -0.10), (0.55, -0.11)]), -RUN['drop'] + 0.06 * math.cos(2 * a + 0.6),
                      brk(-0.22, -0.20, -0.15, -0.05, 0))))
    pose = {
        'spine': (Rx(pitch) @ Ry(mix(0, 0.025 * math.sin(a), 0)), loc),
        'chest': (Rx(mix(wpitch * 0.4, 0, 0)) @ Rz(mix(0.05 * paw, 0.05 * math.sin(a + 0.4), 0))
                  @ Ry(mix(0, -0.02 * math.sin(a), 0)), None),
        'hips': (Rx(mix(-wpitch * 0.5, 0, brk(0, -0.06, -0.05, 0, 0))) @ Rz(mix(0, -0.05 * math.sin(a + 0.4), 0))
                 @ Ry(mix(0, 0.02 * math.sin(a), 0)), None),
        'neck': (Rx(mix(curve(t, [(0, 0), (0.42, 0.06), (0.58, 0.07)]), -0.10 - 0.025 * rock,
                        brk(-0.10, -0.14, -0.10, 0.07, 0)))
                 @ Rz(mix(0.06 * paw, -0.05 * math.sin(a + 0.4), 0)), None),
        'head': (Rx(mix(curve(t, [(0, 0), (0.42, 0.10), (0.58, 0.10)]), 0.10 + 0.02 * math.sin(2 * a - 1.2),
                        brk(0.10, -0.06, -0.04, 0.05, 0))) @ Rz(mix(0, -0.03 * math.sin(a - 0.3), 0)), None),
        'jaw': (Rx(mix(curve(t, [(0, 0), (0.55, 0.05)]), 0.20 + 0.06 * math.sin(2 * a), brk(0.20, 0.38, 0.30, 0.10, 0))), None),
    }
    wtail, btail = curve(t, [(0, 0), (0.45, 0.18)]), brk(0.0, 0.32, 0.26, -0.04, 0)
    for i, kk in zip(range(1, 5), (1.0, 0.3, 0.2, 0.15)):
        gz = (0.08, 0.12, 0.16, 0.20)[i - 1] * math.sin(a - 0.9 - 0.8 * (i - 1))
        gx = -0.12 if i == 1 else (0.04, 0.05, 0.06)[i - 2] * k * math.sin(2 * a - 0.8 * (i - 1))
        pose['tail%d' % i] = (Rz(mix(0.06 * paw * (0.4 + 0.2 * i), gz, 0)) @ Rx(mix(wtail * kk, gx, btail * kk)), None)
    clear_head(rig, pose, 0.02)

    g = (sec - CHARGE_RUN) / CHARGE_CYCLE + 0.72
    gallop = gait_targets(g, RUN, GALLOP)
    skid = 1 - kit.smooth((sec - CHARGE_BRAKE - 0.08) / (CHARGE_STOP - CHARGE_BRAKE - 0.08))
    targets = {}
    for p, s, n in leg_names():
        tg, pf = paw_target(p, s, n, t)
        gp, gpf, _ = gallop[n]
        # each foot stays planted until its own first lift-off of the gallop, then joins the stride in the air
        off = CHARGE_LAUNCH + ((RUN['duty'] - g - GALLOP[n] + (sec - CHARGE_LAUNCH) / CHARGE_CYCLE) % 1.0) * CHARGE_CYCLE
        w = kit.smooth((sec - off) / 0.12)
        pos = tg.lerp(gp, w)
        pos.z += 0.25 * math.sin(math.pi * w)
        pf += (gpf - pf) * w
        bp = stance_target(p, s)                     # brake: feet slam down ahead, skid back under the body as it stops
        bp.y -= CHARGE_BRACE[p] * skid
        fwd = max(0.0, min(1.0, (pos.y - bp.y) / 0.5))
        fin = pos.lerp(bp, wb)
        fin.z += 0.40 * fwd * math.sin(math.pi * wb)
        targets[n] = (fin, pf * (1 - wb), None)
    return legs(rig, pose, targets, 'Charge', floor=True)


# ---- Slam: rears up on the back legs, crashes the front feet down
SLAM_N = 36
SLAM_HIT = 23


def slam_pose(rig, t):
    hit = SLAM_HIT / SLAM_N
    pitch = curve(t, [(0, 0), (0.12, 0.05), (0.50, -0.46), (0.56, -0.47), (hit, 0.03), (0.74, 0.03), (1, 0)])
    z = curve(t, [(0, 0), (0.12, -0.14), (0.50, 0.0), (hit, -0.16), (0.76, -0.10), (1, 0)])
    y = curve(t, [(0, 0), (0.50, 0.15), (hit, -0.20), (0.80, -0.15), (1, 0)])
    lift_w = curve(t, [(0, 0), (0.14, 0.0), (0.44, 1.0), (0.56, 1.0), (hit - 0.01, 0.0), (1, 0)])
    pose = {
        'spine': pivot(Rx(pitch), (0, PAIRS[3] + 0.1, HIP_Z[3]), (0, y, z)),
        'chest': (Rx(curve(t, [(0, 0), (0.5, -0.06), (hit, 0.06), (1, 0)])), None),
        'neck': (Rx(curve(t, [(0, 0), (0.12, 0.08), (0.50, -0.30), (0.56, -0.30), (hit, 0.06), (0.78, 0.05), (1, 0)])), None),
        'head': (Rx(curve(t, [(0, 0), (0.50, -0.25), (0.56, -0.25), (hit, 0.0), (0.8, 0.0), (1, 0)])), None),
        'jaw': (Rx(curve(t, [(0, 0), (0.30, 0.10), (0.52, 0.55), (hit, 0.15), (0.85, 0.05), (1, 0)])), None),
    }
    tail_pose(pose, curve(t, [(0, 0), (0.12, -0.05), (0.50, 0.62), (0.56, 0.62), (hit, -0.12), (0.80, 0.04), (1, 0)]))
    clear_head(rig, pose)
    world = rig.fk(pose)
    targets = planted()
    for n in ('L1', 'R1'):
        targets[n] = (*lifted(world, n, lift_w, fwd=0.45, drop=1.40, pitch=-0.6), None)
    for n in ('L2', 'R2'):
        targets[n] = (*lifted(world, n, lift_w * 0.75, fwd=0.2, drop=1.62, pitch=-0.3), None)
    return legs(rig, pose, targets, 'Slam', floor=True)


# ---- Roar: rears up, head high, jaw wide, shakes, settles with a stomp
ROAR_N = 38


def roar_pose(rig, t):
    pitch = curve(t, [(0, 0), (0.12, 0.04), (0.34, -0.26), (0.76, -0.24), (0.90, 0.03), (1, 0)])
    shake = math.sin(2 * math.pi * 5 * t) * kit.smooth((t - 0.34) / 0.06) * (1 - kit.smooth((t - 0.70) / 0.08))
    lift_w = curve(t, [(0, 0), (0.14, 0), (0.34, 0.8), (0.74, 0.8), (0.88, 0), (1, 0)])
    pose = {
        'spine': pivot(Rx(pitch), (0, PAIRS[3] + 0.1, HIP_Z[3]),
                       (0, 0, curve(t, [(0, 0), (0.12, -0.10), (0.34, 0.0), (0.88, -0.12), (1, 0)]))),
        'chest': (Rx(curve(t, [(0, 0), (0.34, -0.06), (0.76, -0.06), (1, 0)])), None),
        'neck': (Rx(curve(t, [(0, 0), (0.12, 0.10), (0.34, -0.38), (0.76, -0.36), (0.92, 0.05), (1, 0)])) @ Rz(0.10 * shake), None),
        'head': (Rx(curve(t, [(0, 0), (0.34, -0.28), (0.76, -0.26), (1, 0)])) @ Rz(0.08 * shake), None),
        'jaw': (Rx(curve(t, [(0, 0), (0.18, 0.0), (0.34, 0.70), (0.76, 0.66), (0.92, 0.04), (1, 0)])), None),
    }
    tail_pose(pose, curve(t, [(0, 0), (0.34, 0.42), (0.76, 0.40), (1, 0)]), 0.05 * shake)
    world = rig.fk(pose)
    targets = planted()
    for n in ('L1', 'R1'):
        targets[n] = (*lifted(world, n, lift_w, fwd=0.3, drop=1.55, pitch=-0.35), None)
    for n in ('L2', 'R2'):
        targets[n] = (*lifted(world, n, lift_w * 0.5, fwd=0.1, drop=1.70, pitch=-0.2), None)
    return legs(rig, pose, targets, 'Roar')


# ---- Death: staggers, legs give way, crashes onto its belly and rolls a little, head and tail fall
DEATH_N = 48
DEATH = dict(drop=-1.06, roll=0.16)


def death_pose(rig, t):
    r = kit.smooth((t - 0.30) / 0.45)
    z = curve(t, [(0, 0), (0.10, 0.05), (0.22, -0.25), (0.30, -0.18), (0.62, DEATH['drop'] + 0.01),
                  (0.72, DEATH['drop'] + 0.06), (0.85, DEATH['drop']), (1, DEATH['drop'])])
    stagger = math.sin(math.pi * min(1, t / 0.35))
    pose = {
        'spine': (Ry(DEATH['roll'] * r) @ Rx(curve(t, [(0, 0), (0.22, 0.08), (0.62, 0.02), (1, 0.0)])) @ Rz(0.06 * stagger),
                  Vector((0.08 * stagger, 0, z))),
        'chest': (Rz(-0.04 * r), None),
        'neck': (Rx(curve(t, [(0, 0), (0.15, -0.30), (0.40, -0.05), (0.62, -0.34), (0.80, -0.36), (1, -0.36)])) @ Rz(0.14 * r), None),
        'head': (Rx(curve(t, [(0, 0), (0.15, -0.20), (0.62, -0.05), (1, -0.10)])) @ Rz(0.10 * r), None),
        'jaw': (Rx(curve(t, [(0, 0), (0.15, 0.55), (0.6, 0.2), (1, 0.06)])), None),
    }
    late = kit.smooth((t - 0.50) / 0.45)
    tail_pose(pose, curve(t, [(0, 0), (0.2, 0.35), (0.55, 0.20), (1, 0.12)]), 0.10 * late)
    clear_head(rig, pose)                             # the chin comes to rest on the ground, never through it
    b = kit.smooth((t - 0.15) / 0.45)
    targets = {}
    for p, s, n in leg_names():
        tg = stance_target(p, s)
        tg.x += s * 0.55 * b                          # feet slide out as the legs give way
        tg.y += BIAS[p] * 0.5 * b
        pole = pole_of(p, s).lerp(Vector((s * 1.0, POLE[p][1] * 0.4, 0.55)), kit.smooth(t / 0.5))
        targets[n] = (tg, 0.0, pole)
    return legs(rig, pose, targets, 'Death', floor=True)


def animate(arm):
    rig = kit.Rig(arm)
    arm.animation_data_create()
    actions = {}
    for name, n, fn in (('Idle', 96, lambda t: idle_pose(rig, t)),
                        ('Run', RUN['frames'], lambda t: walk_pose(rig, t, RUN, GALLOP)),
                        ('Charge', CHARGE_N, lambda t: charge_pose(rig, t)),
                        ('Slam', SLAM_N, lambda t: slam_pose(rig, t)),
                        ('Roar', ROAR_N, lambda t: roar_pose(rig, t)),
                        ('Death', DEATH_N, lambda t: death_pose(rig, t)),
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


POSE_SHOTS = [('Run', 0.3), ('Charge', CHARGE_HIT / CHARGE_N), ('Slam', 0.53), ('Roar', 0.5), ('Death', 1.0)]
