"""Island environment kit v4: settlements, fortifications and props at board scale (5 Dec 2026). Studs.

At the board's closest camera (140 studs) a house is about 20-30 pixels tall: what reads is the footprint, the height,
the roof shape and colour, and the way the buildings sit on the ground. So the variety is in those, not in detail
(review: "improve roof and building variation without producing unnecessarily detailed miniature houses"):
- houses: cottage, house, townhouse (gable to the street), L-shaped house with a lower wing, quayside warehouse with
  a loading door and hoist beam, a hip-roofed custom house with a small lantern; roofs gable, hip or half-hip in slate,
  dark slate, weathered red or brown tile; walls limewash, cream, ochre, dressed stone or dark timber; a chimney;
  windows and doors as dark insets on the long walls; every roof has an overhang and a visible edge;
- each building stands on a terrace pad cut into the slope (landform_v4 pads); where the fill is high a dressed
  stone retaining wall holds the terrace;
- fort (review: "convincing fort masonry, roof materials and settlement relationships"): a bastioned trace (five
  arrow-headed bastions joined by curtains), battered walls with a cordon and a parapet, sentry boxes on the bastion
  points, a gatehouse facing the town, barracks with hip roofs and a keep with a pyramid roof and flag inside;
- watchtower (round, conical roof), lighthouse (tapered, gallery and lantern) with its keeper's cottage, windmill,
  harbor light, beacon, timber piers on piles, rowing boats, net racks, a wreck.
Faces are oriented away from each piece's own centre, so Roblox's back-face culling cannot hide a wall.
"""
import math
import random
import bmesh
import bpy
from mathutils import Vector

UP = Vector((0, 0, 1))
SLOTS = ["Plaster", "WallCream", "WallOchre", "WallStone", "Timber", "Roof", "RoofDark", "RoofTile", "RoofBrown",
         "Window", "Stone", "Masonry", "Glass", "Iron", "Path", "Flag", "Sail", "Hull", "Rock", "Pine", "Trunk", "WetRock"]


class Geo:
    def __init__(self, detail=True):
        self.bm = bmesh.new()
        self.ix = {s: i for i, s in enumerate(SLOTS)}
        self.detail = detail

    def face(self, pts, mat, centre=None, inward=False):
        pts = [Vector(p) for p in pts]
        if centre is not None:
            n = Vector()
            for i, a in enumerate(pts):
                b = pts[(i + 1) % len(pts)]
                n += Vector(((a.y - b.y) * (a.z + b.z), (a.z - b.z) * (a.x + b.x), (a.x - b.x) * (a.y + b.y)))
            mid = sum(pts, Vector()) / len(pts)
            if ((mid - Vector(centre)).dot(n) < 0) != inward:
                pts.reverse()
        vs = [self.bm.verts.new(p) for p in pts]
        f = self.bm.faces.new(vs)
        f.material_index = self.ix[mat]
        return f

    def prism(self, ring_b, ring_t, mat, top=None, bottom=False, inward=False):
        """Side walls between two rings (any winding; made counter-clockwise here), optional caps."""
        area = sum(ring_b[i].x * ring_b[(i + 1) % len(ring_b)].y - ring_b[(i + 1) % len(ring_b)].x * ring_b[i].y for i in range(len(ring_b)))
        if area < 0:
            ring_b, ring_t = ring_b[::-1], ring_t[::-1]
        n = len(ring_b)
        for i in range(n):
            j = (i + 1) % n
            q = [ring_b[i], ring_b[j], ring_t[j], ring_t[i]]
            self.face(q[::-1] if inward else q, mat)
        if top:
            self.face(ring_t[::-1] if inward else ring_t, top)
        if bottom:
            self.face(ring_b[::-1], mat)

    def box(self, c, yaw, hw, hd, z0, z1, mat, top=None):
        r = rect(c, yaw, hw, hd)
        self.prism([Vector((p.x, p.y, z0)) for p in r], [Vector((p.x, p.y, z1)) for p in r], mat, top or mat)

    def cyl(self, c, r0, r1, z0, z1, n, mat, top=None, phase=0.0):
        rb = [Vector((c.x + r0 * math.cos(phase + 2 * math.pi * k / n), c.y + r0 * math.sin(phase + 2 * math.pi * k / n), z0)) for k in range(n)]
        rt = [Vector((c.x + r1 * math.cos(phase + 2 * math.pi * k / n), c.y + r1 * math.sin(phase + 2 * math.pi * k / n), z1)) for k in range(n)]
        self.prism(rb, rt, mat, top)

    def cone(self, c, r, z0, z1, n, mat, phase=0.0):
        apex = Vector((c.x, c.y, z1))
        ring = [Vector((c.x + r * math.cos(phase + 2 * math.pi * k / n), c.y + r * math.sin(phase + 2 * math.pi * k / n), z0)) for k in range(n)]
        mid = Vector((c.x, c.y, (z0 + z1) / 2))
        for k in range(n):
            self.face([ring[k], ring[(k + 1) % n], apex], mat, mid)
        self.face(ring[::-1], mat)

    def to_object(self, name, coll):
        me = bpy.data.meshes.new(name)
        self.bm.to_mesh(me)
        self.bm.free()
        used = sorted({p.material_index for p in me.polygons})
        for s in SLOTS:
            me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
        ob = bpy.data.objects.new(name, me)
        coll.objects.link(ob)
        return ob


