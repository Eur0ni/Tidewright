"""Island kit v5 additions (6 Dec 2026, after the Q18 direction). settle_v4 stays unchanged (kit v4 rebuilds the same);
this module adds to it.

What makes the great port read as the region's commercial and strategic centre (not more houses):
- gable-fronted warehouses: tall, deep, the gable with stacked loading doors and a hoist beam to the quay;
- terrace rows: three or four joined town houses of different heights and colours (a street, not a scatter);
- a timber harbor crane with its tread wheel, cargo stacks, bollards, loaded cargo lighters;
- a covered building slip with a hull on the stocks;
- a coastal gun battery at the harbor mouth;
- a stronger fort: higher walls, guns in the bastion faces, a taller keep, a bigger flag, a powder magazine.
Decorative boats stay small and mastless, so nothing in a harbor reads as a player's ship.

Geo.lod: 0 showcase, 1 closest gameplay zoom (140 studs), 2 full board (600 studs). LOD1 keeps every silhouette,
roof, window and the fort's guns; it drops bollards, ropes, bales, rib tips and half the boulders. LOD2 keeps masses
only (Geo.detail False): no windows, chimneys, fascias, parapets, guns, posts, paths or boulders.
"""
import math

from mathutils import Vector

import settle_v4 as S4
from settle_v4 import (Geo, UP, SLOTS, rect, frame, roof, windows, chimney, pick, STOREY, ROOFS, WALLS, retaining,
                       watchtower, lighthouse, harbor_light, windmill, beacon, boat, net_rack, wreck, path, boulder,
                       bastion_trace, scale_from)

TYPES = dict(S4.TYPES)
TYPES.update({
    "gwh": ((3.0, 3.3), (4.3, 4.9), 3, ("gable",)),      # gable-fronted warehouse: w along the quay, d deep
    "row": ((6.8, 8.8), (3.0, 3.3), 2, ("gable",)),      # three or four joined town houses
})
WH_WALLS = [("WallStone", 0.4), ("WallOchre", 0.25), ("Timber", 0.2), ("Plaster", 0.15)]
WH_ROOFS = [("RoofTile", 0.5), ("RoofDark", 0.3), ("RoofBrown", 0.2)]


def make_geo(level):
    G = Geo(detail=level < 2)
    G.lod = level
    return G


def lod(G):
    return getattr(G, "lod", 0 if G.detail else 2)


def dims(kind, rng):
    (w0, w1), (d0, d1), st, _ = TYPES[kind]
    return rng.uniform(w0, w1), rng.uniform(d0, d1), st


def footprint(kind, w, d):
    return S4.footprint(kind, w, d)


def tube(G, a, b, r, n, mat, caps=True, phase=0.0):
    """A straight bar from a to b (any direction), n sides."""
    a, b = Vector(a), Vector(b)
    ax = (b - a).normalized()
    ref = UP if abs(ax.z) < 0.9 else Vector((1, 0, 0))
    e1 = ax.cross(ref).normalized()
    e2 = ax.cross(e1)
    ra = [a + (e1 * math.cos(phase + 2 * math.pi * k / n) + e2 * math.sin(phase + 2 * math.pi * k / n)) * r for k in range(n)]
    rb = [p + (b - a) for p in ra]
    cen = (a + b) / 2
    for k in range(n):
        j = (k + 1) % n
        G.face([ra[k], ra[j], rb[j], rb[k]], mat, cen)
    if caps:
        G.face(rb, mat, cen)
        G.face(ra, mat, cen)


def v2(p):
    return Vector((p.x, p.y))


