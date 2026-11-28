"""Tidewright Phase 3 prototype: one home island, its dock and one medium ship (Jakub's onboarding day, 28 Nov 2026).

Run from the command line (no window, little memory):
    blender -b --factory-startup --python prototypes/phase3-harbor/harbor.py

It writes:
  prototypes/phase3-harbor/out/Phase3Harbor.glb  the three models side by side, for Import 3D later
                                                  (pieces named <Model>__<Material>__C_<hex>, front at -Y)
  tools/Prototypes/Phase3HarborData.luau          the same triangles for the Studio preview (EditableMesh, no upload),
                                                  built by tools/Prototypes/Phase3Harbor.luau
and prints the triangle report.

Look (docs/DESIGN.md 2.2): realistic but simple shapes, dark grey-blue stone, weathered wood, sails in the captain's
colour, warm lanterns; foggy harbor at dusk. Faceted low-poly (flat normals), no textures of our own: Roblox's own
materials (Slate, Basalt, Wood...) give the surface.

Budgets (triangles x how many stand in a match, roblox-brain/lessons/count-triangles-before-placing-many):
  island <= 3,000 (21 islands: ~63k)   medium ship <= 1,500 (up to ~40 ships: ~60k)   dock <= 1,000 (6 homes: 6k)
Scale = the real bay: home island radius 22 studs, top 9 studs over the water; ships ~16 studs long.
Units: 1 Blender unit = 1 stud, Z up, the front of a model at -Y, water at z = 0.
"""

import math
import os
import random

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(HERE, "out")
DATA = os.path.join(REPO, "tools", "Prototypes", "Phase3HarborData.luau")

BUDGET = {"Island": 3000, "IslandGreat": 3000, "IslandCove": 2000, "IslandReef": 1500, "Dock": 1000, "Ship": 1500, "ShipSmall": 900, "ShipLarge": 2200}

# Colours (sRGB hex) and Roblox materials. Captain colour: seat 1 (Red, shared/Config/Seats) on the "Paint" pieces,
# which the game would tint per captain.
STONE = ("Slate", "46505A")
STONE_LIGHT = ("Slate", "5D666E")
RIM = ("Slate", "A39C8F")  # the pale rim that outlines an island from the game camera
WET = ("Basalt", "2A3138")
TURF = ("Grass", "4A5639")
PINE = ("Grass", "2D3A2E")
TRUNK = ("Wood", "3B2E24")
WOOD = ("Wood", "6B5A48")
WOOD_2 = ("Wood", "5C4D3E")
WOOD_WET = ("Wood", "362C24")
TAR = ("Wood", "33291F")
DECK = ("WoodPlanks", "8A7458")
CABIN = ("Wood", "4A3A2C")
ROOF = ("Slate", "2E3338")
IRON = ("Metal", "2B2B2D")
ROPE = ("Fabric", "8C7A5B")
CANVAS = ("Fabric", "D2C7AE")
PAINT = ("Fabric", "D55E00")  # the captain's colour: sail and pennant
LAMP = ("Neon", "FFB75E")
WINDOW = ("Neon", "E89A4A")


# ---------------------------------------------------------------- geometry as plain lists, one list per piece


class Model:
    def __init__(self, name):
        self.name = name
        self.parts = {}  # (material, hex) -> {"v": [Vector], "f": [[i...]]}
        self.lamps = []  # light points (Vector), for PointLights in Studio
        self.anchors = {}  # named points ("dock": where a pier starts), for placing models together

    def add(self, key, verts, faces, matrix):
        p = self.parts.setdefault(key, {"v": [], "f": []})
        base = len(p["v"])
        p["v"].extend(matrix @ Vector(v) for v in verts)
        p["f"].extend([base + i for i in f] for f in faces)

    def triangles(self):
        return sum(sum(len(f) - 2 for f in p["f"]) for p in self.parts.values())


def mat(loc=(0, 0, 0), rot=(0, 0, 0), scale=(1, 1, 1)):
    return (
        Matrix.Translation(Vector(loc))
        @ Euler(tuple(math.radians(a) for a in rot)).to_matrix().to_4x4()
        @ Matrix.Diagonal(Vector((*scale, 1)))
    )


def box(m, key, size, loc, rot=(0, 0, 0)):
    """A box, `size` (x, y, z) round its centre `loc`."""
    x, y, z = (s / 2 for s in size)
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    f = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
    m.add(key, v, f, mat(loc, rot))


