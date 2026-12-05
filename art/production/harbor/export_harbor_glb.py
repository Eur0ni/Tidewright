"""Q22 Stage A: the approved spawn harbor (layout B, look v2) for Studio's Import 3D, plus a manifest for the builder.

  blender -b composed/B/harbor_B_vegopt2.blend --factory-startup --python export_harbor_glb.py -- <out_dir>
          [only=buildings|town]

Writes (into <out_dir>):
- harbor_buildings.glb: the nine buildings as their BAKED game versions (<b>/<b>_baked.blend, the shared texture sets),
  LOD0 and LOD1, placed where the layout put them (dress_layout's transform). One mesh per building, LOD and set,
  named <Building>_<LOD>_<SET> (Import 3D names MeshParts after the mesh). ONE material per set for the whole file, the
  colour map straight into Base Color (the house's tint is left out: it goes to SurfaceAppearance.Color in the game),
  so every texture is uploaded once.
- harbor_town.glb: quay, ground, paving, props, places (table, canopy, stalls), terrace, rocks, hill and the pines:
  one mesh per object and material, plain materials (the builder gives each a Roblox material and colour by name).
  Left out: the sea (the game has its own), the ship (the game moors its own), the review figures and spawn marks.
- harbor.json: per mesh its group, building, set, tint and triangles; the gameplay points; building collision boxes.

Coordinates: metres become studs (5 / 1.75); the origin is the water under the middle of the quay. Import 3D turns a
model half round about up, so Blender (x, y, z) lands at Roblox (-x, z, y): the sea side (Blender -Y) faces -Z, as the
lobby wants. Every point in harbor.json is already in those Roblox model coordinates.
"""
import bpy, bmesh, os, sys, json, math
from mathutils import Vector, Matrix

A = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(A[0])
OPT = dict(a.split("=", 1) for a in A[1:] if "=" in a)
ONLY = OPT.get("only", "")
HERE = os.path.dirname(os.path.abspath(__file__))
S = 5 / 1.75
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
facts = json.load(open(os.path.join(os.path.dirname(bpy.data.filepath), "layout-facts_vegopt2.json")))


def tris(me):
    return sum(len(p.vertices) - 2 for p in me.polygons)


def wbox(objs, mat=None):
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in objs:
        m = mat or o.matrix_world
        for v in o.data.vertices:
            w = m @ v.co
            lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)))
            hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
    return lo, hi


meshes = [o for o in sc.objects if o.type == "MESH"]
sea = bpy.data.objects.get("Sea")
SEA_Z = sea.matrix_world.translation.z if sea else -2.0
qlo, qhi = wbox([o for o in meshes if o.get("tw_group") == "quay"])
ORIGIN = Vector(((qlo.x + qhi.x) / 2, (qlo.y + qhi.y) / 2, SEA_Z))


def rbx(v):
    d = (Vector(v) - ORIGIN) * S
    return [round(-d.x, 3), round(d.z, 3), round(d.y, 3)]


def surface_z(x, y, ignore=()):
    """the highest surface under (x, y), the review figures and the given objects left out"""
    hide = []
    for o in sc.objects:
        if o.type == "MESH" and (o.get("tw_group") in ("players", "ship") or o.name == "Sea" or o in ignore):
            hide.append((o, o.hide_viewport))
            o.hide_viewport = True
    bpy.context.view_layer.update()
    hit, loc, *_ = sc.ray_cast(bpy.context.view_layer.depsgraph, Vector((x, y, 80)), Vector((0, 0, -1)))
    for o, h in hide:
        o.hide_viewport = h
    return loc.z if hit else SEA_Z


manifest = {"studs_per_m": S, "origin_m": list(ORIGIN), "sea_z_m": SEA_Z, "quay_top_studs": round((qhi.z - SEA_Z) * S, 3),
            "buildings": {}, "town": {}, "points": {}, "colliders": [], "ship": {}}

