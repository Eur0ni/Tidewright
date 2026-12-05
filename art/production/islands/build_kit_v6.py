"""Island environment kit v6 (6 Dec 2026): kit v5 after the owner's Q19 decisions. Landforms, towns and harbors as in
v5 (same seeds, same plans); what changed:
- forts appear only when a player builds one (decision A): no permanent fort or keep in any island's base art, and no
  levelled plateau at the fort site (the ground stays natural, kept clear of buildings and trees). Every kind has a
  fort construction site: home on the north hill over the town, great port on the NE hilltop, cove on the
  tip of its west arm, reef on the main rock (a sea fort). The fort (settle_v6.built_fort) is one architecture everywhere, sized
  to the island, on a foundation that follows the ground; collections Forts_LOD0/1/2, one object per island and level;
- the great port's coastal gun battery is now a watchtower (a battery reads as defence); the home's watchtower moves
  from the north hill (now the fort site) to the east headland, across the harbor mouth from the lighthouse;
- the reef's beacon moves to the east rise and the wreck a little west, to free the main rock for the fort.

  blender -b --factory-startup --python build_kit_v6.py [-- ascii=great]
  -> kit_v6/kit_v6.blend (collections LOD0, LOD1, LOD2, Forts_LOD0/1/2, Rings), kit_v6/kit-v6-facts.json
  ascii=<kind>: print a height map of that island with its plan marks and stop (a quick placement check).
Game sizes kept (radius 22 / 19 / 14 / 13, height 9 / 8 / 6 / 4); every island inside its ownership ring.
"""
import json
import math
import os
import random
import sys

import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "vegetation"))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import landform_v4 as LF
import settle_v6 as S
import pines2 as P2
from mathutils import Vector

V = LF.V
OUT = os.path.join(HERE, "kit_v6")
ARGS = dict(a.split("=", 1) for a in (sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []) if "=" in a)
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
SEAT = "009E73"
SIZE = {"home": 22, "great": 19, "cove": 14, "reef": 13}
HEIGHT = {"home": 9, "great": 8, "cove": 6, "reef": 4}
OFFSET = {"home": Vector((-110, 0, 0)), "great": Vector((-40, 0, 0)), "cove": Vector((25, 0, 0)), "reef": Vector((80, 0, 0))}
LOD0_TRIS = {"home": 7000, "great": 6500, "cove": 4200, "reef": 3800}
LOD1_TRIS = {"home": 2100, "great": 1600, "cove": 1700, "reef": 1500}     # terrain share of the 3-5k LOD1
LOD2_TRIS = {"home": 540, "great": 560, "cove": 480, "reef": 420}        # terrain share of the 600-1,500 LOD2


def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in sc.collection.children:
        sc.collection.children.link(c)
    return c


C0 = C1 = CB = CR = F0 = F1 = FB = None                                           # made in main()


# ---------------------------------------------------------------- the four landforms
def home():
    L = LF.Land("home", 22, 9, 404)
    L.lobes = [(V(0, 2), 16.5, 14.0, 0.2), (V(-12.5, -9), 7.2, 4.4, -0.85), (V(11.5, -8.5), 6.8, 4.6, 0.75),
               (V(7.0, 11.0), 8.0, 5.2, 0.5)]
    L.cuts = [(V(0.3, -13.8), 4.4, 8.2, 0.06), (V(-18.2, 4.5), 2.8, 2.0, 0.3)]
    L.hills = [(V(4, 8.5), 7.4, 10.0), (V(-9, 4), 3.6, 6.0), (V(-14, -10), 2.2, 3.4), (V(12, -8), 1.8, 3.4)]
    L.valleys = [([V(1.5, 5.5), V(0.5, 0), V(0, -6)], 3.0, 4.0)]
    L.beaches = [(V(-17.0, 4.5), 3.6)]
    L.quays = [([V(-4.2, -7.6), V(-1.6, -6.3), V(1.8, -6.3), V(4.4, -7.7)], 1.2, 0.9)]
    L.stacks = [(V(-16.0, 12.0), 1.5, 4.6), (V(-19.5, 8.0), 0.9, 2.8), (V(19.0, -1.0), 1.1, 3.0)]
    L.dip = V(0.05, 0.1)
    plan = dict(
        weather=V(0, 1), anchor=V(0, -5.5), town_n=15, town_box=(-10.5, 10.5, -7.5, 6.5), town_h=(0.8, 6.8),
        specials=["warehouse", "warehouse", "custom"],
        landmarks=[("lighthouse", V(-14.2, -10.0), 2.2, V(1, 0.4)), ("watchtower", V(12.0, -8.4), 1.7, None)],
        paths=[[V(0, -6.2), V(0.4, -3.0), V(1.8, 1.0), V(3.2, 4.8), V(4.2, 7.4)],
               [V(-3.8, -7.0), V(-7.0, -6.6), V(-10.2, -7.9), V(-12.4, -9.2)]],
        piers=[(V(1.9, -7.4), V(0.12, -1), 4.2)], boats=[(V(3.1, -9.6), 1.45), (V(-1.4, -10.4), 1.7)],
        fort=(V(4.0, 8.8), 5.0, 2.6),                                  # the north hill, over the town
        trees=44, tree_box=(-14, 16, -1, 16), boulders=18)
    return L, plan


