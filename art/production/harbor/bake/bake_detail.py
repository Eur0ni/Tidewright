"""Bake one palette's DETAIL atlas (shutters, doors, window frames, glass, plants, chimney pots, the brass ring) from
representative pieces of a real approved building, in place, with the approved v2 recipes: worn paint on the real
edges, occlusion from the wall and the reveal, the curtain behind the real pane.

  blender -b <b>/<b>_lods.blend --factory-startup --python bake/bake_detail.py -- <palette> [samples=16]
  -> bake/sets/DETAIL_<palette>/color.png, normal.png, rough.png, regions.jpg (the atlas with region outlines)

Each region holds one piece (the largest of its type in this building); apply_bakes.py maps every piece of that
type, in every building of the palette, onto it. The baked piece is lifted out of the building into its own object
(same coordinates, so the recipes' object-space noise and height wear are unchanged) and removed from the building,
so nothing coincides with it during the bake.
"""
import bpy, bmesh, os, sys, json, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
import matlib as ML
import harbor_materials as HM
import atlas as AT

A = sys.argv[sys.argv.index("--") + 1:]
PAL = A[0]
OPT = dict(a.split("=", 1) for a in A[1:] if "=" in a)
SAMPLES = int(OPT.get("samples", 16))
t0 = time.time()
sc = bpy.context.scene
lod0 = next(o for o in sc.objects if o.type == "MESH" and "LOD0" in [c.name for c in o.users_collection])
for o in list(sc.objects):                       # only LOD0 takes part (LOD1 would coincide with it)
    if o.type == "MESH" and o is not lod0:
        bpy.data.objects.remove(o, do_unlink=True)

# the approved v2 materials, exactly as texture_harbor.py assigns them
FOOT = HM.find_footing([lod0])
MATS = HM.recipes(PAL, "v2", FOOT)
made = {}
for i, m in enumerate(lod0.data.materials):
    base = m.name.split(".")[0] if m else None
    if base in MATS:
        if base not in made:
            made[base] = MATS[base]()
        lod0.data.materials[i] = made[base]
slot_names = [m.name.split(".")[0] for m in lod0.data.materials]
slot_of = {}
for i, m in enumerate(lod0.data.materials):
    for k, v in made.items():
        if v == m:
            slot_of[i] = k

me = lod0.data
bm = bmesh.new()
bm.from_mesh(me)
bm.faces.ensure_lookup_table()
uv_src = bm.loops.layers.uv.active
fp = AT.footprint(bm, me)
side, regions = AT.pack_detail()

# representatives: the largest piece of each type (glass: the two largest panes on different windows)
cands = {}
for slot, faces in AT.pieces(bm, me):
    base = slot_of.get(faces[0].material_index, slot)
    t = AT.classify(base, faces)
    if t is None or t == "lantern":
        continue
    lo, hi = AT.bbox(faces)
    cands.setdefault(t, []).append((sorted(hi - lo, reverse=True), (lo + hi) / 2, faces))
reps = {}
for t, lst in cands.items():
    lst.sort(key=lambda c: -(c[0][0] * c[0][1]))
    if t == "glass":
        reps["glass_a"] = lst[0]
        far = max(lst[1:], key=lambda c: (c[1] - lst[0][1]).length) if len(lst) > 1 else lst[0]
        reps["glass_b"] = far
    else:
        reps[t] = lst[0]
print("REPRESENTATIVES", {t: [round(x, 2) for x in r[0]] for t, r in reps.items()})

