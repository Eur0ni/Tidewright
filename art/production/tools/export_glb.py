"""Reusable Roblox export for Tidewright art assets (buildings, props, lanterns): one .glb for Studio's Import 3D plus a
manifest of what the import must contain, with the checks earlier imports taught us (roblox-brain/lessons).

  blender -b <asset.blend> --factory-startup --python export_glb.py -- <out_dir> name=<AssetName>
          [objects=<prefix>,<prefix>] [scale=<studs per metre>] [pivot=bottom|origin] [turn=0|180]
          [maxtris=20000] [maxmap=1024] [jpeg=1] [verify=1]

What it does (on copies; the .blend is never saved):
- every visible mesh (ScalePlayer figures, cameras and lights left out; objects= keeps only names with those prefixes)
  is joined and split again BY MATERIAL: Import 3D makes one MeshPart per mesh and gives each one SurfaceAppearance,
  so one material per mesh (glb-pbr-import-makes-surfaceappearance).
- each part and its MESH DATA are named after the material without ".001" suffixes (Import 3D names MeshParts after
  the mesh data: glb-module-roots-and-mesh-names).
- metres become studs (default 5 / 1.75, the harbor kit's STUDS_PER_M: a 1.75 m person is 5 studs); the pivot goes to
  the bottom centre of the footprint (pivot=origin keeps the Blender origin).
- facing: Import 3D turns a model 180 degrees about up, so a front modelled at Blender -Y lands at Roblox -Z (the
  LookVector side) with no turn; turn=180 is for assets modelled facing +Y (glb-import-faces-backwards).
  Blender (x, y, z) -> Roblox (-x, z, y) in the manifest.
- checks, written to the manifest and printed: triangles per part (Roblox takes at most 20,000 per mesh), image maps
  bigger than 1024 px, materials with no image textures (procedural recipes import as one flat colour: bake first),
  and SAME-DEPTH OVERLAPS: faces of the asset lying in one plane and overlapping (black squares in Cycles bakes,
  z-fighting in Roblox: same-depth-faces-inside-a-mesh; the harbor windows had them until 3 Dec).
- verify=1 (default) imports the written .glb into an empty scene and compares parts, triangles and size.
"""
import bpy, bmesh, os, sys, json, math
from collections import defaultdict
from mathutils import Matrix, Vector

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(A[0] if A and "=" not in A[0] else "roblox_export")
OPT = dict(a.split("=", 1) for a in A if "=" in a)
NAME = OPT.get("name", os.path.splitext(os.path.basename(bpy.data.filepath))[0] or "Asset")
PREFIX = [p for p in OPT.get("objects", "").split(",") if p]
SCALE = float(OPT.get("scale", 5 / 1.75))
PIVOT = OPT.get("pivot", "bottom")
TURN = float(OPT.get("turn", 0))
MAXTRIS = int(OPT.get("maxtris", 20000))
MAXMAP = int(OPT.get("maxmap", 1024))
JPEG = OPT.get("jpeg", "1") == "1"
VERIFY = OPT.get("verify", "1") == "1"
DEBUG = OPT.get("debug", "0") == "1"                # print every visible overlap (metres, pivot frame)
os.makedirs(OUT, exist_ok=True)
warn = []


def base(name):
    s = name.rsplit(".", 1)
    return s[0] if len(s) == 2 and s[1].isdigit() else name


def rbx(v):
    return [round(-v[0], 4), round(v[2], 4), round(v[1], 4)]


# ------------------------------------------------------------------ gather and copy
src = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.visible_get() and not o.name.startswith("ScalePlayer")
       and (not PREFIX or any(o.name.startswith(p) for p in PREFIX))]
if not src:
    raise SystemExit("export_glb: no meshes to export")
work = bpy.data.collections.new("ExportWork")
bpy.context.scene.collection.children.link(work)
deps = bpy.context.evaluated_depsgraph_get()
copies = []
for o in src:
    me = bpy.data.meshes.new_from_object(o.evaluated_get(deps))     # modifiers applied, the original untouched
    me.transform(o.matrix_world)
    c = bpy.data.objects.new(o.name + "_x", me)
    for i, m in enumerate(o.data.materials):
        if i < len(me.materials):
            me.materials[i] = m
    work.objects.link(c)
    copies.append(c)
