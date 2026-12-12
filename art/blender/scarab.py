# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Scarab: the herd animal of dying Earth. A big six-legged dune beetle that outlived the seas:
a high domed wing-case shell in two halves with a raised seam down the back, a ribbed shield over
the thorax, a broad flat shovel head with a toothed front edge, short mandibles and two stubby
club antennae, chunky jointed legs (the front pair toothed for digging). A crust of dried salt
sits on the right wing case. Rig, Idle, Graze, Walk, Flee, Dig and Rise.

Works as a model module for review.py and integrity.py, like the other creatures, and run on its
own it checks, renders and exports itself:
blender -b --factory-startup -P scarab.py -- [steps]
steps: any of check, views, sil, walk, flee, poses, dig, glb (default: all of them)"""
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
import kit  # noqa: E402
from kit import Rx, Ry, Rz, T  # noqa: E402

SHELL, SHELL_LT, SHELL_DK, SHEEN = '#7A5A3A', '#A07A4A', '#4E3A30', '#5E7A5A'
SALT = '#CDBB9C'
BELLY, BELLY_DK, FLANK = '#D2BC98', '#AE9474', '#4A3436'
LEG, LEG_LT, JOINT, CLAW = '#4E3A30', '#6E5238', '#3C2C34', '#2E2230'
INNER, CORE, EYE = '#3A2830', '#3A2A2C', '#2E2230'

# ---------------------------------------------------------------- shell
EYC, EZC = 0.14, 0.42                 # centre of the wing-case dome
EAX, EAY, EAZ = 0.47, 0.66, 0.44      # half width, half length, height of the dome above EZC (top at 0.86)
DROOP = 0.15                          # the back of the dome curves down toward the ground
GAP, TH = 0.013, 0.05                 # half the seam between the wing cases, wing-case thickness
E_U = [-30, -16, 0, 16, 32, 48, 62, 74, 83]             # rows: angle along the length (y = EYC + EAY sin u)
E_V = [0, 19, 38, 57, 76, 90, 98]                       # columns: angle from the seam down to the rim
RIB = {0: 0.012, 2: 0.012, 4: 0.010}                    # raised seam bead and two ribs on each wing case
GLINT = Vector((0, -0.5, 0.866))                        # facets facing up and forward catch the green-bronze sheen

PYC, PZC = -0.22, 0.40                # thorax shield (pronotum)
PAX, PAY, PAZ = 0.40, 0.28, 0.33
P_U = [-62, -44, -24, -4, 16, 32]
P_V = [-100, -76, -50, -25, 0, 25, 50, 76, 100]

HEAD_P = Vector((0, -0.44, 0.40))
NOSE = Vector((0, -0.82, 0.26))
MAND_P = {1: Vector((0.16, -0.66, 0.225)), -1: Vector((-0.16, -0.66, 0.225))}
ANT_P = {1: Vector((0.262, -0.575, 0.305)), -1: Vector((-0.262, -0.575, 0.305))}
ANT_LEN = 0.22

# ---------------------------------------------------------------- legs: 2 bones aimed with a pole
PAIRS = {1: -0.33, 2: -0.03, 3: 0.20}           # leg pair -> hip Y (1 = front)
HIP_X = {1: 0.15, 2: 0.17, 3: 0.17}
HIP_Z = {1: 0.24, 2: 0.21, 3: 0.21}
FOOT_X = {1: 0.56, 2: 0.66, 3: 0.63}            # sprawled: feet far outside the hips
BIAS = {1: -0.20, 2: 0.0, 3: 0.30}              # foot Y relative to its hip
POLE_Y = {1: -0.30, 2: 0.0, 3: 0.30}
LEN = {1: (0.36, 0.28), 2: (0.40, 0.30), 3: (0.42, 0.32)}       # femur, tibia
FOOT_A = {1: 38, 2: 0, 3: -40}                  # tarsus angle from straight out toward the front, degrees
ANKLE_Z, TOE = 0.075, 0.15
PARENT = {1: 'thorax', 2: 'body', 3: 'body'}
REVIEW = dict(size=2.35, target_z=0.40)


def shell_zc(y):
    t = max(0.0, (y - EYC) / EAY)
    return EZC - DROOP * t * t


def wing_pt(s, u, v, d=0.0, bump=0.0):
    """Point on one wing case: u along the length, v from the seam down, d below the outer skin."""
    q, r = math.sin(math.radians(u)), math.cos(math.radians(u))
    w, h = EAX * r, EAZ * r
    dd = min(d, 0.45 * min(w, h))
    wrap = 1 + 0.16 * max(0.0, (u - 30) / 54)          # toward the back the case wraps further under
    vv = math.radians(v * wrap)
    y = EYC + EAY * q
    return Vector((s * (GAP + (w - dd + bump) * math.sin(vv)), y, shell_zc(y) + (h - dd + bump) * math.cos(vv)))


def wing_rows(s, d):
    """One wing case as a grid: rows along the length, columns from the seam down to the rim."""
    rows = []
    for u in E_U:
        r = math.cos(math.radians(u))
        rows.append([wing_pt(s, u, v, d, RIB.get(j, 0.0) * min(1.0, r / 0.5) if d == 0 else 0.0)
                     for j, v in enumerate(E_V)])
    return rows


def shield_rows(d):
    """The thorax shield: rows front to back, columns from the left rim over the top to the right rim."""
    rows = []
    for i, u in enumerate(P_U):
        q, r = math.sin(math.radians(u)), math.cos(math.radians(u))
        w, h = PAX * r, PAZ * r
        dd = min(d, 0.45 * min(w, h))
        row = []
        for v in P_V:
            vv = math.radians(v)
            bump = 0.014 if (v == 0 and d == 0 and 0 < i < len(P_U) - 1) else 0.0
            y = PYC + PAY * q
            if i == 0:          # front margin: notched over the head, corners reaching forward
                y += 0.035 * max(0.0, 1 - abs(v) / 50) - 0.055 * max(0.0, (abs(v) - 50) / 50)
            row.append(Vector(((w - dd) * math.sin(vv), y, PZC + (h - dd + bump) * math.cos(vv))))
        rows.append(row)
    return rows


def slab(b, outer, inner, colour, bone):
    """A thick plate from an outer and an inner grid: both skins and the four edge walls.
    colour(kind, i, j, face) -> hex, kind is out, in, side or end."""
    tb = bmesh.new()
    n, m = len(outer), len(outer[0])
    vo = [[tb.verts.new(p) for p in row] for row in outer]
    vi = [[tb.verts.new(p) for p in row] for row in inner]
    tag = {}
    for i in range(n - 1):
        for j in range(m - 1):
            tag[tb.faces.new((vo[i][j], vo[i + 1][j], vo[i + 1][j + 1], vo[i][j + 1]))] = ('out', i, j)
            tag[tb.faces.new((vi[i][j + 1], vi[i + 1][j + 1], vi[i + 1][j], vi[i][j]))] = ('in', i, j)
        for j in (0, m - 1):
            tag[tb.faces.new((vo[i][j], vi[i][j], vi[i + 1][j], vo[i + 1][j]))] = ('side', i, j)
    for i in (0, n - 1):
        for j in range(m - 1):
            tag[tb.faces.new((vo[i][j], vo[i][j + 1], vi[i][j + 1], vi[i][j]))] = ('end', i, j)
    bmesh.ops.recalc_face_normals(tb, faces=tb.faces[:])
    fc = {f: colour(*k, f) for f, k in tag.items()}
    return b._done(tb, SHELL, facecolors=fc, bone=bone)


def ring_solid(b, rows, colour, bone):
    """Closed body from rows of points (same count per row), capped at both ends."""
    tb = bmesh.new()
    vr = [[tb.verts.new(p) for p in row] for row in rows]
    k = len(rows[0])
    tag = {}
    for i in range(len(rows) - 1):
        for j in range(k):
            tag[tb.faces.new((vr[i][j], vr[i][(j + 1) % k], vr[i + 1][(j + 1) % k], vr[i + 1][j]))] = (i, j)
    tag[tb.faces.new(list(reversed(vr[0])))] = (-1, -1)
    tag[tb.faces.new(vr[-1])] = (len(rows) - 1, -1)
    bmesh.ops.recalc_face_normals(tb, faces=tb.faces[:])
    fc = {f: colour(*k, f) for f, k in tag.items()}
    return b._done(tb, CORE, facecolors=fc, bone=bone)


def lerp_table(tab, y):
    if y <= tab[0][0]:
        return tab[0][1:]
    for a, c in zip(tab, tab[1:]):
        if y <= c[0]:
            t = (y - a[0]) / (c[0] - a[0])
            return tuple(p + (q - p) * t for p, q in zip(a[1:], c[1:]))
    return tab[-1][1:]


ABD_BELLY = [(-0.16, 0.20, 0.26), (0.0, 0.17, 0.31), (0.26, 0.16, 0.33), (0.50, 0.185, 0.28), (0.64, 0.225, 0.20),
             (0.74, 0.27, 0.11)]                                     # y, belly z, belly half width
THX_BELLY = [(-0.45, 0.25, 0.14), (-0.34, 0.215, 0.20), (-0.18, 0.21, 0.22), (-0.04, 0.22, 0.22)]
ARC = (-78, -52, -26, 0, 26, 52, 78)


def core_row(y, ax, ay, az, yc, zc, belly):
    """Cross-section of a body core: an arc inside the shell's thickness, then down round the belly."""
    q = (y - yc) / ay
    r = math.sqrt(max(0.0, 1 - q * q))
    w, h = ax * r - TH * 0.5, az * r - TH * 0.5
    zb, wb = lerp_table(belly, y)
    z0 = zc(y) if callable(zc) else zc
    pts = [Vector((w * math.sin(math.radians(v)), y, z0 + h * math.cos(math.radians(v)))) for v in ARC]
    pts += [Vector((0.80 * wb, y, zb + 0.07)), Vector((0.42 * wb, y, zb)), Vector((-0.42 * wb, y, zb)),
            Vector((-0.80 * wb, y, zb + 0.07))]
    return pts


