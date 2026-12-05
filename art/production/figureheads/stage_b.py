"""Figureheads Stage B (5 Dec): the approved geometry gets its materials (fig_schemes.py), baked into one Roblox
texture set, and the lighter gameplay versions.

  blender -b <dir>/<file>.blend --factory-startup --python stage_b.py -- <key> [size=1024] [samples=16]

- Materials per face from the scheme (geometry untouched; the approved .blend is never written).
- UVMap (the first layer, the one Roblox reads) is replaced by a Smart UV Project atlas (66 degrees, 4 px gap).
- Baked with Cycles: albedo, roughness and metalness through emission, the normal in tangent space (OpenGL +Y, what
  SurfaceAppearance expects). 1024 for LOD0 (shop and harbor close-ups), a 512 copy for LOD1 and LOD2.
- LOD1 (harbor and match distance) and LOD2 (strategy board) are edge-collapse decimations of LOD0 that keep the
  UV seams, so they use the same maps. The figurehead is under one stud on the board: LOD2 only keeps its outline.
- Writes <dir>/tex/<key>_{albedo,normal,roughness,metalness}[_512].png, <dir>/tex/<key>-stageb-facts.json and
  <dir>/<key>_stageb.blend (LOD0, LOD1, LOD2 with the game materials, maps packed).
"""
import bpy, bmesh, os, sys, math, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import matlib as ML
import fig_schemes as FS

A = sys.argv[sys.argv.index("--") + 1:]
KEY = A[0]
OPT = dict(a.split("=", 1) for a in A[1:] if "=" in a)
SIZE = int(OPT.get("size", 1024))
SMALL = SIZE // 2
SAMPLES = int(OPT.get("samples", 16))
GAP, BLEED = 4, 8
S = FS.SCHEMES[KEY]
DIR = os.path.join(HERE, os.path.dirname(S["file"]))
TEX = os.path.join(DIR, "tex")
os.makedirs(TEX, exist_ok=True)
sc = bpy.context.scene
vl = bpy.context.view_layer
ob = bpy.data.objects[S["prefix"] + "_LOD0"]
me = ob.data
facts = {"figurehead": KEY, "size": SIZE, "samples": SAMPLES, "lod0_triangles": sum(len(p.vertices) - 2 for p in me.polygons)}

# ------------------------------------------------------------------ materials per face
bm = bmesh.new()
bm.from_mesh(me)
names, slots, report = S["classify"](bm)
bm.free()
mats = S["materials"]()
me.materials.clear()
for n in names:
    me.materials.append(mats[n])
for p in me.polygons:
    p.material_index = slots.get(p.index, 0)
facts["parts"] = report
facts["faces_per_material"] = {n: sum(1 for p in me.polygons if p.material_index == i) for i, n in enumerate(names)}
print("PARTS", report)

# ------------------------------------------------------------------ the atlas
uv = me.uv_layers[0] if len(me.uv_layers) else me.uv_layers.new(name="UVMap")   # (the ambient whale had none)
uv.name = "UVMap"
me.uv_layers.active = uv
uv.active_render = True
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
vl.objects.active = ob
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_mode(type="FACE")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(66), margin_method="FRACTION", island_margin=GAP / SIZE,
                         area_weight=0.0, correct_aspect=True, scale_to_bounds=False)
bpy.ops.object.mode_set(mode="OBJECT")
uvd = me.uv_layers["UVMap"].data
uv_area, area3, outside = 0.0, 0.0, 0
for p in me.polygons:
    pts = [uvd[li].uv for li in p.loop_indices]
    outside += any(not (0.0 <= c.x <= 1.0 and 0.0 <= c.y <= 1.0) for c in pts)
    for k in range(1, len(pts) - 1):
        uv_area += abs((pts[k].x - pts[0].x) * (pts[k + 1].y - pts[0].y) - (pts[k + 1].x - pts[0].x) * (pts[k].y - pts[0].y)) / 2
    area3 += p.area
facts["atlas"] = {"method": "smart_project 66 deg", "faces_outside_0_1": outside, "fill_pct": round(100 * uv_area, 1),
                  "texels_per_metre": round(SIZE * math.sqrt(uv_area / area3)),
                  "texels_per_metre_512": round(SMALL * math.sqrt(uv_area / area3)), "surface_m2": round(area3, 3)}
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
    im = bpy.data.images.new("%s_%s" % (KEY, key), SIZE, SIZE, alpha=False, float_buffer=False)
    im.colorspace_settings.name = "Non-Color" if data else "sRGB"
    imgs[key] = im
for m in me.materials:
    t = m.node_tree.nodes.new("ShaderNodeTexImage")
    t.name = "BAKE_TARGET"
    m.node_tree.nodes.active = t


def principled(nt):
    return next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")


def output(nt):
    return next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")


def route(m, socket_name):
    """Show one Principled input as plain emission (EMIT bake), or the real shader again (None)."""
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
    for m in me.materials:
        m.node_tree.nodes["BAKE_TARGET"].image = imgs[key]
        route(m, sock)
    t0 = time.time()
    if sock is None:
        sc.render.bake.normal_space = "TANGENT"
        sc.render.bake.normal_g = "POS_Y"
        bpy.ops.object.bake(type="NORMAL", margin=BLEED, use_clear=True)
    else:
        bpy.ops.object.bake(type="EMIT", margin=BLEED, use_clear=True)
    secs[key] = round(time.time() - t0, 1)
    imgs[key].filepath_raw = os.path.join(TEX, imgs[key].name + ".png")
    imgs[key].file_format = "PNG"
    imgs[key].save()
    print("BAKED", key, secs[key], "s")
