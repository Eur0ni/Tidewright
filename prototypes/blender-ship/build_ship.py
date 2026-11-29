"""Tidewright: the main sailing ship, geometry only (Phase 2 checkpoint, no textures yet).

Run headless:  blender -b --factory-startup --python build_ship.py -- <out.blend>
Units: metres. Waterline at z = 0, bow towards -Y, starboard = +X. Origin = midship on the waterline.

One ship for every cosmetic: sails, hull paint, figurehead, lanterns and banner swap through
material slots and the ATT_* attachment empties; the proportions never change.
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
from shipkit import V, Matrix, Mesh, clamp, lerp, smooth, frame, sym, box, beam, tube, lathe, slab, prism, grid, bezier

ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGV[0] if ARGV else os.path.join(HERE, "tidewright_ship.blend")

# =================================================================== hull lines
BMAX = 3.6        # half beam (7.2 m beam)
ZMB = 0.7         # height of the widest point
ZC = 0.25         # the paint line between bottom and topsides (copper bottom cosmetic)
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


def plan_half(t, z, H, D):
    zf = clamp((z + D) / (H + D))
    if t <= TM:
        q = t / TM
        w = (1 - (1 - q) ** 2) ** (0.95 - 0.42 * zf)
        return KEEL_HALF + (BMAX - KEEL_HALF) * w
    r = (t - TM) / (1 - TM)
    w = (1 - r ** 2.1) ** (0.85 - 0.3 * zf)
    sh = stern_half(z)
    return sh + (BMAX - sh) * w


def section(t, z, H, D):
    full = math.sin(math.pi * clamp(t * 0.9 + 0.05))
    if z < ZMB:
        d = clamp((z + D) / (ZMB + D))
        p = 1.25 + 1.5 * full ** 1.5
        return (1 - (1 - d) ** p) ** (1 / p)
    u = clamp((z - ZMB) / max(0.01, H - ZMB))
    return 1 - 0.09 * u * u


def hull_pt(t, z):
    H, D = rail(t), draft(t)
    x = max(KEEL_HALF, plan_half(t, z, H, D) * section(t, z, H, D))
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


NT, NA, NB1, NB2 = 56, 8, 5, 9
NB = NB1 + NB2


def t_col(i, n=NT):
    u = i / (n - 1)
    return 0.55 * u + 0.45 * (0.5 - 0.5 * math.cos(math.pi * u))


def z_row(t, r):
    """Rows: keel -> paint line (NA rows), paint line -> transom bottom (NB1), transom bottom -> rail (NB2)."""
    if r < NA:
        return lerp(-draft(t), ZC, r / (NA - 1))
    r -= NA - 1
    zt = ZTB + 0.2
    if r <= NB1:
        return lerp(ZC, zt, (r / NB1) ** 0.9)
    return lerp(zt, rail(t), (r - NB1) / NB2)


# =================================================================== groups (one object each)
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
G = {k: Mesh() for k in GROUPS}
COLORS = {
    "Hull_Bottom": (0.18, 0.13, 0.09), "Hull_Planks": (0.24, 0.17, 0.11), "Trim": (0.32, 0.23, 0.14),
    "Bulwark_Inner": (0.36, 0.17, 0.10), "Deck": (0.55, 0.45, 0.32), "Glass": (0.05, 0.06, 0.07),
    "Spar_Wood": (0.45, 0.33, 0.20), "Spar_Dark": (0.12, 0.10, 0.08), "Rope_Standing": (0.08, 0.07, 0.06),
    "Rope_Running": (0.52, 0.42, 0.28), "Deadeye": (0.20, 0.14, 0.09), "Iron": (0.10, 0.10, 0.10),
    "Fitting_Wood": (0.40, 0.29, 0.18), "Brass": (0.62, 0.46, 0.20), "Boat_Wood": (0.42, 0.31, 0.19),
    "Sail": (0.82, 0.76, 0.62), "Lantern_Glass": (0.95, 0.75, 0.40), "Banner": (0.55, 0.12, 0.10),
    "Captain_Colour": (0.84, 0.37, 0.0),
}
ATTACH = {}   # name -> (location, rotation_euler, slot)


def use(group, mat):
    m = G[group]
    m.mat = GROUPS[group].index(mat)
    return m


# =================================================================== hull shell, keel, stem, rudder


def build_hull():
    m = G["Hull"]
    NR = NA + NB
    S = [[None] * NR for _ in range(NT)]
    P = [[None] * NR for _ in range(NT)]
    for i in range(NT):
        t = t_col(i)
        for r in range(NR):
            p = hull_pt(t, z_row(t, r))
            S[i][r] = m.add(p)
            P[i][r] = m.add((-p.x, p.y, p.z))
    for side in (S, P):
        for i in range(NT - 1):
            for r in range(NR - 1):
                m.mat = 0 if r < NA - 1 else 1
                q = [side[i][r], side[i + 1][r], side[i + 1][r + 1], side[i][r + 1]]
                cy = sum(m.v[k][1] for k in q) / 4
                m.face(q, away=(0, cy * 0.5, 0.6))
    # the stem face, the stern (sternpost + transom) and the flat strip under the keel
    for r in range(NR - 1):
        m.mat = 0 if r < NA - 1 else 1
        m.face([S[0][r], S[0][r + 1], P[0][r + 1], P[0][r]], away=(0, 0, 0.5))
        m.face([S[-1][r], S[-1][r + 1], P[-1][r + 1], P[-1][r]], away=(0, 0, 0.5))
    m.mat = 0
    for i in range(NT - 1):
        m.face([S[i][0], S[i + 1][0], P[i + 1][0], P[i][0]], along=(0, 0, -1))

    # keel: a timber under the whole bottom
    top = [hull_pt(t_col(i), -draft(t_col(i))) for i in range(NT)]
    outline = [V((0, p.y, p.z + 0.06)) for p in top]
    outline += [V((0, p.y, p.z - 0.34)) for p in reversed(top)]
    slab(m, outline, 0.17)

    # sternpost and rudder
    zs = [lerp(-draft(1.0), ZTB + 0.45, k / 9) for k in range(10)]
    front = [V((0, stern_y(z) + 0.04, z)) for z in zs]
    aft = [V((0, stern_y(z) + 0.04 + lerp(1.15, 0.42, smooth(-3.2, 0.4, z)), z)) for z in zs]
    slab(m, front + list(reversed(aft)), 0.16)
    use("Ironwork", "Iron")
    for z in (-2.4, -1.4, -0.4, 0.5):
        y = stern_y(z) + 0.1
        box(G["Ironwork"], (0, y, z), (0.40, 0.55, 0.09), bevel=0.015)

    # stem post (cutwater) and the knee of the head that carries the figurehead
    mt = use("Hull_Trim", "Trim")
    zs = [lerp(-draft(0.0), rail(0.0) - 0.15, k / 13) for k in range(14)]
    back = [V((0, stem_y(z) + 0.02, z)) for z in zs]
    frontp = []
    for k, z in enumerate(zs):
        dz = 0.05
        ty = stem_y(z + dz) - stem_y(z - dz)
        n = V((0, -2 * dz, ty)).normalized()  # perpendicular, forward-ish
        if n.y > 0:
            n = -n
        frontp.append(back[k] + n * lerp(0.24, 0.16, k / 13))
    slab(mt, back + list(reversed(frontp)), 0.15)
    kz = [lerp(0.9, 4.05, k / 10) for k in range(11)]
    kb = [V((0, stem_y(z) + 0.02, z)) for z in kz]
    kf = [V((0, stem_y(z) - 0.22 - 1.6 * smooth(0.9, 4.05, z) ** 0.8, z)) for z in kz]
    slab(mt, kb + list(reversed(kf)), 0.18)
    tip = kf[-1]
    ATTACH["ATT_Figurehead"] = (V((0, tip.y + 0.05, tip.z - 0.15)), (math.radians(-25), 0, 0), "figurehead")
    return tip


# =================================================================== bulwarks, decks, rails


def region_cols(t0, t1):
    ts = [t0] + [t_col(i) for i in range(NT) if t0 < t_col(i) < t1] + [t1]
    return ts


def build_decks():
    m = use("Hull_Inner", "Bulwark_Inner")
    regions = [(0.0, T_FC, DECK_FC), (T_FC, T_QD, None), (T_QD, 1.0, DECK_QD)]
    for (t0, t1, dz) in regions:
        ts = region_cols(t0, t1)
        # inner bulwark (starboard, mirrored for port)

        def bulwark(mm, ts=ts, dz=dz):
            rows = []
            for k in range(5):
                row = []
                for t in ts:
                    z0 = dz if dz is not None else deck_z(t)
                    row.append(inner_pt(t, lerp(z0, rail(t), k / 4)))
                rows.append(row)
            grid(mm, rows, lambda i, j: (0, rows[i][j].y * 0.5, rows[i][j].z), mode='toward')
        sym(m, bulwark)
        # deck
        m.mat = 1
        rows = []
        for t in ts:
            z0 = dz if dz is not None else deck_z(t)
            e = inner_pt(t, z0)
            row = []
            for k in range(9):
                f = lerp(-1, 1, k / 8)
                row.append(V((e.x * f, e.y, z0 + 0.12 * (1 - f * f))))
            rows.append(row)
        grid(m, rows, (0, 0, 1), mode='along')
        m.mat = 0
    # deck breaks: forecastle front faces aft, quarterdeck front faces forward
    for (t, zlo, zhi, facing) in ((T_FC, DECK_MAIN + 0.01, DECK_FC, (0, 1, 0)), (T_QD, deck_z(T_QD), DECK_QD, (0, -1, 0))):
        rows = []
        for z in (zlo, zhi):
            e = inner_pt(t, z)
            rows.append([V((e.x * lerp(-1, 1, k / 8), e.y, z + 0.12 * (1 - lerp(-1, 1, k / 8) ** 2) * (z == zhi))) for k in range(9)])
        grid(m, rows, facing, mode='along')
    # inner face of the transom above the quarterdeck
    rows = []
    for k in range(4):
        z = lerp(DECK_QD, rail(1.0), k / 3)
        e = inner_pt(1.0, z)
        rows.append([V((e.x * lerp(-1, 1, j / 6), e.y, z)) for j in range(7)])
    grid(m, rows, (0, -1, 0), mode='along')

    # cap rail along the top of the bulwark (starboard + port), then the arched taffrail
    mt = use("Hull_Trim", "Trim")

    def caprail(mm):
        ts = [t_col(i) for i in range(NT)]
        rings = []
        for t in ts:
            H = rail(t)
            n = plan_normal(t, H)
            o = hull_pt(t, H) + n * 0.06
            ii = inner_pt(t, H) - n * 0.03
            rings.append([o + V((0, 0, -0.05)), o + V((0, 0, 0.09)), ii + V((0, 0, 0.09)), ii + V((0, 0, -0.05))])
        idx = [[mm.add(p) for p in ring] for ring in rings]
        for i in range(len(ts) - 1):
            c = sum(rings[i] + rings[i + 1], V()) / 8
            for k in range(4):
                k2 = (k + 1) % 4
                mm.face([idx[i][k], idx[i][k2], idx[i + 1][k2], idx[i + 1][k]], away=c)
        mm.face(idx[-1], along=(0, 1, 0))
        mm.face(idx[0], along=(0, -1, 0))
    sym(mt, caprail)

    xs = hull_pt(1.0, rail(1.0)).x
    zt = rail(1.0)
    arch = []
    for k in range(13):
        f = lerp(-1, 1, k / 12)
        z = zt + 0.45 * (1 - f * f) + 0.05
        arch.append(V((xs * f, stern_y(z) + 0.02, z)))
    # the taffrail board fills the arch above the transom
    rows_out = [[V((p.x, stern_y(zt) + 0.02, zt)) for p in arch], arch]
    grid(mt, rows_out, (0, 1, 0), mode='along')
    rows_in = [[V((p.x, p.y - 0.14, p.z)) for p in rows_out[0]], [V((p.x, p.y - 0.14, p.z)) for p in arch]]
    grid(mt, rows_in, (0, -1, 0), mode='along')
    tube(mt, [p + V((0, -0.06, 0.06)) for p in arch], 0.11, n=6)
    ATTACH["ATT_Lantern_Stern"] = (arch[6] + V((0, -0.06, 0.17)), (0, 0, 0), "lantern")
    ATTACH["ATT_Lantern_Port"] = (arch[1] + V((0, -0.06, 0.12)), (0, 0, 0), "lantern_twin")
    ATTACH["ATT_Lantern_Starboard"] = (arch[11] + V((0, -0.06, 0.12)), (0, 0, 0), "lantern_twin")

    # wales: thick strakes following the sheer
    def wales(mm):
        for (zf, h, th) in ((lambda t: 0.95 + 0.30 * (rail(t) - 3.4), 0.32, 0.10),
                            (lambda t: 1.85 + 0.55 * (rail(t) - 3.4), 0.24, 0.08),
                            (lambda t: rail(t) - 0.55, 0.13, 0.06)):
            prof = [(0.0, -0.5), (0.7, -0.5), (1.0, -0.2), (1.0, 0.2), (0.7, 0.5), (0.0, 0.5)]
            ts = [lerp(0.004, 0.996, t_col(j, 44)) for j in range(44)]
            rings, refs = [], []
            for t in ts:
                P, N, U = surf_frame(t, zf(t))
                rings.append([mm.add(P + N * (a * th + 0.008) + U * (b * h)) for (a, b) in prof])
                refs.append(P - N * 0.4)
            for j in range(len(ts) - 1):
                r0, r1 = rings[j], rings[j + 1]
                for k in range(len(prof) - 1):
                    mm.face([r0[k], r0[k + 1], r1[k + 1], r1[k]], away=(refs[j] + refs[j + 1]) / 2)
            mm.face(rings[0], along=(0, -1, 0))
            mm.face(rings[-1], along=(0, 1, 0))
    sym(mt, wales)

    # transom mouldings under and over the stern windows
    for z in (2.18, 3.28):
        x = hull_pt(1.0, z).x
        tube(mt, [V((-x, stern_y(z) + 0.05, z)), V((x, stern_y(z) + 0.05, z))], 0.06, n=6)
    return xs


def build_stern_windows():
    mt = use("Hull_Trim", "Trim")
    mg = use("Windows", "Glass")
    zw = 2.73
    s = (stern_y(zw + 0.01) - stern_y(zw - 0.01)) / 0.02
    R = Matrix.Rotation(-math.atan(s), 3, 'X')
    for xw in (-1.65, -0.55, 0.55, 1.65):
        c = V((xw, stern_y(zw), zw))
        out = R @ V((0, 1, 0))
        def at(dx, dz, dy=0.0):
            return c + R @ V((dx, dy, dz))
        W, Hh, b = 0.80, 0.66, 0.08
        box(mt, at(0, Hh / 2 - b / 2, 0.05), (W, 0.10, b), R)
        box(mt, at(0, -Hh / 2 + b / 2, 0.05), (W, 0.10, b), R)
        box(mt, at(W / 2 - b / 2, 0, 0.05), (b, 0.10, Hh - 2 * b), R)
        box(mt, at(-W / 2 + b / 2, 0, 0.05), (b, 0.10, Hh - 2 * b), R)
        box(mt, at(0, 0, 0.04), (0.035, 0.06, Hh - 2 * b), R)
        box(mt, at(0, 0, 0.04), (W - 2 * b, 0.06, 0.035), R)
        box(mg, at(0, 0, 0.012), (W - 2 * b, 0.02, Hh - 2 * b), R)
    # name board above the windows and a moulding under the taffrail
    zn = 3.95
    s2 = (stern_y(zn + 0.01) - stern_y(zn - 0.01)) / 0.02
    R2 = Matrix.Rotation(-math.atan(s2), 3, 'X')
    box(mt, V((0, stern_y(zn) + 0.03, zn)), (2.7, 0.08, 0.5), R2, 0.02)
    box(mt, V((0, stern_y(zn) + 0.07, zn)), (2.4, 0.04, 0.34), R2)
    z = 4.45
    x = hull_pt(1.0, z).x
    tube(mt, [V((-x, stern_y(z) + 0.05, z)), V((x, stern_y(z) + 0.05, z))], 0.05, n=6)


# =================================================================== channels, deadeyes, catheads, anchors


SHROUD_ENDS = {}   # (mast, side) -> list of upper-deadeye points (starboard; mirror for port)


def build_channels(masts):
    mt = use("Hull_Trim", "Trim")
    mr = use("Rigging", "Deadeye")
    mi = use("Ironwork", "Iron")
    for name, M in masts.items():
        y0, y1 = M["y"] - 0.9, M["y"] + 2.4 * M["s"]
        zc = rail(t_for_y(M["y"], 3.0)) - 0.5
        ta, tb = t_for_y(y0, zc), t_for_y(y1, zc)
        ts = [lerp(ta, tb, k / 6) for k in range(7)]

        def channel(mm, ts=ts, zc=zc):
            rings = []
            for t in ts:
                p = hull_pt(t, zc)
                n = plan_normal(t, zc)
                rings.append([p - n * 0.03 + V((0, 0, -0.06)), p + n * 0.72 + V((0, 0, -0.06)),
                              p + n * 0.72 + V((0, 0, 0.06)), p - n * 0.03 + V((0, 0, 0.06))])
            idx = [[mm.add(q) for q in r] for r in rings]
            for i in range(len(ts) - 1):
                c = sum(rings[i] + rings[i + 1], V()) / 8
                for k in range(4):
                    k2 = (k + 1) % 4
                    mm.face([idx[i][k], idx[i][k2], idx[i + 1][k2], idx[i + 1][k]], away=c)
            mm.face(idx[0], along=(0, -1, 0))
            mm.face(idx[-1], along=(0, 1, 0))
        sym(mt, channel)

        ends = []
        for k in range(M["shrouds"]):
            t = lerp(ta, tb, (k + 0.5) / M["shrouds"])
            p = hull_pt(t, zc)
            n = plan_normal(t, zc)
            edge = p + n * 0.66
            low = edge + V((0, 0, 0.30))
            up = edge + V((0, 0, 0.74))
            ends.append(up + V((0, 0, 0.12)))

            def deadeyes(mm, low=low, up=up, n=n, edge=edge, t=t):
                prof = [(0.12, -0.045), (0.12, 0.045)]
                mm.mat = GROUPS["Rigging"].index("Deadeye")
                lathe(mm, low, prof, n=7, axis=n)
                lathe(mm, up, prof, n=7, axis=n)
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
        SHROUD_ENDS[name] = ends
        M["zc"] = zc
        M["chan_aft"] = hull_pt(tb, zc) + plan_normal(tb, zc) * 0.6


def anchor(m_iron, m_wood, top, yaw):
    R = Matrix.Rotation(yaw, 3, 'Z')

    def P(x, y, z):
        return top + R @ V((x, y, z))
    tube(m_iron, [P(0, 0, -0.15), P(0, 0, -2.5)], [0.07, 0.085], n=6)
    tube(m_iron, [P(0, 0, 0.05), P(0.1, 0, -0.05), P(0, 0, -0.15), P(-0.1, 0, -0.05)], 0.03, n=4, loop=True)
    for s in (-1, 1):
        arm = [P(0, 0, -2.5), P(0, s * 0.45, -2.55), P(0, s * 0.8, -2.35), P(0, s * 0.98, -1.95)]
        tube(m_iron, arm, [0.085, 0.075, 0.065, 0.05], n=6)
        box(m_iron, P(0, s * 0.92, -2.0), (0.06, 0.34, 0.42), R @ Matrix.Rotation(-s * 0.45, 3, 'X'), 0.01)
    box(m_wood, P(0, 0, -0.32), (1.7, 0.16, 0.16), R, 0.03)


def build_catheads():
    mt = use("Hull_Trim", "Trim")
    t = 0.075
    z = rail(t) - 0.12
    p = hull_pt(t, z)
    n = plan_normal(t, z)
    out = (n + V((0, -0.35, 0))).normalized()
    a = p - out * 0.45
    b = p + out * 1.25

    def cat(mm):
        beam(mm, a, b, 0.32, 0.30, 0.03)
    sym(mt, cat)
    mi = use("Ironwork", "Iron")
    mw = use("Fittings", "Fitting_Wood")
    mr = G["Rigging"]
    for s in (1, -1):
        end = V((b.x * s, b.y, b.z))
        tp = end + V((0, 0, -0.55))
        yaw = math.atan2(n.y, n.x * s)   # arms along the hull side, stock sticking out
        anchor(mi, mw, tp, yaw)
        mr.mat = GROUPS["Rigging"].index("Rope_Running")
        tube(mr, [end + V((0, 0, -0.12)), tp + V((0, 0, 0.12))], 0.035, n=4, cap=False)
    # hawse holes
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
    mt = use("Hull_Trim", "Trim")

    def rails(mm):
        curves = []
        for (zk, dz, zh) in ((3.72, 0.32, 0.45), (3.05, 0.22, 1.05)):
            t = 0.035
            z = rail(t) - zh
            P = hull_pt(t, z) + plan_normal(t, z) * 0.04
            a = V((0.17, tip.y + 0.45 + (3.72 - zk) * 0.35, zk))
            ctrl = V((0.85, (a.y + P.y) / 2 - 0.25, max(zk, z) + dz))
            curves.append(bezier(a, ctrl, P, 9))
            tube(mm, curves[-1], 0.07, n=6)
        for k in (3, 6):
            tube(mm, [curves[0][k], curves[1][k]], 0.05, n=5)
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
    for name, M in masts.items():
        s = M["s"]
        ax = V((0, math.sin(math.radians(M["rake"])), math.cos(math.radians(M["rake"]))))
        base = V((0, M["y"], M["deck"] - 0.3))

        def at(h, fwd=0.0, base=base, ax=ax, s=s):
            return base + ax * (h * s + 0.3) + V((0, -fwd, 0))
        M["at"] = at
        M["ax"] = ax
        ms.mat = 0
        # lower mast with a squared masthead
        tube(ms, [at(-0.3), at(M["top"] - 0.4), at(M["top"])], [0.33 * s, 0.28 * s, 0.27 * s], n=12)
        tube(ms, [at(M["top"]), at(M["lower"])], [0.25 * s, 0.24 * s], n=4)
        # the top: trestletrees and a rounded platform
        ms.mat = 1
        L, W = 2.3 * s, 3.3 * s
        c = at(M["top"])
        poly = []
        for k in range(13):
            a = math.pi * k / 12
            poly.append(c + V(((W / 2) * math.cos(a), -0.12 * L - 0.33 * L * math.sin(a), -0.09)))
        poly += [c + V((-W / 2, 0.5 * L, -0.09)), c + V((W / 2, 0.5 * L, -0.09))]
        prism(ms, poly, 0.16)
        for dx in (-0.36 * s, 0.36 * s):
            beam(ms, c + V((dx, -0.5 * L, -0.2)), c + V((dx, 0.5 * L, -0.2)), 0.16, 0.2, 0.025)
        # cap joining the lower mast and the topmast
        tm_off = (0.27 + 0.22) * s
        capc = at(M["lower"]) + V((0, -tm_off / 2, 0.12))
        box(ms, capc, (0.62 * s, tm_off + 0.62 * s, 0.26 * s), Matrix.Rotation(math.radians(-M["rake"]), 3, 'X'), 0.03)
        # topmast
        ms.mat = 0
        t0, t1 = M["topmast"]
        tube(ms, [at(t0, tm_off), at(M["xtrees"], tm_off), at(t1, tm_off)], [0.22 * s, 0.17 * s, 0.155 * s], n=10)
        ms.mat = 1
        xc = at(M["xtrees"], tm_off)
        for dy in (-0.45 * s, 0.35 * s):
            beam(ms, xc + V((-1.15 * s, dy, 0)), xc + V((1.15 * s, dy, 0)), 0.12, 0.12, 0.02)
        for dx in (-0.22 * s, 0.22 * s):
            beam(ms, xc + V((dx, -0.75 * s, -0.12)), xc + V((dx, 0.6 * s, -0.12)), 0.12, 0.16, 0.02)
        M["tm_off"] = tm_off
        if M["tgallant"]:
            tg_off = tm_off + 0.32 * s
            box(ms, at(t1, (tm_off + tg_off) / 2) + V((0, 0, 0.1)), (0.4 * s, 0.32 * s + 0.4 * s, 0.2 * s),
                Matrix.Rotation(math.radians(-M["rake"]), 3, 'X'), 0.02)
            g0, g1, g2 = M["tg"]
            ms.mat = 0
            tube(ms, [at(g0, tg_off), at(g1, tg_off), at(g2, tg_off)], [0.13 * s, 0.09 * s, 0.06 * s], n=8)
            ms.mat = 1
            lathe(ms, at(g2, tg_off), [(0.0, 0.0), (0.17 * s, 0.0), (0.18 * s, 0.06), (0.17 * s, 0.12), (0.0, 0.12)], n=10, axis=ax, caps=False)
            M["tg_off"] = tg_off
            M["truck"] = at(g2, tg_off) + ax * 0.12
        else:
            # a short pole above the mizzen topmast
            ms.mat = 0
            tube(ms, [at(t1, tm_off), at(t1 + 1.6, tm_off)], [0.12 * s, 0.07 * s], n=8)
            M["truck"] = at(t1 + 1.6, tm_off)

        # yards (dark, tapered towards the yardarms) with slings, braced a little: port yardarms forward,
        # a touch more aloft, as on a ship running with the wind on her starboard quarter
        M["yards"] = {}
        specs = [("course", M["course"], M["course_half"] * s, 0.25 * s, 0.0, 11.0),
                 ("topsail", M["topsail"], M["topsail_half"] * s, 0.19 * s, tm_off, 13.0)]
        if M["tgallant"]:
            specs.append(("tg", M["tgyard"], M["tg_half"] * s, 0.12 * s, M["tg_off"], 15.0))
        for (yn, h, half, r, off, brace) in specs:
            mast_r = {"course": 0.28, "topsail": 0.18, "tg": 0.1}[yn] * s
            b = math.radians(brace)
            D = V((math.cos(b), math.sin(b), 0))     # towards the starboard yardarm
            F = V((math.sin(b), -math.cos(b), 0))    # forward, square to the yard
            c = at(h, off) + F * (mast_r + r + 0.05)
            pts = [c + D * x for x in (-half, -half * 0.92, -half * 0.5, 0, half * 0.5, half * 0.92, half)]
            rad = [r * 0.42, r * 0.5, r * 0.82, r, r * 0.82, r * 0.5, r * 0.42]
            tube(ms, pts, rad, n=8)
            Rb = Matrix.Rotation(b, 3, 'Z')
            for sx in (-1, 1):
                box(ms, c + D * (sx * half * 0.96), (0.08, r * 1.5, r * 1.5), Rb, 0.01)
            M["yards"][yn] = dict(c=c, half=half, r=r, D=D, F=F)


def build_bowsprit():
    ms = use("Spars", "Spar_Wood")
    ang = math.radians(18)
    d = V((0, -math.cos(ang), math.sin(ang)))
    heel = V((0, -10.0, 3.62))
    tube(ms, [heel, heel + d * 6.0, heel + d * 10.5], [0.31, 0.27, 0.21], n=12)
    up = d.cross(V((1, 0, 0))).normalized()
    if up.z < 0:
        up = -up
    ms.mat = 1
    capc = heel + d * 10.3 + up * 0.22
    beam(ms, capc - d * 0.18, capc + d * 0.18, 0.5, 0.75, 0.03, up=up)
    ms.mat = 0
    jb0 = heel + d * 7.2 + up * 0.44
    tube(ms, [jb0, jb0 + d * 9.3], [0.17, 0.09], n=8)
    # dolphin striker under the bowsprit cap
    ds0 = heel + d * 10.2 - up * 0.2
    ds1 = ds0 + V((0, 0.15, -1.55))
    tube(ms, [ds0, ds1], [0.07, 0.05], n=6)
    # bowsprit bitts on the forecastle
    mw = use("Fittings", "Fitting_Wood")
    for x in (-0.42, 0.42):
        box(mw, (x, -9.7, DECK_FC + 0.65), (0.24, 0.24, 1.3), bevel=0.03)
    beam(mw, (-0.6, -9.85, DECK_FC + 1.15), (0.6, -9.85, DECK_FC + 1.15), 0.18, 0.2, 0.03)
    return dict(heel=heel, d=d, up=up, tip=heel + d * 10.5, cap=capc, jtip=jb0 + d * 9.3, jmid=jb0 + d * 5.5, ds=ds1)


# =================================================================== sails


def sail(m, head_l, head_r, foot_l, foot_r, depth, roach, fw, nu=16, nv=12):
    """A square sail: the head laced straight along a yard, the clews pulled to the yard below (or down to the rail),
    the canvas bellied forward along fw. The leeches bow forward too and curve in; the foot rounds up."""
    fw = V(fw).normalized()
    rows = []
    for j in range(nv + 1):
        v = j / nv
        left = head_l.lerp(foot_l, v)
        right = head_r.lerp(foot_r, v)
        across = (right - left).normalized()
        inset = 0.24 * math.sin(math.pi * v) ** 1.2
        left = left + across * inset
        right = right - across * inset
        row = []
        for i in range(nu + 1):
            u = i / nu
            p = left.lerp(right, u)
            p.z += roach * math.sin(math.pi * u) * v ** 2.5
            side = 0.42 + 0.58 * math.sin(math.pi * u) ** 0.85
            down = math.sin(math.pi * v * 0.88) ** 0.85
            row.append(p + fw * (depth * side * down))
        rows.append(row)
    grid(m, rows, fw, mode='along')
    return rows


def bolt_ropes(edges):
    """The rope sewn round a sail's free edges: it gives the canvas a firm, heavy outline."""
    mr = G["Rigging"]
    mr.mat = GROUPS["Rigging"].index("Rope_Running")
    for line in edges:
        tube(mr, line, 0.035, n=3, cap=False)