def cylinder(m, key, r, h, loc, rot=(0, 0, 0), n=8, r_top=None, caps=True):
    """Along local +Z from the base point `loc`; `r_top` makes a cone or a tapered post."""
    rt = r if r_top is None else r_top
    v = []
    for i in range(n):
        a = 2 * math.pi * i / n
        v.append((r * math.cos(a), r * math.sin(a), 0))
    for i in range(n):
        a = 2 * math.pi * i / n
        v.append((rt * math.cos(a), rt * math.sin(a), h))
    f = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)]
    if caps:
        f.append(list(reversed(range(n))))
        if rt > 0.001:
            f.append(list(range(n, 2 * n)))
    m.add(key, v, f, mat(loc, rot))


def cone(m, key, r, h, loc, n=7):
    v = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), 0) for i in range(n)] + [(0, 0, h)]
    f = [[i, (i + 1) % n, n] for i in range(n)] + [list(reversed(range(n)))]
    m.add(key, v, f, mat(loc))


def rock(m, key, radius, loc, scale=(1, 1, 0.6), rot=(0, 0, 0), seed=0):
    """A faceted boulder: an icosphere with its points pushed in and out."""
    bm = bmesh.new()
    try:
        bmesh.ops.create_icosphere(bm, subdivisions=1, radius=radius)
    except TypeError:
        bmesh.ops.create_icosphere(bm, subdivisions=1, diameter=radius * 2)
    rng = random.Random(seed)
    v = [tuple(vert.co * rng.uniform(0.8, 1.15)) for vert in bm.verts]
    f = [[vert.index for vert in face.verts] for face in bm.faces]
    bm.free()
    m.add(key, v, f, mat(loc, rot, scale))


def lantern(m, base, height=5.2, arm=True):
    """An iron lamp post with a warm glass lamp (and its light point)."""
    x, y, z = base
    cylinder(m, IRON, 0.18, height, (x, y, z), n=6)
    box(m, IRON, (0.7, 0.7, 0.2), (x, y, z + 0.1))
    top = Vector((x, y, z + height))
    if arm:
        box(m, IRON, (1.3, 0.14, 0.14), (x + 0.55, y, z + height - 0.3))
        top = Vector((x + 1.1, y, z + height - 0.5))
    lamp_c = top - Vector((0, 0, 0.55))
    box(m, IRON, (0.62, 0.62, 0.12), tuple(lamp_c + Vector((0, 0, 0.45))))
    box(m, LAMP, (0.42, 0.42, 0.7), tuple(lamp_c))
    box(m, IRON, (0.55, 0.55, 0.1), tuple(lamp_c - Vector((0, 0, 0.4))))
    m.lamps.append(lamp_c)


# ---------------------------------------------------------------- the islands (four kinds, tools/BuildWorld sizes)

# radius and top height as the real bay (BuildWorld SIZE / HEIGHT), and what stands on each kind
KINDS = {
    "home": dict(name="Island", R=22.0, top=8.6, seed=7, quay=True),
    "great": dict(name="IslandGreat", R=19.0, top=7.6, seed=11, quay=True),
    "cove": dict(name="IslandCove", R=14.0, top=5.6, seed=5, quay=False),
    "reef": dict(name="IslandReef", R=13.0, top=3.4, seed=3, quay=False),
}
LIGHTHOUSE = ("Slate", "C9C1B0")
LIGHTHOUSE_BAND = ("Slate", "8E3B2E")
SAND = ("Sand", "8F8268")


def banner(m, px, py, base, height=9.8):
    """The owner's banner on a pole (captain's colour, tinted per owner in the game); faces the game camera."""
    top = base + height - 0.3
    cylinder(m, TRUNK, 0.16, height, (px, py, base - 0.3), n=6)
    bv = [(px, py, top - 0.3), (px + 4.4, py, top - 0.7), (px + 4.4, py, top - 3.3), (px, py, top - 2.9)]
    m.add(PAINT, bv, [[0, 3, 2, 1]], Matrix.Identity(4))
    m.add(PAINT, bv, [[0, 1, 2, 3]], Matrix.Identity(4))  # the back side, its own points


def house(m, hx, hy, hz, w=8.0, d=6.0, h=4.6, windows=3, chimney=True, lamp=True):
    """Stone walls, a dark slate roof, warm windows facing -Y, a door, a chimney."""
    box(m, STONE_LIGHT, (w, d, h), (hx, hy, hz + h / 2))
    rw, rd = w / 2 + 0.4, d / 2 + 0.4
    roof_v = [(-rw, -rd, 0), (rw, -rd, 0), (rw, rd, 0), (-rw, rd, 0), (-rw, 0, d * 0.43), (rw, 0, d * 0.43)]
    roof_f = [[0, 1, 5, 4], [2, 3, 4, 5], [0, 4, 3], [1, 2, 5], [0, 3, 2, 1]]
    m.add(ROOF, roof_v, roof_f, mat((hx, hy, hz + h)))
    for k in range(windows):
        wx = (k - (windows - 1) / 2) * (w / (windows + 1)) * 1.1
        box(m, WINDOW, (0.9, 0.14, 1.1), (hx + wx, hy - d / 2 - 0.02, hz + h * 0.57))
    box(m, CABIN, (1.3, 0.14, 2.3), (hx + w / 2 - 1.0, hy - d / 2 - 0.02, hz + 1.15))
    if chimney:
        box(m, STONE, (1.1, 1.1, 2.6), (hx - w / 3, hy + d / 5, hz + h + 1.4))
    if lamp:
        m.lamps.append(Vector((hx, hy - d / 2 - 0.6, hz + h * 0.57)))