# ---------------------------------------------------------------- buildings
def gable_warehouse(G, c, yaw, z, rng, w, d, st=3, wall=None, roofm=None):
    """Plan w (along the quay, local u) x d (deep); the gable and its loading doors face local -v (the water)."""
    hw, hd = w / 2, d / 2
    wall = wall or pick(rng, WH_WALLS)
    roofm = roofm or pick(rng, WH_ROOFS)
    ze = z + st * STOREY + 0.2
    P = frame(c, yaw)
    cen = P(0, 0, (z + ze) / 2)
    G.box(c, yaw, hw, hd, z - 0.4, ze, wall)
    rise = hw * 1.1
    roof(G, c, yaw + math.pi / 2, hd, hw, ze, rise, "gable", roofm, wall, over=0.18)
    if not G.detail:
        return
    windows(G, frame(c, yaw + math.pi / 2), hd, hw, z, st, door=False, cen=cen)      # small windows down the sides
    v = -hd - 0.03
    G.face([P(-0.6, v, z + 0.05), P(0.6, v, z + 0.05), P(0.6, v, z + 1.25), P(-0.6, v, z + 1.25)], "Window", cen)
    for s in range(1, st + 1):                                                         # loading doors up the gable
        zb = z + s * STOREY + 0.18
        hwd = 0.36 if s < st else 0.28
        G.face([P(-hwd, v, zb), P(hwd, v, zb), P(hwd, v, zb + 0.9), P(-hwd, v, zb + 0.9)], "Window", cen)
    for s in range(st):                                                                # small windows beside them
        zb = z + s * STOREY + 0.45
        for u in (-hw * 0.64, hw * 0.64):
            G.face([P(u - 0.15, v, zb), P(u + 0.15, v, zb), P(u + 0.15, v, zb + 0.45), P(u - 0.15, v, zb + 0.45)], "Window", cen)
    zh = ze + rise * 0.62                                                              # hoist beam in the gable
    b = P(0, -hd - 0.5, 0)
    G.box(v2(b), yaw, 0.09, 0.55, zh, zh + 0.16, "Timber")
    if lod(G) == 0:
        r = P(0, -hd - 0.92, 0)
        G.box(v2(r), yaw, 0.025, 0.025, ze - 0.5, zh, "Iron")
        G.box(v2(r), yaw + 0.4, 0.22, 0.22, ze - 0.95, ze - 0.5, "Timber")


def terrace_row(G, c, yaw, z, rng, w, d):
    """Joined town houses along local u, the doors to local -v; each its own height, colour and roof."""
    n = max(2, round(w / 2.3))
    widths = [rng.uniform(0.85, 1.15) for _ in range(n)]
    k = w / sum(widths)
    widths = [x * k for x in widths]
    hd = d / 2
    P0 = frame(c, yaw)
    u, last_wall, last_ze = -w / 2, None, None
    for uw in widths:
        uc = u + uw / 2
        u += uw
        cc = v2(P0(uc, rng.uniform(-0.1, 0.1), 0))
        s = rng.choice((2, 3, 3))
        wall = pick(rng, WALLS)
        while wall == last_wall:
            wall = pick(rng, WALLS)
        roofm = pick(rng, ROOFS)
        ze = z + s * STOREY + 0.25 + rng.uniform(-0.12, 0.12)
        if last_ze is not None and abs(ze - last_ze) < 0.15:
            ze += 0.3
        last_wall, last_ze = wall, ze
        cen = Vector((cc.x, cc.y, (z + ze) / 2))
        G.box(cc, yaw, uw / 2 - 0.01, hd, z - 0.4, ze, wall)
        windows(G, frame(cc, yaw), uw / 2, hd, z, s, cen=cen)
        if rng.random() < 0.3:                                       # a gable to the street
            roof(G, cc, yaw + math.pi / 2, hd, uw / 2, ze, uw * 0.5, "gable", roofm, wall, over=0.08)
            rise = uw * 0.5
        else:
            roof(G, cc, yaw, uw / 2, hd, ze, hd * 0.85, "gable", roofm, wall, over=0.08)
            rise = hd * 0.85
        chimney(G, frame(cc, yaw), uw / 2 - 0.2, hd * 0.25, ze, ze + rise + 0.3)


def building(G, kind, c, yaw, z, rng, w=None, d=None, wall=None, roofm=None):
    if kind not in ("gwh", "row"):
        return S4.building(G, kind, c, yaw, z, rng, w=w, d=d, wall=wall, roofm=roofm)
    w0, d0, st = dims(kind, rng)
    w, d = w or w0, d or d0
    if kind == "gwh":
        gable_warehouse(G, c, yaw, z, rng, w, d, st, wall, roofm)
    else:
        terrace_row(G, c, yaw, z, rng, w, d)


