"""LOD2 for Roblox: the board piece as 3 parts with 1 texture each, instead of 8 objects with 12 materials.

blender -b tidewright_ship.blend --python bake_lod2.py        (run after build_ship.py; saves into the .blend)

Why: a Roblox MeshPart has one material (one SurfaceAppearance), so the LOD2 built by build_ship.py would import as
about 11 MeshParts per ship. With 20+ ships on a phone that is 220+ parts to draw. Here the hull, decks, masts,
yards, ropes and the banner are joined into one mesh with its own non-overlapping UV layout (an atlas), and the
colours of all their tiling materials are baked into one 512 x 512 picture per hull cosmetic.

Result, collection LOD2_Roblox:
  Body_LOD2R             1 material Body_LOD2.<hull>  texture textures/export/lod2/body_<hull>.png (512, colour)
  Sails_LOD2R            1 material Sail.<sail>       texture sail_<sail>_albedo at 256 (the 9 sails share 0-1 UVs)
  Captain_Pennant_LOD2R  1 material Captain_Flat      no texture: a plain cloth colour tinted to the captain
"""
import bpy
import math
import os

HERE = os.path.dirname(os.path.abspath(bpy.data.filepath))
OUT = os.path.join(HERE, "textures", "export", "lod2")
os.makedirs(OUT, exist_ok=True)
SIZE = 512
HULLS = ["tarred", "white", "green", "copper", "blue", "ember"]
JOIN = ["Hull_LOD2", "Hull_Trim_LOD2", "Hull_Inner_LOD2", "Spars_LOD2", "Rigging_LOD2", "Cosmetic_Banner_LOD2"]
scene = bpy.context.scene
root = bpy.data.objects["Ship"]

old = bpy.data.collections.get("LOD2_Roblox")
if old:
    for o in list(old.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    bpy.data.collections.remove(old)
coll = bpy.data.collections.new("LOD2_Roblox")
bpy.data.collections["TidewrightShip"].children.link(coll)

# ------------------------------------------------------------------ join the body parts into one mesh
for o in bpy.context.view_layer.objects:
    o.select_set(False)
copies = []
for name in JOIN:
    src = bpy.data.objects[name]
    c = src.copy()
    c.data = src.data.copy()
    coll.objects.link(c)
    copies.append(c)
for c in copies:
    c.hide_set(False)
    c.select_set(True)
bpy.context.view_layer.objects.active = copies[0]
bpy.ops.object.join()
body = bpy.context.view_layer.objects.active
body.name = "Body_LOD2R"
body.data.name = "Body_LOD2R"
me = body.data

# ------------------------------------------------------------------ the atlas UV layout
atlas = me.uv_layers.new(name="Atlas")
me.uv_layers["UVMap"].active_render = True     # the tiling textures are read through UVMap
me.uv_layers.active = atlas                    # the bake is written through Atlas
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.004, area_weight=0.0, correct_aspect=True)
bpy.ops.object.mode_set(mode='OBJECT')

# ------------------------------------------------------------------ bake the colours, once per hull cosmetic
scene.render.engine = 'CYCLES'
scene.cycles.samples = 4
scene.cycles.use_denoising = False
scene.render.bake.margin = 6
target = bpy.data.images.new("LOD2_BakeTarget", SIZE, SIZE, alpha=False)


def aim_bake(mat):
    nt = mat.node_tree
    node = nt.nodes.get("BakeTarget") or nt.nodes.new("ShaderNodeTexImage")
    node.name = "BakeTarget"
    node.image = target
    for n in nt.nodes:
        n.select = False
    node.select = True
    nt.nodes.active = node


def base(mat):
    return mat.name.split(".")[0]


body_mats = {}
for hull in HULLS:
    for slot in body.material_slots:
        b = base(slot.material)
        if b in ("Hull_Planks", "Hull_Bottom", "Trim"):
            slot.material = bpy.data.materials["%s.%s" % (b, hull)]
        aim_bake(slot.material)
    bpy.ops.object.bake(type='DIFFUSE', pass_filter={'COLOR'}, use_clear=True, margin=6)
    path = os.path.join(OUT, "body_%s.png" % hull)
    target.filepath_raw = path
    target.file_format = 'PNG'
    target.save()
    print("BAKED", path)

for mat in bpy.data.materials:
    if mat.node_tree and mat.node_tree.nodes.get("BakeTarget"):
        mat.node_tree.nodes.remove(mat.node_tree.nodes["BakeTarget"])
bpy.data.images.remove(target)

# ------------------------------------------------------------------ one material per part


def simple_material(name, image_path=None, colour=(0.8, 0.8, 0.8, 1), rough=0.8, tint=False):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    bsdf.inputs["Roughness"].default_value = rough
    if image_path:
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(image_path, check_existing=True)
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    elif tint:
        rgb = nt.nodes.new("ShaderNodeRGB")
        rgb.name = "CaptainTint"
        rgb.outputs[0].default_value = colour
        nt.links.new(rgb.outputs[0], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = colour
    mat.use_fake_user = True
    return mat


for hull in HULLS:
    m = simple_material("Body_LOD2." + hull, os.path.join(OUT, "body_%s.png" % hull), rough=0.8)
    m["cosmetic"] = "hull-" + hull
me.materials.clear()
me.materials.append(bpy.data.materials["Body_LOD2.tarred"])
me.polygons.foreach_set("material_index", [0] * len(me.polygons))
me.uv_layers.remove(me.uv_layers["UVMap"])
me.uv_layers[0].name = "UVMap"
me.update()
body.parent = root

sails = bpy.data.objects["Sails_LOD2"].copy()
sails.data = bpy.data.objects["Sails_LOD2"].data.copy()
sails.name = "Sails_LOD2R"
coll.objects.link(sails)
pen = bpy.data.objects["Captain_Pennant_LOD2"].copy()
pen.data = bpy.data.objects["Captain_Pennant_LOD2"].data.copy()
pen.name = "Captain_Pennant_LOD2R"
pen.data.materials.clear()
pen.data.materials.append(simple_material("Captain_Flat", colour=(0.84, 0.37, 0.0, 1), rough=0.85, tint=True))
coll.objects.link(pen)
coll.hide_viewport = True
coll.hide_render = True
tris = {o.name: sum(len(p.vertices) - 2 for p in o.data.polygons) for o in coll.objects}
print("LOD2_ROBLOX", tris, "total", sum(tris.values()))
bpy.ops.wm.save_mainfile()
