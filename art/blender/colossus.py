# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Magma Colossus: apex creature of the dark volcanic planet. A hunched six-limbed brute built like a
walking volcano: cooled-lava plates over a magma body with glowing cracks between them, a small
armoured head low between huge shoulders, club-fisted arms it knuckle-walks on, four short thick
legs, a glowing chimney vent on its back and the cyan signal shard lodged in its chest. Its open mouth is
a furnace; the left front shoulder spike is snapped off and a crust of cooled lava covers the right shoulder.
Rig, Idle, Walk, Pound, Breath, Roar and Death."""
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector

import kit
from kit import Rx, Ry, Rz, T

FPS = 24
REVIEW = dict(size=7.6, target_z=2.4)

# ---------------------------------------------------------------- limbs: 1 = arms, 2 = mid legs, 3 = rear legs
PAIRS = {1: -2.2, 2: 0.35, 3: 2.15}
HIP_X = {1: 1.55, 2: 1.05, 3: 0.98}
HIP_Z = {1: 3.75, 2: 2.35, 3: 2.2}
FOOT_X = {1: 2.0, 2: 1.45, 3: 1.38}
BIAS = {1: -0.55, 2: 0.05, 3: 0.15}
L1 = {1: 1.8, 2: 1.25, 3: 1.15}
L2 = {1: 1.7, 2: 1.15, 3: 1.05}
ANKLE = {1: 0.95, 2: 0.36, 3: 0.36}
TOE = {1: 0.56, 2: 0.66, 3: 0.64}
HEEL = {1: 0.45, 2: 0.48, 3: 0.46}
LIFT = {1: 0.42, 2: 0.30, 3: 0.28}
POLE = {1: (0.55, 1.0, 0.0), 2: (0.35, -1.0, 0.0), 3: (0.35, -1.0, 0.0)}

BODY = [  # Y, centre Z, half width, half height
    (-2.95, 3.25, 0.75, 0.70), (-2.5, 3.5, 1.3, 1.0), (-1.8, 3.55, 1.5, 1.15), (-0.9, 3.25, 1.4, 1.05),
    (0.1, 2.8, 1.2, 0.92), (1.1, 2.5, 1.1, 0.82), (2.1, 2.35, 1.05, 0.78), (2.85, 2.25, 0.8, 0.62),
    (3.3, 2.15, 0.42, 0.38)]
TAIL = [(2.55, 2.32, 0.62, 0.56), (3.25, 2.13, 0.64, 0.54), (3.9, 1.9, 0.56, 0.48), (4.45, 1.72, 0.42, 0.37),
        (4.72, 1.64, 0.2, 0.2)]
SPINE_M = Rx(-math.pi / 2)
NECK_P = Vector((0, -2.45, 3.5))
HEAD_P = Vector((0, -3.1, 3.2))
HEAD_M = T(HEAD_P)
JAW_P = Vector((0, 0.25, -0.12))            # jaw hinge, head space
VENT = (0.22, 0.1)                           # x, y of the chimney on the back

CHAR, BASALT, RUST, RUST_DK = '#2F2830', '#3B3238', '#5E2F26', '#45262A'
ASH, ASH_DK, CREVICE, MOUTH = '#A8998F', '#5E5257', '#33212A', '#5A2430'
AMBER, AMBER_LT, CYAN, CYAN_LT = '#FF9A2A', '#FFC266', '#3BF3FA', '#C8FBFF'
CRUST, CRUST_DK = '#9A8E8C', '#5E5257'          # cooled lava crust: paler and greyer than the plates


def jaw_top(y):
    """Height of the jaw's top in head space: inside the skull at the back, 5 cm under it at the front,
    so the closed mouth keeps a thin glowing slit between the teeth."""
    return -0.06 + (y - 0.38) * (0.14 / 1.02)


def along_y(rings):
    return [(0, -z, y, rx, rz) for (y, z, rx, rz) in rings]


def ring_at(rings, y):
    for (y0, z0, w0, h0), (y1, z1, w1, h1) in zip(rings, rings[1:]):
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0)
            return z0 + (z1 - z0) * t, w0 + (w1 - w0) * t, h0 + (h1 - h0) * t
    r = rings[0] if y < rings[0][0] else rings[-1]
    return r[1], r[2], r[3]


def ring_pt(rings, y, phi, scale=1.0, out=0.0):
    """Point on the ellipse through a ring list: phi is the angle from the top (positive towards +X)."""
    zc, hw, hh = ring_at(rings, y)
    return Vector(((hw * scale + out) * math.sin(phi), y, zc + (hh * scale + out) * math.cos(phi)))


def surf(y, phi, scale=1.0, out=0.0):
    """Point on the body: phi is the angle from the top (positive towards +X)."""
    return ring_pt(BODY, y, phi, scale, out)


def facet(rings, y, phi, out=0.0, sides=8):
    """Point on the faceted 8-sided loft itself (its corners sit at phi = pi/8 + k pi/4), pushed `out`
    along the facet's normal: the flat facets lie inside the ellipse, by up to 8% mid-facet."""
    zc, hw, hh = ring_at(rings, y)
    step = 2 * math.pi / sides
    p0 = step / 2 + math.floor((phi - step / 2) / step) * step
    A = Vector((hw * math.sin(p0), hh * math.cos(p0)))
    B = Vector((hw * math.sin(p0 + step), hh * math.cos(p0 + step)))
    d = Vector((hw * math.sin(phi), hh * math.cos(phi)))
    e = B - A
    t = (A.x * e.y - A.y * e.x) / (d.x * e.y - d.y * e.x)
    n = Vector((e.y, -e.x)).normalized()
    if n.dot(A) < 0:
        n = -n
    p = d * t + n * out
    return Vector((p.x, y, zc + p.y))


def glow_strip(b, sections, color=AMBER):
    """Open glowing strip through cross-sections (point lists across it). The outer points of each section
    sit under the surface it lies on, so it is joined to that surface and has no hidden underside."""
    tb = bmesh.new()
    vs = [[tb.verts.new(p) for p in s] for s in sections]
    for r0, r1 in zip(vs, vs[1:]):
        for k in range(len(r0) - 1):
            tb.faces.new((r0[k], r0[k + 1], r1[k + 1], r1[k]))
    tb.faces.new(list(reversed(vs[0])))
    tb.faces.new(vs[-1])
    return b._done(tb, color, mat='glow_amber')


STOPS = [(-1.5, 'chest'), (0.6, 'spine'), (1.8, 'hips')]


def body_weights(co):
    y = co.y
    if y <= STOPS[0][0]:
        return {STOPS[0][1]: 1}
    for (y0, b0), (y1, b1) in zip(STOPS, STOPS[1:]):
        if y <= y1:
            t = (y - y0) / (y1 - y0)
            return {b0: 1 - t, b1: t}
    return {STOPS[-1][1]: 1}


def rocky(base, ash=ASH, mid=ASH_DK):
    """Ash dust settles on the faces that look up."""
    def c(f):
        return ash if f.normal.z > 0.8 else (mid if f.normal.z > 0.55 else base)
    return c


