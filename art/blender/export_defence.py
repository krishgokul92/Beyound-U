# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Build, check, export and render the defence structures: the turret and the shield generator.
blender -b --factory-startup -P export_defence.py -- <out_dir> [render_dir | norender]

turret.glb    two objects: `base` (origin on the ground at the centre) and `head` (origin on the
              vertical axis at the bearing, so the game spins it about its local vertical axis).
shieldgen.glb one object, origin on the ground at the centre.
+Z up, front facing -Y. Every object is checked for floating parts with integrity.py, and the
turret head's collar is measured against the base's bearing ring at every rotation, before export."""
import json, math, os, struct, sys
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit
from kit import T, Rx, Ry, Rz

_argv = sys.argv
sys.argv = ['integrity', '--']          # integrity.py checks the models named on its command line; name none
import integrity
sys.argv = _argv

CREAM_2 = '#E0CDB2'                     # a second cream for panel variation (as on the shelter)

# ---- turret layout (metres)
BEARING = 1.20                          # top of the base's bearing ring = the head's origin
COLLAR_R, COLLAR_SINK = 0.17, 0.04      # the head's round collar: corner radius, depth into the bearing ring
BARREL_X, BARREL_Z = 0.125, 0.27        # barrel axes, relative to the head origin
BARREL_Y0, TIP_LEN = -0.24, 0.50        # where the barrels start, and how far the emitter tips reach
MUZZLE = Vector((0.0, BARREL_Y0 - TIP_LEN, BARREL_Z))    # midway between the two emitter tips, head space
TURRET_TRIS, SHIELD_TRIS = 520, 620
ORB = Vector((0.0, 0.0, 2.05))          # centre of the shield generator's emitter orb
ORB_R = 0.19


def along(pos, direction):
    """Matrix that puts local +Z along a direction at a position."""
    return T(Vector(pos)) @ Vector(direction).normalized().to_track_quat('Z', 'Y').to_matrix().to_4x4()


def beam(b, p0, p1, w, color, bevel=0.0, ext=0.03, **kw):
    """A box running from p0 to p1, a little longer at both ends so it sinks into what it joins."""
    p0, p1 = Vector(p0), Vector(p1)
    d = p1 - p0
    rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    w = w if isinstance(w, tuple) else (w, w)
    return b.box((p0 + p1) / 2, (w[0], w[1], d.length + 2 * ext), color, rot=rot, bevel=bevel, **kw)


def polys_of(part):
    return [[v.co.copy() for v in f.verts] for f in part.faces if f.is_valid]


def radial(deg, r, z):
    a = math.radians(deg)
    return Vector((math.cos(a) * r, math.sin(a) * r, z))


# ---------------------------------------------------------------- turret

def turret_base(b):
    # post, armour collar, trim and bearing ring in one loft. phase 0: the faces look toward
    # 30 + 60k degrees, so one faces -Y (the status light) and three face the legs
    def band(i, k):
        return ('plum', 'plum' if k % 2 else 'grey_dk', 'cream_dk', CREAM_2 if k % 3 == 0 else 'cream', 'orange_dk', 'orange',
                'grey_dk', 'plum')[i]
    b.loft([(0, 0, 0.24, 0, 0), (0, 0, 0.34, 0.20, 0.20), (0, 0, 0.66, 0.15, 0.15), (0, 0, 0.70, 0.28, 0.28),
            (0, 0, 0.94, 0.26, 0.26), (0, 0, 0.95, 0.31, 0.31), (0, 0, 1.03, 0.31, 0.31), (0, 0, 1.06, 0.25, 0.25),
            (0, 0, BEARING, 0.24, 0.24)], 'warm_grey', sides=6, phase=0.0, caps=(False, True), band=band)
    # tripod: one leg to the back, two to the front corners
    for deg in (90, 210, 330):
        foot = radial(deg, 0.44, 0.0)
        beam(b, radial(deg, 0.10, 0.52), radial(deg, 0.44, 0.12), (0.16, 0.14), 'grey_dk')
        beam(b, radial(deg, 0.19, 0.43), radial(deg, 0.31, 0.29), (0.22, 0.20), 'orange', ext=0.0)     # knee block
        b.loft([(0, 0, -0.04, 0.19, 0.17), (0, 0, 0.07, 0.19, 0.17), (0, 0, 0.15, 0.11, 0.10)], 'grey_dk', sides=4,
               caps=(False, True), m=T(foot) @ Rz(math.radians(deg)), band=lambda i, k: 'plum' if i == 0 else None)
    # status light on the front of the collar
    b.box((0, -0.235, 0.82), (0.11, 0.05, 0.08), 'cyan', mat='glow_cyan')


def turret_head(b):
    """Built around its own origin (the bearing). Returns the collar's polygons for the joint check."""
    hp = math.pi / 2
    collar = b.loft([(0, 0, -COLLAR_SINK, COLLAR_R, COLLAR_R), (0, 0, 0.17, COLLAR_R, COLLAR_R)], 'grey_dk', sides=6, phase=0.0,
                    caps=(False, False), band=lambda i, k: 'plum' if k % 2 else None)
    house = b.box((0, 0.02, 0.30), (0.56, 0.62, 0.38), 'cream', bevel=0.05, taper=(0.84, 0.86))
    b.inset(house.where(lambda f: f.normal.y < -0.9), 0.04, -0.03, inner='plum', rim='cream_dk')      # gun port
    b.paint(house.where(lambda f: f.normal.y > 0.9), 'cream_dk')
    b.box((0, 0.02, 0.495), (0.17, 0.52, 0.04), 'orange', taper=(0.9, 0.96))                          # stripe
    for s in (-1, 1):
        m = T(s * BARREL_X, BARREL_Y0, BARREL_Z) @ Rx(hp)                                             # local +Z points along -Y
        b.loft([(0, 0, 0, 0.078, 0.078), (0, 0, 0.33, 0.066, 0.066), (0, 0, 0.35, 0.092, 0.092), (0, 0, 0.45, 0.092, 0.092)],
               'grey_dk', sides=6, caps=(False, True), m=m, band=lambda i, k: ('grey_dk', 'plum', 'orange')[i])
        b.loft([(0, 0, 0.40, 0.056, 0.056), (0, 0, TIP_LEN, 0.056, 0.056)], 'cyan', sides=6, caps=(False, True),
               mat='glow_cyan', m=m)
        # trunnion discs on the sides
        b.loft([(0, 0, 0, 0.12, 0.12), (0, 0, 0.09, 0.10, 0.10)], 'grey_dk', sides=6, caps=(False, True),
               m=T(s * 0.22, 0.06, 0.28) @ Ry(s * hp), band=lambda i, k: 'warm_grey' if k % 2 else None)
    # sensor eye, off centre
    b.box((0.16, 0.13, 0.54), (0.13, 0.13, 0.12), 'grey_dk', taper=0.8)
    b.ball((0.16, 0.13, 0.63), 0.075, 'amber', sides=6, rings=3, mat='glow_amber')
    # counterweight with an ammo cell
    b.box((0, 0.40, 0.27), (0.38, 0.20, 0.26), 'grey_dk', taper=(0.9, 0.8))
    b.box((0, 0.505, 0.27), (0.20, 0.06, 0.13), 'orange', taper=0.9)
    return polys_of(collar)


