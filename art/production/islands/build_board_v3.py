"""The 21-island strategy board, third pass (Q14): board v2's islands, layouts and game data, now with the v3 island
kit (houses with variety in the harbor's palette, timber stores), the approved board pine (pines2 LOD2) and the board
in colour (look-dev materials, board_materials.py). Blender preview only, NOT Roblox.

  blender -b --factory-startup --python build_board_v3.py
  -> board/board_v3.blend, board/board-v3-facts.json

Unchanged from v2: the 21 islands, their identifiers, Map.luau positions, kinds, radius and height per kind, every
island's terrain and layout (the same seeds and random draws), the 45 lanes, the ownership rings (home and reef in the
seat colours, the rest neutral), the ships at the homes, the board LOD per island. Forts on G2, C3, R5 stay a demo.
Changed: what the houses and stores look like, the pines (approved LOD2, one object per island), all materials;
the ships keep their own baked board materials (the approved board LOD) with the pennant in the seat colour.
"""
import sys, os, math, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import islandkit as I
from islandkit import K
import kit_v3 as KV
import dressing as DR
import board_materials as BM
from mathutils import Vector, Matrix

OUT = os.path.join(I.HERE, "board")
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
DR.HOUSE, DR.STORE = KV.house, KV.store
coll = bpy.context.scene.collection
tri, tri_lod, tri_pines, n_pines, cleared = {}, {}, {}, {}, {}
for iid, kind, x, z, seat in ISL:
    c = POS[iid]
    to_c = math.atan2(-c.y, -c.x)
    side = to_c + math.pi if kind == "great" else to_c
    seed = sum(ord(ch) * (i + 3) for i, ch in enumerate(iid)) + 7
    KV.PLACED.clear()
    DR.PINES = KV.Pines(c)
    ob, lod, tr, info = DR.island(kind, c, side, seed, fort=(iid in FORTS), name=iid)
    tri[iid], tri_lod[iid] = info["triangles"], info["triangles_board_lod"]
    if DR.PINES.n:
        fo = info.get("fort")
        po = DR.PINES.build("Island_%s_Pines" % iid, coll, keep_out=(fo[0], fo[1], 6.6 * 0.94) if fo else None,
                             height=tr.height)
        tri_pines[iid], n_pines[iid] = K.triangles(po), DR.PINES.n
        if DR.PINES.cleared:
            cleared[iid] = {"moved_out_of_fort": DR.PINES.cleared - DR.PINES.dropped, "dropped_in_water": DR.PINES.dropped}
DR.PINES = None
print("FORT_CLEARED", cleared)

# ---- materials: one look-dev material per kit slot, shared by every island
made = {}
makers = BM.table()


def mat(base):
    if base not in made:
        made[base] = makers[base]("B_" + base) if base in makers else None
    return made[base]


for o in list(coll.objects):
    if o.type != "MESH" or not o.name.startswith("Island_"):
        continue
    for i, m in enumerate(o.data.materials):
        if m is not None and mat(m.name.split(".")[0]) is not None:
            o.data.materials[i] = mat(m.name.split(".")[0])

neutral = BM.colour("Neutral", "#B8B8B0")
seatm = [BM.colour("Seat%d" % (k + 1), "#" + SEATS[k]) for k in range(6)]
for iid, kind, x, z, seat in ISL:                   # ownership rings: unchanged from the first board
    owned = seat if iid[0] in "HR" else None
    bm = bmesh.new()
    K.torus(bm, POS[iid] + Vector((0, 0, 0.25)), (0, 0, 1), SIZE[kind] * 1.12 + 3.0, 0.7 if owned else 0.45, 48, 6)
    me = bpy.data.meshes.new("Ring_" + iid)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(seatm[owned - 1] if owned else neutral)
    o = bpy.data.objects.new("Ring_" + iid, me)
    coll.objects.link(o)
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
lane_me.materials.append(BM.colour("LaneMat", "#9FB2BB", 0.7))
lanes = bpy.data.objects.new("Lanes", lane_me)
coll.objects.link(lanes)
bpy.ops.mesh.primitive_plane_add(size=3200, location=(0, 0, 0))   # 1400 showed its edge in the phone view
sea = bpy.context.active_object
sea.name = "Sea"
bpy.ops.object.mode_set(mode="EDIT")                 # enough vertices for the swell's bump to stay smooth
bpy.ops.mesh.subdivide(number_cuts=80)
bpy.ops.object.mode_set(mode="OBJECT")
sea.data.materials.append(BM.sea("B_Sea"))
with bpy.data.libraries.load(SHIP, link=False) as (src, dst):   # ships: the approved board LOD at each home
    dst.collections = [c for c in src.collections if c == "LOD2_Roblox"]
