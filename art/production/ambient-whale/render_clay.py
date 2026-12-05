"""Untextured clay views of the ambient whale for the geometry review (read only: never saves the .blend).

  blender -b ambient_whale.blend --factory-startup --python render_clay.py -- renders

Workbench (fast on the second laptop's Intel GPU). 1 m grids; a dark wireframe copy for the wire views; the
reference chart's measured outline (red) over the side view for the anatomy comparison.
"""
import bpy, bmesh, math, os, sys, csv
from mathutils import Vector

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HERE = os.path.dirname(bpy.data.filepath)
OUT = os.path.abspath(ARGS[0] if ARGS else os.path.join(HERE, "renders"))
os.makedirs(OUT, exist_ok=True)
for f in os.listdir(OUT):
    if f.endswith(".jpg"):
        os.remove(os.path.join(OUT, f))
scene = bpy.context.scene
whale = bpy.data.objects["AmbientWhale_LOD0"]
whale.color = (0.70, 0.69, 0.66, 1)
for o in bpy.data.objects:
    if o.type == "EMPTY":
        o.hide_render = True
ORIGIN_D, Z_SHIFT = 6.5, 1.40

coll = bpy.data.collections.new("Review")
scene.collection.children.link(coll)


def strip(bm, a, b, normal, width):
    d = (b - a).normalized()
    side = d.cross(normal).normalized() * (width / 2)
    bm.faces.new([bm.verts.new(p) for p in (a - side, b - side, b + side, a + side)])


def new_obj(name, bm, color):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.color = color
    coll.objects.link(ob)
    return ob


def grid(name, at, u_range, v_range, normal):
    bm = bmesh.new()
    for u in range(u_range[0], u_range[1] + 1):
        strip(bm, at(u, v_range[0]), at(u, v_range[1]), normal, 0.05 if u % 5 == 0 else 0.02)
    for v in range(v_range[0], v_range[1] + 1):
        strip(bm, at(u_range[0], v), at(u_range[1], v), normal, 0.05 if v % 5 == 0 else 0.02)
    return new_obj(name, bm, (0.40, 0.44, 0.50, 1))


side_grid = grid("GridSide", lambda u, v: Vector((-4, u, v)), (-8, 11), (-3, 3), Vector((1, 0, 0)))
floor_grid = grid("GridFloor", lambda u, v: Vector((u, v, -2.0)), (-4, 4), (-8, 11), Vector((0, 0, 1)))
back_grid = grid("GridBack", lambda u, v: Vector((u, 11, v)), (-4, 4), (-3, 3), Vector((0, -1, 0)))

# the measured outline of the chart's 16 m male (raw pixels, no smoothing), in front of the whale
with open(os.path.join(HERE, "reference", "male16_profile.csv")) as f:
    rows = [(float(r["d_m"]), float(r["top_m"]), float(r["bot_m"])) for r in csv.DictReader(f)]
top0 = max(r[1] for r in rows)
bm = bmesh.new()
for col in (1, 2):
    pts = [Vector((4.0, r[0] - ORIGIN_D, r[col] - top0 + Z_SHIFT)) for r in rows[::3]]
    for a, b in zip(pts, pts[1:]):
        strip(bm, a, b, Vector((1, 0, 0)), 0.06)
pts = [Vector((4.0, rows[0][0] - ORIGIN_D, rows[0][1] - top0 + Z_SHIFT)), Vector((4.0, rows[0][0] - ORIGIN_D, rows[0][2] - top0 + Z_SHIFT))]
strip(bm, pts[0], pts[1], Vector((1, 0, 0)), 0.06)
ref_line = new_obj("RefOutline", bm, (0.85, 0.12, 0.10, 1))

wire = whale.copy()
wire.data = whale.data.copy()
wire.name = "Wire"
coll.objects.link(wire)
mod = wire.modifiers.new("Wire", "WIREFRAME")
mod.thickness = 0.010
mod.use_replace = True
wire.color = (0.10, 0.11, 0.13, 1)

scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light = "STUDIO"
sh.color_type = "OBJECT"
sh.show_cavity = True
sh.cavity_type = "BOTH"
sh.show_object_outline = True
scene.display.render_aa = "8"
if scene.world is None:
    scene.world = bpy.data.worlds.new("World")
scene.world.color = (0.93, 0.92, 0.89)
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 90
scene.view_settings.view_transform = "Standard"
cd = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cd)
scene.collection.objects.link(cam)
scene.camera = cam
EXTRAS = (side_grid, floor_grid, back_grid, wire, ref_line)


def shoot(name, eye, target, ortho=None, lens=50, res=(1600, 900), rot=None, show=()):
    for g in EXTRAS:
        g.hide_render = g not in show
    scene.render.resolution_x, scene.render.resolution_y = res
    if ortho:
        cd.type, cd.ortho_scale = "ORTHO", ortho
    else:
        cd.type, cd.lens = "PERSP", lens
    eye, target = Vector(eye), Vector(target)
    cam.location = eye
    cam.rotation_euler = rot if rot else (target - eye).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("WROTE", name)


C = Vector((0, 1.7, 0))
shoot("1-side.jpg", (40, C.y, 0), (0, C.y, 0), ortho=18.0, show=(side_grid,))
shoot("2-front.jpg", (0, -40, 0), (0, 0, 0), ortho=5.6, res=(1200, 900), show=(back_grid,))
shoot("3-top.jpg", (0, C.y, 40), (0, C.y, 0), ortho=18.0, rot=(0, 0, math.radians(90)), show=(floor_grid,))
shoot("4-three-quarter-front.jpg", (12, -15, 6), (0, -1.0, -0.2), lens=45)
shoot("5-three-quarter-rear-low.jpg", (-9, 19, -3.0), (0, 4.5, -0.2), lens=40)
shoot("6-head-close.jpg", (6.5, -10.5, 1.2), (0.3, -4.2, -0.3), lens=55)
shoot("7-reference-outline-side.jpg", (40, C.y, 0), (0, C.y, 0), ortho=18.0, show=(side_grid, ref_line))
shoot("8-wire-side.jpg", (40, C.y, 0), (0, C.y, 0), ortho=18.0, show=(wire,))
shoot("9-wire-three-quarter.jpg", (12, -15, 6), (0, -1.0, -0.2), lens=45, show=(wire,))
