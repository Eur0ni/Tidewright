# Preview renders of the living-world animals (Cycles, a soft sky and a low warm sun, grey-blue ground): each animal
# from the side, above and three-quarter, in a light pose. Called by build_life.py / build_life2.py with "render".
import math
import os

import bpy
from mathutils import Euler, Vector


def setup(sc):
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 24
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = 900, 600
    sc.render.image_settings.file_format = "JPEG"
    w = bpy.data.worlds.new("Sky")
    w.use_nodes = True
    bg = w.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.42, 0.5, 0.56, 1)
    bg.inputs["Strength"].default_value = 0.9
    sc.world = w
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.2
    sun.data.color = (1.0, 0.9, 0.78)
    sun.rotation_euler = Euler((math.radians(55), 0, math.radians(40)))
    sc.collection.objects.link(sun)
    cd = bpy.data.cameras.new("Cam")
    cam = bpy.data.objects.new("Cam", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    return cam


def look(cam, target, offset, lens=60):
    cam.data.lens = lens
    cam.location = Vector(target) + Vector(offset)
    cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()


def pose(rig, rots):
    for bn, (ax, deg) in rots.items():
        pb = rig.pose.bones.get(bn)
        if pb:
            pb.rotation_mode = "XYZ"
            e = [0.0, 0.0, 0.0]
            e["XYZ".index(ax)] = math.radians(deg)
            pb.rotation_euler = Euler(e)


def centre(ob):
    bb = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    return sum(bb, Vector()) / 8, max((a - b).length for a in bb for b in bb)


def run(objs, outdir, views=None):
    os.makedirs(outdir, exist_ok=True)
    sc = bpy.context.scene
    cam = setup(sc)
    meshes = [o for o in objs if o.type == "MESH"]
    for ob in meshes:
        for o in meshes:
            o.hide_render = o is not ob
        c, size = centre(ob)
        rig = ob.parent
        if rig is not None and views and ob.name in views.get("pose", {}):
            pose(rig, views["pose"][ob.name])
        for tag, off in (("side", (size * 1.6, 0, size * 0.1)), ("top", (0.001, 0, size * 1.9)),
                         ("q34", (size * 1.0, -size * 0.9, size * 0.8))):
            look(cam, c, off)
            sc.render.filepath = os.path.join(outdir, "%s-%s.jpg" % (ob.name, tag))
            bpy.ops.render.render(write_still=True)
            print("WROTE", sc.render.filepath)
    for o in meshes:
        o.hide_render = False
