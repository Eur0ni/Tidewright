"""Lineup renders of the harbor kit (read only).  blender -b harbor_kit.blend --factory-startup --python render_kit.py -- out
Groups: quay and pier modules (with water), the meeting area, the stalls, small props; each with a 1.75 m figure."""
import bpy, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(bpy.data.filepath)))
from mathutils import Vector
OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
K = {o.name[4:]: o for o in sc.objects if o.name.startswith("Kit_")}
for o in K.values():
    o.hide_render = True
CLAY = {"Stone": (0.74, 0.71, 0.66, 1), "Dressed": (0.84, 0.82, 0.77, 1), "Roof": (0.38, 0.40, 0.43, 1),
        "Timber": (0.50, 0.41, 0.33, 1), "Glass": (0.20, 0.23, 0.26, 1), "Iron": (0.2, 0.2, 0.21, 1), "Clay": (0.66, 0.42, 0.32, 1),
        "Plaster": (0.88, 0.86, 0.80, 1), "Cloth": (0.86, 0.80, 0.66, 1), "Ground": (0.6, 0.58, 0.54, 1)}
for m in bpy.data.materials:
    if m.name in CLAY:
        m.diffuse_color = CLAY[m.name]
placed = []


def put(name, at, rot=0.0):
    o = K[name].copy()
    sc.collection.objects.link(o)
    o.location, o.rotation_euler.z, o.hide_render = at, rot, False
    placed.append(o)
    return o


def figure(at):
    bpy.ops.mesh.primitive_cube_add(size=1, location=(at[0], at[1], at[2] + 0.875))
    f = bpy.context.active_object
    f.scale = (0.44, 0.24, 1.75)
    f.data.materials.append(bpy.data.materials["Cloth"])
    placed.append(f)


water = bpy.data.materials.new("Water")
water.diffuse_color = (0.30, 0.42, 0.47, 1)
sh = sc.display.shading
sc.render.engine = "BLENDER_WORKBENCH"
sh.light, sh.color_type, sh.show_cavity, sh.show_shadows, sh.shadow_intensity = "STUDIO", "MATERIAL", True, True, 0.4
sc.display.light_direction = (0.45, -0.55, 0.7)
sc.display.render_aa = "8"
sc.world = sc.world or bpy.data.worlds.new("W")
sc.world.color = (0.80, 0.84, 0.88)
sc.render.image_settings.file_format = "JPEG"
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = 1600, 1000
cd = bpy.data.cameras.new("C")
cd.clip_end = 1000
cam = bpy.data.objects.new("C", cd)
sc.collection.objects.link(cam)
sc.camera = cam


def plane(z, size, mat, at=(0, 0)):
    bpy.ops.mesh.primitive_plane_add(size=size, location=(at[0], at[1], z))
    p = bpy.context.active_object
    p.data.materials.append(mat)
    placed.append(p)


def shoot(name, eye, target, lens=35):
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    cd.lens = lens
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)


def clear():
    for o in placed:
        bpy.data.objects.remove(o)
    placed.clear()


# 1. quay and pier: a run of wall, a corner, steps, a slipway, a pier off the wall with an end bay
for i in range(3):
    put("quay_wall", (-12 + 6 * i, 0, 0))
put("quay_corner", (4.5, 0, 0))
put("quay_steps", (-3.0, 0, 0))
put("slipway", (-17.0, 0, 0))
put("pier_section", (-6.5, 0.0, 0), math.pi)
put("pier_section", (-6.5, -4.0, 0), math.pi)
put("pier_end", (-6.5, -8.0, 0), math.pi)
plane(-2.0, 120, water)
bpy.ops.mesh.primitive_cube_add(size=1, location=(-6, 9, -1.8))
fill = bpy.context.active_object
fill.scale = (40, 18, 3.6)
fill.data.materials.append(bpy.data.materials["Ground"])
placed.append(fill)
figure((-6.5, -9.0, 0))
figure((-1.0, 1.5, 0))
shoot("kit-1-quay-pier.jpg", (12, -22, 9), (-5, -3, -1), lens=30)
shoot("kit-1b-pier-below.jpg", (2, -16, -1.0), (-6.5, -8, -1.2), lens=28)
clear()
# 2. the meeting area: canopy, captains' table and chairs, spawn rose, bunting
plane(0, 60, bpy.data.materials["Ground"])
put("meeting_canopy", (0, 0, 0))
put("captains_table", (0, 0, 0))
put("spawn_rose", (0, -7, 0))
put("bunting", (0, 3.0, 3.35))
figure((1.5, -4.2, 0))
shoot("kit-2-meeting.jpg", (9, -12, 6.5), (0, 0, 1.2), lens=32)
shoot("kit-2b-table-close.jpg", (3.4, -4.2, 2.6), (0, 0, 0.9), lens=30)
clear()
# 3. stalls and the dinghy
plane(0, 60, bpy.data.materials["Ground"])
put("chandler_stall", (-3.5, 0, 0))
put("fish_stall", (2.5, 0, 0))
put("dinghy", (7.0, -0.5, 0), 0.3)
figure((0, -2.5, 0))
shoot("kit-3-stalls.jpg", (2, -11, 4.5), (1.5, 0, 1.1), lens=32)
clear()
# 4. small props
plane(0, 40, bpy.data.materials["Ground"])
for i, (n, dx) in enumerate((("barrel", -4.6), ("half_barrel", -3.6), ("crates", -2.4), ("rope_coil", -0.3), ("basket", 0.8),
                             ("timber_bollard", 2.2), ("lamp_post", 3.8), ("bench", 5.8), ("captain_chair", 7.6))):
    put(n, (dx, 0, 0))
figure((9.0, 0, 0))
shoot("kit-4-props.jpg", (2.2, -9.5, 3.2), (2.2, 0, 0.8), lens=35)
