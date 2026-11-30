"""Render the untextured checkpoint views of tidewright_ship.blend.

blender -b tidewright_ship.blend --factory-startup --python render_views.py -- <out_dir> [views] [width]
views: comma list (default: all) of
  front, side, rear, top, three_quarter, no_sails, ref_match, bow_jib, close_bow, close_stern, close_deck,
  wire_three_quarter, wire_side, wire_hull, attach, board
Clay views: EEVEE, sun + sky, every material set to one grey except the captain pennant (shown in a captain colour,
because that colour is the point of it). Wireframes and the attachment diagram: Workbench. Nothing is saved back.
"""
import bpy
import math
import os
import sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else os.path.join(os.path.dirname(bpy.data.filepath), "renders")
ALL = ["front", "side", "rear", "top", "three_quarter", "no_sails", "ref_match", "bow_jib", "close_bow", "close_stern",
       "close_deck", "wire_three_quarter", "wire_side", "wire_hull", "attach", "board"]
VIEWS = argv[1].split(",") if len(argv) > 1 and argv[1] != "all" else ALL
WIDTH = int(argv[2]) if len(argv) > 2 else 1600
os.makedirs(OUT, exist_ok=True)

# the six captain colours from src/shared/Config/Seats.luau (sRGB 0-255)
SEATS = [("Red", (213, 94, 0)), ("Blue", (86, 180, 233)), ("Yellow", (240, 228, 66)),
         ("Green", (0, 158, 115)), ("Purple", (204, 121, 167)), ("White", (237, 230, 214))]


def lin(c):
    """sRGB 0-255 -> linear 0-1 for shader colours."""
    def f(x):
        x /= 255.0
        return x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)


scene = bpy.context.scene
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 90
try:
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
except TypeError:
    pass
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
sh.show_shadows = False   # Workbench's stencil shadows break on open surfaces (sails)
sh.show_object_outline = True
sh.object_outline_color = (0.12, 0.11, 0.10)

world = bpy.data.worlds.new("RenderWorld")
world.color = (0.86, 0.87, 0.89)
world.use_nodes = True
_bg = next((n for n in world.node_tree.nodes if n.type == "BACKGROUND"), None)
if _bg:
    _bg.inputs["Color"].default_value = (0.80, 0.82, 0.86, 1.0)
    _bg.inputs["Strength"].default_value = 0.32
scene.world = world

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

ship = [o for o in scene.objects if o.type == 'MESH']
for o in ship:
    o.color = (0.80, 0.78, 0.74, 1.0)


