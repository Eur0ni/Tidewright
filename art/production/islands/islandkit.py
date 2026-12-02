"""Board island kit (Blender 5.x, headless). Units are STUDS (the board's own scale: the ship is 17 studs, islands
are 13-22 studs in radius, src/shared/Config/Map.luau + tools/BuildWorld.luau).

- island_base(): an eroded rocky island from a polar grid: an irregular outline (several noise frequencies, never a
  disk), a plateau, a cliff broken into strata (layered ledges), an optional beach sector that slopes gently to sand,
  an optional harbor inlet, an underwater shelf. Faces get Rock / Grass / Sand / Shelf by height and slope.
- pine(): coastal pines from stacked jagged tiers on a trunk (mature, small, wind-shaped), ~60-110 triangles.
- house(), store(), tower(), light(), fort(), dock(), keep(): settlement pieces simplified for board distance.
"""
import bpy, bmesh, math, os, sys, random, json
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lanterns"))
import lankit as K
from mathutils import Vector, Matrix, noise

HERE = os.path.dirname(os.path.abspath(__file__))
K.MATS[:] = ["Rock", "Grass", "Sand", "Shelf", "Pine", "Trunk", "Stone", "Roof", "Timber", "Plaster", "Ring", "Lane", "Sea", "Hull", "Sail", "Flag"]
K.CLAY.clear()
K.CLAY.update({"Rock": (0.47, 0.46, 0.44, 1), "Grass": (0.47, 0.52, 0.40, 1), "Sand": (0.74, 0.69, 0.57, 1),
               "Shelf": (0.27, 0.40, 0.42, 1), "Pine": (0.22, 0.33, 0.25, 1), "Trunk": (0.36, 0.29, 0.23, 1),
               "Stone": (0.70, 0.67, 0.62, 1), "Roof": (0.35, 0.37, 0.41, 1), "Timber": (0.45, 0.37, 0.30, 1),
               "Plaster": (0.84, 0.82, 0.77, 1), "Ring": (0.9, 0.9, 0.9, 1), "Lane": (0.62, 0.70, 0.74, 1),
               "Sea": (0.18, 0.33, 0.37, 1), "Hull": (0.32, 0.24, 0.18, 1), "Sail": (0.82, 0.78, 0.70, 1), "Flag": (0.9, 0.5, 0.1, 1)})
clear_scene = K.clear_scene
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


def smooth(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


def island_base(R, H, seed, beach=None, inlet=None, n_theta=56, strata=4):
    """Returns (object, height(x, y) sampler, outline radius(theta)). beach / inlet: angle (radians) or None."""
    rng = random.Random(seed)
    ph = [rng.uniform(0, 6.28) for _ in range(6)]

    def Rt(t):
        r = 1 + 0.11 * math.sin(3 * t + ph[0]) + 0.07 * math.sin(5 * t + ph[1]) + 0.045 * math.sin(9 * t + ph[2]) + 0.025 * math.sin(15 * t + ph[3])
        if inlet is not None:
            d = math.atan2(math.sin(t - inlet), math.cos(t - inlet))
            r -= 0.28 * math.exp(-(d / 0.22) ** 2)
        return R * r

    def wsec(t, a, width):
        if a is None:
            return 0.0
        d = math.atan2(math.sin(t - a), math.cos(t - a))
        return smooth(1 - abs(d) / width)

    def h(u, t):
        b = wsec(t, beach, 0.55)
        n = noise.noise(Vector((math.cos(t) * 2.2 + seed, math.sin(t) * 2.2, u * 1.5)))
        if u <= 1.0:
            top = H * (1 - 0.18 * u * u) + 0.5 * n
            c0 = 0.58 + 0.08 * n
            if u < c0:
                cliff = top
            else:
                k = (u - c0) / (1.0 - c0)
                drop = smooth(k ** 0.8)
                raw = top * (1 - drop)
                step = top / strata
                q = math.floor(raw / step + 0.5) * step
                cliff = raw * 0.22 + q * 0.78 + 0.3 * n      # strong strata: ledges and short steep faces
            slope = H * max(0.0, 1 - u) ** 1.2 * 0.9 - 0.05
            return max(-0.2, cliff * (1 - b) + slope * b)
        return -2.6 * smooth((u - 1.0) / 0.35) - 0.05

    bm = bmesh.new()
    us = [0.0, 0.18, 0.34, 0.46, 0.56, 0.63, 0.70, 0.77, 0.84, 0.90, 0.95, 1.0, 1.06, 1.16, 1.35]
    rings = []
    for u in us:
        if u == 0.0:
            rings.append([bm.verts.new((0, 0, h(0, 0)))])
            continue
        ring = []
        for i in range(n_theta):
            t = 2 * math.pi * i / n_theta
            r = Rt(t) * u
            ring.append(bm.verts.new((r * math.cos(t), r * math.sin(t), h(u, t))))
        rings.append(ring)
    for a, b in zip(rings, rings[1:]):
        for i in range(n_theta):
            j = (i + 1) % n_theta
            if len(a) == 1:
                f = bm.faces.new((a[0], b[i], b[j]))
            else:
                f = bm.faces.new((a[i], a[j], b[j], b[i]))
    bmesh.ops.reverse_faces(bm, faces=bm.faces)     # the polar grid winds clockwise seen from above: face up/out
    bm.normal_update()
    for f in bm.faces:
        c = f.calc_center_median()
        if c.z < -0.15:
            m = "Shelf"
        elif f.normal.z < 0.72:
            m = "Rock"
        elif c.z < 1.2 and beach is not None:
            m = "Sand"
        elif c.z < H * 0.5:
            m = "Rock" if f.normal.z < 0.9 else "Grass"
        else:
            m = "Grass"
        f.material_index = K.MATS.index(m)
    me = bpy.data.meshes.new("IslandBase")
    bm.to_mesh(me)
    bm.free()
    for m in K.materials():
        me.materials.append(m)
    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(32))
    ob = bpy.data.objects.new("IslandBase", me)
    bpy.context.scene.collection.objects.link(ob)

    def sample(x, y):
        t = math.atan2(y, x)
        u = math.hypot(x, y) / Rt(t)
        return h(u, t)
    return ob, sample, Rt


