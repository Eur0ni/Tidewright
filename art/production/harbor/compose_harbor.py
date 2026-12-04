"""Two reversible spawn-harbor composition PROPOSALS (Blender only; nothing in the game changes).

  blender -b --factory-startup --python compose_harbor.py -- A|B
  -> composed/<A|B>/harbor_<A|B>.blend, composed/<A|B>/layout-facts.json

A  refined true scale: the overnight 157 x 86 stud plan, reorganised (quay about 55 x 30 m).
B  compact true player scale: about 125 x 70 studs (44 x 24.5 m). The buildings keep their size; the town is
   arranged tighter (two houses move up to the back lane), the plaza is smaller and the walks are shorter.

Both answer the review ("a straight row of houses on a large rectangular platform"):
- a coastline, not a rectangle: a straight working berth for the ship on the left, a small promontory at the front,
  a quay that curves round on the right and gives way to a rocky shore and the lighthouse;
- the house fronts stagger and follow the curve of the quay, each on its own raised step of street (0.45 m);
- the warehouse works the berth: its dock and crane face the ship, its cart doors open on the fish market;
- small connected places instead of one empty square: a tavern court (between the warehouse gable and the tavern,
  with a pump), the fish market corner by the berth, the Chandler's corner by its shop, and the meeting platform
  in the middle (two steps up, lamp posts, a low sea wall with benches);
- ground that rises behind: a back lane with the narrow townhouse and the cottage, the merchant house on its terrace
  above the roofs, the hill with pines;
- the spawn stands 17 or 20 studs in front of the houses (spawn variants), so the default camera clears them.
Gameplay places (spawn, table, Chandler's stall, fish stall, berth) are PROPOSED positions, written to
layout-facts.json with the walking distances; the live markers are not touched.
"""
import sys, os, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "islands"))
import bpy, bmesh
import harborkit as H
from harborkit import K, X, Y, Z, block, prism
import build_kit as BK
import build_buildings as BB
import build_landmarks as BL
import flora as FL
from mathutils import Vector, Matrix, noise

VAR = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "A"
# 4 Dec (Q13): veg=opt builds the optimised ground group (vegetation/pines2.py: hybrid pines near the lane, lod1 higher
# up, spiky gorse, a coarser hill, lighter ledges) into harbor_<VAR>_vegopt.blend; the default is the Q12 benchmark
VEG = next((a.split("=", 1)[1] for a in sys.argv if a.startswith("veg=")), "bench")
SUF = "" if VEG == "bench" else "_veg" + VEG
if VEG != "bench":
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vegetation"))
    import pines2 as P2
    # 4 Dec (Q14, veg=opt2): the approved dressing (geometry as the default, the hybrid only for the planter pines by
    # the spawn, LOD1 for the upper hill seen from the sea) and the pads laid out as flat needle plates (P2.LOOK q14).
    # The hill mesh stays the Q13 one: measured here, the coarse grid has the same steep area as the full one (facts
    # "hill"); the rock faces Q13 lost came from the hill material (dress_layout hill=q14)
    if VEG == "opt2":
        P2.LOOK = "q14"
OUT =os.path.join(H.HERE, "composed", VAR)
os.makedirs(OUT, exist_ok=True)
SHIP = os.path.normpath(os.path.join(H.HERE, "..", "..", "..", "prototypes", "blender-ship", "tidewright_ship.blend"))
WATER = BK.WATER
S = H.STUDS_PER_M

