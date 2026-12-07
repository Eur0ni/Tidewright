"""Bake and export close-up islands for Roblox (Q26 production): the NEW geometry of each island (terrain, dressing,
pines). The buildings are not exported: the game has them (tools/HarborV2Art); <ID>-facts.json says where each goes.

  blender -b --factory-startup --python closeup/export_closeup.py -- islands=H1,H2 batch=homes [res=1024] [samples=16]

For each island (closeup/islands/<ID>_closeup.blend): <ID>C_Terrain (underwater faces dropped, smooth 50 degrees, its
own atlas), <ID>C_Dress (flat, its own atlas; 512 on reefs), <ID>C_Pines_<material> (the approved needle images).
Writes roblox_export/closeup/<ID>.json (per mesh: triangles, the vertex-box centre in Roblox coordinates = where
Import 3D puts it) and tex/, then one roblox_export/closeup/closeup_<batch>.glb with every island of the batch (one
Import 3D per batch). The .blend files are never saved.
"""
import bpy, bmesh, os, sys, json, math, time

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OPT = dict(a.split("=", 1) for a in A if "=" in a)
HERE = os.path.dirname(os.path.abspath(__file__))
PROD = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(PROD, "roblox_export", "closeup")
TEX = os.path.join(OUT, "tex")
os.makedirs(TEX, exist_ok=True)
IDS = [x for x in OPT.get("islands", "H1").split(",") if x]
BATCH = OPT.get("batch", IDS[0])
RES = int(OPT.get("res", 1024))
SAMPLES = int(OPT.get("samples", 16))


def select(obs):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


def drop_underwater(ob, below=-0.3):
    mw = ob.matrix_world
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    gone = [f for f in bm.faces if all((mw @ v.co).z < below for v in f.verts)]
    bmesh.ops.delete(bm, geom=gone, context="FACES")
    bm.to_mesh(ob.data)
    bm.free()
    return len(gone)


def unwrap(ob, margin=0.002):
    uv = ob.data.uv_layers.new(name="Bake")
    ob.data.uv_layers.active = uv
    select([ob])
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=margin, area_weight=0.0, correct_aspect=True,
                             scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=margin)
    bpy.ops.object.mode_set(mode="OBJECT")


