"""Untextured clay views of the ambient whale for the geometry review (read only: never saves the .blend).

  blender -b ambient_whale.blend --factory-startup --python render_clay.py -- renders

Workbench (fast on the second laptop's Intel GPU). 1 m grid behind; a dark wireframe copy for the wire views.
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(ARGS[0] if ARGS else os.path.join(os.path.dirname(bpy.data.filepath), "renders"))
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
whale = bpy.data.objects["AmbientWhale_LOD0"]
whale.color = (0.70, 0.69, 0.66, 1)
for o in bpy.data.objects:
    if o.type == "EMPTY":
        o.hide_render = True

coll = bpy.data.collections.new("Review")
scene.collection.children.link(coll)


def strip(bm, a, b, normal, width):
    d = (b - a).normalized()
    side = d.cross(normal).normalized() * (width / 2)
    bm.faces.new([bm.verts.new(p) for p in (a - side, b - side, b + side, a + side)])


def grid(name, origin_fn, u_range, v_range, normal):
    bm = bmesh.new()
    for u in range(u_range[0], u_range[1] + 1):
        strip(bm, origin_fn(u, v_range[0]), origin_fn(u, v_range[1]), normal, 0.05 if u % 5 == 0 else 0.02)
    for v in range(v_range[0], v_range[1] + 1):
        strip(bm, origin_fn(u_range[0], v), origin_fn(u_range[1], v), normal, 0.05 if v % 5 == 0 else 0.02)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.color = (0.40, 0.44, 0.50, 1)
    coll.objects.link(ob)
    return ob


# side grid behind the whale (seen from its left, +X), floor grid under it, back grid behind it for front/rear views
side_grid = grid("GridSide", lambda u, v: Vector((-4, u, v)), (-8, 10), (-3, 3), Vector((1, 0, 0)))
floor_grid = grid("GridFloor", lambda u, v: Vector((u, v, -2.6)), (-4, 4), (-8, 10), Vector((0, 0, 1)))
back_grid = grid("GridBack", lambda u, v: Vector((u, 11, v)), (-4, 4), (-3, 3), Vector((0, -1, 0)))

# wireframe copy, a hair bigger, dark
wire = whale.copy()
wire.data = whale.data.copy()
wire.name = "Wire"
coll.objects.link(wire)
mod = wire.modifiers.new("Wire", "WIREFRAME")
mod.thickness = 0.012
mod.use_replace = True
wire.color = (0.10, 0.11, 0.13, 1)
wire.hide_render = True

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


def shoot(name, eye, target, ortho=None, lens=50, res=(1600, 900), rot=None, show=()):
    for g in (side_grid, floor_grid, back_grid, wire):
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


mid = Vector((0, 1.3, 0))
shoot("1-side.jpg", (40, 1.5, 0), (0, 1.5, 0), ortho=18.5, show=(side_grid,))
shoot("2-front.jpg", (0, -40, 0), (0, 0, 0), ortho=6.4, res=(1200, 900), show=(back_grid,))
shoot("3-rear.jpg", (0, 40, 0), (0, 0, 0), ortho=6.4, res=(1200, 900))
shoot("4-top.jpg", (0, 1.5, 40), (0, 1.5, 0), ortho=18.5, rot=(0, 0, math.radians(90)), show=(floor_grid,))
shoot("5-three-quarter-front.jpg", (13, -16, 7), (0, -0.5, -0.2), lens=45)
shoot("6-three-quarter-rear-low.jpg", (-9, 19, -3.5), (0, 4.5, -0.2), lens=40)
shoot("7-wire-side.jpg", (40, 1.5, 0), (0, 1.5, 0), ortho=18.5, show=(wire,))
shoot("8-wire-three-quarter.jpg", (13, -16, 7), (0, -0.5, -0.2), lens=45, show=(wire,))