def bsdf(mat):
    try:
        mat.use_nodes = True
    except Exception:
        pass
    return next((n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if mat.node_tree else None


def paint(colours=None, captain=SEATS[0][1], emit=0.0):
    """Clay: every material one grey, except the captain pennant (and any name given in `colours`)."""
    colours = colours or {}
    for mat in bpy.data.materials:
        if mat.name.startswith("Board"):
            continue
        b = bsdf(mat)
        if not b:
            continue
        if mat.name == "Captain_Colour":
            col = lin(captain)
        elif mat.name in colours:
            col = colours[mat.name]
        else:
            col = (0.42, 0.40, 0.37, 1.0)
        b.inputs["Base Color"].default_value = col
        b.inputs["Roughness"].default_value = 0.7
        for key in ("Emission Color", "Emission"):
            if key in b.inputs:
                b.inputs[key].default_value = col if mat.name == "Captain_Colour" else (0, 0, 0, 1)
        if "Emission Strength" in b.inputs:
            b.inputs["Emission Strength"].default_value = emit if mat.name == "Captain_Colour" else 0.0


def use_eevee():
    for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
        try:
            scene.render.engine = eng
            break
        except TypeError:
            continue
    try:
        scene.eevee.taa_render_samples = 64
    except AttributeError:
        pass


def use_workbench():
    scene.render.engine = 'BLENDER_WORKBENCH'


def size(w, aspect=0.625):
    scene.render.resolution_x = w
    scene.render.resolution_y = int(w * aspect)


cam_data = bpy.data.cameras.new("CheckpointCam")
cam = bpy.data.objects.new("CheckpointCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.clip_start = 0.1
cam_data.clip_end = 2000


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


def persp(direction, objs, dist_mul=1.0, lens=50, target=None, dist=None):
    mn, mx = bounds(objs)
    c = target if target is not None else (mn + mx) / 2
    cam_data.type = 'PERSP'
    cam_data.lens = lens
    if dist is None:
        r = (mx - mn).length / 2
        fov = 2 * math.atan(18.0 / lens) / (scene.render.resolution_x / scene.render.resolution_y) * 1.25
        dist = r / math.tan(fov / 2) * 0.8 * dist_mul
    aim(c + Vector(direction).normalized() * dist, c)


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


def sea_plane(rgb=(22, 52, 60)):
    """A flat, plain sea at the waterline, so the hull below the water is hidden as in the references."""
    me = bpy.data.meshes.new("BoardSea")
    S = 600
    me.from_pydata([(-S, -S, 0.05), (S, -S, 0.05), (S, S, 0.05), (-S, S, 0.05)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("BoardSea", me)
    mat = bpy.data.materials.new("BoardSeaMat")
    b = bsdf(mat)
    b.inputs["Base Color"].default_value = lin(rgb)
    b.inputs["Roughness"].default_value = 0.95
    if "Specular IOR Level" in b.inputs:
        b.inputs["Specular IOR Level"].default_value = 0.1
    me.materials.append(mat)
    scene.collection.objects.link(ob)
    return ob


def board_tiles():
    """The strategy board: camera 52 degrees down (as StrategyCamera.luau), a dark sea at the waterline, and the
    selection ring the board already draws, in each captain's colour. Sails get flat stand-in colours for three
    cosmetics (canvas, crimson, black) to check the captain colour still reads; these are not textures."""
    sea = sea_plane()
    bpy.ops.mesh.primitive_torus_add(major_radius=21.0, minor_radius=0.55, location=(0, -4.0, 0.4))
    ring = bpy.context.active_object
    ringm = bpy.data.materials.new("BoardRing")
    ring.data.materials.append(ringm)
    pitch = math.radians(52)
    yaw = math.radians(-35)            # we see the ship from her port bow, as on most of the board
    d = Vector((math.sin(yaw) * math.cos(pitch), -math.cos(yaw) * math.cos(pitch), math.sin(pitch)))
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = 62
    aim(Vector((0, -4.0, 6.0)) + d * 300, Vector((0, -4.0, 6.0)))
    size(900, 0.75)
    sails = [lin((222, 210, 182)), lin((128, 22, 24)), lin((26, 24, 24))]
    for i, (name, rgb) in enumerate(SEATS):
        paint({"Sail": sails[i % 3]}, captain=rgb, emit=0.6)
        rb = bsdf(ringm)
        rb.inputs["Base Color"].default_value = lin(rgb)
        for key in ("Emission Color", "Emission"):
            if key in rb.inputs:
                rb.inputs[key].default_value = lin(rgb)
        if "Emission Strength" in rb.inputs:
            rb.inputs["Emission Strength"].default_value = 2.0
        render("board_%d_%s" % (i + 1, name.lower()))
    bpy.data.objects.remove(sea, do_unlink=True)
    bpy.data.objects.remove(ring, do_unlink=True)


TQ = (-0.68, -0.58, 0.38)
for v in VIEWS:
    show_all()
    size(WIDTH)
    if v.startswith("wire") or v == "attach":
        use_workbench()
    else:
        use_eevee()
        paint()
    if v in ("front", "side", "rear", "top"):
        ortho(v, ship)
        render(v)
    elif v == "three_quarter":
        persp(TQ, ship)
        render(v)
    elif v == "no_sails":
        only([o.name for o in ship if o.name not in ("Sails",)])
        persp(TQ, ship, 0.85)
        render(v)
    elif v == "ref_match":
        # the crimson reference's camera: port side, bow to the right, a little ahead of the beam, near the water
        size(WIDTH, 0.5)
        sea = sea_plane((70, 82, 88))
        persp((-0.80, -0.59, 0.07), ship, lens=50, target=Vector((0, -4.0, 13.0)), dist=100)
        render(v)
        bpy.data.objects.remove(sea, do_unlink=True)
    elif v == "bow_jib":
        persp((-0.86, -0.42, 0.22), ship, lens=40, target=Vector((-0.4, -16.5, 10.0)), dist=41)
        render(v)
    elif v == "close_bow":
        persp((-0.8, -0.5, 0.25), ship, lens=50, target=Vector((0, -13.5, 3.2)), dist=17)
        render(v)
    elif v == "close_stern":
        persp((-0.55, 0.8, 0.3), ship, lens=50, target=Vector((0, 11.5, 3.0)), dist=16)
        render(v)
    elif v == "close_deck":
        only([o.name for o in ship if o.name not in ("Sails", "Cosmetic_Banner", "Captain_Pennant")])
        persp((-0.5, 0.62, 0.62), ship, lens=40, target=Vector((0, 1.5, 3.2)), dist=27)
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
        lift = {"ATT_Lantern_Port": (2.6, 1.2), "ATT_Lantern_Stern": (2.6, 2.6), "ATT_Lantern_Starboard": (2.6, 4.0),
                "ATT_CaptainPennant": (0.0, 1.4), "ATT_Banner": (0.0, 1.4)}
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
    elif v == "board":
        board_tiles()
print("DONE")
