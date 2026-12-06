"""Board sea and lanes for Roblox (Q24): cheaper and closer to the art pack than the Q23 sea layers.

Why (Studio evidence, Q23, art/production/INTEGRATION-AUDIT.md section 6): the Q23 sea was one flat colour plus
see-through Texture layers over the 2048-stud water part. Each layer cost about 1.3 ms render GPU (Intel HD 520) and
a visible one streaked at grazing angles; the shallow tint stopped a few studs off each coast, so the open sea had no
depth. The owners (Q24): three blended regions (deep ocean, lighter coastal shelves following the coast, shallows and
foam), no repeating stripes, no extra full-screen layers; thinner lane dashes.

What this writes (one .glb, meshes only, no pictures, for one Import 3D):
- SeaQ24_1..4: the sea as four tiles of one graded grid (12-stud cells over the board, long cells out to +-1024),
  OPAQUE, its colour in the vertex colours (no texture, no layer): deep blue-green with broad soft variation, lighter
  coastal shelves that follow each island's real coast (distance from the LOD1 terrain at the waterline, its reach
  broken up by noise so no shelf is a circle). The Q23 shallow and foam pictures stay on top, unchanged.
- BoardLanes_far / _mid / _near: the 45 lanes as flat dashes (3.0 long every 6.0, from 1.5 studs outside a ring to 1.5
  outside the other), the same dash positions in all three, widths 1.3 / 0.9 / 0.55: the game swaps them by camera
  distance, so the lanes stay readable on a phone at full zoom and thin up close.

  blender -b islands/board/board_v5.blend --factory-startup --python islands/export_board_q24_glb.py -- <out_dir>
Writes board_q24.glb and board_q24.json (every mesh: triangles, the centre of its vertex box in Roblox axes, which is
where Import 3D puts the MeshPart; and the colours used). The .blend is never saved.
"""
import bpy, bmesh, os, sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(A[0] if A and "=" not in A[0] and A[0] != "sea-only" else "roblox_export/board_q24")
SEA_ONLY = "sea-only" in A   # only the four sea tiles, in board_q24_sea.glb (a colour fix after the first import)
OPT = dict(a.split("=", 1) for a in A if "=" in a)
os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(bpy.data.filepath)
man = json.load(open(os.path.join(HERE, "board-v5-manifest.json")))
isl = man["islands"]
items = list(isl.items()) if isinstance(isl, dict) else [(i["id"], i) for i in isl]
SIZE = {"home": 22, "great": 19, "cove": 14, "reef": 13}
deps = bpy.context.evaluated_depsgraph_get()
col = bpy.data.collections.new("Q24")
bpy.context.scene.collection.children.link(col)
out, info = [], {"meshes": [], "colours": {}}

# colours (sRGB 0-255). Encoded x ENCODE into the vertex colours so the part colour (default ENCODE_TINT) can push the
# whole sea lighter or darker in Studio without a new export.
DEEP_A = (19, 47, 54)      # the open sea (board v5 render: #14333a .. #1b3e41)
DEEP_BLUE = (15, 40, 52)   # broad patches, a little bluer
DEEP_GREEN = (24, 56, 55)  # broad patches, a little greener
SHELF = (38, 86, 85)       # the coastal shelf, under the Q23 shallow tint
ENCODE = 1.3
info["colours"] = {"deep": DEEP_A, "deep_blue": DEEP_BLUE, "deep_green": DEEP_GREEN, "shelf": SHELF, "encode": ENCODE,
                   "part_colour_for_true_colours": [round(255 / ENCODE)] * 3}


def srgb_to_lin(c):
    c = np.asarray(c, dtype=np.float64) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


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


def link(me, name):
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    out.append(ob)
    return ob