# ---------------------------------------------------------------- 2-bone limbs aimed with a pole

def _frame(u, n):
    e1 = u.normalized()
    e3 = e1.cross(n).normalized()
    return Matrix((e1, n, e3)).transposed().to_4x4()


CANON = _frame(Vector((0, 0, -1)), Vector((0, 1, 0)))


def solve_leg(hip, ankle, pole, l1, l2):
    d = ankle - hip
    d0 = d.length
    dd = min(max(d0, abs(l1 - l2) + 1e-4), l1 + l2 - 1e-4)
    along = d / d0
    a = math.acos(max(-1, min(1, (l1 * l1 + dd * dd - l2 * l2) / (2 * l1 * dd))))
    perp = pole - along * pole.dot(along)
    perp.normalize()
    knee = hip + along * (l1 * math.cos(a)) + perp * (l1 * math.sin(a))
    ank = hip + along * dd
    n = along.cross(perp).normalized()
    return knee, ank, _frame(knee - hip, n), _frame(ank - knee, n), d0 <= l1 + l2 + 1e-4


def limb_names():
    for p in PAIRS:
        for s, S_ in ((1, 'L'), (-1, 'R')):
            yield p, s, S_ + str(p)


def bones_of(p, n):
    side = n[0]
    if p == 1:
        return 'upper_arm.' + side, 'forearm.' + side, 'hand.' + side
    return 'thigh.' + n, 'shin.' + n, 'foot.' + n


def parent_of(p, n):
    return {1: 'clavicle.' + n[0], 2: 'spine', 3: 'hips'}[p]


def rest_pole(p, s):
    x, y, z = POLE[p]
    return Vector((s * x, y, z))


def stance_target(p, s):
    return Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p], ANKLE[p]))


def rest_leg(p, s):
    hip = Vector((s * HIP_X[p], PAIRS[p], HIP_Z[p]))
    knee, ank, Ft, Fs, _ = solve_leg(hip, stance_target(p, s), rest_pole(p, s), L1[p], L2[p])
    return hip, knee, ank, Ft, Fs


REST = {n: rest_leg(p, s) for p, s, n in limb_names()}


def cone(b, base, direction, r, length, color, sides=5, **kw):
    rot = Vector(direction).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return b.loft([(0, 0, 0, r, r), (0, 0, length, 0, 0)], color, sides=sides, m=T(base) @ rot, **kw)


def seg_basis(A, B, outward):
    u = (B - A).normalized()
    d0 = Vector(outward) - u * Vector(outward).dot(u)
    d0.normalize()
    return u, d0, u.cross(d0)


def limb_plate(b, A, B, t0, t1, outward, a0, a1, r_in, r_out, color, bump=0.06):
    """Armour slab on a limb segment A->B: covers t0..t1 along it, angles a0..a1 around `outward`."""
    _, d0, d1 = seg_basis(A, B, outward)
    pts = []
    for t in (t0, (t0 + t1) / 2, t1):
        for a in (a0, (a0 + a1) / 2, a1):
            mid = t == (t0 + t1) / 2 and a == (a0 + a1) / 2
            r = r_out + (bump if mid else 0)
            pts.append(A.lerp(B, t) + (d0 * math.cos(a) + d1 * math.sin(a)) * r)
    for t in (t0, t1):
        for a in (a0, a1):
            pts.append(A.lerp(B, t) + (d0 * math.cos(a) + d1 * math.sin(a)) * r_in)
    return b.hull(pts, color)


def limb_crack(b, A, B, t0, t1, outward, a, r_in, r_out, w=0.05):
    _, d0, d1 = seg_basis(A, B, outward)
    pts = []
    for t in (t0, (t0 + t1) / 2, t1):
        for da in (-w, w):
            pts.append(A.lerp(B, t) + (d0 * math.cos(a + da) + d1 * math.sin(a + da)) * r_out)
        pts.append(A.lerp(B, t) + (d0 * math.cos(a) + d1 * math.sin(a)) * r_in)
    return b.hull(pts, AMBER, mat='glow_amber')


# ---------------------------------------------------------------- body armour

ROWS = [-2.95, -2.3, -1.6, -0.9, -0.2, 0.5, 1.2, 1.9, 2.6, 3.2]
PHI_MAX = 1.75


def body_plates(b):
    rng = random.Random(7)
    vent_phi = math.asin(VENT[0] / ring_at(BODY, VENT[1])[1])
    for i in range(len(ROWS) - 1):
        y0, y1 = ROWS[i], ROWS[i + 1]
        n = 3 if i in (0, len(ROWS) - 2) else 5
        off = 0.2 if i % 2 else -0.2
        bounds = [-PHI_MAX] + [-PHI_MAX + 2 * PHI_MAX * k / n + off + rng.uniform(-0.08, 0.08) for k in range(1, n)] + [PHI_MAX]
        _, hw, hh = ring_at(BODY, (y0 + y1) / 2)
        gp = 0.065 / max(hw, hh)
        gy = 0.06
        base = rng.choice((CHAR, BASALT, RUST_DK))
        for j in range(n):
            p0, p1 = bounds[j], bounds[j + 1]
            if y0 <= VENT[1] <= y1 and p0 - 0.35 < vent_phi < p1 + 0.35:
                continue
            ys = (y0 + gy, (y0 + y1) / 2, y1 - gy)
            ps = (p0 + gp, (p0 + p1) / 2, p1 - gp)
            ridge = p0 < 0 < p1
            pts = []
            for iy, y in enumerate(ys):
                for ip, ph in enumerate(ps):
                    if iy == 1 and ip == 1:
                        out = (0.42 if ridge and i not in (0, 8) else 0.21) + rng.uniform(0, 0.06)
                    else:
                        out = 0.13 + rng.uniform(0, 0.03)
                    pts.append(surf(y, ph, 1.0, out))
            for y in (ys[0], ys[2]):
                for ph in (ps[0], ps[2]):
                    pts.append(surf(y, ph, 0.8))
            col = base if rng.random() < 0.6 else rng.choice((CHAR, BASALT, RUST))
            part = b.hull(pts, rocky(col))
            b.weight(part, body_weights)
            # cracks: along the column edge, and along the row edge under this plate
            if j > 0 and rng.random() < 0.4:
                crack_phi(b, p0, y0 + 0.02, y1 - 0.02)
            if i > 0 and rng.random() < 0.33:
                crack_y(b, y0, p0 + 0.03, p1 - 0.03)


def crack_y(b, y, pa, pb, w=0.042):
    pts = []
    for ph in (pa, (pa + pb) / 2, pb):
        for dy in (-w, w):
            pts.append(surf(y + dy, ph, 1.0, 0.03))
        pts.append(surf(y, ph, 0.9))
    part = b.hull(pts, AMBER, mat='glow_amber')
    b.weight(part, body_weights)


def crack_phi(b, ph, ya, yb, w=0.042):
    pts = []
    for y in (ya, (ya + yb) / 2, yb):
        _, hw, hh = ring_at(BODY, y)
        dp = w / max(hw, hh)
        for d in (-dp, dp):
            pts.append(surf(y, ph + d, 1.0, 0.03))
        pts.append(surf(y, ph, 0.9))
    part = b.hull(pts, AMBER, mat='glow_amber')
    b.weight(part, body_weights)


