# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Colony set 3: the storage tank (keeps a stock of goods safe from raiders) and the rover bay (an open charging bay the
player parks the rover in). Builds, checks, exports and renders.
blender -b --factory-startup -P export_colony3.py -- <out_dir> [render_dir | norender] [only=name,name] [nocopy]

One GLB per model, one object each, vertex colours, +Z up, front facing -Y, origin on the ground at the centre, base
sunk 4 cm.
Storage tank: everything below 1.2 m stays within 1.25 m of the origin (the game collides with it as a circle of about
1.2 m); nothing reaches past 1.45 m.
Rover bay: the rover drives on and off at the front (-Y) and parks in the middle, facing -Y, its back to the charging
pylon at +Y. The deck's top is flat at exactly DECK_TOP; the middle PARK_HX x PARK_HY (half sizes) is kept clear of
every post and the pylon. The script prints the x, y and ground radius of every part that should block walking (the
four posts and the pylon); the game collides with exactly these. The rover (game/public/models/rover.glb) is parked in
the bay and measured against it.
GLB copies go to game/public/models, icons to game/public/icons (unless nocopy)."""
import math, os, shutil, sys
sys.dont_write_bytecode = True
import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit
from kit import T, Rx, Ry, Rz

_argv = sys.argv
sys.argv = ['integrity', '--']          # integrity.py checks the models named on its command line; name none
import integrity
sys.argv = _argv

ARGS = sys.argv[sys.argv.index('--') + 1:]
OUT = ARGS[0]
ONLY = next((a[5:].split(',') for a in ARGS[1:] if a.startswith('only=')), None)
NOCOPY = 'nocopy' in ARGS[1:]
rest = [a for a in ARGS[1:] if not a.startswith('only=') and a != 'nocopy']
RENDERS = None if rest[:1] == ['norender'] else (rest[0] if rest else os.path.join(HERE, '..', 'renders', 'colony3'))
GAME = os.path.normpath(os.path.join(HERE, '..', '..', 'game', 'public'))
os.makedirs(OUT, exist_ok=True)
I4 = Matrix.Identity(4)

CREAM_2 = '#E0CDB2'                     # the base's second cream (as on the shelter)
CELL = '#22346A'                        # solar cells: dark blue (as on the solar array)


# ---------------------------------------------------------------- helpers

def beam(b, p0, p1, w, color, ext=0.03, **kw):
    """A box running from p0 to p1, a little longer at both ends so it sinks into what it joins."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    w = w if isinstance(w, tuple) else (w, w)
    return b.box((p0 + p1) / 2, (w[0], w[1], d.length + 2 * ext), color, rot=rot, **kw)


def skin(b, rings, color, band=None, mat='matte', caps=(True, True), capcol=(None, None), m=None):
    """Skin through rings of points (all rings the same length). band(i, k) colours segment i, side k."""
    tb = bmesh.new()
    vr = [[tb.verts.new(Vector(p)) for p in r] for r in rings]
    n = len(vr[0])
    fc = {}
    for i in range(len(vr) - 1):
        for k in range(n):
            j = (k + 1) % n
            f = tb.faces.new((vr[i][k], vr[i][j], vr[i + 1][j], vr[i + 1][k]))
            if band:
                c = band(i, k)
                if c is not None:
                    fc[f] = c
    for end, (on, c) in enumerate(zip(caps, capcol)):
        if on:
            f = tb.faces.new(list(reversed(vr[0])) if end == 0 else vr[-1])
            if c:
                fc[f] = c
    return b._done(tb, color, mat=mat, facecolors=fc, m=m)


def tube(b, path, r, color, sides=6, **kw):
    """A round tube along a path of points (rings carried along the path, so they do not twist)."""
    path = [Vector(p) for p in path]
    rings, nrm = [], None
    for i, p in enumerate(path):
        t = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
        if nrm is None:
            nrm = t.cross(Vector((1, 0, 0)) if abs(t.x) < 0.9 else Vector((0, 1, 0)))
        nrm = (nrm - t * nrm.dot(t)).normalized()
        bn = t.cross(nrm)
        rings.append([p + (nrm * math.cos(2 * math.pi * k / sides) + bn * math.sin(2 * math.pi * k / sides)) * r
                      for k in range(sides)])
    return skin(b, rings, color, **kw)


def inset_poly(pts, d):
    """A 2D outline moved inward by d (mitred corners); a negative d moves it outward."""
    pts = [Vector(p) for p in pts]
    n = len(pts)
    area = sum(pts[i].x * pts[(i + 1) % n].y - pts[(i + 1) % n].x * pts[i].y for i in range(n))
    s = 1 if area > 0 else -1
    out = []
    for i in range(n):
        p0, p1, p2 = pts[i - 1], pts[i], pts[(i + 1) % n]
        e1, e2 = (p1 - p0).normalized(), (p2 - p1).normalized()
        n1, n2 = Vector((-e1.y, e1.x)) * s, Vector((-e2.y, e2.x)) * s
        bis = n1 + n2
        bis = n1 if bis.length < 1e-6 else bis.normalized()
        out.append(p1 + bis * (d / max(0.35, bis.dot(n1))))
    return out


def on_face(angle, r, z=0.0):
    """Frame on the face of an upright 8-sided body that looks toward `angle` (degrees): local +Y points out of the
    face, local +Z up, local +X along the face."""
    a = math.radians(angle)
    return T(r * math.cos(a), r * math.sin(a), z) @ Rz(a - math.pi / 2)


def outward(angle):
    a = math.radians(angle)
    return Vector((math.cos(a), math.sin(a), 0))


def view_dir(az, el):
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))


def part_verts(parts):
    """Positions of the parts' vertices, with their neighbours (an inset adds an outer ring of new vertices)."""
    vs = {w for prt in parts for p in prt.verts if p.is_valid for f in p.link_faces for w in f.verts}
    return [w.co.copy() for w in vs]


# ---------------------------------------------------------------- storage tank

TANK_R = 0.91                           # corner radius of the tank's main shell
TANK_F = TANK_R * math.cos(math.pi / 8)  # its flats
TANK_GROUND_R, TANK_MAX_R = 1.25, 1.45  # below 1.2 m nothing past 1.25 m from the origin; nothing at all past 1.45 m


