"""Clay renders of a harbor composition proposal (Blender Workbench previews, NOT Roblox screenshots).
  blender -b composed/A/harbor_A.blend --factory-startup --python render_compose.py -- composed/A/renders
Views: plan with the walks drawn, spawn camera at 17 and 20 studs (the same camera as render_harbor.py: 3.5 m
behind and 2.9 m above the player, vertical FOV 70, looking out to sea), player eye, from the sea, elevated
overview, the captains' area, the Chandler's corner, the ship berth, the lighthouse viewpoint.
"""
import bpy, bmesh, os, sys, math, json
from mathutils import Vector
A = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(A[0])
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
facts = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), "layout-facts.json")))
P = {k: Vector((v[0], v[1], 0)) for k, v in facts["proposed_gameplay_m"].items()}
CLAY = {"Stone": (0.70, 0.67, 0.62, 1), "Dressed": (0.80, 0.78, 0.73, 1), "Roof": (0.36, 0.38, 0.42, 1),
        "Timber": (0.46, 0.38, 0.31, 1), "Glass": (0.20, 0.23, 0.26, 1), "Iron": (0.2, 0.2, 0.21, 1), "Clay": (0.62, 0.40, 0.31, 1),
        "Plaster": (0.86, 0.84, 0.79, 1), "Cloth": (0.84, 0.79, 0.67, 1), "Ground": (0.58, 0.57, 0.53, 1),
        "Shutter": (0.36, 0.45, 0.52, 1), "Door": (0.40, 0.30, 0.22, 1), "WinFrame": (0.82, 0.80, 0.74, 1),
        "Brass": (0.72, 0.58, 0.30, 1), "Plant": (0.34, 0.44, 0.28, 1), "SeaMat": (0.29, 0.40, 0.45, 1)}
for m in bpy.data.materials:
    if m.name.split(".")[0] in CLAY:
        m.diffuse_color = CLAY[m.name.split(".")[0]]
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type, sh.show_cavity, sh.show_shadows, sh.shadow_intensity = "STUDIO", "MATERIAL", True, True, 0.45
sh.cavity_type = "SCREEN"     # world cavity smears big walls at this distance
sc.display.light_direction = (0.35, -0.6, 0.72)
sc.display.render_aa = "8"
sc.world = sc.world or bpy.data.worlds.new("W")
sc.world.color = (0.74, 0.79, 0.84)
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 88
sc.view_settings.view_transform = "Standard"
cd = bpy.data.cameras.new("C")
cd.clip_end = 3000
cam = bpy.data.objects.new("C", cd)
sc.collection.objects.link(cam)
sc.camera = cam


def shoot(name, eye, target, lens=35, ortho=None, fov=None, res=(1280, 720)):
    if ortho:
        cd.type, cd.ortho_scale = "ORTHO", ortho
    elif fov:
        cd.type, cd.sensor_fit, cd.angle = "PERSP", "VERTICAL", math.radians(fov)
    else:
        cd.type, cd.sensor_fit, cd.lens = "PERSP", "AUTO", lens
    sc.render.resolution_x, sc.render.resolution_y = res
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("WROTE", name)


# the walks, drawn on the plan only (bright tubes just above the ground)
s20, s17 = P["spawn_20"], P["spawn_17"]
walk_m = bpy.data.materials.new("Walk")
walk_m.diffuse_color = (0.85, 0.22, 0.12, 1)
bm = bmesh.new()
for key in ("table", "chandler_stall", "fish_stall", "gangway_on_quay"):
    a, b = s20 + Vector((0, 0, 0.6)), P[key] + Vector((0, 0, 0.6))
    d = b - a
    n = Vector((-d.y, d.x, 0)).normalized() * 0.18
    vs = [bm.verts.new(p) for p in (a - n, b - n, b + n, a + n)]
    bm.faces.new(vs)
me = bpy.data.meshes.new("Walks")
bm.to_mesh(me)
me.materials.append(walk_m)
walks = bpy.data.objects.new("Walks", me)
sc.collection.objects.link(walks)
xs = [v[0] for v in facts["proposed_gameplay_m"].values()]
cx = (min(xs) + max(xs)) / 2 + 4
shoot("c01-plan-walks.jpg", (cx, 4, 300), (cx, 4.01, 0), ortho=92, res=(1280, 880))
walks.hide_render = True
for dist, s in ((20, s20), (17, s17)):
    shoot("c02-spawn-camera-%dstuds.jpg" % dist, s + Vector((0, 3.5, 2.9)), s + Vector((0, -10, 0.6)), fov=70)
shoot("c03-player-eye.jpg", s20 + Vector((0.0, -0.4, 1.6)), s20 + Vector((-3, -12, 1.2)), fov=70)
shoot("c04-from-the-sea.jpg", (cx, -82, 15), (cx - 2, 8, 6), lens=35)
shoot("c05-elevated.jpg", (cx + 40, -52, 40), (cx - 2, 4, 0), lens=30)
t = P["table"]
shoot("c06-captains-area.jpg", t + Vector((8, -10, 4.5)), t + Vector((0, 0, 1.2)), lens=30)
ch = P["chandler_stall"]
shoot("c07-chandler-corner.jpg", ch + Vector((-6, -9, 2.6)), ch + Vector((1.5, 3.0, 2.0)), lens=28)
g = P["gangway_on_quay"]
shoot("c08-ship-berth.jpg", g + Vector((14, -24, 8)), g + Vector((-4, 4, 3)), lens=30)
shoot("c09-lighthouse-view.jpg", (cx + 58, -36, 10), (cx + 18, 12, 8), lens=35)
shoot("c10-from-the-lane.jpg", (cx - 4, 22, 6.5), (cx - 4, -6, 1.5), fov=60)