for o in bpy.context.view_layer.objects:
    o.select_set(False)
for c in copies:
    c.select_set(True)
bpy.context.view_layer.objects.active = copies[0]
if len(copies) > 1:
    bpy.ops.object.join()
whole = bpy.context.view_layer.objects.active

# ------------------------------------------------------------------ pivot, turn, scale (baked into the vertices)
pts = [v.co for v in whole.data.vertices]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
piv = Vector(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, lo.z)) if PIVOT == "bottom" else Vector((0, 0, 0))
M = Matrix.Scale(SCALE, 4) @ Matrix.Rotation(math.radians(TURN), 4, "Z") @ Matrix.Translation(-piv)
whole.data.transform(M)
whole.data.update()

# ------------------------------------------------------------------ same-depth overlaps (before splitting: across parts too)
bm = bmesh.new()
bm.from_mesh(whole.data)
bmesh.ops.triangulate(bm, faces=bm.faces[:])
planes = defaultdict(list)
for f in bm.faces:
    if f.calc_area() < 1e-6:
        continue
    n = f.normal
    k = (round(n.x, 2), round(n.y, 2), round(n.z, 2), round(n.dot(f.verts[0].co) / 0.002))   # 2 mm depth bins (studs)
    planes[k].append(f)


def tri2d(f, n):
    ax = max(range(3), key=lambda i: abs(n[i]))
    u, v = [i for i in range(3) if i != ax]
    return [(p.co[u], p.co[v]) for p in f.verts]


def overlap(a, b):
    """Two triangles in one plane overlap by more than a sliver (separating-axis test, shrunk 1%)."""
    for t in (a, b):
        for i in range(3):
            x0, y0 = t[i]
            x1, y1 = t[(i + 1) % 3]
            nx, ny = y1 - y0, x0 - x1
            pa = [nx * x + ny * y for x, y in a]
            pb = [nx * x + ny * y for x, y in b]
            gap = min(max(pa) - min(pb), max(pb) - min(pa))
            span = max(max(pa) - min(pa), max(pb) - min(pb), 1e-9)
            if gap <= 0.01 * span:
                return False
    return True


mat_names = [m.name if m else "None" for m in whole.data.materials]
hits = defaultdict(int)
where = defaultdict(list)
# An overlap buried inside another solid (a bar's end inside the frame, a face inside the glass slab) can never be seen.
# The asset is many closed pieces that overlap, so "inside" is tested piece by piece: a point is buried when it is
# inside any one loose piece by ray parity in three directions that agree. Down-facing faces on the base plane sit on
# the ground and are skipped too. Overlaps are judged at sample points inside BOTH triangles, not at their centres.
from mathutils.bvhtree import BVHTree
bm.verts.ensure_lookup_table()
bm.verts.index_update()
_parent = list(range(len(bm.verts)))


def _find(i):
    while _parent[i] != i:
        _parent[i] = _parent[_parent[i]]
        i = _parent[i]
    return i


for e in bm.edges:
    a, b = _find(e.verts[0].index), _find(e.verts[1].index)
    if a != b:
        _parent[a] = b
_groups = defaultdict(list)
for f in bm.faces:
    _groups[_find(f.verts[0].index)].append(f)
_pieces = []
for fs in _groups.values():
    vs = sorted({v.index for f in fs for v in f.verts})
    remap = {vi: k for k, vi in enumerate(vs)}
    co = [bm.verts[vi].co.copy() for vi in vs]
    lo_p = Vector([min(c[i] for c in co) for i in range(3)])
    hi_p = Vector([max(c[i] for c in co) for i in range(3)])
    _pieces.append((lo_p, hi_p, BVHTree.FromPolygons(co, [[remap[v.index] for v in f.verts] for f in fs])))
_DIRS = (Vector((0.577, 0.577, 0.577)), Vector((-0.6, 0.48, -0.64)), Vector((0.31, -0.84, 0.44)))


def _inside_piece(bvh, p):
    for d in _DIRS:
        n, o = 0, p.copy()
        for _ in range(64):
            hit = bvh.ray_cast(o, d)
            if hit[0] is None:
                break
            n += 1
            o = hit[0] + d * 1e-4
        if n % 2 == 0:
            return False
    return True


