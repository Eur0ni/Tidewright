# Q27 living world: the first three animals (dolphin, herring gull, a school of small coastal fish), built from
# measured body sections, skinned, painted and exported for Import 3D. Animated by code in the game (Ambient/Rig
# turns the bones): no animation upload.
#   blender -b --factory-startup --python ambient-life/build_life.py -- [render]
# (from art/production). Writes ambient-life/life.blend, ambient-life/tex/*.png, ambient-life/life-facts.json,
# roblox_export/life/life_v1.glb, and with "render" ambient-life/renders/*.jpg.
#
# Scale: the sea's animals use the board's sea scale, the whale's rule (1.5x the ship's 0.426 studs a metre): a 2.6 m
# bottlenose dolphin is 1.66 studs. Gulls fly over miniature towns, so they sit between the two scales (0.5 stud
# wingspan, a house is ~1 stud tall). The fish are only for close inspection: 0.14 studs, 24 to a school.
#
# References (proportions, not copied art): bottlenose dolphin (Tursiops truncatus): max depth ~0.2 of length at ~35%,
# short beak, melon, falcate dorsal fin at mid-body, flukes ~25% of length; herring gull (Larus argentatus): wingspan
# ~2.3 body lengths, grey mantle, black wingtips with white mirrors, yellow bill with a red gonys spot, pink legs;
# herring / sprat: dark blue-grey back, silver flanks, forked tail.
import json
import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lifekit as K  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
RENDER = "render" in argv
TEX = os.path.join(HERE, "tex")
OUT = os.path.join(HERE, "..", "roblox_export", "life")
os.makedirs(TEX, exist_ok=True)
os.makedirs(OUT, exist_ok=True)
K.clear()
facts = {}


# ------------------------------------------------------------------ dolphin
DL = 1.66
# (t, width, upper depth, lower depth, centre height), in body lengths, front to back
DSEC = [
    (0.015, 0.018, 0.014, 0.016, -0.006), (0.045, 0.027, 0.021, 0.023, -0.007), (0.066, 0.038, 0.031, 0.029, -0.004),
    (0.078, 0.050, 0.050, 0.036, 0.004), (0.095, 0.066, 0.072, 0.047, 0.010), (0.125, 0.080, 0.086, 0.060, 0.012),
    (0.17, 0.091, 0.095, 0.073, 0.010), (0.22, 0.098, 0.101, 0.084, 0.007), (0.29, 0.102, 0.104, 0.095, 0.003),
    (0.36, 0.102, 0.104, 0.098, 0.001), (0.44, 0.097, 0.100, 0.093, 0.0), (0.52, 0.086, 0.091, 0.080, 0.0),
    (0.60, 0.069, 0.077, 0.063, 0.002), (0.68, 0.050, 0.063, 0.047, 0.004), (0.75, 0.034, 0.052, 0.036, 0.005),
    (0.81, 0.023, 0.042, 0.027, 0.005), (0.86, 0.016, 0.030, 0.020, 0.004), (0.91, 0.012, 0.017, 0.013, 0.002),
]
DBONES = [("Root", 0.36), ("Head", 0.22), ("Spine", 0.46), ("Tail1", 0.60), ("Tail2", 0.73), ("Fluke", 0.87)]


def dy(t):
    return DL * (0.5 - t)


def dz(t):
    for (ta, *a), (tb, *b) in zip(DSEC, DSEC[1:]):
        if ta <= t <= tb:
            k = (t - ta) / (tb - ta)
            return DL * (a[3] + (b[3] - a[3]) * k)
    return 0.0


