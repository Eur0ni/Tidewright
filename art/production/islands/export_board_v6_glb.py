"""Board islands v6 for Roblox (Q23 audit): the approved board v5 islands, geometry unchanged, with their approved
materials baked into ONE colour texture per island and LOD, and smooth shading where the model is smooth.

Why (Studio evidence, 5 Dec, Media/q23-audit/before): the Q22 export (export_board_glb.py) baked the colours into the
corners of each triangle and its file had flat normals almost everywhere (H4_LOD1: 11,951 vertices for 4,472
triangles; 2,199 of 2,740 shared positions with different normals). Studio showed faceted islands with blotchy colour
and none of the material detail the approved renders have.

  blender -b islands/board/board_v5.blend --factory-startup --python islands/export_board_v6_glb.py -- <out_dir>
          [only=H1,R1] [res1=1024] [res2=512] [samples=8] [nofile=1]

Per island and LOD (the manifest's Terrain, Built and Pines objects):
- terrain and pines are shaded smooth by angle (terrain 50 degrees, pines 60), buildings keep their hard edges;
- the three objects get one shared UV atlas (Smart UV Project in multi-object edit mode, so their islands pack
  together), then Cycles bakes the DIFFUSE COLOUR of the approved procedural materials into one image (their own
  ambient-occlusion terms included). Only the island being baked is visible to the bake (other islands, the other LOD,
  forts and ships hidden; the sea stays, as in the renders);
- the parts are joined into <id>_LOD1 / <id>_LOD2 with one material holding that image.
Forts are NOT in this file: the Q22 fort meshes stay (assets/BoardArt).
Writes board_islands_v6.glb (JPEG textures inside), board_islands_v6.json and tex/<id>_LOD<n>.png into out_dir.
The .blend is never saved.
"""
import bpy, bmesh, os, sys, json, math, time

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(A[0] if A and "=" not in A[0] else "roblox_export/board_v6")
OPT = dict(a.split("=", 1) for a in A if "=" in a)
ONLY = [s for s in OPT.get("only", "").split(",") if s]
RES = {1: int(OPT.get("res1", 1024)), 2: int(OPT.get("res2", 512))}
TEX = os.path.join(OUT, "tex")
os.makedirs(TEX, exist_ok=True)
HERE = os.path.dirname(bpy.data.filepath)
man = json.load(open(os.path.join(HERE, "board-v5-manifest.json")))
islands = man["islands"]
items = list(islands.items()) if isinstance(islands, dict) else [(i["id"], i) for i in islands]

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = int(OPT.get("samples", 8))
scene.render.bake.margin = 6
scene.render.bake.use_clear = True

# every object an island bake must not see (the other LOD, other islands, forts, ships); the sea stays
ALL = list(bpy.data.objects)
deps = bpy.context.evaluated_depsgraph_get()
work = bpy.data.collections.new("BoardV6Export")
scene.collection.children.link(work)


def copy_of(name):
    src = bpy.data.objects.get(name)
    if src is None:
        return None
    me = bpy.data.meshes.new_from_object(src.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
    me.name = name + "_v6"
    ob = bpy.data.objects.new(name + "_v6", me)
    ob.matrix_world = src.matrix_world.copy()
    work.objects.link(ob)
    return ob


def select(obs, active=None):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = active or obs[0]


def smooth(ob, deg):
    select([ob])
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(deg), keep_sharp_edges=True)
    except Exception as e:  # older API
        print("shade_smooth_by_angle failed:", e)
        for p in ob.data.polygons:
            p.use_smooth = True


def drop_underwater(ob, below=-0.25):
    """Removes faces entirely under the water (the game's sea is opaque at 0, so nobody sees them); returns how many."""
    mw = ob.matrix_world
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    gone = [f for f in bm.faces if all((mw @ v.co).z < below for v in f.verts)]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    return len(gone)


def smooth_share(ob):
    n = len(ob.data.polygons)
    return round(sum(1 for p in ob.data.polygons if p.use_smooth) / max(1, n), 2)


# how much texture each part gets per stud, relative (the camera looks down: the ground matters most; pines are
# nearly one colour)
DENSITY = {"_Terrain_": 1.7, "_Built_": 1.0, "_Pines_": 0.45}


