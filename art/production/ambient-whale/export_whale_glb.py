# Q22 Stage D: the living whale for Studio's Import 3D, and its three clips as data.
#   blender -b ambient-whale/ambient_whale_rigged.blend --factory-startup --python ambient-whale/export_whale_glb.py -- <out_dir>
# Writes <out_dir>/whale.glb: the three LOD meshes skinned to the rig (bones named Whale_<bone>, so none shares a name
# with a mesh part), the approved Stage B textures, in studs at the ship's true scale (S studs a metre; the game scales
# the whale 1.5x on the board). No animation in the file.
# And <out_dir>/whale_motion.json: every bone's rest frame (Blender world axes, studs) and, for Swim (0-120), Surface
# (0-300) and Dive (0-240) at 30 fps, every bone's pose (matrix_basis: location in studs, quaternion w x y z) per
# frame; the rest frame of ATT_Spout (on the Head bone). tools/WhaleImport.luau turns these into KeyframeSequences on
# the imported rig (the change of axes is worked out there from the imported bones).
import json
import os
import sys

import bpy
from mathutils import Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0] if argv else "roblox_export/whale")
os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "tex")
S = 0.426126  # studs a metre: the ship's scale (the cosmetics use the same)
PREFIX = "Whale_"
FPS = 30
ACTIONS = {"Swim": (0, 120), "Surface": (0, 300), "Dive": (0, 240)}
LOOP = {"Swim": True, "Surface": False, "Dive": False}

scene = bpy.context.scene
vl = bpy.context.view_layer
rig = bpy.data.objects["AmbientWhale_Rig"]
meshes = [bpy.data.objects["AmbientWhale_LOD%d" % i] for i in range(3)]
A = rig.matrix_world.copy()
a_scale = A.to_scale()


def cols(m3):
    m3 = m3.normalized()
    return [list(m3.col[i]) for i in range(3)]


# 1. rest frames (pose at rest)
rig.data.pose_position = "REST"
vl.update()
rest = {}
for b in rig.data.bones:
    m = A @ b.matrix_local
    rest[PREFIX + b.name] = {
        "parent": (PREFIX + b.parent.name) if b.parent else None,
        "head": list(m.translation * S),
        "tail": list((A @ b.tail_local) * S),
        "axes": cols(m.to_3x3()),  # x, y (along the bone), z, in Blender world axes
    }
sp = bpy.data.objects["ATT_Spout"].matrix_world.copy()
spout = {"pos": list(sp.translation * S), "axes": cols(sp.to_3x3()), "bone": PREFIX + bpy.data.objects["ATT_Spout"].parent_bone}
rig.data.pose_position = "POSE"

# 2. the clips, frame by frame
rig.animation_data_create()
ad = rig.animation_data
motion, worst_scale = {}, 0.0
for name, (f0, f1) in ACTIONS.items():
    act = bpy.data.actions[name]
    ad.action = act
    if hasattr(ad, "action_slot") and len(getattr(act, "slots", [])) > 0:
        ad.action_slot = act.slots[0]
    frames = []
    for f in range(f0, f1 + 1):
        scene.frame_set(f)
        pose = {}
        for pb in rig.pose.bones:
            mb = pb.matrix_basis
            loc = mb.to_translation() * S * a_scale.x
            q = mb.to_quaternion()
            sc = mb.to_scale()
            worst_scale = max(worst_scale, abs(sc.x - 1), abs(sc.y - 1), abs(sc.z - 1))
            pose[PREFIX + pb.name] = [round(v, 6) for v in (loc.x, loc.y, loc.z, q.w, q.x, q.y, q.z)]
        frames.append(pose)
    motion[name] = frames
    print("CLIP", name, len(frames), "frames")
ad.action = None
for pb in rig.pose.bones:
    pb.matrix_basis = Matrix.Identity(4)
scene.frame_set(0)

# 3. the geometry: the rig and the meshes in studs at the origin, bones renamed
mesh_world = {ob.name: ob.matrix_world.copy() for ob in meshes}
for ob in list(bpy.data.objects):
    if ob.type == "EMPTY":
        bpy.data.objects.remove(ob, do_unlink=True)
