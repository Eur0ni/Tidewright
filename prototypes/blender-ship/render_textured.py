"""Textured checkpoint renders of tidewright_ship.blend (EEVEE, moody late-afternoon light, a dark sea).

blender -b tidewright_ship.blend --factory-startup --python render_textured.py -- <out_dir> [views] [width]
views (comma list, default all): shop, shop_phone, three_quarter, side, front, rear, close_hull, close_sails,
  close_rigging, close_deck, lods, lods_wire, sails_grid, hulls_grid
Nothing is saved back into the .blend.
"""
import bpy
import math
import os
import sys
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else os.path.join(os.path.dirname(bpy.data.filepath), "renders_textured")
ALL = ["shop", "shop_phone", "three_quarter", "side", "front", "rear", "close_hull", "close_sails", "close_rigging",
       "close_deck", "lods", "lods_wire", "sails_grid", "hulls_grid"]
VIEWS = argv[1].split(",") if len(argv) > 1 and argv[1] != "all" else ALL
WIDTH = int(argv[2]) if len(argv) > 2 else 1600
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene

# ------------------------------------------------------------------ render settings
for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
    try:
        scene.render.engine = eng
        break
    except TypeError:
        continue
ee = scene.eevee
for attr, val in (("taa_render_samples", 64), ("use_shadows", True), ("use_raytracing", True), ("shadow_ray_count", 2),
                  ("shadow_step_count", 8), ("use_fast_gi", True)):
    try:
        setattr(ee, attr, val)
    except (AttributeError, TypeError):
        pass
scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 92
scene.render.resolution_percentage = 100
try:
    scene.view_settings.view_transform = 'AgX'
    for look in ('AgX - Medium High Contrast', 'Medium High Contrast'):
        try:
            scene.view_settings.look = look
            break
        except TypeError:
            continue
except TypeError:
    pass
scene.view_settings.exposure = 0.15

# ------------------------------------------------------------------ late-afternoon light
world = bpy.data.worlds.new("Dusk")
scene.world = world
world.use_nodes = True
wn = world.node_tree
for n in list(wn.nodes):
    wn.nodes.remove(n)
wo = wn.nodes.new("ShaderNodeOutputWorld")
bg = wn.nodes.new("ShaderNodeBackground")
tc = wn.nodes.new("ShaderNodeTexCoord")
sep = wn.nodes.new("ShaderNodeSeparateXYZ")
ramp = wn.nodes.new("ShaderNodeValToRGB")
wn.links.new(tc.outputs["Generated"], sep.inputs[0])
wn.links.new(sep.outputs[2], ramp.inputs[0])
# The world's Generated coordinate is the view direction: z = 0 at the horizon, 1 straight up. Warm haze low down,
# dusty rose higher, cool slate overhead (late afternoon, the sun low behind the camera's left shoulder).
els = ramp.color_ramp.elements
els[0].position, els[0].color = 0.0, (0.98, 0.60, 0.34, 1)
els[1].position, els[1].color = 1.0, (0.10, 0.15, 0.24, 1)
e2 = els.new(0.06)
e2.color = (0.74, 0.48, 0.38, 1)
e3 = els.new(0.22)
e3.color = (0.26, 0.27, 0.33, 1)
wn.links.new(ramp.outputs["Color"], bg.inputs["Color"])
bg.inputs["Strength"].default_value = 0.85
wn.links.new(bg.outputs[0], wo.inputs["Surface"])

sun_data = bpy.data.lights.new("LowSun", 'SUN')
sun_data.energy = 4.6
sun_data.color = (1.0, 0.74, 0.50)
sun_data.angle = math.radians(1.5)
sun = bpy.data.objects.new("LowSun", sun_data)
# low in the west, behind the camera's left shoulder: lights the port side and the sails' faces, long shadows
sun.rotation_euler = (math.radians(72), 0, math.radians(-58))
scene.collection.objects.link(sun)