def atlas(pairs):
    obs = [p for _, p in pairs]
    for ob in obs:
        uv = ob.data.uv_layers.new(name="Bake")
        ob.data.uv_layers.active = uv
    select(obs)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.003, area_weight=0.0, correct_aspect=True,
                             scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")
    # one density for all after the joint projection: scale each part's UVs by its weight, then pack them together
    for n, ob in pairs:
        w = next((v for k, v in DENSITY.items() if k in n), 1.0)
        for d in ob.data.uv_layers["Bake"].data:
            d.uv = d.uv * w
    select(obs)
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=0.002)
    bpy.ops.object.mode_set(mode="OBJECT")


def bake_into(obs, img):
    used = []
    for ob in obs:
        for slot in ob.material_slots:
            m = slot.material
            if m is None or not m.use_nodes or m in used:
                continue
            used.append(m)
            node = m.node_tree.nodes.get("V6Bake") or m.node_tree.nodes.new("ShaderNodeTexImage")
            node.name = "V6Bake"
            node.image = img
            node.select = True
            m.node_tree.nodes.active = node
    select(obs)
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, target="IMAGE_TEXTURES", uv_layer="Bake")


def isolate(keep):
    for ob in list(scene.objects):
        if ob.type != "MESH":
            continue
        ob.hide_render = not (ob.name == "Sea" or ob in keep)


out, report = [], []
t_all = time.time()
for iid, info in items:
    if ONLY and iid not in ONLY:
        continue
    for lod in (1, 2):
        t0 = time.time()
        spec = info[f"lod{lod}"]
        srcs = [bpy.data.objects.get(n) for n in spec["objects"]]
        parts = [copy_of(n) for n in spec["objects"]]
        pairs = [(n, p) for n, p in zip(spec["objects"], parts) if p]
        stats = {}
        for n, p in pairs:
            before = smooth_share(p)
            if "_Terrain_" in n:
                stats["underwater_faces_removed"] = drop_underwater(p)
                smooth(p, 50)
            elif "_Pines_" in n:
                smooth(p, 60)
            stats[n] = [before, smooth_share(p)]
        parts = [p for _, p in pairs]
        atlas(pairs)
        name = f"{iid}_LOD{lod}"
        img = bpy.data.images.new(name, RES[lod], RES[lod], alpha=False)
        img.colorspace_settings.name = "sRGB"
        isolate(parts)
        bake_into(parts, img)
        img.filepath_raw = os.path.join(TEX, name + ".png")
        img.file_format = "PNG"
        img.save()
        select(parts)
        if len(parts) > 1:
            bpy.ops.object.join()
        ob = bpy.context.view_layer.objects.active
        ob.name = name
        ob.data.name = name
        # keep only the bake UVs, one material with the baked image
        for uv in list(ob.data.uv_layers):
            if uv.name != "Bake":
                ob.data.uv_layers.remove(uv)
        mat = bpy.data.materials.new("Tex_" + name)
        mat.use_nodes = True
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
        tex.image = img
        mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.85
        ob.data.materials.clear()
        ob.data.materials.append(mat)
        for p in ob.data.polygons:
            p.material_index = 0
        for a in list(ob.data.color_attributes):
            ob.data.color_attributes.remove(a)
        out.append(ob)
        tris = sum(len(p.vertices) - 2 for p in ob.data.polygons)
        c = ob.matrix_world @ (sum((v.co for v in ob.data.vertices), ob.data.vertices[0].co * 0) / max(1, len(ob.data.vertices)))
        report.append({"name": name, "triangles": tris, "texture": RES[lod], "smooth_before_after": stats,
                       "centre_roblox": [round(c.x, 2), round(c.z, 2), round(-c.y, 2)]})
        print(f"baked {name}: {tris} tris, {RES[lod]}px, {time.time() - t0:.0f}s, smooth {stats}", flush=True)

for ob in list(scene.objects):
    ob.hide_render = False
summary = {"objects": len(out), "triangles": sum(r["triangles"] for r in report), "seconds": round(time.time() - t_all)}
json.dump({"summary": summary, "meshes": report}, open(os.path.join(OUT, "board_islands_v6.json"), "w"), indent=1)
if OPT.get("nofile") != "1":
    select(out)
    props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    kw = dict(filepath=os.path.join(OUT, "board_islands_v6.glb"), export_format="GLB", use_selection=True,
              export_apply=True, export_yup=True, export_materials="EXPORT")
    if "export_image_format" in props:
        kw["export_image_format"] = "JPEG"
    if "export_jpeg_quality" in props:
        kw["export_jpeg_quality"] = 92
    if "export_vertex_color" in props:
        kw["export_vertex_color"] = "NONE"
    if "export_colors" in props:
        kw["export_colors"] = False
    bpy.ops.export_scene.gltf(**kw)
print("SUMMARY", json.dumps(summary), flush=True)