facts["bake_seconds"] = secs
for m in me.materials:
    for nm in ("BAKE_TARGET", "BAKE_EMIT"):
        if nm in m.node_tree.nodes:
            m.node_tree.nodes.remove(m.node_tree.nodes[nm])
    route(m, None)
small = {}
for key, _, _ in KEYS:
    buf = np.empty(SIZE * SIZE * 4, dtype=np.float32)
    imgs[key].pixels.foreach_get(buf)
    s = bpy.data.images.new("%s_%s_%d" % (KEY, key, SMALL), SIZE, SIZE, alpha=False, float_buffer=False)
    s.colorspace_settings.name = imgs[key].colorspace_settings.name
    s.pixels.foreach_set(buf)
    del buf
    s.scale(SMALL, SMALL)
    s.filepath_raw = os.path.join(TEX, "%s_%s_%d.png" % (KEY, key, SMALL))
    s.file_format = "PNG"
    s.save()
    small[key] = s


# ------------------------------------------------------------------ game material, LODs
def game_material(label, maps):
    """What Roblox gets: the four maps on UVMap (one SurfaceAppearance on the figurehead MeshPart)."""
    g = ML.N("G_%s_%s" % (S["prefix"], label))
    uvn = g.node("ShaderNodeUVMap", uv_map="UVMap")
    tn = {}
    for key, _, _ in KEYS:
        maps[key].filepath = maps[key].filepath_raw
        maps[key].pack()
        t = g.node("ShaderNodeTexImage", image=maps[key], interpolation="Linear")
        g.nt.links.new(uvn.outputs[0], t.inputs[0])
        tn[key] = t
    nmap = g.node("ShaderNodeNormalMap", space="TANGENT", uv_map="UVMap")
    g.nt.links.new(tn["normal"].outputs[0], nmap.inputs["Color"])
    g.set(color=tn["albedo"].outputs[0], rough=tn["roughness"].outputs[0], metal=tn["metalness"].outputs[0],
          normal=nmap.outputs[0])
    return g.mat


def drop_small_parts(me, min_area):
    """Delete the loose parts smaller than min_area (m2): thin carved pieces (crest blades, belly plates, eyes) that a
    hard decimation would tear into shards. The main body, the tail and the bracket stay. Returns the faces removed."""
    bm = bmesh.new()
    bm.from_mesh(me)
    seen, kill = set(), []
    for f in bm.faces:
        if f.index in seen:
            continue
        seen.add(f.index)
        stack, comp = [f], []
        while stack:
            x = stack.pop()
            comp.append(x)
            for e in x.edges:
                for g in e.link_faces:
                    if g.index not in seen:
                        seen.add(g.index)
                        stack.append(g)
        if sum(c.calc_area() for c in comp) < min_area:
            kill.extend(comp)
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bm.to_mesh(me)
    bm.free()
    return len(kill)


def decimated(src, suffix, target, min_part=0.0):
    """An edge-collapse copy of LOD0 that keeps UV seams (so the same maps fit), on the same mount. min_part: first drop
    the loose parts smaller than that (m2; the Sea Serpent's LOD2, 6 Dec: its thin crests broke into shards)."""
    o = bpy.data.objects.new(src.name.replace("_LOD0", suffix), src.data.copy())
    for c in src.users_collection:
        c.objects.link(o)
    o.matrix_world = src.matrix_world.copy()
    if min_part > 0:
        facts["%s_dropped_faces" % suffix.strip("_").lower()] = drop_small_parts(o.data, min_part)
    tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if tris > target:
        md = o.modifiers.new("D", "DECIMATE")
        md.decimate_type = "COLLAPSE"
        md.ratio = target / tris
        md.delimit = {"SEAM", "UV"}
        md.use_collapse_triangulate = True
        dg = bpy.context.evaluated_depsgraph_get()
        dec = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        o.modifiers.clear()
        old = o.data
        o.data = dec
        dec.name = o.name
        bpy.data.meshes.remove(old)
        for p in dec.polygons:
            p.use_smooth = True
    return o


big = game_material(str(SIZE), imgs)
lite = game_material(str(SMALL), small)
l1 = decimated(ob, "_LOD1", S["lod1"])
l2 = decimated(ob, "_LOD2", S["lod2"], S.get("lod2_min_part", 0.0))
for o, m in ((ob, big), (l1, lite), (l2, lite)):
    o.data.materials.clear()
    o.data.materials.append(m)
    for p in o.data.polygons:                        # the gilt faces pointed at slot 1, which is gone
        p.material_index = 0
for o in (ob, l1, l2):                               # bake-only helper data (the serpent's belly weight) never ships
    for a in [a.name for a in o.data.attributes if a.name.startswith("bake_")]:
        o.data.attributes.remove(o.data.attributes[a])
facts["lod1_triangles"] = sum(len(p.vertices) - 2 for p in l1.data.polygons)
facts["lod2_triangles"] = sum(len(p.vertices) - 2 for p in l2.data.polygons)
facts["roblox"] = "one MeshPart per LOD, one SurfaceAppearance (albedo, normal, roughness, metalness); not imported yet"
with open(os.path.join(TEX, "%s-stageb-facts.json" % KEY), "w") as fh:
    json.dump(facts, fh, indent=1)
for o in list(bpy.data.objects):                     # keep the figurehead LODs and the mount only
    if o.type == "MESH" and not o.name.startswith(S["prefix"]):
        bpy.data.objects.remove(o)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DIR, "%s_stageb.blend" % KEY.replace("-", "_")), check_existing=False)
print("FACTS", json.dumps(facts))
