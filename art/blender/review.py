# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Review renders for one model.  blender -b --factory-startup -P review.py -- <model> <out_dir> [steps]
steps: any of views, sil, walk, glb (default: views sil)"""
import math, os, sys
import bpy
from mathutils import Vector
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit

argv = sys.argv[sys.argv.index('--') + 1:]
MODEL, OUT = argv[0], argv[1]
STEPS = argv[2:] or ['views', 'sil']
os.makedirs(OUT, exist_ok=True)
coll = kit.clean_scene()
scene = bpy.context.scene
scene.render.fps = 24

mod = __import__(MODEL)
arm, mesh = mod.build(coll)
rig, actions = mod.animate(arm)
print('MODEL %s: %d triangles, %d materials, %d bones' % (MODEL, kit.tri_count(mesh), len(mesh.data.materials), len(arm.data.bones)))
slide, sink = mod.check_walk(arm, rig)
print('WALK CHECK: worst foot slide %.2f cm, worst ground penetration %.2f cm, speed %.2f m/s' % (slide, sink, mod.WALK['speed']))

size = mod.REVIEW['size']; tz = mod.REVIEW['target_z']
kit.studio_floor(coll)
kit.dress(coll, clear=lambda x, y: abs(x) < size * 0.42 + 0.3 or y < -6)
size = mod.REVIEW['size']; tz = mod.REVIEW['target_z']
kit.stage(coll, mist=(60, 400))
cam = kit.camera(coll, (0, -5, 1), (0, 0, tz), lens=50)

def shot(name, az, el, dist, frame, res=(800, 800), samples=48):
    a, e = math.radians(az), math.radians(el)
    cam.location = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * dist * size + Vector((0, 0, tz))
    kit.look_at(cam, (0, 0, tz))
    kit.render(os.path.join(OUT, '%s_%s.png' % (MODEL, name)), res=res, samples=samples, frame=frame)

walk_act, walk_n = actions['Walk']
idle_act, _ = actions['Idle']
if 'views' in STEPS:
    arm.animation_data.action = idle_act
    shot('front', 28, 10, 1.75, 1)
    shot('side', 90, 5, 1.75, 1)
    shot('back', 205, 12, 1.75, 1)
if 'sil' in STEPS:
    arm.animation_data.action = idle_act
    kit.silhouette([mesh], True)
    shot('sil', 62, 4, 1.75, 1, res=(500, 500), samples=8)
    kit.silhouette([mesh], False)
if 'walk' in STEPS:
    arm.animation_data.action = walk_act
    for i in range(8):
        shot('walk%d' % i, 78, 5, 1.75, 1 + round(i * walk_n / 8), res=(420, 560), samples=24)
if 'glb' in STEPS:
    for o in bpy.data.objects:
        o.select_set(o in (arm, mesh))
    bpy.context.view_layer.objects.active = arm
    arm.animation_data.action = idle_act
    scene.frame_set(1)
    path = os.path.join(OUT, MODEL.capitalize() + '.glb')
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_copyright='Beyound-U · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0', export_apply=False,
                              export_animations=True, export_animation_mode='ACTIONS', export_vertex_color='ACTIVE',
                              export_all_vertex_colors=False, export_force_sampling=True, export_yup=True)
    print('GLB %s %.0f KB' % (path, os.path.getsize(path) / 1024))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, MODEL + '.blend'))

if 'video' in STEPS:
    cycles = 2
    arm.animation_data.action = walk_act
    for fc in walk_act.fcurves:
        fc.modifiers.new('CYCLES')
    total = walk_n * cycles
    dist = mod.WALK['speed'] * total / 24
    mover = bpy.data.objects.new('Mover', None)
    coll.objects.link(mover)
    arm.parent = mover
    for fr, y in ((1, dist / 2), (1 + total, -dist / 2)):
        mover.location = (0, y, 0)
        mover.keyframe_insert('location', frame=fr)
    for fc in mover.animation_data.action.fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'
    a, e = math.radians(62), math.radians(7)
    cam.location = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e))) * max(2.1 * size, 6.6) + Vector((0, 0, tz))
    kit.look_at(cam, (0, 0, tz * 0.9))
    scene.frame_start, scene.frame_end = 1, total
    scene.render.resolution_x, scene.render.resolution_y = 960, 540
    scene.eevee.taa_render_samples = 16
    scene.render.image_settings.file_format = 'FFMPEG'
    scene.render.ffmpeg.format = 'MPEG4'
    scene.render.ffmpeg.codec = 'H264'
    scene.render.ffmpeg.constant_rate_factor = 'HIGH'
    scene.render.filepath = os.path.join(OUT, MODEL + '_walk.mp4')
    bpy.ops.render.render(animation=True)
    scene.frame_set(1 + walk_n // 4)
    scene.render.image_settings.file_format = 'PNG'
    scene.render.filepath = os.path.join(OUT, MODEL + '_walk_still.png')
    bpy.ops.render.render(write_still=True)

if 'poses' in STEPS:
    for name, fr in mod.POSE_SHOTS:
        act, n = actions[name]
        arm.animation_data.action = act
        shot('pose_%s_%d' % (name, fr), 62, 8, 1.75, 1 + round(fr * n), res=(480, 480), samples=24)
