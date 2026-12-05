"""Pine optimisation prototype: renders and measurements (4 Dec, Q12 review).

  blender -b --factory-startup --python vegetation/proto_pines.py -- <outdir> shot=<shot> [samples=24] [pct=100]

shot:
  tree-<style>-<kind>    one tree from across the street (18 m, eye height), late-afternoon light, the camera sky
  close-<style>-<kind>   arm's length: under the crown's edge, looking up into it
  od-<style>-<kind>      overdraw of the tree-<...> view: how many surfaces the GPU shades per pixel; two counts
                         (every front face / after the depth test, opaque drawn first) -> false colour + JSON
  group-<set>            a hillside of 8 pines with gorse, rock, needle litter and a path, from 14 m below
  far-<set>              the same hillside from 90 m (across the harbor water)
  board-<which>-<dist>   board scale (studs): 8 pines (two of each kind) through the game camera (vertical FOV 70)
                         at <dist> studs, 35 degrees down; which = old (islands/flora.pine, the board v2 pine) |
                         lod2 | lod1 (the new family's distance versions)
style: bench (islands/flora.pine_hq, the detailed benchmark) | cards | geometry | hybrid | lod1 | lod2
set:   bench (every tree the benchmark) | opt (hybrid within 35 m of the camera, lod1 beyond; far: lod1)
Writes <outdir>/<shot>.jpg and <outdir>/facts/<shot>.json (triangles per material, overdraw numbers).
"""
import bpy
import bmesh
import json
import math
import os
import random
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
sys.path.insert(0, os.path.join(HERE, "..", "harbor"))
sys.path.insert(0, os.path.join(HERE, "..", "islands"))
import matlib as ML
import nature_materials as NM
import flora as FL
import pines2 as P2
import veg_materials as VM
from mathutils import Matrix, Vector, noise

T0 = time.time()
A = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(A[0])
OPT = dict(a.split("=", 1) for a in A[1:] if "=" in a)
SHOT = OPT["shot"]
SAMPLES = int(OPT.get("samples", 24))
PCT = int(OPT.get("pct", 100))
os.makedirs(os.path.join(OUT, "facts"), exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
coll = sc.collection
FACTS = dict(shot=SHOT, trees=[], tris={})


# ------------------------------------------------------------------ ground
HILL = SHOT.split("-")[0] in ("group", "far")
BOARD = SHOT.startswith("board")


def hgt(x, y):
    """Single trees: flat ground, a low rise far behind (sky behind the crown). Hillside shots: a slope from y = 8."""
    if BOARD:                                       # board scale: a wide flat island top, no rise behind
        return 0.15 * noise.noise(Vector((x * 0.08, y * 0.08, 1.0)))
    if HILL:
        rise = max(0.0, y - 8.0)
        return 0.32 * rise + 0.004 * rise * rise + 0.35 * noise.noise(Vector((x * 0.08, y * 0.08, 1.0)))
    rise = max(0.0, y - 35.0)
    return 0.12 * rise + 0.002 * rise * rise + 0.25 * noise.noise(Vector((x * 0.08, y * 0.08, 1.0)))


def ground(trees, path=None, size=(110, 120), step=1.0, y0=-40.0):
    """A grid with two attributes the material reads: litter (needle litter under the crowns) and path (bare soil)."""
    nx, ny = int(size[0] / step), int(size[1] / step)
    x0 = -size[0] / 2
    bm = bmesh.new()
    vs = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            x, y = x0 + i * step, y0 + j * step
            row.append(bm.verts.new((x, y, hgt(x, y))))
        vs.append(row)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))
    me = bpy.data.meshes.new("Ground")
    bm.to_mesh(me)
    bm.free()
    lit = me.attributes.new("litter", "FLOAT", "POINT")
    pth = me.attributes.new("path", "FLOAT", "POINT")
    for k, v in enumerate(me.vertices):
        x, y = v.co.x, v.co.y
        l = 0.0
        for (tx, ty, r) in trees:
            d = math.hypot(x - tx, y - ty) / r + 0.35 * noise.noise(Vector((x * 0.35, y * 0.35, 7.0)))
            l = max(l, 1.0 - min(max((d - 0.35) / 0.8, 0.0), 1.0))
        lit.data[k].value = l
        p = 0.0
        if path:
            (ax, ay), (bx, by), w = path
            dx, dy = bx - ax, by - ay
            t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
            d = math.hypot(x - (ax + dx * t), y - (ay + dy * t)) + 0.4 * noise.noise(Vector((x * 0.5, y * 0.5, 3.0)))
            p = 1.0 - min(max((d - w * 0.35) / (w * 0.4), 0.0), 1.0)
        pth.data[k].value = p
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    ob = bpy.data.objects.new("Ground", me)
    coll.objects.link(ob)
    ob.data.materials.append(ground_mat())
    return ob


