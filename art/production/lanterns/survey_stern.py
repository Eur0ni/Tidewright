"""Read-only survey of the approved ship's stern for the lantern work: the lantern mounts, the taffrail arch, and
which LOD0 parts come near the space above and behind the taffrail (spanker boom, rudder head, ensign...).
Renders three clay views of the stern with the current placeholder lantern.

  blender -b ../../../prototypes/blender-ship/tidewright_ship.blend --factory-startup --python survey_stern.py -- out
"""
import bpy, json, math, os, sys
from mathutils import Vector

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
rep = {"mounts": {}, "near": {}}
for n in ("ATT_Lantern_Stern", "ATT_Lantern_Port", "ATT_Lantern_Starboard", "ATT_Banner", "ATT_CaptainPennant"):
    o = bpy.data.objects.get(n)
    if o:
        rep["mounts"][n] = [round(v, 3) for v in o.matrix_world.translation]
dg = bpy.context.evaluated_depsgraph_get()
BOX_LO, BOX_HI = Vector((-3.5, 11.5, 4.0)), Vector((3.5, 18.0, 9.5))
for o in bpy.data.collections["LOD0"].all_objects:
    if o.type != "MESH":
        continue
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    pts = [o.matrix_world @ v.co for v in me.vertices]
    ev.to_mesh_clear()
    inside = [p for p in pts if all(BOX_LO[i] <= p[i] <= BOX_HI[i] for i in range(3))]
    if inside:
        lo = [round(min(p[i] for p in inside), 2) for i in range(3)]
        hi = [round(max(p[i] for p in inside), 2) for i in range(3)]
        rep["near"][o.name] = {"verts": len(inside), "min": lo, "max": hi}
# the aft-most hull point at a few heights near the centre line (the transom face)
for z in (4.0, 4.5, 5.0, 5.3, 5.6):
    best = None
    for o in bpy.data.collections["LOD0"].all_objects:
        if o.type != "MESH" or not o.name.startswith("Hull"):
            continue
        for v in o.data.vertices:
            p = o.matrix_world @ v.co
            if abs(p.x) < 0.4 and abs(p.z - z) < 0.12 and (best is None or p.y > best):
                best = p.y
    rep.setdefault("transom_y_at_z", {})[str(z)] = round(best, 3) if best else None
with open(os.path.join(OUT, "stern.json"), "w") as f:
    json.dump(rep, f, indent=1)
print("SURVEY", json.dumps(rep))

for c in bpy.data.collections:
    if c.name in ("LOD1", "LOD2", "LOD2_Roblox"):
        c.hide_render = True
for o in bpy.data.collections["LOD0"].all_objects:
    o.color = (0.80, 0.66, 0.46, 1) if "Lantern" in o.name else (0.60, 0.58, 0.55, 1)
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light, sh.color_type, sh.show_cavity, sh.show_object_outline = "STUDIO", "OBJECT", True, True
scene.display.render_aa = "8"
if scene.world is None:
    scene.world = bpy.data.worlds.new("W")
scene.world.color = (0.93, 0.92, 0.89)
scene.render.image_settings.file_format = "JPEG"
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x, scene.render.resolution_y = 1400, 1000
cd = bpy.data.cameras.new("C")
cam = bpy.data.objects.new("C", cd)
scene.collection.objects.link(cam)
scene.camera = cam
t = Vector(rep["mounts"]["ATT_Lantern_Stern"])
for name, eye, lens in (("stern-behind", t + Vector((0, 9, 1.2)), 40), ("stern-side", t + Vector((9, 0.5, 0.8)), 40),
                        ("stern-quarter", t + Vector((6, 6.5, 2.5)), 40)):
    cam.location = eye
    cam.rotation_euler = (t - eye).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    scene.render.filepath = os.path.join(OUT, name + ".jpg")
    bpy.ops.render.render(write_still=True)
