"""Put one approved building onto the shared baked texture sets (Q3 materials approved for baking, Q10 export
approach approved, 3 Dec). The geometry stays the approved LOD0 / LOD1; only UVs and materials change, plus one
invisible cut: each rubble or limewashed wall is split at the top of its damp band (0.69 m above the plinth), so the
band can use the TRIM strip that continues the wall tile.

  blender -b <b>/<b>_lods.blend --factory-startup --python bake/apply_bakes.py --
  -> <b>/<b>_baked.blend (collections LOD0, LOD1; objects <Name>_LOD0 / _LOD1; materials TW_<SET>), <b>/<b>-baked.json

UVMap (the first UV layer, the one Roblox reads) holds the game UVs; the builder's UVs in metres move to UVMetres.
Each house's own character (stone tint, slate shade, limewash tone) is a tint per part: the custom property
tw_tint_<SET> on the object (read by the material in Blender) and "tint" in the json, for SurfaceAppearance.Color in
Roblox (to be verified in Studio, like everything about the import).
"""
import bpy, bmesh, os, sys, json, math
from mathutils import Vector, Color

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
import atlas as AT
import harbor_materials as HM

NAME = os.path.basename(bpy.data.filepath).replace("_lods.blend", "")
DIR = os.path.dirname(bpy.data.filepath)
PAL = HM.BUILDING_PALETTE[NAME]
P = HM.PALETTES[PAL]
SETS = AT.load_sets()
with open(os.path.join(AT.SETS_DIR, "DETAIL_%s.json" % PAL)) as fh:
    DET = json.load(fh)
WALLSET = "LIMEWASH" if P["wash"] else "RUBBLE"
FOOT_M = SETS[WALLSET]["foot"]["metres"]
TRIM = SETS["TRIM"]
TRIM_ROWS = TRIM["strips"]
TRIM_PX = TRIM["px"][1]


def hexrgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]


def tints():
    """sRGB multipliers per set for this house (1 = as baked)."""
    one = [1.0, 1.0, 1.0]
    out = {}
    # rubble: the palette's stone tint is a pure multiply in the recipe
    stone = hexrgb(P["tint"]) if P["tint"] else one
    if WALLSET == "RUBBLE":
        out["RUBBLE"] = stone
    else:
        # limewash baked with wash #e0d6c2 and no stone tint: the wash covers about 65 % of the wall, so the tint is
        # the area-weighted mix of this house's wash (relative to the baked one) and its stone tint
        base, mine = hexrgb("#e0d6c2"), hexrgb(P["wash"])
        out["LIMEWASH"] = [round(0.65 * min(1.0, m / b) + 0.35 * s, 4) for m, b, s in zip(mine, base, stone)]
    out["TRIM"] = out[WALLSET]                   # the foot band carries the wall's tint (the footing takes it too)
    sl = hexrgb("#555259")                       # SLATE was baked with the highest channel of the four roofs
    out["SLATE"] = [round(min(1.0, r / b), 4) for r, b in zip(hexrgb(P["roof"]), sl)]
    if NAME == "lighthouse":
        # Q11 asked for the white lighthouse to sit in its surroundings rather than glare: old lime render that has
        # weathered a little grey and warm (it stays the whitest thing in the harbor)
        out["PLASTER"] = [0.8, 0.78, 0.74]           # (0.86 still glowed in the sea view of the harbor)
    for k in ("DRESSED", "TIMBER", "METAL", "PLASTER", "DETAIL_" + PAL, "LANTERNGLASS"):
        out.setdefault(k, one)
    return out


TINT = tints()


# ------------------------------------------------------------------ materials (image textures, shared by every house)
def set_material(setname):
    name = "TW_" + setname
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    if setname == "LANTERNGLASS":                 # not baked: Roblox glass (transparency) at integration
        bsdf.inputs["Base Color"].default_value = (0.02, 0.025, 0.03, 1)
        bsdf.inputs["Roughness"].default_value = 0.05
        return m
    d = os.path.join(AT.SETS_DIR, setname)

    def tex(kind, cs):
        p = os.path.join(d, kind + ".png")
        if not os.path.exists(p):
            return None
        img = bpy.data.images.load(p, check_existing=True)
        img.colorspace_settings.name = cs
        t = nt.nodes.new("ShaderNodeTexImage")
        t.image = img
        t.extension = "REPEAT"
        t.interpolation = "Cubic"
        return t
    c = tex("color", "sRGB")
    attr = nt.nodes.new("ShaderNodeAttribute")
    attr.attribute_type = "OBJECT"
    attr.attribute_name = "tw_tint_" + setname
    mul = nt.nodes.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 1.0
    nt.links.new(c.outputs["Color"], mul.inputs[6])
    nt.links.new(attr.outputs["Color"], mul.inputs[7])
    nt.links.new(mul.outputs[2], bsdf.inputs["Base Color"])
    r = tex("rough", "Non-Color")
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(r.outputs["Color"], sep.inputs[0])
    nt.links.new(sep.outputs[0], bsdf.inputs["Roughness"])
    n = tex("normal", "Non-Color")
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(n.outputs["Color"], nm.inputs["Color"])
    nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    mt = tex("metal", "Non-Color")
    if mt is not None:
        sm = nt.nodes.new("ShaderNodeSeparateColor")
        nt.links.new(mt.outputs["Color"], sm.inputs[0])
        nt.links.new(sm.outputs[0], bsdf.inputs["Metallic"])
    return m


