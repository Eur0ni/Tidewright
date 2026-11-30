"""Textured checkpoint renders of tidewright_ship.blend (EEVEE, moody late-afternoon light, a dark sea).

blender -b tidewright_ship.blend --factory-startup --python render_textured.py -- <out_dir> [views] [width]
views (comma list, default all): shop, shop_phone, three_quarter, side, front, rear, close_hull, close_sails,
  close_rigging, close_deck, lods, lods_wire, sails_grid, hulls_grid
Every picture uses the texture set that will really be uploaded for that LOD (textures/export/lod0, lod1, lod2).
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
sun_data.color = (1.0, 0.84, 0.70)   # warm, but not so orange that it turns burgundy cloth to orange-red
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


# ------------------------------------------------------------------ the ship, LODs, texture sets and cosmetics
HERE = os.path.dirname(os.path.abspath(bpy.data.filepath))
EXPORT = os.path.join(HERE, "textures", "export")
COLLS = {c.name: c for c in bpy.data.collections}
SHIP_COLLS = ["LOD0", "LOD1", "LOD2", "LOD2_Roblox"]
ROOT = bpy.data.objects["Ship"]


def show(name, heel=0.0):
    """Show one version of the ship. heel (degrees) leans her to starboard so the port bottom lifts out of the water."""
    for k in SHIP_COLLS:
        if k in COLLS:
            COLLS[k].hide_render = k != name
            COLLS[k].hide_viewport = k != name
    ROOT.rotation_euler = (0, math.radians(heel), 0)
    ROOT.location = (0, 0, 0.25 if heel else 0.0)


def objects(name):
    return [o for o in COLLS[name].objects if o.type == 'MESH']


def use_textures(folder):
    """Point every material at the texture set that will really be uploaded for this LOD (same file names)."""
    for img in bpy.data.images:
        if img.source != 'FILE' or not img.filepath:
            continue
        cand = os.path.join(EXPORT, folder, os.path.basename(bpy.path.abspath(img.filepath)))
        if os.path.exists(cand):
            img.filepath = cand
            img.reload()


def flat_sail(key):
    """LOD2: the sail as it is uploaded for the board piece: the 256 px colour map only, one roughness value."""
    name = "SailFlat." + key
    mat = bpy.data.materials.get(name)
    if mat:
        return mat
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    b.inputs["Roughness"].default_value = 0.88
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(os.path.join(EXPORT, "lod2", "sail_%s_albedo.png" % key), check_existing=False)
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    return mat


def dress(sail="crimson", hull="tarred"):
    """Put a sail and a hull cosmetic on every version (swapping slot materials, as the game will)."""
    for name in SHIP_COLLS:
        for o in objects(name):
            for slot in o.material_slots:
                base = slot.material.name.split(".")[0] if slot.material else None
                if base in ("Sail", "SailFlat"):
                    slot.material = flat_sail(sail) if name == "LOD2_Roblox" else bpy.data.materials["Sail." + sail]
                elif base in ("Hull_Planks", "Hull_Bottom", "Trim"):
                    slot.material = bpy.data.materials["%s.%s" % (base, hull)]
                elif base == "Body_LOD2":
                    slot.material = bpy.data.materials["Body_LOD2." + hull]


def captain(rgb):
    for mname in ("Captain_Colour", "Captain_Flat"):
        m = bpy.data.materials.get(mname)
        node = m.node_tree.nodes.get("CaptainTint") if m else None
        if node:
            node.outputs[0].default_value = rgb


def lin(c):
    f = lambda x: (x / 255.0) / 12.92 if x / 255.0 <= 0.04045 else ((x / 255.0 + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)


SEATS = [("Red", (213, 94, 0)), ("Blue", (86, 180, 233)), ("Yellow", (240, 228, 66)),
         ("Green", (0, 158, 115)), ("Purple", (204, 121, 167)), ("White", (237, 230, 214))]
captain(lin(SEATS[0][1]))
SHOP_DIR, SHOP_T, SHOP_D = (-0.80, -0.59, 0.07), (0, -4.0, 13.0), 96
TQ_DIR, TQ_T, TQ_D = (-0.68, -0.58, 0.30), (0, -3.0, 11.0), 92
HULL_DIR, HULL_T, HULL_D = (-0.86, -0.48, 0.08), (0, -2.0, 3.6), 46
SAIL_KEYS = ("plain", "crimson", "striped", "night", "charter", "gull")
HULL_KEYS = ("tarred", "white", "green", "copper", "blue", "ember")

for v in VIEWS:
    show("LOD0")
    use_textures("lod0")          # every LOD0 picture uses the set that will be uploaded for LOD0
    dress("crimson", "tarred")
    SEA.hide_render = False
    if v == "shop":
        size(WIDTH, 0.5)
        look(SHOP_DIR, SHOP_T, SHOP_D)
        render("shop_pc")
    elif v == "shop_phone":
        size(640, 0.5)
        look(SHOP_DIR, SHOP_T, SHOP_D)
        render("shop_phone_frame")
    elif v == "three_quarter":
        size(WIDTH, 0.625)
        look(TQ_DIR, TQ_T, TQ_D)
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
        # each version with its REAL texture set: LOD0 1024/512, LOD1 512/256, LOD2 the 512 atlas + 256 sails.
        # Two pictures each: the same three-quarter camera, and a bow close-up where the texture size shows most.
        size(WIDTH, 0.625)
        for name, folder, tag in (("LOD0", "lod0", "lod0"), ("LOD1", "lod1", "lod1"), ("LOD2_Roblox", "lod2", "lod2")):
            show(name)
            use_textures(folder)
            dress("crimson", "tarred")
            look(TQ_DIR, TQ_T, TQ_D)
            render(tag + "_real")
            look((-0.85, -0.42, 0.16), (-1.0, -8.5, 4.5), 26, lens=45)
            render(tag + "_real_close")
    elif v == "lods_wire":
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
        for name, tag in (("LOD0", "lod0"), ("LOD1", "lod1"), ("LOD2_Roblox", "lod2")):
            show(name)
            wires = []
            for o in objects(name):
                o.color = (0.86, 0.85, 0.82, 1.0)
                w = o.copy()
                w.data = o.data
                mod = w.modifiers.new("wire", 'WIREFRAME')
                mod.thickness = 0.02
                mod.use_even_offset = True
                mod.use_replace = True
                w.color = (0.08, 0.08, 0.09, 1.0)
                COLLS[name].objects.link(w)
                wires.append(w)
            look(TQ_DIR, TQ_T, TQ_D)
            render(tag + "_wire")
            for w in wires:
                bpy.data.objects.remove(w, do_unlink=True)
        scene.render.engine = eng
        scene.view_settings.view_transform = vt
    elif v == "sails_grid":
        size(800, 0.5)
        for key in SAIL_KEYS:
            dress(key, "tarred")
            look(SHOP_DIR, SHOP_T, SHOP_D)
            render("sail_" + key)
    elif v == "hulls_grid":
        # hull items are shown with the ship heeled 14 degrees (as when she leans in the wind), from a low camera:
        # the whole side and part of the bottom lift out of the water, so a bottom cosmetic can be judged
        size(800, 0.5)
        for key in HULL_KEYS:
            show("LOD0", heel=14.0)
            dress("plain", key)
            look(HULL_DIR, HULL_T, HULL_D)
            render("hull_" + key)
        show("LOD0")
        dress("plain", "copper")
        look(HULL_DIR, HULL_T, HULL_D)
        render("hull_copper_upright")
        size(WIDTH, 0.5)
        dress("crimson", "copper")
        look(SHOP_DIR, SHOP_T, SHOP_D)
        render("shop_copper")
print("DONE")
