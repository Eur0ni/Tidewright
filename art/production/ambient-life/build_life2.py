# Q27 living world, second batch: a humpback whale and a basking shark (uncommon visitors), and the two legendary
# creatures (development only): the Kraken and the Sea Serpent. Built like build_life.py (measured sections, lofts,
# lens fins, weights along the body, colours painted into the UVs), animated by code in the game (no upload).
#   blender -b --factory-startup --python ambient-life/build_life2.py -- [render]
# (from art/production). Writes ambient-life/life2.blend, tex/*.png, life2-facts.json,
# roblox_export/life/life_v2.glb (humpback, shark) and roblox_export/life/myths_v1.glb (kraken, serpent).
#
# Scale: the whale's rule, 0.639 studs a metre (1.5 x the ships' 0.426). Humpback 13 m = 8.3 studs, basking shark
# 8 m = 5.1 studs. The legends are bigger than anything real but stay smaller than an island (a home is ~26 across).
#
# References (proportions only, nothing copied): humpback (Megaptera novaeangliae): long pectorals ~1/3 of the length,
# white below, knobbly head, throat grooves, small dorsal on a hump, broad serrated flukes white underneath; basking
# shark (Cetorhinus maximus): conical snout, gill slits nearly around the head, tall triangular first dorsal, crescent
# tail with the longer upper lobe, grey-brown mottling. The Kraken (a giant cephalopod of northern sea tales) and the
# Sea Serpent are this game's own designs: a maroon mottled mantle with fin flaps, amber eyes, eight arms and two long
# club tentacles; a teal-bronze serpent with a low spined crest. No gore, nothing taken from any other game or film.
import json
import math
import os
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
np = K.np


def interp(secs, t, idx):
    for (ta, *a), (tb, *b) in zip(secs, secs[1:]):
        if ta <= t <= tb:
            k = (t - ta) / (tb - ta)
            return a[idx] + (b[idx] - a[idx]) * k
    return secs[0][idx + 1] if t < secs[0][0] else secs[-1][idx + 1]


def scaled(outline, s):
    return [(u * s, v * s) for u, v in outline]


def tube(m, pts, radii, n, weight_at, v0, v1, u0=0.0, u1=1.0, normal0=None, tip=True):
    """A tube along a polyline (parallel-transport frames). radii per point; weight_at(i) -> {bone: w}.
    u = angle from normal0 (0) around; v along the tube in [v0, v1]. Closes the far end with a tip vertex."""
    pts = [Vector(p) for p in pts]
    N = len(pts)
    tans = []
    for i in range(N):
        a = pts[max(0, i - 1)]
        b = pts[min(N - 1, i + 1)]
        tans.append((b - a).normalized())
    nrm = Vector(normal0) if normal0 is not None else Vector((0, 0, 1))
    nrm = (nrm - tans[0] * nrm.dot(tans[0])).normalized()
    frames = []
    for i in range(N):
        if i > 0:
            axis = tans[i - 1].cross(tans[i])
            if axis.length > 1e-6:
                ang = tans[i - 1].angle(tans[i])
                from mathutils import Matrix
                nrm = (Matrix.Rotation(ang, 3, axis.normalized()) @ nrm).normalized()
        frames.append((nrm.copy(), tans[i].cross(nrm).normalized()))
    rings = []
    for i in range(N):
        nn, bb = frames[i]
        ring = []
        for k in range(n + 1):
            th = 2 * math.pi * k / n
            p = pts[i] + (nn * math.cos(th) + bb * math.sin(th)) * radii[i]
            ring.append(m.vert(p, weight_at(i)))
        rings.append(ring)
    for i in range(N - 1):
        va, vb = v0 + (v1 - v0) * i / (N - 1), v0 + (v1 - v0) * (i + 1) / (N - 1)
        for k in range(n):
            ua, ub = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n
            m.face([rings[i][k], rings[i + 1][k], rings[i + 1][k + 1], rings[i][k + 1]],
                   [(ua, va), (ua, vb), (ub, vb), (ub, va)])
    if tip:
        end = pts[-1] + tans[-1] * radii[-1] * 1.5
        tv = m.vert(end, weight_at(N - 1))
        for k in range(n):
            ua, ub = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n
            m.face([rings[-1][k], tv, rings[-1][k + 1]], [(ua, v1), ((ua + ub) / 2, v1), (ub, v1)])
    return rings


def transform(m, i0, fn):
    for i in range(i0, len(m.v)):
        m.v[i] = Vector(fn(m.v[i]))


# ================================================================== humpback
HL = 8.3
HSEC = [  # (t, width, upper depth, lower depth, centre height) in body lengths
    # Q28: a broad flat-topped head (the rostrum seen from above is wide and rounded), the lower jaw deep and jutting;
    # a laterally narrow, deeper tail stock before the flukes
    (0.02, 0.038, 0.010, 0.024, -0.012), (0.06, 0.072, 0.020, 0.052, -0.014), (0.12, 0.098, 0.036, 0.084, -0.014),
    (0.20, 0.114, 0.060, 0.106, -0.009), (0.28, 0.121, 0.082, 0.117, -0.004), (0.36, 0.121, 0.090, 0.114, 0.0),
    (0.45, 0.111, 0.088, 0.100, 0.002), (0.55, 0.090, 0.080, 0.080, 0.004), (0.65, 0.062, 0.070, 0.056, 0.006),
    (0.74, 0.037, 0.056, 0.038, 0.006), (0.82, 0.020, 0.044, 0.028, 0.005), (0.88, 0.012, 0.032, 0.019, 0.003),
    (0.92, 0.009, 0.018, 0.012, 0.002),
]