def pine(bm_pine, bm_trunk, at, height=5.0, kind="mature", seed=0, lean=(0.0, 0.0)):
    """A coastal pine: a trunk and 3-4 jagged tiers (alternating long and short points, each tier turned and shifted),
    the crown thinning to a point. 'wind': the tiers drift downwind and the crown flattens."""
    rng = random.Random(seed)
    x, y, z = at
    tiers = 4 if kind == "mature" else 3
    trunk_h = height * (0.32 if kind != "small" else 0.22)
    lx, ly = lean
    K.lathe(bm_trunk, [(0, 0), (0.22 * height / 5, 0), (0.12 * height / 5, trunk_h + 0.6), (0, trunk_h + 0.6)], 5, (x, y, z), flat=False)
    for k in range(tiers):
        f = k / tiers
        z0 = z + trunk_h + (height - trunk_h) * f * 0.78
        z1 = z0 + (height - trunk_h) * (0.42 if k < tiers - 1 else 0.5)
        r = height * 0.32 * (1 - f * 0.72) * rng.uniform(0.9, 1.1)
        if kind == "wind":
            r *= 1.15 if k < tiers - 1 else 0.8
        cx = x + lx * f * height * 0.35
        cy = y + ly * f * height * 0.35
        n = 7
        rot = rng.uniform(0, 6.28)
        ring = []
        for i in range(n * 2):
            a = rot + math.pi * i / n
            rr = r * (1.0 if i % 2 == 0 else 0.62)
            ring.append(bm_pine.verts.new((cx + rr * math.cos(a), cy + rr * math.sin(a), z0 + (0.0 if i % 2 == 0 else 0.35 * (z1 - z0) * 0.3))))
        tip = bm_pine.verts.new((cx + lx * 0.3, cy + ly * 0.3, z1 if kind != "wind" else z0 + (z1 - z0) * 0.75))
        for i in range(n * 2):
            bm_pine.faces.new((ring[i], ring[(i + 1) % (n * 2)], tip))
        bm_pine.faces.new(list(reversed(ring)))


def house(G, at, yaw, w=3.0, d=2.4, wall=2.2, roof=1.4, chimney=True):
    """A board-scale house: walls, a gable roof with a little overhang, a chimney (about 40 triangles)."""
    R = _rot3(yaw)
    o = Vector(at)
    K.box(G["Plaster"], o + Z * (wall / 2 - 0.3), R @ X, R @ Y, Z, w / 2, d / 2, wall / 2 + 0.3)
    bm = G["Roof"]
    pts = [(-d / 2 - 0.25, wall - 0.1), (d / 2 + 0.25, wall - 0.1), (0, wall + roof)]
    v0 = [bm.verts.new(o + R @ Vector((-w / 2 - 0.15, p, q))) for p, q in pts]
    v1 = [bm.verts.new(o + R @ Vector((w / 2 + 0.15, p, q))) for p, q in pts]
    fs = [bm.faces.new(v0), bm.faces.new(list(reversed(v1)))]
    for i in range(3):
        j = (i + 1) % 3
        fs.append(bm.faces.new((v0[i], v0[j], v1[j], v1[i])))
    bmesh.ops.recalc_face_normals(bm, faces=fs)
    if chimney:
        c = o + R @ Vector((w / 2 - 0.45, 0.25, 0))
        K.box(G["Stone"], c + Z * (wall + roof * 0.7), R @ X, R @ Y, Z, 0.25, 0.25, roof * 0.55)

def _rot3(yaw):
    return Matrix.Rotation(yaw, 3, "Z")


