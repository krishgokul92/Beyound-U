# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Colony set 2: the player's defensive wall and the corner post that stands on its joints, oxygen generator, solar
array and landing pad; a rival faction's assault lander and the banner it plants at an altar it holds; icon-only models
(faction emblem, upgrade). Builds, checks, exports and renders.
blender -b --factory-startup -P export_colony2.py -- <out_dir> [render_dir | norender] [only=name,name] [nocopy]

One GLB per model, one object each, vertex colours, +Z up, front facing -Y, origin on the ground at the centre, base
sunk 4 cm. The wall runs along X, exactly 4.0 m between two flat end faces, so copies 4.0 m apart butt cleanly.
The wall post (wallpost) is centred on every point where wall ends meet, whatever the angle, and on free ends.
The lander and the banner are tinted in the game with each faction's colour (the material colour multiplies the vertex
colour), so the lander's hull and the banner's cloth are white or very light grey in vertex colour, with darker trims.
GLB copies go to game/public/models, icons to game/public/icons (unless nocopy)."""
import math, os, shutil, sys
sys.dont_write_bytecode = True
import bmesh
import bpy
from mathutils import Matrix, Vector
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
RENDERS = None if rest[:1] == ['norender'] else (rest[0] if rest else os.path.join(HERE, '..', 'renders', 'colony2'))
GAME = os.path.normpath(os.path.join(HERE, '..', '..', 'game', 'public'))
os.makedirs(OUT, exist_ok=True)
I4 = Matrix.Identity(4)

CREAM_2 = '#E0CDB2'                     # the base's second cream (as on the shelter)
CELL = '#22346A'                        # solar cells: dark blue
# faction pieces: neutral light greys, because the game multiplies them by the faction's colour
HULL, HULL_2, TRIM, TRIM_DK, DARK = '#EEEEF0', '#DCDBE1', '#A4A2AC', '#686670', '#3A3840'
CANOPY = '#1C2030'
RED = '#FF5A4A'
CLOTH = '#FFFFFF'
# faction emblem icon: white and greys only, so it can be tinted
E_WHITE, E_LIGHT, E_GREY = '#F6F6F8', '#C9C8D0', '#8A8894'
AMBER_DK = '#D98A2E'


# ---------------------------------------------------------------- helpers

def along(pos, direction):
    """Matrix that puts local +Z along a direction at a position."""
    return T(Vector(pos)) @ Vector(direction).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()


def beam(b, p0, p1, w, color, ext=0.03, **kw):
    """A box running from p0 to p1, a little longer at both ends so it sinks into what it joins."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    w = w if isinstance(w, tuple) else (w, w)
    return b.box((p0 + p1) / 2, (w[0], w[1], d.length + 2 * ext), color, rot=rot, **kw)


def skin(b, rings, color, band=None, mat='matte', caps=(True, True), capcol=(None, None), m=None):
    """Skin through rings of points (all rings the same length). band(i, k) colours segment i, side k.
    The part's .grid maps (i, k) and ('cap', 0 | 1) to its faces."""
    tb = bmesh.new()
    vr = [[tb.verts.new(Vector(p)) for p in r] for r in rings]
    n = len(vr[0])
    fc, ik = {}, {}
    for i in range(len(vr) - 1):
        for k in range(n):
            j = (k + 1) % n
            f = tb.faces.new((vr[i][k], vr[i][j], vr[i + 1][j], vr[i + 1][k]))
            ik[f] = (i, k)
            if band:
                c = band(i, k)
                if c is not None:
                    fc[f] = c
    for end, (on, c) in enumerate(zip(caps, capcol)):
        if on:
            f = tb.faces.new(list(reversed(vr[0])) if end == 0 else vr[-1])
            ik[f] = ('cap', end)
            if c:
                fc[f] = c
    order = [ik.get(f) for f in tb.faces]
    part = b._done(tb, color, mat=mat, facecolors=fc, m=m)
    part.grid = {key: f for key, f in zip(order, part.faces)}
    return part


def prism_x(b, prof, xs, color, band=None, capcol=None, **kw):
    """A (y, z) profile swept straight along X through the stations xs: flat end faces at both ends."""
    return skin(b, [[(x, y, z) for y, z in prof] for x in xs], color, band=band, capcol=(capcol, capcol), **kw)


def inset_poly(pts, d):
    """A 2D outline moved inward by d (mitred corners)."""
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


def slab(b, pts, z0, z1, color, chamfer=0.0, top=None, edge=None, top_mat=None, bottom=True, m=None):
    """A flat (x, y) outline extruded from z0 up to z1, its top edge chamfered. color: the side walls; edge: the
    chamfer; top: the top face. part.grid[('cap', 1)] is the top face."""
    pts = [Vector(p) for p in pts]
    rings = [[(p.x, p.y, z0) for p in pts], [(p.x, p.y, z1 - chamfer) for p in pts]]
    if chamfer > 0:
        rings.append([(p.x, p.y, z1) for p in inset_poly(pts, chamfer)])
    part = skin(b, rings, color, band=lambda i, k: color if i == 0 else (edge or color), caps=(bottom, True),
                capcol=(color, top or color), m=m)
    if top_mat:
        b.paint([part.grid[('cap', 1)]], top or color, top_mat)
    return part


def view_dir(az, el):
    a, e = math.radians(az), math.radians(el)
    return Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))


def cam_basis(az=32, el=24):
    """The icon camera's direction (towards the camera), image right and image up."""
    d = view_dir(az, el)
    right = (-d).cross(Vector((0, 0, 1))).normalized()
    return d, right, right.cross(-d).normalized()


def frame_from(z_axis, x_hint):
    """Rotation that puts local +Z along z_axis and local +X as close to x_hint as it can."""
    z = Vector(z_axis).normalized()
    x = (Vector(x_hint) - z * Vector(x_hint).dot(z)).normalized()
    return Matrix((x, z.cross(x), z)).transposed().to_4x4()


# ---------------------------------------------------------------- defensive wall

WALL_HX = 2.0                           # half length: the end faces are exactly at x = -2 and +2
# the wall's cross-section (y, z), front at -Y: dark footing, dark core (seen between the panels), a walkway lip
# overhanging the back, a parapet over the front; swept straight along X so both ends are flat and identical
WALL_PROF = [(-0.30, -0.04), (0.30, -0.04), (0.30, 0.18), (0.25, 0.26), (0.19, 0.26), (0.17, 1.48), (0.30, 1.54),
             (0.30, 1.62), (0.27, 1.66), (-0.10, 1.66), (-0.12, 1.77), (-0.16, 1.80), (-0.26, 1.80), (-0.29, 1.76),
             (-0.29, 1.56), (-0.17, 1.48), (-0.19, 0.26), (-0.25, 0.26), (-0.30, 0.18)]
# colour of each profile edge (edge k runs from point k to point k + 1)
WALL_EDGE = ['plum', 'grey_dk', 'orange_dk', 'grey_dk', 'plum', 'grey_dk', 'orange', 'warm_grey', 'warm_grey',
             'cream_dk', 'cream', 'cream', 'cream', 'orange', 'grey_dk', 'plum', 'grey_dk', 'orange_dk', 'grey_dk']
WALL_PANEL_Y, WALL_PANEL_T = 0.205, 0.09


def wall(b, v):
    core = prism_x(b, WALL_PROF, (-WALL_HX, WALL_HX), 'grey_dk', band=lambda i, k: WALL_EDGE[k], capcol='warm_grey')
    pitch = 2 * WALL_HX / 3
    # three bevel-edged slabs on each face; the outer ones lean back like sloped armour, the inner ones stand upright
    for side, rot, cols in ((-1, Rx(math.pi / 2 - 0.07), ('cream', CREAM_2, 'cream')),
                            (1, Rx(-math.pi / 2), (CREAM_2, 'cream', CREAM_2))):
        for j in range(3):
            b.box(((j - 1) * pitch, side * WALL_PANEL_Y, 0.87), (pitch - 0.065, 1.24, WALL_PANEL_T), cols[j], rot=rot,
                  taper=(0.965, 0.95))
    # dark posts on the outer face between the slabs, and a half post at each end: two walls butted make a whole post
    # (the half posts stop 2 mm short of the end plane, so only the flat core end faces meet)
    post = Rx(math.pi / 2)
    for x in (-pitch / 2, pitch / 2):
        b.box((x, -0.23, 0.92), (0.16, 1.36, 0.14), 'grey_dk', rot=post, taper=(0.6, 0.97))
    for s in (-1, 1):
        b.box((s * (WALL_HX - 0.042), -0.23, 0.92), (0.08, 1.36, 0.14), 'grey_dk', rot=post, taper=(0.6, 0.97),
              slant=(s * 0.016, 0))
    b.box((0.80, -0.28, 1.66), (0.26, 0.04, 0.07), 'cyan', mat='glow_cyan')          # light on the parapet band
    return {'solid': [core], 'wall': True}


