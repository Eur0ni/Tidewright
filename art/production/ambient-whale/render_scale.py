"""Whale size on the board: true scale (6.8 studs), 1.5x (10.2) and 2x (13.6), side by side next to the real board
ship (LOD2), each surfaced with a subtle spout, foam ring and wake (simple preview shapes; the real effects will be
Roblox particles). Game camera (52 deg down, vertical field of view 50) at 600 studs (match start) and 140 (closest).
The whale is decoration only: no effect on navigation, combat, selection or ownership. Read only.

  blender -b ambient_whale.blend --factory-startup --python render_scale.py -- renders_scale
"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
HERE = os.path.dirname(bpy.data.filepath)
OUT = os.path.abspath(ARGS[0] if ARGS else os.path.join(HERE, "renders_scale"))
os.makedirs(OUT, exist_ok=True)
SHIP = os.path.normpath(os.path.join(HERE, "..", "..", "..", "prototypes", "blender-ship", "tidewright_ship.blend"))
STUDS_PER_M = 0.4261
scene = bpy.context.scene
for o in bpy.data.objects:
    if o.type == "EMPTY":
        o.hide_render = True
whale = bpy.data.objects["AmbientWhale_LOD0"]
whale.color = (0.30, 0.30, 0.32, 1)
FOAM, SPRAY = (0.42, 0.56, 0.57, 1), (0.86, 0.89, 0.90, 1)  # foam only a little lighter than the sea

with bpy.data.libraries.load(SHIP, link=False) as (src, dst):
    dst.collections = [c for c in src.collections if c == "LOD2_Roblox"]
ship = dst.collections[0]
ship.hide_render = False
scene.collection.children.link(ship)
for o in ship.all_objects:
    o.color = ((0.84, 0.37, 0.0, 1) if "Pennant" in o.name else (0.80, 0.76, 0.68, 1) if "Sails" in o.name
               else (0.30, 0.22, 0.16, 1))
    o.rotation_euler.z = math.radians(-35)


def mesh(name, bm, color):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.color = color
    scene.collection.objects.link(ob)
    return ob


def effects(k, at, heading):
    """A foam ring round the surfaced back, a thin V wake behind the flukes and a spout leaning forward-left."""
    obs = []
    rot = Matrix.Rotation(heading, 4, "Z")
    bm = bmesh.new()   # foam ring: an ellipse band on the water round the whale
    n = 40
    for i in range(n):
        a0, a1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        quad = []
        for a, r in ((a0, 1.0), (a1, 1.0), (a1, 1.10), (a0, 1.10)):
            quad.append(bm.verts.new(rot @ Vector((3.2 * k * r * math.cos(a), (1.2 + 9.5 * k * r) * math.sin(a), 0.03)) + at))
        bm.faces.new(quad)
    obs.append(mesh("Foam", bm, FOAM))
    bm = bmesh.new()   # wake: two thin strips spreading back from the flukes
    for s in (1, -1):
        p0 = Vector((0, 9.6 * k, 0.03))
        p1 = Vector((s * 4.5 * k, 24 * k, 0.03))
        d = (p1 - p0).normalized()
        w = Vector((-d.y, d.x, 0)) * 0.22 * k
        bm.faces.new([bm.verts.new(rot @ q + at) for q in (p0 - w, p1 - w * 2.5, p1 + w * 2.5, p0 + w)])
    obs.append(mesh("Wake", bm, FOAM))
    bm = bmesh.new()   # spout: three puffs rising from the blowhole, leaning forward and to the left
    base = Vector((0.30 * k, -5.95 * k, 0.3))
    for h, r in ((1.6, 0.55), (3.1, 0.85), (4.4, 1.05)):
        c = base + Vector((0.35 * h * 0.3, -0.45 * h * 0.3, h)) * k
        bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r * k, matrix=Matrix.Translation(rot @ c + at))
    obs.append(mesh("Spout", bm, SPRAY))
    return obs


def label(text, at):
    cu = bpy.data.curves.new("L" + text, "FONT")
    cu.body = text
    cu.size = 9
    cu.align_x = "CENTER"
    ob = bpy.data.objects.new("L" + text, cu)
    ob.location = at
    ob.color = (0.95, 0.95, 0.95, 1)
    scene.collection.objects.link(ob)


heading = math.radians(20)
for k, x, name in ((1.0, -75, "1x  6.8 studs"), (1.5, 0, "1.5x  10.2 studs"), (2.0, 80, "2x  13.6 studs")):
    w = whale if k == 1.0 else whale.copy()
    if k != 1.0:
        w.data = whale.data
        scene.collection.objects.link(w)
    at = Vector((x, -70, 0))
    w.scale = (k, k, k)
    w.location = at + Vector((0, 0, -1.05 * k))
    w.rotation_euler.z = heading
    effects(k, at, heading)
    label(name, at + Vector((0, -32, 0.1)))

bpy.ops.mesh.primitive_plane_add(size=6000, location=(0, 0, 0))
bpy.context.active_object.color = (0.07, 0.24, 0.25, 1)

scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light, sh.color_type, sh.show_cavity = "STUDIO", "OBJECT", True
scene.display.render_aa = "8"
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 92
scene.view_settings.view_transform = "Standard"
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
cd = bpy.data.cameras.new("C")
cd.sensor_fit, cd.angle, cd.clip_end = "VERTICAL", math.radians(50), 10000
cam = bpy.data.objects.new("C", cd)
scene.collection.objects.link(cam)
scene.camera = cam
focus, PITCH = Vector((0, -45, 0)), math.radians(52)
for studs in (600, 140):
    dist = studs / STUDS_PER_M
    eye = focus + Vector((0, -math.cos(PITCH) * dist, math.sin(PITCH) * dist))
    cam.location = eye
    cam.rotation_euler = (focus - eye).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUT, "scale-%d-studs.jpg" % studs)
    bpy.ops.render.render(write_still=True)
    print("WROTE", studs)