def ground_mat():
    """The hill from harbor v2 (grass drifts, heather, earth, rock past ~55 degrees) plus two transitions the review
    asked for: brown needle litter under the pines (thinning into the grass) and a worn soil path with stones."""
    g = ML.N("Ground_v3")
    p = g.coords("Object")
    flat = g.ss(0.42, 0.62, g.up())
    grass = g.cmix(ML.srgb("#4f5b2c"), ML.srgb("#7a7346"), g.ss(0.4, 0.66, g.noise(p, 0.18, 3.0, 0.55)))
    grass = g.cmix(grass, ML.srgb("#56463f"), g.mul(g.ss(0.58, 0.7, g.noise(p, 0.33, 3.0, 0.6)), 0.75))
    grass = g.cmix(grass, ML.srgb("#6d5b44"), g.mul(g.ss(0.66, 0.74, g.noise(p, 0.9, 4.0, 0.6)), 0.55))
    grass = g.cmul(grass, g.add(0.78, g.mul(g.noise(p, 4.5, 3.0, 0.6), 0.36)))
    blades = g.noise(g.coords("Object", (1.0, 1.0, 0.25)), 38.0, 2.0, 0.7)
    grass = g.cmul(grass, g.add(0.72, g.mul(blades, 0.5)))
    grass = g.cmix(grass, ML.srgb("#9a8e5c"), g.mul(g.ss(0.66, 0.8, blades), 0.35))
    lit_a = g.node("ShaderNodeAttribute", attribute_name="litter").outputs["Fac"]
    pth_a = g.node("ShaderNodeAttribute", attribute_name="path").outputs["Fac"]
    brk = g.noise(p, 1.3, 4.0, 0.6)
    litter_m = g.mul(g.ss(0.3, 0.85, g.add(g.mul(lit_a, 1.0), g.mul(g.sub(brk, 0.5), 1.1))), 0.9)
    litter = g.cmix(ML.srgb("#5c4631"), ML.srgb("#7d6040"), g.noise(p, 6.0, 3.0, 0.6))
    litter = g.cmul(litter, g.add(0.7, g.mul(g.noise(g.coords("Object", (1.0, 4.0, 1.0)), 30.0, 2.0, 0.6), 0.5)))
    col = g.cmix(grass, litter, litter_m)
    soil_m = g.ss(0.2, 0.7, g.add(pth_a, g.mul(g.sub(brk, 0.5), 0.5)))
    soil = g.cmix(ML.srgb("#5e4b39"), ML.srgb("#7a6650"), g.noise(p, 2.5, 3.0, 0.6))
    stones = g.sub(1.0, g.ss(0.06, 0.13, g.voronoi(p, 3.2, "F1", 1.0)))       # small stones worn out of the path
    soil = g.cmix(soil, ML.srgb("#8b857a"), g.mul(stones, 0.7))
    col = g.cmix(col, soil, soil_m)
    rock = NM.rock_v2(None, g)
    tuft = g.add(g.noise(p, 9.0, 3.0, 0.65), g.mul(blades, 0.6))
    rough = 0.93
    g.set(color=g.cmix(rock, col, flat), rough=rough,
          normal=g.bump(g.add(g.mul(g.mul(tuft, flat), g.sub(1.0, g.mul(soil_m, 0.7))), g.noise(p, 2.0, 3.0, 0.6)), 0.75, 0.05))
    return g.mat


