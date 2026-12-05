"""Renders of the island kit v6: each island without and with a constructed fort, from the game's closest zoom
(140 studs, LOD1, the strategy camera: 52 degrees down; an enlarged crop of its view, vertical FOV 24 of 50), close views of the four forts on their
foundations (LOD0), and the great port without its old permanent fort. Cycles look-dev in the board colour direction,
NOT Roblox screenshots; one shot per run (memory-guarded jobs).

  blender -b kit_v6/kit_v6.blend --factory-startup --python render_kit_v6.py -- kit_v6/preview shot=<name> [samples=24] [pct=100]
Shots: <kind>-without, <kind>-with (kind = home, great, cove, reef), fort-<kind>, great, lineup-300.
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
FORT = {"home": Vector((4.0, 8.8, 0)), "great": Vector((8.5, 7.0, 0)), "cove": Vector((-8.4, -4.6, 0)), "reef": Vector((3.4, -1.2, 0))}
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


def lods(level, forts):
    for i in range(3):
        bpy.data.collections["LOD%d" % i].hide_render = i != level
        bpy.data.collections["Forts_LOD%d" % i].hide_render = not (forts and i == level)


def render(name, res):
    ML.cycles(sc, SAMPLES, res)
    ML.neutral_day(sc, 215.0, 48.0)
    sc.render.resolution_percentage = PCT
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("WROTE", name)


def game(name, focus, studs, res=(1600, 900), fov=50):
    """The strategy camera at this zoom; fov < 50 = an enlarged crop of the same view (same eye, same perspective)."""
    cd.type, cd.sensor_fit, cd.angle = "PERSP", "VERTICAL", math.radians(fov)
    eye = Vector(focus) + Vector((0, -math.cos(PITCH) * studs, math.sin(PITCH) * studs))
    cam.location = eye
    cam.rotation_euler = (Vector(focus) - eye).to_track_quat("-Z", "Y").to_euler()
    render(name, res)


def free(name, eye, target, lens=40, res=(1600, 900)):
    cd.type, cd.sensor_fit, cd.lens = "PERSP", "AUTO", lens
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    render(name, res)


FOCUS = {"home": Vector((0, 4, 0)), "great": Vector((0, 3, 0)), "cove": Vector((0, 2, 0)), "reef": Vector((0, 1, 0))}
CLOSE = {                                   # eye offset from the fort, target height: from the side the foundation shows
    "home": (Vector((10, -26, 15)), 10.0), "great": (Vector((13, -26, 17)), 8.0),
    "cove": (Vector((-17, -18, 11)), 2.6), "reef": (Vector((17, -19, 11)), 3.4)}
shots = {"lineup-300": lambda: (lods(1, False), game("n13-lineup-300-lod1.jpg", (-15, 4, 0), 300)),
         "great": lambda: (lods(0, False), free("n14-great-no-fort.jpg", OFF["great"] + Vector((-30, -40, 25)), OFF["great"] + Vector((1, 0, 2.5))))}
for k, (kind, num) in enumerate((("home", 1), ("great", 3), ("cove", 5), ("reef", 7))):
    shots[kind + "-without"] = (lambda kind=kind, num=num: (lods(1, False), game("n%02d-%s-without-fort.jpg" % (num, kind), OFF[kind] + FOCUS[kind], 140, fov=24)))
    shots[kind + "-with"] = (lambda kind=kind, num=num: (lods(1, True), game("n%02d-%s-with-fort.jpg" % (num + 1, kind), OFF[kind] + FOCUS[kind], 140, fov=24)))
    shots["fort-" + kind] = (lambda kind=kind, k=k: (lods(0, True), free("n%02d-fort-%s.jpg" % (9 + k, kind),
                             OFF[kind] + FORT[kind] + CLOSE[kind][0], OFF[kind] + FORT[kind] + Vector((0, 0, CLOSE[kind][1])), lens=38)))
if SHOT in shots:
    shots[SHOT]()
else:
    raise SystemExit("unknown shot " + SHOT)