# ---------------------------------------------------------------- shield generator

def shieldgen(b):
    # plinth, trim and housing in one loft. default phase: the faces look toward 45k degrees
    def band(i, k):
        return ('plum', 'grey_dk', 'orange', 'orange', ('cream', CREAM_2, 'cream', 'cream_dk')[(k * 3) % 4], 'cream_dk')[i]
    prof = [(-0.04, 0.62), (0.14, 0.62), (0.22, 0.52), (0.30, 0.52), (0.34, 0.47), (0.80, 0.40), (0.90, 0.26)]
    b.loft([(0, 0, z, r, r) for z, r in prof], 'grey_dk', sides=8, caps=(False, True), band=band)
    # four buttress feet on the diagonals
    for deg in (45, 135, 225, 315):
        beam(b, radial(deg, 0.36, 0.46), radial(deg, 0.84, 0.11), (0.20, 0.17), 'grey_dk')
        beam(b, radial(deg, 0.47, 0.42), radial(deg, 0.61, 0.31), (0.26, 0.23), 'orange', ext=0.0)
        b.loft([(0, 0, -0.04, 0.24, 0.20), (0, 0, 0.07, 0.24, 0.20), (0, 0, 0.15, 0.15, 0.13)], 'grey_dk', sides=4,
               caps=(False, True), m=T(radial(deg, 0.84, 0)) @ Rz(math.radians(deg)), band=lambda i, k: 'plum' if i == 0 else None)
    # control console with the glowing strip, on the front
    b.box((0, -0.40, 0.56), (0.32, 0.09, 0.22), 'grey_dk', taper=(0.9, 1.0))
    b.box((0, -0.445, 0.58), (0.24, 0.03, 0.08), 'cyan', mat='glow_cyan')
    # amber studs on the eight corners of the housing
    for k in range(8):
        u = radial(22.5 + 45 * k, 1, 0)
        b.loft([(0, 0, -0.03, 0.082, 0.082), (0, 0, 0.065, 0, 0)], 'amber', sides=4, caps=(False, False), mat='glow_amber',
               m=along(u * 0.427 + Vector((0, 0, 0.62)), u))
    # focusing spike in the middle
    b.loft([(0, 0, 0.84, 0.27, 0.27), (0, 0, 0.99, 0.22, 0.22), (0, 0, 1.03, 0.12, 0.12), (0, 0, 1.36, 0, 0)], 'grey_dk', sides=6,
           caps=(False, False), band=lambda i, k: ('grey_dk', 'orange', 'plum')[i])
    # three prongs that curve in and clasp the orb (local +X is outward)
    for deg in (90, 210, 330):
        with b.at(Rz(math.radians(deg))):
            b.loft([(0.34, 0, 0.66, 0.15, 0.13), (0.52, 0, 1.12, 0.14, 0.12), (0.52, 0, 1.50, 0.14, 0.12),
                    (0.38, 0, 1.82, 0.16, 0.11), (0.17, 0, 2.00, 0.15, 0.10)], 'cream', sides=4,
                   band=lambda i, k: 'orange' if i == 3 else ('cream_dk', 'grey_dk', CREAM_2, 'cream')[k])
            b.box((0.41, 0, 0.845), (0.27, 0.25, 0.11), 'orange', taper=0.9)             # socket where the prong leaves the housing
            b.box((0.52, 0, 1.31), (0.235, 0.20, 0.09), 'grey_dk')                       # knee band
    # the emitter orb
    b.ball(ORB, ORB_R, 'cyan', sides=6, rings=4, squash=(1, 1, 1.12), mat='glow_cyan')