def rect(c, yaw, hw, hd):
    ca, sa = math.cos(yaw), math.sin(yaw)
    return [Vector((c.x + u * ca - v * sa, c.y + u * sa + v * ca)) for u, v in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd))]


def frame(c, yaw):
    ca, sa = math.cos(yaw), math.sin(yaw)
    ax, ay = Vector((ca, sa, 0)), Vector((-sa, ca, 0))
    o = Vector((c.x, c.y, 0))
    return lambda u, v, z: o + ax * u + ay * v + UP * z


# ---------------------------------------------------------------- roofs
def roof(G, c, yaw, hw, hd, ze, rise, kind, mat, wall_mat, over=0.22):
    """Roof over a hw x hd plan (ridge along local u), eaves at ze. kind: gable, hip, half (half-hip), pyramid.
    Slopes have a thin visible edge (fascia) so the roof reads as a slab, not a paper fold."""
    P = frame(c, yaw)
    cen = P(0, 0, ze + rise * 0.4)
    k = rise / hd
    zo = ze - over * k
    eu, ev = hw + over, hd + over
    if kind == "pyramid" or (kind == "hip" and hw <= hd):
        apex = P(0, 0, ze + rise)
        ring = [P(-eu, -ev, zo), P(eu, -ev, zo), P(eu, ev, zo), P(-eu, ev, zo)]
        for i in range(4):
            G.face([ring[i], ring[(i + 1) % 4], apex], mat, cen)
        tops = [(ring[i], ring[(i + 1) % 4]) for i in range(4)]
    else:
        ri = hw - hd if kind == "hip" else (hw - hd * 0.45 if kind == "half" else hw + over)
        zr = ze + rise
        rW, rE = P(-ri, 0, zr), P(ri, 0, zr)
        SW, SE, NE, NW = P(-eu, -ev, zo), P(eu, -ev, zo), P(eu, ev, zo), P(-eu, ev, zo)
        if kind == "gable":
            SW, NW = P(-hw - over, -ev, zo), P(-hw - over, ev, zo)
            SE, NE = P(hw + over, -ev, zo), P(hw + over, ev, zo)
            G.face([SW, SE, rE, rW], mat, cen)
            G.face([NE, NW, rW, rE], mat, cen)
            for s in (-1, 1):                                       # gable walls
                G.face([P(s * hw, -hd, ze), P(s * hw, hd, ze), P(s * hw, 0, zr - over * 0.0)], wall_mat, cen)
            tops = [(SW, SE), (NE, NW), (SE, rE), (rE, NE), (NW, rW), (rW, SW)]
        else:
            if kind == "half":                                      # half-hip: gable wall below a small hip
                zh = ze + rise * 0.55
                for s in (-1, 1):
                    x_h = s * (hw + over * 0.4)
                    a, b = P(x_h, -hd * 0.45, zh), P(x_h, hd * 0.45, zh)
                    G.face([P(s * hw, -hd, ze), P(s * hw, hd, ze), P(s * hw, hd * 0.45, zh), P(s * hw, -hd * 0.45, zh)], wall_mat, cen)
                    G.face([a, b, rE if s > 0 else rW], mat, cen)
                SWh, NWh = P(-hw - over * 0.4, -hd * 0.45, zh), P(-hw - over * 0.4, hd * 0.45, zh)
                SEh, NEh = P(hw + over * 0.4, -hd * 0.45, zh), P(hw + over * 0.4, hd * 0.45, zh)
                SW, NW, SE, NE = P(-hw - over * 0.4, -ev, zo), P(-hw - over * 0.4, ev, zo), P(hw + over * 0.4, -ev, zo), P(hw + over * 0.4, ev, zo)
                G.face([SW, SE, SEh, rE, rW, SWh], mat, cen)
                G.face([NE, NW, NWh, rW, rE, NEh], mat, cen)
                tops = [(SW, SE), (NE, NW)]
            else:
                G.face([SW, SE, rE, rW], mat, cen)
                G.face([NE, NW, rW, rE], mat, cen)
                G.face([SE, NE, rE], mat, cen)
                G.face([NW, SW, rW], mat, cen)
                tops = [(SW, SE), (NE, NW), (SE, NE), (NW, SW)]
    if G.detail:                                                    # fascia: the slab's edge along the eaves
        t = 0.13
        for a, b in tops[:2] if kind == "gable" else tops:
            if abs(a.z - b.z) > 1e-3:
                continue
            G.face([a, b, b - UP * t, a - UP * t], mat, cen)