def dolphin(lod):
    m = K.Mesh()
    n = 24 if lod == 0 else 10
    secs = DSEC if lod == 0 else DSEC[::2] + [DSEC[-1]]
    w_at = K.blend_along([(0.12, "Dol_Head"), (0.30, "Dol_Root"), (0.46, "Dol_Spine"), (0.62, "Dol_Tail1"),
                          (0.77, "Dol_Tail2"), (0.90, "Dol_Fluke")])
    st = [(t, dy(t), DL * w, DL * ht, DL * hb, DL * zc) for (t, w, ht, hb, zc) in secs]
    K.loft(m, st, n, 0.0, 0.7, w_at, tip_front=(dy(0.0), DL * -0.006), tip_back=(dy(0.935), DL * 0.002))
    top_z = lambda t: DL * next((zc + ht for (tt, w, ht, hb, zc) in DSEC if tt >= t), 0.0)  # noqa: E731
    # dorsal fin: falcate, base 0.40-0.56, tip swept back past the trailing base
    out = [(0, -0.012), (0.022, 0.032), (0.05, 0.068), (0.085, 0.096), (0.118, 0.110), (0.128, 0.106),
           (0.118, 0.090), (0.112, 0.065), (0.118, 0.040), (0.135, 0.015), (0.16, -0.012)]
    out = [(u * DL, v * DL) for u, v in out]
    K.fin(m, out, (0, dy(0.40), top_z(0.40) - DL * 0.004), (0, -1, 0), (0, 0, 1), DL * 0.022,
          {"Dol_Spine": 0.75, "Dol_Root": 0.25}, (0.0, 0.72, 0.3, 0.84), (0.3, 0.72, 0.6, 0.84))
    # pectoral fins: low on the sides behind the eye, swept back and down
    pec = [(0, 0), (0.018, 0.04), (0.04, 0.085), (0.064, 0.122), (0.078, 0.132), (0.08, 0.118), (0.072, 0.08),
           (0.062, 0.04), (0.056, 0)]
    pec = [(u * DL, v * DL) for u, v in pec]
    for side, bone in ((1, "Dol_PecL"), (-1, "Dol_PecR")):
        t = 0.215
        w = DL * 0.094
        base = Vector((side * w * 0.82, dy(t), dz(t) - DL * 0.05))
        va = Vector((side * 1.0, -0.55, -0.42)).normalized()
        rects = ((0.6, 0.72, 0.8, 0.84), (0.8, 0.72, 1.0, 0.84))
        top, bot = rects if side > 0 else rects[::-1]
        K.fin(m, pec, base, (0, -1, 0), va, DL * 0.018, {bone: 1.0}, top, bot)
    # flukes: horizontal, swept, a notch at the middle
    fl = [(0, 0), (0.025, 0.04), (0.05, 0.085), (0.078, 0.122), (0.095, 0.136), (0.1, 0.128), (0.088, 0.098),
          (0.078, 0.06), (0.075, 0.025), (0.082, 0.004)]
    fl = [(u * DL, v * DL) for u, v in fl]
    for side in (1, -1):
        base = Vector((0, dy(0.895), DL * 0.002))
        rects = ((0.0, 0.86, 0.5, 1.0), (0.5, 0.86, 1.0, 1.0))
        top, bot = rects if side > 0 else rects[::-1]
        K.fin(m, fl, base, (0, -1, 0), (side, 0, 0), DL * 0.02, {"Dol_Fluke": 1.0}, top, bot)
    return m


def dolphin_rig(name):
    bones = []
    for bn, t in DBONES:
        h = Vector((0, dy(t), dz(t)))
        bones.append(("Dol_" + bn, h, h + Vector((0, -DL * 0.06, 0)), None))
    par = {"Dol_Head": "Dol_Root", "Dol_Spine": "Dol_Root", "Dol_Tail1": "Dol_Spine", "Dol_Tail2": "Dol_Tail1",
           "Dol_Fluke": "Dol_Tail2"}
    bones = [(b, h, t, par.get(b)) for b, h, t, _ in bones]
    for side, bn in ((1, "Dol_PecL"), (-1, "Dol_PecR")):
        h = Vector((side * DL * 0.077, dy(0.215), dz(0.215) - DL * 0.05))
        bones.append((bn, h, h + Vector((side * DL * 0.06, -DL * 0.02, -DL * 0.03)), "Dol_Root"))
    return K.armature(name, bones)


