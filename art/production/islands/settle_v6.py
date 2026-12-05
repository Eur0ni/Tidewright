"""Island kit v6 settlement pieces (adds to settle_v5, which stays as it was).

built_fort: the fort a player builds (6 coin, +1 defence, one per island). Owner decision of 6 Dec (Q19, A): a fort
is never part of an island's base art; the board shows one only where the game says a fort stands. So there is no
permanent keep any more, and the ground of a fort site stays natural (no levelled plateau that would hint at a fort).

One architecture on every island kind, so a fort is recognised at a glance: a five-bastion trace in coursed masonry,
a cordon and parapet with embrasures, sentry boxes on the bastion tips, a gatehouse, a square keep with a pyramid roof
and the owner's flag ("FortFlag": the game tints it in the owner's colour), barracks and a powder magazine. Sized to
the island (Rf), and standing on its own foundation that follows the ground: the yard sits just above the highest rock
inside, and the battered masonry goes down to the ground at every corner, so on a hilltop it is a low plinth, on a
headland the sea side shows a tall foundation, and on the reef it rises from the shallows. The gate gets a ramp down to
the ground when the ground outside is lower.
"""
import math

from mathutils import Vector

import settle_v5 as S5
from settle_v5 import *  # noqa: F401,F403  (callers use settle_v6 in place of settle_v5)
from settle_v5 import bastion_trace, scale_from, frame, roof, windows, tube, v2
import settle_v4 as S4
import random

if "FortFlag" not in S4.SLOTS:                                       # the owner's flag: its own material slot
    S4.SLOTS.append("FortFlag")


def _g(L, p):
    return L.height(p.x, p.y)


def fort_level(L, c, Rf, gate_dir, n=5, sink=0.0):
    """The fort's reference height z (yard at z + 1.2) and the ground facts used by the checks and the facts file.
    sink: lower the yard by this much (a sea fort on a rock: a shorter foundation; the rock's top may show in the yard)."""
    gd = gate_dir.normalized()
    yaw = math.atan2(gd.y, gd.x) + math.pi / n
    tr = bastion_trace(c, Rf, n, yaw)
    inner = scale_from(c, tr, -1.05)
    samp = [c] + inner + [c + (p - c) * 0.5 for p in tr] + [c + (p - c) * 0.8 for p in inner]
    hi = max(_g(L, p) for p in samp)
    z = max(hi - 1.05 - sink, 0.35)                                  # the yard clears every rock; never at the waterline
    base = [_g(L, p) for p in scale_from(c, tr, 0.5)]
    return dict(z=z, ground_high=hi, ground_low=min(base), land=sum(1 for h in base if h > 0.05) / len(base),
                foundation=max(0.0, (z - 0.5) - (min(base) - 0.6)))


def rock_skirt(G, L, c, tr, z, z1, out_of, gd, seed=7):
    """Natural rock against the foot of the foundation wherever it stands high (a sea fort on a reef: Q21 review, the
    reef foundation was too bulky). Each wall segment gets a leaning wedge of rock: its inner edge on the battered face
    at 48-70% of the exposed height, sloping down and out into the shallows; neighbours overlap, heights vary. The
    gate side stays clear for the ramp. Fewer, wider wedges at the lower detail levels."""
    rng = random.Random(seed + int(c.x * 7 + c.y * 13))
    lv = S5.lod(G)
    step = 1 if lv == 0 else (2 if lv == 1 else 5)
    n = len(tr)
    made = 0
    for i in range(0, n, step):
        j = (i + step) % n
        a, b = tr[i], tr[j]
        mid = (a + b) / 2
        nrm = (mid - c).normalized()
        if nrm.dot(gd.normalized()) > 0.93:                            # the gate and its ramp
            continue
        g = _g(L, mid + nrm * 0.9)
        h = (z - 0.5) - g                                              # exposed foundation height at this segment
        if h < 0.7:
            continue
        zt = g + h * rng.uniform(0.48, 0.7)
        zb = min(g, 0.0) - 0.45
        depth = rng.uniform(0.9, 1.5) * min(1.0, 0.45 + 0.25 * h)
        span = (b - a)
        a2, b2 = a - span * 0.14, b + span * 0.14                      # overlap the neighbours: no gaps
        def face_off(zz):                                              # the battered face's offset at height zz
            z0 = min(z - 0.5, g - 0.6)
            out = out_of(z0)
            t = max(0.0, min(1.0, (z1 - zz) / max(z1 - z0, 0.1)))
            return out * t - 0.12
        oi_t, oi_b = face_off(zt), face_off(zb)
        ztop_out = zt - rng.uniform(0.45, 0.8) * min(h, 2.5) * 0.5
        bot = [Vector((p.x, p.y, zb)) for p in (a2 + nrm * oi_b, b2 + nrm * oi_b, b2 + nrm * (oi_b + depth), a2 + nrm * (oi_b + depth))]
        jt = rng.uniform(-0.12, 0.12)
        top = [Vector((p.x, p.y, hz)) for p, hz in ((a2 + nrm * oi_t, zt + jt), (b2 + nrm * oi_t, zt - jt),
                                                    (b2 + nrm * (oi_t + depth * 0.62), ztop_out), (a2 + nrm * (oi_t + depth * 0.62), ztop_out + jt))]
        G.prism(bot, top, "Rock", "Rock")
        made += 1
    return made


