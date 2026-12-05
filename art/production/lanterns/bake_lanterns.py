"""Bake one approved lantern's body into its Roblox texture set: colour, normal, roughness and metalness, from the
same material recipes as the reviewed pictures (lanterns/schemes.py, tools/matlib.py). Cycles bake.

  blender -b <name>/<name>_lantern.blend --factory-startup --python bake_lanterns.py -- <name> [size=1024] [samples=32] [lod1=1400]

- The Twin Lanterns (Q22, 6 Dec: "finish the Twin Lanterns corrections and materials"): name twin, lod1=3000 (its
  agreed LOD1). Its bracket keeps metre UVs for the ship's iron tiling set, like the singles' brackets.

- The body (slots Frame, Trim, Lamp, Wick) gets a second UV map "Bake": Smart UV Project at 80 degrees with its own
  packing and a 4 px gap (a separate repack measured far worse: 10-46 % of the square used instead of ~50 %).
  The bracket keeps its metre UVs (it will use the ship's iron tiling set) and the glass needs no texture.
- Baked at 1024 (about 330 texels per metre: the shop and spawn close-ups, LOD0) and saved again at 512 (LOD1,
  harbor and match; also the budget choice for LOD0). Same UVs, so either size fits either LOD.
- LOD1 is made again from this LOD0 with lods.lod1, so it keeps the "Bake" UVs.
- Writes <name>/tex/<name>_{albedo,normal,roughness,metalness}[_512].png, <name>/tex/<name>-bake-facts.json and
  <name>/<name>_lantern_baked.blend (LOD0 on the 1024 maps, LOD1 on the 512 maps, LOD2 unchanged, maps packed
  inside). The approved <name>_lantern.blend is never written.
- Normal map: tangent space, OpenGL (+Y), what Roblox SurfaceAppearance expects.
"""
import bpy, bmesh, os, sys, math, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import matlib as ML
import schemes as LS
import lods

A = sys.argv[sys.argv.index("--") + 1:]
NAME = A[0]
OPT = dict(a.split("=", 1) for a in A[1:] if "=" in a)
SIZE = int(OPT.get("size", 1024))
SMALL = SIZE // 2
SAMPLES = int(OPT.get("samples", 32))
LOD1_TARGET = int(OPT.get("lod1", 1400))
GAP = 4                                              # pixels between islands at SIZE (2 at the 512 copy)
BLEED = 8                                            # pixels of colour bled past each island into the empty space
TEX = os.path.join(HERE, NAME, "tex")
os.makedirs(TEX, exist_ok=True)
sc = bpy.context.scene
vl = bpy.context.view_layer
facts = {"lantern": NAME, "size": SIZE, "samples": SAMPLES, "weathering": LS.weathering(NAME)}

lan = next(o for o in bpy.data.objects if o.name.startswith("Lantern_") and o.name.endswith("_LOD0"))
for o in list(bpy.data.objects):
    if o.name.startswith("Lantern_") and o.name.endswith("_LOD1"):
        bpy.data.objects.remove(o)                   # made again below from the baked LOD0
    elif o is not lan and o.type == "MESH":
        o.hide_render = True
me = lan.data
slot = [m.name.split(".")[0] for m in me.materials]  # slot names as built (lankit.MATS)
mats = LS.materials(NAME)
for i, base in enumerate(slot):
    me.materials[i] = mats[base]
body = [p.index for p in me.polygons if slot[p.material_index] in LS.BODY]
facts["body_triangles"] = sum(len(me.polygons[i].vertices) - 2 for i in body)

# ------------------------------------------------------------------ the atlas
uv = me.uv_layers.new(name="Bake")
me.uv_layers.active = uv
uv.active_render = True
bpy.ops.object.select_all(action="DESELECT")
lan.select_set(True)
vl.objects.active = lan
bs = set(body)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_mode(type="FACE")
ebm = bmesh.from_edit_mesh(me)                       # select in edit mode: object-mode flags are not reliable here
for f in ebm.faces:
    f.select_set(f.index in bs)