def great():
    L = LF.Land("great", 19, 8, 702)
    L.lobes = [(V(0, 1.0), 15.0, 12.0, -0.1), (V(9.0, 7.8), 7.6, 6.6, 0.4), (V(-11.0, -8), 6.4, 3.8, -0.55),
               (V(9.5, -6.5), 5.0, 4.0, 0.6)]
    L.cuts = [(V(0.8, -12.6), 6.8, 4.9, 0.12)]
    L.hills = [(V(8.5, 7.0), 6.2, 9.0), (V(-6, 5), 3.0, 7.0), (V(0, 6), 1.8, 6.0)]
    L.valleys = [([V(0, 4), V(-0.5, -1), V(0, -6)], 1.2, 5.5)]
    L.beaches = [(V(-15.0, 2.0), 3.4)]
    QUAY = [V(-6.6, -9.2), V(-2.5, -7.9), V(2.5, -7.8), V(6.6, -9.0)]
    L.quays = [(QUAY, 1.85, 0.9)]                                  # half a stud into the basin, a working apron
    L.moles = [([V(10.2, -8.6), V(8.9, -12.6), V(5.6, -15.0)], 0.85, 0.8)]
    L.stacks = [(V(17.0, 2.5), 1.0, 3.2)]
    L.dip = V(0.07, 0.04)
    plan = dict(
        weather=V(0.5, 1), anchor=V(0, -6.5), town_n=4, town_box=(-13.5, 4.5, -6.0, 6.5), town_h=(0.8, 5.8),
        specials=["gwh", "gwh", "custom", "gwh"], town_kinds=("row", "town", "row", "house", "town"),
        wf_gap=0.3, fort=(V(8.5, 7.0), 5.6, 2.75),               # the NE hilltop
        landmarks=[("harbor_light", V(5.6, -15.0), 0.0, None), ("watchtower", V(11.6, -7.0), 1.9, None)],
        paths=[[V(1.6, -5.6), V(1.6, -3.0), V(2.8, 0.6), V(4.6, 3.0)]],     # the street up from the crane
        piers=[(V(-2.8, -9.65), V(-0.05, -1), 3.0), (V(3.6, -9.5), V(0.12, -1), 3.0)],
        cranes=[(V(0.4, -8.7), -0.6)], quay_line=(QUAY, 1.85),
        cargo=[(V(-4.6, -8.3), -0.3), (V(1.9, -7.5), 0.0), (V(4.9, -8.2), -0.28)],     # on the apron, not the fronts
        lighters=[(V(-0.4, -10.45), 0.0), (V(6.4, -11.3), -0.28)],
        boats=[(V(-2.6, -14.6), 1.9), (V(1.8, -12.6), 1.2)],
        slip=(V(-7.2, -12.4), math.pi / 2, 5.6), timber=[(V(-11.2, -8.6), 0.3)],
        blocks=[("row", V(-4.0, 1.2), 0.05, 6.9, 3.1), ("row", V(-9.9, 4.6), -math.pi / 2, 6.4, 3.0)],                          # terrace rows along the contours
        trees=10, tree_box=(-14, -3, -1, 12), boulders=10)
    return L, plan


def cove():
    L = LF.Land("cove", 14, 6, 303)
    L.lobes = [(V(0, 1.0), 12.0, 10.3, 0.05), (V(-9.2, -6.2), 3.5, 2.5, -0.9), (V(8.8, -5.8), 3.3, 2.3, 0.8)]
    L.cuts = [(V(0.3, -5.4), 6.3, 6.5, 0.0)]
    L.hills = [(V(0.5, 7.4), 4.6, 4.6), (V(-7.5, 2.5), 2.6, 3.8), (V(7.2, 2.0), 2.2, 3.8)]
    L.valleys = [([V(0, 6.0), V(0, 3.0), V(0, 0.0)], 2.0, 3.4)]     # a gentle valley down to the beach
    L.beaches = [(V(0.2, 1.3), 5.6)]
    L.stacks = [(V(12.0, -7.2), 0.7, 1.6)]                         # the west stack made room for the fort
    L.base = 0.5
    L.coast_amp = 1.0
    L.step = 1.2
    plan = dict(
        weather=V(0, 1), anchor=V(0, 1.6), town_n=6, town_box=(-7.0, 7.0, 1.5, 5.8), town_h=(0.8, 4.6),
        specials=["hut"], town_kinds=("cottage", "cottage", "hut"),
        landmarks=[("windmill", V(0.6, 7.2), 1.7, V(0, -1))],
        paths=[[V(0.2, 0.9), V(0.3, 3.4), V(0.6, 5.6)]],
        piers=[(V(3.4, -0.6), V(0.18, -1), 3.8)],
        beach_boats=[(V(-2.2, -0.2), 1.75), (V(0.6, -0.6), 1.5), (V(-4.0, 0.4), 1.95)],
        boats=[(V(5.0, -3.0), 1.4)], racks=[(V(-1.2, 1.4), 0.1), (V(2.0, 1.5), -0.15)],
        fort=(V(-8.4, -4.6), 3.6, 2.3),                                # the tip of the west arm, at the cove mouth
        trees=24, tree_box=(-12, 12, -8, 10), boulders=12)
    return L, plan


