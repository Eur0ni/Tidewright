"""The 21-island strategy board, fourth pass (priority 6 preparation, 6 Dec 2026): the island kit v5 on the game's
board. A Blender preview and integration data only, NOT Roblox: nothing in the game changes.

  blender -b --factory-startup --python build_board_v4.py
  -> board/board_v4.blend: an Empty per island and LOD (<id>_LOD1, <id>_LOD2) holding the position and rotation, its
     terrain, built and pine meshes as children; collections Board_LOD1, Board_LOD2, Forts_LOD1, Forts_LOD2;
     rings, lanes, sea and ships as in board v3
  -> board/board-v4-manifest.json: per island its id, kind, Map.luau position, rotation, mirror, seed, object names
     per LOD, triangles and the placement checks (the data an integration would read)

Unchanged game data (Map.luau, as boards v2 and v3): the 21 islands, their identifiers and positions, kinds, the
gameplay radius per kind, the 45 lanes, the ownership rings (radius x 1.12 + 3; home and reef in the seat colour, the
rest neutral), the ships at the homes. The harbor faces the board centre (home, cove, reef) or away from it (great
port), as in board v3. Every island stays inside its ring (checked, below).

No two islands are the same model, yet each kind keeps its identity (four types players can learn): every island is
its kind's kit v5 landform with its own noise seed (coast and slopes differ), its own town (the planner re-runs:
other houses, roofs and colours), and every second island of a kind is mirrored. One wind for the whole board.

Gameplay LODs only: LOD1 (closest zoom, 140 studs) and LOD2 (full board); LOD0 stays the kit showcase.
Forts are a gameplay piece (6 coin, +1 defence, one per island): a great port's keep is always there, the fort's walls
are separate objects (Forts_LOD1 / Forts_LOD2) for the game to show when a fort is built. This preview shows one on G2.
Fort sites on the other kinds are not designed yet (decision needed).
"""
import json
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_kit_v5 as KIT
import landform_v4 as LF
import settle_v5 as S
import board_materials as BM
import board_materials_v4 as BM4
from islandkit import K

OUT = os.path.join(HERE, "board")
SHIP = os.path.normpath(os.path.join(HERE, "..", "..", "..", "prototypes", "blender-ship", "tidewright_ship.blend"))
SIZE = KIT.SIZE
SEATS = ["D55E00", "56B4E9", "F0E442", "009E73", "CC79A7", "EDE6D6"]
FORT_SHOWN = {"G2"}
WIND = Vector((0.55, -0.83))                       # one wind for the board (from the north-north-west)
MAKERS = {"home": KIT.home, "great": KIT.great, "cove": KIT.cove, "reef": KIT.reef}
V = LF.V


def place(radius, degrees):                       # Map.luau's place()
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
POS = {i[0]: Vector((i[2], -i[3], 0)) for i in ISL}  # Roblox x, z -> Blender x, -y (as board v3)
KIND = {i[0]: i[1] for i in ISL}
assert len(ISL) == 21 and len(LANES) == 45


# ---------------------------------------------------------------- variation
def reseed(L, seed):
    L.seed = seed
    r = random.Random(seed)
    L.o = Vector((r.uniform(-300, 300), r.uniform(-300, 300), r.uniform(-300, 300)))


def mx(p):
    return V(-p.x, p.y)


