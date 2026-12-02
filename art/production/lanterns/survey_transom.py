"""Measures the stern face below the taffrail (read only), for the Twin Lanterns' strap plates.
  blender -b ../../../prototypes/blender-ship/tidewright_ship.blend --factory-startup --python survey_transom.py
Prints, in the mount frame (origin ATT_Lantern_Stern, +Y aft, +Z up), the first ship surface hit by a ray travelling
forward (-Y) at each (x, z), and the part it belongs to.
"""
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

mount = bpy.data.objects["ATT_Lantern_Stern"].matrix_world.copy()
inv = mount.inverted()
dg = bpy.context.evaluated_depsgraph_get()
parts = [o for o in bpy.data.collections["LOD0"].all_objects if o.type == "MESH" and "Cosmetic_Lantern" not in o.name]
trees = []
for o in parts:
    me = o.evaluated_get(dg).to_mesh()
    trees.append((o.name, BVHTree.FromPolygons([inv @ (o.matrix_world @ v.co) for v in me.vertices],
                                               [list(p.vertices) for p in me.polygons])))
for x in (0.0, 0.3, 0.6, 1.0, 1.4, 1.7, 1.853, 2.0):
    row = []
    for z in (0.3, 0.1, 0.0, -0.1, -0.2, -0.35, -0.5, -0.7, -0.9, -1.2, -1.5):
        best = None
        for nm, t in trees:
            hit = t.ray_cast(Vector((x, 3.0, z)), Vector((0, -1, 0)), 6.0)
            if hit[0] is not None and (best is None or hit[3] < best[1]):
                best = (nm, hit[3], hit[1])
        row.append("z%.2f:%s" % (z, "-" if best is None else "%.3f %s n(%.2f,%.2f)" % (3.0 - best[1], best[0].replace("_LOD0", ""), best[2].y, best[2].z)))
    print("X %.3f | " % x + " | ".join(row))