def record(ob, extra=None):
    me = ob.data
    xs = [v.co.x for v in me.vertices]
    ys = [v.co.y for v in me.vertices]
    zs = [v.co.z for v in me.vertices]
    c = Vector(((min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2, (min(zs) + max(zs)) / 2))
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    entry = {"name": ob.name, "triangles": tris, "centre_roblox": [round(c.x, 3), round(c.z, 3), round(-c.y, 3)],
             "size_roblox": [round(max(xs) - min(xs), 3), round(max(zs) - min(zs), 3), round(max(ys) - min(ys), 3)]}
    if extra:
        entry.update(extra)
    info["meshes"].append(entry)
    print("mesh", json.dumps(entry), flush=True)


# ---------------------------------------------------------------- land mask and distance from the coast
INNER = 420.0          # the fine grid covers +-INNER studs (islands reach ~330, shelves ~70 more)
CELL = 12.0
RES = 2.0              # land mask resolution (studs per pixel)
N = int(2 * INNER / RES)
mx = -INNER + (np.arange(N) + 0.5) * RES   # Blender x
my = -INNER + (np.arange(N) + 0.5) * RES   # Blender y
land = np.zeros((N, N), dtype=bool)        # [row = y, col = x]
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
    n = 0
    for r in range(r0, r1):
        for c in range(c0, c1):
            hit = tree.ray_cast(Vector((mx[c], my[r], 60.0)), Vector((0, 0, -1)), 120.0)
            if hit[0] is not None and hit[0].z > 0.05:
                land[r, c] = True
                n += 1
    print("land", iid, n, flush=True)

INF = 1e9
d = np.where(land, 0.0, INF)
moves = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0), (-1, -1, 1.4142), (-1, 1, 1.4142), (1, -1, 1.4142), (1, 1, 1.4142)]
for it in range(70):                       # 70 px = 140 studs: far enough for every shelf
    p = np.pad(d, 1, constant_values=INF)
    nd = d.copy()
    for dr, dc, w in moves:
        nd = np.minimum(nd, p[1 + dr:1 + dr + N, 1 + dc:1 + dc + N] + w)
    if np.array_equal(nd, d):
        break
    d = nd
dist = np.minimum(d * RES, 400.0)


def coast_distance(x, y):
    """bilinear lookup of the distance field (studs) at Blender points; outside the mask: far"""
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


# ---------------------------------------------------------------- the sea grid
def axis():
    fine = np.arange(-INNER, INNER + 0.01, CELL)
    out_steps = np.array([480.0, 560.0, 660.0, 780.0, 900.0, 1024.0])
    return np.concatenate([-out_steps[::-1], fine, out_steps])


ax = axis()
X, Y = np.meshgrid(ax, ax)                 # Blender x, y
D = coast_distance(X, Y)
broad = fbm(X / 260.0 + 3.1, Y / 260.0 + 7.7, 3, 501)           # soft patches a few hundred studs across
hue = fbm(X / 420.0 + 11.0, Y / 420.0 + 2.0, 2, 777)
rn = fbm(X / 85.0 + 5.0, Y / 85.0 + 1.0, 4, 909)
reach = 18.0 + 70.0 * smoothstep(0.25, 0.8, rn)                 # the shelf reaches 18-88 studs out, not a circle
shelf = 1.0 - smoothstep(3.0, reach, D)
shelf = shelf ** 1.5
# loose banks: irregular patches of lighter water within ~150 studs of land (reef chains, sandbanks between islands)
bank = smoothstep(0.58, 0.78, fbm(X / 70.0 + 9.0, Y / 70.0 + 4.0, 4, 313)) * (1.0 - smoothstep(30.0, 150.0, D))
shelf = np.clip(np.maximum(shelf, bank * 0.55), 0, 1)

lin = lambda c: srgb_to_lin(c)
deep = (lin(DEEP_A)[None, None, :] * (1 - np.abs(hue - 0.5)[..., None])
        + np.where((hue > 0.5)[..., None], lin(DEEP_GREEN), lin(DEEP_BLUE))[...] * np.abs(hue - 0.5)[..., None])
deep = deep * (0.86 + 0.28 * broad)[..., None]
colour = deep * (1 - shelf[..., None]) + lin(SHELF)[None, None, :] * shelf[..., None]
colour = np.clip(colour * ENCODE ** 2.2, 0, 1)                  # ENCODE in sRGB terms
# Roblox draws a mesh's vertex colours as screen (sRGB) colours, not linear ones (Studio Play, 6 Dec: the first import,
# written linear, came out nearly black). The colours are mixed in linear light above and written as sRGB numbers.
vcol = np.where(colour <= 0.0031308, colour * 12.92, 1.055 * np.power(colour, 1 / 2.4) - 0.055)

n = len(ax)
half = n // 2
tiles = [(0, half, 0, half), (half, n - 1, 0, half), (0, half, half, n - 1), (half, n - 1, half, n - 1)]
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
    me = bpy.data.meshes.new(f"SeaQ24_{k}")
    bm.to_mesh(me)
    bm.free()
    attr = me.color_attributes.new("Col", "FLOAT_COLOR", "POINT")
    me.color_attributes.active_color = attr
    if hasattr(me.color_attributes, "render_color_index"):
        me.color_attributes.render_color_index = me.color_attributes.active_color_index
    keys = sorted(vid.keys(), key=lambda rc: vid[rc].index) if False else None
    # bmesh vertex order = creation order: rows r0..r1, cols c0..c1
    vals = []
    for r in range(r0, r1 + 1):
        for c in range(c0, c1 + 1):
            cc = vcol[r, c]
            vals.extend((cc[0], cc[1], cc[2], 1.0))
    attr.data.foreach_set("color", vals)
    m = bpy.data.materials.new(f"Sea{k}")
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    vc = m.node_tree.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Col"
    m.node_tree.links.new(vc.outputs["Color"], bsdf.inputs["Base Color"])
    me.materials.append(m)
    ob = link(me, f"SeaQ24_{k}")
    record(ob)

