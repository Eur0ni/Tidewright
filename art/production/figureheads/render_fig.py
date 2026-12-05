"""Checks and photographs one figurehead on the approved ship (read only: never saves the ship or the figurehead).

  blender -b ../../../prototypes/blender-ship/tidewright_ship.blend --factory-startup --python render_fig.py -- \
      plain-bow/plain_bow.blend plain-bow/renders

- Places the figurehead on ATT_Figurehead (its origin and the approved 25 deg turn).
- Clearance: exact triangle overlap (BVH) against every LOD0 part of the ship. Rigging, spars, sails, iron and
  fittings must be 0. The stem (Hull_Trim / Hull) is meant to hold it, so that overlap is reported as "seated".
- Renders (Workbench clay): isolated front, side, three-quarter and wireframe; installed close-up; the full ship;
  optionally a close-up of one detail (detail=x,y,z,size after the two paths).
"""
import bpy, bmesh, json, math, os, sys
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

ARGS = sys.argv[sys.argv.index("--") + 1:]
FIG_BLEND, OUT = os.path.abspath(ARGS[0]), os.path.abspath(ARGS[1])
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
mount = bpy.data.objects["ATT_Figurehead"].matrix_world.copy()

with bpy.data.libraries.load(FIG_BLEND, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n.startswith("Figurehead_") and n.endswith("_LOD0")]
fig = dst.objects[0]
scene.collection.objects.link(fig)
fig.matrix_world = mount
dg = bpy.context.evaluated_depsgraph_get()
dg.update()

ship_parts = [o for o in bpy.data.collections["LOD0"].all_objects if o.type == "MESH"]


def world_bvh(o):
    """BVH in WORLD space (BVHTree.FromObject works in the object's own frame, and the figurehead's frame is the
    mount's, so the trees must be built from world-space vertices to be compared)."""
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    verts = [o.matrix_world @ v.co for v in me.vertices]
    polys = [list(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys)


fig_bvh = world_bvh(fig)
report = {"figurehead": fig.name, "triangles": sum(len(p.vertices) - 2 for p in fig.data.polygons), "clear": {}}
fig_centres = [fig.matrix_world @ p.center for p in fig.data.polygons]
report["contacts"] = {}
for o in ship_parts:
    pairs = fig_bvh.overlap(world_bvh(o))
    report["clear"][o.name] = len(pairs)
    if pairs and o.name not in ("Hull_Trim_LOD0", "Hull_LOD0"):
        pts = [fig_centres[a] for a, _ in pairs]
        report["contacts"][o.name] = [round(sum(p[i] for p in pts) / len(pts), 3) for i in range(3)]
SEAT = ("Hull_Trim_LOD0", "Hull_LOD0")
blocking = {k: v for k, v in report["clear"].items() if v and k not in SEAT}
report["seated_in_stem_tris"] = sum(report["clear"].get(k, 0) for k in SEAT)
report["blocking"] = blocking
report["verdict"] = "CLEAR" if not blocking else "TOUCHES " + ", ".join(blocking)

# bounding box in the world, and how far below the bowsprit / behind the bobstay it stays
ws = [fig.matrix_world @ v.co for v in fig.data.vertices]
lo = Vector([min(w[i] for w in ws) for i in range(3)])
hi = Vector([max(w[i] for w in ws) for i in range(3)])
report["size_m"] = [round(v, 2) for v in hi - lo]
report["size_studs"] = [round(v * 0.4261, 2) for v in hi - lo]
with open(os.path.join(OUT, "check.json"), "w") as f:
    json.dump(report, f, indent=1)
print("CHECK", json.dumps(report))

# ---------------------------------------------------------------- renders
for o in ship_parts:
    o.color = (0.60, 0.58, 0.55, 1)
fig.color = (0.80, 0.66, 0.46, 1)
for c in bpy.data.collections:
    if c.name in ("LOD1", "LOD2", "LOD2_Roblox"):
        c.hide_render = True
wire = fig.copy()
wire.data = fig.data.copy()
scene.collection.objects.link(wire)
m = wire.modifiers.new("W", "WIREFRAME")
m.thickness = 0.004
m.use_replace = True
wire.color = (0.10, 0.10, 0.12, 1)

scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light = "STUDIO"
sh.color_type = "OBJECT"
sh.show_cavity = True
sh.cavity_type = "BOTH"
sh.show_object_outline = True
scene.display.render_aa = "8"
if scene.world is None:
    scene.world = bpy.data.worlds.new("W")
scene.world.color = (0.93, 0.92, 0.89)
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 90
scene.view_settings.view_transform = "Standard"
cd = bpy.data.cameras.new("C")
cam = bpy.data.objects.new("C", cd)
scene.collection.objects.link(cam)
scene.camera = cam
centre = (lo + hi) / 2
size = max((hi - lo).y, (hi - lo).z, (hi - lo).x) * 1.35


def shoot(name, eye, target, ortho=None, lens=60, res=(1200, 1200), ship=True, wired=False):
    for o in ship_parts:
        o.hide_render = not ship
    fig.hide_render = wired
    wire.hide_render = not wired
    if wired:
        fig.hide_render = False
    scene.render.resolution_x, scene.render.resolution_y = res
    if ortho:
        cd.type, cd.ortho_scale = "ORTHO", ortho
    else:
        cd.type, cd.lens = "PERSP", lens
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("WROTE", name)


c = centre
shoot("1-front.jpg", (c.x, c.y - 20, c.z), c, ortho=size, ship=False)
shoot("2-side.jpg", (c.x + 20, c.y, c.z), c, ortho=size, ship=False)
shoot("3-three-quarter.jpg", (c.x + 2.6 * size, c.y - 2.4 * size, c.z + 1.2 * size), c, lens=60, ship=False)
shoot("4-wire.jpg", (c.x + 2.6 * size, c.y - 2.4 * size, c.z + 1.2 * size), c, lens=60, ship=False, wired=True)
shoot("5-installed-close.jpg", (c.x + 3.4, c.y - 3.2, c.z + 0.9), (c.x, c.y + 0.5, c.z - 0.2), lens=45, res=(1600, 1000))
shoot("6-full-ship.jpg", (24, -42, 14), (0, -6, 9), lens=45, res=(1600, 1000))
for a in ARGS[2:]:                       # optional close-up of a detail: detail=x,y,z,ortho size (world metres)
    if a.startswith("detail="):
        x, y, z, s = (float(v) for v in a[7:].split(","))
        d = Vector((x, y, z))
        shoot("7-detail-front.jpg", (d.x, d.y - 20, d.z), d, ortho=s, ship=False)
        shoot("8-detail-three-quarter.jpg", d + Vector((1.5 * s, -1.9 * s, 0.4 * s)), d, lens=60, ship=False)
