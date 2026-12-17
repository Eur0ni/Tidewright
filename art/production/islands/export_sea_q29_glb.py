"""Board sea, Q29: two lighter open-sea variants (B, C) for the owners' Q28 finding "the open sea reads near-black".

Why (Q28 evidence, Reviews/Q28 clips 12/13): under the late sun (19.9 degrees up, Plastic water) the Q24 open sea came
out of Studio at about rgb(5, 20, 22). The Q29 brief's targets under the final light: deep ocean #102D3A, open water
#16404D, coastal shelf #24605E, shallows #56877B (the shallows are the Q23 decals on top, unchanged). The low sun
lights a flat sea at about a quarter (measured: final linear ~ 0.25 x vertex linear), so the vertex colours here are
the targets divided by that light. The part colour (Match/BoardDress Q29 tint) trims them in Studio.

Same grid, same coast-distance shelves and banks as Q24 (export_board_q24_glb.py), so lanes, rings and decals sit as
before. New:
- B: open water between the islands, the deep ocean outside them (a soft radial blend whose radius is broken up by
  noise, so no ring shows), restrained broad variation.
- C: as B, plus richer depth (darker, bluer deep patches) and a restrained directional texture along the wind
  (long soft streaks, open water only). The sunset reflection itself is the sky in the water (Reflectance, in code),
  because only that follows the camera from every seat.

  blender -b islands/board/board_v5.blend --factory-startup --python islands/export_sea_q29_glb.py -- <out_dir>
Writes board_q29_sea.glb (SeaQ29B_1..4, SeaQ29C_1..4), board_q29_sea.json and a top view per variant (PNG).
"""
import bpy, bmesh, os, sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(A[0] if A else "roblox_export/board_q29")
os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(bpy.data.filepath)
man = json.load(open(os.path.join(HERE, "board-v5-manifest.json")))
isl = man["islands"]
items = list(isl.items()) if isinstance(isl, dict) else [(i["id"], i) for i in isl]
deps = bpy.context.evaluated_depsgraph_get()
col = bpy.data.collections.new("Q29")
bpy.context.scene.collection.children.link(col)
out, info = [], {"meshes": [], "variants": {}}

LIGHT = 0.24     # final linear / vertex linear under the Q28 light (measured ~0.25; a little brighter, trimmed by tint)
TARGET = {"deep": (16, 45, 58), "open": (22, 64, 77), "shelf": (36, 96, 94)}


def srgb_to_lin(c):
    c = np.asarray(c, dtype=np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def lin_to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def vnoise(x, y, seed):
    rng = np.random.default_rng(seed)
    g = rng.random((257, 257))
    xi = np.floor(x).astype(np.int64)
    yi = np.floor(y).astype(np.int64)
    xf, yf = x - xi, y - yi
    xi %= 256
    yi %= 256
    u = xf * xf * (3 - 2 * xf)
    v = yf * yf * (3 - 2 * yf)
    a, b = g[yi, xi], g[yi, xi + 1]
    c, d = g[yi + 1, xi], g[yi + 1, xi + 1]
    return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v


def fbm(x, y, octaves, seed):
    s, amp, tot, f = 0.0, 1.0, 0.0, 1.0
    for o in range(octaves):
        s = s + amp * vnoise(x * f, y * f, seed + o)
        tot += amp
        amp *= 0.5
        f *= 2
    return s / tot


# ---------------------------------------------------------------- land mask and distance from the coast (as Q24)
INNER, CELL, RES = 420.0, 12.0, 2.0
N = int(2 * INNER / RES)
mx = -INNER + (np.arange(N) + 0.5) * RES
my = -INNER + (np.arange(N) + 0.5) * RES
land = np.zeros((N, N), dtype=bool)
for iid, i in items:
    terr = bpy.data.objects[i["lod1"]["objects"][0]]
    ev = terr.evaluated_get(deps)
    mw = ev.matrix_world
    tm = ev.to_mesh()
    tree = BVHTree.FromPolygons([mw @ v.co for v in tm.vertices], [list(p.vertices) for p in tm.polygons])
    ev.to_mesh_clear()
    bb = [mw @ Vector(v) for v in terr.bound_box]
    c0 = max(0, int((min(v.x for v in bb) + INNER) / RES) - 1)
    c1 = min(N, int((max(v.x for v in bb) + INNER) / RES) + 2)
    r0 = max(0, int((min(v.y for v in bb) + INNER) / RES) - 1)
    r1 = min(N, int((max(v.y for v in bb) + INNER) / RES) + 2)
    for r in range(r0, r1):
        for c in range(c0, c1):
            hit = tree.ray_cast(Vector((mx[c], my[r], 60.0)), Vector((0, 0, -1)), 120.0)
            if hit[0] is not None and hit[0].z > 0.05:
                land[r, c] = True
INF = 1e9
d = np.where(land, 0.0, INF)
moves = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0), (-1, -1, 1.4142), (-1, 1, 1.4142), (1, -1, 1.4142), (1, 1, 1.4142)]
for it in range(70):
    p = np.pad(d, 1, constant_values=INF)
    nd = d.copy()
    for dr, dc, w in moves:
        nd = np.minimum(nd, p[1 + dr:1 + dr + N, 1 + dc:1 + dc + N] + w)
    if np.array_equal(nd, d):
        break
    d = nd
