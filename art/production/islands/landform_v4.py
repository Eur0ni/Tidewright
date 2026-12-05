"""Island environment kit v4: the landforms (5 Dec 2026, priority 5 of the consolidated review of 4 Dec: "some
islands still look like circular elevated platforms; irregular cliff heights, eroded ledges, shoreline inlets,
settlements integrated with the terrain; four distinct benchmark island types"). Studs, sea level z = 0.

Why a new generator: terrain.py (v2/v3) put a tilted plateau almost to the coast and dropped it in one wall, so every
kind still read as a raised table. Here the land is a hill landscape first and the coast cuts into it:
- the outline is a union of ellipse lobes (body, headlands, arms) minus cuts (harbors, coves), roughened by noise and
  notched by gullies, so inlets can be deep and shapes are not round;
- the ground is gaussian hills (a summit off-centre on the weather side, lesser hills) minus valleys that run down to
  the harbor or a beach, plus noise; so the land's height where it meets the sea changes all the way round: tall
  cliffs on the weather side, a low rocky shore elsewhere, beaches where a valley reaches the sea;
- the drop to the sea is steep where the land is high (a cliff) and gentle where it is low (a beach); the steep
  ground is cut into strata, ledges of varying height on a tilted bed, broken by noise (eroded ledges);
- sea stacks and breakwaters are separate lobes with their own height; a harbor front is a quay band: flat, with a
  vertical wall into dredged water; the materials pass turns quays and moles into stone;
- building pads: flat terraces cut and filled into the slope for each building, fort and tower; the settlement pass
  adds retaining walls where the fill is high.
"""
import math
import random
import bmesh
import bpy
from mathutils import Vector, noise

TAU = 2 * math.pi
SLOTS = ["Rock", "Grass", "Sand", "Shelf", "Stone", "WetRock"]
ROCK, GRASS, SAND, SHELF, STONE, WET = range(6)


def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ss(a, b, x):
    t = clamp((x - a) / (b - a))
    return t * t * (3 - 2 * t)


def lerp(a, b, t):
    return a + (b - a) * t


def smin(a, b, k):
    h = clamp(0.5 + 0.5 * (b - a) / k)
    return lerp(b, a, h) - k * h * (1 - h)


def smax(a, b, k):
    return -smin(-a, -b, k)


def V(x, y):
    return Vector((x, y))


def seg(p, a, b):
    ab = b - a
    t = clamp((p - a).dot(ab) / max(ab.length_squared, 1e-9))
    q = a + ab * t
    return (p - q).length, t, (ab.x * (p.y - a.y) - ab.y * (p.x - a.x))   # distance, t, side (+ = left)


def poly(p, pts):
    best = (1e9, 0, 0.0, 0.0)
    for i in range(len(pts) - 1):
        d, t, side = seg(p, pts[i], pts[i + 1])
        if d < best[0]:
            best = (d, i, t, side)
    return best