L = {
    "A": dict(
        quay=[(-27, 14), (-27, -12), (-23, -13.2), (-3.6, -13.2), (-2.4, -15.6), (7.6, -15.6), (8.8, -13.2), (16, -12.4),
              (21.5, -9.5), (25, -4.5), (26.5, 1.5)],
        shore=[(26.5, 1.5), (29.5, 5.0), (33, 8.0), (35.5, 13.0), (34, 20.0)],
        warehouse=dict(loc=(-23.0, 10.0, 0.0), rot=-math.pi / 2, W=12.0, D=13.0),
        row=[("tavern-v2", (-8.6, 9.0, 0.0), 0.0), ("harbor-house", (2.3, 10.0, 0.0), 0.0),
             ("chandler-shop-v2", (10.2, 9.3, 0.0), -0.08), ("townhouse-wide", (19.4, 8.7, 0.0), -0.32)],
        back=[("townhouse-narrow", (-7.4, 19.4, 1.2), 0.0), ("fisherman-cottage", (21.0, 18.6, 1.2), -0.3)],
        merchant=(-1.8, 27.0, 2.4), lane_y=18.4,
        light=(38.5, 13.5), pier=(26.5, -1.0),
        spawn_y={17: 4.05, 20: 3.0}, spawn_x=5.5, front_y=10.0,
        table=(2.5, -6.2), fish=(-8.8, -4.6), chandler=(14.6, 3.5), berth_x=-27.0, ship=(-34.2, 0.0)),
    "B": dict(
        quay=[(-21, 12), (-21, -9.5), (-17.5, -10.2), (0.2, -10.2), (1.2, -12.2), (8.6, -12.2), (9.6, -10.2),
              (13, -9.6), (17, -7.0), (19.5, -3.0), (20.5, 2.0)],
        shore=[(20.5, 2.0), (23.5, 5.0), (26.5, 7.5), (28.5, 12.0), (27, 18.0)],
        warehouse=dict(loc=(-17.6, 8.0, 0.0), rot=-math.pi / 2, W=11.0, D=11.0),
        row=[("tavern-v2", (-6.0, 7.5, 0.0), 0.0), ("harbor-house", (4.8, 8.4, 0.0), 0.0),
             ("chandler-shop-v2", (12.6, 7.4, 0.0), -0.25)],
        back=[("townhouse-narrow", (-6.6, 16.6, 1.2), 0.0), ("townhouse-wide", (14.5, 16.2, 1.2), -0.28),
              ("fisherman-cottage", (-15.5, 17.2, 1.2), 0.15)],
        merchant=(1.0, 24.6, 2.4), lane_y=16.2,
        light=(31.0, 10.5), pier=(20.5, -1.0),
        spawn_y={17: 2.45, 20: 1.4}, spawn_x=8.5, front_y=8.4,
        table=(4.6, -5.6), fish=(-5.4, -5.2), chandler=(15.2, 2.2), berth_x=-21.0, ship=(-28.2, 0.0)),
}[VAR]
H.clear_scene()
rng = random.Random(11)
groups = {}


def place(objs, loc=(0, 0, 0), rot=0.0, group="misc"):
    M = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(rot, 4, "Z")
    for o in objs:
        o.data.transform(M)
        o["tw_group"] = group                          # dress_layout.py: which part of the harbor
    groups.setdefault(group, []).extend(objs)
    return objs


def make(fn, loc=(0, 0, 0), rot=0.0, group="props", **kw):
    G = K.Geo()
    fn(G, **kw)
    return place(G.build(fn.__name__), loc, rot, group)


def building(name, loc, rot, **over):
    if name in BL.LANDMARKS:
        fn, kw = BL.LANDMARKS[name]
    else:
        fn, kw = BB.BUILDINGS[name]
    parts, spec = fn("b", **dict(kw, **over))
    place(parts, loc, rot, "buildings")
    for o in parts:                                   # dress_layout.py: which building, and where its foot is
        o["tw_building"] = name
        o["tw_base"] = list(loc)
        o["tw_rot"] = rot                             # 3 Dec evening: dress_layout.py swaps in the baked building
    return spec


def front_step(loc, rot, W, depth=2.6, h=0.45):
    """The raised street in front of one building: a paved step with a kerb, two treads down to the plaza."""
    G = K.Geo()
    block(G["Ground"], (-0.2, -depth, 0.0), (W + 0.2, 0.05, h))
    block(G["Dressed"], (-0.2, -depth - 0.04, h - 0.12), (W + 0.2, -depth + 0.25, h + 0.01))
    block(G["Dressed"], (-0.2, -depth - 0.38, 0.0), (W + 0.2, -depth, h / 2))
    place(G.build("street"), loc, rot, "ground")


# ---------------------------------------------------------------- ground: plaza, quay walls, shore, hill
Q = [Vector((x, y, 0)) for x, y in L["quay"]]
SH = [Vector((x, y, 0)) for x, y in L["shore"]]
outline = [(p.x, p.y) for p in Q + SH[1:]] + [(SH[-1].x, L["lane_y"] + 7.0), (Q[0].x - 3.0, L["lane_y"] + 7.0)]
G = K.Geo()
prism(G["Ground"], outline, X, Y, Z, -0.35, 0.0)
place(G.build("plaza"), group="ground")
for a, b in zip(Q, Q[1:]):                          # quay walls along every sea edge (sea on the right)
    d = b - a
    rot = math.atan2(d.y, d.x)
    mid = (a + b) / 2
    make(BK.quay_wall, (mid.x, mid.y, 0.0), rot, "quay", L=d.length + 0.5, seed=int(abs(mid.x * 7 + mid.y * 3)) % 97)
