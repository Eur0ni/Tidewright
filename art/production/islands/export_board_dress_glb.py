"""Board dressing for Roblox (Q23 audit): what the approved board v5 renders show around the islands and that the
development build drew differently or not at all. One .glb for one Import 3D:
- BoardLanes: the approved lane mesh itself (board v5 "Lanes": 3.5-stud dashes every 6 studs, 1.6 wide, from 1.5
  studs outside one ring to 1.5 studs outside the other; all 45 lanes in one mesh);
- Ring_<kind>_owned / Ring_<kind>_free: the approved ownership rings (a torus at the ring radius, tube 0.7 when owned,
  0.45 when free; 48 x 8 faces, smooth), one per island kind, centred at the origin (the game places and tints them);
- Torus_thin / Torus_fine: unit rings (radius 10, tube 0.12 / 0.07) for the selection prototype;
- Card_<image>: one small square per picture, only to upload the pictures (the game uses their image ids):
  Shallow_<id> (256 px) and Foam_<id> (512 px) for every island: white, the picture's alpha is the approved sea
  shader's shallow-water tint and shore foam (board_materials_v4.sea: shallow within ~9 studs of the land, lace foam
  within ~1.5) computed from the island's LOD1 terrain; Sea_mottle (512, tiles every 512 studs) and Sea_swell (512,
  tiles every 128 studs): seamless, white with alpha, the sea's slow colour drift and long swell.
Each island picture covers a square of side 2 x (ring + 8) studs centred on the island, in Roblox axes: the picture's
left edge is -X, its top edge is -Z (Roblox), as a Decal on a part's Top face shows it.

  blender -b islands/board/board_v5.blend --factory-startup --python islands/export_board_dress_glb.py -- <out_dir>
Writes board_dress.glb, board_dress.json (names, island squares) and png/ (every picture) into out_dir.
"""
import bpy, bmesh, os, sys, json, math
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(A[0] if A and "=" not in A[0] else "roblox_export/board_dress")
PNG = os.path.join(OUT, "png")
os.makedirs(PNG, exist_ok=True)
HERE = os.path.dirname(bpy.data.filepath)
man = json.load(open(os.path.join(HERE, "board-v5-manifest.json")))
isl = man["islands"]
items = list(isl.items()) if isinstance(isl, dict) else [(i["id"], i) for i in isl]
SIZE = {"home": 22, "great": 19, "cove": 14, "reef": 13}
deps = bpy.context.evaluated_depsgraph_get()
col = bpy.data.collections.new("Dress")
bpy.context.scene.collection.children.link(col)
plain = bpy.data.materials.new("Dress")
out, info = [], {"islands": {}, "meshes": [], "pictures": []}


def link(me, name):
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    out.append(ob)
    return ob


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def vnoise(x, y, seed, px=None, py=None):
    rng = np.random.default_rng(seed)
    nx, ny = px or 256, py or 256
    g = rng.random((ny + 1, nx + 1))
    g[ny, :] = g[0, :]
    g[:, nx] = g[:, 0]
    xi = np.floor(x).astype(np.int64)
    yi = np.floor(y).astype(np.int64)
    xf, yf = x - xi, y - yi
    xi %= nx
    yi %= ny
    u = xf * xf * (3 - 2 * xf)
    v = yf * yf * (3 - 2 * yf)
    a, b = g[yi, xi], g[yi, xi + 1]
    c, d = g[yi + 1, xi], g[yi + 1, xi + 1]
    return (a * (1 - u) + b * u) * (1 - v) + (c * (1 - u) + d * u) * v


def fbm(x, y, octaves, seed, px=None, py=None):
    s, amp, tot, f = 0.0, 1.0, 0.0, 1.0
    for o in range(octaves):
        s = s + amp * vnoise(x * f, y * f, seed + o, px * int(f) if px else None, py * int(f) if py else None)
        tot += amp
        amp *= 0.5
        f *= 2
    return s / tot


