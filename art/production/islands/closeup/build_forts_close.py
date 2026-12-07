"""Close-up forts (Q28 section 4): the detailed fort the close camera shows on a close-up island where a fort stands.

One architecture (settle_v6.built_fort, the fort the board shows at LOD1/LOD2) with the Q20 masonry look and the
detail the close camera needs: coursed stone (the board's Masonry material, baked, with damp and grime low down and
lichen on the tops), a plinth course and a cordon, a parapet with merlons on the curtains and embrasures with guns on
the bastion faces, corbelled sentry turrets with slate cones on the bastion tips, a gatehouse with a recessed arch,
jambs, a lintel and a keystone, a keep with string courses, a cornice, framed windows and a finial, barracks with
chimneys and a door, a buttressed powder magazine, a stair to the wall walk and a well in the yard.

Shared, not 21 models: the part above the yard pad depends only on the kind's fort size, so there is ONE detailed
fort per kind (HomeFort, GreatFort, CoveFort, ReefFort: Body + FortFlag, the flag tinted in the owner's colour by the
game) placed on each island at its fort point, turned to its gate. Below the pad every island gets its own small
foundation skirt from the same code (<ID>C_FortSkirt): the battered wall down to its own ground, the gatehouse
footing, the ramp or the water gate and landing, the reef's rock against the foot. So every fort stands on its
island's ground and nothing floats.

  blender -b --factory-startup --python closeup/build_forts_close.py -- [islands=H1,G1] [res=1024] [samples=16]
      [render=1]
  -> roblox_export/closeup/closeup_forts.glb (4 bodies, 4 flags, one skirt per island), roblox_export/closeup/forts.json
     (per kind: local centres; per island: the fort point in Roblox, the yaw, the skirt's centre), tex/,
     closeup/renders/fort-<kind>.jpg with render=1
"""
import json
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ISL = os.path.dirname(HERE)
PROD = os.path.dirname(ISL)
for p in (ISL, os.path.join(PROD, "vegetation"), os.path.join(PROD, "tools"), os.path.join(PROD, "harbor")):
    sys.path.insert(0, p)
import build_kit_v6 as KIT
import landform_v4 as LF
import settle_v6 as S
import settle_v5 as S5
import settle_v4 as S4
import board_materials_v4 as BM4
import board_materials as BM
import matlib as ML
from settle_v5 import bastion_trace, scale_from, frame, roof, windows, tube, v2

for extra in ("Rock",):
    if extra not in S4.SLOTS:
        S4.SLOTS.append(extra)

ARGS = dict(a.split("=", 1) for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) if "=" in a)
MANI = json.load(open(os.path.join(ISL, "board", "board-v5-manifest.json")))["islands"]
ORDER = ["H1", "H2", "H3", "H4", "H5", "H6", "G1", "G2", "G3", "C1", "C2", "C3", "C4", "C5", "C6", "R1", "R2", "R3", "R4", "R5", "R6"]
IDS = [x for x in ARGS.get("islands", ",".join(ORDER)).split(",") if x]
RES = int(ARGS.get("res", 1024))
SAMPLES = int(ARGS.get("samples", 16))
RENDER = ARGS.get("render", "0") == "1"
OUT = os.path.join(PROD, "roblox_export", "closeup")
TEX = os.path.join(OUT, "tex")
REND = os.path.join(HERE, "renders")
os.makedirs(TEX, exist_ok=True)
os.makedirs(REND, exist_ok=True)
MAKERS = {"home": KIT.home, "great": KIT.great, "cove": KIT.cove, "reef": KIT.reef}
V = LF.V
UP = Vector((0, 0, 1))
N_B = 5


# ---------------------------------------------------------------- the board's variation (as build_closeup)
def reseed(L, seed):
    L.seed = seed
    r = random.Random(seed)
    L.o = Vector((r.uniform(-300, 300), r.uniform(-300, 300), r.uniform(-300, 300)))


def mx(p):
    return V(-p.x, p.y)