# ------------------------------------------------------------------ the gameplay points (before anything moves)
P = facts["proposed_gameplay_m"]
table_objs = [o for o in meshes if o.name.startswith("captains_table")]
for k, (x, y) in P.items():
    z = surface_z(x, y, ignore=table_objs if k == "table" else ())
    manifest["points"][k] = rbx((x, y, z))

# the six chairs round the captains' table: mesh islands 1.7-2.9 m from the table's centre, grouped by angle
tc = Vector((P["table"][0], P["table"][1], 0))
pieces = []
for o in table_objs:
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.verts.ensure_lookup_table()
    seen = set()
    for v0 in bm.verts:
        if v0.index in seen:
            continue
        stack, isl = [v0], []
        seen.add(v0.index)
        while stack:
            v = stack.pop()
            isl.append(o.matrix_world @ v.co)
            for e in v.link_edges:
                w = e.other_vert(v)
                if w.index not in seen:
                    seen.add(w.index)
                    stack.append(w)
        c = sum(isl, Vector()) / len(isl)
        r = math.hypot(c.x - tc.x, c.y - tc.y)
        if 1.7 <= r <= 2.9:
            pieces.append((math.atan2(c.y - tc.y, c.x - tc.x), c, min(p.z for p in isl), max(p.z for p in isl)))
    bm.free()
best = None
for off in range(60):
    a0 = math.radians(off)
    err = 0
    for a, *_ in pieces:
        k = round((a - a0) / (math.pi / 3))
        err += abs(a - a0 - k * math.pi / 3)
    if best is None or err < best[0]:
        best = (err, a0)
chairs = {}
if best:
    a0 = best[1]
    for a, c, zlo, zhi in pieces:
        k = round((a - a0) / (math.pi / 3)) % 6
        chairs.setdefault(k, []).append((c, zlo, zhi))
chair_list = []
for k in sorted(chairs):
    cs = chairs[k]
    c = sum((x[0] for x in cs), Vector()) / len(cs)
    zlo = min(x[1] for x in cs)
    chair_list.append({"at": rbx((c.x, c.y, zlo)), "angle": math.degrees(math.atan2(c.y - tc.y, c.x - tc.x))})
manifest["points"]["chairs"] = chair_list
print("CHAIRS", len(chair_list), "from", len(pieces), "pieces")

# named stalls (their mesh boxes, for the Chandler prompt and the colliders)
for key, prefix in (("chandler_stall", "chandlers_stall"), ("chandler_stall", "chandler_stall"), ("fish_stall", "fish_stall")):
    objs = [o for o in meshes if o.name.startswith(prefix)]
    if objs and key + "_box" not in manifest["points"]:
        lo, hi = wbox(objs)
        manifest["points"][key + "_box"] = {"centre": rbx((lo + hi) / 2), "size": [round((hi.x - lo.x) * S, 3), round((hi.z - lo.z) * S, 3), round((hi.y - lo.y) * S, 3)]}
tlo, thi = wbox(table_objs) if table_objs else (Vector(), Vector())
manifest["points"]["table_box"] = {"centre": rbx((tlo + thi) / 2), "size": [round((thi.x - tlo.x) * S, 3), round((thi.z - tlo.z) * S, 3), round((thi.y - tlo.y) * S, 3)]}

# the composed ship: where the game's own moored ship goes
ship = [o for o in meshes if o.get("tw_group") == "ship"]
if ship:
    lo, hi = wbox(ship)
    along_y = (hi.y - lo.y) > (hi.x - lo.x)
    manifest["ship"] = {"centre": rbx(((lo.x + hi.x) / 2, (lo.y + hi.y) / 2, SEA_Z)), "length_axis": "z" if along_y else "x",
                        "size": [round((hi.x - lo.x) * S, 3), round((hi.z - lo.z) * S, 3), round((hi.y - lo.y) * S, 3)],
                        "names": sorted({o.name.split(".")[0] for o in ship})[:20]}

# ------------------------------------------------------------------ the buildings: baked versions, shared sets
by_b = {}
for o in meshes:
    if "tw_building" in o:
        by_b.setdefault(o["tw_building"], []).append(o)
set_mats = {}


def set_of(mname):
    n = mname.split(".")[0]
    return n[3:] if n.startswith("TW_") else n