def build_sails(masts):
    m = use("Sails", "Sail")

    def head(Yd, f):
        return [Yd["c"] + Yd["D"] * (sx * Yd["half"] * f) + Yd["F"] * (Yd["r"] + 0.04) - V((0, 0, Yd["r"])) for sx in (-1, 1)]

    def on_yard(Yd, f, fwd, up):
        return [Yd["c"] + Yd["D"] * (sx * Yd["half"] * f) + Yd["F"] * fwd + V((0, 0, up)) for sx in (-1, 1)]

    for name, M in masts.items():
        Y = M["yards"]
        s = M["s"]
        # course: foot clewed down over the rail
        c = Y["course"]
        t = t_for_y(M["y"], 3.0)
        zfoot = rail(t) + (1.8 if name != "mizzen" else 1.6)
        hl, hr = head(c, 0.94)
        fl, fr = on_yard(c, 0.98, 0.45, 0.0)
        fl.z = fr.z = zfoot
        rows = sail(m, hl, hr, fl, fr, 1.8 * s, 0.7 * s, c["F"])
        bolt_ropes([[r[0] for r in rows], [r[-1] for r in rows], rows[-1]])
        M["clews"] = (fl, fr)
        # topsail: foot spread on the course yard
        tsy = Y["topsail"]
        hl, hr = head(tsy, 0.93)
        fl, fr = on_yard(c, 0.9, c["r"] + 0.3, c["r"] + 0.12)
        rows = sail(m, hl, hr, fl, fr, 1.7 * s, 0.45 * s, tsy["F"])
        bolt_ropes([[r[0] for r in rows], [r[-1] for r in rows], rows[-1]])
        if "tg" in Y:
            g = Y["tg"]
            hl, hr = head(g, 0.9)
            fl, fr = on_yard(tsy, 0.88, tsy["r"] + 0.25, tsy["r"] + 0.1)
            rows = sail(m, hl, hr, fl, fr, 1.05 * s, 0.28 * s, g["F"], nu=12, nv=9)
            bolt_ropes([[r[0] for r in rows], [r[-1] for r in rows], rows[-1]])


