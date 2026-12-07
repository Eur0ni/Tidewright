"""Close-inspection islands (Q26 production, 6 Dec 2026): any of the 21 board islands as a miniature maritime place for
the Phase B close camera (30-140 studs). Development only (DevIslandLod0). H1 (build_home_closeup.py) was the approved
benchmark; this is the same method for every island, with the H1 review's fixes.

  blender -b --factory-startup --python closeup/build_closeup.py -- island=G1 [render=30] [samples=16] [pct=50]
  -> closeup/islands/<ID>_closeup.blend, closeup/islands/<ID>-facts.json (, closeup/renders/blender-<ID>-030.jpg)

What it keeps (the board never moves): the board v5 island, rebuilt from its manifest seed, mirrored like the board,
turned like the board; KIT.plan_island gives the same plots, paths, quays, piers, landmarks, fort site and trees.
What it adds:
- buildings: the nine approved harbor buildings (their LOD1, already uploaded and textured in tools/HarborV2Art) at
  miniature scale on every plot (0.075-0.115 of true size); the great port's terrace rows become three or four
  joined town houses; repeats in one place get another colourway (facts "variant": the Roblox builder tints the
  SurfaceAppearances, the .blend multiplies the tw_tint properties the same way);
- terrain: the board landform at cell 0.3 (decimated per kind); grass and rock share one material that blends on a
  smoothed rockiness attribute (no stair-step edges), grass in three greens with dry patches and dark tufts;
- new Blender geometry per kind: coursed quay walls with coping, landing steps and bollards (quays and moles), timber
  piers on braced posts, cobbled lanes with kerbs, retaining walls, drystone garden walls with gates, shrubs and gorse,
  barrels and crates on the quays, shore rocks; great ports: crane, cargo yard, lighters, building slip, timber
  stacks; coves: windmill with lattice sails, net racks with nets, lobster pots, beached boats; reefs: layered rocks,
  beacon, the wreck's ribs, sparse heath, no settlement;
- the approved pines (pines2 "lod1"), sunk to their lowest root so none floats on a slope.
Everything new keeps out of the fort site (the built fort stands there) and the landmark pads.
"""
import json
import math
import os
import random
import sys

import bpy
import bmesh
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ISL = os.path.dirname(HERE)
PROD = os.path.dirname(ISL)
for p in (ISL, os.path.join(PROD, "vegetation"), os.path.join(PROD, "tools"), os.path.join(PROD, "harbor")):
    sys.path.insert(0, p)
import build_kit_v6 as KIT
import landform_v4 as LF
import settle_v6 as S
import settle_v4 as S4
import board_materials_v4 as BM4
import board_materials as BM
import pines2 as P2
import veg_materials as VEG
import matlib as ML

for extra in ("Shrub", "Gorse", "Heath", "Dirt"):
    if extra not in S4.SLOTS:
        S4.SLOTS.append(extra)

ARGS = dict(a.split("=", 1) for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) if "=" in a)
IID = ARGS.get("island", "H1")
RENDER = [int(x) for x in ARGS.get("render", "").split(",") if x]
SAMPLES = int(ARGS.get("samples", 16))
PCT = int(ARGS.get("pct", 50))
MAN = json.load(open(os.path.join(ISL, "board", "board-v5-manifest.json")))["islands"][IID]
KIND = MAN["kind"]
V = LF.V
UP = Vector((0, 0, 1))
HARBOR = os.path.join(PROD, "harbor")
OUTD = os.path.join(HERE, "islands")
OUTR = os.path.join(HERE, "renders")
os.makedirs(OUTD, exist_ok=True)
os.makedirs(OUTR, exist_ok=True)
MAKERS = {"home": KIT.home, "great": KIT.great, "cove": KIT.cove, "reef": KIT.reef}
TERRAIN_TRIS = {"home": 16000, "great": 16000, "cove": 12000, "reef": 11000}
WIND = Vector((0.55, -0.83))                                        # build_board_v5: one wind for the board

M2S = 5 / 1.75
BUILD = {
    "HarborHouse": "harbor-house/harbor-house_baked.blend",
    "FishermanCottage": "fisherman-cottage/fisherman-cottage_baked.blend",
    "TownhouseNarrow": "townhouse-narrow/townhouse-narrow_baked.blend",
    "TownhouseWide": "townhouse-wide/townhouse-wide_baked.blend",
    "MerchantHouse": "merchant-house-v2/merchant-house-v2_baked.blend",
    "Tavern": "tavern-v2/tavern-v2_baked.blend",
    "ChandlerShop": "chandler-shop-v2/chandler-shop-v2_baked.blend",
    "Warehouse": "warehouse-v2/warehouse-v2_baked.blend",
    "Lighthouse": "lighthouse/lighthouse_baked.blend",
}
S_MIN, S_MAX = 0.075, 0.115
FITS = {
    "home": {"warehouse": ["Warehouse"], "town": ["TownhouseNarrow", "MerchantHouse", "HarborHouse"],
             "house": ["HarborHouse", "TownhouseWide", "MerchantHouse"], "ell": ["MerchantHouse", "HarborHouse", "TownhouseWide"],
             "custom": ["MerchantHouse"], "gwh": ["Warehouse"],
             "cottage": ["FishermanCottage", "TownhouseWide", "Tavern", "ChandlerShop", "HarborHouse"], "hut": ["FishermanCottage"]},
    "great": {"gwh": ["Warehouse"], "warehouse": ["Warehouse"], "custom": ["MerchantHouse"],
              "town": ["TownhouseNarrow", "MerchantHouse", "HarborHouse"], "house": ["MerchantHouse", "HarborHouse", "TownhouseWide"],
              "ell": ["MerchantHouse", "HarborHouse"], "cottage": ["ChandlerShop", "Tavern", "FishermanCottage"],
              "hut": ["FishermanCottage"]},
    "cove": {"cottage": ["FishermanCottage", "HarborHouse"], "hut": ["FishermanCottage"],              # fishing places, no town houses
             "house": ["HarborHouse", "FishermanCottage"], "town": ["HarborHouse"], "ell": ["HarborHouse"],
             "warehouse": ["Warehouse"], "custom": ["Tavern"], "gwh": ["Warehouse"]},
}
FITS["reef"] = FITS["cove"]
TRADES = ("Tavern", "ChandlerShop")
ROW_MODELS = ["TownhouseNarrow", "TownhouseWide", "HarborHouse", "TownhouseNarrow"]
# colourways for repeats (keys are the baked material sets; Roblox: SurfaceAppearance named so; mul = multiply, set =
# replace). Index 0 is the approved look. Kept in step with tools/IslandCloseup.luau PALETTES.
PALETTES = [
    {},
    {"LIMEWASH": ("mul", (1.0, 0.86, 0.66)), "PLASTER": ("mul", (1.0, 0.86, 0.66)), "TRIM": ("mul", (1.0, 0.93, 0.85)),
     "RUBBLE": ("mul", (1.0, 0.92, 0.8)), "SLATE": ("mul", (0.8, 0.8, 0.86)), "PAINTED_DOOR": ("set", (0.06, 0.16, 0.09)),
     "PAINTED_SHUTTER": ("set", (0.06, 0.16, 0.09))},
    {"LIMEWASH": ("mul", (0.86, 0.9, 0.96)), "PLASTER": ("mul", (0.86, 0.9, 0.96)), "RUBBLE": ("mul", (0.88, 0.86, 0.84)),
     "SLATE": ("mul", (1.06, 0.92, 0.8)), "PAINTED_DOOR": ("set", (0.3, 0.06, 0.04)), "PAINTED_SHUTTER": ("set", (0.3, 0.06, 0.04))},
    {"LIMEWASH": ("mul", (1.0, 0.84, 0.78)), "PLASTER": ("mul", (1.0, 0.84, 0.78)), "TRIM": ("mul", (0.95, 0.9, 0.88)),
     "RUBBLE": ("mul", (0.92, 0.9, 0.92)), "SLATE": ("mul", (0.7, 0.72, 0.75)), "PAINTED_DOOR": ("set", (0.05, 0.08, 0.2)),
     "PAINTED_SHUTTER": ("set", (0.05, 0.08, 0.2))},
    {"LIMEWASH": ("mul", (0.94, 0.88, 0.76)), "PLASTER": ("mul", (0.94, 0.88, 0.76)), "RUBBLE": ("mul", (1.04, 0.98, 0.9)),
     "SLATE": ("mul", (0.9, 0.95, 1.05)), "PAINTED_DOOR": ("set", (0.18, 0.12, 0.06))},
]


def rot2(v, a):
    return V(v.x * math.cos(a) - v.y * math.sin(a), v.x * math.sin(a) + v.y * math.cos(a))


# ---------------------------------------------------------------- the board's variation (build_board_v5, unchanged)
def reseed(L, seed):
    L.seed = seed
    r = random.Random(seed)
    L.o = Vector((r.uniform(-300, 300), r.uniform(-300, 300), r.uniform(-300, 300)))


def mx(p):
    return V(-p.x, p.y)


def mirror(L, plan):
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


# ---------------------------------------------------------------- scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
root = bpy.data.collections.new(IID + "_Closeup")
sc.collection.children.link(root)


def coll(name):
    c = bpy.data.collections.new(name)
    root.children.link(c)
    return c


C_GROUND, C_BUILD, C_PINES = coll("Ground"), coll("Buildings"), coll("Pines")
POS = Vector((MAN["blender"][0], MAN["blender"][1], 0.0))
ROT = math.radians(MAN["rotation_deg"])
anchor = bpy.data.objects.new(IID + "_LOD0", None)
anchor.location, anchor.rotation_euler = POS, (0, 0, ROT)
root.objects.link(anchor)