# ---------------------------------------------------------------- leg solver
def _frame(u, n):
    e1 = u.normalized()
    e3 = e1.cross(n).normalized()
    return Matrix((e1, n, e3)).transposed().to_4x4()


CANON = _frame(Vector((0, 0, -1)), Vector((0, 1, 0)))       # a bone hanging straight down


def solve_leg(hip, ankle, pole, l1, l2):
    d = ankle - hip
    d0 = max(d.length, 1e-6)
    dd = min(max(d0, abs(l1 - l2) + 1e-3), l1 + l2 - 1e-4)
    along = d / d0
    a = math.acos(max(-1, min(1, (l1 * l1 + dd * dd - l2 * l2) / (2 * l1 * dd))))
    perp = pole - along * pole.dot(along)
    perp.normalize()
    knee = hip + along * (l1 * math.cos(a)) + perp * (l1 * math.sin(a))
    ank = hip + along * dd
    n = along.cross(perp).normalized()
    return knee, ank, _frame(knee - hip, n), _frame(ank - knee, n), d0 <= l1 + l2


def leg_names():
    for p in PAIRS:
        for s, S_ in ((1, 'L'), (-1, 'R')):
            yield p, s, S_ + str(p)


def hip_of(p, s):
    return Vector((s * HIP_X[p], PAIRS[p], HIP_Z[p]))


def stance_target(p, s):
    return Vector((s * FOOT_X[p], PAIRS[p] + BIAS[p], ANKLE_Z))


def rest_pole(p, s):
    return Vector((s * 1.0, POLE_Y[p], 0.55))


def foot_dir(p, s):
    a = math.radians(FOOT_A[p])
    return Vector((s * math.cos(a), -math.sin(a), 0.0))


def rest_leg(p, s):
    knee, ank, Ft, Fs, _ = solve_leg(hip_of(p, s), stance_target(p, s), rest_pole(p, s), *LEN[p])
    return hip_of(p, s), knee, ank, Ft, Fs


REST = {n: rest_leg(p, s) for p, s, n in leg_names()}


def cone(b, base, direction, r, length, color, sides=5, tip=0.0, **kw):
    rot = Vector(direction).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()
    return b.loft([(0, 0, 0, r, r), (0, 0, length, tip, tip)], color, sides=sides, m=T(base) @ rot, **kw)