# ---------------------------------------------------------------- checks

def float_report(ob):
    me = ob.data
    isl = integrity.islands_of(me)
    bad, co = integrity.floating(me, isl)
    for comp in bad:
        for i in comp:
            vs = {x for f in isl[i] for x in me.polygons[f].vertices}
            cen = sum((co[x] for x in vs), Vector()) / len(vs)
            print('  FLOATING part in %s: centre (%.2f, %.2f, %.2f), %d faces' % (ob.name, cen.x, cen.y, cen.z, len(isl[i])))
    used = {i for p in me.polygons for i in p.vertices}
    return len(isl), sum(len(c) for c in bad), len(me.vertices) - len(used)


def glow_share(ob):
    me = ob.data
    glow = sum(p.area for p in me.polygons if me.materials[p.material_index].name.startswith('glow'))
    return glow / sum(p.area for p in me.polygons)


def describe(ob, budget=None):
    parts, nfloat, loose = float_report(ob)
    tris = kit.tri_count(ob)
    co = [v.co + ob.location for v in ob.data.vertices]
    lo = [min(c[i] for c in co) for i in range(3)]
    hi = [max(c[i] for c in co) for i in range(3)]
    line = ('OBJECT %-9s %4d tris%s  parts %d  floating %d  loose verts %d  materials %d  glow %.1f%% of surface  '
            'size %.2f x %.2f x %.2f  min (%.2f, %.2f, %.2f) max (%.2f, %.2f, %.2f)'
            % (ob.name, tris, '' if budget is None else ' (budget %d%s)' % (budget, '' if tris <= budget else ' OVER'), parts, nfloat,
               loose, len(ob.data.materials), 100 * glow_share(ob), hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], *lo, *hi))
    return line, tris, nfloat, lo, hi