def storagetank(b, v):
    """One fat upright tank on a plinth. Default loft phase: face k of an 8-sided loft looks toward 45 + 45k degrees,
    so faces look along the axes and the diagonals; the corners are at 22.5 + 45k. Loading hatch on the front face (270),
    fill gauge on the front-right face (315), outlet pipe and valve on the right (0), step rungs on the left (180), a vent on
    the dome at the back left (135)."""
    solid = []
    solid.append(b.loft([(0, 0, -0.04, 1.12, 1.12), (0, 0, 0.10, 1.12, 1.12), (0, 0, 0.18, 1.02, 1.02)], 'grey_dk',
                        sides=8, caps=(False, True), band=lambda i, k: (('grey_dk', 'plum')[k % 2], 'warm_grey')[i]))

    # the shell: orange foot band, cream body with a striped weld belt round the middle, orange shoulder band, dome
    def shell_band(i, k):
        cr = ('cream', CREAM_2)[k % 2]
        return ('orange_dk', 'orange', 'grey_dk', cr, 'grey_dk', ('orange', 'grey_dk')[k % 2], 'grey_dk', cr, 'grey_dk',
                'orange', 'warm_grey', 'cream_dk', cr, cr, 'cream_dk')[i]
    solid.append(b.loft([(0, 0, 0.14, 0.80, 0.80), (0, 0, 0.22, 0.93, 0.93), (0, 0, 0.40, 0.93, 0.93),
                         (0, 0, 0.43, TANK_R, TANK_R), (0, 0, 1.10, TANK_R, TANK_R), (0, 0, 1.14, 0.94, 0.94),
                         (0, 0, 1.24, 0.94, 0.94), (0, 0, 1.28, TANK_R, TANK_R), (0, 0, 1.77, TANK_R, TANK_R),
                         (0, 0, 1.80, 0.945, 0.945), (0, 0, 1.93, 0.945, 0.945), (0, 0, 1.97, 0.90, 0.90),
                         (0, 0, 2.09, 0.84, 0.84), (0, 0, 2.21, 0.70, 0.70), (0, 0, 2.31, 0.50, 0.50),
                         (0, 0, 2.36, 0.30, 0.30)], 'cream', sides=8, caps=(False, True), band=shell_band))
    # buttress gussets on the four corners beside the front and back faces: inner face upright, outer face sloping
    for k in (1, 2, 5, 6):
        a = math.radians(22.5 + 45 * k)
        b.box((math.cos(a) * 0.955, math.sin(a) * 0.955, 0.38), (0.20, 0.10, 0.48), 'grey_dk', rot=Rz(a),
              taper=(0.3, 1.0), slant=(-0.07, 0))
    # the loading hatch: orange frame, dark leaf, a lock bar with a cyan lock light, a sill on the plinth
    with b.at(on_face(270, TANK_F)):
        fr = b.box((0, 0.035, 0.64), (0.58, 0.17, 0.80), 'orange', taper=(0.92, 1.0))
        b.inset(fr.where(lambda f: f.normal.dot(outward(270)) > 0.9), 0.07, -0.04, inner='plum', rim='orange_dk')
        b.box((0, 0.085, 0.66), (0.52, 0.06, 0.11), 'grey_dk')
        b.box((-0.12, 0.12, 0.66), (0.12, 0.03, 0.07), 'cyan', mat='glow_cyan')
        b.box((0, 0.17, 0.205), (0.70, 0.22, 0.07), 'grey_dk', taper=(0.9, 0.8))
    # fill gauge: a dark frame, a recessed strip, the glowing level (about two thirds full), an orange cap
    with b.at(on_face(315, TANK_F)):
        g = b.box((0, 0.01, 1.08), (0.24, 0.12, 1.24), 'grey_dk')
        b.inset(g.where(lambda f: f.normal.dot(outward(315)) > 0.9), 0.045, -0.03, inner='plum', rim='grey_dk')
        b.box((0, 0.045, 0.85), (0.13, 0.04, 0.72), 'cyan', mat='glow_cyan')
        b.box((0, 0.02, 1.72), (0.30, 0.15, 0.08), 'orange')
    # outlet pipe on the right: out of the tank, an elbow, down into the plinth, a valve with a hand wheel
    b.loft([(0, 0, 0.0, 0.075, 0.075), (0, 0, 0.20, 0.075, 0.075)], 'warm_grey', sides=6, caps=(False, False),
           m=T(0.78, 0, 0.98) @ Ry(math.pi / 2))
    b.box((1.00, 0, 0.98), (0.17, 0.17, 0.17), 'grey_dk')
    b.loft([(0, 0, 0.12, 0.075, 0.075), (0, 0, 0.92, 0.075, 0.075)], 'warm_grey', sides=6, caps=(False, False),
           m=T(1.00, 0, 0), band=lambda i, k: ('warm_grey', 'cream_dk')[k % 2])
    b.box((1.00, 0, 0.15), (0.22, 0.22, 0.08), 'grey_dk')
    b.box((1.00, 0, 0.58), (0.22, 0.24, 0.24), 'orange')
    b.box((1.135, 0, 0.58), (0.08, 0.05, 0.05), 'grey_dk')
    b.loft([(0, 0, -0.02, 0.15, 0.15), (0, 0, 0.02, 0.15, 0.15), (0, 0, 0.02, 0.10, 0.10), (0, 0, -0.02, 0.10, 0.10),
            (0, 0, -0.02, 0.15, 0.15)], 'orange', sides=6, caps=(False, False), m=T(1.16, 0, 0.58) @ Ry(math.pi / 2),
           band=lambda i, k: ('orange_dk', 'orange', 'orange_dk', 'orange_dk')[i])
    for size in ((0.03, 0.22, 0.035), (0.03, 0.035, 0.22)):
        b.box((1.16, 0, 0.58), size, 'grey_dk')
    # step rungs up the left side to the top hatch
    with b.at(on_face(180, TANK_F)):
        for z in (0.62, 0.92, 1.40, 1.70):
            b.box((0, 0.06, z), (0.36, 0.18, 0.07), 'grey_dk')
    # top hatch with a handle; a vent with a cyan light at the back left
    b.loft([(0, 0, 2.32, 0.28, 0.28), (0, 0, 2.42, 0.28, 0.28), (0, 0, 2.46, 0.22, 0.22)], 'grey_dk', sides=8,
           caps=(False, True), band=lambda i, k: (('grey_dk', 'plum')[k % 2], 'warm_grey')[i])
    b.box((0, 0, 2.48), (0.28, 0.06, 0.05), 'orange')
    vp = outward(135) * 0.60
    b.loft([(vp.x, vp.y, 2.19, 0.075, 0.075), (vp.x, vp.y, 2.40, 0.075, 0.075), (vp.x, vp.y, 2.46, 0.095, 0.095)],
           'grey_dk', sides=6, caps=(False, True), band=lambda i, k: ('warm_grey', 'orange')[i])
    b.ball((vp.x, vp.y, 2.51), 0.065, 'cyan', sides=6, rings=3, mat='glow_cyan')
    return {'solid': solid, 'tank': True}


