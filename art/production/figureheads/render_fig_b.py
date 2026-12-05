"""Stage B pictures of one figurehead (Cycles, 5 Dec): isolated in neutral daylight (for judging colour and wear),
installed on the approved ship's bow in the late-afternoon harbor light, and the three LODs side by side. Read only:
nothing is saved.

  blender -b ../lanterns/bow_scene.blend --factory-startup --python render_fig_b.py -- \
      <dir>/<key>_stageb.blend <out_dir> [shots=iso34,isoside,isofront,bow,bowfar,lods] [samples=48] [pct=80]

bow_scene.blend is the approved ship cut down to its bow (lanterns/make_stern_scene.py bow), textures relinked.
"""
import bpy, os, sys, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import matlib as ML

A = sys.argv[sys.argv.index("--") + 1:]
FIG, OUT = os.path.abspath(A[0]), os.path.abspath(A[1])
OPT = dict(a.split("=", 1) for a in A[2:] if "=" in a)
SHOTS = OPT.get("shots", "iso34,isoside,isofront,bow,bowfar,lods").split(",")
SAMPLES = int(OPT.get("samples", 48))
PCT = int(OPT.get("pct", 80))
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
mount = bpy.data.objects["ATT_Figurehead"].matrix_world.copy()
for o in list(sc.objects):
    if o.name.startswith("Figurehead_"):                  # anything already on the bow
        bpy.data.objects.remove(o)
ship = [o for o in sc.objects if o.type == "MESH"]
with bpy.data.libraries.load(FIG, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n.startswith("Figurehead_") and n[-5:-1] == "_LOD"]
lods = {o.name[-4:]: o for o in dst.objects}
for o in lods.values():
    sc.collection.objects.link(o)
    o.matrix_world = mount
fig = lods["LOD0"]
bpy.context.view_layer.update()
pts = [fig.matrix_world @ v.co for v in fig.data.vertices]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
c = (lo + hi) / 2
size = max(hi - lo)
cd = bpy.data.cameras.new("C")
cd.clip_start, cd.clip_end = 0.05, 2000
cam = bpy.data.objects.new("C", cd)
sc.collection.objects.link(cam)
sc.camera = cam
neutral = lambda: ML.neutral_day(sc, 220.0, 50.0)
late = lambda: ML.late_afternoon(sc, 235.0, 16.0)


def shoot(name, eye, target, lens, light, with_ship, show=("LOD0",), res=(1280, 800)):
    ML.cycles(sc, SAMPLES, res)
    sc.render.resolution_percentage = PCT
    sc.cycles.texture_limit_render = "OFF"            # judge the game maps at their real size
    light()
    for o in ship:
        o.hide_render = not with_ship
    for k, o in lods.items():
        o.hide_render = k not in show
    cd.lens = lens
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("WROTE", name)


s = size
if "iso34" in SHOTS:
    shoot("b1-neutral-three-quarter.jpg", c + Vector((1.5 * s, -1.9 * s, 0.35 * s)), c, 50, neutral, False)
if "isoside" in SHOTS:
    shoot("b2-neutral-side.jpg", c + Vector((3.0 * s, 0.0, 0.1 * s)), c, 50, neutral, False)
if "isofront" in SHOTS:
    shoot("b3-neutral-front.jpg", c + Vector((0.0, -3.0 * s, 0.25 * s)), c, 50, neutral, False)
if "bow" in SHOTS:
    shoot("b4-afternoon-on-the-bow.jpg", c + Vector((2.4, -3.6, 0.5)), c + Vector((0, 0.6, -0.1)), 35, late, True)
if "bowfar" in SHOTS:                                  # harbor distance, about 18 m (51 studs)
    shoot("b5-afternoon-18m.jpg", c + Vector((9.0, -15.0, 2.5)), c + Vector((0, 3.0, 0.0)), 50, late, True, ("LOD1",))
if "lods" in SHOTS:
    for i, k in enumerate(("LOD0", "LOD1", "LOD2")):
        lods[k].matrix_world = mount.copy()
        lods[k].matrix_world.translation += Vector((0.0, (i - 1) * 1.15 * s, 0.0))
    # (4.2 s cut the outer two off: the row is about 3.3 s long, the 50 mm lens sees 0.72 x the distance)
    shoot("b6-lods-side.jpg", c + Vector((5.8 * s, 0.0, 0.15 * s)), c, 50, neutral, False, ("LOD0", "LOD1", "LOD2"))