def knob(m, c, r, uv, w):
    """A small rounded lump (an octahedron, eight faces) with one UV: humpback tubercles, barnacles."""
    c = Vector(c)
    ps = [c + Vector(d) * r for d in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -0.4))]
    vi = [m.vert(p, w) for p in ps]
    for a_, b_ in ((0, 2), (2, 1), (1, 3), (3, 0)):
        m.face([vi[a_], vi[b_], vi[4]], [uv, uv, uv])
        m.face([vi[b_], vi[a_], vi[5]], [uv, uv, uv])


def hy(t):
    return HL * (0.5 - t)


def hz(t):
    return HL * interp(HSEC, t, 3)


def htop(t):
    return HL * (interp(HSEC, t, 3) + interp(HSEC, t, 1))


def humpback():
    m = K.Mesh()
    w_at = K.blend_along([(0.13, "Hump_Head"), (0.33, "Hump_Root"), (0.50, "Hump_Spine"), (0.64, "Hump_Tail1"),
                          (0.78, "Hump_Tail2"), (0.91, "Hump_Fluke")])
    st = [(t, hy(t), HL * w, HL * ht, HL * hb, HL * zc) for (t, w, ht, hb, zc) in HSEC]
    K.loft(m, st, 22, 0.0, 0.7, w_at, tip_front=(hy(0.0), HL * -0.012), tip_back=(hy(0.945), HL * 0.002))
    # the small dorsal fin on its hump (two-thirds back)
    dors = scaled([(0, -0.006), (0.02, 0.012), (0.04, 0.026), (0.055, 0.032), (0.062, 0.026), (0.06, 0.012),
                   (0.07, 0.002), (0.085, -0.006)], HL)
    K.fin(m, dors, (0, hy(0.62), htop(0.62) - HL * 0.006), (0, -1, 0), (0, 0, 1), HL * 0.016,
          {"Hump_Tail1": 0.6, "Hump_Spine": 0.4}, (0.0, 0.72, 0.25, 0.84), (0.25, 0.72, 0.5, 0.84))
    # the long knobbly pectorals: a scalloped leading edge, swept back and down
    pec = [(0, 0)]
    for k in range(1, 13):  # leading edge with clear knobs (the tubercles that make a humpback flipper)
        s = k / 12
        pec.append((0.034 * s + (0.008 if k % 2 else -0.002) * (1 - 0.4 * s), 0.325 * s))
    pec += [(0.046, 0.33), (0.056, 0.29), (0.064, 0.2), (0.07, 0.11), (0.073, 0.03), (0.07, 0)]  # narrow, pointed tip
    pec = scaled(pec, HL)
    for side, bone, rects in ((1, "Hump_PecL", ((0.5, 0.72, 0.75, 0.84), (0.75, 0.72, 1.0, 0.84))),
                              (-1, "Hump_PecR", ((0.75, 0.72, 1.0, 0.84), (0.5, 0.72, 0.75, 0.84)))):
        t = 0.30
        base = Vector((side * HL * 0.105, hy(t), hz(t) - HL * 0.07))
        va = Vector((side * 1.0, -0.42, -0.5)).normalized()
        K.fin(m, pec, base, (0, -1, 0), va, HL * 0.016, {bone: 1.0}, rects[0], rects[1])
    # flukes: broad, swept, a serrated trailing edge and a notch
    fl = [(0, 0), (0.022, 0.045), (0.048, 0.095), (0.074, 0.138), (0.094, 0.168), (0.106, 0.18), (0.1, 0.168),
          (0.086, 0.15), (0.096, 0.132), (0.082, 0.112), (0.092, 0.094), (0.077, 0.074), (0.086, 0.056), (0.072, 0.038),
          (0.08, 0.022), (0.068, 0.01), (0.074, 0.002)]  # Q28: broader, pointed tips, a deeper serrated trailing edge
    fl = scaled(fl, HL)
    for side in (1, -1):
        base = Vector((0, hy(0.905), HL * 0.002))
        rects = ((0.0, 0.86, 0.5, 1.0), (0.5, 0.86, 1.0, 1.0))
        top, bot = rects if side > 0 else rects[::-1]
        K.fin(m, fl, base, (0, -1, 0), (side, 0, 0), HL * 0.018, {"Hump_Fluke": 1.0}, top, bot)
    # Q28: the tubercles as real knobs: rows along the flat top of the rostrum and down the lower jaw's edge
    for k in range(9):
        t = 0.025 + k * 0.014
        w_ = HL * interp(HSEC, t, 0)
        for xs in ((0.0,) if k % 2 else (-0.45, 0.45)):
            knob(m, (xs * w_, hy(t), htop(t) + HL * 0.002), HL * 0.0065, (0.0, t * 0.7), {"Hump_Head": 1.0})
        for side in (1, -1):
            knob(m, (side * w_ * 0.86, hy(t), hz(t) - HL * interp(HSEC, t, 2) * 0.35), HL * 0.0055, (0.3, t * 0.7),
                 {"Hump_Head": 1.0})
    # barnacle clusters on the chin and the throat
    for k in range(7):
        t = 0.05 + k * 0.016
        side = 1 if k % 2 else -1
        knob(m, (side * HL * 0.02 * (k % 3), hy(t), hz(t) - HL * interp(HSEC, t, 2) * 0.97), HL * 0.007, (0.5, 0.08),
             {"Hump_Head": 1.0})
    return m