def build(collection):
    b = kit.Builder('Scarab', seed=31)

    # ------------------------------------------------ the two wing cases, a seam between them
    for s in (1, -1):
        last = len(E_V) - 1

        def wing_colour(kind, i, j, f):
            if kind == 'in' or (kind == 'side' and j == 0):
                return INNER                                      # inside, and the walls of the seam
            if kind != 'out':
                return SHELL_DK
            if j >= last - 1:
                return SHELL_DK                                   # the rim turned under
            if f.normal.dot(GLINT) > 0.90:
                return SHEEN
            return SHELL_LT if f.normal.z > 0.84 else SHELL
        slab(b, wing_rows(s, 0.0), wing_rows(s, TH), wing_colour, 'body')
    # a crust of dried salt on the right wing case
    for u, v, rad, rot in ((50, 34, 0.11, 0.3), (61, 52, 0.045, 1.1)):
        c = wing_pt(-1, u, v)
        nrm = (c - wing_pt(-1, u, v, TH)).normalized()
        e1 = nrm.cross(Vector((0, 1, 0))).normalized()
        e2 = nrm.cross(e1)
        pts = []
        for k in range(7):
            a = rot + 2 * math.pi * k / 7
            rr = rad * (1.0, 0.72, 0.9, 0.62, 0.95, 0.7, 0.85)[k]
            pts += [c + (e1 * math.cos(a) + e2 * math.sin(a)) * rr + nrm * 0.012,
                    c + (e1 * math.cos(a) + e2 * math.sin(a)) * rr * 1.08 - nrm * 0.02]
        b.hull(pts, lambda f, n=nrm: SALT if f.normal.dot(n) > 0.6 else BELLY_DK, bone='body')

    # ------------------------------------------------ thorax shield
    nv = len(P_V) - 1

    def shield_colour(kind, i, j, f):
        if kind == 'in':
            return INNER
        if kind != 'out':
            return SHELL_DK
        if j in (0, nv - 1):
            return SHELL_DK
        if f.normal.dot(GLINT) > 0.90:
            return SHEEN
        return SHELL_LT if f.normal.z > 0.84 else SHELL
    slab(b, shield_rows(0.0), shield_rows(0.045), shield_colour, 'thorax')

    # ------------------------------------------------ body cores under the shells: belly in segments
    def core_colour(nrows):
        def fn(i, j, f):
            if f.normal.z < -0.55 or (i == nrows - 1 and j < 0):
                return BELLY if (i % 2 == 0 or i < 0) else BELLY_DK
            if f.normal.z < 0.25:
                return FLANK
            return CORE
        return fn
    ys = [-0.15, 0.0, 0.18, 0.36, 0.52, 0.64, 0.74]
    ring_solid(b, [core_row(y, EAX, EAY, EAZ, EYC, shell_zc, ABD_BELLY) for y in ys], core_colour(len(ys)), 'body')
    ys = [-0.40, -0.30, -0.18, -0.05]
    ring_solid(b, [core_row(y, PAX, PAY, PAZ, PYC, PZC, THX_BELLY) for y in ys], core_colour(len(ys)), 'thorax')

    # ------------------------------------------------ broad flat shovel head
    with b.at(bone='head'):
        pts = []
        for s in (-1, 1):
            pts += [(s * 0.15, -0.31, 0.45), (s * 0.15, -0.31, 0.29), (s * 0.235, -0.47, 0.43), (s * 0.25, -0.47, 0.30),
                    (s * 0.285, -0.60, 0.355), (s * 0.275, -0.60, 0.27), (s * 0.245, -0.72, 0.30), (s * 0.235, -0.72, 0.245),
                    (s * 0.125, -0.80, 0.27), (s * 0.115, -0.79, 0.23)]
        pts += [(0, -0.46, 0.475), (0, -0.815, 0.258)]
        b.hull(pts, lambda f: SHELL_DK if f.normal.z < -0.3 else (SHELL_LT if f.normal.z > 0.80 else SHELL))
        b.hull([(sx * 0.12, -0.49, 0.42) for sx in (-1, 1)] + [(sx * 0.12, -0.555, 0.395) for sx in (-1, 1)]
               + [(sx * 0.04, -0.515, 0.50) for sx in (-1, 1)], lambda f: SHEEN if f.normal.y < -0.3 else SHELL_LT)   # brow ridge
        for x0 in (-0.17, -0.055, 0.055, 0.17):            # toothed front edge for scraping the dust
            yb = -0.765 if abs(x0) > 0.1 else -0.79
            b.hull([(x0 + dx, yb, z) for dx in (-0.03, 0.03) for z in (0.232, 0.268)]
                   + [(x0 * 1.08, yb - 0.055, 0.246)], SHELL_LT)
        for s in (-1, 1):
            b.ball((s * 0.245, -0.475, 0.375), 0.052, EYE, sides=6, rings=3, squash=(0.8, 1.0, 1.0), mat='gloss')
            b.box((s * 0.283, -0.495, 0.385), (0.02, 0.026, 0.024), 'amber', mat='glow_amber')     # eye glint
            b.ball(tuple(ANT_P[s]), 0.036, JOINT, sides=6, rings=3)                                 # antenna socket

    # ------------------------------------------------ short mandibles; the left tip is chipped
    for s, S_ in ((1, 'L'), (-1, 'R')):
        with b.at(bone='mandible.' + S_):
            b.hull([(s * x, -0.61, z) for x in (0.12, 0.20) for z in (0.195, 0.30)]
                   + [(s * x, -0.765, z) for x in (0.15, 0.22) for z in (0.19, 0.25)],
                   lambda f: SHELL_DK if f.normal.z < 0 else LEG_LT)
            tip = 0.85 if s > 0 else 0.875
            b.hull([(s * x, -0.745, z) for x in (0.15, 0.215) for z in (0.195, 0.24)]
                   + [(s * (0.105 if s < 0 else 0.12), -tip, 0.218), (s * 0.13, -tip + 0.03, 0.208)], CLAW)

    # ------------------------------------------------ stubby club antennae; one plate of the left club is broken
    for s, S_ in ((1, 'L'), (-1, 'R')):
        d = Vector((s * 0.55, -0.50, 0.67)).normalized()
        rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
        with b.at(T(ANT_P[s]) @ rot, bone='antenna.' + S_):
            b.loft([(0, 0, -0.02, 0.024, 0.024), (0, 0, 0.10, 0.019, 0.019), (0, 0, 0.13, 0.023, 0.023)], LEG,
                   sides=6, band=lambda i, k: JOINT if i == 0 else None)
            for k, ang in enumerate((-0.42, 0.0, 0.42)):
                ln = 0.05 if (s > 0 and k == 2) else 0.09
                b.box((0, 0, 0.118 + ln / 2), (0.02, 0.056, ln), SHELL_LT if k == 1 else SHELL,
                      rot=Ry(ang * 0.6) @ Rx(ang), bevel=0.0)

    # ------------------------------------------------ six jointed legs
    for p, s, n in leg_names():
        hip, knee, ank, Ft, Fs = REST[n]
        l1, l2 = LEN[p]
        pole = rest_pole(p, s)
        b.ball(tuple(hip), 0.075, JOINT, sides=6, rings=3, bone=PARENT[p])                 # coxa
        with b.at(T(hip) @ Ft @ CANON.inverted(), bone='thigh.' + n):
            b.loft([(0, 0, 0.03, 0.046, 0.066), (0, 0, -0.17, 0.062, 0.088), (0, 0, -l1 + 0.01, 0.048, 0.064)], LEG,
                   sides=6, band=lambda i, k: LEG_LT if k in (2, 3) else None)
        with b.at(T(knee) @ Fs @ CANON.inverted(), bone='shin.' + n):
            b.ball((0, 0, 0), 0.066, JOINT, sides=6, rings=3)
            b.loft([(0, 0, 0.01, 0.048, 0.054), (0, 0, -0.14, 0.056, 0.066), (0, 0, -l2 + 0.012, 0.064, 0.078)], LEG,
                   sides=6, band=lambda i, k: LEG_LT if k in (2, 3) else None)
        # teeth on the outer edge of the shin: big rakes on the digging front legs, spurs behind
        sd = (ank - knee).normalized()
        out = (pole - sd * pole.dot(sd)).normalized()
        side = sd.cross(out).normalized()
        teeth = ((0.42, 0.05), (0.66, 0.06), (0.90, 0.07)) if p == 1 else ((0.62, 0.035), (0.90, 0.045))
        for f, ln in teeth:
            c0 = knee + (ank - knee) * f + out * 0.035
            pts = [c0 + sd * a + side * w + out * o for a in (-0.024, 0.024) for w in (-0.022, 0.022) for o in (-0.02, 0.0)]
            pts.append(c0 + out * ln + sd * 0.035)
            b.hull(pts, SHELL_LT, bone='shin.' + n)
        # tarsus: two segments on the ground and a pair of hooked claws
        fd = foot_dir(p, s)
        fp = Vector((-fd.y, fd.x, 0.0))
        a0 = Vector((ank.x, ank.y, 0.0))
        with b.at(bone='foot.' + n):
            b.ball(tuple(ank), 0.05, JOINT, sides=6, rings=3)
            b.hull([a0 + fd * a + fp * w + Vector((0, 0, z)) for a, w0, zt in ((-0.03, 0.038, 0.062), (0.085, 0.032, 0.05))
                    for w in (-w0, w0) for z in (0.0, zt)], LEG_LT)
            b.hull([a0 + fd * a + fp * w + Vector((0, 0, z)) for a, w0, zt in ((0.075, 0.03, 0.046), (TOE, 0.024, 0.036))
                    for w in (-w0, w0) for z in (0.0, zt)], LEG)
            for c in (-1, 1):
                b.hull([a0 + fd * (TOE - 0.015) + fp * (c * 0.012 + w) + Vector((0, 0, z)) for w in (-0.011, 0.011)
                        for z in (0.004, 0.03)] + [a0 + fd * (TOE + 0.05) + fp * (c * 0.035)], CLAW)

    mesh = b.finish(collection, ao=0.7, fade=0.22)

    bones = [
        ('root', (0, 0, 0), (0, 0.3, 0), None),
        ('body', (0, 0.0, 0.40), (0, -0.30, 0.40), 'root'),
        ('thorax', (0, -0.12, 0.42), (0, -0.44, 0.42), 'body'),
        ('head', HEAD_P, NOSE, 'thorax'),
    ]
    for s, S_ in ((1, 'L'), (-1, 'R')):
        bones.append(('mandible.' + S_, MAND_P[s], MAND_P[s] + Vector((-s * 0.05, -0.22, -0.01)), 'head'))
        d = Vector((s * 0.55, -0.50, 0.67)).normalized()
        bones.append(('antenna.' + S_, ANT_P[s], ANT_P[s] + d * ANT_LEN, 'head'))
    for p, s, n in leg_names():
        hip, knee, ank, _, _ = REST[n]
        bones += [('thigh.' + n, hip, knee, PARENT[p]), ('shin.' + n, knee, ank, 'thigh.' + n),
                  ('foot.' + n, ank, ank + foot_dir(p, s) * TOE + Vector((0, 0, -ANKLE_Z + 0.01)), 'shin.' + n)]
    arm = kit.make_armature('ScarabRig', bones, collection)
    kit.skin(mesh, arm)
    return arm, mesh