# ---------------------------------------------------------------- rover bay

DECK_TOP = 0.12                         # the deck's flat top
DECK_HX, DECK_HY = 2.20, 2.90           # half size of the deck at the ground (4.4 x 5.8 m)
LIP = 0.22                              # the sloped lip's width
TOP_HX, TOP_HY = DECK_HX - LIP, DECK_HY - LIP
TOP_CH = 0.12                           # corner chamfer of the top
RIM = 0.16                              # light rim round the top
IN_HX, IN_HY = TOP_HX - RIM, TOP_HY - RIM
PARK_HX, PARK_HY = 1.20, 1.70           # middle of the deck where the rover parks: no post or pylon here
# the deck top is one flat grid whose cells are the paint: columns (x), and rows (y as a function of x) that bend
# into two chevrons pointing into the bay
COLS = (-IN_HX, -1.36, -1.22, -0.80, 0.0, 0.80, 1.22, 1.36, IN_HX)
CHEV_W, CHEV_K = 0.80, 0.45


def _chev(c):
    return lambda x: c - CHEV_K * min(abs(x), CHEV_W)


ROWS = (lambda x: -IN_HY, _chev(-2.06), _chev(-1.86), _chev(-1.56), _chev(-1.36), lambda x: 1.56, lambda x: 1.70,
        lambda x: IN_HY)
POST_X, POST_Y = 1.76, 2.40             # posts at (+-POST_X, +-POST_Y)
POST_FOOT = 0.19                        # corner radius of a post's foot plate
EAVE_Z = 2.86                           # underside of the eave and tie beams
BEAM_H = 0.20
ROOF_TILT = math.radians(14)            # the two solar trays slope down to the sides from a ridge along Y
TRAY_HX, TRAY_HY, TRAY_T = 2.04, 2.78, 0.10
PYLON = Vector((0.0, 2.20, 0.0))        # charging pylon at the back
PYLON_FOOT = 0.36
PLUG = Vector((0.10, 1.50, 0.50))       # centre of the plug head on the end of the charge arm


def roof_under(x):
    """Height of the trays' underside at x."""
    return EAVE_Z + BEAM_H + (POST_X - abs(x)) * math.tan(ROOF_TILT)


def deck(b):
    tb = bmesh.new()
    G = [[tb.verts.new((x, f(x), DECK_TOP)) for f in ROWS] for x in COLS]
    ni, nj = len(COLS) - 1, len(ROWS) - 1
    fc = {}

    def paint(i, j):
        if j in (1, 3) and i in (3, 4):
            return 'orange'                                        # the chevrons
        if i in (1, 6) and 2 <= j <= 5:
            return 'cream'                                         # the parking lines
        if j == 5 and 2 <= i <= 5:
            return 'cream'                                         # the stop line in front of the pylon
        return 'warm_grey'
    for i in range(ni):
        for j in range(nj):
            fc[tb.faces.new((G[i][j], G[i + 1][j], G[i + 1][j + 1], G[i][j + 1]))] = paint(i, j)
    # the rim: between the chamfered top outline and the grid's edge, as fans (the grid's edge has many points on a line)
    c = TOP_CH
    top = [(-TOP_HX + c, -TOP_HY), (TOP_HX - c, -TOP_HY), (TOP_HX, -TOP_HY + c), (TOP_HX, TOP_HY - c),
           (TOP_HX - c, TOP_HY), (-TOP_HX + c, TOP_HY), (-TOP_HX, TOP_HY - c), (-TOP_HX, -TOP_HY + c)]
    O = [tb.verts.new((x, y, DECK_TOP)) for x, y in top]
    sides = ((O[0], O[1], [G[i][0] for i in range(ni + 1)]), (O[2], O[3], [G[ni][j] for j in range(nj + 1)]),
             (O[4], O[5], [G[i][nj] for i in reversed(range(ni + 1))]), (O[6], O[7], [G[0][j] for j in reversed(range(nj + 1))]))
    for a, bb, p in sides:
        m = len(p) // 2
        fc[tb.faces.new((a, bb, p[m]))] = 'cream_dk'
        for k in range(m):
            fc[tb.faces.new((a, p[k + 1], p[k]))] = 'cream_dk'
        for k in range(m, len(p) - 1):
            fc[tb.faces.new((bb, p[k + 1], p[k]))] = 'cream_dk'
    for a, bb, g in ((O[1], O[2], G[ni][0]), (O[3], O[4], G[ni][nj]), (O[5], O[6], G[0][nj]), (O[7], O[0], G[0][0])):
        fc[tb.faces.new((a, bb, g))] = 'cream_dk'
    # the lip: a gentle slope down from the top edge, then a short steep band into the ground
    rings = [O, [tb.verts.new((p.x, p.y, 0.03)) for p in inset_poly(top, -(LIP - 0.05))],
             [tb.verts.new((p.x, p.y, -0.04)) for p in inset_poly(top, -LIP)]]
    n = len(top)
    for i in range(2):
        for k in range(n):
            q = (k + 1) % n
            f = tb.faces.new((rings[i][k], rings[i + 1][k], rings[i + 1][q], rings[i][q]))
            fc[f] = 'warm_grey' if i == 0 else ('grey_dk', 'plum')[k % 2]
    part = b._done(tb, 'warm_grey', facecolors=fc)
    # cyan lights on the slope: two at the entrance in line with the parking lines, two on each side
    tilt = math.atan2(DECK_TOP - 0.03, LIP - 0.05)
    mid = (LIP - 0.05) / 2
    for x, y, a in ((-1.29, -TOP_HY - mid, -90), (1.29, -TOP_HY - mid, -90), (TOP_HX + mid, -1.3, 0), (TOP_HX + mid, 1.3, 0),
                    (-TOP_HX - mid, -1.3, 180), (-TOP_HX - mid, 1.3, 180)):
        b.box((x, y, (DECK_TOP + 0.03) / 2), (0.40, 0.09, 0.05), 'cyan', mat='glow_cyan',
              rot=Rz(math.radians(a) - math.pi / 2) @ Rx(-tilt))
    return part