for b in rig.data.bones:
    old = b.name
    b.name = PREFIX + old
    for ob in meshes:
        vg = ob.vertex_groups.get(old)
        if vg:
            vg.name = PREFIX + old
vl.update()
for o in scene.objects:
    o.select_set(False)
vl.objects.active = rig
rig.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
T = Matrix.Scale(S, 4) @ A
ebs = rig.data.edit_bones
connected = {eb.name: eb.use_connect for eb in ebs}
for eb in ebs:
    eb.use_connect = False
for eb in ebs:
    eb.transform(T)
for eb in ebs:
    eb.use_connect = connected[eb.name]
bpy.ops.object.mode_set(mode="OBJECT")
rig.matrix_world = Matrix.Identity(4)
for ob in meshes:
    ob.data.transform(Matrix.Scale(S, 4) @ mesh_world[ob.name])
    ob.matrix_parent_inverse = Matrix.Identity(4)
    ob.matrix_basis = Matrix.Identity(4)
vl.update()

# 4. one plain Principled material per texture set (what the glTF exporter and Import 3D read best)
missing = []


def img(fname, colour):
    p = os.path.join(TEX, fname)
    if not os.path.exists(p):
        missing.append(fname)
        return None
    im = bpy.data.images.load(p, check_existing=True)
    if not colour:
        im.colorspace_settings.name = "Non-Color"
    return im


def material(key, size):
    sfx = "" if size == 1024 else "_512"
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")

    def tex(fname, colour):
        im = img(fname, colour)
        if not im:
            return None
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = im
        return t

    t = tex("ambient-whale_albedo%s.png" % sfx, True)
    if t:
        nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    for f, sock in (("roughness", "Roughness"), ("metalness", "Metallic")):
        t = tex("ambient-whale_%s%s.png" % (f, sfx), False)
        if t:
            nt.links.new(t.outputs["Color"], b.inputs[sock])
    t = tex("ambient-whale_normal%s.png" % sfx, False)
    if t:
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nt.links.new(t.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], b.inputs["Normal"])
    return m


mats = {1024: material("Whale_1024", 1024), 512: material("Whale_512", 512)}
facts = {}
for i, ob in enumerate(meshes):
    ob.data.materials.clear()
    ob.data.materials.append(mats[1024 if i == 0 else 512])
    ob.name = "Whale_LOD%d" % i
    facts[ob.name] = sum(len(p.vertices) - 2 for p in ob.data.polygons)

# 5. export
for o in scene.objects:
    o.select_set(o == rig or o in meshes)
vl.objects.active = rig
kw = dict(filepath=os.path.join(OUT, "whale.glb"), export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
          export_materials="EXPORT", export_cameras=False, export_lights=False, export_animations=False, export_extras=False,
          export_skins=True, export_image_format="JPEG", export_jpeg_quality=90)
props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
if "export_vertex_color" in props:
    kw["export_vertex_color"] = "NONE"
if "export_rest_position_armature" in props:
    kw["export_rest_position_armature"] = True
if "export_def_bones" in props:
    kw["export_def_bones"] = False
bpy.ops.export_scene.gltf(**kw)

lo = [min(v.co[k] for v in meshes[0].data.vertices) for k in range(3)]
hi = [max(v.co[k] for v in meshes[0].data.vertices) for k in range(3)]
json.dump({
    "studs_per_metre": S, "fps": FPS, "loop": LOOP, "spout_frame": 120,
    "bones": rest, "spout": spout, "clips": motion,
    "tris": facts, "lod0_bbox_blender_studs": {"min": lo, "max": hi},
    "worst_scale_change": worst_scale, "missing_images": missing,
    "glb_mb": round(os.path.getsize(kw["filepath"]) / 1e6, 2),
}, open(os.path.join(OUT, "whale_motion.json"), "w"))
print("EXPORTED whale.glb", facts, "missing", missing, "worst scale", worst_scale)
