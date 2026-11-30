"""A quick look at the spawn harbor without Roblox Studio: imports out/SpawnHarbor.glb, colours each piece from its
name (<Model>__<Material>__C_<hex>, N_ = glowing), adds water, a low sun and the moored ship's place, and renders the
plan view (as ChatGPT's numbered plan) and the eye-level view to out/look-*.png. For Claude's own checks; the real
look is the Studio preview (Phase3Harbor P.buildSpawn()).

    blender -b --factory-startup --python prototypes/spawn-harbor/render.py
"""

import math
import os

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")

for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=os.path.join(OUT, "SpawnHarbor.glb"))


def srgb(hexc):
    c = [int(hexc[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]


for obj in bpy.context.scene.objects:
    if obj.type != "MESH":
        continue
    parts = obj.name.split("__")
    if len(parts) < 3:
        obj.hide_render = True
        continue
    material, code = parts[1], parts[2]
    glow, hexc = code.startswith("N_"), code[2:8]
    mat = bpy.data.materials.new(obj.name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*srgb(hexc), 1)
    bsdf.inputs["Roughness"].default_value = 0.35 if material in ("Metal", "Ice", "SmoothPlastic") else 0.85
    if glow:
        bsdf.inputs["Emission Color"].default_value = (*srgb(hexc), 1)
        bsdf.inputs["Emission Strength"].default_value = 6.0
    obj.data.materials.clear()
    obj.data.materials.append(mat)

# the water (Blender Z up after the glTF import; the town's origin is at the water under the quay's middle)
bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, -0.05))
water = bpy.context.object
wm = bpy.data.materials.new("Water")
wm.use_nodes = True
wb = next(n for n in wm.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
wb.inputs["Base Color"].default_value = (*srgb("1E4652"), 1)
wb.inputs["Roughness"].default_value = 0.12
water.data.materials.append(wm)

# a stand-in hull where the real ShipLarge moors (the anchor "ship"; the glTF round trip keeps Blender axes)
bpy.ops.mesh.primitive_cube_add(size=1, location=(-42.2, -2.0, 1.5))
hull = bpy.context.object
hull.scale = (6.5, 22, 3.6)
hm = bpy.data.materials.new("Hull")
hm.use_nodes = True
next(n for n in hm.node_tree.nodes if n.type == "BSDF_PRINCIPLED").inputs["Base Color"].default_value = (*srgb("4A3A2C"), 1)
hull.data.materials.append(hm)

scene = bpy.context.scene
try:
    scene.render.engine = "BLENDER_EEVEE"
except TypeError:
    scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x, scene.render.resolution_y = 1280, 720
scene.render.film_transparent = False
world = scene.world or bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs["Color"].default_value = (*srgb("C99A72"), 1)
bg.inputs["Strength"].default_value = 0.55

sun_data = bpy.data.lights.new("Sun", "SUN")
sun_data.energy = 3.2
sun_data.color = (1.0, 0.82, 0.62)
sun = bpy.data.objects.new("Sun", sun_data)
scene.collection.objects.link(sun)
sun.rotation_euler = (math.radians(62), 0, math.radians(140))

cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam


def shoot(name, at, look, lens):
    cam.location = Vector(at)
    direction = Vector(look) - Vector(at)
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    cam_data.lens = lens
    scene.render.filepath = os.path.join(OUT, f"look-{name}.png")
    bpy.ops.render.render(write_still=True)


# The town's front (the sea, the steps) is at -Y: the first two cameras stand in front of the quay looking back at the
# houses, like ChatGPT's pictures; the third is a player at the spawn looking out to sea.
shoot("plan", (0, -78, 70), (0, -2, 2), 30)
shoot("eye", (6, -27, 8.5), (-2, 10, 7), 22)
shoot("spawn", (0, 8.5, 9.5), (0, -14, 5), 20)
