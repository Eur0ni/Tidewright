"""Lists what the Stage B cosmetic files hold (objects, LODs, materials, images, armatures), for the Q22 Stage C
export. blender -b --factory-startup --python tools/inspect_cosmetics.py -- <out.json>"""
import bpy, os, sys, json, glob
OUT = sys.argv[sys.argv.index("--") + 1]
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
files = sorted(glob.glob(os.path.join(ROOT, "figureheads", "*", "*_stageb.blend")) +
               glob.glob(os.path.join(ROOT, "lanterns", "*", "*_baked.blend")) +
               glob.glob(os.path.join(ROOT, "banners", "*", "*_stageb.blend")))
res = {}
for f in files:
    bpy.ops.wm.open_mainfile(filepath=f, load_ui=False)
    objs = []
    for o in bpy.data.objects:
        if o.type not in ("MESH", "ARMATURE", "EMPTY"):
            continue
        e = {"name": o.name, "type": o.type, "hide": o.hide_render, "at": [round(x, 3) for x in o.matrix_world.translation],
             "parent": o.parent.name if o.parent else None}
        if o.type == "MESH":
            e["tris"] = sum(len(p.vertices) - 2 for p in o.data.polygons)
            e["mats"] = [m.name if m else None for m in o.data.materials]
            e["mods"] = [m.type for m in o.modifiers]
            e["groups"] = len(o.vertex_groups)
        if o.type == "ARMATURE":
            e["bones"] = len(o.data.bones)
        objs.append(e)
    imgs = sorted({(i.name, tuple(i.size), os.path.basename(i.filepath)) for i in bpy.data.images if i.filepath})
    res[os.path.relpath(f, ROOT)] = {"objects": objs, "images": [list(x) for x in imgs][:12], "actions": [a.name for a in bpy.data.actions]}
json.dump(res, open(OUT, "w"), indent=1)
print("INSPECTED", len(res))
