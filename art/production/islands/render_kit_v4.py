"""Renders of the island kit v4 (Cycles look-dev in the board v3 colour direction, NOT Roblox screenshots), one shot
per run (memory-guarded jobs). The game's strategy camera: 52 degrees down, vertical FOV 50, closest 140 studs,
start 600; harbors face the camera (south).

  blender -b kit_v4/kit_v4.blend --factory-startup --python render_kit_v4.py -- kit_v4/renders shot=<name> [samples=24] [pct=100]
Shots: lineup-300, home-140, great-140, cove-140, reef-140, home, great, cove, reef, fort, overhead, board-600.
Neutral daylight (the board's readability light), the moodier v4 sea.
"""
import bpy, os, sys, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import matlib as ML
import board_materials_v4 as BM4

A = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(A[0])
OPT = dict(a.split("=", 1) for a in A[1:] if "=" in a)
SHOT = OPT["shot"]
SAMPLES = int(OPT.get("samples", 24))
PCT = int(OPT.get("pct", 100))
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
OFF = {"home": Vector((-110, 0, 0)), "great": Vector((-40, 0, 0)), "cove": Vector((25, 0, 0)), "reef": Vector((80, 0, 0))}
PITCH = math.radians(52)

me = bpy.data.meshes.new("Sea")
me.from_pydata([(-2400, -2400, 0), (2400, -2400, 0), (2400, 2400, 0), (-2400, 2400, 0)], [], [(0, 1, 2, 3)])   # past the 600-stud view
me.materials.append(BM4.sea("Sea_v4"))
sea = bpy.data.objects.new("Sea", me)
sc.collection.objects.link(sea)
cd = bpy.data.cameras.new("C")
cd.clip_end = 5000
cam = bpy.data.objects.new("C", cd)
sc.collection.objects.link(cam)
sc.camera = cam


def lods(board):
    bpy.data.collections["LOD0"].hide_render = board
    bpy.data.collections["LODB"].hide_render = not board


def render(name, res):
    ML.cycles(sc, SAMPLES, res)
    ML.neutral_day(sc, 215.0, 48.0)
    sc.render.resolution_percentage = PCT
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("WROTE", name)


def game(name, focus, studs, res=(1600, 900)):
    cd.type, cd.sensor_fit, cd.angle = "PERSP", "VERTICAL", math.radians(50)
    eye = Vector(focus) + Vector((0, -math.cos(PITCH) * studs, math.sin(PITCH) * studs))
    cam.location = eye
    cam.rotation_euler = (Vector(focus) - eye).to_track_quat("-Z", "Y").to_euler()
    render(name, res)


def free(name, eye, target, lens=40, res=(1600, 900)):
    cd.type, cd.sensor_fit, cd.lens = "PERSP", "AUTO", lens
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    render(name, res)


lods(False)
H, G, C, R = OFF["home"], OFF["great"], OFF["cove"], OFF["reef"]
shots = {
    "lineup-300": lambda: game("k01-lineup-300.jpg", (-15, 4, 0), 300),
    "home-140": lambda: game("k02-home-140.jpg", H + Vector((0, 4, 0)), 140),
    "great-140": lambda: game("k03-great-140.jpg", G + Vector((0, 3, 0)), 140),
    "cove-140": lambda: game("k04-cove-140.jpg", C + Vector((0, 2, 0)), 140),
    "reef-140": lambda: game("k05-reef-140.jpg", R + Vector((0, 1, 0)), 140),
    "home": lambda: free("k06-home.jpg", H + Vector((30, -44, 26)), H + Vector((0, 0, 2.5))),
    "great": lambda: free("k07-great.jpg", G + Vector((-30, -40, 25)), G + Vector((1, 0, 2.5))),
    "cove": lambda: free("k08-cove.jpg", C + Vector((20, -30, 17)), C + Vector((0, 0, 1.5))),
    "reef": lambda: free("k09-reef.jpg", R + Vector((-22, -26, 14)), R + Vector((1, 0, 0.8))),
    "fort": lambda: free("k10-fort.jpg", G + Vector((-6, -16, 15)), G + Vector((7.6, 6.0, 3.5)), lens=45),
    "board-600": lambda: (lods(True), game("k12-board-lod-600.jpg", (-15, 4, 0), 600)),
}
if SHOT == "overhead":
    cd.type, cd.ortho_scale = "ORTHO", 260
    cam.location, cam.rotation_euler = (-15, 0, 800), (0, 0, 0)
    render("k11-overhead.jpg", (2000, 560))
elif SHOT in shots:
    shots[SHOT]()
else:
    raise SystemExit("unknown shot " + SHOT)