VENT_RINGS = [(-0.55, 0.7, 0.68), (0.08, 0.86, 0.8), (0.35, 0.62, 0.6), (0.9, 0.5, 0.48), (1.02, 0.6, 0.58),
              (1.2, 0.56, 0.54), (1.2, 0.40, 0.38), (1.0, 0.38, 0.36)]     # chimney: z, radius x, radius y
LIP = '#B86B52'                                                             # the rim's top, lit by the magma


def vent_run(b, a, z_end, w, out=0.028, sink=0.03):
    """Magma run from the chimney's mouth over the lip and down the outer face at angle a (a facet's
    middle), in chimney space. It hugs the profile in straight pieces, tapering towards its end."""
    c8 = math.cos(math.pi / 8)
    rings = VENT_RINGS[1:6][::-1]                     # lip outer edge, rim face, under the rim, waist, foot
    prof = [(1.2, 0.40)] + [(z, (rx + ry) / 2 * c8) for z, rx, ry in rings]
    path = []
    for (z0, r0), (z1, r1) in zip(prof, prof[1:]):
        if z0 <= z_end:
            break
        if z1 < z_end:
            r1 = r0 + (r1 - r0) * (z0 - z_end) / (z0 - z1)
            z1 = z_end
        path.append(((z0, r0), (z1, r1)))
    pts = [path[0][0]] + [q for _, q in path]
    norms = []
    for i in range(len(pts)):
        ns = []
        for j in (i - 1, i):
            if 0 <= j < len(path):
                (z0, r0), (z1, r1) = path[j]
                ns.append(Vector((-(z1 - z0), r1 - r0)).normalized())       # (r, z) outward
        norms.append(sum(ns, Vector((0, 0))).normalized())
    ca, sa = math.cos(a), math.sin(a)
    tang = Vector((-sa, ca, 0))
    secs = []
    for i, ((z, r), n) in enumerate(zip(pts, norms)):
        f = i / (len(pts) - 1)
        ww = w * (1.0 - 0.45 * f) if i < len(pts) - 1 else w * 0.3
        P = Vector((r * ca, r * sa, z))
        N = Vector((n.x * ca, n.x * sa, n.y))
        secs.append([P - tang * (ww + 0.02) - N * sink, P - tang * ww + N * out,
                     P + tang * ww + N * out, P + tang * (ww + 0.02) - N * sink])
    return glow_strip(b, secs, AMBER_LT)


def body_band(i, k):
    if k in (0, 1, 2):
        return RUST_DK if k == 1 else RUST
    return CREVICE


# ---------------------------------------------------------------- build

