"""The four corrected island benchmarks (home, great port, cove, reef) with the new terrain (terrain.py), coastal
pines (flora.py) and settlements fitted to the ground. Studs; same sizes and heights as the game.

  blender -b --factory-startup --python build_benchmarks.py -- [lineup]
  -> benchmarks/benchmarks.blend, benchmarks/benchmark-facts.json  (lineup: also benchmarks/trees.blend)

Settlements: houses stand on the town terraces, each on a stone foundation that makes up the fall of the ground
(nothing hangs off a slope or sinks into it); a paved path climbs from the dock to the town; the dock starts at the
harbor waterfront. The great port's fort takes the highest ground on the weather side, apart from the town, and
is checked for visibility from the game camera (four directions).
"""
import sys, os, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
import islandkit as I
import terrain as T
import flora as F
from islandkit import K, X, Y, Z
from mathutils import Vector, Matrix
from mathutils.bvhtree import BVHTree

OUT = os.path.join(I.HERE, "benchmarks")
os.makedirs(OUT, exist_ok=True)
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SIZE = {"home": 22, "great": 19, "cove": 14, "reef": 13}
HEIGHT = {"home": 9, "great": 8, "cove": 6, "reef": 4}
TERR_MATS = ["Rock", "Grass", "Sand", "Shelf"]
I.clear_scene()


def foot_z(tr, p, yaw, w, d):
    c, s = math.cos(yaw), math.sin(yaw)
    zs = [tr.height(p.x + c * dx - s * dy, p.y + s * dx + c * dy) for dx in (-w / 2, 0, w / 2) for dy in (-d / 2, d / 2)]
    return min(zs), max(zs)


def path_strip(G, tr, pts, w=1.1):
    """A paved path draped on the ground (Stone), following the terrain between the points."""
    dense = []
    for a, b in zip(pts, pts[1:]):
        n = max(1, int((b - a).length / 1.2))
        dense += [a.lerp(b, i / n) for i in range(n)]
    dense.append(pts[-1])
    bm = G["Stone"]
    prev = None
    for i, p in enumerate(dense):
        d = (dense[min(i + 1, len(dense) - 1)] - dense[max(i - 1, 0)])
        d = Vector((d.x, d.y, 0)).normalized()
        s = Vector((-d.y, d.x, 0)) * (w / 2)
        l, r = p + s, p - s
        vl = bm.verts.new((l.x, l.y, tr.height(l.x, l.y) + 0.12))
        vr = bm.verts.new((r.x, r.y, tr.height(r.x, r.y) + 0.12))
        if prev:
            bm.faces.new((prev[0], prev[1], vr, vl))
        prev = (vl, vr)


