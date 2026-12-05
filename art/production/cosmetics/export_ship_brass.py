"""Q22 Stage C: the v2 ship's "Brass" part without the placeholder stern lantern (Cosmetic_Lantern_LOD0 / _LOD1), so a
cosmetic lantern can take its place. The ship files (assets/ShipsV2) stay as they are; CosmeticArt hides the ship's
Brass and Lantern_Glass and shows this part (with the ship's own Brass SurfaceAppearance) when a lantern is worn.

  blender -b ../../prototypes/blender-ship/tidewright_ship.blend --factory-startup --python cosmetics/export_ship_brass.py -- <out_dir>

Writes <out_dir>/ship_brass_nolantern.glb: meshes ShipBrass_LOD0 and ShipBrass_LOD1, no images, in the ship's model frame
(studs; Studio's Import 3D turns Blender (x, y, z) into Roblox (-x, z, y), the ship's own convention).
"""
import bpy, os, sys
from mathutils import Matrix, Vector

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
# the ship export's scale: the LOD2 ship 17 studs long (prototypes/blender-ship/export_roblox.py)
mn, mx = Vector((1e9,) * 3), Vector((-1e9,) * 3)
for o in bpy.data.collections["LOD2_Roblox"].objects:
    if o.type == "MESH":
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn = Vector((min(mn[i], w[i]) for i in range(3)))
            mx = Vector((max(mx[i], w[i]) for i in range(3)))
SCALE = 17.0 / max(mx.x - mn.x, mx.y - mn.y, mx.z - mn.z)
print("SCALE", round(SCALE, 6))

out = []
for lod in (0, 1):
    work = bpy.data.collections.new("Work%d" % lod)
    sc.collection.children.link(work)
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    copies = []
    for o in bpy.data.collections["LOD%d" % lod].objects:
        if o.type != "MESH" or o.name.startswith("Cosmetic_Lantern"):
            continue
        if not any(s.material and s.material.name.split(".")[0] == "Brass" for s in o.material_slots):
            continue
        c = o.copy()
        c.data = o.data.copy()
        c.parent = None
        c.matrix_world = o.matrix_world.copy()
        for m in list(c.modifiers):
            c.modifiers.remove(m)
        work.objects.link(c)
        copies.append(c)
    for c in copies:
        c.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    me = ob.data
    keep = [i for i, s in enumerate(ob.material_slots) if s.material and s.material.name.split(".")[0] == "Brass"]
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index not in keep], context="FACES")
    bm.to_mesh(me)
    bm.free()
    mat = ob.material_slots[keep[0]].material
    me.materials.clear()
    me.materials.append(mat)
    me.polygons.foreach_set("material_index", [0] * len(me.polygons))
    me.transform(Matrix.Scale(SCALE, 4) @ ob.matrix_world)
    ob.matrix_world = Matrix.Identity(4)
    ob.name = me.name = "ShipBrass_LOD%d" % lod
    print("PART", ob.name, sum(len(p.vertices) - 2 for p in me.polygons), "tris")
    out.append(ob)

for o in bpy.context.view_layer.objects:
    o.select_set(False)
for o in out:
    o.select_set(True)
bpy.context.view_layer.objects.active = out[0]
kw = dict(filepath=os.path.join(OUT, "ship_brass_nolantern.glb"), export_format="GLB", use_selection=True, export_yup=True,
          export_apply=False, export_materials="EXPORT", export_cameras=False, export_lights=False, export_animations=False,
          export_extras=False, export_image_format="NONE")
bpy.ops.export_scene.gltf(**kw)
print("SHIP BRASS DONE")