def build(collection):
    b = kit.Builder('Colossus', seed=21)

    body = b.loft(along_y(BODY), CREVICE, band=body_band, m=SPINE_M)
    b.weight(body, body_weights)
    body_plates(b)

    # chimney vent, leaning back a little and off the centre line
    vx, vy = VENT
    zc, hw, hh = ring_at(BODY, vy)
    vz = zc + hh * math.sqrt(max(0.0, 1 - (vx / hw) ** 2)) - 0.05
    vm = T(vx, vy, vz) @ Rx(0.14) @ Ry(0.06)
    vent = b.loft([(0, 0, z, rx, ry) for z, rx, ry in VENT_RINGS], CHAR, caps=(True, True), m=vm,
                  band=lambda i, k: (RUST_DK if k % 2 else CHAR) if i < 3 else
                  (ASH if i == 4 else (LIP if i == 5 else BASALT)))
    b.weight(vent, body_weights)
    # magma welling up above the rim, so it shows from the side, not only from above
    glow = b.loft([(0, 0, 1.04, 0.42, 0.40), (0.02, 0.03, 1.25, 0.37, 0.35), (0.03, 0.05, 1.36, 0.2, 0.19),
                   (0.04, 0.06, 1.4, 0, 0)], AMBER_LT, caps=(False, False), mat='glow_amber', m=vm,
                  band=lambda i, k: AMBER if (i + k) % 3 == 0 else AMBER_LT)
    b.weight(glow, body_weights)
    for (x, y, z), sz, lean in (((0.2, -0.12, 1.315), (0.2, 0.14, 0.06), 0.75), ((-0.18, 0.12, 1.325), (0.15, 0.19, 0.06), 0.75),
                                ((0.05, 0.06, 1.38), (0.11, 0.09, 0.05), 0.1)):                   # cooled slag afloat
        tilt = Matrix.Rotation(lean, 4, Vector((0, 0, 1)).cross(Vector((x, y, 0)).normalized()))
        b.weight(b.rock((0, 0, 0), sz, npts=10, flat=1.0, side=CHAR, top=BASALT, under=CHAR,
                        m=vm @ T(x, y, z) @ tilt), body_weights)
    # and spilling over the lip, down the chimney's outer faces (all four sides, different lengths)
    with b.at(vm):
        for a, z_end, w in ((0.0, 0.1, 0.075), (math.pi, 0.45, 0.065), (math.pi / 2, 0.1, 0.07), (1.5 * math.pi, 0.62, 0.06)):
            b.weight(vent_run(b, a, z_end, w), body_weights)

    # the signal shard, lodged in the chest
    base = Vector((0.5, -2.7, 2.75))
    for d, r, ln, off in (((0.35, -0.75, -0.55), 0.21, 1.35, (0, 0, 0)), ((0.75, -0.45, -0.35), 0.12, 0.8, (0.1, 0.12, 0.08)),
                          ((0.0, -0.8, -0.2), 0.11, 0.75, (-0.15, -0.05, 0.12))):
        dv = Vector(d).normalized()
        rot = dv.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Rz(0.4)
        part = b.loft([(0, 0, -0.3, r * 0.8, r * 0.8), (0, 0, ln * 0.66, r, r), (r * 0.2, 0, ln, 0, 0)], CYAN, sides=6,
                      band=lambda i, k: CYAN_LT if (i + k) % 3 == 0 else CYAN, mat='glow_cyan',
                      m=T(base + Vector(off)) @ rot)
        b.weight(part, body_weights)
    sock = b.hull([base + Vector((math.cos(a) * 0.42, -0.25 + 0.1 * math.sin(a), math.sin(a) * 0.38)) for a in
                   [k * 6.283 / 7 for k in range(7)]] + [base + Vector((0, 0.35, 0.1))], rocky(BASALT))
    b.weight(sock, body_weights)

    # heavy stub tail: three plates with magma in the seams, ridge spikes, and a rocky knob at the end
    with b.at(bone='tail'):
        b.loft(along_y(TAIL), BASALT, m=SPINE_M,
               band=lambda i, k: ASH_DK if k == 5 else (RUST_DK if k in (0, 1, 2) else BASALT))
        for y in (3.65, 4.24):
            phis = [-1.3] + [math.pi / 8 + k * math.pi / 4 for k in range(-2, 2)] + [1.3]
            glow_strip(b, [[facet(TAIL, y - 0.06, ph, -0.03), facet(TAIL, y - 0.04, ph, 0.05),
                            facet(TAIL, y + 0.04, ph, 0.05), facet(TAIL, y + 0.06, ph, -0.03)] for ph in phis])
        for (y0, y1, ridge, col), (sy, h) in zip(((2.98, 3.6, 0.30, CHAR), (3.7, 4.19, 0.26, BASALT), (4.29, 4.62, 0.18, CHAR)),
                                                ((3.28, 0.42), (3.93, 0.32), (None, 0))):
            pts = []
            for iy, y in enumerate((y0, (y0 + y1) / 2, y1)):
                for ip, ph in enumerate((-1.55, 0.0, 1.55)):
                    pts.append(ring_pt(TAIL, y, ph, 1.0, ridge if (iy, ip) == (1, 1) else (0.13 if ip == 1 else 0.09)))
            for y in (y0, y1):
                for ph in (-1.55, 1.55):
                    pts.append(ring_pt(TAIL, y, ph, 0.7))
            b.hull(pts, rocky(col, ash=ASH_DK, mid=col))
            if sy:
                zc, _, hh = ring_at(TAIL, sy)
                z = zc + hh + ridge * 0.6
                b.hull([(ex * 0.15, sy + ey * 0.18, z - 0.12) for ex in (-1, 1) for ey in (-1, 1)] + [(0, sy + 0.25, z + h)],
                       rocky(BASALT))
        b.hull([Vector((x, y, z)) for x, y, z in ((0.36, 4.33, 1.68), (-0.38, 4.38, 1.64), (0.3, 4.43, 2.05), (-0.27, 4.48, 2.01),
                                                  (0.32, 4.8, 1.56), (-0.3, 4.84, 1.54), (0.22, 4.88, 1.87), (-0.2, 4.9, 1.85),
                                                  (0.0, 4.58, 2.16), (0.0, 4.98, 1.68), (0.05, 4.53, 1.32), (-0.05, 4.83, 1.35))],
               rocky(BASALT))

    # ------------------------------------------------ neck and head
    with b.at(bone='neck'):
        b.loft(along_y([(-3.0, 3.22, 0.5, 0.5), (-2.75, 3.38, 0.62, 0.6), (-2.3, 3.55, 0.66, 0.66)]), RUST_DK, m=SPINE_M,
               band=lambda i, k: BASALT if k in (4, 5, 6) else RUST_DK)
        b.hull([(sx * 0.5, y, 3.6) for sx in (-1, 1) for y in (-2.45, -2.95)] + [(0, -2.7, 4.12), (0, -2.45, 4.05),
               (0, -2.95, 3.85)], rocky(CHAR))       # nape plate
    with b.at(HEAD_M, bone='head'):
        skull = b.hull([(sx * x, y, z) for sx in (-1, 1) for x, y, z in
                        ((0.48, 0.35, -0.15), (0.45, 0.35, 0.42), (0.52, -0.1, -0.15), (0.5, -0.15, 0.4), (0.34, -0.62, -0.15),
                         (0.3, -0.66, 0.12))] + [(0, 0.2, 0.58), (0, -0.35, 0.5)],
                       lambda f: MOUTH if f.normal.z < -0.7 else rocky(BASALT)(f))
        # the palate: the whole roof of the mouth is a recessed furnace, ringed by dark gums
        b.inset(skull.where(lambda f: f.normal.z < -0.7), 0.06, -0.05, inner=AMBER, rim=MOUTH, inner_mat='glow_amber')
        # the throat: a glowing mound at the back of the mouth, hidden in the closed head
        b.ball((0, 0.1, -0.15), 1.0, AMBER_LT, sides=6, rings=3, squash=(0.3, 0.27, 0.11), mat='glow_amber')
        for x, y in ((0.0, -0.57), (0.16, -0.57), (0.29, -0.53), (0.37, -0.36), (0.40, -0.13)):        # upper teeth
            for sx in ((-1, 1) if x else (1,)):
                cone(b, (sx * x, y, -0.11), (sx * 0.1, -0.15, -1.0), 0.05 if x else 0.045, 0.13 + 0.03 * (y < -0.5), ASH,
                     sides=4)
        b.hull([(sx * x, y, z) for sx in (-1, 1) for x, y, z in
                ((0.58, -0.5, 0.24), (0.5, -0.66, 0.34), (0.47, -0.28, 0.5), (0.34, -0.47, 0.14))]
               + [(0, -0.6, 0.42), (0, -0.28, 0.6)], rocky(CHAR))                            # heavy brow
        for s in (-1, 1):
            b.box((s * 0.4, -0.5, 0.15), (0.16, 0.12, 0.08), AMBER_LT, mat='glow_amber', rot=Rz(-s * 0.3))   # eyes
            cone(b, (s * 0.22, 0.12, 0.42), (s * 0.25, 0.8, 0.55), 0.11, 0.5, ASH)                          # back horns
        with b.at(bone='jaw'):
            # the jaw's top slopes down to the front, so a closed mouth keeps a thin glowing slit between the teeth
            jaw = b.hull([(sx * x, y, z) for sx in (-1, 1) for x, y, z in
                          ((0.46, 0.38, -0.06), (0.34, -0.64, jaw_top(-0.64)), (0.44, 0.3, -0.42), (0.38, -0.3, -0.56),
                           (0.3, -0.72, -0.42))] + [(0, -0.8, -0.3)],
                         lambda f: MOUTH if f.normal.z > 0.7 else rocky(RUST_DK)(f))
            b.inset(jaw.where(lambda f: f.normal.z > 0.7), 0.055, -0.04, inner=AMBER, rim=MOUTH, inner_mat='glow_amber')
            for x, y in ((0.08, -0.6), (0.22, -0.59), (0.32, -0.4), (0.36, -0.12)):                        # lower teeth
                for sx in (-1, 1):
                    cone(b, (sx * x, y, jaw_top(y) - 0.03), (sx * 0.08, -0.1, 1.0), 0.05, 0.13, ASH, sides=4)
            for s in (-1, 1):
                cone(b, (s * 0.3, -0.64, -0.25), (s * 0.15, -0.2, 1.0), 0.09, 0.52, ASH)                    # tusks

    # ------------------------------------------------ limbs
    for p, s, n in limb_names():
        up, lo, end = bones_of(p, n)
        hip, knee, ank, Ft, Fs = REST[n]
        out = Vector((s, 0, 0))
        if p == 1:
            # clavicle: the huge shoulder hump
            S = hip
            with b.at(bone='clavicle.' + n[0]):
                b.hull([S + Vector((s * dx, dy, dz)) for dx, dy, dz in
                        ((0.1, 0, 1.0), (0.2, -0.85, 0.62), (0.2, 0.8, 0.55), (0.85, 0, 0.35), (0.7, -0.6, 0.1),
                         (0.7, 0.6, 0.1), (-0.75, 0, 0.55), (-0.6, -0.6, -0.2), (-0.6, 0.6, -0.2), (0.5, 0, 0.75))],
                       rocky(CHAR))
                for i, (dx, dy, h) in enumerate(((0.25, -0.3, 0.55), (0.45, 0.25, 0.42), (0.0, 0.35, 0.35))):
                    c = S + Vector((s * dx, dy, 0.82))
                    if s > 0 and i == 0:
                        # the left front spike is snapped off; magma still glows in the break
                        b.hull([c + Vector((ex, ey, 0)) for ex in (-0.16, 0.16) for ey in (-0.16, 0.16)]
                               + [c + Vector(q) for q in ((-0.13, -0.12, 0.33), (0.12, -0.13, 0.26), (0.13, 0.12, 0.17),
                                                          (-0.12, 0.13, 0.24), (0.02, 0.0, 0.27))], rocky(BASALT))
                        b.hull([c + Vector(q) for q in ((-0.08, -0.06, 0.1), (0.08, -0.06, 0.1), (0.0, 0.09, 0.1),
                                                        (-0.07, -0.05, 0.33), (0.07, -0.04, 0.3), (0.0, 0.08, 0.28),
                                                        (0.02, 0.0, 0.32))],
                               AMBER, mat='glow_amber')
                    elif s < 0 and i == 1:
                        continue                                  # buried under the crust
                    else:
                        b.hull([c + Vector((ex, ey, 0)) for ex in (-0.13, 0.13) for ey in (-0.13, 0.13)]
                               + [c + Vector((s * 0.12, 0.1, h))], rocky(BASALT))
                if s > 0:
                    limb_crack(b, S + Vector((0, -0.9, 0.2)), S + Vector((0, 0.85, 0.2)), 0.15, 0.85,
                               Vector((s * 0.5, 0, 1)), 0.0, 0.45, 0.72)
                else:
                    # the right shoulder: a big crust of cooled lava has run over it and set, in flat lobes
                    # draped down the hump's outer slope and front, each tilted to lie on it
                    for (dx, dy, dz), (rx, ry, rz), tilt, roll in (
                            ((0.4, 0.05, 0.86), (0.52, 0.72, 0.17), 0.45, 0.0),
                            ((0.7, -0.2, 0.52), (0.34, 0.62, 0.16), 0.85, 0.1),
                            ((0.78, 0.36, 0.2), (0.27, 0.44, 0.15), 1.15, -0.2),
                            ((0.6, -0.72, 0.3), (0.3, 0.3, 0.15), 0.9, 0.55),
                            ((0.15, 0.6, 0.72), (0.3, 0.32, 0.15), 0.3, -0.4),
                            ((0.3, -0.68, 0.64), (0.34, 0.26, 0.14), 0.25, 0.8)):
                        b.rock((0, 0, 0), (rx, ry, rz), npts=18, flat=1.0, side=CRUST, top=ASH, under=CRUST_DK,
                               m=T(S + Vector((s * dx, dy, dz))) @ Ry(s * tilt) @ Rx(roll))
            with b.at(T(hip) @ Ft @ CANON.inverted(), bone=up):
                b.ball((0, 0, 0), 0.64, RUST_DK, sides=8, rings=4)
                b.loft([(0, 0, -L1[p] + 0.1, 0.44, 0.46), (0, 0, -L1[p] * 0.55, 0.58, 0.6), (0, 0, -0.2, 0.55, 0.55),
                        (0, 0, 0.25, 0.4, 0.4)], RUST_DK, band=lambda i, k: BASALT if k % 2 else RUST_DK)
            with b.at(bone=up):
                limb_plate(b, hip, knee, 0.2, 0.8, out + Vector((0, 0.3, 0.3)), -1.0, 1.0, 0.3, 0.66, rocky(CHAR))
            with b.at(T(knee) @ Fs @ CANON.inverted(), bone=lo):
                b.ball((0, 0, 0), 0.5, BASALT, sides=8, rings=4)
                b.loft([(0, 0, -L2[p] + 0.05, 0.44, 0.46), (0, 0, -L2[p] * 0.45, 0.6, 0.62), (0, 0, -0.1, 0.48, 0.5),
                        (0, 0, 0.3, 0.36, 0.36)], RUST_DK, band=lambda i, k: BASALT if k % 2 else RUST_DK)
            with b.at(bone=lo):
                fw = Vector((s * 0.6, -1.0, 0.0))
                limb_plate(b, knee, ank, 0.12, 0.52, fw, -1.25, -0.08, 0.32, 0.68, rocky(CHAR))
                limb_plate(b, knee, ank, 0.12, 0.52, fw, 0.08, 1.25, 0.32, 0.68, rocky(BASALT))
                limb_plate(b, knee, ank, 0.58, 0.9, fw, -0.9, 0.9, 0.32, 0.62, rocky(CHAR))
                limb_crack(b, knee, ank, 0.14, 0.5, fw, 0.0, 0.4, 0.66)
            with b.at(T(ank), bone=end):
                b.ball((0, 0, 0), 0.46, RUST_DK, sides=8, rings=4)
                b.box((0, 0.0, -ANKLE[p] + 0.4), (1.2, 0.9, 0.8), rocky(CHAR), bevel=0.09, taper=(0.88, 0.85))
                b.box((0, -0.05, -0.12), (0.85, 0.65, 0.3), rocky(BASALT), bevel=0.06)
                for k, dx in enumerate((-0.42, -0.14, 0.14, 0.42)):
                    b.box((dx, -0.38, -ANKLE[p] + 0.16), (0.27, 0.36, 0.32), ASH if k % 2 else ASH_DK, bevel=0.04)
                b.box((s * 0.6, -0.15, -ANKLE[p] + 0.3), (0.28, 0.4, 0.36), ASH_DK, bevel=0.04, rot=Rz(s * 0.4))  # thumb
        else:
            with b.at(T(hip) @ Ft @ CANON.inverted(), bone=up):
                b.loft([(0, 0, -L1[p] + 0.05, 0.42, 0.44), (0, 0, -L1[p] * 0.5, 0.52, 0.54), (0, 0, 0.2, 0.5, 0.5)],
                       RUST_DK, band=lambda i, k: BASALT if k % 2 else RUST_DK)
            with b.at(bone=up):
                limb_plate(b, hip, knee, 0.25, 0.85, out, -1.0, 1.0, 0.25, 0.6, rocky(CHAR))
                if p == 2:
                    limb_crack(b, hip, knee, 0.3, 0.8, out, 1.05, 0.3, 0.55)
            with b.at(T(knee) @ Fs @ CANON.inverted(), bone=lo):
                b.ball((0, 0, 0), 0.46, BASALT, sides=8, rings=4)
                b.loft([(0, 0, -L2[p] + 0.05, 0.36, 0.38), (0, 0, -L2[p] * 0.5, 0.42, 0.44), (0, 0, 0.0, 0.42, 0.42)],
                       RUST_DK, band=lambda i, k: BASALT if k % 2 else RUST_DK)
            with b.at(bone=lo):
                limb_plate(b, knee, ank, 0.12, 0.75, Vector((s * 0.4, -1, 0)), -1.0, 1.0, 0.22, 0.5, rocky(CHAR))
            with b.at(T(ank), bone=end):
                b.ball((0, 0, 0), 0.34, RUST_DK, sides=8, rings=4)
                b.loft([(0, 0.02, -ANKLE[p], 0.56, 0.54), (0, 0.0, -ANKLE[p] + 0.24, 0.54, 0.52), (0, 0.04, 0.12, 0.38, 0.38)],
                       rocky(CHAR), band=lambda i, k: ASH_DK if i == 1 and k in (1, 2, 3) else None)
                for dx in (-0.3, 0.0, 0.3):
                    b.hull([(dx + ex, -0.4, z) for ex in (-0.1, 0.1) for z in (-ANKLE[p], -ANKLE[p] + 0.2)]
                           + [(dx * 1.15, -TOE[p], -ANKLE[p]), (dx * 1.1, -TOE[p] + 0.06, -ANKLE[p] + 0.12)], ASH)
    mesh = b.finish(collection, ao=0.7, fade=0.22)

    bones = [
        ('root', (0, 0, 0), (0, 0.6, 0), None),
        ('spine', (0, 0.8, 2.75), (0, -0.8, 3.15), 'root'),
        ('chest', (0, -0.8, 3.15), (0, -2.45, 3.5), 'spine'),
        ('hips', (0, 0.8, 2.75), (0, 2.8, 2.3), 'spine'),
        ('tail', (0, 2.8, 2.3), (0, 4.0, 1.78), 'hips'),
        ('neck', NECK_P, HEAD_P, 'chest'),
        ('head', HEAD_P, HEAD_P + Vector((0, -0.7, 0)), 'neck'),
        ('jaw', HEAD_M @ JAW_P, HEAD_M @ Vector((0, -0.72, -0.4)), 'head'),
    ]
    for s, S_ in ((1, 'L'), (-1, 'R')):
        bones.append(('clavicle.' + S_, (s * 0.45, PAIRS[1], HIP_Z[1]), (s * HIP_X[1], PAIRS[1], HIP_Z[1]), 'chest'))
    for p, s, n in limb_names():
        up, lo, end = bones_of(p, n)
        hip, knee, ank, _, _ = REST[n]
        bones += [(up, hip, knee, parent_of(p, n)), (lo, knee, ank, up),
                  (end, ank, ank + Vector((0, -TOE[p], -ANKLE[p] + 0.05)), lo)]
    arm = kit.make_armature('ColossusRig', bones, collection)
    kit.skin(mesh, arm)
    return arm, mesh