def shared(m):
    s = set_of(m.name)
    if s in set_mats:
        return set_mats[s]
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
    col = next((n for n in nt.nodes if n.type == "TEX_IMAGE" and n.image and os.path.basename(n.image.filepath).lower().startswith("color")), None)
    if bsdf and col:
        for l in list(bsdf.inputs["Base Color"].links):
            nt.links.remove(l)
        nt.links.new(col.outputs["Color"], bsdf.inputs["Base Color"])
    set_mats[s] = m
    return m


def unique(name, used):
    n, k = name, 2
    while n in used:
        n = f"{name}_{k}"
        k += 1
    used.add(n)
    return n


used_names = set()


def split(o, prefix, keyof):
    """one new object per material used by o (o removed): [(object, material)]"""
    me = o.data
    out = []
    for mi in sorted({p.material_index for p in me.polygons}):
        m = me.materials[mi] if mi < len(me.materials) else None
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index != mi], context="FACES")
        name = unique(f"{prefix}_{keyof(m)}", used_names)
        nm = bpy.data.meshes.new(name)
        bm.to_mesh(nm)
        bm.free()
        nm.materials.clear()
        nm.materials.append(m)
        for p in nm.polygons:
            p.material_index = 0
        ob = bpy.data.objects.new(name, nm)
        ob.matrix_world = o.matrix_world.copy()
        sc.collection.objects.link(ob)
        out.append((ob, m))
    bpy.data.objects.remove(o, do_unlink=True)
    return out


T = Matrix.Scale(S, 4) @ Matrix.Translation(-ORIGIN)


def bake_transform(ob):
    ob.data.transform(T @ ob.matrix_world)
    ob.matrix_world = Matrix.Identity(4)