def island(kind, centre, side, seed, fort=False):
    R, H = SIZE[kind], HEIGHT[kind]
    tr = T.Terrain(kind, R, H, seed, side)
    base = T.build(tr, "Terrain_" + kind, mats=K.MATS)
    G = K.Geo()
    rng = random.Random(seed)
    taken = []
    out = Vector((math.cos(side), math.sin(side), 0))
    info = {"kind": kind}
    # the fort: highest ground on the weather side, away from the town
    if fort:
        best = None
        for _ in range(400):
            a = tr.back + rng.uniform(-1.0, 1.0)
            u = rng.uniform(0.1, 0.5)
            p = Vector((math.cos(a), math.sin(a), 0)) * tr.coast(a) * u
            z = tr.height(p.x, p.y)
            if best is None or z > best[1]:
                best = (p, z)
        fp, fz = best
        lo, hi = foot_z(tr, fp, 0, 12, 12)
        block_found(G, fp, 7.2, lo - 0.3, hi)
        I.fort(G, (fp.x, fp.y, hi), r=6.6, yaw=rng.uniform(0, 1), wall_h=3.0)
        taken += [fp + Vector((math.cos(k * 0.7), math.sin(k * 0.7), 0)) * 7.0 for k in range(9)] + [fp]
        info["fort"] = [round(fp.x, 1), round(fp.y, 1), round(hi, 2)]
    # town on the terraces of the settlement sector
    town = {"home": 8, "great": 11, "cove": 4, "reef": 0}[kind]
    placed = []
    tries = 0
    while len(placed) < town and tries < 900:
        tries += 1
        a = side + rng.uniform(-0.85, 0.85)
        u = rng.uniform(0.18, 0.6)
        p = Vector((math.cos(a), math.sin(a), 0)) * tr.coast(a) * u
        if any((p - q).length < 4.2 for q in taken):
            continue
        yaw = math.atan2(-out.y, -out.x) + math.pi / 2 + rng.uniform(-0.2, 0.2)     # face the harbor
        w, d = rng.uniform(2.7, 3.4), rng.uniform(2.1, 2.6)
        lo, hi = foot_z(tr, p, yaw, w, d)
        if lo < 0.6 or hi - lo > 1.6:            # not in the water, not on a cliff
            continue
        if hi - lo > 0.15:                       # a foundation makes up the fall of the ground
            K.box(G["Stone"], Vector((p.x, p.y, (lo - 0.25 + hi) / 2)), I._rot3(yaw) @ X, I._rot3(yaw) @ Y, Z,
                  w / 2 + 0.25, d / 2 + 0.25, (hi - lo + 0.25) / 2)
        if kind == "great" and len(placed) < 2 or kind == "home" and len(placed) == 0:
            I.store(G, (p.x, p.y, hi), yaw)
        else:
            I.house(G, (p.x, p.y, hi), yaw, w=w, d=d, wall=rng.uniform(1.9, 2.6))
        taken.append(p)
        placed.append(p)
    info["houses"] = len(placed)
    # dock at the harbor waterfront (or the beach), a path up to the town
    if kind in ("home", "great", "cove"):
        hc = out * tr.coast(side) * (0.62 if kind != "cove" else 0.92)
        z_w = max(0.5, tr.height(hc.x, hc.y))
        start = hc
        I.dock(G, start, out, 7.0 if kind != "cove" else 6.0, z=0.45)
        if placed:
            centre_town = sum(placed, Vector()) / len(placed)
            path_strip(G, tr, [start - out * 0.5, (start + centre_town) / 2, centre_town])
    if kind in ("home", "great"):
        la = side + 0.6
        lp = Vector((math.cos(la), math.sin(la), 0)) * tr.coast(la) * 0.88
        lo, hi = foot_z(tr, lp, 0, 3, 3)
        if hi - lo > 0.15:
            block_found(G, lp, 1.9, lo - 0.3, hi)
        I.light(G, (lp.x, lp.y, hi), 6.5 if kind == "home" else 8.0)
        taken.append(lp)
    if kind == "great":
        for _ in range(60):
            a = tr.back + rng.uniform(1.2, 2.0)
            tp = Vector((math.cos(a), math.sin(a), 0)) * tr.coast(a) * 0.55
            if all((tp - q).length > 5 for q in taken):
                lo, hi = foot_z(tr, tp, 0, 2.4, 2.4)
                I.tower(G, (tp.x, tp.y, hi))
                taken.append(tp)
                break
    # pines: clustered in groves away from the town, wind-shaped on the weather side
    trees = {"home": 18, "great": 8, "cove": 14, "reef": 7}[kind]
    groves = [tr.back + rng.uniform(-1.2, 1.2) for _ in range(3)]
    wind = Vector((math.cos(tr.back + math.pi), math.sin(tr.back + math.pi), 0))
    n_t = 0
    for k in range(trees * 4):
        if n_t >= trees:
            break
        g = groves[k % 3]
        a = g + rng.gauss(0, 0.3)
        u = rng.uniform(0.15, 0.82 if kind != "reef" else 0.7)
        p = Vector((math.cos(a), math.sin(a), 0)) * tr.coast(a) * u
        z = tr.height(p.x, p.y)
        if z < 0.8 or any((p - q).length < 2.2 for q in taken):
            continue
        expo = 0.5 + 0.5 * math.cos(T.angdiff(a, tr.back))
        kd = "windswept" if (kind == "reef" or (u > 0.6 and expo > 0.6)) else rng.choice(["umbrella", "maritime", "maritime", "young"])
        ht = {"umbrella": rng.uniform(5.5, 7.0), "maritime": rng.uniform(6.0, 7.5), "windswept": rng.uniform(3.5, 4.8),
              "young": rng.uniform(2.8, 3.8)}[kd]
        F.pine(G["Pine"], G["Trunk"], (p.x, p.y, z - 0.2), ht, kd, seed * 100 + k, wind=(wind.x, wind.y))
        taken.append(p)
        n_t += 1
    info["trees"] = n_t
    # boulders at the foot of the cliffs and on the beach edges
    for k in range({"home": 10, "great": 7, "cove": 8, "reef": 9}[kind]):
        a = rng.uniform(0, 6.28)
        q = Vector((math.cos(a), math.sin(a), 0)) * tr.coast(a) * rng.uniform(0.97, 1.06)
        s = rng.uniform(0.9, 2.0)
        bmesh.ops.create_icosphere(G["Rock"], subdivisions=1, radius=s,
                                   matrix=Matrix.Translation((q.x, q.y, rng.uniform(-0.5, 0.2))) @ Matrix.Diagonal((1.0, rng.uniform(0.7, 1.1), rng.uniform(0.5, 0.75), 1.0)))
    parts = [base] + G.build("I" + kind)
    ob = K.join("Island_" + kind, parts)
    ob.data.transform(Matrix.Translation(centre))
    info["triangles"] = K.triangles(ob)
    lod = T.decimate(ob, 1000, "Island_%s_LOD_board" % kind)
    lod.location = (0, 0, 0)
    info["triangles_board_lod"] = K.triangles(lod)
    lod.hide_render = True
    return ob, lod, tr, info