def parent(o):
    o.parent = anchor
    return o


# ---------------------------------------------------------------- the island's plan (identical to the board)
L, plan = MAKERS[KIND]()
reseed(L, MAN["seed"])
if MAN["mirrored"]:
    mirror(L, plan)
town, trees_list, wind, keep_out = KIT.plan_island(L, plan)   # wind: as the approved H1
kinds = {}
for b in town:
    kinds[b["kind"]] = kinds.get(b["kind"], 0) + 1
assert len(town) == MAN["buildings"] and kinds == MAN["kinds"], (IID, len(town), kinds, MAN["kinds"])
assert len(trees_list) == MAN["trees"], (IID, len(trees_list), MAN["trees"])
print("PLAN ok:", IID, KIND, len(town), "buildings", kinds, len(trees_list), "trees", "mirrored" if MAN["mirrored"] else "")
rng = random.Random(L.seed * 11 + 5)
fort_c = plan["fort"][0] if plan.get("fort") else None
fort_r = plan["fort"][1] if plan.get("fort") else 0.0


def clear_of_fort(p, margin=1.0):
    return fort_c is None or (p - fort_c).length > fort_r + margin


def clear_of_landmarks(p, margin=0.5):
    for k2, c, r, face in plan.get("landmarks", []):
        if (p - c).length < max(r, 1.0) + margin:
            return False
    return True


def on_pad(p, margin=0.3):
    return any(L.pad_sd(p, pd) < margin for pd in L.pads)


def on_path(p, w=0.75):
    for pts in plan.get("paths", []):
        if LF.poly(p, pts)[0] < w:
            return True
    for pts, hw, z in L.quays + L.moles:
        if LF.poly(p, pts)[0] < hw + 0.3:
            return True
    for st, d, ln in plan.get("piers", []):
        dn = d.normalized()
        t = (p - st).dot(dn)
        if -0.5 < t < ln + 0.5 and abs((p - st).cross(dn)) < 1.0:
            return True
    return False


# ---------------------------------------------------------------- terrain
terr = LF.build(L, IID + "_Terrain_raw", cell=0.3, coll=C_GROUND)
raw_tris = LF.tri_count(terr)
t = LF.decimate(terr, TERRAIN_TRIS[KIND], IID + "_Closeup_Terrain")
bpy.data.objects.remove(terr)
for cc in list(t.users_collection):
    cc.objects.unlink(t)
C_GROUND.objects.link(t)
parent(t)
for p in t.data.polygons:
    p.use_smooth = True

# rockiness per vertex: the share of its faces the landform made Rock or WetRock, smoothed twice, so grass and rock meet
# in a soft, broken edge instead of a staircase of triangles
ROCKY = {LF.SLOTS.index("Rock"), LF.SLOTS.index("WetRock")}
LAND = {LF.SLOTS.index("Rock"), LF.SLOTS.index("Grass")}
me = t.data
# the landform paints whole pads and lane cuts Stone, slopes included; up close a steep Stone face read as pale concrete.
# Only flat Stone stays paving (setts); steeper Stone becomes rock (and blends like rock)
STEEP_STONE = 0
for f in me.polygons:
    if f.material_index == LF.SLOTS.index("Stone") and f.normal.z < 0.82:
        f.material_index = LF.SLOTS.index("Rock")
        STEEP_STONE += 1
# the landform calls fairly gentle slopes Rock (right for the far board, a bare grey hill up close): turf stays on
# slopes up to ~57 degrees (reefs ~44), rock keeps the cliffs
TURF_Z = 0.72 if KIND == "reef" else 0.55
TURFED = 0
for f in me.polygons:
    if f.material_index == LF.SLOTS.index("Rock") and f.normal.z >= TURF_Z and f.center.z > 0.6:
        f.material_index = LF.SLOTS.index("Grass")
        TURFED += 1
vals = [0.0] * len(me.vertices)
cnt = [0] * len(me.vertices)
for f in me.polygons:
    r_ = 1.0 if f.material_index in ROCKY else 0.0
    for vi in f.vertices:
        vals[vi] += r_
        cnt[vi] += 1
vals = [v / c if c else 0.0 for v, c in zip(vals, cnt)]
nbr = [[] for _ in me.vertices]
for e in me.edges:
    a, b = e.vertices
    nbr[a].append(b)
    nbr[b].append(a)
for _ in range(1):
    vals = [(vals[i] * 2 + sum(vals[j] for j in nbr[i])) / (2 + len(nbr[i])) for i in range(len(vals))]
attr = me.color_attributes.new("rk", "FLOAT_COLOR", "POINT")
for i, v in enumerate(vals):
    attr.data[i].color = (v, v, v, 1.0)
LAND_SLOT = LF.SLOTS.index("Grass")
for f in me.polygons:                                             # grass and rock: one blended material (slot Grass)
    if f.material_index == LF.SLOTS.index("Rock"):
        f.material_index = LAND_SLOT

_bm = bmesh.new()
_bm.from_mesh(t.data)
GROUND = BVHTree.FromBMesh(_bm)
_bm.free()


def gz(x, y):
    hit = GROUND.ray_cast(Vector((x, y, 60.0)), Vector((0, 0, -1)))
    return hit[0].z if hit[0] is not None else L.height(x, y)


# ---------------------------------------------------------------- new miniature dressing
G = S.make_geo(0)
LIFE = dict(pier=[], cargo=[], rack=[], boat=[], perch=[], crane=[])   # Q28: where townsfolk and birds can be (facts)
SG = S.make_geo(0)   # Q28: windmill sails, their own object <ID>_Closeup_Sails (the game turns them about the hub)


def box(c3, ax, hw, hd, z0, z1, mat):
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
            out.append((a.lerp(b, k / n), (b - a).normalized()))
    out.append((pts[-1], (pts[-1] - pts[-2]).normalized()))
    return out


