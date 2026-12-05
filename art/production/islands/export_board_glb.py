"""Board v5 islands and forts to one .glb for Studio's Import 3D (Q22 Stage B, the development build).

  blender -b islands/board/board_v5.blend --factory-startup --python islands/export_board_glb.py -- <out_dir>
          [only=H1,R1] [samples=4]

The board's materials are procedural (no image textures), and Import 3D turns a procedural material into one flat
colour, so the colours are BAKED into a vertex colour per face corner instead:
- per island and LOD, the Terrain, Built and Pines objects (board-v5-manifest.json) are joined into ONE mesh
  <id>_LOD1 / <id>_LOD2 (42 meshes: one upload each, instead of one per material);
- per fort and LOD, <id>_Fort_lod1 / <id>_Fort_lod2 without its flag, plus the flag alone as <id>_FortFlag_lod1 /
  <id>_FortFlag_lod2 (white: the game tints it the owner's colour, BoardView syncForts);
- Cycles bakes the diffuse colour (no light) into a corner colour attribute, then one plain material is left so each
  mesh is one primitive (one MeshPart).
- Roblox shows a .glb's vertex colours as the file's raw numbers (roblox-brain/lessons/glb-import-loses-colours.md:
  linear #020203 for #1c1a20), so the sRGB values are written where the exporter expects linear ones.
- Board units are studs already (Map.luau's 300 = 300). Positions stay where they are in the board: Import 3D turns
  the file 180 degrees about up, which the pack step in Studio undoes (Roblox (x, y, z) = (bx, bz, -by)).
Writes board_islands.glb and board_islands.json (names, triangles, centres) into out_dir. The .blend is never saved.
"""
import bpy, bmesh, os, sys, json

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(A[0] if A and "=" not in A[0] else "roblox_export/board")
OPT = dict(a.split("=", 1) for a in A if "=" in a)
ONLY = [s for s in OPT.get("only", "").split(",") if s]
os.makedirs(OUT, exist_ok=True)
HERE = os.path.dirname(bpy.data.filepath)
man = json.load(open(os.path.join(HERE, "board-v5-manifest.json")))
islands = man["islands"]
items = islands.items() if isinstance(islands, dict) else [(i["id"], i) for i in islands]
FLAG_MATS = {"FortFlag", "FortFlag_none", "Neutral"} | {f"Seat{k}" for k in range(1, 7)}

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = int(OPT.get("samples", 4))
# the sources keep their data but give up their names, so the exported meshes get the clean ones (no ".001")
for ob in list(bpy.data.objects):
    ob.name = ob.name + "__src"
for me in list(bpy.data.meshes):
    me.name = me.name + "__src"
deps = bpy.context.evaluated_depsgraph_get()
work = bpy.data.collections.new("BoardExport")
scene.collection.children.link(work)
plain = bpy.data.materials.new("BoardArt")


def evaluated_copy(name, newname):
    src = bpy.data.objects.get(name + "__src")
    if src is None:
        return None
    me = bpy.data.meshes.new_from_object(src.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
    me.name = newname
    ob = bpy.data.objects.new(newname, me)
    ob.matrix_world = src.matrix_world.copy()
    work.objects.link(ob)
    return ob


def bake(obs):
    for ob in obs:
        me = ob.data
        attr = me.color_attributes.new("Col", "FLOAT_COLOR", "CORNER")
        me.color_attributes.active_color = attr
        if hasattr(me.color_attributes, "render_color_index"):
            me.color_attributes.render_color_index = me.color_attributes.active_color_index
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, target="VERTEX_COLORS")
    for ob in obs:
        attr = ob.data.color_attributes["Col"]
        for d in attr.data:
            s = tuple(d.color_srgb)
            d.color = (s[0], s[1], s[2], 1.0)  # Roblox reads the raw numbers as sRGB


def join(obs, name):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]
    if len(obs) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    ob.data.name = name
    return ob


def single_material(ob):
    ob.data.materials.clear()
    ob.data.materials.append(plain)
    for p in ob.data.polygons:
        p.material_index = 0


def split_flag(ob, flagname):
    """Moves the flag's faces (the seat/flag materials) into their own object; returns it or None."""
    flag_idx = {i for i, m in enumerate(ob.data.materials) if m and m.name in FLAG_MATS}
    faces = [p.index for p in ob.data.polygons if p.material_index in flag_idx]
    if not faces:
        return None
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="DESELECT")
    bpy.ops.object.mode_set(mode="OBJECT")
    for i in faces:
        ob.data.polygons[i].select = True
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.separate(type="SELECTED")
    bpy.ops.object.mode_set(mode="OBJECT")
    flag = [o for o in bpy.context.selected_objects if o != ob][0]
    flag.name = flagname
    flag.data.name = flagname
    attr = flag.data.color_attributes.get("Col")
    if attr:
        for d in attr.data:
            d.color = (1.0, 1.0, 1.0, 1.0)  # tinted in the game (MeshPart.Color multiplies the vertex colour)
    return flag


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


out, report = [], []
for iid, info in items:
    if ONLY and iid not in ONLY:
        continue
    for lod in (1, 2):
        spec = info[f"lod{lod}"]
        parts = [evaluated_copy(n, n) for n in spec["objects"]]
        parts = [p for p in parts if p]
        bake(parts)
        isl = join(parts, f"{iid}_LOD{lod}")
        single_material(isl)
        out.append(isl)
        fort = evaluated_copy(spec["fort"], f"{iid}_Fort_lod{lod}")
        if fort:
            bake([fort])
            flag = split_flag(fort, f"{iid}_FortFlag_lod{lod}")
            single_material(fort)
            out.append(fort)
            if flag:
                single_material(flag)
                out.append(flag)
    print("exported", iid, flush=True)

for ob in out:
    c = ob.matrix_world @ (sum((v.co for v in ob.data.vertices), ob.data.vertices[0].co * 0) / max(1, len(ob.data.vertices)))
    report.append({"name": ob.name, "triangles": tris(ob), "centre_roblox": [round(c.x, 2), round(c.z, 2), round(-c.y, 2)]})

bpy.ops.object.select_all(action="DESELECT")
for ob in out:
    ob.select_set(True)
props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
kw = dict(filepath=os.path.join(OUT, "board_islands.glb"), export_format="GLB", use_selection=True, export_apply=True,
          export_yup=True, export_materials="EXPORT")
if "export_vertex_color" in props:
    kw["export_vertex_color"] = "ACTIVE"
if "export_colors" in props:
    kw["export_colors"] = True
if "export_all_vertex_colors" in props:
    kw["export_all_vertex_colors"] = False
bpy.ops.export_scene.gltf(**kw)
summary = {"objects": len(out), "triangles": sum(r["triangles"] for r in report),
           "max_triangles": max(r["triangles"] for r in report), "gltf_options": {k: v for k, v in kw.items() if k != "filepath"}}
json.dump({"summary": summary, "objects": report}, open(os.path.join(OUT, "board_islands.json"), "w"), indent=1)
print("BOARD_GLB", json.dumps(summary), flush=True)