def joint_check(base_ob, head_ob, collar):
    """The head's collar against the base's bearing ring, at every rotation of the head."""
    me = base_ob.data
    co = [v.co.copy() for v in me.vertices]
    base_tree = BVHTree.FromPolygons(co, [tuple(p.vertices) for p in me.polygons], epsilon=0.0)
    top = max(c.z for c in co)
    # the bearing ring's top face: how far its edges are from the axis (the circle that fits inside it)
    inner = 9.0
    for p in me.polygons:
        if all(abs(co[v].z - top) < 1e-5 for v in p.vertices):
            for a, c in zip(p.vertices, list(p.vertices[1:]) + [p.vertices[0]]):
                e = co[c].xy - co[a].xy
                t = max(0.0, min(1.0, -co[a].xy.dot(e) / e.length_squared))
                inner = min(inner, (co[a].xy + e * t).length)
    origin = head_ob.location
    collar_r = max(math.hypot(p.x, p.y) for poly in collar for p in poly)
    depth = top - (min(p.z for poly in collar for p in poly) + origin.z)
    cuts = []
    for step in range(72):                                   # every 5 degrees
        rot = Rz(math.radians(step * 5))
        verts, faces = [], []
        for poly in collar:
            faces.append(list(range(len(verts), len(verts) + len(poly))))
            verts.extend(rot @ p + origin for p in poly)
        cuts.append(len(base_tree.overlap(BVHTree.FromPolygons(verts, faces, epsilon=0.0))))
    # nothing else on the head may come down to the base while it turns
    sweep = min((v.co.z + origin.z for v in head_ob.data.vertices if math.hypot(v.co.x, v.co.y) > collar_r + 1e-4), default=9.0)
    good = min(cuts) > 0 and depth >= 0.02 and collar_r < inner and abs(origin.x) + abs(origin.y) < 1e-6 \
        and abs(origin.z - top) < 1e-6 and sweep > top
    line = ('JOINT head origin (%.3f, %.3f, %.3f), bearing ring top z %.3f | collar cuts the ring in %d..%d face pairs over 72 rotation '
            'steps, collar is %.3f deep inside the ring, collar radius %.3f < ring inner radius %.3f; lowest other head vertex z %.3f '
            '(%.3f above the ring)  %s' % (*origin, top, min(cuts), max(cuts), depth, collar_r, inner, sweep, sweep - top,
                                           'OK' if good else 'FAIL'))
    return line, good


def glb_nodes(path):
    with open(path, 'rb') as f:
        f.read(12)
        n, _ = struct.unpack('<I4s', f.read(8))
        doc = json.loads(f.read(n))
    return ['%s translation %s' % (nd.get('name'), nd.get('translation', [0, 0, 0])) for nd in doc['nodes']]


def export(path, obs):
    for o in bpy.data.objects:
        o.select_set(o in obs)
    bpy.context.view_layer.objects.active = obs[0]
    # objects stay separate and keep their own origins; export_apply only applies modifiers
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_copyright='Beyound-U · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0', export_apply=True,
                              export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_yup=True)