def built_fort(G, L, c, Rf, gate_dir, n=5, wall_h=2.6, sink=0.0, rocks=False):
    """The constructed fort (see the module notes). Returns the fort_level facts.
    sink and rocks: a sea fort's options (a lower yard, natural rock against the foot of the foundation)."""
    s = Rf / 6.0                                                     # the v5 fort was drawn at Rf 6
    info = fort_level(L, c, Rf, gate_dir, n, sink)
    z = info["z"]
    gd = gate_dir.normalized()
    yaw = math.atan2(gd.y, gd.x) + math.pi / n
    tr = bastion_trace(c, Rf, n, yaw)
    z1 = z + wall_h
    zc = z + 1.2
    # walls on a foundation that follows the ground: each corner goes down to its own ground, with a steady batter
    bot, top = [], []
    for p in tr:
        d = (p - c).normalized()
        g = _g(L, p + d * 0.5)
        z0 = min(z - 0.5, g - 0.6)
        out = 0.5 + 0.12 * ((z - 0.5) - z0)
        q = p + d * out
        bot.append(Vector((q.x, q.y, z0)))
        top.append(Vector((p.x, p.y, z1)))
    G.prism(bot, top, "Masonry")
    if rocks:
        info["rock_wedges"] = rock_skirt(G, L, c, tr, z, z1, lambda z0: 0.5 + 0.12 * ((z - 0.5) - z0), gd)
    if S5.lod(G) == 0:                                               # a plinth course where the foundation shows
        pl = scale_from(c, tr, 0.56)
        pl2 = scale_from(c, tr, 0.5)
        G.prism([Vector((p.x, p.y, z - 0.62)) for p in pl], [Vector((p.x, p.y, z - 0.42)) for p in pl2], "Stone")
    inner = scale_from(c, tr, -1.05)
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
            segs = [(0.0, 1.0)]
            if (i % 5) in (1, 2):                                    # the bastion faces: embrasures and a gun
                ln = (b_o - a_o).length
                k = max(2, int(ln / 1.25))
                segs = [(m / k + 0.09, (m + 1) / k - 0.09) for m in range(k)]
                gap = (k // 2) / k
                g0 = a_o.lerp(b_o, gap)
                gi = a_i.lerp(b_i, gap)
                o = (g0 - gi).normalized()
                p0 = Vector((gi.x, gi.y, z1 + 0.3))
                G.box(v2(gi), math.atan2(o.y, o.x), 0.3, 0.2, z1, z1 + 0.22, "Timber")
                tube(G, p0 - Vector((o.x, o.y, 0)) * 0.25, Vector((g0.x, g0.y, z1 + 0.34)) + Vector((o.x, o.y, 0)) * 0.45,
                     0.11, 6, "Iron")
            for t0, t1 in segs:
                q = [a_o.lerp(b_o, t0), a_o.lerp(b_o, t1), a_i.lerp(b_i, t1), a_i.lerp(b_i, t0)]
                G.prism([Vector((p.x, p.y, z1 - 0.01)) for p in q], [Vector((p.x, p.y, z1 + 0.6)) for p in q], "Masonry", "Stone")
        for i in range(n):
            tip = tr[i * 5 + 2]
            sb = c + (tip - c) * (1.0 - 0.38 / (tip - c).length)
            G.cyl(sb, 0.32, 0.32, z1, z1 + 0.85, 6, "Masonry")
            G.cone(sb, 0.42, z1 + 0.85, z1 + 1.4, 6, "RoofDark")
    # the gate, and a ramp down to the ground outside when it is lower
    gp = c + gd * (Rf * 0.62 * math.cos((2 * math.pi / n - 0.6) / 2) + 0.15)
    gy = math.atan2(gd.y, gd.x) + math.pi / 2
    gz0 = min(z - 0.5, _g(L, gp + gd * 0.9) - 0.6)
    G.box(gp, gy, 1.1, 0.8, gz0, z1 + 0.95, "Masonry", "Stone")
    roof(G, gp, gy, 1.1, 0.8, z1 + 0.95, 0.75, "hip", "RoofDark", "Masonry")
    if G.detail:
        P = frame(gp, gy)
        G.face([P(-0.42, -0.83, z), P(0.42, -0.83, z), P(0.42, -0.83, z + 1.35), P(-0.42, -0.83, z + 1.35)], "Window",
               Vector((gp.x, gp.y, z)))
    a = gp + gd * 0.8
    t, landing = 0.0, False
    while t < 4.5:                                                   # walk out until the ramp (1 in 2) meets the ground
        t += 0.25
        if _g(L, a + gd * t) >= z - 0.5 * t:
            break
        if z - 0.5 * t <= 0.75 and _g(L, a + gd * t) < 0.3:          # over water: a water gate with a landing stage
            landing = True
            break
    info["ramp"] = round(t, 2) if _g(L, a + gd * 0.3) < z - 0.2 else 0.0
    info["landing"] = landing
    if landing:
        lc = a + gd * (t + 0.7)
        G.box(lc, gy, 0.9, 0.7, min(_g(L, lc), -0.2) - 0.4, 0.7, "Masonry", "Stone")
    if info["ramp"]:
        e = a + gd * t
        ze = max(_g(L, e), z - 0.5 * t)
        sd = Vector((-gd.y, gd.x)) * 0.55
        ztop = [z, z, ze, ze]
        pts = [a - sd, a + sd, e + sd, e - sd]
        floor_z = min(_g(L, p) for p in pts) - 0.4
        G.prism([Vector((p.x, p.y, floor_z)) for p in pts], [Vector((p.x, p.y, h)) for p, h in zip(pts, ztop)],
                "Masonry", "Path")
    # inside: barracks, powder magazine, the keep with the owner's flag (all scaled with the fort)
    side = Vector((-gd.y, gd.x))
    by = math.atan2(gd.y, gd.x)
    bp = c - side * 1.6 * s
    G.box(bp, by, 1.05 * s, 0.65 * s, zc - 0.2, zc + 1.65 * max(s, 0.8), "WallStone")
    if G.detail:
        windows(G, frame(bp, by), 1.05 * s, 0.65 * s, zc, 1, door=False, cen=Vector((bp.x, bp.y, zc + 0.8)))
    roof(G, bp, by, 1.05 * s, 0.65 * s, zc + 1.65 * max(s, 0.8), 0.7 * s, "hip", "Roof", "WallStone")
    mp = c - gd * 1.45 * s
    G.box(mp, gy, 0.7 * s, 0.5 * s, zc - 0.2, zc + 1.0, "Masonry")
    roof(G, mp, gy, 0.7 * s, 0.5 * s, zc + 1.0, 0.55 * s, "gable", "Stone", "Masonry", over=0.1)
    kc = c + side * 1.5 * s
    kw = 1.3 * max(s, 0.78)
    kh = 5.0 * max(s, 0.8)
    G.box(kc, gy, kw, kw, zc - 0.2, zc + kh, "Masonry")
    if G.detail:
        rows = 1 + int((kh - 1.2 - 0.42 - 0.85) / 1.45)              # only window rows that fit below the roof
        windows(G, frame(kc, gy), kw, kw, zc + 1.2, rows, door=False, cen=Vector((kc.x, kc.y, zc + 2.5)))
    rh = 1.7 * max(s, 0.8)
    roof(G, kc, gy, kw, kw, zc + kh, rh, "pyramid", "RoofDark", "Masonry", over=0.2)
    tp = zc + kh + rh
    # the owner's flag; twice the size at LOD2 (beyond 300 studs), where the fort is a few pixels and the flag is what
    # says "fort, owned by ..." (Q21 review: forts must stay recognisable at full-board zoom)
    f = 2.0 if S5.lod(G) == 2 else 1.0
    G.box(kc, 0.0, 0.06 * f, 0.06 * f, tp - 0.3, tp + 2.4 * f, "Iron")
    P = frame(kc, gy)
    G.face([P(0.06 * f, 0, tp + 1.45 * f), P(1.55 * f, 0, tp + 1.62 * f), P(1.5 * f, 0, tp + 2.08 * f), P(0.06 * f, 0, tp + 2.38 * f)], "FortFlag")
    # the back face a hair behind the front one: two faces in the same place shadow each other (a black flag in
    # Cycles from some sides) and flicker in Roblox
    d = 0.015 * f
    G.face([P(0.06 * f, d, tp + 2.38 * f), P(1.5 * f, d, tp + 2.08 * f), P(1.55 * f, d, tp + 1.62 * f), P(0.06 * f, d, tp + 1.45 * f)], "FortFlag")
    return info