# ---------------------------------------------------------------- buildings
ROOFS = [("Roof", 0.42), ("RoofDark", 0.2), ("RoofTile", 0.26), ("RoofBrown", 0.12)]
WALLS = [("Plaster", 0.34), ("WallCream", 0.2), ("WallStone", 0.24), ("WallOchre", 0.1), ("Timber", 0.12)]


def pick(rng, table):
    x = rng.random() * sum(w for _, w in table)
    for name, w in table:
        x -= w
        if x <= 0:
            return name
    return table[-1][0]


TYPES = {   # w, d (plan, studs), storeys, roof kinds
    "cottage": ((2.4, 3.0), (1.9, 2.3), 1, ("gable", "gable", "half")),
    "house": ((2.9, 3.6), (2.3, 2.7), 2, ("gable", "hip", "half")),
    "town": ((2.2, 2.6), (3.0, 3.5), 3, ("gable",)),
    "ell": ((3.0, 3.6), (2.3, 2.6), 2, ("gable", "hip")),
    "warehouse": ((4.8, 6.0), (3.0, 3.5), 2, ("gable",)),
    "custom": ((3.8, 4.2), (3.2, 3.5), 3, ("hip",)),
    "hut": ((1.9, 2.3), (1.5, 1.8), 1, ("gable",)),
}
STOREY = 1.45


def dims(kind, rng):
    (w0, w1), (d0, d1), st, _ = TYPES[kind]
    return rng.uniform(w0, w1), rng.uniform(d0, d1), st


def windows(G, P, hw, hd, z0, storeys, door=True, cen=None, gable_front=False):
    """Dark insets on the two long walls (and a door on the front), slightly proud of the wall."""
    if not G.detail:
        return
    e = 0.025
    for side in (-1, 1):
        n = max(1, int((2 * hw) / 1.05))
        for s in range(storeys):
            zb = z0 + 0.42 + s * STOREY
            for k in range(n):
                u = -hw + (k + 0.5) * (2 * hw / n)
                if door and side == -1 and s == 0 and k == n // 2:
                    G.face([P(u - 0.24, side * (hd + e), z0 + 0.05), P(u + 0.24, side * (hd + e), z0 + 0.05),
                            P(u + 0.24, side * (hd + e), z0 + 1.0), P(u - 0.24, side * (hd + e), z0 + 1.0)], "Window", cen)
                    continue
                G.face([P(u - 0.18, side * (hd + e), zb), P(u + 0.18, side * (hd + e), zb),
                        P(u + 0.18, side * (hd + e), zb + 0.5), P(u - 0.18, side * (hd + e), zb + 0.5)], "Window", cen)


def chimney(G, P, u, v, z0, z1):
    if not G.detail:
        return
    c = P(u, v, 0)
    G.box(Vector((c.x, c.y)), 0.0, 0.2, 0.2, z0, z1, "WallStone", "Window")


def footprint(kind, w, d):
    """Half sizes of the pad a building needs (the L-house's wing stands at the +u end)."""
    return (w / 2 + (1.0 if kind == "ell" else 0.0), d / 2)