def pine(m, x, y, z, s):
    cylinder(m, TRUNK, 0.35 * s, 1.6 * s, (x, y, z - 0.3), n=5, caps=False)
    for lvl, (r, h) in enumerate(((2.6, 3.4), (2.0, 3.0), (1.3, 2.6))):
        cone(m, PINE, r * s, h * s, (x, y, z + 1.0 * s + lvl * 1.7 * s), n=7)


def lighthouse(m, x, y, base):
    """A stone lighthouse with a red band and a glowing lamp room (marks the places that launch ships)."""
    cylinder(m, LIGHTHOUSE, 1.9, 4.5, (x, y, base - 0.4), n=10, r_top=1.6)
    cylinder(m, LIGHTHOUSE_BAND, 1.62, 2.2, (x, y, base + 4.1), n=10, r_top=1.5)
    cylinder(m, LIGHTHOUSE, 1.52, 4.0, (x, y, base + 6.3), n=10, r_top=1.3)
    cylinder(m, IRON, 1.7, 0.3, (x, y, base + 10.3), n=10)
    box(m, LAMP, (1.6, 1.6, 1.6), (x, y, base + 11.4))
    cone(m, ROOF, 1.5, 1.6, (x, y, base + 12.2), n=10)
    m.lamps.append(Vector((x, y, base + 11.4)))


