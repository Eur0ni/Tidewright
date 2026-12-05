"""A light review scene for the lanterns: the approved ship's LOD0 cut down to its after part (everything aft of
y = 3 m, so the stern, the quarters, the mizzen and the deck around it), its textures relinked, and nothing else
(no LOD1/LOD2 collections, no cosmetics, no unused materials or images). Read only for the ship file.
  blender -b ../../../prototypes/blender-ship/tidewright_ship.blend --factory-startup --python make_stern_scene.py
  -> lanterns/stern_scene.blend (+ stern-scene-facts.json: objects, triangles, images and their sizes)
"""
import bpy, bmesh, os, sys, json
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import shipscene as SS

A_ = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
MODE = A_[0] if A_ else "stern"            # "stern": aft of y = 3 m; "mast": above z = 16 m (the banner at the main truck)
#                                            "bow" (5 Dec): forward of y = -11 m, for the figureheads' Stage B renders
CUT_Y = 3.0
CUT_Y_BOW = -11.0
CUT_Z = 16.0
for cname in ("LOD1", "LOD2", "LOD2_Roblox"):
    c = bpy.data.collections.get(cname)
    if c:
        for o in list(c.all_objects):
            bpy.data.objects.remove(o)
        bpy.data.collections.remove(c)
for o in list(bpy.data.objects):
    if "Cosmetic" in o.name and o.type == "MESH" and "Lantern" not in o.name:
        bpy.data.objects.remove(o)
tris = 0
for o in list(bpy.data.collections["LOD0"].all_objects):
    if o.type != "MESH":
        continue
    me = o.data.copy()
    o.data = me
    bm = bmesh.new()
    bm.from_mesh(me)
    inv = o.matrix_world.inverted()
    co = inv @ {"stern": Vector((0, CUT_Y, 0)), "mast": Vector((0, 0, CUT_Z)), "bow": Vector((0, CUT_Y_BOW, 0))}[MODE]
    no = (inv.to_3x3() @ {"stern": Vector((0, 1, 0)), "mast": Vector((0, 0, 1)), "bow": Vector((0, -1, 0))}[MODE]).normalized()
    bmesh.ops.bisect_plane(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces), plane_co=co, plane_no=no, clear_inner=True)
    if not bm.faces:
        bm.free()
        bpy.data.objects.remove(o)
        continue
    bm.to_mesh(me)
    bm.free()
    tris += sum(len(p.vertices) - 2 for p in me.polygons)
for _ in range(3):
    bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
missing = SS.relink()
# 5 Dec: paths that were right relative to the ship file ("//textures/...") pointed into lanterns/ once the scene was
# saved here (40 ship maps failed to load in the first bow renders): store every map as an absolute path
for i in bpy.data.images:
    if i.source == "FILE" and i.filepath:
        i.filepath = os.path.normpath(bpy.path.abspath(i.filepath))
imgs = {i.name: list(i.size) for i in bpy.data.images if i.source == "FILE"}
facts = {"cut_aft_of_y_m": CUT_Y, "objects": [o.name for o in bpy.data.objects], "triangles": tris,
         "images": imgs, "images_missing": missing}
with open(os.path.join(HERE, "%s-scene-facts.json" % MODE), "w") as f:
    json.dump(facts, f, indent=1)
print("FACT", json.dumps({"triangles": tris, "images": len(imgs), "missing": missing}))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "%s_scene.blend" % MODE), relative_remap=False)
