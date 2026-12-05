# Q22 Stage D: the whale's four effect pictures (fx/whale_mist, whale_foam, whale_droplet, whale_wake) on four small
# cards in one .glb, so Studio's Import 3D uploads each picture as an image (creator Me, free) and its id can be read
# from the imported SurfaceAppearance (ColorMap) for WhaleFx.TEXTURES. PNG kept (the pictures need their alpha).
#   blender -b --factory-startup --python ambient-whale/export_fx_cards_glb.py -- <out_dir>
import os
import sys

import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else "roblox_export/whale")
os.makedirs(OUT, exist_ok=True)
FX = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fx")
NAMES = ["mist", "foam", "droplet", "wake"]

for ob in list(bpy.data.objects):
    bpy.data.objects.remove(ob, do_unlink=True)
for i, n in enumerate(NAMES):
    bpy.ops.mesh.primitive_plane_add(size=1, location=(i * 1.5, 0, 0))
    ob = bpy.context.active_object
    ob.name = "WhaleFx_" + n
    ob.data.name = "WhaleFx_" + n
    m = bpy.data.materials.new("WhaleFx_" + n)
    m.use_nodes = True
    nt = m.node_tree
    b = next(x for x in nt.nodes if x.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(FX, "whale_%s.png" % n))
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
    if hasattr(m, "surface_render_method"):
        m.surface_render_method = "BLENDED"
    ob.data.materials.append(m)
for ob in bpy.context.scene.objects:
    ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "whale_fx_cards.glb"), export_format="GLB", use_selection=True,
                          export_yup=True, export_materials="EXPORT", export_image_format="AUTO", export_animations=False)
print("EXPORTED whale_fx_cards.glb", os.path.getsize(os.path.join(OUT, "whale_fx_cards.glb")))
