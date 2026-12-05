"""Clay renders of one harbor building or kit piece (read only).
  blender -b <name>/<name>.blend --factory-startup --python render_arch.py -- <out_dir> [tag]
Views: front elevation, street level (eye 1.6 m), three-quarter, rear three-quarter, roof level, wireframe, side.
Workbench with shadows so recesses and overhangs read. A 1.75 m (5 stud) figure stands in for the player.
"""
import bpy, os, sys, math
from mathutils import Vector

A = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(A[0])
TAG = A[1] if len(A) > 1 else ""
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
obs = [o for o in sc.objects if o.type == "MESH"]
main = [o for o in obs if not o.name.startswith("ScalePlayer")]
pts = [o.matrix_world @ v.co for o in main for v in o.data.vertices]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
c = (lo + hi) / 2
size = max(hi - lo)
bpy.ops.mesh.primitive_plane_add(size=size * 5, location=(c.x, c.y, -0.002))
ground = bpy.context.active_object
gm = bpy.data.materials.get("Ground") or bpy.data.materials.new("Ground")
gm.diffuse_color = (0.66, 0.64, 0.60, 1)
ground.data.materials.append(gm)
wire = None
for o in main:
    w = o.copy()
    w.data = o.data.copy()
    sc.collection.objects.link(w)
    md = w.modifiers.new("W", "WIREFRAME")
    md.thickness, md.use_replace = size * 0.0012, True
    wmat = bpy.data.materials.new("Wire")
    wmat.diffuse_color = (0.1, 0.1, 0.12, 1)
    w.data.materials.clear()
    w.data.materials.append(wmat)
    w.hide_render = True
    wire = w
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type = "STUDIO", "MATERIAL"
try:
    sh.studio_light = "outdoor.sl"
except Exception:
    pass
sh.show_cavity, sh.cavity_type, sh.show_shadows, sh.shadow_intensity = True, "BOTH", True, 0.45
sh.show_object_outline = False
sc.display.light_direction = (0.45, -0.55, 0.7)
sc.display.render_aa = "8"
sc.world = sc.world or bpy.data.worlds.new("W")
sc.world.color = (0.80, 0.84, 0.88)
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 90
sc.view_settings.view_transform = "Standard"
cd = bpy.data.cameras.new("C")
cd.clip_end = 2000
cam = bpy.data.objects.new("C", cd)
sc.collection.objects.link(cam)
sc.camera = cam


def shoot(name, eye, target, lens=35, ortho=None, res=(1400, 1000), wired=False):
    for o in main:
        o.hide_render = wired
    if wire:
        for o in sc.objects:
            if o.name.startswith(tuple(m.name for m in main)) and o not in main:
                o.hide_render = not wired
    sc.render.resolution_x, sc.render.resolution_y = res
    if ortho:
        cd.type, cd.ortho_scale = "ORTHO", ortho
    else:
        cd.type, cd.lens = "PERSP", lens
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, TAG + name)
    bpy.ops.render.render(write_still=True)


d = size
shoot("1-front-elevation.jpg", (c.x, lo.y - 50, c.z), c, ortho=max(hi.x - lo.x, (hi.z - lo.z) * 1.4) * 1.12)
shoot("2-street-level.jpg", (c.x - 0.55 * d, lo.y - 1.05 * d, 1.6), (c.x, c.y, c.z * 0.75), lens=24)
shoot("3-three-quarter.jpg", (c.x - 1.3 * d, lo.y - 1.6 * d, c.z + 0.9 * d), c, lens=35)
shoot("4-rear.jpg", (c.x + 1.3 * d, hi.y + 1.6 * d, c.z + 0.5 * d), c, lens=35)
shoot("5-roof-level.jpg", (c.x + 0.9 * d, lo.y - 0.9 * d, hi.z + 0.5 * d), (c.x, c.y, hi.z * 0.8), lens=35)
shoot("6-wire.jpg", (c.x - 1.3 * d, lo.y - 1.6 * d, c.z + 0.9 * d), c, lens=35, wired=True)
shoot("7-side.jpg", (hi.x + 50, c.y, c.z), c, ortho=max(hi.y - lo.y, (hi.z - lo.z) * 1.4) * 1.12)