def building(G, kind, c, yaw, z, rng, w=None, d=None, wall=None, roofm=None):
    """One building on its pad (top at z, pad centre c). Plan w x d with the long side along local u (along the
    contour); the front (door) faces local -v (downhill). The walls start 0.4 below the pad (no gap on uneven ground)."""
    w0, d0, st = dims(kind, rng)
    w, d = w or w0, d or d0
    hw, hd = w / 2, d / 2
    if kind == "ell":                     # the main body sits at the -u end of the pad, the wing at the +u end
        q = frame(c, yaw)(-1.0, 0, 0)
        c_pad, c = c, Vector((q.x, q.y))
    P = frame(c, yaw)
    wall = wall or ("Timber" if kind == "warehouse" and rng.random() < 0.5 else ("WallStone" if kind == "warehouse" else pick(rng, WALLS)))
    roofm = roofm or ("RoofTile" if kind == "warehouse" and rng.random() < 0.4 else pick(rng, ROOFS))
    roof_kind = rng.choice(TYPES[kind][3])
    ze = z + st * STOREY + 0.25
    cen = P(0, 0, (z + ze) / 2)
    if kind == "town":                    # gable to the street: ridge across the contour
        G.box(c, yaw, hw, hd, z - 0.4, ze, wall)
        windows(G, frame(c, yaw + math.pi / 2), hd, hw, z, st, door=False, cen=cen)
        Pf = P
        G.face([Pf(-0.24, -hd - 0.025, z + 0.05), Pf(0.24, -hd - 0.025, z + 0.05), Pf(0.24, -hd - 0.025, z + 1.0),
                Pf(-0.24, -hd - 0.025, z + 1.0)], "Window", cen) if G.detail else None
        roof(G, c, yaw + math.pi / 2, hd, hw, ze, hw * 0.95, "gable", roofm, wall)
        chimney(G, P, hw * 0.4, hd * 0.6, ze, ze + hw * 0.95 + 0.25)
        return
    G.box(c, yaw, hw, hd, z - 0.4, ze, wall)
    windows(G, P, hw, hd, z, st, cen=cen)
    rise = hd * (0.9 if roofm in ("Roof", "RoofDark") else 0.75)
    roof(G, c, yaw, hw, hd, ze, rise, roof_kind, roofm, wall)
    if kind == "ell":                     # a lower wing at the +u end, its ridge across the main one
        wc = P(hw + 0.9, hd * 0.15, 0)
        wc2 = Vector((wc.x, wc.y))
        ze2 = z + STOREY + 0.2
        G.box(wc2, yaw + math.pi / 2, hd * 0.8, 1.0, z - 0.4, ze2, wall)
        roof(G, wc2, yaw + math.pi / 2, hd * 0.8, 1.0, ze2, 0.85, "gable", roofm, wall)
    if kind == "warehouse" and G.detail:  # cart door, loft door, hoist beam
        G.face([P(-0.55, -hd - 0.03, z + 0.05), P(0.55, -hd - 0.03, z + 0.05), P(0.55, -hd - 0.03, z + 1.5),
                P(-0.55, -hd - 0.03, z + 1.5)], "Window", cen)
        G.face([P(-0.35, -hd - 0.03, z + 2.0), P(0.35, -hd - 0.03, z + 2.0), P(0.35, -hd - 0.03, z + 2.8),
                P(-0.35, -hd - 0.03, z + 2.8)], "Window", cen)
        b = P(0, -hd - 0.45, 0)
        G.box(Vector((b.x, b.y)), yaw, 0.08, 0.45, ze - 0.2, ze - 0.05, "Timber")
    if kind == "custom" and G.detail:     # a small lantern on the hip roof
        G.cyl(Vector((c.x, c.y)), 0.42, 0.42, ze + rise - 0.4, ze + rise + 0.45, 6, "Plaster")
        G.cone(Vector((c.x, c.y)), 0.55, ze + rise + 0.45, ze + rise + 1.05, 6, "RoofDark")
    if kind not in ("warehouse", "hut"):
        chimney(G, P, -hw * 0.55, hd * 0.25, ze, ze + rise + 0.25)


def retaining(G, L, pad, z):
    """Dressed stone walls on the low sides of a terrace pad where the fill is more than half a stud."""
    c, yaw, hw, hd = pad["c"], pad["yaw"], pad["hw"] + pad["m"], pad["hd"] + pad["m"]
    P = frame(c, yaw)
    n = 0
    for (u0, v0), (u1, v1), (nu, nv) in ((((-hw, -hd), (hw, -hd), (0, -1))), (((hw, -hd), (hw, hd), (1, 0))),
                                         (((hw, hd), (-hw, hd), (0, 1))), (((-hw, hd), (-hw, -hd), (-1, 0)))):
        low = 1e9
        for t in (0.15, 0.5, 0.85):
            u, v = u0 + (u1 - u0) * t + nu * 0.9, v0 + (v1 - v0) * t + nv * 0.9
            q = P(u, v, 0)
            low = min(low, L.natural(q.x, q.y))
        if z - low < 0.5:
            continue
        a, b = P(u0 + nu * 0.15, v0 + nv * 0.15, 0), P(u1 + nu * 0.15, v1 + nv * 0.15, 0)
        mid = (a + b) / 2
        ln = (b - a).length
        ang = math.atan2(b.y - a.y, b.x - a.x)
        G.box(Vector((mid.x, mid.y)), ang, ln / 2 + 0.15, 0.17, max(low - 0.6, -0.4), z + 0.14, "Masonry")
        n += 1
    return n


