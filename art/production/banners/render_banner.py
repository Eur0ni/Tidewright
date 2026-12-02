"""Checks and photographs one banner on the approved ship (read only).
  blender -b ../../../prototypes/blender-ship/tidewright_ship.blend --factory-startup --python render_banner.py -- \
      anchor/anchor_banner.blend anchor/renders
Hides the placeholder Cosmetic_Banner; the captain pennant (fore truck) stays and must stay clear.
"""
import bpy, json, os, sys
from mathutils import Vector
from mathutils.bvhtree import BVHTree

A = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = os.path.abspath(A[0]), os.path.abspath(A[1])
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
mount = bpy.data.objects["ATT_Banner"].matrix_world.copy()
with bpy.data.libraries.load(SRC, link=False) as (src, dst):
    dst.objects = [n for n in src.objects if n.startswith("Banner_") and n.endswith("_LOD0")]
ban = dst.objects[0]
scene.collection.objects.link(ban)
ban.matrix_world = mount
dg = bpy.context.evaluated_depsgraph_get()
dg.update()
for o in bpy.data.objects:
    if "Cosmetic_Banner" in o.name:
        o.hide_render = True
parts = [o for o in bpy.data.collections["LOD0"].all_objects if o.type == "MESH" and "Cosmetic_Banner" not in o.name]


def bvh(o):
    me = o.evaluated_get(dg).to_mesh()
    t = BVHTree.FromPolygons([o.matrix_world @ v.co for v in me.vertices], [list(p.vertices) for p in me.polygons])
    o.evaluated_get(dg).to_mesh_clear()
    return t


bb = bvh(ban)
rep = {"banner": ban.name, "triangles": sum(len(p.vertices) - 2 for p in ban.data.polygons), "touch": {}}
for o in parts:
    n = len(bb.overlap(bvh(o)))
    if n:
        rep["touch"][o.name] = n
SEAT = ("Spars_LOD0",)        # the staff's cap sits on the mast's truck
rep["blocking"] = {k: v for k, v in rep["touch"].items() if k not in SEAT}
rep["verdict"] = "CLEAR" if not rep["blocking"] else "TOUCHES " + ", ".join(rep["blocking"])
ws = [ban.matrix_world @ v.co for v in ban.data.vertices]
lo = Vector([min(w[i] for w in ws) for i in range(3)])
hi = Vector([max(w[i] for w in ws) for i in range(3)])
rep["size_m"] = [round(v, 2) for v in hi - lo]
with open(os.path.join(OUT, "check.json"), "w") as f:
    json.dump(rep, f, indent=1)
print("CHECK", json.dumps(rep))

CLAY = {"Glass": (0.83, 0.79, 0.71, 1), "Frame": (0.70, 0.66, 0.58, 1), "Trim": (0.45, 0.38, 0.32, 1),
        "Bracket": (0.30, 0.30, 0.32, 1)}
for m in ban.data.materials:
    if m.name.split(".")[0] in CLAY:
        m.diffuse_color = CLAY[m.name.split(".")[0]]
grey = bpy.data.materials.new("ShipClay")
grey.diffuse_color = (0.60, 0.58, 0.55, 1)
pen = bpy.data.materials.new("Pennant")
pen.diffuse_color = (0.84, 0.37, 0.05, 1)
for o in bpy.data.objects:
    if o.type == "MESH" and o is not ban:
        o.data.materials.clear()
        o.data.materials.append(pen if "Captain_Pennant" in o.name else grey)
for c in bpy.data.collections:
    if c.name in ("LOD1", "LOD2", "LOD2_Roblox"):
        c.hide_render = True
wire = ban.copy()
wire.data = ban.data.copy()
scene.collection.objects.link(wire)
md = wire.modifiers.new("W", "WIREFRAME")
md.thickness, md.use_replace = 0.006, True
wm = bpy.data.materials.new("Wire")
wm.diffuse_color = (0.1, 0.1, 0.12, 1)
wire.data.materials.clear()
wire.data.materials.append(wm)
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light, sh.color_type, sh.show_cavity, sh.show_object_outline = "STUDIO", "MATERIAL", True, True
scene.display.render_aa = "8"
if scene.world is None:
    scene.world = bpy.data.worlds.new("W")
scene.world.color = (0.93, 0.92, 0.89)
scene.render.image_settings.file_format = "JPEG"
scene.view_settings.view_transform = "Standard"
cd = bpy.data.cameras.new("C")
cam = bpy.data.objects.new("C", cd)
scene.collection.objects.link(cam)
scene.camera = cam
c = (lo + hi) / 2
size = max((hi - lo).y, (hi - lo).z) * 1.12


def shoot(name, eye, target, ortho=None, lens=50, res=(1400, 900), ship=True, wired=False, tex=False):
    for o in parts:
        o.hide_render = not ship
    wire.hide_render = not wired
    sh.color_type = "TEXTURE" if tex else "MATERIAL"
    scene.render.resolution_x, scene.render.resolution_y = res
    if ortho:
        cd.type, cd.ortho_scale = "ORTHO", ortho
    else:
        cd.type, cd.lens = "PERSP", lens
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)


shoot("1-side.jpg", (c.x + 30, c.y, c.z), c, ortho=size, ship=False)
shoot("2-uv-check.jpg", (c.x + 30, c.y, c.z), c, ortho=size, ship=False, tex=True)
q = (c.x + 1.3 * size, c.y - 0.6 * size, c.z + 0.5 * size)
shoot("3-three-quarter.jpg", q, c, lens=45, ship=False)
shoot("4-wire.jpg", q, c, lens=45, ship=False, wired=True)
shoot("5-top.jpg", (c.x, c.y, c.z + 30), c, ortho=size, ship=False)
m = mount.translation
shoot("6-masthead.jpg", (m.x + 9, m.y - 1.5, m.z + 1.5), (m.x, m.y - 2.0, m.z + 0.6), lens=35)
shoot("7-full-ship.jpg", (34, -30, 30), (0, -3, 22), lens=30)
shoot("8-full-ship-uv.jpg", (34, -30, 30), (0, -3, 22), lens=30, tex=True)
