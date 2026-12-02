"""Board greybox renders with the game's strategy camera (pitch 52 deg, vertical FOV 50; start 600 studs, closest 140;
LOD switch ~225-265). Blender Workbench previews, NOT Roblox screenshots.
  blender -b board/board_greybox.blend --factory-startup --python render_board.py -- board/renders [tag]
"""
import bpy, os, sys, math
from mathutils import Vector
A = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(A[0])
TAG = A[1] if len(A) > 1 else ""
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type, sh.show_cavity, sh.show_shadows, sh.shadow_intensity = "STUDIO", "MATERIAL", True, True, 0.4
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


def isl(iid):
    o = bpy.data.objects["Island_" + iid]
    vs = [v.co for v in o.data.vertices]
    return sum(vs, Vector()) / len(vs) * Vector((1, 1, 0)).to_3d() if False else Vector((sum(v.x for v in vs) / len(vs), sum(v.y for v in vs) / len(vs), 0))


def game(name, focus, studs, res=(1600, 900), yaw=0.0):
    """The strategy camera: `studs` from the focus, 52 deg down, vertical FOV 50, looking north (+Y) by default."""
    cd.type, cd.sensor_fit, cd.angle = "PERSP", "VERTICAL", math.radians(50)
    back = Vector((math.sin(yaw), -math.cos(yaw), 0))
    eye = Vector(focus) + back * (math.cos(PITCH) * studs) + Vector((0, 0, math.sin(PITCH) * studs))
    cam.location = eye
    cam.rotation_euler = (Vector(focus) - eye).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = os.path.join(OUT, TAG + name)
    bpy.ops.render.render(write_still=True)


def free(name, eye, target, lens=35, res=(1600, 900)):
    cd.type, cd.sensor_fit, cd.lens = "PERSP", "AUTO", lens
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = os.path.join(OUT, TAG + name)
    bpy.ops.render.render(write_still=True)


cd.type, cd.ortho_scale = "ORTHO", 760
cam.location, cam.rotation_euler = (0, 0, 1500), (0, 0, 0)
sc.render.resolution_x, sc.render.resolution_y = 1400, 1400
sc.render.filepath = os.path.join(OUT, TAG + "01-overhead.jpg")
bpy.ops.render.render(write_still=True)
H4, C3, G2, R5, G1 = isl("H4"), isl("C3"), isl("G2"), isl("R5"), isl("G1")
game("02-start-600.jpg", (0, -40, 0), 600)
game("03-mid-300.jpg", (H4 + Vector((0, 120, 0))), 300)
game("04-closest-140.jpg", H4 + Vector((0, 30, 0)), 140)
free("05-home-harbor.jpg", H4 + Vector((38, -46, 30)), H4 + Vector((0, 4, 3)), lens=40)
free("06-neutral-cove.jpg", C3 + Vector((-30, -34, 22)), C3 + Vector((0, 0, 2)), lens=40)
free("07-great-port.jpg", G1 + Vector((32, -40, 28)), G1 + Vector((0, 0, 3)), lens=40)
free("08-fortified.jpg", G2 + Vector((30, -36, 26)), G2 + Vector((0, 0, 3)), lens=40)
free("09-ship-scale.jpg", H4 + Vector((22, 8, 9)), H4 + Vector((0, 34, 2)), lens=35)
game("10-phone-600.jpg", (0, -40, 0), 600, res=(1950, 900))
game("11-phone-140.jpg", H4 + Vector((0, 30, 0)), 140, res=(1950, 900))
free("12-reef.jpg", R5 + Vector((24, -28, 18)), R5 + Vector((0, 0, 1)), lens=40)