# ------------------------------------------------------------------ mapping
def hash01(k, a=0.6180339):
    return (k * a) % 1.0


def wall_dir_offset(n):
    """A different tile offset for each wall direction, so the same stones never line up across a corner."""
    key = (round(n.x), round(n.y))
    return {(0, -1): 0.0, (1, 0): 0.37, (0, 1): 0.71, (-1, 0): 0.19}.get(key, 0.53)


def horiz_right(n):
    h = Vector((-n.y, n.x, 0.0))
    return h.normalized() if h.length > 1e-6 else Vector((1, 0, 0))


def map_building(ob, fp, foot, zbase, stats):
    me = ob.data
    bm = bmesh.new()
    bm.from_mesh(me)
    old = [m.name.split(".")[0] if m else "" for m in me.materials]
    # 1. the invisible cut at the top of the damp band (wall faces only)
    zc = zbase + FOOT_M
    wall = [f for f in bm.faces if old[f.material_index] == "Stone"]
    geom = list({v for f in wall for v in f.verts}) + list({e for f in wall for e in f.edges}) + wall
    bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, zc), plane_no=(0, 0, 1))
    bm.faces.ensure_lookup_table()
    uv_src = bm.loops.layers.uv["UVMap"]
    uv_m = bm.loops.layers.uv.new("UVMetres")
    for f in bm.faces:
        for lp in f.loops:
            lp[uv_m].uv = lp[uv_src].uv
    uvl = uv_src                                  # UVMap is rewritten with the game UVs
    sets_used = []

    def mat_index(setname):
        if setname not in sets_used:
            sets_used.append(setname)
        return sets_used.index(setname)

    side = DET["side_m"]
    regions = DET["regions"]
    glass_k = 0
    for slot, faces in AT.pieces(bm, me):
        pk = faces[0].index
        if slot == "Stone":
            for f in faces:
                n = f.normal
                cz = f.calc_center_median().z
                vertical = abs(n.z) < 0.3
                band = vertical and cz < zc - 1e-4      # after the cut every wall face is wholly below or above it
                f.material_index = mat_index("TRIM" if band else WALLSET)
                r = horiz_right(n)
                off = wall_dir_offset(n)
                tu, tv = SETS[WALLSET]["tile_m"]
                for lp in f.loops:
                    p = lp.vert.co
                    if not vertical:
                        lp[uvl].uv = (p.x / tu + off, p.y / tv)
                    elif band:
                        r0, r1 = TRIM_ROWS["rubble_foot" if WALLSET == "RUBBLE" else "wash_foot"]
                        row = r0 + max(p.z - zbase, 0.0) / FOOT_M * (r1 - r0)   # (below the plinth top: hidden)
                        lp[uvl].uv = (p.dot(r) / tu + off, row / TRIM_PX)
                    else:
                        lp[uvl].uv = (p.dot(r) / tu + off, (p.z - zbase) / tv)
            stats["wall_faces"] = stats.get("wall_faces", 0) + len(faces)
        elif slot == "Dressed":
            lo, hi = AT.bbox(faces)
            is_plinth = foot is not None and lo.z < 0.05 and hi.z <= foot[0] + 0.01 and (hi - lo).x > 2.0
            ou, ov = hash01(pk), hash01(pk, 0.4142)
            t = SETS["DRESSED"]["tile_m"][0]
            for f in faces:
                n = f.normal
                vertical = abs(n.z) < 0.3
                if is_plinth and vertical:
                    f.material_index = mat_index("TRIM")
                    r = horiz_right(n)
                    r0, r1 = TRIM_ROWS["footing"]
                    for lp in f.loops:
                        p = lp.vert.co
                        lp[uvl].uv = (p.dot(r) / TRIM["tile_u_m"], (r0 + min(p.z, 1.0) / SETS["FOOTING"]["metres"] * (r1 - r0)) / TRIM_PX)
                else:
                    f.material_index = mat_index("DRESSED")
                    r = horiz_right(n)
                    for lp in f.loops:
                        p = lp.vert.co
                        uv = (p.x, p.y) if not vertical else (p.dot(r), p.z)
                        lp[uvl].uv = (uv[0] / t + ou, uv[1] / t + ov)
        elif slot == "Roof":
            tu, tv = SETS["SLATE"]["tile_m"]
            for f in faces:
                f.material_index = mat_index("SLATE")
                n = f.normal
                if 0.2 < abs(n.z) < 0.97:            # a slope: U along the eaves, V down the slope
                    d = (Vector((0, 0, -1)) - n * (-n.z)).normalized()
                    r = d.cross(n).normalized()
                    for lp in f.loops:
                        p = lp.vert.co
                        lp[uvl].uv = (p.dot(r) / tu, p.dot(d) / tv)
                else:
                    r = horiz_right(n)
                    for lp in f.loops:
                        p = lp.vert.co
                        uv = (p.x, p.y) if abs(n.z) >= 0.97 else (p.dot(r), p.z)
                        lp[uvl].uv = (uv[0] / tu, uv[1] / tv)
        elif slot in AT.TILE_SLOT:                 # Timber, Iron, Plaster: builder UVs (metres, grain along U)
            setname = AT.TILE_SLOT[slot]
            tu, tv = SETS[setname]["tile_m"]
            ou, ov = (hash01(pk), hash01(pk, 0.4142)) if setname != "PLASTER" else (0.0, 0.0)
            for f in faces:
                f.material_index = mat_index(setname)
                for lp in f.loops:
                    u, v = lp[uv_m].uv
                    lp[uvl].uv = (u / tu + ou, v / tv + ov)
        elif slot in AT.DETAIL_SLOTS:
            t = AT.classify(slot, faces)
            if t == "lantern":
                for f in faces:
                    f.material_index = mat_index("LANTERNGLASS")
                continue
            if t == "glass":
                t = "glass_a" if glass_k % 2 == 0 else "glass_b"
                glass_k += 1
            for f in faces:
                f.material_index = mat_index("DETAIL_" + PAL)
            if AT.DETAIL_TYPES[t]["kind"] == "card":
                AT.card_uvs(faces, uvl, fp, t, regions[t], side, back="main")
            else:
                AT.uv_region(faces, uv_m, uvl, regions[t], side)
            stats.setdefault("detail", {}).setdefault(t, 0)
            stats["detail"][t] += 1
        else:
            stats.setdefault("unmapped", []).append(slot)
    # the new slot list goes on BEFORE the faces are written back: clearing a mesh's materials afterwards resets
    # every face to slot 0 (3 Dec evening: the first apply put the whole house on TRIM)
    me.materials.clear()
    for s in sets_used:
        me.materials.append(set_material(s))
    bm.to_mesh(me)
    bm.free()
    for s in set(list(TINT) + sets_used):
        tl = [c ** 2.2 for c in TINT.get(s, [1, 1, 1])]   # sRGB multiplier -> linear (a power law commutes with x)
        ob["tw_tint_" + s] = tl
    # UVMap first (the layer Roblox reads), UVMetres kept for later bakes
    me.uv_layers.active = me.uv_layers["UVMap"]
    me.uv_layers["UVMap"].active_render = True
    return sets_used


