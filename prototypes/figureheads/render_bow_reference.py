"""Bow reference renders for the figurehead stage (FIGUREHEADS-BRIEF.md: "one render of the bare v2 bow from the side
and three-quarter, with a 1 m grid, for ChatGPT to paint on").

Opens the approved ship (read only, never saved), shows LOD0 as untextured clay, draws a 1 m grid behind the bow, the
waterline, and the ATT_Figurehead mount with its axes (red = forward, blue = up along the stem), and measures how much
room a figurehead has before it touches the bowsprit, the bobstay and the jib.

  blender -b ../blender-ship/tidewright_ship.blend --factory-startup --python render_bow_reference.py -- <out dir>

Workbench only (fast, no textures needed, works on the second laptop's Intel GPU).
"""
import bpy, bmesh, math, os, sys, json
from mathutils import Vector, Matrix

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(ARGS[0] if ARGS else os.path.join(os.path.dirname(__file__), "bow-reference"))
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene

# ---------------------------------------------------------------- show LOD0 only, as clay
for c in bpy.data.collections:
    if c.name in ("LOD1", "LOD2", "LOD2_Roblox"):
        c.hide_render = True
for o in bpy.data.objects:
    if o.type == "MESH":
        o.color = (0.72, 0.70, 0.66, 1.0) if o.name != "Sails_LOD0" else (0.86, 0.85, 0.82, 1.0)

att = bpy.data.objects["ATT_Figurehead"]
M = att.matrix_world.copy()
mount = M.translation.copy()
fwd = (M.to_3x3() @ Vector((0, -1, 0))).normalized()  # the bow is -Y
up = (M.to_3x3() @ Vector((0, 0, 1))).normalized()



def free_run(direction, names=("Spars_LOD0", "Rigging_LOD0", "Sails_LOD0"), start=0.05, far=12.0):
    """Metres from the mount along `direction` before the first spar, rope or sail (LOD0 only, before any marker
    exists so the rays can't hit them). The stem itself is left out: the figurehead sits on it."""
    best = (far, None)
    for n in names:
        ob = bpy.data.objects[n]
        inv = ob.matrix_world.inverted()
        o_l = inv @ (mount + direction * start)
        d_l = (inv.to_3x3() @ direction).normalized()
        hit, loc, _, _ = ob.ray_cast(o_l, d_l, distance=far)
        if hit:
            dist = ((ob.matrix_world @ loc) - mount).length
            if dist < best[0]:
                best = (round(dist, 3), n)
    return best


RAYS = {
    "along the mount's forward axis (red)": fwd,
    "along the mount's up axis (blue)": up,
    "straight up": Vector((0, 0, 1)),
    "straight ahead, level": Vector((0, -1, 0)),
    "ahead, 45 deg up": Vector((0, -1, 1)).normalized(),
}
FREE = {k: free_run(v) for k, v in RAYS.items()}

coll = bpy.data.collections.new("BowReference")
scene.collection.children.link(coll)


def new_obj(name, bm, color):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    ob.color = color
    coll.objects.link(ob)
    return ob


def strip(bm, a, b, normal, width):
    """A flat quad from a to b, `width` wide, facing `normal`."""
    d = (b - a).normalized()
    side = d.cross(normal).normalized() * (width / 2)
    vs = [bm.verts.new(p) for p in (a - side, b - side, b + side, a + side)]
    bm.faces.new(vs)


def rod(bm, a, b, r, seg=10):
    d = b - a
    rot = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
    m = Matrix.Translation(a) @ rot
    bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r, depth=d.length,
                          matrix=m @ Matrix.Translation((0, 0, d.length / 2)))


# 1 m grid on a plane behind the bow (seen from starboard, +X), from 3 m behind the mount to 12 m ahead of it
GX = -6.0
Y0, Y1 = math.floor(mount.y - 12), math.ceil(mount.y + 9)
Z0, Z1 = -4, 13
bm = bmesh.new()
for y in range(Y0, Y1 + 1):
    w = 0.05 if y % 5 == 0 else 0.022
    strip(bm, Vector((GX, y, Z0)), Vector((GX, y, Z1)), Vector((1, 0, 0)), w)
for z in range(Z0, Z1 + 1):
    w = 0.05 if z % 5 == 0 else 0.022
    strip(bm, Vector((GX, Y0, z)), Vector((GX, Y1, z)), Vector((1, 0, 0)), w)
new_obj("Grid1m", bm, (0.36, 0.40, 0.46, 1))

# the same grid on the floor plane under the bow (for the top and three-quarter views), at the waterline
bm = bmesh.new()
for y in range(Y0, Y1 + 1):
    strip(bm, Vector((-6, y, -0.02)), Vector((6, y, -0.02)), Vector((0, 0, 1)), 0.05 if y % 5 == 0 else 0.022)
for x in range(-6, 7):
    strip(bm, Vector((x, Y0, -0.02)), Vector((x, Y1, -0.02)), Vector((0, 0, 1)), 0.05 if x % 5 == 0 else 0.022)
floor = new_obj("Floor1m", bm, (0.36, 0.40, 0.46, 1))
floor.hide_render = True  # only the top view shows it (it would cut through the hull below the waterline)

# waterline on the back grid
bm = bmesh.new()
strip(bm, Vector((GX + 0.01, Y0, 0)), Vector((GX + 0.01, Y1, 0)), Vector((1, 0, 0)), 0.09)
new_obj("Waterline", bm, (0.10, 0.35, 0.65, 1))