def build_island(kind="home"):
    """Origin = the island's middle at the water. Harbor kinds (home, great) have a quay at -Y and an anchor "dock"
    where the pier starts."""
    k = KINDS[kind]
    m = Model(k["name"])
    m.anchors = {}
    rng = random.Random(k["seed"])
    R, TOP, quay = k["R"], k["top"], k["quay"]
    s = R / 22.0
    N = 36 if R >= 18 else 28
    raw = [rng.uniform(-1, 1) for _ in range(N)]
    wob = [(raw[i - 1] + 2 * raw[i] + raw[(i + 1) % N]) / 4 for i in range(N)]

    def front_low(a):
        """1 at the harbor side (-Y), 0 round the back: the hill slopes down to the quay there (harbor kinds)."""
        if not quay:
            return 0.0
        d = math.atan2(math.sin(a + math.pi / 2), math.cos(a + math.pi / 2))  # angle from -Y
        return max(0.0, math.cos(d * 1.7)) ** 1.5 if abs(d) < math.pi / 1.7 else 0.0

    LOW = 3.2  # the front edge, just over the quay (2.6)
    # the home island's layers (z, radius, roughness), scaled to this kind's size and height
    base_layers = [(-4.0, 24.8, 0.5), (0.0, 23.2, 0.6), (1.3, 22.7, 0.5), (4.3, 21.9, 0.9), (6.9, 20.9, 0.8), (8.6, 19.6, 0.4)]
    layers = []
    for z0, r0, rough in base_layers:
        z = z0 if z0 <= 1.3 else 1.3 + (z0 - 1.3) * (TOP - 1.3) / (8.6 - 1.3)
        layers.append((z, r0 * s, rough * max(0.6, s)))

    def ring(li):
        z0, r0, rough = layers[li]
        pts = []
        for i in range(N):
            a = 2 * math.pi * i / N
            r = r0 * (1 + 0.07 * wob[i]) + rng.uniform(-rough, rough) * 0.6
            z = z0
            if z0 > 1.3:
                edge = TOP - (TOP - LOW) * front_low(a)
                z = 1.3 + (z0 - 1.3) * (edge - 1.3) / (TOP - 1.3) + rng.uniform(-0.15, 0.15)
            pts.append((r * math.cos(a), r * math.sin(a), z))
        return pts

    rings = [ring(i) for i in range(len(layers))]

    def band(key, lo, hi):
        verts, faces = [], []
        for li in range(lo, hi + 1):
            verts.extend(rings[li])
        for li in range(hi - lo):
            for i in range(N):
                a, b = li * N + i, li * N + (i + 1) % N
                faces.append([a, b, b + N, a + N])
        m.add(key, verts, faces, Matrix.Identity(4))

    band(WET, 0, 2)  # wet dark stone from under the water to the tide line
    band(STONE, 2, 5)  # the cliffs

    # the top: from the cliff edge in to a low dome (sloping to the quay on harbor kinds)
    edge = rings[-1]
    verts = list(edge)
    for frac, rise in ((0.66, 0.55 * s), (0.33, 0.9 * s)):
        for i in range(N):
            x, y, z = edge[i]
            slope = front_low(math.atan2(y, x))
            verts.append((x * frac, y * frac, z + rise * (1 - slope * 0.6) + rng.uniform(-0.12, 0.12)))
    verts.append((0, 2.0 * s if quay else 0.0, TOP + 1.1 * s))
    faces = []
    for li in range(2):
        for i in range(N):
            a, b = li * N + i, li * N + (i + 1) % N
            faces.append([a, b, b + N, a + N])
    c = len(verts) - 1
    for i in range(N):
        faces.append([2 * N + i, 2 * N + (i + 1) % N, c])
    m.add(TURF, verts, faces, Matrix.Identity(4))

    # A pale stone rim along the top edge. From the game's own camera (600 studs away) an island is a few dozen pixels
    # wide, and dark turf on dark cliffs vanished into the sea (Check when back/phase3-prototype/4-which-light.jpg).
    # The game can tint it in the owner's colour (tools/Prototypes/Phase3Harbor.luau, ownerRim).
    rim_v, rim_f = [], []
    for scale, lift in ((1.01, 0.25), (0.93, 0.45)):
        for i in range(N):
            x, y, z = edge[i]
            rim_v.append((x * scale, y * scale, z + lift))
    for i in range(N):
        a, b = i, (i + 1) % N
        rim_f.append([a, b, b + N, a + N])
    m.add(RIM, rim_v, rim_f, Matrix.Identity(4))

    # boulders along the tide line (not on the quay side of a harbor)
    count = max(5, int(10 * s))
    for j in range(count):
        a = 2 * math.pi * (j + rng.uniform(0.1, 0.6)) / count
        if quay and abs(math.atan2(math.sin(a + math.pi / 2), math.cos(a + math.pi / 2))) < 0.5:
            continue
        r = R * 1.064 + rng.uniform(-0.5, 1.2) * s
        rock(m, WET, rng.uniform(1.4, 2.6) * max(0.7, s), (r * math.cos(a), r * math.sin(a), rng.uniform(-0.2, 0.4)), (1.2, 1, 0.7), (0, 0, math.degrees(a)), seed=k["seed"] * 10 + j)

    if quay:
        # the quay at the foot of the slope, its kerb and tide-dark foot; the pier starts at its front edge
        qc = -R * 1.027
        front = qc - 4.5
        qw = 15.0 if kind == "home" else 13.0
        box(m, STONE_LIGHT, (qw, 9, 6.6), (0, qc, -0.7))
        box(m, STONE, (qw + 0.4, 0.6, 0.35), (0, front + 0.2, 2.75))
        box(m, WET, (qw + 0.6, 9.4, 1.2), (0, qc, -0.2))
        lantern(m, (-qw / 2 + 0.9, front + 1.5, 2.6))
        lantern(m, (qw / 2 - 0.9, front + 1.5, 2.6))
        box(m, WOOD_2, (1.6, 1.6, 1.4), (-3.5, qc + 2.1, 3.3), (0, 0, 15))
        cylinder(m, ROPE, 0.7, 0.35, (3.4, qc + 1.6, 2.6), n=8)
        m.anchors["dock"] = Vector((0, front, 0))

    if kind == "home":
        m.anchors["fort"] = Vector((-5.0, -3.0, TOP + 0.5))
        hx, hy, hz = 5.5, 5.0, TOP + 0.2
        house(m, hx, hy, hz)
        banner(m, hx + 5.0, hy + 1.6, hz)
        for j, (x, y) in enumerate(((-9, 10), (-13, 2), (-4, 15), (11, 13), (14, 4))):
            pine(m, x, y, TOP + 0.6, rng.uniform(0.85, 1.2))
        for j, (x, y) in enumerate(((-11, 6), (-6, 13), (12, 9))):
            rock(m, STONE_LIGHT, rng.uniform(1.0, 1.6), (x, y, TOP + 0.6), (1.2, 1, 0.6), (0, 0, j * 40), seed=20 + j)
        lantern(m, (hx - 5.2, hy - 3.6, hz - 0.2), arm=False)
    elif kind == "great":
        m.anchors["fort"] = Vector((-3.5, 2.0, TOP + 0.5))
        # a little harbor town round a square, and the lighthouse
        hz = TOP + 0.2
        house(m, 4.5, 6.0, hz, w=7, d=5.5, h=4.2)
        house(m, -4.0, 7.5, hz, w=6, d=5, h=5.2, windows=2)
        house(m, 9.0, -0.5, hz - 0.3, w=5, d=5, h=3.6, windows=2, chimney=False)
        lighthouse(m, -9.0, -1.0, TOP - 0.2)
        banner(m, 0.8, 1.2, hz - 0.2)
        pine(m, -11.0, 7.0, TOP + 0.4, 0.9)
        pine(m, 12.0, 6.0, TOP + 0.3, 0.8)
    elif kind == "cove":
        m.anchors["fort"] = Vector((-4.0, -4.0, TOP + 0.4))
        # a wooded cove: a fisher's hut over a little beach, dark pines
        rock(m, SAND, 3.4, (0.5, -R * 0.98, -0.35), (2.0, 1.1, 0.22), (0, 0, 0), seed=41)
        box(m, CABIN, (4.0, 3.4, 2.6), (1.5, -3.0, TOP + 1.2), (0, 0, 8))
        box(m, ROOF, (4.6, 4.0, 0.3), (1.5, -3.0, TOP + 2.6), (8, 0, 8))
        box(m, WINDOW, (0.8, 0.12, 0.7), (1.0, -4.75, TOP + 1.5), (0, 0, 8))
        m.lamps.append(Vector((1.0, -5.3, TOP + 1.5)))
        banner(m, 4.6, -1.5, TOP + 0.3, height=8.0)
        for j, (x, y) in enumerate(((-6, 4), (-3, 8), (3, 7), (7, 3), (-8, -2), (5, 9))):
            pine(m, x, y, TOP + 0.5, rng.uniform(0.75, 1.05))
    elif kind == "reef":
        m.anchors["fort"] = Vector((-4.0, -3.0, TOP + 0.3))
        # a low reef: bare rock, a beacon with a lamp and a small banner
        for j in range(6):
            a = rng.uniform(0, 2 * math.pi)
            r = rng.uniform(2, 8)
            rock(m, STONE_LIGHT if j % 2 else WET, rng.uniform(1.0, 1.8), (r * math.cos(a), r * math.sin(a), TOP + 0.4), (1.3, 1, 0.6), (0, 0, j * 33), seed=60 + j)
        cylinder(m, STONE, 1.2, 1.2, (0, 0, TOP), n=8, r_top=1.0)
        lantern(m, (0, 0, TOP + 1.1), height=4.4, arm=False)
        banner(m, 1.6, 0.6, TOP + 0.2, height=7.0)
    return m