# ---------------------------------------------------------------- wall corner post

# The game stands one post centred on every point where wall ends meet, and on free wall ends. Walls turn freely, so
# the post is octagonal and must hide a wall end coming in from any direction: the end's corners are 0.30 m from the
# joint, so every horizontal section up to the wall's top (1.80 m) keeps a circle of POST_CLEAR round the axis inside
# the post, and nothing reaches past POST_MAX. post_sections() measures both.
POST_CORE = 0.40                        # the dark core's flats, from the centre
POST_CLEAR, POST_MAX = 0.36, 0.55


def flats(a, sides=8):
    """Corner radius (what loft() takes) of a regular polygon whose flats are a from the centre."""
    return a / math.cos(math.pi / sides)


def wallpost(b, v):
    solid = []
    # default loft phase: the 8 flats face 0, 45, 90 ... degrees, so a straight wall meets a flat face
    solid.append(b.loft([(0, 0, -0.04, flats(0.50), flats(0.50)), (0, 0, 0.16, flats(0.50), flats(0.50)),
                         (0, 0, 0.25, flats(0.45), flats(0.45))], 'grey_dk', caps=(False, True),
                        band=lambda i, k: (('grey_dk', 'plum')[k % 2], 'orange_dk')[i]))    # footing, as the wall's
    # the core, the orange band level with the wall's parapet, a dark collar, the cream cap with a chamfered edge
    rings = [(0.20, POST_CORE), (1.52, POST_CORE), (1.55, 0.445), (1.73, 0.445), (1.76, 0.41), (1.80, 0.41),
             (1.83, 0.47), (1.97, 0.47), (2.02, 0.41)]

    def core_band(i, k):
        return ('grey_dk', 'orange_dk', 'orange', 'warm_grey', 'grey_dk', 'grey_dk', ('cream', CREAM_2)[k % 2],
                'cream_dk')[i]
    core = b.loft([(0, 0, z, flats(a), flats(a)) for z, a in rings], 'grey_dk', caps=(False, True), band=core_band)
    solid.append(core)
    top = core.where(lambda f: f.normal.z > 0.99)
    b.inset(top, 0.07, -0.03, inner='plum', rim='cream_dk')                                  # recessed top
    # eight cream armour slabs, leaning back a little like the wall's, the dark core showing between them
    for k in range(8):
        a = math.pi / 4 * k
        b.box((math.cos(a) * (POST_CORE + 0.03), math.sin(a) * (POST_CORE + 0.03), 0.90), (0.27, 0.08, 1.20),
              ('cream', CREAM_2)[k % 2], rot=Rz(a - math.pi / 2), taper=(0.9, 0.9), slant=(0, -0.02))
    # one slab carries an orange maker's plate (the one asymmetric mark)
    b.box((math.cos(math.pi / 4) * 0.46, math.sin(math.pi / 4) * 0.46, 1.22), (0.13, 0.04, 0.17), 'orange',
          rot=Rz(math.pi / 4 - math.pi / 2))
    # the cyan lamp on top, on a short dark pedestal
    b.loft([(0, 0, 1.96, 0.12, 0.12), (0, 0, 2.05, 0.12, 0.12), (0, 0, 2.05, 0.085, 0.085)], 'grey_dk', sides=6,
           caps=(False, False), band=lambda i, k: ('grey_dk', 'warm_grey')[i])
    b.loft([(0, 0, 2.02, 0.105, 0.105), (0, 0, 2.09, 0.065, 0.065)], 'cyan', sides=6, caps=(False, True),
           mat='glow_cyan')
    return {'solid': solid, 'wallpost': True}


def post_sections(me, zs):
    """Horizontal sections of the wall post at the heights zs: (z, the radius round the axis that no surface crosses,
    the smallest and the largest outer radius). With the axis inside the core, that whole clear circle is inside the
    post."""
    from mathutils.bvhtree import BVHTree
    co = [v.co for v in me.vertices]
    bvh = BVHTree.FromPolygons(co, [tuple(p.vertices) for p in me.polygons])
    rows = []
    for z in zs:
        clear, outer = 9.0, []
        for k in range(144):
            a = 2 * math.pi * (k + 0.37) / 144
            d = Vector((math.cos(a), math.sin(a), 0.0))
            o = Vector((0.0, 0.0, z))
            hit = bvh.ray_cast(o, d, 2.0)
            clear = min(clear, hit[3] if hit[0] is not None else 9.0)
            hit = bvh.ray_cast(o + d * 2.0, -d, 2.0)
            outer.append(2.0 - hit[3] if hit[0] is not None else 0.0)
        rows.append((z, clear, min(outer), max(outer)))
    return rows


def post_report(me):
    """Every section from the ground to the wall's top (1.80 m) must hold a POST_CLEAR circle; nothing past POST_MAX."""
    rows = post_sections(me, [0.003 + (1.80 - 0.006) * i / 90 for i in range(91)])
    ground, top = rows[0], rows[-1]
    cap = post_sections(me, [1.90])[0]
    clear = min(r[1] for r in rows)
    widest = max(math.hypot(v.co.x, v.co.y) for v in me.vertices)
    good = clear >= POST_CLEAR and widest <= POST_MAX
    return ('WALLPOST sections z 0..1.80 (every 2 cm, 144 rays): no surface within %.3f m of the axis (needs %.2f); '
            'outer radius %.3f..%.3f at the ground, %.3f..%.3f at the wall top (z 1.80), %.3f..%.3f on the cap '
            '(z 1.90); widest vertex %.3f m (limit %.2f)  %s' % (clear, POST_CLEAR, ground[2], ground[3], top[2], top[3],
                                                                cap[2], cap[3], widest, POST_MAX,
                                                                'ok' if good else 'FAIL')), good


# ---------------------------------------------------------------- oxygen generator