def mirror(L, plan):
    """Mirror an island's design in x. Quays keep the land on their left (reversed); frame-built things facing local
    -v keep their front (yaw -> -yaw); boats keep their bow (yaw -> pi - yaw)."""
    L.lobes = [(mx(c), a, b, -r) for c, a, b, r in L.lobes]
    L.cuts = [(mx(c), a, b, -r) for c, a, b, r in L.cuts]
    L.hills = [(mx(c), r, h) for c, r, h in L.hills]
    L.valleys = [([mx(p) for p in pts], a, b) for pts, a, b in L.valleys]
    L.beaches = [(mx(c), r) for c, r in L.beaches]
    L.stacks = [(mx(c), r, h) for c, r, h in L.stacks]
    L.moles = [([mx(p) for p in pts][::-1], hw, z) for pts, hw, z in L.moles]
    L.quays = [([mx(p) for p in pts][::-1], hw, z) for pts, hw, z in L.quays]
    L.dip = V(-L.dip.x, L.dip.y)
    P = plan
    for key in ("weather", "anchor"):
        if P.get(key) is not None:
            P[key] = mx(P[key])
    for key in ("town_box", "tree_box"):
        if key in P:
            x0, x1, y0, y1 = P[key]
            P[key] = (-x1, -x0, y0, y1)
    P["landmarks"] = [(k, mx(c), r, (mx(f) if f is not None else None)) for k, c, r, f in P.get("landmarks", [])]
    P["paths"] = [[mx(p) for p in pts] for pts in P.get("paths", [])]
    P["piers"] = [(mx(st), mx(d), ln) for st, d, ln in P.get("piers", [])]
    for key in ("boats", "beach_boats", "racks", "lighters", "timber"):
        P[key] = [(mx(c), math.pi - y) for c, y in P.get(key, [])]
    for key in ("cranes", "cargo"):
        P[key] = [(mx(c), -y) for c, y in P.get(key, [])]
    if P.get("wreck"):
        c, y = P["wreck"]
        P["wreck"] = (mx(c), math.pi - y)
    if P.get("slip"):
        c, y, ln = P["slip"]
        P["slip"] = (mx(c), -y, ln)
    if P.get("fort"):
        c, r = P["fort"]
        P["fort"] = (mx(c), r)
    if P.get("blocks"):
        P["blocks"] = [(k, mx(c), -y, wd, d) for k, c, y, wd, d in P["blocks"]]
    if P.get("trees_at"):
        P["trees_at"] = [(mx(c), h) for c, h in P["trees_at"]]
    if P.get("quay_line"):
        pts, hw = P["quay_line"]
        P["quay_line"] = ([mx(p) for p in pts][::-1], hw)


def checks(L, plan, town, kind):
    """What must hold for the island to go on the board; a list of failures (empty = good)."""
    bad = []
    for b in town:
        if L.height(b["c"].x, b["c"].y) < 0.5:
            bad.append("building %s in water" % b["kind"])
    for c, _ in plan.get("cranes", []):
        if not 0.6 <= L.height(c.x, c.y) <= 1.3:
            bad.append("crane off the quay (%.1f)" % L.height(c.x, c.y))
    for key in ("boats", "lighters"):
        for c, _ in plan.get(key, []):
            if L.height(c.x, c.y) > -0.3:
                bad.append("%s on land (%.1f)" % (key[:-1], L.height(c.x, c.y)))
    for st, d, ln in plan.get("piers", []):
        e = st + d.normalized() * ln
        if L.height(e.x, e.y) > -0.2:
            bad.append("pier ends on land")
    if plan.get("slip"):
        c, yaw, ln = plan["slip"]
        e = S.frame(c, yaw)(0, -ln / 2 + 0.4, 0)
        if L.height(e.x, e.y) > -0.3:
            bad.append("slip does not reach the water")
    for k2, c, r, face in plan.get("landmarks", []):
        if L.height(c.x, c.y) < 0.3:
            bad.append("%s in water" % k2)
    lim = SIZE[kind] * 1.12 + 3.0 - 1.6                # the ring's inner edge, with a margin
    worst = 0.0
    for i in range(96):
        a = 2 * math.pi * i / 96
        for r in (lim, lim + 0.8):
            if L.height(r * math.cos(a), r * math.sin(a)) > 0.0:
                worst = max(worst, r)
    if worst:
        bad.append("land reaches the ring (r %.1f)" % worst)
    return bad


def rot2(v, a):
    return V(v.x * math.cos(a) - v.y * math.sin(a), v.x * math.sin(a) + v.y * math.cos(a))


def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(c)
    return c