for k in range(len(Q) - 1):                         # bollards on the coping
    a, b = Q[k], Q[k + 1]
    d = b - a
    n = int(d.length / 7.0)
    nrm = Vector((-d.y, d.x, 0)).normalized()
    for i in range(1, n + 1):
        p = a.lerp(b, i / (n + 1)) + nrm * 0.3
        make(BK.iron_bollard, (p.x, p.y, 0.0), 0.0, "props")
G = K.Geo()                                         # the rocky shore: boulders down into the water
for a, b in zip(SH, SH[1:]):
    d = b - a
    for i in range(int(d.length / 1.6)):
        p = a.lerp(b, (i + rng.uniform(0, 1)) / max(1, int(d.length / 1.6)))
        nrm = Vector((d.y, -d.x, 0)).normalized()
        for _ in range(2):
            q = p + nrm * rng.uniform(-0.5, 2.5)
            s = rng.uniform(0.7, 1.8)
            bmesh.ops.create_icosphere(G["Stone"], subdivisions=1, radius=s, matrix=Matrix.Translation((q.x, q.y, rng.uniform(WATER, 0.2))) @ Matrix.Diagonal((1, rng.uniform(0.7, 1.2), rng.uniform(0.5, 0.8), 1)))
place(G.build("shore"), group="ground")
bpy.ops.mesh.primitive_plane_add(size=700, location=(0, 0, WATER))
sea = bpy.context.active_object
sea.name = "Sea"
sea.data.materials.append(bpy.data.materials.new("SeaMat"))
sea.data.materials[0].diffuse_color = (0.30, 0.42, 0.47, 1)
# the hill behind: rises from the back lane, pines, a path
bm = bmesh.new()
y0 = L["lane_y"]
n = 40


def hill(x, y):
    """The hillside behind the lane: it climbs steeply at first (a bank of rock and scrub), then rolls up to a
    ridge, with gullies and spurs (not a smooth mound)."""
    d = max(0.0, y - y0 - 6.0)
    z = 1.2 + 24.0 * (1 - math.exp(-d / 13.0)) + 6.0 * max(0.0, d - 25) / 35
    z += 2.2 * math.sin(x * 0.17 + 0.8) * math.sin(d * 0.09) + 1.2 * math.sin(x * 0.41) * min(1.0, d / 8)
    return z + hill_detail(x, y, d)


def hill_detail(x, y, d):
    """3 Dec evening (owner brief: natural terrain to match the architecture): the same hill, roughened at the scale
    a walker reads: knolls and hollows of 1-2 m, a ridged rib here and there, smaller lumps; nothing at the lane's edge
    (the retaining wall still meets it at 1.2 m)."""
    f = min(1.0, d / 6.0)
    n1 = noise.noise(Vector((x * 0.07, y * 0.07, 0.5)))
    n2 = noise.noise(Vector((x * 0.21 + 13.0, y * 0.21, 1.5)))
    rib = (1.0 - abs(noise.noise(Vector((x * 0.045, y * 0.11, 3.0))))) ** 3
    return f * (1.3 * n1 + 0.45 * n2 + 1.2 * rib)


for _ in range((n + 1) * (n + 1)):                    # the old per-vertex jitter's draws: everything placed after the
    rng.uniform(-0.25, 0.25)                          # hill (rocks, pines, props) keeps exactly its place
FULL = VEG == "bench"
NX, NY = (96, 60) if FULL else (64, 36)              # finer grid: the hill's relief is now in the shape itself
#                                                       (opt: coarser, the rows packed towards the lane, where it is seen)


def hill_grid(bm, NX, NY, packed):
    grid = []
    for i in range(NX + 1):
        row_ = []
        for j in range(NY + 1):
            x = Q[0].x - 30 + (SH[-1].x - Q[0].x + 60) * i / NX
            y = y0 + 6.0 + 70 * ((j / NY) if not packed else (j / NY) ** 1.35)
            row_.append(bm.verts.new((x, y, hill(x, y))))
        grid.append(row_)
    for i in range(NX):
        for j in range(NY):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))