def block_found(G, p, r, z0, z1):
    """A round-ish stone platform (8 sides) under a fort or a light: it makes up the ground's fall."""
    K.lathe(G["Stone"], [(0, z0), (r, z0), (r, z1), (0, z1)], 8, (p.x, p.y, 0))


facts = {}
objs = {}
row = [("home", Vector((-150, 0, 0))), ("great", Vector((-50, 0, 0))), ("cove", Vector((40, 0, 0))), ("reef", Vector((120, 0, 0)))]
for kind, c in row:
    side = -math.pi / 2 + 0.35                    # harbors and beaches face the camera's side (south)
    seed = {"home": 404, "great": 702, "cove": 303, "reef": 505}[kind]
    ob, lod, tr, info = island(kind, c, side, seed, fort=(kind == "great"))
    facts[kind] = info
    objs[kind] = (ob, lod, tr, c)

# fort visibility from the game camera (52 deg down, 300 and 140 studs, four directions)
ob, lod, tr, c = objs["great"]
me = ob.data
bvh = BVHTree.FromPolygons([v.co for v in me.vertices], [list(p.vertices) for p in me.polygons])
fx, fy, fz = facts["great"]["fort"]
# points just above the fort's wall tops (ring) and its keep: what the camera must see to read "fort"
fort_pts = [Vector((fx + c.x + 6.6 * math.cos(k * math.pi / 4), fy + c.y + 6.6 * math.sin(k * math.pi / 4), fz + 3.4)) for k in range(8)]
fort_pts += [Vector((fx + c.x, fy + c.y, fz + 4.5))]
vis = {}
for dist in (300, 140):
    for yaw in (0, 90, 180, 270):
        a = math.radians(yaw)
        back = Vector((math.sin(a), -math.cos(a), 0))
        eye = Vector((fx + c.x, fy + c.y, fz)) + back * (math.cos(math.radians(52)) * dist) + Vector((0, 0, math.sin(math.radians(52)) * dist))
        seen = 0
        for p in fort_pts:
            dvec = p - eye
            hit = bvh.ray_cast(eye, dvec.normalized(), dvec.length - 0.6)
            seen += hit[0] is None
        vis["%d studs, yaw %d" % (dist, yaw)] = "%d/%d" % (seen, len(fort_pts))
facts["fort_visibility_points_seen"] = vis
print("FACT", json.dumps(facts))
with open(os.path.join(OUT, "benchmark-facts.json"), "w") as f:
    json.dump(facts, f, indent=1)
bpy.ops.mesh.primitive_plane_add(size=1200, location=(0, 0, 0))
sea = bpy.context.active_object
sea.name = "Sea"
sea.data.materials.append(bpy.data.materials["Sea"])
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "benchmarks.blend"), relative_remap=True)

if "lineup" in ARGS:                              # the tree lineup: four kinds, three of each, old pines for comparison
    I.clear_scene()
    G = K.Geo()
    x = 0.0
    for kd, ht in (("umbrella", 6.5), ("maritime", 7.0), ("windswept", 4.4), ("young", 3.4)):
        for k in range(3):
            F.pine(G["Pine"], G["Trunk"], (x, 0, 0), ht * (0.9 + 0.1 * k), kd, 1000 + k * 7 + len(kd), wind=(1.0, 0.0))
            x += 6.5
        x += 3.0
    newp = G.build("NewPines")
    Go = K.Geo()
    x = 0.0
    for kd, ht in (("mature", 6.0), ("small", 3.6), ("wind", 4.2)):
        for k in range(2):
            I.pine(Go["Pine"], Go["Trunk"], (x, 12, 0), ht, kd, seed=50 + k, lean=(0.8, 0.3))
            x += 6.5
    oldp = Go.build("OldPines")
    tri = {"new_per_tree_avg": round(sum(K.triangles(o) for o in newp) / 12), "old_per_tree_avg": round(sum(K.triangles(o) for o in oldp) / 6)}
    print("TREES", tri)
    with open(os.path.join(OUT, "trees-facts.json"), "w") as f:
        json.dump(tri, f, indent=1)
    bpy.ops.mesh.primitive_plane_add(size=300, location=(30, 6, 0))
    bpy.context.active_object.data.materials.append(bpy.data.materials["Grass"])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "trees.blend"), relative_remap=True)