def buried(p):
    for lo_p, hi_p, bvh in _pieces:
        if all(lo_p[i] - 1e-4 <= p[i] <= hi_p[i] + 1e-4 for i in range(3)) and _inside_piece(bvh, p):
            return True
    return False


def _in_tri2(p, t):
    (x0, y0), (x1, y1), (x2, y2) = t
    d = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    if abs(d) < 1e-12:
        return False
    a = ((y1 - y2) * (p[0] - x2) + (x2 - x1) * (p[1] - y2)) / d
    b = ((y2 - y0) * (p[0] - x2) + (x0 - x2) * (p[1] - y2)) / d
    return a > 0.02 and b > 0.02 and 1 - a - b > 0.02


def visible_overlap(fa, ta, tb):
    """True when some point inside both triangles has open space in front of it."""
    if fa.normal.z < -0.99 and abs(fa.verts[0].co.z) < 0.01:
        return None                                                        # on the base plane, against the ground
    va = [v.co for v in fa.verts]
    for i in range(1, 8):
        for j in range(1, 8 - i):
            a, b = i / 8, j / 8
            p2 = tuple(ta[0][k] * a + ta[1][k] * b + ta[2][k] * (1 - a - b) for k in range(2))
            if not _in_tri2(p2, tb):
                continue
            p = va[0] * a + va[1] * b + va[2] * (1 - a - b)
            if not buried(p + fa.normal * 0.003):
                return p
    return None
for k, fs in planes.items():
    if len(fs) < 2:
        continue
    t2 = []
    for f in fs:
        t = tri2d(f, k[:3])                                                # one projection per plane, not per face
        t2.append((min(x for x, _ in t), max(x for x, _ in t), min(y for _, y in t), max(y for _, y in t), f, t))
    t2.sort(key=lambda e: e[0])                                            # sweep along u: only nearby triangles meet
    for i in range(len(t2)):
        ax0, ax1, ay0, ay1, fa, ta = t2[i]
        for j in range(i + 1, len(t2)):
            bx0, bx1, by0, by1, fb, tb = t2[j]
            if bx0 >= ax1:
                break
            if by0 >= ay1 or by1 <= ay0:
                continue
            if len({v.index for v in fa.verts} & {v.index for v in fb.verts}) >= 2:
                continue                                                   # neighbours in one surface
            if overlap(ta, tb):
                c = visible_overlap(fa, ta, tb)
                if c is None:
                    continue
                pair = tuple(sorted((base(mat_names[fa.material_index]), base(mat_names[fb.material_index]))))
                hits[pair] += 1
                if len(where[pair]) < 3:
                    where[pair].append(rbx(c))
                if DEBUG:
                    ext = lambda f: [[round(min(v.co[i] for v in f.verts) / SCALE, 3) for i in range(3)], [round(max(v.co[i] for v in f.verts) / SCALE, 3) for i in range(3)]]
                    print("DEBUG %s/%s n=%s A=%s B=%s" % (pair[0], pair[1], tuple(round(x, 2) for x in fa.normal), ext(fa), ext(fb)))
bm.free()
manifest_overlaps = []
for (a, b), n in sorted(hits.items(), key=lambda kv: -kv[1]):
    warn.append("same-depth overlap (visible): %d triangle pairs between %s and %s, e.g. at %s studs" % (n, a, b, where[(a, b)][0]))
    manifest_overlaps.append({"pair": [a, b], "triangle_pairs": n, "examples_studs": where[(a, b)]})

# ------------------------------------------------------------------ one mesh per material
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.separate(type="MATERIAL")
bpy.ops.object.mode_set(mode="OBJECT")
parts = [o for o in work.objects if o.type == "MESH" and len(o.data.polygons)]
for o in [o for o in work.objects if o.type == "MESH" and not len(o.data.polygons)]:
    bpy.data.objects.remove(o, do_unlink=True)
used_names = set()
manifest = {"name": NAME, "source": os.path.basename(bpy.data.filepath), "studs_per_metre": round(SCALE, 6),
            "pivot": PIVOT, "turn_deg": TURN, "frame": "Roblox studs: Blender (x, y, z) -> (-x, z, y) from the pivot",
            "parts": {}, "same_depth_overlaps": manifest_overlaps}
