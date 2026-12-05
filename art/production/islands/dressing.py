"""Island dressing on the new terrain (terrain.py) with coastal pines (flora.py): the town rings its harbor basin (or
sits above its beach), each house on a short foundation; a dock at the waterfront with a paved path up to the town;
a lighthouse on levelled ground by the harbor mouth; a fort on a levelled hilltop on the weather side; pines in
groves, wind-shaped on the exposed side; boulders along the shore. Used by build_benchmarks.py and
build_board_v2.py. Studs.
"""
import math, random
import bmesh
import islandkit as I
import terrain as T
import flora as F
from islandkit import K, X, Y, Z
from mathutils import Vector, Matrix

SIZE = {"home": 22, "great": 19, "cove": 14, "reef": 13}
HEIGHT = {"home": 9, "great": 8, "cove": 6, "reef": 4}
# Q14 hooks (build_board_v3.py sets them; None = the v2 pieces): HOUSE(G, at, yaw, w, d, wall) and STORE(G, at, yaw)
# from kit_v3; PINES, an object with add(at, height, kind, seed, wind) that collects the island's pines instead of
# building them into the island mesh. The random draws stay the same, so the layouts do too.
HOUSE = STORE = PINES = None

def foot_z(tr, p, yaw, w, d):
    c, s = math.cos(yaw), math.sin(yaw)
    zs = [tr.height(p.x + c * dx - s * dy, p.y + s * dx + c * dy) for dx in (-w / 2, 0, w / 2) for dy in (-d / 2, d / 2)]
    return min(zs), max(zs)


def path_strip(G, tr, pts, w=1.1):
    """A paved path draped on the ground (Stone), following the terrain between the points."""
    dense = []
    for a, b in zip(pts, pts[1:]):
        n = max(1, int((b - a).length / 1.2))
        dense += [a.lerp(b, i / n) for i in range(n)]
    dense.append(pts[-1])
    bm = G["Stone"]
    prev = None
    for i, p in enumerate(dense):
        d = (dense[min(i + 1, len(dense) - 1)] - dense[max(i - 1, 0)])
        d = Vector((d.x, d.y, 0)).normalized()
        s = Vector((-d.y, d.x, 0)) * (w / 2)
        l, r = p + s, p - s
        vl = bm.verts.new((l.x, l.y, tr.height(l.x, l.y) + 0.12))
        vr = bm.verts.new((r.x, r.y, tr.height(r.x, r.y) + 0.12))
        if prev:
            bm.faces.new((prev[0], prev[1], vr, vl))
        prev = (vl, vr)