def o2gen(b, v):
    solid = []
    # plinth; default phase: face k of an 8-sided loft looks toward 45 + 45k degrees (k = 5 is the front, -Y)
    solid.append(b.loft([(0, 0, -0.04, 0.80, 0.80), (0, 0, 0.10, 0.80, 0.80), (0, 0, 0.18, 0.70, 0.70)], 'grey_dk',
                        sides=8, caps=(False, True), band=lambda i, k: (('grey_dk', 'plum')[k % 2], 'warm_grey')[i]))

    def tank_band(i, k):
        return ('orange_dk', 'orange', 'orange', ('cream', CREAM_2, 'cream', 'cream_dk')[(k * 3) % 4], 'warm_grey',
                'cream_dk')[i]
    solid.append(b.loft([(0, 0, 0.14, 0.60, 0.60), (0, 0, 0.22, 0.71, 0.71), (0, 0, 0.36, 0.71, 0.71),
                         (0, 0, 0.38, 0.68, 0.68), (0, 0, 1.10, 0.68, 0.68), (0, 0, 1.22, 0.62, 0.62),
                         (0, 0, 1.38, 0.48, 0.48)], 'cream', sides=8, caps=(False, True), band=tank_band))
    # the core window on the front: orange frame, glowing core behind two bars
    win = b.box((0, -0.66, 0.76), (0.36, 0.64, 0.12), 'orange', rot=Rx(math.pi / 2), taper=(0.92, 0.95))
    b.inset(win.where(lambda f: f.normal.y < -0.9), 0.06, -0.035, inner='cyan', rim='grey_dk', inner_mat='glow_cyan')
    for z in (0.64, 0.88):
        b.box((0, -0.70, z), (0.30, 0.04, 0.045), 'grey_dk')
    # intake vents on both sides
    for s in (-1, 1):
        vent = b.box((s * 0.70, 0.0, 0.76), (0.50, 0.52, 0.20), 'warm_grey', rot=Ry(s * math.pi / 2), taper=(0.9, 0.9))
        b.inset(vent.where(lambda f: f.normal.x * s > 0.9), 0.05, -0.03, inner='plum', rim='grey_dk')
        b.box((s * 0.79, 0.0, 0.76), (0.05, 0.40, 0.05), 'orange')
    # intake fan on top: cowling, dark throat, hub and three blades
    b.loft([(0, 0, 1.30, 0.44, 0.44), (0, 0, 1.64, 0.44, 0.44), (0, 0, 1.70, 0.38, 0.38), (0, 0, 1.56, 0.33, 0.33)],
           'warm_grey', sides=8, caps=(False, True), band=lambda i, k: (('warm_grey', '#8C807F')[k % 2], 'orange', 'plum')[i])
    b.loft([(0, 0, 1.52, 0.10, 0.10), (0, 0, 1.64, 0.10, 0.10), (0, 0, 1.69, 0.05, 0.05)], 'grey_dk', sides=6,
           caps=(False, True), band=lambda i, k: ('grey_dk', 'orange')[i])
    for k in range(3):
        a = math.radians(30 + 120 * k)
        b.box((math.cos(a) * 0.20, math.sin(a) * 0.20, 1.62), (0.26, 0.10, 0.025), 'cream_dk', rot=Rz(a) @ Rx(0.45))
    # exhaust stack at the back right, clamped to the tank, a pipe into the cowling, a cyan light on top
    sp = Vector((math.cos(math.radians(45)), math.sin(math.radians(45)), 0)) * 0.74
    solid.append(b.loft([(sp.x, sp.y, 0.12, 0.15, 0.15), (sp.x, sp.y, 2.00, 0.12, 0.12), (sp.x, sp.y, 2.00, 0.17, 0.17),
                         (sp.x, sp.y, 2.16, 0.17, 0.17), (sp.x, sp.y, 2.24, 0.08, 0.08)], 'cream', sides=6,
                        caps=(False, True), band=lambda i, k: (('cream', CREAM_2)[k % 2], 'grey_dk', 'orange', 'grey_dk')[i]))
    b.ball((sp.x, sp.y, 2.32), 0.08, 'cyan', sides=6, rings=3, mat='glow_cyan')
    b.box((sp.x * 0.86, sp.y * 0.86, 0.95), (0.36, 0.30, 0.12), 'orange', rot=Rz(math.radians(45)))
    b.box((sp.x * 0.84, sp.y * 0.84, 1.26), (0.36, 0.26, 0.10), 'grey_dk', rot=Rz(math.radians(45)))
    return {'solid': solid}


# ---------------------------------------------------------------- solar array

SOLAR_TILT = math.radians(28)
SOLAR_C = Vector((0.0, 0.0, 1.52))      # centre of the panel's underside


def solar(b, v):
    solid = []
    solid.append(b.loft([(0, 0, -0.04, 0.36, 0.36), (0, 0, 0.08, 0.36, 0.36), (0, 0, 0.17, 0.24, 0.24)], 'grey_dk',
                        sides=4, phase=math.pi / 4, caps=(False, True), band=lambda i, k: ('plum', 'grey_dk')[i]))
    solid.append(b.loft([(0, 0, 0.10, 0.12, 0.12), (0, 0, 0.98, 0.10, 0.10), (0, 0, 0.98, 0.135, 0.135),
                         (0, 0, 1.10, 0.135, 0.135), (0, 0, 1.36, 0.09, 0.09)], 'warm_grey', sides=6, caps=(False, True),
                        band=lambda i, k: (('warm_grey', 'cream_dk')[k % 2], 'orange_dk', 'orange', 'grey_dk')[i]))
    b.box((0, 0, 1.40), (0.34, 0.26, 0.22), 'grey_dk', taper=(1.0, 0.85))                     # pivot head
    P = T(SOLAR_C) @ Rx(SOLAR_TILT)
    n = (P.to_3x3() @ Vector((0, 0, 1))).normalized()
    with b.at(P):
        tray = b.box((0, 0, 0.04), (3.0, 2.0, 0.12), 'cream', bevel=0.03)
        b.paint(tray.where(lambda f: f.normal.dot(n) < -0.5), 'warm_grey')
        top = tray.where(lambda f: f.normal.dot(n) > 0.99)
        b.inset(top, 0.07, 0.0, rim='cream')
        glow = b.inset(top, 0.035, -0.015, inner=CELL, inner_mat='gloss')
        b.paint(glow, 'cyan', 'glow_cyan')                                                     # thin glowing edge
        for x in (-0.72, 0.0, 0.72):
            b.box((x, 0, 0.09), (0.04, 1.80, 0.025), 'cream_dk')                               # cell dividers
        b.box((0, 0, 0.09), (2.80, 0.04, 0.025), 'cream_dk')
        b.box((0, 0, -0.03), (2.70, 0.14, 0.10), 'grey_dk')                                    # rail under the panel
        for s in (-1, 1):
            b.box((s * 1.20, 0, -0.02), (0.10, 1.70, 0.07), 'warm_grey')                       # cross ribs
    for s in (-1, 1):
        beam(b, (0, 0, 1.02), P @ Vector((s * 1.0, 0, -0.06)), (0.07, 0.07), 'grey_dk')        # braces
    # battery box at the foot, cabled to the post
    solid.append(b.box((0.46, -0.05, 0.15), (0.46, 0.36, 0.38), 'cream_dk', taper=(0.95, 0.95)))
    b.box((0.46, -0.05, 0.345), (0.50, 0.40, 0.06), 'grey_dk')
    b.box((0.46, -0.05, 0.19), (0.48, 0.38, 0.07), 'orange')
    b.box((0.46, -0.232, 0.27), (0.20, 0.03, 0.05), 'cyan', mat='glow_cyan')
    beam(b, (0.40, 0.05, 0.36), (0.0, 0.0, 0.62), (0.05, 0.05), 'grey_dk')
    panel = [P @ Vector((x, y, 0)) for x in (-1.5, 1.5) for y in (-1.0, 1.0)]
    return {'solid': solid, 'notes': ['solar panel corners (x, y, z): ' + ', '.join('(%.2f, %.2f, %.2f)' % tuple(p) for p in panel)]}


# ---------------------------------------------------------------- landing pad

PAD_R = 3.5 / math.cos(math.pi / 8)     # corner radius: the flats are 7.0 m apart
PAD_TOP = 0.25


def chevron(b, a, r, color):
    """A flat chevron on the deck at angle a, distance r from the centre, pointing to the centre."""
    u = Vector((math.cos(a), math.sin(a)))
    w = Vector((-u.y, u.x))
    pts = [(0.30, 0.0), (-0.22, 0.52), (-0.44, 0.52), (0.08, 0.0), (-0.44, -0.52), (-0.22, -0.52)]
    xy = [u * (r - p) + w * q for p, q in pts]
    return slab(b, xy, PAD_TOP - 0.01, PAD_TOP + 0.022, color, bottom=False)


def landingpad(b, v):
    deck = b.loft([(0, 0, -0.04, PAD_R, PAD_R), (0, 0, 0.13, PAD_R - 0.06, PAD_R - 0.06),
                   (0, 0, PAD_TOP, PAD_R - 0.20, PAD_R - 0.20)], 'grey_dk', sides=8, caps=(False, True),
                  band=lambda i, k: (('grey_dk', 'plum')[k % 2], 'warm_grey')[i])
    top = deck.where(lambda f: f.normal.z > 0.99)
    b.inset(top, 0.42, 0.0, rim='cream_dk', inner='warm_grey')
    for k in range(4):
        a = math.pi / 2 * k
        for r in (2.35, 1.80):
            chevron(b, a, r, 'orange')
    b.loft([(0, 0, PAD_TOP - 0.01, 1.15, 1.15), (0, 0, PAD_TOP + 0.022, 1.15, 1.15), (0, 0, PAD_TOP + 0.022, 0.85, 0.85),
            (0, 0, PAD_TOP - 0.01, 0.85, 0.85)], 'cream', sides=8, caps=(False, False))           # centre ring
    for k in range(4):                                                                         # deck plate seams
        a = math.pi / 4 + math.pi / 2 * k
        b.box((math.cos(a) * 2.0, math.sin(a) * 2.0, PAD_TOP + 0.004), (1.62, 0.06, 0.028), 'grey_dk', rot=Rz(a))
    # cyan lights on the middle of each sloped edge
    r0, z0, r1, z1 = (PAD_R - 0.06) * math.cos(math.pi / 8), 0.13, (PAD_R - 0.20) * math.cos(math.pi / 8), PAD_TOP
    tilt = math.atan2(r0 - r1, z1 - z0)
    for k in range(8):
        a = math.pi / 4 * k
        rm, zm = (r0 + r1) / 2, (z0 + z1) / 2
        b.box((math.cos(a) * rm, math.sin(a) * rm, zm), (0.42, 0.10, 0.06), 'cyan', mat='glow_cyan',
              rot=Rz(a - math.pi / 2) @ Rx(-tilt))
    return {'notes': ['landing pad deck top z %.2f, corner radius %.2f, flats %.2f apart (walkable)'
                      % (PAD_TOP, PAD_R, 2 * PAD_R * math.cos(math.pi / 8))]}


