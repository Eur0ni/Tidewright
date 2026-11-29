"""Tidewright: the main sailing ship (geometry approved 29 Nov 2026; now with UVs, PBR materials and LODs).

Run headless:  blender -b --factory-startup --python build_ship.py -- <out.blend>
Units: metres. Waterline at z = 0, bow towards -Y, starboard = +X. Origin = midship on the waterline.

The .blend holds three versions of the same approved ship in collections LOD0 / LOD1 / LOD2:
  LOD0  the close-up ship (Chandler's shop, spawn harbour): full rigging and deck detail
  LOD1  gameplay at mid distance: no ratlines or small fittings, fewer ropes, lighter meshes
  LOD2  the strategy-board piece: hull, masts, sails, a few stays, the pennants
All three share proportions, UV layout conventions, materials and attachment points.

One ship for every cosmetic: sails and hull looks swap materials (the variants are stored in the file as
'Sail.crimson', 'Hull_Planks.white', ...); figurehead, lanterns and banner hang on the ATT_* empties.
Captain identification is never a cosmetic: Captain_Pennant uses the reserved Captain_Colour material.
"""
import bpy
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
import importlib
import shipkit
importlib.reload(shipkit)
from shipkit import (V, Matrix, Mesh, clamp, lerp, smooth, frame, sym, box, beam, tube, lathe, slab, prism, grid,
                     bezier, cumlen, box_uv)

ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGV[0] if ARGV else os.path.join(HERE, "tidewright_ship.blend")
TEXDIR = os.path.join(HERE, "textures")

# =================================================================== level of detail
LODS = {
    0: dict(nt=56, rows=(8, 5, 9), wales=(0, 1, 2), wale_cols=44, wale_prof=6, cap_cols=56, bulwark_rows=4, deck_cols=9,
            windows="full", channels="full", catheads="full", head_rails=True, mast_n=12, top_n=10, yard_n=8,
            tops="full", sail_res=(16, 12), tg_res=(12, 9), jib_res=(14, 10), bolt=True, rope_n=5,
            rigging="full", fittings="full", boat="full", pennant_n=18, lantern="full", bowsprit="full", rudder=True),
    1: dict(nt=34, rows=(5, 3, 6), wales=(0, 1), wale_cols=24, wale_prof=4, cap_cols=30, bulwark_rows=2, deck_cols=5,
            windows="simple", channels="simple", catheads="simple", head_rails=True, mast_n=8, top_n=8, yard_n=6,
            tops="full", sail_res=(10, 8), tg_res=(8, 6), jib_res=(8, 6), bolt=False, rope_n=4,
            rigging="mid", fittings="simple", boat="simple", pennant_n=10, lantern="simple", bowsprit="mid", rudder=True),
    2: dict(nt=18, rows=(3, 2, 3), wales=(), wale_cols=0, wale_prof=4, cap_cols=14, bulwark_rows=1, deck_cols=3,
            windows="none", channels="none", catheads="none", head_rails=False, mast_n=5, top_n=6, yard_n=4,
            tops="simple", sail_res=(5, 4), tg_res=(4, 3), jib_res=(4, 3), bolt=False, rope_n=3,
            rigging="low", fittings="none", boat="none", pennant_n=6, lantern="none", bowsprit="low", rudder=False),
}
D = dict(LODS[0])

# =================================================================== hull lines (approved geometry; do not change)
BMAX = 3.6        # half beam (7.2 m beam)
ZMB = 0.7         # height of the widest point
ZC = 0.55         # the paint line between bottom and topsides: the band above the water is the boot topping, so the
                  # Copper Bottom cosmetic shows from every camera (was 0.25; only this material edge moved, the hull
                  # surface is the same approved shape)
ZTB = 1.0         # bottom of the transom (top of the counter)
KEEL_HALF = 0.14
TM = 0.42         # fraction of the length where the hull is widest
T_FC, T_QD = 0.12, 0.72     # forecastle ends / quarterdeck starts (fractions of the length)
DECK_MAIN, DECK_FC, DECK_QD = 2.2, 3.0, 3.3
BT = 0.16         # bulwark thickness


def draft(t):
    return 3.0 + 0.35 * (t - 0.5)


def rail(t):
    if t < TM:
        return 3.4 + 1.25 * ((TM - t) / TM) ** 2
    return 3.4 + 1.6 * ((t - TM) / (1 - TM)) ** 1.8


def stem_y(z):
    h = clamp((z + 3.0) / 7.8)
    return -11.4 - 2.0 * (1 - (1 - h) ** 2.2)


def stern_y(z):
    base = 11.5 + 0.10 * (z + 3.0)
    return base + 0.9 * smooth(ZTB - 1.0, ZTB + 0.6, z) + 0.22 * max(0.0, z - ZTB)


def stern_half(z):
    # narrow sternpost below the counter, then the wide flat transom above it
    return KEEL_HALF + 0.64 * BMAX * smooth(ZTB - 0.25, ZTB + 0.75, z) ** 0.8


def plan_half(t, z, H, Dr):
    zf = clamp((z + Dr) / (H + Dr))
    if t <= TM:
        q = t / TM
        w = (1 - (1 - q) ** 2) ** (0.95 - 0.42 * zf)
        return KEEL_HALF + (BMAX - KEEL_HALF) * w
    r = (t - TM) / (1 - TM)
    w = (1 - r ** 2.1) ** (0.85 - 0.3 * zf)
    sh = stern_half(z)
    return sh + (BMAX - sh) * w


def section(t, z, H, Dr):
    full = math.sin(math.pi * clamp(t * 0.9 + 0.05))
    if z < ZMB:
        d = clamp((z + Dr) / (ZMB + Dr))
        p = 1.25 + 1.5 * full ** 1.5
        return (1 - (1 - d) ** p) ** (1 / p)
    u = clamp((z - ZMB) / max(0.01, H - ZMB))
    return 1 - 0.09 * u * u


def hull_pt(t, z):
    H, Dr = rail(t), draft(t)
    x = max(KEEL_HALF, plan_half(t, z, H, Dr) * section(t, z, H, Dr))
    return V((x, lerp(stem_y(z), stern_y(z), t), z))


def plan_normal(t, z):
    e = 1e-3
    d = hull_pt(min(1.0, t + e), z) - hull_pt(max(0.0, t - e), z)
    return V((d.y, -d.x, 0)).normalized()


def surf_frame(t, z):
    """Point, outward surface normal and up-along-surface direction on the starboard hull."""
    e = 1e-3
    P = hull_pt(t, z)
    Pt = hull_pt(min(1.0, t + e), z) - hull_pt(max(0.0, t - e), z)
    Pz = hull_pt(t, z + e) - hull_pt(t, z - e)
    N = Pt.cross(Pz).normalized()
    U = (Pz - N * Pz.dot(N)).normalized()
    return P, N, U


def inner_pt(t, z):
    p = hull_pt(t, z) - plan_normal(t, z) * BT
    if p.x < 0:
        p.x = 0.0
    return p


def deck_z(t):
    if t < T_FC:
        return DECK_FC
    if t > T_QD:
        return DECK_QD
    return DECK_MAIN + 0.08 * ((t - 0.42) / 0.3) ** 2


def t_for_y(y, z):
    lo, hi = 0.0, 1.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if hull_pt(mid, z).y < y:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def t_col(i, n=None):
    n = n or D["nt"]
    u = i / (n - 1)
    return 0.55 * u + 0.45 * (0.5 - 0.5 * math.cos(math.pi * u))


def z_row(t, r):
    """Rows: keel -> paint line (NA rows), paint line -> transom bottom (NB1), transom bottom -> rail (NB2)."""
    NA, NB1, NB2 = D["rows"]
    if r < NA:
        return lerp(-draft(t), ZC, r / (NA - 1))
    r -= NA - 1
    zt = ZTB + 0.2
    if r <= NB1:
        return lerp(ZC, zt, (r / NB1) ** 0.9)
    return lerp(zt, rail(t), (r - NB1) / NB2)


# =================================================================== groups (one object each) and materials
GROUPS = {
    "Hull": ["Hull_Bottom", "Hull_Planks"],
    "Hull_Trim": ["Trim"],
    "Hull_Inner": ["Bulwark_Inner", "Deck"],
    "Windows": ["Glass"],
    "Spars": ["Spar_Wood", "Spar_Dark"],
    "Rigging": ["Rope_Standing", "Rope_Running", "Deadeye"],
    "Ironwork": ["Iron"],
    "Fittings": ["Fitting_Wood", "Brass"],
    "Boat": ["Boat_Wood"],
    "Sails": ["Sail"],
    "Cosmetic_Lantern": ["Brass", "Lantern_Glass"],
    "Cosmetic_Banner": ["Banner"],
    # Reserved for match identification: tinted to the captain's colour in Roblox, never touched by a cosmetic.
    "Captain_Pennant": ["Captain_Colour"],
}
# metres per texture repeat (UVs are built in metres, then divided by these); None = 0..1 per piece
TILE = {"Hull_Bottom": 4.0, "Hull_Planks": 4.0, "Trim": 2.0, "Bulwark_Inner": 4.0, "Deck": 4.0, "Glass": 1.0,
        "Spar_Wood": 2.0, "Spar_Dark": 2.0, "Rope_Standing": 0.5, "Rope_Running": 0.5, "Deadeye": 1.0, "Iron": 1.0,
        "Fitting_Wood": 2.0, "Brass": 0.6, "Boat_Wood": 4.0, "Sail": None, "Lantern_Glass": 1.0, "Banner": None,
        "Captain_Colour": None}
