"""Stage B for the six banners: cloth UVs, fabric material, baked game textures, a skinned wind rig and a looping
animation (Blender 5.x, Cycles for the bake).

  blender -b --factory-startup --python banner_stageb.py -- <name> [size=1024]
  -> <name>/<name>_banner_stageb.blend, <name>/tex/<name>_cloth_{albedo,normal,rough}.png, <name>/anim-facts.json

The approved geometry is kept: same length, hoist, taper, swallow tail, grid (28 x 8) and staff (build_banners.py).
What changes:
- Rest pose: the cloth hangs in a calm pose (droop and a slight belly, no frozen wave); the wave comes from the rig.
- UVs: the cloth fills the whole 0..1 texture (U along the cloth, V across it at every point), so no texture is
  wasted on the taper. A second UV map ("Metric", metres) places the artwork.
- Artwork: the art pack picture is kept exactly (same pixels, no recolour). Its emblem is placed undistorted about
  40% along the cloth, sized to two thirds of the cloth's height there, and the plain canvas around it is continued
  from the picture's own empty canvas (v2: three blended layers, no mirror seams). No emblem (plain pennant): canvas.
- Fabric: sewn hems (doubled cloth with a stitch line) on every free edge, subtle wear: grime at the hoist, faded
  patches, darker frayed fly ends. Normal map: weave, hem ridges, stitches.
- Rig: 7 bones along the cloth. Bone 0 holds the hoist, the sleeve, the staff and the rings and is never animated, so
  the cloth stays on the staff. Bones 1-6 carry a travelling wave (sideways, a little twist and lift), one loop of
  60 frames at 30 fps = 2 s. Stretch is measured every frame (anim-facts.json).
"""
import bpy, bmesh, math, os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "lanterns"))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, HERE)
import lankit as K
import matlib as ML
import build_banners as BB
from mathutils import Vector, Matrix

A = sys.argv[sys.argv.index("--") + 1:]
NAME = A[0]
OPT = dict(a.split("=", 1) for a in A[1:] if "=" in a)
SIZE = int(OPT.get("size", 1024))
OUT = os.path.join(HERE, NAME)
TEX = os.path.join(OUT, "tex")
os.makedirs(TEX, exist_ok=True)
title, pattern, L, H, tipr, notch, amp, waves, phase, droop = BB.BANNERS[NAME]
NU, NS = BB.NU, BB.NS
ZC = BB.STAFF_TOP - 0.12 - H / 2
FRAMES, FPS = 60, 30
BONES = 7
EMBLEM_AT = 0.40
MODE = None


def height(u):
    return H * (1 - (1 - tipr) * u ** 1.4)


def inner(u):
    if u <= 1 - notch:
        return 0.0
    return (u - (1 - notch)) / notch * height(1.0) / 2 * 0.72


def rest_point(u, s):
    """The calm pose: the cloth droops along its length and bellies a little (fuller in the middle)."""
    belly = 0.06 * H * (1 - (2 * s / H) ** 2) * math.sin(math.pi * min(u, 1.0)) * 0.8
    return Vector((belly, -u * L, ZC + s * (1 - 0.03 * u) - droop * u * u))


def edge_dist(u, s):
    h2, a = height(u) / 2, inner(u)
    d = h2 - abs(s)
    if a > 0:
        d = min(d, abs(s) - a)
    d = min(d, (1 - u) * L)
    return max(d, 0.0)


