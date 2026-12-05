"""Bake the approved harbor building materials (Q3, approved 3 Dec) into shared, repeating texture sets for Roblox.

  blender -b --factory-startup --python bake_sets.py -- <SET> [samples=8]
      SET = RUBBLE | LIMEWASH | PLASTER | DRESSED | SLATE | TIMBER | METAL | FOOTING | TRIM
  -> sets/<SET>/color.png, normal.png, rough.png (+ metal.png), foot_*.png for the walls, tile3x3.jpg (seam check)

Why repeating sets (the export approach approved in Q10): the spawn street is seen from 2-20 m, so walls need about
400 pixels per metre. One unique texture per building at that density would cost gigabytes; one repeating 1024 tile
per material costs one set for the whole harbor. Each house keeps its own colour through a tint (SurfaceAppearance
Color in Roblox, a per-object tint in Blender) and the foot of every wall keeps its damp band through a separate
strip set (TRIM) that continues the wall tile exactly.

How a tile is made: the approved procedural recipe is baked onto a flat plane in a calm part of the wall (no damp,
no salt: those belong to the foot strip), a little larger than the tile. The plane is then folded into a seamless
tile by two minimum-error cuts (image quilting): the left edge takes over what lies just right of the tile, the top
edge what lies just below it, each joined along the path where the two differ least (usually a mortar joint). The
same cuts are applied to every map, so colour, normal and roughness stay registered.

What a flat bake cannot keep, and is listed in the review notes: occlusion from the real building (corners, under
sills) and the runoff and dirt tied to one building's shape. The damp foot, footing and salt band are kept (TRIM).
"""
import bpy, bmesh, os, sys, json, math, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "tools"))
import matlib as ML

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
SET = A[0].upper() if A else "RUBBLE"
OPT = dict(a.split("=", 1) for a in A[1:] if "=" in a)
SAMPLES = int(OPT.get("samples", 8))   # per pixel at 1:1; anti-aliasing only (no lighting in these bakes)
OUT = os.path.join(HERE, "sets")

# height of the damp band at the foot of a wall (m) and of the footing strip, in TRIM pixels (2.4 m = 1024 px)
TRIM_PX, TRIM_M = 1024, 2.4
FOOT_ROWS = 294                 # 0.689 m of wall above the plinth
FOOTING_ROWS = 427              # 1.0 m: the tallest plinth (lighthouse)
WALL_BASE = 0.4                 # height above the paving the foot strip is baked for (plinth tops 0.3-0.5 m)
TRIM_LAYOUT = {"footing": [0, FOOTING_ROWS], "rubble_foot": [430, 430 + FOOT_ROWS],
               "wash_foot": [727, 727 + FOOT_ROWS]}