# ---------------------------------------------------------------- harbor works
def crane(G, c, yaw, z):
    """A timber harbor crane on the quay edge: stone plinth, boarded wheel house with its tread wheel showing, gable
    roof, a jib over the water (local -v) with rope and bale."""
    P = frame(c, yaw)
    G.box(c, yaw, 0.95, 0.95, z - 0.6, z + 0.35, "Masonry", "Stone")
    G.box(c, yaw, 0.78, 0.78, z + 0.35, z + 2.4, "Timber")
    roof(G, c, yaw, 0.78, 0.78, z + 2.4, 0.75, "gable", "RoofDark", "Timber", over=0.15)
    tip = P(0, -2.9, z + 3.4)
    tube(G, P(0, -0.6, z + 2.25), tip, 0.12, 4, "Timber", phase=math.pi / 4)
    tube(G, P(0, -0.7, z + 1.1), P(0, -1.9, z + 2.85), 0.075, 4, "Timber", phase=math.pi / 4)
    if lod(G) < 2:
        tube(G, P(0.8, 0, z + 1.45), P(0.98, 0, z + 1.45), 0.85, 10, "Timber")       # the tread wheel
        hook = tip - UP * 1.9
        tube(G, tip, hook, 0.03, 3, "Iron", caps=False)
        G.box(v2(hook), yaw + 0.3, 0.27, 0.27, hook.z - 0.55, hook.z, "Timber")


def timber_stack(G, c, yaw, z):
    """Shipyard timber: logs stacked three, two, one (not at the board LOD)."""
    if not G.detail:
        return
    P = frame(c, yaw)
    for row, n in enumerate((3, 2, 1)):
        for i in range(n):
            v = (i - (n - 1) / 2) * 0.34
            zz = z + 0.16 + row * 0.29
            tube(G, P(-1.2, v, zz), P(1.2, v, zz), 0.16, 6, "Trunk")


def cargo(G, c, yaw, z, rng, cols=3, rows=2):
    """Crates and barrels on a small grid (no two through each other)."""
    P = frame(c, yaw)
    for i in range(cols):
        for j in range(rows):
            if rng.random() < 0.2:
                continue
            q = v2(P((i - (cols - 1) / 2) * 0.68 + rng.uniform(-0.06, 0.06), (j - (rows - 1) / 2) * 0.68, 0))
            if rng.random() < 0.6:
                s = rng.uniform(0.22, 0.3)
                a = yaw + rng.uniform(-0.25, 0.25)
                G.box(q, a, s, s, z, z + 2 * s, "Timber")
                if rng.random() < 0.35:
                    G.box(q, a + rng.uniform(-0.3, 0.3), s * 0.8, s * 0.8, z + 2 * s, z + 3.6 * s, "Timber")
            else:
                G.cyl(q, 0.21, 0.21, z, z + 0.55, 6, "Hull", "Timber")


def lighter(G, c, yaw, z, rng):
    """A cargo lighter: a broad, low, mastless boat with crates on deck."""
    boat(G, c, yaw, z, L=3.3, W=1.2, mat="Hull")
    P = frame(c, yaw)
    for u in (-0.75, 0.0, 0.72):
        s = rng.uniform(0.2, 0.26)
        G.box(v2(P(u, rng.uniform(-0.12, 0.12), 0)), yaw + rng.uniform(-0.2, 0.2), s, s, z + 0.3, z + 0.3 + 2 * s, "Timber")


def bollards(G, pts, hw_q, step=2.2, z=0.9):
    """Iron bollards along the water edge of a quay (right of the polyline). Showcase only."""
    if lod(G) > 0:
        return
    for a, b in zip(pts, pts[1:]):
        dv = b - a
        ln = dv.length
        dn = dv.normalized()
        right = Vector((dn.y, -dn.x))
        k = max(1, int(ln / step))
        for i in range(k):
            p = a + dn * (ln * (i + 0.5) / k) + right * (hw_q - 0.3)
            G.cyl(p, 0.1, 0.12, z - 0.05, z + 0.3, 6, "Iron")