building_objs = []
for name, parts in sorted(by_b.items()):
    src = os.path.join(HERE, name, name + "_baked.blend")
    if not os.path.exists(src):
        print("NO BAKED VERSION", name)
        continue
    base, rot = Vector(tuple(parts[0]["tw_base"])), float(parts[0]["tw_rot"])
    for o in parts:
        bpy.data.objects.remove(o, do_unlink=True)
    with bpy.data.libraries.load(src, link=False) as (fr, to):
        to.objects = [n for n in fr.objects if n.endswith("_LOD0") or n.endswith("_LOD1")]
    place = Matrix.Translation(base) @ Matrix.Rotation(rot, 4, "Z")
    for o in to.objects:
        sc.collection.objects.link(o)
        lod = o.name.rsplit("_", 1)[1].split(".")[0]
        bid = o.name.rsplit("_", 1)[0]
        tints = {k[len("tw_tint_"):]: [round(float(c), 4) for c in o[k]] for k in o.keys() if k.startswith("tw_tint_")}
        if lod == "LOD0":                                    # its collision box: the walls, foot to wall top
            alo, ahi = wbox([o])
            names = [set_of(m.name) if m else "" for m in o.data.materials]
            wall = next((w for w in ("RUBBLE", "LIMEWASH", "PLASTER") if w in names), None)
            lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
            for p in o.data.polygons:
                if wall and names[p.material_index] == wall:
                    for vi in p.vertices:
                        w = o.matrix_world @ o.data.vertices[vi].co
                        lo = Vector((min(lo.x, w.x), min(lo.y, w.y), min(lo.z, w.z)))
                        hi = Vector((max(hi.x, w.x), max(hi.y, w.y), max(hi.z, w.z)))
            if not wall:
                lo, hi = alo, ahi
            lo.z = alo.z
            c = place @ ((lo + hi) / 2)
            manifest["colliders"].append({"name": bid, "centre": rbx(c), "size": [round((hi.x - lo.x) * S, 3), round((hi.z - lo.z) * S, 3), round((hi.y - lo.y) * S, 3)],
                                          "yaw": round(math.degrees(rot), 3)})
        o.matrix_world = place @ o.matrix_world
        for ob, m in split(o, f"{bid}_{lod}", lambda m: set_of(m.name) if m else "NONE"):
            s = set_of(m.name) if m else "NONE"
            if m:
                ob.data.materials[0] = shared(m)
            bake_transform(ob)
            has_map = bool(m and any(n.type == "TEX_IMAGE" and n.image for n in m.node_tree.nodes))
            col = None
            if m and not has_map:
                b = next((n for n in m.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                col = [round(x, 4) for x in b.inputs["Base Color"].default_value[:3]] if b else None
            manifest["buildings"][ob.name] = {"building": name, "id": bid, "lod": lod, "set": s, "tint": tints.get(s, [1, 1, 1]),
                                              "tris": tris(ob.data), "textured": has_map, "color": col}
            building_objs.append(ob)

# ------------------------------------------------------------------ the town: one mesh per object and material
town_objs = []
for o in [o for o in sc.objects if o.type == "MESH"]:
    if o in building_objs or o.name in manifest["buildings"]:
        continue
    g = o.get("tw_group", "")
    if o.name == "Sea" or g in ("ship", "players"):
        continue
    group = g or ("hill" if o.name.startswith("Hill") else "other")
    prefix = o.name.split(".")[0] + ("_" + o.name.split(".")[1] if "." in o.name else "")
    used_mats = {p.material_index for p in o.data.polygons}
    if len(used_mats) > 1:
        parts = split(o, prefix, lambda m: (m.name.split(".")[0] if m else "NONE"))
    else:
        mi = next(iter(used_mats)) if used_mats else 0
        m = o.data.materials[mi] if mi < len(o.data.materials) else None
        name = unique(prefix, used_names)
        o.name = name
        o.data = o.data.copy()
        o.data.name = name
        if m:
            o.data.materials.clear()
            o.data.materials.append(m)
            for p in o.data.polygons:
                p.material_index = 0
        parts = [(o, m)]
    for ob, m in parts:
        bake_transform(ob)
        manifest["town"][ob.name] = {"group": group, "material": (m.name.split(".")[0] if m else "NONE"), "tris": tris(ob.data)}
        town_objs.append(ob)

big = {n: i["tris"] for n, i in list(manifest["buildings"].items()) + list(manifest["town"].items()) if i["tris"] > 20000}
if big:
    print("TOO BIG FOR ONE MESH", big)


# ------------------------------------------------------------------ export
def export(objs, fname, images):
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    kw = dict(filepath=os.path.join(OUT, fname), export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
              export_materials="EXPORT", export_cameras=False, export_lights=False, export_animations=False, export_extras=False)
    props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    if "export_vertex_color" in props:
        kw["export_vertex_color"] = "NONE"
    if images:
        kw.update(export_image_format="JPEG", export_jpeg_quality=90)
    else:
        kw.update(export_image_format="NONE")
    try:
        bpy.ops.export_scene.gltf(**kw)
    except TypeError:
        kw.pop("export_jpeg_quality", None)
        bpy.ops.export_scene.gltf(**kw)
    return round(os.path.getsize(kw["filepath"]) / 1e6, 2)


if ONLY in ("", "buildings"):  # only=json: the manifest alone
    manifest["buildings_glb_mb"] = export(building_objs, "harbor_buildings.glb", True)
if ONLY in ("", "town"):
    manifest["town_glb_mb"] = export(town_objs, "harbor_town.glb", False)
manifest["triangles"] = {
    "buildings_lod0": sum(i["tris"] for i in manifest["buildings"].values() if i["lod"] == "LOD0"),
    "buildings_lod1": sum(i["tris"] for i in manifest["buildings"].values() if i["lod"] == "LOD1"),
    "town": sum(i["tris"] for i in manifest["town"].values()),
}
manifest["sets"] = sorted(set_mats)
json.dump(manifest, open(os.path.join(OUT, "harbor.json"), "w"), indent=1)
print("HARBOR", json.dumps({k: manifest[k] for k in ("triangles", "quay_top_studs", "sets")}),
      "meshes", len(manifest["buildings"]), len(manifest["town"]), "glb", manifest.get("buildings_glb_mb"), manifest.get("town_glb_mb"))