def slope_stats(me):
    """Share of the hill's area steep enough for the rock in hillside_v2 (normal z under 0.62 starts the rock,
    under 0.42 it is all rock), and the triangles."""
    tot = r62 = r42 = 0.0
    for p in me.polygons:
        tot += p.area
        r62 += p.area if p.normal.z < 0.62 else 0.0
        r42 += p.area if p.normal.z < 0.42 else 0.0
    return {"rock_from_pct": round(100 * r62 / tot, 2), "all_rock_pct": round(100 * r42 / tot, 2),
            "tris": sum(len(p.vertices) - 2 for p in me.polygons)}


hill_grid(bm, NX, NY, packed=not FULL)
land = K.obj_from_bm("Hill", bm, "Ground")
HILL_FACTS = {}
if VEG == "opt2":                                     # the check behind the Q14 rock correction
    HILL_FACTS["q13_coarse_grid"] = slope_stats(land.data)
    tmp = bmesh.new()                                 # the Q12 full grid, measured only (not kept)
    hill_grid(tmp, 96, 60, packed=False)
    tme = bpy.data.meshes.new("HillQ12Check")
    tmp.to_mesh(tme)
    tmp.free()
    HILL_FACTS["q12_full_grid"] = slope_stats(tme)
    bpy.data.meshes.remove(tme)
    print("HILL", json.dumps(HILL_FACTS))
groups.setdefault("ground", []).append(land)
G = K.Geo()                                          # back lane: a raised strip with a retaining wall
block(G["Stone"], (Q[0].x + 4, y0 - 0.6, -0.2), (SH[-1].x - 6, y0 + 6.0, 1.2))
block(G["Dressed"], (Q[0].x + 4, y0 - 0.7, 1.2), (SH[-1].x - 6, y0 - 0.2, 1.32))
for k in range(5):
    block(G["Dressed"], (-14.0 + 0.0, y0 - 0.6 - 2.0 + k * 0.4, 0.0), (-12.6, y0 - 0.6 - 1.6 + k * 0.4, 0.26 * (k + 1)))
place(G.build("lane"), group="ground")
G = K.Geo()
rk = random.Random(5)                                 # the new detail draws from its own stream


def outcrop(bm, at, s, sy, sz, seed, subdiv=2):
    """A weathered outcrop: lumpy, broken into bedding ledges (flat tops, stepped faces), a third of it buried."""
    rr = random.Random(seed)
    off = Vector((rr.uniform(0, 90), rr.uniform(0, 90), rr.uniform(0, 90)))
    res = bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    tilt = Matrix.Rotation(rr.uniform(-0.25, 0.25), 3, "X") @ Matrix.Rotation(rr.uniform(0, 6.28), 3, "Z")
    for v in res["verts"]:
        p = v.co.copy()
        p *= 1.0 + 0.3 * noise.noise(p * 1.3 + off) + 0.1 * noise.noise(p * 4.0 + off)
        t = p.z * 3.0
        p.z = (math.floor(t) + 0.35 * (t - math.floor(t))) / 3.0 + 0.12      # bedding: ledges and short risers
        v.co = Vector(at) + tilt @ Vector((p.x * s * 1.3, p.y * s * sy, p.z * s * sz))


for k in range(12):                                   # rock outcrops on the bank and the slope
    x = Q[0].x - 6 + rng.uniform(0, SH[-1].x - Q[0].x + 12)
    y = y0 + 7 + rng.uniform(0, 22)
    s = rng.uniform(1.5, 3.2)
    sy, sz = rng.uniform(0.7, 1.0), rng.uniform(0.6, 0.9)
    outcrop(G["Stone"], (x, y, hill(x, y) - 0.45 * s), s, sy, sz, 40 + k)
for lk in range(9):                                   # bedding ledges along the bank: long, low, following the contour
    lx = Q[0].x - 4 + rk.uniform(0, SH[-1].x - Q[0].x + 8)
    ly = y0 + 8 + rk.uniform(0, 12)
    ls = rk.uniform(1.6, 2.4)
    sd = 2 if VEG == "bench" else 1                   # opt: the long low ledges at 80 triangles (were 320)
    outcrop(G["Stone"], (lx, ly, hill(lx, ly) - 0.5 * ls), ls, 0.45, 0.42, 90 + lk, sd)
    outcrop(G["Stone"], (lx + ls * 2.2, ly + rk.uniform(-0.6, 0.6), hill(lx + ls * 2.2, ly) - 0.5 * ls), ls * 0.8, 0.45, 0.4, 120 + lk, sd)