# ------------------------------------------------------------------ the sets
# tile = metres covered by the image (u, v); px = image size; plane = "wall" (vertical, like a front wall) or "roof"
SETS = {
    "RUBBLE":   dict(tile=(2.4, 2.4), px=1024, plane="wall", foot="rubble_foot", equalize=(0.35, 0.6), flatten=(3, 1.0),
                     recipe=lambda: ML.rubble_wall("bake_rubble", wash=None, tint=None)),
    "LIMEWASH": dict(tile=(2.4, 2.4), px=1024, plane="wall", foot="wash_foot", equalize=(0.35, 0.6), flatten=(3, 1.0),
                     recipe=lambda: ML.rubble_wall("bake_wash", wash="#e0d6c2", tint=None)),
    "PLASTER":  dict(tile=(2.4, 2.4), px=1024, plane="wall", equalize=(0.35, 0.6), flatten=(3, 1.0), recipe=lambda: ML.plaster("bake_plaster")),
    "DRESSED":  dict(tile=(1.6, 1.6), px=1024, plane="wall", equalize=(0.3, 0.4), flatten=(3, 1.0),   # flatten: Q12 review (checker)
                     recipe=lambda: ML.dressed_stone("bake_dressed", style="v2", footing=None, damp=0.85)),
    # slate: 8 slates (0.32 m) across, 10 courses down the slope; baked from above like the recipe's main
    # projection, the courses 0.17 m apart on plan = about 0.23 m along a 43 degree roof
    "SLATE":    dict(tile=(2.56, 2.32), px=1024, plane="roof", plan_v=1.7, equalize=(0.35, 0.5),
                     recipe=lambda: ML.slate("bake_slate", "#555259")),   # each channel the highest of the four roofs: every roof is a tint of it (<= 1)
    "TIMBER":   dict(tile=(1.6, 1.6), px=1024, plane="wall", uv_metres=True, equalize=(0.3, 0.4),
                     recipe=lambda: ML.timber("bake_timber", "dark_structural", coords="UV", weather=0.36, style="v2")),
    "METAL":    dict(tile=(1.0, 1.0), px=512, plane="wall", metal=True,
                     recipe=lambda: ML.metal("bake_metal", "worn_iron")),
    # 4 Dec (landmarks approved): the landmarks' doors, shop fronts and frames are bigger than the house pieces the
    # per-palette DETAIL atlases were sized for, so those pieces get these repeating sets instead (the five houses
    # keep exactly their atlases). PAINTED is the approved painted oak in a pale neutral paint: each part takes its
    # palette colour (shutter, door, frame) as a tint. GLASS is the v2 window glass without its curtains (as a tile they
    # became blotches with hard seams: matlib.shop_glass). CANVAS is the canvas recipe for the Chandler's sails and the
    # warehouse awnings.
    "PAINTED":  dict(tile=(1.6, 1.6), px=1024, plane="wall", uv_metres=True, equalize=(0.3, 0.4),
                     recipe=lambda: ML.painted_wood("bake_painted", "#efebe3", "door_oak", wear=0.3, style="v2")),
    "GLASS":    dict(tile=(1.6, 1.6), px=512, plane="wall", equalize=(0.3, 0.4),
                     recipe=lambda: ML.shop_glass("bake_glass")),
    "CANVAS":   dict(tile=(1.6, 1.6), px=512, plane="wall", equalize=(0.3, 0.4),
                     recipe=lambda: ML.canvas("bake_canvas")),
    # the approved v2 setts (Q12/Q13 "refined cobblestones"), baked flat from above (plan_v = tile: no slope): the
    # merchant house's forecourt now, the harbor paving at integration
    # (a 2 m tile showed its repeat as chevrons of dark joints at 3 x 3: 3.2 m, and flattened like the walls)
    "COBBLES":  dict(tile=(3.2, 3.2), px=1024, plane="roof", plan_v=3.2, equalize=(0.3, 0.4), flatten=(3, 1.0),
                     recipe=lambda: ML.cobbles("bake_cobbles", space="Object", style="v2")),
}
OV_FRAC = 0.125                 # overlap for the cuts: 1/8 of the tile (128 px of 1024)


# ------------------------------------------------------------------ helpers
def zpatch(kind, value=4.0, z0=0.0, base=WALL_BASE):
    """The recipes read height (damp, salt, wear low down) from object z. For the tile: a constant height in the calm
    part of a wall. For the foot strip: the real height above the paving."""
    def zpos(self, space="Object"):
        if kind == "const":
            return value
        s = self.node("ShaderNodeSeparateXYZ")
        self.nt.links.new(self.tc().outputs[space], s.inputs[0])
        return self.add(self.sub(s.outputs[2], z0), base)
    ML.N.zpos = zpos