def dolphin_skin(u, v):
    t = v / 0.7
    th = u * 2 * math.pi
    d = K.np.minimum(th, 2 * math.pi - th) / math.pi                         # 0 back, 1 belly
    n1 = K.noise(u, v, 24, 3)
    n2 = K.noise(u, v, 90, 4)
    cape, flank, belly = K.hexc("#3b444c"), K.hexc("#6c757c"), K.hexc("#cdccc4")
    edge = 0.30 + 0.06 * K.np.sin(t * 9.0) + 0.05 * (n1 - 0.5)                # the cape's soft wavy edge
    col = K.mix(cape, flank, K.ss(edge - 0.06, edge + 0.08, d))
    bel = 0.70 - 0.08 * K.ss(0.12, 0.3, t) + 0.25 * K.ss(0.62, 0.8, t)          # pale belly from throat to vent
    col = K.mix(col, belly, K.ss(bel - 0.06, bel + 0.06, d))
    col = K.mix(col, K.hexc("#80888d"), K.ss(0.035, 0.07, t) * (1 - K.ss(0.04, 0.08, t)) * 0.0)
    jaw = (t < 0.07) * K.ss(0.55, 0.75, d)                                      # paler lower jaw
    col = K.mix(col, K.hexc("#a9aaa4"), jaw * 0.7)
    for c in (0.55, 1.45):                                                      # eyes
        e = K.np.hypot((th / math.pi - c) * 1.6, (t - 0.104) * 9.0)
        col = K.mix(col, K.hexc("#141618"), K.ss(0.075, 0.045, e))
    stripe = K.np.exp(-(((d - 0.5 + (t - 0.1) * 1.2) / 0.05) ** 2)) * (t > 0.1) * (t < 0.22)  # eye-to-flipper blaze
    col = K.mix(col, K.hexc("#555d64"), stripe * 0.5)
    col = tuple(c * (0.92 + 0.12 * n1 + 0.05 * (n2 - 0.5)) for c in col)
    body = v < 0.705
    fins_top = K.mix(cape, flank, 0.15 * n1)
    fins_bot = K.mix(flank, belly, 0.25)
    # fin rectangles: dorsal top/bot (dark both), pectoral top dark / bottom lighter, flukes top dark / bottom lighter
    in_dorsal = (v >= 0.715) & (v < 0.845) & (u < 0.6)
    in_pec_t = (v >= 0.715) & (v < 0.845) & (u >= 0.6) & (u < 0.8)
    in_fl_t = (v >= 0.855) & (u < 0.5)
    out = []
    for i in range(3):
        c = K.np.where(body, col[i], fins_bot[i])
        c = K.np.where(in_dorsal | in_pec_t | in_fl_t, fins_top[i] * (0.93 + 0.1 * n2), c)
        out.append(c)
    return tuple(out)


def dolphin_rough(u, v):
    n = K.noise(u, v, 40, 7)
    r = 0.30 + 0.12 * n
    return r, r, r


# ------------------------------------------------------------------ herring gull
GL = 0.22
GSEC = [
    (0.035, 0.010, 0.010, 0.012, -0.004), (0.08, 0.014, 0.016, 0.018, -0.003), (0.105, 0.020, 0.022, 0.024, 0.0),
    (0.13, 0.044, 0.048, 0.044, 0.010), (0.19, 0.058, 0.060, 0.054, 0.012), (0.25, 0.046, 0.042, 0.050, 0.0),
    (0.32, 0.072, 0.062, 0.078, -0.010), (0.44, 0.084, 0.070, 0.086, -0.006), (0.58, 0.072, 0.060, 0.066, 0.0),
    (0.70, 0.050, 0.038, 0.040, 0.006), (0.80, 0.044, 0.014, 0.016, 0.010), (0.92, 0.052, 0.007, 0.009, 0.010),
]


def gy(t):
    return GL * (0.5 - t)