OPT_PINES = {"hybrid": P2.Mesh(), "geometry": P2.Mesh(), "lod1": P2.Mesh()} if VEG != "bench" else None
for k in range(22):
    x = Q[0].x - 8 + rng.uniform(0, SH[-1].x - Q[0].x + 16)
    y = y0 + 8 + rng.uniform(0, 30)
    z = hill(x, y)
    kd = rng.choice(["umbrella", "maritime", "umbrella", "young"])
    hk = {"umbrella": 11, "maritime": 13, "young": 6}[kd] * rng.uniform(0.85, 1.1)      # same draws as before
    if VEG == "bench":
        FL.pine_hq(G["Plant"], G["Timber"], (x, y, z - 0.3), hk, kd, 70 + k, wind=(1.0, 0.3))
    else:                                             # the same tree's place, kind and height; built the Q13 way
        st = ("hybrid" if VEG == "opt" else "geometry") if y - y0 < 17.0 else "lod1"
        OPT_PINES[st].extend(P2.pine(kd, hk, 70 + k, st, wind=(1.0, 0.3), at=(x, y, z - 0.3), heading=(70 + k) * 0.9))
Gs = K.Geo()                                          # gorse on the bank and the gentler ground, in drifts
OPT_GORSE = P2.Mesh() if VEG != "bench" else None
for gk in range(16):                                  # (own names: the script's later steps read x, y, cx_ ...)
    gx0 = Q[0].x - 4 + rk.uniform(0, SH[-1].x - Q[0].x + 8)
    gy0 = y0 + 7 + rk.uniform(0, 26)
    for gm in range(rk.randint(2, 4)):
        gx, gy = gx0 + rk.uniform(-2.5, 2.5), gy0 + rk.uniform(-1.5, 1.5)
        gr = rk.uniform(0.55, 1.05)
        if VEG == "bench":
            FL.shrub(Gs["Plant"], (gx, gy, hill(gx, gy) - 0.15), gr, 300 + gk * 7 + gm)
        else:
            P2.gorse(OPT_GORSE, (gx, gy, hill(gx, gy) - 0.15), gr, 300 + gk * 7 + gm)


def natural(objs, table):
    """Hill pieces get their own material names (the town's rubble-wall Stone and sawn Timber are not rock and bark)."""
    for o in objs:
        for i, m in enumerate(o.data.materials):
            if m is not None and m.name.split(".")[0] in table:
                nm = table[m.name.split(".")[0]]
                o.data.materials[i] = bpy.data.materials.get(nm) or bpy.data.materials.new(nm)
    return objs


place(natural(G.build("pines"), {"Timber": "Bark", "Stone": "Rock"}), group="ground")
if VEG == "bench":
    place(natural(Gs.build("gorse"), {"Plant": "Shrub"}), group="ground")
else:
    def named(*ns):
        return [bpy.data.materials.get(n) or bpy.data.materials.new(n) for n in ns]
    for st, M_ in OPT_PINES.items():                  # one mesh per LOD for the whole hill (3 materials each)
        if not M_.faces:
            continue
        place([M_.build("pines_" + st, named("Bark", "NeedleCards", "NeedleCore"), bpy.context.scene.collection)], group="ground")
    place([OPT_GORSE.build("gorse_opt", named("Shrub", "Shrub", "Shrub"), bpy.context.scene.collection)], group="ground")

# ---------------------------------------------------------------- buildings
wh = L["warehouse"]
building("warehouse-v2", wh["loc"], wh["rot"], W=wh["W"], D=wh["D"])
W_OF = {"tavern-v2": 10.4, "harbor-house": 7.4, "chandler-shop-v2": 9.0, "townhouse-wide": 9.2, "townhouse-narrow": 5.8,
        "fisherman-cottage": 8.2}
for name, loc, rot in L["row"]:
    building(name, loc, rot)
    front_step(loc, rot, W_OF[name])
for name, loc, rot in L["back"]:
    building(name, loc, rot)
mx, my, mz = L["merchant"]
building("merchant-house-v2", (mx, my, mz), 0.0)
G = K.Geo()
block(G["Stone"], (mx - 1.0, my - 5.6, -0.2), (mx + 14.2, my + 10.5, mz))        # the merchant's terrace
block(G["Dressed"], (mx - 1.0, my - 5.7, mz - 0.1), (mx + 14.2, my - 5.4, mz + 0.02))
for k in range(9):                                                               # steps up from the back lane
    zz = 1.2 + (mz - 1.2) * (k + 1) / 9
    block(G["Dressed"], (mx + 5.0, my - 5.6 - 2.7 + k * 0.3, 1.0), (mx + 8.2, my - 5.6 - 2.4 + k * 0.3, zz))
