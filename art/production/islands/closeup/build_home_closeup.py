"""Close-inspection benchmark (Q26, 6 Dec 2026): ONE home harbor, H1, as a beautiful miniature settlement for the
Phase B close camera (140 / 60 / 30 studs). Development only; nothing in the game changes until the owners accept it.

Why the 30-stud view showed blocks (Q26 investigation): the board islands never had detailed architecture. Their
houses are settle_v4 boxes (about 145 triangles each, black window quads); the only "LOD0" (kit v6) is the same boxes
with a denser terrain. The detailed architecture exists as the nine approved spawn-harbor buildings (true scale), and
those are already in Roblox, baked and textured (tools/HarborV2Art, LOD0 and LOD1).

What this builds (same island as the board: kit v6 home, board v5 seed 419, turned 210 degrees, at Map.luau H1):
- the SAME plan (plots, paths, quay, pier, trees, fort site) from KIT.plan_island, so the close-up never moves anything;
- buildings: on every plot one of the approved harbor buildings at miniature scale (LOD1 from <b>_baked.blend, the
  geometry and textures the game already has; at 1/8 scale a 30-stud view equals the harbor's 240-stud view, which is
  what LOD1 was made for). Front (-Y) downhill like the plot; scale fitted to the plot, 0.10 to 0.135;
- the approved lighthouse on the lighthouse site;
- new Blender geometry: a denser terrain (cell 0.3, 16k triangles, smooth), a coursed-stone quay wall with coping, a
  planked pier on posts with braces and bollards, cobbled paths with kerbs, a drystone garden wall per plot edge
  facing downhill, shore rocks along the waterline, boulders, the approved pines (pines2 "lod1": cores under needle
  sprays, the style made for this apparent size), dinghies;
- terrain and the new stone/timber pieces are baked into one 2048 colour atlas at export (export_home_closeup.py).

  blender -b --factory-startup --python closeup/build_home_closeup.py [-- render=140,60,30] [samples=32] [pct=100]
  -> closeup/H1_closeup.blend, closeup/H1-closeup-facts.json, closeup/renders/*.jpg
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
ISL = os.path.dirname(HERE)
PROD = os.path.dirname(ISL)
for p in (ISL, os.path.join(PROD, "vegetation"), os.path.join(PROD, "tools"), os.path.join(PROD, "harbor")):
    sys.path.insert(0, p)
import build_kit_v6 as KIT
import landform_v4 as LF
import settle_v6 as S
import board_materials_v4 as BM4
import pines2 as P2
import veg_materials as VEG
import matlib as ML

ARGS = dict(a.split("=", 1) for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) if "=" in a)
RENDER = [int(x) for x in ARGS.get("render", "").split(",") if x]
SAMPLES = int(ARGS.get("samples", 32))
PCT = int(ARGS.get("pct", 100))
V = LF.V
IID = "H1"
MAN = json.load(open(os.path.join(ISL, "board", "board-v5-manifest.json")))["islands"][IID]
HARBOR = os.path.join(PROD, "harbor")
OUTR = os.path.join(HERE, "renders")
os.makedirs(OUTR, exist_ok=True)

# the approved buildings: file, LOD1 object, wall body (metres, origin at the body's front-left corner; the lighthouse
# is centred) - the same body boxes as tools/HarborV2Data.luau BUILDINGS (size / 2.857)
M2S = 5 / 1.75
BUILD = {
    "HarborHouse": ("harbor-house/harbor-house_baked.blend", 7.4, 7.2, False),
    "FishermanCottage": ("fisherman-cottage/fisherman-cottage_baked.blend", 8.2, 5.6, False),
    "TownhouseNarrow": ("townhouse-narrow/townhouse-narrow_baked.blend", 5.8, 7.0, False),
    "TownhouseWide": ("townhouse-wide/townhouse-wide_baked.blend", 9.2, 7.4, False),
    "MerchantHouse": ("merchant-house-v2/merchant-house-v2_baked.blend", 13.2, 10.1, False),
    "Tavern": ("tavern-v2/tavern-v2_baked.blend", 9.6, 8.2, False),
    "ChandlerShop": ("chandler-shop-v2/chandler-shop-v2_baked.blend", 8.0, 7.4, False),
    "Warehouse": ("warehouse-v2/warehouse-v2_baked.blend", 13.1, 19.4, False),
    "Lighthouse": ("lighthouse/lighthouse_baked.blend", 0.0, 0.0, True),
}
S_MIN, S_MAX = 0.075, 0.115                          # true scale x this (the ships are about 1/16)
FITS = {"warehouse": ["Warehouse"], "town": ["TownhouseNarrow", "MerchantHouse", "HarborHouse"],
        "house": ["HarborHouse", "TownhouseWide", "MerchantHouse"],
        "cottage": ["FishermanCottage", "TownhouseWide", "Tavern", "ChandlerShop", "HarborHouse"]}
TRADES = ("Tavern", "ChandlerShop")

# ---------------------------------------------------------------- scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
root = bpy.data.collections.new("H1_Closeup")
sc.collection.children.link(root)


def coll(name):
    c = bpy.data.collections.new(name)
    root.children.link(c)
    return c


C_GROUND, C_BUILD, C_PINES = coll("Ground"), coll("Buildings"), coll("Pines")
POS = Vector((0.0, 300.0, 0.0))                     # Map.luau H1 (0, -300) -> Blender (x, -z)
ROT = math.radians(MAN["rotation_deg"])
anchor = bpy.data.objects.new("H1_LOD0", None)
anchor.location, anchor.rotation_euler = POS, (0, 0, ROT)
root.objects.link(anchor)


def parent(o):
    o.parent = anchor
    return o


# ---------------------------------------------------------------- the island's plan (identical to the board)
L, plan = KIT.home()
L.seed = MAN["seed"]
r = random.Random(L.seed)
L.o = Vector((r.uniform(-300, 300), r.uniform(-300, 300), r.uniform(-300, 300)))
assert not MAN["mirrored"], "H1 is not mirrored (the benchmark does not copy the mirror code)"
town, trees_list, wind, keep_out = KIT.plan_island(L, plan)
kinds = {}
for b in town:
    kinds[b["kind"]] = kinds.get(b["kind"], 0) + 1
assert len(town) == MAN["buildings"] and kinds == MAN["kinds"], (len(town), kinds, MAN["kinds"])
assert len(trees_list) == MAN["trees"], (len(trees_list), MAN["trees"])
print("PLAN ok:", len(town), "buildings", kinds, len(trees_list), "trees")

# ---------------------------------------------------------------- terrain
terr = LF.build(L, "H1_Terrain_raw", cell=0.3, coll=C_GROUND)
raw_tris = LF.tri_count(terr)
t = LF.decimate(terr, 16000, "H1_Closeup_Terrain")
bpy.data.objects.remove(terr)
for cc in list(t.users_collection):
    cc.objects.unlink(t)
C_GROUND.objects.link(t)
parent(t)
for p in t.data.polygons:
    p.use_smooth = True
t.data.set_sharp_from_angle(angle=math.radians(50)) if hasattr(t.data, "set_sharp_from_angle") else None

# ---------------------------------------------------------------- new miniature dressing (Geo, board material slots)
G = S.make_geo(0)
rng = random.Random(L.seed * 11 + 5)
UP = Vector((0, 0, 1))


def box(c3, ax, hw, hd, z0, z1, mat, inset=0.0):
    """An oriented box: c3 its base centre (x, y), ax its long axis (unit, 2D), half sizes hw x hd, from z0 to z1."""
    ax = Vector((ax.x, ax.y, 0)).normalized()
    ay = Vector((-ax.y, ax.x, 0))
    o = Vector((c3.x, c3.y, 0))
    q = [o + ax * u + ay * v for u, v in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd))]
    b = [p + UP * z0 for p in q]
    tp = [p + UP * z1 for p in q]
    cen = o + UP * (z0 + z1) / 2
    G.face(tp, mat, cen)
    for i in range(4):
        j = (i + 1) % 4
        G.face([b[i], b[j], tp[j], tp[i]], mat, cen)


def polyline_samples(pts, step):
    out = []
    for a, b in zip(pts, pts[1:]):
        n = max(1, int((b - a).length / step))
        for k in range(n):
            f = k / n
            out.append((a.lerp(b, f), (b - a).normalized()))
    out.append((pts[-1], (pts[-1] - pts[-2]).normalized()))
    return out


# 1. the quay wall: coursed dressed stone on the sea side of each quay strip, coping stones on top, steps down
def quay_wall(pts, hw, ztop):
    blocks = 0
    for a, b in zip(pts, pts[1:]):
        d = (b - a)
        ln = d.length
        ax = d.normalized()
        nrm = V(ax.y, -ax.x)                                  # right of the direction: the sea side (land on the left)
        mid = (a + b) / 2
        if L.height(*(mid + nrm * (hw + 0.6))) > -0.1:          # land there: no wall on this side
            nrm = -nrm
            if L.height(*(mid + nrm * (hw + 0.6))) > -0.1:
                continue
        face = nrm * hw
        courses = [(-0.9, -0.55), (-0.55, -0.2), (-0.2, 0.15), (0.15, 0.5), (0.5, ztop - 0.12)]
        for ci, (z0, z1) in enumerate(courses):
            u = -0.18 * (ci % 2)
            while u < ln:
                bl = min(rng.uniform(0.34, 0.5), ln - u)
                if bl > 0.06:
                    c = a + ax * (u + bl / 2) + face + nrm * rng.uniform(-0.012, 0.012)
                    box(c, ax, bl / 2 - 0.012, 0.07, z0 + 0.012, z1 - 0.012, "Masonry")
                    blocks += 1
                u += bl
        u = 0.0
        while u < ln:                                          # coping: long slabs proud of the face
            bl = min(0.62, ln - u)
            if bl > 0.06:
                c = a + ax * (u + bl / 2) + face - nrm * 0.12
                box(c, ax, bl / 2 - 0.01, 0.22, ztop - 0.12, ztop + 0.03, "Masonry")
            u += bl
        # a flight of landing steps halfway along, down the face into the water
        if ln > 3.0:
            for k in range(5):
                c = mid + face + nrm * (0.14 + 0.16 * k)
                box(c, ax, 0.42, 0.09, -0.6, ztop - 0.17 - 0.17 * k, "Stone")
        # iron rings and bollards on the coping
        u = 0.9
        while u < ln - 0.4:
            c = a + ax * u + face - nrm * 0.22
            G.cyl(V(c.x, c.y), 0.07, 0.055, ztop + 0.03, ztop + 0.2, 6, "Iron")
            u += 1.8
    return blocks


QUAY_BLOCKS = sum(quay_wall(pts, hw, z) for pts, hw, z in L.quays)


# 2. the pier: planks across stringers, posts in pairs with cross braces, bollards and a ladder at the head
def pier(start, direction, length, width=1.2, z=0.75):
    ax = Vector((direction.x, direction.y)).normalized()
    ay = V(-ax.y, ax.x)
    u = 0.0
    while u < length:                                          # planks with gaps
        c = start + ax * (u + 0.07)
        box(c, ay, width / 2 - 0.02 + rng.uniform(-0.02, 0.02), 0.06, z - 0.05, z, "Timber")
        u += 0.15
    for s in (-1, 1):                                          # stringers and posts
        c = start + ax * (length / 2) + ay * (s * (width / 2 - 0.12))
        box(c, ax, length / 2, 0.05, z - 0.18, z - 0.05, "Timber")
        k = 0.0
        while k <= length + 0.01:
            pc = start + ax * k + ay * (s * (width / 2 - 0.06))
            G.cyl(V(pc.x, pc.y), 0.075, 0.07, -1.2, z + (0.25 if k in (0.0,) or k > length - 0.01 else -0.02), 6,
                  "Timber")
            k += 0.7
    k = 0.35
    while k < length:                                          # cross braces under the deck
        a3 = start + ax * k
        p0 = a3 + ay * (-(width / 2 - 0.06))
        p1 = a3 + ay * (width / 2 - 0.06)
        S.tube(G, (p0.x, p0.y, -0.3), (p1.x, p1.y, z - 0.2), 0.025, 4, "Timber", caps=False)
        k += 1.4
    head = start + ax * length
    for s in (-1, 1):
        c = head - ax * 0.15 + ay * (s * 0.35)
        G.cyl(V(c.x, c.y), 0.08, 0.07, z, z + 0.24, 7, "Iron")
    for s in (-1, 1):                                          # ladder rails and rungs off the head
        c = head + ax * 0.04 + ay * (s * 0.14)
        S.tube(G, (c.x, c.y, -0.5), (c.x, c.y, z + 0.1), 0.02, 4, "Iron", caps=False)
    for k in range(5):
        zz = -0.3 + k * 0.22
        p0, p1 = head + ax * 0.04 + ay * -0.14, head + ax * 0.04 + ay * 0.14
        S.tube(G, (p0.x, p0.y, zz), (p1.x, p1.y, zz), 0.015, 4, "Iron", caps=False)


for st, d, ln in plan.get("piers", []):
    pier(st, d, ln)


# 3. cobbled paths with kerb stones: a ribbon that follows the ground, stones along both edges
def cobble_path(pts, w=0.9):
    sm = polyline_samples(pts, 0.28)
    rings = []
    for p, d in sm:
        n = V(-d.y, d.x)
        l, rr = p + n * (w / 2), p - n * (w / 2)
        rings.append((Vector((l.x, l.y, L.height(l.x, l.y) + 0.05)), Vector((p.x, p.y, L.height(p.x, p.y) + 0.07)),
                      Vector((rr.x, rr.y, L.height(rr.x, rr.y) + 0.05))))
    for (a0, a1, a2), (b0, b1, b2) in zip(rings, rings[1:]):
        G.face([a0, a1, b1, b0], "Path", (a1 + b1) / 2 - Vector((0, 0, 1)))
        G.face([a1, a2, b2, b1], "Path", (a1 + b1) / 2 - Vector((0, 0, 1)))
    for i, (p, d) in enumerate(sm[:-1]):
        if i % 2:
            continue
        n = V(-d.y, d.x)
        for s in (-1, 1):
            c = p + n * (s * (w / 2 + 0.04))
            z = L.height(c.x, c.y)
            box(c, d, 0.13, 0.05, z - 0.1, z + 0.1, "Masonry")


for pts in plan.get("paths", []):
    cobble_path(pts)


# 4. retaining walls under every terrace (the board's own walls, level 0) and a drystone garden wall on the downhill
#    edge of each plot (stones of varied length, a capping course)
WALLS = 0
for b in town:
    WALLS += S.retaining(G, L, b["pad"], b["z"])
    pad = b["pad"]
    P = S.frame(pad["c"], pad["yaw"])
    hw, hd = pad["hw"] + 0.25, pad["hd"] + 0.25
    a3, b3 = P(-hw, -hd, 0), P(hw, -hd, 0)
    ax = (b3 - a3).normalized()
    u = 0.0
    ln = (b3 - a3).length
    gap = rng.uniform(0.35, 0.65)                              # the garden gate, near the middle
    while u < ln:
        sl = min(rng.uniform(0.18, 0.3), ln - u)
        if not (gap * ln - 0.28 < u < gap * ln + 0.28) and sl > 0.05:
            c = a3 + ax * (u + sl / 2)
            z = b["z"]
            box(V(c.x, c.y), V(ax.x, ax.y), sl / 2 - 0.01, 0.07, z - 0.15, z + 0.22 + rng.uniform(-0.03, 0.03), "WallStone")
        u += sl

# 5. shore rocks: irregular half-sunk stones wherever the coast meets the water away from quays and beaches
def rock(c, r, z, mat="WetRock"):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=r)
    sx, sy, sz = rng.uniform(0.8, 1.3), rng.uniform(0.7, 1.1), rng.uniform(0.45, 0.75)
    yaw = rng.uniform(0, 6.28)
    for v in bm.verts:
        v.co = Vector((v.co.x * sx * (1 + rng.uniform(-0.15, 0.15)), v.co.y * sy * (1 + rng.uniform(-0.15, 0.15)),
                       v.co.z * sz))
        v.co.rotate(Matrix.Rotation(yaw, 3, "Z"))
        v.co += Vector((c.x, c.y, z))
    for f in bm.faces:
        G.face([v.co for v in f.verts], mat, Vector((c.x, c.y, z)))
    bm.free()


ROCKS = 0
quay_pts = [p for pts, hw, z in L.quays for p, _ in polyline_samples(pts, 0.5)]
beach = [(c, rr) for c, rr in L.beaches]
for i in range(900):
    a = i * 2.39996
    rr = 6 + (i % 90) * 0.24
    p = V(math.cos(a) * rr, math.sin(a) * rr)
    h = L.height(p.x, p.y)
    if not (-0.35 < h < 0.25):
        continue
    if any((p - q).length < 2.0 for q in quay_pts) or any((p - c).length < r0 + 0.8 for c, r0 in beach):
        continue
    if rng.random() < 0.55:
        rock(p, rng.uniform(0.18, 0.42), h - 0.05)
        ROCKS += 1
NB = KIT.boulders(L, plan.get("boulders", 0), rng, G)

# 6. the board's other dressing at level 0 (watchtower, boats as dinghies below, fort site stays natural)
for kind, c, rr, face in plan.get("landmarks", []):
    if kind == "watchtower":
        S.watchtower(G, c, L.height(c.x, c.y))
for c, yaw in plan.get("boats", []):
    S.boat(G, c, yaw, 0.02, L=1.9, W=0.7)
dress = G.to_object("H1_Closeup_Dress", C_GROUND)
parent(dress)

# ---------------------------------------------------------------- pines (approved pines2, "lod1": cores under sprays)
M = P2.Mesh()
for i, (p, ht, kind) in enumerate(trees_list):
    z = L.height(p.x, p.y) - 0.12
    M.extend(P2.pine(kind, ht, 1000 + i * 7, "lod1", wind=wind, at=(p.x, p.y, z), heading=i * 0.37))
trunk = bpy.data.materials.get("Trunk") or bpy.data.materials.new("Trunk")
pines = M.build("H1_Closeup_Pines", [trunk, VEG.needle_cards(), VEG.needle_core()], C_PINES)
parent(pines)

# ---------------------------------------------------------------- the approved buildings on the plots
cache = {}


def mesh_box(me):
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]; zs = [v.co.z for v in me.vertices]
    return Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))


def to_roblox(p):                                                # Blender world -> Roblox world (board convention)
    return [round(p.x, 4), round(p.z, 4), round(-p.y, 4)]


def tints(dst, src):                                             # the baked materials multiply by tw_tint_<SET>
    for k in src.keys():
        if k.startswith("tw_"):
            dst[k] = src[k]


def source(name):
    if name in cache:
        return cache[name]
    rel, W, D, centred = BUILD[name]
    path = os.path.join(HARBOR, rel)
    before = set(bpy.data.images)
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = [n for n in src.objects if n.endswith("_LOD1")]
    ob = dst.objects[0]
    for im in set(bpy.data.images) - before:                     # texture paths are relative to the building's file
        if im.filepath.startswith("//"):
            im.filepath = os.path.normpath(os.path.join(os.path.dirname(path), im.filepath[2:].replace("\\", "/")))
            im.reload()
    cache[name] = ob
    return ob


# which building on which plot: for each plot (nearest the quay first) the unused approved building that fits it at the
# largest scale (the trades get the first quay-side plots); a model repeats only when every fitting one is used. The
# warehouse turns its long side along the quay (a gable-fronted store on a plot laid along the contour).
def fit(name, b, turn):
    lo, hi = mesh_box(source(name).data)
    W, D = hi.x - lo.x, hi.y - lo.y
    if turn:
        W, D = D, W
    return min((b["w"] + 0.45) / (W * M2S), (b["d"] + 0.45) / (D * M2S))


order = sorted(range(len(town)), key=lambda i: (town[i]["c"] - plan["anchor"]).length)
used = {}
assign = {}
for rank, i in enumerate(order):
    b = town[i]
    turn = b["kind"] == "warehouse"
    cands = FITS.get(b["kind"], FITS["cottage"])
    least = min(used.get(n, 0) for n in cands)
    pool = [n for n in cands if used.get(n, 0) == least]
    best = max(pool, key=lambda n: fit(n, b, turn) + (0.03 if rank < 3 and n in TRADES else 0.0))
    used[best] = used.get(best, 0) + 1
    assign[i] = (best, turn)

placed = []
facts_b = []
from mathutils.bvhtree import BVHTree
_bm = bmesh.new()
_bm.from_mesh(t.data)                              # island-local coordinates, as the plan
GROUND = BVHTree.FromBMesh(_bm)
_bm.free()


def ground_z(c, yaw, hw, hd):
    """The real terrain mesh under a footprint (median of a 3 x 3 grid inside 70% of it): what the building stands on."""
    zs = []
    for u in (-0.7, 0.0, 0.7):
        for v in (-0.7, 0.0, 0.7):
            q = S.frame(c, yaw)(u * hw, v * hd, 0)
            hit = GROUND.ray_cast(Vector((q.x, q.y, 60.0)), Vector((0, 0, -1)))
            if hit[0] is not None:
                zs.append(hit[0].z)
    zs.sort()
    if not zs:
        print("GROUND none under", c)
    return zs[len(zs) // 2] if zs else None


for i, b in enumerate(town):
    name, turn = assign[i]
    rel, W, D, centred = BUILD[name]
    # the plot is w (along the contour, local u) x d (local v); the house's width W lies along u, its front downhill
    src = source(name)
    lo, hi = mesh_box(src.data)
    s = max(S_MIN, min(S_MAX, fit(name, b, turn)))
    ob = bpy.data.objects.new("H1_%s_%d" % (name, i), src.data)
    tints(ob, src)
    bw, bd = (hi.x - lo.x) * s * M2S / 2, (hi.y - lo.y) * s * M2S / 2
    if turn:
        bw, bd = bd, bw
    gz = ground_z(b["c"], b["yaw"], bw, bd)
    if gz is not None and abs(gz - b["z"]) > 0.02:
        print("GROUND plot %d %s: pad %.2f, terrain %.2f" % (i, name, b["z"], gz))
        b = dict(b, z=gz)
    off = Matrix.Translation(Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
    ob.matrix_basis = (Matrix.Translation(Vector((b["c"].x, b["c"].y, b["z"]))) @ Matrix.Rotation(b["yaw"] + (math.pi / 2 if turn else 0.0), 4, "Z")
                       @ Matrix.Scale(s * M2S, 4) @ off)
    C_BUILD.objects.link(ob)
    parent(ob)
    placed.append(ob)
    facts_b.append(dict(plot=i, kind=b["kind"], building=name, scale=round(s * M2S, 5), centre_local=[round(b["c"].x, 3),
                   round(b["c"].y, 3)], z=round(b["z"], 3), yaw_local=round(b["yaw"], 5), plot_w=round(b["w"], 3),
                   plot_d=round(b["d"], 3), body=[W, D], turned=turn))
for kind, c, rr, face in plan.get("landmarks", []):
    if kind == "lighthouse":
        z = L.height(c.x, c.y)
        s = 0.12                                                   # a landmark: a little larger than the houses
        ob = bpy.data.objects.new("H1_Lighthouse", source("Lighthouse").data)
        tints(ob, source("Lighthouse"))
        assert s <= 0.12
        yaw = math.atan2(face.y, face.x) - math.pi / 2 if face is not None else 0.0
        ob.matrix_basis = Matrix.Translation(Vector((c.x, c.y, z))) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(s * M2S, 4)
        C_BUILD.objects.link(ob)
        parent(ob)
        placed.append(ob)
        facts_b.append(dict(plot="lighthouse", building="Lighthouse", scale=round(s * M2S, 5),
                            centre_local=[round(c.x, 3), round(c.y, 3)], z=round(z, 3), yaw_local=round(yaw, 5),
                            body=[0, 0], centred=True))

# ---------------------------------------------------------------- checks: overlaps, floating, inside the ring
def footprint(ob):
    m = ob.matrix_world
    pts = [m @ Vector(c) for c in ob.bound_box]
    xs, ys = [p.x for p in pts], [p.y for p in pts]
    return min(xs), max(xs), min(ys), max(ys)


bpy.context.view_layer.update()
for ob, f in zip(placed, facts_b):
    lo, hi = mesh_box(ob.data)
    mw = ob.matrix_world
    centre = mw @ ((lo + hi) / 2)
    xw = (mw.to_3x3() @ Vector((1, 0, 0))).normalized()          # the building's local +X in the world
    theta = math.atan2(xw.y, xw.x)
    f["roblox_centre"] = to_roblox(centre)                     # the LOD1 mesh box centre
    f["roblox_yaw"] = round(theta + math.pi, 6)                # CFrame.Angles(0, yaw, 0) of the HarborV2Art frame
    f["roblox_scale"] = round(mw.to_scale().x / M2S, 6)        # times the true-scale Roblox building
    f["blender_box_m"] = [round(x, 3) for x in (hi - lo)]
problems = []
def obb(ob, shrink=0.9):
    lo, hi = mesh_box(ob.data)
    c = (lo + hi) / 2
    hx, hy = (hi.x - lo.x) / 2 * shrink, (hi.y - lo.y) / 2 * shrink
    mw = ob.matrix_basis
    return [(mw @ Vector((c.x + u, c.y + v, 0))).to_2d() for u, v in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]


for i, a in enumerate(placed):
    for b2 in placed[i + 1:]:
        if KIT.overlaps(obb(a), obb(b2)):
            problems.append("overlap %s %s" % (a.name, b2.name))
for f in facts_b:
    if f["plot"] == "lighthouse":
        continue
    b = town[f["plot"]]
    bw, bd = f["blender_box_m"][0] * f["scale"] * 0.85, f["blender_box_m"][1] * f["scale"] * 0.85
    corners = S.rect(b["c"], b["yaw"], bw / 2, bd / 2)
    gaps = [b["z"] - L.height(q.x, q.y) for q in corners]
    if max(gaps) > 0.6:
        problems.append("plot %d %s stands %.2f above the ground at a corner" % (f["plot"], f["building"], max(gaps)))
print("CHECKS", problems or "ok")

# ---------------------------------------------------------------- materials, sea, facts
print("MATERIALS", BM4.apply_all())
# paths, the quay top and the stone pads: granite setts at miniature size (the board's light paving read as white strips)
sett = ML.cobbles("Setts_mini", "Object", 2.6, style="v2")
for ob in (t, dress):
    for k, m in enumerate(ob.data.materials):
        if m is not None and m.name.split("_v4")[0] in ("Path", "Stone"):
            ob.data.materials[k] = sett
sea = bpy.data.meshes.new("Sea")
sea.from_pydata([(-400, -100, 0), (400, -100, 0), (400, 700, 0), (-400, 700, 0)], [], [(0, 1, 2, 3)])
sea.materials.append(BM4.sea("Sea_v4"))
seao = bpy.data.objects.new("Sea", sea)
sc.collection.objects.link(seao)

tri = LF.tri_count
counts = dict(terrain=tri(t), terrain_raw=raw_tris, dress=tri(dress), pines=tri(pines),
              buildings=sum(tri(o) for o in placed), building_objects=len(placed))
counts["total"] = counts["terrain"] + counts["dress"] + counts["pines"] + counts["buildings"]
facts = dict(island=IID, seed=L.seed, rotation_deg=MAN["rotation_deg"], position_blender=list(POS)[:2],
             position_roblox=[MAN["map_x"], MAN["map_z"]], buildings=facts_b, triangles=counts, quay_blocks=QUAY_BLOCKS,
             retaining_walls=WALLS, shore_rocks=ROCKS, boulders=NB, problems=problems, trees=len(trees_list))
json.dump(facts, open(os.path.join(HERE, "H1-closeup-facts.json"), "w"), indent=1)
print("TRIANGLES", counts)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "H1_closeup.blend"))

# ---------------------------------------------------------------- renders through the game camera (seat 1)
if RENDER:
    cd = bpy.data.cameras.new("C")
    cd.clip_end = 3000
    cam = bpy.data.objects.new("C", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cd.type, cd.sensor_fit, cd.angle = "PERSP", "VERTICAL", math.radians(50)

    def pitch(d):                                                # StrategyCamera V2 pitchFor
        tt = max(0.0, min(1.0, (140 - d) / (140 - 30)))
        return math.radians(52) + (math.radians(32) - math.radians(52)) * tt * tt * (3 - 2 * tt)

    back = POS.normalized()                                      # seat 1 looks from home 1's side
    focus = POS + Vector((0, 0, 2.0))
    for d in RENDER:
        pt = pitch(d)
        eye = focus + back * (math.cos(pt) * d) + Vector((0, 0, math.sin(pt) * d))
        cam.location = eye
        cam.rotation_euler = (focus - eye).to_track_quat("-Z", "Y").to_euler()
        ML.cycles(sc, SAMPLES, (1600, 900))
        ML.neutral_day(sc, 215.0, 48.0)
        sc.render.resolution_percentage = PCT
        sc.render.image_settings.file_format = "JPEG"
        sc.render.filepath = os.path.join(OUTR, "blender-H1-%03d.jpg" % d)
        bpy.ops.render.render(write_still=True)
        print("WROTE", sc.render.filepath)
