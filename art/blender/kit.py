# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Modeling kit for the exoplanet game. Implements MODELING_GUIDE.md.

Builder   one mesh per model: chamfered boxes, ring lofts, hulls, insets.
          Colours go into vertex colours; shade() adds facet variation,
          the ground fade and baked contact shade.
Rig       armature, pose from armature-space rotations, 2-bone leg solver,
          foot-slide measurement.
stage     sky, lights, haze and bloom for review renders.
"""
import colorsys
import contextlib
import math
import random

import bmesh
import bpy
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

I4 = Matrix.Identity(4)


def _s2l(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def lin(h):
    """'#RRGGBB' -> linear RGB Vector."""
    h = h.lstrip('#')
    return Vector([_s2l(int(h[i:i + 2], 16) / 255) for i in (0, 2, 4)])


COLORS = {
    # equipment
    'cream': '#EBDCC6', 'cream_dk': '#CDB79E', 'warm_grey': '#9A8E8C', 'grey_dk': '#5E5560',
    'plum': '#2E2230', 'orange': '#EE7F2A', 'orange_dk': '#C25E22', 'visor': '#1A2740',
    'visor_hi': '#3E6E8E', 'tan': '#C9A27C',
    'cyan': '#3BF3FA', 'magenta': '#E23ACB', 'amber': '#FFB53A',
    # terrain
    'ground': '#F07A30', 'ground_lt': '#F59448', 'ground_dk': '#D9642A', 'dust': '#E8935A',
    'rock': '#8C4A4C', 'rock_top': '#B86B52', 'rock_dk': '#603B4A',
    'grass': '#C8402A', 'grass_tip': '#F0703A', 'grass_dk': '#8E2A2C',
    'leaf': '#3558B0', 'leaf_tip': '#4ED1F7',
    'crystal': '#8E1E9C', 'crystal_lt': '#E23ACB', 'crystal_dk': '#5A1470',
    'mtn': '#C47A52', 'mtn_dk': '#8A5560',
    # creature
    'hide': '#CC9474', 'hide_lt': '#DDB08A', 'hide_dk': '#8E4E56', 'belly': '#EBCDA4',
    'plate': '#553052', 'plate_lt': '#7E4468', 'horn': '#EAD6AE', 'hoof': '#3A2634',
    'mouth': '#3A1E2E',
    'bulb': '#F5C84A', 'bulb_dk': '#D98A2E', 'aqua': '#238C88', 'aqua_lt': '#5FD0B8', 'aqua_dk': '#1A5A6A',
    'night': '#1E2238', 'night_lt': '#343A5C', 'blood': '#B3202E', 'blood_dk': '#7A1A2C',
}
SHADOW_MUL = Vector((0.40, 0.24, 0.42))     # what full shade multiplies a colour by: dark and purple

MATERIALS = {  # name: (roughness, emission hex, strength)
    'matte': (0.8, None, 0), 'gloss': (0.2, None, 0),
    'glow_cyan': (0.4, '#3BF3FA', 4.0), 'glow_magenta': (0.3, '#C81FB4', 0.55), 'glow_leaf': (0.5, '#2BD0F0', 1.6),
    'glow_amber': (0.4, '#FFB53A', 5.0),
    'glow_red': (0.4, '#FF3A4A', 3.0),
    # the Earth Engine's four shards, lit one by one in the game: large surfaces, so a low strength keeps their colour
    'glow_heat': (0.6, '#FF8A3A', 0.8), 'glow_water': (0.6, '#7FD8FF', 0.6),
    'glow_life': (0.6, '#5AD17B', 0.7), 'glow_energy': (0.6, '#FFD166', 0.6),
}
_mats = {}


def col(c):
    if isinstance(c, str):
        return lin(COLORS[c]) if not c.startswith('#') else lin(c)
    return Vector(c)


def material(name):
    if name in _mats:
        return _mats[name]
    rough, emit, strength = MATERIALS[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes['Principled BSDF']
    vc = nt.nodes.new('ShaderNodeVertexColor')
    vc.layer_name = 'Col'
    nt.links.new(vc.outputs['Color'], bsdf.inputs['Base Color'])
    bsdf.inputs['Roughness'].default_value = rough
    if 'Specular IOR Level' in bsdf.inputs:
        bsdf.inputs['Specular IOR Level'].default_value = 0.25 if name == 'matte' else 0.5
    if emit:
        bsdf.inputs['Emission Color'].default_value = (*lin(emit), 1)
        bsdf.inputs['Emission Strength'].default_value = strength
    _mats[name] = m
    return m


def Rx(a): return Matrix.Rotation(a, 4, 'X')
def Ry(a): return Matrix.Rotation(a, 4, 'Y')
def Rz(a): return Matrix.Rotation(a, 4, 'Z')
def T(x, y=None, z=None): return Matrix.Translation(x if y is None else (x, y, z))
def S(x, y=None, z=None): return Matrix.Diagonal((x, x if y is None else y, x if z is None else z, 1))


class Part:
    def __init__(self, verts, faces):
        self.verts, self.faces = verts, faces

    def where(self, fn):
        return [f for f in self.faces if f.is_valid and fn(f)]


class Builder:
    def __init__(self, name, seed=1):
        self.name = name
        self.bm = bmesh.new()
        self.col = self.bm.loops.layers.float_color.new('Col')
        self.dl = self.bm.verts.layers.deform.verify()
        self.noshade = self.bm.faces.layers.int.new('noshade')
        self.mats, self.bones = [], []
        self.stack = [I4]
        self.bone = None
        self.rng = random.Random(seed)

    # ---- state
    @contextlib.contextmanager
    def at(self, m=I4, bone=None):
        """Everything built inside is placed by matrix m and follows bone."""
        self.stack.append(self.stack[-1] @ m)
        prev = self.bone
        if bone is not None:
            self.bone = bone
        try:
            yield
        finally:
            self.stack.pop()
            self.bone = prev

    def _mi(self, name):
        if name not in self.mats:
            self.mats.append(name)
        return self.mats.index(name)

    def _bi(self, name):
        if name not in self.bones:
            self.bones.append(name)
        return self.bones.index(name)

    def paint(self, faces, color, mat=None):
        c = (*col(color), 1.0)
        for f in faces:
            for lp in f.loops:
                lp[self.col] = c
            if mat:
                f.material_index = self._mi(mat)
                f[self.noshade] = 0 if mat in ('matte', 'gloss') else 1

    def _done(self, tb, color, mat='matte', m=None, bone=None, local=None, facecolors=None):
        """Copy a finished temporary mesh into the model (placed, coloured, bound to a bone)."""
        bm = self.bm
        bmesh.ops.recalc_face_normals(tb, faces=tb.faces[:])
        M = self.stack[-1] @ (m or I4)
        if local is not None:
            M = M @ local
        flip = M.determinant() < 0
        bone = bone or self.bone
        bi = self._bi(bone) if bone else None
        vmap = {}
        for v in tb.verts:
            nv = bm.verts.new(M @ v.co)
            if bi is not None:
                nv[self.dl][bi] = 1.0
            vmap[v] = nv
        faces = []
        for f in tb.faces:
            vs = [vmap[v] for v in f.verts]
            nf = bm.faces.new(list(reversed(vs)) if flip else vs)
            nf.normal_update()
            c = facecolors.get(f) if facecolors else None
            self.paint([nf], c if c is not None else (color(nf) if callable(color) else color), mat)
            faces.append(nf)
        tb.free()
        return Part(list(vmap.values()), faces)

    # ---- primitives
    def box(self, center, size, color, rot=None, bevel=0.0, taper=1.0, slant=(0, 0), **kw):
        """Chamfered box. taper scales the top face; slant shifts the top in x, y."""
        tb = bmesh.new()
        res = bmesh.ops.create_cube(tb, size=1.0)
        tx, ty = taper if isinstance(taper, tuple) else (taper, taper)
        for v in res['verts']:
            top = v.co.z > 0
            v.co.x *= size[0] * (tx if top else 1)
            v.co.y *= size[1] * (ty if top else 1)
            v.co.z *= size[2]
            if top:
                v.co.x += slant[0]
                v.co.y += slant[1]
        if bevel > 0 and min(size) >= 0.05:      # tiny parts stay sharp: the chamfer would not be seen
            bmesh.ops.bevel(tb, geom=tb.edges[:], offset=bevel, offset_type='OFFSET', segments=1,
                            profile=0.5, affect='EDGES')
        local = T(center) @ (rot if rot is not None else I4)
        return self._done(tb, color, local=local, **kw)

    def loft(self, rings, color, sides=8, phase=None, caps=(True, True), band=None, **kw):
        """Skin a list of rings (x, y, z, rx, ry). A ring with radius 0 is a point.
        band(i, k) may return a colour for ring-band i, side k."""
        tb = bmesh.new()
        phase = math.pi / sides if phase is None else phase
        vr = []
        for (x, y, z, rx, ry) in rings:
            rx, ry = max(rx, 1e-5), max(ry, 1e-5)
            vr.append([tb.verts.new((x + rx * math.cos(phase + 2 * math.pi * k / sides),
                                     y + ry * math.sin(phase + 2 * math.pi * k / sides), z))
                       for k in range(sides)])
        fc = {}
        for i in range(len(vr) - 1):
            for k in range(sides):
                j = (k + 1) % sides
                f = tb.faces.new((vr[i][k], vr[i][j], vr[i + 1][j], vr[i + 1][k]))
                if band:
                    fc[f] = (i, k)
        if caps[0]:
            tb.faces.new(list(reversed(vr[0])))
        if caps[1]:
            tb.faces.new(vr[-1])
        bmesh.ops.remove_doubles(tb, verts=tb.verts[:], dist=1e-4)
        fc = {f: band(*ik) for f, ik in fc.items() if f.is_valid}
        return self._done(tb, color, facecolors=fc, **kw)

    def ball(self, center, r, color, sides=8, rings=4, squash=(1, 1, 1), **kw):
        """Faceted ball from stacked rings, so the facets line up."""
        rs = [(0, 0, -r * squash[2], 0, 0)]
        for i in range(1, rings):
            a = -math.pi / 2 + math.pi * i / rings
            rs.append((0, 0, r * math.sin(a) * squash[2], r * math.cos(a) * squash[0], r * math.cos(a) * squash[1]))
        rs.append((0, 0, r * squash[2], 0, 0))
        m = kw.pop('m', None) or I4
        return self.loft(rs, color, sides=sides, caps=(False, False), m=T(center) @ m, **kw)

    def hull(self, points, color, **kw):
        tb = bmesh.new()
        vs = [tb.verts.new(p) for p in points]
        res = bmesh.ops.convex_hull(tb, input=vs)
        junk = list({g for g in res['geom_interior'] + res['geom_unused']
                     if isinstance(g, bmesh.types.BMVert) and g.is_valid})
        if junk:
            bmesh.ops.delete(tb, geom=junk, context='VERTS')
        return self._done(tb, color, **kw)

    def faces(self, polys, color, **kw):
        """Raw polygons: a list of point lists."""
        tb = bmesh.new()
        for poly in polys:
            tb.faces.new([tb.verts.new(p) for p in poly])
        return self._done(tb, color, **kw)

    def weight(self, part, fn):
        """Smooth skinning: fn(position) -> {bone: weight} for each vertex of a part."""
        for v in part.verts:
            v[self.dl].clear()
            for bone, wgt in fn(v.co).items():
                if wgt > 1e-4:
                    v[self.dl][self._bi(bone)] = wgt

    def inset(self, faces, thickness, depth, inner=None, rim=None, inner_mat=None):
        """Recessed (depth < 0) or raised panel on the given faces."""
        faces = [f for f in faces if f.is_valid]
        res = bmesh.ops.inset_region(self.bm, faces=faces, thickness=thickness, depth=depth,
                                     use_even_offset=True, use_boundary=True)
        rimf = res['faces']
        if rim is not None:
            self.paint(rimf, rim, 'matte')
        if inner is not None:
            self.paint(faces, inner, inner_mat)
        return rimf

    # ---- generators
    def rock(self, center, size, npts=22, flat=0.3, side='rock', top='rock_top', under='rock_dk', **kw):
        rng = self.rng
        sx, sy, sz = size
        pts = []
        for _ in range(npts):
            u, th = rng.uniform(-1, 1), rng.uniform(0, 2 * math.pi)
            r = math.sqrt(1 - u * u)
            p = Vector((r * math.cos(th) * sx, r * math.sin(th) * sy, u * sz)) * rng.uniform(0.8, 1.0)
            p.z = max(p.z, -sz * flat)
            pts.append(Vector(center) + p)

        def colour(f):
            f.normal_update()
            return top if f.normal.z > 0.55 else (under if f.normal.z < -0.2 else side)
        return self.hull(pts, colour, **kw)

    def crystal(self, base, direction, radius, height, sides=6, **kw):
        rng = self.rng
        d = Vector(direction).normalized()
        rot = d.to_track_quat('Z', 'Y').to_matrix().to_4x4() @ Rz(rng.uniform(0, 6.28))
        r1 = radius * rng.uniform(0.95, 1.15)
        z1 = height * rng.uniform(0.6, 0.72)
        ox, oy = rng.uniform(-0.25, 0.25) * radius, rng.uniform(-0.25, 0.25) * radius
        rings = [(0, 0, -0.25 * height, radius * 0.8, radius * 0.8), (0, 0, z1, r1, r1), (ox, oy, height, 0, 0)]

        def band(i, k):
            return ('crystal_dk', 'crystal', 'crystal_lt')[(k + i) % 3] if i == 0 else \
                   ('crystal_lt', 'crystal', 'crystal_lt')[k % 3]
        return self.loft(rings, 'crystal', sides=sides, band=band, mat='glow_magenta', m=T(base) @ rot, **kw)

    def leaf(self, root, yaw, length, width, lean=0.5, curl=0.5, base='grass_dk', tip='grass_tip', tip_mat=None, **kw):
        """A wide bent blade: 3 segments, folded along its midrib."""
        m = T(root) @ Rz(yaw)
        pts = []
        for i, t in enumerate((0, 0.4, 0.75, 1.0)):
            ang = lean + curl * t
            y = -length * (math.sin(ang) * t)
            z = length * (math.cos(lean + curl * t * 0.5) * t)
            w = width * (0.55, 1.0, 0.7, 0.0)[i]
            pts.append((w, y, z))
        polys = []
        for i in range(3):
            w0, y0, z0 = pts[i]
            w1, y1, z1 = pts[i + 1]
            mid0, mid1 = (0, y0 + 0.25 * w0, z0 - 0.02), (0, y1 + 0.25 * w1, z1 - 0.02)
            for s in (-1, 1):
                if w1 > 0:
                    polys.append([(s * w0, y0, z0), mid0, mid1, (s * w1, y1, z1)])
                else:
                    polys.append([(s * w0, y0, z0), mid0, mid1])
        part = self.faces(polys, base, m=m, **kw)
        cb, ct = col(base), col(tip)
        zs = [v.co.z for v in part.verts]
        z0, z1 = min(zs), max(zs)
        for f in part.faces:
            for lp in f.loops:
                t = (lp.vert.co.z - z0) / max(z1 - z0, 1e-6)
                lp[self.col] = (*cb.lerp(ct, t ** 1.3), 1.0)
        if tip_mat:
            self.paint(part.faces[-2:], tip, tip_mat)
        return part

    def tuft(self, pos, n=6, length=0.45, width=0.07, **kw):
        rng = self.rng
        a0 = rng.uniform(0, 6.28)
        for i in range(n):
            self.leaf(pos, a0 + 6.28 * i / n + rng.uniform(-0.3, 0.3), length * rng.uniform(0.6, 1.1), width * rng.uniform(0.8, 1.2),
                      lean=rng.uniform(0.15, 0.55), curl=rng.uniform(0.3, 0.9), **kw)

    def glow_plant(self, pos, scale=1.0):
        rng = self.rng
        a0 = rng.uniform(0, 6.28)
        for i in range(7):
            inner = i >= 4
            self.leaf(pos, a0 + 6.28 * i / (3 if inner else 4) + (0.5 if inner else 0),
                      scale * (0.75 if inner else 0.6) * rng.uniform(0.85, 1.1), scale * (0.10 if inner else 0.13),
                      lean=0.12 if inner else 0.75, curl=0.25 if inner else 0.9, base='leaf', tip='leaf_tip',
                      tip_mat='glow_leaf' if inner else None)

    # ---- finishing
    def shade(self, jitter=0.05, hue=0.012, fade=0.30, fade_h=None, ao=0.75, ao_dist=None, ground=True, rays=18):
        """Facet variation, ground fade and baked contact shade (guide section 3)."""
        bm, rng = self.bm, self.rng
        bm.normal_update()
        zs = [v.co.z for v in bm.verts]
        zmin, zmax = min(zs), max(zs)
        size = max((max(v.co[i] for v in bm.verts) - min(v.co[i] for v in bm.verts)) for i in range(3))
        fade_h = fade_h or (zmax - zmin) * 0.55
        ao_dist = ao_dist or size * 0.22
        bvh = BVHTree.FromBMesh(bm)
        dirs = []
        for i in range(rays):                     # cosine-weighted hemisphere, fixed pattern
            u, v = (i + 0.5) / rays, (i * 0.618034) % 1.0
            r, th = math.sqrt(u), 2 * math.pi * v
            dirs.append(Vector((r * math.cos(th), r * math.sin(th), math.sqrt(1 - u))))
        for f in bm.faces:
            if f[self.noshade]:
                continue
            n = f.normal
            rot = n.to_track_quat('Z', 'Y').to_matrix()
            wd = [rot @ d for d in dirs]
            cen = f.calc_center_median()
            jv, jh = 1 + rng.uniform(-jitter, jitter), rng.uniform(-hue, hue)
            for lp in f.loops:
                o = lp.vert.co.lerp(cen, 0.12) + n * (size * 0.004)
                occ = 0.0
                for d in wd:
                    hit = bvh.ray_cast(o, d, ao_dist)
                    dist = hit[3] if hit[0] is not None else None
                    if ground and d.z < -1e-3:
                        dg = (o.z - zmin) / -d.z
                        if dg < ao_dist and (dist is None or dg < dist):
                            dist = dg
                    if dist is not None:
                        occ += 1 - dist / ao_dist
                occ = min(1.0, occ / rays * 1.6)
                t = min(1.0, max(0.0, (lp.vert.co.z - zmin) / fade_h))
                dark = 1 - (1 - ao * occ) * (1 - fade * (1 - t) ** 2)
                c = Vector(lp[self.col][:3])
                h, s, v = colorsys.rgb_to_hsv(*c)
                c = Vector(colorsys.hsv_to_rgb((h + jh) % 1.0, s, min(1.0, v * jv)))
                sh = Vector((c.x * SHADOW_MUL.x, c.y * SHADOW_MUL.y, c.z * SHADOW_MUL.z))
                lp[self.col] = (*c.lerp(sh, dark), 1.0)

    def finish(self, collection, shade=True, **shade_kw):
        bm = self.bm
        if shade:
            self.shade(**shade_kw)
        if self.bones:                         # verts made by bevel/inset inherit a neighbour's bone
            for _ in range(3):
                for v in bm.verts:
                    if not v[self.dl]:
                        for e in v.link_edges:
                            o = e.other_vert(v)
                            if o[self.dl]:
                                for k, wgt in o[self.dl].items():
                                    v[self.dl][k] = wgt
                                break
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me)
        bm.free()
        for n in self.mats:
            me.materials.append(material(n))
        ca = me.color_attributes['Col']
        me.color_attributes.active_color = ca
        me.color_attributes.render_color_index = me.color_attributes.find('Col')
        ob = bpy.data.objects.new(self.name, me)
        collection.objects.link(ob)
        for n in self.bones:
            ob.vertex_groups.new(name=n)
        return ob


def tri_count(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


# =============================================================== rigging

def make_armature(name, bones, collection):
    """bones: (name, head, tail, parent). Returns the armature object."""
    data = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, data)
    collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode='EDIT')
    for bname, head, tail, parent in bones:
        eb = data.edit_bones.new(bname)
        eb.head, eb.tail = head, tail
        if parent:
            eb.parent = data.edit_bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    for pb in ob.pose.bones:
        pb.rotation_mode = 'QUATERNION'
    return ob


def skin(mesh_ob, arm_ob):
    mesh_ob.parent = arm_ob
    mod = mesh_ob.modifiers.new('Armature', 'ARMATURE')
    mod.object = arm_ob


class Rig:
    """Poses are given per bone as (D, loc): a rotation and an offset in armature
    axes, carried by the parent. D = identity is the rest pose."""

    def __init__(self, arm_ob):
        self.ob = arm_ob
        bones = arm_ob.data.bones
        self.rest = {b.name: b.matrix_local.copy() for b in bones}
        self.parent = {b.name: (b.parent.name if b.parent else None) for b in bones}
        self.order = []
        todo = [b for b in bones if not b.parent]
        while todo:
            b = todo.pop(0)
            self.order.append(b.name)
            todo.extend(b.children)
        self._lastq = {}

    def basis(self, name, D=None, loc=None):
        R = self.rest[name].to_3x3()
        Ri = R.inverted()
        B = (Ri @ (D.to_3x3() if D is not None else Matrix.Identity(3)) @ R).to_4x4()
        if loc is not None:
            B.translation = Ri @ Vector(loc)
        return B

    def fk(self, pose):
        """Armature-space matrix of every bone for a pose."""
        world = {}
        for n in self.order:
            D, loc = pose.get(n, (None, None))
            B = self.basis(n, D, loc)
            p = self.parent[n]
            world[n] = (world[p] @ self.rest[p].inverted() @ self.rest[n] @ B) if p else self.rest[n] @ B
        return world

    def delta(self, world, name):
        """How far a bone has rotated from rest, in armature axes."""
        return (world[name].to_3x3() @ self.rest[name].to_3x3().inverted()).to_4x4()

    def key(self, pose, frame):
        for n in self.order:
            D, loc = pose.get(n, (None, None))
            B = self.basis(n, D, loc)
            pb = self.ob.pose.bones[n]
            q = B.to_quaternion()
            last = self._lastq.get(n)
            if last is not None and last.dot(q) < 0:
                q.negate()
            self._lastq[n] = q.copy()
            pb.rotation_quaternion = q
            pb.location = B.translation
            pb.keyframe_insert('rotation_quaternion', frame=frame)
            if loc is not None or not self.parent[n]:
                pb.keyframe_insert('location', frame=frame)


def ik2(hip, ankle, l1, l2, bend=1):
    """2-bone leg in the (forward, up) plane. Angles are from straight down,
    forward positive. Returns (thigh angle, shin angle, reached)."""
    df, dz = ankle[0] - hip[0], ankle[1] - hip[1]
    d0 = math.hypot(df, dz)
    d = min(max(d0, abs(l1 - l2) + 1e-4), l1 + l2 - 1e-4)
    phi = math.atan2(df, -dz)
    a = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    t1 = phi + bend * a
    kf, kz = hip[0] + l1 * math.sin(t1), hip[1] - l1 * math.cos(t1)
    af, az = hip[0] + df / d0 * d, hip[1] + dz / d0 * d
    t2 = math.atan2(af - kf, -(az - kz))
    return t1, t2, d0 <= l1 + l2


def leg_pose(rig, pose, world, parent, names, ankle, pitch, l1, l2, bend=1):
    """Solve one leg so its ankle reaches `ankle` (armature space) with the foot
    pitched by `pitch`, and write thigh/shin/foot into the pose."""
    thigh, shin, foot = names
    hip = world[thigh].translation
    dx, dz = ankle.x - hip.x, ankle.z - hip.z
    t1, t2, ok = ik2((-hip.y, 0.0), (-ankle.y, -math.hypot(dx, dz)), l1, l2, bend)
    roll = Ry(-math.atan2(dx, -dz))
    Wt, Ws, Wf = roll @ swing(t1), roll @ swing(t2), swing(pitch)
    pose[thigh] = (rig.delta(world, parent).inverted() @ Wt, None)
    pose[shin] = (Wt.inverted() @ Ws, None)
    pose[foot] = (Ws.inverted() @ Wf, None)
    return ok


def swing(a):
    """Rotation that swings a hanging bone forward (-Y) by angle a."""
    return Rx(-a)


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


# =============================================================== review stage

def clean_scene():
    for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.lights, bpy.data.cameras,
                 bpy.data.armatures, bpy.data.actions, bpy.data.collections, bpy.data.worlds):
        for item in list(coll):
            coll.remove(item)
    _mats.clear()
    c = bpy.data.collections.new('Models')
    bpy.context.scene.collection.children.link(c)
    return c


def look_at(ob, target):
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat('-Z', 'Y').to_euler()


def stage(collection, sun_az=125, sun_el=30, mist=(14, 240), sky_strength=1.0, moons=True,
          ambient='#B99AD0', ambient_strength=0.55, moon_list=((-12, 15, 4.6, '#D9C79A'), (2, 12.5, 1.5, '#B9C2B0'))):
    """Planet lighting: warm low sun, teal sky light, cool rim, haze and bloom."""
    scene = bpy.context.scene
    world = bpy.data.worlds.new('Sky')
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    bg = nt.nodes.new('ShaderNodeBackground')
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    sky = ramp.outputs['Color']
    if moons:
        for m_az, m_el, m_size, m_hex in moon_list:
            d = Vector((math.sin(math.radians(m_az)) * math.cos(math.radians(m_el)),
                        math.cos(math.radians(m_az)) * math.cos(math.radians(m_el)), math.sin(math.radians(m_el))))
            norm = nt.nodes.new('ShaderNodeVectorMath'); norm.operation = 'NORMALIZE'
            nt.links.new(tc.outputs['Generated'], norm.inputs[0])
            dot = nt.nodes.new('ShaderNodeVectorMath'); dot.operation = 'DOT_PRODUCT'
            dot.inputs[1].default_value = d
            nt.links.new(norm.outputs[0], dot.inputs[0])
            edge = nt.nodes.new('ShaderNodeMapRange')
            c = math.cos(math.radians(m_size))
            edge.inputs['From Min'].default_value = c
            edge.inputs['From Max'].default_value = c + (1 - c) * 0.04
            nt.links.new(dot.outputs['Value'], edge.inputs['Value'])
            # crescent shade: a second, offset disc darkens one side
            d2 = (d + Vector((-0.035, 0, -0.03)) * (m_size / 4.6)).normalized()
            dot2 = nt.nodes.new('ShaderNodeVectorMath'); dot2.operation = 'DOT_PRODUCT'
            dot2.inputs[1].default_value = d2
            nt.links.new(norm.outputs[0], dot2.inputs[0])
            e2 = nt.nodes.new('ShaderNodeMapRange')
            e2.inputs['From Min'].default_value = c
            e2.inputs['From Max'].default_value = c + (1 - c) * 0.5
            e2.inputs['To Min'].default_value = 1.0
            e2.inputs['To Max'].default_value = 0.62
            nt.links.new(dot2.outputs['Value'], e2.inputs['Value'])
            tint = nt.nodes.new('ShaderNodeMix'); tint.data_type = 'RGBA'; tint.blend_type = 'MULTIPLY'
            tint.inputs['Factor'].default_value = 1.0
            tint.inputs[6].default_value = (*lin(m_hex), 1)
            nt.links.new(e2.outputs['Result'], tint.inputs[7])
            # moons are hazy: only partly cover the sky
            fac = nt.nodes.new('ShaderNodeMath'); fac.operation = 'MULTIPLY'
            fac.inputs[1].default_value = 0.8
            nt.links.new(edge.outputs['Result'], fac.inputs[0])
            mixm = nt.nodes.new('ShaderNodeMix'); mixm.data_type = 'RGBA'
            nt.links.new(fac.outputs[0], mixm.inputs['Factor'])
            nt.links.new(sky, mixm.inputs[6])
            nt.links.new(tint.outputs[2], mixm.inputs[7])
            sky = mixm.outputs[2]
    # the camera sees the teal sky; surfaces are lit by a lavender ambient, which is
    # what turns shadows maroon on orange ground (a hemisphere light in the game)
    lp = nt.nodes.new('ShaderNodeLightPath')
    amb = nt.nodes.new('ShaderNodeMix'); amb.data_type = 'RGBA'
    nt.links.new(lp.outputs['Is Camera Ray'], amb.inputs['Factor'])
    amb.inputs[6].default_value = (*(lin(ambient) * ambient_strength), 1)
    nt.links.new(sky, amb.inputs[7])
    nt.links.new(amb.outputs[2], bg.inputs['Color'])
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])
    cr = ramp.color_ramp
    stops = [(0.0, '#F0B27C'), (0.04, '#9FD9BC'), (0.22, '#5FB39C'), (0.7, '#2F7F7C')]
    cr.elements[0].position, cr.elements[0].color = stops[0][0], (*lin(stops[0][1]), 1)
    cr.elements[1].position, cr.elements[1].color = stops[-1][0], (*lin(stops[-1][1]), 1)
    for pos, hx in stops[1:-1]:
        cr.elements.new(pos).color = (*lin(hx), 1)
    bg.inputs['Strength'].default_value = sky_strength
    world.mist_settings.start, world.mist_settings.depth = mist
    world.mist_settings.falloff = 'QUADRATIC'

    def sun_light(name, energy, color, az, el, angle=3.0):
        data = bpy.data.lights.new(name, 'SUN')
        data.energy, data.color, data.angle = energy, color, math.radians(angle)
        ob = bpy.data.objects.new(name, data)
        collection.objects.link(ob)
        a, e = math.radians(az), math.radians(el)
        to = Vector((math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)))
        ob.rotation_euler = (-to).to_track_quat('-Z', 'Y').to_euler()
        return ob
    sun_light('Sun', 4.6, (1.0, 0.74, 0.50), sun_az, sun_el)
    rim = sun_light('Rim', 1.1, (0.45, 0.85, 0.95), sun_az - 150, 28, angle=20)
    rim.data.use_shadow = False
    bounce = sun_light('Bounce', 0.8, (1.0, 0.45, 0.25), sun_az + 60, -60, angle=60)   # light off the orange ground
    bounce.data.use_shadow = False

    engines = bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items.keys()
    scene.render.engine = 'BLENDER_EEVEE_NEXT' if 'BLENDER_EEVEE_NEXT' in engines else 'BLENDER_EEVEE'
    for attr, val in (('use_shadows', True), ('use_raytracing', True)):
        try:
            setattr(scene.eevee, attr, val)
        except Exception as e:  # noqa: BLE001
            print('eevee setting skipped:', attr, e)
    scene.render.film_transparent = True
    scene.view_settings.view_transform = 'Khronos PBR Neutral'
    vl = scene.view_layers[0]
    vl.use_pass_mist = True
    vl.use_pass_environment = True
    scene.use_nodes = True
    ct = scene.node_tree
    ct.nodes.clear()
    rl = ct.nodes.new('CompositorNodeRLayers')
    mul1 = ct.nodes.new('CompositorNodeMath'); mul1.operation = 'MULTIPLY'
    mul1.inputs[1].default_value = 0.9
    ct.links.new(rl.outputs['Mist'], mul1.inputs[0])
    fog_pm = ct.nodes.new('CompositorNodeMixRGB'); fog_pm.blend_type = 'MULTIPLY'
    fog_pm.inputs[0].default_value = 1.0
    fog_pm.inputs[1].default_value = (*lin('#7CCBAC'), 1)
    ct.links.new(rl.outputs['Alpha'], fog_pm.inputs[2])
    mix = ct.nodes.new('CompositorNodeMixRGB')
    ct.links.new(mul1.outputs[0], mix.inputs[0])
    ct.links.new(rl.outputs['Image'], mix.inputs[1])
    ct.links.new(fog_pm.outputs[0], mix.inputs[2])
    over = ct.nodes.new('CompositorNodeAlphaOver')
    ct.links.new(rl.outputs['Env' if 'Env' in rl.outputs else 'Environment'], over.inputs[1])
    ct.links.new(mix.outputs[0], over.inputs[2])
    glare = ct.nodes.new('CompositorNodeGlare')
    glare.glare_type = 'BLOOM'
    for name, val in (('Threshold', 1.0), ('Strength', 0.35), ('Size', 0.5)):
        glare.inputs[name].default_value = val
    comp = ct.nodes.new('CompositorNodeComposite')
    ct.links.new(over.outputs[0], glare.inputs[0])
    ct.links.new(glare.outputs[0], comp.inputs[0])


def camera(collection, loc, target, lens=50):
    data = bpy.data.cameras.new('Cam')
    data.lens = lens
    ob = bpy.data.objects.new('Cam', data)
    collection.objects.link(ob)
    ob.location = loc
    look_at(ob, target)
    bpy.context.scene.camera = ob
    return ob


def render(path, res=(1280, 720), samples=48, frame=None):
    scene = bpy.context.scene
    if frame is not None:
        scene.frame_set(frame)
    scene.render.resolution_x, scene.render.resolution_y = res
    scene.render.resolution_percentage = 100
    scene.eevee.taa_render_samples = samples
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def silhouette(obs, on=True):
    """Review aid: render the given models as flat black shapes."""
    if on:
        m = bpy.data.materials.get('_sil') or bpy.data.materials.new('_sil')
        m.use_nodes = True
        bsdf = m.node_tree.nodes['Principled BSDF']
        bsdf.inputs['Base Color'].default_value = (0, 0, 0, 1)
        bsdf.inputs['Roughness'].default_value = 1
        bsdf.inputs['Specular IOR Level'].default_value = 0
        for ob in obs:
            ob['_mats'] = [s.material.name for s in ob.material_slots]
            for sl in ob.material_slots:
                sl.material = m
    else:
        for ob in obs:
            for sl, n in zip(ob.material_slots, ob['_mats']):
                sl.material = bpy.data.materials[n]


def studio_floor(collection, radius=14, seed=3):
    """A patch of planet ground for review renders."""
    b = Builder('Floor', seed)
    rng = b.rng
    n = 26
    bm = b.bm
    grid = [[bm.verts.new(((i - n / 2) * radius * 2 / n + rng.uniform(-.25, .25),
                           (j - n / 2) * radius * 2 / n + rng.uniform(-.25, .25), 0)) for j in range(n + 1)]
            for i in range(n + 1)]
    for i in range(n):
        for j in range(n):
            q = (grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1])
            for tri in ((q[0], q[1], q[2]), (q[0], q[2], q[3])) if (i + j) % 2 else ((q[0], q[1], q[3]), (q[1], q[2], q[3])):
                f = bm.faces.new(tri)
                cen = f.calc_center_median()
                k = 0.5 + 0.5 * math.sin(cen.x * 0.35 + 1.3) * math.cos(cen.y * 0.28)
                c = col('ground_dk').lerp(col('ground_lt'), k * 0.6 + rng.uniform(0, 0.25))
                b.paint([f], c, 'matte')
    return b.finish(collection, shade=False)


def dress(collection, seed=4, area=11, clear=lambda x, y: False, rocks=12, tufts=80, glow=5, crystals=0, height=lambda x, y: 0.0):
    """Scatter rocks, red grass, glowing plants and crystals. clear(x, y) keeps spots empty."""
    b = Builder('Dressing', seed)
    rng = b.rng

    def spot(margin=0.0):
        for _ in range(200):
            x, y = rng.uniform(-area, area), rng.uniform(-area, area)
            if not clear(x, y):
                return x, y, height(x, y)
        return area, area, 0
    for _ in range(rocks):
        x, y, z = spot()
        r = rng.choice((0.18, 0.25, 0.35, 0.5, 0.8))
        b.rock((x, y, z + r * 0.25), (r * rng.uniform(1, 1.6), r * rng.uniform(0.8, 1.2), r * rng.uniform(0.6, 0.9)))
        for _ in range(rng.randint(0, 3)):                  # small stones gather around big ones
            a, d = rng.uniform(0, 6.28), r * rng.uniform(1.3, 2.0)
            q = r * rng.uniform(0.15, 0.3)
            b.rock((x + math.cos(a) * d, y + math.sin(a) * d, z + q * 0.3), (q * 1.3, q, q * 0.7), npts=12)
    for _ in range(tufts):
        x, y, z = spot()
        b.tuft((x, y, z), n=rng.randint(4, 7), length=rng.uniform(0.3, 0.75), width=rng.uniform(0.06, 0.10))
    for _ in range(glow):
        x, y, z = spot()
        b.glow_plant((x, y, z), scale=rng.uniform(0.7, 1.2))
    for _ in range(crystals):
        x, y, z = spot()
        crystal_cluster(b, (x, y, z), rng.uniform(0.7, 1.3))
    return b.finish(collection, ao=0.7, fade=0.0, ao_dist=0.6)


def crystal_cluster(b, pos, scale=1.0):
    rng = b.rng
    pos = Vector(pos)
    b.rock(pos + Vector((0, 0, 0.05 * scale)), (0.55 * scale, 0.5 * scale, 0.22 * scale), npts=14, side='rock_dk', top='rock')
    b.crystal(pos, (rng.uniform(-.1, .1), rng.uniform(-.1, .1), 1), 0.20 * scale, 1.5 * scale)
    for i in range(6):
        a = 6.28 * i / 6 + rng.uniform(-0.3, 0.3)
        d = rng.uniform(0.2, 0.42) * scale
        tilt = rng.uniform(0.35, 0.95)
        b.crystal(pos + Vector((math.cos(a) * d, math.sin(a) * d, 0)),
                  (math.cos(a) * math.sin(tilt), math.sin(a) * math.sin(tilt), math.cos(tilt)),
                  rng.uniform(0.08, 0.15) * scale, rng.uniform(0.45, 1.0) * scale)