def reef():
    L = LF.Land("reef", 13, 4, 505)
    a = 0.5
    L.lobes = [(V(-4.5, 3.0), 6.6, 2.4, a), (V(3.0, -1.0), 7.6, 2.8, a), (V(7.5, 6.0), 4.0, 1.6, a),
               (V(-6.5, -6.0), 3.8, 1.6, a), (V(9.0, -7.0), 2.3, 1.2, a)]
    L.hills = [(V(2.5, -0.8), 2.8, 4.0), (V(-4.5, 3.0), 1.9, 3.5), (V(7.5, 6.0), 1.2, 2.6), (V(-6.5, -6.0), 1.1, 2.4),
               (V(9.0, -7.0), 0.8, 1.8)]
    L.base = 0.6
    L.coast_amp = 0.8
    L.gully = 0.6
    L.dip = V(0.26, -0.13)
    L.step = 0.9
    L.shelf = (0.55, 3.0, 2.8, 5.5, 10.0)
    L.inland_ledges = 0.6
    plan = dict(
        weather=V(-0.5, 1), anchor=None, town_n=0,
        landmarks=[("beacon", V(7.3, 5.8), 1.2, None)],     # the east rise
        wreck=(V(-2.0, 1.9), a), trees_at=[(V(-5.2, 3.4), 2.6), (V(-3.6, 2.6), 2.2), (V(-6.2, -5.6), 2.0)],
        fort=(V(3.4, -1.2), 3.8, 2.4, dict(sink=0.85, rocks=True)),     # the main rock: a sea fort; Q21 review: less bulk, on the rocks
        trees=0, boulders=16)
    return L, plan


# ---------------------------------------------------------------- planning
def overlaps(a, b):
    """Separating-axis test for two convex quads (lists of 2D points); b may be a circle ('c', centre, radius)."""
    if isinstance(b, tuple) and b[0] == "c":
        c, r = b[1], b[2]
        inside = all((q.x - p.x) * (c.y - p.y) - (q.y - p.y) * (c.x - p.x) >= 0 for p, q in zip(a, a[1:] + a[:1]))
        return inside or min(LF.seg(c, p, q)[0] for p, q in zip(a, a[1:] + a[:1])) < r
    for poly in (a, b):
        for i in range(len(poly)):
            p, q = poly[i], poly[(i + 1) % len(poly)]
            n = Vector((q.y - p.y, p.x - q.x))
            pa = [n.dot(x) for x in a]
            pb = [n.dot(x) for x in b]
            if max(pa) < min(pb) or max(pb) < min(pa):
                return False
    return True


def plan_town(L, plan, rng, taken):
    """Building plots on the slopes round the harbor: the long side along the contour, the door downhill, a terrace pad
    cut into the slope for each; closest to the quay first (warehouses and the custom house there)."""
    if not plan.get("town_n"):
        return []
    x0, x1, y0, y1 = plan["town_box"]
    hlo, hhi = plan["town_h"]
    anchor = plan["anchor"]
    cands = []
    y = y0
    while y <= y1:
        x = x0
        while x <= x1:
            p = V(x + rng.uniform(-0.7, 0.7), y + rng.uniform(-0.7, 0.7))
            cands.append(p)
            x += 2.1
        y += 2.1
    cands.sort(key=lambda p: (p - anchor).length + rng.uniform(0, 2.2))
    specials = list(plan.get("specials", []))
    pool = plan.get("town_kinds", ("cottage", "house", "house", "town", "ell", "cottage", "town"))
    out = []
    why = plan.setdefault("why", {})

    def no(reason):
        why[reason] = why.get(reason, 0) + 1

    for p in cands:
        if len(out) >= plan["town_n"]:
            break
        def on_quay(q):
            return any(LF.poly(q, pts)[0] < hw_q for pts, hw_q, _ in L.quays)

        def coast(q):                                               # the quay counts as land
            return 2.0 if on_quay(q) else L.coast(q)

        h = L.height(p.x, p.y)
        if not (hlo <= h <= hhi) or coast(p) < 1.6:
            no("height/coast")
            continue
        g = L.grad(p.x, p.y, 1.2)                                   # over 2.4 studs: ledge risers do not count
        if g.length > 0.95:
            no("slope")
            continue
        # a special (warehouse, custom house) only near the quay; else up to three kinds, the smallest last
        tries = ([specials[0]] if specials and (p - anchor).length < 8.0 else []) + rng.sample(list(pool), min(2, len(pool)))
        tries.append("hut" if "hut" in pool else "cottage")
        for kind in tries:
            seed = rng.randrange(1 << 30)
            w, d, _ = S.dims(kind, random.Random(seed))
            hw, hd = S.footprint(kind, w, d)
            yaw = math.atan2(g.y, g.x) + math.pi / 2 if g.length > 0.06 else math.atan2(anchor.y - p.y, anchor.x - p.x) + math.pi / 2
            if kind in ("warehouse", "custom", "gwh"):               # face the quay
                yaw = math.atan2(anchor.y - p.y, anchor.x - p.x) + math.pi / 2
            yaw += rng.uniform(-0.12, 0.12)
            fp = S.rect(p, yaw, hw + 0.35, hd + 0.35)
            if any(overlaps(fp, t) for t in taken):
                no("overlap")
                continue
            corners = S.rect(p, yaw, hw, hd)
            if min(coast(q) for q in corners) < 0.9:
                no("corner at coast")
                continue
            cs = [L.height(q.x, q.y) for q in corners] + [h]
            z = sum(cs) / len(cs)
            if max(cs) - z > 2.6 or z - min(cs) > 2.6:              # terraces with retaining walls are the look
                no("too steep")
                continue
            z = max(z, 0.9)
            pad = dict(c=p, yaw=yaw, hw=hw + 0.25, hd=hd + 0.25, z=z, m=0.15, b=0.35)
            L.pads.append(pad)
            taken.append(fp)
            out.append(dict(kind=kind, c=p, yaw=yaw, z=z, w=w, d=d, seed=seed, pad=pad))
            if specials and kind == specials[0]:
                specials.pop(0)
            break
    return out