def pier(G, start, direction, length, width=1.2, z=0.75):
    if G.detail:
        return S4.pier(G, start, direction, length, width, z)
    d = direction.normalized()
    G.box(start + d * (length / 2), math.atan2(d.y, d.x), length / 2, width / 2, z - 0.16, z, "Timber")


def slipway(G, c, yaw, z_top, length=6.4, width=2.6):
    """A covered building slip: a stone ramp from the quay (z_top, local +v end) down into the water (local -v), an
    open timber shed over the upper part, a hull on the stocks, level on keel blocks."""
    P = frame(c, yaw)
    hw, hl, z_lo = width / 2, length / 2, -0.75
    top = [P(-hw, hl, z_top), P(hw, hl, z_top), P(hw, -hl, z_lo), P(-hw, -hl, z_lo)]
    bot = [P(-hw, hl, -1.7), P(hw, hl, -1.7), P(hw, -hl, -1.7), P(-hw, -hl, -1.7)]
    G.prism(bot, top, "Masonry", "Stone")

    def zr(v):
        return z_lo + (z_top - z_lo) * (v + hl) / length

    v0, v1 = -0.6, hl - 0.2                                           # the shed over the upper part
    zs = z_top + 2.5
    if G.detail:
        k = 3
        for i in range(k + 1):
            v = v0 + (v1 - v0) * i / k
            for s in (-1, 1):
                G.box(v2(P(s * (hw + 0.1), v, 0)), yaw, 0.09, 0.09, zr(v) - 0.3, zs, "Timber")
    G.box(v2(P(0, (v0 + v1) / 2, 0)), yaw, hw + 0.15, (v1 - v0) / 2 + 0.1, zs - 0.18, zs, "Timber")
    roof(G, v2(P(0, (v0 + v1) / 2, 0)), yaw + math.pi / 2, (v1 - v0) / 2 + 0.1, hw + 0.15, zs, 1.25, "gable",
         "RoofDark", "Timber", over=0.25)
    hc = P(0, (v0 + v1) / 2 + 0.2, 0)                                # the hull, bow to the water
    zk = zr(v1 - 0.4) + 0.12
    boat(G, v2(hc), yaw - math.pi / 2, zk, L=4.3, W=1.4)
    if G.detail:
        for u in (-1.4, 0.0, 1.4):                                    # keel blocks down to the ramp
            q = P(0, (v0 + v1) / 2 + 0.2 - u, 0)
            vq = (v0 + v1) / 2 + 0.2 - u
            G.box(v2(q), yaw, 0.18, 0.18, zr(vq) - 0.1, zk + 0.02, "Timber")
        if lod(G) == 0:
            for t in (-0.25, 0.25, 0.75):                             # frames not yet planked, at the stern
                for s in (-1, 1):
                    q = P(s * 0.62, (v0 + v1) / 2 + 0.2 + 1.2 + t, 0)
                    G.box(v2(q), yaw, 0.045, 0.045, zk + 0.3, zk + 0.85, "Timber")


def battery(G, c, face, z, guns=3, r=2.0):
    """A coastal battery: a half-moon masonry platform toward `face`, a parapet with embrasures, guns on carriages, a
    small powder store behind."""
    fa = math.atan2(face.y, face.x)
    n = 11
    arc = [Vector((c.x + r * math.cos(fa - math.pi / 2 + math.pi * k / (n - 1)),
                   c.y + r * math.sin(fa - math.pi / 2 + math.pi * k / (n - 1)))) for k in range(n)]
    z0, z1 = z - 0.7, z + 0.95
    G.prism([Vector((p.x, p.y, z0)) for p in scale_from(c, arc, 0.35)], [Vector((p.x, p.y, z1)) for p in arc], "Masonry", "Stone")
    gun_a = [fa + (g - (guns - 1) / 2) * 0.62 for g in range(guns)]
    if G.detail:
        inner = scale_from(c, arc, -0.32)
        for i in range(n - 1):
            am = fa - math.pi / 2 + math.pi * (i + 0.5) / (n - 1)
            if any(abs(am - ga) < 0.16 for ga in gun_a):
                continue
            q = [arc[i], arc[i + 1], inner[i + 1], inner[i]]
            G.prism([Vector((p.x, p.y, z1 - 0.01)) for p in q], [Vector((p.x, p.y, z1 + 0.5)) for p in q], "Masonry", "Stone")
        for ga in gun_a:
            dv = Vector((math.cos(ga), math.sin(ga), 0))
            base = Vector((c.x, c.y, z1)) + dv * (r - 1.0)
            G.box(v2(base), ga, 0.32, 0.22, z1, z1 + 0.28, "Timber")
            tube(G, base + UP * 0.38 - dv * 0.2, base + UP * 0.42 + dv * 1.35, 0.11, 6, "Iron")
    back = Vector((c.x, c.y)) - Vector((math.cos(fa), math.sin(fa))) * 0.9
    G.box(back, fa + math.pi / 2, 0.8, 0.55, z - 0.3, z1 + 1.1, "Masonry")
    roof(G, back, fa + math.pi / 2, 0.8, 0.55, z1 + 1.1, 0.5, "hip", "RoofDark", "Masonry", over=0.12)


