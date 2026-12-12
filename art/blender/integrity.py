# Beyound-U art · © 2026 Gokulan Krishnamoorthy · CC BY-NC 4.0 · credit "Beyound-U by Gokulan Krishnamoorthy", no commercial use, keep this line (see LICENSE-ASSETS.md and NOTICE).
"""Mesh integrity check: loose vertices, and parts that float free of the rest of the
model, in the rest pose and through every animation.
blender -b --factory-startup -P integrity.py -- <model>"""
import os, sys
import bpy, bmesh
from mathutils.bvhtree import BVHTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kit


def islands_of(me):
    parent = list(range(len(me.vertices)))
    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for p in me.polygons:
        r = find(p.vertices[0])
        for v in p.vertices[1:]:
            parent[find(v)] = r
    groups = {}
    for p in me.polygons:
        groups.setdefault(find(p.vertices[0]), []).append(p.index)
    return list(groups.values())


def floating(me, isl, ground=True):
    """Islands not joined (by touching or intersecting surfaces) to the largest connected group."""
    co = [v.co.copy() for v in me.vertices]
    trees = []
    for faces in isl:
        polys = [tuple(me.polygons[f].vertices) for f in faces]
        trees.append(BVHTree.FromPolygons(co, polys, epsilon=0.002))
    n = len(isl)
    adj = {i: set() for i in range(n)}
    for i in range(n):
        for j in range(i + 1, n):
            if trees[i].overlap(trees[j]):
                adj[i].add(j); adj[j].add(i)
    seen, comps = set(), []
    for i in range(n):
        if i in seen:
            continue
        comp, todo = [], [i]
        seen.add(i)
        while todo:
            a = todo.pop()
            comp.append(a)
            for b in adj[a]:
                if b not in seen:
                    seen.add(b); todo.append(b)
        comps.append(comp)
    comps.sort(key=len, reverse=True)
    return [c for c in comps[1:]], co


def check(mod_name):
    coll = kit.clean_scene()
    mod = __import__(mod_name)
    arm, mesh = mod.build(coll)
    rig, actions = mod.animate(arm)
    me = mesh.data
    used = {v for p in me.polygons for v in p.vertices}
    print('%s: %d vertices, %d loose vertices, %d parts' % (mod_name, len(me.vertices), len(me.vertices) - len(used), len(islands_of(me))))
    unweighted = sum(1 for v in me.vertices if not v.groups)
    print('  vertices not bound to any bone: %d' % unweighted)
    isl = islands_of(me)
    bad_total = {}
    for name, (act, n) in [('Rest', (None, 0))] + list(actions.items()):
        arm.animation_data.action = act
        frames = [1] if act is None else range(1, n + 1)
        if act is None:
            for pb in arm.pose.bones:
                pb.rotation_quaternion = (1, 0, 0, 0); pb.location = (0, 0, 0)
        worst = 0
        for fr in frames:
            bpy.context.scene.frame_set(fr)
            dg = bpy.context.evaluated_depsgraph_get()
            ev = bpy.data.meshes.new_from_object(mesh.evaluated_get(dg))
            bad, co = floating(ev, isl)
            for comp in bad:
                for i in comp:
                    vs = {v for f in isl[i] for v in ev.polygons[f].vertices}
                    c = sum((co[v] for v in vs), co[0] * 0) / len(vs)
                    bad_total.setdefault((i, name), (fr, tuple(round(x, 2) for x in c), len(isl[i])))
            worst = max(worst, sum(len(c) for c in bad))
            bpy.data.meshes.remove(ev)
        print('  %-5s floating parts (worst frame): %d' % (name, worst))
    for (i, name), (fr, c, nf) in sorted(bad_total.items()):
        print('    part %d in %s, first at frame %d, centre %s, %d faces' % (i, name, fr, c, nf))


for m in sys.argv[sys.argv.index('--') + 1:]:
    check(m)