dist = np.minimum(d * RES, 400.0)


def coast_distance(x, y):
    fx = (x + INNER) / RES - 0.5
    fy = (y + INNER) / RES - 0.5
    inside = (fx >= 0) & (fx <= N - 1) & (fy >= 0) & (fy <= N - 1)
    fx = np.clip(fx, 0, N - 1.001)
    fy = np.clip(fy, 0, N - 1.001)
    x0 = np.floor(fx).astype(int)
    y0 = np.floor(fy).astype(int)
    tx, ty = fx - x0, fy - y0
    a, b = dist[y0, x0], dist[y0, x0 + 1]
    c, e = dist[y0 + 1, x0], dist[y0 + 1, x0 + 1]
    v = (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + e * tx) * ty
    return np.where(inside, v, 400.0)


# ---------------------------------------------------------------- the grid (identical to Q24)
fine = np.arange(-INNER, INNER + 0.01, CELL)
out_steps = np.array([480.0, 560.0, 660.0, 780.0, 900.0, 1024.0])
ax = np.concatenate([-out_steps[::-1], fine, out_steps])
X, Y = np.meshgrid(ax, ax)
D = coast_distance(X, Y)
R = np.sqrt(X * X + Y * Y)

# shelves and banks exactly as Q24, so the decals and the coasts still match
rn = fbm(X / 85.0 + 5.0, Y / 85.0 + 1.0, 4, 909)
reach = 18.0 + 70.0 * smoothstep(0.25, 0.8, rn)
shelf = (1.0 - smoothstep(3.0, reach, D)) ** 1.5
bank = smoothstep(0.58, 0.78, fbm(X / 70.0 + 9.0, Y / 70.0 + 4.0, 4, 313)) * (1.0 - smoothstep(30.0, 150.0, D))
shelf = np.clip(np.maximum(shelf, bank * 0.55), 0, 1)

broad = fbm(X / 260.0 + 3.1, Y / 260.0 + 7.7, 3, 501)
hue = fbm(X / 420.0 + 11.0, Y / 420.0 + 2.0, 2, 777)
# open water -> deep ocean: the radius where it turns is moved +-110 studs by noise, so no circle shows
rwob = (fbm(X / 300.0 + 1.7, Y / 300.0 + 8.3, 3, 4242) - 0.5) * 220.0
outer = smoothstep(380.0, 820.0, R + rwob) * smoothstep(40.0, 180.0, D)

vert = {k: srgb_to_lin(v) / LIGHT for k, v in TARGET.items()}   # vertex colours in linear light


def build(variant):
    open_c = vert["open"][None, None, :]
    deep_c = vert["deep"][None, None, :]
    base = open_c * (1 - outer[..., None]) + deep_c * outer[..., None]
    # a little bluer or greener in broad patches (restrained)
    tint_b = np.array([0.92, 0.98, 1.08])[None, None, :]
    tint_g = np.array([1.04, 1.05, 0.95])[None, None, :]
    h = (hue - 0.5)[..., None] * 2.0                       # -1..1
    base = base * (1 + np.clip(h, 0, 1) * (tint_g - 1) + np.clip(-h, 0, 1) * (tint_b - 1))
    if variant == "B":
        base = base * (0.93 + 0.14 * broad)[..., None]
    else:
        # richer depth: darker, bluer deep patches on a ~200-stud scale, stronger in the deep ocean
        trough = smoothstep(0.45, 0.75, fbm(X / 190.0 + 6.2, Y / 190.0 + 3.9, 3, 2601))
        k = trough * (0.35 + 0.65 * outer)
        base = base * (1 - 0.16 * k[..., None]) * (1 + np.array([-0.04, 0.0, 0.06])[None, None, :] * k[..., None])
        base = base * (0.89 + 0.22 * broad)[..., None]
        # restrained directional texture: long soft streaks along the wind (from about 35 degrees), open water only
        a = math.radians(35.0)
        u = X * math.cos(a) + Y * math.sin(a)
        v = -X * math.sin(a) + Y * math.cos(a)
        streak = fbm(u / 340.0 + 2.2, v / 46.0 + 5.1, 3, 8080) - 0.5
        base = base * (1 + 0.10 * streak * (1 - shelf))[..., None]
    colour = base * (1 - shelf[..., None]) + vert["shelf"][None, None, :] * shelf[..., None]
    return np.clip(colour, 0, 1)