def save_png(name, alpha, size):
    """alpha: (H, W) array, row 0 = Blender's bottom row; written white with that alpha."""
    img = bpy.data.images.new(name, size, size, alpha=True)
    px = np.ones((size, size, 4), dtype=np.float32)
    px[:, :, 3] = np.clip(alpha, 0, 1)
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = os.path.join(PNG, name + ".png")
    img.file_format = "PNG"
    img.save()
    info["pictures"].append(name)
    return img


def card(name, img, k):
    """a 4-stud square carrying one picture (for the upload only)"""
    bm = bmesh.new()
    x0 = (k % 12) * 5.0
    y0 = 600 + (k // 12) * 5.0
    vs = [bm.verts.new((x0 + dx, y0 + dy, 0)) for dx, dy in ((0, 0), (4, 0), (4, 4), (0, 4))]
    f = bm.faces.new(vs)
    uv = bm.loops.layers.uv.new("UVMap")
    for loop, (u, v) in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        loop[uv].uv = (u, v)
    me = bpy.data.meshes.new("Card_" + name)
    bm.to_mesh(me)
    bm.free()
    m = bpy.data.materials.new("Pic_" + name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    t = m.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = img
    m.node_tree.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    m.node_tree.links.new(t.outputs["Alpha"], bsdf.inputs["Alpha"])
    if hasattr(m, "blend_method"):
        m.blend_method = "BLEND"
    me.materials.append(m)
    link(me, "Card_" + name)


def torus(name, R, r, nu=48, nv=8):
    bm = bmesh.new()
    rings = []
    for i in range(nu):
        a = 2 * math.pi * i / nu
        ring = []
        for j in range(nv):
            b = 2 * math.pi * j / nv
            rr = R + r * math.cos(b)
            ring.append(bm.verts.new((rr * math.cos(a), rr * math.sin(a), r * math.sin(b))))
        rings.append(ring)
    for i in range(nu):
        for j in range(nv):
            f = bm.faces.new((rings[i][j], rings[(i + 1) % nu][j], rings[(i + 1) % nu][(j + 1) % nv], rings[i][(j + 1) % nv]))
            f.smooth = True
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(plain)
    link(me, name)
    info["meshes"].append({"name": name, "radius": R, "tube": r})


# ---- lanes: the approved mesh
lanes = bpy.data.objects.get("Lanes")
if lanes is None:
    raise SystemExit("board_v5.blend has no Lanes object")
me = bpy.data.meshes.new_from_object(lanes.evaluated_get(deps), depsgraph=deps)
me.materials.clear()
me.materials.append(plain)
lob = link(me, "BoardLanes")
lob.matrix_world = lanes.matrix_world.copy()
info["meshes"].append({"name": "BoardLanes", "faces": len(me.polygons)})

# ---- rings
for kind, s in SIZE.items():
    R = s * 1.12 + 3.0
    torus(f"Ring_{kind}_owned", R, 0.7)
    torus(f"Ring_{kind}_free", R, 0.45)
torus("Torus_thin", 10.0, 0.12)
torus("Torus_fine", 10.0, 0.07)

# ---- island pictures
k = 0
for iid, i in items:
    ring = SIZE[i["kind"]] * 1.12 + 3.0
    side = 2 * (ring + 8.0)
    cx, cy = i["blender"][0], i["blender"][1]
    terr = bpy.data.objects[i["lod1"]["objects"][0]]
    ev = terr.evaluated_get(deps)
    mw = ev.matrix_world
    tm = ev.to_mesh()
    tree = BVHTree.FromPolygons([mw @ v.co for v in tm.vertices], [list(p.vertices) for p in tm.polygons])
    ev.to_mesh_clear()
    W = 512
    step = side / W
    xs = cx - side / 2 + (np.arange(W) + 0.5) * step
    ys = cy - side / 2 + (np.arange(W) + 0.5) * step
    land = np.zeros((W, W), dtype=bool)
    bb = [mw @ Vector(v) for v in terr.bound_box]
    c0 = max(0, int((min(v.x for v in bb) - xs[0]) / step) - 2)
    c1 = min(W, int((max(v.x for v in bb) - xs[0]) / step) + 3)
    r0 = max(0, int((min(v.y for v in bb) - ys[0]) / step) - 2)
    r1 = min(W, int((max(v.y for v in bb) - ys[0]) / step) + 3)
    for r in range(r0, r1):
        by = ys[r]
        for c in range(c0, c1):
            hit = tree.ray_cast(Vector((xs[c], by, 60.0)), Vector((0, 0, -1)), 120.0)
            if hit[0] is not None and hit[0].z > 0.05:
                land[r, c] = True
    INF = 1e9
    d = np.where(land, 0.0, INF)
    pad_moves = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
                 (-1, -1, 1.4142), (-1, 1, 1.4142), (1, -1, 1.4142), (1, 1, 1.4142)]
    for it in range(160):
        p = np.pad(d, 1, constant_values=INF)
        nd = d.copy()
        for dr, dc, w in pad_moves:
            nd = np.minimum(nd, p[1 + dr:1 + dr + W, 1 + dc:1 + dc + W] + w)
        if np.array_equal(nd, d):
            break
        d = nd
    dist = d * step                                    # studs from the nearest land
    X, Y = np.meshgrid(xs, ys)
    breakup = fbm(X * 0.08, Y * 0.08, 3, 11)
    ext = 5.5 + 5.0 * breakup                          # the shallows reach 5.5-10.5 studs out
    shallow = np.clip(1 - dist / ext, 0, 1) ** 1.6
    shallow[land] = 1.0
    near = np.clip(1 - dist / 1.5, 0, 1)
    lace = smoothstep(0.42, 0.68, fbm(X * 0.75, Y * 0.75, 4, 23))
    swash = np.exp(-((dist - 2.6) / 0.7) ** 2) * smoothstep(0.5, 0.78, fbm(X * 0.45, Y * 0.45, 3, 31)) * 0.55
    foam = np.clip(near ** 1.4 * (0.4 + 0.6 * lace) + swash, 0, 1)
    foam[land] = 0.0                                   # under the island: nothing (no white bleeding into far mipmaps)
    sh = shallow.reshape(W // 2, 2, W // 2, 2).mean(axis=(1, 3))   # 256 px is plenty for a soft tint
    save_png(f"Shallow_{iid}", sh, W // 2)
    save_png(f"Foam_{iid}", foam, W)
    card(f"Shallow_{iid}", bpy.data.images[f"Shallow_{iid}"], k)
    card(f"Foam_{iid}", bpy.data.images[f"Foam_{iid}"], k + 1)
    k += 2
    info["islands"][iid] = {"centre_roblox": [cx, -cy], "side": round(side, 3), "ring": round(ring, 2),
                            "land_pixels": int(land.sum())}
    print("pictures", iid, "land px", int(land.sum()), flush=True)

# ---- sea pictures (seamless)
S = 512
g = (np.arange(S) + 0.5) / S
X, Y = np.meshgrid(g, g)
mott = fbm(X * 6, Y * 6, 4, 101, px=6, py=6)            # ~6 soft patches across a 512-stud tile
mott = smoothstep(0.35, 0.75, mott) * 0.9
save_png("Sea_mottle", mott, S)
swell = fbm(X * 4, Y * 24, 3, 202, px=4, py=24)       # long crests across the tile (4 x 24 lattice, seamless)
swell = smoothstep(0.45, 0.8, swell) * 0.8
save_png("Sea_swell", swell, S)
card("Sea_mottle", bpy.data.images["Sea_mottle"], k)
card("Sea_swell", bpy.data.images["Sea_swell"], k + 1)

bpy.ops.object.select_all(action="DESELECT")
for ob in out:
    ob.select_set(True)
bpy.context.view_layer.objects.active = out[0]
props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
kw = dict(filepath=os.path.join(OUT, "board_dress.glb"), export_format="GLB", use_selection=True, export_apply=True,
          export_yup=True, export_materials="EXPORT")
if "export_image_format" in props:
    kw["export_image_format"] = "AUTO"
bpy.ops.export_scene.gltf(**kw)
json.dump(info, open(os.path.join(OUT, "board_dress.json"), "w"), indent=1)
print("DONE", len(out), "objects,", len(info["pictures"]), "pictures", flush=True)