def humpback_rig():
    bones = []
    par = {"Hump_Head": "Hump_Root", "Hump_Spine": "Hump_Root", "Hump_Tail1": "Hump_Spine",
           "Hump_Tail2": "Hump_Tail1", "Hump_Fluke": "Hump_Tail2"}
    for bn, t in (("Root", 0.36), ("Head", 0.18), ("Spine", 0.50), ("Tail1", 0.64), ("Tail2", 0.77),
                  ("Fluke", 0.89)):
        h = Vector((0, hy(t), hz(t)))
        name = "Hump_" + bn
        bones.append((name, h, h + Vector((0, -HL * 0.06, 0)), par.get(name)))
    for side, bn in ((1, "Hump_PecL"), (-1, "Hump_PecR")):
        h = Vector((side * HL * 0.1, hy(0.30), hz(0.30) - HL * 0.07))
        bones.append((bn, h, h + Vector((side * HL * 0.08, -HL * 0.03, -HL * 0.04)), "Hump_Root"))
    return K.armature("Humpback_Rig", bones)


def humpback_skin(u, v):
    t = v / 0.7
    th = u * 2 * math.pi
    d = np.minimum(th, 2 * math.pi - th) / math.pi
    n1 = K.noise(u, v, 20, 11)
    n2 = K.noise(u, v, 70, 12)
    back, white = K.hexc("#23272b"), K.hexc("#d8d9d4")
    col = back
    # white belly from the throat, mottled; the throat grooves as fine dark lines
    edge = 0.66 + 0.10 * (n1 - 0.5) + 0.08 * K.ss(0.45, 0.7, t)
    belly = K.ss(edge - 0.05, edge + 0.05, d) * (1 - K.ss(0.5, 0.62, t))
    col = K.mix(col, white, belly * (0.75 + 0.25 * n2))
    grooves = (np.sin(th * 46) > 0.75) * (d > 0.62) * (t > 0.05) * (t < 0.46)
    col = K.mix(col, K.hexc("#3a3e42"), grooves * 0.55)
    # tubercles: pale knobs on the head and chin
    knobs = (K.noise(u, v, 160, 13) > 0.83) * (t < 0.14)
    col = K.mix(col, K.hexc("#6a6e70"), knobs * 0.7)
    barn = (K.noise(u, v, 90, 15) > 0.78) * (t < 0.16) * (d > 0.55)        # Q28: pale barnacle patches on the chin
    col = K.mix(col, K.hexc("#b5ae9e"), barn * 0.7)
    scars = (np.abs(np.sin(th * 3 + t * 40)) < 0.03) * (t > 0.3) * (t < 0.6) * (d < 0.4)  # a few old pale scratches
    col = K.mix(col, K.hexc("#6e7276"), scars * 0.5)
    for c in (0.6, 1.4):  # small eyes low on the side
        e = np.hypot((th / math.pi - c) * 1.4, (t - 0.17) * 10.0)
        col = K.mix(col, K.hexc("#0d0e10"), K.ss(0.07, 0.04, e))
    col = tuple(c * (0.9 + 0.14 * n1) for c in col)
    body = v < 0.705
    in_dorsal = (v >= 0.715) & (v < 0.845) & (u < 0.5)
    in_pec_t = (v >= 0.715) & (v < 0.845) & (u >= 0.5) & (u < 0.75)
    in_fl_t = (v >= 0.855) & (u < 0.5)
    pec_white = K.mix(white, back, (K.noise(u, v, 30, 14) > 0.7) * 0.6)  # flipper tops white with dark patches
    fluke_under = K.mix(white, back, K.ss(0.42, 0.5, np.abs((u % 0.5) * 2 - 0.5)) * 0.85)
    out = []
    for i in range(3):
        c = np.where(body, col[i], white[i] * (0.92 + 0.08 * n2))
        c = np.where(in_dorsal | in_fl_t, back[i] * (0.95 + 0.1 * n2), c)
        c = np.where(in_pec_t, pec_white[i], c)
        c = np.where((v >= 0.855) & (u >= 0.5), fluke_under[i], c)
        out.append(c)
    return tuple(out)


# ================================================================== basking shark
SL = 5.1
SSEC = [
    # Q28: a conical, slightly upturned snout over a long underslung mouth; the head long (gills from 0.15 to 0.29);
    # a stout body, then a slender keeled peduncle
    (0.01, 0.010, 0.010, 0.008, 0.006), (0.04, 0.030, 0.030, 0.022, 0.006), (0.08, 0.056, 0.050, 0.046, 0.002),
    (0.14, 0.082, 0.070, 0.070, -0.004), (0.22, 0.098, 0.082, 0.082, -0.005), (0.32, 0.104, 0.090, 0.086, -0.004),
    (0.42, 0.098, 0.088, 0.082, -0.002), (0.52, 0.082, 0.078, 0.070, 0.0), (0.62, 0.060, 0.064, 0.052, 0.002),
    (0.71, 0.040, 0.047, 0.036, 0.004), (0.78, 0.024, 0.032, 0.024, 0.006), (0.84, 0.015, 0.022, 0.016, 0.008),
    (0.88, 0.012, 0.019, 0.013, 0.010),
]


def sy(t):
    return SL * (0.5 - t)


def sz(t):
    return SL * interp(SSEC, t, 3)


def stop_(t):
    return SL * (interp(SSEC, t, 3) + interp(SSEC, t, 1))


