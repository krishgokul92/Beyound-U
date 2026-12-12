# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Export the small world props as separate GLB files for the game.
blender -b --factory-startup -P export_props.py -- <out_dir>"""
import math, os, sys
import bpy
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit
from kit import T, Rz

OUT = sys.argv[sys.argv.index('--') + 1]
os.makedirs(OUT, exist_ok=True)


def rock(b, v):
    b.rock((0, 0, 0.22), ((1.0, 1.25, 0.9)[v], (0.85, 0.8, 1.0)[v], (0.7, 0.55, 0.9)[v]), npts=(22, 18, 26)[v])


def tuft(b, v):
    b.tuft((0, 0, 0), n=(5, 7, 6)[v], length=(0.55, 0.8, 0.65)[v], width=(0.08, 0.10, 0.09)[v])


def glowplant(b, v):
    """Oxy bloom: glowing faceted caps on stems over a rosette of blue leaves."""
    s = (1.0, 1.2)[v]
    for i in range(5):
        b.leaf((0, 0, 0), 1.26 * i + 0.3, 0.42 * s, 0.10 * s, lean=0.9, curl=0.6, base='leaf', tip='#3E7BD0')
    for i, (ang, r, h, cap) in enumerate(((0.2, 0.0, 0.62, 0.26), (2.3, 0.22, 0.40, 0.18), (4.4, 0.20, 0.30, 0.15))[:2 + v + 1]):
        x, y = math.cos(ang) * r * s, math.sin(ang) * r * s
        b.loft([(0, 0, 0, 0.035 * s, 0.035 * s), (x * 0.5, y * 0.5, h * s * 0.6, 0.028 * s, 0.028 * s), (x, y, h * s, 0.03 * s, 0.03 * s)],
               'leaf', sides=5, caps=(False, True))
        b.loft([(x, y, h * s - 0.02 * s, cap * s * 0.35, cap * s * 0.35), (x, y, h * s + 0.03 * s, cap * s, cap * s),
                (x, y, h * s + 0.09 * s, cap * s * 0.6, cap * s * 0.6), (x, y, h * s + 0.12 * s, 0, 0)],
               'leaf_tip', sides=7, mat='glow_leaf')


def bulb(b, v):
    b.tuft((0, 0, 0), n=5, length=0.5, width=0.09)
    for i in range(3 + v):
        a = 2.1 * i + 0.4
        r, h = 0.12 + 0.05 * (i % 2), 0.28 + 0.12 * i
        b.box((math.cos(a) * r * 0.5, math.sin(a) * r * 0.5, h * 0.5), (0.035, 0.035, h), 'grass_dk')
        b.ball((math.cos(a) * r, math.sin(a) * r, h + 0.08), 0.13, 'bulb', sides=6, rings=4, squash=(1, 1, 1.2),
               band=lambda i_, k: 'bulb_dk' if i_ == 0 else None)


def aquapod(b, v):
    s = (1.0, 1.3)[v]
    b.ball((0, 0, 0.36 * s), 0.34 * s, 'aqua', sides=8, rings=5, squash=(1, 1, 1.25),
           band=lambda i, k: 'aqua_lt' if k % 2 == 0 and 0 < i < 4 else ('aqua_dk' if i == 0 else None))
    b.ball((0, 0, 0.80 * s), 0.10 * s, 'aqua_lt', sides=6, rings=3, mat='glow_leaf')
    for i in range(4):
        b.leaf((0, 0, 0), 1.57 * i + 0.4, 0.42 * s, 0.11 * s, lean=1.0, curl=0.5, base='aqua_dk', tip='aqua')


def crystal(b, v):
    kit.crystal_cluster(b, (0, 0, 0), (1.0, 0.7)[v])


PROPS = {'rock': (rock, 3), 'tuft': (tuft, 3), 'glowplant': (glowplant, 2), 'bulb': (bulb, 2), 'aquapod': (aquapod, 2),
         'crystal': (crystal, 2)}
for name, (fn, n) in PROPS.items():
    for v in range(n):
        coll = kit.clean_scene()
        b = kit.Builder('%s_%d' % (name, v), seed=40 + v * 7 + len(name))
        fn(b, v)
        ob = b.finish(coll, ao=0.7, fade=0.25 if name in ('rock', 'crystal', 'aquapod') else 0.0, ao_dist=0.6)
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        path = os.path.join(OUT, '%s_%d.glb' % (name, v))
        bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format='GLB', export_copyright='Beyound-U · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0', export_apply=True,
                                  export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_yup=True)
        print('PROP %s %d tris %.0f KB' % (os.path.basename(path), kit.tri_count(ob), os.path.getsize(path) / 1024))
