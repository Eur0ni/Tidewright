"""Render the untextured checkpoint views of tidewright_ship.blend (clay, Workbench).

blender -b tidewright_ship.blend --factory-startup --python render_views.py -- <out_dir> [views] [width]
views: comma list of front,side,rear,top,three_quarter,wire_three_quarter,wire_side,wire_hull,attach,
       close_bow,close_stern,close_deck  (default: all)
"""
import bpy
import math
import os
import sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else os.path.join(os.path.dirname(bpy.data.filepath), "renders")
ALL = ["front", "side", "rear", "top", "three_quarter", "no_sails", "wire_three_quarter", "wire_side", "wire_hull",
       "attach", "close_bow", "close_stern", "close_deck"]
VIEWS = argv[1].split(",") if len(argv) > 1 and argv[1] != "all" else ALL
WIDTH = int(argv[2]) if len(argv) > 2 else 1600
os.makedirs(OUT, exist_ok=True)

scene = bpy.context.scene
scene.render.engine = 'BLENDER_WORKBENCH'
scene.render.resolution_x = WIDTH
scene.render.resolution_y = int(WIDTH * 0.625)
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 90
try:
    scene.display.render_aa = '16'
except TypeError:
    pass
sh = scene.display.shading
sh.light = 'STUDIO'
sh.color_type = 'SINGLE'
sh.single_color = (0.80, 0.78, 0.74)
sh.show_cavity = True
sh.cavity_type = 'BOTH'
sh.cavity_ridge_factor = 1.0
sh.cavity_valley_factor = 1.2
sh.show_shadows = False   # Workbench's stencil shadows break on open surfaces (sails), so clay without them
sh.show_object_outline = True
sh.object_outline_color = (0.12, 0.11, 0.10)
scene.display.light_direction = (0.45, -0.55, 0.7)
world = bpy.data.worlds.new("RenderWorld")
world.color = (0.86, 0.87, 0.89)
scene.world = world

ship = [o for o in scene.objects if o.type == 'MESH']
for o in ship:
    o.color = (0.80, 0.78, 0.74, 1.0)

# EEVEE clay setup (sun + sky, one grey material over everything) for the solid views
clay = bpy.data.materials.new("Clay")
clay.diffuse_color = (0.72, 0.70, 0.66, 1.0)
try:
    clay.use_nodes = True
except Exception:
    pass
