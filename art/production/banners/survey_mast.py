"""Read-only: what sits round the main truck (ATT_Banner) and the fore truck (captain pennant), and a clay close-up.
  blender -b ../../../prototypes/blender-ship/tidewright_ship.blend --factory-startup --python survey_mast.py -- out
"""
import bpy, json, os, sys
from mathutils import Vector
OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
os.makedirs(OUT, exist_ok=True)
m = bpy.data.objects["ATT_Banner"].matrix_world.translation.copy()
rep = {"banner": list(m), "near": {}}
for o in bpy.data.collections["LOD0"].all_objects:
    if o.type != "MESH":
        continue
    pts = [o.matrix_world @ v.co for v in o.data.vertices]
    ins = [p for p in pts if abs(p.x - m.x) < 3 and -7 < p.y - m.y < 2 and -4 < p.z - m.z < 2]
    if ins:
        rep["near"][o.name] = {"n": len(ins), "min": [round(min(p[i] for p in ins), 2) for i in range(3)],
                               "max": [round(max(p[i] for p in ins), 2) for i in range(3)]}
print("SURVEY", json.dumps(rep))
for c in bpy.data.collections:
    if c.name in ("LOD1", "LOD2", "LOD2_Roblox"):
        c.hide_render = True
for o in bpy.data.collections["LOD0"].all_objects:
    o.color = (0.8, 0.5, 0.3, 1) if "Banner" in o.name else (0.6, 0.58, 0.55, 1)
s = bpy.context.scene
s.render.engine = "BLENDER_WORKBENCH"
s.display.shading.color_type = "OBJECT"
s.render.resolution_x, s.render.resolution_y = 1200, 900
s.render.image_settings.file_format = "JPEG"
cd = bpy.data.cameras.new("C"); cam = bpy.data.objects.new("C", cd); s.collection.objects.link(cam); s.camera = cam
for name, eye in (("mast-side", m + Vector((9, -2.5, 0))), ("mast-quarter", m + Vector((6, 4, 3)))):
    cam.location = eye
    cam.rotation_euler = (m + Vector((0, -2.5, -0.8)) - eye).to_track_quat("-Z", "Y").to_euler()
    cd.lens = 35
    s.render.filepath = os.path.join(OUT, name + ".jpg")
    bpy.ops.render.render(write_still=True)