def store(G, at, yaw, w=5.0, d=3.4):
    """A long storehouse with its gable to the water."""
    house(G, at, yaw, w, d, 2.6, 1.6, chimney=False)


def tower(G, at, h=7.0, w=2.2):
    """A square stone watchtower with a pyramid roof (no battlements)."""
    x, y, z = at
    K.box(G["Stone"], Vector((x, y, z + h / 2 - 0.5)), X, Y, Z, w / 2, w / 2, h / 2 + 0.5)
    K.lathe(G["Roof"], [(w * 0.75, z + h), (0.0, z + h + w * 0.9)], 4, (x, y, 0), phase=45)
    K.box(G["Stone"], Vector((x, y, z + h - 0.25)), X, Y, Z, w / 2 + 0.2, w / 2 + 0.2, 0.25)


def light(G, at, h=8.0):
    """A small lighthouse: tapered white tower, gallery, lantern, cap."""
    x, y, z = at
    K.lathe(G["Plaster"], [(0, z - 0.5), (1.2, z - 0.5), (0.8, z + h), (0, z + h)], 10, (x, y, 0), flat=False)
    K.lathe(G["Stone"], [(0, z + h), (1.15, z + h), (1.15, z + h + 0.3), (0, z + h + 0.3)], 10, (x, y, 0), flat=False)
    K.lathe(G["Sail"], [(0.6, z + h + 0.3), (0.6, z + h + 1.3)], 8, (x, y, 0), flat=False, cap=True)
    K.lathe(G["Roof"], [(0, z + h + 1.3), (0.8, z + h + 1.3), (0, z + h + 2.1)], 8, (x, y, 0), flat=False)


def fort(G, at, r=6.5, yaw=0.0, wall_h=2.2, keep=True):
    """A low coastal fort: a five-bastion star trace (sloped stone walls with a parapet band), a squat keep with a
    pyramid roof and a flagstaff. Reads as a fort from the strategy camera without battlements."""
    x, y, z = at
    bm = G["Stone"]
    pts = []
    for i in range(10):
        a = yaw + math.pi * i / 5
        rr = r if i % 2 == 0 else r * 0.62
        pts.append(Vector((x + rr * math.cos(a), y + rr * math.sin(a))))
    outer_b = [bm.verts.new((p.x, p.y, z - 1.0)) for p in pts]
    c = Vector((x, y))
    outer_t = [bm.verts.new(((c + (p - c) * 0.94).x, (c + (p - c) * 0.94).y, z + wall_h)) for p in pts]
    inner_t = [bm.verts.new(((c + (p - c) * 0.78).x, (c + (p - c) * 0.78).y, z + wall_h)) for p in pts]
    inner_b = [bm.verts.new(((c + (p - c) * 0.78).x, (c + (p - c) * 0.78).y, z + 0.2)) for p in pts]
    n = len(pts)
    fs = []
    for i in range(n):
        j = (i + 1) % n
        fs += [bm.faces.new((outer_b[i], outer_b[j], outer_t[j], outer_t[i])), bm.faces.new((outer_t[i], outer_t[j], inner_t[j], inner_t[i])),
               bm.faces.new((inner_t[i], inner_t[j], inner_b[j], inner_b[i]))]
    floor = bm.faces.new(list(reversed(inner_b)))
    bmesh.ops.recalc_face_normals(bm, faces=fs + [floor])
    for i in range(0, n, 2):                       # a parapet band on each bastion point
        p = c + (pts[i] - c) * 0.9
        K.box(G["Stone"], Vector((p.x, p.y, z + wall_h + 0.3)), X, Y, Z, 0.6, 0.6, 0.3)
    if keep:
        K.box(G["Stone"], Vector((x, y, z + 2.0)), X, Y, Z, 1.6, 1.6, 2.2)
        K.lathe(G["Roof"], [(2.3, z + 4.2), (0.0, z + 5.8)], 4, (x, y, 0), phase=45)
        K.tube(G["Timber"], [Vector((x, y, z + 5.6)), Vector((x, y, z + 8.0))], 0.08, n=4)
        K.box(G["Flag"], Vector((x + 0.7, y, z + 7.6)), X, Y, Z, 0.7, 0.03, 0.4)


def dock(G, start, direction, length=7.0, width=1.6, z=0.4):
    """A small timber pier from the shore out over the water on posts."""
    d = Vector(direction).normalized()
    s = Vector((-d.y, d.x, 0))
    a = Vector(start)
    for k in range(int(length / 1.6) + 1):
        p = a + d * (k * 1.6)
        for side in (-1, 1):
            q = p + s * side * (width / 2 - 0.15)
            K.tube(G["Timber"], [q - Z * 3.0 + Z * z, q + Z * (z + 0.05)], 0.12, n=4)
    c = a + d * (length / 2)
    K.box(G["Timber"], Vector((c.x, c.y, z + 0.15)), d, s, Z, length / 2, width / 2, 0.12)


def keep_piece(G, at):
    tower(G, at, 6.0, 3.0)
