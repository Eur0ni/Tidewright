"""Board v5 renders (kit v6 islands composed for the gameplay camera; Cycles look-dev, NOT Roblox screenshots).
The game's strategy camera from StrategyCamera.luau: 52 degrees down, vertical FOV 50, yaw from the seat's home; the
start view looks at 0.6 x the home's position from 600 studs; closest zoom 140. Seat 4 (home H4 at the bottom of the
screen) unless the shot says otherwise. Phone shots: landscape 19.5:9, the default phone HUD's framing (the same focus).
LOD per island, as the game would pick it: LOD1 within 300 studs of the camera, LOD2 beyond (decision C; the game
module adds hysteresis). Forts: only the islands built in the demo state (FORTS_BUILT in build_board_v5).
  blender -b board/board_v5.blend --factory-startup --python render_board_v5.py -- board/renders_v5 shot=<name> [samples=24] [pct=100]
Shots: overhead, start-600, mid-300, closest-140, phone-600, phone-140, seat1-600, home, cove, great, reef, ship.
Light: neutral daylight (sun 48 degrees up), the board's readability light.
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
LOD_SWITCH = 300.0
IDS = sorted(o.name[:-5] for o in bpy.data.objects if o.name.endswith("_LOD1") and o.type == "EMPTY")
for name in ("Board_LOD1", "Forts_LOD1", "Board_LOD2", "Forts_LOD2"):
    bpy.data.collections[name].hide_render = False


def isl(iid):                                     # the island's Map.luau position (its LOD1 empty)
    return bpy.data.objects[iid + "_LOD1"].location.copy()


def pick_lods(eye, force=None):
    """Per island: LOD1 within LOD_SWITCH of the camera, else LOD2; forts only where built. Returns the LOD1 count."""
    n1 = 0
    for iid in IDS:
        lv = force or (1 if (eye - isl(iid)).length < LOD_SWITCH else 2)
        n1 += lv == 1
        for level in (1, 2):
            for ch in bpy.data.objects["%s_LOD%d" % (iid, level)].children:
                ch.hide_render = level != lv or ("_Fort_" in ch.name and not ch.get("built", False))
    return n1


def render(name, res, eye, force=None):
    n1 = pick_lods(eye, force)
    ML.cycles(sc, SAMPLES, res)
    ML.neutral_day(sc, 215.0, 48.0)
    sc.render.resolution_percentage = PCT
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("WROTE", name, "islands at LOD1:", n1)


def game(name, focus, studs, res=(1600, 900), seat=4):
    """StrategyCamera: back = (sin yaw, 0, cos yaw) in Roblox with yaw = atan2(home.x, home.z): the camera stands on
    the seat's home side; in Blender that side is the home's own direction."""
    cd.type, cd.sensor_fit, cd.angle = "PERSP", "VERTICAL", math.radians(50)
    back = isl("H%d" % seat).normalized()
    eye = Vector(focus) + back * (math.cos(PITCH) * studs) + Vector((0, 0, math.sin(PITCH) * studs))
    cam.location = eye
    cam.rotation_euler = (Vector(focus) - eye).to_track_quat("-Z", "Y").to_euler()
    render(name, res, eye)


def free(name, eye, target, lens=35, res=(1600, 900)):
    cd.type, cd.sensor_fit, cd.lens = "PERSP", "AUTO", lens
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    render(name, res, Vector(eye), force=1)


def toward(iid, d, up, aside=0.0):
    """An eye on the side the island's harbor faces (from the manifest rotation), d out, up high, aside along."""
    rot = bpy.data.objects[iid + "_LOD1"].rotation_euler.z
    face = rot - math.pi / 2
    out = Vector((math.cos(face), math.sin(face), 0))
    side = Vector((-out.y, out.x, 0))
    return isl(iid) + out * d + side * aside + Vector((0, 0, up))


def ship_shot():
    b = bpy.data.objects["Berth_H4"]
    h = b.rotation_euler.z
    out, along = Vector((math.cos(h), math.sin(h), 0)), Vector((-math.sin(h), math.cos(h), 0))
    free("12-ship-at-harbor.jpg", b.location + out * 22 + along * 16 + Vector((0, 0, 14)), b.location - out * 9 + Vector((0, 0, 3.0)), lens=35)


H4 = isl("H4")
START = H4 * 0.6
shots = {
    "start-600": lambda: game("02-start-600.jpg", START, 600),
    "mid-300": lambda: game("03-mid-300.jpg", H4 * 0.78, 300),
    "closest-140": lambda: game("04-closest-140.jpg", H4 + Vector((0, 8, 0)), 140),
    "phone-600": lambda: game("05-phone-600.jpg", START, 600, res=(1950, 900)),
    "phone-140": lambda: game("06-phone-140.jpg", H4 + Vector((0, 8, 0)), 140, res=(1950, 900)),
    "seat1-600": lambda: game("07-seat1-start-600.jpg", isl("H1") * 0.6, 600, seat=1),
    "home": lambda: free("08-home-H4.jpg", toward("H4", 44, 30, 26), isl("H4") + Vector((0, 0, 3)), lens=40),
    "cove": lambda: free("09-cove-C3-fort.jpg", toward("C3", 34, 22, -22), isl("C3") + Vector((0, 0, 2)), lens=40),
    "great": lambda: free("10-great-G2-fort.jpg", toward("G2", 42, 28, 24), isl("G2") + Vector((0, 0, 3)), lens=40),
    "reef": lambda: free("11-reef-R5-fort.jpg", toward("R5", 30, 18, -20), isl("R5") + Vector((0, 0, 1.5)), lens=40),
    "ship": lambda: ship_shot(),
}
if SHOT == "overhead":
    cd.type, cd.ortho_scale = "ORTHO", 760
    cam.location, cam.rotation_euler = (0, 0, 1500), (0, 0, 0)
    render("01-overhead.jpg", (1400, 1400), cam.location, force=2)
elif SHOT in shots:
    shots[SHOT]()
else:
    raise SystemExit("unknown shot " + SHOT)