# ------------------------------------------------------------------ emblem detection (numpy on the art pack picture)
def detect(img):
    import numpy as np
    w, h = img.size
    px = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(px)
    a = px.reshape(h, w, 4)[::4, ::4, :3]
    med = np.median(a.reshape(-1, 3), axis=0)
    d = np.linalg.norm(a - med, axis=2)
    m = d > 0.3                                       # clearly not canvas (its own blotches stay under this)

    def run(idx, gap=3):
        """The longest run of consecutive indices (gaps of 2 allowed): the frayed edges of the picture are dark in
        places too, but they are short, scattered runs; the emblem is one solid block."""
        if len(idx) == 0:
            return None
        best, start, prev = (idx[0], idx[0]), idx[0], idx[0]
        for i in list(idx[1:]) + [None]:
            if i is None or i - prev > gap:
                if prev - start > best[1] - best[0]:
                    best = (start, prev)
                start = i
            prev = i if i is not None else prev
        return best
    hh, ww = m.shape
    cr = run(np.where(m.mean(axis=0) > 0.04)[0])
    rows_in = np.where(m[:, cr[0]:cr[1] + 1].mean(axis=1) > 0.03)[0] if cr else []   # rows, inside the emblem's columns
    rr = run(rows_in, gap=8) if len(rows_in) else None
    if cr is None or rr is None or (cr[1] - cr[0]) * (rr[1] - rr[0]) < 0.02 * ww * hh or (cr[1] - cr[0]) > 0.85 * ww:
        return None, med                              # no emblem (the plain pennant) or a speck at the frayed edge
    u0, u1 = cr[0] / ww, (cr[1] + 1) / ww
    v0, v1 = rr[0] / hh, (rr[1] + 1) / hh               # Blender stores pixel rows bottom-up, like V
    return (u0, u1, v0, v1), med


# ------------------------------------------------------------------ geometry: rest cloth + staff, UVs, edge attribute
def build_rest():
    K.clear_scene()
    bm = bmesh.new()
    uvf = bm.loops.layers.uv.new("UVMap")
    uvm = bm.loops.layers.uv.new("Metric")
    faces = []
    for sign in (1, -1):
        grid = []
        for i in range(NU + 1):
            u = i / NU
            h2, a = height(u) / 2, inner(u)
            grid.append([(u, sign * (a + (h2 - a) * j / NS)) for j in range(NS + 1)])
        vmap = {}
        for i in range(NU + 1):
            for j in range(NS + 1):
                u, s = grid[i][j]
                vmap[i, j] = bm.verts.new(rest_point(u, s))
        for i in range(NU):
            for j in range(NS):
                q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                if sign < 0:
                    q = q[::-1]
                f = bm.faces.new([vmap[k] for k in q])
                for loop, k in zip(f.loops, q):
                    u, s = grid[k[0]][k[1]]
                    loop[uvf].uv = (u, 0.5 + s / height(u))
                    loop[uvm].uv = (u * L, s)
                faces.append(f)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    dup = bmesh.ops.duplicate(bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces))
    bmesh.ops.reverse_faces(bm, faces=[g for g in dup["geom"] if isinstance(g, bmesh.types.BMFace)])
    cloth = K.obj_from_bm("Cloth", bm, "Glass", sharp_deg=80)
    G = K.Geo()
    hoist_top, hoist_bot = ZC + H / 2, ZC - H / 2
    K.tube(G["Frame"], [Vector((0, -0.035, hoist_bot)), Vector((0, -0.035, hoist_top))], 0.022, n=8)
    K.lathe(G["Bracket"], [(0, 0.08), (0.075, 0.08), (0.075, 0.12), (0.045, 0.14), (0, 0.14)], 12, flat=False)
    K.lathe(G["Trim"], [(0, 0.12), (0.032, 0.12), (0.026, BB.STAFF_TOP), (0, BB.STAFF_TOP)], 10, flat=False)
    K.lathe(G["Trim"], [(0.05 * math.sin(math.radians(a)), BB.STAFF_TOP + 0.05 - 0.05 * math.cos(math.radians(a)))
                        for a in range(0, 181, 30)], 10, flat=False)
    for zz in (hoist_bot + 0.06, (hoist_bot + hoist_top) / 2, hoist_top - 0.06):
        K.torus(G["Bracket"], (0, 0, zz), Vector((0, 0, 1)), 0.04, 0.008, 12, 6)
    parts = G.build("B")
    for p in parts:                                   # fittings get simple UVs (they use flat-ish materials)
        if not p.data.uv_layers:
            p.data.uv_layers.new(name="UVMap")
            p.data.uv_layers.new(name="Metric")
    ob = K.join("Banner_%s_LOD0" % "".join(w.title() for w in NAME.split("-")), [cloth] + parts)
    me = ob.data
    # per-vertex distance to the nearest free edge (metres), for hems; cloth only (the fittings get a large value)
    att = me.attributes.new("edge", "FLOAT", "POINT")
    gi = K.MATS.index("Glass")
    cloth_v = set()
    for p in me.polygons:
        if p.material_index == gi:
            cloth_v.update(p.vertices)
    uvf_l = me.uv_layers["UVMap"].data
    uvm_l = me.uv_layers["Metric"].data
    vals = [1.0] * len(me.vertices)
    for p in me.polygons:
        if p.material_index != gi:
            continue
        for li in p.loop_indices:
            vi = me.loops[li].vertex_index
            u = uvm_l[li].uv.x / L
            s = uvm_l[li].uv.y
            vals[vi] = edge_dist(u, s)
    att.data.foreach_set("value", vals)
    return ob, sorted(cloth_v)