# ---------------------------------------------------------------- rival assault lander

# An enemy's assault craft: it must read as a threat up close and from afar. Sloped armour plates over hard chines, a
# raised armoured cowl over the nose with one narrow visor slit, a squared blast door under a hazard-striped lintel with
# hydraulic rams on the ramp, cannons under the cowl, missile pods, swept fins.
# Hull sections front to back: y, half-widths (belly, chine, shoulder, roof), heights (belly, chine, shoulder, roof).
# A dark band parts the front plates from the rear ones, which stand proud of it as if they overlap.
LANDER_RINGS = [(-1.62, 0.58, 0.98, 0.70, 0.36, 0.74, 1.14, 1.80, 1.98),
                (-0.10, 0.72, 1.19, 0.86, 0.44, 0.66, 1.18, 2.00, 2.22),
                (0.08, 0.72, 1.19, 0.86, 0.44, 0.66, 1.18, 2.00, 2.22),
                (0.14, 0.76, 1.26, 0.91, 0.48, 0.62, 1.18, 2.08, 2.32),
                (1.25, 0.76, 1.26, 0.91, 0.48, 0.62, 1.20, 2.12, 2.36),
                (1.72, 0.66, 1.10, 0.80, 0.42, 0.70, 1.22, 2.04, 2.24)]
# the cowl over the nose, its top in line with the rear plates' roof, so the whole craft is one wedge rising from a low
# nose: y, half-width and height of its lower edge, half-width and height of its top
LANDER_COWL = [(-2.16, 0.24, 1.88, 0.16, 1.97),
               (-1.72, 1.02, 1.84, 0.66, 2.20),
               (-1.46, 0.98, 1.86, 0.56, 2.38),
               (-0.50, 0.94, 1.88, 0.50, 2.38),
               (-0.16, 0.90, 1.94, 0.46, 2.30)]
LEG_Y = (-0.80, 0.80)
RAMP_TOP = Vector((0.0, -1.50, 0.88))   # hinge line at the foot of the door
RAMP_ANGLE = math.radians(34)
RAMP_W, RAMP_T = 1.10, 0.10
DOOR_TOP = 1.66                         # underside of the striped lintel


def hull_ring(y, wb, wc, ws, wt, zb, zc, zs, zt):
    # edges: 0 right lower side, 1 right upper side, 2 right roof slope, 3 roof, 4 left roof slope, 5 left upper side,
    # 6 left lower side, 7 belly
    return [(wb, y, zb), (wc, y, zc), (ws, y, zs), (wt, y, zt), (-wt, y, zt), (-ws, y, zs), (-wc, y, zc), (-wb, y, zb)]


def hazard_bar(b, x0, x1, y0, y1, z0, z1, n, lean, cols):
    """A bar along X (y0..y1 deep, z0..z1 high) cut by slanted planes into n stripes of alternating colours."""
    rings = []
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n
        sl = 0.0 if i in (0, n) else lean
        rings.append([(x - sl, y0, z0), (x + sl, y0, z1), (x + sl, y1, z1), (x - sl, y1, z0)])
    return skin(b, rings, cols[0], band=lambda i, k: cols[i % 2], capcol=(cols[0], cols[0]))