# ---------------------------------------------------------------- fort
def bastion_trace(c, Rf, n=5, yaw=0.0):
    """A bastioned trace: n arrow-headed bastions joined by curtains (counter-clockwise points, 2D)."""
    pts = []
    for i in range(n):
        a = yaw + 2 * math.pi * i / n
        for r, da in ((0.62, -0.30), (0.74, -0.27), (1.0, 0.0), (0.74, 0.27), (0.62, 0.30)):
            pts.append(Vector((c.x + Rf * r * math.cos(a + da), c.y + Rf * r * math.sin(a + da))))
    return pts


def scale_from(c, pts, dr):
    return [c + (p - c) * (1.0 + dr / max((p - c).length, 1e-6)) for p in pts]


def fort(G, c, z, Rf, rng, gate_dir, n=5):
    """Fort on a pad at height z: battered masonry walls 2.2 high, cordon, parapet, sentry boxes, gatehouse,
    barracks, a keep with a pyramid roof and a flag. Returns the keep-out radius for trees."""
    yaw = math.atan2(gate_dir.y, gate_dir.x) + math.pi / n          # a curtain (not a bastion) faces the town
    tr = bastion_trace(c, Rf, n, yaw)
    z0, z1 = z - 0.5, z + 2.2
    base = scale_from(c, tr, 0.45)
    G.prism([Vector((p.x, p.y, z0)) for p in base], [Vector((p.x, p.y, z1)) for p in tr], "Masonry")
    inner = scale_from(c, tr, -1.0)
    zc = z + 0.9                                                     # the courtyard (rampart fill behind the walls)
    ring_o = [Vector((p.x, p.y, z1)) for p in tr]
    ring_i = [Vector((p.x, p.y, z1)) for p in inner]
    for i in range(len(tr)):                                         # rampart walk
        j = (i + 1) % len(tr)
        G.face([ring_o[i], ring_o[j], ring_i[j], ring_i[i]], "Stone", Vector((c.x, c.y, z1 - 5)))
    G.prism([Vector((p.x, p.y, zc)) for p in inner], [Vector((p.x, p.y, z1)) for p in inner], "Masonry", inward=True)
    G.face([Vector((p.x, p.y, zc)) for p in inner], "Path", Vector((c.x, c.y, zc - 5)))
    if G.detail:
        cord = scale_from(c, tr, 0.12)                               # cordon: a rounded band at the top of the batter
        G.prism([Vector((p.x, p.y, z1 - 0.32)) for p in cord], [Vector((p.x, p.y, z1 - 0.18)) for p in cord], "Stone")
        par_i = scale_from(c, tr, -0.38)                             # parapet with embrasures on the bastion faces
        for i in range(len(tr)):
            j = (i + 1) % len(tr)
            a_o, b_o, a_i, b_i = tr[i], tr[j], par_i[i], par_i[j]
            face_edge = (i % 5) in (1, 2)                            # the two faces of each bastion
            segs = [(0.0, 1.0)]
            if face_edge:
                ln = (b_o - a_o).length
                k = max(2, int(ln / 1.25))
                segs = [(m / k + 0.09, (m + 1) / k - 0.09) for m in range(k)]
            for t0, t1 in segs:
                q = [a_o.lerp(b_o, t0), a_o.lerp(b_o, t1), a_i.lerp(b_i, t1), a_i.lerp(b_i, t0)]
                G.prism([Vector((p.x, p.y, z1 - 0.01)) for p in q], [Vector((p.x, p.y, z1 + 0.55)) for p in q], "Masonry", "Stone")
        for i in range(n):                                           # sentry boxes on the bastion points
            tip = tr[i * 5 + 2]
            sb = c + (tip - c) * (1.0 - 0.35 / (tip - c).length)
            G.cyl(sb, 0.3, 0.3, z1, z1 + 0.75, 6, "Masonry")
            G.cone(sb, 0.38, z1 + 0.75, z1 + 1.25, 6, "RoofDark")
    gd = gate_dir.normalized()                                        # gatehouse on the town curtain
    gp = c + gd * (Rf * 0.62 * math.cos((2 * math.pi / n - 0.6) / 2) + 0.15)
    gy = math.atan2(gd.y, gd.x) + math.pi / 2
    G.box(gp, gy, 1.0, 0.75, z0, z1 + 0.85, "Masonry", "Stone")
    roof(G, gp, gy, 1.0, 0.75, z1 + 0.85, 0.7, "hip", "RoofDark", "Masonry")
    if G.detail:
        P = frame(gp, gy)
        G.face([P(-0.4, -0.78, z), P(0.4, -0.78, z), P(0.4, -0.78, z + 1.25), P(-0.4, -0.78, z + 1.25)], "Window",
               Vector((gp.x, gp.y, z)))
    # the keep to one side of the gate axis, a barracks on the other (both lean toward bastions, where the
    # courtyard is deepest), a flag on the keep
    side = Vector((-gd.y, gd.x))
    bp = c - side * 1.5
    by = math.atan2(gd.y, gd.x)
    G.box(bp, by, 1.0, 0.62, zc - 0.2, zc + 1.6, "WallStone")
    windows(G, frame(bp, by), 1.0, 0.62, zc, 1, door=False, cen=Vector((bp.x, bp.y, zc + 0.8)))
    roof(G, bp, by, 1.0, 0.62, zc + 1.6, 0.65, "hip", "Roof", "WallStone")
    kc = c + side * 1.45
    G.box(kc, gy, 1.15, 1.15, zc - 0.2, zc + 4.0, "Masonry")
    windows(G, frame(kc, gy), 1.15, 1.15, zc + 1.0, 2, door=False, cen=Vector((kc.x, kc.y, zc + 2)))
    roof(G, kc, gy, 1.15, 1.15, zc + 4.0, 1.5, "pyramid", "RoofDark", "Masonry", over=0.18)
    G.box(kc, 0.0, 0.05, 0.05, zc + 5.2, zc + 7.0, "Iron")
    P = frame(kc, gy)
    G.face([P(0.05, 0, zc + 6.45), P(1.15, 0, zc + 6.6), P(1.1, 0, zc + 6.95), P(0.05, 0, zc + 6.98)], "Flag")
    G.face([P(0.05, 0, zc + 6.98), P(1.1, 0, zc + 6.95), P(1.15, 0, zc + 6.6), P(0.05, 0, zc + 6.45)], "Flag")
    return Rf + 3.5


