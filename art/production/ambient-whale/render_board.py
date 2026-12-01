"""The whale as the strategy board shows it: surfaced next to the real board ship (LOD2 from the approved
tidewright_ship.blend), at true relative scale, seen with the game's camera (StrategyCamera: 52 deg down, vertical
field of view 50) from 600 studs (match start), 265 (where ships switch to LOD1) and 140 (closest).
Read only: never saves either .blend.

  blender -b ambient_whale.blend --factory-startup --python render_board.py -- renders_board
"""
import bpy, math, os, sys
from mathutils import Vector

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HERE = os.path.dirname(bpy.data.filepath)
OUT = os.path.abspath(ARGS[0] if ARGS else os.path.join(HERE, "renders_board"))
os.makedirs(OUT, exist_ok=True)
SHIP = os.path.normpath(os.path.join(HERE, "..", "..", "..", "prototypes", "blender-ship", "tidewright_ship.blend"))
STUDS_PER_M = 0.4261  # the ship: 17 studs long in Roblox
scene = bpy.context.scene

for o in bpy.data.objects:
    if o.type == "EMPTY":
        o.hide_render = True
whale = bpy.data.objects["AmbientWhale_LOD0"]
whale.color = (0.22, 0.22, 0.24, 1)

with bpy.data.libraries.load(SHIP, link=False) as (src, dst):
    dst.collections = [c for c in src.collections if c == "LOD2_Roblox"]
ship_coll = dst.collections[0]
ship_coll.hide_render = False  # the ship file keeps its spare LODs switched off for rendering
scene.collection.children.link(ship_coll)
for o in ship_coll.all_objects:
    o.color = ((0.84, 0.37, 0.0, 1) if "Pennant" in o.name  # the orange captain's pennant
               else (0.80, 0.76, 0.68, 1) if "Sails" in o.name else (0.30, 0.22, 0.16, 1))
    o.rotation_euler.z = math.radians(-35)

# the whale 70 m (30 studs) off the ship's bow quarter, surfaced: the back and head top just out of the water.
# A second copy floats with its whole body above the water, only to show its size on the board.
whale.location = Vector((62, -30, -1.05))
whale.rotation_euler.z = math.radians(25)
whale.color = (0.34, 0.34, 0.36, 1)
full = whale.copy()
full.data = whale.data
scene.collection.objects.link(full)
full.location = Vector((-55, -45, 1.6))
full.rotation_euler.z = math.radians(-20)

bpy.ops.mesh.primitive_plane_add(size=6000, location=(0, 0, 0))
sea = bpy.context.active_object
sea.color = (0.07, 0.24, 0.25, 1)  # the teal of the art pack's bay concept

scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light = "STUDIO"
sh.color_type = "OBJECT"
sh.show_cavity = True
sh.show_object_outline = False
scene.display.render_aa = "8"
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 92
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080

cd = bpy.data.cameras.new("BoardCam")
cd.sensor_fit = "VERTICAL"
cd.angle = math.radians(50)  # Roblox FieldOfView is vertical
cd.clip_end = 10000
cam = bpy.data.objects.new("BoardCam", cd)
scene.collection.objects.link(cam)
scene.camera = cam
focus = Vector((5, -25, 0))
PITCH = math.radians(52)
for studs in (600, 265, 140):
    dist = studs / STUDS_PER_M
    eye = focus + Vector((0, -math.cos(PITCH) * dist, math.sin(PITCH) * dist))
    cam.location = eye
    cam.rotation_euler = (focus - eye).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUT, "board-%d-studs.jpg" % studs)
    bpy.ops.render.render(write_still=True)
    print("WROTE", studs)
print("WHALE_STUDS", round(16.0 * STUDS_PER_M, 2), "SHIP_STUDS 17")
