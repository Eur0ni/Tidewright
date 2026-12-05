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
recipe=baked (3 Dec evening): run on <name>_baked.blend from bake/apply_bakes.py; the baked game texture sets are kept
as they are (no recipes) and LOD1 is hidden, so the same cameras compare the bake with the procedural original.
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
# palettes, the slot -> recipe table and the plinth finder live in harbor_materials.py (shared with dress_layout.py)
sys.path.insert(0, HERE)
import harbor_materials as HM
PALETTES = HM.PALETTES
P = PALETTES[PAL]
sc = bpy.context.scene
V2 = RECIPE == "v2"
made = {}
obs = [o for o in sc.objects if o.type == "MESH"]
main = [o for o in obs if not o.name.startswith("ScalePlayer")]
find_footing = HM.find_footing


BAKED = RECIPE == "baked"
if BAKED:                                         # the game sets: keep them, show LOD0 only
    for o in obs:
        if o.name.endswith("_LOD1"):
            o.hide_render = True
    main = [o for o in main if not o.name.endswith("_LOD1")]
FOOT = find_footing(main) if V2 else None
MATS = HM.recipes(PAL, "v2" if BAKED else RECIPE, FOOT)
if BAKED:
    MATS = {k: v for k, v in MATS.items() if k == "Ground"}
print("FOOTING", FOOT)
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
    if BAKED:                                      # judge the game textures at their real size (1024)
        sc.cycles.texture_limit_render = "OFF"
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