def shark():
    m = K.Mesh()
    w_at = K.blend_along([(0.12, "Shark_Head"), (0.32, "Shark_Root"), (0.48, "Shark_Spine"), (0.63, "Shark_Tail1"),
                          (0.77, "Shark_Tail2"), (0.88, "Shark_Caudal")])
    st = [(t, sy(t), SL * w, SL * ht, SL * hb, SL * zc) for (t, w, ht, hb, zc) in SSEC]
    K.loft(m, st, 20, 0.0, 0.7, w_at, tip_front=(sy(-0.01), SL * 0.006), tip_back=(sy(0.90), SL * 0.010))
    dors = scaled([(0, -0.005), (0.03, 0.045), (0.058, 0.09), (0.08, 0.125), (0.092, 0.136), (0.1, 0.13), (0.104, 0.1),
                   (0.11, 0.05), (0.122, 0.015), (0.138, -0.005)], SL)  # Q28: tall, triangular, the tip rounded
    K.fin(m, dors, (0, sy(0.40), stop_(0.40) - SL * 0.005), (0, -1, 0), (0, 0, 1), SL * 0.014,
          {"Shark_Spine": 0.7, "Shark_Root": 0.3}, (0.0, 0.72, 0.25, 0.84), (0.25, 0.72, 0.5, 0.84))
    d2 = scaled([(0, -0.003), (0.015, 0.02), (0.03, 0.03), (0.04, 0.018), (0.05, -0.003)], SL)
    K.fin(m, d2, (0, sy(0.74), stop_(0.74) - SL * 0.003), (0, -1, 0), (0, 0, 1), SL * 0.008,
          {"Shark_Tail2": 1.0}, (0.0, 0.72, 0.25, 0.84), (0.25, 0.72, 0.5, 0.84))
    pec = scaled([(0, 0), (0.025, 0.055), (0.05, 0.11), (0.07, 0.155), (0.082, 0.17), (0.088, 0.15), (0.082, 0.09),
                  (0.08, 0.035), (0.078, 0)], SL)
    for side, bone, rects in ((1, "Shark_PecL", ((0.5, 0.72, 0.75, 0.84), (0.75, 0.72, 1.0, 0.84))),
                              (-1, "Shark_PecR", ((0.75, 0.72, 1.0, 0.84), (0.5, 0.72, 0.75, 0.84)))):
        base = Vector((side * SL * 0.08, sy(0.31), sz(0.31) - SL * 0.06))
        va = Vector((side * 1.0, -0.5, -0.35)).normalized()
        K.fin(m, pec, base, (0, -1, 0), va, SL * 0.012, {bone: 1.0}, rects[0], rects[1])
    up = scaled([(0, -0.01), (0.02, 0.05), (0.05, 0.11), (0.09, 0.17), (0.12, 0.20), (0.13, 0.19), (0.10, 0.12),
                 (0.08, 0.06), (0.075, 0.02), (0.06, -0.01)], SL)
    lo = scaled([(0, 0.01), (0.03, -0.045), (0.06, -0.1), (0.085, -0.145), (0.095, -0.14), (0.085, -0.08),
                 (0.072, -0.03), (0.06, 0.01)], SL)  # Q28: the lower lobe nearly as long: a crescent tail
    base = Vector((0, sy(0.86), sz(0.86)))
    K.fin(m, up, base, (0, -1, 0), (0, 0, 1), SL * 0.014, {"Shark_Caudal": 1.0}, (0.0, 0.86, 0.5, 1.0),
          (0.5, 0.86, 1.0, 1.0))
    K.fin(m, lo, base, (0, -1, 0), (0, 0, 1), SL * 0.012, {"Shark_Caudal": 1.0}, (0.0, 0.86, 0.5, 1.0),
          (0.5, 0.86, 1.0, 1.0))
    return m


def shark_rig():
    par = {"Shark_Head": "Shark_Root", "Shark_Spine": "Shark_Root", "Shark_Tail1": "Shark_Spine",
           "Shark_Tail2": "Shark_Tail1", "Shark_Caudal": "Shark_Tail2"}
    bones = []
    for bn, t in (("Root", 0.32), ("Head", 0.14), ("Spine", 0.48), ("Tail1", 0.62), ("Tail2", 0.75),
                  ("Caudal", 0.86)):
        h = Vector((0, sy(t), sz(t)))
        name = "Shark_" + bn
        bones.append((name, h, h + Vector((0, -SL * 0.06, 0)), par.get(name)))
    for side, bn in ((1, "Shark_PecL"), (-1, "Shark_PecR")):
        h = Vector((side * SL * 0.075, sy(0.31), sz(0.31) - SL * 0.06))
        bones.append((bn, h, h + Vector((side * SL * 0.06, -SL * 0.03, -SL * 0.02)), "Shark_Root"))
    return K.armature("Shark_Rig", bones)


