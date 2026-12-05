"""Board v5 (6 Dec 2026, after the owner's Q19 decisions): the kit v6 islands on the 21-island board, behind
development-only boundaries (a Blender assembly and a manifest; nothing in the game changes).
Kept exactly: the 21 island centres (Map.luau place()), gameplay sizes, the 45 lanes, the ownership rings, the camera.
New:
- each island is composed for the gameplay camera (decision B): the strategy camera of seat k always looks from the
  side of home k (yaw = atan2(home.x, home.z)), so an island's harbor is turned toward the cameras of the players who
  see it closest (its own player first for homes), then given its own offset so that neighbours never repeat; every
  second island of a kind is mirrored. Harbor, waterfront and town face the near players; the manifest lists the
  angles and a camera score (0..1) against board v4's harbors-face-the-middle rule;
- ships rest at the harbor mouth of their island (the berth turns with the island), kept off the lanes; the manifest
  gives each art berth next to the game's current berth (BoardView.berth: the side facing the middle), because the
  game would need the art berths at integration (a decision for later, not made here);
- forts only when built (decision A): every island has a fort site and a fort object per LOD (Forts_LOD1/2), hidden
  unless the island is in FORTS_BUILT (a demo state for the renders: one fort of each island kind, flying the owner's
  colour); the fort's world point is in the manifest (the game's Root.Fort attachment);
- LOD switch (decision C): LOD1 within 300 studs of the camera, LOD2 beyond (render_board_v5 picks per island; the game
  module with hysteresis is islands/integration/IslandLod.luau).
  blender -b --factory-startup --python build_board_v5.py -> board/board_v5.blend, board/board-v5-manifest.json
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
import build_kit_v6 as KIT
import landform_v4 as LF
import settle_v6 as S
import board_materials as BM
import board_materials_v4 as BM4
from islandkit import K

OUT = os.path.join(HERE, "board")
SHIP = os.path.normpath(os.path.join(HERE, "..", "..", "..", "prototypes", "blender-ship", "tidewright_ship.blend"))
SIZE = KIT.SIZE
SEATS = ["D55E00", "56B4E9", "F0E442", "009E73", "CC79A7", "EDE6D6"]
FORTS_BUILT = {"H4", "C3", "R5", "G2"}            # demo state for the renders: one fort of each kind
DEMO_OWNER = {"C3": 4, "G2": 5}                    # demo state: neutral islands taken (a fort needs an owner)
VARIETY = {"H1": 30, "H2": -25, "H3": 40, "H4": -30, "H5": 25, "H6": -40,      # degrees off the camera-best side:
           "C1": -20, "C2": 15, "C3": -10, "C4": 25, "C5": -15, "C6": 20,      # neighbours never repeat, and a
           "R1": 20, "R2": -30, "R3": 10, "R4": -20, "R5": 30, "R6": -15,      # three-quarter view reads better
           "G1": 25, "G2": -20, "G3": 35}                                      # than a harbor seen straight on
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
        P["fort"] = (mx(P["fort"][0]),) + tuple(P["fort"][1:])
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
    if plan.get("fort"):
        fc, Rf = plan["fort"][:2]
        if fc.length + Rf + 1.0 > SIZE[kind] * 1.12 + 3.0 - 1.5:
            bad.append("fort reaches the ring")
        bad += ["fort site: " + b for b in KIT.fort_conflicts(L, plan)]
    return bad


# ---------------------------------------------------------------- composing for the gameplay camera
SEAT_SIDE = {k: math.atan2(POS["H%d" % k].y, POS["H%d" % k].x) for k in range(1, 7)}   # where seat k's camera stands


def seat_weights(iid):
    """How much each seat's camera matters for this island: its own player most, then the nearest players."""
    out = []
    for k in range(1, 7):
        d = (POS["H%d" % k] - POS[iid]).length
        out.append((3.0 if iid == "H%d" % k else math.exp(-d / 160.0) + 0.05, SEAT_SIDE[k]))
    return out


