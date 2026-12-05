"""Checks and photographs one lantern on the approved ship (read only: never saves the ship or the lantern).

  blender -b ../../../prototypes/blender-ship/tidewright_ship.blend --factory-startup --python render_lantern.py -- \
      brass/brass_lantern.blend brass/renders

- Places the lantern on ATT_Lantern_Stern (the placeholder stern lantern is hidden and left out of the checks).
- Clearance: exact triangle overlap (BVH, world space) against every other LOD0 part of the ship. The clamps hold the
  taffrail rail (Hull_Trim), reported as "seated"; everything else must be 0.
- Renders (Workbench, clay with the glass see-through): isolated aft view (the sheet's FRONT), side, three-quarter
  and wireframe; installed close-up; the stern from the quarter.
"""
import bpy, json, math, os, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ARGS = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = os.path.abspath(ARGS[0]), os.path.abspath(ARGS[1])
GLASS = tuple(float(v) for v in ARGS[2].split(",")) if len(ARGS) > 2 else (0.80, 0.86, 0.88, 0.32)
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
mount = bpy.data.objects["ATT_Lantern_Stern"].matrix_world.copy()
with bpy.data.libraries.load(SRC, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n.startswith("Lantern_") and n.endswith("_LOD0")]
lan = dst.objects[0]
scene.collection.objects.link(lan)
lan.matrix_world = mount
dg = bpy.context.evaluated_depsgraph_get()
dg.update()
ship_parts = [o for o in bpy.data.collections["LOD0"].all_objects if o.type == "MESH" and "Cosmetic_Lantern" not in o.name]
for o in bpy.data.objects:
    if "Cosmetic_Lantern" in o.name:
        o.hide_render = True


def world_bvh(o):
    ev = o.evaluated_get(dg)
    me = ev.to_mesh()
    verts = [o.matrix_world @ v.co for v in me.vertices]
    polys = [list(p.vertices) for p in me.polygons]
    ev.to_mesh_clear()
    return BVHTree.FromPolygons(verts, polys)


lb = world_bvh(lan)
centres = [lan.matrix_world @ p.center for p in lan.data.polygons]
rep = {"lantern": lan.name, "triangles": sum(len(p.vertices) - 2 for p in lan.data.polygons), "clear": {}, "contacts": {}}
SEAT = ("Hull_Trim_LOD0",)
for o in ship_parts:
    pairs = lb.overlap(world_bvh(o))
    rep["clear"][o.name] = len(pairs)
    if pairs and o.name not in SEAT:
        pts = [centres[a] for a, _ in pairs]
        rep["contacts"][o.name] = [round(sum(p[i] for p in pts) / len(pts), 3) for i in range(3)]
blocking = {k: v for k, v in rep["clear"].items() if v and k not in SEAT}
rep["seated_on_rail_tris"] = sum(rep["clear"].get(k, 0) for k in SEAT)
rep["blocking"] = blocking
rep["verdict"] = "CLEAR" if not blocking else "TOUCHES " + ", ".join(blocking)
ws = [lan.matrix_world @ v.co for v in lan.data.vertices]
lo = Vector([min(w[i] for w in ws) for i in range(3)])
hi = Vector([max(w[i] for w in ws) for i in range(3)])
rep["size_m"] = [round(v, 2) for v in hi - lo]
rep["size_studs"] = [round(v * 0.4261, 2) for v in hi - lo]
with open(os.path.join(OUT, "check.json"), "w") as f:
    json.dump(rep, f, indent=1)
print("CHECK", json.dumps(rep))

# ---------------------------------------------------------------- renders
CLAY = {"Frame": (0.80, 0.66, 0.46, 1), "Trim": (0.90, 0.80, 0.56, 1), "Glass": GLASS, "Bracket": (0.34, 0.34, 0.36, 1),
        "Lamp": (0.70, 0.60, 0.45, 1), "Wick": (0.95, 0.94, 0.90, 1)}
for m in lan.data.materials:
    base = m.name.split(".")[0]
    if base in CLAY:
        m.diffuse_color = CLAY[base]
grey = bpy.data.materials.new("ShipClay")
grey.diffuse_color = (0.60, 0.58, 0.55, 1)
for o in bpy.data.objects:
    if o.type == "MESH" and o is not lan:
        o.data.materials.clear()
        o.data.materials.append(grey)
for c in bpy.data.collections:
    if c.name in ("LOD1", "LOD2", "LOD2_Roblox"):
        c.hide_render = True
wire = lan.copy()
wire.data = lan.data.copy()
scene.collection.objects.link(wire)
md = wire.modifiers.new("W", "WIREFRAME")
md.thickness, md.use_replace = 0.0025, True
wmat = bpy.data.materials.new("Wire")
wmat.diffuse_color = (0.10, 0.10, 0.12, 1)
wire.data.materials.clear()
wire.data.materials.append(wmat)

scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light, sh.color_type = "STUDIO", "MATERIAL"
sh.show_cavity, sh.cavity_type, sh.show_object_outline = True, "BOTH", True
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
c = (lo + hi) / 2
size = max((hi - lo).x, (hi - lo).y, (hi - lo).z) * 1.15


def shoot(name, eye, target, ortho=None, lens=60, res=(1200, 1200), ship=True, wired=False):
    for o in ship_parts:
        o.hide_render = not ship
    lan.hide_render = False
    wire.hide_render = not wired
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


shoot("1-front.jpg", (c.x, c.y + 20, c.z), c, ortho=size, ship=False)               # from aft = the sheet's FRONT
shoot("2-side.jpg", (c.x + 20, c.y, c.z), c, ortho=size, ship=False)
q = (c.x + 1.9 * size, c.y + 2.2 * size, c.z + 0.9 * size)
shoot("3-three-quarter.jpg", q, c, lens=60, ship=False)
shoot("4-wire.jpg", q, c, lens=60, ship=False, wired=True)
m = mount.translation
wide = max((hi - lo).x, 1.2)
shoot("5-installed-close.jpg", (c.x + 1.6 * wide + 1.2, c.y + 2.4 * wide + 1.5, c.z + 1.1), (c.x, c.y - 0.3, c.z - 0.15),
      lens=40, res=(1600, 1000))
shoot("6-stern.jpg", (m.x + 9.5, m.y + 11.0, m.z + 4.0), (m.x, m.y - 2.5, m.z - 1.0), lens=35, res=(1600, 1000))