# ---------------------------------------------------------------- the dock (a wooden pier off the quay)


def build_dock():
    """Origin = the middle of the quay's front edge, at the water; the pier runs out to -Y."""
    m = Model("Dock")
    rng = random.Random(3)
    LENGTH, WIDTH, TOP = 18.0, 5.0, 2.6
    n = 18
    for i in range(n):
        y = -0.5 - i * (LENGTH / n)
        key = WOOD if rng.random() < 0.6 else WOOD_2
        sag = rng.uniform(-0.04, 0.04)
        box(m, key, (WIDTH + rng.uniform(-0.2, 0.2), 0.86, 0.24), (rng.uniform(-0.08, 0.08), y, TOP - 0.12 + sag), (0, rng.uniform(-1.5, 1.5), rng.uniform(-1.2, 1.2)))
    for x in (-1.9, 1.9):
        box(m, WOOD_WET, (0.45, LENGTH, 0.45), (x, -LENGTH / 2, TOP - 0.47))
    posts = [-1.2, -7.0, -12.6, -LENGTH + 0.3]
    for y in posts:
        box(m, WOOD_WET, (WIDTH + 0.8, 0.45, 0.45), (0, y, TOP - 0.9))
        for x in (-2.75, 2.75):
            cylinder(m, WOOD_WET, 0.36, 7.4, (x, y, -4.4), n=8, r_top=0.32)
    # bollards, a rope, barrels, and the lantern at the end
    for y in (-6.0, -15.0):
        cylinder(m, IRON, 0.3, 0.7, (2.0, y, TOP), n=8, r_top=0.36)
    cylinder(m, ROPE, 0.6, 0.3, (-1.4, -9.5, TOP), n=8)
    for k, (x, y) in enumerate(((-1.5, -3.2), (-1.6, -4.5))):
        cylinder(m, WOOD_2, 0.55, 1.3, (x, y, TOP), n=10, r_top=0.5)
        cylinder(m, IRON, 0.58, 0.1, (x, y, TOP + 0.3), n=10, caps=False)
    lantern(m, (-2.75, -LENGTH + 0.3, TOP + 3.0 - 3.0), height=5.6)
    return m


# ---------------------------------------------------------------- the medium ship