def roverbay(b, v):
    deck_part = deck(b)
    blockers, roof = [], []
    # four corner posts: foot plate on the deck, cream shaft with an orange band, into the beams
    for sy, ny in ((-1, 'front'), (1, 'back')):
        for sx, nx in ((-1, 'left'), (1, 'right')):
            post = b.loft([(0, 0, DECK_TOP - 0.03, POST_FOOT, POST_FOOT), (0, 0, DECK_TOP + 0.05, POST_FOOT, POST_FOOT),
                           (0, 0, DECK_TOP + 0.12, 0.115, 0.115), (0, 0, 0.95, 0.11, 0.11), (0, 0, 1.15, 0.108, 0.108),
                           (0, 0, EAVE_Z + 0.12, 0.095, 0.095)], 'cream', sides=6, caps=(False, False),
                          m=T(sx * POST_X, sy * POST_Y, 0),
                          band=lambda i, k: (('grey_dk', 'plum')[k % 2], 'warm_grey', ('cream', CREAM_2)[k % 2], 'orange',
                                             ('cream', CREAM_2)[k % 2])[i])
            blockers.append(('post %s %s' % (ny, nx), [post]))
    # beams on the posts: orange eave beams along the sides, dark tie beams across the front and back
    zb = EAVE_Z + BEAM_H / 2
    for sx in (-1, 1):
        roof.append(b.box((sx * POST_X, 0, zb), (0.18, 2 * POST_Y + 0.44, BEAM_H), 'orange'))
    for sy in (-1, 1):
        roof.append(b.box((0, sy * POST_Y, zb), (2 * POST_X + 0.30, 0.18, BEAM_H), 'grey_dk'))
    # knee braces: each post to its eave beam, the back posts also to the back tie beam (the front stays open)
    braces = []
    for sy in (-1, 1):
        for sx in (-1, 1):
            braces.append(beam(b, (sx * POST_X, sy * (POST_Y - 0.06), 2.50), (sx * POST_X, sy * (POST_Y - 0.50),
                                                                              EAVE_Z + 0.04), (0.09, 0.09), 'grey_dk'))
            if sy > 0:
                braces.append(beam(b, (sx * (POST_X - 0.06), POST_Y, 2.50), (sx * (POST_X - 0.50), POST_Y, EAVE_Z + 0.04),
                                   (0.09, 0.09), 'grey_dk'))
    # a truss at the front and the back: two rafters up to the ridge and a king post
    for sy in (-1, 1):
        for sx in (-1, 1):
            roof.append(beam(b, (sx * (POST_X + 0.18), sy * POST_Y, roof_under(POST_X + 0.18) - 0.06),
                             (0, sy * POST_Y, roof_under(0) - 0.06), (0.14, 0.14), 'grey_dk', ext=0.04))
        roof.append(b.box((0, sy * POST_Y, (EAVE_Z + BEAM_H - 0.06 + roof_under(0) - 0.04) / 2),
                          (0.16, 0.14, roof_under(0) - 0.04 - (EAVE_Z + BEAM_H - 0.06)), 'grey_dk'))
    # two solar trays meeting at the ridge: cream tray, dark-blue cells with a thin glowing edge, cream dividers
    for sx in (-1, 1):
        rot = Ry(sx * ROOF_TILT)
        nrm = (rot.to_3x3() @ Vector((0, 0, 1))).normalized()
        xc = sx * TRAY_HX / 2
        cen = Vector((xc, 0, roof_under(xc) - 0.015)) + nrm * (TRAY_T / 2)
        L = TRAY_HX / math.cos(ROOF_TILT) + 0.02
        with b.at(T(cen) @ rot):
            tray = b.box((0, 0, 0), (L, 2 * TRAY_HY, TRAY_T), 'cream', bevel=0.03)
            roof.append(tray)
            b.paint(tray.where(lambda f: f.normal.dot(nrm) < -0.5), 'warm_grey')
            top_f = tray.where(lambda f: f.normal.dot(nrm) > 0.99)
            b.inset(top_f, 0.08, 0.0, rim='cream')
            glow = b.inset(top_f, 0.035, -0.015, inner=CELL, inner_mat='gloss')
            b.paint(glow, 'cyan', 'glow_cyan')
            for y in (-TRAY_HY / 2, 0.0, TRAY_HY / 2):
                b.box((0, y, 0.042 - TRAY_T / 2 + 0.05), (L - 0.24, 0.045, 0.025), 'cream_dk')
            b.box((0, 0, 0.042 - TRAY_T / 2 + 0.05), (0.045, 2 * TRAY_HY - 0.24, 0.025), 'cream_dk')
    top_z = roof_under(0) - 0.015 + TRAY_T * math.cos(ROOF_TILT)
    b.box((0, 0, top_z), (0.30, 2 * TRAY_HY + 0.06, 0.09), 'orange', taper=(0.6, 1.0))        # ridge cap
    b.box((0, 0, roof_under(0) - 0.03), (0.16, 1.00, 0.07), 'cyan', mat='glow_cyan')          # light under the ridge
    # charging pylon: plinth, tapered cream body, orange band, dark cap, cyan beacon, screen on the front
    P = PYLON
    pyl = [b.loft([(0, 0, DECK_TOP - 0.03, PYLON_FOOT, PYLON_FOOT), (0, 0, DECK_TOP + 0.06, PYLON_FOOT, PYLON_FOOT),
                   (0, 0, DECK_TOP + 0.12, 0.30, 0.30)], 'grey_dk', sides=8, caps=(False, True), m=T(P.x, P.y, 0),
                  band=lambda i, k: (('grey_dk', 'plum')[k % 2], 'warm_grey')[i])]
    body = b.box((P.x, P.y, 0.94), (0.54, 0.40, 1.48), 'cream', bevel=0.04, taper=(0.86, 0.86))
    b.paint(body.where(lambda f: abs(f.normal.x) > 0.9), CREAM_2)
    pyl.append(body)
    b.box((P.x, P.y, 0.42), (0.58, 0.44, 0.12), 'orange')
    b.box((P.x, P.y, 1.70), (0.50, 0.38, 0.10), 'grey_dk', taper=0.9)
    b.box((P.x + 0.13, P.y + 0.04, 1.77), (0.12, 0.12, 0.07), 'warm_grey', taper=0.8)
    b.ball((P.x + 0.13, P.y + 0.04, 1.85), 0.065, 'cyan', sides=6, rings=3, mat='glow_cyan')
    scr = b.box((P.x - 0.10, P.y - 0.185, 1.05), (0.28, 0.10, 0.32), 'grey_dk')
    b.inset(scr.where(lambda f: f.normal.y < -0.9), 0.04, -0.02, inner='cyan', rim='grey_dk', inner_mat='glow_cyan')
    # power conduit from the pylon up into the back tie beam: the roof's cells feed the charger
    b.loft([(0, 0, 1.68, 0.055, 0.055), (0, 0, 2.30, 0.055, 0.055), (0, 0, 2.30, 0.075, 0.075), (0, 0, 2.40, 0.075, 0.075),
            (0, 0, 2.40, 0.055, 0.055), (0, 0, EAVE_Z + 0.06, 0.055, 0.055)], 'grey_dk', sides=6, caps=(False, False),
           m=T(P.x - 0.14, P.y + 0.13, 0), band=lambda i, k: ('grey_dk', 'orange', 'orange', 'orange', 'grey_dk')[i])
    # charge arm: shoulder, upper arm, elbow, forearm, plug head with a glowing tip toward the rover's back
    sh, el = Vector((PLUG.x, P.y - 0.22, 1.42)), Vector((PLUG.x, 1.66, 1.06))
    b.box(sh, (0.18, 0.18, 0.18), 'orange')
    beam(b, sh, el, (0.11, 0.11), 'grey_dk')
    b.box(el, (0.16, 0.16, 0.16), 'orange')
    beam(b, el, PLUG + Vector((0, 0, 0.06)), (0.10, 0.10), 'cream_dk')
    b.box(PLUG, (0.24, 0.20, 0.18), 'grey_dk', taper=(0.9, 0.9))
    b.box(PLUG + Vector((0, -0.105, 0)), (0.12, 0.05, 0.11), 'cyan', mat='glow_cyan')
    # the glowing charge cable hangs beside the arm, from the pylon into the plug head
    tube(b, [(0.22, P.y - 0.14, 1.28), (0.22, 1.92, 1.15), (0.22, 1.79, 0.96), (0.22, 1.68, 0.80), (0.21, 1.60, 0.65),
             (0.19, 1.54, 0.52)], 0.045, 'cyan', mat='glow_cyan')
    blockers.append(('pylon', pyl))
    return {'deck': deck_part, 'blockers': blockers, 'roof': roof, 'braces': braces, 'bay': True}


