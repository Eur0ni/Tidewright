"""The crowded strategy board with the real Roblox LODs and captain-coloured rings.

blender -b tidewright_ship.blend --factory-startup --python render_board.py -- <out_dir>

Layout: the 21 islands and 45 lanes from src/shared/Config/Map.luau; island sizes and the berth rule from
src/client/Match/BoardView.luau (a ship rests 8 studs off the island's edge, lying along the shore); one ship per
island, as the rules say (src/shared/Rules.luau). Island models: the current Phase 3 blockouts, only to show where
the islands are. Camera: src/client/Match/StrategyCamera.luau (52 degrees down, field of view 50; the match starts
at distance 600 looking at a point 60% of the way to your home, which sits at the bottom of the screen).
Ships: LOD2_Roblox (the 3-part board piece with its baked atlas) and, for the closest zoom, LOD1 with its 512 set.
Units here are studs. Roblox (x, z) becomes Blender (x, -z).
"""
import bpy
import math
import os
import sys
from mathutils import Vector, Matrix

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else os.path.join(os.path.dirname(bpy.data.filepath), "renders_board")
HERE = os.path.dirname(os.path.abspath(bpy.data.filepath))
KIT = os.path.normpath(os.path.join(HERE, "..", "phase3-harbor", "out", "HarborKit.glb"))
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene

# ------------------------------------------------------------------ the bay (Config/Map.luau)
HOME_R, COVE_R, REEF_R, GREAT_R = 300, 300, 170, 60
SIZE = {"home": 22, "great": 19, "cove": 14, "reef": 13}
SHIP_LONGEST = 17.0      # the board ship's longest side in studs (as the current Assets.Ships.Ship)


def place(radius, degrees):
    a = math.radians(degrees)
    return round(math.sin(a) * radius * 10) / 10, round(-math.cos(a) * radius * 10) / 10


ISL = {}
for k in range(1, 7):
    ISL["H%d" % k] = ("home",) + place(HOME_R, (k - 1) * 60)
    ISL["C%d" % k] = ("cove",) + place(COVE_R, (k - 1) * 60 + 30)
    ISL["R%d" % k] = ("reef",) + place(REEF_R, (k - 1) * 60)
for g in range(1, 4):
    ISL["G%d" % g] = ("great",) + place(GREAT_R, (g - 1) * 120 + 30)


def wrap(k):
    return (k - 1) % 6 + 1


LANES = []
for k in range(1, 7):
    LANES += [("H%d" % k, "R%d" % k), ("H%d" % k, "C%d" % k), ("H%d" % k, "C%d" % wrap(k - 1)),
              ("R%d" % k, "C%d" % k), ("R%d" % k, "C%d" % wrap(k - 1)), ("R%d" % k, "R%d" % wrap(k + 1))]
for g in range(1, 4):
    LANES += [("G%d" % g, "R%d" % (2 * g - 1)), ("G%d" % g, "R%d" % (2 * g)), ("G%d" % g, "G%d" % (g % 3 + 1))]


def b(x, z):
    """Roblox (x, z) on the water -> Blender (x, y)."""
    return Vector((x, -z, 0.0))


def berth(iid):
    """BoardView.berth: position and the shore direction the ship lies along (Blender vectors)."""
    kind, x, z = ISL[iid]
    centre = Vector((x, 0, z))
    to_mid = -centre.normalized() if centre.length > 1 else Vector((0, 0, 1))
    if kind == "great":
        to_mid = -to_mid
    pos = centre + to_mid * (SIZE[kind] + 8)
    side = Vector((-to_mid.z, 0, to_mid.x))   # to_mid x yAxis
    berth.out = Vector((to_mid.x, -to_mid.z, 0)).normalized()
    return b(pos.x, pos.z), Vector((side.x, -side.z, 0)).normalized()


# ------------------------------------------------------------------ render settings and light (moody late afternoon)
for eng in ('BLENDER_EEVEE', 'BLENDER_EEVEE_NEXT'):
    try:
        scene.render.engine = eng
        break
    except TypeError:
        continue
for attr, val in (("taa_render_samples", 48), ("use_shadows", True), ("use_raytracing", True)):
    try:
        setattr(scene.eevee, attr, val)
    except (AttributeError, TypeError):
        pass
scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 92
try:
    scene.view_settings.view_transform = 'AgX'
    scene.view_settings.look = 'AgX - Medium High Contrast'
except TypeError:
    pass
world = bpy.data.worlds.new("Dusk")
world.use_nodes = True
bgn = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bgn.inputs["Color"].default_value = (0.42, 0.40, 0.42, 1)
bgn.inputs["Strength"].default_value = 0.7
scene.world = world
sun_data = bpy.data.lights.new("LowSun", 'SUN')
sun_data.energy = 4.0
sun_data.color = (1.0, 0.8, 0.6)
sun_data.angle = math.radians(2)
sun = bpy.data.objects.new("LowSun", sun_data)
sun.rotation_euler = (math.radians(55), 0, math.radians(-40))
scene.collection.objects.link(sun)


def mat_flat(name, rgba, emit=0.0, alpha=1.0, rough=0.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bs = next(n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bs.inputs["Base Color"].default_value = rgba
    bs.inputs["Roughness"].default_value = rough
    if "Emission Color" in bs.inputs:
        bs.inputs["Emission Color"].default_value = rgba
        bs.inputs["Emission Strength"].default_value = emit
    bs.inputs["Alpha"].default_value = alpha
    if alpha < 1.0:
        for attr, val in (("surface_render_method", 'BLENDED'), ("blend_method", 'BLEND')):
            try:
                setattr(m, attr, val)
            except (AttributeError, TypeError):
                pass
    return m


def lin(c):
    f = lambda x: (x / 255.0) / 12.92 if x / 255.0 <= 0.04045 else ((x / 255.0 + 0.055) / 1.055) ** 2.4
    return (f(c[0]), f(c[1]), f(c[2]), 1.0)


# ------------------------------------------------------------------ sea, islands, lanes
sea_me = bpy.data.meshes.new("Sea")
S = 3000
sea_me.from_pydata([(-S, -S, 0), (S, -S, 0), (S, S, 0), (-S, S, 0)], [], [(0, 1, 2, 3)])
sea_me.materials.append(mat_flat("SeaMat", lin((46, 66, 80)), rough=0.75))   # tools/BuildWorld.luau WATER
scene.collection.objects.link(bpy.data.objects.new("Sea", sea_me))

for c in [c for c in bpy.data.collections if c.name.startswith("LOD")]:
    c.hide_render = True
bpy.ops.import_scene.gltf(filepath=KIT)
kit = {}
for o in list(bpy.context.selected_objects):
    pre = o.name.split("__")[0]
    kit.setdefault(pre, []).append(o)
KIND_PREFIX = {"home": "Island", "cove": "IslandCove", "reef": "IslandReef", "great": "IslandGreat"}
kind_coll = {}
for kind, pre in KIND_PREFIX.items():
    objs = kit.get(pre, [])
    origin = next((o for o in objs if o.name.endswith("Point_Origin")), None)
    off = origin.matrix_world.translation.copy() if origin else Vector()
    coll = bpy.data.collections.new("Kit_" + kind)
    for o in objs:
        for uc in o.users_collection:
            uc.objects.unlink(o)
        coll.objects.link(o)
        o.matrix_world = Matrix.Translation(-off) @ o.matrix_world
        if o.name.endswith("Point_Origin"):
            o.hide_render = True
    kind_coll[kind] = coll
# the kit keeps each mesh's colour in its name (..._C_46505A, neon: ..._N_FFB75E), as the Roblox import reads it
color_mats = {}
for objs in kit.values():
    for o in objs:
        tag = o.name.split("__")[-1].split(".")[0]
        if len(tag) >= 8 and tag[1] == "_" and tag[0] in "CN":
            hexs = tag[2:8]
            key = tag[:8]
            if key not in color_mats:
                rgb = tuple(int(hexs[i:i + 2], 16) for i in (0, 2, 4))
                color_mats[key] = mat_flat("Kit_" + key, lin(rgb), emit=1.5 if tag[0] == "N" else 0.0, rough=0.85)
            if o.type == 'MESH':
                o.data.materials.clear()
                o.data.materials.append(color_mats[key])
for pre, objs in kit.items():
    if pre not in KIND_PREFIX.values():
        for o in objs:
            bpy.data.objects.remove(o, do_unlink=True)
for iid, (kind, x, z) in ISL.items():
    e = bpy.data.objects.new("Isl_" + iid, None)
    e.instance_type = 'COLLECTION'
    e.instance_collection = kind_coll[kind]
    e.location = b(x, z)
    p = b(x, z)
    e.rotation_euler = (0, 0, math.atan2(-p.x, p.y) if p.length > 1 else 0)
    scene.collection.objects.link(e)

lane_mat = mat_flat("LaneMat", lin((120, 146, 160)), alpha=0.65, rough=0.8)   # BuildWorld LANE, Transparency 0.35
for (a, c) in LANES:
    ka, xa, za = ISL[a]
    kc, xc, zc = ISL[c]
    pa, pc = b(xa, za), b(xc, zc)
    d = (pc - pa).normalized()
    s0 = pa + d * SIZE[ka]
    s1 = pc - d * SIZE[kc]
    n = Vector((-d.y, d.x, 0)) * 0.8
    me = bpy.data.meshes.new("Lane")
    me.from_pydata([s0 - n + Vector((0, 0, 0.12)), s1 - n + Vector((0, 0, 0.12)), s1 + n + Vector((0, 0, 0.12)), s0 + n + Vector((0, 0, 0.12))], [], [(0, 1, 2, 3)])
    me.materials.append(lane_mat)
    scene.collection.objects.link(bpy.data.objects.new("Lane_%s_%s" % (a, c), me))

# ------------------------------------------------------------------ ships (the real Roblox LODs) and rings
from bpy_extras.object_utils import world_to_camera_view
import json

EXPORT = os.path.join(HERE, "textures", "export")
SRC = {"2R": [o for o in bpy.data.collections["LOD2_Roblox"].objects if o.type == 'MESH'],
       "1": [o for o in bpy.data.collections["LOD1"].objects if o.type == 'MESH']}
mn = Vector((1e9, 1e9, 1e9))
mx = Vector((-1e9, -1e9, -1e9))
for o in SRC["2R"]:
    for cc in o.bound_box:
        w = o.matrix_world @ Vector(cc)
        mn = Vector((min(mn[i], w[i]) for i in range(3)))
        mx = Vector((max(mx[i], w[i]) for i in range(3)))
SCALE = SHIP_LONGEST / max(mx.x - mn.x, mx.y - mn.y, mx.z - mn.z)
SEATS = [("Red", (213, 94, 0)), ("Blue", (86, 180, 233)), ("Yellow", (240, 228, 66)),
         ("Green", (0, 158, 115)), ("Purple", (204, 121, 167)), ("White", (237, 230, 214))]
SAIL_FOR = ["plain", "crimson", "night", "striped", "gull", "charter"]   # a different sail cosmetic per captain
HULL_FOR = ["tarred", "white", "copper", "green", "blue", "ember"]       # and a different hull cosmetic


def tinted(src_name, seat):
    name = "%s_%s" % (src_name, SEATS[seat][0])
    m = bpy.data.materials.get(name)
    if not m:
        m = bpy.data.materials[src_name].copy()
        m.name = name
        node = m.node_tree.nodes.get("CaptainTint")
        if node:
            node.outputs[0].default_value = lin(SEATS[seat][1])
    return m


def flat_sail(key):
    name = "SailFlat." + key
    mat = bpy.data.materials.get(name)
    if not mat:
        mat = mat_flat(name, (1, 1, 1, 1), rough=0.88)
        nt = mat.node_tree
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(os.path.join(EXPORT, "lod2", "sail_%s_albedo.png" % key))
        bs = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
        nt.links.new(t.outputs["Color"], bs.inputs["Base Color"])
    return mat


# LOD1 materials read the LOD1 upload set (512 / 256); the LOD2 atlas and flat sails already are their upload files
for img in bpy.data.images:
    if img.source == 'FILE' and img.filepath:
        cand = os.path.join(EXPORT, "lod1", os.path.basename(bpy.path.abspath(img.filepath)))
        if os.path.exists(cand) and "lod2" not in img.filepath:
            img.filepath = cand
            img.reload()
ring_mats = [mat_flat("Ring_" + n, lin(rgb), emit=0.9, alpha=0.9, rough=0.5) for (n, rgb) in SEATS]

# the ring: a thin rounded outline hugging the hull on the water (studs): half-sizes 7.4 x 2.9, 0.55 wide
RA, RB, RW = 7.4, 2.9, 0.55


def stadium(cx, along, A, B, steps=10):
    side = Vector((-along.y, along.x, 0))
    pts = []
    for end, sgn in ((A - B, 1), (A - B, -1)):
        c = cx + along * (end * sgn)
        for k in range(steps + 1):
            a = -math.pi / 2 + math.pi * k / steps
            local = Vector((math.cos(a), math.sin(a)))
            if sgn < 0:
                local = -local
            pts.append(c + along * (local.x * B) + side * (local.y * B))
    return pts


RING_STYLE = {"base": False}
base_mats = [mat_flat("Base_" + n, lin(rgb), emit=0.5, alpha=0.5, rough=0.6) for (n, rgb) in SEATS]


def add_ring(pos, along, mat):
    """The captain ring. Style "base" (for small screens): a wider outline plus a see-through filled plate under the
    hull, like the base of a board-game piece, because a 0.55-stud line is under half a point wide on a phone."""
    wide = RING_STYLE["base"]
    A, B, Wd = (8.4, 3.7, 1.0) if wide else (RA, RB, RW)
    outer = stadium(pos, along, A, B)
    inner = stadium(pos, along, A - Wd, B - Wd)
    verts = [p + Vector((0, 0, 0.25)) for p in outer] + [p + Vector((0, 0, 0.25)) for p in inner]
    n = len(outer)
    me = bpy.data.meshes.new("Ring")
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    if wide:
        faces.append(tuple(range(n, 2 * n)))
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    if wide:
        me.materials.append(base_mats[ring_mats.index(mat)])
        me.polygons[-1].material_index = 1
    ob = bpy.data.objects.new("Ring", me)
    scene.collection.objects.link(ob)
    return ob


placed = []


def add_ship(seat, pos, heading, lod):
    yaw = math.atan2(heading.y, heading.x) + math.pi / 2   # the model's bow is -Y
    M = Matrix.Translation(pos) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(SCALE, 4)
    objs = []
    for o in SRC[lod]:
        c = o.copy()
        c.parent = None
        c.matrix_world = M @ o.matrix_world
        for slot in c.material_slots:
            base = slot.material.name.split(".")[0] if slot.material else ""
            new = None
            if base == "Sail":
                new = flat_sail(SAIL_FOR[seat]) if lod == "2R" else bpy.data.materials["Sail." + SAIL_FOR[seat]]
            elif base == "Body_LOD2":
                new = bpy.data.materials["Body_LOD2." + HULL_FOR[seat]]
            elif base in ("Hull_Planks", "Hull_Bottom", "Trim"):
                new = bpy.data.materials["%s.%s" % (base, HULL_FOR[seat])]
            elif base in ("Captain_Colour", "Captain_Flat"):
                new = tinted(base, seat)
            if new:
                slot.link = 'OBJECT'
                slot.material = new
        scene.collection.objects.link(c)
        c.hide_render = False
        objs.append(c)
    placed.append(objs + [add_ring(pos, heading, ring_mats[seat])])


# The rules allow ONE ship per island (src/shared/Rules.luau), so at rest every ship has an island to itself.
FLEET = [(0, "H1"), (0, "R1"), (0, "C1"), (0, "C6"),
         (1, "H2"), (1, "R2"), (1, "G1"),
         (2, "H3"), (2, "R3"), (2, "C2"),
         (3, "H4"), (3, "R4"), (3, "C3"), (3, "G2"),
         (4, "H5"), (4, "C4"), (4, "R5"),
         (5, "H6"), (5, "R6"), (5, "C5"), (5, "G3")]          # all 21 islands taken: the most crowded the board gets
# Ships under way in the tide: three mid-lane, and a bounce (TideSailing.bounce turns back at 0.55 of the way):
# the closest two ships ever come to each other.
TRANSIT = [(2, "R3", "G2", 0.5), (3, "C3", "R4", 0.4), (1, "R2", "R1", 0.55), (5, "R6", "R1", 0.55)]


def build_fleet(lod):
    for group in placed:
        for o in group:
            bpy.data.objects.remove(o, do_unlink=True)
    placed.clear()
    for seat, iid in FLEET:
        pos, side = berth(iid)
        add_ship(seat, pos, side, lod)
    for seat, a, c, f in TRANSIT:
        pa, _ = berth(a)
        pc, _ = berth(c)
        add_ship(seat, pa.lerp(pc, f), (pc - pa).normalized(), lod)


cam_data = bpy.data.cameras.new("StrategyCam")
cam_data.sensor_fit = 'VERTICAL'
cam_data.angle = math.radians(50)
cam_data.clip_start = 1.0
cam_data.clip_end = 6000
cam = bpy.data.objects.new("StrategyCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
HOME = b(*ISL["H1"][1:])     # seat 1's home; StrategyCamera.start turns the camera so it is at the bottom


def strategy(focus, distance, w, h):
    """StrategyCamera.luau: eye = focus + back*cos(52)*distance + up*sin(52)*distance, field of view 50."""
    pitch = math.radians(52)
    back = HOME.normalized()
    eye = Vector(focus) + back * math.cos(pitch) * distance + Vector((0, 0, math.sin(pitch) * distance))
    cam.location = eye
    cam.rotation_euler = (Vector(focus) - eye).normalized().to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    bpy.context.view_layer.update()


def render(name):
    scene.render.filepath = os.path.join(OUT, name + ".jpg")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", name)


# The phone HUD (844 x 390 pt), from src/client/Ui/MatchHud.luau fit() and Ui/Layout.luau: scale 0.72, the Roblox top
# bar 58 pt, compact arrangement. Screen points, y from the top. "panel" shows only while an island is selected.
HUD = {"captains": (7.2, 63.8, 182.2, 284.1), "clock": (268.3, 63.8, 459.8, 132.9), "coin": (545.9, 63.8, 836.8, 107.7),
       "ready": (612.9, 305.0, 836.8, 382.8), "panel": (215.4, 266.2, 604.2, 382.8)}


def coverage(w=844, h=390):
    """Which islands sit under the phone HUD, and how long a ship is on screen (points)."""
    out = {"hidden": [], "off": [], "panel_only": []}
    for iid, (kind, x, z) in ISL.items():
        v = world_to_camera_view(scene, cam, b(x, z))
        px, py = v.x * w, (1 - v.y) * h
        if not (0 <= px <= w and 58 <= py <= h):
            out["off"].append(iid)
            continue
        for key, (x0, y0, x1, y1) in HUD.items():
            if x0 <= px <= x1 and y0 <= py <= y1:
                out["panel_only" if key == "panel" else "hidden"].append(iid)
                break
    p0 = world_to_camera_view(scene, cam, Vector((0, 0, 0)))
    p1 = world_to_camera_view(scene, cam, Vector((SHIP_LONGEST, 0, 0)))
    out["ship_pt_at_centre"] = round(abs(p1.x - p0.x) * w, 1)
    return out


START = HOME * 0.6          # StrategyCamera.start: focus 60% of the way to your home, distance 600
results = {}
build_fleet("2R")
strategy(START, 600, 1920, 1080)
render("board_pc_start")
strategy(START, 760, 1920, 1080)
render("board_pc_far")
strategy(START, 600, 1688, 780)
results["phone_start_600"] = coverage()
render("board_phone_start")
# The best phone start view found by phone_view_search.js: same distance, re-centred into the free part of the
# screen (20% of the way to home instead of 60%, 50 studs sideways). Rendered with the thin ring and with the base.
PHONE = (600, 0.2, -50)
strategy(HOME * PHONE[1] + Vector((PHONE[2], 0, 0)), PHONE[0], 1688, 780)
results["phone_recentred"] = coverage()
render("board_phone_recentred")
RING_STYLE["base"] = True
build_fleet("2R")
render("board_phone_recentred_base")
strategy(START, 600, 1920, 1080)
render("board_pc_start_base")
RING_STYLE["base"] = False
build_fleet("2R")
r1, _ = berth("R1")
strategy(r1 + Vector((0, 0, 0)), 260, 1920, 1080)
render("board_pc_mid_lod2")
build_fleet("1")
strategy(r1, 140, 1920, 1080)
render("board_pc_closest_lod1")
strategy(r1, 140, 1688, 780)
render("board_phone_closest_lod1")
with open(os.path.join(OUT, "phone_coverage.json"), "w") as fh:
    json.dump(results, fh, indent=1)
for k, v in results.items():
    print("COVER", k, v)
print("SCALE", SCALE, "DONE")