def build_jib(masts, bs):
    """The triangular headsail, set on the inner jib stay from the fore topmast head to the jib-boom. Its luff runs
    up the stay, its clew is sheeted back to port and the canvas bellies to port, with the wind on the starboard
    quarter like the braced yards."""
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
    N, K = 14, 10
    rows = []
    for k in range(N):
        sk = k / N                       # 0 = foot, towards 1 = head
        L = tack.lerp(head, sk)
        E = clew.lerp(head, sk)
        hollow = 0.32 * math.sin(math.pi * sk)
        if (L - E).length > hollow + 0.1:
            E = E + (L - E).normalized() * hollow
        row = []
        for j in range(K + 1):
            u = j / K                    # 0 = luff (on the stay), 1 = leech
            p = L.lerp(E, u)
            p.z -= 0.35 * math.sin(math.pi * u) * (1 - sk) ** 3
            belly = 1.35 * math.sin(math.pi * min(1.0, u * 0.82)) ** 0.9 * (1 - sk) ** 0.55
            row.append(p + n * belly)
        rows.append(row)
    idx = grid(m, rows, n, mode='along')
    hi = m.add(head)
    last = idx[-1]
    for j in range(K):
        m.face([last[j], last[j + 1], hi], along=n)
    bolt_ropes([[r[-1] for r in rows] + [head], rows[0]])
    # sheets: the working one taut to the port forecastle rail, the lee one slack to starboard
    mr = G["Rigging"]
    mr.mat = GROUPS["Rigging"].index("Rope_Running")
    for s, sag in ((-1, 0.0), (1, 0.7)):
        t = 0.15
        p = hull_pt(t, rail(t))
        rope(mr, clew, V((s * (p.x - 0.1), p.y, p.z + 0.1)), 0.022, n=3, sag=sag, segs=6 if sag else 1)
    M_JIB["head"], M_JIB["tack"], M_JIB["clew"] = head, tack, clew


