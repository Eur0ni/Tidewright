"""Review renders of the assembled spawn harbor greybox (Blender Workbench previews, NOT Roblox screenshots).
  blender -b assembled/spawn_harbor_greybox.blend --factory-startup --python render_harbor.py -- assembled/renders [tag]
"""
import bpy, os, sys, math, json
from mathutils import Vector
A = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(A[0])
TAG = A[1] if len(A) > 1 else ""
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
facts = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), "harbor-facts.json")))
P = {k: Vector((v[0], v[1], 0)) for k, v in facts["gameplay_points_m"].items()}
CLAY = {"Stone": (0.70, 0.67, 0.62, 1), "Dressed": (0.80, 0.78, 0.73, 1), "Roof": (0.36, 0.38, 0.42, 1),
        "Timber": (0.46, 0.38, 0.31, 1), "Glass": (0.20, 0.23, 0.26, 1), "Iron": (0.2, 0.2, 0.21, 1), "Clay": (0.62, 0.40, 0.31, 1),
        "Plaster": (0.86, 0.84, 0.79, 1), "Cloth": (0.84, 0.79, 0.67, 1), "Ground": (0.56, 0.55, 0.51, 1), "Sea": (0.29, 0.40, 0.45, 1)}
for m in bpy.data.materials:
    if m.name.split(".")[0] in CLAY:
        m.diffuse_color = CLAY[m.name.split(".")[0]]
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type, sh.show_cavity, sh.show_shadows, sh.shadow_intensity = "STUDIO", "MATERIAL", True, True, 0.45
sh.cavity_type = "WORLD"
sc.display.light_direction = (0.35, -0.6, 0.72)
sc.display.render_aa = "8"
sc.world = sc.world or bpy.data.worlds.new("W")
sc.world.color = (0.74, 0.79, 0.84)
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 88
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = 1600, 900
cd = bpy.data.cameras.new("C")
cd.clip_end = 3000
cam = bpy.data.objects.new("C", cd)
sc.collection.objects.link(cam)
sc.camera = cam


def shoot(name, eye, target, lens=35, ortho=None, fov=None):
    if ortho:
        cd.type, cd.ortho_scale = "ORTHO", ortho
    elif fov:
        cd.type, cd.sensor_fit, cd.angle = "PERSP", "VERTICAL", math.radians(fov)
    else:
        cd.type, cd.sensor_fit, cd.lens = "PERSP", "AUTO", lens
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, TAG + name)
    bpy.ops.render.render(write_still=True)


s, t, ch, fi, shp = P["spawn"], P["table"], P["chandler"], P["fish"], P["ship_centre"]
shoot("01-overhead.jpg", (6, 5, 200), (6, 5.01, 0), ortho=112)
shoot("02-spawn-camera.jpg", s + Vector((0, 3.5, 2.9)), s + Vector((0, -10, 0.6)), fov=70)
shoot("03-from-the-sea.jpg", (6, -78, 16), (4, 6, 6), lens=35)
shoot("04-player-arrival.jpg", s + Vector((0.0, -0.4, 1.6)), s + Vector((-3, -12, 1.2)), fov=70)
shoot("04b-player-street.jpg", s + Vector((-6, -2.0, 1.6)), s + Vector((2, 7, 4.5)), fov=70)
shoot("05-captains-table.jpg", t + Vector((7, -9, 4.5)), t + Vector((0, 0, 1.0)), lens=30)
shoot("06-chandler.jpg", ch + Vector((5, -8, 2.6)), ch + Vector((0, 0.5, 1.3)), lens=30)
shoot("07-ship-and-quay.jpg", shp + Vector((24, -30, 9)), shp + Vector((4, 0, 2)), lens=32)
shoot("08-lighthouse-skyline.jpg", (70, -38, 9), (28, 14, 8), lens=35)
shoot("09-circulation.jpg", (42, -48, 38), (3, 2, 0), lens=30)
shoot("10-overview-ship-scale.jpg", (-62, -58, 34), (2, 0, 2), lens=32)
