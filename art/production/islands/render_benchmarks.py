"""Clay renders of the corrected island benchmarks (Blender Workbench previews, NOT Roblox screenshots).
  blender -b benchmarks/benchmarks.blend --factory-startup --python render_benchmarks.py -- benchmarks/renders
  blender -b benchmarks/trees.blend --factory-startup --python render_benchmarks.py -- benchmarks/renders trees
Game camera: 52 deg down, vertical FOV 50 (PC 16:9 and landscape phone 1950 x 900).
"""
import bpy, os, sys, math
from mathutils import Vector

A = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(A[0])
MODE = A[1] if len(A) > 1 else "islands"
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type, sh.show_cavity, sh.show_shadows, sh.shadow_intensity = "STUDIO", "MATERIAL", True, True, 0.45
sh.cavity_type = "WORLD"
sc.display.light_direction = (0.4, -0.5, 0.75)
sc.display.render_aa = "8"
sc.world = sc.world or bpy.data.worlds.new("W")
sc.world.color = (0.62, 0.70, 0.74)
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 88
sc.view_settings.view_transform = "Standard"
cd = bpy.data.cameras.new("C")
cd.clip_end = 5000
cam = bpy.data.objects.new("C", cd)
sc.collection.objects.link(cam)
sc.camera = cam
PITCH = math.radians(52)


def shoot(name, res):
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("WROTE", name)


def game(name, focus, studs, res=(1280, 720), yaw=0.0):
    cd.type, cd.sensor_fit, cd.angle = "PERSP", "VERTICAL", math.radians(50)
    back = Vector((math.sin(math.radians(yaw)), -math.cos(math.radians(yaw)), 0))
    eye = Vector(focus) + back * (math.cos(PITCH) * studs) + Vector((0, 0, math.sin(PITCH) * studs))
    cam.location = eye
    cam.rotation_euler = (Vector(focus) - eye).to_track_quat("-Z", "Y").to_euler()
    shoot(name, res)


def free(name, eye, target, lens=40, res=(1280, 720)):
    cd.type, cd.sensor_fit, cd.lens = "PERSP", "AUTO", lens
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    shoot(name, res)


if MODE == "trees":
    cd.type = "ORTHO"
    for nm, cx in (("t1a-umbrella-maritime.jpg", 21.0), ("t1b-windswept-young.jpg", 66.0), ("t1c-old-pines.jpg", 126.0)):
        cd.ortho_scale = 46
        cam.location, cam.rotation_euler = (cx, -100, 4.5), (math.radians(90), 0, 0)
        shoot(nm, (1600, 600))
    cd.type = "PERSP"
    free("t2-trees-three-quarter.jpg", (44, -52, 22), (44, 4, 3), 35, (1600, 760))
    sys.exit(0)

C = {"home": Vector((-150, 0, 0)), "great": Vector((-50, 0, 0)), "cove": Vector((40, 0, 0)), "reef": Vector((120, 0, 0))}
R = {"home": 22, "great": 19, "cove": 14, "reef": 13}
for k, c in C.items():
    r = R[k]
    free("b-%s-close.jpg" % k, c + Vector((1.5 * r, -2.1 * r, 1.3 * r)), c + Vector((0, 0, 2)), 40)
cd.type, cd.ortho_scale = "ORTHO", 300
cam.location, cam.rotation_euler = (-15, 0, 800), (0, 0, 0)
shoot("b-overhead.jpg", (1600, 450))
cd.type = "PERSP"
game("b-game-300.jpg", (-15, 10, 0), 300)
game("b-game-140-home.jpg", C["home"] + Vector((0, 10, 0)), 140)
game("b-game-140-great.jpg", C["great"] + Vector((0, 10, 0)), 140)
game("b-phone-140-cove-reef.jpg", (C["cove"] + C["reef"]) / 2 + Vector((0, 10, 0)), 140, res=(1560, 720))
for yaw in (90, 180, 270):
    game("b-fort-yaw%d.jpg" % yaw, C["great"], 140, res=(1200, 800), yaw=yaw)
# board LOD (<= 1,000 triangles) against the full island, at the start distance
full = [o for o in bpy.data.objects if o.name.startswith("Island_") and not o.name.endswith("_LOD_board")]
lods = [o for o in bpy.data.objects if o.name.endswith("_LOD_board")]
game("b-600-full.jpg", (-15, 10, 0), 600)
for o in full:
    o.hide_render = True
for o in lods:
    o.hide_render = False
game("b-600-board-lod.jpg", (-15, 10, 0), 600)
free("b-home-board-lod-close.jpg", C["home"] + Vector((1.5 * 22, -2.1 * 22, 1.3 * 22)), C["home"] + Vector((0, 0, 2)), 40)
