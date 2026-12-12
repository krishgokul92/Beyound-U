# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Scrapjaw: the hunter of Earth. A six-legged ambusher of the ruins that folds itself into what looks like a
heap of rusty scrap (overlapping plates of bent sheet steel, I-beam stubs, a lump of concrete with rebar
sticking out), then unfolds and runs you down. A broad front plate hides a wide jaw of blunt teeth and two
small amber eyes; the plates on its thighs lift with its legs when it stands and close over them when it
folds; the front pair of legs ends in heavy pincer hooks.
Rig, Folded, Unfold, Fold, Idle, Walk, Run, Attack and Death.

On its own it builds, checks (integrity.py on the rest pose and every frame of every clip, foot slide,
ground contact, sizes), exports and renders:
    blender -b --factory-startup -P scrapjaw.py -- [steps] [nocopy]
steps: any of check glb views sil walk poses (default: all of them). Scrapjaw.glb and scrapjaw.blend go to
art/models, a copy of the GLB to game/public/models (unless nocopy), renders to art/renders/scrapjaw.
It is also a model module like the other creatures: review.py -- scrapjaw <out_dir>, integrity.py -- scrapjaw."""
import math
import os
import shutil
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import kit
from kit import Rx, Ry, Rz, T

RUST, RUST_LT, RUST_DK = '#9A4E30', '#C0703F', '#5E3030'
STEEL, STEEL_DK, DUST, CONC_LT = '#7E7470', '#5E5560', '#A89A88', '#C8BBA6'
PLUM, MOUTH, TOOTH, AMBER = '#2E2230', '#3A1E2E', '#CDB79E', '#FFB53A'

PAIRS = {1: -0.40, 2: 0.0, 3: 0.40}           # leg pair -> hip Y (1 = front)
HIP_X = {1: 0.24, 2: 0.27, 3: 0.24}
FOOT_X = {1: 0.66, 2: 0.78, 3: 0.70}
BIAS = {1: -0.20, 2: 0.0, 3: 0.20}            # foot Y relative to its hip
POLE_Y = {1: -0.10, 2: 0.0, 3: 0.12}          # which way each knee leans
HIP_Z, ANKLE_Z = 0.54, 0.09
L1, L2 = 0.42, 0.56
TOE, HEEL = 0.15, 0.08
PARENT = {1: 'chest', 2: 'spine', 3: 'hips'}
REVIEW = dict(size=2.6, target_z=0.42)

BODY = [  # Y, centre Z, half width, half height: the core under the plates
    (-0.70, 0.58, 0.14, 0.11), (-0.56, 0.60, 0.26, 0.18), (-0.30, 0.62, 0.31, 0.20), (0.0, 0.62, 0.32, 0.20),
    (0.30, 0.61, 0.30, 0.19), (0.54, 0.59, 0.24, 0.15), (0.70, 0.57, 0.13, 0.09)]
TH = 0.05                                     # sheet thickness of the back plates
HEAD_P = Vector((0, -0.64, 0.52))
HEAD_M = T(HEAD_P) @ Rx(0.10)                # head held low, nose down
SKULL = [  # head space: Y, centre Z, half width, half height
    (0.14, 0.0, 0.12, 0.08), (0.0, 0.01, 0.19, 0.10), (-0.14, 0.0, 0.22, 0.095), (-0.25, -0.01, 0.20, 0.075),
    (-0.31, -0.02, 0.15, 0.05)]
HEAD_PLATE = [  # head space: Y, ridge Z, crease drop, edge drop; the front plate, bent down into a lip
    (0.18, 0.175, 0.03, 0.10), (0.03, 0.215, 0.04, 0.12), (-0.15, 0.20, 0.05, 0.13), (-0.29, 0.15, 0.04, 0.11),
    (-0.37, 0.085, 0.02, 0.07)]
EYE = Vector((0.155, -0.27, 0.02))            # head space, x mirrored
JAW_P = Vector((0, 0.04, -0.05))              # jaw hinge, head space
JAW_REST = 0.30                               # the jaw hangs a little open at rest, the teeth showing
NECK_P = Vector((0, -0.42, 0.57))
NOSE = HEAD_M @ Vector((0, -0.34, 0.0))
SPINE_M = Rx(-math.pi / 2)                    # loft axis -> +Y; side 5 is the top, side 1 the belly


def along_y(rings):
    return [(0, -z, y, rx, rz) for (y, z, rx, rz) in rings]


def ring_at(rings, y):
    """Interpolated (centre Z, half width, half height) of a ring list at Y."""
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
    if k in (0, 1, 2):
        return PLUM
    if k in (3, 7):
        return RUST_DK
    return STEEL_DK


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


# ---------------------------------------------------------------- legs: 2 bones aimed with a pole

def _frame(u, n):
    e1 = u.normalized()
    e3 = e1.cross(n).normalized()
    return Matrix((e1, n, e3)).transposed().to_4x4()


CANON = _frame(Vector((0, 0, -1)), Vector((0, 1, 0)))       # a bone hanging straight down


def solve_leg(hip, ankle, pole):
    """Knee, reached ankle, thigh frame, shin frame, reachable."""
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
    return knee, ank, _frame(knee - hip, n), _frame(ank - knee, n), abs(L1 - L2) < d0 <= L1 + L2


def leg_names():
    for p in PAIRS:
        for s, S_ in ((1, 'L'), (-1, 'R')):
            yield p, s, S_ + str(p)


def rest_pole(p, s):
    return Vector((s * 0.75, POLE_Y[p], 1.0))


def rest_leg(p, s):
    hip = Vector((s * HIP_X[p], PAIRS[p], HIP_Z))
    ankle = Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p], ANKLE_Z))
    pole = rest_pole(p, s)
    knee, ank, Ft, Fs, _ = solve_leg(hip, ankle, pole)
    return hip, knee, ank, Ft, Fs, pole


REST = {n: rest_leg(p, s) for p, s, n in leg_names()}


# ---------------------------------------------------------------- shapes

def rod(b, p0, p1, r0, r1, color, sides=6, **kw):
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    rot = d.normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return b.loft([(0, 0, 0, r0, r0), (0, 0, d.length, r1, r1)], color, sides=sides, m=T(p0) @ rot, **kw)


def sheet(b, grid, th, top, under=RUST_DK, edge=RUST_DK, up=None, **kw):
    """Bent sheet steel, `th` thick: rows of points on its top surface (rows run front to back, the points
    of a row left to right; or give `up`, roughly which way the top faces). top(i, j) is the colour of the
    top of cell (i, j). One closed piece."""
    tb = bmesh.new()
    P = [[Vector(p) for p in row] for row in grid]
    nu, nv = len(P), len(P[0])
    sign = 1.0
    if up is not None:
        mid = (P[-1][nv // 2] - P[0][nv // 2]).cross(P[nu // 2][0] - P[nu // 2][-1])
        sign = -1.0 if mid.dot(Vector(up)) < 0 else 1.0

    def nrm(i, j):
        du = P[min(i + 1, nu - 1)][j] - P[max(i - 1, 0)][j]
        dv = P[i][min(j + 1, nv - 1)] - P[i][max(j - 1, 0)]
        return dv.cross(du).normalized() * sign
    Tv = [[tb.verts.new(P[i][j]) for j in range(nv)] for i in range(nu)]
    Bv = [[tb.verts.new(P[i][j] - nrm(i, j) * th) for j in range(nv)] for i in range(nu)]
    fc = {}
    for i in range(nu - 1):
        for j in range(nv - 1):
            fc[tb.faces.new((Tv[i][j], Tv[i][j + 1], Tv[i + 1][j + 1], Tv[i + 1][j]))] = top(i, j) if callable(top) else top
            fc[tb.faces.new((Bv[i][j], Bv[i + 1][j], Bv[i + 1][j + 1], Bv[i][j + 1]))] = under
    ring = ([(0, j) for j in range(nv)] + [(i, nv - 1) for i in range(1, nu)]
            + [(nu - 1, j) for j in range(nv - 2, -1, -1)] + [(i, 0) for i in range(nu - 2, 0, -1)])
    for (a, c), (d, e) in zip(ring, ring[1:] + ring[:1]):
        fc[tb.faces.new((Tv[a][c], Tv[d][e], Bv[d][e], Bv[a][c]))] = edge
    return b._done(tb, None, facecolors=fc, **kw)


def ibeam(b, pts, up=(0, 0, 1), w=0.15, d=0.17, tf=0.042, tw=0.04, cut=(0.0, 0.03),
          flange=RUST_LT, web=RUST_DK, end=RUST, **kw):
    """A stub of rolled-steel I-beam bent at each point of `pts`: two flanges and a web (its height towards
    `up`), the far end torch-cut on a slant. Segments overlap at the bends."""
    pts = [Vector(p) for p in pts]
    for i, (p0, p1) in enumerate(zip(pts, pts[1:])):
        z = (p1 - p0).normalized()
        y = Vector(up) - z * Vector(up).dot(z)
        y = y.normalized() if y.length > 1e-4 else z.orthogonal().normalized()
        x = y.cross(z)
        m = T(p0) @ Matrix((x, y, z)).transposed().to_4x4()
        a = -d * 0.45 if i > 0 else 0.0
        e = (p1 - p0).length + (d * 0.45 if i < len(pts) - 2 else 0.0)
        last = i == len(pts) - 2

        def tint(main, z=z, last=last):
            return lambda f: end if last and f.normal.dot(z) > 0.9 else main
        with b.at(m):
            for sy in (-1, 1):
                b.box((0, sy * (d / 2 - tf / 2), (a + e) / 2), (w, tf, e - a), tint(flange), slant=cut if last else (0, 0), **kw)
            b.box((0, 0, (a + e) / 2), (tw, d - 2 * tf + 0.02, e - a - 0.01), tint(web), slant=cut if last else (0, 0), **kw)


def plate_grid(b, y0, y1, w, left, right, lift=0.04, sink=0.035, yaw=0.0, jit=0.012):
    """Top surface of one back plate: 3 rows (front, middle, back) of 5 points (edge, crease, ridge, crease,
    edge). left/right: (crease x, crease drop, edge drop). The back lifts over the next plate."""
    rng = b.rng
    rows = []
    yc = (y0 + y1) / 2
    for y in (y0, yc, y1):
        u = (y - y0) / (y1 - y0)
        zr = top_z(y) + TH - sink + lift * u * u
        (xl, dl, el), (xr, dr, er) = left, right
        row = [(-w, el), (-xl, dl), (0.0, 0.0), (xr, dr), (w, er)]
        pts = []
        for k, (x, dz) in enumerate(row):
            jz = 0.0 if k == 2 else rng.uniform(-jit, jit)
            jx = 0.0 if k == 2 else rng.uniform(-jit, jit)
            px, py = x + jx, y - yc
            px, py = px * math.cos(yaw) - py * math.sin(yaw), px * math.sin(yaw) + py * math.cos(yaw)
            pts.append((px, py + yc, zr - dz + jz))
        rows.append(pts)
    return rows


# back plates, front to back: y0, y1, half width, left, right, lift at the back, yaw, top colours by column
PLATES = [
    (-0.52, -0.20, 0.40, (0.18, 0.05, 0.21), (0.20, 0.04, 0.19), 0.06, 0.0, (RUST, RUST_LT, RUST_LT, RUST_LT)),
    (-0.27, 0.07, 0.43, (0.20, 0.07, 0.27), (0.15, 0.03, 0.17), 0.05, 0.05, (RUST_DK, RUST_LT, DUST, RUST)),
    (0.00, 0.31, 0.42, (0.22, 0.04, 0.19), (0.21, 0.08, 0.26), 0.06, -0.03, (STEEL_DK, STEEL, STEEL, RUST_DK)),
    (0.24, 0.53, 0.40, (0.19, 0.05, 0.23), (0.18, 0.06, 0.21), 0.04, -0.07, (RUST, RUST_LT, RUST_LT, RUST_DK)),
    (0.46, 0.75, 0.33, (0.16, 0.06, 0.20), (0.17, 0.05, 0.22), -0.06, 0.04, (RUST, RUST_LT, RUST_LT, RUST)),
]
PLATE_DUST = {1: {(0, 2)}, 3: {(1, 1)}, 4: {(0, 2)}}


def build(collection):
    b = kit.Builder('Scrapjaw', seed=41)

    # ------------------------------------------------ core body, hidden under the plates
    body = b.loft(along_y(BODY), STEEL_DK, band=body_band, m=SPINE_M)
    b.weight(body, body_weights)

    # ------------------------------------------------ overlapping back plates of bent sheet steel
    for j, (y0, y1, w, left, right, lift, yaw, cols) in enumerate(PLATES):
        grid = plate_grid(b, y0, y1, w, left, right, lift=lift, yaw=yaw)
        dust = PLATE_DUST.get(j, set())
        part = sheet(b, grid, TH, lambda i, k, cols=cols, dust=dust: DUST if (i, k) in dust else cols[k], bone='spine')
        b.weight(part, body_weights)

    # ------------------------------------------------ I-beam stubs, a lump of concrete with rebar
    with b.at(bone='spine'):
        ibeam(b, [(0.03, -0.10, 0.70), (0.07, -0.05, 0.90), (0.27, 0.06, 0.955)], up=(1, -0.4, 0.2))
    with b.at(bone='hips'):
        b.rock((0.08, 0.42, 0.81), (0.22, 0.17, 0.10), npts=16, flat=0.55, side=DUST, top=CONC_LT, under=STEEL_DK)
        ibeam(b, [(-0.04, 0.44, 0.74), (-0.30, 0.55, 0.88), (-0.58, 0.64, 0.80)], up=(0.3, -1, 0.3), flange=RUST, web=RUST_DK,
              end=RUST_LT)
        rebar = [[(0.14, 0.38, 0.80), (0.17, 0.46, 0.96), (0.31, 0.55, 0.99)],
                 [(0.22, 0.32, 0.80), (0.39, 0.27, 0.89)],
                 [(0.07, 0.44, 0.80), (0.03, 0.62, 0.92), (0.11, 0.71, 0.89)]]
        for pts in rebar:
            for a, c in zip(pts, pts[1:]):
                rod(b, a, c, 0.031, 0.031, RUST_DK, sides=5)
    with b.at(bone='chest'):
        ibeam(b, [(0.14, -0.32, 0.76), (0.50, -0.40, 0.84)], up=(0, 0.3, 1), w=0.13, d=0.15, flange=RUST_LT)
        b.rock((-0.19, -0.37, 0.775), (0.11, 0.10, 0.07), npts=12, flat=0.5, side=DUST, top=CONC_LT, under=STEEL_DK)

    # ------------------------------------------------ neck, head under its front plate, a wide bucket jaw
    with b.at(bone='neck'):
        b.loft(along_y([(-0.84, 0.50, 0.13, 0.10), (-0.64, 0.54, 0.17, 0.13), (-0.40, 0.58, 0.19, 0.15)]), STEEL_DK,
               band=lambda i, k: PLUM if k in (0, 1, 2) else RUST_DK, m=SPINE_M)
    with b.at(HEAD_M, bone='head'):
        b.loft(along_y(SKULL), RUST_DK, m=SPINE_M,
               band=lambda i, k: RUST if k in (4, 5, 6) else MOUTH if k in (0, 1, 2) else RUST_DK)
        b.hull([(sx * 0.08, 0.12, 0.14) for sx in (-1, 1)] + [(sx * 0.10, -0.10, 0.145) for sx in (-1, 1)]
               + [(sx * 0.07, -0.24, 0.09) for sx in (-1, 1)] + [(0, 0.0, 0.19), (0, -0.16, 0.18)]
               + [(sx * 0.15, 0.02, 0.05) for sx in (-1, 1)] + [(sx * 0.13, -0.22, 0.03) for sx in (-1, 1)], RUST_DK)
        rows = []
        for i, (y, zr, dc, de) in enumerate(HEAD_PLATE):
            w = 0.32 if i < 4 else 0.27
            rows.append([(-w, y + (0.02 if i == 4 else 0.0), zr - de - (0.03 if i == 4 else 0.0)), (-0.17, y, zr - dc),
                         (0.0, y, zr), (0.17, y, zr - dc), (w, y, zr - de)])
        rows[-1][0] = (-0.33, -0.43, 0.13)                                                     # torn corners, bent up
        rows[-1][4] = (0.30, -0.45, 0.10)
        for sx in (1, 3):                                                                       # the lip notched up over the eyes
            rows[-1][sx] = ((sx - 2) * 0.16, -0.33, 0.13)
        rows[-1][2] = (0.0, -0.40, 0.07)                                                        # and dipping between them
        sheet(b, rows, 0.05, lambda i, k: DUST if (i, k) in ((1, 3), (0, 0)) else (RUST_LT if k in (1, 2) else RUST) if i < 3
              else (RUST_LT if k == 2 else RUST if k == 1 else RUST_DK), up=(0, 0, 1))
        for s in (-1, 1):
            b.box((s * EYE.x, EYE.y, EYE.z), (0.042, 0.03, 0.032), AMBER, mat='glow_amber', rot=Rz(-s * 0.5))
            for x, y, ln, r, c in ((0.065, -0.28, 0.085, 0.034, TOOTH), (0.15, -0.235, 0.06, 0.03, STEEL),
                                   (0.19, -0.13, 0.07, 0.03, TOOTH)):                            # blunt upper teeth
                if s < 0 and x > 0.18:
                    ln = 0.04                                                                    # one broken short
                zc, hw, hh = ring_at(SKULL, y)
                zb = zc - hh * 0.6
                b.hull([(s * x + dx, y + dy, zb + 0.02) for dx in (-r, r) for dy in (-r, r)]
                       + [(s * x + dx, y + dy, zb - ln) for dx in (-r * 0.62, r * 0.62) for dy in (-r * 0.62, r * 0.62)], c)
        with b.at(T(JAW_P) @ Rx(JAW_REST) @ T(-JAW_P), bone='jaw'):
            jaw = []
            for s in (-1, 1):
                jaw += [(s * 0.13, 0.13, -0.02), (s * 0.12, 0.13, -0.11), (s * 0.24, -0.06, -0.03), (s * 0.22, -0.06, -0.17),
                        (s * 0.26, -0.32, -0.02), (s * 0.23, -0.32, -0.16), (s * 0.22, -0.42, 0.05), (s * 0.20, -0.41, -0.10)]
            b.hull(jaw, lambda f: MOUTH if f.normal.z > 0.5 else PLUM if f.normal.z < -0.5 else
                   (RUST if f.normal.y < -0.5 else STEEL))
            for s in (-1, 1):
                for x, y, h, r, c in ((0.03, -0.30, 0.075, 0.026, STEEL), (0.105, -0.30, 0.085, 0.036, TOOTH),
                                      (0.185, -0.285, 0.08, 0.03, TOOTH), (0.232, -0.18, 0.085, 0.032, STEEL)):
                    b.hull([(s * x + dx, y + dy, -0.06) for dx in (-r, r) for dy in (-r, r)]
                           + [(s * x + dx, y + dy, -0.04 + h) for dx in (-r * 0.62, r * 0.62) for dy in (-r * 0.62, r * 0.62)], c)

    # ------------------------------------------------ six legs; thigh plates close over them when folded
    for p, s, n in leg_names():
        hip, knee, ank, Ft, Fs, _ = REST[n]
        k = 1.2 if p == 1 else 1.0
        with b.at(T(hip) @ Ft @ CANON.inverted(), bone='thigh.' + n):
            b.loft([(0, 0, -L1 + 0.02, 0.07 * k, 0.075 * k), (0, 0, -0.18, 0.092 * k, 0.098 * k), (0, 0, 0.07, 0.085 * k, 0.09 * k)],
                   RUST_DK, sides=6, band=lambda i, kk: STEEL_DK if i == 1 and kk % 2 else None)
            wd = 0.20 if p == 1 else 0.18
            grid = []
            for z, hx, lift in ((0.06, -0.12, 0.0), (-0.15, -0.135, 0.0), (-0.37, -0.115, 0.025)):
                grid.append([(hx + 0.08 + lift, -wd, z), (hx + 0.014, -wd * 0.45, z), (hx, 0.0, z),
                             (hx + 0.016, wd * 0.45, z), (hx + 0.09, wd, z)])
            gc = (RUST, RUST_LT, DUST, RUST_LT) if (p + (s > 0)) % 3 == 0 else (RUST, RUST_LT, RUST_LT, RUST)
            sheet(b, grid, 0.045, lambda i, kk, gc=gc: gc[kk] if i == 0 else gc[(kk + 1) % 4])
        with b.at(T(knee) @ Fs @ CANON.inverted(), bone='shin.' + n):
            b.ball((0, 0, 0), 0.09 * k, RUST_DK, sides=6, rings=3)
            b.loft([(0, 0, -L2 + 0.02, 0.052 * k, 0.057 * k), (0, 0, -0.30, 0.066 * k, 0.072 * k), (0, 0, -0.02, 0.074 * k, 0.08 * k)],
                   RUST, sides=6, band=lambda i, kk: STEEL_DK if i == 0 else (RUST_LT if kk % 3 == 0 else None))
            b.hull([(dx, dy, -0.05) for dx in (-0.04, 0.04) for dy in (-0.04, 0.04)]
                   + [(-0.13 * k, 0, 0.06), (-0.11 * k, 0, 0.09)], RUST_LT)                      # knee spur
        with b.at(T(ank), bone='foot.' + n):
            b.ball((0, 0, 0), 0.06 * k, STEEL_DK, sides=6, rings=3)
            if p == 1:                                                                          # pincer hook
                b.hull([(dx, dy, z) for dx in (-0.06, 0.06) for dy, z in ((0.05, 0.05), (0.06, -0.05), (-0.08, -0.06), (-0.06, 0.06))],
                       lambda f: STEEL_DK if f.normal.z < -0.3 else RUST_DK)                      # palm
                pts = [(0, -0.05, -ANKLE_Z + 0.06), (0, -TOE, -ANKLE_Z + 0.055), (0, -0.26, 0.05), (0, -0.27, 0.15),
                       (0, -0.20, 0.22)]
                rs = (0.06, 0.055, 0.048, 0.037, 0.018)
                for (a, ra), (c, rc) in zip(zip(pts, rs), zip(pts[1:], rs[1:])):
                    rod(b, a, c, ra, rc, STEEL if c[2] > 0.0 else RUST_DK, sides=6)
                for q, r in zip(pts[1:4], rs[1:4]):
                    b.ball(q, r * 0.98, STEEL if q[2] > 0.0 else RUST_DK, sides=6, rings=3)
                rod(b, (0, -0.02, 0.05), (0, -0.15, 0.10), 0.04, 0.016, STEEL, sides=6)        # the thumb of the pincer
            else:
                b.loft([(0, -0.02, -ANKLE_Z, 0.08, 0.09), (0, -0.01, -0.02, 0.065, 0.07), (0, 0, 0.04, 0.05, 0.05)], RUST_DK, sides=6)
                for dx in (-0.045, 0.045):
                    b.hull([(dx + ex, -0.05, z) for ex in (-0.03, 0.03) for z in (-ANKLE_Z, -ANKLE_Z + 0.065)]
                           + [(dx * 1.4, -TOE - 0.005, -ANKLE_Z), (dx * 1.4, -TOE + 0.03, -ANKLE_Z + 0.04)], STEEL)
                b.hull([(ex, 0.04, z) for ex in (-0.028, 0.028) for z in (-ANKLE_Z, -ANKLE_Z + 0.055)] + [(0, HEEL + 0.01, -ANKLE_Z)],
                       STEEL_DK)

    mesh = b.finish(collection, ao=0.7, fade=0.22)

    jaw_w = HEAD_M @ JAW_P
    bones = [
        ('root', (0, 0, 0), (0, 0.3, 0), None),
        ('spine', (0, 0.15, 0.62), (0, -0.15, 0.62), 'root'),
        ('chest', (0, -0.15, 0.62), (0, -0.50, 0.60), 'spine'),
        ('hips', (0, 0.15, 0.62), (0, 0.60, 0.60), 'spine'),
        ('neck', NECK_P, HEAD_P, 'chest'),
        ('head', HEAD_P, NOSE, 'neck'),
        ('jaw', jaw_w, HEAD_M @ Vector((0, -0.41, -0.10)), 'head'),
    ]
    for p, s, n in leg_names():
        hip, knee, ank, _, _, _ = REST[n]
        bones += [('thigh.' + n, hip, knee, PARENT[p]), ('shin.' + n, knee, ank, 'thigh.' + n),
                  ('foot.' + n, ank, ank + Vector((0, -TOE, -ANKLE_Z + 0.01)), 'shin.' + n)]
    arm = kit.make_armature('ScrapjawRig', bones, collection)
    kit.skin(mesh, arm)
    return arm, mesh


# =============================================================== animation

FPS = 24
WALK = dict(frames=24, stride=0.66, duty=0.60, drop=0.03, lift=0.10, push=math.radians(22))
WALK['speed'] = WALK['stride'] / (WALK['duty'] * WALK['frames'] / FPS)
PHASE = {'L3': 0.0, 'L2': 0.30, 'L1': 0.60, 'R3': 0.5, 'R2': 0.80, 'R1': 0.10}    # wave runs back to front
RUN = dict(frames=9, stride=0.63, duty=0.40, drop=0.07, lift=0.16, push=math.radians(32), amp=2.2)
RUN['speed'] = RUN['stride'] / (RUN['duty'] * RUN['frames'] / FPS)
TRIPOD = {'L1': 0.0, 'R2': 0.04, 'L3': 0.08, 'R1': 0.5, 'L2': 0.54, 'R3': 0.58}   # three legs at a time
FOLDED_N, UNFOLD_N, FOLD_N, IDLE_N, ATTACK_N, DEATH_N = 96, 20, 24, 96, 14, 29
BITE = 0.46                                   # the jaw snaps shut this far into Attack

# the folded disguise: how far the body sinks and leans, how far the head pulls in under the front plate
FOLD = dict(drop=0.33, roll=0.045, pitch=0.04, yaw=0.06, chest=0.04, hips=-0.03, neck_in=0.14, neck_up=0.255, neck_dn=0.22,
            head=0.32, head_yaw=0.20, jaw=-JAW_REST - 0.07)
STAND = {k: 0.0 for k in FOLD}
TUCK = {1: (0.12, 0.10, 0.11), 2: (0.09, -0.19, 0.11), 3: (0.08, -0.19, 0.11)}       # ankle from hip: out, along Y, down
TUCK_POLE = {1: (0.45, 1.0, 0.10), 2: (0.55, 1.0, 0.05), 3: (0.55, 1.0, 0.05)}   # every knee folds back   # knees forward (front) or back
CURL = {1: 0.5, 2: 0.0, 3: 0.0}                  # foot pitch when it follows the shin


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


def stance_target(p, s):
    return Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p], ANKLE_Z))


def legs(rig, pose, targets, label=''):
    """targets: name -> (ankle, foot pitch or rotation matrix, pole or None[, curl]). Solves every leg onto its
    target; curl 0..1 turns the foot from the given rotation towards following the shin."""
    world = rig.fk(pose)
    for p, s, n in leg_names():
        ankle, foot, pole = targets[n][:3]
        curl = targets[n][3] if len(targets[n]) > 3 else 0.0
        _, _, _, Ft0, Fs0, pole0 = REST[n]
        hip = world['thigh.' + n].translation
        _, _, Ft, Fs, ok = solve_leg(hip, ankle, pole or pole0)
        Wt, Ws = Ft @ Ft0.inverted(), Fs @ Fs0.inverted()
        Wf = foot if isinstance(foot, Matrix) else kit.swing(foot)
        if curl > 0:
            q = Wf.to_quaternion()
            q2 = (Ws @ kit.swing(CURL[p])).to_quaternion()
            if q.dot(q2) < 0:
                q2.negate()
            Wf = q.slerp(q2, curl).to_matrix().to_4x4()
        pose['thigh.' + n] = (rig.delta(world, PARENT[p]).inverted() @ Wt, None)
        pose['shin.' + n] = (Wt.inverted() @ Ws, None)
        pose['foot.' + n] = (Ws.inverted() @ Wf, None)
        if not ok:
            print('  leg %s out of reach in %s at %s' % (n, label, CURRENT))
    return pose


def gait_targets(t, w, phase):
    out = {}
    for p, s, n in leg_names():
        (f, z), pitch, _ = foot_state(t + phase[n], w)
        out[n] = (Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p] - f, z)), pitch, None)
    return out


def planted():
    return {n: (stance_target(p, s), 0.0, None) for p, s, n in leg_names()}


def body_pose(f, lift=0.0, side=0.0, fwd=0.0):
    """Pose of the body, neck, head and jaw from fold parameters (STAND = the rest pose)."""
    return {
        'spine': (Rz(f['yaw']) @ Ry(f['roll']) @ Rx(f['pitch']), Vector((side, fwd, -f['drop'] + lift))),
        'chest': (Rx(f['chest']), None),
        'hips': (Rx(f['hips']), None),
        'neck': (Rx(f['neck_dn']), Vector((0, f['neck_in'], f['neck_up']))),
        'head': (Rz(f['head_yaw']) @ Rx(f['head']), None),
        'jaw': (Rx(f['jaw']), None),
    }


def mix(a, b_, u):
    return {k: a[k] + (b_[k] - a[k]) * (u[k] if isinstance(u, dict) else u) for k in a}


def tucked_targets(rig):
    """Where each leg lies in the folded heap (armature space), with its knee direction."""
    world = rig.fk(body_pose(FOLD))
    out = {}
    for p, s, n in leg_names():
        M = world[PARENT[p]] @ rig.rest[PARENT[p]].inverted()
        o = TUCK[p]
        hip = Vector((s * HIP_X[p], PAIRS[p], HIP_Z))
        tg = M @ (hip + Vector((s * o[0], o[1], -o[2])))
        tg.z = max(tg.z, ANKLE_Z)
        px, py, pz = TUCK_POLE[p]
        out[n] = (tg, M.to_3x3() @ Vector((s * px, py, pz)))
    return out


_TUCKED = {}


def tucked(rig):
    if not _TUCKED:
        _TUCKED.update(tucked_targets(rig))
    return _TUCKED


def leg_between(rig, n, p, s, e, lift):
    """Leg target part way (e = 0 standing, 1 tucked) between its stance and its place in the heap."""
    tk, tpole = tucked(rig)[n]
    st = stance_target(p, s)
    pos = st.lerp(tk, e)
    pos.z += lift * math.sin(math.pi * e)
    pole = rest_pole(p, s).normalized().lerp(tpole.normalized(), kit.smooth(e)) + Vector((0, 0, 1.4 * math.sin(math.pi * e)))
    return (pos, -0.25 * math.sin(math.pi * e), pole)


def folded_pose(rig, t):
    """The disguise: a heap of scrap, almost still, the faintest breathing."""
    br = 0.5 - 0.5 * math.cos(2 * math.pi * t)
    f = dict(FOLD)
    f['chest'] -= 0.006 * br
    pose = body_pose(f, lift=0.005 * br)
    return legs(rig, pose, {n: (tucked(rig)[n][0], 0.0, tucked(rig)[n][1]) for p, s, n in leg_names()}, 'Folded')


UNFOLD_LEGS = {2: 0.06, 1: 0.12, 3: 0.16}     # when each pair starts to swing out


def unfold_pose(rig, t):
    """From the heap: a shudder, the legs swing out from under the plates, it rises, the head comes out."""
    rattle = math.sin(2 * math.pi * 3 * min(t / 0.18, 1.0)) * (1 - kit.smooth(t / 0.2))
    rise = curve(t, [(0, 1), (0.22, 1), (0.74, -0.05), (0.88, 0.015), (1, 0)])
    lean = curve(t, [(0, 1), (0.16, 1), (0.66, 0)])
    head = curve(t, [(0, 1), (0.40, 1), (0.78, -0.25), (1, 0)])
    u = {k: lean for k in FOLD}
    u['drop'] = rise
    u['neck_in'] = u['neck_up'] = u['neck_dn'] = u['head'] = u['head_yaw'] = u['jaw'] = head
    f = mix(STAND, FOLD, u)
    f['jaw'] += 0.38 * math.sin(math.pi * kit.smooth((t - 0.55) / 0.45))          # a snarl as the head comes out
    pose = body_pose(f, lift=0.014 * abs(rattle), side=0.006 * rattle)
    targets = {}
    for p, s, n in leg_names():
        t0 = UNFOLD_LEGS[p] + (0.02 if s < 0 else 0.0)
        e = 1 - kit.smooth((t - t0) / 0.42)
        targets[n] = leg_between(rig, n, p, s, e, 0.14)
    return legs(rig, pose, targets, 'Unfold')


FOLD_LEGS = {1: 0.10, 3: 0.16, 2: 0.22}       # when each pair starts to pull in


def fold_pose(rig, t):
    """From standing: the head pulls in under the front plate, the legs gather in, it settles into a heap."""
    head = curve(t, [(0, 0), (0.30, 1)])
    sink = curve(t, [(0, 0), (0.14, -0.04), (0.84, 1.0)])
    lean = curve(t, [(0, 0), (0.40, 0), (0.92, 1)])
    u = {k: lean for k in FOLD}
    u['drop'] = sink
    u['neck_in'] = u['neck_up'] = u['neck_dn'] = u['head'] = u['head_yaw'] = u['jaw'] = head
    f = mix(STAND, FOLD, u)
    clank = math.sin(math.pi * kit.smooth((t - 0.80) / 0.20))
    pose = body_pose(f, lift=0.012 * clank)
    targets = {}
    for p, s, n in leg_names():
        t0 = FOLD_LEGS[p] + (0.03 if s < 0 else 0.0)
        e = kit.smooth((t - t0) / 0.55)
        targets[n] = leg_between(rig, n, p, s, e, 0.10)
    return legs(rig, pose, targets, 'Fold')


def walk_pose(rig, t, w=WALK, phase=None):
    a = 2 * math.pi * t
    k = w.get('amp', 1.0)
    run = k > 1.5
    pose = body_pose(STAND)
    pose.update({
        'spine': (Ry(0.025 * math.sin(a)) @ Rx(0.015 * k * math.sin(2 * a + 0.3) + (0.03 if run else 0.0)),
                  Vector((0.015 * math.sin(a), 0, -w['drop'] + 0.010 * k * math.cos(2 * a + 0.6)))),
        'chest': (Rz(0.04 * math.sin(a + 0.4)), None),
        'hips': (Rz(-0.04 * math.sin(a + 0.4)), None),
        'neck': (Rz(-0.05 * math.sin(a + 0.4)) @ Rx(0.03 * k * math.sin(2 * a - 0.5) - (0.06 if run else 0.0)),
                 Vector((0, -0.04 if run else 0.0, 0))),
        'head': (Rz(-0.03 * math.sin(a - 0.3)) @ Rx(0.03 * math.sin(2 * a - 1.2)), None),
        'jaw': (Rx(0.16 + 0.06 * math.sin(2 * a) if run else 0.03 * math.sin(a)), None),
    })
    return legs(rig, pose, gait_targets(t, w, phase or PHASE), 'Run' if run else 'Walk')


def bump(t, t0, t1):
    v = (t - t0) / (t1 - t0)
    return math.sin(math.pi * v) if 0 < v < 1 else 0.0


def idle_pose(rig, t):
    """Every term is zero at t = 0, so Idle starts and ends on the rest stance (where Unfold ends)."""
    a = 2 * math.pi * t
    br = 0.5 - 0.5 * math.cos(2 * a)
    pose = body_pose(STAND, lift=0.012 * br)
    pose.update({
        'chest': (Rx(-0.015 * br), None),
        'neck': (Rz(0.16 * math.sin(a)) @ Rx(0.04 * math.sin(2 * a)), Vector((0, -0.02 * br, 0))),
        'head': (Rz(0.12 * math.sin(a) - 0.06 * math.sin(2 * a) + 0.04 * math.sin(3 * a)) @ Rx(-0.03 * br), None),
        'jaw': (Rx(0.07 * (0.5 - 0.5 * math.cos(3 * a))), None),
    })
    targets = planted()
    tap = bump(t, 0.55, 0.64) + bump(t, 0.66, 0.75)                     # the left hook taps the ground twice
    tg = stance_target(1, 1)
    tg.z += 0.07 * tap
    tg.y -= 0.03 * tap
    targets['L1'] = (tg, -0.45 * tap, None)
    return legs(rig, pose, targets, 'Idle')


def curve(t, pts):
    """Smooth interpolation through (time, value) points."""
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * kit.smooth((t - t0) / (t1 - t0))
    return pts[-1][1]


def hop(t, t0, t1):
    v = max(0.0, min(1.0, (t - t0) / (t1 - t0)))
    return kit.smooth(v), math.sin(math.pi * v)


ATTACK_STEPS = {2: (0.26, 0.48, 0.62, 0.66, 0.90), 3: (0.30, 0.52, 0.56, 0.72, 0.96)}
LUNGE = 0.62


def attack_pose(rig, t):
    """Rear back with the hooks raised, lunge with the jaw wide, snap it shut as the hooks come down, back off."""
    y = curve(t, [(0, 0), (0.22, 0.12), (BITE, -LUNGE), (0.60, -LUNGE), (1, 0)])
    z = curve(t, [(0, 0), (0.22, -0.06), (0.38, 0.04), (0.50, -0.05), (0.64, -0.03), (1, 0)])
    pitch = curve(t, [(0, 0), (0.22, -0.14), (BITE, 0.07), (0.62, 0.03), (1, 0)])          # negative = nose up
    neck = curve(t, [(0, 0), (0.22, -0.10), (0.42, 0.08), (0.62, 0.04), (1, 0)])
    reach = curve(t, [(0, 0), (0.22, 0.04), (0.42, -0.10), (0.62, -0.05), (1, 0)])         # neck out from under the plate
    head = curve(t, [(0, 0), (0.22, -0.08), (0.38, -0.18), (BITE, 0.10), (0.62, 0.04), (1, 0)])
    jaw = curve(t, [(0, 0), (0.20, 0.25), (0.38, 0.66), (BITE, -JAW_REST), (0.70, -JAW_REST * 0.6), (1, 0)])
    pose = body_pose(STAND)
    pose.update({
        'spine': (Rx(pitch), Vector((0, y, z))),
        'chest': (Rx(pitch * 0.4), None),
        'hips': (Rx(-pitch * 0.3), None),
        'neck': (Rx(neck), Vector((0, reach, 0))),
        'head': (Rx(head), None),
        'jaw': (Rx(jaw), None),
    })
    targets = {}
    for p, s, n in leg_names():
        d = 0.02 if s < 0 else 0.0
        tg = stance_target(p, s)
        if p == 1:                                     # the hooks go up and strike down ahead of the jaw
            e1, a1 = hop(t, 0.06 + d, BITE - 0.02 + d)
            e2, a2 = hop(t, 0.64 + d, 0.90 + d)
            tg.y -= 0.80 * (e1 - e2)
            tg.z += 0.40 * a1 ** 0.8 + 0.06 * a2
            tg.x -= s * 0.08 * a1
            targets[n] = (tg, -0.9 * a1 - 0.3 * a2, None)
            continue
        lift, land, far, r0, r1 = ATTACK_STEPS[p]
        e1, a1 = hop(t, lift + d, land + d)
        e2, a2 = hop(t, r0 + d, r1 + d)
        tg.y -= far * (e1 - e2)
        tg.z += 0.12 * a1 + 0.08 * a2
        targets[n] = (tg, -0.35 * a1 * (1 - e1), None)
    return legs(rig, pose, targets, 'Attack')


DEATH = dict(drop=0.30, roll=0.14, pitch=0.0, shift=0.05, jaw=0.22)


def death_pose(rig, t):
    """Shudders, the legs give way and splay, it crashes down leaning onto its left side, the jaw falls open."""
    r = kit.smooth((t - 0.20) / 0.45)
    z = curve(t, [(0, 0), (0.12, 0.03), (0.50, -DEATH['drop'] - 0.02), (0.62, -DEATH['drop'] + 0.025),
                  (0.78, -DEATH['drop']), (1, -DEATH['drop'])])
    settle = kit.smooth((t - 0.45) / 0.45)
    jerk = math.sin(math.pi * min(1.0, t / 0.30))
    pose = body_pose(STAND)
    pose.update({
        'spine': (Ry(DEATH['roll'] * r) @ Rx(DEATH['pitch'] * r), Vector((DEATH['shift'] * r, 0, z))),
        'chest': (Rx(0.04 * settle), None),
        'hips': (Rx(-0.03 * settle) @ Rz(0.04 * settle), None),
        'neck': (Rx(-0.30 * jerk - 0.04 * settle) @ Rz(0.10 * settle),
                 Vector((0, -0.04 * jerk + 0.04 * settle, 0.145 * kit.smooth((t - 0.15) / 0.3)))),
        'head': (Rx(-0.10 * jerk - 0.10 * settle), None),
        'jaw': (Rx(curve(t, [(0, 0), (0.20, 0.40), (0.48, 0.05), (0.66, DEATH['jaw'] + 0.06), (1, DEATH['jaw'])])), None),
    })
    b = kit.smooth((t - 0.10) / 0.45)
    targets = {}
    for p, s, n in leg_names():
        tg = stance_target(p, s)
        tg.x += s * (0.20 if s > 0 else 0.12) * b
        tg.y += BIAS[p] * 0.6 * b
        pole = rest_pole(p, s).lerp(Vector((s * 1.0, POLE_Y[p] * 2, 0.15 if s > 0 else 0.45)), b)
        targets[n] = (tg, 0.0, pole, 0.5 * settle if p == 1 else 0.0)
    return legs(rig, pose, targets, 'Death')


CLIPS = [  # name, frames, pose function, loops
    ('Folded', FOLDED_N, folded_pose), ('Unfold', UNFOLD_N, unfold_pose), ('Fold', FOLD_N, fold_pose),
    ('Idle', IDLE_N, idle_pose), ('Run', RUN['frames'], lambda rig, t: walk_pose(rig, t, RUN, TRIPOD)),
    ('Attack', ATTACK_N, attack_pose), ('Death', DEATH_N, death_pose), ('Walk', WALK['frames'], walk_pose)]


CURRENT = []


def animate(arm):
    rig = kit.Rig(arm)
    _TUCKED.clear()
    arm.animation_data_create()
    actions = {}
    for name, n, fn in CLIPS:                          # Walk last: review.py measures the active action
        act = bpy.data.actions.new(name)
        act.use_fake_user = True
        arm.animation_data.action = act
        rig._lastq = {}
        for fr in range(n + 1):
            CURRENT[:] = [name, fr + 1]
            pose = fn(rig, fr / n)
            for bone in ('spine', 'neck'):            # always key their offsets, so no clip inherits another's
                D, loc = pose.get(bone, (None, None))
                pose[bone] = (D, loc if loc is not None else Vector((0, 0, 0)))
            rig.key(pose, fr + 1)
        act['speed'] = {'Walk': WALK['speed'], 'Run': RUN['speed']}.get(name, 0.0)
        actions[name] = (act, n)
    return rig, actions


def check_gait(arm, rig, w, phase, action=None):
    """Worst foot slide and ground penetration (cm) over a gait loop."""
    scene = bpy.context.scene
    if action is not None:
        arm.animation_data.action = action
    n = w['frames']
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
            _, _, contact = foot_state(fr / n + phase[name], w)
            if contact:
                worst_slide = max(worst_slide, abs((y - toe.y) - contact[1]), abs(toe.z))
    return worst_slide * 100, worst_sink * 100


def check_walk(arm, rig):
    return check_gait(arm, rig, WALK, PHASE)


POSE_SHOTS = [('Unfold', 0.45), ('Fold', 0.5), ('Run', 0.3), ('Attack', BITE - 0.04), ('Death', 1.0)]


# =============================================================== stand-alone: check, export, render

def scrap_pile(b, at, seed):
    """Review dressing only (not exported): a heap of bent I-beams, sheet and rebar among the ruins."""
    import random
    rng = random.Random(seed)
    x0, y0 = at
    b.rock((x0, y0, 0.08), (0.55, 0.45, 0.22), npts=16, flat=0.4, side=STEEL, top=DUST, under=STEEL_DK)
    for i in range(3):
        a = rng.uniform(0, 6.28)
        p0 = Vector((x0 + math.cos(a) * 0.2, y0 + math.sin(a) * 0.2, 0.05))
        p1 = p0 + Vector((math.cos(a) * 0.15, math.sin(a) * 0.15, rng.uniform(0.35, 0.6)))
        p2 = p1 + Vector((math.cos(a + 0.8) * 0.3, math.sin(a + 0.8) * 0.3, rng.uniform(0.0, 0.25)))
        ibeam(b, [p0, p1, p2], up=(math.cos(a + 1.6), math.sin(a + 1.6), 0))
    for i in range(2):
        cx, cy = x0 + rng.uniform(-0.4, 0.4), y0 + rng.uniform(-0.4, 0.4)
        h = rng.uniform(0.25, 0.40)
        grid = [[(cx + dx, cy + dy, h - 0.25 * abs(dx) - 0.10 * dy + rng.uniform(-0.03, 0.03)) for dx in (-0.4, -0.15, 0.1, 0.35)]
                for dy in (-0.3, 0.0, 0.3)]
        cols = rng.choice(((RUST, RUST_LT, RUST_LT), (STEEL, STEEL, DUST), (RUST_LT, DUST, RUST)))
        sheet(b, grid, 0.05, lambda i, k, cols=cols: cols[min(k, 2)] if i == 0 else cols[(k + 1) % 3])
    for i in range(3):
        a = rng.uniform(0, 6.28)
        p0 = Vector((x0 + math.cos(a) * 0.2, y0 + math.sin(a) * 0.2, 0.15))
        p1 = p0 + Vector((math.cos(a) * 0.3, math.sin(a) * 0.3, rng.uniform(0.3, 0.6)))
        p2 = p1 + Vector((math.cos(a + 1.2) * 0.25, math.sin(a + 1.2) * 0.25, rng.uniform(-0.1, 0.1)))
        rod(b, p0, p1, 0.026, 0.026, RUST_DK, sides=5)
        rod(b, p1, p2, 0.026, 0.022, RUST_DK, sides=5)


def earth_set(coll, root):
    """Review dressing only (not exported): dusty Earth ground and the game's own scrap heaps around the
    folded Scrapjaw (scrap_0/1.glb from game/public/models), or heaps built here if those are missing."""
    fb = kit.Builder('EarthFloor', seed=9)
    rng, bm, n, radius = fb.rng, fb.bm, 22, 9.0
    grid = [[bm.verts.new(((i - n / 2) * radius * 2 / n + rng.uniform(-.2, .2), (j - n / 2) * radius * 2 / n + rng.uniform(-.2, .2), 0))
             for j in range(n + 1)] for i in range(n + 1)]
    for i in range(n):
        for j in range(n):
            q = (grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])
            for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])):
                f = bm.faces.new(tri)
                fb.paint([f], kit.col('#9A8A78').lerp(kit.col('#B4A48E'), rng.uniform(0, 0.8)), 'matte')
    made = [fb.finish(coll, shade=False)]
    spots = [('scrap_1', (-1.45, 0.75, 0.0), 0.5, 1.15), ('scrap_0', (1.55, 1.25, 0.0), -0.7, 1.2),
             ('scrap_0', (0.95, -1.45, 0.0), 2.2, 1.0), ('scrap_1', (-1.1, -1.6, 0.0), 1.3, 0.95)]
    piles = kit.Builder('Scrap', seed=5)
    for name, at, yaw, sc in spots:
        path = os.path.join(root, 'game', 'public', 'models', name + '.glb')
        if not os.path.exists(path):
            scrap_pile(piles, at[:2], int(yaw * 10) % 17)
            continue
        before = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=path)
        for o in set(bpy.data.objects) - before:
            made.append(o)
            if o.parent is None:
                o.location, o.rotation_euler, o.scale = at, (0, 0, yaw), (sc, sc, sc)
    if piles.bm.faces:
        made.append(piles.finish(coll, ao=0.7, fade=0.2))
    else:
        piles.bm.free()
    return made


def mesh_points(mesh):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(mesh.evaluated_get(dg))
    co = [v.co.copy() for v in me.vertices]
    bpy.data.meshes.remove(me)
    return co


def bbox(co):
    lo = Vector([min(c[i] for c in co) for i in range(3)])
    hi = Vector([max(c[i] for c in co) for i in range(3)])
    return lo, hi


def main():
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    all_steps = ['check', 'glb', 'views', 'sil', 'walk', 'poses', 'strips']
    steps = [a for a in args if a in all_steps] or all_steps
    root = os.path.normpath(os.path.join(HERE, '..', '..'))
    models = os.path.join(root, 'art', 'models')
    out = os.path.join(root, 'art', 'renders', 'scrapjaw')
    os.makedirs(out, exist_ok=True)

    coll = kit.clean_scene()
    scene = bpy.context.scene
    scene.render.fps = FPS
    arm, mesh = build(coll)
    rig, actions = animate(arm)
    me = mesh.data
    glow = sum(p.area for p in me.polygons if me.materials[p.material_index].name.startswith('glow'))
    report = ['MODEL scrapjaw: %d triangles, %d materials (%s), %d bones, glow %.1f%% of the surface'
              % (kit.tri_count(mesh), len(me.materials), ', '.join(m.name for m in me.materials), len(arm.data.bones),
                 100 * glow / sum(p.area for p in me.polygons))]

    def pose_at(name, frame):
        if name is None:
            arm.animation_data.action = None
            for pb in arm.pose.bones:
                pb.rotation_quaternion = (1, 0, 0, 0)
                pb.location = (0, 0, 0)
            scene.frame_set(1)
        else:
            arm.animation_data.action = actions[name][0]
            scene.frame_set(frame)

    if 'check' in steps:
        _argv = sys.argv
        sys.argv = ['integrity', '--']             # integrity.py checks the models named on its command line; name none
        import integrity
        sys.argv = _argv
        used = {v for p in me.polygons for v in p.vertices}
        isl = integrity.islands_of(me)
        report.append('INTEGRITY: %d vertices, %d loose vertices, %d not bound to a bone, %d parts'
                      % (len(me.vertices), len(me.vertices) - len(used), sum(1 for v in me.vertices if not v.groups), len(isl)))
        for name, (act, n) in [('Rest', (None, 0))] + list(actions.items()):
            frames = [1] if act is None else range(1, n + 2)
            worst, low, high, where = 0, 9.0, 0.0, ''
            for fr in frames:
                pose_at(None if act is None else name, fr)
                dg = bpy.context.evaluated_depsgraph_get()
                ev = bpy.data.meshes.new_from_object(mesh.evaluated_get(dg))
                bad, co = integrity.floating(ev, isl)
                nb = sum(len(c) for c in bad)
                if nb > worst:
                    worst = nb
                    where = ' first at frame %d near %s' % (fr, tuple(round(x, 2) for x in co[ev.polygons[isl[bad[0][0]][0]].vertices[0]]))
                zs = [c.z for c in co]
                low, high = min(low, min(zs)), max(high, max(zs))
                bpy.data.meshes.remove(ev)
            report.append('  %-7s frames %3d  floating parts (worst frame) %d%s  lowest point %+.3f m, highest %.3f m'
                          % (name, len(frames), worst, where, low, high))
        for label, w, ph in (('Walk', WALK, PHASE), ('Run', RUN, TRIPOD)):
            slide, sink = check_gait(arm, rig, w, ph, actions[label][0])
            report.append('%s CHECK: worst foot slide %.2f cm, worst ground penetration %.2f cm, speed %.2f m/s (%d frames)'
                          % (label.upper(), slide, sink, w['speed'], w['frames']))
        for label, name, fr in (('standing', None, 1), ('folded', 'Folded', 1)):
            pose_at(name, fr)
            lo, hi = bbox(mesh_points(mesh))
            report.append('SIZE %-8s length %.2f m, width %.2f m, height %.2f m (z %.3f .. %.3f)'
                          % (label, hi.y - lo.y, hi.x - lo.x, hi.z, lo.z, hi.z))
        def bones_at(name, frame):
            pose_at(name, frame)
            ev = arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
            return [pb.matrix.copy() for pb in ev.pose.bones]

        def gap(a, b_):
            return max(max(abs(x - y) for ra, rb in zip(ma, mb) for x, y in zip(ra, rb)) for ma, mb in zip(a, b_))
        joins = [('Fold end', 'Fold', FOLD_N + 1, 'Folded start', 'Folded', 1),
                 ('Folded end', 'Folded', FOLDED_N + 1, 'Folded start', 'Folded', 1),
                 ('Unfold start', 'Unfold', 1, 'Folded start', 'Folded', 1),
                 ('Unfold end', 'Unfold', UNFOLD_N + 1, 'Idle start', 'Idle', 1),
                 ('Fold start', 'Fold', 1, 'Idle start', 'Idle', 1),
                 ('Idle end', 'Idle', IDLE_N + 1, 'Idle start', 'Idle', 1)]
        report.append('JOINS (largest bone matrix difference): ' + ', '.join(
            '%s = %s %.4f' % (la, lb, gap(bones_at(na, fa), bones_at(nb, fb))) for la, na, fa, lb, nb, fb in joins))
        pose_at('Folded', 1)                            # how much of the eyes still shows when folded
        ev = arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
        Mh = ev.pose.bones['head'].matrix @ rig.rest['head'].inverted()
        eyes = [Mh @ (HEAD_M @ Vector((s * EYE.x, EYE.y, EYE.z))) for s in (-1, 1)]
        report.append('FOLDED eyes at %s' % ', '.join('(%.2f, %.2f, %.2f)' % tuple(e) for e in eyes))
        for r in report:
            print(r)

    floor = kit.studio_floor(coll)
    size, tz = REVIEW['size'], REVIEW['target_z']
    kit.stage(coll, mist=(60, 400))
    cam = kit.camera(coll, (0, -5, 1), (0, 0, tz), lens=50)

    if 'glb' in steps:
        for o in bpy.data.objects:
            o.select_set(o in (arm, mesh))
        bpy.context.view_layer.objects.active = arm
        arm.animation_data.action = actions['Idle'][0]
        scene.frame_set(1)
        path = os.path.join(models, 'Scrapjaw.glb')
        bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_copyright='Beyound-U · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0', export_apply=False,
                                  export_animations=True, export_animation_mode='ACTIONS', export_vertex_color='ACTIVE',
                                  export_all_vertex_colors=False, export_force_sampling=True, export_yup=True,
                                  export_extras=True)
        print('GLB %s %.0f KB' % (path, os.path.getsize(path) / 1024))
        if 'nocopy' not in args:
            dst = os.path.join(root, 'game', 'public', 'models', 'Scrapjaw.glb')
            shutil.copyfile(path, dst)
            print('GLB copied to %s' % dst)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(models, 'scrapjaw.blend'))

    def shot(name, az, el, dist, frame, res=(800, 800), samples=48, target=None):
        a, e = math.radians(az), math.radians(el)
        tgt = Vector(target or (0, 0, tz))
        cam.location = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist * size + tgt
        kit.look_at(cam, tgt)
        kit.render(os.path.join(out, 'scrapjaw_%s.png' % name), res=res, samples=samples, frame=frame)

    if 'views' in steps:
        pose_at('Idle', 1)
        shot('front', 28, 10, 1.75, 1)
        shot('side', 90, 5, 1.75, 1)
        shot('back', 205, 12, 1.75, 1)
        shot('low', 8, 3, 1.25, 1, target=(0, -0.4, 0.45))
        pose_at('Folded', 1)
        shot('folded_front', 28, 12, 1.55, 1, target=(0, 0, 0.28))
        shot('folded_side', 90, 6, 1.55, 1, target=(0, 0, 0.28))
        shot('folded_back', 205, 14, 1.55, 1, target=(0, 0, 0.28))
        shot('folded_low', 4, 2, 1.25, 1, target=(0, -0.3, 0.25))
        floor.hide_render = True
        made = earth_set(coll, root)
        shot('folded_among_scrap', 30, 22, 2.6, 1, res=(1000, 700), target=(0.0, 0.0, 0.25))
        pose_at('Idle', 1)
        shot('standing_among_scrap', 30, 22, 2.6, 1, res=(1000, 700), target=(0.0, 0.0, 0.4))
        for o in made:
            bpy.data.objects.remove(o)
        floor.hide_render = False
    if 'sil' in steps:
        kit.silhouette([mesh], True)
        pose_at('Idle', 1)
        shot('sil', 62, 4, 1.75, 1, res=(500, 500), samples=8)
        pose_at('Folded', 1)
        shot('sil_folded', 62, 4, 1.75, 1, res=(500, 500), samples=8)
        kit.silhouette([mesh], False)
    if 'walk' in steps:
        for label, w in (('walk', WALK), ('run', RUN)):
            act, n = actions[label.capitalize()]
            arm.animation_data.action = act
            for i in range(8 if label == 'walk' else 4):
                k = 8 if label == 'walk' else 4
                shot('%s%d' % (label, i), 78, 5, 1.75, 1 + round(i * n / k), res=(420, 560), samples=24)
    if 'poses' in steps:
        for name, f in [('Unfold', 0.25), ('Unfold', 0.6), ('Fold', 0.5), ('Folded', 0.5), ('Attack', 0.22),
                        ('Attack', BITE - 0.08), ('Attack', BITE), ('Death', 0.5), ('Death', 1.0), ('Run', 0.3)]:
            act, n = actions[name]
            arm.animation_data.action = act
            fr = 1 + round(f * n)
            shot('pose_%s_%02d' % (name, fr), 62, 8, 1.75, fr, res=(480, 480), samples=24)
    if 'strips' in steps:                              # every few frames of the one-shot clips, for review
        for name in ('Unfold', 'Fold', 'Attack', 'Death'):
            act, n = actions[name]
            arm.animation_data.action = act
            for i in range(6):
                fr = 1 + round(i * n / 5)
                shot('strip_%s_%d' % (name, i), 55, 14, 1.3, fr, res=(360, 360), samples=16, target=(0, -0.45, 0.35))
    for r in report:
        print(r)


if __name__ == '__main__':
    main()