def sea():
    me = bpy.data.meshes.new("Sea")
    S = 2000
    me.from_pydata([(-S, -S, 0.02), (S, -S, 0.02), (S, S, 0.02), (-S, S, 0.02)], [], [(0, 1, 2, 3)])
    ob = bpy.data.objects.new("Sea", me)
    mat = bpy.data.materials.new("SeaWater")
    mat.use_nodes = True
    nt = mat.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = (0.012, 0.03, 0.035, 1)
    b.inputs["Roughness"].default_value = 0.16
    tco = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (0.08, 0.2, 0.08)
    nt.links.new(tco.outputs["Object"], mp.inputs["Vector"])
    nz = nt.nodes.new("ShaderNodeTexNoise")
    nz.inputs["Scale"].default_value = 3.0
    nz.inputs["Detail"].default_value = 8.0
    nz.inputs["Roughness"].default_value = 0.6
    nt.links.new(mp.outputs[0], nz.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    bump.inputs["Distance"].default_value = 0.3
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    me.materials.append(mat)
    scene.collection.objects.link(ob)
    return ob


SEA = sea()

cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
cam_data.clip_start = 0.1
cam_data.clip_end = 5000


def aim(eye, target, lens=50, ortho=None):
    cam.location = eye
    cam.rotation_euler = (target - eye).normalized().to_track_quat('-Z', 'Y').to_euler()
    if ortho:
        cam_data.type = 'ORTHO'
        cam_data.ortho_scale = ortho
    else:
        cam_data.type = 'PERSP'
        cam_data.lens = lens


def look(direction, target, dist, lens=50):
    d = Vector(direction).normalized()
    aim(Vector(target) + d * dist, Vector(target), lens)


def size(w, aspect):
    scene.render.resolution_x = w
    scene.render.resolution_y = int(round(w * aspect))


def render(name):
    scene.render.filepath = os.path.join(OUT, name + ".jpg")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", name)


# ------------------------------------------------------------------ the ship, LODs and cosmetics
COLLS = {c.name: c for c in bpy.data.collections}


def show_lod(lod, offset=(0, 0, 0)):
    for k in (0, 1, 2):
        c = COLLS["LOD%d" % k]
        c.hide_render = k != lod
        c.hide_viewport = k != lod
    root = bpy.data.objects["Ship"]
    root.location = offset


def objects(lod):
    return [o for o in COLLS["LOD%d" % lod].objects if o.type == 'MESH']


def dress(sail="crimson", hull="tarred", lods=(0, 1, 2)):
    """Put a sail and a hull cosmetic on the ship (swapping the slot materials, as the game will)."""
    for lod in lods:
        for o in objects(lod):
            for slot in o.material_slots:
                base = slot.material.name.split(".")[0] if slot.material else None
                if base == "Sail":
                    slot.material = bpy.data.materials["Sail." + sail]
                elif base in ("Hull_Planks", "Hull_Bottom", "Trim"):
                    slot.material = bpy.data.materials["%s.%s" % (base, hull)]


def captain(rgb):
    m = bpy.data.materials["Captain_Colour"]
    node = m.node_tree.nodes.get("CaptainTint")
    if node:
        node.outputs[0].default_value = rgb


def lin(c):
    f = lambda x: (x / 255.0) / 12.92 if x / 255.0 <= 0.04045 else ((x / 255.0 + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)


SEATS = [("Red", (213, 94, 0)), ("Blue", (86, 180, 233)), ("Yellow", (240, 228, 66)),
         ("Green", (0, 158, 115)), ("Purple", (204, 121, 167)), ("White", (237, 230, 214))]
captain(lin(SEATS[0][1]))
SHOP_DIR, SHOP_T, SHOP_D = (-0.80, -0.59, 0.07), (0, -4.0, 13.0), 96

for v in VIEWS:
    show_lod(0)
    dress("crimson", "tarred")
    SEA.hide_render = False
    if v == "shop":
        size(WIDTH, 0.5)
        look(SHOP_DIR, SHOP_T, SHOP_D)
        render("shop_pc")
    elif v == "shop_phone":
        # the shop's picture frame on a phone (about 640 x 320 px) and the whole screen of a phone (844 x 390 pt)
        size(640, 0.5)
        look(SHOP_DIR, SHOP_T, SHOP_D)
        render("shop_phone_frame")
    elif v == "three_quarter":
        size(WIDTH, 0.625)
        look((-0.68, -0.58, 0.30), (0, -3.0, 11.0), 92)
        render("three_quarter")
    elif v == "side":
        size(WIDTH, 0.625)
        look((-1, 0, 0.04), (0, -5.5, 12.5), 105, lens=50)
        render("side")
    elif v == "front":
        size(WIDTH, 0.625)
        look((-0.12, -1, 0.06), (0, 0, 13.0), 100)
        render("front")
    elif v == "rear":
        size(WIDTH, 0.625)
        look((-0.18, 1, 0.12), (0, 0, 12.0), 92)
        render("rear")
    elif v == "close_hull":
        size(WIDTH, 0.625)
        look((-0.85, -0.42, 0.12), (-1.0, -9.5, 2.6), 13, lens=45)
        render("close_hull")
    elif v == "close_sails":
        size(WIDTH, 0.625)
        look((-0.9, -0.38, 0.05), (-0.5, -12.5, 11.0), 30, lens=45)
        render("close_sails")
    elif v == "close_rigging":
        size(WIDTH, 0.625)
        look((-0.96, -0.22, -0.02), (-3.9, 0.4, 6.2), 9.5, lens=35)
        render("close_rigging")
    elif v == "close_deck":
        size(WIDTH, 0.625)
        aim(Vector((-2.6, 12.6, 7.4)), Vector((0.4, 1.5, 2.8)), lens=30)
        render("close_deck")
    elif v == "lods":
        # each version alone, same camera: LOD0 (close-up), LOD1 (mid distance), LOD2 (board piece)
        size(WIDTH, 0.625)
        for k in (0, 1, 2):
            show_lod(k)
            dress("crimson", "tarred")
            look((-0.68, -0.58, 0.30), (0, -3.0, 11.0), 92)
            render("lod%d" % k)
    elif v == "lods_wire":
        # wireframe of each version (Workbench), so the real triangle density shows
        size(WIDTH, 0.625)
        eng = scene.render.engine
        scene.render.engine = 'BLENDER_WORKBENCH'
        sh = scene.display.shading
        sh.light = 'STUDIO'
        sh.color_type = 'OBJECT'
        sh.show_object_outline = False
        sh.show_cavity = False
        sh.show_shadows = False
        SEA.hide_render = True
        vt = scene.view_settings.view_transform
        scene.view_settings.view_transform = 'Standard'
        for k in (0, 1, 2):
            show_lod(k)
            wires = []
            for o in objects(k):
                o.color = (0.86, 0.85, 0.82, 1.0)
                w = o.copy()
                w.data = o.data
                mod = w.modifiers.new("wire", 'WIREFRAME')
                mod.thickness = 0.02
                mod.use_even_offset = True
                mod.use_replace = True
                w.color = (0.08, 0.08, 0.09, 1.0)
                COLLS["LOD%d" % k].objects.link(w)
                wires.append(w)
            look((-0.68, -0.58, 0.30), (0, -3.0, 11.0), 92)
            render("lod%d_wire" % k)
            for w in wires:
                bpy.data.objects.remove(w, do_unlink=True)
        scene.render.engine = eng
        scene.view_settings.view_transform = vt
    elif v == "sails_grid":
        size(800, 0.5)
        for key in ("plain", "crimson", "striped", "night", "charter", "gull"):
            dress(key, "tarred")
            look(SHOP_DIR, SHOP_T, SHOP_D)
            render("sail_" + key)
    elif v == "hulls_grid":
        size(800, 0.5)
        for key in ("tarred", "white", "green", "copper", "blue", "ember"):
            dress("plain", key)
            look((-0.86, -0.48, 0.10), (0, -2.0, 4.0), 46, lens=50)
            render("hull_" + key)
print("DONE")