def plan_waterfront(L, plan, rng, taken):
    """The harbor front: warehouses and the custom house in a row just behind each quay, long side along the quay,
    doors to the water (a harbor town's first row), before the town fills the slope above."""
    out = []
    specials = list(plan.get("specials", []))
    for pts, hw_q, zq in L.quays:
        total = sum((b - a).length for a, b in zip(pts, pts[1:]))
        t = 0.6
        while specials and t < total - 0.6:
            kind = specials[0]
            seed = rng.randrange(1 << 30)
            w, d, _ = S.dims(kind, random.Random(seed))
            hw, hd = S.footprint(kind, w, d)
            s_acc, p, dirv = 0.0, None, None                         # the point at distance t + hw along the quay
            for a, b in zip(pts, pts[1:]):
                ln = (b - a).length
                if s_acc + ln >= t + hw:
                    dirv = (b - a).normalized()
                    p = a + dirv * (t + hw - s_acc)
                    break
                s_acc += ln
            if p is None:
                break
            left = V(-dirv.y, dirv.x)
            c = p + left * (hw_q + hd + 0.15)
            yaw = math.atan2(dirv.y, dirv.x)
            fp = S.rect(c, yaw, hw + 0.2, hd + 0.2)
            corners = S.rect(c, yaw, hw, hd)
            cs = [L.height(q.x, q.y) for q in corners]
            wf = plan.setdefault("why_wf", {})
            r = ("overlap" if any(overlaps(fp, x) for x in taken) else "water" if min(L.coast(q) for q in corners) <= -0.5
                 else "steep %.1f" % (max(cs) - zq) if max(cs) - zq >= 3.2 else "")
            if r:
                wf[r.split(" ")[0]] = wf.get(r.split(" ")[0], 0) + 1
            if not r:
                z = zq + 0.05
                pad = dict(c=c, yaw=yaw, hw=hw + 0.2, hd=hd + 0.2, z=z, m=0.1, b=0.35)
                L.pads.append(pad)
                L.stone_pads.append(dict(c=c, yaw=yaw, hw=hw + 0.2, hd=hd + 0.2, z=z, m=0.0, b=0.0))
                taken.append(fp)
                out.append(dict(kind=kind, c=c, yaw=yaw, z=z, w=w, d=d, seed=seed, pad=pad))
                specials.pop(0)
                t += 2 * hw + plan.get("wf_gap", 0.5)
            else:
                t += 0.7
    plan["specials"] = specials                                       # whatever did not fit goes to the town
    return out


def plan_blocks(L, plan, rng, taken):
    """Hand-placed blocks (the great port's terrace rows along the contours): a pad cut and filled to the mean of the
    corners; the spread is kept for the facts (retaining walls show where it is large)."""
    out = []
    why = plan.setdefault("why_blocks", {})
    for kind, c, yaw, w, d in plan.get("blocks", []):
        hw, hd = S.footprint(kind, w, d)
        fp = S.rect(c, yaw, hw + 0.3, hd + 0.3)
        if any(overlaps(fp, t) for t in taken):
            why["overlap"] = why.get("overlap", 0) + 1
            continue
        corners = S.rect(c, yaw, hw, hd)
        cs = [L.height(q.x, q.y) for q in corners] + [L.height(c.x, c.y)]
        z = max(sum(cs) / len(cs), 0.9)
        why["spread %.1f" % (max(cs) - min(cs))] = 1
        pad = dict(c=c, yaw=yaw, hw=hw + 0.25, hd=hd + 0.25, z=z, m=0.15, b=0.35)
        L.pads.append(pad)
        taken.append(fp)
        out.append(dict(kind=kind, c=c, yaw=yaw, z=z, w=w, d=d, seed=rng.randrange(1 << 30), pad=pad))
    return out


def reserve_path(pts, taken, w=1.5):
    for a, b in zip(pts, pts[1:]):
        m = (a + b) / 2
        taken.append(S.rect(m, math.atan2(b.y - a.y, b.x - a.x), (b - a).length / 2 + 0.3, w / 2))


