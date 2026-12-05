"""Board v4 (kit v5 islands on the 21-island board; Cycles look-dev, NOT Roblox screenshots). The cameras are board
v3's, unchanged: the game's strategy camera (52 deg down, vertical FOV
50; start 600 studs, closest 140) and close views of each island kind, one shot per run (memory-guarded jobs).
  blender -b board/board_v3.blend --factory-startup --python render_board_v3.py -- board/renders_v3 shot=<name> [samples=24] [pct=100]
Shots: overhead, start-600, mid-300, closest-140, home, cove, great, fort, reef, phone-600, phone-140, ship.
LOD per shot (a proposal for the switch distance, to be checked in Roblox): LOD1 up to the 300-stud view, LOD2 at
600 and the overhead. Forts: only G2 shows its fort walls (forts are built in the game).
Light: neutral daylight (sun 48 degrees up), the board's readability light rather than the harbor's late afternoon.
"""
import bpy, os, sys, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import matlib as ML
A = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(A[0])
OPT = dict(a.split("=", 1) for a in A[1:] if "=" in a)
SHOT = OPT["shot"]
SAMPLES = int(OPT.get("samples", 24))
PCT = int(OPT.get("pct", 100))
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
cd = bpy.data.cameras.new("C")
cd.clip_end = 5000
cam = bpy.data.objects.new("C", cd)
sc.collection.objects.link(cam)
sc.camera = cam
PITCH = math.radians(52)


def isl(iid):                                     # the island's Map.luau position (its LOD1 empty)
    return bpy.data.objects[iid + "_LOD1"].location.copy()


def lods(level):
    for name, lv in (("Board_LOD1", 1), ("Forts_LOD1", 1), ("Board_LOD2", 2), ("Forts_LOD2", 2)):
        bpy.data.collections[name].hide_render = lv != level


def render(name, res):
    ML.cycles(sc, SAMPLES, res)
    ML.neutral_day(sc, 215.0, 48.0)
    sc.render.resolution_percentage = PCT
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("WROTE", name)


def game(name, focus, studs, res=(1600, 900), yaw=0.0):
    cd.type, cd.sensor_fit, cd.angle = "PERSP", "VERTICAL", math.radians(50)
    back = Vector((math.sin(yaw), -math.cos(yaw), 0))
    eye = Vector(focus) + back * (math.cos(PITCH) * studs) + Vector((0, 0, math.sin(PITCH) * studs))
    cam.location = eye
    cam.rotation_euler = (Vector(focus) - eye).to_track_quat("-Z", "Y").to_euler()
    render(name, res)


def free(name, eye, target, lens=35, res=(1600, 900)):
    cd.type, cd.sensor_fit, cd.lens = "PERSP", "AUTO", lens
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    render(name, res)


def ship_shot():
    """From the island side, three-quarter, onto the H4 ship at its berth (Berth_H4 from build_board_v3)."""
    b = bpy.data.objects["Berth_H4"]
    h = b.rotation_euler.z
    out, along = Vector((math.cos(h), math.sin(h), 0)), Vector((-math.sin(h), math.cos(h), 0))
    free("09-ship-scale.jpg", b.location - out * 8 + along * 27 + Vector((0, 0, 11)), b.location + Vector((0, 0, 5.0)), lens=35)


H4, C3, G2, R5, G1 = isl("H4"), isl("C3"), isl("G2"), isl("R5"), isl("G1")
lods(1)
if SHOT == "overhead":
    lods(2)
    cd.type, cd.ortho_scale = "ORTHO", 760
    cam.location, cam.rotation_euler = (0, 0, 1500), (0, 0, 0)
    render("01-overhead.jpg", (1400, 1400))
shots = {
    "start-600": lambda: (lods(2), game("02-start-600.jpg", (0, -40, 0), 600)),
    "mid-300": lambda: game("03-mid-300.jpg", H4 + Vector((0, 120, 0)), 300),
    "closest-140": lambda: game("04-closest-140.jpg", H4 + Vector((0, 30, 0)), 140),
    "home": lambda: free("05-home-harbor.jpg", H4 + Vector((38, -46, 30)), H4 + Vector((0, 4, 3)), lens=40),
    "cove": lambda: free("06-neutral-cove.jpg", C3 + Vector((-30, -34, 22)), C3 + Vector((0, 0, 2)), lens=40),
    "great": lambda: free("07-great-port.jpg", G1 + Vector((32, -40, 28)), G1 + Vector((0, 0, 3)), lens=40),
    "fort": lambda: free("08-fortified.jpg", G2 + Vector((30, -36, 26)), G2 + Vector((0, 0, 3)), lens=40),
    "ship": lambda: ship_shot(),
    "phone-600": lambda: (lods(2), game("10-phone-600.jpg", (0, -40, 0), 600, res=(1950, 900))),
    "phone-140": lambda: game("11-phone-140.jpg", H4 + Vector((0, 30, 0)), 140, res=(1950, 900)),
    "reef": lambda: free("12-reef.jpg", R5 + Vector((24, -28, 18)), R5 + Vector((0, 0, 1)), lens=40),
}
if SHOT in shots:
    shots[SHOT]()