# ---------------------------------------------------------------- build, check, export

BUILDING = dict(ao_dist=0.45, ao=0.75, fade=0.22)
MODELS = [  # file, builder, budget, shade, icon key, icon view, review elevation
    ('storagetank', storagetank, 750, dict(BUILDING), 'storagetank', (32, 24), 18),
    ('roverbay', roverbay, 1400, dict(ao_dist=0.5, ao=0.7, fade=0.22), 'roverbay', (32, 32), 22),
]
NEW_MODELS = {'storagetank', 'roverbay'}
NEW_ICONS = {'storagetank', 'roverbay'}


def blocker_circle(parts):
    """Centre (x, y) and radius at ground level (the widest point below 0.5 m) of a blocking part."""
    vs = [c for c in part_verts(parts) if c.z < 0.5]
    cx = (min(c.x for c in vs) + max(c.x for c in vs)) / 2
    cy = (min(c.y for c in vs) + max(c.y for c in vs)) / 2
    return cx, cy, max(math.hypot(c.x - cx, c.y - cy) for c in vs)


def tank_checks(me):
    co = [v.co for v in me.vertices]
    low = max(math.hypot(c.x, c.y) for c in co if c.z < 1.2)
    top = max(math.hypot(c.x, c.y) for c in co)
    h = max(c.z for c in co)
    good = low <= TANK_GROUND_R and top <= TANK_MAX_R and 2.2 <= h <= 2.6
    return ['storagetank ground footprint: farthest vertex below 1.2 m is %.3f m from the origin (limit %.2f); farthest '
            'of all %.3f m (limit %.2f); height %.2f m  %s' % (low, TANK_GROUND_R, top, TANK_MAX_R, h, 'ok' if good else 'FAIL')], good


def bay_checks(info):
    lines, good = [], True
    dv = part_verts([info['deck']])
    top = [c for c in dv if c.z > 0.1]
    flat = max(abs(c.z - DECK_TOP) for c in top)
    lo = [min(c[i] for c in dv) for i in range(3)]
    hi = [max(c[i] for c in dv) for i in range(3)]
    flips = sum(1 for f in info['deck'].faces if f.is_valid and abs(f.normal.z) > 0.99 and f.normal.z < 0)
    ok = flat < 1e-5 and flips == 0
    lines.append('roverbay deck top flat at z = %.3f (largest deviation %.6f m over %d top vertices); deck at the ground '
                 '%.2f x %.2f m (x %.2f..%.2f, y %.2f..%.2f), top %.2f x %.2f m; flat faces facing down %d  %s'
                 % (DECK_TOP, flat, len(top), hi[0] - lo[0], hi[1] - lo[1], lo[0], hi[0], lo[1], hi[1], 2 * TOP_HX, 2 * TOP_HY,
                    flips, 'ok' if ok else 'FAIL'))
    good &= ok
    for name, parts in info['blockers']:
        cx, cy, r = blocker_circle(parts)
        vs = [c for c in part_verts(parts) if c.z < EAVE_Z]
        into = max(min(PARK_HX - abs(c.x), PARK_HY - abs(c.y)) for c in vs)
        ok = into < 0
        lines.append('roverbay SOLID %-17s at x %+.3f, y %+.3f, radius %.3f at ground level (clear of the %.1f x %.1f m '
                     'parking area by %.2f m)  %s' % (name, cx, cy, r, 2 * PARK_HX, 2 * PARK_HY, -into, 'ok' if ok else 'FAIL'))
        good &= ok
    posts = [blocker_circle(p) for n, p in info['blockers'] if n.startswith('post front')]
    gap = abs(posts[0][0] - posts[1][0]) - posts[0][2] - posts[1][2]
    lines.append('roverbay front opening: %.2f m clear between the front posts (rover 1.96 m wide)' % gap)
    rv = part_verts(info['roof'])
    under = min(c.z for c in rv)
    ok = under - DECK_TOP >= 2.7
    bz = min(c.z for c in part_verts(info['braces']))
    lines.append('roverbay roof: lowest point of the beams and trays at z %.3f, %.3f m above the deck (needs 2.70); the knee '
                 'braces reach down to z %.3f (%.2f m above the deck) within 0.5 m of each post  %s'
                 % (under, under - DECK_TOP, bz, bz - DECK_TOP, 'ok' if ok else 'FAIL'))
    good &= ok
    return lines, good


