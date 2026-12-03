"""Stage B material pictures of one approved harbor building (Cycles). Read only: the building .blend is not saved.

  blender -b <name>/<name>.blend --factory-startup --python texture_harbor.py -- <out_dir> [palette=<name>]
          [shots=n34,ndetail,a34,astreet,aroof] [samples=48] [recipe=v1|v2] [pct=100]

Every slot gets its recipe from art/production/tools/matlib.py (one shared harbor library):
  Stone coastal stone in courses | Dressed dressed stone | Roof aged slate | Timber dark structural timber
  Shutter painted, weathered plank | Door worn painted door | WinFrame painted frames | Iron worn iron
  Brass aged brass | Glass old crown glass | Clay terracotta pots | Plaster lime render | Cloth canvas
  Ground cobbles | Plant flower boxes
Palettes vary the paint and a limewash so a row of houses is not one colour (the eye-level painting: blue, green,
red and cream shutters on warm grey stone).
recipe=v2 (3 Dec, after the Q3 review): random rubble walls instead of coursed blocks (v1 read as ashlar), chalky
paint with grain, cracks and bare silvered wood showing through, and windows with a room and curtains behind the glass.
Shots: n = neutral daylight (for judging colour), a = late afternoon (the intended harbor light).
"""
import bpy, os, sys, math, time
T_START = time.time()
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import matlib as ML
from mathutils import Vector

A = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(A[0])
OPT = dict(a.split("=", 1) for a in A[1:] if "=" in a)
SHOTS = OPT.get("shots", "n34,ndetail,a34,astreet").split(",")
SAMPLES = int(OPT.get("samples", 48))
PAL = OPT.get("palette", "blue")
RECIPE = OPT.get("recipe", "v1")
PCT = int(OPT.get("pct", 100))
os.makedirs(OUT, exist_ok=True)
PALETTES = {
    "blue": dict(shutter="#3d5e7a", door="#2f4a3a", frame="#d9d3c4", wash=None),
    "green": dict(shutter="#3e5e44", door="#6a2a22", frame="#d9d3c4", wash=None),
    "red": dict(shutter="#7a2e26", door="#33465e", frame="#e0dacb", wash="#d8cfbd"),
    "cream": dict(shutter="#c9bfa6", door="#4a3524", frame="#e2dccd", wash="#e0d6c2"),
}
P = PALETTES[PAL]
sc = bpy.context.scene


def glass(name):
    g = ML.N(name)
    p = g.coords("Object")
    wob = g.noise(p, 3.0, 2.0, 0.5)
    g.set(color=ML.srgb("#141a1e"), rough=g.add(0.04, g.mul(wob, 0.06)), metal=0.0, spec=0.6)
    return g.mat


def plants(name):
    g = ML.N(name)
    p = g.coords("Object")
    v = g.voronoi(p, 40.0, out="Distance")
    flower = g.ss(0.25, 0.1, v)
    col = g.cmix(ML.srgb("#3c5a2a"), ML.srgb("#5e7a34"), g.noise(p, 12.0, 3.0, 0.5))
    col = g.cmix(col, ML.srgb("#b8486a"), g.mul(flower, g.ss(0.5, 0.6, g.noise(p, 5.0, 2.0, 0.5))))
    col = g.cmix(col, ML.srgb("#e8e0c8"), g.mul(flower, g.ss(0.6, 0.5, g.noise(p, 5.0, 2.0, 0.5))))
    g.set(color=col, rough=0.8, normal=g.bump(g.noise(p, 30.0, 3.0, 0.5), 0.6, 0.02))
    return g.mat