M_JIB = {}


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
    for name, M in masts.items():
        s, at, tm, ax = M["s"], M["at"], M["tm_off"], M["ax"]
        head = at(M["top"] - 0.25)
        top_c = at(M["top"])
        L, W = 2.3 * s, 3.3 * s

        def shrouds(mm, M=M, head=head, top_c=top_c, L=L, W=W, name=name):
            mm.mat = ST
            ends = SHROUD_ENDS[name]
            lines = []
            for k, e in enumerate(ends):
                tp = head + V((0.3 * s, lerp(-0.25, 0.25, k / max(1, len(ends) - 1)), 0))
                rope(mm, e, tp, 0.045, n=5)
                lines.append((e, tp))
            # ratlines
            zb = lines[0][0].z + 0.5
            zt = head.z - 1.3
            z = zb
            while z < zt:
                pts = []
                for (a, b) in lines:
                    f = (z - a.z) / (b.z - a.z)
                    pts.append(a.lerp(b, f))
                tube(mm, pts, 0.017, n=3, cap=False)
                z += 0.42
            # futtock shrouds
            for k in range(3):
                dy = lerp(-0.35 * L, 0.35 * L, k / 2)
                rope(mm, top_c + V((W / 2 - 0.15, dy, -0.05)), at(M["top"] - 2.0) + V((0.3 * s, dy * 0.3, 0)), 0.03, n=4)
            # topmast shrouds from the rim of the top to the topmast head
            th = at(M["xtrees"] - 0.25, tm)
            tl = []
            for k in range(3):
                dy = lerp(-0.3 * L, 0.38 * L, k / 2)
                a = top_c + V((W / 2 - 0.12, dy, 0.07))
                b = th + V((0.2 * s, 0, 0))
                rope(mm, a, b, 0.032, n=4)
                tl.append((a, b))
            z = tl[0][0].z + 0.4
            while z < th.z - 1.0:
                pts = [a.lerp(b, (z - a.z) / (b.z - a.z)) for (a, b) in tl]
                tube(mm, pts, 0.014, n=3, cap=False)
                z += 0.42
            # topgallant shrouds from the crosstrees
            if M["tgallant"]:
                gh = at(M["tg"][1] - 0.3, M["tg_off"])
                xt = at(M["xtrees"], tm)
                for dy in (-0.3 * s, 0.3 * s):
                    rope(mm, xt + V((1.1 * s, dy, 0.06)), gh + V((0.12 * s, 0, 0)), 0.022, n=3)
            # backstays to the channel's aft end
            ca = M["chan_aft"] + V((0, 0.3, 0.2))
            rope(mm, th + V((0.2 * s, 0.1, 0)), ca, 0.035, n=4)
            if M["tgallant"]:
                rope(mm, at(M["tg"][1] - 0.3, M["tg_off"]) + V((0.1 * s, 0, 0)), ca + V((0, 0.5, 0)), 0.026, n=4)
        sym(m, shrouds)

        # running rigging per yard (lifts, braces, footropes)
        def running(mm, sd, M=M, name=name):
            """Lifts, footropes, braces, sheets and tacks on one side (sd = +1 starboard, -1 port)."""
            mm.mat = RU
            Y = M["yards"]

            def arm(Yd, f):
                return Yd["c"] + Yd["D"] * (sd * Yd["half"] * f)

            def rail_pt(t, dz):
                p = hull_pt(t, rail(t))
                return V((sd * p.x, p.y, p.z + dz))
            lift_to = {"course": at(M["lower"]), "topsail": at(M["topmast"][1], M["tm_off"])}
            if "tg" in Y:
                lift_to["tg"] = at(M["tg"][1], M["tg_off"])
            for yn, Yd in Y.items():
                rope(mm, arm(Yd, 0.95), lift_to[yn] + V((0.15 * sd, 0.1, 0)), 0.022, n=3)
                a = arm(Yd, 0.93) - Yd["F"] * 0.25 - V((0, 0, 0.15))
                b = Yd["c"] + Yd["D"] * (sd * 0.6) - Yd["F"] * 0.25 - V((0, 0, 0.15))
                rope(mm, a, b, 0.022, n=3, sag=0.75, segs=6)
            # braces lead aft
            if name == "main":
                rope(mm, arm(Y["course"], 0.97), rail_pt(0.86, 0.15), 0.022, n=3)
                rope(mm, arm(Y["topsail"], 0.97), masts["mizzen"]["at"](masts["mizzen"]["top"] + 0.3), 0.02, n=3)
                rope(mm, arm(Y["tg"], 0.97), masts["mizzen"]["at"](masts["mizzen"]["xtrees"], masts["mizzen"]["tm_off"]), 0.018, n=3)
            elif name == "fore":
                rope(mm, arm(Y["course"], 0.97), rail_pt(0.36, 0.15), 0.022, n=3)
                rope(mm, arm(Y["topsail"], 0.97), masts["main"]["at"](masts["main"]["top"] + 0.3), 0.02, n=3)
                rope(mm, arm(Y["tg"], 0.97), masts["main"]["at"](masts["main"]["xtrees"], masts["main"]["tm_off"]), 0.018, n=3)
            else:
                rope(mm, arm(Y["course"], 0.97), rail_pt(0.97, 0.1), 0.02, n=3)
                rope(mm, arm(Y["topsail"], 0.97), rail_pt(0.99, 0.1), 0.018, n=3)
            # course sheets (aft) and tacks (forward)
            clew = M["clews"][1] if sd > 0 else M["clews"][0]
            ts = {"fore": (0.33, 0.06), "main": (0.6, 0.3), "mizzen": (0.9, 0.7)}[name]
            rope(mm, clew, rail_pt(ts[0], 0.1), 0.022, n=3)
            rope(mm, clew, rail_pt(ts[1], 0.1), 0.022, n=3)
        for sd in (1, -1):
            running(m, sd)

    # stays along the centre line
    m.mat = ST
    F, Mn, Z = masts["fore"], masts["main"], masts["mizzen"]

    def mh(M, h, off=0.0):
        return M["at"](h, off)
    rope(m, mh(F, F["top"] - 0.3), bs["heel"] + bs["d"] * 4.0 + bs["up"] * 0.28, 0.065, n=6)
    rope(m, mh(F, F["xtrees"] - 0.2, F["tm_off"]), bs["tip"] + bs["up"] * 0.3, 0.045, n=5)
    rope(m, mh(F, F["xtrees"] - 0.2, F["tm_off"]), bs["jmid"] + bs["up"] * 0.12, 0.035, n=5)
    rope(m, mh(F, F["tg"][1] - 0.3, F["tg_off"]), bs["jtip"], 0.03, n=4)
    rope(m, mh(Mn, Mn["top"] - 0.3), V((0, F["y"] + 0.9, DECK_MAIN + 0.4)), 0.065, n=6)
    rope(m, mh(Mn, Mn["xtrees"] - 0.2, Mn["tm_off"]), mh(F, F["top"] + 0.1), 0.045, n=5)
    rope(m, mh(Mn, Mn["tg"][1] - 0.3, Mn["tg_off"]), mh(F, F["xtrees"], F["tm_off"]), 0.03, n=4)
    rope(m, mh(Z, Z["top"] - 0.3), mh(Mn, 2.2), 0.05, n=5)
    rope(m, mh(Z, Z["xtrees"] - 0.2, Z["tm_off"]), mh(Mn, Mn["top"] + 0.1), 0.035, n=4)
    # bobstay and martingale stays
    rope(m, bs["heel"] + bs["d"] * 4.5, V((0, stem_y(1.0) - 0.2, 1.0)), 0.055, n=5)
    rope(m, bs["ds"], bs["jtip"], 0.03, n=4)
    rope(m, bs["ds"], bs["tip"], 0.035, n=4)
    rope(m, bs["ds"], V((0, stem_y(2.0) - 0.15, 2.0)), 0.035, n=4)

    def bowshrouds(mm):
        mm.mat = ST
        rope(mm, bs["heel"] + bs["d"] * 5.0, hull_pt(0.03, 2.4) + plan_normal(0.03, 2.4) * 0.05, 0.04, n=4)
    sym(m, bowshrouds)


