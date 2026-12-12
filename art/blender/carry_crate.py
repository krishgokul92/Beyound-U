# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""The small supply crate the astronaut carries in the Carry clip, and where it rides on the chest bone.
blender -b --factory-startup -P carry_crate.py -- [out_dir] [nocopy]

Built centred on its origin, +Z up, its front (latch and light) facing -Y like the astronaut, so in the GLB it
is +Y up with the front towards +Z. Size and carry place come from astronaut.CRATE, which the Carry arms are
posed around. Prints the attach transform for the game (model space, GLB axes, and relative to the chest bone)."""
import json, math, os, shutil, struct, sys
import bpy
from mathutils import Matrix, Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kit
import astronaut

GAME = os.path.normpath(os.path.join(HERE, '..', '..', 'game', 'public', 'models'))


def build(collection):
    W, D, H = astronaut.CRATE['size']
    b = kit.Builder('CarryCrate', seed=31)
    band = 0.0075
    b.box((0, 0, 0), (W, D - 2 * band, H - 2 * band), 'cream', bevel=0.03)                      # off-white shell
    for sx in (-1, 1):                                                                          # orange bands, front to back over the top
        b.box((sx * W * 0.30, 0, 0), (0.065, D, H), 'orange', bevel=0.015)
    fy = -(D / 2 - band)
    b.box((0, fy - 0.01, 0.035), (0.10, 0.04, 0.085), 'grey_dk')                               # latch
    b.box((0, fy - 0.01, -0.075), (0.07, 0.035, 0.03), 'cyan', mat='glow_cyan')               # status light
    return b.finish(collection, ao=0.5, ao_dist=0.15, fade=0.12, ground=False)


def attach_matrix_blender():
    """Where the crate sits in the astronaut's armature space with the chest bone at rest (the crate turns
    and moves with the chest from there)."""
    return Matrix.Translation(astronaut.CRATE['centre'])


# Blender (x, y, z) -> glTF (x, z, -y)
C = Matrix(((1, 0, 0, 0), (0, 0, 1, 0), (0, -1, 0, 0), (0, 0, 0, 1)))


def to_gltf(M):
    return C @ M @ C.inverted()


def chest_rest_from_glb(path):
    """The chest bone's rest matrix as the game sees it: the inverse of its inverse bind matrix."""
    with open(path, 'rb') as f:
        data = f.read()
    n = struct.unpack_from('<I', data, 12)[0]
    gl = json.loads(data[20:20 + n])
    binoff = 20 + n + 8
    skin = gl['skins'][0]
    names = [gl['nodes'][j]['name'] for j in skin['joints']]
    acc = gl['accessors'][skin['inverseBindMatrices']]
    bv = gl['bufferViews'][acc['bufferView']]
    off = binoff + bv.get('byteOffset', 0) + acc.get('byteOffset', 0) + names.index('chest') * 64
    m = struct.unpack_from('<16f', data, off)                     # column-major
    ibm = Matrix([[m[c * 4 + r] for c in range(4)] for r in range(4)])
    return ibm.inverted()


def fmt(v):
    return '(%s)' % ', '.join('%.4f' % x for x in v)