def build_ship(name="Ship", foremast=False):
    """Origin = the middle of the hull at the waterline; the bow points to -Y. About 17 studs long. `foremast` adds a
    second, smaller mast and sail near the bow (the large ship is this one scaled up)."""
    m = Model(name)
    # stations: (y, half width at the rail, rail height, depth under the water)
    st = [(-7.2, 1.15, 3.05, 0.55), (-5.2, 2.2, 2.75, 1.1), (-2.2, 2.75, 2.5, 1.35), (1.8, 2.8, 2.5, 1.35), (4.8, 2.6, 2.7, 1.2), (7.4, 2.2, 3.1, 0.95)]
    bow_y, bow_top = -8.6, 3.35

    def section(w, top, d):
        # port rail -> keel -> starboard rail
        half = [(-w, top), (-w * 1.0, top * 0.5), (-w * 0.82, -d * 0.45), (-w * 0.38, -d), (0, -d - 0.28)]
        return half + [(-x, z) for (x, z) in reversed(half[:-1])]

    K = 9
    verts, faces = [], []
    for (y, w, top, d) in st:
        for (x, z) in section(w, top, d):
            verts.append((x, y, z))
    # the stem: a sharp vertical edge at the bow
    for (x, z) in section(0.0, bow_top, 0.6):
        verts.append((0.0, bow_y, z))
    stem = len(st) * K
    for s in range(len(st) - 1):
        for k in range(K - 1):
            a, b = s * K + k, (s + 1) * K + k
            faces.append([a, b, b + 1, a + 1])
    for k in range(K - 1):
        a, b = k, stem + k  # first station -> stem
        faces.append([b, a, a + 1, b + 1])
    last = (len(st) - 1) * K
    faces.append([last + k for k in range(K)])  # the transom
    m.add(TAR, verts, faces, Matrix.Identity(4))

    # the deck, flush with the rails, with a low rail along each side
    dv, df = [], []
    for (y, w, top, d) in st:
        dv.append((-w + 0.12, y, top - 0.05))
        dv.append((w - 0.12, y, top - 0.05))
    dv.append((0.0, bow_y + 0.4, bow_top - 0.1))
    for s in range(len(st) - 1):
        a = 2 * s
        df.append([a, a + 1, a + 3, a + 2])
    df.append([len(dv) - 1, 1, 0])
    m.add(DECK, dv, df, Matrix.Identity(4))
    for side in (-1, 1):
        for s in range(len(st) - 1):
            y0, w0, t0, _ = st[s]
            y1, w1, t1, _ = st[s + 1]
            p0, p1 = Vector((side * w0, y0, t0 + 0.3)), Vector((side * w1, y1, t1 + 0.3))
            mid, dvec = (p0 + p1) / 2, p1 - p0
            yaw = math.degrees(math.atan2(-dvec.x, dvec.y))
            pitch = math.degrees(math.atan2(dvec.z, math.hypot(dvec.x, dvec.y)))
            box(m, CABIN, (0.22, dvec.length + 0.1, 0.6), tuple(mid), (pitch, 0, yaw))

    # the stern cabin, its windows and lantern
    box(m, CABIN, (4.0, 3.0, 1.6), (0, 5.6, 3.5))
    box(m, ROOF, (4.4, 3.4, 0.25), (0, 5.6, 4.4))
    for wx in (-1.1, 1.1):
        box(m, WINDOW, (0.7, 0.12, 0.55), (wx, 7.13, 3.6))
    cylinder(m, IRON, 0.08, 1.4, (0, 7.6, 3.1), n=5)
    box(m, LAMP, (0.36, 0.36, 0.5), (0, 7.6, 4.75))
    box(m, IRON, (0.5, 0.5, 0.1), (0, 7.6, 5.05))
    m.lamps.append(Vector((0, 7.6, 4.75)))

    # mast, yards, bowsprit
    mast_y = -1.2
    cylinder(m, TRUNK, 0.3, 13.6, (0, mast_y, 2.3), n=8, r_top=0.2)
    box(m, CABIN, (1.4, 1.4, 0.3), (0, mast_y, 12.2))  # the top
    for z, half in ((13.0, 4.9), (6.6, 5.4)):
        cylinder(m, TRUNK, 0.16, half * 2, (-half, mast_y + 0.25, z), (0, 90, 0), n=6)
    cylinder(m, TRUNK, 0.16, 3.4, (0, bow_y + 0.6, bow_top - 0.2), (-62, 0, 0), n=6, r_top=0.1)

    # the square sail in the captain's colour, billowing forward; two-sided (a mesh shows one side only)
    cols, rows = 6, 4
    sv = []
    for r in range(rows + 1):
        v = r / rows
        z = 12.8 - v * 6.0
        half = 4.7 + 0.5 * v
        for c in range(cols + 1):
            u = c / cols
            x = -half + 2 * half * u
            bulge = 1.1 * math.sin(math.pi * u) * (0.35 + 0.65 * math.sin(math.pi * min(1.0, v * 0.9 + 0.1)))
            sv.append((x, mast_y - 0.1 - bulge, z))
    sf = []
    for r in range(rows):
        for c in range(cols):
            a = r * (cols + 1) + c
            sf.append([a, a + cols + 1, a + cols + 2, a + 1])
    m.add(PAINT, sv, sf, Matrix.Identity(4))
    m.add(PAINT, sv, [list(reversed(f)) for f in sf], Matrix.Identity(4))
    jib_mast = mast_y
    if foremast:
        # a smaller fore mast and square sail near the bow
        fore_y = -5.0
        cylinder(m, TRUNK, 0.24, 10.6, (0, fore_y, 2.6), n=8, r_top=0.16)
        for z, half in ((10.6, 3.8), (6.0, 4.2)):
            cylinder(m, TRUNK, 0.13, half * 2, (-half, fore_y + 0.22, z), (0, 90, 0), n=6)
        fv = []
        for r in range(rows + 1):
            v = r / rows
            z = 10.4 - v * 4.2
            half = 3.6 + 0.4 * v
            for c in range(cols + 1):
                u = c / cols
                bulge = 0.8 * math.sin(math.pi * u) * (0.35 + 0.65 * math.sin(math.pi * min(1.0, v * 0.9 + 0.1)))
                fv.append((-half + 2 * half * u, fore_y - 0.1 - bulge, z))
        m.add(PAINT, fv, sf, Matrix.Identity(4))
        m.add(PAINT, fv, [list(reversed(f)) for f in sf], Matrix.Identity(4))
        jib_mast = fore_y
    # the jib (canvas) from the bowsprit tip to the (fore) mast, and a pennant at the masthead (captain's colour)
    tip = (0, bow_y - 2.4, bow_top + 1.3)
    top_z = 8.4 if foremast else 9.4
    foot = jib_mast - 1.0 if foremast else jib_mast - 1.6
    jv = [tip, (0, jib_mast - 0.5, top_z), (0, foot, 3.9)]  # smaller than the main sail
    m.add(CANVAS, jv, [[0, 1, 2]], Matrix.Identity(4))
    m.add(CANVAS, jv, [[0, 2, 1]], Matrix.Identity(4))  # the back side, its own points
    pv = [(0, mast_y, 16.0), (0, mast_y, 15.3), (0, mast_y + 2.4, 15.75)]
    m.add(PAINT, pv, [[0, 1, 2]], Matrix.Identity(4))
    m.add(PAINT, pv, [[0, 2, 1]], Matrix.Identity(4))
    # a little cargo on deck
    box(m, WOOD_2, (1.2, 1.2, 1.0), (1.2, -3.6, 3.0), (0, 0, 12))
    cylinder(m, WOOD, 0.45, 1.0, (-1.3, -3.0, 2.5), n=8)
    return m