# =============================================================== animation

FPS = 24
WALK = dict(frames=24, duty=0.60, drop=0.010, lift=0.075, tip=0.35, bob=0.008, yaw=0.035, roll=0.022)
WALK['stride'] = 0.55 * WALK['duty'] * WALK['frames'] / FPS
WALK['speed'] = WALK['stride'] / (WALK['duty'] * WALK['frames'] / FPS)
FLEE = dict(frames=8, duty=0.50, drop=-0.025, lift=0.10, tip=0.45, bob=0.012, yaw=0.05, roll=0.03, amp=2.0)
FLEE['stride'] = 2.6 * FLEE['duty'] * FLEE['frames'] / FPS
FLEE['speed'] = FLEE['stride'] / (FLEE['duty'] * FLEE['frames'] / FPS)
TRIPOD = {'L3': 0.0, 'R2': 0.03, 'L1': 0.06, 'R3': 0.5, 'L2': 0.53, 'R1': 0.56}     # three legs at a time
PHASE = TRIPOD


def foot_state(phase, w=WALK):
    """-> (forward offset, lift, tip angle, planted)."""
    S, duty = w['stride'], w['duty']
    phase %= 1.0
    if phase < duty:
        return S / 2 * (1 - 2 * phase / duty), 0.0, 0.0, True
    v = (phase - duty) / (1 - duty)
    return -S / 2 + S * kit.smooth(v), w['lift'] * math.sin(math.pi * v) ** 1.2, w['tip'] * math.sin(math.pi * v), False


def foot_rot(p, s, tip):
    """Foot rotation that lifts the claws by `tip` radians."""
    if abs(tip) < 1e-6:
        return Matrix.Identity(4)
    return Matrix.Rotation(tip, 4, foot_dir(p, s).cross(Vector((0, 0, 1))))


