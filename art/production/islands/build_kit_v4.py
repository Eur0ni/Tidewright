"""Island environment kit v4: the four benchmark islands (home harbor, great port, cove, reef), 5 Dec 2026.
Priority 5 of the consolidated review. Studs; game sizes kept (BuildWorld radius 22 / 19 / 14 / 13, height 9 / 8 /
6 / 4); every island stays inside its ownership ring (radius x 1.12 + 3).

  blender -b --factory-startup --python build_kit_v4.py
  -> kit_v4/kit_v4.blend (collections LOD0 and LODB), kit_v4/kit-v4-facts.json

Each kind is its own landform, not a texture swap (review: "do not simply apply different textures to essentially
identical island shapes"):
- home harbor: a high island; a deep harbor inlet between two headlands, the town climbing terraces from the quay up
  a valley; tall broken cliffs and sea stacks on the weather side (north), a small beach cove on the west; the
  lighthouse on the west headland, a round watchtower on the summit; pines on the upper slopes.
- great port: broad and lower; a harbor basin with a stone quay and a curved breakwater with a harbor light, the
  biggest town (warehouses on the quay, a custom house), and a bastioned fort on the north-east hill, clear of trees
  and apart from the town, joined to it by a road.
- cove: a crescent round a sandy bay: a fishing hamlet at the beach head, boats drawn up on the sand, a timber jetty,
  net racks, a windmill on the ridge, pines on the arms.
- reef: low tilted rock slabs (strata reefs) with channels between them, ledges stepping down to the sea, a beacon,
  the ribs of an old wreck in a channel, a few wind-bent pines.
Board LOD (collection LODB): terrain decimated to under 1k triangles, buildings without windows, chimneys or fascias,
half the trees.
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
import settle_v4 as S
import pines2 as P2
from mathutils import Vector

V = LF.V
OUT = os.path.join(HERE, "kit_v4")
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
SEAT = "009E73"
SIZE = {"home": 22, "great": 19, "cove": 14, "reef": 13}
HEIGHT = {"home": 9, "great": 8, "cove": 6, "reef": 4}
OFFSET = {"home": Vector((-110, 0, 0)), "great": Vector((-40, 0, 0)), "cove": Vector((25, 0, 0)), "reef": Vector((80, 0, 0))}
LOD0_TRIS = {"home": 7000, "great": 6500, "cove": 4200, "reef": 3800}
LODB_TRIS = {"home": 900, "great": 850, "cove": 650, "reef": 600}


def coll(name):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in sc.collection.children:
        sc.collection.children.link(c)
    return c


C0, CB, CR = coll("LOD0"), coll("LODB"), coll("Rings")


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
        landmarks=[("lighthouse", V(-14.2, -10.0), 2.2, V(1, 0.4)), ("watchtower", V(4.5, 9.0), 1.9, None)],
        paths=[[V(0, -6.2), V(0.4, -3.0), V(1.8, 1.0), V(3.2, 4.8), V(4.2, 7.4)],
               [V(-3.8, -7.0), V(-7.0, -6.6), V(-10.2, -7.9), V(-12.4, -9.2)]],
        piers=[(V(1.9, -7.4), V(0.12, -1), 4.2)], boats=[(V(3.1, -9.6), 1.45), (V(-1.4, -10.4), 1.7)],
        trees=44, tree_box=(-14, 16, -1, 16), boulders=18)
    return L, plan


def great():
    L = LF.Land("great", 19, 8, 702)
    L.lobes = [(V(0, 1.0), 15.0, 12.0, -0.1), (V(9.0, 7.5), 7.0, 6.2, 0.4), (V(-11.0, -8), 6.4, 3.8, -0.55),
               (V(9.5, -6.5), 5.0, 4.0, 0.6)]
    L.cuts = [(V(0.8, -12.6), 6.8, 4.9, 0.12)]
    L.hills = [(V(8.5, 7.0), 5.6, 9.0), (V(-6, 5), 3.0, 7.0), (V(0, 6), 1.8, 6.0)]
    L.valleys = [([V(0, 4), V(-0.5, -1), V(0, -6)], 1.2, 5.5)]
    L.beaches = [(V(-15.0, 2.0), 3.4)]
    L.quays = [([V(-6.6, -8.7), V(-2.5, -7.4), V(2.5, -7.3), V(6.6, -8.5)], 1.35, 0.9)]
    L.moles = [([V(10.2, -8.6), V(8.9, -12.6), V(5.6, -15.0)], 0.85, 0.8)]
    L.stacks = [(V(17.0, 2.5), 1.0, 3.2)]
    L.dip = V(0.07, 0.04)
    plan = dict(
        weather=V(0.5, 1), anchor=V(0, -6.5), town_n=22, town_box=(-13.5, 6.5, -8.0, 6.5), town_h=(0.8, 5.5),
        specials=["warehouse", "custom", "warehouse", "warehouse"],
        fort=(V(7.6, 6.0), 5.6), landmarks=[("harbor_light", V(5.6, -15.0), 0.0, None)],
        paths=[[V(0, -6.9), V(0.2, -3.0), V(2.0, 0.6), V(4.6, 3.0)]],
        piers=[(V(-3.6, -8.3), V(-0.1, -1), 3.2), (V(3.4, -8.3), V(0.1, -1), 3.2)],
        boats=[(V(-1.6, -10.2), 1.5), (V(5.4, -11.0), 1.2), (V(-5.8, -10.8), 1.9)],
        trees=20, tree_box=(-14, 2, -2, 12), boulders=14)
    return L, plan


def cove():
    L = LF.Land("cove", 14, 6, 303)
    L.lobes = [(V(0, 1.0), 12.0, 10.3, 0.05), (V(-9.2, -6.2), 3.5, 2.5, -0.9), (V(8.8, -5.8), 3.3, 2.3, 0.8)]
    L.cuts = [(V(0.3, -5.4), 6.3, 6.5, 0.0)]
    L.hills = [(V(0.5, 7.4), 4.6, 4.6), (V(-7.5, 2.5), 2.6, 3.8), (V(7.2, 2.0), 2.2, 3.8)]
    L.valleys = [([V(0, 6.0), V(0, 3.0), V(0, 0.0)], 2.0, 3.4)]     # a gentle valley down to the beach
    L.beaches = [(V(0.2, 1.3), 5.6)]
    L.stacks = [(V(-11.0, -9.0), 0.9, 2.4), (V(12.0, -7.2), 0.7, 1.6)]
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
        landmarks=[("beacon", V(2.6, -0.7), 1.5, None)],
        wreck=(V(-0.9, 1.0), a), trees_at=[(V(-5.2, 3.4), 2.6), (V(-3.4, 2.4), 2.2), (V(7.2, 6.1), 2.0)],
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
            if kind in ("warehouse", "custom"):                      # face the quay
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
                t += 2 * hw + 0.5
            else:
                t += 0.7
    plan["specials"] = specials                                       # whatever did not fit goes to the town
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
def dress(L, plan, town, detail, rng_seed, trees_list):
    """All the built things of one island into one Geo (the same decisions for LOD0 and LODB)."""
    G = S.Geo(detail=detail)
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
    if plan.get("fort"):
        fc, Rf = plan["fort"]
        S.fort(G, fc, plan["fort_z"], Rf, random.Random(11), plan["anchor"] - fc)
    for pts in plan.get("paths", []):
        S.path(G, L, pts)
    for st, d, ln in plan.get("piers", []):
        S.pier(G, st, d, ln)
    for c, yaw in plan.get("boats", []):
        S.boat(G, c, yaw, 0.02)
    for c, yaw in plan.get("beach_boats", []):
        S.boat(G, c, yaw, L.height(c.x, c.y) + 0.12)
    for c, yaw in plan.get("racks", []):
        S.net_rack(G, c, yaw, L.height(c.x, c.y))
    if plan.get("wreck"):
        c, yaw = plan["wreck"]
        S.wreck(G, c, yaw, 0.0)
    nb = boulders(L, plan.get("boulders", 0) if detail else plan.get("boulders", 0) // 3, rng, G)
    return G, walls, nb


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


facts = {}
for kind, make in (("home", home), ("great", great), ("cove", cove), ("reef", reef)):
    L, plan = make()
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
        fc, Rf = plan["fort"]
        ring_h = [L.natural(fc.x + (Rf + 0.6) * math.cos(t / 12 * math.tau), fc.y + (Rf + 0.6) * math.sin(t / 12 * math.tau)) for t in range(12)]
        ring_low = min(ring_h)
        z = 0.5 * (L.natural(fc.x, fc.y) + sum(ring_h) / len(ring_h))   # cut into the hilltop, not a mound on it
        plan["fort_z"] = z
        plan["fort_ring_low"] = ring_low
        L.pads.append(dict(c=fc, r=Rf + 0.6, z=z, m=0.0, b=2.6))     # flat out past the walls, then a glacis
        taken.append(("c", fc, Rf + 1.2))
        keep_out.append((fc, Rf + 3.5))
    town = plan_waterfront(L, plan, rng, taken)
    town += plan_town(L, plan, rng, taken)
    trees_list = place_trees(L, plan, rng, keep_out, taken)
    wind = tuple(-plan["weather"].normalized())

    terr = LF.build(L, kind.capitalize() + "_Terrain_raw", cell=0.4, coll=C0)
    raw_tris = LF.tri_count(terr)
    t0 = LF.decimate(terr, LOD0_TRIS[kind], kind.capitalize() + "_Terrain")
    tb = LF.decimate(terr, LODB_TRIS[kind], kind.capitalize() + "_Terrain_board")
    for c in list(tb.users_collection):
        c.objects.unlink(tb)
    CB.objects.link(tb)
    bpy.data.objects.remove(terr)

    G0, walls, nb = dress(L, plan, town, True, L.seed, trees_list)
    s0 = G0.to_object(kind.capitalize() + "_Built", C0)
    GB, _, _ = dress(L, plan, town, False, L.seed, trees_list)
    sb = GB.to_object(kind.capitalize() + "_Built_board", CB)
    p0, n0 = pines(L, trees_list, kind.capitalize() + "_Pines", C0, 1, wind)
    pb, nbt = board_trees(L, trees_list, kind.capitalize() + "_Pines_board", CB, 2)
    rg = ring(kind, kind in ("home", "reef"))
    objs = [o for o in (t0, tb, s0, sb, p0, pb, rg) if o]
    for o in objs:
        o.location = OFFSET[kind]
    of = L.outline_facts()
    tri = lambda o: LF.tri_count(o) if o else 0
    facts[kind] = dict(
        radius=SIZE[kind], height=HEIGHT[kind], ring_radius=round(SIZE[kind] * 1.12 + 3.0, 1), **of,
        max_height=round(max(v.co.z for v in t0.data.vertices), 2),
        buildings=len(town), kinds={k: sum(1 for b in town if b["kind"] == k) for k in sorted({b["kind"] for b in town})},
        retaining_walls=walls, boulders=nb, trees=n0, trees_board=nbt,
        fort=dict(radius=plan["fort"][1], pad_z=round(plan["fort_z"], 2), lowest_ground_round_it=round(plan["fort_ring_low"], 2)) if plan.get("fort") else None,
        tris_lod0=dict(terrain=tri(t0), built=tri(s0), pines=tri(p0), total=tri(t0) + tri(s0) + tri(p0)),
        tris_board=dict(terrain=tri(tb), built=tri(sb), pines=tri(pb), total=tri(tb) + tri(sb) + tri(pb)),
        terrain_raw_tris=raw_tris, town_rejections=plan.get("why", {}), waterfront_rejections=plan.get("why_wf", {}))
    print("ISLAND", kind, json.dumps(facts[kind]))

CB.hide_render = True
import board_materials_v4 as BM4
print("MATERIALS", BM4.apply_all())
with open(os.path.join(OUT, "kit-v4-facts.json"), "w") as fh:
    json.dump(facts, fh, indent=1)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "kit_v4.blend"), check_existing=False)
print("SAVED")