# lift each representative out into its own object, with its region UVs
rep_objs = []
dead = set()
for t, (dims, ctr, faces) in reps.items():
    nb = bmesh.new()
    uvl = nb.loops.layers.uv.new("UVMap")
    vmap = {}
    src_uv = {}
    for f in faces:
        vs = []
        for v in f.verts:
            if v.index not in vmap:
                vmap[v.index] = nb.verts.new(v.co)
            vs.append(vmap[v.index])
        nf = nb.faces.new(vs)
        nf.material_index = f.material_index
        nf.smooth = f.smooth
        src_uv[nf] = [lp[uv_src].uv.copy() for lp in f.loops]
        dead.add(f.index)
    nb.normal_update()
    if AT.DETAIL_TYPES[t]["kind"] == "card":
        AT.card_uvs(list(nb.faces), uvl, fp, t, regions[t], side, back="dump")
    else:
        ox, oy = regions[t]
        for nf in nb.faces:
            for lp, uv in zip(nf.loops, src_uv[nf]):
                lp[uvl].uv = ((ox + max(uv[0], 0.0)) / side, (oy + max(uv[1], 0.0)) / side)
    nme = bpy.data.meshes.new("rep_" + t)
    nb.to_mesh(nme)
    nb.free()
    for m in me.materials:
        nme.materials.append(m)
    ob = bpy.data.objects.new("rep_" + t, nme)
    ob.matrix_world = lod0.matrix_world.copy()
    sc.collection.objects.link(ob)
    rep_objs.append(ob)
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.index in dead], context="FACES_ONLY")
bm.to_mesh(me)
bm.free()

# bake: every representative into the same three images
ML.cycles(sc, SAMPLES, (64, 64))
sc.cycles.samples = SAMPLES
b = sc.render.bake
b.margin = 6
b.margin_type = "EXTEND"
b.use_clear = True
out = os.path.join(AT.SETS_DIR, "DETAIL_" + PAL)
os.makedirs(out, exist_ok=True)
used = sorted({m for ob in rep_objs for m in ob.data.materials if m}, key=lambda m: m.name)
for kind, cs in (("color", "sRGB"), ("normal", "Non-Color"), ("rough", "Non-Color")):
    img = bpy.data.images.new("DETAIL_%s_%s" % (PAL, kind), AT.DETAIL_PX, AT.DETAIL_PX, alpha=False, float_buffer=False)
    img.colorspace_settings.name = cs
    nodes = []
    for m in used:
        nt = m.node_tree
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = img
        for n in nt.nodes:
            n.select = False
        tex.select = True
        nt.nodes.active = tex
        nodes.append((nt, tex))
    bpy.ops.object.select_all(action="DESELECT")
    for ob in rep_objs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = rep_objs[0]
    tb = time.time()
    if kind == "color":                         # Base Color through emission: the brass ring is a metal
        relinks = []
        for m in used:
            nt = m.node_tree
            bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
            outn = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
            em = nt.nodes.new("ShaderNodeEmission")
            inp = bsdf.inputs["Base Color"]
            if inp.is_linked:
                nt.links.new(inp.links[0].from_socket, em.inputs["Color"])
            else:
                em.inputs["Color"].default_value = tuple(inp.default_value)
            relinks.append((nt, outn, outn.inputs["Surface"].links[0].from_socket, em))
            nt.links.new(em.outputs[0], outn.inputs["Surface"])
        bpy.ops.object.bake(type="EMIT")
        for nt, outn, src, em in relinks:
            nt.links.new(src, outn.inputs["Surface"])
            nt.nodes.remove(em)
    elif kind == "normal":
        b.normal_space = "TANGENT"
        bpy.ops.object.bake(type="NORMAL")
    else:
        bpy.ops.object.bake(type="ROUGHNESS")
    print("BAKED DETAIL %s %s %.0fs" % (PAL, kind, time.time() - tb))
    img.filepath_raw = os.path.join(out, kind + ".png")
    img.file_format = "PNG"
    img.save()
    for nt, tex in nodes:
        nt.nodes.remove(tex)

facts = dict(palette=PAL, building=os.path.basename(bpy.data.filepath), px=AT.DETAIL_PX, side_m=round(side, 4),
             px_per_m=round(AT.DETAIL_PX / side, 1), regions={t: [round(x, 4) for x in xy] for t, xy in regions.items()},
             baked=sorted(reps), missing=sorted(set(AT.DETAIL_TYPES) - set(reps)), samples=SAMPLES,
             seconds=round(time.time() - t0))
with open(os.path.join(AT.SETS_DIR, "DETAIL_%s.json" % PAL), "w") as fh:
    json.dump(facts, fh, indent=1)
print("DETAIL", json.dumps(facts))