# ---------------------------------------------------------------- the stronger fort
def fort_walls(G, c, z, Rf, gate_dir, n=5, wall_h=2.75):
    """settle_v4.fort, made to read as the island's strategic seat from the game camera: walls 2.75 high (was 2.2), a
    gun in the middle embrasure of every bastion face, a taller keep (5.0) with a bigger flag, a powder magazine.
    This part: walls, gate, guns, sentry boxes, barracks, magazine (a fort the game builds)."""
    yaw = math.atan2(gate_dir.y, gate_dir.x) + math.pi / n
    tr = bastion_trace(c, Rf, n, yaw)
    z0, z1 = z - 0.5, z + wall_h
    base = scale_from(c, tr, 0.5)
    G.prism([Vector((p.x, p.y, z0)) for p in base], [Vector((p.x, p.y, z1)) for p in tr], "Masonry")
    inner = scale_from(c, tr, -1.05)
    zc = z + 1.2
    ring_o = [Vector((p.x, p.y, z1)) for p in tr]
    ring_i = [Vector((p.x, p.y, z1)) for p in inner]
    for i in range(len(tr)):
        j = (i + 1) % len(tr)
        G.face([ring_o[i], ring_o[j], ring_i[j], ring_i[i]], "Stone", Vector((c.x, c.y, z1 - 5)))
    G.prism([Vector((p.x, p.y, zc)) for p in inner], [Vector((p.x, p.y, z1)) for p in inner], "Masonry", inward=True)
    G.face([Vector((p.x, p.y, zc)) for p in inner], "Path", Vector((c.x, c.y, zc - 5)))
    if G.detail:
        cord = scale_from(c, tr, 0.13)
        G.prism([Vector((p.x, p.y, z1 - 0.34)) for p in cord], [Vector((p.x, p.y, z1 - 0.18)) for p in cord], "Stone")
        par_i = scale_from(c, tr, -0.4)
        for i in range(len(tr)):
            j = (i + 1) % len(tr)
            a_o, b_o, a_i, b_i = tr[i], tr[j], par_i[i], par_i[j]
            face_edge = (i % 5) in (1, 2)
            segs = [(0.0, 1.0)]
            if face_edge:
                ln = (b_o - a_o).length
                k = max(2, int(ln / 1.25))
                segs = [(m / k + 0.09, (m + 1) / k - 0.09) for m in range(k)]
                gap = (k // 2) / k                                       # a gun in the middle embrasure
                g0 = a_o.lerp(b_o, gap)
                gi = a_i.lerp(b_i, gap)
                out = (g0 - gi).normalized()
                p0 = Vector((gi.x, gi.y, z1 + 0.3))
                G.box(v2(gi), math.atan2(out.y, out.x), 0.3, 0.2, z1, z1 + 0.22, "Timber")
                tube(G, p0 - Vector((out.x, out.y, 0)) * 0.25, Vector((g0.x, g0.y, z1 + 0.34)) + Vector((out.x, out.y, 0)) * 0.45,
                     0.11, 6, "Iron")
            for t0, t1 in segs:
                q = [a_o.lerp(b_o, t0), a_o.lerp(b_o, t1), a_i.lerp(b_i, t1), a_i.lerp(b_i, t0)]
                G.prism([Vector((p.x, p.y, z1 - 0.01)) for p in q], [Vector((p.x, p.y, z1 + 0.6)) for p in q], "Masonry", "Stone")
        for i in range(n):
            tip = tr[i * 5 + 2]
            sb = c + (tip - c) * (1.0 - 0.38 / (tip - c).length)
            G.cyl(sb, 0.32, 0.32, z1, z1 + 0.85, 6, "Masonry")
            G.cone(sb, 0.42, z1 + 0.85, z1 + 1.4, 6, "RoofDark")
    gd = gate_dir.normalized()
    gp = c + gd * (Rf * 0.62 * math.cos((2 * math.pi / n - 0.6) / 2) + 0.15)
    gy = math.atan2(gd.y, gd.x) + math.pi / 2
    G.box(gp, gy, 1.1, 0.8, z0, z1 + 0.95, "Masonry", "Stone")
    roof(G, gp, gy, 1.1, 0.8, z1 + 0.95, 0.75, "hip", "RoofDark", "Masonry")
    if G.detail:
        P = frame(gp, gy)
        G.face([P(-0.42, -0.83, z), P(0.42, -0.83, z), P(0.42, -0.83, z + 1.35), P(-0.42, -0.83, z + 1.35)], "Window",
               Vector((gp.x, gp.y, z)))
    side = Vector((-gd.y, gd.x))
    by = math.atan2(gd.y, gd.x)
    bp = c - side * 1.6                                                 # barracks
    G.box(bp, by, 1.05, 0.65, zc - 0.2, zc + 1.65, "WallStone")
    windows(G, frame(bp, by), 1.05, 0.65, zc, 1, door=False, cen=Vector((bp.x, bp.y, zc + 0.8)))
    roof(G, bp, by, 1.05, 0.65, zc + 1.65, 0.7, "hip", "Roof", "WallStone")
    mp = c - gd * 1.45                                                  # powder magazine at the back, low and vaulted
    G.box(mp, gy, 0.7, 0.5, zc - 0.2, zc + 1.0, "Masonry")
    roof(G, mp, gy, 0.7, 0.5, zc + 1.0, 0.55, "gable", "Stone", "Masonry", over=0.1)


def fort_keep(G, c, z, gate_dir, n=5):
    """The keep with its flag: the great port's permanent landmark, with or without the fort round it."""
    gd = gate_dir.normalized()
    gy = math.atan2(gd.y, gd.x) + math.pi / 2
    side = Vector((-gd.y, gd.x))
    zc = z + 1.2
    kc = c + side * 1.5                                                 # the keep
    kh = 5.0
    G.box(kc, gy, 1.3, 1.3, z - 0.4, zc + kh, "Masonry")       # down to the pad: stands with or without walls
    windows(G, frame(kc, gy), 1.3, 1.3, zc + 1.2, 3, door=False, cen=Vector((kc.x, kc.y, zc + 2.5)))
    roof(G, kc, gy, 1.3, 1.3, zc + kh, 1.7, "pyramid", "RoofDark", "Masonry", over=0.2)
    top = zc + kh + 1.7
    G.box(kc, 0.0, 0.06, 0.06, top - 0.3, top + 2.4, "Iron")
    P = frame(kc, gy)
    G.face([P(0.06, 0, top + 1.45), P(1.55, 0, top + 1.62), P(1.5, 0, top + 2.08), P(0.06, 0, top + 2.38)], "Flag")
    G.face([P(0.06, 0, top + 2.38), P(1.5, 0, top + 2.08), P(1.55, 0, top + 1.62), P(0.06, 0, top + 1.45)], "Flag")


def fort(G, c, z, Rf, rng, gate_dir, n=5, wall_h=2.75, parts="all"):
    """parts: all (the kit showcase), walls (the fort, shown when one is built), keep (always there). Forts are a
    gameplay piece (6 coin, +1 defence, one per island), so on the board the walls are their own object."""
    if parts in ("all", "walls"):
        fort_walls(G, c, z, Rf, gate_dir, n, wall_h)
    if parts in ("all", "keep"):
        fort_keep(G, c, z, gate_dir, n)
    return Rf + 3.5

