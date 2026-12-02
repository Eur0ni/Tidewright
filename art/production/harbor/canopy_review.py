"""Geometry review of the captains' meeting area: canopy v1 (left) and v2 (right), each over the unchanged table and
six chairs, with Roblox-scale figures. Clay (Workbench) renders and checks; nothing is saved into the kit.

  blender -b --factory-startup --python canopy_review.py -- <out_dir>

Checks (printed and written to <out_dir>/canopy-check.json):
- headroom: the lowest canopy geometry over the walkable area inside the posts (posts and footings excluded);
- the canvas against the timber frame and lanterns (triangle overlap; 0 = it lies on the frame without passing
  through it);
- the six seats: chair positions and facing are the table's own (same function as the game layout).
"""
import bpy, bmesh, os, sys, json, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_kit as BK
import harborkit as H
from harborkit import K
from mathutils import Vector
from mathutils.bvhtree import BVHTree

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
os.makedirs(OUT, exist_ok=True)
H.clear_scene()
SETS = {"v1": (-9.0, BK.meeting_canopy), "v2": (9.0, BK.meeting_canopy_v2)}
objs = {}
for key, (ox, fn) in SETS.items():
    G = K.Geo()
    fn(G, (ox, 0, 0))
    objs[key] = {o.name.split("_")[-1]: o for o in G.build("Canopy%s" % key)}
    T = K.Geo()
    BK.captains_table(T, (ox, 0, 0))
    T.build("Table%s" % key)
    P = K.Geo()
    for px_, py_, f in ((ox - 1.0, -4.3, 0.0), (ox + 4.4, -1.0, math.pi / 2), (ox - 2.9, 1.6, -0.6)):
        H.player(P, px_, py_, 0.0, f)
    P.build("People%s" % key)
# the plaza floor
me = bpy.data.meshes.new("Floor")
me.from_pydata([(-30, -20, -0.01), (30, -20, -0.01), (30, 20, -0.01), (-30, 20, -0.01)], [], [(0, 1, 2, 3)])
fl = bpy.data.objects.new("Floor", me)
bpy.context.scene.collection.objects.link(fl)
me.materials.append(bpy.data.materials["Ground"])


def bvh(o):
    m = o.data
    return BVHTree.FromPolygons([o.matrix_world @ v.co for v in m.vertices], [list(p.vertices) for p in m.polygons])


rep = {}
for key, (ox, _) in SETS.items():
    parts = objs[key]
    low = 99.0
    for nm, o in parts.items():
        for p in o.data.polygons:
            c = p.center
            if abs(c.x - ox) < 2.95 and abs(c.y) < 2.75:
                low = min(low, min(o.data.vertices[i].co.z for i in p.vertices))
    r = {"lowest_canopy_point_over_walkway_m": round(low, 3), "lowest_studs": round(low * H.STUDS_PER_M, 2)}
    if "Cloth" in parts:
        cb = bvh(parts["Cloth"])
        for other in ("Timber", "Iron", "Brass", "Glass"):
            if other in parts:
                pr = cb.overlap(bvh(parts[other]))
                pts = [parts["Cloth"].data.polygons[a].center for a, _ in pr]
                r["cloth_vs_" + other] = len(pr)
                if pts:
                    r["cloth_vs_%s_where" % other] = sorted({(round(p.x - ox, 1), round(p.y, 1), round(p.z, 1)) for p in pts})[:12]
    r["triangles"] = sum(K.triangles(o) for o in parts.values())
    rep[key] = r
print("CHECK", json.dumps(rep))
with open(os.path.join(OUT, "canopy-check.json"), "w") as f:
    json.dump(rep, f, indent=1)

sc = bpy.context.scene
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type, sh.show_cavity, sh.cavity_type, sh.show_shadows = "STUDIO", "MATERIAL", True, "BOTH", True
sh.shadow_intensity = 0.35
sc.display.light_direction = (0.35, -0.55, 0.75)
sc.display.render_aa = "8"
sc.world = bpy.data.worlds.new("W")
sc.world.color = (0.80, 0.83, 0.86)
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 90
sc.view_settings.view_transform = "Standard"
for m, c in (("Cloth", (0.86, 0.80, 0.66, 1)), ("Ground", (0.62, 0.60, 0.56, 1)), ("Plant", (0.75, 0.30, 0.20, 1)),
             ("Brass", (0.78, 0.62, 0.32, 1)), ("Glass", (0.95, 0.85, 0.55, 1))):
    bpy.data.materials[m].diffuse_color = c
cd = bpy.data.cameras.new("C")
cam = bpy.data.objects.new("C", cd)
sc.collection.objects.link(cam)
sc.camera = cam


def shoot(name, eye, target, lens=35, res=(1280, 800), ortho=None):
    cd.type = "ORTHO" if ortho else "PERSP"
    if ortho:
        cd.ortho_scale = ortho
    else:
        cd.lens = lens
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.filepath = os.path.join(OUT, name)
    bpy.ops.render.render(write_still=True)
    print("WROTE", name)


for key, (ox, _) in SETS.items():
    shoot("%s-1-entrance.jpg" % key, (ox + 1.5, -10.5, 1.6), (ox, 0, 1.6), 30)
    shoot("%s-2-player-height.jpg" % key, (ox - 0.8, -4.6, 1.55), (ox + 0.6, 2.0, 1.4), 24)
    shoot("%s-3-overhead.jpg" % key, (ox, -0.01, 30), (ox, 0, 0), res=(1000, 1000), ortho=10.5)
    shoot("%s-4-three-quarter.jpg" % key, (ox + 8.5, -9.0, 6.5), (ox, 0, 1.4), 35)
    shoot("%s-5-side.jpg" % key, (ox + 20, 0, 1.9), (ox, 0, 1.9), res=(1280, 820), ortho=9.0)
    # seated at chair 1: the Roblox follow camera sits behind and above the seated player, looking at the table
    shoot("%s-6-seated.jpg" % key, (ox + 2.4, -4.15, 2.7), (ox - 0.2, 0.4, 1.15), 30)