def planted():
    return {n: (stance_target(p, s), Matrix.Identity(4), rest_pole(p, s)) for p, s, n in leg_names()}


def params(**kw):
    """One pose, as numbers that can be blended."""
    P = dict(rz=0.0, ry=0.0, rpitch=0.0, rroll=0.0, z=0.0, x=0.0, pitch=0.0, roll=0.0, yaw=0.0,
             th_rx=0.0, th_rz=0.0, head_rx=0.0, head_rz=0.0, mand=(0.0, 0.0), antL=(0.0, 0.0), antR=(0.0, 0.0),
             feet=None)
    P.update(kw)
    if P['feet'] is None:
        P['feet'] = planted()
    return P


def mix(a, b, k):
    if isinstance(a, tuple):
        return tuple(x + (y - x) * k for x, y in zip(a, b))
    return a + (b - a) * k


def carried(rig, pose, bone):
    """Matrix that moves a rest-space point along with a bone."""
    return rig.fk(pose)[bone] @ rig.rest[bone].inverted()


def make_pose(rig, P, label=''):
    pose = {
        'root': (Ry(P['rroll']) @ Rx(P['rpitch']), Vector((0, P['ry'], P['rz']))),
        'body': (Rz(P['yaw']) @ Ry(P['roll']) @ Rx(P['pitch']), Vector((P['x'], 0, P['z']))),
        'thorax': (Rz(P['th_rz']) @ Rx(P['th_rx']), None),
        'head': (Rz(P['head_rz']) @ Rx(P['head_rx']), None),
        'mandible.L': (Rz(P['mand'][0]), None),
        'mandible.R': (Rz(-P['mand'][1]), None),
        'antenna.L': (Rz(P['antL'][1]) @ Rx(P['antL'][0]), None),     # (forward-down tilt, swing out and back)
        'antenna.R': (Rz(-P['antR'][1]) @ Rx(P['antR'][0]), None),
    }
    feet = P['feet'](rig, pose) if callable(P['feet']) else P['feet']
    world = rig.fk(pose)
    for p, s, n in leg_names():
        ankle, Wf, pole = feet[n]
        _, _, _, Ft0, Fs0 = REST[n]
        hip = world['thigh.' + n].translation
        _, _, Ft, Fs, ok = solve_leg(hip, ankle, pole, *LEN[p])
        Wt, Ws = Ft @ Ft0.inverted(), Fs @ Fs0.inverted()
        pose['thigh.' + n] = (rig.delta(world, PARENT[p]).inverted() @ Wt, None)
        pose['shin.' + n] = (Wt.inverted() @ Ws, None)
        pose['foot.' + n] = (Ws.inverted() @ Wf, None)
        if not ok:
            print('  leg %s out of reach in %s' % (n, label))
    return pose


def bump(t, t0, t1):
    v = max(0.0, min(1.0, (t - t0) / (t1 - t0)))
    return math.sin(math.pi * v) ** 2


def curve(t, pts):
    if t <= pts[0][0]:
        return pts[0][1]
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * kit.smooth((t - t0) / (t1 - t0))
    return pts[-1][1]


def idle_P(t):
    """Every term is zero at t = 0, so Idle starts and ends on the rest stance (where Dig starts and Rise ends)."""
    a = 2 * math.pi * t
    br = 0.5 * (1 - math.cos(2 * a))                     # breathing, 0..1
    chew = 0.5 * (1 - math.cos(4 * a))
    lift = bump(t, 0.50, 0.68)                            # the left fore-foot lifts, taps and sets down in place
    feet = planted()
    p0 = stance_target(1, 1)
    feet['L1'] = (p0 + Vector((0, -0.02 * lift, 0.06 * lift)), foot_rot(1, 1, 0.35 * lift), rest_pole(1, 1))
    return params(z=-0.006 * br, pitch=0.010 * br, roll=-0.012 * lift, th_rx=0.025 * br, th_rz=0.03 * math.sin(a),
                  head_rz=0.10 * math.sin(a) + 0.03 * math.sin(3 * a), head_rx=0.04 * math.sin(2 * a),
                  mand=(0.16 * chew, 0.16 * chew),
                  antL=(0.16 * math.sin(2 * a) + 0.10 * math.sin(3 * a), 0.22 * math.sin(a) + 0.08 * math.sin(4 * a)),
                  antR=(0.14 * math.sin(2 * a + 0.0) - 0.08 * math.sin(a), -0.18 * math.sin(a) + 0.10 * math.sin(3 * a)),
                  feet=feet)


def graze_P(t):
    """Head down, the toothed front edge scraping the dust; the fore-legs rake turn about."""
    a = 2 * math.pi * t
    feet = planted()
    for s, n, off in ((1, 'L1', 0.0), (-1, 'R1', 0.5)):
        ph = (3 * t + off) % 1.0
        base = stance_target(1, s) + Vector((-s * 0.05, -0.05, 0))
        if ph < 0.6:                                      # drag back through the dust
            y, z, tip = -0.06 + 0.13 * kit.smooth(ph / 0.6), 0.0, 0.0
        else:                                             # lift and reach forward again
            v = (ph - 0.6) / 0.4
            y, z, tip = 0.07 - 0.13 * kit.smooth(v), 0.06 * math.sin(math.pi * v), 0.4 * math.sin(math.pi * v)
        feet[n] = (base + Vector((0, y, z)), foot_rot(1, s, tip), rest_pole(1, s))
    chew = 0.5 * (1 - math.cos(6 * a))
    return params(z=-0.035 + 0.005 * math.sin(6 * a), pitch=0.05, th_rx=0.08 + 0.015 * math.sin(6 * a),
                  head_rx=0.17 + 0.04 * math.sin(6 * a + 0.8), head_rz=0.15 * math.sin(2 * a),
                  th_rz=0.05 * math.sin(2 * a - 0.5), roll=0.012 * math.sin(2 * a),
                  mand=(0.06 + 0.22 * chew, 0.06 + 0.22 * chew),
                  antL=(0.30 + 0.06 * math.sin(4 * a), -0.10 + 0.12 * math.sin(2 * a + 1.0)),
                  antR=(0.30 + 0.06 * math.sin(4 * a + 1.5), -0.10 - 0.12 * math.sin(2 * a + 1.0)),
                  feet=feet)