def place_trees(L, plan, rng, keep_out, taken):
    out = []
    for p, h in plan.get("trees_at", []):
        out.append((p, h, "windswept"))
    n = plan.get("trees", 0)
    if not n:
        return out
    x0, x1, y0, y1 = plan["tree_box"]
    wx = plan["weather"].normalized()
    tries = 0
    while len(out) < n and tries < n * 80:
        tries += 1
        p = V(rng.uniform(x0, x1), rng.uniform(y0, y1))
        if L.fbm(p, 0.13, 2, salt=31) < -0.05 and rng.random() < 0.85:          # groves, not an even sprinkle
            continue
        h = L.height(p.x, p.y)
        if h < 1.0 or L.coast(p) < 1.6 or L.grad(p.x, p.y).length > 0.8:
            continue
        if any((p - c).length < r for c, r in keep_out):
            continue
        if any(L.pad_sd(p, pd) < 1.0 for pd in L.pads):
            continue
        sq = S.rect(p, 0.0, 0.5, 0.5)
        if any(overlaps(sq, t) for t in taken if not isinstance(t, tuple)):
            continue
        if any((p - q).length < 1.7 for q, _, _ in out):
            continue
        weather_side = p.dot(wx) / L.R
        if weather_side > 0.45 and L.coast(p) < 4.5:
            kind, ht = "windswept", rng.uniform(2.6, 3.8)
        elif rng.random() < 0.3:
            kind, ht = "young", rng.uniform(2.2, 3.2)
        elif plan.get("anchor") is not None and (p - plan["anchor"]).length < 10 and rng.random() < 0.6:
            kind, ht = "umbrella", rng.uniform(3.6, 5.0)
        else:
            kind, ht = "maritime", rng.uniform(3.8, 5.4)
        out.append((p, ht, kind))
    return out


def boulders(L, n, rng, G):
    placed, tries = 0, 0
    while placed < n and tries < n * 200:
        tries += 1
        a = rng.uniform(0, 2 * math.pi)
        r = rng.uniform(0.3, 1.0) * L.Rg
        p = V(r * math.cos(a), r * math.sin(a))
        h = L.height(p.x, p.y)
        if not -0.45 < h < 0.35 or L.stone_zone(p) or L.beach_k(p) > 0.2:
            continue
        if any(L.pad_sd(p, pd) < 1.5 for pd in L.pads):
            continue
        S.boulder(G, p, rng.uniform(0.35, 0.95), h - 0.1, rng)
        placed += 1
    return placed