place(G.build("terrace"), group="buildings")
# lighthouse on its rocks, the pier round to it
LX, LY = L["light"]
G = K.Geo()
for k in range(16):
    a = rng.uniform(0, 2 * math.pi)
    r = rng.uniform(1.0, 5.5)
    s = rng.uniform(1.4, 2.8)
    c = Vector((LX + r * math.cos(a), LY + r * math.sin(a), WATER + rng.uniform(0.2, 1.6)))
    bmesh.ops.create_icosphere(G["Stone"], subdivisions=1, radius=s, matrix=Matrix.Translation(c) @ Matrix.Diagonal((1.0, rng.uniform(0.7, 1.2), rng.uniform(0.6, 0.9), 1)))
K.lathe(G["Stone"], [(0, WATER - 0.5), (4.6, WATER - 0.5), (4.2, 0.7), (3.2, 1.2), (0, 1.2)], 9, (LX, LY, 0))
place(G.build("rocks"), group="buildings")
building("lighthouse", (LX, LY, 1.2), 0.0)
px0, py0 = L["pier"]
pts = [Vector((px0, py0, 0))]
k = 0
while pts[-1].x < LX - 4.0:
    pts.append(pts[-1] + Vector((4.0, 0.0, 0.0)))
while pts[-1].y < LY - 5.0:
    pts.append(pts[-1] + Vector((0.0, 4.0, 0.0)))
for a, b in zip(pts, pts[1:]):
    d = b - a
    make(BK.pier_section, ((a.x + b.x) / 2 - d.x / 2 + (0 if d.x else 0), a.y + (0 if d.y else 0), 0.0), math.atan2(d.y, d.x) - math.pi / 2, "quay")
make(BK.dinghy, (pts[-1].x + 3.0, pts[-1].y - 3.0, WATER - 0.25), 0.2, "props")
make(BK.slipway, (L["shore"][1][0] - 0.5, L["shore"][1][1] - 1.0, 0.0), math.atan2(SH[1].y - SH[0].y, SH[1].x - SH[0].x) - math.pi / 2, "quay")
make(BK.dinghy, (L["shore"][1][0] + 1.5, L["shore"][1][1] - 3.0, -0.5), 0.6, "props")

# ---------------------------------------------------------------- the places: meeting platform, markets, court
tx, ty = L["table"]
G = K.Geo()
K.lathe(G["Dressed"], [(0, 0), (5.6, 0), (5.6, 0.16), (5.25, 0.16), (5.25, 0.32), (0, 0.32)], 40, (tx, ty, 0), flat=False)
for a0, a1 in ((212, 328),):                         # a low sea wall round the seaward side, benches inside it
    for k in range(10):
        a = math.radians(a0 + (a1 - a0) * (k + 0.5) / 10)
        p = Vector((tx + 6.3 * math.cos(a), ty + 6.3 * math.sin(a), 0))
        K.box(G["Stone"], p + Vector((0, 0, 0.4)), Vector((-math.sin(a), math.cos(a), 0)), Vector((math.cos(a), math.sin(a), 0)), Z, 0.72, 0.25, 0.4)
place(G.build("platform"), group="places")
make(BK.meeting_canopy_v2, (tx, ty, 0.32), 0.0, "places")
make(BK.captains_table, (tx, ty, 0.32), 0.0, "places")
for a in (35, 145, 202, 338):
    p = Vector((tx + 6.0 * math.cos(math.radians(a)), ty + 6.0 * math.sin(math.radians(a)), 0))
    make(BK.lamp_post, (p.x, p.y, 0.0), math.radians(a), "props")
for a in (240, 300):
    p = Vector((tx + 5.0 * math.cos(math.radians(a)), ty + 5.0 * math.sin(math.radians(a)), 0))
    make(BK.bench, (p.x, p.y, 0.32), math.radians(a) + math.pi / 2 + math.pi, "props")
fx_, fy_ = L["fish"]
make(BK.fish_stall, (fx_, fy_, 0.0), math.radians(10), "places")
for (dx, dy) in ((-1.8, -0.6), (-2.2, 0.4), (1.9, 0.8), (2.4, -0.2)):
    make(BK.basket, (fx_ + dx, fy_ + dy, 0.0), 0.0, "props")