def shark_skin(u, v):
    t = v / 0.7
    th = u * 2 * math.pi
    d = np.minimum(th, 2 * math.pi - th) / math.pi
    n1 = K.noise(u, v, 26, 21)
    n2 = K.noise(u, v, 90, 22)
    back, belly = K.hexc("#4a4a44"), K.hexc("#8d8a80")
    col = K.mix(back, belly, K.ss(0.55, 0.85, d))
    col = K.mix(col, K.hexc("#33332f"), (n1 > 0.62) * 0.35)  # mottling
    col = K.mix(col, K.hexc("#6b6a62"), (n2 > 0.8) * 0.3)
    # the five long gill slits, almost meeting under the throat and over the back
    for k in range(5):  # Q28: the five enormous gill slits nearly ringing the head, pale rakers showing inside
        tc = 0.16 + k * 0.03
        slit = np.exp(-(((t - tc) / 0.0075) ** 2)) * (d > 0.05)
        col = K.mix(col, K.hexc("#1a1a18"), slit * 0.88)
        rak = np.exp(-(((t - tc - 0.004) / 0.0025) ** 2)) * (d > 0.3) * (d < 0.85)
        col = K.mix(col, K.hexc("#8a8478"), rak * 0.5)
    mouth = np.exp(-(((d - 0.66 + (t - 0.08) * 0.6) / 0.025) ** 2)) * (t > 0.025) * (t < 0.15)  # the long mouth line
    col = K.mix(col, K.hexc("#141413"), mouth * 0.85)
    snout = K.ss(0.07, 0.02, t)
    col = K.mix(col, K.hexc("#5c5a52"), snout * 0.6)
    for c in (0.6, 1.4):
        e = np.hypot((th / math.pi - c) * 1.5, (t - 0.07) * 10.0)
        col = K.mix(col, K.hexc("#0e0e0d"), K.ss(0.06, 0.035, e))
    body = v < 0.705
    fins = K.mix(back, K.hexc("#3c3b36"), n1)
    out = [np.where(body, col[i], fins[i] * (0.92 + 0.1 * n2)) for i in range(3)]
    return tuple(out)


# ================================================================== the Kraken
KM = 1.0  # stud scale factor (the legend's own size below is in studs)
MSEC = [  # mantle, top to base: (t, y = height, radius)
    (0.00, 6.4, 0.20), (0.06, 6.0, 0.75), (0.14, 5.4, 1.20), (0.26, 4.5, 1.58), (0.40, 3.5, 1.80), (0.55, 2.4, 1.88),
    (0.68, 1.4, 1.82), (0.78, 0.6, 1.62), (0.85, 0.05, 1.50), (0.92, -0.45, 1.70), (1.0, -1.0, 1.52),
]
ARMS = 10  # eight arms and two long club tentacles


def kraken():
    m = K.Mesh()
    i0 = len(m.v)
    st = [(t, y, r, r * 0.97, r * 0.97, 0.0) for (t, y, r) in MSEC]
    K.loft(m, st, 22, 0.0, 0.5, lambda t: {"Krk_Root": 1.0}, tip_front=(6.55, 0.0))
    transform(m, i0, lambda p: (p.x, -p.z, p.y))  # the loft's long axis (Y) stands up (Z)
    # fin flaps near the top of the mantle
    flap = [(0, 0), (0.5, 0.55), (1.2, 0.95), (1.9, 0.9), (2.3, 0.5), (2.4, 0.0)]
    for side in (1, -1):
        K.fin(m, flap, (side * 1.05, 0, 5.6), (0, 0, -1), (side, 0, 0.35), 0.12, {"Krk_Root": 1.0},
              (0.0, 0.46, 0.12, 0.5), (0.12, 0.46, 0.24, 0.5))
    bones = []
    for a in range(ARMS):
        long = a >= 8
        ang = (a + 0.5) * 2 * math.pi / 8 if not long else (math.pi / 2 + (0.5 if a == 8 else -0.5))
        rad = Vector((math.sin(ang), math.cos(ang), 0))
        base = Vector((0, 0, -1.05)) + rad * 1.15
        length = 10.5 if long else 6.2 + 1.4 * math.sin(a * 2.3 + 1)
        phi0 = math.radians(78 if long else 62 + 10 * math.sin(a * 1.7))
        curl = math.radians(-120 if long else -95 - 20 * math.cos(a * 1.3))
        pts, radii = [], []
        p = base.copy()
        N = 17
        for i in range(N):
            s = i / (N - 1)
            pts.append(p.copy())
            r0 = 0.42 if not long else 0.26
            r = r0 * (1 - 0.88 * s ** 0.9)
            if long and s > 0.75:  # the club at the end of a feeding tentacle
                r = 0.26 * (0.32 + 0.9 * math.sin((s - 0.75) / 0.25 * math.pi) * 0.6)
            radii.append(max(0.035, r))
            phi = phi0 + curl * s ** 1.6
            step = length / (N - 1)
            p = p + (rad * math.cos(phi) + Vector((0, 0, 1)) * math.sin(phi)) * step
        names = ["Krk_A%02d_%d" % (a + 1, j) for j in range(1, 5)]
        for j in range(4):
            h = pts[j * 4]
            tl = pts[min(N - 1, j * 4 + 4)]
            bones.append((names[j], h, tl, "Krk_Root" if j == 0 else names[j - 1]))

        def w_at(i, names=names):
            x = i / 4.0
            j = min(3, int(x))
            k = x - j
            if j >= 3:
                return {names[3]: 1.0}
            return {names[j]: 1 - k, names[j + 1]: k}

        nin = -rad * math.sin(phi0) + Vector((0, 0, 1)) * math.cos(phi0)  # the arm's outer (upper) side
        u0 = a / ARMS
        tube(m, pts, radii, 8, w_at, 0.52, 1.0, u0, u0 + 1.0 / ARMS, normal0=nin)
    return m, bones


def kraken_rig(arm_bones):
    bones = [("Krk_Root", (0, 0, -0.6), (0, 0, 0.6), None),
             ("Krk_Front", (0, 1.5, -0.6), (0, 1.9, -0.6), "Krk_Root")]
    return K.armature("Kraken_Rig", bones + arm_bones)