# ---------------------------------------------------------------- the islands
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
C1, C2, F1, F2 = coll("Board_LOD1"), coll("Board_LOD2"), coll("Forts_LOD1"), coll("Forts_LOD2")
manifest, counts = {}, {k: 0 for k in SIZE}
tri = lambda o: LF.tri_count(o) if o else 0
for iid, kind, x, z, seat in ISL:
    c = POS[iid]
    to_c = math.atan2(-c.y, -c.x)
    side = to_c + math.pi if kind == "great" else to_c
    rot = side + math.pi / 2                        # local -y (the harbor) turned to face `side`
    mirrored = counts[kind] % 2 == 1
    counts[kind] += 1
    base_seed = sum(ord(ch) * (i + 3) for i, ch in enumerate(iid)) + 7
    for attempt in range(8):
        L, plan = MAKERS[kind]()
        reseed(L, base_seed + 1000 * attempt)
        if mirrored:
            mirror(L, plan)
        town, trees_list, _, _ = KIT.plan_island(L, plan)
        bad = checks(L, plan, town, kind)
        if not bad:
            break
        print("RETRY", iid, attempt, bad)
    wind = tuple(rot2(WIND, -rot))
    parts = {}
    for level, cl, fcl in ((1, C1, F1), (2, C2, F2)):
        e = bpy.data.objects.new("%s_LOD%d" % (iid, level), None)
        e.location, e.rotation_euler = c, (0.0, 0.0, rot)
        cl.objects.link(e)
        parts[level] = {"empty": e.name}
    terr = LF.build(L, iid + "_Terrain_raw", cell=0.4, coll=C1)
    objs = {1: [], 2: []}
    for level, cl, target in ((1, C1, KIT.LOD1_TRIS[kind]), (2, C2, KIT.LOD2_TRIS[kind])):
        t = LF.decimate(terr, target, "%s_Terrain_lod%d" % (iid, level))
        for cc in list(t.users_collection):
            cc.objects.unlink(t)
        cl.objects.link(t)
        objs[level].append(t)
    bpy.data.objects.remove(terr)
    for level, cl, fcl in ((1, C1, F1), (2, C2, F2)):
        G, walls, nb = KIT.dress(L, plan, town, level, L.seed, trees_list, fort_parts="keep")
        objs[level].append(G.to_object("%s_Built_lod%d" % (iid, level), cl))
        if level == 1:
            objs[level].append(KIT.mid_trees(L, trees_list, "%s_Pines_lod1" % iid, cl, wind)[0])
        else:
            objs[level].append(KIT.board_trees(L, trees_list, "%s_Pines_lod2" % iid, cl, 2)[0])
        if plan.get("fort"):
            fc, Rf = plan["fort"]
            Gf = S.make_geo(level)
            S.fort(Gf, fc, plan["fort_z"], Rf, None, plan["anchor"] - fc, parts="walls")
            fo = Gf.to_object("%s_Fort_lod%d" % (iid, level), fcl)
            fo.parent = bpy.data.objects[parts[level]["empty"]]
            fo.hide_render = iid not in FORT_SHOWN
            parts[level]["fort"] = fo.name
            parts[level]["fort_triangles"] = tri(fo)
        for o in objs[level]:
            if o:
                o.parent = bpy.data.objects[parts[level]["empty"]]
        parts[level]["objects"] = [o.name for o in objs[level] if o]
        parts[level]["triangles"] = sum(tri(o) for o in objs[level])
    manifest[iid] = dict(
        kind=kind, map_x=x, map_z=z, blender=[round(c.x, 1), round(c.y, 1)], rotation_deg=round(math.degrees(rot), 1),
        harbor_faces="away from the centre" if kind == "great" else "the centre", mirrored=mirrored, seed=L.seed,
        seed_tries=attempt + 1, checks_failed=bad, seat=seat, ring_radius=round(SIZE[kind] * 1.12 + 3.0, 1),
        buildings=len(town), kinds={k2: sum(1 for b in town if b["kind"] == k2) for k2 in sorted({b["kind"] for b in town})},
        trees=len(trees_list), retaining_walls=walls, lod1=parts[1], lod2=parts[2],
        town_rejections=plan.get("why", {}), waterfront_rejections=plan.get("why_wf", {}), blocks=plan.get("why_blocks", {}))
    print("ISLAND", iid, kind, "mirror" if mirrored else "", "tries", attempt + 1, "LOD1", parts[1]["triangles"],
          "LOD2", parts[2]["triangles"], "buildings", len(town), "FAILED" if bad else "ok", bad)

print("MATERIALS", BM4.apply_all())