# =============================================================== animation

WALK = dict(frames=40, stride=1.30, duty=0.65, drop=0.06, push=math.radians(26))
WALK['speed'] = WALK['stride'] / (WALK['duty'] * WALK['frames'] / FPS)
PHASE = {'L3': 0.0, 'L2': 0.30, 'L1': 0.60, 'R3': 0.5, 'R2': 0.80, 'R1': 0.10}


def foot_state(phase, p, w=WALK):
    S, duty, B = w['stride'], w['duty'], w['push']
    toe, az = TOE[p], ANKLE[p]

    def stance(u):
        fa = S / 2 * (1 - 2 * u)
        if u > 0.72:
            q = -B * kit.smooth((u - 0.72) / 0.28) ** 1.2
            x, z = -toe, az
            return (fa + toe + x * math.cos(q) - z * math.sin(q), x * math.sin(q) + z * math.cos(q)), q, ('toe', fa + toe)
        return (fa, az), 0.0, ('flat', fa + toe)
    phase %= 1.0
    if phase < duty:
        return stance(phase / duty)
    v = (phase - duty) / (1 - duty)
    (f0, z0), p0, _ = stance(1.0)
    (f1, z1), p1, _ = stance(0.0)
    e = kit.smooth(v)
    return (f0 + (f1 - f0) * e, z0 + (z1 - z0) * e + LIFT[p] * math.sin(math.pi * v) ** 1.4), \
        p0 + (p1 - p0) * kit.smooth(v ** 0.7) + 0.12 * math.sin(math.pi * v), None


