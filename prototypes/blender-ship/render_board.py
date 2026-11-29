"""The crowded strategy board with the real optimized ship (LOD2) and captain-coloured rings.

blender -b tidewright_ship.blend --factory-startup --python render_board.py -- <out_dir>

Layout: the 21 islands and 45 lanes from src/shared/Config/Map.luau, island sizes and the berth rule from
src/client/Match/BoardView.luau (a ship rests at the island's edge + 8 studs, facing along the shore). Island models:
the current Phase 3 blockouts (prototypes/phase3-harbor/out/HarborKit.glb), only to show where islands are.
Camera: src/client/Match/StrategyCamera.luau (52 degrees down, field of view 50, distance 560 by default).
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

# ------------------------------------------------------------------ ships (LOD2) and rings
lod2 = [o for o in bpy.data.collections["LOD2"].objects if o.type == 'MESH']
mn = Vector((1e9, 1e9, 1e9))
mx = Vector((-1e9, -1e9, -1e9))
for o in lod2:
    for cc in o.bound_box:
        w = o.matrix_world @ Vector(cc)
        mn = Vector((min(mn[i], w[i]) for i in range(3)))
        mx = Vector((max(mx[i], w[i]) for i in range(3)))
SCALE = SHIP_LONGEST / max(mx.x - mn.x, mx.y - mn.y, mx.z - mn.z)
HULL_MID_Y = 0.0   # hull middle in ship metres (the hull runs about -13.4 .. +14.1)
SEATS = [("Red", (213, 94, 0)), ("Blue", (86, 180, 233)), ("Yellow", (240, 228, 66)),
         ("Green", (0, 158, 115)), ("Purple", (204, 121, 167)), ("White", (237, 230, 214))]
SAIL_FOR = ["plain", "crimson", "night", "striped", "gull", "charter"]   # a different cosmetic per captain
cap_mats = []
for (name, rgb) in SEATS:
    m = bpy.data.materials["Captain_Colour"].copy()
    m.name = "Captain_" + name
    node = m.node_tree.nodes.get("CaptainTint")
    if node:
        node.outputs[0].default_value = lin(rgb)
    cap_mats.append(m)
ring_mats = [mat_flat("Ring_" + n, lin(rgb), emit=0.9, alpha=0.9, rough=0.5) for (n, rgb) in SEATS]

# the ring: a thin rounded outline hugging the hull on the water (studs): 7.4 long x 2.9 wide half-sizes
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


def add_ring(pos, along, mat):
    outer = stadium(pos, along, RA, RB)
    inner = stadium(pos, along, RA - RW, RB - RW)
    verts = [p + Vector((0, 0, 0.25)) for p in outer] + [p + Vector((0, 0, 0.25)) for p in inner]
    n = len(outer)
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    me = bpy.data.meshes.new("Ring")
    me.from_pydata(verts, [], faces)
    me.materials.append(mat)
    ob = bpy.data.objects.new("Ring", me)
    scene.collection.objects.link(ob)
    return ob


placed = []


def add_ship(seat, pos, heading):
    """seat 0..5; heading = the direction the bow points (Blender, unit)."""
    yaw = math.atan2(heading.y, heading.x) + math.pi / 2   # the model's bow is -Y
    M = Matrix.Translation(pos) @ Matrix.Rotation(yaw, 4, 'Z') @ Matrix.Scale(SCALE, 4)
    objs = []
    for o in lod2:
        c = o.copy()
        c.parent = None
        c.matrix_world = M @ o.matrix_world
        for slot in c.material_slots:
            base = slot.material.name.split(".")[0] if slot.material else ""
            if base == "Sail":
                slot.link = 'OBJECT'
                slot.material = bpy.data.materials["Sail." + SAIL_FOR[seat]]
            elif base == "Captain_Colour":
                slot.link = 'OBJECT'
                slot.material = cap_mats[seat]
        scene.collection.objects.link(c)
        c.hide_render = False
        objs.append(c)
    ring = add_ring(pos, heading, ring_mats[seat])
    placed.append((objs, ring))
    return objs + [ring]


STACK_GAP = 6.6   # proposal: ships sharing a berth lie abreast (side by side), not on top of each other
FLEET = [  # (seat 0..5, island) ; two entries for one island = a shared berth
    (0, "H1"), (0, "R1"), (0, "R1"), (0, "C1"), (1, "C1"),
    (1, "H2"), (1, "R2"), (1, "G1"),
    (2, "H3"), (2, "R3"), (2, "C3"),
    (3, "H4"), (3, "R4"), (3, "C4"), (3, "G2"),
    (4, "H5"), (4, "C5"), (4, "R5"),
    (5, "H6"), (5, "R6"), (5, "C6"), (5, "G3"),
]
TRANSIT = [(2, "R3", "G2", 0.55), (3, "C4", "R5", 0.4), (5, "R6", "R1", 0.62), (1, "R2", "R1", 0.35)]


def build_fleet(stacked_exactly=False):
    for objs, ring in placed:
        for o in objs:
            bpy.data.objects.remove(o, do_unlink=True)
        bpy.data.objects.remove(ring, do_unlink=True)
    placed.clear()
    count = {}
    for seat, iid in FLEET:
        count[iid] = count.get(iid, 0) + 1
    seen = {}
    for seat, iid in FLEET:
        pos, side = berth(iid)
        n = count[iid]
        k = seen.get(iid, 0)
        seen[iid] = k + 1
        if n > 1 and not stacked_exactly:
            pos = pos + berth.out * ((k - (n - 1) / 2) * STACK_GAP)
        add_ship(seat, pos + Vector((0, 0, 0)), side)
    for seat, a, c, f in TRANSIT:
        pa, _ = berth(a)
        pc, _ = berth(c)
        add_ship(seat, pa.lerp(pc, f), (pc - pa).normalized())


cam_data = bpy.data.cameras.new("StrategyCam")
cam_data.sensor_fit = 'VERTICAL'
cam_data.angle = math.radians(50)
cam_data.clip_start = 1.0
cam_data.clip_end = 6000
cam = bpy.data.objects.new("StrategyCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam


def strategy(focus, distance, w, h):
    """StrategyCamera.luau: eye = focus + back*cos(52)*distance + up*sin(52)*distance; seat 1 looks from its home."""
    pitch = math.radians(52)
    back = Vector((0, 1, 0))   # towards H1 (Roblox z = -300 -> Blender y = +300): home at the bottom of the screen
    eye = Vector(focus) + back * math.cos(pitch) * distance + Vector((0, 0, math.sin(pitch) * distance))
    cam.location = eye
    cam.rotation_euler = (Vector(focus) - eye).normalized().to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = w
    scene.render.resolution_y = h


def render(name):
    scene.render.filepath = os.path.join(OUT, name + ".jpg")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", name)


build_fleet()
strategy((0, 0, 0), 560, 1920, 1080)
render("board_pc_default")
strategy((0, 0, 0), 560, 844, 390)
render("board_phone_default")
# proposal for touch screens: start closer (about 360 studs), centred a little towards your own side
strategy((0, 90, 0), 360, 844, 390)
render("board_phone_closer")
strategy((0, 0, 0), 760, 1920, 1080)
render("board_pc_far")
c1, _ = berth("C1")
r1, _ = berth("R1")
focus = (c1 + r1) / 2
strategy(focus, 200, 1920, 1080)
render("board_pc_close_proposed")
build_fleet(stacked_exactly=True)
strategy(focus, 200, 1920, 1080)
render("board_pc_close_as_now")
print("SCALE", SCALE, "DONE")