def gull():
    m = K.Mesh()
    w_at = K.blend_along([(0.20, "Gull_Head"), (0.33, "Gull_Root"), (0.66, "Gull_Root"), (0.80, "Gull_Tail")])
    st = [(t, gy(t), GL * w, GL * ht, GL * hb, GL * zc) for (t, w, ht, hb, zc) in GSEC]
    K.loft(m, st, 12, 0.0, 0.6, w_at, tip_front=(gy(0.0), GL * -0.004), tip_back=(gy(0.97), GL * 0.010))
    inner = [(0, 0), (0.012, 0.16), (0.022, 0.32), (0.03, 0.48), (0.21, 0.48), (0.235, 0.30), (0.225, 0.12), (0.2, 0)]
    outer = [(0, 0), (0.05, 0.2), (0.115, 0.42), (0.19, 0.6), (0.205, 0.565), (0.198, 0.4), (0.19, 0.2), (0.18, 0)]
    inner = [(u * GL, v * GL) for u, v in inner]
    outer = [(u * GL, v * GL) for u, v in outer]
    for side, s in ((1, "L"), (-1, "R")):
        sh = Vector((side * GL * 0.05, gy(0.36), GL * 0.03))
        ua, va = Vector((0, -1, 0)), Vector((side, 0, 0))
        ti, bi = (0.0, 0.62, 0.5, 0.8), (0.0, 0.82, 0.5, 1.0)
        to, bo = (0.5, 0.62, 1.0, 0.8), (0.5, 0.82, 1.0, 1.0)
        if side < 0:
            ti, bi, to, bo = bi, ti, bo, to
        K.fin(m, inner, sh, ua, va, GL * 0.018, {"Gull_Wing%s1" % s: 1.0}, ti, bi, core=0.5)
        wrist = sh + ua * (0.03 * GL) + va * (0.48 * GL)
        K.fin(m, outer, wrist, ua, va, GL * 0.012, {"Gull_Wing%s2" % s: 1.0}, to, bo, core=0.5)
        # legs: two thin pink legs under the hips (the Legs bone tucks them back in flight)
        hip = Vector((side * GL * 0.025, gy(0.56), GL * -0.06))
        r, ln, ring = GL * 0.007, GL * 0.12, []
        for k in range(5):
            an = 2 * math.pi * k / 5
            off = Vector((math.cos(an) * r, math.sin(an) * r, 0))
            ring.append((m.vert(hip + off, {"Gull_Legs": 1.0}), m.vert(hip + off * 0.8 + Vector((0, 0, -ln)), {"Gull_Legs": 1.0})))
        for k in range(5):
            (a0, b0), (a1, b1) = ring[k], ring[(k + 1) % 5]
            m.face([a0, b0, b1, a1], [(0.9, 0.605), (0.9, 0.615), (1.0, 0.615), (1.0, 0.605)])
    return m


def gull_rig():
    b = [("Gull_Root", (0, gy(0.45), 0), (0, gy(0.55), 0), None),
         ("Gull_Head", (0, gy(0.27), GL * 0.01), (0, gy(0.15), GL * 0.01), "Gull_Root"),
         ("Gull_Tail", (0, gy(0.72), GL * 0.006), (0, gy(0.9), GL * 0.006), "Gull_Root"),
         ("Gull_Legs", (0, gy(0.56), GL * -0.06), (0, gy(0.56), GL * -0.16), "Gull_Root")]
    for side, s in ((1, "L"), (-1, "R")):
        sh = (side * GL * 0.05, gy(0.36), GL * 0.03)
        wr = (side * GL * 0.53, gy(0.39), GL * 0.03)
        b.append(("Gull_Wing%s1" % s, sh, wr, "Gull_Root"))
        b.append(("Gull_Wing%s2" % s, wr, (side * GL * 1.1, gy(0.5), GL * 0.03), "Gull_Wing%s1" % s))
    return K.armature("Gull_Rig", b)


