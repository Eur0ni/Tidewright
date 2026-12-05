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
from dressing import island, foot_z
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
            I.pine(Go["Pine"], Go["Trunk"], (x + 110, 0, 0), ht, kd, seed=50 + k, lean=(0.8, 0.3))   # old pines: their own row, far right
            x += 6.5
    oldp = Go.build("OldPines")
    tri = {"new_per_tree_avg": round(sum(K.triangles(o) for o in newp) / 12), "old_per_tree_avg": round(sum(K.triangles(o) for o in oldp) / 6)}
    print("TREES", tri)
    with open(os.path.join(OUT, "trees-facts.json"), "w") as f:
        json.dump(tri, f, indent=1)
    bpy.ops.mesh.primitive_plane_add(size=400, location=(70, 6, 0))
    bpy.context.active_object.data.materials.append(bpy.data.materials["Grass"])
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "trees.blend"), relative_remap=True)