coll = kit.clean_scene()
results, notes, built, failed = [], [], {}, 0
for full, fn, budget, shade_kw, key, iview, rel in MODELS:
    if ONLY and full not in ONLY:
        continue
    b = kit.Builder(full, seed=400 + len(full) * 7)
    info = fn(b, 0) or {}
    lowest = min(p.co.z for p in b.bm.verts)
    for p in b.bm.verts:                       # flat base sunk 4 cm, nothing deeper
        p.co.z = max(p.co.z, -0.04)
    extra_ok = True
    if info.get('bay'):
        lines, extra_ok = bay_checks(info)
        notes.extend(lines)
    ob = b.finish(coll, **shade_kw)
    me = ob.data
    isl = integrity.islands_of(me)
    bad, co = integrity.floating(me, isl)
    nfloat = sum(len(c) for c in bad)
    used = {i for p in me.polygons for i in p.vertices}
    loose = len(me.vertices) - len(used)
    lo = [min(c[i] for c in co) for i in range(3)]
    hi = [max(c[i] for c in co) for i in range(3)]
    for comp in bad:
        for i in comp:
            vs = {x for f in isl[i] for x in me.polygons[f].vertices}
            cen = sum((co[x] for x in vs), Vector()) / len(vs)
            print('  FLOATING part in %s: centre (%.2f, %.2f, %.2f), %d faces' % (full, cen.x, cen.y, cen.z, len(isl[i])))
    if info.get('tank'):
        lines, extra_ok = tank_checks(me)
        notes.extend(lines)
    tris = kit.tri_count(ob)
    glow = [p for p in me.polygons if me.materials[p.material_index].name.startswith('glow')]
    gfrac = sum(p.area for p in glow) / max(1e-9, sum(p.area for p in me.polygons))
    ok = tris <= budget and nfloat == 0 and loose == 0 and len(me.materials) <= 3 and -0.05 <= lo[2] <= -0.03 and extra_ok
    for o in bpy.data.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(OUT, full + '.glb')
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_copyright='Beyound-U · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0', export_apply=True,
                              export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_yup=True)
    failed += 0 if ok else 1
    if ok and not NOCOPY and full in NEW_MODELS:
        shutil.copyfile(path, os.path.join(GAME, 'models', full + '.glb'))
        print('COPIED', os.path.join(GAME, 'models', full + '.glb'))
    notes.append('%s GLB %s %.1f KB' % (full, path, os.path.getsize(path) / 1024))
    results.append('MODEL %-12s %4d tris (budget %d%s)  parts %2d  floating %d  loose %d  mats %d (%s)  size %.2f x %.2f x %.2f  '
                   'z %.3f..%.3f (before sinking %.3f)  bbox centre (%.2f, %.2f)  glow %.1f%%  radius all %.2f  %s' % (
                       full, tris, budget, '' if tris <= budget else ' OVER', len(isl), nfloat, loose, len(me.materials),
                       ','.join(m.name for m in me.materials), hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], lo[2], hi[2],
                       lowest, (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 100 * gfrac, max(math.hypot(c.x, c.y) for c in co),
                       'ok' if ok else 'FAIL'))
    built[full] = dict(ob=ob, lo=lo, hi=hi, key=key, iview=iview, rel=rel)


# ---------------------------------------------------------------- the rover parked in the bay

def import_glb(fname):
    p = os.path.join(GAME, 'models', fname)
    if not os.path.exists(p):
        return None
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=p)
    new = [o for o in bpy.data.objects if o not in before]
    return [o for o in new if o.parent is None], new


def world_tris(obs):
    verts, faces = [], []
    dg = bpy.context.evaluated_depsgraph_get()
    for o in obs:
        if o.type != 'MESH':
            continue
        me = o.evaluated_get(dg).to_mesh()
        base = len(verts)
        verts.extend(o.matrix_world @ v.co for v in me.vertices)
        faces.extend(tuple(base + i for i in p.vertices) for p in me.polygons)
        o.evaluated_get(dg).to_mesh_clear()
    return verts, faces