def gull_skin(u, v):
    np = K.np
    t = v / 0.6
    th = u * 2 * math.pi
    d = np.minimum(th, 2 * math.pi - th) / math.pi
    white, grey, black = K.hexc("#eceeec"), K.hexc("#8d98a1"), K.hexc("#1b1c1e")
    col = white
    mantle = K.ss(0.27, 0.34, t) * (1 - K.ss(0.74, 0.8, t)) * (1 - K.ss(0.26, 0.36, d))
    col = K.mix(col, grey, mantle)
    bill = t < 0.112
    col = tuple(np.where(bill, c, w) for c, w in zip(K.hexc("#d9b33c"), col))
    spot = (t > 0.05) & (t < 0.085) & (d > 0.62)
    col = tuple(np.where(spot, c, w) for c, w in zip(K.hexc("#c0392b"), col))
    for c in (0.42, 1.58):
        e = np.hypot((th / math.pi - c) * 1.4, (t - 0.16) * 7.0)
        col = K.mix(col, K.hexc("#e8c33c"), K.ss(0.11, 0.08, e))
        col = K.mix(col, black, K.ss(0.07, 0.045, e))
    body = v < 0.605
    legs = (v >= 0.6) & (v < 0.62) & (u >= 0.9)
    # wing rectangles: x = chord (0 leading, 1 trailing), y = span (0 root, 1 tip)
    top = (v >= 0.62) & (v < 0.8)
    bot = v >= 0.82
    outer = u >= 0.5
    x = np.where(outer, (u - 0.5) * 2, u * 2)
    y = np.where(top, (v - 0.62) / 0.18, (v - 0.82) / 0.18)
    wt = grey
    wt = K.mix(wt, white, K.ss(0.78, 0.9, x) * (1 - outer * K.ss(0.3, 0.5, y)))           # white trailing edge
    tipb = outer * K.ss(0.38, 0.5, y)
    wt = K.mix(wt, black, tipb)
    mirror = outer * np.exp(-(((y - 0.88) / 0.05) ** 2 + ((x - 0.5) / 0.25) ** 2))
    wt = K.mix(wt, white, mirror * 0.95)
    wb = K.mix(white, black, outer * K.ss(0.62, 0.78, y) * 0.9)
    out = []
    for i in range(3):
        c = np.where(body, col[i], np.where(top, wt[i], wb[i]))
        c = np.where(legs, K.hexc("#d9a69a")[i], c)
        out.append(c)
    return tuple(out)


# ------------------------------------------------------------------ fish school
FL = 0.14
NFISH = 24
FSEC = [(0.08, 0.035, 0.05, 0.05, 0.0), (0.25, 0.058, 0.09, 0.085, 0.0), (0.5, 0.05, 0.08, 0.075, 0.0),
        (0.74, 0.026, 0.045, 0.04, 0.0), (0.86, 0.012, 0.02, 0.02, 0.0)]


def school_positions():
    rng = random.Random(27)
    pts = []
    while len(pts) < NFISH:
        x, y, z = rng.uniform(-0.6, 0.6), rng.uniform(-1.2, 1.2), rng.uniform(-0.05, 0.05)
        if (x / 0.6) ** 2 + (y / 1.2) ** 2 > 1:
            continue
        if any((Vector((x, y, z)) - q).length < 0.22 for q in pts):
            continue
        pts.append(Vector((x, y, z)))
    return pts


def school():
    m = K.Mesh()
    pts = school_positions()
    for i, c in enumerate(pts):
        bn = "Fish_%02d" % (i + 1)
        w = lambda t, bn=bn: {bn: 1.0}  # noqa: E731
        st = [(t, c.y + FL * (0.5 - t), FL * a, FL * ht, FL * hb, c.z + FL * zc) for (t, a, ht, hb, zc) in FSEC]
        rings_start = len(m.v)
        K.loft(m, st, 6, 0.0, 0.8, w, tip_front=(c.y + FL * 0.5, c.z), tip_back=(c.y + FL * (0.5 - 0.9), c.z))
        for k in range(rings_start, len(m.v)):                           # loft is centred on x = 0: move it to the fish
            m.v[k].x += c.x
        tail = [(0, 0), (0.06, 0.09), (0.13, 0.13), (0.085, 0.03), (0.095, 0), (0.085, -0.03), (0.13, -0.13), (0.06, -0.09)]
        tail = [(u * FL, v * FL) for u, v in tail]
        K.fin(m, tail, (c.x, c.y + FL * (0.5 - 0.84), c.z), (0, -1, 0), (0, 0, 1), FL * 0.012, {bn: 1.0},
              (0.0, 0.82, 0.5, 1.0), (0.5, 0.82, 1.0, 1.0))
    return m, pts