def island(kind, centre, side, seed, fort=False, name=None):
    R, H = SIZE[kind], HEIGHT[kind]
    tr = T.Terrain(kind, R, H, seed, side)
    G = K.Geo()
    rng = random.Random(seed)
    taken = []
    out = Vector((math.cos(side), math.sin(side), 0))
    info = {"kind": kind}
    # the fort: the high ground on the weather side, away from the town, on a levelled hilltop
    if fort:
        best = None
        for _ in range(400):
            a = tr.back + rng.uniform(-0.9, 0.9)
            u = rng.uniform(0.2, 0.5)
            p = Vector((math.cos(a), math.sin(a), 0)) * tr.coast(a) * u
            z = tr.height(p.x, p.y)
            if best is None or z > best[1]:
                best = (p, z)
        fp, fz = best
        tr.flats.append((fp, 7.0, fz))
        I.fort(G, (fp.x, fp.y, fz), r=6.6, yaw=rng.uniform(0, 1), wall_h=3.0)
        hi = fz
        taken += [fp + Vector((math.cos(k * 0.7), math.sin(k * 0.7), 0)) * 7.0 for k in range(9)] + [fp]
        info["fort"] = [round(fp.x, 1), round(fp.y, 1), round(hi, 2)]
    # a lighthouse spot near the harbor mouth: the flattest ground available, levelled
    if kind in ("home", "great"):
        cands = []
        for k in range(60):
            a = side + (0.45 + 0.5 * k / 60) * (1 if k % 2 else -1)
            u = 0.72 + 0.16 * ((k * 7) % 10) / 10
            p = Vector((math.cos(a), math.sin(a), 0)) * tr.coast(a) * u
            lo, hi = foot_z(tr, p, 0, 3, 3)
            if lo > 0.5:
                cands.append((hi - lo, p, hi))
        if cands:
            _, lp, lz = min(cands, key=lambda c: c[0])
            tr.flats.append((lp, 2.2, lz))
            light_at = (lp, lz)
            taken.append(lp)                      # reserve it: the town must not build on it
    base = T.build(tr, "Terrain_" + kind, mats=K.MATS)
    # town on the terraces of the settlement sector
    town = {"home": 8, "great": 12, "cove": 5, "reef": 0}[kind]
    placed = []
    tries = 0
    if kind in ("home", "great"):                # the town rings the harbor basin, facing the water
        bm0 = out * tr.coast(side) * 0.95
        centre_t = bm0 - out * (R * 0.15)
    else:
        centre_t = out * tr.coast(side) * 0.68
    while len(placed) < town and tries < 1500:
        tries += 1
        a_ = rng.uniform(0, 2 * math.pi)
        p = centre_t + Vector((math.cos(a_), math.sin(a_), 0)) * R * rng.uniform(0.1, 0.62)
        if kind in ("home", "great"):
            db = tr.basin_distance(p.x, p.y)
            if not (R * 0.12 < db < R * 0.58):
                continue
            q0 = bm0 - out * (R * 0.3)
            seg = bm0 - q0
            tt = max(0.0, min(1.0, (p - q0).dot(seg) / seg.length_squared))
            facing = (q0 + seg * tt) - p
        else:
            facing = out * tr.coast(side) - p
        if not tr.inside(p.x, p.y) or any((p - q).length < (3.6 if kind == "great" else 4.0) for q in taken):
            continue
        yaw = math.atan2(facing.y, facing.x) + math.pi / 2 + rng.uniform(-0.15, 0.15)
        w, d = rng.uniform(2.7, 3.4), rng.uniform(2.1, 2.6)
        lo, hi = foot_z(tr, p, yaw, w, d)
        if lo < 0.5 or hi - lo > 1.1:            # not in the water, not on a cliff: a short foundation at most
            continue
        if hi - lo > 0.15:                       # the foundation makes up the fall of the ground
            K.box(G["Stone"], Vector((p.x, p.y, (lo - 0.25 + hi) / 2)), I._rot3(yaw) @ X, I._rot3(yaw) @ Y, Z,
                  w / 2 + 0.25, d / 2 + 0.25, (hi - lo + 0.25) / 2)
        if kind == "great" and len(placed) < 2 or kind == "home" and len(placed) == 0:
            (STORE or I.store)(G, (p.x, p.y, hi), yaw)
        else:
            (HOUSE or I.house)(G, (p.x, p.y, hi), yaw, w=w, d=d, wall=rng.uniform(1.9, 2.6))
        taken.append(p)
        placed.append(p)
    info["houses"] = len(placed)
    # dock at the harbor waterfront (or the beach), a path up to the town
    if kind in ("home", "great", "cove"):
        hc = out * tr.coast(side) * (0.72 if kind != "cove" else 0.92)
        z_w = max(0.5, tr.height(hc.x, hc.y))
        start = hc
        I.dock(G, start, out, 7.0 if kind != "cove" else 6.0, z=0.45)
        if placed:
            centre_town = sum(placed, Vector()) / len(placed)
            path_strip(G, tr, [start - out * 0.5, (start + centre_town) / 2, centre_town])
    if kind in ("home", "great") and "light_at" in dir():
        lp, lz = light_at
        I.light(G, (lp.x, lp.y, lz), 6.5 if kind == "home" else 8.0)
        taken.append(lp)
    if kind == "great":
        for _ in range(60):
            a = tr.back + rng.uniform(1.2, 2.0)
            tp = Vector((math.cos(a), math.sin(a), 0)) * tr.coast(a) * 0.55
            if all((tp - q).length > 5 for q in taken):
                lo, hi = foot_z(tr, tp, 0, 2.4, 2.4)
                I.tower(G, (tp.x, tp.y, hi))
                taken.append(tp)
                break
    # pines: clustered in groves away from the town, wind-shaped on the weather side
    trees = {"home": 18, "great": 8, "cove": 14, "reef": 7}[kind]
    groves = [tr.back + rng.uniform(-1.2, 1.2) for _ in range(3)]
    wind = Vector((math.cos(tr.back + math.pi), math.sin(tr.back + math.pi), 0))
    n_t = 0
    for k in range(trees * 4):
        if n_t >= trees:
            break
        g = groves[k % 3]
        a = g + rng.gauss(0, 0.3)
        u = rng.uniform(0.15, 0.82 if kind != "reef" else 0.7)
        p = Vector((math.cos(a), math.sin(a), 0)) * tr.coast(a) * u
        z = tr.height(p.x, p.y)
        if z < 0.8 or any((p - q).length < 2.2 for q in taken):
            continue
        expo = 0.5 + 0.5 * math.cos(T.angdiff(a, tr.back))
        kd = "windswept" if (kind == "reef" or (u > 0.6 and expo > 0.6)) else rng.choice(["umbrella", "maritime", "maritime", "young"])
        ht = {"umbrella": rng.uniform(5.5, 7.0), "maritime": rng.uniform(6.0, 7.5), "windswept": rng.uniform(3.5, 4.8),
              "young": rng.uniform(2.8, 3.8)}[kd]
        if PINES is not None:
            PINES.add((p.x, p.y, z - 0.2), ht, kd, seed * 100 + k, (wind.x, wind.y))
        else:
            F.pine(G["Pine"], G["Trunk"], (p.x, p.y, z - 0.2), ht, kd, seed * 100 + k, wind=(wind.x, wind.y))
        taken.append(p)
        n_t += 1
    info["trees"] = n_t
    # boulders at the foot of the cliffs and on the beach edges
    for k in range({"home": 10, "great": 7, "cove": 8, "reef": 9}[kind]):
        a = rng.uniform(0, 6.28)
        q = Vector((math.cos(a), math.sin(a), 0)) * tr.coast(a) * rng.uniform(0.97, 1.06)
        s = rng.uniform(0.9, 2.0)
        bmesh.ops.create_icosphere(G["Rock"], subdivisions=1, radius=s,
                                   matrix=Matrix.Translation((q.x, q.y, rng.uniform(-0.5, 0.2))) @ Matrix.Diagonal((1.0, rng.uniform(0.7, 1.1), rng.uniform(0.5, 0.75), 1.0)))
    parts = [base] + G.build("I" + kind)
    ob = K.join("Island_" + (name or kind), parts)
    ob.data.transform(Matrix.Translation(centre))
    info["triangles"] = K.triangles(ob)
    lod = T.decimate(ob, 1000, "Island_%s_LOD_board" % (name or kind))
    lod.location = (0, 0, 0)
    info["triangles_board_lod"] = K.triangles(lod)
    lod.hide_render = True
    return ob, lod, tr, info


def block_found(G, p, r, z0, z1):
    """A round-ish stone platform (8 sides) under a fort or a light: it makes up the ground's fall."""
    K.lathe(G["Stone"], [(0, z0), (r, z0), (r, z1), (0, z1)], 8, (p.x, p.y, 0))