def limbs(rig, pose, targets, label=''):
    """targets: name -> (ankle, pitch, pole or None, follow). follow 1 = hand/foot carries on the lower limb's line."""
    world = rig.fk(pose)
    for p, s, n in limb_names():
        tg = targets[n]
        ankle, pitch, pole = tg[:3]
        follow = tg[3] if len(tg) > 3 else 0.0
        up, lo, end = bones_of(p, n)
        _, _, _, Ft0, Fs0 = REST[n]
        hip = world[up].translation
        _, _, Ft, Fs, ok = solve_leg(hip, ankle, pole if pole is not None else rest_pole(p, s), L1[p], L2[p])
        Wt, Ws = Ft @ Ft0.inverted(), Fs @ Fs0.inverted()
        Wf = kit.swing(pitch)
        if follow > 0:
            Wf = Wf.to_quaternion().slerp(Ws.to_quaternion(), follow).to_matrix().to_4x4()
        pose[up] = (rig.delta(world, parent_of(p, n)).inverted() @ Wt, None)
        pose[lo] = (Wt.inverted() @ Ws, None)
        pose[end] = (Ws.inverted() @ Wf, None)
        if not ok:
            print('  limb %s overstretched in %s' % (n, label))
    return pose


def planted():
    return {n: (stance_target(p, s), 0.0, None) for p, s, n in limb_names()}


def clav(pose, lift, back=0.0):
    """Shoulder roll: lift raises the shoulders, back pulls them backward (per side tuples or floats)."""
    for s, S_ in ((1, 'L'), (-1, 'R')):
        l = lift[0 if s > 0 else 1] if isinstance(lift, tuple) else lift
        bk = back[0 if s > 0 else 1] if isinstance(back, tuple) else back
        pose['clavicle.' + S_] = (Ry(-s * l) @ Rz(s * bk), None)


def idle_pose(rig, t):
    a = 2 * math.pi * t
    br = math.sin(2 * a)
    ro = 2 * a - 0.9
    pose = {
        'spine': (Rx(-0.012 * br), Vector((0, 0, 0.05 * br))),
        'chest': (Rx(-0.035 * br), None),
        'hips': (Rx(0.012 * br), None),
        'neck': (Rz(0.10 * math.sin(a)) @ Rx(0.03 * br), None),
        'head': (Rz(0.12 * math.sin(a - 0.5)) @ Rx(0.02 * math.sin(2 * a + 1.0)), None),
        'jaw': (Rx(0.05 + 0.05 * math.sin(2 * a + math.pi)), None),
        'tail': (Rz(0.08 * math.sin(a)) @ Rx(0.02 * br), None),
    }
    clav(pose, 0.05 * math.sin(ro), 0.04 * math.cos(ro))
    return limbs(rig, pose, planted(), 'Idle')