# ---------------------------------------------------------------- towers and landmarks
def watchtower(G, c, z):
    G.cyl(c, 1.2, 1.02, z - 0.5, z + 5.4, 10, "Masonry")
    G.cyl(c, 1.2, 1.22, z + 5.4, z + 5.85, 10, "Stone", "Stone")
    G.cone(c, 1.42, z + 5.75, z + 7.7, 10, "RoofDark")
    if G.detail:
        for a, zz in ((0.3, z + 1.6), (2.4, z + 3.4), (4.4, z + 4.6)):
            d = Vector((math.cos(a), math.sin(a)))
            p = c + d * 1.1
            s = Vector((-d.y, d.x)) * 0.12
            G.face([Vector((p.x - s.x, p.y - s.y, zz)), Vector((p.x + s.x, p.y + s.y, zz)),
                    Vector((p.x + s.x, p.y + s.y, zz + 0.55)), Vector((p.x - s.x, p.y - s.y, zz + 0.55))], "Window",
                   Vector((c.x, c.y, zz)))


def lighthouse(G, c, z, rng, cottage_dir):
    G.cyl(c, 1.3, 0.92, z - 0.5, z + 6.6, 8, "Plaster", phase=0.39)
    G.cyl(c, 1.25, 1.25, z + 6.6, z + 6.82, 8, "Iron", "Iron", phase=0.39)
    G.cyl(c, 0.7, 0.7, z + 6.82, z + 7.75, 8, "Glass", phase=0.39)
    G.cone(c, 0.82, z + 7.75, z + 8.45, 8, "Iron", phase=0.39)
    d = cottage_dir.normalized()
    cc = c + d * 2.6
    building(G, "cottage", cc, math.atan2(d.y, d.x) + math.pi / 2, z, rng, w=2.6, d=2.0, wall="Plaster", roofm="RoofDark")