bmesh.update_edit_mesh(me)
bpy.ops.uv.smart_project(angle_limit=math.radians(80), margin_method="FRACTION", island_margin=GAP / SIZE,
                         area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
bpy.ops.object.mode_set(mode="OBJECT")
facts["unwrap"] = {"method": "smart_project", "angle": 80, "gap_px": GAP, "bleed_px": BLEED}

# atlas checks: everything inside 0..1, how much of the square is used, texels per metre on the lantern
uvd = me.uv_layers["Bake"].data
out_of_range, uv_area, area3 = 0, 0.0, 0.0
for i in body:
    p = me.polygons[i]
    pts = [uvd[li].uv for li in p.loop_indices]
    if any(not (0.0 <= c.x <= 1.0 and 0.0 <= c.y <= 1.0) for c in pts):
        out_of_range += 1
    a = 0.0
    for k in range(1, len(pts) - 1):
        a += abs((pts[k].x - pts[0].x) * (pts[k + 1].y - pts[0].y) - (pts[k + 1].x - pts[0].x) * (pts[k].y - pts[0].y)) / 2
    uv_area += a
    area3 += p.area
facts["atlas"] = {"faces_outside_0_1": out_of_range, "fill_pct": round(100 * uv_area, 1),
                  "texels_per_metre": round(SIZE * math.sqrt(uv_area / area3)) if area3 else 0,
                  "texels_per_metre_small": round(SMALL * math.sqrt(uv_area / area3)) if area3 else 0,
                  "body_surface_m2": round(area3, 3)}
print("ATLAS", facts["atlas"])

# ------------------------------------------------------------------ bake
ML.cycles(sc, SAMPLES, (64, 64))
sc.cycles.use_denoising = False
sc.render.bake.margin = BLEED
try:
    sc.render.bake.margin_type = "EXTEND"
except Exception:
    pass
KEYS = (("albedo", "Base Color", False), ("roughness", "Roughness", True), ("metalness", "Metallic", True),
        ("normal", None, True))
imgs = {}
for key, _, data in KEYS:
    im = bpy.data.images.new("%s_%s" % (NAME, key), SIZE, SIZE, alpha=False, float_buffer=False)
    im.colorspace_settings.name = "Non-Color" if data else "sRGB"
    imgs[key] = im
spare = bpy.data.images.new("bake_spare", 8, 8)     # bracket and glass faces bake here (they are not in the set)
targets = {}
for i, base in enumerate(slot):
    m = me.materials[i]
    if m.name in targets:
        continue
    nt = m.node_tree
    t = nt.nodes.new("ShaderNodeTexImage")
    t.name = "BAKE_TARGET"
    t.image = spare
    nt.nodes.active = t
    targets[m.name] = (m, base in LS.BODY)


def principled(nt):
    return next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")


def output(nt):
    return next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")


def route(m, socket_name):
    """The material shows one Principled input as plain emission (EMIT bake), or its real shader again (None)."""
    nt = m.node_tree
    bsdf, out = principled(nt), output(nt)
    if socket_name is None:
        nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
        return
    em = nt.nodes.get("BAKE_EMIT") or nt.nodes.new("ShaderNodeEmission")
    em.name = "BAKE_EMIT"
    for l in list(em.inputs["Color"].links):
        nt.links.remove(l)
    s = bsdf.inputs[socket_name]
    if s.is_linked:
        nt.links.new(s.links[0].from_socket, em.inputs["Color"])
    else:
        v = s.default_value
        em.inputs["Color"].default_value = (v[0], v[1], v[2], 1.0) if hasattr(v, "__len__") else (v, v, v, 1.0)
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs[0], out.inputs["Surface"])