def mirror(L, plan):
    L.lobes = [(mx(c), a, b, -r) for c, a, b, r in L.lobes]
    L.cuts = [(mx(c), a, b, -r) for c, a, b, r in L.cuts]
    L.hills = [(mx(c), r, h) for c, r, h in L.hills]
    L.valleys = [([mx(p) for p in pts], a, b) for pts, a, b in L.valleys]
    L.beaches = [(mx(c), r) for c, r in L.beaches]
    L.stacks = [(mx(c), r, h) for c, r, h in L.stacks]
    L.moles = [([mx(p) for p in pts][::-1], hw, z) for pts, hw, z in L.moles]
    L.quays = [([mx(p) for p in pts][::-1], hw, z) for pts, hw, z in L.quays]
    L.dip = V(-L.dip.x, L.dip.y)
    P = plan
    for key in ("weather", "anchor"):
        if P.get(key) is not None:
            P[key] = mx(P[key])
    for key in ("town_box", "tree_box"):
        if key in P:
            x0, x1, y0, y1 = P[key]
            P[key] = (-x1, -x0, y0, y1)
    P["landmarks"] = [(k, mx(c), r, (mx(f) if f is not None else None)) for k, c, r, f in P.get("landmarks", [])]
    P["paths"] = [[mx(p) for p in pts] for pts in P.get("paths", [])]
    P["piers"] = [(mx(st), mx(d), ln) for st, d, ln in P.get("piers", [])]
    for key in ("boats", "beach_boats", "racks", "lighters", "timber"):
        P[key] = [(mx(c), math.pi - y) for c, y in P.get(key, [])]
    for key in ("cranes", "cargo"):
        P[key] = [(mx(c), -y) for c, y in P.get(key, [])]
    if P.get("wreck"):
        c, y = P["wreck"]
        P["wreck"] = (mx(c), math.pi - y)
    if P.get("slip"):
        c, y, ln = P["slip"]
        P["slip"] = (mx(c), -y, ln)
    if P.get("fort"):
        P["fort"] = (mx(P["fort"][0]),) + tuple(P["fort"][1:])
    if P.get("blocks"):
        P["blocks"] = [(k, mx(c), -y, wd, d) for k, c, y, wd, d in P["blocks"]]
    if P.get("trees_at"):
        P["trees_at"] = [(mx(c), h) for c, h in P["trees_at"]]
    if P.get("quay_line"):
        pts, hw = P["quay_line"]
        P["quay_line"] = ([mx(p) for p in pts][::-1], hw)


def _g(L, p):
    return L.height(p.x, p.y)


def out_at(depth):
    """The battered wall's outward offset at `depth` studs below the pad (built_fort: 0.5 at the pad's -0.5, then
    0.12 a stud further down)."""
    return 0.5 + 0.12 * max(0.0, depth - 0.5)