def blob(c, r, z, mat, squash=0.7, n=1):
    """A rough rounded lump (icosphere, jittered): rocks, shrubs."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=n, radius=r)
    sx, sy = rng.uniform(0.8, 1.25), rng.uniform(0.75, 1.15)
    yaw = rng.uniform(0, 6.28)
    for v in bm.verts:
        v.co = Vector((v.co.x * sx * (1 + rng.uniform(-0.15, 0.15)), v.co.y * sy * (1 + rng.uniform(-0.15, 0.15)),
                       v.co.z * squash * (1 + rng.uniform(-0.1, 0.1))))
        v.co.rotate(Matrix.Rotation(yaw, 3, "Z"))
        v.co += Vector((c.x, c.y, z))
    for f in bm.faces:
        G.face([v.co for v in f.verts], mat, Vector((c.x, c.y, z)))
    bm.free()


# 1. quay walls (quays: the sea side; moles: both sides), coping, landing steps, bollards
def quay_wall(pts, hw, ztop, both=False):
    blocks = 0
    for a, b in zip(pts, pts[1:]):
        d = b - a
        ln = d.length
        if ln < 0.2:
            continue
        ax = d.normalized()
        sides = []
        for nrm in (V(ax.y, -ax.x), V(-ax.y, ax.x)):
            if both or L.height(*((a + b) / 2 + nrm * (hw + 0.6))) <= -0.1:
                sides.append(nrm)
            if sides and not both:
                break
        for nrm in sides:
            face = nrm * hw
            courses = [(-0.9, -0.55), (-0.55, -0.2), (-0.2, 0.15), (0.15, 0.5), (0.5, ztop - 0.12)]
            for ci, (z0, z1) in enumerate(courses):
                if z1 <= z0 + 0.05:
                    continue
                u = -0.18 * (ci % 2)
                while u < ln:
                    bl = min(rng.uniform(0.34, 0.5), ln - u)
                    if bl > 0.06:
                        c = a + ax * (max(u, 0) + bl / 2) + face + nrm * rng.uniform(-0.012, 0.012)
                        box(c, ax, bl / 2 - 0.012, 0.07, z0 + 0.012, z1 - 0.012, "Masonry")
                        blocks += 1
                    u += bl
            u = 0.0
            while u < ln:
                bl = min(0.62, ln - u)
                if bl > 0.06:
                    box(a + ax * (u + bl / 2) + face - nrm * 0.12, ax, bl / 2 - 0.01, 0.22, ztop - 0.12, ztop + 0.03, "Masonry")
                u += bl
            if ln > 3.0 and not both:
                mid = (a + b) / 2
                for k in range(5):
                    box(mid + face + nrm * (0.14 + 0.16 * k), ax, 0.42, 0.09, -0.6, ztop - 0.17 - 0.17 * k, "Stone")
            u = 0.9
            while u < ln - 0.4:
                c = a + ax * u + face - nrm * 0.22
                G.cyl(V(c.x, c.y), 0.07, 0.055, ztop + 0.03, ztop + 0.2, 6, "Iron")
                u += 1.8
    return blocks


QUAY_BLOCKS = sum(quay_wall(pts, hw, z) for pts, hw, z in L.quays)
QUAY_BLOCKS += sum(quay_wall(pts, hw, z, both=True) for pts, hw, z in L.moles)


# 2. piers: planks over stringers, posts in braced pairs, bollards and a ladder at the head
def pier(start, direction, length, width=1.2, z=0.75):
    ax = Vector((direction.x, direction.y)).normalized()
    ay = V(-ax.y, ax.x)
    u = 0.0
    while u < length:
        box(start + ax * (u + 0.07), ay, width / 2 - 0.02 + rng.uniform(-0.02, 0.02), 0.06, z - 0.05, z, "Timber")
        u += 0.15
    for s in (-1, 1):
        box(start + ax * (length / 2) + ay * (s * (width / 2 - 0.12)), ax, length / 2, 0.05, z - 0.18, z - 0.05, "Timber")
        k = 0.0
        while k <= length + 0.01:
            pc = start + ax * k + ay * (s * (width / 2 - 0.06))
            G.cyl(V(pc.x, pc.y), 0.075, 0.07, -1.2, z + (0.25 if k == 0.0 or k > length - 0.01 else -0.02), 6, "Timber")
            k += 0.7
    k = 0.35
    while k < length:
        a3 = start + ax * k
        p0, p1 = a3 + ay * (-(width / 2 - 0.06)), a3 + ay * (width / 2 - 0.06)
        S.tube(G, (p0.x, p0.y, -0.3), (p1.x, p1.y, z - 0.2), 0.025, 4, "Timber", caps=False)
        k += 1.4
    head = start + ax * length
    LIFE["pier"].append(((head - ax * 0.35).to_3d() + Vector((0, 0, z)), (start + ax * 0.3).to_3d() + Vector((0, 0, z)), ax))
    for s in (-1, 1):
        c = head - ax * 0.15 + ay * (s * 0.35)
        G.cyl(V(c.x, c.y), 0.08, 0.07, z, z + 0.24, 7, "Iron")
    for s in (-1, 1):
        c = head + ax * 0.04 + ay * (s * 0.14)
        S.tube(G, (c.x, c.y, -0.5), (c.x, c.y, z + 0.1), 0.02, 4, "Iron", caps=False)
    for k in range(5):
        zz = -0.3 + k * 0.22
        p0, p1 = head + ax * 0.04 + ay * -0.14, head + ax * 0.04 + ay * 0.14
        S.tube(G, (p0.x, p0.y, zz), (p1.x, p1.y, zz), 0.015, 4, "Iron", caps=False)


for st, d, ln in plan.get("piers", []):
    pier(st, d, ln)


# 3. cobbled lanes with kerbs, draped on the ground; stone steps where a lane climbs steeply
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
    steps = 0
    for i, (p, d) in enumerate(sm[:-1]):
        n = V(-d.y, d.x)
        if i % 2 == 0:
            for s in (-1, 1):
                c = p + n * (s * (w / 2 + 0.04))
                z = L.height(c.x, c.y)
                box(c, d, 0.13, 0.05, z - 0.1, z + 0.1, "Masonry")
        q = sm[i + 1][0]
        rise = L.height(q.x, q.y) - L.height(p.x, p.y)
        if abs(rise) > 0.16 and i % 2 == 0:                             # a step riser across the lane, in the setts
            zt = max(L.height(q.x, q.y), L.height(p.x, p.y)) + 0.07
            box((p + q) / 2, n, w / 2 - 0.02, 0.05, zt - abs(rise) - 0.05, zt + 0.01, "Path")
            steps += 1
    return steps


STEPS = sum(cobble_path(pts) for pts in plan.get("paths", []))

# 4. retaining walls under the terraces; drystone garden walls with a gate on the downhill edge of house plots
GARDEN = ("cottage", "house", "town", "ell", "hut")
WALLS = 0
for b in town:
    WALLS += S.retaining(G, L, b["pad"], b["z"])
    if b["kind"] not in GARDEN or KIND == "great":
        continue
    pad = b["pad"]
    Pf = S.frame(pad["c"], pad["yaw"])
    hw, hd = pad["hw"] + 0.25, pad["hd"] + 0.25
    a3, b3 = Pf(-hw, -hd, 0), Pf(hw, -hd, 0)
    ax = (b3 - a3).normalized()
    u, ln = 0.0, (b3 - a3).length
    gap = rng.uniform(0.35, 0.65)
    while u < ln:
        sl = min(rng.uniform(0.18, 0.3), ln - u)
        c = a3 + ax * (u + sl / 2)
        cv = V(c.x, c.y)
        if not (gap * ln - 0.28 < u < gap * ln + 0.28) and sl > 0.05 and not on_path(cv, 0.55) and clear_of_fort(cv, 0.3):
            z = b["z"]
            box(cv, V(ax.x, ax.y), sl / 2 - 0.01, 0.07, z - 0.15, z + 0.22 + rng.uniform(-0.03, 0.03), "WallStone")
        u += sl

# 5. shore rocks (reefs: layered ledges and many more), boulders inland
ROCKS = 0
quay_pts = [p for pts, hw, z in L.quays + L.moles for p, _ in polyline_samples(pts, 0.5)]
beach = [(c, rr) for c, rr in L.beaches]
dens = {"home": 0.5, "great": 0.4, "cove": 0.55, "reef": 0.85}[KIND]
for i in range(1400):
    a = i * 2.39996
    rr = 3 + (i % 140) * 0.17
    p = V(math.cos(a) * rr, math.sin(a) * rr)
    h = L.height(p.x, p.y)
    if not (-0.4 < h < 0.3):
        continue
    if any((p - q).length < 2.0 for q in quay_pts) or any((p - c).length < r0 + 0.8 for c, r0 in beach):
        continue
    if not clear_of_fort(p, 0.6) or on_path(p, 0.9):
        continue
    if rng.random() < dens:
        big = KIND == "reef" and rng.random() < 0.3
        r_ = rng.uniform(0.35, 0.7) if big else rng.uniform(0.18, 0.42)
        blob(p, r_, h - 0.05, "WetRock", squash=rng.uniform(0.45, 0.8))
        if big and rng.random() < 0.6:                                  # a ledge stacked on it: layered rock
            blob(p + V(rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2)), r_ * 0.65, h + r_ * 0.35, "Rock", squash=0.45)
        ROCKS += 1
NB, tries = 0, 0
nb_want = plan.get("boulders", 0)
while NB < nb_want and tries < nb_want * 200:
    tries += 1
    a = rng.uniform(0, 2 * math.pi)
    r_ = rng.uniform(0.3, 1.0) * L.Rg
    p = V(r_ * math.cos(a), r_ * math.sin(a))
    h = L.height(p.x, p.y)
    if not -0.45 < h < 0.35 or L.stone_zone(p) or L.beach_k(p) > 0.2 or on_pad(p, 1.5) or not clear_of_fort(p):
        continue
    S.boulder(G, p, rng.uniform(0.35, 0.95), h - 0.1, rng)
    NB += 1


# 6. landmarks and harbor works
def windmill_close(c, z, face):
    """Tapered rubble tower, door and two windows to the face side, a boat-shaped cap, four lattice sails."""
    d = face.normalized()
    zl = min(L.height(c.x + 1.5 * math.cos(t), c.y + 1.5 * math.sin(t)) for t in [k * 0.785 for k in range(8)])
    G.cyl(c, 1.05, 0.8, z - 0.5, z + 3.9, 12, "WallStone")
    zl = max(zl, z - 0.7)                                                   # never a wall down the hill
    G.cyl(c, 1.24, 1.1, zl - 0.25, z + 0.3, 12, "Masonry", "Masonry")      # Q28: battered plinth, sunk to the low side
    G.cyl(c, 1.16, 1.16, z + 0.3, z + 0.4, 12, "Stone", "Stone")            # its coping
    for k in range(7):                                                      # rocks and turf banked against the plinth
        t = k * 0.9 + rng.uniform(-0.25, 0.25)
        q = c + V(math.cos(t), math.sin(t)) * rng.uniform(1.45, 1.75)
        if (q - (c + d * 1.4)).length < 0.6:
            continue                                                        # the door side stays open
        r_ = rng.uniform(0.18, 0.32)
        blob(q, r_, L.height(q.x, q.y) - r_ * 0.3, "Rock", squash=0.55)
    step = c + d * 1.32                                                     # door step and threshold
    box(V(step.x, step.y), V(-d.y, d.x), 0.34, 0.16, zl - 0.4, z + 0.05, "Stone")
    yaw = math.atan2(d.y, d.x)
    door = c + d * 1.0
    box(V(door.x, door.y), V(-d.y, d.x), 0.22, 0.06, z, z + 0.85, "Timber")
    for zz in (z + 1.7, z + 2.9):
        w_ = c + d * (0.98 - (zz - z) * 0.06)
        box(V(w_.x, w_.y), V(-d.y, d.x), 0.14, 0.05, zz, zz + 0.38, "Window")
    G.cyl(c, 0.88, 0.88, z + 3.85, z + 4.05, 12, "Timber", "Timber")
    G.cone(c, 0.95, z + 4.05, z + 5.1, 12, "RoofBrown")
    hub = Vector((c.x + d.x * 1.0, c.y + d.y * 1.0, z + 4.2))
    S.tube(G, tuple(hub - Vector((d.x, d.y, 0)) * 0.9), tuple(hub), 0.07, 6, "Timber")   # the windshaft from the cap
    G.cyl(V(hub.x, hub.y), 0.12, 0.12, hub.z - 0.12, hub.z + 0.12, 8, "Timber")
    s = Vector((-d.y, d.x, 0))
    fwd = Vector((d.x, d.y, 0))
    for k in range(4):
        a = math.radians(22 + 90 * k)
        arm = s * math.cos(a) + UP * math.sin(a)
        side = arm.cross(fwd).normalized()
        p0, p1 = hub + arm * 0.2, hub + arm * 2.9
        S.tube(SG, tuple(p0), tuple(p1), 0.045, 4, "Timber", caps=False)
        e0, e1 = hub + arm * 0.6 + side * 0.48, hub + arm * 2.9 + side * 0.48
        S.tube(SG, tuple(e0), tuple(e1), 0.025, 4, "Timber", caps=False)
        for j in range(6):
            f = 0.6 + (2.9 - 0.6) * j / 5
            q0, q1 = hub + arm * f, hub + arm * f + side * 0.48
            S.tube(SG, tuple(q0), tuple(q1), 0.018, 3, "Timber", caps=False)
        if k % 2 == 0:                                                  # two sails carry canvas, two stand bare
            SG.face([hub + arm * 0.7 + side * 0.04 + fwd * 0.03, hub + arm * 2.85 + side * 0.04 + fwd * 0.03,
                    hub + arm * 2.85 + side * 0.46 + fwd * 0.03, hub + arm * 0.7 + side * 0.46 + fwd * 0.03], "Sail",
                   hub - fwd * 3)
    SG.cyl(V(hub.x, hub.y), 0.16, 0.16, hub.z - 0.16, hub.z + 0.16, 8, "Timber")   # the hub boss turns with the sails
    WINDMILLS.append(dict(hub=[round(hub.x, 3), round(hub.y, 3), round(hub.z, 3)], face=[round(d.x, 3), round(d.y, 3)]))


WINDMILLS = []


def beacon_close(c, z):
    """Stone base with steps, white tower with a band, iron gallery rail, lantern and cap."""
    zl = min(L.height(c.x + 1.5 * math.cos(t), c.y + 1.5 * math.sin(t)) for t in [k * 0.785 for k in range(8)])
    G.cyl(c, 1.32, 1.05, zl - 0.7, z + 0.8, 12, "Masonry", "Masonry")      # Q28: down to the low side of the rock
    for k in range(9):                                                      # the reef's own ledges round its foot
        t = k * 0.7 + rng.uniform(-0.2, 0.2)
        q = c + V(math.cos(t), math.sin(t)) * rng.uniform(1.35, 1.9)
        r_ = rng.uniform(0.22, 0.42)
        sq = rng.uniform(0.35, 0.55)
        blob(q, r_, L.height(q.x, q.y) - r_ * 0.4, "Rock", squash=sq)
        if k % 3 == 0:
            LIFE["perch"].append((q.to_3d() + Vector((0, 0, L.height(q.x, q.y) - r_ * 0.4 + r_ * sq * 0.9)), (q - c).normalized()))
    box(c + V(-0.55, 0), V(0, 1), 0.14, 0.04, z + 0.8, z + 1.45, "Timber")    # door on the landward side
    for k in range(9):                                                      # iron ladder to the gallery
        zz = z + 1.0 + k * 0.3
        q = c + V(0, 0.52 - (zz - z) * 0.035)
        S.tube(G, (q.x - 0.07, q.y, zz), (q.x + 0.07, q.y, zz), 0.01, 3, "Iron", caps=False)
    box(c + V(1.18, 0), V(0, 1), 0.3, 0.18, z - 0.3, z + 0.25, "Stone")
    box(c + V(1.3, 0), V(0, 1), 0.3, 0.12, z - 0.4, z + 0.0, "Stone")
    G.cyl(c, 0.62, 0.42, z + 0.8, z + 3.6, 10, "Plaster")
    G.cyl(c, 0.56, 0.5, z + 2.0, z + 2.5, 10, "RoofDark")
    G.cyl(c, 0.55, 0.55, z + 3.6, z + 3.7, 10, "Iron", "Iron")
    for k in range(10):
        a = 2 * math.pi * k / 10
        q = c + V(math.cos(a) * 0.52, math.sin(a) * 0.52)
        S.tube(G, (q.x, q.y, z + 3.7), (q.x, q.y, z + 3.95), 0.012, 3, "Iron", caps=False)
    G.cyl(c, 0.3, 0.3, z + 3.7, z + 4.15, 8, "Glass")
    G.cone(c, 0.4, z + 4.15, z + 4.6, 8, "Iron")


def wreck_close(c, yaw, z):
    """The old hull broken on the rocks: keel, ribs as bars (some snapped), a few planks, the mast lying across."""
    P = S.frame(c, yaw)
    S.tube(G, tuple(P(-2.6, 0, z - 0.35)), tuple(P(2.5, 0, z - 0.2)), 0.1, 6, "Hull")
    for i in range(8):
        u = -2.3 + i * 0.66
        hgt = 1.25 - abs(u) * 0.2 - (0.55 if i in (2, 5) else 0.0)
        for side in (-1, 1):
            if (i + side) % 5 == 0:
                continue
            a, b, cc = P(u, 0, z - 0.3), P(u, side * 0.8, z + hgt * 0.4), P(u + 0.05, side * 0.92, z + hgt)
            S.tube(G, tuple(a), tuple(b), 0.045, 4, "Hull", caps=False)
            S.tube(G, tuple(b), tuple(cc), 0.04, 4, "Hull", caps=True)
            if hgt > 0.9 and len(LIFE["perch"]) < 6:
                LIFE["perch"].append((Vector(cc) + Vector((0, 0, 0.04)), V(*(P(1, 0, 0) - P(0, 0, 0))[:2])))
    for side, u0, u1 in ((-1, -1.8, 0.4), (1, -0.6, 1.6)):
        for k in range(2):
            zz = z + 0.1 + k * 0.22
            box(V(*P((u0 + u1) / 2, side * (0.8 + 0.05 * k), 0)[:2]), V(*(P(1, 0, 0) - P(0, 0, 0))[:2]), (u1 - u0) / 2,
                0.03, zz, zz + 0.16, "Hull")
    S.tube(G, tuple(P(-0.4, -0.3, z + 0.05)), tuple(P(1.2, 2.6, z - 0.25)), 0.07, 6, "Timber")
    for k in range(5):                                                      # Q28: loose planks round the hull
        u, v = rng.uniform(-3.2, 3.2), rng.choice((-1, 1)) * rng.uniform(1.2, 2.2)
        q = V(*P(u, v, 0)[:2])
        G.box(q, yaw + rng.uniform(-0.8, 0.8), rng.uniform(0.35, 0.6), 0.06, z - 0.12, z - 0.06, "Hull")
    for u in (-2.9, 2.75):                                                  # stem and stern posts, leaning
        S.tube(G, tuple(P(u, 0, z - 0.4)), tuple(P(u * 1.08, rng.uniform(-0.2, 0.2), z + 1.1)), 0.07, 5, "Hull")
    q = V(*P(0.9, -1.4, 0)[:2])
    G.cyl(q, 0.15, 0.17, z - 0.2, z + 0.08, 8, "Hull", "Timber")             # a barrel half in the sand
    for k in range(6):                                                      # rocks the hull broke on
        q = V(*P(rng.uniform(-2.5, 2.5), rng.choice((-1, 1)) * rng.uniform(0.9, 1.6), 0)[:2])
        blob(q, rng.uniform(0.2, 0.4), z - 0.15, "Rock", squash=0.45)


def barrels_crates(c, yaw, z, n):
    P = S.frame(c, yaw)
    for k in range(n):
        q = V(*P((k - (n - 1) / 2) * 0.42 + rng.uniform(-0.05, 0.05), rng.uniform(-0.12, 0.12), 0)[:2])
        if rng.random() < 0.55:
            G.cyl(q, 0.15, 0.15, z, z + 0.02, 8, "Hull", "Timber")
            G.cyl(q, 0.15, 0.17, z + 0.02, z + 0.2, 8, "Hull")
            G.cyl(q, 0.17, 0.15, z + 0.2, z + 0.4, 8, "Hull", "Timber")
        else:
            s = rng.uniform(0.15, 0.2)
            a = yaw + rng.uniform(-0.3, 0.3)
            G.box(q, a, s, s, z, z + 2 * s, "Timber")
            G.box(q, a, s + 0.015, s + 0.015, z + 2 * s - 0.03, z + 2 * s + 0.01, "Hull")
            if rng.random() < 0.35:
                G.box(q, a + 0.2, s * 0.8, s * 0.8, z + 2 * s + 0.01, z + 3.6 * s, "Timber")


def lobster_pots(c, z):
    for k in range(rng.randint(2, 4)):
        q = c + V(rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3))
        G.cyl(q, 0.13, 0.11, z, z + 0.2, 6, "Timber", "Sail")


LANDMARKS = []
for kind, c, rr, face in plan.get("landmarks", []):
    z = L.height(c.x, c.y)
    if kind == "watchtower":
        S.watchtower(G, c, z)
    elif kind == "windmill":
        windmill_close(c, z, face if face is not None else V(0, -1))
    elif kind == "beacon":
        beacon_close(c, z)
    elif kind == "harbor_light":
        S.harbor_light(G, c, 0.8)
    LANDMARKS.append(kind)
for c, yaw in plan.get("cranes", []):
    S.crane(G, c, yaw, L.height(c.x, c.y))
    LIFE["crane"].append((c.to_3d() + Vector((0, 0, L.height(c.x, c.y))), rot2(V(1, 0), yaw)))
for i, (c, yaw) in enumerate(plan.get("cargo", [])):
    S.cargo(G, c, yaw, L.height(c.x, c.y), random.Random(500 + i))
for i, (c, yaw) in enumerate(plan.get("lighters", [])):
    S.lighter(G, c, yaw, 0.02, random.Random(600 + i))
if plan.get("slip"):
    c, yaw, ln = plan["slip"]
    S.slipway(G, c, yaw, 0.9, length=ln)
for c, yaw in plan.get("timber", []):
    S.timber_stack(G, c, yaw, L.height(c.x, c.y))
for c, yaw in plan.get("boats", []):
    S.boat(G, c, yaw, 0.02, L=1.9, W=0.7)
for c, yaw in plan.get("beach_boats", []):
    S.boat(G, c, yaw, L.height(c.x, c.y) + 0.1, L=1.9, W=0.7)
    LIFE["boat"].append((c.to_3d() + Vector((0, 0, L.height(c.x, c.y))), rot2(V(1, 0), yaw)))
for c, yaw in plan.get("racks", []):
    S.net_rack(G, c, yaw, L.height(c.x, c.y))
    LIFE["rack"].append((c.to_3d() + Vector((0, 0, L.height(c.x, c.y))), rot2(V(1, 0), yaw)))
    lobster_pots(c + rot2(V(1.3, 0.4), yaw), L.height(c.x, c.y))
if plan.get("wreck"):
    c, yaw = plan["wreck"]
    wreck_close(c, yaw, 0.0)

# waterfront goods on the quays (homes, great ports): small clusters on the land half of each quay, clear of buildings
PROPS = 0
if KIND in ("home", "great"):
    for pts, hw, zq in L.quays:
        total = sum((b - a).length for a, b in zip(pts, pts[1:]))
        for f in ((0.12, 0.88) if KIND == "home" else (0.1, 0.35, 0.62, 0.9)):
            s_acc, tgt = 0.0, f * total
            for a, b in zip(pts, pts[1:]):
                ln = (b - a).length
                if s_acc + ln >= tgt:
                    dn = (b - a).normalized()
                    q = a + dn * (tgt - s_acc) + V(-dn.y, dn.x) * (hw * 0.45)
                    if not on_pad(q, 0.25) and clear_of_fort(q) and all((q - cc).length > 1.4 for cc, _ in plan.get("cranes", [])) \
                            and all((q - cc).length > 1.2 for cc, _ in plan.get("cargo", [])):
                        barrels_crates(q, math.atan2(dn.y, dn.x), zq + 0.03, rng.randint(2, 4))
                        LIFE["cargo"].append((q.to_3d() + Vector((0, 0, zq + 0.03)) - V(-dn.y, dn.x).to_3d() * 0.45, dn))
                        PROPS += 1
                    break
                s_acc += ln


# 7. shrubs, gorse and heath: by garden backs and plot sides, on hill flanks near the trees; never on paths, pads, the
#    fort site or rock
def shrub(c, z, big=1.0):
    mat = rng.choice(("Shrub", "Shrub", "Gorse")) if KIND != "reef" else "Heath"
    r_ = rng.uniform(0.2, 0.34) * big
    blob(c, r_, z + r_ * 0.35, mat, squash=0.75)
    if rng.random() < 0.5:
        blob(c + V(rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25)), r_ * 0.7, z + r_ * 0.25, mat, squash=0.7)


def ground_ok(p, slope=0.75):
    h = L.height(p.x, p.y)
    if h < 0.5 or L.stone_zone(p) or L.beach_k(p) > 0.2 or on_pad(p, 0.1) or on_path(p) or not clear_of_fort(p, 0.8):
        return False
    if not clear_of_landmarks(p, 0.6) or any((p - q).length < 0.45 for q, _, _ in trees_list):
        return False
    return L.grad(p.x, p.y, 0.4).length < slope


SHRUBS = 0
want = {"home": 38, "great": 26, "cove": 30, "reef": 9}[KIND]
for b in town:                                                       # garden backs and sides
    if SHRUBS >= want * 0.6 or b["kind"] not in GARDEN:
        continue
    Pb = S.frame(b["pad"]["c"], b["pad"]["yaw"])
    hw, hd = b["pad"]["hw"], b["pad"]["hd"]
    for u, v in ((-hw - 0.45, hd * 0.2), (hw + 0.45, -hd * 0.1), (rng.uniform(-hw, hw), hd + 0.45)):
        q = Pb(u, v, 0)
        q = V(q.x, q.y)
        if rng.random() < 0.6 and ground_ok(q):
            shrub(q, gz(q.x, q.y))
            SHRUBS += 1
tries = 0
while SHRUBS < want and tries < 3000:                                 # natural scrub, in clumps by the trees and rocks
    tries += 1
    if trees_list and rng.random() < 0.6:
        base = rng.choice(trees_list)[0]
        q = base + V(rng.uniform(-1.4, 1.4), rng.uniform(-1.4, 1.4))
    else:
        a = rng.uniform(0, 6.283)
        q = V(math.cos(a), math.sin(a)) * rng.uniform(0.2, 0.85) * L.Rg
    if ground_ok(q, 0.9 if KIND == "reef" else 0.75):
        shrub(q, gz(q.x, q.y), 0.8 if KIND == "reef" else 1.0)
        SHRUBS += 1

# 8. the open hill (Q27): the far side of every island was a bare green dome up close. Drystone field walls along the
#    contour (homes, ports, coves: old pasture), small rock outcrops where the turf is steeper, and more scrub there.
#    Its own random stream, so nothing placed above moves.
import random as _random
r8 = _random.Random(sum(ord(ch) * (i + 1) for i, ch in enumerate(IID)) + 8)
FIELD_WALLS, OUTCROPS = 0, 0
n_walls = {"home": 3, "great": 2, "cove": 2, "reef": 0}[KIND]
if town:
    _tc = V(sum(b["pad"]["c"][0] for b in town) / len(town), sum(b["pad"]["c"][1] for b in town) / len(town))
    REAR = math.atan2(-_tc.y, -_tc.x) if _tc.length > 0.3 else r8.uniform(0, 6.283)
else:
    REAR = r8.uniform(0, 6.283)


def rear_angle(spread=1.3):
    return REAR + r8.uniform(-spread, spread)


_busy = [q for q, _, _ in trees_list] + [V(b["pad"]["c"][0], b["pad"]["c"][1]) for b in town]


def openness(p):
    return min([(p - q).length for q in _busy] or [99.0])


def open_spot(rmin, rmax, n=60, placed=()):
    """The most open of n random points on open turf: far from trees, houses and what this step already put down."""
    best, bs = None, -1.0
    for _ in range(n):
        a_ = r8.uniform(0, 6.283)
        q = V(math.cos(a_), math.sin(a_)) * r8.uniform(rmin, rmax) * L.Rg
        if not open_ground(q, 0.65):
            continue
        s = min(openness(q), min([(q - z).length for z in placed] or [99.0]) * 0.8)
        if s > bs:
            best, bs = q, s
    return best


def open_ground(p, slope=0.6):
    h = L.height(p.x, p.y)
    if h < 0.7 or L.stone_zone(p) or L.beach_k(p) > 0.1 or on_pad(p, 0.6) or on_path(p, 0.7) or not clear_of_fort(p, 0.35):
        return False
    if not clear_of_landmarks(p, 0.9) or any((p - q).length < 0.6 for q, _, _ in trees_list):
        return False
    return L.grad(p.x, p.y, 0.4).length < slope


tries = 0
WALL_STARTS = []
while FIELD_WALLS < n_walls and tries < 60:
    tries += 1
    p = open_spot(0.2, 0.8, 60, WALL_STARTS)
    if p is None:
        continue
    WALL_STARTS.append(p)
    gr = L.grad(p.x, p.y, 0.4)
    if gr.length < 0.05:
        continue
    along = V(-gr.y, gr.x).normalized() * (1 if r8.random() < 0.5 else -1)
    back_ = p - along * r8.uniform(1.5, 3.0)
    p = back_ if open_ground(back_, 0.7) else p
    segs, run, cur = [], 0.0, V(p.x, p.y)
    while run < r8.uniform(4.5, 8.0):
        if not open_ground(cur, 0.7):
            break
        segs.append(V(cur.x, cur.y))
        g2 = L.grad(cur.x, cur.y, 0.4)                                  # keep to the contour, with a little wander
        if g2.length > 0.05:
            along = (along * 0.7 + V(-g2.y, g2.x).normalized() * (1 if along.dot(V(-g2.y, g2.x)) > 0 else -1) * 0.3).normalized()
        along = rot2(along, r8.uniform(-0.12, 0.12))
        cur = cur + along * 0.26
        run += 0.26
    if len(segs) < 10:
        continue
    gap_at = r8.randint(3, len(segs) - 3)                              # a field gate
    for k in range(len(segs) - 1):
        if abs(k - gap_at) <= 1:
            continue
        c0, c1 = segs[k], segs[k + 1]
        mid = (c0 + c1) * 0.5
        d = (c1 - c0)
        z = gz(mid.x, mid.y)
        box(mid, d.normalized(), d.length / 2 + 0.015, 0.06, z - 0.12, z + 0.16 + r8.uniform(-0.025, 0.025), "WallStone")
    FIELD_WALLS += 1

tries = 0
OUT_AT = []
want_out = {"home": 5, "great": 4, "cove": 5, "reef": 6}[KIND]
while OUTCROPS < want_out and tries < 2000:
    tries += 1
    p = open_spot(0.25, 0.9, 25, OUT_AT + WALL_STARTS) if tries < 40 else V(r8.uniform(-1, 1), r8.uniform(-1, 1)) * L.Rg * 0.9
    if p is None:
        continue
    h = L.height(p.x, p.y)
    sl = L.grad(p.x, p.y, 0.4).length
    if h < 0.8 or not (0.3 < sl < 1.0) or L.stone_zone(p) or on_pad(p, 0.8) or on_path(p, 0.9) or not clear_of_fort(p, 0.45):
        continue
    if not clear_of_landmarks(p, 1.0) or any((p - q).length < 0.8 for q, _, _ in trees_list):
        continue
    for k in range(r8.randint(2, 4)):                                   # a few stones, half sunk, the biggest uphill
        q = p + V(r8.uniform(-0.45, 0.45), r8.uniform(-0.45, 0.45))
        r_ = r8.uniform(0.16, 0.34) * (1.25 if k == 0 else 1.0)
        blob(q, r_, gz(q.x, q.y) - r_ * 0.35, "Rock", squash=r8.uniform(0.45, 0.7))
    for k in range(2):                                                  # scrub at its foot
        q = p + V(r8.uniform(-0.8, 0.8), r8.uniform(-0.8, 0.8))
        if ground_ok(q, 0.9):
            shrub(q, gz(q.x, q.y), 0.85)
            SHRUBS += 1
    OUTCROPS += 1
    OUT_AT.append(p)

# 9. Q28 the rear hill: the review found the homes' far hills still bare. Bush clumps, flat rock ledges where the turf
#    thins, tussocks for grass variation and a worn footpath from the town toward the back of the island. All on open
#    turf: never on pads, lanes, quays, the fort site or the trees. Its own random stream (nothing above moves).
r9 = _random.Random(sum(ord(ch) * (i + 3) for i, ch in enumerate(IID)) + 9)
CLUMPS, LEDGES, TUSSOCKS, FOOTPATHS = 0, 0, 0, 0
want9 = {"home": (20, 9, 160, 1), "great": (9, 5, 60, 0), "cove": (7, 4, 50, 0), "reef": (0, 4, 20, 0)}[KIND]


PLACED9 = []


def rear_spot(spread=1.5, rmin=0.2, rmax=0.95, n=36):
    """The barest of n random points on open turf anywhere on the island (far from trees, houses and what this step
    already placed): the bare domes the review saw, whichever side they are on. spread is unused (kept for the calls)."""
    best, bs = None, 0.9
    for _ in range(n):
        t = r9.uniform(0, 6.283)
        q = V(math.cos(t), math.sin(t)) * r9.uniform(rmin, rmax) * L.Rg
        if not open_ground(q, 0.8):
            continue
        s = min(openness(q), min([(q - z).length for z in PLACED9] or [99.0]) * 1.2)
        if s > bs:
            best, bs = q, s
    if best is not None:
        PLACED9.append(best)
    return best


tries = 0
while CLUMPS < want9[0] and tries < 400:                               # bush clumps of 3-5, low and dense
    tries += 1
    q0 = rear_spot()
    if q0 is None:
        continue
    for k in range(r9.randint(3, 5)):
        q = q0 + V(r9.uniform(-0.45, 0.45), r9.uniform(-0.45, 0.45))
        if ground_ok(q, 0.85):
            mat = r9.choice(("Shrub", "Gorse", "Shrub"))
            r_ = r9.uniform(0.15, 0.27)
            blob(q, r_, gz(q.x, q.y) + r_ * 0.2, mat, squash=0.6)
    CLUMPS += 1
tries = 0
while LEDGES < want9[1] and tries < 600:                               # rock ledges, tilted with the slope
    tries += 1
    q = rear_spot(1.6, 0.35, 0.95)
    if q is None:
        continue
    sl = L.grad(q.x, q.y, 0.4).length
    if not (0.25 < sl < 1.1):
        continue
    for k in range(r9.randint(2, 3)):
        p = q + V(r9.uniform(-0.3, 0.3), r9.uniform(-0.3, 0.3))
        r_ = r9.uniform(0.25, 0.45)
        blob(p, r_, gz(p.x, p.y) - r_ * 0.15, "Rock", squash=r9.uniform(0.22, 0.32))
    LEDGES += 1
tries = 0
def flush_ok(q):
    """Open turf where only flush things may go: the fort site counts (nothing there stands above the grass)."""
    h = L.height(q.x, q.y)
    if h < 0.7 or L.stone_zone(q) or L.beach_k(q) > 0.1 or on_pad(q, 0.3) or on_path(q, 0.5):
        return False
    if not clear_of_landmarks(q, 0.6) or any((q - t).length < 0.5 for t, _, _ in trees_list):
        return False
    return L.grad(q.x, q.y, 0.4).length < 0.9


def site_or_open():
    if fort_c is not None and r9.random() < 0.55:                      # half on the open fort hill
        t = r9.uniform(0, 6.283)
        return fort_c + V(math.cos(t), math.sin(t)) * (fort_r + 1.5) * math.sqrt(r9.random())
    t = r9.uniform(0, 6.283)
    return V(math.cos(t), math.sin(t)) * r9.uniform(0.2, 0.95) * L.Rg


while TUSSOCKS < want9[2] and tries < 1500:                            # tussocks: darker, rougher turf, in loose drifts
    tries += 1
    q0 = site_or_open()
    if not flush_ok(q0) or openness(q0) < 1.0:
        continue
    mat = r9.choice(("Shrub", "Shrub", "Gorse")) if KIND != "reef" else "Heath"
    for k in range(r9.randint(4, 7)):
        q = q0 + V(r9.uniform(-0.32, 0.32), r9.uniform(-0.32, 0.32))
        if flush_ok(q):
            r_ = r9.uniform(0.08, 0.15)
            blob(q, r_, gz(q.x, q.y) - r_ * 0.1, mat, squash=0.6)
            TUSSOCKS += 1
PATCHES = 0
tries = 0
while False:                                                           # (flat patches read as paper cut-outs: removed)                       # flat patches of heath and worn turf
    tries += 1
    q = site_or_open()
    if not flush_ok(q) or openness(q) < 1.2:
        continue
    r_ = r9.uniform(0.4, 0.8)
    blob(q, r_, gz(q.x, q.y) - r_ * 0.12, r9.choice(("Heath", "Shrub")), squash=0.12)
    PATCHES += 1
if want9[3] and town and fort_c is not None:                          # a worn footpath from the town up to the fort gate
    gd = KIT.fort_gate(plan)
    gd = gd.normalized() if gd.length > 0.01 else V(0, -1)
    goal = fort_c + gd * (fort_r - 0.6)
    b = min(town, key=lambda b: (V(b["pad"]["c"][0], b["pad"]["c"][1]) - goal).length)
    bc = V(b["pad"]["c"][0], b["pad"]["c"][1])
    start = bc + (goal - bc).normalized() * (max(b["pad"]["hw"], b["pad"]["hd"]) + 0.6)
    if True:
        cur, pts = start, []
        dirn = (goal - start).normalized()
        for k in range(70):
            pts.append(V(cur.x, cur.y))
            if (goal - cur).length < 0.4:
                break
            want_d = (goal - cur).normalized()
            dirn = (dirn * 0.55 + want_d * 0.45).normalized()
            dirn = rot2(dirn, r9.uniform(-0.25, 0.25))
            g2 = L.grad(cur.x, cur.y, 0.4)
            if g2.length > 0.45:                                       # steep: zig along the contour a little
                along = V(-g2.y, g2.x).normalized()
                dirn = (dirn * 0.6 + along * (0.4 if along.dot(dirn) > 0 else -0.4)).normalized()
            nxt = cur + dirn * 0.3
            if k > 4 and (on_pad(nxt, 0.15) or L.height(nxt.x, nxt.y) < 0.5):
                break
            cur = nxt
        for p0, p1 in zip(pts, pts[1:]):
            dn = (p1 - p0).normalized()
            nn = V(-dn.y, dn.x) * 0.13
            za, zb = gz(p0.x, p0.y) + 0.02, gz(p1.x, p1.y) + 0.02
            G.face([Vector((p0.x - nn.x, p0.y - nn.y, za)), Vector((p1.x - nn.x, p1.y - nn.y, zb)),
                    Vector((p1.x + nn.x, p1.y + nn.y, zb)), Vector((p0.x + nn.x, p0.y + nn.y, za))], "Dirt",
                   Vector(((p0.x + p1.x) / 2, (p0.y + p1.y) / 2, za - 1)))
        FOOTPATHS = len(pts)
print("REARHILL", IID, "patches", PATCHES, "clumps", CLUMPS, "ledges", LEDGES, "tussocks", TUSSOCKS, "footpath", FOOTPATHS)

dress = G.to_object(IID + "_Closeup_Dress", C_GROUND)
parent(dress)
if WINDMILLS:
    sails = SG.to_object(IID + "_Closeup_Sails", C_GROUND)
    parent(sails)
else:
    SG.bm.free()

# ---------------------------------------------------------------- pines (approved pines2, "lod1"), sunk to the low side
M = P2.Mesh()
for i, (p, ht, kind) in enumerate(trees_list):
    z = min(gz(p.x + 0.22 * math.cos(a), p.y + 0.22 * math.sin(a)) for a in (0.0, 1.571, 3.142, 4.712)) - 0.06
    M.extend(P2.pine(kind, ht, 1000 + i * 7, "lod1", wind=wind, at=(p.x, p.y, z), heading=i * 0.37))
trunk = bpy.data.materials.get("Trunk") or bpy.data.materials.new("Trunk")
pines = M.build(IID + "_Closeup_Pines", [trunk, VEG.needle_cards(), VEG.needle_core()], C_PINES) if trees_list else None
if pines:
    parent(pines)

# ---------------------------------------------------------------- the approved buildings on the plots
cache = {}


def mesh_box(me_):
    xs = [v.co.x for v in me_.vertices]; ys = [v.co.y for v in me_.vertices]; zs = [v.co.z for v in me_.vertices]
    return Vector((min(xs), min(ys), min(zs))), Vector((max(xs), max(ys), max(zs)))


def to_roblox(p):
    return [round(p.x, 4), round(p.z, 4), round(-p.y, 4)]


def source(name):
    if name in cache:
        return cache[name]
    path = os.path.join(HARBOR, BUILD[name])
    before = set(bpy.data.images)
    with bpy.data.libraries.load(path) as (src, dst):
        dst.objects = [n for n in src.objects if n.endswith("_LOD1")]
    ob = dst.objects[0]
    for im in set(bpy.data.images) - before:
        if im.filepath.startswith("//"):
            im.filepath = os.path.normpath(os.path.join(os.path.dirname(path), im.filepath[2:].replace("\\", "/")))
            im.reload()
    cache[name] = (ob, mesh_box(ob.data))
    return cache[name]


def tints(dst, src, variant):
    pal = PALETTES[variant % len(PALETTES)]
    for k in src.keys():
        if not k.startswith("tw_"):
            continue
        val = src[k]
        st = k[len("tw_tint_"):] if k.startswith("tw_tint_") else None
        if st in pal:
            op, cval = pal[st]
            base = [float(x) for x in val]
            new = [cval[i] for i in range(3)] if op == "set" else [base[i] * cval[i] for i in range(3)]
            dst[k] = new + base[3:]
        else:
            dst[k] = val


def fit(name, w, d, turn):
    lo, hi = source(name)[1]
    W, D = hi.x - lo.x, hi.y - lo.y
    if turn:
        W, D = D, W
    return min((w + 0.45) / (W * M2S), (d + 0.45) / (D * M2S))


# plots: rows split into joined houses; the rest one building each
slots = []                                                          # (plot index, centre, yaw, w, d, z, kind, sub)
for i, b in enumerate(town):
    if b["kind"] == "row":
        n = 3 if b["w"] < 7.6 else 4
        Pb = S.frame(b["c"], b["yaw"])
        ws = [rng.uniform(0.85, 1.15) for _ in range(n)]
        k = b["w"] / sum(ws)
        ws = [x * k for x in ws]
        u = -b["w"] / 2
        for j, wj in enumerate(ws):
            q = Pb(u + wj / 2, 0, 0)
            slots.append((i, V(q.x, q.y), b["yaw"], wj - 0.45 + 0.05, b["d"], b["z"], "row", j))
            u += wj
    else:
        slots.append((i, b["c"], b["yaw"], b["w"], b["d"], b["z"], b["kind"], 0))
anchor_pt = plan.get("anchor") or V(0, 0)
order = sorted(range(len(slots)), key=lambda k: (slots[k][1] - anchor_pt).length)
used, assign = {}, {}
for rank, k in enumerate(order):
    i, c, yaw, w, d, z, kind, sub = slots[k]
    if kind == "row":
        cands = [ROW_MODELS[(sub + i) % len(ROW_MODELS)]]
    else:
        cands = FITS[KIND].get(kind, FITS[KIND]["cottage"])
    turn = kind == "warehouse"
    least = min(used.get(n, 0) for n in cands)
    pool = [n for n in cands if used.get(n, 0) == least]
    best = max(pool, key=lambda n: fit(n, w, d, turn) + (0.03 if rank < 3 and n in TRADES else 0.0))
    assign[k] = (best, turn, used.get(best, 0))
    used[best] = used.get(best, 0) + 1


def ground_z(c, yaw, hw, hd):
    zs = []
    for u in (-0.7, 0.0, 0.7):
        for v in (-0.7, 0.0, 0.7):
            q = S.frame(c, yaw)(u * hw, v * hd, 0)
            hit = GROUND.ray_cast(Vector((q.x, q.y, 60.0)), Vector((0, 0, -1)))
            if hit[0] is not None:
                zs.append(hit[0].z)
    zs.sort()
    return zs[len(zs) // 2] if zs else None


placed, facts_b = [], []
for k, (i, c, yaw, w, d, z, kind, sub) in enumerate(slots):
    name, turn, variant = assign[k]
    src, (lo, hi) = source(name)
    s = max(S_MIN, min(S_MAX, fit(name, w, d, turn)))
    if kind == "hut":
        s = max(0.065, min(S_MAX, fit(name, w, d, turn)))
    ob = bpy.data.objects.new("%s_%s_%d" % (IID, name, k), src.data)
    tints(ob, src, variant)
    bw, bd = (hi.x - lo.x) * s * M2S / 2, (hi.y - lo.y) * s * M2S / 2
    if turn:
        bw, bd = bd, bw
    gzz = ground_z(c, yaw, bw, bd)
    if gzz is not None and abs(gzz - z) > 0.02:
        z = gzz
    off = Matrix.Translation(Vector((-(lo.x + hi.x) / 2, -(lo.y + hi.y) / 2, -lo.z)))
    ob.matrix_basis = (Matrix.Translation(Vector((c.x, c.y, z))) @ Matrix.Rotation(yaw + (math.pi / 2 if turn else 0.0), 4, "Z")
                       @ Matrix.Scale(s * M2S, 4) @ off)
    C_BUILD.objects.link(ob)
    parent(ob)
    placed.append(ob)
    facts_b.append(dict(plot=i, sub=sub, kind=kind, building=name, variant=variant, scale=round(s * M2S, 5),
                        centre_local=[round(c.x, 3), round(c.y, 3)], z=round(z, 3), yaw_local=round(yaw, 5), turned=turn))
for kind, c, rr, face in plan.get("landmarks", []):
    if kind == "lighthouse":
        z = L.height(c.x, c.y)
        s = 0.12
        src, _ = source("Lighthouse")
        ob = bpy.data.objects.new(IID + "_Lighthouse", src.data)
        tints(ob, src, 0)
        yaw = math.atan2(face.y, face.x) - math.pi / 2 if face is not None else 0.0
        ob.matrix_basis = Matrix.Translation(Vector((c.x, c.y, z))) @ Matrix.Rotation(yaw, 4, "Z") @ Matrix.Scale(s * M2S, 4)
        C_BUILD.objects.link(ob)
        parent(ob)
        placed.append(ob)
        facts_b.append(dict(plot="lighthouse", sub=0, kind="lighthouse", building="Lighthouse", variant=0,
                            scale=round(s * M2S, 5), centre_local=[round(c.x, 3), round(c.y, 3)], z=round(z, 3),
                            yaw_local=round(yaw, 5), turned=False))

# ---------------------------------------------------------------- checks
bpy.context.view_layer.update()
for ob, f in zip(placed, facts_b):
    lo, hi = mesh_box(ob.data)
    mw = ob.matrix_world
    centre = mw @ ((lo + hi) / 2)
    xw = (mw.to_3x3() @ Vector((1, 0, 0))).normalized()
    f["roblox_centre"] = to_roblox(centre)
    f["roblox_yaw"] = round(math.atan2(xw.y, xw.x) + math.pi, 6)
    f["roblox_scale"] = round(mw.to_scale().x / M2S, 6)
    f["blender_box_m"] = [round(x, 3) for x in (hi - lo)]
def life_facts():
    mw = anchor.matrix_world
    out = {}
    for k, items in LIFE.items():
        rows = []
        for it in items:
            pw = mw @ Vector(it[0])
            fd = it[-1]
            fw = (mw.to_3x3() @ Vector((fd.x, fd.y, 0))).normalized()
            row = dict(p=to_roblox(pw), dir=[round(fw.x, 3), round(-fw.y, 3)])     # dir: Roblox x, z
            if k == "pier":
                row["root"] = to_roblox(mw @ Vector(it[1]))
            rows.append(row)
        out[k] = rows
    return out


problems = []


def obb(ob, shrink=0.9):
    lo, hi = mesh_box(ob.data)
    c = (lo + hi) / 2
    hx, hy = (hi.x - lo.x) / 2 * shrink, (hi.y - lo.y) / 2 * shrink
    mw = ob.matrix_basis
    return [(mw @ Vector((c.x + u, c.y + v, 0))).to_2d() for u, v in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]


for i, a in enumerate(placed):
    for b2 in placed[i + 1:]:
        if KIT.overlaps(obb(a, 0.86), obb(b2, 0.86)):
            problems.append("overlap %s %s" % (a.name, b2.name))
    if fort_c is not None:
        ctr = sum((Vector((q.x, q.y)) for q in obb(a)), Vector((0, 0))) / 4
        if (ctr - fort_c).length < fort_r:
            problems.append("building in the fort site: %s" % a.name)
for ob, f in zip(placed, facts_b):
    if f["kind"] == "lighthouse":
        continue
    c = V(*f["centre_local"])
    bw, bd = f["blender_box_m"][0] * f["scale"] * 0.85, f["blender_box_m"][1] * f["scale"] * 0.85
    if f["turned"]:
        bw, bd = bd, bw
    gaps = [f["z"] - gz(q.x, q.y) for q in S.rect(c, f["yaw_local"], bw / 2, bd / 2)]
    if max(gaps) > 0.6:
        problems.append("%s stands %.2f above the ground at a corner" % (ob.name, max(gaps)))
print("CHECKS", IID, problems or "ok")

# ---------------------------------------------------------------- materials, sea, facts
print("MATERIALS", BM4.apply_all())
sett = ML.cobbles("Setts_mini", "Object", 2.6, style="v2")
for ob in (t, dress):
    for k, m in enumerate(ob.data.materials):
        if m is not None and m.name.split("_v4")[0] in ("Path", "Stone"):
            ob.data.materials[k] = sett


def land_material(name):
    """Grass and rock in one: grass in three greens, dry patches, dark tufts, fine grain; rock grey-brown with streaks and
    lichen; the blend follows the smoothed rockiness (attribute rk) broken up by noise."""
    g = ML.N(name)
    p = g.coords("Object")
    g0, g1 = ("#5b6340", "#6d6b50") if KIND == "reef" else ("#56672f", "#73803f")   # reefs: salt-burnt turf and thrift
    grass = g.cmix(ML.srgb(g0), ML.srgb(g1), g.ss(0.35, 0.65, g.noise(p, 0.18, 3.0, 0.55)))
    grass = g.cmix(grass, ML.srgb("#4a5a2b" if KIND != "reef" else "#545a3c"), g.mul(g.ss(0.42, 0.62, g.noise(p, 0.24, 2.0, 0.5)), 0.6))   # Q27: broad pasture tones
    grass = g.cmix(grass, ML.srgb("#7a7a42"), g.mul(g.ss(0.6, 0.78, g.noise(g.coords("Object", (1.0, 1.0, 0.0)), 0.34, 2.0, 0.5)), 0.45))  # sun-dried fields
    grass = g.cmix(grass, ML.srgb("#8b8450"), g.mul(g.ss(0.56, 0.74, g.noise(p, 0.42, 3.0, 0.6)), 0.6))
    grass = g.cmix(grass, ML.srgb("#465428"), g.mul(g.ss(0.55, 0.7, g.noise(p, 1.15, 2.0, 0.6)), 0.45))
    grass = g.cmul(grass, g.add(0.86, g.mul(g.noise(p, 3.2, 2.0, 0.6), 0.24)))
    rock = g.cmul(ML.srgb("#655e53"), g.add(0.66, g.mul(g.noise(p, 0.35, 4.0, 0.55), 0.5)))
    strata = g.noise(g.coords("Object", (0.25, 0.25, 3.5)), 0.9, 2.0, 0.5)              # flat beds, as layered rock
    rock = g.cmul(rock, g.add(0.78, g.mul(g.ss(0.35, 0.65, strata), 0.32)))
    streak = g.noise(g.coords("Object", (1.0, 1.0, 0.12)), 1.6, 3.0, 0.5)
    rock = g.cmix(rock, ML.srgb("#3f3b36"), g.mul(g.ss(0.5, 0.72, streak), 0.7))
    rock = g.cmix(rock, ML.srgb("#7d7b5a"), g.mul(g.ss(0.7, 0.9, g.up()), 0.45))
    att = g.node("ShaderNodeAttribute", attribute_name="rk")
    rk = att.outputs["Fac"]
    edge = g.add(rk, g.mul(g.sub(g.noise(p, 1.4, 3.0, 0.6), 0.5), 0.4))
    tmix = g.ss(0.45, 0.72, edge)
    dry = g.cmix(grass, ML.srgb("#958a5c"), g.mul(g.ss(0.2, 0.45, edge), 0.5))   # dry fringe where turf thins
    col = g.cmix(dry, rock, tmix)
    col = g.cmul(col, g.add(0.7, g.mul(g.ao(0.9, 6), 0.3)))
    g.set(color=col, rough=0.93)
    return g.mat


land = land_material("Land_close")
for k, m in enumerate(t.data.materials):
    if k == LAND_SLOT:
        t.data.materials[k] = land


def flat_noise(name, a, b, fleck=None):
    g = ML.N(name)
    p = g.coords("Object")
    col = g.cmix(ML.srgb(a), ML.srgb(b), g.ss(0.35, 0.7, g.noise(p, 2.2, 3.0, 0.6)))
    if fleck:
        col = g.cmix(col, ML.srgb(fleck), g.mul(g.ss(0.66, 0.74, g.noise(p, 7.0, 2.0, 0.5)), 0.85))
    col = g.cmul(col, g.add(0.6, g.mul(g.ss(-0.2, 1.0, g.up()), 0.4)))
    g.set(color=col, rough=0.95)
    return g.mat


shrubs = {"Shrub": flat_noise("Shrub_close", "#3d4a26", "#56603a"),
          "Gorse": flat_noise("Gorse_close", "#47502b", "#5d6233", fleck="#c9a63a"),
          "Heath": flat_noise("Heath_close", "#5a4a44", "#6e6648", fleck="#8a6a80"),
          "Dirt": flat_noise("Dirt_close", "#6a5a42", "#7d6c4e", fleck="#5b6b34")}   # Q28: the worn footpath
for k, m in enumerate(dress.data.materials):
    if m is not None and m.name in shrubs:
        dress.data.materials[k] = shrubs[m.name]
sea = bpy.data.meshes.new("Sea")
sea.from_pydata([(POS.x - 400, POS.y - 400, 0), (POS.x + 400, POS.y - 400, 0), (POS.x + 400, POS.y + 400, 0),
                 (POS.x - 400, POS.y + 400, 0)], [], [(0, 1, 2, 3)])
sea.materials.append(BM4.sea("Sea_v4"))
seao = bpy.data.objects.new("Sea", sea)
sc.collection.objects.link(seao)

tri = LF.tri_count
counts = dict(terrain=tri(t), terrain_raw=raw_tris, dress=tri(dress), pines=tri(pines) if pines else 0,
              buildings=sum(tri(o) for o in placed), building_objects=len(placed))
counts["total"] = counts["terrain"] + counts["dress"] + counts["pines"] + counts["buildings"]
facts = dict(island=IID, kind=KIND, seed=L.seed, mirrored=MAN["mirrored"], rotation_deg=MAN["rotation_deg"],
             position_blender=list(POS)[:2], position_roblox=[MAN["map_x"], MAN["map_z"]], buildings=facts_b,
             triangles=counts, quay_blocks=QUAY_BLOCKS, lane_steps=STEPS, retaining_walls=WALLS, shore_rocks=ROCKS,
             boulders=NB, shrubs=SHRUBS, quay_props=PROPS, steep_stone_to_rock=STEEP_STONE, rock_to_turf=TURFED, field_walls=FIELD_WALLS, outcrops=OUTCROPS, wall_starts=[(round(q.x, 1), round(q.y, 1)) for q in WALL_STARTS], outcrop_at=[(round(q.x, 1), round(q.y, 1)) for q in OUT_AT], fort_site=[round(fort_c.x, 1), round(fort_c.y, 1), round(fort_r, 2)] if fort_c is not None else None, rg=round(L.Rg, 2), landmarks=LANDMARKS, windmills=WINDMILLS, life=life_facts(), rear_hill=dict(clumps=CLUMPS, ledges=LEDGES, tussocks=TUSSOCKS, footpath=FOOTPATHS), problems=problems, trees=len(trees_list),
             models_used=used)
json.dump(facts, open(os.path.join(OUTD, IID + "-facts.json"), "w"), indent=1)
print("TRIANGLES", IID, counts, "USED", used)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUTD, IID + "_closeup.blend"))

# ---------------------------------------------------------------- preview renders (game camera, from the board centre side)
if RENDER:
    cd = bpy.data.cameras.new("C")
    cd.clip_end = 3000
    cam = bpy.data.objects.new("C", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cd.type, cd.sensor_fit, cd.angle = "PERSP", "VERTICAL", math.radians(50)

    def pitch(d):
        tt = max(0.0, min(1.0, (140 - d) / (140 - 30)))
        return math.radians(52) + (math.radians(32) - math.radians(52)) * tt * tt * (3 - 2 * tt)

    back = POS.normalized() if POS.length > 1 else Vector((0, -1, 0))
    for d in RENDER:
        for tag, bk in (("a", back), ("b", -back)):
            pt = pitch(d)
            focus = POS + Vector((0, 0, 2.0))
            eye = focus + bk * (math.cos(pt) * d) + Vector((0, 0, math.sin(pt) * d))
            cam.location = eye
            cam.rotation_euler = (focus - eye).to_track_quat("-Z", "Y").to_euler()
            ML.cycles(sc, SAMPLES, (1600, 900))
            ML.neutral_day(sc, 215.0, 48.0)
            sc.render.resolution_percentage = PCT
            sc.render.image_settings.file_format = "JPEG"
            sc.render.filepath = os.path.join(OUTR, "blender-%s-%03d%s.jpg" % (IID, d, tag))
            bpy.ops.render.render(write_still=True)
            print("WROTE", sc.render.filepath)

# ---------------------------------------------------------------- Q28: a close look at one point (self-review renders)
#   look=x,y,z,dist,yaw_deg[,pitch_deg] in the island's own (anchor) coordinates; several views separated by ";"
if ARGS.get("look"):
    cd2 = bpy.data.cameras.new("Look")
    cd2.clip_end = 3000
    cam2 = bpy.data.objects.new("Look", cd2)
    sc.collection.objects.link(cam2)
    sc.camera = cam2
    cd2.type, cd2.sensor_fit, cd2.angle = "PERSP", "VERTICAL", math.radians(40)
    for i, spec in enumerate(ARGS["look"].split(";")):
        v = [float(x) for x in spec.split(",")]
        x, y, z, dist, yawd = v[:5]
        pd = v[5] if len(v) > 5 else 28.0
        focus = anchor.matrix_world @ Vector((x, y, z))
        yw, pt = math.radians(yawd), math.radians(pd)
        eye = focus + Vector((math.cos(yw) * math.cos(pt), math.sin(yw) * math.cos(pt), math.sin(pt))) * dist
        cam2.location = eye
        cam2.rotation_euler = (focus - eye).to_track_quat("-Z", "Y").to_euler()
        ML.cycles(sc, SAMPLES, (960, 600))
        ML.neutral_day(sc, 215.0, 48.0)
        sc.render.resolution_percentage = 100
        sc.render.image_settings.file_format = "JPEG"
        sc.render.filepath = os.path.join(OUTR, "look-%s-%d.jpg" % (IID, i))
        bpy.ops.render.render(write_still=True)
        print("WROTE", sc.render.filepath)