secs = {}
for key, sock, _ in KEYS:
    for m, is_body in targets.values():
        m.node_tree.nodes["BAKE_TARGET"].image = imgs[key] if is_body else spare
        if is_body:
            route(m, sock)
    t0 = time.time()
    if sock is None:
        sc.render.bake.normal_space = "TANGENT"
        sc.render.bake.normal_g = "POS_Y"
        bpy.ops.object.bake(type="NORMAL", margin=BLEED, use_clear=True)
    else:
        bpy.ops.object.bake(type="EMIT", margin=BLEED, use_clear=True)
    secs[key] = round(time.time() - t0, 1)
    im = imgs[key]
    im.filepath_raw = os.path.join(TEX, im.name + ".png")
    im.file_format = "PNG"
    im.save()
    print("BAKED", key, secs[key], "s")
facts["bake_seconds"] = secs

# ------------------------------------------------------------------ the game material and LOD1
for m, is_body in targets.values():
    nt = m.node_tree
    for nm in ("BAKE_TARGET", "BAKE_EMIT"):
        if nm in nt.nodes:
            nt.nodes.remove(nt.nodes[nm])
    if is_body:
        route(m, None)                               # never on the glass: its output is a shadow-ray mix
small = {}
for key, _, _ in KEYS:                               # the 512 copies (LOD1, and the budget choice for LOD0)
    buf = np.empty(SIZE * SIZE * 4, dtype=np.float32)
    imgs[key].pixels.foreach_get(buf)                # straight from the baked pixels (a .copy() can come back blank)
    s = bpy.data.images.new("%s_%s_%d" % (NAME, key, SMALL), SIZE, SIZE, alpha=False, float_buffer=False)
    s.colorspace_settings.name = imgs[key].colorspace_settings.name
    s.pixels.foreach_set(buf)
    del buf
    s.scale(SMALL, SMALL)
    s.filepath_raw = os.path.join(TEX, "%s_%s_%d.png" % (NAME, key, SMALL))
    s.file_format = "PNG"
    s.save()
    small[key] = s


def game_material(label, maps):
    """What Roblox gets: the four maps on the "Bake" UVs (a SurfaceAppearance on the body MeshPart)."""
    g = ML.N("G_Body_%s_%s" % (NAME, label))
    uvn = g.node("ShaderNodeUVMap", uv_map="Bake")
    tn = {}
    for key, _, _ in KEYS:
        maps[key].filepath = maps[key].filepath_raw
        maps[key].pack()
        t = g.node("ShaderNodeTexImage", image=maps[key], interpolation="Linear")
        g.nt.links.new(uvn.outputs[0], t.inputs[0])
        tn[key] = t
    nmap = g.node("ShaderNodeNormalMap", space="TANGENT", uv_map="Bake")
    g.nt.links.new(tn["normal"].outputs[0], nmap.inputs["Color"])
    g.set(color=tn["albedo"].outputs[0], rough=tn["roughness"].outputs[0], metal=tn["metalness"].outputs[0],
          normal=nmap.outputs[0])
    return g.mat


def use(ob, mat):
    for i, m in enumerate(ob.data.materials):
        if slot[i] in LS.BODY:
            ob.data.materials[i] = mat


use(lan, game_material(str(SIZE), imgs))
bpy.data.images.remove(spare)
l1 = lods.lod1(lan, LOD1_TARGET)
use(l1, game_material(str(SMALL), small))
facts["lod1_triangles"] = sum(len(p.vertices) - 2 for p in l1.data.polygons)
facts["lod1_has_bake_uv"] = "Bake" in l1.data.uv_layers
facts["lod0_triangles"] = sum(len(p.vertices) - 2 for p in me.polygons)
with open(os.path.join(TEX, "%s-bake-facts.json" % NAME), "w") as f:
    json.dump(facts, f, indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, NAME, "%s_lantern_baked.blend" % NAME), check_existing=False)
print("FACTS", json.dumps(facts))