proto = [o for o in dst.collections[0].all_objects if o.type == "MESH"]
SHIP_TEX = os.path.dirname(SHIP)
for im in bpy.data.images:                         # the ship file keeps one texture path from the main laptop:
    if im.filepath and not os.path.exists(bpy.path.abspath(im.filepath)):   # find it by name in the ship folder here
        hit = [os.path.join(r, im.name) for r, _, fs in os.walk(SHIP_TEX) if im.name in fs]
        if hit:
            im.filepath = hit[0]
            im.reload()
        print("IMAGE", im.name, "->", hit[:1] or "MISSING")
berth = {}
ship_mats = sorted({sl.material.name for o in proto for sl in o.material_slots if sl.material})
for k in range(1, 7):
    c = POS["H%d" % k]
    # berthed alongside, outside the ring and between lanes (Q14: placed straight toward the centre, the ship lay
    # across its ring and on the lane to the reef). Angle: the most room from every lane, near the side facing the centre.
    iid = "H%d" % k
    a0 = math.atan2(-c.y, -c.x)
    lanes = [math.atan2((POS[b if a == iid else a] - c).y, (POS[b if a == iid else a] - c).x) for a, b in LANES if iid in (a, b)]
    gap = lambda t: min(abs((t - l + math.pi) % (2 * math.pi) - math.pi) for l in lanes)
    best = max((a0 + math.radians(o) for o in range(-80, 81, 2)), key=lambda t: (round(gap(t), 2), -abs(t - a0)))
    d = Vector((math.cos(best), math.sin(best), 0))
    p = c + d * (SIZE["home"] * 1.12 + 3.0 + 4.6)
    heading = math.atan2(d.y, d.x)                  # the hull along the ring (the old heading + 90 degrees)
    berth[iid] = round(math.degrees(gap(best)), 1)
    mark = bpy.data.objects.new("Berth_" + iid, None)   # for the render script's ship camera
    mark.location, mark.rotation_euler = p, (0.0, 0.0, heading)
    coll.objects.link(mark)
    for o in proto:
        n = o.copy()
        coll.objects.link(n)
        n.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(heading, 4, "Z") @ Matrix.Scale(0.4261, 4) @ o.matrix_world
        n.data = o.data
        if "Pennant" in o.name:                      # the captain's colour; the hull and sails keep their own look
            for sl in n.material_slots:
                sl.link = "OBJECT"
                sl.material = seatm[k - 1]
for o in proto:
    o.hide_render = True
houses = [0]
facts = {"islands": len(ISL), "lanes": len(LANES), "triangles_per_island": tri, "triangles_islands_total": sum(tri.values()),
         "pines_per_island": n_pines, "pine_triangles_per_island": tri_pines, "pine_triangles_total": sum(tri_pines.values()),
         "board_lod_per_island": tri_lod, "board_lod_total": sum(tri_lod.values()), "forts_demo": sorted(FORTS),
         "house_type_fallbacks": KV.FALLBACKS[0], "ship_berth_lane_gap_deg": berth, "pines_moved_from_forts": cleared, "ship_materials": ship_mats,
         "ship_triangles_each": sum(len(p.vertices) - 2 for o in proto for p in o.data.polygons), "materials": sorted(made)}
with open(os.path.join(OUT, "board-v3-facts.json"), "w") as f:
    json.dump(facts, f, indent=1)
print("FACT", json.dumps({k: v for k, v in facts.items() if not isinstance(v, dict)}))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "board_v3.blend"), relative_remap=True)