def flat_patches(kind):
    """On a flat plane three of the recipes' inputs are known exactly, so the bake skips computing them: the box
    projection has one plane (weight 1; the other two weigh under 1e-4), ambient occlusion is 1 (nothing occludes a
    flat plane) and the Bevel edge mask is 0 (no edges). Same pixels, a fraction of the work. (The first rubble bake
    without this spent 17 CPU-minutes on the colour map alone.) Never used for bakes from real geometry."""
    def planes(g, space="Object", jitter=0.0):
        s = g.node("ShaderNodeSeparateXYZ")
        g.nt.links.new(g.tc().outputs[space], s.inputs[0])
        a, b = (s.outputs[0], s.outputs[2]) if kind == "wall" else (s.outputs[0], s.outputs[1])
        c = g.node("ShaderNodeCombineXYZ")
        g.put(c.inputs[0], a)
        g.put(c.inputs[1], b)
        return [c.outputs[0]]
    ML._planes = planes
    ML._tri_weights = lambda g, sharp=4.0: [1.0]
    ML.N.ao = lambda self, distance, samples=8, inside=False: 1.0
    ML.N.edge = lambda self, radius, lo=0.985, hi=0.9: 0.0


def plane(name, x0, x1, b0, b1, kind="wall", uv_scale=None):
    """A plane covering x0..x1 and b0..b1 (z for walls, y for roofs), UVs 0..1 over it (or in metres)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    if kind == "wall":
        vs = [bm.verts.new(c) for c in ((x0, 0, b0), (x1, 0, b0), (x1, 0, b1), (x0, 0, b1))]
    else:
        vs = [bm.verts.new(c) for c in ((x0, b0, 0), (x1, b0, 0), (x1, b1, 0), (x0, b1, 0))]
    f = bm.faces.new(vs)
    uvl = bm.loops.layers.uv.new("UVMap")
    for lp, uv in zip(f.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp[uvl].uv = uv
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def bake(ob, mat, w, h, kind, cs):
    """Bake one map of mat on ob into a new w x h image; returns float array (h, w, 4) as stored (sRGB for colour)."""
    img = bpy.data.images.new("%s_%s" % (mat.name, kind), w, h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = cs
    nt = mat.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    for n in nt.nodes:
        n.select = False
    tex.select = True
    nt.nodes.active = tex
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    b = bpy.context.scene.render.bake
    b.margin = 0
    b.use_clear = True
    relink = None
    if kind == "color":                        # the recipe's Base Color itself (a DIFFUSE colour bake gives black
        emit_bake(nt, "Base Color")            # for metals: their diffuse albedo is zero)
    elif kind == "normal":
        b.normal_space = "TANGENT"
        bpy.ops.object.bake(type="NORMAL")
    elif kind == "rough":
        bpy.ops.object.bake(type="ROUGHNESS")
    elif kind == "metal":                       # Metallic has no bake pass either
        emit_bake(nt, "Metallic")
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    nt.nodes.remove(tex)
    return a.reshape(h, w, 4), img


def emit_bake(nt, socket):
    """Bake whatever feeds a Principled input by routing it through an emission shader for one EMIT bake."""
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    em = nt.nodes.new("ShaderNodeEmission")
    inp = bsdf.inputs[socket]
    if inp.is_linked:
        nt.links.new(inp.links[0].from_socket, em.inputs["Color"])
    else:
        v = inp.default_value
        em.inputs["Color"].default_value = tuple(v) if hasattr(v, "__len__") else (v, v, v, 1)
    em.inputs["Strength"].default_value = 1.0
    relink = out.inputs["Surface"].links[0].from_socket
    nt.links.new(em.outputs[0], out.inputs["Surface"])
    bpy.ops.object.bake(type="EMIT")
    nt.links.new(relink, out.inputs["Surface"])
    nt.nodes.remove(em)


def save(arr, path, cs, fmt="PNG"):
    h, w = arr.shape[:2]
    img = bpy.data.images.new(os.path.basename(path), w, h, alpha=False, float_buffer=False)
    img.colorspace_settings.name = cs
    img.pixels.foreach_set(np.ascontiguousarray(arr, dtype=np.float32).ravel())
    img.filepath_raw = path
    img.file_format = fmt
    img.save()
    bpy.data.images.remove(img)


def load(path):
    img = bpy.data.images.load(path)
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    bpy.data.images.remove(img)
    return a.reshape(h, w, 4)


def dp_path(err, lo, hi, fix=None):
    """Minimum-error path through err (n steps x m positions), one position per step, moving at most one position per
    step, kept inside lo..hi-1. fix: position forced at the first and the last step (keeps the path closed when the
    tile wraps). Returns the position per step."""
    n, m = err.shape
    big = 1e9
    cost = np.full((n, m), big, dtype=np.float64)
    back = np.zeros((n, m), dtype=np.int64)
    cost[0, lo:hi] = err[0, lo:hi]
    if fix is not None:
        keep = cost[0, fix]
        cost[0, :] = big
        cost[0, fix] = keep
    idx = np.arange(m)
    for i in range(1, n):
        prev = cost[i - 1]
        left = np.concatenate(([big], prev[:-1]))
        right = np.concatenate((prev[1:], [big]))
        stack = np.vstack((left, prev, right))
        k = np.argmin(stack, axis=0)
        cost[i] = stack[k, idx] + err[i]
        cost[i, :lo] = big
        cost[i, hi:] = big
        back[i] = idx + (k - 1)
    path = np.zeros(n, dtype=np.int64)
    path[-1] = fix if fix is not None else int(np.argmin(cost[-1]))
    for i in range(n - 1, 0, -1):
        path[i - 1] = back[i, path[i]]
    return path


def quilt_masks(col, T, ov, vertical=True):
    """Cut paths that fold a (T+ov) x (T+ov) bake into a T x T tile (rows: -ov..T-1 bottom to top, columns 0..T+ov-1).
    Returns (xcut per row of the plane, ycut per column of the tile or None)."""
    lum = col[..., :3]
    # left edge: the strip 0..ov takes over columns T..T+ov (what lies just right of the tile)
    e = np.sum((lum[:, T:T + ov] - lum[:, 0:ov]) ** 2, axis=2)
    xcut = dp_path(e, 1, ov)
    if not vertical:
        return xcut, None
    H = fold_x(col, xcut, T, ov)
    # top edge: rows T-ov..T-1 take over rows -ov..-1 (what lies just below the tile); in plane rows that is
    # rows T..T+ov-1 against rows 0..ov-1
    e2 = np.sum((H[T:T + ov, :, :3] - H[0:ov, :, :3]) ** 2, axis=2).T          # (columns, ov)
    ycut = dp_path(e2, 1, ov, fix=int(np.argmin(e2[0, 1:ov])) + 1)
    return xcut, ycut


def fold_x(a, xcut, T, ov):
    """Apply the left-edge cut: columns x < xcut[row] come from x + T."""
    out = a[:, 0:T].copy()
    cols = np.arange(ov)[None, :]
    take = cols < xcut[:, None]
    out[:, 0:ov][take] = a[:, T:T + ov][take]
    return out


def fold(a, xcut, ycut, T, ov):
    """Both cuts on one map: plane (T+ov rows incl. ov below, T+ov columns) -> T x T tile."""
    H = fold_x(a, xcut, T, ov)                   # rows: plane rows 0..T+ov-1 = tile rows -ov..T-1
    tile = H[ov:ov + T].copy()                   # tile rows 0..T-1
    k = np.arange(ov)[:, None]                   # top strip: tile rows T-ov..T-1
    take = k >= ycut[None, :]
    top = tile[T - ov:T]
    below = H[0:ov]                              # tile rows -ov..-1
    top[take] = below[take]
    tile[T - ov:T] = top
    return tile


def renorm(nrm):
    """Normal maps: re-normalise after any blending (none here, but cheap) and keep alpha 1."""
    v = nrm[..., :3] * 2.0 - 1.0
    v /= np.maximum(np.linalg.norm(v, axis=2, keepdims=True), 1e-6)
    out = nrm.copy()
    out[..., :3] = v * 0.5 + 0.5
    out[..., 3] = 1.0
    return out


def equalize_gain(col, sigma_px, strength):
    """A repeating tile shows its repeat through broad light and dark patches (a dark mortar-rich patch every 2.4 m
    makes a grid across a wall). Gain that evens out tone variation wider than about 2 x sigma, keeping the stones,
    joints and specks. The blur wraps around (FFT), so the tile stays seamless."""
    lum = col[..., :3].mean(axis=2).astype(np.float64)
    h, w = lum.shape
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    gk = np.exp(-2.0 * (np.pi ** 2) * (sigma_px ** 2) * (fx ** 2 + fy ** 2))
    blur = np.real(np.fft.ifft2(np.fft.fft2(lum) * gk))
    return ((lum.mean() / np.maximum(blur, 1e-4)) ** strength).astype(np.float32)


def flatten_gain(col, kmax, strength):
    """Q12 review ("a faint checker in the dressed stone"): the repeat shows through tone drift at the scale of the
    tile itself (1-3 waves across it: a brighter edge band, two soft stripes). A blur-based gain cannot reach it (the
    blur softens that drift too), so remove exactly those Fourier components of the luminance: every frequency with
    at most kmax waves across the tile in x and in y, except the mean. Stone grain, joints and specks are far finer
    and are untouched; the tile stays seamless (the components are periodic)."""
    lum = col[..., :3].mean(axis=2).astype(np.float64)
    F = np.fft.fft2(lum)
    h, w = lum.shape
    ky = np.abs(np.fft.fftfreq(h) * h)[:, None]
    kx = np.abs(np.fft.fftfreq(w) * w)[None, :]
    keep = (np.maximum(kx, ky) <= kmax + 0.01) & ((kx + ky) > 0)
    low = np.real(np.fft.ifft2(np.where(keep, F, 0.0)))
    m = lum.mean()
    return (m / np.maximum(m + strength * low, 1e-4)).astype(np.float32)


def apply_gain(col, gain):
    out = col.copy()
    out[..., :3] = np.clip(col[..., :3] * gain[..., None], 0.0, 1.0)
    return out


def finish_colour(d, S, T):
    """color_src.png (folded) -> color.png (evened out); the foot strip gets the same gain on its rows, so it still
    continues the wall tile exactly. Idempotent: always starts from the _src files."""
    eq = S.get("equalize")
    src = load(os.path.join(d, "color_src.png"))
    gain = equalize_gain(src, eq[0] / S["tile"][0] * T, eq[1]) if eq else np.ones(src.shape[:2], np.float32)
    fl = None if "noflatten" in A else S.get("flatten")      # noflatten: the Q12 maps, for before/after renders
    if fl:
        gain = gain * flatten_gain(apply_gain(src, gain), fl[0], fl[1])
    col = apply_gain(src, gain)
    save(col, os.path.join(d, "color.png"), "sRGB")
    tile_preview(col, os.path.join(d, "tile3x3.jpg"))
    fp = os.path.join(d, "foot_color_src.png")
    if os.path.exists(fp):
        fs_ = load(fp)
        save(apply_gain(fs_, gain[:fs_.shape[0]]), os.path.join(d, "foot_color.png"), "sRGB")
    return eq


def tile_preview(col, path, n=3, step=2):
    t = col[::step, ::step]
    big = np.tile(t, (n, n, 1))
    save(big, path, "sRGB", "JPEG")


# ------------------------------------------------------------------ main
t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
ML.cycles(sc, SAMPLES, (64, 64))
sc.cycles.samples = SAMPLES
os.makedirs(OUT, exist_ok=True)
facts = {}

if SET in SETS and "post" in A:                  # colour finishing only, from the saved _src maps
    S = SETS[SET]
    d = os.path.join(OUT, SET)
    with open(os.path.join(OUT, SET + ".json")) as fh:
        facts = json.load(fh)
    facts["equalize"] = finish_colour(d, S, S["px"])
elif SET in SETS:
    S = SETS[SET]
    T = S["px"]
    ov = int(T * OV_FRAC)
    tu, tv = S["tile"]
    pu, pv = tu / T, tv / T                      # metres per pixel along u and v
    d = os.path.join(OUT, SET)
    os.makedirs(d, exist_ok=True)
    x0, z0 = 0.37, 2.0                           # a calm part of procedural space
    kinds = [("color", "sRGB"), ("normal", "Non-Color"), ("rough", "Non-Color")] + ([("metal", "Non-Color")] if S.get("metal") else [])
    if S["plane"] == "roof":
        sv = S["plan_v"] / tv                    # plan metres per tile metre down the slope
        ob = plane("bake_" + SET, x0, x0 + (T + ov) * pu, z0 - ov * pv * sv, z0 + T * pv * sv, "roof")
    else:
        ob = plane("bake_" + SET, x0, x0 + (T + ov) * pu, z0 - ov * pv, z0 + T * pv, "wall")
    if S.get("uv_metres"):                       # recipes that read UVs in metres (timber: grain along U): a second
        um = ob.data.uv_layers.new(name="Metres")   # layer for the recipe (render-active, what Texture Coordinate
        for lp_b, lp_m in zip(ob.data.uv_layers["UVMap"].data, um.data):   # reads); the bake writes through
            lp_m.uv = (lp_b.uv[0] * (T + ov) * pu, lp_b.uv[1] * (T + ov) * pv)  # UVMap (the active layer)
        ob.data.uv_layers.active = ob.data.uv_layers["UVMap"]
        um.active_render = True
    flat_patches(S["plane"])
    zpatch("const", 4.0)
    mat = S["recipe"]()
    raw = {}
    for kind, cs in kinds:
        tb = time.time()
        raw[kind], _ = bake(ob, mat, T + ov, T + ov, kind, cs)
        print("BAKED %s %s %.0fs" % (SET, kind, time.time() - tb))
    xcut, ycut = quilt_masks(raw["color"], T, ov)
    for kind, cs in kinds:
        tile = fold(raw[kind], xcut, ycut, T, ov)
        if kind == "normal":
            tile = renorm(tile)
        tile[..., 3] = 1.0
        save(tile, os.path.join(d, kind + ("_src.png" if kind == "color" else ".png")), cs)
    facts = dict(set=SET, tile_m=list(S["tile"]), px=[T, T], overlap_px=ov, samples=SAMPLES,
                 maps=[k for k, _ in kinds], plane=S["plane"])
    # the foot strip: the same stones, baked with the real height above the paving, folded with the same left cut
    if S.get("foot"):
        hb = FOOT_ROWS
        fo = plane("foot_" + SET, x0, x0 + (T + ov) * pu, z0, z0 + hb * pv, "wall")
        zpatch("height", z0=z0, base=WALL_BASE)
        fmat = S["recipe"]()
        for kind, cs in kinds:
            tb = time.time()
            a, _ = bake(fo, fmat, T + ov, hb, kind, cs)
            strip = fold_x(a, xcut[ov:ov + hb], T, ov)
            if kind == "normal":
                strip = renorm(strip)
            strip[..., 3] = 1.0
            save(strip, os.path.join(d, "foot_" + kind + ("_src.png" if kind == "color" else ".png")), cs)
            print("BAKED %s foot %s %.0fs" % (SET, kind, time.time() - tb))
        facts["foot"] = dict(rows=hb, metres=round(hb * pv, 4), wall_base=WALL_BASE, strip=S["foot"])
    facts["equalize"] = finish_colour(d, S, T)

elif SET == "FOOTING":
    # the plinth: one course of long footing blocks (1.2 m, two per strip) with the damp at the foot
    T, tu = TRIM_PX, TRIM_M
    ov = int(T * OV_FRAC)
    pu = tu / T
    hb = FOOTING_ROWS
    x0 = 0.37
    ML.FOOT_BLOCK = 1.2
    flat_patches("wall")
    ob = plane("bake_FOOTING", x0, x0 + (T + ov) * pu, 0.0, hb * pu, "wall")
    zpatch("height", z0=0.0, base=0.0)
    mat = ML.dressed_stone("bake_footing", style="v2", footing=(1.0, x0 + 1.4, 0.0, 99.0, 99.0), damp=0.85)
    raw = {}
    kinds = [("color", "sRGB"), ("normal", "Non-Color"), ("rough", "Non-Color")]
    for kind, cs in kinds:
        tb = time.time()
        raw[kind], _ = bake(ob, mat, T + ov, hb, kind, cs)
        print("BAKED FOOTING %s %.0fs" % (kind, time.time() - tb))
    xcut, _ = quilt_masks(raw["color"], T, ov, vertical=False)
    d = os.path.join(OUT, "FOOTING")
    os.makedirs(d, exist_ok=True)
    for kind, cs in kinds:
        strip = fold_x(raw[kind], xcut, T, ov)
        if kind == "normal":
            strip = renorm(strip)
        strip[..., 3] = 1.0
        save(strip, os.path.join(d, kind + ".png"), cs)
        if kind == "color":
            tile_preview(strip, os.path.join(d, "tile3x1.jpg"), n=1)
    facts = dict(set="FOOTING", rows=hb, metres=round(hb * pu, 4), block_m=1.2, samples=SAMPLES)

elif SET == "TRIM":
    # assemble the strips into one atlas (no rendering): footing, rubble foot, limewash foot; the gaps between them
    # repeat each strip's edge row, so a blurred (mip-mapped) look-up near an edge stays in the right material
    srcs = {"footing": os.path.join(OUT, "FOOTING", "%s.png"),
            "rubble_foot": os.path.join(OUT, "RUBBLE", "foot_%s.png"),
            "wash_foot": os.path.join(OUT, "LIMEWASH", "foot_%s.png")}
    d = os.path.join(OUT, "TRIM")
    os.makedirs(d, exist_ok=True)
    for kind, cs in (("color", "sRGB"), ("normal", "Non-Color"), ("rough", "Non-Color")):
        atlas = np.zeros((TRIM_PX, TRIM_PX, 4), dtype=np.float32)
        atlas[..., 3] = 1.0
        order = sorted(TRIM_LAYOUT.items(), key=lambda kv: kv[1][0])
        for key, (r0, r1) in order:
            a = load(srcs[key] % kind)
            atlas[r0:r1] = a[:r1 - r0, :TRIM_PX]
        for (k0, (a0, a1)), (k1, (b0, b1)) in zip(order, order[1:]):     # fill the gaps
            mid = (a1 + b0) // 2
            atlas[a1:mid] = atlas[a1 - 1]
            atlas[mid:b0] = atlas[b0]
        r_last = order[-1][1][1]
        atlas[r_last:] = atlas[r_last - 1]
        save(atlas, os.path.join(d, kind + ".png"), cs)
    facts = dict(set="TRIM", px=[TRIM_PX, TRIM_PX], tile_u_m=TRIM_M, strips=TRIM_LAYOUT,
                 strip_m={k: round((v[1] - v[0]) * TRIM_M / TRIM_PX, 4) for k, v in TRIM_LAYOUT.items()})
else:
    raise SystemExit("unknown set " + SET)

facts["seconds"] = round(time.time() - t0)
with open(os.path.join(OUT, SET + ".json"), "w") as fh:
    json.dump(facts, fh, indent=1)
print("SET %s done in %ds" % (SET, time.time() - t0))
