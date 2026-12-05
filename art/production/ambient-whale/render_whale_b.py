"""Stage B pictures of the living whale (Cycles, 5 Dec): its skin in neutral daylight (for judging colour, wrinkles
and scars), the head close up, the whale surfacing in the bay in the late-afternoon light, and the three LODs. Read
only: nothing is saved.

  blender -b ambient_whale_stageb.blend --factory-startup --python render_whale_b.py -- <out_dir> \
      [shots=iso34,side,head,bay,lods] [samples=48] [pct=80]

ambient_whale_stageb.blend comes from ../figureheads/stage_b.py ambient-whale (LOD0/1/2 with the baked game maps).
"""
import bpy, os, sys, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import matlib as ML
import shipscene as SS

A = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(A[0])
OPT = dict(a.split("=", 1) for a in A[1:] if "=" in a)
SHOTS = OPT.get("shots", "iso34,side,head,bay,lods").split(",")
SAMPLES = int(OPT.get("samples", 48))
PCT = int(OPT.get("pct", 80))
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
lods = {o.name[-4:]: o for o in sc.objects if o.type == "MESH" and o.name.startswith("AmbientWhale_LOD")}
fig = lods["LOD0"]
cd = bpy.data.cameras.new("C")
cd.clip_start, cd.clip_end = 0.05, 3000
cam = bpy.data.objects.new("C", cd)
sc.collection.objects.link(cam)
sc.camera = cam
sea = None


def place(show, offsets=None):
    for k, o in lods.items():
        o.hide_render = k not in show
        o.location = Vector((0, 0, 0)) + (offsets or {}).get(k, Vector((0, 0, 0)))


def shoot(name, eye, target, lens, light, res=(1280, 800)):
    ML.cycles(sc, SAMPLES, res)
    sc.render.resolution_percentage = PCT
    sc.cycles.texture_limit_render = "OFF"            # judge the game maps at their real size
    light()
    cd.lens = lens
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("WROTE", name)


neutral = lambda: ML.neutral_day(sc, 215.0, 48.0)
late = lambda: ML.late_afternoon(sc, 235.0, 16.0)
C = Vector((0, 1.0, 0))                               # middle of the body (origin is 6.5 m behind the snout)
if "iso34" in SHOTS:
    place(("LOD0",))
    shoot("w1-neutral-three-quarter.jpg", C + Vector((13.0, -15.0, 6.0)), C + Vector((0, 0, -0.2)), 50, neutral)
if "side" in SHOTS:
    place(("LOD0",))
    shoot("w2-neutral-side.jpg", C + Vector((30.0, 0.0, 1.0)), C, 50, neutral)
if "head" in SHOTS:
    place(("LOD0",))
    shoot("w3-neutral-head.jpg", Vector((5.2, -10.8, 1.6)), Vector((0.3, -4.6, -0.1)), 50, neutral)
if "bay" in SHOTS:                                    # surfacing: about a third of the body above the water
    place(("LOD0",))
    sea = SS.water(600.0, 0.62)
    shoot("w4-afternoon-surfacing.jpg", Vector((15.0, -20.0, 3.4)), Vector((0, 0.5, 0.8)), 45, late)
    bpy.data.objects.remove(sea)
if "lods" in SHOTS:                                   # stacked, seen from the whale's left side
    place(("LOD0", "LOD1", "LOD2"), {"LOD0": Vector((0, 0, 3.6)), "LOD1": Vector((0, 0, 0)), "LOD2": Vector((0, 0, -3.6))})
    shoot("w5-lods-side.jpg", C + Vector((32.0, 0.0, 0.0)), C, 50, neutral)