# ---------------------------------------------------------------- lanes
def wrap(k):
    return (k - 1) % 6 + 1


LANES = []
for k in range(1, 7):
    LANES += [(f"H{k}", f"R{k}"), (f"H{k}", f"C{k}"), (f"H{k}", f"C{wrap(k - 1)}"), (f"R{k}", f"C{k}"),
              (f"R{k}", f"C{wrap(k - 1)}"), (f"R{k}", f"R{wrap(k + 1)}")]
for g in range(1, 4):
    LANES += [(f"G{g}", f"R{2 * g - 1}"), (f"G{g}", f"R{2 * g}"), (f"G{g}", f"G{g % 3 + 1}")]
assert len(LANES) == 45, len(LANES)
pos = {iid: (i["blender"][0], i["blender"][1], SIZE[i["kind"]] * 1.12 + 3.0) for iid, i in items}
DASH, PERIOD = 3.0, 6.0
WIDTHS = {"far": 1.3, "mid": 0.9, "near": 0.55}
for tag, width in WIDTHS.items():
    bm = bmesh.new()
    dashes = 0
    for a, b in LANES:
        ax_, ay_, ar = pos[a]
        bx_, by_, br = pos[b]
        dx, dy = bx_ - ax_, by_ - ay_
        L = math.hypot(dx, dy)
        ux, uy = dx / L, dy / L
        nx, ny = -uy * width / 2, ux * width / 2
        s0, s1 = ar + 1.5, L - (br + 1.5)
        span = s1 - s0
        count = int((span + (PERIOD - DASH)) // PERIOD)
        lead = (span - (count * PERIOD - (PERIOD - DASH))) / 2
        for j in range(count):
            t0 = s0 + lead + j * PERIOD
            t1 = t0 + DASH
            p0 = (ax_ + ux * t0, ay_ + uy * t0)
            p1 = (ax_ + ux * t1, ay_ + uy * t1)
            vs = [bm.verts.new((p0[0] - nx, p0[1] - ny, 0)), bm.verts.new((p1[0] - nx, p1[1] - ny, 0)),
                  bm.verts.new((p1[0] + nx, p1[1] + ny, 0)), bm.verts.new((p0[0] + nx, p0[1] + ny, 0))]
            bm.faces.new(vs)
            dashes += 1
    me = bpy.data.meshes.new(f"BoardLanes_{tag}")
    bm.to_mesh(me)
    bm.free()
    m = bpy.data.materials.new(f"Lane_{tag}")
    me.materials.append(m)
    ob = link(me, f"BoardLanes_{tag}")
    record(ob, {"width": width, "dash": DASH, "period": PERIOD, "dashes": dashes})

bpy.ops.object.select_all(action="DESELECT")
chosen = [ob for ob in out if (not SEA_ONLY) or ob.name.startswith("SeaQ24")]
for ob in chosen:
    ob.select_set(True)
bpy.context.view_layer.objects.active = chosen[0]
props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
kw = dict(filepath=os.path.join(OUT, "board_q24_sea.glb" if SEA_ONLY else "board_q24.glb"), export_format="GLB", use_selection=True, export_apply=True,
          export_yup=True, export_materials="EXPORT")
if "export_vertex_color" in props:
    kw["export_vertex_color"] = "ACTIVE"
if "export_colors" in props:
    kw["export_colors"] = True
if "export_all_vertex_colors" in props:
    kw["export_all_vertex_colors"] = False
bpy.ops.export_scene.gltf(**kw)

# a top view of the sea colours for the review (Roblox orientation: +X right, -Z up = Blender +Y up)
img = bpy.data.images.new("sea_q24_top", n, n, alpha=False)
px = np.ones((n, n, 4), dtype=np.float32)
linc = np.clip(colour / (ENCODE ** 2.2), 0, 1)
px[:, :, :3] = np.where(linc <= 0.0031308, linc * 12.92, 1.055 * linc ** (1 / 2.4) - 0.055)   # sRGB for the PNG
img.pixels.foreach_set(px.ravel())
img.filepath_raw = os.path.join(OUT, "sea_q24_top.png")
img.file_format = "PNG"
img.save()
info["grid"] = {"inner": INNER, "cell": CELL, "vertices_per_axis": n}
info["vertex_colours"] = "sRGB numbers (Roblox reads them as screen colours)"
json.dump(info, open(os.path.join(OUT, "board_q24_sea.json" if SEA_ONLY else "board_q24.json"), "w"), indent=1)
print("DONE", len(out), "objects", sum(m["triangles"] for m in info["meshes"]), "triangles", flush=True)
