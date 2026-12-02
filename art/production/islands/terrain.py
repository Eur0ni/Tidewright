"""Island terrain, second pass (after review: "raised tabletop pieces with smooth vertical walls and flat tops").
Units are studs. The four island kinds keep their game size and height (BuildWorld: radius home 22 / great 19 /
cove 14 / reef 13, height 9 / 8 / 6 / 4); only the shape language changes.

One geological language for all four kinds: a heightfield on a jittered grid (no polar rings, no disc), built from
- an asymmetric coastline: periodic fractal noise round the island, headlands, bays, a sheltered harbor;
- a tilted plateau: the island is highest on its weather side (away from the bay) and falls gently toward its
  harbor or beach, so cliffs are tall on one side and low on the other (uneven cliff heights);
- strata: the steep ground is stepped into ledges whose heights vary and whose lines wobble (broken ledges),
  flat ground stays smooth;
- rock outcrops (tors) inland and sea stacks offshore, an eroded shoreline with boulders;
- beaches where the ground meets the sea gently; an underwater shelf that falls away in steps;
- town terraces: in the settlement sector the ground is cut into flat terraces with short steep risers.

Kinds read differently from the game camera: home = a big high island with a deep harbor between two headlands;
great port = broad, the flattest top, two harbors, the biggest terraced town; cove = a crescent round a sandy bay;
reef = low, long and broken into rocky flats with channels.
"""
import bpy, bmesh, math, random
from mathutils import Vector, noise

TAU = 2 * math.pi


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def angdiff(a, b):
    return math.atan2(math.sin(a - b), math.cos(a - b))