def walk_pose(rig, t, w=WALK):
    a = 2 * math.pi * t
    pose = {
        'spine': (Ry(0.035 * math.sin(a)) @ Rx(0.015 * math.sin(2 * a + 0.3)),
                  Vector((0.05 * math.sin(a), 0, -w['drop'] + 0.04 * math.cos(2 * a + 0.6)))),
        'chest': (Rz(0.06 * math.sin(a + 0.4)) @ Ry(-0.03 * math.sin(a)), None),
        'hips': (Rz(-0.05 * math.sin(a + 0.4)), None),
        'neck': (Rz(-0.05 * math.sin(a + 0.4)) @ Rx(0.03 * math.sin(2 * a - 0.5)), None),
        'head': (Rz(-0.02 * math.sin(a - 0.3)) @ Rx(0.03 * math.sin(2 * a - 1.2)), None),
        'jaw': (Rx(0.04 + 0.03 * math.sin(2 * a)), None),
        'tail': (Rz(0.12 * math.sin(a - 0.9)), None),
    }
    # each shoulder rises while its arm swings forward
    clav(pose, (0.09 * math.cos(a - 2 * math.pi * 0.22), 0.09 * math.cos(a - 2 * math.pi * 0.72)),
         (0.05 * math.sin(a - 2 * math.pi * 0.22), 0.05 * math.sin(a - 2 * math.pi * 0.72)))
    tg = {}
    for p, s, n in limb_names():
        (f, z), pitch, _ = foot_state(t + PHASE[n], p, w)
        tg[n] = (Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p] - f, z)), pitch, None)
    return limbs(rig, pose, tg, 'Walk')


def curve(t, pts):
    """Interpolation through (time, value[, ease]) points; ease of the segment ending at a point:
    's' smooth (default), 'i' accelerate into it, 'o' decelerate into it."""
    if t <= pts[0][0]:
        return pts[0][1]
    for a, b in zip(pts, pts[1:]):
        t0, v0, t1, v1 = a[0], a[1], b[0], b[1]
        if t <= t1:
            u = max(0.0, min(1.0, (t - t0) / (t1 - t0)))
            e = b[2] if len(b) > 2 else 's'
            k = u * u if e == 'i' else (1 - (1 - u) ** 2 if e == 'o' else kit.smooth(u))
            return v0 + (v1 - v0) * k
    return pts[-1][1]


def arc(sh, a, b, k):
    """Move between two points as seen from the shoulder: direction and reach blend separately, so fists swing."""
    va, vb = a - sh, b - sh
    d = va.normalized().lerp(vb.normalized(), k)
    if d.length < 1e-4:
        d = va.normalized()
    return sh + d.normalized() * (va.length + (vb.length - va.length) * k)


def body_rear(pose, pitch, lift, chest=0.0):
    """Rear the front up about the spine root; the hips counter-rotate so the back legs stay put."""
    pose['spine'] = (Rx(pitch), Vector((0, 0, lift)))
    pose['hips'] = (Rx(-pitch), None)
    pose['chest'] = (Rx(chest), None)


POUND_N = 38
POUND_STRIKE = 24        # frame index (from 0) of the impact: 1.0 s


def pound_pose(rig, t):
    ts = t * POUND_N / FPS
    pitch = curve(ts, [(0, 0), (0.1, 0.02), (0.6, -0.30), (0.82, -0.34), (1.0, 0.14, 'i'), (1.2, 0.12), (1.583, 0)])
    lift = curve(ts, [(0, 0), (0.6, 0.03), (0.82, 0.05), (1.0, -0.25, 'i'), (1.2, -0.2), (1.583, 0)])
    pose = {
        'neck': (Rx(curve(ts, [(0, 0), (0.6, -0.12), (0.82, -0.16), (1.0, 0.22, 'i'), (1.25, 0.15), (1.583, 0)])), None),
        'head': (Rx(curve(ts, [(0, 0), (0.6, -0.15), (1.0, 0.1, 'i'), (1.583, 0)])), None),
        'jaw': (Rx(curve(ts, [(0, 0), (0.6, 0.3), (0.82, 0.35), (1.0, 0.55, 'i'), (1.3, 0.4), (1.583, 0)])), None),
        'tail': (Rx(curve(ts, [(0, 0), (0.7, 0.12), (1.0, -0.1, 'i'), (1.583, 0)])), None),
    }
    body_rear(pose, pitch, lift, chest=pitch * 0.3)
    up = curve(ts, [(0, 0), (0.6, 0.12), (0.82, 0.16), (1.0, -0.06, 'i'), (1.583, 0)])
    clav(pose, up)
    world = rig.fk(pose)
    tg = {}
    for p, s, n in limb_names():
        if p != 1:
            tg[n] = (stance_target(p, s), 0.0, None)
            continue
        sh = world['upper_arm.' + n[0]].translation
        P0 = stance_target(p, s)
        O = sh + Vector((s * 0.35, 0.55, 3.0))
        I = Vector((s * 1.2, -3.75, ANKLE[p]))
        pole_rest, pole_up = rest_pole(p, s), Vector((s * 1.0, 0.3, 0.0))
        if ts < 0.82:
            k = curve(ts, [(0, 0), (0.1, 0), (0.6, 1.0), (0.82, 1.0)])
            pos, fol = arc(sh, P0, O, k), k
            pole = pole_rest.lerp(pole_up, k)
        elif ts < 1.0:
            k = curve(ts, [(0.82, 0), (1.0, 1.0, 'i')])
            pos, fol = arc(sh, O, I, k), 1 - k
            pole = pole_up.lerp(pole_rest, k)
        else:
            k = curve(ts, [(1.0, 0), (1.2, 0), (1.583, 1.0)])
            pos, fol, pole = I.lerp(P0, k), 0.0, pole_rest
            pos.z += 0.3 * math.sin(math.pi * k)
        tg[n] = (pos, 0.0, pole, fol)
    return limbs(rig, pose, tg, 'Pound')


BREATH_N = 48
BREATH_OPEN = (19, 39)   # frame indices: jaw held wide open, aimed along -Y
JAW_WIDE = 0.85


def breath_pose(rig, t):
    ts = t * BREATH_N / FPS
    s0, s1 = BREATH_OPEN[0] / FPS, BREATH_OPEN[1] / FPS
    jaw = curve(ts, [(0, 0), (0.3, 0.08), (0.65, 0.15), (s0, JAW_WIDE, 'o'), (s1, JAW_WIDE), (2.0, 0.0)])
    trem = 0.015 * math.sin(ts * 40) if s0 <= ts <= s1 else 0.0
    pose = {
        'neck': (Rx(curve(ts, [(0, 0), (0.65, -0.32), (s0, 0.12, 'o'), (s1, 0.12), (2.0, 0)]) + trem), None),
        'jaw': (Rx(jaw), None),
        'tail': (Rx(curve(ts, [(0, 0), (0.65, 0.1), (s0, -0.05), (s1, -0.05), (2.0, 0)])), None),
    }
    body_rear(pose, curve(ts, [(0, 0), (0.65, -0.10), (s0, 0.06, 'o'), (s1, 0.05), (2.0, 0)]),
              curve(ts, [(0, 0), (0.65, 0.0), (s0, -0.08, 'o'), (s1, -0.07), (2.0, 0)]),
              chest=curve(ts, [(0, 0), (0.65, -0.06), (s0, 0.03), (s1, 0.03), (2.0, 0)]))
    clav(pose, curve(ts, [(0, 0), (0.65, 0.04), (s0, -0.03), (s1, -0.03), (2.0, 0)]))
    # head in world axes: reared up in the wind-up; while breathing, tilted up by half the jaw so the
    # middle of the open mouth points straight along -Y
    hw = curve(ts, [(0, 0), (0.65, -0.5), (s0, -JAW_WIDE / 2, 'o'), (s1, -JAW_WIDE / 2), (2.0, 0)])
    world = rig.fk(pose)
    pose['head'] = (rig.delta(world, 'neck').inverted() @ Rx(hw), None)
    return limbs(rig, pose, planted(), 'Breath')