# =================================================================== deck fittings


def build_fittings(masts):
    mw = use("Fittings", "Fitting_Wood")
    # quarterdeck balustrade with turned balusters and ladders
    e = inner_pt(T_QD, DECK_QD)
    yb = e.y + 0.08
    beam(mw, (-e.x, yb, DECK_QD + 0.95), (e.x, yb, DECK_QD + 0.95), 0.16, 0.1, 0.02)
    beam(mw, (-e.x, yb, DECK_QD + 0.12), (e.x, yb, DECK_QD + 0.12), 0.14, 0.08, 0.02)
    bal = [(0.06, 0.0), (0.06, 0.08), (0.035, 0.12), (0.05, 0.32), (0.072, 0.47), (0.04, 0.66), (0.05, 0.78), (0.06, 0.84)]
    x = -e.x + 0.25
    while x < e.x - 0.2:
        if not (e.x - 1.25 < abs(x) < e.x - 0.25):
            lathe(mw, (x, yb, DECK_QD + 0.06), bal, n=6, caps=False)
        x += 0.36
    for s in (-1, 1):
        cx = s * (e.x - 0.75)
        for k in range(4):
            z = DECK_MAIN + 0.24 * (k + 1)
            y = yb - 0.32 * (4 - k)
            box(mw, (cx, y, z), (0.7, 0.26, 0.05), bevel=0.012)
        for sx in (-0.38, 0.38):
            beam(mw, (cx + sx, yb - 1.45, DECK_MAIN), (cx + sx, yb - 0.05, DECK_QD + 0.05), 0.06, 0.2, 0.015)
    # forecastle breast rail
    e2 = inner_pt(T_FC, DECK_FC)
    yf = e2.y - 0.08
    beam(mw, (-e2.x, yf, DECK_FC + 0.9), (e2.x, yf, DECK_FC + 0.9), 0.15, 0.1, 0.02)
    for k in range(7):
        xx = lerp(-e2.x + 0.15, e2.x - 0.15, k / 6)
        box(mw, (xx, yf, DECK_FC + 0.45), (0.1, 0.1, 0.9), bevel=0.015)
    for s in (-1, 1):
        cx = s * (e2.x - 0.7)
        for k in range(3):
            box(mw, (cx, yf + 0.3 * (3 - k), DECK_MAIN + 0.2 * (k + 1)), (0.6, 0.24, 0.05), bevel=0.012)

    # fife rails around the fore and main masts, pinrails along the bulwarks
    for name in ("fore", "main", "mizzen"):
        M = masts[name]
        y, dz = M["y"], M["deck"]
        if name != "mizzen":
            for (px, py) in ((-0.75, y - 0.55), (0.75, y - 0.55), (-0.75, y + 0.55), (0.75, y + 0.55)):
                box(mw, (px, py, dz + 0.4), (0.12, 0.12, 0.8), bevel=0.015)
            for py in (y - 0.55, y + 0.55):
                beam(mw, (-0.9, py, dz + 0.78), (0.9, py, dz + 0.78), 0.14, 0.08, 0.015)
                for k in range(5):
                    xx = lerp(-0.7, 0.7, k / 4)
                    tube(mw, [V((xx, py, dz + 0.7)), V((xx, py, dz + 1.0))], 0.022, n=4, cap=False)

        def pinrail(mm, y=y, dz=dz):
            t = t_for_y(y + 0.6, dz + 0.75)
            p = inner_pt(t, dz + 0.75)
            beam(mm, (p.x - 0.1, y - 0.6, dz + 0.75), (p.x - 0.1, y + 1.6, dz + 0.75), 0.18, 0.08, 0.015)
            for k in range(6):
                yy = lerp(y - 0.4, y + 1.4, k / 5)
                tube(mm, [V((p.x - 0.12, yy, dz + 0.68)), V((p.x - 0.12, yy, dz + 0.97))], 0.02, n=4, cap=False)
        sym(mw, pinrail)

    # main hatch with a grating
    hy, hz = 1.75, deck_z(0.5) + 0.12
    for (a, b) in (((-0.95, hy - 0.8), (0.95, hy - 0.8)), ((-0.95, hy + 0.8), (0.95, hy + 0.8)),
                   ((-0.95, hy - 0.8), (-0.95, hy + 0.8)), ((0.95, hy - 0.8), (0.95, hy + 0.8))):
        beam(mw, (a[0], a[1], hz + 0.15), (b[0], b[1], hz + 0.15), 0.16, 0.3, 0.025)
    for k in range(7):
        xx = lerp(-0.75, 0.75, k / 6)
        beam(mw, (xx, hy - 0.72, hz + 0.25), (xx, hy + 0.72, hz + 0.25), 0.05, 0.05)
    for k in range(6):
        yy = lerp(hy - 0.6, hy + 0.6, k / 5)
        beam(mw, (-0.85, yy, hz + 0.27), (0.85, yy, hz + 0.27), 0.05, 0.03)

    # capstan
    cz = deck_z(0.55) + 0.1
    cy = 3.9
    lathe(mw, (0, cy, cz), [(0.56, 0.0), (0.56, 0.09), (0.40, 0.13), (0.30, 0.18), (0.30, 0.6), (0.36, 0.64),
                            (0.52, 0.67), (0.52, 0.88), (0.38, 0.92), (0.0, 0.95)], n=14)
    for k in range(8):
        a = 2 * math.pi * k / 8
        box(mw, (0.33 * math.cos(a), cy + 0.33 * math.sin(a), cz + 0.39), (0.08, 0.08, 0.42),
            Matrix.Rotation(a, 3, 'Z'), 0.012)

    # skylight on the quarterdeck
    sy = 8.3
    box(mw, (0, sy, DECK_QD + 0.28), (1.3, 1.1, 0.36), bevel=0.03)
    mg = use("Windows", "Glass")
    for s in (-1, 1):
        a = V((s * 0.6, sy - 0.5, DECK_QD + 0.46))
        b = V((0, sy - 0.5, DECK_QD + 0.8))
        q = [mg.add(a), mg.add(a + V((0, 1.0, 0))), mg.add(b + V((0, 1.0, 0))), mg.add(b)]
        mg.face(q, along=(s * 0.7, 0, 1))
        for k in range(3):
            f = (k + 1) / 4
            beam(mw, a + V((0, f, 0)), b + V((0, f, 0)), 0.04, 0.04)
    mw2 = use("Fittings", "Fitting_Wood")
    beam(mw2, (0, sy - 0.52, DECK_QD + 0.82), (0, sy + 0.52, DECK_QD + 0.82), 0.07, 0.07, 0.01)
    for s in (-1, 1):
        for (yy) in (sy - 0.52, sy + 0.52):
            beam(mw2, (s * 0.62, yy, DECK_QD + 0.46), (0, yy, DECK_QD + 0.81), 0.06, 0.06, 0.01)

    # binnacle and the ship's wheel
    box(mw, (0, 9.35, DECK_QD + 0.45), (0.5, 0.5, 0.9), bevel=0.04)
    mb = use("Fittings", "Brass")
    lathe(mb, (0, 9.35, DECK_QD + 0.9), [(0.2, 0.0), (0.22, 0.06), (0.19, 0.2), (0.1, 0.28), (0.0, 0.3)], n=12)
    mw = use("Fittings", "Fitting_Wood")
    wy, wz = 10.55, DECK_QD + 1.05
    for yy in (10.1, 10.9):
        box(mw, (0, yy, DECK_QD + 0.55), (0.16, 0.16, 1.1), bevel=0.025)
    tube(mw, [V((0, 10.0, wz)), V((0, 11.0, wz))], 0.05, n=8)
    lathe(mw, (0, 10.25, wz), [(0.0, 0.0), (0.22, 0.0), (0.24, 0.1), (0.24, 0.5), (0.22, 0.6), (0.0, 0.6)], n=12, axis=(0, 1, 0))
    rim = [V((0.68 * math.cos(2 * math.pi * k / 24), 11.05, wz + 0.68 * math.sin(2 * math.pi * k / 24))) for k in range(24)]
    tube(mw, rim, 0.05, n=5, loop=True)
    rim2 = [V((0.48 * math.cos(2 * math.pi * k / 20), 11.05, wz + 0.48 * math.sin(2 * math.pi * k / 20))) for k in range(20)]
    tube(mw, rim2, 0.03, n=4, loop=True)
    lathe(mw, (0, 10.95, wz), [(0.0, 0.0), (0.13, 0.0), (0.15, 0.1), (0.13, 0.2), (0.0, 0.2)], n=10, axis=(0, 1, 0))
    for k in range(8):
        a = 2 * math.pi * k / 8 + math.pi / 8
        d = V((math.cos(a), 0, math.sin(a)))
        c0 = V((0, 11.05, wz))
        tube(mw, [c0 + d * 0.12, c0 + d * 0.7, c0 + d * 0.82, c0 + d * 0.94], [0.035, 0.03, 0.04, 0.03], n=5)

    # barrels and crates beside the capstan
    barrel = [(0.0, 0.0), (0.29, 0.0), (0.30, 0.03), (0.32, 0.1), (0.335, 0.12), (0.34, 0.3), (0.355, 0.5),
              (0.34, 0.7), (0.335, 0.88), (0.32, 0.9), (0.30, 0.97), (0.29, 1.0), (0.0, 1.0)]
    for (bx, by) in ((2.2, 4.6), (2.45, 3.9), (2.05, 3.3)):
        lathe(mw, (bx, by, deck_z(0.55) + 0.08), barrel, n=10, caps=False)
    box(mw, (-2.2, 4.3, deck_z(0.55) + 0.45), (0.9, 0.8, 0.75), Matrix.Rotation(0.15, 3, 'Z'), 0.04)
    box(mw, (-2.15, 4.25, deck_z(0.55) + 1.08), (0.65, 0.6, 0.5), Matrix.Rotation(-0.1, 3, 'Z'), 0.035)

    # swivel guns on the rails (brass barrels on iron forks)
    mb = use("Fittings", "Brass")
    mi = use("Ironwork", "Iron")
    for t in (0.1, 0.9):
        H = rail(t)
        p = hull_pt(t, H)
        n = plan_normal(t, H)
        for s in (1, -1):
            base = V((s * (p.x - 0.06), p.y, H + 0.09))
            nn = V((s * n.x, n.y, 0)).normalized()
            tube(mi, [base, base + V((0, 0, 0.32))], 0.04, n=5)
            tube(mi, [base + V((0, 0, 0.32)) - nn.cross(V((0, 0, 1))) * 0.12 + V((0, 0, 0.12)),
                      base + V((0, 0, 0.32)) - nn.cross(V((0, 0, 1))) * 0.12,
                      base + V((0, 0, 0.32)) + nn.cross(V((0, 0, 1))) * 0.12,
                      base + V((0, 0, 0.32)) + nn.cross(V((0, 0, 1))) * 0.12 + V((0, 0, 0.12))], 0.025, n=4)
            gb = base + V((0, 0, 0.44)) - nn * 0.35
            lathe(mb, gb, [(0.0, 0.0), (0.05, 0.0), (0.075, 0.05), (0.075, 0.25), (0.06, 0.3), (0.055, 0.85),
                           (0.065, 0.9), (0.065, 0.97), (0.04, 0.98), (0.0, 0.98)], n=8, axis=nn)

    # the ship's boat on its crutches between fore and main masts
    build_boat(V((0, -4.45, DECK_MAIN + 0.62)))
    for yy in (-5.7, -3.2):
        beam(use("Fittings", "Fitting_Wood"), (-0.9, yy, DECK_MAIN + 0.35), (0.9, yy, DECK_MAIN + 0.35), 0.18, 0.18, 0.02)
        for s in (-1, 1):
            box(G["Fittings"], (s * 0.55, yy, DECK_MAIN + 0.55), (0.14, 0.16, 0.4), bevel=0.02)