class Terrain:
    def __init__(self, kind, R, H, seed, side):
        """side: the direction (radians) the island faces the bay with its harbor or beach."""
        self.kind, self.R, self.H, self.seed, self.side = kind, R, H, seed, side
        rng = random.Random(seed)
        self.rng = rng
        self.ph = [rng.uniform(0, 100) for _ in range(8)]
        self.back = side + math.pi + rng.uniform(-0.5, 0.5)       # the weather side: highest ground, tallest cliffs
        # strata: irregular step heights
        lv, z = [], 0.6
        while z < H * 1.6:
            lv.append(z)
            z += rng.uniform(1.1, 2.2) * (0.7 if kind == "reef" else 1.0)
        self.levels = lv
        # outcrops (tors) and sea stacks
        self.tors = []
        for _ in range({"home": 3, "great": 2, "cove": 2, "reef": 3}[kind]):
            a = self.back + rng.uniform(-1.6, 1.6)
            u = rng.uniform(0.25, 0.62)
            self.tors.append((Vector((math.cos(a), math.sin(a), 0)) * R * u, rng.uniform(1.8, 3.2), rng.uniform(1.2, 2.4)))
        self.stacks = []
        for _ in range({"home": 2, "great": 1, "cove": 3, "reef": 4}[kind]):
            a = self.back + rng.uniform(-2.0, 2.0)
            self.stacks.append((a, rng.uniform(1.08, 1.25), rng.uniform(1.2, 2.2), rng.uniform(1.5, 3.5)))
        self.flats = []                     # (centre, radius, z): level ground for a fort or a light
        self.harbors = []
        if kind == "home":
            self.harbors = [side]
        elif kind == "great":
            self.harbors = [side, side + math.pi * 0.9]

    # ---------------------------------------------------------- coastline
    def coast(self, t):
        R, k = self.R, self.kind
        c = Vector((math.cos(t), math.sin(t), 0))
        f = 0.0
        amp = 0.16
        for o in range(4):
            f += amp * noise.noise(Vector((c.x * (1.3 + o * 1.4) + self.ph[o], c.y * (1.3 + o * 1.4), self.ph[o + 4])))
            amp *= 0.5
        r = 1.0 + f
        if k == "home":                       # two headlands embracing a deep, narrow harbor
            for s in (-1, 1):
                r += 0.13 * math.exp(-(angdiff(t, self.side + s * 0.55) / 0.28) ** 2)
            r -= 0.42 * math.exp(-(angdiff(t, self.side) / 0.2) ** 2)
        elif k == "great":                    # broad, two harbors
            for h in self.harbors:
                r -= 0.3 * math.exp(-(angdiff(t, h) / 0.22) ** 2)
        elif k == "cove":                     # a crescent round a sandy bay
            r -= 0.34 * math.exp(-(angdiff(t, self.side) / 0.62) ** 2)
            for s in (-1, 1):
                r += 0.16 * math.exp(-(angdiff(t, self.side + s * 0.95) / 0.25) ** 2)
        elif k == "reef":                     # long and low, broken by channels
            e = 1.0 + 0.28 * math.cos(2 * (t - self.back))
            r *= e
            for a in (self.side + 0.7, self.back + 1.2):
                r -= 0.22 * math.exp(-(angdiff(t, a) / 0.12) ** 2)
        lo, hi = (0.72, 1.12) if k != "reef" else (0.6, 1.14)
        return R * max(lo, min(hi, r))

    def basin_distance(self, x, y):
        """Distance (studs) from the main harbor basin: a segment from the harbor mouth 0.3 R inland."""
        h = self.side
        a2 = Vector((math.cos(h), math.sin(h), 0))
        p0 = a2 * self.coast(h) * 0.95
        p1 = p0 - a2 * (self.R * 0.3)
        p = Vector((x, y, 0))
        seg = p1 - p0
        t = max(0.0, min(1.0, (p - p0).dot(seg) / seg.length_squared))
        return (p - (p0 + seg * t)).length

    # ---------------------------------------------------------- height
    def height(self, x, y):
        R, H, k = self.R, self.H, self.kind
        r = math.hypot(x, y)
        t = math.atan2(y, x)
        rc = self.coast(t)
        d = (rc - r) / R                     # > 0 inland (fraction of the radius)
        tilt = 0.5 + 0.5 * math.cos(angdiff(t, self.back))      # 1 on the weather side, 0 facing the bay
        n1 = noise.noise(Vector((x / R * 2.0 + self.ph[1], y / R * 2.0, 3.1)))
        n2 = noise.noise(Vector((x / R * 5.5, y / R * 5.5 + self.ph[2], 7.7)))
        if d < 0:                           # under water: a shelf that falls away in two steps
            dd = -d
            z = -0.25 - 1.6 * smooth(dd / 0.12) - 1.6 * smooth((dd - 0.18) / 0.2) + 0.25 * n2
            if k == "reef":
                z = -0.35 - 0.6 * smooth(dd / 0.25) - 1.8 * smooth((dd - 0.35) / 0.2) + 0.3 * n2
            for a, u, rad, hh in self.stacks:
                p = Vector((math.cos(a), math.sin(a), 0)) * self.coast(a) * u
                q = math.hypot(x - p.x, y - p.y) / rad
                if q < 1.4:
                    z = max(z, hh * (1 - smooth((q - 0.55) / 0.5)) - 0.3)
            return z
        # land: the plateau height, tilted toward the bay, rolling, with ridges
        flat = {"home": 0.18, "great": 0.1, "cove": 0.2, "reef": 0.3}[k]
        top = H * (0.62 + 0.38 * tilt) * (1 - flat * min(1.0, r / R) ** 2)
        ridge = 1 - abs(noise.noise(Vector((x / R * 1.6 + self.ph[3], y / R * 1.6, 1.3))))
        top += H * (0.12 * n1 + 0.1 * (ridge - 0.5))
        # the rise from the shore: a cliff on the weather side, a long slope toward the bay
        cw = 0.05 + 0.32 * (1 - tilt) ** 1.6 + 0.04 * n2
        if k == "reef":
            cw = 0.12 + 0.2 * (1 - tilt)
        rise = smooth(d / max(cw, 0.03))
        z = top * rise
        # strata on steep ground only: step the cliff into ledges with wobbling lines
        steep = 1 - smooth((cw - 0.08) / 0.2)
        if z > 0.4:
            wob = 0.5 * noise.noise(Vector((x / R * 3.0, y / R * 3.0, self.ph[5])))
            zz = z + wob
            lv = self.levels
            q = zz if zz < lv[0] else lv[-1]
            for a, b in zip(lv, lv[1:]):
                if zz >= a:
                    q = a + (b - a) * smooth((zz - (a + 0.82 * (b - a))) / (0.18 * (b - a))) if zz < b else b
            z = z * (1 - 0.75 * steep) + q * 0.75 * steep
        # tors (outcrops): stepped rock lumps standing out of the top
        for p, rad, hh in self.tors:
            qd = math.hypot(x - p.x, y - p.y) / rad
            if qd < 1.3:
                bump = hh * (1 - smooth((qd - 0.35) / 0.65))
                z = max(z, z + bump * 0.9) if bump > 0 else z
        # the settled side: a long, gentle slope up from a low waterfront (a cove: from the beach), so the town
        # can terrace up it; the rest of the island keeps its cliffs
        if k == "cove":                        # the beach and the slope above it, measured from the shore
            ws = smooth(1 - abs(angdiff(t, self.side)) / 1.05)
            if ws > 0:
                z_set = 0.12 + d * 2.0 if d < 0.13 else 0.38 + (top - 0.38) * smooth((d - 0.13) / 0.72)
                z = z * (1 - ws) + z_set * ws
        elif self.harbors:                    # home, great port: measured from the harbor basin, not the coastline
            db = self.basin_distance(x, y)
            ws = 1 - smooth((db - R * 0.45) / (R * 0.5))
            if ws > 0:
                z_set = 1.0 + (top - 1.0) * smooth((db - R * 0.1) / (R * 0.7))
                z = z * (1 - ws) + min(z, z_set) * ws
                band = 4 * ws * (1 - ws)            # where the town slope meets the high ground: broken ledges, not a ramp
                if band > 0.05 and z > 1.0:
                    wob = 0.4 * noise.noise(Vector((x / R * 4.0, y / R * 4.0, self.ph[6])))
                    st = 1.3
                    q = math.floor((z + wob) / st) * st + st * smooth((((z + wob) / st) % 1.0 - 0.7) / 0.3)
                    z = z * (1 - 0.8 * band) + q * 0.8 * band
        # harbors: a sheltered basin cut into the land, with a flat waterfront round it
        for hdir in self.harbors:
            hc = Vector((math.cos(hdir), math.sin(hdir), 0)) * self.coast(hdir) * 0.95
            a2 = Vector((math.cos(hdir), math.sin(hdir), 0))
            rel = Vector((x, y, 0)) - hc
            along = -rel.dot(a2)
            across = abs(rel.cross(a2).z)
            if -2 < along < R * 0.3:
                wdt = R * 0.12 * (1 - 0.4 * max(0, along) / (R * 0.3))
                if across < wdt:
                    z = min(z, -0.9 + 0.4 * smooth((across - wdt * 0.7) / (wdt * 0.3)))
                elif across < wdt + R * 0.12:
                    z = min(z, 1.1 + 0.6 * smooth((across - wdt) / (R * 0.12)) * z / max(H, 1))
        # town terraces in the settlement sector (home, great, cove)
        if k in ("home", "great", "cove") and z > 0.8:
            s = smooth(1 - abs(angdiff(t, self.side)) / 0.9) * smooth((d - 0.06) / 0.08) * (1 - smooth((d - 0.62) / 0.12))
            if s > 0:
                step = 1.5
                q = math.floor(z / step) * step + 0.35
                q += step * smooth(((z / step) % 1.0 - 0.85) / 0.15)
                z = z * (1 - s) + q * s
        for c, rf, zf in self.flats:            # level ground for a fort or a light, blended into its surroundings
            w = smooth((rf + 2.5 - math.hypot(x - c.x, y - c.y)) / 2.5)
            if w > 0:
                z = z * (1 - w) + zf * w
        return z

    def inside(self, x, y):
        t = math.atan2(y, x)
        return math.hypot(x, y) < self.coast(t)


