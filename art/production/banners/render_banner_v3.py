"""Previews of the v3 wind states (Workbench, the baked game texture): a contact sheet of one loop per state and,
with video=1, an MP4 of each state (two loops).
  blender -b <name>/<name>_banner_anim_v3.blend --factory-startup --python render_banner_v3.py -- <name> [video=1]
  -> <name>/anim_v3/<state>-sheet.png (three-quarter), <state>-top.png (from above), <state>_0000-....mp4
  (the PNG strips are converted to JPG for the repo and the review sheets, Q14)
"""
import bpy, os, sys, math, json
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "roblox-brain", "tools", "blender-anim")))
import animkit as AK
A = sys.argv[sys.argv.index("--") + 1:]
NAME = A[0]
OPT = dict(a.split("=", 1) for a in A[1:] if "=" in a)
OUT = os.path.join(HERE, NAME, "anim_v3")
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == "ARMATURE")
ban = next(o for o in sc.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers))
pts = [ban.matrix_world @ v.co for v in ban.data.vertices]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
c = (lo + hi) / 2
L = hi.y - lo.y
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type, sh.show_cavity, sh.show_shadows, sh.shadow_intensity = "STUDIO", "TEXTURE", True, True, 0.4
sh.show_backface_culling = False
sc.display.light_direction = (0.5, 0.3, 0.8)
sc.display.render_aa = "8"
sc.world = sc.world or bpy.data.worlds.new("W")
sc.world.color = (0.66, 0.74, 0.80)
sc.view_settings.view_transform = "Standard"
cd = bpy.data.cameras.new("C")
cam = bpy.data.objects.new("C", cd)
sc.collection.objects.link(cam)
sc.camera = cam
cd.lens = 35
eye = Vector((L * 0.95, 0.35 * L, c.z + 0.55 * L))       # the same camera as the v2 previews
cam.location = eye
cam.rotation_euler = (Vector((0, c.y + 0.05 * L, c.z - 0.1 * L)) - eye).to_track_quat("-Z", "Y").to_euler()
sc.render.resolution_x, sc.render.resolution_y = 960, 540
td = bpy.data.cameras.new("T")
td.type, td.ortho_scale = "ORTHO", L * 1.25
top = bpy.data.objects.new("T", td)
sc.collection.objects.link(top)
top.location = (0.0, c.y, hi.z + 5.0)
top.rotation_euler = (0.0, 0.0, -1.5708)                 # the cloth runs left to right from the staff (left)
sc.render.fps = 30
for act in sorted((a for a in bpy.data.actions if a.name.startswith("Wind_")), key=lambda a: a.frame_range[1]):
    AK.assign(arm, act)
    AK.make_cyclic(arm)                                     # the video's second loop (this file is not saved)
    N = int(round(act.frame_range[1]))
    st = act.name[5:].lower()
    frames = AK.contact_sheet(os.path.join(OUT, "%s-sheet.png" % st), 0, N - N // 8, count=8, columns=4, size=480, camera=cam)
    print("SHEET", st, N, frames)
    # from straight above: the cloth seen edge-on, so the travelling wave and the fly end's swing show as a curve
    top_frames = AK.contact_sheet(os.path.join(OUT, "%s-top.png" % st), 0, N - N // 8, count=8, columns=4, size=480, camera=top)
    if OPT.get("video") == "1":
        try:                                                # Blender 5: the video type first, then FFMPEG
            sc.render.image_settings.media_type = "VIDEO"
        except Exception:
            pass
        sc.render.image_settings.file_format = "FFMPEG"
        sc.render.ffmpeg.format, sc.render.ffmpeg.codec = "MPEG4", "H264"
        sc.frame_start, sc.frame_end = 0, 2 * N - 1
        sc.render.filepath = os.path.join(OUT, "%s_" % st)
        bpy.ops.render.render(animation=True)
        print("VIDEO", st)
        try:
            sc.render.image_settings.media_type = "IMAGE"
        except Exception:
            pass
