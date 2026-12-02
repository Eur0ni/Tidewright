"""Stage B pictures of one lantern with its materials, isolated and fitted on the approved, textured ship (Cycles).
Read only: the ship file is never saved; the lantern .blend is not changed.

  blender -b ../../../prototypes/blender-ship/tidewright_ship.blend --factory-startup --python texture_lanterns.py -- \
      <name> <out_dir> [shots=front,34,detail,afternoon,dusk] [samples=64] [blend=<path>]

Materials come from art/production/tools/matlib.py (one recipe per metal, shared by every lantern). The flame is an
emissive teardrop with one small warm point light (restrained, see README: lighting strategy).
"""
import bpy, os, sys, math
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import matlib as ML
import shipscene as SS

A = sys.argv[sys.argv.index("--") + 1:]
NAME, OUT = A[0], os.path.abspath(A[1])
OPT = dict(a.split("=", 1) for a in A[2:] if "=" in a)
SHOTS = OPT.get("shots", "front,34,detail,afternoon,dusk").split(",")
SAMPLES = int(OPT.get("samples", 64))
PCT = int(OPT.get("pct", 100))                      # resolution percentage (a cheap test frame: pct=40)
TAG = OPT.get("tag", "")
SRC = OPT.get("blend", os.path.join(HERE, NAME, "%s_lantern.blend" % NAME))
os.makedirs(OUT, exist_ok=True)

# per design: frame metal, second metal, glass tint, frost, flame strength (how each lantern keeps its identity)
SCHEME = {
    "brass":      dict(frame="aged_brass", trim="aged_brass", glass="#f2ead8", frost=0.0, soot=0.3),
    "sea-green":  dict(frame="bronze", trim="bronze", glass="#4f9a74", frost=0.02, soot=0.2),
    "harbor-red": dict(frame="tarnished_copper", trim="aged_brass", glass="#b0281c", frost=0.0, soot=0.2),
    "moonlight":  dict(frame="pewter", trim="pewter", glass="#c8dcf0", frost=0.32, soot=0.12),
    "storm":      dict(frame="storm_iron", trim="storm_iron", glass="#dfe8dc", frost=0.0, soot=0.35),
    "twin":       dict(frame="polished_brass", trim="polished_brass", glass="#f0ece4", frost=0.3, soot=0.15),
}
S = SCHEME[NAME]

scene = bpy.context.scene
SS.relink()
SS.lod0_only()
mount = bpy.data.objects["ATT_Lantern_Stern"].matrix_world.copy()
for o in bpy.data.objects:
    if "Cosmetic_Lantern" in o.name:
        o.hide_render = True
with bpy.data.libraries.load(SRC, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if (n.startswith("Lantern_") and n.endswith("_LOD0")) or n.startswith("GLOW_")]
lan = next(o for o in dst.objects if o.name.startswith("Lantern_"))
scene.collection.objects.link(lan)
lan.matrix_world = mount
glows = [mount @ o.location for o in dst.objects if o.name.startswith("GLOW_")]

mats = {"Frame": ML.metal("L_Frame", S["frame"], scale=1.0), "Trim": ML.metal("L_Trim", S["trim"], scale=1.0),
        "Glass": ML.glass("L_Glass", S["glass"], S["frost"], S["soot"]), "Bracket": ML.metal("L_Bracket", "worn_iron"),
        "Lamp": ML.metal("L_Lamp", "aged_brass", patina=0.2), "Wick": ML.wick("L_Wick")}
for i, m in enumerate(lan.data.materials):
    base = m.name.split(".")[0]
    if base in mats:
        lan.data.materials[i] = mats[base]

# flames: an emissive teardrop over each wick, with a small warm light (not seen by diffuse rays: no noise)
fmat = ML.flame("L_Flame", 14.0)
flames, lights = [], []
for g in glows:
    me = bpy.data.meshes.new("Flame")
    prof = [(0.0, -0.035), (0.010, -0.028), (0.016, -0.012), (0.014, 0.012), (0.008, 0.032), (0.0, 0.05)]
    verts, faces, n = [], [], 12
    for r, z in prof:
        for k in range(n):
            a = 2 * math.pi * k / n
            verts.append((r * math.cos(a), r * math.sin(a), z))
    for j in range(len(prof) - 1):
        for k in range(n):
            a0, a1 = j * n + k, j * n + (k + 1) % n
            faces.append((a0, a1, a1 + n, a0 + n))
    me.from_pydata(verts, [], faces)
    me.materials.append(fmat)
    f = bpy.data.objects.new("Flame", me)
    f.location = g
    f.scale = (1.3,) * 3
    f.visible_diffuse = False
    f.visible_shadow = False
    scene.collection.objects.link(f)
    flames.append(f)
    ld = bpy.data.lights.new("LampFlame", "POINT")
    ld.energy, ld.color, ld.shadow_soft_size = 9.0, (1.0, 0.62, 0.32), 0.02
    lo = bpy.data.objects.new("LampFlame", ld)
    lo.location = g + Vector((0, 0, 0.01))
    scene.collection.objects.link(lo)
    lights.append(lo)

