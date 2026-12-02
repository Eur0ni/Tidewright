"""Stage B stills of one animated banner (Cycles): the cloth up close in neutral light, and flying from the main
truck of the approved, textured ship in the late-afternoon light, at one frame of the wind loop. Read only.
  blender -b ../../../prototypes/blender-ship/tidewright_ship.blend --factory-startup --python banner_ship_stills.py -- \
      <name> <out_dir> [frame=15] [samples=40]
Also checks, at every 4th frame of the loop, that the cloth stays clear of the ship (stays, sails, spars): triangle
overlap against every LOD0 part except the truck the staff stands on.
"""
import bpy, os, sys, math, json
from mathutils import Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import matlib as ML
import shipscene as SS

A = sys.argv[sys.argv.index("--") + 1:]
NAME, OUT = A[0], os.path.abspath(A[1])
OPT = dict(a.split("=", 1) for a in A[2:] if "=" in a)
FRAME, SAMPLES = int(OPT.get("frame", 15)), int(OPT.get("samples", 40))
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
SS.relink()
SS.lod0_only()
mount = bpy.data.objects["ATT_Banner"].matrix_world.copy()
src = os.path.join(HERE, NAME, "%s_banner_stageb.blend" % NAME)
with bpy.data.libraries.load(src, link=False) as (s, d):
    d.objects = [n for n in s.objects if n.startswith("Banner_")]
ban = next(o for o in d.objects if o.type == "MESH")
rig = next(o for o in d.objects if o.type == "ARMATURE")
for o in (ban, rig):
    sc.collection.objects.link(o)
rig.matrix_world = mount
for img in bpy.data.images:                        # the baked textures sit next to the stage B file
    if img.filepath and not os.path.exists(bpy.path.abspath(img.filepath)):
        p = os.path.join(HERE, NAME, "tex", os.path.basename(img.filepath.replace("\\", "/")))
        if os.path.exists(p):
            img.filepath = p
            img.reload()
ship = SS.ship_objects()
# clearance over the loop
dg = bpy.context.evaluated_depsgraph_get()
trees = []
for o in ship:
    me = o.evaluated_get(dg).to_mesh()
    trees.append((o.name, BVHTree.FromPolygons([o.matrix_world @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons])))
    o.evaluated_get(dg).to_mesh_clear()
gi = [i for i, m in enumerate(ban.data.materials) if m and m.name.startswith("Banner_Cloth")]
hits = {}
for f in range(0, 60, 4):
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = ban.evaluated_get(dg)
    me = ev.to_mesh()
    polys = [list(p.vertices) for p in me.polygons if p.material_index in gi]
    t = BVHTree.FromPolygons([ev.matrix_world @ v.co for v in me.vertices], polys)
    for nm, tr in trees:
        n = len(t.overlap(tr))
        if n:
            hits.setdefault(nm, []).append(f)
    ev.to_mesh_clear()
rep = {"banner": NAME, "cloth_touches_ship_at_frames": hits, "verdict": "CLEAR" if not hits else "TOUCHES"}
print("CHECK", json.dumps(rep))
with open(os.path.join(OUT, "loop-clearance.json"), "w") as fh:
    json.dump(rep, fh, indent=1)
sc.frame_set(FRAME)
sea = SS.water(z=-500.0)                           # the sea is far below the masthead: keep it out of view
cd = bpy.data.cameras.new("C")
cd.clip_end = 2000
cam = bpy.data.objects.new("C", cd)
sc.collection.objects.link(cam)
sc.camera = cam
dg = bpy.context.evaluated_depsgraph_get()
ev = ban.evaluated_get(dg)
me = ev.to_mesh()
ws = [ev.matrix_world @ v.co for v in me.vertices]
ev.to_mesh_clear()
lo = Vector([min(w[i] for w in ws) for i in range(3)])
hi = Vector([max(w[i] for w in ws) for i in range(3)])
c = (lo + hi) / 2
size = max(hi - lo)


def shoot(name, eye, target, lens, light, res, show_ship=True, exposure=0.0):
    for o in ship:
        o.hide_render = not show_ship
    sea.hide_render = not show_ship
    ML.cycles(sc, SAMPLES, res, exposure)
    light()
    cd.lens = lens
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("WROTE", name)


shoot("s1-cloth-neutral.jpg", c + Vector((size * 1.25, size * 0.25, size * 0.12)), c, 50,
      lambda: ML.studio(sc, c, size * 0.6), (1280, 820), show_ship=False)
m = mount.translation
shoot("s2-masthead-afternoon.jpg", m + Vector((9.0, 1.5, 1.8)), m + Vector((0, -2.2, 0.4)), 35,
      lambda: ML.late_afternoon(sc, 20.0, 16.0), (1280, 820))
# (the full-ship view comes from the clay set: this scene holds only the rigging above 16 m)