sc = bpy.context.scene
lods = {}
for o in sc.objects:
    if o.type == "MESH":
        cols = [c.name for c in o.users_collection]
        if "LOD0" in cols:
            lods[0] = o
        elif "LOD1" in cols:
            lods[1] = o
bm0 = bmesh.new()
bm0.from_mesh(lods[0].data)
FP = AT.footprint(bm0, lods[0].data)
mats0 = [m.name.split(".")[0] for m in lods[0].data.materials]
zs = [v.co.z for f in bm0.faces if mats0[f.material_index] == "Stone" for v in f.verts]
bm0.free()
FOOT = HM.find_footing([lods[0]])
# the wall mesh runs down to the paving behind the plinth: the visible wall, and its damp band, start on the plinth
ZBASE = FOOT[0] if FOOT else (min(zs) if zs else 0.0)
facts = dict(building=NAME, palette=PAL, wall_set=WALLSET, wall_base_m=round(ZBASE, 3), damp_band_m=FOOT_M,
             footing=FOOT, tint=TINT, lods={})
pretty = {"harbor-house": "HarborHouse", "townhouse-narrow": "TownhouseNarrow", "townhouse-wide": "TownhouseWide",
          "fisherman-cottage": "FishermanCottage", "lighthouse": "Lighthouse"}[NAME]
for k, ob in sorted(lods.items()):
    stats = {}
    used = map_building(ob, FP, FOOT, ZBASE, stats)
    ob.name = "%s_LOD%d" % (pretty, k)
    ob.data.name = ob.name
    per = {}
    for p in ob.data.polygons:
        s = used[p.material_index]
        per[s] = per.get(s, 0) + len(p.vertices) - 2
    facts["lods"]["LOD%d" % k] = dict(object=ob.name, parts=len(used), tris=sum(per.values()), per_set=per, **stats)
    print("BAKED-MAP %s LOD%d: %d parts, %d tris %s" % (NAME, k, len(used), sum(per.values()), per))
bpy.ops.file.make_paths_relative()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DIR, NAME + "_baked.blend"), copy=True)
with open(os.path.join(DIR, NAME + "-baked.json"), "w") as fh:
    json.dump(facts, fh, indent=1)
print("WROTE", os.path.join(DIR, NAME + "_baked.blend"))
