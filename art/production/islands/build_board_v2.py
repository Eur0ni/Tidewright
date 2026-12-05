"""The 21-island strategy board, second pass: the same game data as build_board.py (Map.luau positions, kinds and
the 45 lanes; BuildWorld radius and height per kind; ownership rings; the ship's board LOD at each home), with every
island rebuilt on the new terrain language (terrain.py, dressing.py). Blender preview only, NOT Roblox.

  blender -b --factory-startup --python build_board_v2.py
  -> board/board_v2.blend, board/board-v2-facts.json

Each island faces the bay's centre with its harbor (home), its beach (cove) or its low side (reef); the great ports
keep their harbor on the outer side, as before. Forts on G2, C3 and R5 remain a visual demo only. Each island also
gets a board LOD (<= 1,000 triangles) for the 600-stud start view, hidden in the file.
"""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import islandkit as I
from islandkit import K
import dressing as DR
from mathutils import Vector, Matrix

OUT = os.path.join(I.HERE, "board")
os.makedirs(OUT, exist_ok=True)
SHIP = os.path.normpath(os.path.join(I.HERE, "..", "..", "..", "prototypes", "blender-ship", "tidewright_ship.blend"))
SIZE = DR.SIZE
SEATS = ["D55E00", "56B4E9", "F0E442", "009E73", "CC79A7", "EDE6D6"]
FORTS = {"G2", "C3", "R5"}


def place(radius, degrees):
    a = math.radians(degrees)
    return round(math.sin(a) * radius * 10) / 10, round(-math.cos(a) * radius * 10) / 10


ISL = []
for k in range(1, 7):
    ISL.append(("H%d" % k, "home", *place(300, (k - 1) * 60), k))
    ISL.append(("C%d" % k, "cove", *place(300, (k - 1) * 60 + 30), None))
    ISL.append(("R%d" % k, "reef", *place(170, (k - 1) * 60), k))
for g in range(1, 4):
    ISL.append(("G%d" % g, "great", *place(60, (g - 1) * 120 + 30), None))
LANES = []
w = lambda k: (k - 1) % 6 + 1
for k in range(1, 7):
    LANES += [("H%d" % k, "R%d" % k), ("H%d" % k, "C%d" % k), ("H%d" % k, "C%d" % w(k - 1)), ("R%d" % k, "C%d" % k),
              ("R%d" % k, "C%d" % w(k - 1)), ("R%d" % k, "R%d" % w(k + 1))]
for g in range(1, 4):
    LANES += [("G%d" % g, "R%d" % (2 * g - 1)), ("G%d" % g, "R%d" % (2 * g)), ("G%d" % g, "G%d" % (g % 3 + 1))]
POS = {i[0]: Vector((i[2], -i[3], 0)) for i in ISL}
KIND = {i[0]: i[1] for i in ISL}
assert len(ISL) == 21 and len(LANES) == 45

I.clear_scene()
tri, tri_lod = {}, {}
for iid, kind, x, z, seat in ISL:
    c = POS[iid]
    to_c = math.atan2(-c.y, -c.x)
    side = to_c + math.pi if kind == "great" else to_c
    seed = sum(ord(ch) * (i + 3) for i, ch in enumerate(iid)) + 7
    ob, lod, tr, info = DR.island(kind, c, side, seed, fort=(iid in FORTS), name=iid)
    tri[iid], tri_lod[iid] = info["triangles"], info["triangles_board_lod"]


def colour_mat(name, hexcol):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = tuple(int(hexcol[i:i + 2], 16) / 255 for i in (0, 2, 4)) + (1,)
    return m


neutral = colour_mat("Neutral", "B8B8B0")
seatm = [colour_mat("Seat%d" % (k + 1), SEATS[k]) for k in range(6)]
for iid, kind, x, z, seat in ISL:                   # ownership rings: unchanged from the first board
    owned = seat if iid[0] in "HR" else None
    bm = bmesh.new()
    K.torus(bm, POS[iid] + Vector((0, 0, 0.25)), (0, 0, 1), SIZE[kind] * 1.12 + 3.0, 0.7 if owned else 0.45, 48, 6)
    me = bpy.data.meshes.new("Ring_" + iid)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(seatm[owned - 1] if owned else neutral)
    o = bpy.data.objects.new("Ring_" + iid, me)
    bpy.context.scene.collection.objects.link(o)
lane_bm = bmesh.new()
for a, b in LANES:                                   # dashed lanes: unchanged
    pa, pb = POS[a], POS[b]
    d = (pb - pa).normalized()
    s = Vector((-d.y, d.x, 0))
    L0 = SIZE[KIND[a]] * 1.12 + 4.5
    L1 = (pb - pa).length - SIZE[KIND[b]] * 1.12 - 4.5
    t = L0
    while t < L1:
        e = min(t + 3.5, L1)
        p0, p1 = pa + d * t, pa + d * e
        vs = [lane_bm.verts.new(p + s * w_ + Vector((0, 0, 0.12))) for p, w_ in ((p0, -0.8), (p1, -0.8), (p1, 0.8), (p0, 0.8))]
        lane_bm.faces.new(vs)
        t += 6.0
lane_me = bpy.data.meshes.new("Lanes")
lane_bm.to_mesh(lane_me)
lane_bm.free()
lane_me.materials.append(colour_mat("LaneMat", "9FB2BB"))
lanes = bpy.data.objects.new("Lanes", lane_me)
bpy.context.scene.collection.objects.link(lanes)
bpy.ops.mesh.primitive_plane_add(size=3000, location=(0, 0, 0))
sea = bpy.context.active_object
sea.data.materials.append(colour_mat("SeaMat", "2E4A52"))
with bpy.data.libraries.load(SHIP, link=False) as (src, dst):   # ships: the approved board LOD at each home
    dst.collections = [c for c in src.collections if c == "LOD2_Roblox"]
proto = [o for o in dst.collections[0].all_objects if o.type == "MESH"]
hull, sail = colour_mat("ShipHull", "5A4433"), colour_mat("ShipSail", "D2C8B4")
for k in range(1, 7):
    c = POS["H%d" % k]
    d = (-c).normalized()
    p = c + d * (SIZE["home"] * 1.12 + 7.0)
    heading = math.atan2(d.y, d.x) - math.pi / 2 + math.pi
    for o in proto:
        n = o.copy()
        bpy.context.scene.collection.objects.link(n)
        n.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(heading, 4, "Z") @ Matrix.Scale(0.4261, 4) @ o.matrix_world
        mat = seatm[k - 1] if "Pennant" in o.name else (sail if "Sail" in o.name else hull)
        n.data = o.data
        for sl in n.material_slots:
            sl.link = "OBJECT"
            sl.material = mat
for o in proto:
    o.hide_render = True
facts = {"islands": len(ISL), "lanes": len(LANES), "triangles_per_island": tri, "triangles_islands_total": sum(tri.values()),
         "board_lod_per_island": tri_lod, "board_lod_total": sum(tri_lod.values()), "forts_demo": sorted(FORTS),
         "ship_triangles_each": sum(len(p.vertices) - 2 for o in proto for p in o.data.polygons)}
with open(os.path.join(OUT, "board-v2-facts.json"), "w") as f:
    json.dump(facts, f, indent=1)
print("FACT", json.dumps({k: v for k, v in facts.items() if not isinstance(v, dict)}))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "board_v2.blend"), relative_remap=True)