def kraken_skin(u, v):
    n1 = K.noise(u, v, 30, 31)
    n2 = K.noise(u, v, 110, 32)
    deep, flesh, sucker = K.hexc("#4a2421"), K.hexc("#a5635a"), K.hexc("#d9bba9")
    # mantle (v < 0.5): mottled maroon, pale speckles near the top, the amber eyes low on the sides
    t = v / 0.5
    th = u * 2 * math.pi
    d = np.minimum(th, 2 * math.pi - th) / math.pi  # 0 = back seam, 1 = front
    col = K.mix(deep, K.hexc("#6b302a"), n1)
    col = K.mix(col, K.hexc("#2d1513"), (n2 > 0.72) * 0.6)
    col = K.mix(col, K.hexc("#b08a78"), (K.noise(u, v, 200, 33) > 0.86) * K.ss(0.35, 0.05, t) * 0.7)
    col = K.mix(col, flesh, K.ss(0.75, 1.0, d) * 0.35)
    for c in (0.5, 1.5):  # eyes at the sides (theta = pi/2 and 3pi/2), on the head bulge, measured in studs
        dx = (th / math.pi - c) * math.pi * 1.7      # around the head (radius ~1.7)
        dy = (t - 0.905) * 7.4                       # along the mantle (7.4 studs from tip to base)
        e = np.hypot(dx, dy)
        col = K.mix(col, K.hexc("#2a1210"), K.ss(0.52, 0.46, e) * 0.85)          # the dark rim
        col = K.mix(col, K.hexc("#c9a040"), K.ss(0.45, 0.4, e))                  # amber iris
        col = K.mix(col, K.hexc("#e2c070"), K.ss(0.3, 0.1, np.hypot(dx + 0.12, dy - 0.12)) * 0.5)  # a soft highlight
        slot = np.hypot(dx / 0.3, dy / 0.1)
        col = K.mix(col, K.hexc("#0c0a08"), K.ss(1.0, 0.8, slot))               # a horizontal slot pupil
    mantle = col
    # arms (v >= 0.52): each arm a u strip; the suckers on its concave side (strip middle +- 0.5 = theta pi)
    la = (u * ARMS) % 1.0
    s = (v - 0.52) / 0.48
    inner = K.ss(0.32, 0.22, np.abs(la - 0.5))
    arm = K.mix(K.mix(deep, K.hexc("#5e2a25"), n1), flesh, inner * 0.8)
    # two staggered rows of small round suckers along the inner side
    row = np.where(la < 0.5, 0.0, 0.5)
    q = (s * 70 + row) % 1.0
    dot = np.hypot((q - 0.5) / 0.32, (np.abs(la - 0.5) - 0.055) / 0.04)
    suck = K.ss(1.0, 0.7, dot) * (s < 0.93)
    arm = K.mix(arm, sucker, suck * 0.7)
    out = [np.where(v < 0.505, mantle[i], arm[i]) * (0.92 + 0.1 * n2) for i in range(3)]
    flaps = (v >= 0.46) & (v < 0.505) & (u < 0.24)
    out = [np.where(flaps, K.mix(deep, flesh, 0.3)[i] * (0.9 + 0.15 * n1), out[i]) for i in range(3)]
    return tuple(out)


# ================================================================== the Sea Serpent
RL = 24.0


def rsec(t):
    """(w, ht, hb, zc) in studs: a flattened head with a brow, a slim neck, a long body tapering to the tail."""
    H = 1.75  # the head and neck sections below, scaled up (the first serpent read as a needle)
    head = [(0.000, 0.05, 0.03, 0.03, -0.01), (0.006, 0.14, 0.08, 0.08, -0.02), (0.016, 0.27, 0.16, 0.14, -0.02),
            (0.030, 0.39, 0.25, 0.19, -0.01), (0.044, 0.43, 0.29, 0.22, 0.0), (0.058, 0.35, 0.25, 0.22, 0.0),
            (0.075, 0.33, 0.30, 0.29, 0.0), (0.10, 0.40, 0.36, 0.35, 0.0)]
    head = [(t0, w * H, a * H, b * H, z * H) for (t0, w, a, b, z) in head]
    if t <= 0.10:
        return tuple(interp(head, t, i) for i in range(4))
    if t <= 0.35:
        r = 0.70 + (0.92 - 0.70) * K.ss(0.10, 0.35, t)
    elif t <= 0.62:
        r = 0.92
    else:
        r = 0.92 * (1 - 0.88 * ((t - 0.62) / 0.38) ** 1.25)
    return (r, r * 0.92, r * 0.98, 0.0)


RBONES = ["Srp_Head"] + ["Srp_%02d" % k for k in range(1, 15)]
RBT = [0.035] + [0.09 + (0.95 - 0.09) * k / 13 for k in range(14)]


def serpent():
    m = K.Mesh()
    w_at = K.blend_along(list(zip(RBT, RBONES)))
    ts = [0.006, 0.016, 0.030, 0.044, 0.058, 0.075, 0.10] + [0.10 + 0.02 * k for k in range(1, 45)] + [0.985]
    st = []
    for t in ts:
        w, ht, hb, zc = rsec(t)
        st.append((t, RL * (0.5 - t), w, ht, hb, zc))
    K.loft(m, st, 12, 0.0, 0.8, w_at, tip_front=(RL * 0.5 + 0.02, -0.01), tip_back=(RL * (0.5 - 0.995), 0.0))
    # a low crest of spines along the back, weighted to the bone under each
    spine = [(0, 0), (0.06, 0.16), (0.12, 0.30), (0.2, 0.12), (0.3, 0)]
    for k in range(22):
        t = 0.075 + k * 0.034
        if t > 0.86:
            break
        w, ht, hb, zc = rsec(t)
        sc = 1.0 if t < 0.65 else 1 - (t - 0.65) / 0.25
        out = [(u * sc * 2.2, vv * sc * 2.2) for u, vv in spine]
        K.fin(m, out, (0, RL * (0.5 - t), zc + ht - 0.03), (0, -1, 0), (0, 0, 1), 0.05, w_at(t),
              (0.0, 0.82, 0.5, 1.0), (0.5, 0.82, 1.0, 1.0))
    # two swept brow horns of bone over the eyes (short, blunt)
    horn = [(0, 0), (0.12, 0.1), (0.3, 0.16), (0.36, 0.12), (0.2, 0.03), (0.15, 0)]
    for side in (1, -1):
        K.fin(m, [(u * 1.7, v * 1.7) for u, v in horn], (side * 0.35, RL * (0.5 - 0.040), 0.4), (0, -1, 0.3), (side * 0.6, 0, 0.8), 0.09,
              {"Srp_Head": 1.0}, (0.0, 0.82, 0.5, 1.0), (0.5, 0.82, 1.0, 1.0))
    return m