# ---------------------------------------------------------------- the shared part: everything from the pad up
def merlons(G, a_o, b_o, a_i, b_i, z1, guns=False):
    """A parapet along one wall segment: a low breastwork and merlons on it (curtains), or the board's embrasures
    with a gun in the middle gap (bastion faces)."""
    ln = (b_o - a_o).length
    if ln < 0.2:
        return
    G.prism([Vector((p.x, p.y, z1 - 0.01)) for p in (a_o, b_o, b_i, a_i)],
            [Vector((p.x, p.y, z1 + 0.32)) for p in (a_o, b_o, b_i, a_i)], "Masonry", "Stone")
    if guns:
        k = max(2, int(ln / 1.25))
        segs = [(m / k + 0.09, (m + 1) / k - 0.09) for m in range(k)]
        gap = (k // 2) / k
        g0, gi = a_o.lerp(b_o, gap), a_i.lerp(b_i, gap)
        o = (g0 - gi).normalized()
        p0 = Vector((gi.x, gi.y, z1 + 0.42))
        G.box(v2(gi - o * 0.35), math.atan2(o.y, o.x), 0.3, 0.2, z1, z1 + 0.3, "Timber")
        tube(G, p0 - Vector((o.x, o.y, 0)) * 0.6, Vector((g0.x, g0.y, z1 + 0.44)) + Vector((o.x, o.y, 0)) * 0.3, 0.1, 8, "Iron")
        for t0, t1 in segs:                                         # tall merlons between the embrasures
            q = [a_o.lerp(b_o, t0), a_o.lerp(b_o, t1), a_i.lerp(b_i, t1), a_i.lerp(b_i, t0)]
            G.prism([Vector((p.x, p.y, z1 + 0.31)) for p in q], [Vector((p.x, p.y, z1 + 0.64)) for p in q], "Masonry", "Stone")
        return
    k = max(1, int(round(ln / 0.62)))                               # merlons about 0.4 wide, gaps 0.22 (crenels)
    for m in range(k):
        t0, t1 = (m + 0.18) / k, (m + 0.82) / k
        q = [a_o.lerp(b_o, t0), a_o.lerp(b_o, t1), a_i.lerp(b_i, t1), a_i.lerp(b_i, t0)]
        G.prism([Vector((p.x, p.y, z1 + 0.31)) for p in q], [Vector((p.x, p.y, z1 + 0.58)) for p in q], "Masonry", "Stone")


def ray_out(poly, d):
    """How far from the centre the ray along d leaves the polygon (the inner curtain on the gate's axis)."""
    best = 99.0
    for i in range(len(poly)):
        a, b = poly[i], poly[(i + 1) % len(poly)]
        e = b - a
        den = d.x * e.y - d.y * e.x
        if abs(den) < 1e-9:
            continue
        t = (a.x * e.y - a.y * e.x) / den
        u = (a.x * d.y - a.y * d.x) / den
        if t > 0 and 0 <= u <= 1:
            best = min(best, t)
    return best


def framed_window(G, P, u, v, z, w, h, out):
    """A window with depth: a dark opening set back a little, a stone sill and lintel and two jambs standing proud."""
    e = 0.02 * out
    G.face([P(u - w, v + e, z), P(u + w, v + e, z), P(u + w, v + e, z + h), P(u - w, v + e, z + h)], "Window",
           P(u, v - out * 0.5, z + h / 2))
    for (uu, hw_, z0, z1, mat) in ((u, w + 0.07, z - 0.07, z, "Stone"), (u, w + 0.06, z + h, z + h + 0.08, "Stone"),
                                   (u - w - 0.03, 0.03, z, z + h, "Masonry"), (u + w + 0.03, 0.03, z, z + h, "Masonry")):
        c = P(uu, v + out * 0.04, 0)
        ax = P(1, 0, 0) - P(0, 0, 0)
        G.box(Vector((c.x, c.y)), math.atan2(ax.y, ax.x), hw_, 0.045, z0, z1, mat)


def fort_top(G, FG, Rf, wall_h):
    """The detailed fort from the pad (z = 0) up, centre at the origin, gate toward +X (Blender)."""
    c = V(0, 0)
    gd = V(1, 0)
    s = Rf / 6.0
    yaw = math.atan2(gd.y, gd.x) + math.pi / N_B
    tr = bastion_trace(c, Rf, N_B, yaw)
    z, z1, zc = 0.0, wall_h, 1.2
    # the battered wall from the pad's -0.5 (where each island's skirt meets it) to the wall walk
    bot = [Vector(((p + (p - c).normalized() * out_at(0.5)).x, (p + (p - c).normalized() * out_at(0.5)).y, -0.5)) for p in tr]
    top = [Vector((p.x, p.y, z1)) for p in tr]
    G.prism(bot, top, "Masonry")
    pl, pl2 = scale_from(c, tr, 0.56), scale_from(c, tr, 0.5)       # plinth course
    G.prism([Vector((p.x, p.y, -0.62)) for p in pl], [Vector((p.x, p.y, -0.42)) for p in pl2], "Stone", "Stone")
    inner = scale_from(c, tr, -1.05)
    for i in range(len(tr)):                                        # the wall walk
        j = (i + 1) % len(tr)
        G.face([Vector((tr[i].x, tr[i].y, z1)), Vector((tr[j].x, tr[j].y, z1)), Vector((inner[j].x, inner[j].y, z1)),
                Vector((inner[i].x, inner[i].y, z1))], "Stone", Vector((0, 0, z1 - 5)))
    G.prism([Vector((p.x, p.y, zc)) for p in inner], [Vector((p.x, p.y, z1)) for p in inner], "Masonry", inward=True)
    G.face([Vector((p.x, p.y, zc)) for p in inner], "Path", Vector((0, 0, zc - 5)))
    cord = scale_from(c, tr, 0.13)                                  # cordon (the rounded band under the parapet)
    G.prism([Vector((p.x, p.y, z1 - 0.36)) for p in cord], [Vector((p.x, p.y, z1 - 0.2)) for p in cord], "Stone", "Stone")
    par_i = scale_from(c, tr, -0.36)
    for i in range(len(tr)):
        j = (i + 1) % len(tr)
        merlons(G, tr[i], tr[j], par_i[i], par_i[j], z1, guns=(i % 5) in (1, 2))
    # corbelled sentry turrets on the bastion tips, hanging out over the salient
    for i in range(N_B):
        tip = tr[i * 5 + 2]
        d = (tip - c).normalized()
        sb = tip - d * 0.08
        r = 0.36
        G.cyl(sb, 0.08, r * 0.7, z1 - 1.0, z1 - 0.55, 10, "Stone")   # the corbel: an upturned cone in two steps
        G.cyl(sb, r * 0.7, r + 0.03, z1 - 0.55, z1 - 0.12, 10, "Stone")
        G.cyl(sb, r, r, z1 - 0.12, z1 + 0.95, 12, "Masonry")
        G.cyl(sb, r + 0.045, r + 0.045, z1 + 0.82, z1 + 0.95, 12, "Stone")
        G.cone(sb, r + 0.1, z1 + 0.95, z1 + 1.75, 12, "RoofDark")
        G.cyl(sb, 0.025, 0.012, z1 + 1.7, z1 + 1.98, 4, "Iron")
        for a in (-0.9, 0.0, 0.9):                                  # three arrow slits looking out
            dd = Vector((d.x * math.cos(a) - d.y * math.sin(a), d.x * math.sin(a) + d.y * math.cos(a), 0))
            q = Vector((sb.x, sb.y, 0)) + dd * (r + 0.012)
            sd = Vector((-dd.y, dd.x, 0)) * 0.035
            G.face([q - sd + UP * (z1 + 0.25), q + sd + UP * (z1 + 0.25), q + sd + UP * (z1 + 0.62), q - sd + UP * (z1 + 0.62)],
                   "Window", Vector((sb.x, sb.y, z1 + 0.4)))
    # the gatehouse: from the pad's -0.5 (its footing is in the skirt), a recessed arch with jambs, lintel and keystone
    gp = c + gd * (Rf * 0.62 * math.cos((2 * math.pi / N_B - 0.6) / 2) + 0.15)
    gy = math.atan2(gd.y, gd.x) + math.pi / 2
    G.box(gp, gy, 1.1, 0.8, -0.5, z1 + 0.95, "Masonry", "Stone")
    G.box(gp, gy, 1.16, 0.86, z1 + 0.12, z1 + 0.26, "Stone")         # string course at the wall walk
    G.box(gp, gy, 1.17, 0.87, z1 + 0.86, z1 + 1.0, "Stone")          # cornice under the roof
    roof(G, gp, gy, 1.17, 0.87, z1 + 1.0, 0.75, "hip", "RoofDark", "Masonry")
    P = frame(gp, gy)
    G.face([P(-0.4, -0.86, z), P(0.4, -0.86, z), P(0.4, -0.86, z + 1.1), P(0.0, -0.86, z + 1.38), P(-0.4, -0.86, z + 1.1)],
           "Window", P(0, -0.5, z + 0.6))                            # the dark passage, arched
    for u in (-0.52, 0.52):                                          # jambs
        cc = P(u, -0.86, 0)
        G.box(Vector((cc.x, cc.y)), gy, 0.12, 0.07, z, z + 1.12, "Stone")
    cc = P(0, -0.86, 0)
    G.box(Vector((cc.x, cc.y)), gy, 0.64, 0.075, z + 1.36, z + 1.56, "Stone")   # lintel band over the arch
    G.box(Vector((cc.x, cc.y)), gy, 0.09, 0.09, z + 1.3, z + 1.62, "Stone")     # keystone
    for u in (-0.75, 0.75):                                          # two slits over the gate
        G.face([P(u - 0.035, -0.83, z1 + 0.35), P(u + 0.035, -0.83, z1 + 0.35), P(u + 0.035, -0.83, z1 + 0.75),
                P(u - 0.035, -0.83, z1 + 0.75)], "Window", P(u, 0, z1 + 0.5))
    G.face([P(-0.38, 0.86, zc), P(0.38, 0.86, zc), P(0.38, 0.86, zc + 1.0), P(0.0, 0.86, zc + 1.25), P(-0.38, 0.86, zc + 1.0)],
           "Window", P(0, 0.5, zc + 0.6))                            # the passage's yard end
    # a stair from the yard up to the wall walk, against the inner curtain beside the gate (barracks side)
    side = V(-gd.y, gd.x)
    d_in = ray_out(inner, gd)
    foot = c + gd * (d_in - 0.28)
    room = ray_out([q - foot for q in inner], -side) - 0.25        # yard length along the curtain on this side
    step = min(0.24, (room - 0.75) / 6)
    first = min(1.3, room - 6 * step)
    print("STAIR room %.2f step %.2f first %.2f" % (room, step, first))
    # too little room beside the gate on the small forts: no stair there (the gatehouse leads up to the wall walk)
    for k in range(6 if step >= 0.12 else 0):
        zz = zc + (z1 - zc) * (k + 1) / 6
        p = foot - side * (first + step * k)
        G.box(p, math.atan2(side.y, side.x), step / 2, 0.26, zc - 0.05, zz, "Stone")
    # barracks: windows, a door on the yard side, two chimneys
    by = math.atan2(gd.y, gd.x)
    bp = c - side * 1.6 * s
    bh = 1.65 * max(s, 0.8)
    G.box(bp, by, 1.05 * s, 0.65 * s, zc - 0.2, zc + bh, "WallStone")
    windows(G, frame(bp, by), 1.05 * s, 0.65 * s, zc, 1, door=True, cen=Vector((bp.x, bp.y, zc + 0.8)))
    roof(G, bp, by, 1.05 * s, 0.65 * s, zc + bh, 0.7 * s, "hip", "Roof", "WallStone")
    Pb = frame(bp, by)
    for u in (-0.62 * s, 0.62 * s):
        cc = Pb(u, 0.15 * s, 0)
        G.box(Vector((cc.x, cc.y)), by, 0.12, 0.12, zc + bh - 0.2, zc + bh + 0.7 * s * 0.8 + 0.25, "Masonry", "Stone")
        G.box(Vector((cc.x, cc.y)), by, 0.15, 0.15, zc + bh + 0.7 * s * 0.8 + 0.25, zc + bh + 0.7 * s * 0.8 + 0.32, "Stone")
    # powder magazine with buttresses
    mp = c - gd * 1.45 * s
    G.box(mp, gy, 0.7 * s, 0.5 * s, zc - 0.2, zc + 1.0, "Masonry")
    roof(G, mp, gy, 0.7 * s, 0.5 * s, zc + 1.0, 0.55 * s, "gable", "Stone", "Masonry", over=0.1)
    Pm = frame(mp, gy)
    for u in (-0.4 * s, 0.4 * s):
        for vs in (-1, 1):
            cc = Pm(u, vs * (0.5 * s + 0.1), 0)
            G.prism([Vector((q.x, q.y, zc - 0.2)) for q in S4.rect(Vector((cc.x, cc.y)), gy, 0.09, 0.12)],
                    [Vector((q.x, q.y, zc + 0.75)) for q in S4.rect(Vector((cc.x, cc.y)) - Vector((Pm(0, vs, 0) - Pm(0, 0, 0)).xy) * 0.06, gy, 0.08, 0.05)],
                    "Masonry", "Stone")
    # the keep: string course per floor, cornice, framed windows, pyramid roof with a finial
    kc = c + side * 1.5 * s
    kw = 1.3 * max(s, 0.78)
    kh = 5.0 * max(s, 0.8)
    G.box(kc, gy, kw, kw, zc - 0.2, zc + kh, "Masonry")
    G.box(kc, gy, kw + 0.06, kw + 0.06, zc - 0.25, zc + 0.15, "Stone")   # base course
    rows = 1 + int((kh - 1.2 - 0.42 - 0.85) / 1.45)
    for rr in range(rows):
        zr = zc + 1.2 + rr * 1.45
        G.box(kc, gy, kw + 0.05, kw + 0.05, zr - 0.25, zr - 0.15, "Stone")
        for q in range(4):                                          # one window per side and row (two when wide)
            PF = frame(kc, gy + q * math.pi / 2)
            for u in ((-kw * 0.42, kw * 0.42) if kw > 1.0 else (0.0,)):
                framed_window(G, PF, u, -kw - 0.005, zr, 0.15, 0.48, -1)
    G.box(kc, gy, kw + 0.1, kw + 0.1, zc + kh - 0.12, zc + kh + 0.06, "Stone")   # cornice
    rh = 1.7 * max(s, 0.8)
    roof(G, kc, gy, kw + 0.1, kw + 0.1, zc + kh + 0.06, rh, "pyramid", "RoofDark", "Masonry", over=0.18)
    tp = zc + kh + 0.06 + rh
    G.cyl(kc, 0.07, 0.07, tp - 0.08, tp + 0.08, 6, "Stone")
    # the owner's flag (FG: its own part, tinted by the game), pole in the body
    G.box(kc, 0.0, 0.06, 0.06, tp - 0.3, tp + 2.4, "Iron")
    Pf = frame(kc, gy)
    FG.face([Pf(0.06, 0, tp + 1.45), Pf(1.55, 0, tp + 1.62), Pf(1.5, 0, tp + 2.08), Pf(0.06, 0, tp + 2.38)], "FortFlag")
    FG.face([Pf(0.06, 0.015, tp + 2.38), Pf(1.5, 0.015, tp + 2.08), Pf(1.55, 0.015, tp + 1.62), Pf(0.06, 0.015, tp + 1.45)], "FortFlag")
    # a well in the yard
    wp = c + gd * (Rf * 0.22) - side * (Rf * 0.1)
    G.cyl(wp, 0.22, 0.22, zc - 0.05, zc + 0.32, 10, "Stone", "Window")
    for u in (-0.2, 0.2):
        G.box(wp + side * u, by, 0.025, 0.025, zc + 0.3, zc + 0.75, "Timber")
    G.box(wp, by + math.pi / 2, 0.24, 0.025, zc + 0.72, zc + 0.77, "Timber")
    return [round(kc.x, 4), round(tp + 1.0, 4), round(-kc.y, 4)]   # the flag pole in Roblox (fort frame)


# ---------------------------------------------------------------- each island's skirt: everything below the pad
def fort_skirt(G, L, c, Rf, gd, z, wall_h, rocks):
    gd = gd.normalized()
    yaw = math.atan2(gd.y, gd.x) + math.pi / N_B
    tr = bastion_trace(c, Rf, N_B, yaw)
    z1 = z + wall_h
    bot, top = [], []
    deep = 0.0
    for p in tr:
        d = (p - c).normalized()
        g = _g(L, p + d * 0.5)
        z0 = min(z - 0.5, g - 0.6)
        deep = max(deep, (z - 0.5) - z0)
        q0 = p + d * out_at(z - z0)
        q1 = p + d * out_at(0.5)
        bot.append(Vector((q0.x, q0.y, z0 - 0.02)))
        top.append(Vector((q1.x, q1.y, z - 0.5)))
    G.prism(bot, top, "Masonry")
    wedges = 0
    if rocks:
        wedges = S.rock_skirt(G, L, c, tr, z, z1, lambda z0: out_at(z - z0), gd)
    gp = c + gd * (Rf * 0.62 * math.cos((2 * math.pi / N_B - 0.6) / 2) + 0.15)
    gy = math.atan2(gd.y, gd.x) + math.pi / 2
    gz0 = min(z - 0.5, _g(L, gp + gd * 0.9) - 0.6)
    if gz0 < z - 0.5:
        G.box(gp, gy, 1.1, 0.8, gz0, z - 0.5, "Masonry", "Masonry")
    a = gp + gd * 0.8
    t, landing = 0.0, False
    while t < 4.5:
        t += 0.25
        if _g(L, a + gd * t) >= z - 0.5 * t:
            break
        if z - 0.5 * t <= 0.75 and _g(L, a + gd * t) < 0.3:
            landing = True
            break
    ramp = round(t, 2) if _g(L, a + gd * 0.3) < z - 0.2 else 0.0
    if landing:
        lc = a + gd * (t + 0.7)
        G.box(lc, gy, 0.9, 0.7, min(_g(L, lc), -0.2) - 0.4, 0.7, "Masonry", "Stone")
    if ramp:
        e = a + gd * t
        ze = max(_g(L, e), z - 0.5 * t)
        sd = V(-gd.y, gd.x) * 0.55
        pts = [a - sd, a + sd, e + sd, e - sd]
        floor_z = min(_g(L, p) for p in pts) - 0.4
        G.prism([Vector((p.x, p.y, floor_z)) for p in pts], [Vector((p.x, p.y, h)) for p, h in zip(pts, [z, z, ze, ze])],
                "Masonry", "Path")
    else:                                                           # the gate opens onto the ground: a short apron
        e = a + gd * 0.5
        sd = V(-gd.y, gd.x) * 0.55
        pts = [a - sd, a + sd, e + sd, e - sd]
        G.prism([Vector((p.x, p.y, z - 0.6)) for p in pts], [Vector((p.x, p.y, z + 0.01)) for p in pts], "Masonry", "Path")
    return dict(deep=round(deep, 2), ramp=ramp, landing=landing, rock_wedges=wedges)


# ---------------------------------------------------------------- materials
def fort_masonry(name, damp_top=0.35):
    """The board's coursed masonry (Q20) with the close camera's weathering: damp and moss low down, grime under the
    cordon, lichen on surfaces open to the sky."""
    g = ML.N(name)
    p = g.coords("Object")
    COURSE, BLOCK = 0.27, 0.62                                    # studs: one course, a typical block's length
    sep = g.node("ShaderNodeSeparateXYZ")
    g.put(sep.inputs[0], p)
    zc_ = g.m("DIVIDE", sep.outputs[2], COURSE)
    row = g.m("FLOOR", zc_)
    fr = g.m("FRACT", zc_)
    cb = g.node("ShaderNodeCombineXYZ")
    g.put(cb.inputs[0], g.m("DIVIDE", sep.outputs[0], BLOCK))
    g.put(cb.inputs[1], g.m("DIVIDE", sep.outputs[1], BLOCK))
    g.put(cb.inputs[2], g.mul(row, 3.7))                          # each course its own slice: joints never line up
    bq = cb.outputs[0]
    cells = g.voronoi(bq, 1.0, rand=0.85, out="Color")
    col = g.cmix(ML.srgb("#8f887b"), ML.srgb("#b0a898"), cells)
    col = g.cmul(col, g.add(0.84, g.mul(g.noise(p, 0.6, 3.0, 0.5), 0.26)))
    en = g.node("ShaderNodeTexVoronoi", feature="DISTANCE_TO_EDGE")
    g.put(en.inputs["Vector"], bq)
    en.inputs["Scale"].default_value = 1.0
    en.inputs["Randomness"].default_value = 0.85
    joint = g.ss(0.06, 0.02, en.outputs["Distance"])
    course = g.m("MAXIMUM", g.ss(0.9, 0.96, fr), g.ss(0.08, 0.03, fr))
    joint = g.m("MAXIMUM", joint, course)
    # a squared block is a little lighter at its middle and darker at its arrises
    col = g.cmul(col, g.add(0.92, g.mul(g.ss(0.02, 0.2, en.outputs["Distance"]), 0.1)))
    col = g.cmix(col, ML.srgb("#59544c"), g.mul(joint, 0.72))
    zz = g.zpos("Object")
    damp = g.mul(g.ss(damp_top, -0.5, zz), g.add(0.6, g.mul(g.noise(p, 1.5, 3.0, 0.5), 0.6)))
    col = g.cmul(col, g.sub(1.0, g.mul(damp, 0.32)))
    col = g.cmix(col, ML.srgb("#4f5b3d"), g.mul(g.ss(damp_top - 0.3, -0.6, zz), 0.32))
    st = g.ss(0.5, 0.72, g.noise(g.coords("Object", (9.0, 9.0, 0.5)), 1.0, 3.0, 0.55))   # runoff streaks
    col = g.cmul(col, g.sub(1.0, g.mul(st, 0.18)))
    up = g.ss(0.55, 0.95, g.up())
    lich = g.mul(g.ss(0.64, 0.74, g.noise(p, 3.0, 5.0, 0.6)), g.add(0.25, up))
    col = g.cmix(col, ML.srgb("#a39b68"), g.mul(lich, 0.3))
    col = g.cmul(col, g.add(0.56, g.mul(g.ao(0.6, 8), 0.44)))
    g.set(color=col, rough=0.86)
    return g.mat


def fort_slate(name, colour="#41464e"):
    """Slate courses for the close camera: rows along the eaves, each slate a different grey, a little moss."""
    g = ML.N(name)
    p = g.coords("Object")
    rows = g.coords("Object", (9.0, 9.0, 11.0))
    cells = g.voronoi(rows, 1.0, out="Color")
    col = g.cmix(ML.srgb(colour), ML.srgb("#2f3339"), g.mul(cells, 0.8))
    lap = g.ss(0.86, 0.98, g.wave(p, 11.0, 0.0, 0.0, "Z", "SAW"))
    col = g.cmul(col, g.sub(1.0, g.mul(lap, 0.45)))
    moss = g.ss(0.66, 0.78, g.noise(p, 2.0, 5.0, 0.6))
    col = g.cmix(col, ML.srgb("#6c7247"), g.mul(moss, 0.35))
    col = g.cmul(col, g.add(0.6, g.mul(g.ao(0.4, 6), 0.4)))
    g.set(color=col, rough=0.6)
    return g.mat


def materials_for(ob, masonry, slate):
    t = BM4.table()
    made = {}
    for i, m in enumerate(ob.data.materials):
        nm = m.name.split(".")[0] if m else ""
        if nm == "Masonry":
            new = masonry
        elif nm in ("RoofDark", "Roof"):
            new = slate if nm == "RoofDark" else SLATE_WARM
        elif nm in made:
            new = made[nm]
        elif nm in t:
            new = made[nm] = t[nm](nm + "_fort")
        else:
            continue
        ob.data.materials[i] = new


def select(obs):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in obs:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = obs[0]


def unwrap(ob, margin=0.003):
    uv = ob.data.uv_layers.new(name="Bake")
    ob.data.uv_layers.active = uv
    select([ob])
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=margin, area_weight=0.0, correct_aspect=True,
                             scale_to_bounds=False)
    bpy.ops.uv.select_all(action="SELECT")
    bpy.ops.uv.pack_islands(rotate=True, scale=True, margin=margin)
    bpy.ops.object.mode_set(mode="OBJECT")