def school_rig(pts):
    b = [("Fish_Root", (0, 0, 0), (0, -0.3, 0), None)]
    for i, c in enumerate(pts):
        b.append(("Fish_%02d" % (i + 1), tuple(c), tuple(c + Vector((0, -FL * 0.5, 0))), "Fish_Root"))
    return K.armature("Fish_Rig", b)


def fish_skin(u, v):
    np = K.np
    t = v / 0.8
    th = u * 2 * math.pi
    d = np.minimum(th, 2 * math.pi - th) / math.pi
    back, silver, belly = K.hexc("#2f3d48"), K.hexc("#a9b5b9"), K.hexc("#dfe3e1")
    col = K.mix(back, silver, K.ss(0.25, 0.45, d))
    col = K.mix(col, belly, K.ss(0.7, 0.85, d))
    col = K.mix(col, K.hexc("#566f6a"), np.exp(-(((d - 0.33) / 0.05) ** 2)) * 0.5)      # a faint green line
    body = v < 0.805
    out = [np.where(body, col[i], K.hexc("#6d7a80")[i]) for i in range(3)]
    return tuple(out)


# ------------------------------------------------------------------ build
dimg = K.paint("Dolphin_albedo", 512, dolphin_skin, os.path.join(TEX, "dolphin_albedo.png"))
drough = K.paint("Dolphin_rough", 256, dolphin_rough, os.path.join(TEX, "dolphin_rough.png"))
gimg = K.paint("Gull_albedo", 256, gull_skin, os.path.join(TEX, "gull_albedo.png"))
fimg = K.paint("Fish_albedo", 128, fish_skin, os.path.join(TEX, "fish_albedo.png"))
dmat = K.material("Dolphin", dimg, drough)
gmat = K.material("Gull", gimg)
fmat = K.material("Fish", fimg)

objs = []
for lod in (0, 1):
    rig = dolphin_rig("Dolphin%d_Rig" % lod)
    me = dolphin(lod)
    ob = me.to_object("Dolphin_LOD%d" % lod, dmat, rig)
    facts["Dolphin_LOD%d" % lod] = me.tris()
    objs += [rig, ob]
grig = gull_rig()
gm = gull()
gob = gm.to_object("Gull", gmat, grig)
facts["Gull"] = gm.tris()
objs += [grig, gob]
fm, pts = school()
frig = school_rig(pts)
fob = fm.to_object("FishSchool", fmat, frig)
facts["FishSchool"] = fm.tris()
facts["fish"] = NFISH
objs += [frig, fob]

# lay them out apart so Import 3D's preview is readable (the game moves each model on its own)
for (rig, ob), x in zip([(objs[i], objs[i + 1]) for i in range(0, len(objs), 2)], (0, 0, 3, 6)):
    rig.location.x += x
for i, o in enumerate(objs):
    if o.type == "ARMATURE" and o.name.startswith("Dolphin1"):
        o.location.y += 2.5

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "life.blend"))
K.export_glb(os.path.join(OUT, "life_v1.glb"), objs)
facts["glb_kb"] = round(os.path.getsize(os.path.join(OUT, "life_v1.glb")) / 1024)
facts["bones"] = {"Dolphin": [b.name for b in objs[0].data.bones], "Gull": [b.name for b in grig.data.bones],
                  "FishSchool": len(frig.data.bones)}
json.dump(facts, open(os.path.join(HERE, "life-facts.json"), "w"), indent=1)
print("LIFE", json.dumps({k: v for k, v in facts.items() if k != "bones"}))

if RENDER:
    import render_life  # noqa: E402
    render_life.run(objs, os.path.join(HERE, "renders"))