ROAR_N = 38


def roar_pose(rig, t):
    ts = t * ROAR_N / FPS
    pitch = curve(ts, [(0, 0), (0.5, -0.30), (1.15, -0.32), (1.583, 0)])
    lift = curve(ts, [(0, 0), (0.5, 0.04), (1.15, 0.05), (1.583, 0)])
    shake = math.sin(ts * 30) * math.sin(math.pi * max(0.0, min(1.0, (ts - 0.45) / 0.8)))
    pose = {
        'neck': (Rx(curve(ts, [(0, 0), (0.5, -0.28), (1.15, -0.25), (1.583, 0)])), None),
        'head': (Rz(0.05 * shake) @ Rx(curve(ts, [(0, 0), (0.5, -0.2), (1.15, -0.18), (1.583, 0)])), None),
        'jaw': (Rx(curve(ts, [(0, 0), (0.3, 0.15), (0.55, 0.9, 'o'), (1.15, 0.85), (1.45, 0.05), (1.583, 0)])), None),
        'tail': (Rx(curve(ts, [(0, 0), (0.5, 0.15), (1.15, 0.15), (1.583, 0)])), None),
    }
    body_rear(pose, pitch, lift, chest=pitch * 0.25 + 0.01 * shake)
    clav(pose, curve(ts, [(0, 0), (0.5, 0.14), (1.15, 0.14), (1.583, 0)]))
    world = rig.fk(pose)
    tg = {}
    k = curve(ts, [(0, 0), (0.08, 0), (0.5, 1.0), (1.15, 1.0), (1.583, 0)])
    for p, s, n in limb_names():
        if p != 1:
            tg[n] = (stance_target(p, s), 0.0, None)
            continue
        sh = world['upper_arm.' + n[0]].translation
        side = sh + Vector((s * 1.5, -1.0, -1.5))
        tg[n] = (arc(sh, stance_target(p, s), side, k), 0.0, rest_pole(p, s).lerp(Vector((s * 0.6, 1.0, -0.4)), k), 0.6 * k)
    return limbs(rig, pose, tg, 'Roar')


DEATH_N = 60
DEATH = dict(drop=-1.62, pitch=0.06, hips=-0.06, chest=0.0, tail=0.19)


def death_pose(rig, t):
    ts = t * DEATH_N / FPS
    fall = curve(ts, [(0, 0), (0.55, 0), (1.45, 1.0, 'i'), (1.65, 0.96), (1.85, 1.0)])
    pitch = curve(ts, [(0, 0), (0.5, -0.07), (1.45, DEATH['pitch'], 'i'), (1.65, DEATH['pitch'] - 0.03), (1.85, DEATH['pitch'])])
    lift = curve(ts, [(0, 0), (0.5, 0.03), (0.55, 0.03)]) * (1 - fall) + DEATH['drop'] * fall
    roll = 0.06 * kit.smooth((ts - 0.6) / 1.2)
    pose = {
        'spine': (Ry(roll) @ Rx(pitch), Vector((0.05 * fall, 0, lift))),
        'hips': (Rx(DEATH['hips'] * fall - pitch * (1 - fall)), None),
        'chest': (Rx(DEATH['chest'] * fall), None),
        'neck': (Rz(0.15 * kit.smooth((ts - 1.5) / 0.8)) @
                 Rx(curve(ts, [(0, 0), (0.5, -0.35), (1.45, 0.1), (2.2, 0.68)])), None),
        'head': (Ry(0.25 * kit.smooth((ts - 1.6) / 0.7)) @ Rx(curve(ts, [(0, 0), (0.5, -0.2), (1.45, 0.0), (2.2, 0.15)])), None),
        'jaw': (Rx(curve(ts, [(0, 0), (0.45, 0.75, 'o'), (1.3, 0.5), (2.2, 0.3)])), None),
        # the heavy tail is flung up as the body drops, then settles flat on the ground
        'tail': (Rx(curve(ts, [(0, 0), (0.6, 0.15), (1.45, DEATH['tail'] + 0.08), (1.85, DEATH['tail'] - 0.02),
                               (2.2, DEATH['tail'])])), None),
    }
    clav(pose, curve(ts, [(0, 0), (0.5, 0.04), (1.45, -0.05)]))
    world = rig.fk(pose)
    tg = {}
    k = fall ** 2
    for p, s, n in limb_names():
        g = stance_target(p, s)
        if p == 1:
            dst = Vector((s * 2.3, -3.1, ANKLE[p]))
            pos = g.lerp(dst, k)
            pos.z += 0.25 * math.sin(math.pi * k)
            pole = rest_pole(p, s).lerp(Vector((s * 1.0, 0.6, 0.7)), k)
            tg[n] = (pos, 0.0, pole)
        else:
            pos = g + Vector((s * 0.85, 0.5 if p == 3 else -0.1, 0)) * k
            pole = rest_pole(p, s).lerp(Vector((s * 1.0, -0.3, 0.9)), k)
            tg[n] = (pos, 0.0, pole)
    return limbs(rig, pose, tg, 'Death')


def animate(arm):
    rig = kit.Rig(arm)
    arm.animation_data_create()
    actions = {}
    for name, n, fn in (('Idle', 96, lambda t: idle_pose(rig, t)),
                        ('Pound', POUND_N, lambda t: pound_pose(rig, t)),
                        ('Breath', BREATH_N, lambda t: breath_pose(rig, t)),
                        ('Roar', ROAR_N, lambda t: roar_pose(rig, t)),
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
        for p, s, name in limb_names():
            end = bones_of(p, name)[2]
            M = ev.pose.bones[end].matrix @ rig.rest[end].inverted()
            x, y = s * FOOT_X[p], PAIRS[p] + BIAS[p]
            toe = M @ Vector((x, y - TOE[p], 0))
            heel = M @ Vector((x, y + HEEL[p], 0))
            worst_sink = max(worst_sink, -toe.z, -heel.z)
            _, _, contact = foot_state(fr / n + PHASE[name], p)
            if contact:
                worst_slide = max(worst_slide, abs((y - toe.y) - contact[1]), abs(toe.z))
    return worst_slide * 100, worst_sink * 100


POSE_SHOTS = [('Pound', 0.5), ('Breath', 0.7), ('Roar', 0.55), ('Death', 1.0)]