# material -> (albedo, normal, roughness, metalness) texture names in textures/
TEXSETS = {
    "Hull_Planks": ("planks_tarred_albedo", "planks_tarred_normal", "planks_tarred_rough", None),
    "Hull_Bottom": ("planks_tar_albedo", "planks_tarred_normal", "planks_tar_rough", None),
    "Trim": ("trim_tarred_albedo", "trim_tarred_normal", "trim_tarred_rough", None),
    "Bulwark_Inner": ("planks_inner_albedo", "planks_tarred_normal", "planks_inner_rough", None),
    "Deck": ("deck_albedo", "deck_normal", "deck_rough", None),
    "Glass": ("glass_albedo", None, "glass_rough", None),
    "Spar_Wood": ("spar_wood_albedo", "spar_normal", "spar_wood_rough", None),
    "Spar_Dark": ("spar_dark_albedo", "spar_normal", "spar_dark_rough", None),
    "Rope_Standing": ("rope_standing_albedo", "rope_normal", "rope_rough", None),
    "Rope_Running": ("rope_running_albedo", "rope_normal", "rope_rough", None),
    "Deadeye": ("spar_dark_albedo", "spar_normal", "spar_dark_rough", None),
    "Iron": ("iron_albedo", "iron_normal", "iron_rough", "iron_metal"),
    "Fitting_Wood": ("spar_fitting_albedo", "spar_normal", "spar_fitting_rough", None),
    "Brass": ("brass_albedo", "brass_normal", "brass_rough", "brass_metal"),
    "Boat_Wood": ("planks_white_albedo", "planks_tarred_normal", "planks_white_rough", None),
    "Sail": ("sail_plain_albedo", "sail_plain_normal", "sail_rough", None),
    "Lantern_Glass": ("lantern_glass_albedo", None, "lantern_glass_rough", None),
    "Banner": ("banner_plain_albedo", "captain_normal", "captain_rough", None),
    "Captain_Colour": ("captain_albedo", "captain_normal", "captain_rough", None),
}
# Cosmetic variants (shop ids from src/client/Ui/ChandlerShop.luau): which texture set each slot gets.
SAIL_VARIANTS = {"plain": "plain", "crimson": "crimson", "striped": "striped", "night": "night", "charter": "charter",
                 "gull": "gull"}
HULL_VARIANTS = {   # hull id: (topsides planks, bottom, trim)
    "tarred": ("planks_tarred", "planks_tar", "trim_tarred"),
    "white": ("planks_white", "planks_tar", "trim_tarred"),
    "green": ("planks_green", "planks_tar", "trim_white"),
    "copper": ("planks_tarred", "copper", "trim_tarred"),
    "blue": ("planks_blue", "planks_tar", "trim_white"),
    "ember": ("planks_ember", "planks_tar", "trim_ember"),
}
G = {}
ATTACH = {}
SHROUD_ENDS = {}
M_JIB = {}


def use(group, mat):
    m = G[group]
    m.mat = GROUPS[group].index(mat)
    return m


def reset():
    global G
    G = {k: Mesh() for k in GROUPS}
    SHROUD_ENDS.clear()
    M_JIB.clear()


# =================================================================== hull shell, keel, stem, rudder


def build_hull():
    m = G["Hull"]
    NA, NB1, NB2 = D["rows"]
    NR = NA + NB1 + NB2
    NT = D["nt"]
    pts = [[hull_pt(t_col(i), z_row(t_col(i), r)) for r in range(NR)] for i in range(NT)]
    # UVs: U = distance along each strake from the stem; V = girth measured at midship, the same for a row all
    # along the hull, so the planks follow the rows and taper towards the ends like real strakes
    im = min(range(NT), key=lambda i: abs(t_col(i) - 0.45))
    girth = cumlen([pts[im][r] for r in range(NR)])
    along = [cumlen([pts[i][r] for i in range(NT)]) for r in range(NR)]
    S = [[m.add(pts[i][r]) for r in range(NR)] for i in range(NT)]
    P = [[m.add((-pts[i][r].x, pts[i][r].y, pts[i][r].z)) for r in range(NR)] for i in range(NT)]
    for side in (S, P):
        for i in range(NT - 1):
            for r in range(NR - 1):
                m.mat = 0 if r < NA - 1 else 1
                q = [side[i][r], side[i + 1][r], side[i + 1][r + 1], side[i][r + 1]]
                uv = [(along[r][i], girth[r]), (along[r][i + 1], girth[r]), (along[r + 1][i + 1], girth[r + 1]), (along[r + 1][i], girth[r + 1])]
                cy = sum(m.v[k][1] for k in q) / 4
                m.face(q, away=(0, cy * 0.5, 0.6), uv=uv)
    for r in range(NR - 1):
        m.mat = 0 if r < NA - 1 else 1
        for ends in ((S[0], P[0]), (S[-1], P[-1])):
            q = [ends[0][r], ends[0][r + 1], ends[1][r + 1], ends[1][r]]
            m.face(q, away=(0, 0, 0.5), uv=[(m.v[k][0], m.v[k][2]) for k in q])
    m.mat = 0
    for i in range(NT - 1):
        q = [S[i][0], S[i + 1][0], P[i + 1][0], P[i][0]]
        m.face(q, along=(0, 0, -1), uv=[(m.v[k][1], m.v[k][0]) for k in q])

    # keel: a timber under the whole bottom
    top = [hull_pt(t_col(i), -draft(t_col(i))) for i in range(NT)]
    outline = [V((0, p.y, p.z + 0.06)) for p in top] + [V((0, p.y, p.z - 0.34)) for p in reversed(top)]
    slab(m, outline, 0.17)
    # sternpost and rudder
    if D["rudder"]:
        zs = [lerp(-draft(1.0), ZTB + 0.45, k / 9) for k in range(10)]
        front = [V((0, stern_y(z) + 0.04, z)) for z in zs]
        aft = [V((0, stern_y(z) + 0.04 + lerp(1.15, 0.42, smooth(-3.2, 0.4, z)), z)) for z in zs]
        slab(m, front + list(reversed(aft)), 0.16)
        if D["channels"] == "full":
            mi = use("Ironwork", "Iron")
            for z in (-2.4, -1.4, -0.4, 0.5):
                box(mi, (0, stern_y(z) + 0.1, z), (0.40, 0.55, 0.09), bevel=0.015)

    # stem post (cutwater) and the knee of the head that carries the figurehead
    mt = use("Hull_Trim", "Trim")
    nk = 14 if D["nt"] > 30 else 6
    zs = [lerp(-draft(0.0), rail(0.0) - 0.15, k / (nk - 1)) for k in range(nk)]
    back = [V((0, stem_y(z) + 0.02, z)) for z in zs]
    frontp = []
    for k, z in enumerate(zs):
        dz = 0.05
        ty = stem_y(z + dz) - stem_y(z - dz)
        n = V((0, -2 * dz, ty)).normalized()
        if n.y > 0:
            n = -n
        frontp.append(back[k] + n * lerp(0.24, 0.16, k / (nk - 1)))
    slab(mt, back + list(reversed(frontp)), 0.15)
    nn = 11 if D["nt"] > 30 else 5
    kz = [lerp(0.9, 4.05, k / (nn - 1)) for k in range(nn)]
    kb = [V((0, stem_y(z) + 0.02, z)) for z in kz]
    kf = [V((0, stem_y(z) - 0.22 - 1.6 * smooth(0.9, 4.05, z) ** 0.8, z)) for z in kz]
    slab(mt, kb + list(reversed(kf)), 0.18)
    tip = kf[-1]
    ATTACH["ATT_Figurehead"] = (V((0, tip.y + 0.05, tip.z - 0.15)), (math.radians(-25), 0, 0), "figurehead")
    return tip


# =================================================================== bulwarks, decks, rails


def region_cols(t0, t1):
    return [t0] + [t_col(i) for i in range(D["nt"]) if t0 < t_col(i) < t1] + [t1]


def ring_strip(mm, rings, closed=True, cap_ends=True, ends_along=((0, -1, 0), (0, 1, 0))):
    """Faces between consecutive rings of points (a swept profile), UV U along the sweep, V round the profile."""
    idx = [[mm.add(p) for p in ring] for ring in rings]
    cents = [sum(r, V()) / len(r) for r in rings]
    su = cumlen(cents)
    n = len(rings[0])
    sv = cumlen(list(rings[0]) + ([rings[0][0]] if closed else []))
    for i in range(len(rings) - 1):
        c = (cents[i] + cents[i + 1]) / 2
        for k in range(n if closed else n - 1):
            k2 = (k + 1) % n
            uv = [(su[i], sv[k]), (su[i], sv[k + 1]), (su[i + 1], sv[k + 1]), (su[i + 1], sv[k])]
            mm.face([idx[i][k], idx[i][k2], idx[i + 1][k2], idx[i + 1][k]], away=c, uv=uv)
    if cap_ends:
        mm.face(idx[0], along=ends_along[0])
        mm.face(idx[-1], along=ends_along[1])
    return idx