if __name__ == '__main__':
    _argv = sys.argv
    sys.argv = ['integrity', '--']
    import integrity
    sys.argv = _argv
    args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
    out = next((a for a in args if a != 'nocopy'), os.path.join(HERE, '..', 'models', 'props'))
    os.makedirs(out, exist_ok=True)

    coll = kit.clean_scene()
    ob = build(coll)
    me = ob.data
    isl = integrity.islands_of(me)
    bad, co = integrity.floating(me, isl)
    used = {i for p in me.polygons for i in p.vertices}
    lo = [min(c[i] for c in co) for i in range(3)]
    hi = [max(c[i] for c in co) for i in range(3)]
    tris = kit.tri_count(ob)
    nfloat = sum(len(c) for c in bad)
    ok = tris < 160 and nfloat == 0 and len(used) == len(me.vertices) and len(me.materials) <= 3
    print('CRATE %d tris, %d materials (%s), %d parts, floating %d, loose %d, size %.3f x %.3f x %.3f, '
          'centre (%.3f, %.3f, %.3f) %s' % (tris, len(me.materials), ', '.join(m.name for m in me.materials), len(isl),
                                            nfloat, len(me.vertices) - len(used), hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2],
                                            (hi[0] + lo[0]) / 2, (hi[1] + lo[1]) / 2, (hi[2] + lo[2]) / 2, 'ok' if ok else 'FAIL'))
    for o in bpy.data.objects:
        o.select_set(o is ob)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(out, 'carry_crate.glb')
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_copyright='Beyound-U · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0', export_apply=True,
                              export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_yup=True)
    print('GLB %s %.1f KB' % (path, os.path.getsize(path) / 1024))
    if ok and 'nocopy' not in args:
        shutil.copyfile(path, os.path.join(GAME, 'carry_crate.glb'))
        print('COPIED', os.path.join(GAME, 'carry_crate.glb'))

    # ---- the crate on the Carry clip: hands on its sides, nothing else inside it, in every frame
    arm, mesh = astronaut.build(coll)
    rig, actions = astronaut.animate(arm)
    act, n = actions['Carry']
    arm.animation_data.action = act
    want = attach_matrix_blender()
    W, D, H = astronaut.CRATE['size']
    gi = {g.index: g.name for g in mesh.vertex_groups}
    bone_of = [gi[v.groups[0].group] for v in mesh.data.vertices]
    worst_in, grip = 0.0, {}
    for fr in range(1, n + 2):
        bpy.context.scene.frame_set(fr)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = arm.evaluated_get(dg)
        delta = ev.pose.bones['chest'].matrix @ rig.rest['chest'].inverted()
        inv = (delta @ want).inverted()
        if fr == 1:
            crate_f1 = delta @ want
        evm = bpy.data.meshes.new_from_object(mesh.evaluated_get(dg))
        for v, b in zip(evm.vertices, bone_of):
            p = inv @ v.co
            inside = min(W / 2 - abs(p.x), D / 2 - abs(p.y), H / 2 - abs(p.z))
            if b.startswith('hand'):                 # the palm presses on the side: how far past the side face
                if abs(p.y) < D / 2 and abs(p.z) < H / 2:
                    side = b[-1]
                    grip[side] = max(grip.get(side, -1.0), W / 2 - abs(p.x))
            elif inside > 0 and not b.startswith('forearm'):
                worst_in = max(worst_in, inside)
            elif inside > 0:
                grip['sleeve'] = max(grip.get('sleeve', 0.0), inside)
        bpy.data.meshes.remove(evm)
    print('CARRY contact: palms past the crate sides L %.1f cm, R %.1f cm; sleeves inside the crate up to %.1f cm; '
          'body inside the crate up to %.1f cm' % (grip.get('L', -1) * 100, grip.get('R', -1) * 100,
                                                    grip.get('sleeve', 0) * 100, worst_in * 100))

    # ---- the attach transform for the game
    wg = to_gltf(want)
    q = wg.to_quaternion()
    print('ATTACH want (model space, GLB axes, chest at rest): position %s, rotation quaternion xyzw (%.4f, %.4f, %.4f, %.4f), '
          'euler XYZ deg %s' % (fmt(wg.translation), q.x, q.y, q.z, q.w, fmt(math.degrees(a) for a in wg.to_euler('XYZ'))))
    f1 = to_gltf(crate_f1)
    q1 = f1.to_quaternion()
    print('CARRY frame 1: crate centre in model space %s, rotation xyzw (%.4f, %.4f, %.4f, %.4f)'
          % (fmt(f1.translation), q1.x, q1.y, q1.z, q1.w))
    rest_blender_g = to_gltf(rig.rest['chest'])
    loc_b = to_gltf(rig.rest['chest'].inverted() @ want)
    print('chest rest (Blender bone, GLB axes): head %s' % fmt(rest_blender_g.translation))
    glb = os.path.join(HERE, '..', 'models', 'Astronaut.glb')
    if os.path.exists(glb):
        rest = chest_rest_from_glb(glb)
        local = rest.inverted() @ wg
        ql = local.to_quaternion()
        print('chest rest from %s: translation %s' % (os.path.normpath(glb), fmt(rest.translation)))
        print('ATTACH local to the chest bone (rest^-1 * want): position %s, quaternion xyzw (%.4f, %.4f, %.4f, %.4f)'
              % (fmt(local.translation), ql.x, ql.y, ql.z, ql.w))