def camera_score(iid, face):
    """0..1: 1 = the harbor faces every weighted camera, 0.5 = seen side-on, 0 = turned away."""
    ws = seat_weights(iid)
    return sum(w * (0.5 + 0.5 * math.cos(face - a)) for w, a in ws) / sum(w for w, _ in ws)


def compose(iid):
    best = max((math.radians(d) for d in range(0, 360, 2)), key=lambda t: camera_score(iid, t))
    return best + math.radians(VARIETY[iid]), best


def lane_dirs(iid):
    c = POS[iid]
    return [math.atan2((POS[b if a == iid else a] - c).y, (POS[b if a == iid else a] - c).x) for a, b in LANES if iid in (a, b)]


def berth_angle(iid, face):
    """The ship's resting side: the harbor mouth, moved (at most 30 degrees) to keep 25 degrees clear of every lane."""
    lns = lane_dirs(iid)
    gap = lambda t: min(abs((t - l + math.pi) % (2 * math.pi) - math.pi) for l in lns)
    best = max((face + math.radians(o) for o in range(-30, 31, 2)),
               key=lambda t: (round(min(gap(t), math.radians(25)), 3), -abs(t - face)))
    return best, gap(best)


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
    old_face = to_c + math.pi if kind == "great" else to_c         # board v4: harbors face the middle (great: out)
    face, best = compose(iid)
    rot = face + math.pi / 2                        # local -y (the harbor) turned to face `face`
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
        G, walls, nb = KIT.dress(L, plan, town, level, L.seed, trees_list)
        objs[level].append(G.to_object("%s_Built_lod%d" % (iid, level), cl))
        if level == 1:
            objs[level].append(KIT.mid_trees(L, trees_list, "%s_Pines_lod1" % iid, cl, wind)[0])
        else:
            objs[level].append(KIT.board_trees(L, trees_list, "%s_Pines_lod2" % iid, cl, 2)[0])
        if plan.get("fort"):
            Gf, finfo = KIT.fort_geo(L, plan, level)
            fo = Gf.to_object("%s_Fort_lod%d" % (iid, level), fcl)
            fo.parent = bpy.data.objects[parts[level]["empty"]]
            fo["built"] = iid in FORTS_BUILT
            fo.hide_render = iid not in FORTS_BUILT
            parts[level]["fort"] = fo.name
            parts[level]["fort_triangles"] = tri(fo)
        for o in objs[level]:
            if o:
                o.parent = bpy.data.objects[parts[level]["empty"]]
        parts[level]["objects"] = [o.name for o in objs[level] if o]
        parts[level]["triangles"] = sum(tri(o) for o in objs[level])
    fort = None
    if plan.get("fort"):
        fl = rot2(plan["fort"][0], rot)
        fort = dict(site_local=[round(plan["fort"][0].x, 2), round(plan["fort"][0].y, 2)], radius=plan["fort"][1],
                    point_blender=[round(c.x + fl.x, 2), round(c.y + fl.y, 2), round(finfo["z"] + 1.2, 2)],
                    point_roblox=[round(c.x + fl.x, 2), round(finfo["z"] + 1.2, 2), round(-(c.y + fl.y), 2)],
                    foundation=round(finfo["foundation"], 2), landing=finfo["landing"], built_in_demo=iid in FORTS_BUILT)
    manifest[iid] = dict(
        kind=kind, map_x=x, map_z=z, blender=[round(c.x, 1), round(c.y, 1)], rotation_deg=round(math.degrees(rot), 1),
        harbor_faces_deg=round(math.degrees(face) % 360, 1), camera_best_deg=round(math.degrees(best) % 360, 1),
        variety_deg=VARIETY[iid], camera_score=round(camera_score(iid, face), 3),
        camera_score_v4=round(camera_score(iid, old_face), 3), fort=fort, mirrored=mirrored, seed=L.seed,
        seed_tries=attempt + 1, checks_failed=bad, seat=seat, ring_radius=round(SIZE[kind] * 1.12 + 3.0, 1),
        buildings=len(town), kinds={k2: sum(1 for b in town if b["kind"] == k2) for k2 in sorted({b["kind"] for b in town})},
        trees=len(trees_list), retaining_walls=walls, lod1=parts[1], lod2=parts[2],
        town_rejections=plan.get("why", {}), waterfront_rejections=plan.get("why_wf", {}), blocks=plan.get("why_blocks", {}))
    print("ISLAND", iid, kind, "face %.0f (best %.0f) score %.2f (v4 %.2f)" % (math.degrees(face) % 360, math.degrees(best) % 360,
          camera_score(iid, face), camera_score(iid, old_face)), "mirror" if mirrored else "", "tries", attempt + 1, "LOD1", parts[1]["triangles"],
          "LOD2", parts[2]["triangles"], "buildings", len(town), "FAILED" if bad else "ok", bad)