def serpent_rig():
    bones = []
    for k, (bn, t) in enumerate(zip(RBONES, RBT)):
        w, ht, hb, zc = rsec(t)
        h = Vector((0, RL * (0.5 - t), zc))
        nxt = RBT[k + 1] if k + 1 < len(RBT) else 0.99
        tl = Vector((0, RL * (0.5 - nxt), zc))
        par = None if k == 0 else RBONES[k - 1]
        bones.append((bn, h, tl, par))
    # the head is the chain's root here: Rig wants one root; re-parent so Srp_01 hangs off the head
    return K.armature("Serpent_Rig", bones)


def serpent_skin(u, v):
    t = v / 0.8
    th = u * 2 * math.pi
    d = np.minimum(th, 2 * math.pi - th) / math.pi
    n1 = K.noise(u, v, 34, 41)
    n2 = K.noise(u, v, 120, 42)
    back, side_, belly = K.hexc("#1f3b38"), K.hexc("#2f5a52"), K.hexc("#9c8550")
    col = K.mix(back, side_, K.ss(0.25, 0.5, d))
    col = K.mix(col, belly, K.ss(0.68, 0.8, d))
    bands = (np.sin(t * 2 * math.pi * 22 + n1 * 2.5) > 0.55) * (d < 0.6)  # dark saddle bands
    col = K.mix(col, K.hexc("#132826"), bands * 0.6)
    spots = (K.noise(u, v, 220, 43) > 0.84) * (np.abs(d - 0.55) < 0.08)  # a row of pale spots on each flank
    col = K.mix(col, K.hexc("#a9b89c"), spots * 0.7)
    scutes = (np.sin(t * 2 * math.pi * 180) > 0.6) * (d > 0.82)  # belly scales
    col = K.mix(col, K.hexc("#6e5c36"), scutes * 0.5)
    for c in (0.55, 1.45):  # pale green-gold eyes on the head
        e = np.hypot((th / math.pi - c) * 2.2, (t - 0.040) * 34.0)
        col = K.mix(col, K.hexc("#b8c25a"), K.ss(0.5, 0.36, e))
        col = K.mix(col, K.hexc("#0b0d0a"), K.ss(0.2, 0.12, e))
    mouth = np.exp(-(((d - 0.6) / 0.03) ** 2)) * (t < 0.034)
    col = K.mix(col, K.hexc("#0f1a18"), mouth * 0.8)
    body = v < 0.805
    crest = K.mix(K.hexc("#3d4a36"), K.hexc("#8a7a4a"), K.ss(0.3, 1.0, (v - 0.82) / 0.18))
    out = [np.where(body, col[i], crest[i]) * (0.92 + 0.1 * n2) for i in range(3)]
    return tuple(out)


# ================================================================== harbor boats (decoration, no bones)
# A rowing dinghy (0.9 studs, the close-up harbors' miniature scale: a house is ~1.5) with its oars out, and a small
# sailing skiff (1.25 studs) with a mast and a patched cream lug sail. Moved by code (Ambient/HarborLife); no rig.
def hull(m, L, beam, depth, v0, v1):
    secs = []
    for k in range(13):
        t = 0.04 + 0.92 * k / 12
        w = beam * (math.sin(math.pi * min(1.0, t * 1.08)) ** 0.6) * (0.55 + 0.45 * (1 - abs(t - 0.55)))
        sheer = 0.02 * L * (abs(t - 0.5) * 2) ** 2  # the gunwale rises toward bow and stern
        secs.append((t, L * (0.5 - t), max(0.006, w / 2), 0.012 * L + sheer, depth, 0.0))
    K.loft(m, secs, 10, v0, v1, lambda t: {}, tip_front=(L * 0.5 + 0.01, 0.03 * L), tip_back=(-L * 0.5 - 0.005, 0.02 * L))


def dinghy():
    m = K.Mesh()
    L = 0.9
    hull(m, L, 0.34, 0.09, 0.0, 0.6)
    oar = [(0, 0), (0.05, 0.004), (0.36, 0.006), (0.42, 0.018), (0.48, 0.02), (0.5, 0.0), (0.42, -0.012), (0.05, -0.004)]
    for side in (1, -1):
        K.fin(m, oar, (side * 0.15, 0.02, 0.04), (side, 0.25, -0.22), (0, 1, 0), 0.012, {}, (0.0, 0.6, 0.5, 0.7),
              (0.0, 0.6, 0.5, 0.7))
    # the rower: a hunched oilskin figure (body and a hat), small and simple
    tube(m, [Vector((0, 0.02, 0.0)), Vector((0, 0.03, 0.10)), Vector((0, 0.04, 0.15))], [0.05, 0.045, 0.03], 8,
         lambda i: {}, 0.7, 0.78, 0.0, 0.5)
    tube(m, [Vector((0, 0.045, 0.16)), Vector((0, 0.045, 0.2))], [0.045, 0.02], 8, lambda i: {}, 0.7, 0.78, 0.5, 1.0)
    return m