def lander(b, v):
    solid = []

    def hull_band(i, k):
        if i in (0, 3):                    # the front and rear plates: light upper armour, darker below the chine
            return {0: TRIM, 6: TRIM, 7: DARK, 2: HULL_2, 4: HULL_2}.get(k, HULL)
        if i in (1, 2):                    # the dark band, and the rear plates' front edge stepping up out of it
            return DARK if i == 1 else TRIM
        return {7: DARK, 0: TRIM_DK, 6: TRIM_DK}.get(k, TRIM)
    hull = skin(b, [hull_ring(*r) for r in LANDER_RINGS], HULL, band=hull_band, capcol=(TRIM_DK, TRIM))
    solid.append(hull)
    for k in (1, 5):
        b.inset([hull.grid[(0, k)]], 0.10, 0.03, inner=HULL, rim=TRIM_DK)                 # raised plates, dark seams
        b.inset([hull.grid[(3, k)]], 0.12, -0.025, inner=HULL_2, rim=HULL)                # recessed side panels

    # the armoured cowl over the nose; its steep front face holds the visor, one narrow slit
    def cowl_band(i, k):
        if k == 3:
            return DARK
        if k == 1:
            return (HULL, HULL_2, HULL, HULL_2)[i]
        return TRIM if i == 0 else HULL
    cowl = skin(b, [[(wb, y, zb), (wt, y, zt), (-wt, y, zt), (-wb, y, zb)] for y, wb, zb, wt, zt in LANDER_COWL], HULL,
                band=cowl_band, capcol=(TRIM_DK, TRIM))
    b.inset([cowl.grid[(1, 1)]], 0.12, -0.04, inner=CANOPY, inner_mat='gloss', rim=TRIM_DK)
    # the blast door: a dark bay between two leaning jambs, the raised door's hazard-striped edge as the lintel
    b.box((0, -1.63, 1.31), (1.30, 0.06, 0.98), DARK)
    for s in (-1, 1):
        b.box((s * 0.68, -1.71, 1.24), (0.20, 0.26, 1.04), TRIM_DK, rot=Ry(-s * 0.07), taper=(0.8, 0.9))
    hazard_bar(b, -0.84, 0.84, -1.88, -1.58, DOOR_TOP, DOOR_TOP + 0.20, 5, 0.07, (HULL, DARK))
    # cannons under the cowl's overhang, one each side of the door
    for s in (-1, 1):
        b.box((s * 0.90, -1.52, 1.70), (0.30, 0.56, 0.36), TRIM_DK, taper=(0.85, 0.9))
        b.loft([(0, 0, 0.0, 0.07, 0.07), (0, 0, 0.70, 0.065, 0.065), (0, 0, 0.70, 0.095, 0.095),
                (0, 0, 0.90, 0.095, 0.095)], DARK, sides=6, caps=(False, True),
               m=T(s * 0.86, -1.72, 1.66) @ Rx(math.pi / 2), band=lambda i, k: (TRIM_DK, TRIM, (DARK, TRIM_DK)[k % 2])[i])
    # red lights: strips along the chines, the engine exhausts, a beacon on a fin, the missile heads
    for s in (-1, 1):
        beam(b, (s * 0.997, -1.50, 1.143), (s * 1.176, -0.20, 1.177), (0.07, 0.07), RED, ext=0.0, mat='glow_red')
    # low missile racks on the shoulders, raised a little to fire, three warheads in a row
    for s in (-1, 1):
        with b.at(T(s * 0.70, 0.55, 2.27) @ Rx(0.10)):
            pod = b.box((0, 0, 0), (0.40, 0.80, 0.22), TRIM_DK, taper=(0.85, 0.9))
            b.inset(pod.where(lambda f: f.normal.y < -0.9), 0.045, -0.05, inner=DARK, rim=TRIM)
            for x in (-0.11, 0.0, 0.11):
                b.ball((x, -0.355, 0.0), 0.045, RED, sides=4, rings=2, mat='glow_red')
    # the engine bank across the back: three nozzle bells in a row out of a dark recess
    eng = b.box((0, 1.80, 1.52), (1.76, 0.76, 0.80), TRIM, rot=Rx(-math.pi / 2), taper=(0.88, 0.84), bevel=0.03)
    solid.append(eng)
    rear = eng.where(lambda f: f.normal.y > 0.99)
    b.inset(rear, 0.05, 0.0, rim=TRIM_DK)
    b.inset(rear, 0.004, -0.06, inner=DARK, rim=DARK)
    for x in (-0.46, 0.0, 0.46):
        bell = b.loft([(0, 0, 0.0, 0.18, 0.18), (0, 0, 0.13, 0.215, 0.215)], TRIM_DK, sides=6, phase=0.0,
                      caps=(False, True), m=T(x, 2.09, 1.50) @ Rx(-math.pi / 2), band=lambda i, k: (TRIM_DK, TRIM)[k % 2])
        b.paint([f for f in bell.faces if f.is_valid and len(f.verts) == 6], RED, 'glow_red')
    # one swept dorsal fin with a beacon; an antenna off to one side of the cowl
    b.box((0, 1.10, 2.60), (0.12, 1.00, 0.56), TRIM_DK, taper=(0.5, 0.3), slant=(0, 0.40))
    b.ball((0, 1.50, 2.88), 0.06, RED, sides=4, rings=2, mat='glow_red')
    b.box((-0.34, -0.95, 2.65), (0.06, 0.06, 0.62), TRIM_DK, taper=0.5)
    # four landing legs: strut, knee block, lower strut, piston brace, foot pad
    for sx in (-1, 1):
        for yl in LEG_Y:
            hip, knee, ankle = Vector((sx * 0.92, yl, 0.98)), Vector((sx * 1.32, yl, 0.50)), Vector((sx * 1.32, yl, 0.10))
            solid.append(beam(b, hip, knee, (0.22, 0.20), TRIM_DK))
            solid.append(b.box(knee, (0.26, 0.30, 0.24), TRIM, taper=0.85))
            solid.append(beam(b, knee, ankle, (0.16, 0.16), DARK))
            beam(b, (sx * 0.40, yl, 0.80), knee + Vector((-sx * 0.06, 0, 0.05)), (0.10, 0.10), TRIM)
            solid.append(b.loft([(0, 0, -0.04, 0.30, 0.30), (0, 0, 0.06, 0.30, 0.30), (0, 0, 0.15, 0.17, 0.17)], DARK,
                                sides=4, phase=math.pi / 4, caps=(False, True), m=T(sx * 1.32, yl, 0),
                                band=lambda i, k: (DARK, TRIM_DK)[i]))
    # the ramp, down at the front: built in its own frame (x across, y down the ramp, z out of its top)
    d = Vector((0, -math.cos(RAMP_ANGLE), -math.sin(RAMP_ANGLE)))
    n = Vector((0, -math.sin(RAMP_ANGLE), math.cos(RAMP_ANGLE)))
    L = (RAMP_TOP.z + 0.045 - RAMP_T / 2 * math.cos(RAMP_ANGLE)) / math.sin(RAMP_ANGLE) - 0.03
    M = Matrix((Vector((-1, 0, 0)), d, n)).transposed().to_4x4()
    M.translation = RAMP_TOP
    with b.at(M):
        b.box((0, L / 2, 0), (RAMP_W, L + 0.06, RAMP_T), TRIM, bevel=0.025)
        for s in (-1, 1):
            b.box((s * (RAMP_W / 2 - 0.05), L / 2, 0.07), (0.10, L, 0.08), TRIM_DK)
        for t in (0.38, 0.72):
            b.box((0, L * t, 0.055), (RAMP_W - 0.2, 0.07, 0.035), DARK)
    # hydraulic rams from the door jambs down to the ramp's side rails: a sleeve, and the rod out of it
    for s in (-1, 1):
        top = Vector((s * 0.74, -1.78, 1.22))
        foot = M @ Vector((-s * (RAMP_W / 2 - 0.05), L * 0.42, 0.09))
        u = (foot - top).normalized()
        span = (foot - top).length
        b.loft([(0, 0, -0.04, 0.055, 0.055), (0, 0, span * 0.55, 0.055, 0.055)], TRIM, sides=6, caps=(False, True),
               m=along(top, u))
        b.loft([(0, 0, span * 0.45, 0.03, 0.03), (0, 0, span + 0.02, 0.03, 0.03)], HULL_2, sides=6,
               caps=(False, False), m=along(top, u))
    return {'solid': solid, 'points': {'ramp end (top surface, foot of the ramp)': RAMP_TOP + d * (L + 0.03) + n * (RAMP_T / 2),
                                       'ramp top (hinge, top surface)': RAMP_TOP + n * (RAMP_T / 2)}}


# ---------------------------------------------------------------- faction banner

BANNER_CB = (-0.085, 2.95)              # crossbar: y, z (in front of the pole)
FLAG_X = (-0.50, -0.27, 0.0, 0.27, 0.50)
FLAG_ROWS = ((2.95, (0.0, -0.012, -0.01, -0.012, 0.0)),      # z, y offset of each column: folds, the edges curling back
             (2.05, (0.08, -0.03, -0.05, -0.03, 0.07)),
             (1.29, (0.10, -0.015, -0.06, -0.02, 0.09)),
             (1.15, (0.10, -0.015, -0.06, -0.02, 0.09)))
EMBLEM_Z, EMBLEM_DY = 2.32, -0.033       # the star emblem's height, and the cloth's mean offset there
FLAG_T = 0.03


def star(r_out, r_in, cx=0.0, cy=0.0, n=5):
    return [(cx + math.cos(math.pi / 2 + math.pi * i / n) * (r_out if i % 2 == 0 else r_in),
             cy + math.sin(math.pi / 2 + math.pi * i / n) * (r_out if i % 2 == 0 else r_in)) for i in range(2 * n)]


def banner(b, v):
    solid = [b.loft([(0, 0, -0.04, 0.40, 0.40), (0, 0, 0.16, 0.40, 0.40), (0, 0, 0.30, 0.14, 0.14)], DARK, sides=6,
                    caps=(False, True), band=lambda i, k: ((DARK, TRIM_DK)[k % 2], TRIM_DK)[i])]   # weighted base
    solid.append(b.loft([(0, 0, 0.25, 0.07, 0.07), (0, 0, 3.04, 0.055, 0.055)], DARK, sides=6, caps=(False, True)))
    b.loft([(0, 0, 2.99, 0, 0), (0, 0, 3.07, 0.075, 0.075), (0, 0, 3.20, 0, 0)], TRIM_DK, sides=4, caps=(False, False))
    cy, cz = BANNER_CB
    b.box((0, -0.05, cz), (0.11, 0.10, 0.12), DARK)                                          # bracket
    b.loft([(0, 0, -0.60, 0.04, 0.04), (0, 0, 0.60, 0.04, 0.04)], DARK, sides=6, m=T(0, cy, cz) @ Ry(math.pi / 2))
    # the cloth: one column of points per fold, front face top to bottom then back face bottom to top; dark hem
    rings = []
    for j, x in enumerate(FLAG_X):
        front = [(x, cy + offs[j] - FLAG_T / 2, z) for z, offs in FLAG_ROWS]
        back = [(x, cy + offs[j] + FLAG_T / 2, z) for z, offs in reversed(FLAG_ROWS)]
        rings.append(front + back)
    skin(b, rings, CLOTH, band=lambda i, k: TRIM_DK if k in (2, 3, 4) else CLOTH, capcol=(CLOTH, CLOTH))
    # star emblem, through the cloth so it shows on both faces
    slab(b, star(0.20, 0.085), -0.035, 0.035, TRIM_DK, m=T(0, cy + EMBLEM_DY, EMBLEM_Z) @ Rx(math.pi / 2))
    return {'solid': solid}


# ---------------------------------------------------------------- icon-only models

def faction_emblem(b, v):
    """A shield badge with a stylised star, white and greys so the game can tint it. Built face up, then turned to the
    icon camera."""
    shield = [(-0.50, 0.56), (0.0, 0.64), (0.50, 0.56), (0.50, 0.12), (0.42, -0.22), (0.24, -0.50), (0.0, -0.68),
              (-0.24, -0.50), (-0.42, -0.22), (-0.50, 0.12)]
    body = slab(b, shield, -0.10, 0.06, E_LIGHT, chamfer=0.045, top=E_WHITE, edge=E_WHITE)
    b.inset([body.grid[('cap', 1)]], 0.10, -0.03, inner=E_GREY, rim=E_WHITE)
    slab(b, star(0.32, 0.135, cy=-0.03), 0.0, 0.11, E_LIGHT, chamfer=0.03, top=E_WHITE, edge=E_WHITE)
    d, R, U = cam_basis()
    nrm = (d - R * 0.32 + Vector((0, 0, 0.08))).normalized()
    return {'post': frame_from(nrm, R), 'detached_ok': True}