# mount: a ball and its axes, 1.5 m long
bm = bmesh.new()
bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.16, matrix=Matrix.Translation(mount))
new_obj("Mount", bm, (0.85, 0.15, 0.10, 1))
bm = bmesh.new()
rod(bm, mount, mount + fwd * 1.5, 0.05)
new_obj("MountForward", bm, (0.85, 0.15, 0.10, 1))
bm = bmesh.new()
rod(bm, mount, mount + up * 1.5, 0.05)
new_obj("MountUp", bm, (0.12, 0.30, 0.85, 1))


def label(text, loc, size, rot, color=(0.08, 0.08, 0.08, 1)):
    cu = bpy.data.curves.new("T_" + text[:12], "FONT")
    cu.body = text
    cu.size = size
    ob = bpy.data.objects.new("T_" + text[:12], cu)
    ob.location = loc
    ob.rotation_euler = rot
    ob.color = color
    coll.objects.link(ob)
    return ob


side_rot = (math.radians(90), 0, math.radians(90))  # text on the back grid, read from +X (bow on the left)
LX = mount.y - 9.0  # metre labels down the left of the side view
for z in range(Z0, Z1 + 1, 2):
    label("%d m" % z, (GX + 0.02, LX, z + 0.12), 0.38, side_rot)
label("waterline", (GX + 0.02, LX - 2.4, 0.15), 0.38, side_rot, (0.10, 0.35, 0.65, 1))
# in the clear space under the bobstay, ending before the stem
label("ATT_Figurehead, 25 deg", (GX + 0.02, mount.y - 7.0, 1.0), 0.42, side_rot, (0.85, 0.15, 0.10, 1))

# ---------------------------------------------------------------- clearances
dg = bpy.context.evaluated_depsgraph_get()


def nearest(obj_name, pred=lambda p: True):
    ob = bpy.data.objects[obj_name].evaluated_get(dg)
    me = ob.to_mesh()
    best, bp = 1e9, None
    for v in me.vertices:
        p = ob.matrix_world @ v.co
        if pred(p):
            d = (p - mount).length
            if d < best:
                best, bp = d, p
    ob.to_mesh_clear()
    return round(best, 3), (tuple(round(c, 2) for c in bp) if bp else None)


ahead = lambda p: p.y < mount.y + 0.5
facts = {
    "mount_blender_m": [round(c, 3) for c in mount],
    "mount_forward_axis": [round(c, 3) for c in fwd],
    "mount_up_axis": [round(c, 3) for c in up],
    "mount_height_above_waterline_m": round(mount.z, 3),
    "nearest_spar_ahead_m": nearest("Spars_LOD0", ahead),
    "nearest_rigging_ahead_m (bobstay, stays)": nearest("Rigging_LOD0", ahead),
    "nearest_sail_ahead_m (jib)": nearest("Sails_LOD0", ahead),
    "nearest_trim_ahead_m (cutwater)": nearest("Hull_Trim_LOD0", lambda p: p.y < mount.y - 0.05),
    "free_run_m (to the first spar, rope or sail)": FREE,
    "studs_per_blender_m": 0.4261,
}
with open(os.path.join(OUT, "bow-clearances.json"), "w") as f:
    json.dump(facts, f, indent=1)
for k, v in facts.items():
    print("FACT", k, v)

# ---------------------------------------------------------------- render setup
scene.render.engine = "BLENDER_WORKBENCH"
sh = scene.display.shading
sh.light = "STUDIO"
sh.color_type = "OBJECT"
sh.show_cavity = True
sh.cavity_type = "BOTH"
sh.show_shadows = False
sh.show_object_outline = True
scene.display.render_aa = "8"
scene.render.film_transparent = False
if scene.world is None:
    scene.world = bpy.data.worlds.new("World")
scene.world.color = (0.93, 0.92, 0.89)
scene.render.image_settings.file_format = "JPEG"
scene.render.image_settings.quality = 90
scene.view_settings.view_transform = "Standard"

cam_data = bpy.data.cameras.new("BowCam")
cam = bpy.data.objects.new("BowCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam


def look(cam, eye, target):
    cam.location = eye
    cam.rotation_euler = (target - eye).to_track_quat("-Z", "Y").to_euler()


def shoot(name, eye, target, ortho=None, lens=50, res=(1600, 1000), rot=None):
    scene.render.resolution_x, scene.render.resolution_y = res
    if ortho:
        cam_data.type = "ORTHO"
        cam_data.ortho_scale = ortho
    else:
        cam_data.type = "PERSP"
        cam_data.lens = lens
    look(cam, Vector(eye), Vector(target))
    if rot is not None:
        cam.rotation_euler = rot
    scene.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("WROTE", name)


focus = Vector((0, mount.y - 3.5, mount.z + 1.5))
shoot("1-side.jpg", (40, focus.y, focus.z), focus, ortho=19)
shoot("2-three-quarter.jpg", (14, mount.y - 15, mount.z + 6), Vector((0, mount.y - 1.5, mount.z + 0.6)), lens=50)
shoot("3-front.jpg", (0, mount.y - 40, mount.z + 1), Vector((0, mount.y, mount.z + 1)), ortho=14, res=(1200, 1000))
# straight down, bow to the left like the side view (camera up = port), sails hidden so the mount shows
sails = bpy.data.objects["Sails_LOD0"]
floor.hide_render, sails.hide_render = False, True
shoot("4-top.jpg", (0, mount.y - 2.5, 40), Vector((0, mount.y - 2.5, 0)), ortho=14, rot=(0, 0, math.radians(90)))
floor.hide_render, sails.hide_render = True, False
shoot("5-close-side.jpg", (40, mount.y - 1.0, mount.z + 0.3), Vector((0, mount.y - 1.0, mount.z + 0.3)), ortho=7,
      res=(1400, 1000))