def skiff():
    m = K.Mesh()
    L = 1.25
    hull(m, L, 0.38, 0.11, 0.0, 0.6)
    tube(m, [Vector((0, 0.18, -0.02)), Vector((0, 0.18, 0.62))], [0.022, 0.014], 6, lambda i: {}, 0.6, 0.7, 0.5, 1.0)
    sail = [(u * 0.72, v * 0.72) for u, v in [(0, 0), (0.0, 0.72), (0.12, 0.86), (0.55, 0.62), (0.62, 0.05)]]
    K.fin(m, sail, (0, 0.165, 0.05), (0, -1, 0), (0, 0.08, 1), 0.004, {}, (0.0, 0.82, 1.0, 1.0), (0.0, 0.82, 1.0, 1.0))
    return m


def boat_skin(u, v):
    n1 = K.noise(u, v, 40, 51)
    th = u * 2 * math.pi
    d = np.minimum(th, 2 * math.pi - th) / math.pi
    wood, dark, stripe = K.hexc("#6b4a30"), K.hexc("#3a2a1e"), K.hexc("#7d3b2c")
    hullc = K.mix(K.mix(dark, wood, K.ss(0.15, 0.3, d)), K.hexc("#2c2724"), K.ss(0.8, 0.9, d))  # deck dark, tar below
    planks = (np.sin(d * 60) > 0.85) * 0.25
    hullc = K.mix(hullc, dark, planks)
    band = np.exp(-(((d - 0.3) / 0.025) ** 2))
    hullc = K.mix(hullc, stripe, band * 0.8)  # a painted red strake
    oar = K.hexc("#a8865c")
    cloth = K.mix(K.hexc("#d8ccb0"), K.hexc("#b8a98a"), (K.noise(u, v, 12, 52) > 0.62) * 0.6)  # a patched sail
    oilskin, hat = K.hexc("#c9a23a"), K.hexc("#2a3038")
    out = []
    for i in range(3):
        c = np.where(v < 0.6, hullc[i], np.where(u < 0.5, oar[i], K.hexc("#5a4632")[i]))  # oars / the mast
        c = np.where((v >= 0.7) & (v < 0.8), np.where(u < 0.5, oilskin[i], hat[i]), c)    # the rower
        c = np.where(v >= 0.82, cloth[i], c)                                               # the sail
        out.append(c * (0.9 + 0.15 * n1))
    return tuple(out)


# ================================================================== build
himg = K.paint("Humpback_albedo", 512, humpback_skin, os.path.join(TEX, "humpback_albedo.png"))
simg = K.paint("Shark_albedo", 512, shark_skin, os.path.join(TEX, "shark_albedo.png"))
kimg = K.paint("Kraken_albedo", 1024, kraken_skin, os.path.join(TEX, "kraken_albedo.png"))
rimg = K.paint("Serpent_albedo", 1024, serpent_skin, os.path.join(TEX, "serpent_albedo.png"))
hmat, smat = K.material("Humpback", himg), K.material("Shark", simg)
bimg = K.paint("Boat_albedo", 256, boat_skin, os.path.join(TEX, "boat_albedo.png"))
bmat = K.material("Boat", bimg)
kmat, rmat = K.material("Kraken", kimg), K.material("Serpent", rimg)

hr = humpback_rig()
hm = humpback()
hob = hm.to_object("Humpback", hmat, hr)
sr = shark_rig()
sm = shark()
sob = sm.to_object("BaskingShark", smat, sr)
km, kb = kraken()
kr = kraken_rig(kb)
kob = km.to_object("Kraken", kmat, kr)
rr = serpent_rig()
rm = serpent()
rob = rm.to_object("Serpent", rmat, rr)
dm, km2 = dinghy(), skiff()
dob = dm.to_object("Dinghy", bmat)
kob2 = km2.to_object("Skiff", bmat)
dob.location.x, kob2.location.x = 14, 16
facts.update({"Dinghy": dm.tris(), "Skiff": km2.tris()})
facts.update({"Humpback": hm.tris(), "BaskingShark": sm.tris(), "Kraken": km.tris(), "Serpent": rm.tris()})
hr.location.x, sr.location.x, kr.location.x, rr.location.x = 0, 8, 0, 20

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "life2.blend"))
K.export_glb(os.path.join(OUT, "life_v2.glb"), [hr, hob, sr, sob, dob, kob2])
K.export_glb(os.path.join(OUT, "myths_v1.glb"), [kr, kob, rr, rob])
facts["life_v2_kb"] = round(os.path.getsize(os.path.join(OUT, "life_v2.glb")) / 1024)
facts["myths_v1_kb"] = round(os.path.getsize(os.path.join(OUT, "myths_v1.glb")) / 1024)
facts["bones"] = {o.name: len(o.data.bones) for o in (hr, sr, kr, rr)}
json.dump(facts, open(os.path.join(HERE, "life2-facts.json"), "w"), indent=1)
print("LIFE2", json.dumps(facts))

if RENDER:
    import render_life  # noqa: E402
    # Q28: the Q27 Kraken and Serpent are retired; build_life3 renders their v2 under the same names
    render_life.run([hr, hob, sr, sob, dob, kob2], os.path.join(HERE, "renders"))