def bake(ob, name, res):
    sc = bpy.context.scene
    img = bpy.data.images.new(name, res, res, alpha=False)
    used = []
    for slot in ob.material_slots:
        m = slot.material
        if m is None or not m.use_nodes or m in used:
            continue
        used.append(m)
        node = m.node_tree.nodes.get("CBake") or m.node_tree.nodes.new("ShaderNodeTexImage")
        node.name = "CBake"
        node.image = img
        m.node_tree.nodes.active = node
    for o in sc.objects:
        if o.type == "MESH":
            o.hide_render = o is not ob
    select([ob])
    bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR"}, target="IMAGE_TEXTURES", uv_layer="Bake", margin=4)
    img.filepath_raw = os.path.join(TEX, name + ".png")
    img.file_format = "PNG"
    img.save()
    mat = bpy.data.materials.new("Tex_" + name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = img
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = 0.86
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.material_index = 0
    for o in sc.objects:
        o.hide_render = False


def tris(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def centre_roblox(ob):
    mw = ob.matrix_world
    ws = [mw @ v.co for v in ob.data.vertices]
    lo = [min(p[i] for p in ws) for i in range(3)]
    hi = [max(p[i] for p in ws) for i in range(3)]
    c = [(lo[i] + hi[i]) / 2 for i in range(3)]
    return [round(c[0], 4), round(c[2], 4), round(-c[1], 4)]


def weld(ob):
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
    bm.to_mesh(ob.data)
    bm.free()


# ---------------------------------------------------------------- build
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = SAMPLES
sc.cycles.device = "CPU"
work = bpy.data.collections.new("Forts")
sc.collection.children.link(work)
MASONRY = fort_masonry("FortMasonry")
SKIRT_MASONRY = fort_masonry("FortSkirtMasonry", damp_top=1.2)
SLATE = fort_slate("FortSlate")
SLATE_WARM = fort_slate("FortSlateWarm", "#56524c")
FLAG = bpy.data.materials.new("FortFlag_white")
FLAG.use_nodes = True
FLAG.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.9, 0.9, 0.9, 1)

facts = dict(kinds={}, islands={})
shared = {}
for iid in IDS:
    man = MANI[iid]
    kind = man["kind"]
    L, plan = MAKERS[kind]()
    reseed(L, man["seed"])
    if man["mirrored"]:
        mirror(L, plan)
    KIT.plan_island(L, plan)
    if not plan.get("fort"):
        print("NO FORT", iid)
        continue
    fc, Rf, wh = plan["fort"][:3]
    opts = plan["fort"][3] if len(plan["fort"]) > 3 else {}
    gd = KIT.fort_gate(plan).normalized()
    info = S.fort_level(L, fc, Rf, gd, N_B, opts.get("sink", 0.0))
    z = info["z"]
    want = man["fort"]["point_blender"][2]
    if kind not in shared:
        G, FG = S.make_geo(0), S.make_geo(0)
        pole = fort_top(G, FG, Rf, wh)
        body = G.to_object(kind.capitalize() + "Fort_Body", work)
        flag = FG.to_object(kind.capitalize() + "Fort_Flag", work)
        weld(body)
        materials_for(body, MASONRY, SLATE)
        flag.data.materials.clear()
        flag.data.materials.append(FLAG)
        for p in flag.data.polygons:
            p.material_index = 0
        shared[kind] = (body, flag, Rf, wh)
        facts["kinds"][kind] = dict(radius=Rf, wall_h=wh, pole=pole)
    elif abs(shared[kind][2] - Rf) > 1e-4 or abs(shared[kind][3] - wh) > 1e-4:
        raise SystemExit("fort size differs within kind %s: %s" % (kind, iid))
    # the skirt in the island's world placement (as the close-up ground)
    SG = S.make_geo(0)
    sk = fort_skirt(SG, L, fc, Rf, gd, z, wh, opts.get("rocks", False))
    skirt = SG.to_object(iid + "C_FortSkirt", work)
    weld(skirt)
    materials_for(skirt, SKIRT_MASONRY, SLATE)
    ROT = math.radians(man["rotation_deg"])
    POS = Vector((man["blender"][0], man["blender"][1], 0.0))
    skirt.matrix_world = Matrix.Translation(POS) @ Matrix.Rotation(ROT, 4, "Z")
    fl = Vector((fc.x * math.cos(ROT) - fc.y * math.sin(ROT), fc.x * math.sin(ROT) + fc.y * math.cos(ROT)))
    yaw = math.atan2(gd.y, gd.x) + ROT
    facts["islands"][iid] = dict(kind=kind, point_roblox=[round(POS.x + fl.x, 4), round(z, 4), round(-(POS.y + fl.y), 4)],
                                 yaw=round(yaw, 5), z_check=round(z + 1.2 - want, 3), **sk)
    print("FORT", iid, kind, "z %.2f (board %+.3f)" % (z, z + 1.2 - want), sk, flush=True)

# bake: shared bodies at RES, skirts at 256; flags stay plain (the game tints them)
for kind, (body, flag, Rf, wh) in shared.items():
    unwrap(body)
    bake(body, body.name, RES)
    facts["kinds"][kind].update(body=body.name, flag=flag.name, body_centre=centre_roblox(body),
                                flag_centre=centre_roblox(flag), triangles=tris(body) + tris(flag))
    print("BAKED", body.name, tris(body), "tris", flush=True)
for iid in facts["islands"]:
    ob = bpy.data.objects[iid + "C_FortSkirt"]
    unwrap(ob, 0.006)
    bake(ob, ob.name, 256)
    facts["islands"][iid].update(skirt=ob.name, skirt_centre=centre_roblox(ob), skirt_triangles=tris(ob))

if RENDER:
    for kind, (body, flag, Rf, wh) in shared.items():
        for o in sc.objects:
            o.hide_render = o not in (body, flag)
        cam = bpy.data.objects.get("FortCam") or bpy.data.objects.new("FortCam", bpy.data.cameras.new("FortCam"))
        if cam.name not in sc.objects:
            sc.collection.objects.link(cam)
        cam.data.lens = 50
        d = Rf * 3.2
        cam.location = Vector((d * 0.95, -d * 0.75, d * 0.62))
        look = Vector((0, 0, 1.4)) - cam.location
        cam.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
        sc.camera = cam
        if not sc.world:
            sc.world = bpy.data.worlds.new("W")
        sc.world.use_nodes = True
        sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.62, 0.68, 1)
        sun = bpy.data.objects.get("FortSun") or bpy.data.objects.new("FortSun", bpy.data.lights.new("FortSun", "SUN"))
        if sun.name not in sc.objects:
            sc.collection.objects.link(sun)
        sun.data.energy = 3.2
        sun.rotation_euler = (math.radians(52), 0, math.radians(35))
        sun.hide_render = False
        sc.render.resolution_x, sc.render.resolution_y = 1100, 800
        sc.render.filepath = os.path.join(REND, "fort-%s.jpg" % kind)
        sc.render.image_settings.file_format = "JPEG"
        bpy.ops.render.render(write_still=True)
        print("WROTE", sc.render.filepath, flush=True)
    for o in sc.objects:
        o.hide_render = False

obs = [o for o in work.objects]
select(obs)
props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
kw = dict(filepath=os.path.join(OUT, "closeup_forts.glb"), export_format="GLB", use_selection=True, export_apply=True,
          export_yup=True, export_materials="EXPORT")
if "export_image_format" in props:
    kw["export_image_format"] = "JPEG"
if "export_jpeg_quality" in props:
    kw["export_jpeg_quality"] = 90
if "export_colors" in props:
    kw["export_colors"] = False
bpy.ops.export_scene.gltf(**kw)
json.dump(facts, open(os.path.join(OUT, "forts.json"), "w"), indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "islands", "forts_close.blend"))
print("FORTS-DONE", len(shared), "kinds", len(facts["islands"]), "skirts", flush=True)