for o in parts:
    idx = {p.material_index for p in o.data.polygons}
    mat = o.material_slots[next(iter(idx))].material
    o.data.materials.clear()
    o.data.materials.append(mat)
    o.data.polygons.foreach_set("material_index", [0] * len(o.data.polygons))
    nm = base(mat.name) if mat else "Part"
    k, n2 = 2, nm
    while n2 in used_names:
        n2 = "%s%d" % (nm, k)
        k += 1
    used_names.add(n2)
    o.name = n2
    o.data.name = n2                      # Import 3D names the MeshPart after this
    tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
    vs = [v.co for v in o.data.vertices]
    a = Vector([min(v[i] for v in vs) for i in range(3)])
    b = Vector([max(v[i] for v in vs) for i in range(3)])
    info = {"tris": tris, "material": mat.name if mat else None, "centre": rbx((a + b) / 2),
            "size": [round(b.x - a.x, 3), round(b.z - a.z, 3), round(b.y - a.y, 3)]}
    if tris > MAXTRIS:
        warn.append("%s: %d triangles, over Roblox's %d per mesh: split it" % (n2, tris, MAXTRIS))
    imgs = [n.image for n in (mat.node_tree.nodes if mat and mat.use_nodes else []) if n.type == "TEX_IMAGE" and n.image]
    info["maps"] = sorted({"%s %dx%d" % (i.name, i.size[0], i.size[1]) for i in imgs})
    for i in imgs:
        if max(i.size) > MAXMAP:
            warn.append("%s: map %s is %dx%d, over %d px (Roblox scales it down; bake at %d)" % (n2, i.name, i.size[0], i.size[1], MAXMAP, MAXMAP))
    if mat and not imgs:
        info["procedural"] = True
    manifest["parts"][n2] = info
proc = sorted(n for n, i in manifest["parts"].items() if i.get("procedural"))
if proc:
    warn.append("procedural materials (no image maps: they import as one flat colour, bake them first): " + ", ".join(proc))
manifest["triangles"] = sum(i["tris"] for i in manifest["parts"].values())
manifest["size"] = [round((hi.x - lo.x) * SCALE, 3), round((hi.z - lo.z) * SCALE, 3), round((hi.y - lo.y) * SCALE, 3)]

# ------------------------------------------------------------------ export
for o in bpy.context.view_layer.objects:
    o.select_set(False)
for o in parts:
    o.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
path = os.path.join(OUT, NAME + ".glb")
kw = dict(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
          export_materials="EXPORT", export_cameras=False, export_lights=False, export_animations=False, export_extras=False)
if JPEG:
    kw.update(export_image_format="JPEG", export_jpeg_quality=90)
try:
    bpy.ops.export_scene.gltf(**kw)
except TypeError:
    kw.pop("export_jpeg_quality", None)
    bpy.ops.export_scene.gltf(**kw)
manifest["file_mb"] = round(os.path.getsize(path) / 1e6, 3)

# ------------------------------------------------------------------ verify: read the .glb back
if VERIFY:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    back = {}
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            back[base(o.data.name)] = back.get(base(o.data.name), 0) + sum(len(p.vertices) - 2 for p in o.data.polygons)
    miss = sorted(set(manifest["parts"]) - set(back))
    extra = sorted(set(back) - set(manifest["parts"]))
    bad = sorted(n for n in back if n in manifest["parts"] and back[n] != manifest["parts"][n]["tris"])
    manifest["verify"] = {"parts_read_back": len(back), "missing": miss, "extra": extra, "triangle_mismatch": bad}
    if miss or extra or bad:
        warn.append("verify: read-back differs (missing %s, extra %s, triangles %s)" % (miss, extra, bad))
manifest["warnings"] = warn
with open(os.path.join(OUT, NAME + "-manifest.json"), "w", encoding="utf-8") as fh:
    json.dump(manifest, fh, indent=1)
print("EXPORTED %s: %d parts, %d triangles, %.2f MB, size %s studs" % (NAME, len(manifest["parts"]), manifest["triangles"], manifest["file_mb"], manifest["size"]))
for w in warn:
    print("WARN", w)