def shots(coll, renders, name, tz, dist):
    os.makedirs(renders, exist_ok=True)
    kit.studio_floor(coll)
    kit.stage(coll, mist=(60, 400))
    cam = kit.camera(coll, (0, -5, 1), (0, 0, tz), lens=50)
    for tag, az, el in (('', 32, 16), ('_back', 205, 20)):
        a, e = math.radians(az), math.radians(el)
        cam.location = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist + Vector((0, 0, tz))
        kit.look_at(cam, (0, 0, tz))
        kit.render(os.path.join(renders, name + tag + '.png'), res=(800, 800), samples=32)


def main():
    args = sys.argv[sys.argv.index('--') + 1:]
    out = args[0]
    renders = None if args[1:2] == ['norender'] else (args[1] if args[1:] else os.path.join(HERE, '..', 'renders', 'buildings'))
    os.makedirs(out, exist_ok=True)
    lines, ok = [], True

    # ---- turret
    coll = kit.clean_scene()
    b = kit.Builder('base', seed=91)
    turret_base(b)
    base_ob = b.finish(coll, ao=0.75, fade=0.22, ao_dist=0.35)
    hb = kit.Builder('head', seed=92)
    collar = turret_head(hb)
    head_ob = hb.finish(coll, ao=0.6, fade=0.0, ao_dist=0.25, ground=False)      # no ground fade: the head turns
    head_ob.location = (0, 0, BEARING)
    l1, t1, f1, lo1, hi1 = describe(base_ob)
    l2, t2, f2, lo2, hi2 = describe(head_ob)
    jl, jok = joint_check(base_ob, head_ob, collar)
    mats = {m.name for o in (base_ob, head_ob) for m in o.data.materials}
    lo = [min(a, c) for a, c in zip(lo1, lo2)]
    hi = [max(a, c) for a, c in zip(hi1, hi2)]
    ok &= f1 == 0 and f2 == 0 and jok and t1 + t2 <= TURRET_TRIS and len(mats) <= 4
    path = os.path.join(out, 'turret.glb')
    export(path, [base_ob, head_ob])
    lines += [l1, l2, jl,
              'TURRET %d tris together (budget %d%s)  materials %d  size %.2f wide (X) x %.2f long (Y) x %.2f tall (Z)  '
              'min (%.2f, %.2f, %.2f) max (%.2f, %.2f, %.2f)' % (t1 + t2, TURRET_TRIS, '' if t1 + t2 <= TURRET_TRIS else ' OVER', len(mats),
                                                                 hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2], *lo, *hi),
              'MUZZLE relative to the head origin (%.3f, %.3f, %.3f) Blender (shots travel along -Y); emitter tips at x = +-%.3f'
              % (*MUZZLE, BARREL_X),
              'GLB %s %.1f KB  nodes: %s' % (path, os.path.getsize(path) / 1024, '; '.join(glb_nodes(path)))]
    if renders:
        shots(coll, renders, 'turret', 0.95, 4.3)

    # ---- shield generator
    coll = kit.clean_scene()
    b = kit.Builder('shieldgen', seed=93)
    shieldgen(b)
    ob = b.finish(coll, ao=0.75, fade=0.22, ao_dist=0.45)
    l3, t3, f3, lo3, hi3 = describe(ob, SHIELD_TRIS)
    ok &= f3 == 0 and t3 <= SHIELD_TRIS and len(ob.data.materials) <= 4
    path = os.path.join(out, 'shieldgen.glb')
    export(path, [ob])
    lines += [l3, 'ORB centre (%.3f, %.3f, %.3f), radius %.2f (%.2f tall)' % (*ORB, ORB_R, ORB_R * 2.24),
              'GLB %s %.1f KB  nodes: %s' % (path, os.path.getsize(path) / 1024, '; '.join(glb_nodes(path)))]
    if renders:
        shots(coll, renders, 'shieldgen', 1.12, 5.3)

    for r in lines:
        print(r)
    print('ALL CHECKS OK' if ok else 'CHECKS FAILED')


if __name__ == '__main__':
    main()