make(BK.barrel, (fx_ - 2.8, fy_ + 1.4, 0.0), 0.0, "props")
make(BK.half_barrel, (fx_ + 2.6, fy_ + 1.6, 0.0), 0.0, "props")
cx_, cy_ = L["chandler"]
make(BK.chandler_stall, (cx_, cy_, 0.0), -0.12, "places")
make(BK.crates, (cx_ + 2.6, cy_ + 0.6, 0.0), 0.4, "props")
make(BK.rope_coil, (cx_ - 2.2, cy_ - 0.4, 0.0), 0.0, "props")
# the tavern court: between the warehouse's back gable and the tavern, with a pump and benches
tl = L["row"][0][1]
court = Vector((tl[0] + 0.3, tl[1] - 5.0, 0))
G = K.Geo()
K.lathe(G["Dressed"], [(0, 0), (0.75, 0), (0.75, 0.55), (0.6, 0.55), (0.6, 0.1), (0, 0.1)], 16, (court.x, court.y, 0), flat=False)
K.beam(G["Iron"], Vector((court.x + 0.55, court.y, 0.1)), Vector((court.x + 0.55, court.y, 1.45)), 0.12, 0.12, up=X)
K.tube(G["Iron"], [Vector((court.x + 0.55, court.y, 1.2)), Vector((court.x + 0.2, court.y, 1.1)), Vector((court.x + 0.1, court.y, 0.85))], 0.04, n=6)
K.tube(G["Iron"], [Vector((court.x + 0.55, court.y, 1.4)), Vector((court.x + 1.1, court.y, 1.6))], 0.025, n=5)
place(G.build("pump"), group="places")
make(BK.bench, (court.x + 0.3, court.y + 2.2, 0.0), math.pi, "props")
for (x, y) in ((Q[0].x + 2.0, Q[0].y - 6.0), (Q[0].x + 2.5, Q[1].y + 4.0), (tl[0] + 12.0, tl[1] - 3.4), (cx_ - 4.0, cy_ + 2.5)):
    make(BK.lamp_post, (x, y, 0.0), rng.uniform(0, 6.28), "props")
make(BK.bunting, (tx, ty + 6.0 * math.sin(math.radians(35)), 3.6), 0.0, "props", L=2 * 6.0 * math.cos(math.radians(35)))   # between the two lamp posts
G = K.Geo()                                          # stone planters with young pines: they break up the plaza
PL_ = P2.Mesh() if VEG != "bench" else None
sxx, syy = L["spawn_x"], L["spawn_y"][20]
for (px_, py_) in (((sxx + cx_) / 2 + 0.5, (syy + cy_) / 2 - 3.2), (tx - 8.0, ty + 1.0), (tx + 8.0, ty + 0.5)):
    block(G["Dressed"], (px_ - 0.75, py_ - 0.75, 0.0), (px_ + 0.75, py_ + 0.75, 0.55))
    block(G["Ground"], (px_ - 0.62, py_ - 0.62, 0.5), (px_ + 0.62, py_ + 0.62, 0.56))
    if VEG == "bench":
        FL.pine_hq(G["Plant"], G["Timber"], (px_, py_, 0.5), 5.2, "umbrella", int(abs(px_) * 10) % 97, wind=(0.4, 0.2))
    else:                                             # the nearest pines of all: hybrid, full detail
        PL_.extend(P2.pine("umbrella", 5.2, int(abs(px_) * 10) % 97, "hybrid", wind=(0.4, 0.2), at=(px_, py_, 0.5)))
place(natural(G.build("planters"), {"Timber": "Bark"}), group="places")
if VEG != "bench":
    place([PL_.build("planter_pines", [bpy.data.materials.get(n) or bpy.data.materials.new(n) for n in ("Bark", "NeedleCards", "NeedleCore")],
                     bpy.context.scene.collection)], group="places")
make(BK.fish_stall, (fx_ - 3.6, fy_ - 0.8, 0.0), math.radians(-8), "places")      # a second fish table: a small market

# ---------------------------------------------------------------- the ship along the berth
with bpy.data.libraries.load(SHIP, link=False) as (src, dst):
    dst.collections = [c for c in src.collections if c == "LOD0"]