V2 = RECIPE == "v2"
MATS = {
    "Stone": lambda: ML.rubble_wall("H_Stone", wash=P["wash"]) if V2 else ML.stone_wall("H_Stone", "coastal", wash=P["wash"]),
    "Dressed": lambda: ML.dressed_stone("H_Dressed"),
    "Roof": lambda: ML.slate("H_Roof"),
    "Timber": lambda: ML.timber("H_Timber", "dark_structural", coords="UV", weather=0.3),
    "Shutter": lambda: ML.painted_wood("H_Shutter", P["shutter"], "door_oak", wear=0.3, style=RECIPE),
    "Door": lambda: ML.painted_wood("H_Door", P["door"], "door_oak", wear=0.4, style=RECIPE),
    "WinFrame": lambda: ML.painted_wood("H_WinFrame", P["frame"], "door_oak", wear=0.22, style=RECIPE),
    "Iron": lambda: ML.metal("H_Iron", "worn_iron"),
    "Brass": lambda: ML.metal("H_Brass", "aged_brass"),
    "Glass": lambda: ML.window_glass("H_Glass") if V2 else glass("H_Glass"),
    "Clay": lambda: ML.plaster("H_Clay", "#9a5a3c"),
    "Plaster": lambda: ML.plaster("H_Plaster"),
    "Cloth": lambda: ML.canvas("H_Cloth"),
    "Ground": lambda: ML.cobbles("H_Ground", space="Object"),
    "Plant": lambda: plants("H_Plant"),
}
made = {}
obs = [o for o in sc.objects if o.type == "MESH"]
main = [o for o in obs if not o.name.startswith("ScalePlayer")]
for o in obs:
    if o.name.startswith("ScalePlayer"):
        o.hide_render = True
for o in main:
    for i, m in enumerate(o.data.materials):
        if m is None:
            continue
        base = m.name.split(".")[0]
        if base in MATS:
            if base not in made:
                made[base] = MATS[base]()
            o.data.materials[i] = made[base]
pts = [o.matrix_world @ v.co for o in main for v in o.data.vertices]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
c = (lo + hi) / 2
size = max(hi - lo)
# cobbled ground round the building
me = bpy.data.meshes.new("Paving")
s = size * 3
me.from_pydata([(c.x - s, c.y - s, -0.004), (c.x + s, c.y - s, -0.004), (c.x + s, c.y + s, -0.004), (c.x - s, c.y + s, -0.004)], [], [(0, 1, 2, 3)])
pv = bpy.data.objects.new("Paving", me)
sc.collection.objects.link(pv)
me.materials.append(made.get("Ground") or ML.cobbles("H_Ground"))
cd = bpy.data.cameras.new("C")
cd.clip_end = 3000
cam = bpy.data.objects.new("C", cd)
sc.collection.objects.link(cam)
sc.camera = cam


def shoot(name, eye, target, lens, light, res=(1280, 800), exposure=0.0):
    ML.cycles(sc, SAMPLES, res, exposure)
    sc.render.resolution_percentage = PCT
    light()
    cd.lens = lens
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, name)
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    print("WROTE", name, "render %.1f s (%.1f s since Blender opened the script)" % (time.time() - t0, time.time() - T_START))


d = size
neutral = lambda: ML.neutral_day(sc, 220.0, 50.0)
late = lambda: ML.late_afternoon(sc, 235.0, 16.0)
if "n34" in SHOTS:
    shoot("m1-neutral-three-quarter.jpg", (c.x - 1.15 * d, lo.y - 1.5 * d, c.z + 0.55 * d), (c.x, c.y, c.z * 0.85), 35, neutral)
if "ndetail" in SHOTS:
    # the front door and the window beside it, at a person's distance
    shoot("m2-neutral-door-detail.jpg", (lo.x + 3.3, -3.9, 1.7), (lo.x + 2.5, 0.3, 1.55), 40, neutral)
if "a34" in SHOTS:
    shoot("m3-afternoon-three-quarter.jpg", (c.x + 1.2 * d, lo.y - 1.45 * d, c.z + 0.45 * d), (c.x, c.y, c.z * 0.85), 35, late)
if "astreet" in SHOTS:
    shoot("m4-afternoon-street.jpg", (c.x - 0.6 * d, lo.y - 1.0 * d, 1.6), (c.x, c.y, c.z * 0.7), 24, late)
if "aroof" in SHOTS:
    shoot("m5-afternoon-roof.jpg", (c.x + 0.7 * d, lo.y - 0.6 * d, hi.z + 0.25 * d), (c.x, c.y + 0.2 * d, hi.z * 0.8), 35, late)
if "nwin" in SHOTS:
    # the ground-floor window right of the door, slightly from the side so the reveal and the glass depth show
    shoot("m6-neutral-window.jpg", (c.x + 0.6, lo.y - 3.2, 1.75), (c.x + 1.7, lo.y + 0.6, 1.55), 40, neutral)
