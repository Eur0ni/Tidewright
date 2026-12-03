"""Prints what a saved banner Stage B file holds: each mesh's material slots, and for the cloth the image nodes and
which node is active (Workbench "Texture" colour shows the active image node).
  blender -b <name>/<name>_banner_stageb.blend --factory-startup --python inspect_stageb.py"""
import bpy
for o in bpy.data.objects:
    if o.type != "MESH":
        continue
    print("OBJ", o.name, [m.name if m else None for m in o.data.materials])
    for m in o.data.materials:
        if not m or not m.use_nodes:
            continue
        nt = m.node_tree
        imgs = [(n.name, n.image.name if n.image else None) for n in nt.nodes if n.type == "TEX_IMAGE"]
        act = nt.nodes.active
        print("  MAT", m.name, "images", imgs, "active", act.name if act else None, act.type if act else None)
