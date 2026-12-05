"""The shared material library as one swatch board (Cycles, neutral light): one rounded block per recipe, labelled.
  blender -b --factory-startup --python render_matlib.py -- <out.jpg> [samples=24]
"""
import bpy, bmesh, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import matlib as ML
from mathutils import Vector, Matrix

A = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(A[0])
OPT = dict(a.split("=", 1) for a in A[1:] if "=" in a)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
SW = [("Coastal stone", lambda: ML.stone_wall("s1", "coastal")), ("Dressed stone", lambda: ML.dressed_stone("s2")),
      ("Aged slate", lambda: ML.slate("s3")), ("Quay masonry", lambda: ML.stone_wall("s4", "quay")),
      ("Cobbles (top: ground only)", lambda: ML.cobbles("s5")), ("Lime render", lambda: ML.plaster("s6")),
      ("Structural timber", lambda: ML.timber("s7", "dark_structural", coords="UV")), ("Old dock timber", lambda: ML.timber("s8", "dock_old", coords="UV", weather=0.6)),
      ("Painted shutter", lambda: ML.painted_wood("s9", "#3d5e7a", wear=0.35)), ("Worn door", lambda: ML.painted_wood("s10", "#2f4a3a", wear=0.45)),
      ("Canvas", lambda: ML.canvas("s11")), ("Rope", lambda: ML.rope("s12")),
      ("Aged brass", lambda: ML.metal("s13", "aged_brass")), ("Worn iron", lambda: ML.metal("s14", "worn_iron")),
      ("Tarnished copper", lambda: ML.metal("s15", "tarnished_copper")), ("Glass", lambda: ML.glass("s16", "#dfe8dc"))]
# set 3 (3 Dec): the v2 recipes beside the v1 ones they replace (left v1, right v2 in each pair). The third value is the
# height (m) the block's bottom stands for: the recipes wear and dirty things "low down" by object height, so a paint
# swatch sitting on the floor would show the foot of a door everywhere. Shutters hang 1.4-2.4 m up, the lower door is
# 0.4-1.4 m up; walls meet the ground (0).
SW3 = [("Coastal stone v1 (coursed)", lambda: ML.stone_wall("t1", "coastal"), 0.0), ("Rubble wall v2", lambda: ML.rubble_wall("t2"), 0.0),
       ("Shutter paint v1 (1.4 m up)", lambda: ML.painted_wood("t3", "#3d5e7a", wear=0.35), 1.4), ("Shutter paint v2 (1.4 m up)", lambda: ML.painted_wood("t4", "#3d5e7a", wear=0.35, style="v2"), 1.4),
       ("Door paint v1 (0.4 m up)", lambda: ML.painted_wood("t5", "#2f4a3a", wear=0.45), 0.4), ("Door paint v2 (0.4 m up)", lambda: ML.painted_wood("t6", "#2f4a3a", wear=0.45, style="v2"), 0.4),
       ("Window glass v2", lambda: ML.window_glass("t7"), 1.4), ("Pewter v2 (Moonlight)", lambda: ML.metal("t8", "aged_pewter", weathering="v2"), 0.0)]
# set 4 (3 Dec evening): structural timber and cobbles, v1 left, v2 right, larger and closer (the last two v1 recipes)
SW4 = [("Timber v1", lambda: ML.timber("u1", "dark_structural", coords="UV", weather=0.36), 2.0),
       ("Timber v2", lambda: ML.timber("u2", "dark_structural", coords="UV", weather=0.36, style="v2"), 2.0),
       ("Cobbles v1", lambda: ML.cobbles("u3"), 0.0), ("Cobbles v2 setts", lambda: ML.cobbles("u4", style="v2"), 0.0)]
HALF = int(OPT.get("set", 1))                  # boards of eight keep Cycles inside this laptop's memory
SW = SW[:8] if HALF == 1 else SW[8:] if HALF == 2 else SW3 if HALF == 3 else SW4
cols = 4 if HALF != 4 else 2
for i, (label, fn, *rest) in enumerate(SW):
    x, y = (i % cols) * 1.7, -(i // cols) * 2.6
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, y, 0.5))
    ob = bpy.context.active_object
    bev = ob.modifiers.new("B", "BEVEL")
    bev.width, bev.segments = 0.06, 3
    bpy.ops.object.modifier_apply(modifier="B")
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.uv.cube_project(cube_size=1.0)
    bpy.ops.object.mode_set(mode="OBJECT")
    z0 = rest[0] if rest else 0.0
    if z0:                                      # same place in the picture, object height z0 .. z0 + 1 for the recipe
        ob.data.transform(Matrix.Translation((0, 0, z0 + 0.5)))
        ob.location.z = -z0
    ob.data.materials.append(fn())
    bpy.ops.object.text_add(location=(x - 0.6, y - 0.72, 0.0))
    t = bpy.context.active_object
    t.data.body = label
    t.data.size = 0.15
    t.data.materials.append(ML.flat("lbl%d" % i, "#20262c", 0.9))
bpy.ops.mesh.primitive_plane_add(size=30, location=(2.55, -1.3, 0))
bpy.context.active_object.data.materials.append(ML.flat("floor", "#8c8a86", 0.9))
ML.cycles(sc, int(OPT.get("samples", 16)), (1280, 760))
ML.neutral_day(sc, 210.0, 52.0)
cd = bpy.data.cameras.new("C")
cam = bpy.data.objects.new("C", cd)
sc.collection.objects.link(cam)
sc.camera = cam
cd.lens = 50
cam.location = (2.55, -9.6, 8.4)
cam.rotation_euler = (Vector((2.55, -1.5, 0.2)) - cam.location).to_track_quat("-Z", "Y").to_euler()
if HALF == 4:                                   # two by two, close enough to judge grain, checks and joints
    cam.location = (0.85, -6.4, 4.4)
    cam.rotation_euler = (Vector((0.85, -1.45, 0.3)) - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("WROTE", OUT)