def upgrade(b, v):
    """An upward amber arrow over a small base module."""
    b.loft([(0, 0, 0.0, 0.62, 0.62), (0, 0, 0.08, 0.62, 0.62), (0, 0, 0.13, 0.56, 0.56)], 'grey_dk', sides=8,
           band=lambda i, k: ('plum', 'grey_dk')[i])
    b.loft([(0, 0, 0.10, 0.54, 0.54), (0, 0, 0.24, 0.54, 0.54), (0, 0, 0.46, 0.47, 0.47), (0, 0, 0.62, 0.30, 0.30),
            (0, 0, 0.68, 0.12, 0.12)], 'cream', sides=8,
           band=lambda i, k: ('orange', ('cream', CREAM_2)[k % 2], 'cream', 'cream_dk')[i])
    b.box((0, -0.50, 0.25), (0.24, 0.12, 0.30), 'plum')                                      # door
    b.box((0, -0.47, 0.43), (0.18, 0.08, 0.045), 'cyan', mat='glow_cyan')
    a = math.radians(315)
    b.loft([(0, 0, -0.03, 0.10, 0.10), (0, 0, 0.04, 0.10, 0.10)], 'cyan', sides=8, mat='glow_cyan',
           m=along((math.cos(a) * 0.49, math.sin(a) * 0.49, 0.32), (math.cos(a), math.sin(a), 0)))  # porthole
    arrow = [(-0.21, 0.0), (0.21, 0.0), (0.21, 0.54), (0.50, 0.54), (0.0, 1.10), (-0.50, 0.54), (-0.21, 0.54)]
    slab(b, arrow, -0.13, 0.13, AMBER_DK, chamfer=0.045, top='amber', edge='amber', top_mat='glow_amber',
         m=T(0, 0, 0.84) @ Rx(math.pi / 2))
    return {'post': Rz(math.radians(18)), 'detached_ok': True}


# ---------------------------------------------------------------- build, check, export

GEAR = dict(ao_dist=0.12, ao=0.5, fade=0.1, ground=False)
BUILDING = dict(ao_dist=0.45, ao=0.75, fade=0.22)
MODELS = [  # file, builder, budget, shade, kind ('ground' | 'icon'), icon key, centre the solid body, icon view, review elev.
    ('wall', wall, 220, dict(BUILDING), 'ground', 'wall', False, (32, 24), 18),
    ('wallpost', wallpost, 400, dict(BUILDING), 'ground', 'wallpost', False, (32, 24), 18),
    ('o2gen', o2gen, 500, dict(BUILDING), 'ground', 'o2gen', False, (32, 24), 18),
    ('solar', solar, 400, dict(BUILDING), 'ground', 'solar', False, (32, 24), 22),
    ('landingpad', landingpad, 400, dict(ao_dist=0.5, ao=0.7, fade=0.25), 'ground', 'landingpad', False, (32, 50), 34),
    ('lander', lander, 1030, dict(ao_dist=0.6, ao=0.75, fade=0.22), 'ground', None, True, None, 18),
    ('banner', banner, 200, dict(ao_dist=0.25, ao=0.6, fade=0.2), 'ground', None, False, None, 14),
    ('faction_icon', faction_emblem, 999, dict(GEAR), 'icon', 'faction', False, (32, 24), None),
    ('upgrade_icon', upgrade, 999, dict(GEAR), 'icon', 'upgrade', False, (32, 24), None),
]
NEW_MODELS = {'wall', 'wallpost', 'o2gen', 'solar', 'landingpad', 'lander', 'banner'}
NEW_ICONS = {'wall', 'wallpost', 'o2gen', 'solar', 'landingpad', 'faction', 'upgrade'}
# With only=, the review scenes that show the whole set (the base, the faction tints, the wall joints) still need the
# models not named: those are built for the renders only, and never checked, exported or copied.
SCENE_MODELS = {'wall', 'wallpost', 'o2gen', 'solar', 'landingpad', 'lander', 'banner'}


def wall_ends(me):
    """The wall's end faces: where they are, how flat, and whether both ends have the same outline."""
    co = [v.co for v in me.vertices]
    ends = {}
    for s in (-1, 1):
        fs = [p for p in me.polygons if all(abs(co[i].x - s * WALL_HX) < 1e-5 for i in p.vertices)]
        outline = sorted((round(co[i].y, 4), round(co[i].z, 4)) for p in fs for i in p.vertices)
        ends[s] = (len(fs), sum(p.area for p in fs), min(p.normal.x * s for p in fs) if fs else 0, outline)
    mx = max(abs(c.x) for c in co)
    good = abs(mx - WALL_HX) < 1e-5 and ends[-1][3] == ends[1][3] and ends[1][0] > 0 and ends[1][2] > 0.9999
    return ('WALL ends: max |x| %.4f; end faces %d / %d, area %.3f / %.3f m2, normal along X %.4f; both outlines '
            'identical: %s  %s' % (mx, ends[-1][0], ends[1][0], ends[-1][1], ends[1][1], min(ends[-1][2], ends[1][2]),
                                   ends[-1][3] == ends[1][3], 'ok' if good else 'FAIL')), good


def solid_verts(parts):
    """Positions of the solid parts' vertices, with their neighbours (an inset adds an outer ring of new vertices)."""
    vs = {w for prt in parts for p in prt.verts if p.is_valid for f in p.link_faces for w in f.verts}
    return [w.co.copy() for w in vs]


coll = kit.clean_scene()
results, notes, built, failed = [], [], {}, 0
for full, fn, budget, shade_kw, kind, key, centre, iview, rel in MODELS:
    context = bool(ONLY) and full not in ONLY
    if context and not (RENDERS and full in SCENE_MODELS):
        continue
    b = kit.Builder(full, seed=300 + len(full) * 7)
    info = fn(b, 0) or {}
    pts = {k: Vector(p) for k, p in info.get('points', {}).items()}
    if 'post' in info:
        bmesh.ops.transform(b.bm, matrix=info['post'], verts=b.bm.verts[:])
        pts = {k: info['post'] @ p for k, p in pts.items()}
    lowest = min(p.co.z for p in b.bm.verts)
    if kind == 'ground':
        if centre:                                 # centre the solid body (not counting the ramp) on the origin
            vs = solid_verts(info['solid'])
            cx = (min(c.x for c in vs) + max(c.x for c in vs)) / 2
            cy = (min(c.y for c in vs) + max(c.y for c in vs)) / 2
            for p in b.bm.verts:
                p.co.x -= cx
                p.co.y -= cy
            pts = {k: p - Vector((cx, cy, 0)) for k, p in pts.items()}
            if not context:
                notes.append('%s solid body centred on the origin: moved by (%.3f, %.3f)' % (full, -cx, -cy))
        for p in b.bm.verts:                       # flat base sunk 4 cm, nothing deeper
            p.co.z = max(p.co.z, -0.04)
    if context:
        ob = b.finish(coll, **shade_kw)
        co = [v.co for v in ob.data.vertices]
        built[full] = dict(ob=ob, lo=[min(c[i] for c in co) for i in range(3)], hi=[max(c[i] for c in co) for i in range(3)],
                           kind=kind, key=None, iview=iview, rel=rel, context=True)
        continue
    solid_r = None
    if info.get('solid'):
        sv = solid_verts(info['solid'])
        solid_r = max(math.hypot(c.x, c.y) for c in sv)
        notes.append('%s solid parts: footprint x %.2f..%.2f, y %.2f..%.2f, radius %.2f from the origin' % (
            full, min(c.x for c in sv), max(c.x for c in sv), min(c.y for c in sv), max(c.y for c in sv), solid_r))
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
    tris = kit.tri_count(ob)
    glow = [p for p in me.polygons if me.materials[p.material_index].name.startswith('glow')]
    gfrac = sum(p.area for p in glow) / max(1e-9, sum(p.area for p in me.polygons))
    loose_ok = nfloat == 0 or info.get('detached_ok')
    ok = tris <= budget and loose_ok and loose == 0 and len(me.materials) <= 3 and \
        (kind != 'ground' or -0.05 <= lo[2] <= -0.03)
    if info.get('wall'):
        line, good = wall_ends(me)
        notes.append(line)
        ok = ok and good
    if info.get('wallpost'):
        line, good = post_report(me)
        notes.append(line)
        ok = ok and good
    for k, p in pts.items():
        notes.append('%s %s at (%.3f, %.3f, %.3f), %.2f m from the origin across the ground'
                     % (full, k, p.x, p.y, p.z, math.hypot(p.x, p.y)))
    for n_ in info.get('notes', []):
        notes.append('%s %s' % (full, n_))
    if kind != 'icon':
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
    else:
        failed += 0 if ok else 1
    results.append('MODEL %-12s %3d tris (budget %d%s)  parts %2d  floating %d  loose %d  mats %d (%s)  size %.2f x %.2f x %.2f  '
                   'z %.3f..%.3f (before sinking %.3f)  bbox centre (%.2f, %.2f)  glow %.1f%%  %sradius all %.2f  %s' % (
                       full, tris, budget, '' if tris <= budget else ' OVER', len(isl), nfloat, loose, len(me.materials),
                       ','.join(m.name for m in me.materials), hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], lo[2], hi[2],
                       lowest, (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, 100 * gfrac,
                       ('solid radius %.2f  ' % solid_r) if solid_r else '', max(math.hypot(c.x, c.y) for c in co),
                       'ok' if ok else 'FAIL'))
    built[full] = dict(ob=ob, lo=lo, hi=hi, kind=kind, key=key, iview=iview, rel=rel)