class Land:
    def __init__(self, kind, R, H, seed):
        self.kind, self.R, self.H, self.seed = kind, R, H, seed
        r = random.Random(seed)
        self.o = Vector((r.uniform(-300, 300), r.uniform(-300, 300), r.uniform(-300, 300)))
        self.lobes, self.cuts, self.hills, self.valleys = [], [], [], []
        self.beaches, self.stacks, self.moles, self.quays, self.pads, self.stone_pads = [], [], [], [], [], []
        self.base = 0.6
        self.coast_amp = 1.3
        self.gully = 0.9
        self.dip = V(0.08, 0.06)
        self.step = 1.45
        self.inland_ledges = 0.3
        self.shelf = (0.9, 1.6, 2.6, 3.5, 8.5)       # first drop, its width, deep drop, its start and end (studs)
        self.Rg = R * 1.12 + 1.0
        self.limit = R * 1.12                       # the land must stay inside this (the ring is at R*1.12+3)

    # ------------------------------------------------------------ noise
    def fbm(self, p, f, octaves=3, salt=0):
        s, a, tot = 0.0, 1.0, 0.0
        for k in range(octaves):
            s += a * noise.noise(Vector((p.x * f + self.o.x + salt * 17.1, p.y * f + self.o.y - salt * 9.3, self.o.z + k * 3.7)))
            tot += a
            a *= 0.5
            f *= 2.03
        return s / tot

    def ridged(self, p, f, salt=0):
        return 1.0 - abs(noise.noise(Vector((p.x * f + self.o.y + salt, p.y * f + self.o.z, self.o.x))))

    # ------------------------------------------------------------ shape
    @staticmethod
    def ell(p, e):
        c, rx, ry, a = e
        d = p - c
        ca, sa = math.cos(a), math.sin(a)
        u, v = d.x * ca + d.y * sa, -d.x * sa + d.y * ca
        return (1.0 - math.sqrt((u / rx) ** 2 + (v / ry) ** 2)) * min(rx, ry)

    def coast(self, p):
        F = None
        for e in self.lobes:
            f = self.ell(p, e)
            F = f if F is None else smax(F, f, 2.2)
        near = 1.0 - ss(0.5, 4.0, abs(F))
        F += self.coast_amp * self.fbm(p, 0.085, 3) + 0.4 * self.fbm(p, 0.42, 2, salt=7)
        F -= self.gully * near * ss(0.82, 0.97, self.ridged(p, 0.27, salt=5))     # gullies notch the cliffs
        for e in self.cuts:
            F = smin(F, -self.ell(p, e), 1.3)
        return F

    def land(self, p):
        S = self.base
        for c, h, r in self.hills:
            S += h * math.exp(-(p - c).length_squared / (r * r))
        for pts, depth, w in self.valleys:
            d, i, t, _ = poly(p, pts)
            along = (i + t) / (len(pts) - 1)
            S -= depth * math.exp(-(d / w) ** 2) * ss(0.0, 0.3, along)
        S += 0.09 * self.H * self.fbm(p, 0.075, 3, salt=3) + 0.3 * (self.ridged(p, 0.15, salt=2) - 0.5)
        S = max(S, 0.35)
        k = self.beach_k(p)
        if k > 0:
            S = lerp(S, min(S, 0.5), k)
        return S

    def beach_k(self, p):
        k = 0.0
        for c, r in self.beaches:
            k = max(k, ss(r, r * 0.5, (p - c).length))
        return k

    def ledges(self, p, h, w):
        """Strata: flat ledges and steep risers on a tilted, wobbling bed; the step height varies."""
        if w <= 0:
            return h
        tz = h + self.dip.dot(p) + 0.35 * self.fbm(p, 0.22, 2, salt=13)
        s = self.step * (1.0 + 0.28 * self.fbm(p, 0.05, 2, salt=17))
        k = math.floor(tz / s)
        f = tz / s - k
        ht = (k + ss(0.45, 0.95, f)) * s - (tz - h)
        return lerp(h, ht, w)

    def profile(self, p, F, S, wc_k=1.0, wall=False, reef=False):
        if F >= 0:
            wc = 0.16 if wall else lerp(4.6, 1.15, ss(0.9, 3.2, S)) * wc_k
            c = min(F / wc, 1.0)
            h = lerp(-0.35, S, 1.0 - (1.0 - c) ** 2.4)
            if not wall:
                cliff = (1.0 - ss(0.7, 1.0, c)) * ss(1.4, 2.4, S)
                inland = self.inland_ledges * ss(0.55, 0.75, self.fbm(p, 0.06, 2, salt=19) + 0.5) * ss(0.35, 0.6, S / self.H)
                h = self.ledges(p, h, max(cliff * 0.9, inland))
                h = min(h, S + 0.1)
            return h
        u = -F
        d1, w1, d2, a2, b2 = self.shelf
        if wall:
            return -0.35 - 1.2 * ss(0.0, 0.3, u) - d2 * ss(a2, b2, u)
        return -0.35 - d1 * ss(0.0, w1, u) - d2 * ss(a2, b2, u)

    def natural(self, x, y):
        p = V(x, y)
        F = self.coast(p)
        h = self.profile(p, F, self.land(p))
        for c, r, hs in self.stacks:
            Fs = r - (p - c).length + 0.3 * self.fbm(p, 0.6, 2, salt=11)
            if Fs > -3.0:
                h = max(h, self.profile(p, Fs, hs * (1.0 + 0.12 * self.fbm(p, 0.4, 2, salt=23)), wc_k=0.35))
        for pts, hw, z in self.moles:
            d = poly(p, pts)[0]
            if d < hw + 4.0:
                h = max(h, self.profile(p, hw - d, z, wall=True))
        return h

    def height(self, x, y):
        h = self.natural(x, y)
        p = V(x, y)
        for pts, hw, z in self.quays:                 # land on the left of the polyline's direction
            d, i, t, side = poly(p, pts)
            if d < hw + 3.0:
                if d <= hw:
                    h = z
                elif side > 0:
                    h = lerp(z, h, ss(hw, hw + 2.2, d)) if h < z + 3 else h
                elif h < 0.6 and d < hw + 2.2:          # dredged water along the quay (not into the banks)
                    h = min(h, -1.55)
        for pd in self.pads:
            sd = self.pad_sd(p, pd)
            if sd < pd["m"] + pd["b"]:
                w = 1.0 - ss(pd["m"], pd["m"] + pd["b"], sd)
                if sd > pd["m"]:
                    w *= ss(-0.4, 0.3, h)                 # a pad's sloping edge never builds land out over the sea
                h = lerp(h, pd["z"], w)
        return h

    @staticmethod
    def pad_sd(p, pd):
        d = p - pd["c"]
        if "r" in pd:
            return d.length - pd["r"]
        ca, sa = math.cos(pd["yaw"]), math.sin(pd["yaw"])
        u, v = abs(d.x * ca + d.y * sa) - pd["hw"], abs(-d.x * sa + d.y * ca) - pd["hd"]
        return math.hypot(max(u, 0), max(v, 0)) + min(max(u, v), 0)

    def grad(self, x, y, e=0.5):
        return V((self.natural(x + e, y) - self.natural(x - e, y)) / (2 * e),
                 (self.natural(x, y + e) - self.natural(x, y - e)) / (2 * e))

    def stone_zone(self, p):
        for pts, hw, z in self.quays + self.moles:
            if poly(p, pts)[0] < hw + 0.12:
                return True
        for pd in self.stone_pads:
            if self.pad_sd(p, pd) < pd["m"] + 0.05:
                return True
        return False

    def material(self, c, nz):
        p = V(c.x, c.y)
        h = c.z
        if self.stone_zone(p):
            return STONE
        if h < -0.3:
            return SHELF
        if self.beach_k(p) > 0.3 and h < 1.0 and nz > 0.82:
            return SAND
        if nz < 0.7:
            return WET if h < 0.6 else ROCK
        if h < 0.4:
            return WET
        if h > 0.5 * self.H and self.fbm(p, 0.2, 2, salt=21) > 0.33 and nz < 0.97:
            return ROCK
        return GRASS

    # ------------------------------------------------------------ checks
    def outline_facts(self):
        """Land radius (worst direction) and the height of the land at the coast all round (cliff heights)."""
        rmax, heights = 0.0, []
        for k in range(180):
            a = TAU * k / 180
            d = V(math.cos(a), math.sin(a))
            last_in = None
            r = 0.5
            while r < self.Rg:
                if self.height(d.x * r, d.y * r) > 0.0:
                    last_in = r
                r += 0.25
            if last_in:
                rmax = max(rmax, last_in)
                inner = max(0.5, last_in - 2.5)
                heights.append(max(self.height(d.x * q, d.y * q) for q in (inner, inner + 0.8, inner + 1.6)))
        heights.sort()
        n = len(heights)
        return dict(r_max=round(rmax, 1), limit=round(self.limit, 1),
                    coast_height_min=round(heights[0], 1) if n else 0, coast_height_median=round(heights[n // 2], 1) if n else 0,
                    coast_height_max=round(heights[-1], 1) if n else 0)


def build(L, name, cell=0.4, coll=None, deep=-3.3):
    """Heightfield mesh on a square grid; each quad is split along its flatter diagonal (cleaner cliffs); quads that are
    all deep water are left out (the sea hides them). Materials from Land.material. Returns the object."""
    n = int(2 * L.Rg / cell) + 1
    Hs = [[L.height(-L.Rg + i * cell, -L.Rg + j * cell) for i in range(n)] for j in range(n)]
    bm = bmesh.new()
    vid = {}

    def v(i, j):
        k = (i, j)
        if k not in vid:
            vid[k] = bm.verts.new((-L.Rg + i * cell, -L.Rg + j * cell, Hs[j][i]))
        return vid[k]

    for j in range(n - 1):
        for i in range(n - 1):
            a, b, c, d = Hs[j][i], Hs[j][i + 1], Hs[j + 1][i + 1], Hs[j + 1][i]
            if max(a, b, c, d) < deep:
                continue
            va, vb, vc, vd = v(i, j), v(i + 1, j), v(i + 1, j + 1), v(i, j + 1)
            tris = ((va, vb, vc), (va, vc, vd)) if abs(a - c) <= abs(b - d) else ((va, vb, vd), (vb, vc, vd))
            for t in tris:
                bm.faces.new(t)
    bm.normal_update()
    for f in bm.faces:
        f.material_index = L.material(f.calc_center_median(), f.normal.z)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for s in SLOTS:
        me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
    ob = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(ob)
    return ob


def decimate(ob, target, name=None):
    """A decimated copy (collapse), smooth-shaded with sharp edges by angle (rock facets stay crisp)."""
    me = ob.data.copy()
    o2 = bpy.data.objects.new(name or ob.name + "_dec", me)
    for c in ob.users_collection:
        c.objects.link(o2)
    tris = len(me.polygons)
    m = o2.modifiers.new("D", "DECIMATE")
    m.ratio = min(1.0, target / max(tris, 1))
    m.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get()
    me2 = bpy.data.meshes.new_from_object(o2.evaluated_get(dg))
    o2.modifiers.clear()
    o2.data = me2
    smooth_by_angle(o2, 38)
    return o2


def smooth_by_angle(ob, deg):
    me = ob.data
    for p in me.polygons:
        p.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(me)
    lim = math.radians(deg)
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > lim:
            e.smooth = False
        elif len(e.link_faces) == 2 and e.link_faces[0].material_index != e.link_faces[1].material_index:
            e.smooth = e.calc_face_angle(0.0) < lim * 0.5
    bm.to_mesh(me)
    bm.free()


def tri_count(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)