def harbor_light(G, c, z):
    G.cyl(c, 0.55, 0.42, z - 0.3, z + 2.6, 8, "Plaster")
    G.cyl(c, 0.32, 0.32, z + 2.6, z + 3.1, 8, "Glass")
    G.cone(c, 0.42, z + 3.1, z + 3.5, 8, "Iron")


def windmill(G, c, z, face_dir):
    G.cyl(c, 1.05, 0.78, z - 0.5, z + 3.9, 10, "Plaster")
    G.cone(c, 1.0, z + 3.85, z + 5.0, 10, "RoofBrown")
    d = face_dir.normalized()
    hub = Vector((c.x + d.x * 0.95, c.y + d.y * 0.95, z + 4.0))
    s = Vector((-d.y, d.x, 0))
    for k in range(4):
        a = math.radians(18 + 90 * k)
        arm = s * math.cos(a) + UP * math.sin(a)
        side = arm.cross(Vector((d.x, d.y, 0))).normalized()
        p0, p1 = hub + arm * 0.35, hub + arm * 2.8
        w0, w1 = side * 0.08, side * 0.42
        G.face([p0 - w0 * 0.2, p1 - w0 * 0.2, p1 + w1, p0 + w1 * 0.5], "Sail", hub - Vector((d.x, d.y, 0)) * 3)
        G.face([p0 - w0 * 0.2, p1 - w0 * 0.2, p1 + w1, p0 + w1 * 0.5], "Sail", hub + Vector((d.x, d.y, 0)) * 3)
        G.face([hub - side * 0.05, p1 - side * 0.05, p1 + side * 0.05, hub + side * 0.05], "Timber",
               hub - Vector((d.x, d.y, 0)) * 3)


def beacon(G, c, z):
    G.cyl(c, 1.1, 0.95, z - 0.4, z + 0.9, 9, "Masonry", "Stone")
    G.cyl(c, 0.62, 0.36, z + 0.9, z + 3.6, 8, "Plaster")
    G.cyl(c, 0.45, 0.45, z + 2.0, z + 2.6, 8, "Iron")
    G.cyl(c, 0.3, 0.3, z + 3.6, z + 4.05, 6, "Glass")
    G.cone(c, 0.4, z + 4.05, z + 4.45, 6, "Iron")


def pier(G, start, direction, length, width=1.2, z=0.75):
    d = direction.normalized()
    s = Vector((-d.y, d.x))
    mid = start + d * (length / 2)
    yaw = math.atan2(d.y, d.x)
    G.box(mid, yaw, length / 2, width / 2, z - 0.16, z, "Timber")
    k = max(2, int(length / 1.3))
    for i in range(k + 1):
        p = start + d * (length * i / k)
        for side in (-1, 1):
            q = p + s * side * (width / 2 - 0.08)
            G.box(q, yaw, 0.08, 0.08, -1.6, z + (0.25 if i == k else -0.1), "Timber")


def boat(G, c, yaw, z, L=2.1, W=0.75, mat="Hull"):
    P = frame(c, yaw)
    cen = P(0, 0, z + 0.1)
    h = 0.32
    bow, st_l, st_r = P(L / 2, 0, z + h + 0.06), P(-L / 2, -W * 0.4, z + h), P(-L / 2, W * 0.4, z + h)
    m_l, m_r = P(0, -W / 2, z + h), P(0, W / 2, z + h)
    k_b, k_m, k_s = P(L / 2 - 0.15, 0, z + 0.05), P(0, 0, z - 0.06), P(-L / 2, 0, z + 0.04)
    for a, b, cc, dd in ((st_l, m_l, k_m, k_s), (m_r, st_r, k_s, k_m)):
        G.face([a, b, cc, dd], mat, cen)
    G.face([m_l, bow, k_b, k_m], mat, cen)
    G.face([bow, m_r, k_m, k_b], mat, cen)
    G.face([st_l, k_s, st_r], mat, cen)
    G.face([st_l, st_r, m_r, bow, m_l], "Timber", cen - UP * 3)


def net_rack(G, c, yaw, z):
    P = frame(c, yaw)
    for u in (-0.9, 0.9):
        q = P(u, 0, 0)
        G.box(Vector((q.x, q.y)), yaw, 0.06, 0.06, z - 0.3, z + 1.1, "Timber")
    G.box(c, yaw, 0.95, 0.04, z + 0.98, z + 1.08, "Timber")
    if G.detail:
        G.face([P(-0.85, 0.02, z + 0.35), P(0.85, 0.02, z + 0.35), P(0.85, 0.02, z + 1.0), P(-0.85, 0.02, z + 1.0)],
               "Sail", P(0, -3, z))
        G.face([P(-0.85, 0.02, z + 0.35), P(0.85, 0.02, z + 0.35), P(0.85, 0.02, z + 1.0), P(-0.85, 0.02, z + 1.0)],
               "Sail", P(0, 3, z))