def build_boat(o):
    m = use("Boat", "Boat_Wood")
    L, Bh, Dp = 5.2, 0.82, 0.62
    nt, nr = 22, 7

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
            grid(mm, rows, lambda i, j: o + V((0, (i / (nt - 1) - 0.5) * L * 0.6, 0.9)), mode=mode)
        sym(m, shell)

    def gunwale(mm):
        rows = [[bp(i / (nt - 1), 1.0), bp(i / (nt - 1), 1.0, 0.045)] for i in range(nt)]
        rows = [[p + V((0, 0, 0.03)) for p in row] for row in rows]
        grid(mm, rows, (0, 0, 1), mode='along')
        tube(mm, [bp(i / (nt - 1), 1.0) + V((0.02, 0, 0.0)) for i in range(1, nt - 1)], 0.035, n=4)
    sym(m, gunwale)
    for t in (0.3, 0.5, 0.7):
        w = bp(t, 0.78, 0.045).x
        box(m, o + V((0, lerp(-L / 2, L / 2, t), 0.48)), (2 * w, 0.22, 0.05), bevel=0.01)
    for x in (-0.25, 0.25):
        tube(m, [o + V((x, -1.9, 0.56)), o + V((x * 0.6, 1.8, 0.6))], 0.035, n=5)