for r in results:
    print(r)
for n_ in notes:
    print('NOTE', n_)
print('FAILED %d' % failed)


# ---------------------------------------------------------------- review renders and icons

FLOORS = {'orange': ('#F07A30', '#F59448'), 'charcoal': ('#4C4149', '#63565E'),
          'paleblue': ('#A9C4D6', '#C2D6E2'), 'teal': ('#3E9A84', '#52AE94')}
# Icons are drawn with no bloom behind them: a deeper emission colour at a low strength over a dimmed base colour keeps
# red and amber saturated (same values as export_extras.py). Only for the icon renders; the GLBs are already exported.
ICON_GLOW = {'glow_red': ((1.0, 0.08, 0.04), 0.6, 0.3),
             'glow_amber': ((1.0, 0.45, 0.05), 0.8, 0.3)}
TINTS = (('red', '#C8403C'), ('blue', '#3C6CD0'), ('green', '#4CA458'))


def icon_glow():
    for name, (rgb, strength, dim) in ICON_GLOW.items():
        m = bpy.data.materials.get(name)
        if not m:
            continue
        nt = m.node_tree
        bsdf = nt.nodes['Principled BSDF']
        bsdf.inputs['Emission Color'].default_value = (*rgb, 1)
        bsdf.inputs['Emission Strength'].default_value = strength
        bsdf.inputs['Specular IOR Level'].default_value = 0.0
        mul = nt.nodes.new('ShaderNodeMix')
        mul.data_type, mul.blend_type = 'RGBA', 'MULTIPLY'
        mul.inputs['Factor'].default_value = 1.0
        mul.inputs[7].default_value = (dim, dim, dim, 1)
        vc = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeVertexColor')
        nt.links.new(vc.outputs['Color'], mul.inputs[6])
        nt.links.new(mul.outputs[2], bsdf.inputs['Base Color'])


def make_floor(name, c0, c1, radius=20, n=34):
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


def tinted_copy(ob, hexcol):
    """A copy whose painted materials multiply the vertex colour by a faction colour, as the game does."""
    o = ob.copy()
    o.data = ob.data.copy()
    coll.objects.link(o)
    for i, m in enumerate(o.data.materials):
        if m.name.startswith('glow'):
            continue
        mc = m.copy()
        nt = mc.node_tree
        bsdf = nt.nodes['Principled BSDF']
        vc = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeVertexColor')
        mul = nt.nodes.new('ShaderNodeMix')
        mul.data_type, mul.blend_type = 'RGBA', 'MULTIPLY'
        mul.inputs['Factor'].default_value = 1.0
        mul.inputs[7].default_value = (*kit.lin(hexcol), 1)
        nt.links.new(vc.outputs['Color'], mul.inputs[6])
        nt.links.new(mul.outputs[2], bsdf.inputs['Base Color'])
        o.data.materials[i] = mc
    return o


NEUTRAL_ICONS = {'faction'}             # tinted by the game: the warm icon light would shift every faction's colour