def bake(sc, ob, name, res):
    img = bpy.data.images.new(name, res, res, alpha=False)
    img.colorspace_settings.name = "sRGB"
    used = []
    for slot in ob.material_slots:
        m = slot.material
        if m is None or not m.use_nodes or m in used:
            continue
        used.append(m)
        node = m.node_tree.nodes.get("CBake") or m.node_tree.nodes.new("ShaderNodeTexImage")
        node.name = "CBake"
        node.image = img
        m.node_tree.nodes.active = node
    for o in sc.objects:
        if o.type == "MESH":
            o.hide_render = not (o is ob or o.name == "Sea")
    select([ob])
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, target="IMAGE_TEXTURES", uv_layer="Bake", margin=4)
    img.filepath_raw = os.path.join(TEX, name + ".png")
    img.file_format = "PNG"
    img.save()
    for uv in list(ob.data.uv_layers):
        if uv.name != "Bake":
            ob.data.uv_layers.remove(uv)
    mat = bpy.data.materials.new("Tex_" + name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.88
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.material_index = 0
    for a in list(ob.data.color_attributes):
        ob.data.color_attributes.remove(a)


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def centre_roblox(ob):
    mw = ob.matrix_world
    ws = [mw @ v.co for v in ob.data.vertices]
    lo = [min(p[i] for p in ws) for i in range(3)]
    hi = [max(p[i] for p in ws) for i in range(3)]
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    return [round(c[0], 4), round(c[2], 4), round(-c[1], 4)], [round(hi[0] - lo[0], 3), round(hi[2] - lo[2], 3), round(hi[1] - lo[1], 3)]


def export_island(iid):
    t0 = time.time()
    bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "islands", iid + "_closeup.blend"))
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = SAMPLES
    sc.cycles.device = "CPU"
    deps = bpy.context.evaluated_depsgraph_get()
    work = bpy.data.collections.new("Export")
    sc.collection.children.link(work)
    kind = json.load(open(os.path.join(HERE, "islands", iid + "-facts.json")))["kind"]

    def copy_of(name, new):
        src = bpy.data.objects[name]
        me = bpy.data.meshes.new_from_object(src.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
        ob = bpy.data.objects.new(new, me)
        ob.matrix_world = src.matrix_world.copy()
        work.objects.link(ob)
        return ob

    terr = copy_of(iid + "_Closeup_Terrain", iid + "C_Terrain")
    gone = drop_underwater(terr)
    select([terr])
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50), keep_sharp_edges=True)
    unwrap(terr)
    bake(sc, terr, iid + "C_Terrain", RES)
    dress = copy_of(iid + "_Closeup_Dress", iid + "C_Dress")
    select([dress])
    bpy.ops.object.shade_flat()
    unwrap(dress, 0.003)
    bake(sc, dress, iid + "C_Dress", 512 if kind == "reef" else RES)
    parts = [terr, dress]
    if (iid + "_Closeup_Sails") in bpy.data.objects:                # Q28: windmill sails, turned by the game
        sails = copy_of(iid + "_Closeup_Sails", iid + "C_Sails")
        select([sails])
        bpy.ops.object.shade_flat()
        unwrap(sails, 0.004)
        bake(sc, sails, iid + "C_Sails", 256)
        parts.append(sails)
    for o in sc.objects:
        o.hide_render = False
    if (iid + "_Closeup_Pines") in bpy.data.objects:
        pines = copy_of(iid + "_Closeup_Pines", iid + "C_Pines")
        select([pines])
        bpy.ops.object.mode_set(mode="EDIT")
        bpy.ops.mesh.select_all(action="SELECT")
        bpy.ops.mesh.separate(type="MATERIAL")
        bpy.ops.object.mode_set(mode="OBJECT")
        for o in [o for o in work.objects if o.name.startswith(iid + "C_Pines")]:
            usedm = {p.material_index for p in o.data.polygons}
            m = o.data.materials[min(usedm)] if usedm else None
            o.name = iid + "C_Pines_" + (m.name if m else "x")
            parts.append(o)
    report = []
    for ob in parts:
        c, size = centre_roblox(ob)
        report.append(dict(name=ob.name, triangles=tris(ob), centre_roblox=c, size_roblox=size))
    json.dump(dict(island=iid, seconds=round(time.time() - t0), meshes=report), open(os.path.join(OUT, iid + ".json"), "w"), indent=1)
    select(parts)
    path = os.path.join(OUT, iid + ".glb")
    props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    kw = dict(filepath=path, export_format="GLB", use_selection=True, export_apply=True, export_yup=True,
              export_materials="EXPORT")
    if "export_image_format" in props:
        kw["export_image_format"] = "JPEG"
    if "export_jpeg_quality" in props:
        kw["export_jpeg_quality"] = 90
    if "export_colors" in props:
        kw["export_colors"] = False
    bpy.ops.export_scene.gltf(**kw)
    print("EXPORTED", iid, gone, "underwater faces dropped", [(r["name"], r["triangles"]) for r in report],
          round(time.time() - t0), "s", flush=True)
    return path


paths = [export_island(i) for i in IDS]
bpy.ops.wm.read_factory_settings(use_empty=True)
for p in paths:
    bpy.ops.import_scene.gltf(filepath=p)
bpy.ops.object.select_all(action="SELECT")
props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
kw = dict(filepath=os.path.join(OUT, "closeup_%s.glb" % BATCH), export_format="GLB", use_selection=True, export_apply=True,
          export_yup=True, export_materials="EXPORT")
if "export_image_format" in props:
    kw["export_image_format"] = "JPEG"
if "export_jpeg_quality" in props:
    kw["export_jpeg_quality"] = 90
bpy.ops.export_scene.gltf(**kw)
print("BATCH", BATCH, len(bpy.data.objects), "objects", flush=True)