# ---------------------------------------------------------------- rings, lanes, sea, ships (board v3, unchanged)
scene = bpy.context.scene.collection
neutral = BM.colour("Neutral", "#B8B8B0")
seatm = [BM.colour("Seat%d" % (k + 1), "#" + SEATS[k]) for k in range(6)]
for iid, kind, x, z, seat in ISL:
    owned = seat if iid[0] in "HR" else None
    bm = bmesh.new()
    K.torus(bm, POS[iid] + Vector((0, 0, 0.25)), (0, 0, 1), SIZE[kind] * 1.12 + 3.0, 0.7 if owned else 0.45, 48, 6)
    me = bpy.data.meshes.new("Ring_" + iid)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(seatm[owned - 1] if owned else neutral)
    o = bpy.data.objects.new("Ring_" + iid, me)
    scene.objects.link(o)
lane_bm = bmesh.new()
for a, b in LANES:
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
scene.objects.link(bpy.data.objects.new("Lanes", lane_me))
bpy.ops.mesh.primitive_plane_add(size=3200, location=(0, 0, 0))
sea = bpy.context.active_object
sea.name = "Sea"
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.subdivide(number_cuts=80)
bpy.ops.object.mode_set(mode="OBJECT")
sea.data.materials.append(BM4.sea("Sea_v4"))
with bpy.data.libraries.load(SHIP, link=False) as (src, dst):
    dst.collections = [cc for cc in src.collections if cc == "LOD2_Roblox"]
proto = [o for o in dst.collections[0].all_objects if o.type == "MESH"]
SHIP_TEX = os.path.dirname(SHIP)
for im in bpy.data.images:
    if im.filepath and not os.path.exists(bpy.path.abspath(im.filepath)):
        hit = [os.path.join(r, im.name) for r, _, fs in os.walk(SHIP_TEX) if im.name in fs]
        if hit:
            im.filepath = hit[0]
            im.reload()
        print("IMAGE", im.name, "->", hit[:1] or "MISSING")
berth = {}
for k in range(1, 7):
    c = POS["H%d" % k]
    iid = "H%d" % k
    a0 = math.atan2(-c.y, -c.x)
    lns = [math.atan2((POS[b if a == iid else a] - c).y, (POS[b if a == iid else a] - c).x) for a, b in LANES if iid in (a, b)]
    gap = lambda t: min(abs((t - l + math.pi) % (2 * math.pi) - math.pi) for l in lns)
    best = max((a0 + math.radians(o) for o in range(-80, 81, 2)), key=lambda t: (round(gap(t), 2), -abs(t - a0)))
    d = Vector((math.cos(best), math.sin(best), 0))
    p = c + d * (SIZE["home"] * 1.12 + 3.0 + 4.6)
    heading = math.atan2(d.y, d.x)
    berth[iid] = round(math.degrees(gap(best)), 1)
    mark = bpy.data.objects.new("Berth_" + iid, None)
    mark.location, mark.rotation_euler = p, (0.0, 0.0, heading)
    scene.objects.link(mark)
    for o in proto:
        n = o.copy()
        scene.objects.link(n)
        n.matrix_world = Matrix.Translation(p) @ Matrix.Rotation(heading, 4, "Z") @ Matrix.Scale(0.4261, 4) @ o.matrix_world
        n.data = o.data
        if "Pennant" in o.name:
            for sl in n.material_slots:
                sl.link = "OBJECT"
                sl.material = seatm[k - 1]
for o in proto:
    o.hide_render = True
C2.hide_render = True
F2.hide_render = True

failed = {i: m["checks_failed"] for i, m in manifest.items() if m["checks_failed"]}
summary = dict(
    islands=len(ISL), lanes=len(LANES), lod1_total=sum(m["lod1"]["triangles"] for m in manifest.values()),
    lod2_total=sum(m["lod2"]["triangles"] for m in manifest.values()),
    lod1_max=max(m["lod1"]["triangles"] for m in manifest.values()), lod2_max=max(m["lod2"]["triangles"] for m in manifest.values()),
    buildings=sum(m["buildings"] for m in manifest.values()), mirrored=sum(1 for m in manifest.values() if m["mirrored"]),
    forts_shown=sorted(FORT_SHOWN), ship_berth_lane_gap_deg=berth, islands_failing_checks=failed)
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "board-v4-manifest.json"), "w") as fh:
    json.dump(dict(summary=summary, islands=manifest), fh, indent=1)
print("SUMMARY", json.dumps(summary))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "board_v4.blend"), relative_remap=True)
print("SAVED")