ship_coll = dst.collections[0]
bpy.context.scene.collection.children.link(ship_coll)
sx, sy = L["ship"]
for o in ship_coll.all_objects:
    o.matrix_world = Matrix.Translation((sx, sy, WATER)) @ Matrix.Rotation(math.pi, 4, "Z") @ o.matrix_world
    if o.type == "MESH":                             # 3 Dec evening: the ship keeps its own approved materials
        o["tw_group"] = "ship"                        # (before, every part was given the kit's Timber or Cloth)
groups["ship"] = [o for o in ship_coll.all_objects if o.type == "MESH"]
G = K.Geo()                                          # gangway from the ship's rail to the quay
bx = L["berth_x"]
K.beam(G["Timber"], Vector((bx - 3.2, sy + 1.0, 0.9)), Vector((bx + 0.6, sy + 1.0, 0.05)), 0.12, 0.9, up=Z)
place(G.build("gangway"), group="props")

# ---------------------------------------------------------------- players and spawn markers (both spawn variants)
G = K.Geo()
for dist, yy in L["spawn_y"].items():
    H.player(G, L["spawn_x"] + (0.0 if dist == 20 else 0.0), yy, 0.0, math.pi)
for (x, y, f) in ((tx + 1.0, ty - 3.4, 0.3), (cx_ - 0.4, cy_ - 2.0, 0.0), (fx_ + 0.3, fy_ - 1.8, 0.2), (bx + 1.5, sy + 1.0, 1.5)):
    H.player(G, x, y, 0.0, f)
place(G.build("players"), group="players")
G = K.Geo()
for dist, yy in L["spawn_y"].items():
    K.lathe(G["Brass"], [(0, 0.0), (1.0, 0.0), (1.0, 0.02), (0, 0.02)], 24, (L["spawn_x"], yy, 0), flat=False)
place(G.build("spawnmarks"), group="players")


# ---------------------------------------------------------------- walks (studs) and facts
def walk(a, b, via=()):
    pts = [Vector((a[0], a[1], 0))] + [Vector((v[0], v[1], 0)) for v in via] + [Vector((b[0], b[1], 0))]
    return round(sum((q - p).length for p, q in zip(pts, pts[1:])) * S, 1)


sp = (L["spawn_x"], L["spawn_y"][20])
tav = (tl[0] + 5.2, tl[1])
walks = {"spawn_to_table": walk(sp, (tx, ty - 0.0)), "spawn_to_chandler_stall": walk(sp, (cx_, cy_)),
         "spawn_to_fish_stall": walk(sp, (fx_, fy_)), "spawn_to_gangway": walk(sp, (bx + 1.0, sy + 1.0), [(fx_ + 3.0, fy_ + 1.0)]),
         "spawn_to_tavern_door": walk(sp, tav), "spawn_to_lighthouse_pier": walk(sp, (px0, py0))}
tris = {g: sum(K.triangles(o) for o in obs if o.type == "MESH") for g, obs in groups.items()}
qx = [p.x for p in Q] + [p.x for p in SH]
qy = [p.y for p in Q]
facts = {"variant": VAR, "quay_extent_m": [round(max(qx) - min(qx), 1), round(L["row"][0][1][1] - min(qy), 1)],
         "quay_extent_studs": [round((max(qx) - min(qx)) * S), round((L["row"][0][1][1] - min(qy)) * S)],
         "proposed_gameplay_m": {"spawn_17": [L["spawn_x"], L["spawn_y"][17]], "spawn_20": [L["spawn_x"], L["spawn_y"][20]],
                                 "table": [tx, ty], "chandler_stall": [cx_, cy_], "fish_stall": [fx_, fy_],
                                 "ship_centre": list(L["ship"]), "gangway_on_quay": [bx, sy + 1.0]},
         "walks_from_spawn20_studs": walks, "triangles_by_group": tris, "triangles_total": sum(tris.values())}
if HILL_FACTS:
    facts["hill"] = HILL_FACTS
if VEG != "bench":                                    # the nature in the ground group, piece by piece
    facts["nature_tris"] = {o.name: K.triangles(o) for o in groups["ground"] + groups.get("places", [])
                            if o.type == "MESH" and o.name.split(".")[0] in ("Hill", "pines_hybrid", "pines_geometry",
                                                                           "pines_lod1", "gorse_opt", "planter_pines", "pines")}
with open(os.path.join(OUT, "layout-facts%s.json" % SUF), "w") as f:
    json.dump(facts, f, indent=1)
print("FACT", json.dumps(facts))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "harbor_%s%s.blend" % (VAR, SUF)), relative_remap=True)
