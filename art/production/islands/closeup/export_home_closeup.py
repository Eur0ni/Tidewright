"""The H1 close-up benchmark for Roblox (Q26): the NEW geometry only. The buildings are not in this file: the game
already has them (tools/HarborV2Art, LOD1, baked and textured); closeup/H1-closeup-facts.json says where each goes.

  blender -b islands/closeup/H1_closeup.blend --factory-startup --python islands/closeup/export_home_closeup.py -- <out_dir>
          [res=1024] [samples=16]

- H1C_Terrain: the 16k terrain, faces wholly under the water removed, smooth by angle (50 degrees); its own 1024 atlas
  (Roblox shows at most 1024 x 1024 per image, so terrain and stonework get one image each instead of one 2048);
- H1C_Dress: quay wall, pier, paths, garden and retaining walls, shore rocks, boulders, watchtower, boats; flat shaded;
  its own 1024 atlas. Both atlases are Cycles DIFFUSE COLOUR bakes of the approved board materials (their AO terms
  included), as the Q23 islands;
- H1C_Pines: the pines with their approved needle materials (alpha sprays, opaque cores) and the trunk colour.
Writes h1_closeup.glb (JPEG textures inside), h1_closeup.json (per mesh: triangles, the vertex-box centre in Roblox
coordinates, which is where Import 3D puts it) and tex/*.png into out_dir. The .blend is never saved.
"""
import bpy, bmesh, os, sys, json, math, time

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(A[0] if A and "=" not in A[0] else "roblox_export/closeup_h1")
OPT = dict(a.split("=", 1) for a in A if "=" in a)
RES = int(OPT.get("res", 1024))
TEX = os.path.join(OUT, "tex")
os.makedirs(TEX, exist_ok=True)
scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = int(OPT.get("samples", 16))
scene.cycles.device = "CPU"
deps = bpy.context.evaluated_depsgraph_get()
work = bpy.data.collections.new("Export")
scene.collection.children.link(work)


def copy_of(name):
    src = bpy.data.objects[name]
    me = bpy.data.meshes.new_from_object(src.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
    ob = bpy.data.objects.new(name.replace("H1_Closeup_", "H1C_"), me)
    ob.matrix_world = src.matrix_world.copy()
    work.objects.link(ob)
    return ob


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


def bake(ob, name):
    img = bpy.data.images.new(name, RES, RES, alpha=False)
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
    for o in scene.objects:                                     # only this object and the sea are seen by the bake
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


t0 = time.time()
terr = copy_of("H1_Closeup_Terrain")
gone = drop_underwater(terr)
select([terr])
bpy.ops.object.shade_smooth_by_angle(angle=math.radians(50), keep_sharp_edges=True)
unwrap(terr)
bake(terr, "H1C_Terrain")
print("baked terrain", tris(terr), "tris,", gone, "underwater faces dropped,", round(time.time() - t0), "s", flush=True)

t1 = time.time()
dress = copy_of("H1_Closeup_Dress")
select([dress])
bpy.ops.object.shade_flat()
unwrap(dress, 0.003)
bake(dress, "H1C_Dress")
print("baked dress", tris(dress), "tris,", round(time.time() - t1), "s", flush=True)

pines = copy_of("H1_Closeup_Pines")
for o in scene.objects:
    o.hide_render = False
# one material per mesh (Import 3D makes one MeshPart per material; each needs its own measured centre)
select([pines])
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.separate(type="MATERIAL")
bpy.ops.object.mode_set(mode="OBJECT")
pine_parts = [o for o in work.objects if o.name.startswith("H1C_Pines")]
for o in pine_parts:
    used = {p.material_index for p in o.data.polygons}
    m = o.data.materials[min(used)] if used else None
    o.name = "H1C_Pines_" + (m.name if m else "x")

report = []
for ob in [terr, dress] + pine_parts:
    c, size = centre_roblox(ob)
    report.append(dict(name=ob.name, triangles=tris(ob), centre_roblox=c, size_roblox=size,
                       materials=[m.name for m in ob.data.materials if m]))
json.dump(dict(seconds=round(time.time() - t0), meshes=report), open(os.path.join(OUT, "h1_closeup.json"), "w"), indent=1)
select([terr, dress] + pine_parts)
props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
kw = dict(filepath=os.path.join(OUT, "h1_closeup.glb"), export_format="GLB", use_selection=True, export_apply=True,
          export_yup=True, export_materials="EXPORT")
if "export_image_format" in props:
    kw["export_image_format"] = "JPEG"
if "export_jpeg_quality" in props:
    kw["export_jpeg_quality"] = 92
if "export_colors" in props:
    kw["export_colors"] = False
bpy.ops.export_scene.gltf(**kw)
print("EXPORTED", json.dumps(report), flush=True)