def walk_P(t, w=WALK, phase=None):
    phase = phase or TRIPOD
    a = 2 * math.pi * t
    k = w.get('amp', 1.0)
    feet = {}
    for p, s, n in leg_names():
        fa, lift, tip, _ = foot_state(t + phase[n], w)
        base = stance_target(p, s)
        feet[n] = (Vector((base.x, base.y - fa, ANKLE_Z + lift)), foot_rot(p, s, tip), rest_pole(p, s))
    yaw = w['yaw'] * math.sin(a + 0.6)
    run = k > 1.5
    return params(z=-w['drop'] + w['bob'] * math.cos(2 * a + 0.5), x=0.010 * math.sin(a + 0.3), yaw=yaw,
                  roll=w['roll'] * math.sin(a + 0.2), pitch=(0.05 if run else 0.0) + 0.01 * k * math.sin(2 * a + 1.0),
                  th_rz=-0.6 * yaw, th_rx=(-0.04 if run else 0.0) + 0.015 * math.sin(2 * a - 0.4),
                  head_rz=-0.5 * yaw, head_rx=(-0.06 if run else 0.0) + 0.03 * math.sin(2 * a - 1.0),
                  mand=(0.04, 0.04) if run else (0.03 + 0.03 * math.sin(a), 0.03 - 0.03 * math.sin(a)),
                  antL=((-0.45 if run else 0.05) + 0.08 * math.sin(2 * a - 1.4), (0.55 if run else 0.0) + 0.10 * math.sin(a - 1.0)),
                  antR=((-0.45 if run else 0.05) + 0.08 * math.sin(2 * a - 1.6), (0.55 if run else 0.0) - 0.10 * math.sin(a - 1.0)),
                  feet=feet)


DIG = dict(depth=1.02, fwd=0.24, pitch=0.42)


def tucked(p, s):
    """Where a foot folds to against the body (rest space)."""
    return Vector((s * (HIP_X[p] + 0.24), PAIRS[p] + BIAS[p] * 0.35, HIP_Z[p] + 0.02))


def tuck_pole(p, s):
    return Vector((s * 0.6, POLE_Y[p], 1.0))


def dig_P(t):
    """From the rest stance: tilts nose down, rakes with the fore-legs, rocks and sinks out of sight."""
    k_in = kit.smooth(t / 0.30)
    rock = math.sin(2 * math.pi * 3 * t) * kit.smooth(t / 0.2) * (1 - kit.smooth((t - 0.85) / 0.15))
    sink = curve(t, [(0, 0), (0.20, -0.03), (0.50, -0.34), (1, -DIG['depth'])])
    pitch = curve(t, [(0, 0), (0.32, DIG['pitch'] * 0.8), (1, DIG['pitch'])])
    y = curve(t, [(0, 0), (0.25, 0.0), (1, -DIG['fwd'])])

    def feet(rig, pose):
        M = carried(rig, pose, 'root')
        M3 = M.to_3x3().to_4x4()
        k_leg = kit.smooth(t / 0.22)
        k_tuck = kit.smooth((t - 0.45) / 0.45)
        out = {}
        for p, s, n in leg_names():
            loc = stance_target(p, s)
            if p == 1:                                    # rake: four quick strokes, left and right in turn
                ph = 2 * math.pi * 4 * t + (0 if s > 0 else math.pi)
                loc += Vector((-s * 0.04, 0.12 * math.sin(ph), 0.06 * max(0.0, math.cos(ph)))) * kit.smooth(t / 0.12)
            else:                                         # the others shove the body down and forward
                ph = 2 * math.pi * 2 * t + (0 if (p + (s > 0)) % 2 else math.pi)
                loc += Vector((0, 0.06 * math.sin(ph), 0.03 * max(0.0, math.cos(ph)))) * k_leg
            loc = loc.lerp(tucked(p, s), k_tuck)
            pole = rest_pole(p, s).lerp(tuck_pole(p, s), k_tuck)
            world = M @ loc
            tg = stance_target(p, s).lerp(world, k_leg)
            out[n] = (tg, M3 if k_leg > 0.999 else Matrix.Identity(4).lerp(M3, k_leg), (M3 @ pole.to_4d()).to_3d())
        return out
    return params(rz=sink, ry=y, rpitch=pitch, rroll=0.07 * rock, th_rx=0.10 * k_in, th_rz=0.05 * rock,
                  head_rx=0.28 * k_in, head_rz=0.12 * rock, mand=(0.25 * k_in, 0.25 * k_in),
                  antL=(-0.30 * k_in, 0.85 * k_in), antR=(-0.30 * k_in, 0.85 * k_in), feet=feet)


RISE = dict(depth=0.86, back=0.40, pitch=-0.50)


def rise_P(t):
    """Starts out of sight under the ground, nose up; claws up through the crust and lands in the rest stance."""
    pitch = curve(t, [(0, RISE['pitch']), (0.35, RISE['pitch'] * 0.85), (0.70, 0.08), (0.86, -0.02), (1, 0)])
    y = curve(t, [(0, RISE['back']), (0.70, -0.03), (1, 0)])
    z = curve(t, [(0, -RISE['depth']), (0.55, 0.10), (0.74, 0.02), (0.88, -0.012), (1, 0)])
    burst = math.sin(math.pi * kit.smooth(t / 0.8))
    k_out = kit.smooth((t - 0.6) / 0.4)                  # antennae and head back to rest

    def feet(rig, pose):
        M = carried(rig, pose, 'root')
        M3 = M.to_3x3().to_4x4()
        land = kit.smooth((t - 0.52) / 0.40)
        reach = kit.smooth(t / 0.30) * (1 - land)
        out = {}
        for p, s, n in leg_names():
            loc = tucked(p, s).lerp(stance_target(p, s), kit.smooth(t / 0.45))
            if p == 1:                                    # fore-legs reach up and forward and haul
                loc += Vector((s * 0.02, -0.22, 0.20)) * reach
            elif p == 3:
                loc += Vector((0, 0.10, -0.02)) * burst
            pole = tuck_pole(p, s).lerp(rest_pole(p, s), kit.smooth(t / 0.45))
            body_tg = M @ loc
            ground = stance_target(p, s)
            ground.z += 0.07 * math.sin(math.pi * land)
            tg = body_tg.lerp(ground, land)
            Wf = M3 if land < 1e-6 else Matrix.Identity(4).lerp(M3, 1 - land)
            out[n] = (tg, Wf, (M3 @ pole.to_4d()).to_3d().lerp(rest_pole(p, s), land))
        return out
    return params(rz=z, ry=y, rpitch=pitch, th_rx=0.10 * (1 - k_out) - 0.06 * burst, head_rx=0.20 * (1 - k_out) - 0.10 * burst,
                  mand=(0.30 * burst, 0.30 * burst), antL=(-0.30 * (1 - k_out), 0.85 * (1 - k_out)),
                  antR=(-0.30 * (1 - k_out), 0.85 * (1 - k_out)), feet=feet)


