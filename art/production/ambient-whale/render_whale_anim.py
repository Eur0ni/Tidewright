"""Preview of the living whale's motion (5 Dec): the three actions back to back in the bay - surface and breathe,
two swim loops, dive - as one video, plus a contact sheet per action. Workbench with the baked skin (fast; a motion
preview, not a lighting test). The whale travels forward at 1.2 m/s as the game would move it; the camera rides
along. The spout is a white placeholder puff (the game's particles go at ATT_Spout). Read only.

  blender -b ambient_whale_rigged.blend --factory-startup --python render_whale_anim.py -- anim [step=2] [res=640]
"""
import bpy, os, sys, math
from mathutils import Vector, Matrix
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "roblox-brain", "tools", "blender-anim"))
import animkit as AK

A = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.join(HERE, A[0])
OPT = dict(a.split("=", 1) for a in A[1:] if "=" in a)
STEP = int(OPT.get("step", 2))
RES = int(OPT.get("res", 640))
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
arm = bpy.data.objects["AmbientWhale_Rig"]
for k in ("LOD1", "LOD2"):
    bpy.data.objects["AmbientWhale_" + k].hide_render = True
acts = {n: bpy.data.actions[n] for n in ("Surface", "Swim", "Dive")}

# ---------------------------------------------------------------- the sequence (NLA)
ad = arm.animation_data or arm.animation_data_create()
ad.action = None
track = ad.nla_tracks.new()
SEQ = [("Surface", 300), ("Swim", 120), ("Swim", 120), ("Dive", 240)]
ranges, start = {}, 1
for name, ln in SEQ:
    st = track.strips.new("%s_%d" % (name, start), start, acts[name])
    if hasattr(st, "action_slot") and st.action_slot is None and len(acts[name].slots):
        st.action_slot = acts[name].slots[0]
    st.extrapolation = "NOTHING"
    ranges.setdefault(name, (start, start + ln - 1))
    start += ln
END = start - 1
sc.frame_start, sc.frame_end = 1, END
arm.location = (0, 0, 0)                              # forward travel, as the game would move the model
arm.keyframe_insert("location", frame=1)
arm.location = (0, -1.2 * END / 30.0, 0)
arm.keyframe_insert("location", frame=END)
for fc in AK.fcurves(arm):
    for kp in fc.keyframe_points:
        kp.interpolation = "LINEAR"

# ---------------------------------------------------------------- water, sky, spout, camera
me = bpy.data.meshes.new("Sea")
me.from_pydata([(-200, -230, 0.62), (200, -230, 0.62), (200, 170, 0.62), (-200, 170, 0.62)], [], [(0, 1, 2, 3)])
sea = bpy.data.objects.new("Sea", me)
sc.collection.objects.link(sea)
mat = bpy.data.materials.new("SeaPreview")
mat.diffuse_color = (0.06, 0.11, 0.14, 0.8)    # (0.62 showed the deep parts as clearly as the surface)
for attr, val in (("surface_render_method", "BLENDED"), ("blend_method", "BLEND")):
    try:
        setattr(mat, attr, val)
    except Exception:
        pass
me.materials.append(mat)
spout_att = bpy.data.objects.get("ATT_Spout")
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0)
puff = bpy.context.active_object
puff.name = "SpoutPlaceholder"
pm = bpy.data.materials.new("SpoutPreview")
pm.diffuse_color = (0.93, 0.95, 0.96, 1.0)
puff.data.materials.append(pm)
sc.frame_set(1)
if spout_att:
    base = spout_att.matrix_world.translation.copy()
    puff.parent = spout_att
    puff.matrix_world = Matrix.Translation(base + Vector((0.25, -0.35, 1.6)))
s0 = ranges["Surface"][0]
for f, s in ((s0 + 118, (0.01, 0.01, 0.01)), (s0 + 124, (0.45, 0.45, 1.5)), (s0 + 150, (0.9, 0.9, 2.2)),
             (s0 + 162, (0.01, 0.01, 0.01))):
    puff.scale = s
    puff.keyframe_insert("scale", frame=f)
sc.world = sc.world or bpy.data.worlds.new("W")
sc.world.color = (0.62, 0.66, 0.70)
cd = bpy.data.cameras.new("C")
cd.lens = 32
cd.clip_end = 2000
cam = bpy.data.objects.new("C", cd)
sc.collection.objects.link(cam)
cam.parent = arm
cam.location = Vector((26.0, -16.0, 7.5))
cam.rotation_euler = (Vector((0.0, -1.0, -1.5)) - cam.location).to_track_quat("-Z", "Y").to_euler()
sc.camera = cam

# ---------------------------------------------------------------- render settings
r = sc.render
r.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type = "STUDIO", "TEXTURE"
sh.show_shadows = False
r.resolution_x, r.resolution_y, r.resolution_percentage = RES, RES * 9 // 16, 100
for name, (s, e) in ranges.items():                    # one sheet per action, ten frames each
    AK.contact_sheet(os.path.join(OUT, "sheet-%s.png" % name.lower()), s, e, count=10, columns=5, size=320, camera=cam)
    print("SHEET", name, s, e)
r.fps = 30 // STEP
sc.frame_step = STEP
try:
    r.image_settings.media_type = "VIDEO"
except Exception:
    pass
r.image_settings.file_format = "FFMPEG"
r.ffmpeg.format = "MPEG4"
r.ffmpeg.codec = "H264"
try:
    r.ffmpeg.constant_rate_factor = "MEDIUM"
except Exception:
    pass
r.filepath = os.path.join(OUT, "whale-preview-")
bpy.ops.render.render(animation=True)
print("VIDEO", [f for f in os.listdir(OUT) if f.startswith("whale-preview")])