# ------------------------------------------------------------------ trees
MATS = {}


def mats():
    if not MATS:
        MATS["bark"] = NM.bark("Bark")
        MATS["cards"] = VM.needle_cards()
        MATS["core"] = VM.needle_core()
        MATS["bench"] = NM.pine_v2("Needles_bench")
    return MATS


def bench_tree(kind, h, seed, at, heading=0.0):
    """The detailed benchmark (pine_hq), untouched, as two objects (needles, bark)."""
    bn, bb = bmesh.new(), bmesh.new()
    FL.pine_hq(bn, bb, (0, 0, 0), h, kind, seed, wind=(1.0, 0.3))
    obs = []
    for bm, mname, nm in ((bn, "bench", "needles"), (bb, "bark", "bark")):
        bmesh.ops.rotate(bm, verts=bm.verts, cent=(0, 0, 0), matrix=Matrix.Rotation(heading, 3, "Z"))
        bmesh.ops.translate(bm, verts=bm.verts, vec=Vector(at))
        me = bpy.data.meshes.new("bench_" + nm)
        bm.to_mesh(me)
        bm.free()
        me.materials.append(mats()[mname])
        ob = bpy.data.objects.new("bench_" + nm, me)
        coll.objects.link(ob)
        obs.append(ob)
    tris = {"needles": sum(len(p.vertices) - 2 for p in obs[0].data.polygons),
            "bark": sum(len(p.vertices) - 2 for p in obs[1].data.polygons)}
    return obs, tris


def opt_tree(style, kind, h, seed, at, heading=0.0, name="tree"):
    M = P2.pine(kind, h, seed, style, at=at, heading=heading)
    m = mats()
    ob = M.build(name + "_" + style, [m["bark"], m["cards"], m["core"]], coll)
    return [ob], {"bark": M.tris(P2.BARK), "cards": M.tris(P2.CARD), "core": M.tris(P2.CORE)}


def tree(style, kind, h, seed, at, heading=0.0):
    obs, tris = bench_tree(kind, h, seed, at, heading) if style == "bench" else opt_tree(style, kind, h, seed, at, heading)
    FACTS["trees"].append(dict(style=style, kind=kind, h=h, seed=seed, at=list(at), tris=tris, total=sum(tris.values())))
    return obs


# ------------------------------------------------------------------ gorse and rock (for the hillside shots)
def gorse(at, r, seed, opt):
    """bench: flora.shrub (the Q12 pads); opt: two or three lumps with a spiky fringe (no transparency)."""
    if not opt:
        bm = bmesh.new()
        FL.shrub(bm, at, r, seed)
        me = bpy.data.meshes.new("gorse")
        bm.to_mesh(me)
        bm.free()
    else:
        M = P2.Mesh()
        P2.gorse(M, at, r, seed)
        me = bpy.data.meshes.new("gorse")
        me.from_pydata([tuple(v) for v in M.co], [], M.faces)
        me.update()
    ob = bpy.data.objects.new("gorse", me)
    coll.objects.link(ob)
    if "gorse" not in MATS:
        MATS["gorse"] = NM.shrub_v2("Gorse")
    ob.data.materials.append(MATS["gorse"])
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons))
    return ob, sum(len(p.vertices) - 2 for p in me.polygons)


def rock(at, s, seed, subdiv):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    for v in bm.verts:
        n = noise.noise(v.co * 1.3 + Vector((seed, 0, 0)))
        v.co = Vector((v.co.x * s * 1.4, v.co.y * s, v.co.z * s * 0.55)) * (1.0 + 0.25 * n)
        v.co.z = max(v.co.z, -s * 0.2)
    bmesh.ops.translate(bm, verts=bm.verts, vec=Vector(at))
    me = bpy.data.meshes.new("rock")
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new("rock", me)
    coll.objects.link(ob)
    if "rock" not in MATS:
        MATS["rock"] = NM.rock_v2("Rock")
    me.materials.append(MATS["rock"])
    me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    return ob, sum(len(p.vertices) - 2 for p in me.polygons)