def neutralise(path):
    """Same lighting and shading, but in neutral greys (its brightest white back to near white), so a tint is exact."""
    import numpy as np
    img = bpy.data.images.load(path)
    w, h = img.size
    px = np.empty(w * h * 4, np.float32)
    img.pixels.foreach_get(px)
    px = px.reshape(-1, 4)
    y = px[:, 0] * 0.299 + px[:, 1] * 0.587 + px[:, 2] * 0.114
    solid = px[:, 3] > 0.98
    gain = 0.96 / max(1e-3, float(np.percentile(y[solid], 99))) if solid.any() else 1.0
    px[:, :3] = np.clip(y * gain, 0.0, 1.0)[:, None]
    img.pixels.foreach_set(px.ravel())
    img.save()
    bpy.data.images.remove(img)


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
    # the base this set must belong to, and the astronaut for scale
    extra = []
    for fname in ('Astronaut.glb', 'shelter.glb', 'turret.glb', 'shieldgen.glb', 'workbench.glb', 'rocket.glb'):
        p = os.path.join(GAME, 'models', fname)
        if os.path.exists(p):
            before = set(bpy.data.objects)
            bpy.ops.import_scene.gltf(filepath=p)
            new = [o for o in bpy.data.objects if o not in before]
            extra.append((fname, [o for o in new if o.parent is None], new))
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

    def shot(path, tgt, az, el, dist, res=(1200, 640), samples=24):
        tgt = Vector(tgt)
        cam.location = tgt + view_dir(az, el) * dist
        kit.look_at(cam, tgt)
        kit.render(os.path.join(RENDERS, path), res=res, samples=samples)

    for full, m in built.items():
        if m['kind'] == 'icon' or m.get('context'):
            continue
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

    # three walls in a row, 4 m apart: the joints
    if 'wall' in built and not built['wall'].get('context'):
        wob = built['wall']['ob']
        row = []
        for x in (-4.0, 4.0):
            o = wob.copy()
            coll.objects.link(o)
            o.location = (x, 0, 0)
            copies.append(o)
            row.append(o)
        for fl in ('orange', 'charcoal'):
            show([wob] + row, fl)
            shot('wall_row_%s.png' % fl, (0, 0, 0.8), 25, 16, 17.0, res=(1600, 700))
        show([wob] + row, 'paleblue')
        shot('wall_joint_front.png', (2.0, 0, 0.9), 22, 12, 3.6, res=(900, 700))
        shot('wall_joint_back.png', (2.0, 0, 0.9), 200, 18, 3.6, res=(900, 700))

    def game_camera(focus, yaw, pitch, dist):
        """The game's orbit camera (view.js): 50 degree vertical view, yaw 0 behind the focus on -Y."""
        cam.data.sensor_fit, cam.data.angle_y = 'VERTICAL', math.radians(50)
        cp = math.cos(pitch)
        cam.location = Vector(focus) + Vector((math.sin(yaw) * cp, -math.cos(yaw) * cp, math.sin(pitch))) * dist
        kit.look_at(cam, focus)

    # wall posts on a run of four walls that turns 90, 45 and 20 degrees (the walls meet at 90, 135 and 160 degrees),
    # one on every joint and one on each free end, as the game places them. Each joint from the survival camera (focus
    # 1.35 m up, 6.5 m away, pitch 0.28: 3.15 m up) outside and inside the turn; the run from the colony camera (pitch
    # 0.95, 20 m: its closest zoom), with and without the posts
    if 'wallpost' in built and 'wall' in built and not built['wallpost'].get('context'):
        wob, pob = built['wall']['ob'], built['wallpost']['ob']
        heads = [0.0, 90.0, 45.0, 25.0]
        run = [Vector((-6.0, -3.0, 0.0))]
        for h in heads:
            run.append(run[-1] + Vector((math.cos(math.radians(h)), math.sin(math.radians(h)), 0.0)) * 2 * WALL_HX)
        walls, posts = [], []
        for i, p in enumerate(run):
            if i < len(heads):
                o = wob.copy()
                coll.objects.link(o)
                o.location, o.rotation_euler = (run[i] + run[i + 1]) / 2, (0, 0, math.radians(heads[i]))
                copies.append(o)
                walls.append(o)
            o = pob.copy()
            coll.objects.link(o)
            o.location, o.rotation_euler = p, (0, 0, math.radians(heads[min(i, len(heads) - 1)]))
            copies.append(o)
            posts.append(o)
        for j, angle in ((1, 90), (2, 135), (3, 160)):
            inside = ((run[j + 1] - run[j]).normalized() - (run[j] - run[j - 1]).normalized()).normalized()
            for tag, way in (('out', -inside), ('in', inside)):
                way = Matrix.Rotation(math.radians(25), 3, 'Z') @ way
                show(walls + posts, 'orange')
                game_camera(run[j] + Vector((0, 0, 1.35)), math.atan2(way.x, -way.y), 0.28, 6.5)
                kit.render(os.path.join(RENDERS, 'wallpost_joint%d_%s.png' % (angle, tag)), res=(1200, 675), samples=24)
        mid = sum(run, Vector()) / len(run)
        for tag, obs in (('', walls + posts), ('_noposts', walls)):
            show(obs, 'orange')
            game_camera(mid + Vector((0, 0, 1.0)), 0.5, 0.95, 20.0)
            kit.render(os.path.join(RENDERS, 'wallpost_colony%s.png' % tag), res=(1600, 900), samples=24)
        cam.data.sensor_fit, cam.data.lens = 'AUTO', 50

    # the lander as a player meets it: from the eye height (1.68 m) of a 1.8 m astronaut standing 5 m in front of its
    # centre, straight on and from 30 degrees to the side; 60 degree vertical view, so the ramp's foot is in frame
    if 'lander' in built and not built['lander'].get('context'):
        lob = built['lander']['ob']
        for tag, az in (('', 0.0), ('_side', 30.0)):
            a = math.radians(az)
            show([lob], 'orange')
            cam.data.sensor_fit, cam.data.angle_y = 'VERTICAL', math.radians(60)
            cam.location = (5.0 * math.sin(a), -5.0 * math.cos(a), 1.68)
            kit.look_at(cam, (0.0, -0.6, 1.25))
            kit.render(os.path.join(RENDERS, 'lander_closeup%s.png' % tag), res=(1200, 800), samples=32)
        cam.data.sensor_fit, cam.data.lens = 'AUTO', 50

    # the lander and the banner tinted with three faction colours, as the game draws them
    tinted = []
    for i, (nm, hx) in enumerate(TINTS):
        for name, off in (('lander', Vector((0, 0, 0))), ('banner', Vector((1.2, -3.6, 0)))):
            if name in built:
                o = tinted_copy(built[name]['ob'], hx)
                o.location = Vector(((i - 1) * 5.0, 0, 0)) + off
                copies.append(o)
                tinted.append(o)
    if tinted:
        for fl in ('orange', 'charcoal', 'paleblue', 'teal'):
            show(tinted, fl)
            shot('faction_tint_%s.png' % fl, (0, -1.0, 1.2), 28, 16, 21.0, res=(1600, 800))

    # the whole set beside the existing base
    place = {'wall': [(-6.0, -6.5, 0.0), (-2.0, -6.5, 0.0), (2.0, -6.5, 0.0)], 'o2gen': [(-1.6, 1.4, 0.4)],
             'wallpost': [(-8.0, -6.5, 0.0), (-4.0, -6.5, 0.0), (0.0, -6.5, 0.0), (4.0, -6.5, 0.0)],
             'solar': [(2.2, -1.6, 0.0), (5.6, -1.6, 0.0)], 'landingpad': [(8.0, 5.5, 0.0)],
             'lander': [(-9.5, 10.5, 2.5)], 'banner': [(-6.2, 7.2, 0.0)]}
    extra_place = {'Astronaut.glb': (0.4, -3.6), 'shelter.glb': (-6.0, 1.0), 'turret.glb': (5.6, -5.4),
                   'shieldgen.glb': (-2.2, 5.6), 'workbench.glb': (1.6, 2.4), 'rocket.glb': (8.0, 5.5)}
    scene_obs = []
    for name, spots in place.items():
        if name not in built:
            continue
        for j, (x, y, rz) in enumerate(spots):
            o = built[name]['ob'] if j == 0 else built[name]['ob'].copy()
            if j:
                coll.objects.link(o)
                copies.append(o)
            o.location, o.rotation_euler = (x, y, 0), (0, 0, rz)
            scene_obs.append(o)
    for fname, roots, _ in extra:
        for o in roots:
            if fname in extra_place:
                o.location = (*extra_place[fname], 0)
    exnames = tuple(extra_place)
    for fl in FLOORS:
        show(scene_obs, fl, extras=exnames)
        cam.location = (3.0, -21.0, 11.5)
        kit.look_at(cam, (0.5, 1.8, 0.6))
        kit.render(os.path.join(RENDERS, 'base_%s.png' % fl), res=(1600, 900), samples=24)
    show(scene_obs, 'orange', extras=exnames)
    # silhouette: swap the materials per mesh (copies share their mesh), then put them back
    black = bpy.data.materials.new('_sil_colony2')
    black.use_nodes = True
    bs = black.node_tree.nodes['Principled BSDF']
    bs.inputs['Base Color'].default_value = (0, 0, 0, 1)
    bs.inputs['Roughness'].default_value = 1
    bs.inputs['Specular IOR Level'].default_value = 0
    saved = {}
    for o in scene_obs + [o for fname, _, new in extra if fname in exnames for o in new]:
        if o.type == 'MESH' and o.data not in saved:
            saved[o.data] = list(o.data.materials)
            for i in range(len(o.data.materials)):
                o.data.materials[i] = black
    kit.render(os.path.join(RENDERS, 'base_silhouette.png'), res=(1600, 900), samples=8)
    for me_, mats in saved.items():
        for i, mm in enumerate(mats):
            me_.materials[i] = mm
    # from the game's camera: 3.1 m up, 50 degree view, behind the player; outside the wall, then inside the base
    cam.data.sensor_fit, cam.data.angle_y = 'VERTICAL', math.radians(50)
    for tag, loc, aim in (('out', (0.4, -15.5, 3.15), (0.4, -4.0, 0.4)), ('in', (-3.5, 9.5, 3.15), (0.5, -1.5, 0.4))):
        cam.location = loc
        kit.look_at(cam, aim)
        for fl in ('orange', 'teal'):
            show(scene_obs, fl, extras=exnames)
            kit.render(os.path.join(RENDERS, 'game_view_%s_%s.png' % (tag, fl)), res=(1600, 900), samples=24)
    cam.data.sensor_fit, cam.data.lens = 'AUTO', 50
    for m in built.values():
        m['ob'].location = (0, 0, 0)
        m['ob'].rotation_euler = (0, 0, 0)

    # icons: alone, transparent, orthographic, filling 80% of the frame (as export_extras.py)
    scene.use_nodes = False
    scene.render.film_transparent = True
    icon_glow()
    for f in floors.values():
        f.hide_render = True
    for light in bpy.data.lights:
        if light.name == 'Sun':
            light.energy = 5.5
    cam.data.type = 'ORTHO'
    icons = []
    for full, m in built.items():
        if not m['key']:
            continue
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
        if m['key'] in NEUTRAL_ICONS:
            neutralise(path)
        icons.append(path)
        if failed == 0 and not NOCOPY and m['key'] in NEW_ICONS:
            shutil.copyfile(path, os.path.join(GAME, 'icons', m['key'] + '.png'))
            print('ICON', os.path.join(GAME, 'icons', m['key'] + '.png'))
    if icons and not ONLY:                 # with only=, the sheet would lose the icons not built
        icon_sheet(icons, os.path.join(RENDERS, 'icons_sheet.png'))