ROVER_Z = DECK_TOP + 0.03               # the rover's tyres sink 3 cm below its origin: this sets them on the deck
rover = None
if 'roverbay' in built:
    rover = import_glb('rover.glb')
    if rover:
        roots, rover_all = rover
        for o in roots:
            o.location.z += ROVER_Z
        bpy.context.view_layer.update()
        rv, rf = world_tris(rover_all)
        bay = built['roverbay']['ob']
        bco = [v.co.copy() for v in bay.data.vertices]
        # everything of the bay above the deck (posts, pylon, arm, cable, roof); the tyres stand on the deck itself
        upper = [tuple(p.vertices) for p in bay.data.polygons if max(bco[i].z for i in p.vertices) > DECK_TOP + 0.005]
        t_bay = BVHTree.FromPolygons(bco, upper, epsilon=0.0)
        t_rov = BVHTree.FromPolygons(rv, rf, epsilon=0.0)
        hits = len(t_bay.overlap(t_rov))
        near = min(((t_bay.find_nearest(c)[3], c) for c in rv), key=lambda t: t[0])
        near2 = min(((t_rov.find_nearest(bco[i])[3], bco[i]) for f in upper for i in f), key=lambda t: t[0])
        rlo = [min(c[i] for c in rv) for i in range(3)]
        rhi = [max(c[i] for c in rv) for i in range(3)]
        good = hits == 0 and abs(rlo[2] - DECK_TOP) < 0.005 and rhi[0] < PARK_HX and -rlo[0] < PARK_HX and \
            rhi[1] < PARK_HY and -rlo[1] < PARK_HY
        notes.append('roverbay FIT rover parked at the centre facing -Y, origin z %.2f: rover x %.2f..%.2f, y %.2f..%.2f, '
                     'z %.3f..%.3f (inside the %.1f x %.1f m parking area: %s); bay faces cutting the rover: %d; closest gap '
                     'rover to bay %.3f m near (%.2f, %.2f, %.2f), bay to rover %.3f m near (%.2f, %.2f, %.2f); headroom over '
                     'the rover to the beams %.2f m  %s'
                     % (ROVER_Z, rlo[0], rhi[0], rlo[1], rhi[1], rlo[2], rhi[2], 2 * PARK_HX, 2 * PARK_HY,
                        rhi[0] < PARK_HX and rhi[1] < PARK_HY and -rlo[1] < PARK_HY, hits, near[0], *near[1], near2[0],
                        *near2[1], EAVE_Z - rhi[2], 'ok' if good else 'FAIL'))
        failed += 0 if good else 1
        for o in rover_all:
            o.hide_render = True

for r in results:
    print(r)
for n_ in notes:
    print('NOTE', n_)
print('FAILED %d' % failed)


# ---------------------------------------------------------------- review renders and icons

FLOORS = {'orange': ('#F07A30', '#F59448'), 'charcoal': ('#4C4149', '#63565E'),
          'paleblue': ('#A9C4D6', '#C2D6E2'), 'teal': ('#3E9A84', '#52AE94')}


def make_floor(name, c0, c1, radius=70, n=70):
    b = kit.Builder('Floor_' + name, 3)
    rng, bm = b.rng, b.bm
    grid = [[bm.verts.new(((i - n / 2) * radius * 2 / n + rng.uniform(-.2, .2), (j - n / 2) * radius * 2 / n + rng.uniform(-.2, .2), 0))
             for j in range(n + 1)] for i in range(n + 1)]
    for i in range(n):
        for j in range(n):
            q = (grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])
            for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])) if (i + j) % 2 else ((q[0], q[1], q[3]), (q[1], q[2], q[3])):
                f = bm.faces.new(tri)
                b.paint([f], kit.col(c0).lerp(kit.col(c1), rng.uniform(0, 0.6)), 'matte')
    return b.finish(coll, shade=False)


def icon_sheet(paths, out):
    import numpy as np
    pad = 24
    W, H = 256 * len(paths) + pad * (len(paths) + 1), 256 + 2 * pad
    sheet = np.zeros((H, W, 4), np.float32)
    sheet[..., :3] = (0.15, 0.13, 0.17)
    sheet[..., 3] = 1.0
    for i, p in enumerate(paths):
        img = bpy.data.images.load(p)
        px = np.empty(256 * 256 * 4, np.float32)
        img.pixels.foreach_get(px)
        px = px.reshape(256, 256, 4)
        x0 = pad + i * (256 + pad)
        dst = sheet[pad:pad + 256, x0:x0 + 256]
        a = px[..., 3:4]
        dst[..., :3] = px[..., :3] * a + dst[..., :3] * (1 - a)
        bpy.data.images.remove(img)
    im = bpy.data.images.new('icon_sheet', W, H, alpha=False)
    im.pixels.foreach_set(sheet.ravel())
    im.filepath_raw = out
    im.file_format = 'PNG'
    im.save()