CLIPS = (('Idle', 96, idle_P), ('Graze', 72, graze_P), ('Dig', 24, dig_P), ('Rise', 22, rise_P),
         ('Flee', FLEE['frames'], lambda t: walk_P(t, FLEE)), ('Walk', WALK['frames'], walk_P))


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
        act['speed'] = {'Walk': WALK['speed'], 'Flee': FLEE['speed']}.get(name, 0.0)
        actions[name] = (act, n)
    return rig, actions


# =============================================================== measurements

def gait_check(arm, rig, act, n, w, speeds=None):
    """Worst foot slide (cm) of a planted foot against where the ground carries it, and worst ground
    penetration (cm), measured on the evaluated armature at every frame. speeds, if given, collects
    how fast the planted feet actually travel backward (m/s), frame to frame."""
    scene = bpy.context.scene
    arm.animation_data.action = act
    worst_slide = worst_sink = 0.0
    last = {}
    for fr in range(n + 1):
        scene.frame_set(fr + 1)
        ev = arm.evaluated_get(bpy.context.evaluated_depsgraph_get())
        for p, s, name in leg_names():
            M = ev.pose.bones['foot.' + name].matrix @ rig.rest['foot.' + name].inverted()
            a0 = stance_target(p, s)
            heel = Vector((a0.x, a0.y, 0.0))
            toe = heel + foot_dir(p, s) * TOE
            ph, toe_w = M @ heel, M @ toe
            worst_sink = max(worst_sink, -ph.z, -toe_w.z)
            fa, _, _, down = foot_state(fr / n + PHASE[name], w)
            if down:
                want = Vector((0, -fa, 0))
                worst_slide = max(worst_slide, (ph - heel - want).length, (toe_w - toe - want).length)
                if speeds is not None and name in last:
                    speeds.append((ph.y - last[name].y) * FPS)
            last[name] = ph if down else None
            if last[name] is None:
                del last[name]
    return worst_slide * 100, worst_sink * 100


def check_walk(arm, rig):
    act = bpy.data.actions['Walk']
    return gait_check(arm, rig, act, WALK['frames'], WALK)


def evaluated_z(mesh, frame):
    bpy.context.scene.frame_set(frame)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = bpy.data.meshes.new_from_object(mesh.evaluated_get(dg))
    zs = [v.co.z for v in ev.vertices]
    bpy.data.meshes.remove(ev)
    return min(zs), max(zs)


def measure(arm, mesh, rig, actions):
    """Everything the review needs, by measurement."""
    print('MODEL scarab: %d triangles, %d materials, %d bones' % (kit.tri_count(mesh), len(mesh.data.materials), len(arm.data.bones)))
    xs = [v.co.x for v in mesh.data.vertices]
    ys = [v.co.y for v in mesh.data.vertices]
    zs = [v.co.z for v in mesh.data.vertices]
    body = [v.co for v in mesh.data.vertices if abs(v.co.x) < 0.30]
    print('SIZE: body length %.2f m (mandible tip to tail tip), %.2f m with legs, width %.2f m, height %.2f m, min z %.3f'
          % (max(c.y for c in body) - min(c.y for c in body), max(ys) - min(ys), max(xs) - min(xs), max(zs), min(zs)))
    for name, w in (('Walk', WALK), ('Flee', FLEE)):
        act, n = actions[name]
        sp = []
        slide, sink = gait_check(arm, rig, act, n, w, sp)
        print('GAIT %s: %d frames, stride %.3f m, duty %.2f, speed property %.3f m/s, planted feet measured at %.3f..%.3f m/s, '
              'worst foot slide %.2f cm, worst ground penetration %.2f cm' % (name, n, w['stride'], w['duty'], act['speed'],
                                                                             min(sp), max(sp), slide, sink))
    for name, fr in (('Dig', None), ('Rise', 1)):
        act, n = actions[name]
        arm.animation_data.action = act
        fr = fr or n + 1
        lo, hi = evaluated_z(mesh, fr)
        print('BURIED %s frame %d of %d: highest vertex z = %.3f m (%s)' % (name, fr, n + 1, hi, 'below ground' if hi < 0 else 'NOT BELOW GROUND'))
    head_vs = set()
    gi = {g.name: g.index for g in mesh.vertex_groups}
    for v in mesh.data.vertices:
        if any(g.group in (gi['head'], gi['mandible.L'], gi['mandible.R']) and g.weight > 0.5 for g in v.groups):
            head_vs.add(v.index)
    act, n = actions['Graze']
    arm.animation_data.action = act
    lo_head, hi_head = 9, -9
    worst_ground = 9
    for fr in range(1, n + 1, 3):
        bpy.context.scene.frame_set(fr)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = bpy.data.meshes.new_from_object(mesh.evaluated_get(dg))
        hz = [ev.vertices[i].co.z for i in head_vs]
        lo_head, hi_head = min(lo_head, min(hz)), max(hi_head, min(hz))
        worst_ground = min(worst_ground, min(v.co.z for v in ev.vertices))
        bpy.data.meshes.remove(ev)
    print('GRAZE: lowest point of the head per frame ranges %.3f .. %.3f m; lowest vertex overall %.3f m' % (lo_head, hi_head, worst_ground))
    for name, (act, n) in actions.items():
        arm.animation_data.action = act
        lo = min(evaluated_z(mesh, fr)[0] for fr in range(1, n + 2, 2))
        if name not in ('Dig', 'Rise'):
            print('  %-5s lowest vertex %.3f m' % (name, lo))