def build(T, name="IslandTerrain", cell=None, mats=None):
    """Heightfield mesh on a jittered grid out to 1.45 R; faces get Rock / Grass / Sand / Shelf by height and
    slope. mats: list of material names in slot order."""
    R = T.R
    cell = cell or R / 26.0
    ext = R * 1.45
    n = int(2 * ext / cell) + 1
    rng = random.Random(T.seed + 99)
    bm = bmesh.new()
    grid = {}
    for i in range(n):
        for j in range(n):
            x = -ext + i * cell + (rng.uniform(-0.28, 0.28) * cell if 0 < i < n - 1 else 0)
            y = -ext + j * cell + (rng.uniform(-0.28, 0.28) * cell if 0 < j < n - 1 else 0)
            if math.hypot(x, y) > ext + cell:
                continue
            grid[i, j] = bm.verts.new((x, y, T.height(x, y)))
    for i in range(n - 1):
        for j in range(n - 1):
            q = [grid.get((i, j)), grid.get((i + 1, j)), grid.get((i + 1, j + 1)), grid.get((i, j + 1))]
            if None in q:
                continue
            if max(v.co.z for v in q) < -2.6:
                continue                        # deep flat sea floor: nobody sees it
            # split along the shorter diagonal so cliffs do not zig-zag
            if (q[0].co - q[2].co).length < (q[1].co - q[3].co).length:
                bm.faces.new((q[0], q[1], q[2]))
                bm.faces.new((q[0], q[2], q[3]))
            else:
                bm.faces.new((q[0], q[1], q[3]))
                bm.faces.new((q[1], q[2], q[3]))
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.normal_update()
    idx = {m: i for i, m in enumerate(mats)}
    for f in bm.faces:
        c = f.calc_center_median()
        nz = f.normal.z
        if c.z < -0.12:
            m = "Shelf"
        elif nz < 0.62:
            m = "Rock"
        elif c.z < 1.0 and nz > 0.8 and (T.kind == "cove" or not T.inside(c.x * 0.93, c.y * 0.93)):
            m = "Sand"
        elif nz < 0.82:
            m = "Rock"
        else:
            m = "Grass"
        f.material_index = idx[m]
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    for m in mats:
        me.materials.append(bpy.data.materials[m])
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(38))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def decimate(ob, target, name=None):
    """A distant LOD from the same terrain: edge-collapse decimation to `target` triangles (keeps the silhouette and
    material borders)."""
    o = ob.copy()
    o.data = ob.data.copy()
    o.name = name or ob.name + "_LOD"
    bpy.context.scene.collection.objects.link(o)
    tris = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if tris > target:
        md = o.modifiers.new("D", "DECIMATE")
        md.ratio = target / tris
        dg = bpy.context.evaluated_depsgraph_get()
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        o.modifiers.clear()
        o.data = me
    return o