# ---------------------------------------------------------------- building one island
def dress(L, plan, town, level, rng_seed, trees_list, fort_parts="all"):
    """All the built things of one island into one Geo at a detail level (0 showcase, 1 gameplay, 2 board); the same
    decisions at every level."""
    G = S.make_geo(level)
    rng = random.Random(rng_seed)
    walls = 0
    for b in town:
        S.building(G, b["kind"], b["c"], b["yaw"], b["z"], random.Random(b["seed"]), w=b["w"], d=b["d"])
        walls += S.retaining(G, L, b["pad"], b["z"])
    for kind, c, r, face in plan.get("landmarks", []):
        z = L.height(c.x, c.y)
        if kind == "lighthouse":
            S.lighthouse(G, c, z, random.Random(7), face)
        elif kind == "watchtower":
            S.watchtower(G, c, z)
        elif kind == "windmill":
            S.windmill(G, c, z, face)
        elif kind == "beacon":
            S.beacon(G, c, z)
        elif kind == "harbor_light":
            S.harbor_light(G, c, 0.8)
        elif kind == "battery":
            S.battery(G, c, face, z)
    if level < 2:
        for pts in plan.get("paths", []):
            S.path(G, L, pts)
    for st, d, ln in plan.get("piers", []):
        S.pier(G, st, d, ln)
    for c, yaw in plan.get("cranes", []):
        S.crane(G, c, yaw, L.height(c.x, c.y))
    if level < 2:
        for i, (c, yaw) in enumerate(plan.get("cargo", [])):
            S.cargo(G, c, yaw, L.height(c.x, c.y), random.Random(500 + i))
    for i, (c, yaw) in enumerate(plan.get("lighters", [])):
        S.lighter(G, c, yaw, 0.02, random.Random(600 + i))
    if plan.get("quay_line"):
        S.bollards(G, plan["quay_line"][0], plan["quay_line"][1])
    if plan.get("slip"):
        c, yaw, ln = plan["slip"]
        S.slipway(G, c, yaw, 0.9, length=ln)
    for c, yaw in plan.get("timber", []):
        S.timber_stack(G, c, yaw, L.height(c.x, c.y))
    for c, yaw in plan.get("boats", []):
        S.boat(G, c, yaw, 0.02)
    for c, yaw in plan.get("beach_boats", []):
        S.boat(G, c, yaw, L.height(c.x, c.y) + 0.12)
    for c, yaw in plan.get("racks", []):
        S.net_rack(G, c, yaw, L.height(c.x, c.y))
    if plan.get("wreck"):
        c, yaw = plan["wreck"]
        S.wreck(G, c, yaw, 0.0)
    n_b = plan.get("boulders", 0)
    nb = boulders(L, (n_b, n_b // 2, 0)[level], rng, G)
    return G, walls, nb


def fort_gate(plan):
    fc = plan["fort"][0]
    return (plan["anchor"] - fc) if plan.get("anchor") is not None else V(0, -1)


def fort_geo(L, plan, level):
    """The constructed fort of this island at a detail level (its own object: shown only when the game has a fort)."""
    fc, Rf, wh = plan["fort"][:3]
    opts = plan["fort"][3] if len(plan["fort"]) > 3 else {}            # a sea fort's options (the reef)
    G = S.make_geo(level)
    info = S.built_fort(G, L, fc, Rf, fort_gate(plan), 5, wh, **opts)
    return G, info


def fort_conflicts(L, plan):
    """What would stand inside a built fort: landmarks, the wreck, piers, boats, harbor works (empty = clear)."""
    if not plan.get("fort"):
        return []
    fc, Rf = plan["fort"][:2]
    bad = []
    for k2, c, r, face in plan.get("landmarks", []):
        if (c - fc).length < Rf + max(r, 0.8) + 0.3:
            bad.append("%s %.1f" % (k2, (c - fc).length))
    if plan.get("wreck") and (plan["wreck"][0] - fc).length < Rf + 2.0:
        bad.append("wreck %.1f" % (plan["wreck"][0] - fc).length)
    for st, d, ln in plan.get("piers", []):
        for t in (0.0, 0.5, 1.0):
            if (st + d.normalized() * ln * t - fc).length < Rf + 0.6:
                bad.append("pier")
                break
    for key, r in (("boats", 1.4), ("beach_boats", 1.2), ("lighters", 1.2), ("cranes", 1.0), ("cargo", 1.0),
                   ("timber", 1.0), ("racks", 0.8)):
        for c, _ in plan.get(key, []):
            if (c - fc).length < Rf + r:
                bad.append("%s %.1f" % (key, (c - fc).length))
    if plan.get("slip") and (plan["slip"][0] - fc).length < Rf + 3.0:
        bad.append("slip")
    return bad


def blob(G, c, r, z0, z1, n=6, mat="Pine", phase=0.0):
    """A rounded crown mass: a six-sided double cone, its widest ring 40% up (12 triangles)."""
    zm = z0 + 0.4 * (z1 - z0)
    ring = [Vector((c.x + r * math.cos(phase + 2 * math.pi * k / n), c.y + r * math.sin(phase + 2 * math.pi * k / n), zm)) for k in range(n)]
    top, bot, mid = Vector((c.x, c.y, z1)), Vector((c.x, c.y, z0)), Vector((c.x, c.y, zm))
    for k in range(n):
        G.face([ring[k], ring[(k + 1) % n], top], mat, mid)
        G.face([ring[(k + 1) % n], ring[k], bot], mat, mid)


def mid_trees(L, trees_list, name, coll, wind=(0.0, -1.0)):
    """LOD1 trees (closest gameplay zoom): a bare 3-sided trunk and rounded crown masses like the showcase pines'
    (umbrella: one flat mass; maritime and windswept: a top mass and a smaller side mass, leaning downwind; young: one
    tall mass), about 18-30 triangles."""
    G = S.Geo(detail=False)
    wv = V(*wind)
    side = V(-wv.y, wv.x)
    for i, (p, ht, kind) in enumerate(trees_list):
        z = L.height(p.x, p.y) - 0.1
        lean = wv * (ht * 0.14 if kind == "windswept" else ht * 0.04)
        top = p + lean
        ph = i * 0.7
        G.cyl(p, 0.1, 0.07, z, z + ht * 0.72, 3, "Trunk")
        if kind == "umbrella":
            blob(G, top, ht * 0.45, z + ht * 0.66, z + ht, phase=ph)
        elif kind == "young":
            blob(G, top, ht * 0.26, z + ht * 0.3, z + ht, phase=ph)
        else:
            blob(G, top, ht * 0.3, z + ht * 0.56, z + ht, phase=ph)
            blob(G, p + lean * 0.6 + side * (ht * 0.16 * (1 if i % 2 else -1)), ht * 0.2, z + ht * 0.48, z + ht * 0.78, phase=ph + 0.5)
    return (G.to_object(name, coll) if trees_list else None), len(trees_list)


def ascii_map(L, plan, town, step=1.0):
    """Height map, one character per stud: ~ water, . under 1, digits = height, # quay/pad; plan marks on top."""
    marks = {}
    for b in town:
        marks[(round(b["c"].x), round(b["c"].y))] = b["kind"][0].upper()
    for key, ch in (("cranes", "K"), ("cargo", "c"), ("lighters", "l"), ("boats", "b")):
        for c, _ in plan.get(key, []):
            marks[(round(c.x), round(c.y))] = ch
    if plan.get("slip"):
        c = plan["slip"][0]
        marks[(round(c.x), round(c.y))] = "S"
    for kind, c, r, face in plan.get("landmarks", []):
        marks[(round(c.x), round(c.y))] = kind[0].upper()
    if plan.get("fort"):
        c = plan["fort"][0]
        marks[(round(c.x), round(c.y))] = "F"
    lim = int(L.Rg) + 1
    for y in range(lim, -lim - 1, -1):
        row = ""
        for x in range(-lim, lim + 1):
            if (x, y) in marks:
                row += marks[(x, y)]
                continue
            h = L.height(x, y)
            row += "~" if h < 0 else ("." if h < 1 else str(min(9, int(h))))
        print("%4d %s" % (y, row))
    print("     x from %d to %d" % (-lim, lim))


def board_trees(L, trees_list, name, coll, every=2):
    """Board LOD trees: one six-sided crown cone each (about 10 triangles); at 600 studs a pine is 2-3 pixels."""
    G = S.Geo(detail=False)
    k = 0
    for i, (p, ht, kind) in enumerate(trees_list):
        if i % every:
            continue
        z = L.height(p.x, p.y)
        r = ht * (0.42 if kind == "umbrella" else 0.3)
        G.cone(p, r, z + ht * (0.45 if kind == "umbrella" else 0.3), z + ht, 6, "Pine")
        k += 1
    return (G.to_object(name, coll) if k else None), k


def pines(L, trees_list, name, coll, every=1, wind=(0.0, -1.0)):
    M = P2.Mesh()
    k = 0
    for i, (p, ht, kind) in enumerate(trees_list):
        if i % every:
            continue
        z = L.height(p.x, p.y) - 0.15
        M.extend(P2.pine(kind, ht, 1000 + i * 7, "lod2", wind=wind, at=(p.x, p.y, z), heading=i * 0.37))
        k += 1
    mats = [bpy.data.materials.get(n) or bpy.data.materials.new(n) for n in ("Trunk", "Pine", "Pine")]
    ob = M.build(name, mats, coll) if k else None
    return ob, k


def ring(kind, owned):
    import bmesh
    bm = bmesh.new()
    R = SIZE[kind] * 1.12 + 3.0
    r = 0.7 if owned else 0.45
    n, m = 64, 6
    vs = []
    for i in range(n):
        a = 2 * math.pi * i / n
        row = []
        for j in range(m):
            b = 2 * math.pi * j / m
            row.append(bm.verts.new(((R + r * math.cos(b)) * math.cos(a), (R + r * math.cos(b)) * math.sin(a), 0.25 + r * math.sin(b))))
        vs.append(row)
    for i in range(n):
        for j in range(m):
            bm.faces.new((vs[i][j], vs[(i + 1) % n][j], vs[(i + 1) % n][(j + 1) % m], vs[i][(j + 1) % m]))
    me = bpy.data.meshes.new("Ring_" + kind)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = True
    mat = bpy.data.materials.get("Seat") if owned else bpy.data.materials.get("Neutral")
    if mat is None:
        import matlib as ML
        mat = ML.flat("Seat" if owned else "Neutral", "#" + (SEAT if owned else "B8B8B0"), 0.6)
    me.materials.append(mat)
    ob = bpy.data.objects.new("Ring_" + kind, me)
    CR.objects.link(ob)
    return ob


def plan_island(L, plan):
    """Pads, reservations and every placement for one island (shared by the kit and the board assembly)."""
    rng = random.Random(L.seed * 3 + 1)
    taken = []
    keep_out = []
    for pts in plan.get("paths", []):
        reserve_path(pts, taken)
    for k2, c, r, face in plan.get("landmarks", []):
        if r > 0:
            z = L.natural(c.x, c.y)
            pad = dict(c=c, r=r, z=z, m=0.2, b=0.6)
            L.pads.append(pad)
            L.stone_pads.append(dict(c=c, r=r * 0.55, z=z, m=0.0, b=0.0)) if k2 != "windmill" else None
            taken.append(S.rect(c, 0.0, r + 0.6, r + 0.6))
            keep_out.append((c, r + 1.2))
    if plan.get("fort"):
        fc, Rf = plan["fort"][:2]
        taken.append(("c", fc, Rf + 0.9))                          # no pad: natural ground, clear of buildings
        keep_out.append((fc, Rf + 1.5))                            # and of trees
    if plan.get("slip"):                                           # flat ground under the slip's land end
        c, yaw, ln = plan["slip"]
        P = S.frame(c, yaw)
        q = P(0, ln / 2 - 0.8, 0)
        L.pads.append(dict(c=V(q.x, q.y), yaw=yaw, hw=1.6, hd=1.2, z=0.9, m=0.1, b=0.6))
        taken.append(S.rect(c, yaw, 1.7, ln / 2 + 0.2))
    for key, r in (("cranes", 1.1), ("cargo", 0.9)):
        for c, _ in plan.get(key, []):
            taken.append(("c", c, r))
    town = plan_waterfront(L, plan, rng, taken)
    town += plan_blocks(L, plan, rng, taken)
    town += plan_town(L, plan, rng, taken)
    trees_list = place_trees(L, plan, rng, keep_out, taken)
    wind = tuple(-plan["weather"].normalized())
    return town, trees_list, wind, keep_out


def main():
    global C0, C1, CB, CR, F0, F1, FB
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    C0, C1, CB, CR = coll("LOD0"), coll("LOD1"), coll("LOD2"), coll("Rings")
    F0, F1, FB = coll("Forts_LOD0"), coll("Forts_LOD1"), coll("Forts_LOD2")
    facts = {}
    for kind, make in (("home", home), ("great", great), ("cove", cove), ("reef", reef)):
        L, plan = make()
        town, trees_list, wind, _ = plan_island(L, plan)
        if ARGS.get("ascii") == kind:
            ascii_map(L, plan, town)
            print("TOWN", [(b["kind"], round(b["c"].x, 1), round(b["c"].y, 1), round(b["z"], 1)) for b in town])
            print("WHY", plan.get("why"), "WHY_WF", plan.get("why_wf"), "BLOCKS", plan.get("why_blocks"), "LEFT", plan.get("specials"))
            raise SystemExit(0)

        terr = LF.build(L, kind.capitalize() + "_Terrain_raw", cell=0.4, coll=C0)
        raw_tris = LF.tri_count(terr)
        t0 = LF.decimate(terr, LOD0_TRIS[kind], kind.capitalize() + "_Terrain")
        t1 = LF.decimate(terr, LOD1_TRIS[kind], kind.capitalize() + "_Terrain_lod1")
        tb = LF.decimate(terr, LOD2_TRIS[kind], kind.capitalize() + "_Terrain_lod2")
        for o, cl in ((t1, C1), (tb, CB)):
            for c in list(o.users_collection):
                c.objects.unlink(o)
            cl.objects.link(o)
        bpy.data.objects.remove(terr)

        G0, walls, nb = dress(L, plan, town, 0, L.seed, trees_list)
        s0 = G0.to_object(kind.capitalize() + "_Built", C0)
        G1, _, _ = dress(L, plan, town, 1, L.seed, trees_list)
        s1 = G1.to_object(kind.capitalize() + "_Built_lod1", C1)
        GB, _, _ = dress(L, plan, town, 2, L.seed, trees_list)
        sb = GB.to_object(kind.capitalize() + "_Built_lod2", CB)
        p0, n0 = pines(L, trees_list, kind.capitalize() + "_Pines", C0, 1, wind)
        p1, _ = mid_trees(L, trees_list, kind.capitalize() + "_Pines_lod1", C1, wind)
        pb, nbt = board_trees(L, trees_list, kind.capitalize() + "_Pines_lod2", CB, 2)
        rg = ring(kind, kind in ("home", "reef"))
        fos, finfo, conflicts = [], None, fort_conflicts(L, plan)
        if plan.get("fort"):
            for level, cl in ((0, F0), (1, F1), (2, FB)):
                Gf, finfo = fort_geo(L, plan, level)
                fos.append(Gf.to_object(kind.capitalize() + "_Fort" + ("_lod%d" % level if level else ""), cl))
        objs = [o for o in (t0, t1, tb, s0, s1, sb, p0, p1, pb, rg) if o] + fos
        for o in objs:
            o.location = OFFSET[kind]
        of = L.outline_facts()
        tri = lambda o: LF.tri_count(o) if o else 0
        facts[kind] = dict(
            radius=SIZE[kind], height=HEIGHT[kind], ring_radius=round(SIZE[kind] * 1.12 + 3.0, 1), **of,
            max_height=round(max(v.co.z for v in t0.data.vertices), 2),
            buildings=len(town), kinds={k: sum(1 for b in town if b["kind"] == k) for k in sorted({b["kind"] for b in town})},
            retaining_walls=walls, boulders=nb, trees=n0, trees_board=nbt,
            fort=dict(site=[round(plan["fort"][0].x, 1), round(plan["fort"][0].y, 1)], radius=plan["fort"][1],
                      wall_h=plan["fort"][2], conflicts=conflicts,
                      **{k: (round(v, 2) if isinstance(v, float) else v) for k, v in finfo.items()},
                      tris=[tri(o) for o in fos]) if plan.get("fort") else None,
            tris_lod0=dict(terrain=tri(t0), built=tri(s0), pines=tri(p0), total=tri(t0) + tri(s0) + tri(p0)),
            tris_lod1=dict(terrain=tri(t1), built=tri(s1), pines=tri(p1), total=tri(t1) + tri(s1) + tri(p1)),
            tris_lod2=dict(terrain=tri(tb), built=tri(sb), pines=tri(pb), total=tri(tb) + tri(sb) + tri(pb)),
            terrain_raw_tris=raw_tris, town_rejections=plan.get("why", {}), waterfront_rejections=plan.get("why_wf", {}),
            blocks=plan.get("why_blocks", {}))
        print("ISLAND", kind, json.dumps(facts[kind]))

    C1.hide_render = True
    CB.hide_render = True
    F1.hide_render = True
    FB.hide_render = True
    import board_materials_v4 as BM4
    print("MATERIALS", BM4.apply_all())
    import board_materials as BM
    flag = BM.colour("FortFlag_seat1", "#D55E00")                  # a built fort flies its owner's colour (seat 1 here)
    for ob in bpy.data.objects:
        if ob.type == "MESH":
            for i, m in enumerate(ob.data.materials):
                if m is not None and m.name == "FortFlag":
                    ob.data.materials[i] = flag
    with open(os.path.join(OUT, "kit-v6-facts.json"), "w") as fh:
        json.dump(facts, fh, indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "kit_v6.blend"), check_existing=False)
    print("SAVED")


if __name__ == "__main__":
    main()