def scaled(src, name, sx, sy, sz):
    """A copy of a model stretched by (sx, sy, sz) round its origin: beam, length, height."""
    m = Model(name)
    S = Matrix.Diagonal(Vector((sx, sy, sz, 1)))
    for key, p in src.parts.items():
        m.add(key, [tuple(v) for v in p["v"]], p["f"], S)
    m.lamps = [S @ l for l in src.lamps]
    m.anchors = {n: S @ v for n, v in src.anchors.items()}
    return m


# ---------------------------------------------------------------- output


def triangulate(face):
    return [(face[0], face[i], face[i + 1]) for i in range(1, len(face) - 1)]


def to_roblox(v):
    """Blender (x, y, z), front -Y, Z up -> Roblox (x, y, z), front -Z, Y up (a proper turn, so faces keep their side)."""
    return (-v.x, v.z, v.y)


def fmt(x):
    s = f"{x:.2f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def write_luau(models, scene):
    lines = [
        "--!strict",
        "-- GENERATED by prototypes/phase3-harbor/harbor.py (Blender). Do not edit: change the script and run it again.",
        "-- The Phase 3 prototype's triangles for the Studio preview (tools/Prototypes/Phase3Harbor.luau). Roblox axes,",
        "-- studs; each piece: a material, a colour, points as \"x y z ...\" and triangles as \"a b c ...\" (1-based).",
        "",
        "export type Piece = { material: string, color: string, verts: string, tris: string }",
        "export type Model = { pieces: { Piece }, lamps: { Vector3 }, anchors: { [string]: Vector3 }, triangles: number }",
        "",
        "local data: { models: { [string]: Model }, scene: { [string]: CFrame } } = {",
        "\tmodels = {",
    ]
    for m in models:
        lines.append(f"\t\t{m.name} = {{")
        lines.append(f"\t\t\ttriangles = {m.triangles()},")
        lamps = ", ".join("Vector3.new(" + ", ".join(fmt(c) for c in to_roblox(l)) + ")" for l in m.lamps)
        lines.append(f"\t\t\tlamps = {{ {lamps} }},")
        anchors = ", ".join(f"{n} = Vector3.new(" + ", ".join(fmt(c) for c in to_roblox(v)) + ")" for n, v in m.anchors.items())
        lines.append(f"\t\t\tanchors = {{ {anchors} }},")
        lines.append("\t\t\tpieces = {")
        for (material_name, hexc), p in sorted(m.parts.items()):
            verts = " ".join(" ".join(fmt(c) for c in to_roblox(v)) for v in p["v"])
            tris = " ".join(" ".join(str(i + 1) for i in t) for f in p["f"] for t in triangulate(f))
            lines.append(f'\t\t\t\t{{ material = "{material_name}", color = "{hexc}",')
            lines.append(f'\t\t\t\t\tverts = "{verts}",')
            lines.append(f'\t\t\t\t\ttris = "{tris}" }},')
        lines.append("\t\t\t},")
        lines.append("\t\t},")
    lines.append("\t},")
    lines.append("\t-- where each model stands in the preview, round the prototype's centre (Roblox axes)")
    lines.append("\tscene = {")
    for name, (x, y, z, yaw) in scene.items():
        rx, ry, rz = to_roblox(Vector((x, y, z)))
        lines.append(f"\t\t{name} = CFrame.new({fmt(rx)}, {fmt(ry)}, {fmt(rz)}) * CFrame.Angles(0, math.rad({fmt(yaw)}), 0),")
    lines.append("\t},")
    lines.append("}")
    lines.append("")
    lines.append("return data")
    os.makedirs(os.path.dirname(DATA), exist_ok=True)
    with open(DATA, "w", newline="\n", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def export_glb(models):
    """HarborKit.glb for Studio's Import 3D: every model side by side (60 studs apart), pieces named
    <Model>__<Material>__C_<hex> (N_ for neon; the importer drops material colours), and a tiny <Model>__Point_Origin
    cube at each model's origin so tools/HarborKitImport.luau can split the pack and find each pivot."""
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    objs = []
    for index, m in enumerate(models):
        place = Matrix.Translation(Vector((60 * index, 0, 0)))
        pieces = [((material_name, hexc), p["v"], p["f"]) for (material_name, hexc), p in m.parts.items()]
        cube = [(-0.05, -0.05, -0.05), (0.05, -0.05, -0.05), (0.05, 0.05, -0.05), (-0.05, 0.05, -0.05), (-0.05, -0.05, 0.05), (0.05, -0.05, 0.05), (0.05, 0.05, 0.05), (-0.05, 0.05, 0.05)]
        cube_f = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]
        pieces.append((("Point", "Origin"), [Vector(v) for v in cube], cube_f))
        for (material_name, hexc), verts, faces in pieces:
            if material_name == "Point":
                name = f"{m.name}__Point_Origin"
            else:
                name = f"{m.name}__{material_name}__{'N' if material_name == 'Neon' else 'C'}_{hexc}"
            mesh = bpy.data.meshes.new(name)
            mesh.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
            mesh.update()
            obj = bpy.data.objects.new(name, mesh)
            obj.matrix_world = place
            bpy.context.scene.collection.objects.link(obj)
            objs.append(obj)
    os.makedirs(OUT, exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    path = os.path.join(OUT, "HarborKit.glb")
    bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_cameras=False, export_lights=False)
    old = os.path.join(OUT, "Phase3Harbor.glb")
    if os.path.exists(old):
        os.remove(old)  # one file to import, so nobody picks the wrong one


def main():
    island, dock, ship = build_island("home"), build_dock(), build_ship()
    small = scaled(build_ship("ShipSmallBase"), "ShipSmall", 0.75, 0.7, 0.72)  # one mast, ~12 long
    large = scaled(build_ship("ShipLargeBase", foremast=True), "ShipLarge", 1.25, 1.35, 1.15)  # two masts, ~23 long
    models = [island, build_island("great"), build_island("cove"), build_island("reef"), dock, ship, small, large]
    # The scene (Blender axes): the dock off the quay's front edge, the ship moored along the pier's right side.
    scene = {"Island": (0, 0, 0, 0), "Dock": (0, -27.1, 0, 0), "Ship": (6.6, -37.5, 0, 0)}
    write_luau(models, scene)
    export_glb(models)
    report = []
    for m in models:
        t = m.triangles()
        flag = "ok" if t <= BUDGET[m.name] else "OVER BUDGET"
        report.append(f"{m.name}: {t} triangles (budget {BUDGET[m.name]}, {flag}), {len(m.parts)} pieces, {len(m.lamps)} lamps")
    print("PHASE3 REPORT\n" + "\n".join(report))


if __name__ == "__main__":  # run by Blender; other scripts (lobby.py) import the helpers
    main()