_bsdf = next((n for n in clay.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
if _bsdf:
    _bsdf.inputs["Base Color"].default_value = (0.42, 0.40, 0.37, 1.0)
    _bsdf.inputs["Roughness"].default_value = 0.7
try:
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
except TypeError:
    pass
sun_data = bpy.data.lights.new("CheckpointSun", 'SUN')
sun_data.energy = 3.0
sun_data.angle = math.radians(4)
sun = bpy.data.objects.new("CheckpointSun", sun_data)
sun.rotation_euler = (math.radians(50), 0, math.radians(-35))
scene.collection.objects.link(sun)
fill_data = bpy.data.lights.new("CheckpointFill", 'SUN')
fill_data.energy = 0.9
fill_data.angle = math.radians(20)
fill = bpy.data.objects.new("CheckpointFill", fill_data)
fill.rotation_euler = (math.radians(60), 0, math.radians(150))
scene.collection.objects.link(fill)
world.use_nodes = True
_bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
if _bg:
    _bg.inputs["Color"].default_value = (0.80, 0.82, 0.86, 1.0)
    _bg.inputs["Strength"].default_value = 0.32


def use_eevee():
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try:
            scene.render.engine = eng
            break
        except TypeError:
            continue
    scene.view_layers[0].material_override = clay
    scene.render.film_transparent = False
    try:
        scene.eevee.taa_render_samples = 64
    except AttributeError:
        pass


def use_workbench():
    scene.render.engine = 'BLENDER_WORKBENCH'
    scene.view_layers[0].material_override = None

cam_data = bpy.data.cameras.new("CheckpointCam")
cam = bpy.data.objects.new("CheckpointCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.clip_start = 0.1
cam_data.clip_end = 1000


def bounds(objs):
    mn = Vector((1e9, 1e9, 1e9))
    mx = Vector((-1e9, -1e9, -1e9))
    for o in objs:
        for c in o.bound_box:
            w = o.matrix_world @ Vector(c)
            mn = Vector((min(mn[i], w[i]) for i in range(3)))
            mx = Vector((max(mx[i], w[i]) for i in range(3)))
    return mn, mx


def aim(eye, target):
    cam.location = eye
    cam.rotation_euler = (target - eye).normalized().to_track_quat('-Z', 'Y').to_euler()


def ortho(axis, objs, pad=1.08):
    mn, mx = bounds(objs)
    c = (mn + mx) / 2
    ext = mx - mn
    a = scene.render.resolution_x / scene.render.resolution_y
    cam_data.type = 'ORTHO'
    if axis == "front":
        aim(Vector((c.x, mn.y - 80, c.z)), Vector((c.x, c.y, c.z)))
        cam_data.ortho_scale = max(ext.x, ext.z * a) * pad
    elif axis == "rear":
        aim(Vector((c.x, mx.y + 80, c.z)), Vector((c.x, c.y, c.z)))
        cam_data.ortho_scale = max(ext.x, ext.z * a) * pad
    elif axis == "side":       # port side, bow on the right
        aim(Vector((mn.x - 80, c.y, c.z)), Vector((c.x, c.y, c.z)))
        cam_data.ortho_scale = max(ext.y, ext.z * a) * pad
    elif axis == "top":        # bow on the right, starboard up
        cam.location = Vector((c.x, c.y, mx.z + 80))
        cam.rotation_euler = (0, 0, -math.pi / 2)
        cam_data.ortho_scale = max(ext.y, ext.x * a) * pad


def persp(direction, objs, dist_mul=1.0, lens=50, target=None):
    mn, mx = bounds(objs)
    c = target if target is not None else (mn + mx) / 2
    r = (mx - mn).length / 2
    cam_data.type = 'PERSP'
    cam_data.lens = lens
    fov = 2 * math.atan(18.0 / lens) / (scene.render.resolution_x / scene.render.resolution_y) * 1.25
    d = r / math.tan(fov / 2) * 0.8 * dist_mul
    aim(c + Vector(direction).normalized() * d, c)


def render(name):
    scene.render.filepath = os.path.join(OUT, name + ".jpg")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", scene.render.filepath)


def only(names):
    for o in ship:
        o.hide_render = o.name not in names


def show_all():
    for o in ship:
        o.hide_render = False


wires = []


def add_wires(objs, thick=0.018):
    for o in objs:
        w = o.copy()
        w.data = o.data
        w.name = o.name + "_wire"
        mod = w.modifiers.new("wire", 'WIREFRAME')
        mod.thickness = thick
        mod.use_even_offset = True
        mod.use_replace = True
        mod.use_boundary = True
        w.color = (0.08, 0.08, 0.09, 1.0)
        scene.collection.objects.link(w)
        wires.append(w)
    sh.color_type = 'OBJECT'
    sh.show_object_outline = False
    for o in objs:
        o.color = (0.86, 0.85, 0.82, 1.0)


def clear_wires():
    for w in wires:
        bpy.data.objects.remove(w, do_unlink=True)
    wires.clear()
    sh.color_type = 'SINGLE'
    sh.show_object_outline = True


TQ = (-0.68, -0.58, 0.38)
for v in VIEWS:
    show_all()
    if v.startswith("wire") or v == "attach":
        use_workbench()
    else:
        use_eevee()
    if v in ("front", "side", "rear", "top"):
        ortho(v, ship)
        render(v)
    elif v == "three_quarter":
        persp(TQ, ship)
        render(v)
    elif v == "wire_three_quarter":
        add_wires(ship, 0.02)
        persp(TQ, ship)
        render(v)
        clear_wires()
    elif v == "wire_side":
        add_wires(ship, 0.022)
        ortho("side", ship)
        render(v)
        clear_wires()
    elif v == "wire_hull":
        hull = [o for o in ship if o.name in ("Hull", "Hull_Trim", "Hull_Inner", "Windows", "Ironwork")]
        only([o.name for o in hull])
        add_wires(hull, 0.012)
        persp((-0.75, -0.45, 0.3), hull, 0.9, lens=60)
        render(v)
        clear_wires()
    elif v == "attach":
        only([o.name for o in ship if o.name != "Sails"])
        sh.color_type = 'OBJECT'
        marks = []
        for e in [o for o in scene.objects if o.name.startswith("ATT_")]:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=0.38, location=e.matrix_world.translation)
            s = bpy.context.active_object
            s.color = (0.85, 0.15, 0.1, 1.0)
            marks.append(s)
            cu = bpy.data.curves.new(e.name + "_label", 'FONT')
            cu.body = e.name.replace("ATT_", "")
            cu.size = 0.9
            cu.align_x = 'CENTER'
            t = bpy.data.objects.new(e.name + "_label", cu)
            lift = {"ATT_Lantern_Port": (2.6, 1.2), "ATT_Lantern_Stern": (2.6, 2.6), "ATT_Lantern_Starboard": (2.6, 4.0)}
            dy, dz = lift.get(e.name, (0.0, 1.0))
            t.location = e.matrix_world.translation + Vector((-1.0, dy, dz))
            t.rotation_euler = (math.pi / 2, 0, -math.pi / 2)
            t.color = (0.6, 0.05, 0.05, 1.0)
            scene.collection.objects.link(t)
            marks.append(t)
        ortho("side", ship)
        render(v)
        for mk in marks:
            bpy.data.objects.remove(mk, do_unlink=True)
        sh.color_type = 'SINGLE'
    elif v == "close_bow":
        persp((-0.8, -0.5, 0.25), ship, 0.22, lens=50, target=Vector((0, -13.5, 3.2)))
        render(v)
    elif v == "close_stern":
        persp((-0.55, 0.8, 0.3), ship, 0.2, lens=50, target=Vector((0, 11.5, 3.0)))
        render(v)
    elif v == "close_deck":
        # the deck with the sails hidden, so the fittings can be seen
        only([o.name for o in ship if o.name not in ("Sails", "Cosmetic_Banner")])
        persp((-0.5, 0.62, 0.62), ship, 0.36, lens=40, target=Vector((0, 1.5, 3.2)))
        render(v)
    elif v == "no_sails":
        only([o.name for o in ship if o.name not in ("Sails", "Cosmetic_Banner")])
        persp(TQ, ship, 0.85)
        render(v)
print("DONE")
