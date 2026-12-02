"""The banner's wind animation, actually played: a short MP4 (two loops of the 2 s cycle) and eight stills from one
loop, rendered from the rig in <name>_banner_stageb.blend with the baked game texture (Workbench, textured).
  blender -b <name>/<name>_banner_stageb.blend --factory-startup --python render_banner_anim.py -- <name>/anim
"""
import bpy, os, sys, math
from mathutils import Vector
OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
ban = next(o for o in sc.objects if o.type == "MESH" and o.name.startswith("Banner_"))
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
eye = Vector((L * 0.95, 0.35 * L, c.z + 0.55 * L))
cam.location = eye
cam.rotation_euler = (Vector((0, c.y + 0.05 * L, c.z - 0.1 * L)) - eye).to_track_quat("-Z", "Y").to_euler()
sc.render.resolution_x, sc.render.resolution_y = 960, 540
# eight stills from one loop
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 88
for k in range(8):
    f = int(k * 60 / 8)
    sc.frame_set(f)
    sc.render.filepath = os.path.join(OUT, "f%02d.jpg" % f)
    bpy.ops.render.render(write_still=True)
    print("WROTE f%02d" % f)
# the video: frames 0..119 (two loops), 30 fps
try:
    sc.render.image_settings.media_type = "VIDEO"
except Exception:
    pass
sc.render.image_settings.file_format = "FFMPEG"
sc.render.ffmpeg.format = "MPEG4"
sc.render.ffmpeg.codec = "H264"
try:
    sc.render.ffmpeg.constant_rate_factor = "MEDIUM"
except Exception:
    pass
sc.frame_start, sc.frame_end = 0, 119
sc.render.fps = 30
sc.render.filepath = os.path.join(OUT, "wind_")
bpy.ops.render.render(animation=True)
print("WROTE video")