def last_frames_connected(arm, mesh, actions):
    """integrity.py checks frames 1..n; a one-shot clip also ends on frame n + 1, so check that too."""
    import integrity
    me = mesh.data
    isl = integrity.islands_of(me)
    for name in ('Dig', 'Rise'):
        act, n = actions[name]
        arm.animation_data.action = act
        bpy.context.scene.frame_set(n + 1)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = bpy.data.meshes.new_from_object(mesh.evaluated_get(dg))
        bad, _ = integrity.floating(ev, isl)
        print('  %-5s floating parts on its last frame (%d): %d' % (name, n + 1, sum(len(c) for c in bad)))
        bpy.data.meshes.remove(ev)


POSE_SHOTS = [('Graze', 0.25), ('Flee', 0.3), ('Dig', 0.45), ('Rise', 0.6)]


# =============================================================== run on its own

def _import_integrity():
    saved = sys.argv
    sys.argv = [saved[0], '--']               # integrity.py checks the models named after '--' when imported
    try:
        import integrity
    finally:
        sys.argv = saved
    return integrity


def sheet(paths, out, cols=None):
    """Join review renders into one image (Blender's own image API, no extra packages)."""
    import numpy as np
    ims = [bpy.data.images.load(p) for p in paths]
    w, h = ims[0].size
    cols = cols or len(ims)
    rows = (len(ims) + cols - 1) // cols
    canvas = np.zeros((rows * h, cols * w, 4), dtype=np.float32)
    for k, im in enumerate(ims):
        px = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
        r, c = rows - 1 - k // cols, k % cols
        canvas[r * h:(r + 1) * h, c * w:(c + 1) * w] = px
    res = bpy.data.images.new('sheet', cols * w, rows * h, alpha=True)
    res.pixels[:] = canvas.ravel()
    res.filepath_raw = out
    res.file_format = 'PNG'
    res.save()
    for im in ims + [res]:
        bpy.data.images.remove(im)
    print('SHEET', out)


def main(steps):
    root = os.path.dirname(os.path.dirname(HERE))
    out = os.path.join(root, 'art', 'renders', 'scarab')
    models = os.path.join(root, 'art', 'models')
    os.makedirs(out, exist_ok=True)

    if 'check' in steps:
        integ = _import_integrity()
        integ.check('scarab')

    coll = kit.clean_scene()
    scene = bpy.context.scene
    scene.render.fps = FPS
    arm, mesh = build(coll)
    rig, actions = animate(arm)
    if 'check' in steps:
        last_frames_connected(arm, mesh, actions)
        measure(arm, mesh, rig, actions)
        slide, sink = check_walk(arm, rig)
        print('WALK CHECK: worst foot slide %.2f cm, worst ground penetration %.2f cm, speed %.2f m/s' % (slide, sink, WALK['speed']))

    renders = [s for s in steps if s in ('views', 'sil', 'walk', 'flee', 'poses', 'dig', 'glb')]
    if not renders:
        return
    size, tz = REVIEW['size'], REVIEW['target_z']
    kit.studio_floor(coll)
    kit.dress(coll, clear=lambda x, y: abs(x) < size * 0.42 + 0.3 or y < -6)
    kit.stage(coll, mist=(60, 400))
    cam = kit.camera(coll, (0, -5, 1), (0, 0, tz), lens=50)

    def shot(name, az, el, dist, frame, res=(800, 800), samples=48, target=None):
        a, e = math.radians(az), math.radians(el)
        tgt = Vector(target or (0, 0, tz))
        cam.location = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist * size + tgt
        kit.look_at(cam, tgt)
        path = os.path.join(out, 'scarab_%s.png' % name)
        kit.render(path, res=res, samples=samples, frame=frame)
        return path

    idle_act = actions['Idle'][0]
    if 'views' in steps:
        arm.animation_data.action = idle_act
        shot('front', 28, 10, 1.75, 1)
        shot('side', 90, 5, 1.75, 1)
        shot('back', 205, 12, 1.75, 1)
        shot('top', 20, 62, 1.9, 1)
        shot('head', 22, 16, 0.62, 1, target=(0, -0.45, 0.36))
    if 'sil' in steps:
        arm.animation_data.action = idle_act
        kit.silhouette([mesh], True)
        shot('sil', 62, 4, 1.75, 1, res=(500, 500), samples=8)
        kit.silhouette([mesh], False)
    for clip, step in (('Walk', 'walk'), ('Flee', 'flee')):
        if step in steps:
            act, n = actions[clip]
            arm.animation_data.action = act
            paths = [shot('%s%d' % (step, i), 78, 5, 1.75, 1 + round(i * n / 8), res=(420, 560), samples=24) for i in range(8)]
            sheet(paths, os.path.join(out, 'scarab_%s_sheet.png' % step), cols=8)
    if 'poses' in steps:
        for name, fr in POSE_SHOTS:
            act, n = actions[name]
            arm.animation_data.action = act
            shot('pose_%s_%d' % (name, int(fr * 100)), 62, 8, 1.75, 1 + round(fr * n), res=(480, 480), samples=24)
    if 'dig' in steps:
        for name in ('Dig', 'Rise', 'Graze', 'Idle'):
            act, n = actions[name]
            arm.animation_data.action = act
            k = 6 if name in ('Dig', 'Rise') else 4
            frames = [1 + round(i * n / (k - 1)) for i in range(k)] if name in ('Dig', 'Rise') else [1 + round(i * n / k) for i in range(k)]
            paths = [shot('%s_f%02d' % (name.lower(), fr), 58, 9, 1.85, fr, res=(420, 420), samples=24) for fr in frames]
            sheet(paths, os.path.join(out, 'scarab_%s_sheet.png' % name.lower()), cols=len(paths))
    if 'glb' in steps:
        for o in bpy.data.objects:
            o.select_set(o in (arm, mesh))
        bpy.context.view_layer.objects.active = arm
        arm.animation_data.action = idle_act
        scene.frame_set(1)
        path = os.path.join(models, 'Scarab.glb')
        bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_copyright='Beyound-U · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0', export_apply=False,
                                  export_animations=True, export_animation_mode='ACTIONS', export_vertex_color='ACTIVE',
                                  export_all_vertex_colors=False, export_force_sampling=True, export_yup=True)
        print('GLB %s %.0f KB' % (path, os.path.getsize(path) / 1024))
        game = os.path.join(root, 'game', 'public', 'models', 'Scarab.glb')
        shutil.copyfile(path, game)
        print('GLB copied to %s' % game)
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(models, 'scarab.blend'))


if __name__ == '__main__':
    _args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    main(_args or ['check', 'views', 'sil', 'walk', 'flee', 'poses', 'dig', 'glb'])