if RENDERS:
    os.makedirs(RENDERS, exist_ok=True)
    floors = {k: make_floor(k, *c) for k, c in FLOORS.items()}
    kit.stage(coll, mist=(80, 600), moons=False)
    cam = kit.camera(coll, (0, -5, 1), (0, 0, 0), lens=50)
    scene = bpy.context.scene
    # the base this set must belong to, the rover and the astronaut for scale
    extra = []
    for fname in ('Astronaut.glb', 'shelter.glb', 'o2gen.glb', 'solar.glb', 'workbench.glb', 'wall.glb', 'turret.glb'):
        got = import_glb(fname)
        if got:
            extra.append((fname, got[0], got[1]))
    if rover:
        extra.append(('rover.glb', rover[0], rover[1]))
    for _, _, new in extra:
        for o in new:
            o.hide_render = True
    copies = []

    def show(obs, floor, extras=()):
        for m in built.values():
            m['ob'].hide_render = m['ob'] not in obs
        for o in copies:
            o.hide_render = o not in obs
        for k, f in floors.items():
            f.hide_render = k != floor
        for fname, _, new in extra:
            for o in new:
                o.hide_render = fname not in extras

    def place(fname, x, y, z=0.0, rz=0.0):
        for f, roots, _ in extra:
            if f == fname:
                for o in roots:
                    o['_home'] = o.get('_home', tuple(o.location))
                    o.location = (o['_home'][0] + x, o['_home'][1] + y, o['_home'][2] + z)
                    o.rotation_mode = 'XYZ'
                    o.rotation_euler = (0, 0, rz)

    def shot(path, tgt, az, el, dist, res=(1200, 640), samples=24):
        tgt = Vector(tgt)
        cam.location = tgt + view_dir(az, el) * dist
        kit.look_at(cam, tgt)
        kit.render(os.path.join(RENDERS, path), res=res, samples=samples)

    # 3/4 views of each model on four grounds, and from the back
    for full, m in built.items():
        ob, lo, hi = m['ob'], m['lo'], m['hi']
        w = max(hi[0] - lo[0], hi[1] - lo[1])
        h = hi[2] - min(0, lo[2])
        dist = max(w * 0.75 / math.tan(math.radians(19.8)), h * 5.0)
        tgt = (0, 0, h * 0.42)
        for fl in FLOORS:
            show([ob], fl)
            shot('%s_%s.png' % (full, fl), tgt, 30, m['rel'], dist)
        show([ob], 'teal')
        shot('%s_back.png' % full, tgt, 205, m['rel'] + 4, dist, samples=16)

    # the rover parked in the bay, the astronaut beside it: from the front (driving in), 3/4, the side and above
    if 'roverbay' in built and rover:
        bay = built['roverbay']['ob']
        place('rover.glb', 0, 0)
        place('Astronaut.glb', -1.55, -1.0, DECK_TOP, math.radians(-20))
        for tag, az, el, dist, tz in (('front', 4, 9, 11.0, 1.4), ('34', 32, 20, 12.5, 1.3), ('side', 90, 6, 11.5, 1.5),
                                      ('back', 200, 16, 11.5, 1.3), ('high', 28.6, 54.4, 14.0, 1.0)):
            show([bay], 'orange', extras=('rover.glb', 'Astronaut.glb'))
            shot('roverbay_rover_%s.png' % tag, (0, 0, tz), az, el, dist, res=(1200, 800))
        show([bay], 'orange', extras=('rover.glb',))
        shot('roverbay_rover_plug.png', (0.1, 1.55, 0.75), 62, 14, 4.2, res=(1000, 800))     # the plug at the rover's back

    # a small base from the colony camera (50 degree view, pitch 0.95, yaw 0.5, 46 m out; zoomed in to 20 m) and from
    # the survival camera (50 degree view, pitch 0.28, 6.5 m behind the player, looking at the player's chest)
    layout = {'storagetank': [(-1.0, 5.5, 0.0), (1.7, 5.9, 0.4)], 'roverbay': [(7.5, 1.0, 0.0)]}
    ex_layout = {'shelter.glb': (-6.5, 0.5), 'o2gen.glb': (-2.2, 1.2), 'solar.glb': (2.2, -1.4), 'workbench.glb': (1.4, 1.8),
                 'Astronaut.glb': (0.6, -3.2), 'rover.glb': (7.5, 1.0), 'turret.glb': (-3.5, -5.0)}
    scene_obs = []
    for name, spots in layout.items():
        if name not in built:
            continue
        for j, (x, y, rz) in enumerate(spots):
            o = built[name]['ob'] if j == 0 else built[name]['ob'].copy()
            if j:
                coll.objects.link(o)
                copies.append(o)
            o.location, o.rotation_euler = (x, y, 0), (0, 0, rz)
            scene_obs.append(o)
    for fname, (x, y) in ex_layout.items():
        place(fname, x, y)                     # the rover keeps the deck height it was given when it was parked
    walls = []
    for f, roots, new in extra:
        if f == 'wall.glb':
            for i in range(1, 4):
                for o in roots:
                    c = o.copy()
                    coll.objects.link(c)
                    c.location = (-6.0 + 4.0 * i, -11.5, 0)
                    walls.append(c)
            for o in roots:
                o.location = (-6.0, -11.5, 0)
    exnames = tuple(ex_layout) + ('wall.glb',)
    cam.data.sensor_fit, cam.data.angle_y = 'VERTICAL', math.radians(50)
    focus = Vector((1.5, 0.5, 1.0))
    for tag, dist in (('colony_view', 46.0), ('colony_view_near', 20.0)):
        for fl in ('orange', 'teal'):
            show(scene_obs + walls, fl, extras=exnames)
            for o in walls:
                o.hide_render = False
            cam.location = focus + view_dir(math.degrees(0.5), math.degrees(0.95)) * dist
            kit.look_at(cam, focus)
            kit.render(os.path.join(RENDERS, '%s_%s.png' % (tag, fl)), res=(1600, 900), samples=24)
    for tag, player, target in (('tank', (-0.4, 2.0), (0.35, 5.7)), ('bay', (5.6, -4.4), (7.5, 1.0))):
        yaw = math.degrees(math.atan2(player[0] - target[0], -(player[1] - target[1])))
        aim = Vector((player[0], player[1], 1.35))
        cam.location = aim + view_dir(yaw, math.degrees(0.28)) * 6.5
        kit.look_at(cam, aim)
        place('Astronaut.glb', player[0], player[1], 0.0, math.radians(yaw + 180))
        show(scene_obs + walls, 'orange', extras=exnames)
        for o in walls:
            o.hide_render = False
        kit.render(os.path.join(RENDERS, 'game_view_%s.png' % tag), res=(1600, 900), samples=24)
    for o in walls:
        o.hide_render = True
    cam.data.sensor_fit, cam.data.lens = 'AUTO', 50
    for m in built.values():
        m['ob'].location = (0, 0, 0)
        m['ob'].rotation_euler = (0, 0, 0)

    # icons: alone, transparent, orthographic, filling 80% of the frame (as export_colony2.py)
    scene.use_nodes = False
    scene.render.film_transparent = True
    for f in floors.values():
        f.hide_render = True
    for light in bpy.data.lights:
        if light.name == 'Sun':
            light.energy = 5.5
    cam.data.type = 'ORTHO'
    icons = []
    for full, m in built.items():
        ob = m['ob']
        show([ob], None)
        d = view_dir(*m['iview'])
        right = (-d).cross(Vector((0, 0, 1))).normalized()
        up = right.cross(-d).normalized()
        us = [vtx.co.dot(right) for vtx in ob.data.vertices]
        vs = [vtx.co.dot(up) for vtx in ob.data.vertices]
        ds = [vtx.co.dot(d) for vtx in ob.data.vertices]
        cu, cv = (min(us) + max(us)) / 2, (min(vs) + max(vs)) / 2
        cam.data.ortho_scale = max(max(us) - min(us), max(vs) - min(vs)) / 0.8
        tgt = right * cu + up * cv + d * ((min(ds) + max(ds)) / 2)
        cam.location = tgt + d * 20
        kit.look_at(cam, tgt)
        path = os.path.join(RENDERS, 'icon_%s.png' % m['key'])
        kit.render(path, res=(256, 256), samples=32)
        icons.append(path)
        if failed == 0 and not NOCOPY and m['key'] in NEW_ICONS:
            shutil.copyfile(path, os.path.join(GAME, 'icons', m['key'] + '.png'))
            print('ICON', os.path.join(GAME, 'icons', m['key'] + '.png'))
    if icons:
        icon_sheet(icons, os.path.join(RENDERS, 'icons_sheet.png'))
        # beside the colony icons already in the game, to compare the style
        olds = [os.path.join(GAME, 'icons', k + '.png') for k in ('wall', 'o2gen', 'solar', 'landingpad')]
        icon_sheet(icons + [p for p in olds if os.path.exists(p)], os.path.join(RENDERS, 'icons_compare.png'))