dg = bpy.context.evaluated_depsgraph_get()
ws = [lan.matrix_world @ v.co for v in lan.data.vertices]
lo_ = Vector([min(w[i] for w in ws) for i in range(3)])
hi_ = Vector([max(w[i] for w in ws) for i in range(3)])
gl = [lan.matrix_world @ v.co for p in lan.data.polygons if lan.data.materials[p.material_index].name.startswith("L_Glass")
      for v in [lan.data.vertices[i] for i in p.vertices]]
glo = Vector([min(w[i] for w in gl) for i in range(3)])
ghi = Vector([max(w[i] for w in gl) for i in range(3)])
gc = (glo + ghi) / 2
ship = [o for o in SS.ship_objects() if "Cosmetic_Lantern" not in o.name]   # the placeholder lantern stays hidden
sea = SS.water()

cd = bpy.data.cameras.new("C")
cam = bpy.data.objects.new("C", cd)
scene.collection.objects.link(cam)
scene.camera = cam


def shoot(name, eye, target, lens, res, show_ship, light, exposure=0.0, flame_power=9.0, dof=None):
    for o in ship:
        o.hide_render = not show_ship
    sea.hide_render = not show_ship
    for l in lights:
        l.data.energy = flame_power
    ML.cycles(scene, SAMPLES, res, exposure)
    scene.render.resolution_percentage = PCT
    light()
    cd.lens = lens
    cd.clip_start = 0.02
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    if dof:
        cd.dof.use_dof, cd.dof.focus_distance, cd.dof.aperture_fstop = True, (Vector(target) - Vector(eye)).length, dof
    else:
        cd.dof.use_dof = False
    scene.render.filepath = os.path.join(OUT, TAG + name)
    bpy.ops.render.render(write_still=True)
    print("WROTE", TAG + name)


c = (lo_ + hi_) / 2
size = max((hi_ - lo_).x, (hi_ - lo_).y, (hi_ - lo_).z)
lc = Vector((gc.x, gc.y, (glo.z + hi_.z) / 2))          # the lantern itself (not its bracket)
lh = hi_.z - glo.z + 0.25
studio = lambda: ML.studio(scene, lc, max(lh, 0.8))
m = mount.translation
if "front" in SHOTS and NAME.startswith("twin"):         # the whole 4.3 m fitting, not just its middle
    shoot("t1-front.jpg", c + Vector((0.3, 6.2, 0.5)), c, 50, (1400, 900), False, lambda: ML.studio(scene, c, 2.2))
elif "front" in SHOTS:
    shoot("t1-front.jpg", lc + Vector((0.22 * lh, 2.6 * lh, 0.3 * lh)), lc, 70, (1000, 1200), False, studio)
if "34" in SHOTS:
    tgt = c if NAME == "twin" else lc
    d = (1.0 if NAME != "twin" else 1.9) * max(lh, 0.9)
    shoot("t2-three-quarter.jpg", tgt + Vector((2.2 * d, 2.4 * d, 1.1 * d)), tgt, 60, (1200, 1200), False, studio)
if "detail" in SHOTS:
    r = (ghi.y - glo.y) / 2
    tgt = Vector((gc.x + 0.12, ghi.y, glo.z + 0.04))
    shoot("t3-detail.jpg", tgt + Vector((0.75, 1.55, 0.55)), tgt + Vector((0, 0, 0.12)), 85, (1000, 750), False, studio, dof=8.0)
if "afternoon" in SHOTS:
    wide = 1.0 if NAME != "twin" else 1.7
    shoot("t4-installed-afternoon.jpg", m + Vector((3.2 * wide + 1.5, 5.2 * wide + 1.2, 0.9)),
          m + Vector((0, 0.4, -0.55)), 50, (1280, 800), True, lambda: ML.late_afternoon(scene, 30.0, 16.0))
if "dusk" in SHOTS:
    wide = 1.0 if NAME != "twin" else 1.7
    shoot("t5-installed-dusk.jpg", m + Vector((2.6 * wide + 1.5, 5.8 * wide + 1.2, 0.5)),
          m + Vector((0, 0.4, -0.6)), 50, (1280, 800), True, lambda: ML.dusk(scene), exposure=1.0, flame_power=40.0)