# =================================================================== cosmetics (defaults) and attachment points


def build_cosmetics(masts):
    # default lantern: brass, hexagonal, on the taffrail
    m = use("Cosmetic_Lantern", "Brass")
    p, rot, _ = ATTACH["ATT_Lantern_Stern"]
    lathe(m, p, [(0.0, 0.0), (0.06, 0.0), (0.06, 0.35)], n=6, caps=False)
    b = p + V((0, 0, 0.35))
    lathe(m, b, [(0.0, 0.0), (0.22, 0.0), (0.24, 0.05), (0.2, 0.08)], n=6, caps=False)
    for k in range(6):
        a = 2 * math.pi * k / 6
        tube(m, [b + V((0.19 * math.cos(a), 0.19 * math.sin(a), 0.07)), b + V((0.19 * math.cos(a), 0.19 * math.sin(a), 0.58))], 0.018, n=4)
    lathe(m, b + V((0, 0, 0.56)), [(0.24, 0.0), (0.25, 0.04), (0.12, 0.2), (0.05, 0.28), (0.0, 0.3)], n=6, caps=True)
    tube(m, [b + V((0.07 * math.cos(2 * math.pi * k / 8), 0, 0.92 + 0.07 * math.sin(2 * math.pi * k / 8))) for k in range(8)], 0.015, n=4, loop=True)
    m.mat = 1
    lathe(m, b + V((0, 0, 0.07)), [(0.18, 0.0), (0.18, 0.5)], n=6, caps=True)

    # default banner (cosmetic): a long pennant at the main truck, streaming forward with the wind
    mb = use("Cosmetic_Banner", "Banner")
    tr = masts["main"]["truck"]
    ATTACH["ATT_Banner"] = (tr + V((0, 0, -0.1)), (0, 0, 0), "banner")
    pennant(mb, tr, 5.2, 0.6, 0.05)

    # captain's pennant (identification, never a cosmetic): bigger and swallow-tailed, at the fore truck
    mc = use("Captain_Pennant", "Captain_Colour")
    ft = masts["fore"]["truck"]
    ATTACH["ATT_CaptainPennant"] = (ft + V((0, 0, -0.1)), (0, 0, 0), "captain_colour")
    pennant(mc, ft, 7.6, 1.1, 0.55, fork=0.24, n=18)