# ------------------------------------------------------------------ fabric material (procedural, for the bake)
def cloth_material(img, box, med):
    g = ML.N("Banner_Cloth_Proc")
    nt = g.nt
    uvm = g.node("ShaderNodeUVMap", uv_map="Metric")
    sep = g.node("ShaderNodeSeparateXYZ")
    nt.links.new(uvm.outputs[0], sep.inputs[0])
    x, y = sep.outputs[0], sep.outputs[1]                # metres along, metres across (+ up)
    uvf = g.node("ShaderNodeUVMap", uv_map="UVMap")
    sepf = g.node("ShaderNodeSeparateXYZ")
    nt.links.new(uvf.outputs[0], sepf.inputs[0])
    uf = sepf.outputs[0]
    # two ways to put the picture on the tapered cloth:
    # - "decal": a compact emblem (anchor, compass rose, lighthouse) placed undistorted 40% along, the plain canvas
    #   round it continued from the picture's own empty canvas (left 26%, mirrored);
    # - "fill": a design that spans the flag (crossed oars, gull and wave) or no emblem at all (plain pennant): the
    #   whole picture over the whole cloth, tapering with it like a real swallow-tailed flag (nothing cut or mirrored).
    global MODE
    if box is None or (box[1] - box[0]) > 0.55 or box[0] < 0.28:
        MODE = "fill"
        tf = g.node("ShaderNodeTexImage", image=img, interpolation="Cubic", extension="EXTEND")
        nt.links.new(uvf.outputs[0], tf.inputs[0])
        col = tf.outputs[0]
    else:
        MODE = "decal"
        u0, u1, v0, v1 = box
        hc = height(EMBLEM_AT)
        Hd = (0.66 * hc) / max(v1 - v0, 0.05)
        Hd = min(Hd, (L * 0.5) / max(2 * (u1 - u0), 0.05))     # never wider than half the cloth
        eu_c, ev_c = (u0 + u1) / 2, (v0 + v1) / 2
        Wd = 2 * Hd
        # the plain canvas round the emblem, from the picture's own empty canvas (its left quarter). v1 mirrored one
        # strip back and forth, which left straight mirror seams and the same blotches every 0.48 picture widths. v2:
        # two layers with different periods, offsets and a flipped V, their coordinates bent a little by noise, and
        # mixed by a broad noise mask, so no seam line or repeat lines up.
        pm2 = g.coords("UV")
        wob = g.mul(g.sub(g.noise(g.coords("UV", (3.0, 3.0, 3.0)), 1.0, 2.0, 0.5), 0.5), 0.05)

        def canvas_layer(period, off_u, off_v, flip):
            yy = g.mul(y, -1.0 if flip else 1.0)
            cu_ = g.add(0.03, g.m("PINGPONG", g.add(g.add(g.mul(x, 1.0 / Wd), off_u), wob), period))
            cv_ = g.add(0.03, g.m("PINGPONG", g.add(g.add(g.mul(yy, 1.0 / Hd), 0.5 + off_v), g.mul(wob, 0.7)), 0.94))
            cc_ = g.node("ShaderNodeCombineXYZ")
            g.put(cc_.inputs[0], cu_)
            g.put(cc_.inputs[1], cv_)
            t_ = g.node("ShaderNodeTexImage", image=img, interpolation="Cubic", extension="EXTEND")
            nt.links.new(cc_.outputs[0], t_.inputs[0])
            return t_.outputs[0]
        la = canvas_layer(0.24, 0.0, 0.0, False)
        lb = canvas_layer(0.17, 0.11, 0.37, True)
        lc = canvas_layer(0.21, 0.05, 0.71, False)
        m1 = g.ss(0.38, 0.62, g.noise(g.coords("UV", (1.0, 1.0, 1.0)), 2.6, 2.0, 0.5))
        m2 = g.ss(0.4, 0.6, g.noise(g.coords("UV", (1.0, 1.0, 1.0), loc=(5.3, 1.7, 0.0)), 1.7, 2.0, 0.5))
        canvas = g.cmix(g.cmix(la, lb, m1), lc, g.mul(m2, 0.6))
        au = g.add(eu_c, g.mul(g.sub(x, EMBLEM_AT * L), 1.0 / Wd))
        av = g.add(ev_c, g.mul(y, 1.0 / Hd))
        ca = g.node("ShaderNodeCombineXYZ")
        g.put(ca.inputs[0], au)
        g.put(ca.inputs[1], av)
        t2 = g.node("ShaderNodeTexImage", image=img, interpolation="Cubic", extension="EXTEND")
        nt.links.new(ca.outputs[0], t2.inputs[0])
        mu = 0.05
        inside_u = g.mul(g.ss(u0 - 2 * mu, u0 - mu, au), g.ss(u1 + 2 * mu, u1 + mu, au))
        inside_v = g.mul(g.ss(v0 - 2 * mu, v0 - mu, av), g.ss(v1 + 2 * mu, v1 + mu, av))
        col = g.cmix(canvas, t2.outputs[0], g.mul(inside_u, inside_v))    # hems and stitching from the edge distance
    at = g.node("ShaderNodeAttribute", attribute_name="edge")
    ed = at.outputs["Fac"]
    hem = g.ss(0.045, 0.035, ed)
    stitch = g.mul(g.ss(0.006, 0.0, g.m("ABSOLUTE", g.sub(ed, 0.03))),
                   g.ss(0.5, 0.25, g.m("ABSOLUTE", g.sub(g.m("FRACT", g.mul(g.add(x, y), 1.0 / 0.012)), 0.5))))
    # wear: grime at the hoist (hands, the staff), faded patches, darker frayed fly ends, salt spots
    pm = g.coords("UV")
    grime = g.mul(g.ss(0.18, 0.0, uf), 0.12)
    fade = g.mul(g.ss(0.45, 0.8, g.noise(pm, 1.2, 3.0, 0.5)), 0.06)
    flyend = g.mul(g.ss(0.85, 1.0, uf), g.add(0.04, g.mul(g.noise(pm, 25.0, 3.0, 0.6), 0.06)))
    col = g.cmul(col, g.sub(1.0, g.add(g.mul(hem, 0.07), g.add(g.mul(stitch, 0.18), g.add(grime, flyend)))))
    col = g.cmix(col, g.cmul(col, 1.08), fade)
    # weave for the normal map: fine threads at the picture's own weave scale
    wv = g.mul(g.m("SINE", g.mul(x, 2 * math.pi / 0.004)), g.m("SINE", g.mul(y, 2 * math.pi / 0.004)))
    hgt = g.add(g.add(g.mul(wv, 0.15), g.mul(hem, 0.6)), g.sub(g.mul(stitch, -0.3), 0.0))
    rough = g.add(0.84, g.add(g.mul(g.noise(pm, 6.0, 2.0, 0.5), 0.06), g.mul(hem, 0.03)))
    g.set(color=col, rough=rough, normal=g.bump(hgt, 0.35, 0.002), sheen=0.35)
    return g, col, rough, hgt