def link(me, name):
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    out.append(ob)
    return ob


def record(ob):
    me = ob.data
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    c = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2))
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    entry = {"name": ob.name, "triangles": tris, "centre_roblox": [round(c.x, 3), round(c.z, 3), round(-c.y, 3)]}
    info["meshes"].append(entry)
    print("mesh", json.dumps(entry), flush=True)


n = len(ax)
half = n // 2
tiles = [(0, half, 0, half), (half, n - 1, 0, half), (0, half, half, n - 1), (half, n - 1, half, n - 1)]
for variant in ("B", "C"):
    colour = build(variant)
    vcol = lin_to_srgb(colour)                 # Roblox reads vertex colours as screen (sRGB) numbers (Q24 finding)
    info["variants"][variant] = {
        "vertex_srgb_range": [[int(round(float(vcol[..., i].min() * 255))), int(round(float(vcol[..., i].max() * 255)))] for i in range(3)],
        "clipped_fraction": float(np.mean(colour >= 0.999)),
    }
    for k, (c0, c1, r0, r1) in enumerate(tiles, start=1):
        bm = bmesh.new()
        vid = {}
        for r in range(r0, r1 + 1):
            for c in range(c0, c1 + 1):
                vid[(r, c)] = bm.verts.new((float(ax[c]), float(ax[r]), 0.0))
        bm.verts.index_update()
        for r in range(r0, r1):
            for c in range(c0, c1):
                f = bm.faces.new((vid[(r, c)], vid[(r, c + 1)], vid[(r + 1, c + 1)], vid[(r + 1, c)]))
                f.smooth = True
        bmesh.ops.triangulate(bm, faces=bm.faces[:])
        me = bpy.data.meshes.new(f"SeaQ29{variant}_{k}")
        bm.to_mesh(me)
        bm.free()
        attr = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
        me.color_attributes.active_color = attr
        if hasattr(me.color_attributes, "render_color_index"):
            me.color_attributes.render_color_index = me.color_attributes.active_color_index
        vals = []
        for r in range(r0, r1 + 1):
            for c in range(c0, c1 + 1):
                cc = vcol[r, c]
                vals.extend((float(cc[0]), float(cc[1]), float(cc[2]), 1.0))
        attr.data.foreach_set("color", vals)
        m = bpy.data.materials.new(f"SeaQ29{variant}{k}")
        m.use_nodes = True
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        vc = m.node_tree.nodes.new("ShaderNodeVertexColor")
        vc.layer_name = "Col"
        m.node_tree.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
        me.materials.append(m)
        record(link(me, f"SeaQ29{variant}_{k}"))
    # a top view of what the light should make of it (vertex x LIGHT), Roblox orientation, for the review
    img = bpy.data.images.new(f"sea_q29{variant}_top", n, n, alpha=False)
    px = np.ones((n, n, 4), dtype=np.float32)
    px[:, :, :3] = lin_to_srgb(colour * LIGHT)
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = os.path.join(OUT, f"sea_q29{variant}_top_expected.png")
    img.file_format = "PNG"
    img.save()

bpy.ops.object.select_all(action="DESELECT")
for ob in out:
    ob.select_set(True)
bpy.context.view_layer.objects.active = out[0]
props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
kw = dict(filepath=os.path.join(OUT, "board_q29_sea.glb"), export_format="GLB", use_selection=True, export_apply=True,
          export_yup=True, export_materials="EXPORT")
if "export_vertex_color" in props:
    kw["export_vertex_color"] = "ACTIVE"
if "export_colors" in props:
    kw["export_colors"] = True
if "export_all_vertex_colors" in props:
    kw["export_all_vertex_colors"] = False
bpy.ops.export_scene.gltf(**kw)
info["targets_final_srgb"] = TARGET
info["light"] = LIGHT
info["grid"] = {"inner": INNER, "cell": CELL, "vertices_per_axis": n}
json.dump(info, open(os.path.join(OUT, "board_q29_sea.json"), "w"), indent=1)
print("DONE", len(out), "objects", sum(m["triangles"] for m in info["meshes"]), "triangles", json.dumps(info["variants"]), flush=True)