def pennant(m, root, length, hoist, tip, fork=0.0, n=14):
    """A cloth streamer flying forward (-Y) and a little to port from `root`, waving and drooping towards its tip.
    With fork > 0 the last part splits into a swallow tail. Two strips (upper and lower half) so the fork is clean."""
    def centre(u):
        return root + V((0.28 * math.sin(2.1 * math.pi * u) * u - 0.5 * u * u, -0.12 - u * length, -0.3 - 0.8 * u * u))
    top, mtop, mbot, bot = [], [], [], []
    for k in range(n + 1):
        u = k / n
        c = centre(u)
        h = lerp(hoist, tip, u ** 0.8) / 2
        top.append(c + V((0, 0, h)))
        bot.append(c - V((0, 0, h)))
        f = (u - (1 - fork)) / fork if fork > 0 and u > 1 - fork else 0.0
        mtop.append(c + V((0, 0, h * 0.62 * f)))
        mbot.append(c - V((0, 0, h * 0.62 * f)))
    grid(m, [top, mtop], (1, 0, 0), mode='along')
    grid(m, [mbot, bot], (1, 0, 0), mode='along')


# =================================================================== Blender objects


def material(name):
    mat = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    col = COLORS.get(name, (0.5, 0.5, 0.5))
    mat.diffuse_color = (col[0], col[1], col[2], 1.0)
    try:
        mat.use_nodes = True
    except Exception:
        pass
    nt = getattr(mat, "node_tree", None)
    if nt:
        bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
        if bsdf:
            bsdf.inputs["Base Color"].default_value = (col[0], col[1], col[2], 1.0)
            bsdf.inputs["Roughness"].default_value = 0.8
    return mat


def make_object(name, mesh, mats, coll, parent, smooth_deg=38.0):
    me = bpy.data.meshes.new(name)
    me.from_pydata(mesh.v, [], mesh.f)
    for mn in mats:
        me.materials.append(material(mn))
    me.polygons.foreach_set("material_index", mesh.fm)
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


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'
    root_coll = bpy.data.collections.new("TidewrightShip")
    scene.collection.children.link(root_coll)
    colls = {}
    for cn in ("Hull", "Rig", "Deck", "Cosmetics", "Identity", "Attach"):
        c = bpy.data.collections.new(cn)
        root_coll.children.link(c)
        colls[cn] = c
    root = bpy.data.objects.new("Ship", None)
    root.empty_display_type = 'ARROWS'
    root_coll.objects.link(root)
    root["source"] = "prototypes/blender-ship/build_ship.py"
    root["units"] = "metres, waterline z=0, bow -Y"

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

    where = {"Hull": "Hull", "Hull_Trim": "Hull", "Hull_Inner": "Hull", "Windows": "Hull", "Ironwork": "Hull",
             "Spars": "Rig", "Rigging": "Rig", "Sails": "Rig", "Fittings": "Deck", "Boat": "Deck",
             "Cosmetic_Lantern": "Cosmetics", "Cosmetic_Banner": "Cosmetics", "Captain_Pennant": "Identity"}
    total = 0
    report = []
    for name, mats in GROUPS.items():
        mesh = G[name]
        if not mesh.f:
            continue
        make_object(name, mesh, mats, colls[where[name]], root)
        total += mesh.tris()
        report.append(f"{name}: {mesh.tris()} tris")
    for an, (loc, rot, slot) in ATTACH.items():
        e = bpy.data.objects.new(an, None)
        e.empty_display_type = 'SINGLE_ARROW' if slot != "banner" else 'PLAIN_AXES'
        e.empty_display_size = 0.6
        e.location = loc
        e.rotation_euler = rot
        e["slot"] = slot
        colls["Attach"].objects.link(e)
        e.parent = root
    print("SHIP_REPORT", " | ".join(report), "| TOTAL", total)
    bpy.ops.wm.save_as_mainfile(filepath=OUT, compress=True)
    print("SAVED", OUT)


main()