def bake(ob, g, col, rough, hgt):
    sc = bpy.context.scene
    ML.cycles(sc, 16, (64, 64))
    sc.cycles.use_denoising = False
    me = ob.data
    me.uv_layers.active = me.uv_layers["UVMap"]
    me.uv_layers["UVMap"].active_render = True
    imgs = {}
    for key, w, h, data in (("albedo", SIZE, SIZE // 2, False), ("rough", SIZE // 2, SIZE // 4, True),
                            ("normal", SIZE // 2, SIZE // 4, True)):
        im = bpy.data.images.new("%s_cloth_%s" % (NAME, key), w, h, alpha=False, float_buffer=False)
        im.colorspace_settings.name = "Non-Color" if data else "sRGB"
        imgs[key] = im
    nt = g.nt
    tex = nt.nodes.new("ShaderNodeTexImage")
    em = nt.nodes.new("ShaderNodeEmission")
    for key in ("albedo", "rough"):
        tex.image = imgs[key]
        nt.nodes.active = tex
        g.put(em.inputs["Color"], col if key == "albedo" else g.grey(rough))
        nt.links.new(em.outputs[0], g.out.inputs["Surface"])
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.object.bake(type="EMIT", margin=4, use_clear=True)
        imgs[key].filepath_raw = os.path.join(TEX, imgs[key].name + ".png")
        imgs[key].file_format = "PNG"
        imgs[key].save()
    nt.links.new(g.bsdf.outputs[0], g.out.inputs["Surface"])
    tex.image = imgs["normal"]
    nt.nodes.active = tex
    sc.render.bake.normal_space = "TANGENT"
    sc.render.bake.normal_g = "POS_Y"                    # OpenGL (+Y up), what Roblox SurfaceAppearance expects
    bpy.ops.object.bake(type="NORMAL", margin=4, use_clear=True)
    imgs["normal"].filepath_raw = os.path.join(TEX, imgs["normal"].name + ".png")
    imgs["normal"].file_format = "PNG"
    imgs["normal"].save()
    nt.nodes.remove(tex)
    nt.nodes.remove(em)
    return imgs


def game_materials(ob, imgs, canvas_rgb):
    """What Roblox would get: the baked maps on the fill UVs (SurfaceAppearance), plus plain fittings."""
    g = ML.N("Banner_Cloth")
    nt = g.nt
    uv = g.node("ShaderNodeUVMap", uv_map="UVMap")
    nodes = {}
    for key in ("albedo", "rough", "normal"):
        t = g.node("ShaderNodeTexImage", image=imgs[key], interpolation="Cubic")
        nt.links.new(uv.outputs[0], t.inputs[0])
        nodes[key] = t
    nm = g.node("ShaderNodeNormalMap", space="TANGENT", uv_map="UVMap")
    nt.links.new(nodes["normal"].outputs[0], nm.inputs["Color"])
    g.set(color=nodes["albedo"].outputs[0], rough=nodes["rough"].outputs[0], normal=nm.outputs[0], sheen=0.35)
    nt.nodes.active = nodes["albedo"]
    hexcol = "#%02x%02x%02x" % tuple(int(255 * (c ** (1 / 2.2))) for c in canvas_rgb)
    mats = {"Glass": g.mat, "Frame": ML.flat("Banner_Hem", hexcol, 0.88),
            "Trim": ML.timber("Banner_Staff", "staff_pine", coords="Object", grain="Z", weather=0.25),
            "Bracket": ML.metal("Banner_Fittings", "worn_iron")}
    # the cloth slot by its index: it already holds Banner_Cloth_Proc (the bake source), so the name test below never
    # matched it, and v1 saved the procedural material on the cloth instead of these baked maps (fixed 3 Dec)
    ob.data.materials[K.MATS.index("Glass")] = mats.pop("Glass")
    for i, m in enumerate(ob.data.materials):
        base = m.name.split(".")[0]
        if base in mats:
            ob.data.materials[i] = mats[base]
    used = [m.name for m in ob.data.materials]
    assert "Banner_Cloth" in used and "Banner_Cloth_Proc" not in used, used


# ------------------------------------------------------------------ rig and animation
def bone_u():
    us = [0.0, 0.06]
    for k in range(1, BONES):
        us.append(0.06 + (1.0 - 0.06) * k / (BONES - 1))
    return us                                          # joints: BONES + 1 values


def centre(u):
    return Vector((0.0, -u * L, ZC - droop * u * u))


def rig(ob):
    us = bone_u()
    ad = bpy.data.armatures.new("WindRig")
    arm = bpy.data.objects.new("Banner_%s_Rig" % NAME, ad)
    bpy.context.scene.collection.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    prev = None
    names = []
    for k in range(BONES):
        eb = ad.edit_bones.new("Hoist" if k == 0 else "Fly%d" % k)
        eb.head, eb.tail = centre(us[k]), centre(us[k + 1])
        eb.align_roll(Vector((0, 0, 1)))
        if prev is not None:
            eb.parent, eb.use_connect = prev, True
        prev = eb
        names.append(eb.name)
    bpy.ops.object.mode_set(mode="OBJECT")
    # weights: blend between neighbouring bone centres along the cloth; hoist, sleeve, staff and rings on bone 0
    cent = [(us[k] + us[k + 1]) / 2 for k in range(BONES)]
    groups = [ob.vertex_groups.new(name=n) for n in names]
    me = ob.data
    uvm = me.uv_layers["Metric"].data
    gi = K.MATS.index("Glass")
    vu = {}
    for p in me.polygons:
        if p.material_index == gi:
            for li in p.loop_indices:
                vu[me.loops[li].vertex_index] = uvm[li].uv.x / L
    for v in me.vertices:
        u = vu.get(v.index, 0.0)
        if u <= cent[0] + 0.02:
            groups[0].add([v.index], 1.0, "REPLACE")
            continue
        for k in range(BONES - 1):
            if cent[k] <= u < cent[k + 1]:
                t = (u - cent[k]) / (cent[k + 1] - cent[k])
                t = t * t * (3 - 2 * t)
                groups[k].add([v.index], 1 - t, "REPLACE")
                groups[k + 1].add([v.index], t, "REPLACE")
                break
        else:
            groups[-1].add([v.index], 1.0, "REPLACE")
    md = ob.modifiers.new("Wind", "ARMATURE")
    md.object = arm
    ob.parent = arm
    return arm, names


# v2 wind (3 Dec). v1 gave all six banners the same wave, and its "lift" (a turn about the bone's X axis) bends the
# cloth inside its own plane, which no cloth can do without stretching: strain ~ half the hoist x the angle step
# between bones / bone length, the main part of v1's 4 %. v2 lifts much less (gravity droop already gives the vertical
# shape), twists a little less, and gives each banner its own wave from its design numbers (phase, waves): a different
# start in the loop, wave length along the cloth, fly-end ripple and twist timing. Still exactly 60 frames, seamless.
A_TWIST, A_LIFT = 0.05, 0.012


def wind(name):
    p, w = phase, waves                               # from build_banners.BANNERS (the approved frozen poses)
    return {"offset": 2 * math.pi * p, "lag": 0.70 + 0.2 * w, "ripple": 0.16 + 0.22 * p, "ripple_phase": 0.6 + 5.0 * p,
            "twist_phase": 1.2 + 3.0 * p, "lift_phase": 4.0 * p, "swing": 0.20 + 0.05 * p}


def animate(arm, names, A_side, A_twist=A_TWIST, A_lift=A_LIFT, wv=None):
    """One loop: a wave travels from the hoist to the fly. Bone k lags k * lag radians; amplitudes grow toward the
    fly (the hoist is held, the free end moves most). A second harmonic adds a small ripple at the fly end."""
    wv = wv or wind(NAME)
    lag, o = wv["lag"], wv["offset"]
    bpy.context.scene.render.fps = FPS
    bpy.context.scene.frame_start, bpy.context.scene.frame_end = 0, FRAMES - 1
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"
    for f in range(0, 2 * FRAMES + 1):              # two loops keyed (the game clip is frames 0-59)
        t = 2 * math.pi * f / FRAMES + o
        for k, nm in enumerate(names):
            pb = arm.pose.bones[nm]
            if k == 0:
                pb.rotation_euler = (0, 0, 0)
            else:
                g = 0.45 + 0.55 * k / (BONES - 1)
                side = A_side * g * math.sin(t - k * lag) + wv["ripple"] * A_side * g * (k / (BONES - 1)) ** 2 * math.sin(2 * t - 2 * k * lag + wv["ripple_phase"])
                twist = A_twist * g * math.sin(t - k * lag + wv["twist_phase"])
                lift = A_lift * g * math.sin(2 * t - k * lag + wv["lift_phase"])
                pb.rotation_euler = (lift, twist, side)
            pb.keyframe_insert("rotation_euler", frame=f)


def measure(ob, cloth_v):
    """Every frame: the largest stretch and squash of any cloth edge against the rest pose, the hoist's largest
    movement (must be 0: the cloth stays on the staff), and the fly tip's sideways swing."""
    sc = bpy.context.scene
    me = ob.data
    cv = set(cloth_v)
    edges = [(e.vertices[0], e.vertices[1]) for e in me.edges if e.vertices[0] in cv and e.vertices[1] in cv]
    rest = [v.co.copy() for v in me.vertices]
    rl = [(rest[a] - rest[b]).length for a, b in edges]
    hoist = [i for i in cv if abs(rest[i].y) < 1e-4]
    tip = min(cv, key=lambda i: rest[i].y)
    worst_s, worst_c, hoist_move, tips = 0.0, 0.0, 0.0, []
    for f in range(0, FRAMES, 2):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = ob.evaluated_get(dg)
        m2 = ev.to_mesh()
        co = [ob.matrix_world.inverted() @ (ev.matrix_world @ v.co) for v in m2.vertices]
        for (a, b), l0 in zip(edges, rl):
            if l0 < 1e-6:
                continue
            r = (co[a] - co[b]).length / l0
            worst_s, worst_c = max(worst_s, r - 1), max(worst_c, 1 - r)
        hoist_move = max(hoist_move, max((co[i] - rest[i]).length for i in hoist))
        tips.append(co[tip].x)
        ev.to_mesh_clear()
    sc.frame_set(0)
    return {"max_stretch_pct": round(100 * worst_s, 2), "max_squash_pct": round(100 * worst_c, 2),
            "hoist_max_move_m": round(hoist_move, 5), "tip_swing_m": round(max(tips) - min(tips), 3),
            "tip_swing_of_length": round((max(tips) - min(tips)) / L, 3)}


def main():
    ob, cloth_v = build_rest()
    img = bpy.data.images.load(os.path.join(BB.PACK, pattern))
    box, med = detect(img)
    g, col, rough, hgt = cloth_material(img, box, med)
    gi = K.MATS.index("Glass")
    ob.data.materials[gi] = g.mat
    imgs = bake(ob, g, col, rough, hgt)
    game_materials(ob, imgs, med)
    arm, names = rig(ob)
    # pick the sideways amplitude so the fly end swings 20-25% of the cloth length (calm, steady breeze; per banner)
    wv = wind(NAME)
    animate(arm, names, 0.16, wv=wv)
    m = measure(ob, cloth_v)
    scale = wv["swing"] / max(m["tip_swing_of_length"], 1e-3)
    for act in bpy.data.actions:
        bpy.data.actions.remove(act)
    animate(arm, names, 0.16 * scale, wv=wv)
    m = measure(ob, cloth_v)
    facts = {"name": title, "version": "v2", "bones": BONES, "frames": FRAMES, "fps": FPS, "loop_s": FRAMES / FPS,
             "wind": {k: round(v, 3) for k, v in wv.items()}, "twist_rad": A_TWIST, "lift_rad": A_LIFT,
             "side_amplitude_rad": round(0.16 * scale, 3), "emblem_box_in_art": [round(v, 3) for v in box] if box else None,
             "emblem_at_along_cloth": EMBLEM_AT if MODE == "decal" else None, "artwork_mode": MODE, "textures": {k: os.path.basename(v.filepath_raw) for k, v in imgs.items()},
             "texture_sizes": {k: list(v.size) for k, v in imgs.items()}, "triangles": K.triangles(ob)}
    facts.update(m)
    with open(os.path.join(OUT, "anim-facts.json"), "w") as f:
        json.dump(facts, f, indent=1)
    print("FACT", json.dumps(facts))
    for o in (ob, arm):
        o.name = o.name
    coll = bpy.data.collections.new("Banner_" + NAME)
    bpy.context.scene.collection.children.link(coll)
    for o in (ob, arm):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "%s_banner_stageb.blend" % NAME), relative_remap=True)


main()
