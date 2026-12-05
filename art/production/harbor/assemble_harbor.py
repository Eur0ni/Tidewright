"""The assembled spawn harbor greybox (PROPOSAL, Blender only): today's layout (prototypes/spawn-harbor/town.py,
the plan in 02_Spawn_Harbor) rebuilt at true player scale with the new buildings, quay, pier and props, and the
approved ship moored along the left side.

Layout kept from today (fractions of the quay, seen from the sea, houses at the back): spawn rose at the middle
0.4 from the back, captains' table and canopy 0.64 from the back, fish market left / Chandler right of the spawn,
ship along the left quay, pier from the right edge round to the lighthouse on its rocks, steps and a dinghy at the
front, the tavern at the left end of the row. Today's quay is 72 x 48 studs (25 x 17 m) with half-scale houses;
at true scale (a 5-stud player = 1.75 m) the same plan needs about 55 x 34 m: that is the layout change to decide.

  blender -b --factory-startup --python assemble_harbor.py -- [out_dir]
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import harborkit as H
from harborkit import K, X, Y, Z, block, prism
import build_kit as BK
import build_buildings as BB
from mathutils import Vector, Matrix

HERE = H.HERE
OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv and len(sys.argv) > sys.argv.index("--") + 1 else os.path.join(HERE, "assembled")
os.makedirs(OUT, exist_ok=True)
SHIP = os.path.normpath(os.path.join(HERE, "..", "..", "..", "prototypes", "blender-ship", "tidewright_ship.blend"))
OLD = os.path.normpath(os.path.join(HERE, "..", "..", "..", "prototypes", "spawn-harbor", "out", "SpawnHarbor.glb"))
WATER = BK.WATER
X0, X1, Y0, Yh = -27.0, 28.0, -13.0, 9.0       # quay: left, right, front edge; house fronts
QW, QD = X1 - X0, 30.0
H.clear_scene()
rng = random.Random(7)
groups = {}


def place(objs, loc=(0, 0, 0), rot=0.0, group="misc"):
    M = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(rot, 4, "Z")
    for o in objs:
        o.data.transform(M)
    groups.setdefault(group, []).extend(objs)
    return objs


def make(fn, loc=(0, 0, 0), rot=0.0, group="props", **kw):
    G = K.Geo()
    fn(G, **kw)
    return place(G.build(fn.__name__), loc, rot, group)


def fx(f):  # fraction across the quay from the left (seen from the sea)
    return X0 + QW * f


def fy(f):  # fraction from the back (house fronts) towards the sea, as town.py's Y()
    return Yh + 8.0 - (QD) * f


# ---------------------------------------------------------------- quay edges, paving, sea, land
make(BK.quay_wall, (fx(0.5) - 0.0, Y0, 0), 0.0, "quay", L=QW - 3.0)            # front
make(BK.quay_corner, (X1 - 1.5, Y0, 0), 0.0, "quay")
make(BK.quay_corner, (X0, Y0 + 1.5, 0), -math.pi / 2, "quay")
make(BK.quay_wall, (X0, (Y0 + 1.5 + Yh + 9) / 2 + 0.75, 0), -math.pi / 2, "quay", L=Yh + 9 - Y0 - 1.5)   # left (ship berth)
make(BK.quay_wall, (X1, (Y0 + 1.5 + Yh) / 2 + 0.75, 0), math.pi / 2, "quay", L=Yh - Y0 - 1.5)            # right
G = K.Geo()
block(G["Ground"], (X0 + 0.1, Y0 + 0.7, -0.35), (X1 - 0.1, Yh + 30, 0.0))       # paving / ground behind the coping
block(G["Dressed"], (X0 + 0.8, Yh - 3.4, 0.0), (X1 - 0.8, Yh - 2.9, 0.06))      # kerb and gutter: the street before the houses
block(G["Stone"], (X0 + 0.8, Yh - 2.9, -0.02), (X1 - 0.8, Yh - 2.6, 0.01))

K.lathe(G["Dressed"], [(0, 0), (4.0, 0), (4.0, 0.03), (0, 0.03)], 32, (fx(0.5), fy(0.64), 0), flat=False)   # table plaza
place(G.build("paving"), group="quay")
make(BK.quay_steps, (fx(0.62) + 3.0, Y0 - 0.12, 0), 0.0, "quay")
for i in range(9):                                                             # iron bollards along the front and the berth
    make(BK.iron_bollard, (X0 + 4 + i * 6.2, Y0 + 0.25, 0), 0.0, "props")
for y in (-12.0, -3.0, 6.0, 14.0):
    make(BK.iron_bollard, (X0 + 0.3, y, 0), 0.0, "props")
bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, WATER))
sea = bpy.context.active_object
sea.data.materials.append(bpy.data.materials.new("Sea"))
sea.data.materials[0].diffuse_color = (0.30, 0.42, 0.47, 1)
# the island behind the town: a slope rising to a ridge, rough at the shore
bm = bmesh.new()
n = 40
grid = []
for i in range(n + 1):
    row = []
    for j in range(n + 1):
        x = -70 + 150 * i / n
        y = Yh + 18 + 70 * j / n
        rise = max(0.0, (y - (Yh + 18)) / 70) ** 1.3 * 26 + 2.0 * math.sin(x * 0.11) * math.cos(y * 0.13)
        side = 0.0
        if x < X0 - 2 or x > X1 + 14:
            side = -4.0 * min(1.0, (min(abs(x - (X0 - 2)), abs(x - (X1 + 14)))) / 14)
        row.append(bm.verts.new((x, y, max(WATER - 1, rise + side + rng.uniform(-0.4, 0.4)))))
    grid.append(row)
for i in range(n):
    for j in range(n):
        bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
land = K.obj_from_bm("Island", bm, "Ground")
groups.setdefault("land", []).append(land)

# ---------------------------------------------------------------- buildings
def building(fn, kw, loc, rot=0.0):
    parts, spec = fn("b", **kw)
    return place(parts, loc, rot, "buildings")


row = [("tavern", -13.4), ("harbor-house", -3.8), ("townhouse-narrow", 3.6), ("chandler-shop", 9.4), ("townhouse-wide", 17.4)]   # a continuous terrace
for name, x in row:
    fn, kw = BB.BUILDINGS[name]
    building(fn, kw, (x, Yh, 0))
fn, kw = BB.BUILDINGS["warehouse"]
building(fn, dict(kw, D=12.0), (X0 + 0.5, Yh + 8.0, 0), -math.pi / 2)   # gable and hoist to the berth; an alley before the tavern
fn, kw = BB.BUILDINGS["merchant-house"]
building(fn, kw, (-1.0, Yh + 13.0, 1.6))                        # up behind the row on the rising ground
G = K.Geo()
block(G["Stone"], (-2.0, Yh + 11.6, -0.2), (11.2, Yh + 24.0, 1.6))   # its terrace and retaining wall
for k in range(6):                                                    # steps up to it from the lane
    block(G["Dressed"], (11.2, Yh + 11.8 + k * 0.4, 0), (12.6, Yh + 12.2 + k * 0.4, 0.27 * (k + 1)))
place(G.build("terrace"), group="buildings")
fn, kw = BB.BUILDINGS["fisherman-cottage"]
building(fn, kw, (14.5, Yh + 15.5, 0.0))                     # a cottage in the lane behind the row
# lighthouse on its rocks off the back-right corner
LX, LY = X1 + 11.0, Yh + 12.0
G = K.Geo()
for k in range(14):
    a = rng.uniform(0, 2 * math.pi)
    r = rng.uniform(1.0, 5.5)
    s = rng.uniform(1.4, 2.8)
    c = Vector((LX + r * math.cos(a), LY + r * math.sin(a), WATER + rng.uniform(0.2, 1.6)))
    bm2 = G["Stone"]
    ret = bmesh.ops.create_icosphere(bm2, subdivisions=1, radius=s, matrix=Matrix.Translation(c) @ Matrix.Diagonal((1.0, rng.uniform(0.7, 1.2), rng.uniform(0.6, 0.9), 1)))
    for v in ret["verts"]:
        v.co += Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), rng.uniform(-0.2, 0.2)))
K.lathe(G["Stone"], [(0, WATER - 0.5), (4.6, WATER - 0.5), (4.2, 0.7), (3.2, 1.2), (0, 1.2)], 9, (LX, LY, 0))
place(G.build("rocks"), group="buildings")
fn, kw = BB.BUILDINGS["lighthouse"]
building(fn, kw, (LX, LY, 1.2))

# ---------------------------------------------------------------- the pier, from the right edge round to the rocks
py = fy(0.6)
for k in range(3):
    make(BK.pier_section, (X1 + 4.0 * k, py, 0.0), -math.pi / 2, "quay")
make(BK.pier_section, (X1 + 12.0 + 1.3, py - 1.3, 0.0), 0.0, "quay")
for k in range(4):
    make(BK.pier_section, (X1 + 13.3, py + 1.4 + 4.0 * k, 0.0), 0.0, "quay")
make(BK.dinghy, (X1 + 17.0, py + 4.0, WATER - 0.25), 0.1, "props")
make(BK.dinghy, (X1 + 16.6, py + 9.5, WATER - 0.25), -0.15, "props")
make(BK.dinghy, (fx(0.62), Y0 - 4.0, WATER - 0.25), math.pi / 2, "props")

# ---------------------------------------------------------------- the plaza: gameplay places at today's fractions
make(BK.spawn_rose, (fx(0.5), fy(0.4), 0.0), 0.0, "gameplay")
make(BK.meeting_canopy, (fx(0.5), fy(0.64), 0.0), 0.0, "gameplay")
make(BK.captains_table, (fx(0.5), fy(0.64), 0.0), 0.0, "gameplay")
make(BK.fish_stall, (fx(0.26), fy(0.44), 0.0), math.radians(14), "gameplay")
make(BK.chandler_stall, (fx(0.75), fy(0.44), 0.0), math.radians(-14), "gameplay")
for s in (-1, 1):
    make(BK.lamp_post, (fx(0.5) + s * 2.6, fy(0.4), 0.0), 0.0 if s > 0 else math.pi, "props")
    make(BK.bunting, (fx(0.5) + s * 3.2, fy(0.64) + 3.0 + 0.0, 3.35), 0.0, "props") if False else None
make(BK.bunting, (fx(0.5), fy(0.64) - 3.0, 3.35), 0.0, "props")
make(BK.bunting, (fx(0.5), fy(0.64) + 3.0, 3.35), 0.0, "props")
for x in (fx(0.27), fx(0.73)):
    make(BK.bench, (x, Y0 + 2.2, 0.0), math.pi, "props")
for (x, y) in ((X0 + 2.0, Y0 + 3.0), (X1 - 2.0, Y0 + 3.0), (X0 + 2.0, Yh - 2.0), (X1 - 2.0, Yh - 2.0), (fx(0.38), Yh - 1.5), (fx(0.62), Yh - 1.5)):
    make(BK.lamp_post, (x, y, 0.0), rng.uniform(0, 6.28), "props")
make(BK.crates, (X0 + 2.5, fy(0.66), 0.0), 0.3, "props")
make(BK.crates, (X0 + 4.0, Yh + 0.5, 0.0), -0.4, "props")
for (x, y) in ((X0 + 2.6, fy(0.8)), (X0 + 3.3, fy(0.82)), (X1 - 2.4, fy(0.85)), (X0 + 2.0, Yh - 4.0), (fx(0.2), fy(0.5))):
    make(BK.barrel, (x, y, 0.0), 0.0, "props")
make(BK.half_barrel, (fx(0.22), fy(0.47), 0.0), 0.0, "props")
make(BK.timber_bollard, (X1 - 1.0, py - 1.6, 0.0), 0.0, "props")
make(BK.rope_coil, (X0 + 1.2, -8.0, 0.0), 0.0, "props")
make(BK.rope_coil, (X0 + 1.4, 4.5, 0.0), 1.0, "props")
make(BK.crates, (X0 + 2.2, 0.5, 0.0), 1.2, "props")
make(BK.crates, (-12.0, Yh - 1.2, 0.0), 0.1, "props")
for (x, y) in ((X0 + 3.4, 1.8), (X0 + 4.0, 2.5), (X0 + 3.0, -10.5), (-13.0, Yh - 0.8), (X1 - 1.8, -6.0), (X1 - 2.5, -5.4)):
    make(BK.barrel, (x, y, 0.0), 0.0, "props")
make(BK.half_barrel, (X1 - 2.0, -4.4, 0.0), 0.0, "props")
make(BK.basket, (X1 - 2.6, -3.6, 0.0), 0.0, "props")
make(BK.timber_bollard, (X0 + 1.0, 8.5, 0.0), 0.0, "props")
make(BK.bench, (-6.0, Yh - 1.0, 0.0), math.pi, "props")
make(BK.bench, (7.0, Yh - 1.0, 0.0), math.pi, "props")
make(BK.basket, (fx(0.29), fy(0.47), 0.0), 0.0, "props")
make(BK.basket, (fx(0.24), fy(0.5), 0.0), 0.0, "props")

# ---------------------------------------------------------------- the approved ship along the left quay
with bpy.data.libraries.load(SHIP, link=False) as (src, dst):
    dst.collections = [c for c in src.collections if c == "LOD0"]
ship_coll = dst.collections[0]
bpy.context.scene.collection.children.link(ship_coll)
for o in ship_coll.all_objects:
    o.matrix_world = Matrix.Translation((X0 - 7.2, -1.0, WATER)) @ Matrix.Rotation(math.pi, 4, "Z") @ o.matrix_world
    if o.type == "MESH":
        o.data.materials.clear()
        o.data.materials.append(bpy.data.materials["Timber"] if "Sail" not in o.name else bpy.data.materials["Cloth"])
groups["ship"] = [o for o in ship_coll.all_objects if o.type == "MESH"]
for (y0, y1) in ((-13.0, -11.0), (12.0, 9.0)):                               # mooring lines to the bollards
    G = K.Geo()
    a, b = Vector((X0 + 0.3, y0, 0.5)), Vector((X0 - 4.0, y1, 1.6))
    K.tube(G["Cloth"], [a.lerp(b, t) - Z * 0.8 * math.sin(math.pi * t) for t in [i / 8 for i in range(9)]], 0.035, n=5)
    place(G.build("line"), group="props")

# ---------------------------------------------------------------- players for scale at the gameplay places
G = K.Geo()
for (x, y, f) in ((fx(0.5), fy(0.4), math.pi), (fx(0.5) + 1.0, fy(0.64) - 3.0, 0.3), (fx(0.75) - 0.5, fy(0.44) - 2.0, 0.0),
                  (fx(0.26), fy(0.44) - 1.8, 0.2), (X1 + 13.3, py + 6.0, 1.2)):
    H.player(G, x, y, 0.0, f)
place(G.build("players"), group="players")

# ---------------------------------------------------------------- save and report
tris = {g: sum(K.triangles(o) for o in obs if o.type == "MESH") for g, obs in groups.items()}
import json
with open(os.path.join(OUT, "harbor-facts.json"), "w") as f:
    json.dump({"triangles_by_group": tris, "quay_m": [QW, QD], "quay_studs": [round(QW * H.STUDS_PER_M), round(QD * H.STUDS_PER_M)],
               "gameplay_points_m": {"spawn": [fx(0.5), fy(0.4)], "table": [fx(0.5), fy(0.64)], "fish": [fx(0.26), fy(0.44)],
                                      "chandler": [fx(0.75), fy(0.44)], "ship_centre": [X0 - 7.2, -1.0]}}, f, indent=1)
print("TRIS", tris)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "spawn_harbor_greybox.blend"), relative_remap=True)