# ------------------------------------------------------------------ camera, light, render
cd = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cd)
coll.objects.link(cam)
sc.camera = cam


def look(eye, target, lens):
    cd.lens = lens
    cd.clip_start = 0.05
    cam.location = Vector(eye)
    cam.rotation_euler = (Vector(target) - Vector(eye)).to_track_quat("-Z", "Y").to_euler()


def beauty(res):
    ML.cycles(sc, SAMPLES, res)
    sc.render.resolution_percentage = PCT
    sc.cycles.texture_limit_render = "OFF"          # the needle textures at their real size (1024)
    sc.cycles.transparent_max_bounces = 32          # cards stack up; fewer bounces would turn deep crowns black
    ML.late_afternoon(sc, 235.0, 16.0)
    NM.sky_v2(sc, 235.0, 16.0)


def render(name):
    sc.render.filepath = os.path.join(OUT, name)
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("WROTE", name, "%.1f s" % (time.time() - t))
    FACTS["render_s"] = round(time.time() - t, 1)


def overdraw_pass(res, see_through_opaque):
    """Swap every material for a counting one, render a float EXR and return (cards, opaque) layers per pixel."""
    red = VM.overdraw("od_card", (1, 0, 0, 1), True)
    green = VM.overdraw("od_opaque", (0, 1, 0, 1), see_through_opaque)
    for ob in coll.objects:
        if ob.type != "MESH" or ob.name.startswith("Ground"):
            continue
        for i, m in enumerate(ob.data.materials):
            card_ = m and (m.name.startswith("NeedleCards") or m.name.startswith("od_card"))   # 2nd pass: already swapped
            ob.data.materials[i] = red if card_ else green
    sc.render.engine = "CYCLES"
    c = sc.cycles
    c.device = ML.render_device()
    c.samples = 8
    c.use_adaptive_sampling = False
    c.use_denoising = False
    c.max_bounces = 128
    c.transparent_max_bounces = 128
    c.diffuse_bounces = c.glossy_bounces = c.transmission_bounces = 0
    c.filter_width = 0.5
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.film_transparent = False
    if sc.world is None:
        sc.world = bpy.data.worlds.new("w")
    sc.world.use_nodes = True
    bg = next(n for n in sc.world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Strength"].default_value = 0.0
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format = "OPEN_EXR"
    sc.render.image_settings.color_depth = "32"
    tmp = os.path.join(OUT, "facts", "_od_%d.exr" % (1 if see_through_opaque else 2))
    sc.render.filepath = tmp
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(tmp)
    w, h = im.size
    px = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
    bpy.data.images.remove(im)
    os.remove(tmp)
    return px[..., 0], px[..., 1]


def heat(layers, path):
    """False colour: 0 black, 1 deep blue, 2 teal, 4 green, 6 yellow, 8 orange, 12+ red."""
    stops = [(0, (0.06, 0.06, 0.07)), (1, (0.12, 0.2, 0.55)), (2, (0.1, 0.5, 0.6)), (4, (0.25, 0.7, 0.3)),
             (6, (0.9, 0.85, 0.2)), (8, (0.95, 0.5, 0.15)), (12, (0.85, 0.1, 0.1))]
    xs = np.array([s[0] for s in stops], np.float32)
    out = np.zeros(layers.shape + (4,), np.float32)
    for ch in range(3):
        out[..., ch] = np.interp(layers, xs, np.array([s[1][ch] for s in stops], np.float32))
    out[..., 3] = 1.0
    h, w = layers.shape
    img = bpy.data.images.new("heat", w, h, alpha=False)
    img.colorspace_settings.name = "sRGB"
    img.pixels.foreach_set(out.ravel())
    img.filepath_raw = path
    img.file_format = "JPEG"
    img.save()


# ------------------------------------------------------------------ shots
parts = SHOT.split("-")
kind_h = {"umbrella": 11.0, "maritime": 13.0, "young": 5.5, "windswept": 7.0}
SEED = {"umbrella": 71, "maritime": 72, "young": 76, "windswept": 74}

if parts[0] in ("tree", "close", "od"):
    style, kind = parts[1], parts[2]
    h = kind_h[kind]
    obs = tree(style, kind, h, SEED[kind], (0, 0, 0), heading=0.0)
    R = h * 0.4
    if parts[0] != "od":
        ground([(0, 0, R)])
    eye = (1.5, -18.0, 1.7)
    tgt = (0.0, 0.0, h * 0.55)
    if parts[0] == "tree":
        look(eye, tgt, 32)
        beauty((720, 800))
        render(SHOT + ".jpg")
    elif parts[0] == "close":
        # under the crown's edge on the camera side, looking up into the outer pads
        pads = P2.skeleton(kind, h, SEED[kind])["pads"]
        near = min(pads, key=lambda p: p["c"].y - 0.3 * p["c"].z)
        c = near["c"]
        eye_c = (c.x + 0.8, c.y - 3.2, max(1.7, c.z - 3.6) if kind != "young" else 1.6)
        look(eye_c, (c.x, c.y, c.z), 30)
        beauty((720, 800))
        render(SHOT + ".jpg")
    else:
        look(eye, tgt, 32)
        res = (360, 400)
        cr, gr = overdraw_pass(res, True)              # every front face (no depth test)
        cr2, gr2 = overdraw_pass(res, False)           # opaque drawn first, depth-tested
        allL = cr + gr
        cov = allL > 0.5
        dt = cr2 + np.minimum(gr2, 1.0)
        n = max(int(cov.sum()), 1)
        FACTS["overdraw"] = dict(
            covered_frac=round(float(cov.mean()), 4),
            all_mean=round(float(allL[cov].mean()), 2) if cov.any() else 0,
            all_p95=round(float(np.percentile(allL[cov], 95)), 2) if cov.any() else 0,
            cards_mean=round(float(cr[cov].mean()), 2) if cov.any() else 0,
            opaque_mean=round(float(gr[cov].mean()), 2) if cov.any() else 0,
            depth_tested_mean=round(float(dt[cov].mean()), 2) if cov.any() else 0,
            depth_tested_p95=round(float(np.percentile(dt[cov], 95)), 2) if cov.any() else 0,
            fragments_per_screen_px_all=round(float(allL.sum() / allL.size), 3),
            fragments_per_screen_px_depth_tested=round(float(dt.sum() / dt.size), 3))
        heat(allL, os.path.join(OUT, SHOT + "-all.jpg"))
        heat(dt, os.path.join(OUT, SHOT + "-depth.jpg"))
        print("OVERDRAW", json.dumps(FACTS["overdraw"]))
elif parts[0] in ("group", "far"):
    opt = parts[1] == "opt"
    layout = [(-14, 18, "umbrella", 11.0, 81), (-3, 22, "maritime", 13.0, 82), (8, 17, "umbrella", 10.0, 83),
              (17, 26, "young", 5.0, 84), (-22, 29, "windswept", 7.0, 85), (3, 34, "maritime", 12.0, 86),
              (13, 39, "umbrella", 11.0, 87), (-9, 41, "young", 6.0, 88)]
    eye = (0.0, -14.0, hgt(0, -14) + 1.7) if parts[0] == "group" else (6.0, -95.0, 7.0)
    for (x, y, kind, h, seed) in layout:
        d = math.hypot(x - eye[0], y - eye[1])
        if not opt:
            style = "bench"
        elif parts[0] == "group":
            style = "hybrid" if d < 35 else "lod1"
        else:
            # far: LOD1 at every harbor distance. The first try put LOD2 beyond 125 m (kept as
            # renders/far-opt-lod2-q13first.jpg): its masses read as flat grey slabs, and an 11 m tree at 125 m is
            # still ~45 px tall in the game camera. LOD2 is for the board (Q13-19) only
            style = "lod1"
        tree(style, kind, h, seed, (x, y, hgt(x, y) - 0.1), heading=seed * 0.7)
    gt = 0
    rng = random.Random(5)
    for k in range(10):
        x, y = rng.uniform(-24, 22), rng.uniform(12, 40)
        for m in range(rng.randint(2, 3)):
            gx, gy = x + rng.uniform(-1.6, 1.6), y + rng.uniform(-1.2, 1.2)
            _, t = gorse((gx, gy, hgt(gx, gy) - 0.15), rng.uniform(0.55, 1.0), 300 + k * 7 + m, opt)
            gt += t
    rt = 0
    for k in range(7):
        x, y = rng.uniform(-26, 24), rng.uniform(11, 30)
        s = rng.uniform(0.6, 1.5)
        _, t = rock((x, y, hgt(x, y) - 0.35 * s), s, 40 + k, 1 if opt else 2)
        rt += t
    FACTS["tris"] = dict(gorse=gt, rock=rt, trees=sum(t["total"] for t in FACTS["trees"]))
    ground([(x, y, h * 0.42) for (x, y, kind, h, seed) in layout], path=((-6, -10), (14, 44), 2.2))
    if parts[0] == "group":
        look(eye, (0.0, 24.0, hgt(0, 24) + 4.5), 26)
        beauty((1280, 720))
    else:
        look(eye, (2.0, 26.0, hgt(2, 26) + 4.0), 50)
        beauty((1280, 720))
    render(SHOT + ".jpg")

elif parts[0] == "board":
    which, dist = parts[1], float(parts[2])
    kinds = [("umbrella", 6.2), ("maritime", 6.8), ("young", 3.3), ("windswept", 4.2)] * 2
    for i, (kd, ht) in enumerate(kinds):
        x, y = (i % 4 - 1.5) * 7.0, (i // 4) * 7.0
        if which == "old":
            bp, bt = bmesh.new(), bmesh.new()
            FL.pine(bp, bt, (x, y, -0.2), ht, kd, 900 + i, wind=(1.0, 0.3))
            tris = {}
            for bm, mname, nm in ((bp, "bench", "needles"), (bt, "bark", "bark")):
                me = bpy.data.meshes.new("old_" + nm)
                bm.to_mesh(me)
                bm.free()
                me.materials.append(mats()[mname])
                coll.objects.link(bpy.data.objects.new("old_" + nm, me))
                tris[nm] = sum(len(p.vertices) - 2 for p in me.polygons)
            FACTS["trees"].append(dict(style="old", kind=kd, h=ht, tris=tris, total=sum(tris.values())))
        else:
            tree(which, kd, ht, 900 + i, (x, y, -0.2), heading=i * 0.8)
    ground([], size=(700.0, 700.0), step=7.0, y0=-350.0)   # wider than the view, so no edge shows
    a = math.radians(35)
    eye, target = (0.0, 3.5 - dist * math.cos(a), dist * math.sin(a)), (0.0, 3.5, 1.5)
    cd.sensor_fit = "VERTICAL"
    look(eye, target, 35)
    cd.angle_y = math.radians(70)
    beauty((1280, 720))
    render(SHOT + ".jpg")                           # what the player sees: the whole game view
    cd.sensor_fit = "HORIZONTAL"                    # the same camera zoomed onto the group (about 36 studs wide)
    cd.angle_x = 2.0 * math.atan(18.0 / dist)
    render(SHOT + "-zoom.jpg")

FACTS["seconds"] = round(time.time() - T0, 1)
with open(os.path.join(OUT, "facts", SHOT + ".json"), "w") as fh:
    json.dump(FACTS, fh, indent=1)
print("FACTS", json.dumps({k: v for k, v in FACTS.items() if k != "trees"}), [t["total"] for t in FACTS["trees"]])