def build_decks():
    m = use("Hull_Inner", "Bulwark_Inner")
    regions = [(0.0, T_FC, DECK_FC), (T_FC, T_QD, None), (T_QD, 1.0, DECK_QD)]
    nb = D["bulwark_rows"]
    for (t0, t1, dz) in regions:
        ts = region_cols(t0, t1)

        def bulwark(mm, ts=ts, dz=dz):
            rows = []
            for k in range(nb + 1):
                row = []
                for t in ts:
                    z0 = dz if dz is not None else deck_z(t)
                    row.append(inner_pt(t, lerp(z0, rail(t), k / nb)))
                rows.append(row)
            uvs = [[(p.y, p.z) for p in row] for row in rows]
            grid(mm, rows, lambda i, j: (0, rows[i][j].y * 0.5, rows[i][j].z), mode='toward', uvs=uvs)
        sym(m, bulwark)
        m.mat = 1
        rows = []
        nc = D["deck_cols"]
        for t in ts:
            z0 = dz if dz is not None else deck_z(t)
            e = inner_pt(t, z0)
            row = []
            for k in range(nc):
                f = lerp(-1, 1, k / (nc - 1))
                row.append(V((e.x * f, e.y, z0 + 0.12 * (1 - f * f))))
            rows.append(row)
        grid(m, rows, (0, 0, 1), mode='along', uvs=[[(p.y, p.x) for p in row] for row in rows])
        m.mat = 0
    for (t, zlo, zhi, facing) in ((T_FC, DECK_MAIN + 0.01, DECK_FC, (0, 1, 0)), (T_QD, deck_z(T_QD), DECK_QD, (0, -1, 0))):
        rows = []
        for z in (zlo, zhi):
            e = inner_pt(t, z)
            rows.append([V((e.x * lerp(-1, 1, k / 8), e.y, z + 0.12 * (1 - lerp(-1, 1, k / 8) ** 2) * (z == zhi))) for k in range(9)])
        grid(m, rows, facing, mode='along', uvs=[[(p.x, p.z) for p in row] for row in rows])
    rows = []
    for k in range(4):
        z = lerp(DECK_QD, rail(1.0), k / 3)
        e = inner_pt(1.0, z)
        rows.append([V((e.x * lerp(-1, 1, j / 6), e.y, z)) for j in range(7)])
    grid(m, rows, (0, -1, 0), mode='along', uvs=[[(p.x, p.z) for p in row] for row in rows])

    # cap rail along the top of the bulwark, then the arched taffrail
    mt = use("Hull_Trim", "Trim")

    def caprail(mm):
        ts = [t_col(i, D["cap_cols"]) for i in range(D["cap_cols"])]
        rings = []
        for t in ts:
            H = rail(t)
            n = plan_normal(t, H)
            o = hull_pt(t, H) + n * 0.06
            ii = inner_pt(t, H) - n * 0.03
            rings.append([o + V((0, 0, -0.05)), o + V((0, 0, 0.09)), ii + V((0, 0, 0.09)), ii + V((0, 0, -0.05))])
        ring_strip(mm, rings, ends_along=((0, -1, 0), (0, 1, 0)))
    sym(mt, caprail)

    xs = hull_pt(1.0, rail(1.0)).x
    zt = rail(1.0)
    arch = []
    na = 13 if D["nt"] > 30 else 7
    for k in range(na):
        f = lerp(-1, 1, k / (na - 1))
        z = zt + 0.45 * (1 - f * f) + 0.05
        arch.append(V((xs * f, stern_y(z) + 0.02, z)))
    rows_out = [[V((p.x, stern_y(zt) + 0.02, zt)) for p in arch], arch]
    grid(mt, rows_out, (0, 1, 0), mode='along', uvs=[[(p.x, p.z) for p in row] for row in rows_out])
    rows_in = [[V((p.x, p.y - 0.14, p.z)) for p in rows_out[0]], [V((p.x, p.y - 0.14, p.z)) for p in arch]]
    grid(mt, rows_in, (0, -1, 0), mode='along', uvs=[[(p.x, p.z) for p in row] for row in rows_in])
    tube(mt, [p + V((0, -0.06, 0.06)) for p in arch], 0.11, n=6 if D["nt"] > 30 else 4)
    mid = arch[na // 2]
    ATTACH["ATT_Lantern_Stern"] = (mid + V((0, -0.06, 0.17)), (0, 0, 0), "lantern")
    ATTACH["ATT_Lantern_Port"] = (arch[1] + V((0, -0.06, 0.12)), (0, 0, 0), "lantern_twin")
    ATTACH["ATT_Lantern_Starboard"] = (arch[-2] + V((0, -0.06, 0.12)), (0, 0, 0), "lantern_twin")

    # wales: thick strakes following the sheer
    WALES = [(lambda t: 0.95 + 0.30 * (rail(t) - 3.4), 0.32, 0.10),
             (lambda t: 1.85 + 0.55 * (rail(t) - 3.4), 0.24, 0.08),
             (lambda t: rail(t) - 0.55, 0.13, 0.06)]

    def wales(mm):
        for wi in D["wales"]:
            zf, h, th = WALES[wi]
            prof = ([(0.0, -0.5), (0.7, -0.5), (1.0, -0.2), (1.0, 0.2), (0.7, 0.5), (0.0, 0.5)] if D["wale_prof"] == 6
                    else [(0.0, -0.5), (1.0, -0.3), (1.0, 0.3), (0.0, 0.5)])
            nc = D["wale_cols"]
            ts = [lerp(0.004, 0.996, t_col(j, nc)) for j in range(nc)]
            rings, refs = [], []
            for t in ts:
                P, N, U = surf_frame(t, zf(t))
                rings.append([P + N * (a * th + 0.008) + U * (b * h) for (a, b) in prof])
                refs.append(P - N * 0.4)
            idx = [[mm.add(p) for p in ring] for ring in rings]
            su = cumlen([sum(r, V()) / len(r) for r in rings])
            sv = cumlen(rings[0])
            for j in range(len(ts) - 1):
                for k in range(len(prof) - 1):
                    uv = [(su[j], sv[k]), (su[j], sv[k + 1]), (su[j + 1], sv[k + 1]), (su[j + 1], sv[k])]
                    mm.face([idx[j][k], idx[j][k + 1], idx[j + 1][k + 1], idx[j + 1][k]], away=(refs[j] + refs[j + 1]) / 2, uv=uv)
            mm.face(idx[0], along=(0, -1, 0))
            mm.face(idx[-1], along=(0, 1, 0))
    if D["wales"]:
        sym(mt, wales)

    if D["windows"] != "none":
        for z in (2.18, 3.28):
            x = hull_pt(1.0, z).x
            tube(mt, [V((-x, stern_y(z) + 0.05, z)), V((x, stern_y(z) + 0.05, z))], 0.06, n=6 if D["windows"] == "full" else 4)


def build_stern_windows():
    if D["windows"] == "none":
        return
    mt = use("Hull_Trim", "Trim")
    mg = use("Windows", "Glass")
    zw = 2.73
    s = (stern_y(zw + 0.01) - stern_y(zw - 0.01)) / 0.02
    R = Matrix.Rotation(-math.atan(s), 3, 'X')
    for xw in (-1.65, -0.55, 0.55, 1.65):
        c = V((xw, stern_y(zw), zw))

        def at(dx, dz, dy=0.0, c=c):
            return c + R @ V((dx, dy, dz))
        W, Hh, b = 0.80, 0.66, 0.08
        if D["windows"] == "full":
            box(mt, at(0, Hh / 2 - b / 2, 0.05), (W, 0.10, b), R)
            box(mt, at(0, -Hh / 2 + b / 2, 0.05), (W, 0.10, b), R)
            box(mt, at(W / 2 - b / 2, 0, 0.05), (b, 0.10, Hh - 2 * b), R)
            box(mt, at(-W / 2 + b / 2, 0, 0.05), (b, 0.10, Hh - 2 * b), R)
            box(mt, at(0, 0, 0.04), (0.035, 0.06, Hh - 2 * b), R)
            box(mt, at(0, 0, 0.04), (W - 2 * b, 0.06, 0.035), R)
        box(mg, at(0, 0, 0.012), (W - 2 * b, 0.02, Hh - 2 * b), R)
    if D["windows"] == "full":
        zn = 3.95
        s2 = (stern_y(zn + 0.01) - stern_y(zn - 0.01)) / 0.02
        R2 = Matrix.Rotation(-math.atan(s2), 3, 'X')
        box(mt, V((0, stern_y(zn) + 0.03, zn)), (2.7, 0.08, 0.5), R2, 0.02)
        box(mt, V((0, stern_y(zn) + 0.07, zn)), (2.4, 0.04, 0.34), R2)
        z = 4.45
        x = hull_pt(1.0, z).x
        tube(mt, [V((-x, stern_y(z) + 0.05, z)), V((x, stern_y(z) + 0.05, z))], 0.05, n=6)


# =================================================================== channels, deadeyes, catheads, anchors


def build_channels(masts):
    mt = use("Hull_Trim", "Trim")
    for name, M in masts.items():
        y0, y1 = M["y"] - 0.9, M["y"] + 2.4 * M["s"]
        zc = rail(t_for_y(M["y"], 3.0)) - 0.5
        ta, tb = t_for_y(y0, zc), t_for_y(y1, zc)
        M["zc"] = zc
        M["chan_aft"] = hull_pt(tb, zc) + plan_normal(tb, zc) * 0.6
        ends = []
        for k in range(M["shrouds"]):
            t = lerp(ta, tb, (k + 0.5) / M["shrouds"])
            p = hull_pt(t, zc)
            n = plan_normal(t, zc)
            edge = p + n * (0.66 if D["channels"] != "none" else 0.05)
            ends.append((edge + V((0, 0, 0.86 if D["channels"] == "full" else 0.12)), edge, n, t))
        SHROUD_ENDS[name] = [e[0] for e in ends]
        if D["channels"] == "none":
            continue
        ts = [lerp(ta, tb, k / 6) for k in range(7)] if D["channels"] == "full" else [ta, (ta + tb) / 2, tb]

        def channel(mm, ts=ts, zc=zc):
            rings = []
            for t in ts:
                p = hull_pt(t, zc)
                n = plan_normal(t, zc)
                rings.append([p - n * 0.03 + V((0, 0, -0.06)), p + n * 0.72 + V((0, 0, -0.06)),
                              p + n * 0.72 + V((0, 0, 0.06)), p - n * 0.03 + V((0, 0, 0.06))])
            ring_strip(mm, rings)
        sym(mt, channel)
        if D["channels"] != "full":
            continue
        mr = use("Rigging", "Deadeye")
        mi = use("Ironwork", "Iron")
        for (up_end, edge, n, t) in ends:
            low = edge + V((0, 0, 0.30))
            up = edge + V((0, 0, 0.74))

            def deadeyes(mm, low=low, up=up, n=n):
                mm.mat = GROUPS["Rigging"].index("Deadeye")
                lathe(mm, low, [(0.12, -0.045), (0.12, 0.045)], n=7, axis=n)
                lathe(mm, up, [(0.12, -0.045), (0.12, 0.045)], n=7, axis=n)
                mm.mat = GROUPS["Rigging"].index("Rope_Standing")
                for dx in (-0.06, 0.06):
                    side = V((0, 0, 1)).cross(n).normalized() * dx
                    tube(mm, [low + side + V((0, 0, 0.1)), up + side - V((0, 0, 0.1))], 0.018, n=3, cap=False)
            sym(mr, deadeyes)

            def chainplate(mm, low=low, t=t):
                zw = 0.95 + 0.30 * (rail(t) - 3.4)
                P, N, U = surf_frame(t, zw + 0.25)
                tube(mm, [low - V((0, 0, 0.12)), P + N * 0.14], 0.028, n=4)
            sym(mi, chainplate)


def anchor(m_iron, m_wood, top, yaw, simple=False):
    R = Matrix.Rotation(yaw, 3, 'Z')

    def P(x, y, z):
        return top + R @ V((x, y, z))
    n = 4 if simple else 6
    tube(m_iron, [P(0, 0, -0.15), P(0, 0, -2.5)], [0.07, 0.085], n=n)
    if not simple:
        tube(m_iron, [P(0, 0, 0.05), P(0.1, 0, -0.05), P(0, 0, -0.15), P(-0.1, 0, -0.05)], 0.03, n=4, loop=True)
    for s in (-1, 1):
        arm = [P(0, 0, -2.5), P(0, s * 0.45, -2.55), P(0, s * 0.8, -2.35), P(0, s * 0.98, -1.95)]
        tube(m_iron, arm if not simple else [arm[0], arm[2], arm[3]], [0.085, 0.075, 0.065, 0.05][:4 if not simple else 3], n=n)
        if not simple:
            box(m_iron, P(0, s * 0.92, -2.0), (0.06, 0.34, 0.42), R @ Matrix.Rotation(-s * 0.45, 3, 'X'), 0.01)
    box(m_wood, P(0, 0, -0.32), (1.7, 0.16, 0.16), R, 0.0 if simple else 0.03)


def build_catheads():
    if D["catheads"] == "none":
        return
    full = D["catheads"] == "full"
    mt = use("Hull_Trim", "Trim")
    t = 0.075
    z = rail(t) - 0.12
    p = hull_pt(t, z)
    n = plan_normal(t, z)
    out = (n + V((0, -0.35, 0))).normalized()
    a = p - out * 0.45
    b = p + out * 1.25

    def cat(mm):
        beam(mm, a, b, 0.32, 0.30, 0.03 if full else 0.0)
    sym(mt, cat)
    mi = use("Ironwork", "Iron")
    mw = use("Fittings", "Fitting_Wood")
    mr = G["Rigging"]
    for s in (1, -1):
        end = V((b.x * s, b.y, b.z))
        tp = end + V((0, 0, -0.55))
        yaw = math.atan2(n.y, n.x * s)
        anchor(mi, mw, tp, yaw, simple=not full)
        mr.mat = GROUPS["Rigging"].index("Rope_Running")
        tube(mr, [end + V((0, 0, -0.12)), tp + V((0, 0, 0.12))], 0.035, n=4 if full else 3, cap=False)
    if not full:
        return
    t2, z2 = 0.045, 2.55
    P, N, U = surf_frame(t2, z2)

    def hawse(mm):
        mm.mat = GROUPS["Hull_Trim"].index("Trim")
        lathe(mm, P + N * 0.01, [(0.11, 0.0), (0.2, 0.0), (0.2, 0.06), (0.11, 0.06)], n=10, axis=N, caps=False)
    sym(mt, hawse)
    mg = use("Windows", "Glass")

    def hole(mm):
        lathe(mm, P + N * 0.02, [(0.0, 0.0), (0.115, 0.0)], n=10, axis=N, caps=False)
    sym(mg, hole)


def build_head_rails(tip):
    if not D["head_rails"]:
        return
    mt = use("Hull_Trim", "Trim")
    nseg = 9 if D["nt"] > 40 else 5

    def rails(mm):
        curves = []
        for (zk, dz, zh) in ((3.72, 0.32, 0.45), (3.05, 0.22, 1.05)):
            t = 0.035
            z = rail(t) - zh
            P = hull_pt(t, z) + plan_normal(t, z) * 0.04
            a = V((0.17, tip.y + 0.45 + (3.72 - zk) * 0.35, zk))
            ctrl = V((0.85, (a.y + P.y) / 2 - 0.25, max(zk, z) + dz))
            curves.append(bezier(a, ctrl, P, nseg))
            tube(mm, curves[-1], 0.07, n=6 if nseg > 5 else 4)
        for k in ((3, 6) if nseg > 5 else (2,)):
            tube(mm, [curves[0][k], curves[1][k]], 0.05, n=5 if nseg > 5 else 4)
    sym(mt, rails)


# =================================================================== masts, yards, bowsprit


def mast_spec():
    base = {"lower": 12.8, "top": 12.0, "course": 11.2, "topmast": (11.4, 21.6), "xtrees": 20.8,
            "topsail": 19.2, "tg": (20.4, 27.6, 28.6), "tgyard": 24.8,
            "course_half": 8.3, "topsail_half": 6.3, "tg_half": 4.2}
    return {
        "fore": dict(base, y=-8.3, deck=DECK_MAIN, rake=2.0, s=0.92, shrouds=4, tgallant=True),
        "main": dict(base, y=-0.6, deck=DECK_MAIN, rake=3.0, s=1.0, shrouds=5, tgallant=True),
        "mizzen": dict(base, y=6.6, deck=DECK_QD, rake=4.5, s=0.78, shrouds=3, tgallant=False),
    }


def build_masts(masts):
    ms = use("Spars", "Spar_Wood")
    WOOD, DARK = 0, 1
    mn, yn_ = D["mast_n"], D["yard_n"]
    for name, M in masts.items():
        s = M["s"]
        ax = V((0, math.sin(math.radians(M["rake"])), math.cos(math.radians(M["rake"]))))
        base = V((0, M["y"], M["deck"] - 0.3))

        def at(h, fwd=0.0, base=base, ax=ax, s=s):
            return base + ax * (h * s + 0.3) + V((0, -fwd, 0))
        M["at"] = at
        M["ax"] = ax
        Rr = Matrix.Rotation(math.radians(-M["rake"]), 3, 'X')
        ms.mat = WOOD
        tube(ms, [at(-0.3), at(M["top"] - 0.4), at(M["top"])], [0.33 * s, 0.28 * s, 0.27 * s], n=mn)
        tube(ms, [at(M["top"]), at(M["lower"])], [0.25 * s, 0.24 * s], n=4)
        ms.mat = DARK
        L, W = 2.3 * s, 3.3 * s
        c = at(M["top"])
        if D["tops"] == "full":
            poly = []
            for k in range(D["top_n"] + 1):
                a = math.pi * k / D["top_n"]
                poly.append(c + V(((W / 2) * math.cos(a), -0.12 * L - 0.33 * L * math.sin(a), -0.09)))
            poly += [c + V((-W / 2, 0.5 * L, -0.09)), c + V((W / 2, 0.5 * L, -0.09))]
            prism(ms, poly, 0.16)
            for dx in (-0.36 * s, 0.36 * s):
                beam(ms, c + V((dx, -0.5 * L, -0.2)), c + V((dx, 0.5 * L, -0.2)), 0.16, 0.2, 0.025 if mn > 8 else 0.0)
        else:
            box(ms, c + V((0, 0.0, 0.0)), (W * 0.8, L * 0.8, 0.16))
        tm_off = (0.27 + 0.22) * s
        if D["tops"] == "full":
            capc = at(M["lower"]) + V((0, -tm_off / 2, 0.12))
            box(ms, capc, (0.62 * s, tm_off + 0.62 * s, 0.26 * s), Rr, 0.03 if mn > 8 else 0.0)
        ms.mat = WOOD
        t0, t1 = M["topmast"]
        tube(ms, [at(t0, tm_off), at(M["xtrees"], tm_off), at(t1, tm_off)], [0.22 * s, 0.17 * s, 0.155 * s], n=max(4, mn - 2))
        ms.mat = DARK
        xc = at(M["xtrees"], tm_off)
        if D["tops"] == "full":
            for dy in (-0.45 * s, 0.35 * s):
                beam(ms, xc + V((-1.15 * s, dy, 0)), xc + V((1.15 * s, dy, 0)), 0.12, 0.12, 0.02 if mn > 8 else 0.0)
            for dx in (-0.22 * s, 0.22 * s):
                beam(ms, xc + V((dx, -0.75 * s, -0.12)), xc + V((dx, 0.6 * s, -0.12)), 0.12, 0.16, 0.02 if mn > 8 else 0.0)
        M["tm_off"] = tm_off
        if M["tgallant"]:
            tg_off = tm_off + 0.32 * s
            if D["tops"] == "full":
                box(ms, at(t1, (tm_off + tg_off) / 2) + V((0, 0, 0.1)), (0.4 * s, 0.32 * s + 0.4 * s, 0.2 * s), Rr, 0.02 if mn > 8 else 0.0)
            g0, g1, g2 = M["tg"]
            ms.mat = WOOD
            tube(ms, [at(g0, tg_off), at(g1, tg_off), at(g2, tg_off)], [0.13 * s, 0.09 * s, 0.06 * s], n=max(4, mn - 4))
            ms.mat = DARK
            if mn > 5:
                lathe(ms, at(g2, tg_off), [(0.0, 0.0), (0.17 * s, 0.0), (0.18 * s, 0.06), (0.17 * s, 0.12), (0.0, 0.12)], n=10 if mn > 8 else 6, axis=ax, caps=False)
            M["tg_off"] = tg_off
            M["truck"] = at(g2, tg_off) + ax * 0.12
        else:
            ms.mat = WOOD
            tube(ms, [at(t1, tm_off), at(t1 + 1.6, tm_off)], [0.12 * s, 0.07 * s], n=max(4, mn - 4))
            M["truck"] = at(t1 + 1.6, tm_off)

        # yards: black, tapered towards the yardarms, braced a little (port yardarms forward, a touch more aloft)
        M["yards"] = {}
        specs = [("course", M["course"], M["course_half"] * s, 0.25 * s, 0.0, 11.0),
                 ("topsail", M["topsail"], M["topsail_half"] * s, 0.19 * s, tm_off, 13.0)]
        if M["tgallant"]:
            specs.append(("tg", M["tgyard"], M["tg_half"] * s, 0.12 * s, M["tg_off"], 15.0))
        for (yname, h, half, r, off, brace) in specs:
            mast_r = {"course": 0.28, "topsail": 0.18, "tg": 0.1}[yname] * s
            b = math.radians(brace)
            Dv = V((math.cos(b), math.sin(b), 0))
            Fv = V((math.sin(b), -math.cos(b), 0))
            c = at(h, off) + Fv * (mast_r + r + 0.05)
            ms.mat = DARK
            xs = (-half, -half * 0.92, -half * 0.5, 0, half * 0.5, half * 0.92, half) if yn_ > 4 else (-half, 0, half)
            rads = ([r * 0.42, r * 0.5, r * 0.82, r, r * 0.82, r * 0.5, r * 0.42] if yn_ > 4 else [r * 0.45, r, r * 0.45])
            tube(ms, [c + Dv * x for x in xs], rads, n=yn_)
            if D["tops"] == "full":
                Rb = Matrix.Rotation(b, 3, 'Z')
                for sx in (-1, 1):
                    box(ms, c + Dv * (sx * half * 0.96), (0.08, r * 1.5, r * 1.5), Rb, 0.01 if mn > 8 else 0.0)
            M["yards"][yname] = dict(c=c, half=half, r=r, D=Dv, F=Fv)


def build_bowsprit():
    ms = use("Spars", "Spar_Wood")
    ang = math.radians(18)
    d = V((0, -math.cos(ang), math.sin(ang)))
    heel = V((0, -10.0, 3.62))
    n = D["mast_n"]
    tube(ms, [heel, heel + d * 6.0, heel + d * 10.5], [0.31, 0.27, 0.21], n=n)
    up = d.cross(V((1, 0, 0))).normalized()
    if up.z < 0:
        up = -up
    capc = heel + d * 10.3 + up * 0.22
    jb0 = heel + d * 7.2 + up * 0.44
    ds1 = heel + d * 10.2 - up * 0.2 + V((0, 0.15, -1.55))
    if D["bowsprit"] != "low":
        ms.mat = 1
        beam(ms, capc - d * 0.18, capc + d * 0.18, 0.5, 0.75, 0.03 if D["bowsprit"] == "full" else 0.0, up=up)
    ms.mat = 0
    tube(ms, [jb0, jb0 + d * 9.3], [0.17, 0.09], n=max(4, n - 4))
    if D["bowsprit"] != "low":
        tube(ms, [heel + d * 10.2 - up * 0.2, ds1], [0.07, 0.05], n=max(4, n - 6))
    if D["bowsprit"] == "full":
        mw = use("Fittings", "Fitting_Wood")
        for x in (-0.42, 0.42):
            box(mw, (x, -9.7, DECK_FC + 0.65), (0.24, 0.24, 1.3), bevel=0.03)
        beam(mw, (-0.6, -9.85, DECK_FC + 1.15), (0.6, -9.85, DECK_FC + 1.15), 0.18, 0.2, 0.03)
    return dict(heel=heel, d=d, up=up, tip=heel + d * 10.5, cap=capc, jtip=jb0 + d * 9.3, jmid=jb0 + d * 5.5, ds=ds1)


# =================================================================== sails


def sail(m, head_l, head_r, foot_l, foot_r, depth, roach, fw, nu=16, nv=12):
    """A square sail: the head laced straight along a yard, the clews pulled to the yard below (or down to the rail),
    the canvas bellied forward along fw. UV 0..1 over the sail, upright as seen from ahead (where the shop camera
    looks from), so one cloth picture covers one sail."""
    fw = V(fw).normalized()
    rows, uvs = [], []
    for j in range(nv + 1):
        v = j / nv
        left = head_l.lerp(foot_l, v)
        right = head_r.lerp(foot_r, v)
        across = (right - left).normalized()
        inset = 0.24 * math.sin(math.pi * v) ** 1.2
        left = left + across * inset
        right = right - across * inset
        row, urow = [], []
        for i in range(nu + 1):
            u = i / nu
            p = left.lerp(right, u)
            p.z += roach * math.sin(math.pi * u) * v ** 2.5
            side = 0.42 + 0.58 * math.sin(math.pi * u) ** 0.85
            down = math.sin(math.pi * v * 0.88) ** 0.85
            row.append(p + fw * (depth * side * down))
            urow.append((1.0 - u, 1.0 - v))
        rows.append(row)
        uvs.append(urow)
    grid(m, rows, fw, mode='along', uvs=uvs, norm=True)
    return rows


def bolt_ropes(edges):
    """The rope sewn round a sail's free edges: it gives the canvas a firm, heavy outline."""
    if not D["bolt"]:
        return
    mr = G["Rigging"]
    mr.mat = GROUPS["Rigging"].index("Rope_Standing")   # bolt ropes were tarred: dark, never a pale outline
    for line in edges:
        tube(mr, line, 0.03, n=3, cap=False)


def build_sails(masts):
    m = use("Sails", "Sail")

    def head(Yd, f):
        return [Yd["c"] + Yd["D"] * (sx * Yd["half"] * f) + Yd["F"] * (Yd["r"] + 0.04) - V((0, 0, Yd["r"])) for sx in (-1, 1)]

    def on_yard(Yd, f, fwd, up):
        return [Yd["c"] + Yd["D"] * (sx * Yd["half"] * f) + Yd["F"] * fwd + V((0, 0, up)) for sx in (-1, 1)]
    nu, nv = D["sail_res"]
    tu, tv = D["tg_res"]
    for name, M in masts.items():
        Y = M["yards"]
        s = M["s"]
        c = Y["course"]
        t = t_for_y(M["y"], 3.0)
        zfoot = rail(t) + (1.8 if name != "mizzen" else 1.6)
        hl, hr = head(c, 0.94)
        fl, fr = on_yard(c, 0.98, 0.45, 0.0)
        fl.z = fr.z = zfoot
        rows = sail(m, hl, hr, fl, fr, 1.8 * s, 0.7 * s, c["F"], nu, nv)
        bolt_ropes([[r[0] for r in rows], [r[-1] for r in rows], rows[-1]])
        M["clews"] = (fl, fr)
        tsy = Y["topsail"]
        hl, hr = head(tsy, 0.93)
        fl, fr = on_yard(c, 0.9, c["r"] + 0.3, c["r"] + 0.12)
        rows = sail(m, hl, hr, fl, fr, 1.7 * s, 0.45 * s, tsy["F"], nu, nv)
        bolt_ropes([[r[0] for r in rows], [r[-1] for r in rows], rows[-1]])
        if "tg" in Y:
            g = Y["tg"]
            hl, hr = head(g, 0.9)
            fl, fr = on_yard(tsy, 0.88, tsy["r"] + 0.25, tsy["r"] + 0.1)
            rows = sail(m, hl, hr, fl, fr, 1.05 * s, 0.28 * s, g["F"], tu, tv)
            bolt_ropes([[r[0] for r in rows], [r[-1] for r in rows], rows[-1]])


def build_jib(masts, bs):
    """The triangular headsail on the inner jib stay, from the fore topmast head to the jib-boom. The luff runs up
    the stay, the clew is sheeted back to port and the canvas bellies to port (wind on the starboard quarter).
    UVs take the plain top-left part of the cloth picture, so a sail emblem never lands half on the jib."""
    F = masts["fore"]
    top = F["at"](F["xtrees"] - 0.2, F["tm_off"])
    tack0 = bs["jmid"] + bs["up"] * 0.12
    tack = tack0.lerp(top, 0.03)
    head = tack0.lerp(top, 0.84)
    clew = V((-1.15, -14.3, 5.5))
    n = (head - tack).cross(clew - tack).normalized()
    if n.x > 0:
        n = -n
    m = use("Sails", "Sail")
    N, K = D["jib_res"]
    rows, uvs = [], []
    for k in range(N):
        sk = k / N
        L = tack.lerp(head, sk)
        E = clew.lerp(head, sk)
        hollow = 0.32 * math.sin(math.pi * sk)
        if (L - E).length > hollow + 0.1:
            E = E + (L - E).normalized() * hollow
        row, urow = [], []
        for j in range(K + 1):
            u = j / K
            p = L.lerp(E, u)
            p.z -= 0.35 * math.sin(math.pi * u) * (1 - sk) ** 3
            belly = 1.35 * math.sin(math.pi * min(1.0, u * 0.82)) ** 0.9 * (1 - sk) ** 0.55
            row.append(p + n * belly)
            # along the luff -> along the picture's U; across -> the plain top band of the picture (V 0.70-0.97),
            # so the cloth's panel seams run parallel to the leech and no emblem lands on the jib
            urow.append((0.03 + 0.94 * sk, 0.70 + 0.27 * u * (1 - sk)))
        rows.append(row)
        uvs.append(urow)
    idx = grid(m, rows, n, mode='along', uvs=uvs, norm=True)
    hi = m.add(head)
    last = idx[-1]
    for j in range(K):
        m.face([last[j], last[j + 1], hi], along=n, uv=[uvs[-1][j], uvs[-1][j + 1], (0.97, 0.70)], norm=True)
    bolt_ropes([[r[-1] for r in rows] + [head], rows[0]])
    if D["rigging"] != "low":
        mr = G["Rigging"]
        mr.mat = GROUPS["Rigging"].index("Rope_Running")
        for s, sag in ((-1, 0.0), (1, 0.7)):
            t = 0.15
            p = hull_pt(t, rail(t))
            rope(mr, clew, V((s * (p.x - 0.1), p.y, p.z + 0.1)), 0.022, n=3, sag=sag, segs=6 if sag else 1)


# =================================================================== rigging


def rope(m, a, b, r, n=5, sag=0.0, segs=1):
    a, b = V(a), V(b)
    if segs <= 1 or sag == 0:
        tube(m, [a, b], r, n=n, cap=False)
        return
    pts = [a.lerp(b, k / segs) - V((0, 0, sag * math.sin(math.pi * k / segs))) for k in range(segs + 1)]
    tube(m, pts, r, n=n, cap=False)


def build_rigging(masts, bs):
    m = G["Rigging"]
    ST, RU = GROUPS["Rigging"].index("Rope_Standing"), GROUPS["Rigging"].index("Rope_Running")
    lvl = D["rigging"]
    rn = D["rope_n"]
    for name, M in masts.items():
        s, at, tm = M["s"], M["at"], M["tm_off"]
        head = at(M["top"] - 0.25)
        top_c = at(M["top"])
        L, W = 2.3 * s, 3.3 * s

        def shrouds(mm, M=M, head=head, top_c=top_c, L=L, W=W, name=name, at=at, tm=tm, s=s):
            mm.mat = ST
            ends = SHROUD_ENDS[name]
            if lvl == "low":
                ends = [ends[0], ends[-1]]
            lines = []
            for k, e in enumerate(ends):
                tp = head + V((0.3 * s, lerp(-0.25, 0.25, k / max(1, len(ends) - 1)), 0))
                rope(mm, e, tp, 0.045, n=rn if lvl != "low" else 3)
                lines.append((e, tp))
            if lvl == "low":
                return
            if lvl == "full":
                zb, zt = lines[0][0].z + 0.5, head.z - 1.3
                z = zb
                while z < zt:
                    tube(mm, [a.lerp(b, (z - a.z) / (b.z - a.z)) for (a, b) in lines], 0.017, n=3, cap=False)
                    z += 0.42
                for k in range(3):
                    dy = lerp(-0.35 * L, 0.35 * L, k / 2)
                    rope(mm, top_c + V((W / 2 - 0.15, dy, -0.05)), at(M["top"] - 2.0) + V((0.3 * s, dy * 0.3, 0)), 0.03, n=4)
            th = at(M["xtrees"] - 0.25, tm)
            tl = []
            for k in range(3 if lvl == "full" else 2):
                dy = lerp(-0.3 * L, 0.38 * L, k / (2 if lvl == "full" else 1))
                a = top_c + V((W / 2 - 0.12, dy, 0.07))
                b = th + V((0.2 * s, 0, 0))
                rope(mm, a, b, 0.032, n=4 if lvl == "full" else 3)
                tl.append((a, b))
            if lvl == "full":
                z = tl[0][0].z + 0.4
                while z < th.z - 1.0:
                    tube(mm, [a.lerp(b, (z - a.z) / (b.z - a.z)) for (a, b) in tl], 0.014, n=3, cap=False)
                    z += 0.42
                if M["tgallant"]:
                    gh = at(M["tg"][1] - 0.3, M["tg_off"])
                    xt = at(M["xtrees"], tm)
                    for dy in (-0.3 * s, 0.3 * s):
                        rope(mm, xt + V((1.1 * s, dy, 0.06)), gh + V((0.12 * s, 0, 0)), 0.022, n=3)
            ca = M["chan_aft"] + V((0, 0.3, 0.2))
            rope(mm, th + V((0.2 * s, 0.1, 0)), ca, 0.035, n=4 if lvl == "full" else 3)
            if M["tgallant"] and lvl == "full":
                rope(mm, at(M["tg"][1] - 0.3, M["tg_off"]) + V((0.1 * s, 0, 0)), ca + V((0, 0.5, 0)), 0.026, n=4)
        sym(m, shrouds)
        if lvl == "low":
            continue

        def running(mm, sd, M=M, name=name, at=at):
            """Lifts, footropes, braces, sheets and tacks on one side (sd = +1 starboard, -1 port)."""
            mm.mat = RU
            Y = M["yards"]

            def arm(Yd, f):
                return Yd["c"] + Yd["D"] * (sd * Yd["half"] * f)

            def rail_pt(t, dz):
                p = hull_pt(t, rail(t))
                return V((sd * p.x, p.y, p.z + dz))
            if lvl == "full":
                lift_to = {"course": at(M["lower"]), "topsail": at(M["topmast"][1], M["tm_off"])}
                if "tg" in Y:
                    lift_to["tg"] = at(M["tg"][1], M["tg_off"])
                for yname, Yd in Y.items():
                    rope(mm, arm(Yd, 0.95), lift_to[yname] + V((0.15 * sd, 0.1, 0)), 0.022, n=3)
                    a = arm(Yd, 0.93) - Yd["F"] * 0.25 - V((0, 0, 0.15))
                    b = Yd["c"] + Yd["D"] * (sd * 0.6) - Yd["F"] * 0.25 - V((0, 0, 0.15))
                    rope(mm, a, b, 0.022, n=3, sag=0.75, segs=6)
            if name == "main":
                rope(mm, arm(Y["course"], 0.97), rail_pt(0.86, 0.15), 0.022, n=3)
                if lvl == "full":
                    rope(mm, arm(Y["topsail"], 0.97), masts["mizzen"]["at"](masts["mizzen"]["top"] + 0.3), 0.02, n=3)
                    rope(mm, arm(Y["tg"], 0.97), masts["mizzen"]["at"](masts["mizzen"]["xtrees"], masts["mizzen"]["tm_off"]), 0.018, n=3)
            elif name == "fore":
                rope(mm, arm(Y["course"], 0.97), rail_pt(0.36, 0.15), 0.022, n=3)
                if lvl == "full":
                    rope(mm, arm(Y["topsail"], 0.97), masts["main"]["at"](masts["main"]["top"] + 0.3), 0.02, n=3)
                    rope(mm, arm(Y["tg"], 0.97), masts["main"]["at"](masts["main"]["xtrees"], masts["main"]["tm_off"]), 0.018, n=3)
            else:
                rope(mm, arm(Y["course"], 0.97), rail_pt(0.97, 0.1), 0.02, n=3)
                if lvl == "full":
                    rope(mm, arm(Y["topsail"], 0.97), rail_pt(0.99, 0.1), 0.018, n=3)
            clew = M["clews"][1] if sd > 0 else M["clews"][0]
            ts = {"fore": (0.33, 0.06), "main": (0.6, 0.3), "mizzen": (0.9, 0.7)}[name]
            rope(mm, clew, rail_pt(ts[0], 0.1), 0.022, n=3)
            if lvl == "full":
                rope(mm, clew, rail_pt(ts[1], 0.1), 0.022, n=3)
        for sd in (1, -1):
            running(m, sd)

    # stays along the centre line
    m.mat = ST
    F, Mn, Z = masts["fore"], masts["main"], masts["mizzen"]

    def mh(M, h, off=0.0):
        return M["at"](h, off)
    sn = rn if lvl != "low" else 3
    rope(m, mh(F, F["top"] - 0.3), bs["heel"] + bs["d"] * 4.0 + bs["up"] * 0.28, 0.065, n=sn + 1 if lvl == "full" else sn)
    rope(m, mh(F, F["xtrees"] - 0.2, F["tm_off"]), bs["tip"] + bs["up"] * 0.3, 0.045, n=sn)
    rope(m, mh(F, F["xtrees"] - 0.2, F["tm_off"]), bs["jmid"] + bs["up"] * 0.12, 0.035, n=sn)
    rope(m, mh(Mn, Mn["top"] - 0.3), V((0, F["y"] + 0.9, DECK_MAIN + 0.4)), 0.065, n=sn + 1 if lvl == "full" else sn)
    rope(m, mh(Z, Z["top"] - 0.3), mh(Mn, 2.2), 0.05, n=sn)
    if lvl == "low":
        rope(m, mh(Mn, Mn["xtrees"] - 0.2, Mn["tm_off"]), mh(F, F["top"] + 0.1), 0.045, n=3)
        return
    rope(m, mh(F, F["tg"][1] - 0.3, F["tg_off"]), bs["jtip"], 0.03, n=4)
    rope(m, mh(Mn, Mn["xtrees"] - 0.2, Mn["tm_off"]), mh(F, F["top"] + 0.1), 0.045, n=sn)
    rope(m, mh(Mn, Mn["tg"][1] - 0.3, Mn["tg_off"]), mh(F, F["xtrees"], F["tm_off"]), 0.03, n=4)
    rope(m, mh(Z, Z["xtrees"] - 0.2, Z["tm_off"]), mh(Mn, Mn["top"] + 0.1), 0.035, n=4)
    rope(m, bs["heel"] + bs["d"] * 4.5, V((0, stem_y(1.0) - 0.2, 1.0)), 0.055, n=sn)
    if lvl == "full":
        rope(m, bs["ds"], bs["jtip"], 0.03, n=4)
        rope(m, bs["ds"], bs["tip"], 0.035, n=4)
        rope(m, bs["ds"], V((0, stem_y(2.0) - 0.15, 2.0)), 0.035, n=4)

        def bowshrouds(mm):
            mm.mat = ST
            rope(mm, bs["heel"] + bs["d"] * 5.0, hull_pt(0.03, 2.4) + plan_normal(0.03, 2.4) * 0.05, 0.04, n=4)
        sym(m, bowshrouds)


# =================================================================== deck fittings


def build_fittings(masts):
    lvl = D["fittings"]
    if lvl == "none":
        return
    full = lvl == "full"
    bev = 0.02 if full else 0.0
    mw = use("Fittings", "Fitting_Wood")
    e = inner_pt(T_QD, DECK_QD)
    yb = e.y + 0.08
    beam(mw, (-e.x, yb, DECK_QD + 0.95), (e.x, yb, DECK_QD + 0.95), 0.16, 0.1, bev)
    if full:
        beam(mw, (-e.x, yb, DECK_QD + 0.12), (e.x, yb, DECK_QD + 0.12), 0.14, 0.08, 0.02)
        bal = [(0.06, 0.0), (0.06, 0.08), (0.035, 0.12), (0.05, 0.32), (0.072, 0.47), (0.04, 0.66), (0.05, 0.78), (0.06, 0.84)]
        x = -e.x + 0.25
        while x < e.x - 0.2:
            if not (e.x - 1.25 < abs(x) < e.x - 0.25):
                lathe(mw, (x, yb, DECK_QD + 0.06), bal, n=6, caps=False)
            x += 0.36
    else:
        for k in range(5):
            xx = lerp(-e.x + 0.3, e.x - 0.3, k / 4)
            box(mw, (xx, yb, DECK_QD + 0.47), (0.1, 0.1, 0.94))
    for s in (-1, 1):
        cx = s * (e.x - 0.75)
        for k in range(4 if full else 2):
            frac = (k + 1) / (4 if full else 2)
            box(mw, (cx, yb - 1.28 * (1 - frac) - 0.32, DECK_MAIN + 1.0 * frac), (0.7, 0.26, 0.05), bevel=0.012 if full else 0.0)
        if full:
            for sx in (-0.38, 0.38):
                beam(mw, (cx + sx, yb - 1.45, DECK_MAIN), (cx + sx, yb - 0.05, DECK_QD + 0.05), 0.06, 0.2, 0.015)
    e2 = inner_pt(T_FC, DECK_FC)
    yf = e2.y - 0.08
    beam(mw, (-e2.x, yf, DECK_FC + 0.9), (e2.x, yf, DECK_FC + 0.9), 0.15, 0.1, bev)
    for k in range(7 if full else 3):
        xx = lerp(-e2.x + 0.15, e2.x - 0.15, k / (6 if full else 2))
        box(mw, (xx, yf, DECK_FC + 0.45), (0.1, 0.1, 0.9), bevel=0.015 if full else 0.0)
    if full:
        for s in (-1, 1):
            cx = s * (e2.x - 0.7)
            for k in range(3):
                box(mw, (cx, yf + 0.3 * (3 - k), DECK_MAIN + 0.2 * (k + 1)), (0.6, 0.24, 0.05), bevel=0.012)

    for name in ("fore", "main", "mizzen"):
        M = masts[name]
        y, dz = M["y"], M["deck"]
        if name != "mizzen":
            for (px, py) in ((-0.75, y - 0.55), (0.75, y - 0.55), (-0.75, y + 0.55), (0.75, y + 0.55)):
                box(mw, (px, py, dz + 0.4), (0.12, 0.12, 0.8), bevel=0.015 if full else 0.0)
            for py in (y - 0.55, y + 0.55):
                beam(mw, (-0.9, py, dz + 0.78), (0.9, py, dz + 0.78), 0.14, 0.08, 0.015 if full else 0.0)
                if full:
                    for k in range(5):
                        xx = lerp(-0.7, 0.7, k / 4)
                        tube(mw, [V((xx, py, dz + 0.7)), V((xx, py, dz + 1.0))], 0.022, n=4, cap=False)
        if full:
            def pinrail(mm, y=y, dz=dz):
                t = t_for_y(y + 0.6, dz + 0.75)
                p = inner_pt(t, dz + 0.75)
                beam(mm, (p.x - 0.1, y - 0.6, dz + 0.75), (p.x - 0.1, y + 1.6, dz + 0.75), 0.18, 0.08, 0.015)
                for k in range(6):
                    yy = lerp(y - 0.4, y + 1.4, k / 5)
                    tube(mm, [V((p.x - 0.12, yy, dz + 0.68)), V((p.x - 0.12, yy, dz + 0.97))], 0.02, n=4, cap=False)
            sym(mw, pinrail)

    hy, hz = 1.75, deck_z(0.5) + 0.12
    for (a, b) in (((-0.95, hy - 0.8), (0.95, hy - 0.8)), ((-0.95, hy + 0.8), (0.95, hy + 0.8)),
                   ((-0.95, hy - 0.8), (-0.95, hy + 0.8)), ((0.95, hy - 0.8), (0.95, hy + 0.8))):
        beam(mw, (a[0], a[1], hz + 0.15), (b[0], b[1], hz + 0.15), 0.16, 0.3, 0.025 if full else 0.0)
    for k in range(7 if full else 3):
        xx = lerp(-0.75, 0.75, k / (6 if full else 2))
        beam(mw, (xx, hy - 0.72, hz + 0.25), (xx, hy + 0.72, hz + 0.25), 0.05, 0.05, 0.0)
    if full:
        for k in range(6):
            yy = lerp(hy - 0.6, hy + 0.6, k / 5)
            beam(mw, (-0.85, yy, hz + 0.27), (0.85, yy, hz + 0.27), 0.05, 0.03, 0.0)

    cz = deck_z(0.55) + 0.1
    cy = 3.9
    lathe(mw, (0, cy, cz), [(0.56, 0.0), (0.56, 0.09), (0.40, 0.13), (0.30, 0.18), (0.30, 0.6), (0.36, 0.64),
                            (0.52, 0.67), (0.52, 0.88), (0.38, 0.92), (0.0, 0.95)], n=14 if full else 8)
    if full:
        for k in range(8):
            a = 2 * math.pi * k / 8
            box(mw, (0.33 * math.cos(a), cy + 0.33 * math.sin(a), cz + 0.39), (0.08, 0.08, 0.42), Matrix.Rotation(a, 3, 'Z'), 0.012)

    sy = 8.3
    box(mw, (0, sy, DECK_QD + 0.28), (1.3, 1.1, 0.36), bevel=0.03 if full else 0.0)
    mg = use("Windows", "Glass")
    for s in (-1, 1):
        a = V((s * 0.6, sy - 0.5, DECK_QD + 0.46))
        b = V((0, sy - 0.5, DECK_QD + 0.8))
        q = [mg.add(a), mg.add(a + V((0, 1.0, 0))), mg.add(b + V((0, 1.0, 0))), mg.add(b)]
        mg.face(q, along=(s * 0.7, 0, 1), uv=[(0, 0), (1, 0), (1, 0.5), (0, 0.5)])
        if full:
            mw2 = use("Fittings", "Fitting_Wood")
            for k in range(3):
                f = (k + 1) / 4
                beam(mw2, a + V((0, f, 0)), b + V((0, f, 0)), 0.04, 0.04, 0.0)
    mw = use("Fittings", "Fitting_Wood")
    if full:
        beam(mw, (0, sy - 0.52, DECK_QD + 0.82), (0, sy + 0.52, DECK_QD + 0.82), 0.07, 0.07, 0.01)
        for s in (-1, 1):
            for yy in (sy - 0.52, sy + 0.52):
                beam(mw, (s * 0.62, yy, DECK_QD + 0.46), (0, yy, DECK_QD + 0.81), 0.06, 0.06, 0.01)

    box(mw, (0, 9.35, DECK_QD + 0.45), (0.5, 0.5, 0.9), bevel=0.04 if full else 0.0)
    mb = use("Fittings", "Brass")
    lathe(mb, (0, 9.35, DECK_QD + 0.9), [(0.2, 0.0), (0.22, 0.06), (0.19, 0.2), (0.1, 0.28), (0.0, 0.3)], n=12 if full else 6)
    mw = use("Fittings", "Fitting_Wood")
    wz = DECK_QD + 1.05
    for yy in (10.1, 10.9):
        box(mw, (0, yy, DECK_QD + 0.55), (0.16, 0.16, 1.1), bevel=0.025 if full else 0.0)
    tube(mw, [V((0, 10.0, wz)), V((0, 11.0, wz))], 0.05, n=8 if full else 4)
    if full:
        lathe(mw, (0, 10.25, wz), [(0.0, 0.0), (0.22, 0.0), (0.24, 0.1), (0.24, 0.5), (0.22, 0.6), (0.0, 0.6)], n=12, axis=(0, 1, 0))
    nr = 24 if full else 12
    rim = [V((0.68 * math.cos(2 * math.pi * k / nr), 11.05, wz + 0.68 * math.sin(2 * math.pi * k / nr))) for k in range(nr)]
    tube(mw, rim, 0.05, n=5 if full else 3, loop=True)
    if full:
        rim2 = [V((0.48 * math.cos(2 * math.pi * k / 20), 11.05, wz + 0.48 * math.sin(2 * math.pi * k / 20))) for k in range(20)]
        tube(mw, rim2, 0.03, n=4, loop=True)
        lathe(mw, (0, 10.95, wz), [(0.0, 0.0), (0.13, 0.0), (0.15, 0.1), (0.13, 0.2), (0.0, 0.2)], n=10, axis=(0, 1, 0))
    for k in range(8 if full else 4):
        a = 2 * math.pi * k / (8 if full else 4) + math.pi / 8
        d = V((math.cos(a), 0, math.sin(a)))
        c0 = V((0, 11.05, wz))
        if full:
            tube(mw, [c0 + d * 0.12, c0 + d * 0.7, c0 + d * 0.82, c0 + d * 0.94], [0.035, 0.03, 0.04, 0.03], n=5)
        else:
            tube(mw, [c0, c0 + d * 0.9], 0.035, n=3)

    if full:
        barrel = [(0.0, 0.0), (0.29, 0.0), (0.30, 0.03), (0.32, 0.1), (0.335, 0.12), (0.34, 0.3), (0.355, 0.5),
                  (0.34, 0.7), (0.335, 0.88), (0.32, 0.9), (0.30, 0.97), (0.29, 1.0), (0.0, 1.0)]
        for (bx, by) in ((2.2, 4.6), (2.45, 3.9), (2.05, 3.3)):
            lathe(mw, (bx, by, deck_z(0.55) + 0.08), barrel, n=10, caps=False)
        box(mw, (-2.2, 4.3, deck_z(0.55) + 0.45), (0.9, 0.8, 0.75), Matrix.Rotation(0.15, 3, 'Z'), 0.04)
        box(mw, (-2.15, 4.25, deck_z(0.55) + 1.08), (0.65, 0.6, 0.5), Matrix.Rotation(-0.1, 3, 'Z'), 0.035)
        mb = use("Fittings", "Brass")
        mi = use("Ironwork", "Iron")
        for t in (0.1, 0.9):
            H = rail(t)
            p = hull_pt(t, H)
            n = plan_normal(t, H)
            for s in (1, -1):
                base = V((s * (p.x - 0.06), p.y, H + 0.09))
                nn = V((s * n.x, n.y, 0)).normalized()
                side = nn.cross(V((0, 0, 1)))
                tube(mi, [base, base + V((0, 0, 0.32))], 0.04, n=5)
                tube(mi, [base + V((0, 0, 0.44)) - side * 0.12, base + V((0, 0, 0.32)) - side * 0.12,
                          base + V((0, 0, 0.32)) + side * 0.12, base + V((0, 0, 0.44)) + side * 0.12], 0.025, n=4)
                gb = base + V((0, 0, 0.44)) - nn * 0.35
                lathe(mb, gb, [(0.0, 0.0), (0.05, 0.0), (0.075, 0.05), (0.075, 0.25), (0.06, 0.3), (0.055, 0.85),
                               (0.065, 0.9), (0.065, 0.97), (0.04, 0.98), (0.0, 0.98)], n=8, axis=nn)

    if D["boat"] != "none":
        build_boat(V((0, -4.45, DECK_MAIN + 0.62)), simple=D["boat"] != "full")
        mw = use("Fittings", "Fitting_Wood")
        for yy in (-5.7, -3.2):
            beam(mw, (-0.9, yy, DECK_MAIN + 0.35), (0.9, yy, DECK_MAIN + 0.35), 0.18, 0.18, bev)
            for s in (-1, 1):
                box(mw, (s * 0.55, yy, DECK_MAIN + 0.55), (0.14, 0.16, 0.4), bevel=bev)


def build_boat(o, simple=False):
    m = use("Boat", "Boat_Wood")
    L, Bh, Dp = 5.2, 0.82, 0.62
    nt, nr = (22, 7) if not simple else (10, 4)

    def bp(t, v, inner=0.0):
        half = Bh * math.sin(math.pi * t) ** 0.6
        sheer = Dp + 0.2 * (2 * t - 1) ** 2
        z = sheer * (v ** 0.9)
        sec = (1 - (1 - v) ** 2.3) ** (1 / 2.3)
        x = max(0.02, half * sec - inner)
        return o + V((x, lerp(-L / 2, L / 2, t), z + inner * 0.8))
    for inner, mode in ((0.0, 'away'), (0.045, 'toward')):
        def shell(mm, inner=inner, mode=mode):
            rows = [[bp(i / (nt - 1), r / (nr - 1), inner) for r in range(nr)] for i in range(nt)]
            uvs = [[(p.y, p.z * 1.3) for p in row] for row in rows]
            grid(mm, rows, lambda i, j: o + V((0, (i / (nt - 1) - 0.5) * L * 0.6, 0.9)), mode=mode, uvs=uvs)
        sym(m, shell)

    def gunwale(mm):
        rows = [[bp(i / (nt - 1), 1.0) + V((0, 0, 0.03)), bp(i / (nt - 1), 1.0, 0.045) + V((0, 0, 0.03))] for i in range(nt)]
        grid(mm, rows, (0, 0, 1), mode='along', uvs=[[(p.y, p.x) for p in row] for row in rows])
        if not simple:
            tube(mm, [bp(i / (nt - 1), 1.0) + V((0.02, 0, 0.0)) for i in range(1, nt - 1)], 0.035, n=4)
    sym(m, gunwale)
    if not simple:
        for t in (0.3, 0.5, 0.7):
            w = bp(t, 0.78, 0.045).x
            box(m, o + V((0, lerp(-L / 2, L / 2, t), 0.48)), (2 * w, 0.22, 0.05), bevel=0.01)
        for x in (-0.25, 0.25):
            tube(m, [o + V((x, -1.9, 0.56)), o + V((x * 0.6, 1.8, 0.6))], 0.035, n=5)


# =================================================================== cosmetics (defaults) and the captain pennant


def pennant(m, root, length, hoist, tip, fork=0.0, n=14):
    """A cloth streamer flying forward (-Y) and a little to port from `root`, waving and drooping towards its tip.
    With fork > 0 the last part splits into a swallow tail. UV 0..1 along the length and across the hoist."""
    def centre(u):
        return root + V((0.28 * math.sin(2.1 * math.pi * u) * u - 0.5 * u * u, -0.12 - u * length, -0.3 - 0.8 * u * u))
    top, mtop, mbot, bot = [], [], [], []
    ut, umt, umb, ub = [], [], [], []
    for k in range(n + 1):
        u = k / n
        c = centre(u)
        h = lerp(hoist, tip, u ** 0.8) / 2
        top.append(c + V((0, 0, h)))
        bot.append(c - V((0, 0, h)))
        f = (u - (1 - fork)) / fork if fork > 0 and u > 1 - fork else 0.0
        mtop.append(c + V((0, 0, h * 0.62 * f)))
        mbot.append(c - V((0, 0, h * 0.62 * f)))
        ut.append((u, 1.0))
        umt.append((u, 0.5 + 0.31 * f))
        umb.append((u, 0.5 - 0.31 * f))
        ub.append((u, 0.0))
    grid(m, [top, mtop], (1, 0, 0), mode='along', uvs=[ut, umt], norm=True)
    grid(m, [mbot, bot], (1, 0, 0), mode='along', uvs=[umb, ub], norm=True)


def build_cosmetics(masts):
    if D["lantern"] != "none":
        m = use("Cosmetic_Lantern", "Brass")
        p, rot, _ = ATTACH["ATT_Lantern_Stern"]
        full = D["lantern"] == "full"
        lathe(m, p, [(0.0, 0.0), (0.06, 0.0), (0.06, 0.35)], n=6, caps=False)
        b = p + V((0, 0, 0.35))
        lathe(m, b, [(0.0, 0.0), (0.22, 0.0), (0.24, 0.05), (0.2, 0.08)], n=6, caps=False)
        if full:
            for k in range(6):
                a = 2 * math.pi * k / 6
                tube(m, [b + V((0.19 * math.cos(a), 0.19 * math.sin(a), 0.07)), b + V((0.19 * math.cos(a), 0.19 * math.sin(a), 0.58))], 0.018, n=4)
        lathe(m, b + V((0, 0, 0.56)), [(0.24, 0.0), (0.25, 0.04), (0.12, 0.2), (0.05, 0.28), (0.0, 0.3)], n=6, caps=True)
        if full:
            tube(m, [b + V((0.07 * math.cos(2 * math.pi * k / 8), 0, 0.92 + 0.07 * math.sin(2 * math.pi * k / 8))) for k in range(8)], 0.015, n=4, loop=True)
        m.mat = 1
        lathe(m, b + V((0, 0, 0.07)), [(0.18, 0.0), (0.18, 0.5)], n=6, caps=True)

    mb = use("Cosmetic_Banner", "Banner")
    tr = masts["main"]["truck"]
    ATTACH["ATT_Banner"] = (tr + V((0, 0, -0.1)), (0, 0, 0), "banner")
    pennant(mb, tr, 5.2, 0.6, 0.05, n=max(4, D["pennant_n"] - 4))
    mc = use("Captain_Pennant", "Captain_Colour")
    ft = masts["fore"]["truck"]
    ATTACH["ATT_CaptainPennant"] = (ft + V((0, 0, -0.1)), (0, 0, 0), "captain_colour")
    pennant(mc, ft, 7.6, 1.1, 0.55, fork=0.24, n=D["pennant_n"])


# =================================================================== Blender materials and objects


def texture_node(nt, name, data):
    path = os.path.join(TEXDIR, name + ".png")
    img = bpy.data.images.get(name + ".png") or bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = 'Non-Color' if data else 'sRGB'
    n = nt.nodes.new("ShaderNodeTexImage")
    n.image = img
    n.interpolation = 'Smart'
    return n


def make_material(name, texset, tint=None):
    """Principled BSDF fed by the texture set (albedo, normal, roughness, metalness)."""
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], out.inputs["Surface"])
    alb, nrm, rgh, met = texset
    if os.path.exists(os.path.join(TEXDIR, alb + ".png")):
        a = texture_node(nt, alb, False)
        col = a.outputs["Color"]
        if tint is not None:
            mix = nt.nodes.new("ShaderNodeMix")
            mix.data_type = 'RGBA'
            mix.blend_type = 'MULTIPLY'
            mix.inputs[0].default_value = 1.0
            nt.links.new(col, mix.inputs[6])
            rgb = nt.nodes.new("ShaderNodeRGB")
            rgb.name = "CaptainTint"
            rgb.outputs[0].default_value = tint
            nt.links.new(rgb.outputs[0], mix.inputs[7])
            col = mix.outputs[2]
        nt.links.new(col, bsdf.inputs["Base Color"])
    if nrm and os.path.exists(os.path.join(TEXDIR, nrm + ".png")):
        t = texture_node(nt, nrm, True)
        nm = nt.nodes.new("ShaderNodeNormalMap")
        nm.space = 'TANGENT'
        nm.uv_map = "UVMap"
        nt.links.new(t.outputs["Color"], nm.inputs["Color"])
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    if rgh and os.path.exists(os.path.join(TEXDIR, rgh + ".png")):
        t = texture_node(nt, rgh, True)
        nt.links.new(t.outputs["Color"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.75
    if met and os.path.exists(os.path.join(TEXDIR, met + ".png")):
        t = texture_node(nt, met, True)
        nt.links.new(t.outputs["Color"], bsdf.inputs["Metallic"])
    else:
        bsdf.inputs["Metallic"].default_value = 0.0
    mat["textures"] = ", ".join(x for x in texset if x)
    return mat


def make_all_materials():
    mats = {}
    for name, ts in TEXSETS.items():
        mats[name] = make_material(name, ts, tint=(0.84, 0.37, 0.0, 1.0) if name == "Captain_Colour" else None)
    # cosmetic variants, kept in the file (fake user) for swapping
    for key in SAIL_VARIANTS:
        mm = make_material("Sail." + key, ("sail_%s_albedo" % key, "sail_%s_normal" % key, "sail_rough", None))
        mm.use_fake_user = True
        mm["cosmetic"] = "sails-" + key
    for key, (pl, bot, tr) in HULL_VARIANTS.items():
        pl_n = "planks_blue_normal" if pl == "planks_blue" else "planks_tarred_normal"
        sets = {
            "Hull_Planks": (pl + "_albedo", pl_n, pl + "_rough", None),
            "Hull_Bottom": (("copper_albedo", "copper_normal", "copper_rough", "copper_metal") if bot == "copper"
                            else (bot + "_albedo", "planks_tarred_normal", bot + "_rough", None)),
            "Trim": (tr + "_albedo", "trim_tarred_normal", tr + "_rough", None),
        }
        for slot, ts in sets.items():
            mm = make_material(slot + "." + key, ts)
            mm.use_fake_user = True
            mm["cosmetic"] = "hull-" + key
    return mats


def make_object(name, mesh, mats, coll, parent, smooth_deg=38.0):
    me = bpy.data.meshes.new(name)
    me.from_pydata(mesh.v, [], mesh.f)
    for mn in mats:
        me.materials.append(bpy.data.materials[mn])
    me.polygons.foreach_set("material_index", mesh.fm)
    # UVs: metres -> texture repeats per material; faces without UVs get a world box mapping
    flat = []
    for fi, f in enumerate(mesh.f):
        uv = mesh.uv[fi]
        if uv is None:
            uv = box_uv([mesh.v[i] for i in f])
        tile = TILE.get(mats[mesh.fm[fi]])
        if mesh.un[fi] or tile is None:
            flat += [c for p in uv for c in p]
        else:
            flat += [c / tile for p in uv for c in p]
    me.uv_layers.new(name="UVMap")
    me.uv_layers[0].data.foreach_set("uv", flat)
    me.validate(clean_customdata=False)
    me.update()
    try:
        me.shade_smooth()
        me.set_sharp_from_angle(angle=math.radians(smooth_deg))
    except AttributeError:
        for p in me.polygons:
            p.use_smooth = True
    ob = bpy.data.objects.new(name, me)
    coll.objects.link(ob)
    ob.parent = parent
    return ob


def build_lod(lod):
    D.clear()
    D.update(LODS[lod])
    reset()
    masts = mast_spec()
    tip = build_hull()
    build_decks()
    build_stern_windows()
    build_masts(masts)
    build_channels(masts)
    build_catheads()
    build_head_rails(tip)
    bs = build_bowsprit()
    build_sails(masts)
    build_jib(masts, bs)
    build_rigging(masts, bs)
    build_fittings(masts)
    build_cosmetics(masts)
    return G


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    make_all_materials()
    root_coll = bpy.data.collections.new("TidewrightShip")
    scene.collection.children.link(root_coll)
    root = bpy.data.objects.new("Ship", None)
    root.empty_display_type = 'ARROWS'
    root_coll.objects.link(root)
    root["source"] = "prototypes/blender-ship/build_ship.py"
    root["units"] = "metres, waterline z=0, bow -Y"
    attach_coll = bpy.data.collections.new("Attach")
    root_coll.children.link(attach_coll)
    report = []
    for lod in (0, 1, 2):
        coll = bpy.data.collections.new("LOD%d" % lod)
        root_coll.children.link(coll)
        groups = build_lod(lod)
        total = 0
        parts = []
        for name, mats in GROUPS.items():
            mesh = groups[name]
            if not mesh.f:
                continue
            make_object("%s_LOD%d" % (name, lod), mesh, mats, coll, root)
            total += mesh.tris()
            parts.append("%s %d" % (name, mesh.tris()))
        report.append("LOD%d %d tris (%s)" % (lod, total, ", ".join(parts)))
        if lod > 0:
            coll.hide_viewport = True
            coll.hide_render = True
        if lod == 0:
            for an, (loc, rot, slot) in ATTACH.items():
                e = bpy.data.objects.new(an, None)
                e.empty_display_type = 'SINGLE_ARROW' if slot != "banner" else 'PLAIN_AXES'
                e.empty_display_size = 0.6
                e.location = loc
                e.rotation_euler = rot
                e["slot"] = slot
                attach_coll.objects.link(e)
                e.parent = root
    for line in report:
        print("SHIP_REPORT", line)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
    print("SAVED", OUT)


main()