print("MATERIALS", BM4.apply_all())
OWNER = {i[0]: (i[4] if i[0][0] in "HR" else DEMO_OWNER.get(i[0])) for i in ISL}

# ---------------------------------------------------------------- rings, lanes, sea, ships (board v3, unchanged)
scene = bpy.context.scene.collection
neutral = BM.colour("Neutral", "#B8B8B0")
seatm = [BM.colour("Seat%d" % (k + 1), "#" + SEATS[k]) for k in range(6)]
cream = BM.colour("FortFlag_none", "#E8E2D0")
for iid in KIND:
    for level in (1, 2):
        fo = bpy.data.objects.get("%s_Fort_lod%d" % (iid, level))
        if fo is None:
            continue
        for sl in fo.material_slots:
            if sl.material is not None and sl.material.name == "FortFlag":
                sl.link = "OBJECT"
                sl.material = seatm[OWNER[iid] - 1] if OWNER[iid] else cream
for iid, kind, x, z, seat in ISL:
    owned = OWNER[iid]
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
for iid in KIND:
    if not OWNER[iid]:
        continue
    k = OWNER[iid]
    c = POS[iid]
    face = math.radians(manifest[iid]["harbor_faces_deg"])
    best, g = berth_angle(iid, face)
    d = Vector((math.cos(best), math.sin(best), 0))
    p = c + d * (SIZE[KIND[iid]] * 1.12 + 3.0 + 4.6)
    heading = math.atan2(d.y, d.x)
    berth[iid] = round(math.degrees(g), 1)
    tm = -c.normalized() if c.length > 1 else Vector((0, 1, 0))     # BoardView.berth today: toward the middle
    if KIND[iid] == "great":
        tm = -tm
    gb = c + tm * (SIZE[KIND[iid]] + 8)
    manifest[iid]["berth_art"] = dict(blender=[round(p.x, 2), round(p.y, 2)], roblox=[round(p.x, 2), round(-p.y, 2)],
                                      deg=round(math.degrees(best) % 360, 1), lane_gap_deg=round(math.degrees(g), 1),
                                      off_harbor_deg=round(math.degrees(best - face), 1))
    manifest[iid]["berth_game_now"] = dict(roblox=[round(gb.x, 2), round(-gb.y, 2)])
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
    forts_built_demo=sorted(FORTS_BUILT), demo_owner=DEMO_OWNER, ship_berth_lane_gap_deg=berth, islands_failing_checks=failed,
    camera_score_mean=round(sum(m["camera_score"] for m in manifest.values()) / len(manifest), 3),
    camera_score_mean_v4=round(sum(m["camera_score_v4"] for m in manifest.values()) / len(manifest), 3),
    fort_triangles_lod1=max(m["lod1"].get("fort_triangles", 0) for m in manifest.values()),
    fort_triangles_lod2=max(m["lod2"].get("fort_triangles", 0) for m in manifest.values()))
os.makedirs(OUT, exist_ok=True)
with open(os.path.join(OUT, "board-v5-manifest.json"), "w") as fh:
    json.dump(dict(summary=summary, islands=manifest), fh, indent=1)
print("SUMMARY", json.dumps(summary))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "board_v5.blend"), relative_remap=True)
print("SAVED")