def wreck(G, c, yaw, z):
    """The broken ribs of an old hull on the rocks, half under water (storytelling, no remains)."""
    P = frame(c, yaw)
    G.box(c, yaw, 2.6, 0.12, z - 0.6, z - 0.25, "Hull")
    for i in range(7):
        u = -2.2 + i * 0.72
        hgt = 1.3 - abs(u) * 0.22 - (0.5 if i in (2, 5) else 0.0)
        for side in (-1, 1):
            a, b, cc = P(u, 0, z - 0.3), P(u, side * 0.85, z + hgt * 0.45), P(u + 0.05, side * 0.95, z + hgt)
            G.face([a - UP * 0.0, b, b + Vector((0, 0, 0.0)) + P(0.09, 0, 0) - P(0, 0, 0), a + P(0.09, 0, 0) - P(0, 0, 0)],
                   "Hull", P(u, -side * 3, z))
            G.face([a, b, b + P(0.09, 0, 0) - P(0, 0, 0), a + P(0.09, 0, 0) - P(0, 0, 0)], "Hull", P(u, side * 3, z))
            G.face([b, cc, cc + P(0.09, 0, 0) - P(0, 0, 0), b + P(0.09, 0, 0) - P(0, 0, 0)], "Hull", P(u, -side * 3, z))
            G.face([b, cc, cc + P(0.09, 0, 0) - P(0, 0, 0), b + P(0.09, 0, 0) - P(0, 0, 0)], "Hull", P(u, side * 3, z))


def path(G, L, pts, w=0.95, step=0.55, lift=0.07):
    """A paved path draped on the terrain (after the pads are in)."""
    dense = []
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        k = max(1, int((b - a).length / step))
        dense += [a.lerp(b, t / k) for t in range(k)]
    dense.append(pts[-1])
    rows = []
    for i, p in enumerate(dense):
        a = dense[max(i - 1, 0)]
        b = dense[min(i + 1, len(dense) - 1)]
        t = (b - a).normalized()
        s = Vector((-t.y, t.x)) * (w / 2)
        rows.append([Vector((q.x, q.y, L.height(q.x, q.y) + lift)) for q in (p - s, p + s)])
    for i in range(len(rows) - 1):
        l0, r0 = rows[i]
        l1, r1 = rows[i + 1]
        G.face([l0, r0, r1, l1], "Path", (l0 + r1) / 2 - UP * 5)


def boulder(G, c, r, z, rng):
    """A low, rounded-off rock (two rings and a flat-ish top), sunk into the ground or the shallows; wet and dark."""
    n = 6
    a0 = rng.uniform(0, 6.3)
    sx, sy = rng.uniform(0.8, 1.3), rng.uniform(0.6, 1.0)
    def ring(k_r, dz):
        out = []
        for k in range(n):
            a = a0 + 2 * math.pi * k / n + rng.uniform(-0.2, 0.2)
            rr = r * k_r * rng.uniform(0.85, 1.1)
            out.append(Vector((c.x + rr * sx * math.cos(a), c.y + rr * sy * math.sin(a), z + dz * r)))
        return out
    pts, mid = ring(1.0, 0.0), ring(0.72, 0.38)
    top = Vector((c.x, c.y, z + r * rng.uniform(0.5, 0.65)))
    cen = Vector((c.x, c.y, z))
    for k in range(n):
        a, b, ma, mb = pts[k], pts[(k + 1) % n], mid[k], mid[(k + 1) % n]
        G.face([a, b, mb, ma], "WetRock", cen)
        G.face([ma, mb, top], "WetRock", cen)
    return
    top = Vector((c.x + rng.uniform(-0.2, 0.2) * r, c.y + rng.uniform(-0.2, 0.2) * r, z + r * rng.uniform(0.7, 1.1)))
    bot = Vector((c.x, c.y, z - r * 0.8))
    cen = Vector((c.x, c.y, z))
    for k in range(n):
        a, b = pts[k], pts[(k + 1) % n]
        G.face([a, b, top], "Rock", cen)
        G.face([b, a, bot], "Rock", cen)
