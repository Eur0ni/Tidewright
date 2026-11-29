"""Tidewright: the spawn harbor, reworked from Jakub's ChatGPT pictures (29 Nov 2026). A PROTOTYPE, not in the game.

Run from the command line:
    blender -b --factory-startup --python prototypes/spawn-harbor/town.py

Jakub: "the island where u spawn needs a rework ... so it more lively". ChatGPT's pictures
(art/TIDEWRIGHT_Art_Pack/02_Spawn_Harbor: the eye-level scene, the plan with ten numbered places, the props sheet)
are matched here, seen as the plan shows them (from the sea, the houses at the back):
  1 the spawn (a brass compass in the paving, a lamp post each side)   2 the captains' table under a sail canopy
  3 the Chandler's stall (right of the table, seen from the sea)       4 the big ship moored along the left side
  5 six stone townhouses across the back (shutters, flower boxes, dormers, chimneys)
  6 the fish market (left of the table)   7 the tavern (the left end of the row, a hanging sign)
  8 the lighthouse on rocks off the back-right corner   9 the fishing pier out to it, two rowing boats beside it
  10 a rowing dinghy at the front steps
and the props sheet's harbor life: bunting in the six captains' colours, harbor lamp posts, worn benches, crates,
barrels, fish baskets, bollards with rope, a net drying, four harbor folk (a fisherman mending a net, a dockworker
rolling a barrel, the fish seller, an old sailor on a bench) and a cat.

Same kit and look as the islands and today's lobby (prototypes/phase3-harbor/harbor.py helpers). Writes
tools/Prototypes/SpawnHarborData.luau (the Studio preview: Phase3Harbor P.buildSpawn(), cameras 12-15),
tools/Prototypes/SpawnHarborColliders.luau (what players would bump into) and out/SpawnHarbor.glb (Import 3D, after
Jakub's "put it in"). Nothing here touches the lobby in the game (prototypes/harbor-town/lobby.py, tools/LobbyColliders).
Blender axes: the front (towards the bay and the strategy table's sea) at -Y, the quay top at z = 4, the origin at the
water under the quay's middle. Seen from the sea, the left is -X.
"""

import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PROTOS = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(PROTOS, "phase3-harbor"))
import harbor as h  # noqa: E402  (the shared kit; its main() only runs when Blender runs harbor.py itself)

REPO = os.path.dirname(PROTOS)
h.DATA = os.path.join(REPO, "tools", "Prototypes", "SpawnHarborData.luau")
BUDGET = 15000  # one place in the whole game, seen up close (today's lobby: 6,000)

W, D = 72.0, 48.0  # the quay (today's: 64 x 46)
HOUSE_Y, HOUSE_D = D / 2 - 4.2, 7.6  # the row of townhouses: its middle line and depth (front at y = 16)
TOP = 4.0
SEATS = ["D55E00", "56B4E9", "F0E442", "009E73", "CC79A7", "EDE6D6"]  # shared/Config/Seats, seat 1..6

# materials: (Roblox material, colour)
COBBLE = ("Cobblestone", "8E877C")
KERB = ("Slate", "6E6A62")
PLAZA = ("Slate", "807868")
PLAZA_EDGE = ("Slate", "4D4A45")
ROOF = ("Slate", "3B4148")
FOUNDATION = ("Slate", "5F5B55")
WALLS = [("Limestone", "BDB3A0"), ("Limestone", "A9A397"), ("Limestone", "C4BBA8"), ("Limestone", "B3AC9E"),
         ("Limestone", "B8AE9A"), ("Limestone", "AFA89B")]
SHUTTER = [("Wood", "3F6B4A"), ("Wood", "3E5C7A"), ("Wood", "8E3B2E"), ("Wood", "3E5C7A"), ("Wood", "3F6B4A"),
           ("Wood", "8E3B2E")]
FRAME = ("Wood", "4A3A2C")
POT = ("Brick", "A8573A")
LEAF = ("LeafyGrass", "56703A")
FLOWERS = [("SmoothPlastic", "C2577F"), ("SmoothPlastic", "8C5BB0"), ("SmoothPlastic", "D9534F"), ("SmoothPlastic", "E8D46A")]
CANVAS = h.CANVAS
STRIPE_BLUE = ("Fabric", "3E5C7A")
PARCHMENT = ("Fabric", "E9DDBF")
BRASS = ("Metal", "B08D57")
PLANKS = ("WoodPlanks", "8A7458")
ICE = ("Ice", "D8E4EA")
FISH = ("SmoothPlastic", "AEB8C0")
FISH_RED = ("SmoothPlastic", "B5534A")
WICKER = ("Wood", "A07A45")
SKIN = ("SmoothPlastic", "E0B48C")
SKIN_2 = ("SmoothPlastic", "C99470")
DARK = ("SmoothPlastic", "1E1E22")
WHITE = ("SmoothPlastic", "E6E2DA")
GULL = ("SmoothPlastic", "E9ECEE")
GULL_WING = ("SmoothPlastic", "9AA3AB")
TOWER = ("Slate", "D3CCBE")
TOWER_ROCK = ("Slate", "6A6660")
GLASS = ("Neon", "FFD9A0")


def X(nx):
    """A place on the plan, 0 = the quay's left edge, 1 = its right edge (seen from the sea)."""
    return -W / 2 + nx * W


def Y(ny):
    """0 = the quay's back edge (behind the houses), 1 = its front edge (the steps)."""
    return D / 2 - ny * D


# ---------------------------------------------------------------- local-frame helpers


def frame(x, y, z=TOP, facing=0.0):
    """Where a prop stands: its front (local -Y) turned `facing` degrees (0 = towards the sea, 90 = to +X)."""
    return h.mat((x, y, z), (0, 0, facing))


BOX_F = [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]]


def box(m, M, key, size, loc, rot=(0, 0, 0)):
    x, y, z = (s / 2 for s in size)
    v = [(-x, -y, -z), (x, -y, -z), (x, y, -z), (-x, y, -z), (-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    m.add(key, v, BOX_F, M @ h.mat(loc, rot))


def cyl(m, M, key, r, height, loc, rot=(0, 0, 0), n=8, r_top=None):
    rt = r if r_top is None else r_top
    v = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n), 0) for i in range(n)]
    v += [(rt * math.cos(2 * math.pi * i / n), rt * math.sin(2 * math.pi * i / n), height) for i in range(n)]
    f = [[i, (i + 1) % n, n + (i + 1) % n, n + i] for i in range(n)] + [list(reversed(range(n))), list(range(n, 2 * n))]
    m.add(key, v, f, M @ h.mat(loc, rot))


def sheet(m, key, pts, faces):
    """Flat cloth seen from both sides: the same faces twice, the second set with its own points (flat normals)."""
    m.add(key, pts, faces, h.Matrix.Identity(4))
    m.add(key, pts, [list(reversed(f)) for f in faces], h.Matrix.Identity(4))


def rope(m, a, b, sag=0.0, segments=1, thick=0.09, key=h.ROPE):
    """A rope from a to b (world points), hanging `sag` studs in the middle."""
    a, b = h.Vector(a), h.Vector(b)
    pts = []
    for i in range(segments + 1):
        t = i / segments
        p = a.lerp(b, t)
        p.z -= sag * 4 * t * (1 - t)
        pts.append(p)
    for p, q in zip(pts, pts[1:]):
        d = q - p
        length = d.length
        mid = (p + q) / 2
        yaw = math.degrees(math.atan2(d.y, d.x))
        pitch = math.degrees(math.atan2(d.z, math.hypot(d.x, d.y)))
        box(m, h.Matrix.Identity(4), key, (length, thick, thick), tuple(mid), (0, -pitch, yaw))
    return pts


# ---------------------------------------------------------------- what players bump into

SOLIDS = []


def solid(size, loc, yaw=0.0, shape="Block", name=None):
    """A collider: `size` (x, y, z) round `loc`, turned `yaw` degrees about Z, in Blender axes. A "Wedge" is low at
    -Y and high at +Y; a "Cylinder" stands upright, size (diameter, diameter, height)."""
    SOLIDS.append((shape, size, loc, yaw, name))


def write_colliders():
    def f(v):
        s = f"{v:.3f}".rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s

    lines = [
        "--!strict",
        "-- Made by prototypes/spawn-harbor/town.py: don't edit by hand, change town.py and run it again.",
        "-- The reworked spawn harbor's colliders (a PROTOTYPE, not in the game) round the town's origin (the water under",
        "-- the quay's middle), Roblox axes, the front (towards the bay) at -Z. size = Roblox x, y, z; yaw = degrees about",
        "-- Y. A Wedge is low at its -Z side; a Cylinder stands upright (size x = z = diameter). name: Chair1..6 (the seats'",
        "-- colours, src/client/Lobby/Chairs) and Chandler (the shop's prompt, src/client/Lobby/Chandler); the rest Collider.",
        "",
        "export type Solid = { name: string?, shape: string, size: Vector3, at: Vector3, yaw: number }",
        "",
        "local SOLIDS: { Solid } = {",
    ]
    for shape, (sx, sy, sz), (x, y, z), yaw, name in SOLIDS:
        named = f' name = "{name}",' if name else ""
        lines.append(f'\t{{{named} shape = "{shape}", size = Vector3.new({f(sx)}, {f(sz)}, {f(sy)}), at = Vector3.new({f(-x)}, {f(z)}, {f(y)}), yaw = {f(yaw)} }},')
    lines += ["}", "", "return SOLIDS", ""]
    with open(os.path.join(REPO, "tools", "Prototypes", "SpawnHarborColliders.luau"), "w", newline="\n") as out:
        out.write("\n".join(lines))
    return len(SOLIDS)


# ---------------------------------------------------------------- the quay


def quay(m, rng):
    I = h.Matrix.Identity(4)
    h.box(m, h.STONE_LIGHT, (W, D, 8), (0, 0, 0))  # the body, its top at z = 4
    solid((W, D, 5), (0, 0, TOP - 2.5))
    h.box(m, h.WET, (W + 0.6, D + 0.6, 1.4), (0, 0, -0.4))  # the tide-dark foot
    for k in range(10):  # moss at the waterline
        side = k % 4
        t = rng.uniform(-0.42, 0.42)
        if side == 0:
            loc, size = (t * W, -D / 2 - 0.25, 0.5), (rng.uniform(3, 6), 0.3, 0.6)
        elif side == 1:
            loc, size = (t * W, D / 2 + 0.25, 0.5), (rng.uniform(3, 6), 0.3, 0.6)
        elif side == 2:
            loc, size = (-W / 2 - 0.25, t * D, 0.5), (0.3, rng.uniform(3, 6), 0.6)
        else:
            loc, size = (W / 2 + 0.25, t * D, 0.5), (0.3, rng.uniform(3, 6), 0.6)
        h.box(m, ("LeafyGrass", "4C5E36"), size, loc)
    # the paving: cobbles, a kerb of big slabs round every edge
    box(m, I, COBBLE, (W - 2.4, D - 2.4, 0.16), (0, 0, TOP + 0.08))
    for x0 in (-W / 2 + 0.6, W / 2 - 0.6):
        box(m, I, KERB, (1.2, D, 0.24), (x0, 0, TOP + 0.12))
    for y0 in (-D / 2 + 0.6, D / 2 - 0.6):
        box(m, I, KERB, (W - 2.4, 1.2, 0.24), (0, y0, TOP + 0.12))
    # steps down to the water at the front, iron mooring posts beside them
    for i in range(4):
        h.box(m, h.STONE, (8, 1.2, 1.0), (0, -D / 2 - 0.6 - i * 1.2, TOP - 0.6 - i * 1.0))
        solid((8, 1.2, 1.0), (0, -D / 2 - 0.6 - i * 1.2, TOP - 0.6 - i * 1.0))


def bollards_and_ropes(m):
    """Wooden bollards along the three sea edges with rope swagged between them (decoration: no colliders, as
    today's quay), gaps for the steps and the pier."""
    def run(points):
        tops = []
        for x, y in points:
            h.cylinder(m, h.TRUNK, 0.38, 1.7, (x, y, TOP), n=8, r_top=0.32)
            h.cylinder(m, h.TRUNK, 0.44, 0.2, (x, y, TOP + 1.7), n=8)
            tops.append((x, y, TOP + 1.45))
        for a, b in zip(tops, tops[1:]):
            rope(m, a, b, sag=0.45, segments=2)

    ex, ey = W / 2 - 0.9, D / 2 - 0.9
    run([(x, -ey) for x in (-ex, -27.3, -18.6, -9.9, -5.4)])
    run([(x, -ey) for x in (5.4, 9.9, 18.6, 27.3, ex)])
    run([(-ex, y) for y in (-ey, -14.3, -5.6, 3.1, 11.8)])  # the ship's side
    run([(ex, y) for y in (-ey, -14.3, -8.5)])
    run([(ex, y) for y in (-0.8, 6.0, 12.5)])  # the pier leaves between -8.5 and -0.8


def spawn_mark(m, x, y):
    """Where players appear: a brass compass rose set in a round of dark stone, a lamp post each side."""
    h.cylinder(m, PLAZA_EDGE, 3.4, 0.2, (x, y, TOP), n=20)
    h.cylinder(m, ("Slate", "9A9284"), 3.0, 0.24, (x, y, TOP), n=20)
    z = TOP + 0.26
    for k in range(8):
        a = math.radians(k * 45)
        length = 2.6 if k % 2 == 0 else 1.6
        half = 0.42 if k % 2 == 0 else 0.3
        tip = (x + length * math.sin(a), y + length * math.cos(a), z)
        left = (x + half * math.sin(a - math.pi / 2), y + half * math.cos(a - math.pi / 2), z)
        right = (x + half * math.sin(a + math.pi / 2), y + half * math.cos(a + math.pi / 2), z)
        m.add(BRASS, [(x, y, z), right, tip, left], [[0, 1, 2], [0, 2, 3]], h.Matrix.Identity(4))
    h.cylinder(m, BRASS, 0.35, 0.29, (x, y, TOP), n=8)
    for dx in (-5.2, 5.2):
        h.lantern(m, (x + dx, y + 1.0, TOP), height=6.0)
        solid((0.5, 0.5, 6.0), (x + dx, y + 1.0, TOP + 3.0))
    m.anchors["spawn"] = h.Vector((x, y, TOP))


# ---------------------------------------------------------------- the townhouses


def townhouse(m, cx, cy, w, d, hh, wall, shutter, rng, tavern=False):
    """Two storeys of stone: a slate roof with a dormer, a chimney, a door with a step, warm windows, shutters and
    flower boxes upstairs. Its front faces the sea (-Y)."""
    M = frame(cx, cy)
    fy = -d / 2  # the front wall
    box(m, M, wall, (w, d, hh), (0, 0, hh / 2))
    box(m, M, FOUNDATION, (w + 0.3, d + 0.3, 0.7), (0, 0, 0.35))
    box(m, M, FOUNDATION, (w + 0.2, 0.3, 0.25), (0, fy - 0.1, hh * 0.5))  # the band between the storeys
    rw, rd, rh = w / 2 + 0.45, d / 2 + 0.45, d * 0.45
    roof_v = [(-rw, -rd, 0), (rw, -rd, 0), (rw, rd, 0), (-rw, rd, 0), (-rw, 0, rh), (rw, 0, rh)]
    m.add(ROOF, roof_v, [[0, 1, 5, 4], [2, 3, 4, 5], [0, 4, 3], [1, 2, 5], [0, 3, 2, 1]], M @ h.mat((0, 0, hh)))
    solid((w, d, hh), (cx, cy, TOP + hh / 2))
    solid((w + 0.9, rd, rh), (cx, cy - rd / 2, TOP + hh + rh / 2), 0, "Wedge")
    solid((w + 0.9, rd, rh), (cx, cy + rd / 2, TOP + hh + rh / 2), 180, "Wedge")
    # the gable ends of the roof in the wall's stone
    gable = [(-w / 2, -d / 2, 0), (-w / 2, d / 2, 0), (-w / 2, 0, rh - 0.4)]
    m.add(wall, gable, [[0, 1, 2]], M @ h.mat((0, 0, hh)))
    m.add(wall, [(w / 2, -d / 2, 0), (w / 2, 0, rh - 0.4), (w / 2, d / 2, 0)], [[0, 1, 2]], M @ h.mat((0, 0, hh)))
    # a dormer on the front slope, its window lit
    t = 0.55  # how far up the slope its front stands
    dz = hh + rh * (1 - t) - 0.3
    dx = rng.choice((-w * 0.18, w * 0.18, 0.0))
    box(m, M, wall, (2.4, 2.6, 2.2), (dx, -rd * t + 1.3, dz + 1.1))
    box(m, M, h.WINDOW, (1.0, 0.12, 1.1), (dx, -rd * t - 0.02, dz + 1.05))
    box(m, M, FRAME, (1.3, 0.14, 0.18), (dx, -rd * t - 0.04, dz + 0.45))
    dv = [(-1.5, -0.3, 0), (1.5, -0.3, 0), (1.5, 2.6, 0), (-1.5, 2.6, 0), (-1.5, 1.15, 1.2), (1.5, 1.15, 1.2)]
    m.add(ROOF, dv, [[0, 1, 5, 4], [2, 3, 4, 5], [0, 4, 3], [1, 2, 5]], M @ h.mat((dx, -rd * t, dz + 2.2)))
    # a chimney on the ridge with a clay pot
    if rng.random() < 0.85:
        sx = rng.choice((-1, 1)) * w * 0.32
        box(m, M, FOUNDATION, (1.3, 1.3, 3.2), (sx, 0.4, hh + rh - 0.2))
        cyl(m, M, POT, 0.32, 0.7, (sx, 0.4, hh + rh + 1.4), n=6, r_top=0.26)
    # downstairs: a door (with a step) and windows; upstairs: windows with shutters and flower boxes
    door_x = rng.choice((-1, 1)) * (w / 2 - 1.8)
    box(m, M, shutter if not tavern else FRAME, (1.5, 0.18, 2.8), (door_x, fy - 0.05, 1.4 + 0.35))
    box(m, M, FRAME, (1.9, 0.2, 0.3), (door_x, fy - 0.06, 3.35))
    box(m, M, h.STONE, (2.2, 0.9, 0.35), (door_x, fy - 0.45, 0.18))
    box(m, M, h.LAMP, (0.3, 0.3, 0.45), (door_x + 1.2, fy - 0.3, 3.2))  # a little lamp by the door
    m.lamps.append(M @ h.Vector((door_x + 1.2, fy - 0.9, 3.2)))
    down = [x for x in (-w / 3, 0.0, w / 3) if abs(x - door_x) > 2.2]
    for x in down:
        box(m, M, h.WINDOW, (1.5, 0.12, 1.4), (x, fy - 0.02, 2.2))
        box(m, M, FRAME, (1.8, 0.16, 0.2), (x, fy - 0.05, 1.45))
        box(m, M, FRAME, (1.8, 0.16, 0.2), (x, fy - 0.05, 2.95))
    ups = 3 if w >= 11.5 else 2
    for k in range(ups):
        x = (k - (ups - 1) / 2) * (w / ups) * 0.95
        z = hh * 0.5 + 1.7
        box(m, M, h.WINDOW, (1.2, 0.12, 1.5), (x, fy - 0.02, z))
        for side in (-1, 1):
            box(m, M, shutter, (0.6, 0.14, 1.6), (x + side * 0.95, fy - 0.06, z))
        box(m, M, h.WOOD, (1.7, 0.6, 0.4), (x, fy - 0.35, z - 1.0))
        for j in range(3):
            box(m, M, LEAF, (0.5, 0.45, 0.35), (x - 0.55 + j * 0.55, fy - 0.38, z - 0.62))
            box(m, M, FLOWERS[(k + j + int(cx)) % 4], (0.3, 0.3, 0.25), (x - 0.55 + j * 0.55, fy - 0.45, z - 0.38))
    # ivy up one corner
    for j in range(rng.randint(2, 4)):
        corner = rng.choice((-1, 1)) * (w / 2 - 0.3)
        h.rock(m, LEAF, 0.8, tuple(M @ h.Vector((corner, fy - 0.1, 1.0 + j * 1.6))), (0.9, 0.35, 1.3), seed=int(cx * 13 + j))
    if tavern:  # the tavern: a hanging sign on an iron bracket beside the door, barrels on the other side
        side = 1 if door_x > 0 else -1
        sx = door_x + 1.3 * side
        box(m, M, h.IRON, (0.15, 1.6, 0.15), (sx, fy - 0.8, 4.4))
        box(m, M, h.IRON, (0.15, 0.15, 0.7), (sx, fy - 0.05, 4.1), (40, 0, 0))
        box(m, M, h.WOOD_2, (1.5, 0.16, 1.2), (sx, fy - 1.4, 3.55))
        box(m, M, BRASS, (0.55, 0.18, 0.7), (sx, fy - 1.42, 3.55))  # the tankard on the sign
        for k in range(2):
            bx = door_x - side * (2.0 + k * 1.3)
            h.cylinder(m, h.WOOD_2, 0.6, 1.4, tuple(M @ h.Vector((bx, fy - 1.0, 0))), n=10, r_top=0.55)
            h.cylinder(m, h.IRON, 0.62, 0.1, tuple(M @ h.Vector((bx, fy - 1.0, 0.35))), n=10, caps=False)
    return hh + rh  # the ridge's height above the quay


def gull(m, x, y, z, turn):
    h.rock(m, GULL, 0.45, (x, y, z + 0.4), (1.5, 0.9, 0.9), (0, 0, turn), seed=int(x * 7 + y))
    h.box(m, GULL, (0.36, 0.36, 0.36), (x + 0.55 * math.cos(math.radians(turn)), y + 0.55 * math.sin(math.radians(turn)), z + 0.75), (0, 0, turn))
    h.box(m, GULL_WING, (1.1, 0.7, 0.1), (x, y, z + 0.62), (0, 0, turn))


# ---------------------------------------------------------------- the captains' table under its canopy


def chair(m, x, y, facing, cushion, name):
    M = frame(x, y, TOP, facing)
    solid((2.2, 2.2, 1.75), (x, y, TOP + 0.875), facing, name=name)  # the seat; the back stays walk-through
    box(m, M, h.WOOD, (2.2, 2.2, 0.3), (0, 0, 1.6))
    box(m, M, ("Fabric", cushion), (1.9, 1.9, 0.25), (0, 0, 1.85))
    box(m, M, h.WOOD, (2.2, 0.3, 2.6), (0, 1.0, 3.0))
    box(m, M, ("Fabric", cushion), (1.7, 0.12, 1.4), (0, 0.82, 3.1))  # a cushion on the back too, as in the picture
    for lx, ly in ((-0.9, -0.9), (0.9, -0.9), (-0.9, 0.9), (0.9, 0.9)):
        box(m, M, h.WOOD_2, (0.25, 0.25, 1.5), (lx, ly, 0.75))


def table_and_canopy(m, tx, ty):
    solid((8.6, 8.6, 3.0), (tx, ty, TOP + 1.5), 0, "Cylinder")
    h.cylinder(m, h.TRUNK, 0.8, 2.6, (tx, ty, TOP), n=10)
    h.cylinder(m, h.TRUNK, 1.6, 0.4, (tx, ty, TOP), n=10, r_top=1.0)
    h.cylinder(m, h.WOOD, 4.3, 0.4, (tx, ty, TOP + 2.6), n=20)
    h.box(m, PARCHMENT, (5.2, 3.8, 0.06), (tx - 0.4, ty + 0.2, TOP + 3.03), (0, 0, 8))
    h.box(m, h.IRON, (0.7, 0.7, 0.12), (tx + 1.6, ty - 1.4, TOP + 3.05))
    h.box(m, h.LAMP, (0.5, 0.5, 0.8), (tx + 1.6, ty - 1.4, TOP + 3.5))
    h.box(m, h.IRON, (0.65, 0.65, 0.12), (tx + 1.6, ty - 1.4, TOP + 3.95))
    m.lamps.append(h.Vector((tx + 1.6, ty - 1.4, TOP + 3.5)))
    h.box(m, h.WOOD_2, (1.8, 1.2, 0.3), (tx - 1.4, ty - 1.6, TOP + 3.15), (0, 0, -12))  # a closed log book
    h.cylinder(m, BRASS, 0.18, 2.0, (tx + 0.4, ty + 2.2, TOP + 3.1), (0, 90, 20), n=6)  # a brass spyglass
    for k, colour in enumerate(SEATS):
        a = math.radians(k * 60 + 30)
        r = 6.3
        chair(m, tx + r * math.sin(a), ty - r * math.cos(a), math.degrees(a) + 180, colour, f"Chair{k + 1}")
    m.anchors["table"] = h.Vector((tx, ty, TOP + 3.0))
    # the canopy: four posts with rope at their tops, a sail sagging between them, a lantern hanging over the table
    px, py0, py1, top = 9.2, ty + 8.6, ty - 8.6, TOP + 9.0
    posts = [(-px, py0), (px, py0), (px, py1), (-px, py1)]
    for x, y in posts:
        h.box(m, h.TRUNK, (0.8, 0.8, 9.2), (tx + x, y, TOP + 4.6))
        h.box(m, h.TRUNK, (1.1, 1.1, 0.5), (tx + x, y, TOP + 0.25))
        for z in (top - 1.2, top - 0.8):
            h.cylinder(m, h.ROPE, 0.5, 0.3, (tx + x, y, z), n=8)
        solid((0.8, 0.8, 9.2), (tx + x, y, TOP + 4.6))
        for dx in (-1.0, 1.0):  # flower pots at the posts' feet
            if y == py1:
                h.cylinder(m, POT, 0.45, 0.7, (tx + x + dx * 0.9, y - 0.8, TOP), n=7, r_top=0.55)
                h.rock(m, LEAF, 0.55, (tx + x + dx * 0.9, y - 0.8, TOP + 0.9), (1, 1, 0.8), seed=int(dx * 9 + x))
                h.box(m, FLOWERS[int(dx + 1)], (0.35, 0.35, 0.3), (tx + x + dx * 0.9, y - 0.95, TOP + 1.3))
    corners = [(tx + x, y, top + 0.3) for x, y in posts]
    mid = lambda a, b, s: ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2 - s)
    c = (tx, ty, top - 0.9)
    edges = [mid(corners[i], corners[(i + 1) % 4], 0.6) for i in range(4)]
    pts = corners + edges + [c]  # 0..3 corners, 4..7 edge middles, 8 the middle
    faces = [[0, 4, 8], [0, 8, 7], [4, 1, 8], [1, 5, 8], [5, 2, 8], [2, 6, 8], [6, 3, 8], [3, 7, 8]]
    sheet(m, CANVAS, pts, faces)
    rope(m, (tx, ty, top - 0.9), (tx, ty, top - 2.4))
    h.box(m, h.IRON, (0.7, 0.7, 0.15), (tx, ty, top - 2.5))
    h.box(m, h.LAMP, (0.5, 0.5, 0.8), (tx, ty, top - 3.0))
    h.box(m, h.IRON, (0.6, 0.6, 0.12), (tx, ty, top - 3.45))
    m.lamps.append(h.Vector((tx, ty, top - 3.0)))
    return [(tx + x, y, top + 0.1) for x, y in posts]


def bunting(m, a, b, flags=8, sag=1.0):
    """Rope string bunting: little flags in the six captains' colours."""
    pts = rope(m, a, b, sag=sag, segments=flags, thick=0.07)
    for i, (p, q) in enumerate(zip(pts, pts[1:])):
        colour = ("Fabric", SEATS[i % 6] if SEATS[i % 6] != "EDE6D6" else "E9DDBF")
        mid = (p + q) / 2
        d = (q - p).normalized() * 0.42
        tri = [tuple(mid - d), tuple(mid + d), (mid.x, mid.y, mid.z - 1.0)]
        sheet(m, colour, tri, [[0, 1, 2]])


# ---------------------------------------------------------------- the stalls


def fish_market(m, x, y, facing):
    """A counter of fish on ice under a blue-and-cream striped awning, baskets and a barrel beside it."""
    M = frame(x, y, TOP, facing)
    solid((6.0, 3.2, 4.4), (x, y, TOP + 2.2), facing)
    box(m, M, h.WOOD, (5.6, 2.0, 1.3), (0, -0.4, 0.65))
    box(m, M, h.WOOD_2, (5.8, 2.2, 0.15), (0, -0.4, 1.36))
    for k in range(3):  # three crates of fish on ice, tilted to the customers
        cx = -1.8 + k * 1.8
        box(m, M, h.WOOD_2, (1.6, 1.5, 0.5), (cx, -0.5, 1.65), (-12, 0, 0))
        box(m, M, ICE, (1.4, 1.3, 0.2), (cx, -0.5, 1.88), (-12, 0, 0))
        for j in range(3):
            box(m, M, FISH_RED if (k == 2 and j != 1) else FISH, (0.3, 1.05, 0.18), (cx - 0.45 + j * 0.45, -0.5, 2.02), (-12, 0, (j - 1) * 8))
    for px, py, hgt in ((-2.8, -1.6, 3.8), (2.8, -1.6, 3.8), (-2.8, 1.4, 4.4), (2.8, 1.4, 4.4)):
        box(m, M, h.TRUNK, (0.25, 0.25, hgt), (px, py, hgt / 2))
    for k in range(6):
        box(m, M, CANVAS if k % 2 == 0 else STRIPE_BLUE, (1.0, 3.6, 0.1), (-2.5 + k * 1.0, -0.1, 4.15), (9, 0, 0))
    for k in range(6):  # the scalloped front edge
        box(m, M, CANVAS if k % 2 == 0 else STRIPE_BLUE, (1.0, 0.1, 0.45), (-2.5 + k * 1.0, -1.9, 3.7))
    for bx in (-3.6, 3.7):  # wicker baskets of fish on the ground, a barrel
        cyl(m, M, WICKER, 0.65, 0.8, (bx, -1.2, 0), n=8, r_top=0.75)
        for j in range(3):
            box(m, M, FISH, (0.28, 0.9, 0.16), (bx - 0.3 + j * 0.3, -1.2, 0.82), (0, 0, j * 25 - 25))
    cyl(m, M, h.WOOD_2, 0.6, 1.4, (3.6, 1.0, 0), n=10, r_top=0.55)
    return M


def chandler_stall(m, x, y, facing):
    """The Chandler's supply stall: a canvas roof, shelves of rope and folded sailcloth, paint pots and a lantern on the
    counter, oars leaning on it, a hanging sign. Its collider is named Chandler: the shop's prompt (Lobby/Chandler)."""
    M = frame(x, y, TOP, facing)
    solid((6.0, 3.4, 4.6), (x, y, TOP + 2.3), facing, name="Chandler")
    box(m, M, h.WOOD, (5.6, 1.8, 1.3), (0, -0.6, 0.65))
    box(m, M, h.WOOD_2, (5.8, 2.0, 0.15), (0, -0.6, 1.36))
    for k, colour in enumerate(("8E3B2E", "3E5C7A", "E9DDBF")):  # paint pots
        cyl(m, M, ("SmoothPlastic", colour), 0.24, 0.5, (-1.9 + k * 0.6, -0.9, 1.43), n=8)
    box(m, M, h.IRON, (0.6, 0.6, 0.12), (2.0, -0.8, 1.5))
    box(m, M, h.LAMP, (0.45, 0.45, 0.7), (2.0, -0.8, 1.9))
    box(m, M, h.IRON, (0.55, 0.55, 0.1), (2.0, -0.8, 2.3))
    m.lamps.append(M @ h.Vector((2.0, -1.4, 2.0)))
    box(m, M, h.WOOD_2, (5.6, 0.9, 3.6), (0, 1.0, 1.8))  # the back shelves
    for z in (1.6, 2.8):
        box(m, M, h.WOOD, (5.6, 1.1, 0.12), (0, 0.85, z))
    for k in range(3):
        cyl(m, M, h.ROPE, 0.48, 0.42, (-1.8 + k * 1.2, 0.8, 1.66), n=10)
        box(m, M, CANVAS, (1.0, 0.7, 0.42), (-1.8 + k * 1.2, 0.8, 3.07))
        box(m, M, CANVAS, (0.95, 0.65, 0.3), (-1.8 + k * 1.2, 0.8, 3.43))
    cyl(m, M, h.ROPE, 0.55, 0.5, (2.2, 0.8, 1.66), n=10)
    for px, py, hgt in ((-2.8, -1.6, 3.9), (2.8, -1.6, 3.9), (-2.8, 1.5, 4.5), (2.8, 1.5, 4.5)):
        box(m, M, h.TRUNK, (0.28, 0.28, hgt), (px, py, hgt / 2))
    roof = [(-3.1, -2.0, 3.85), (3.1, -2.0, 3.85), (3.1, 0.0, 4.75), (-3.1, 0.0, 4.75), (3.1, 1.9, 4.45), (-3.1, 1.9, 4.45)]
    roof = [tuple(M @ h.Vector(p)) for p in roof]
    sheet(m, CANVAS, roof, [[0, 1, 2, 3], [3, 2, 4, 5]])
    for k in range(6):
        box(m, M, CANVAS, (0.95, 0.08, 0.4), (-2.6 + k * 1.04, -2.02, 3.62))
    for k, ox in enumerate((3.2, 3.5)):  # two oars leaning on the side
        box(m, M, h.WOOD, (0.14, 0.14, 4.4), (ox, -0.6 + k * 0.5, 2.1), (0, -10 - k * 5, 0))
        box(m, M, h.WOOD, (0.12, 0.55, 1.1), (ox + 0.12, -0.6 + k * 0.5, 0.55), (0, -10 - k * 5, 0))
    box(m, M, h.IRON, (1.6, 0.14, 0.14), (-3.6, -1.6, 4.4))  # the sign on its bracket
    box(m, M, h.WOOD_2, (1.3, 0.14, 1.1), (-3.9, -1.6, 3.6))
    box(m, M, h.LAMP, (0.35, 0.16, 0.55), (-3.9, -1.68, 3.6))
    for bx in (-3.7, 3.9):
        cyl(m, M, h.WOOD_2, 0.6, 1.4, (bx, 1.2, 0), n=10, r_top=0.55)
        cyl(m, M, h.IRON, 0.62, 0.1, (bx, 1.2, 0.35), n=10)
    box(m, M, h.WOOD, (1.4, 1.4, 1.2), (-4.0, -0.4, 0.6), (0, 0, 12))
    return M


def bench(m, x, y, facing):
    M = frame(x, y, TOP, facing)
    solid((4.6, 1.6, 1.8), (x, y, TOP + 0.9), facing)
    for k in range(3):
        box(m, M, h.WOOD, (4.6, 0.42, 0.18), (0, -0.45 + k * 0.45, 1.75))
    for k in range(2):
        box(m, M, h.WOOD, (4.6, 0.12, 0.38), (0, 0.72, 2.4 + k * 0.55), (-12, 0, 0))
    for sx in (-2.0, 2.0):
        box(m, M, h.WOOD_2, (0.3, 1.4, 0.3), (sx, 0, 1.55))
        box(m, M, h.WOOD_2, (0.28, 0.28, 1.6), (sx, -0.55, 0.8))
        box(m, M, h.WOOD_2, (0.28, 0.28, 3.0), (sx, 0.65, 1.5), (-8, 0, 0))
        box(m, M, h.WOOD_2, (0.3, 1.5, 0.22), (sx, 0, 2.5))  # the arms
    return M


def net_frame(m, x, y, facing):
    M = frame(x, y, TOP, facing)
    solid((5.6, 0.6, 4.2), (x, y, TOP + 2.1), facing)
    for dx in (-2.6, 2.6):
        cyl(m, M, h.TRUNK, 0.16, 4.2, (dx, 0, 0), n=6)
    box(m, M, h.TRUNK, (5.6, 0.2, 0.2), (0, 0, 4.0))
    box(m, M, h.ROPE, (5.0, 0.06, 3.0), (0, 0, 2.5))
    box(m, M, h.ROPE, (5.0, 0.06, 3.0), (0, 0.02, 2.5), (0, 0, 180))
    for k in range(5):
        box(m, M, ("SmoothPlastic", "B5534A" if k % 2 else "E6E2DA"), (0.32, 0.32, 0.32), (-2.0 + k, -0.1, 3.9))
    box(m, M, h.ROPE, (2.6, 1.8, 0.35), (0.8, -1.2, 0.18), (0, 0, 14))  # a heap of net at its foot


def crates_and_barrels(m, spots, rng):
    for x, y, kind in spots:
        if kind == "crates":
            for (dx, dy, dz, s) in ((0, 0, 0, 1.7), (1.8, 0.2, 0, 1.5), (0.6, 0.1, 1.6, 1.4)):
                h.box(m, h.WOOD_2 if rng.random() < 0.5 else h.WOOD, (s, s, s * 0.85), (x + dx, y + dy, TOP + dz + s * 0.425), (0, 0, rng.uniform(-14, 14)))
                h.box(m, h.TRUNK, (s * 1.02, 0.12, s * 0.12), (x + dx, y + dy - s / 2, TOP + dz + s * 0.425), (0, 0, 0))
        else:
            for (dx, dy) in ((0, 0), (1.3, 0.4), (0.5, 1.3)):
                h.cylinder(m, h.WOOD_2, 0.62, 1.45, (x + dx, y + dy, TOP), n=10, r_top=0.56)
                h.cylinder(m, h.IRON, 0.64, 0.1, (x + dx, y + dy, TOP + 0.35), n=10, caps=False)
                h.cylinder(m, h.IRON, 0.6, 0.1, (x + dx, y + dy, TOP + 1.1), n=10, caps=False)


def notice_board(m, x, y, facing):
    M = frame(x, y, TOP, facing)
    for dx in (-1.9, 1.9):
        box(m, M, h.TRUNK, (0.4, 0.4, 4.6), (dx, 0, 2.3))
    box(m, M, h.WOOD_2, (4.4, 0.3, 2.8), (0, 0, 3.0))
    box(m, M, ROOF, (4.9, 0.9, 0.2), (0, 0, 4.55), (-10, 0, 0))
    solid((4.2, 0.4, 4.6), (x, y, TOP + 2.3), facing)
    for dx, dz, rot in ((-1.1, 0.3, -4), (0.9, -0.1, 3), (0.1, 0.7, 1)):
        box(m, M, PARCHMENT, (1.4, 0.06, 1.0), (dx, -0.18, 3.0 + dz), (0, rot, 0))


# ---------------------------------------------------------------- the pier, the lighthouse, the boats


def pier(m, path, deck_z=TOP - 0.55, width=3.6):
    """A plank pier on posts along `path` (a list of points), rope rails and a lamp at each corner."""
    lamps = []
    for (ax, ay), (bx, by) in zip(path, path[1:]):
        length = math.hypot(bx - ax, by - ay)
        yaw = math.degrees(math.atan2(by - ay, bx - ax))
        mx, my = (ax + bx) / 2, (ay + by) / 2
        h.box(m, PLANKS, (length + width, width, 0.35), (mx, my, deck_z - 0.175), (0, 0, yaw))
        solid((length + width, width, 1.2), (mx, my, deck_z - 0.6), yaw)
        ux, uy = (bx - ax) / length, (by - ay) / length
        nx, ny = -uy, ux
        steps = max(1, int(length // 4))
        for i in range(steps + 1):
            t = i / steps
            px, py = ax + (bx - ax) * t, ay + (by - ay) * t
            for side in (-1, 1):
                qx, qy = px + nx * side * (width / 2 - 0.2), py + ny * side * (width / 2 - 0.2)
                h.cylinder(m, h.WOOD_WET, 0.24, deck_z + 1.6, (qx, qy, -1.6), n=6)
                h.cylinder(m, h.TRUNK, 0.2, 1.5, (qx, qy, deck_z), n=6)
        for side in (-1, 1):
            off = (nx * side * (width / 2 - 0.2), ny * side * (width / 2 - 0.2))
            rope(m, (ax + off[0], ay + off[1], deck_z + 1.3), (bx + off[0], by + off[1], deck_z + 1.3), sag=0.3, segments=steps)
        lamps.append((bx, by))
    for x, y in lamps:
        h.lantern(m, (x + 1.3, y, deck_z), height=5.6)


def lighthouse(m, x, y):
    """The harbor light: a white stone tower on a heap of rocks, a door to the pier, a gallery, a glowing lamp room."""
    for k in range(9):
        a = k * 40 + 10
        r = 3.2 if k % 2 else 4.4
        h.rock(m, TOWER_ROCK, 2.4 + (k % 3) * 0.5, (x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a)), 1.2), (1.2, 1.0, 0.8), seed=40 + k)
    h.rock(m, TOWER_ROCK, 3.6, (x, y, 2.6), (1.4, 1.4, 0.7), seed=51)
    for k in range(4):
        a = math.radians(k * 90 + 30)
        h.rock(m, LEAF, 1.1, (x + 3.6 * math.cos(a), y + 3.6 * math.sin(a), 4.3), (1.1, 1.0, 0.8), seed=60 + k)
    base = TOP + 0.8
    solid((7.0, 7.0, base + 1.0), (x, y, (base + 1.0) / 2 - 0.5), 0, "Cylinder")
    solid((5.0, 5.0, 13.0), (x, y, base + 6.5), 0, "Cylinder")
    h.cylinder(m, TOWER, 2.5, 12.0, (x, y, base), n=12, r_top=1.95)
    h.cylinder(m, ("Slate", "8E3B2E"), 2.06, 1.2, (x, y, base + 9.6), n=12, r_top=1.98)
    h.box(m, FRAME, (1.3, 0.3, 2.3), (x - 1.0, y - 2.2, base + 1.15), (0, 0, 25))  # the door, towards the pier
    h.box(m, h.WINDOW, (0.7, 0.3, 1.0), (x + 0.6, y - 2.05, base + 6.0), (0, 0, -15))
    h.cylinder(m, h.IRON, 2.7, 0.3, (x, y, base + 12.0), n=12)
    for k in range(10):
        a = math.radians(k * 36)
        h.box(m, h.IRON, (0.1, 0.1, 1.0), (x + 2.55 * math.cos(a), y + 2.55 * math.sin(a), base + 12.8))
    h.cylinder(m, GLASS, 1.45, 2.2, (x, y, base + 12.3), n=10)
    h.cylinder(m, h.IRON, 1.6, 0.25, (x, y, base + 14.5), n=10)
    h.cone(m, ("Metal", "2F3A3A"), 1.7, 1.8, (x, y, base + 14.7), n=10)
    h.cylinder(m, h.IRON, 0.12, 0.8, (x, y, base + 16.4), n=4)
    m.lamps.append(h.Vector((x, y, base + 13.4)))


def dinghy(m, x, y, z, yaw, length=6.0, beam=2.3, depth=0.95, oars=True):
    """A rowing boat: a planked hull seen from inside and out, two thwarts, oars."""
    M = frame(x, y, z, yaw)
    rings = []
    for t, hw, rise in ((0.0, 0.78, 0.15), (0.22, 1.0, 0.0), (0.5, 1.0, 0.0), (0.78, 0.72, 0.12), (1.0, 0.0, 0.5)):
        yy = length / 2 - t * length  # the stern at +Y, the bow at -Y
        half = hw * beam / 2
        rings.append([(-half, yy, depth + rise), (-half * 0.62, yy, 0.18 + rise * 0.6), (0, yy, rise * 0.5),
                      (half * 0.62, yy, 0.18 + rise * 0.6), (half, yy, depth + rise)])
    pts = [p for ring in rings for p in ring]
    faces = []
    for r in range(len(rings) - 1):
        for k in range(4):
            a, b = r * 5 + k, r * 5 + k + 1
            faces.append([a, b, b + 5, a + 5])
    faces.append([0, 1, 2, 3, 4])  # the transom
    world = [tuple(M @ h.Vector(p)) for p in pts]
    m.add(h.WOOD, world, [list(reversed(f)) for f in faces], h.Matrix.Identity(4))  # outside
    m.add(("Wood", "8A6E50"), world, faces, h.Matrix.Identity(4))  # inside, lighter
    box(m, M, h.WOOD_2, (beam * 0.8, 0.12, 0.08), (0, length / 2 - 0.05, depth + 0.2))
    for yy in (0.6, -0.9):
        box(m, M, h.WOOD_2, (beam * 0.92, 0.5, 0.1), (0, yy, depth - 0.2))
    box(m, M, ("Wood", "6E5843"), (beam * 0.5, length * 0.7, 0.08), (0, 0.2, 0.28))
    if oars:
        for side in (-1, 1):
            box(m, M, h.WOOD, (0.12, 4.6, 0.12), (side * 0.5, 0.1, depth - 0.1), (0, 0, side * 8))
            box(m, M, h.WOOD, (0.08, 1.1, 0.4), (side * 0.85, 2.3, depth - 0.1), (0, 0, side * 8))
    cyl(m, M, h.ROPE, 0.35, 0.2, (0, -length / 2 + 1.2, 0.3), n=7)


# ---------------------------------------------------------------- harbor folk (blocky, as the props sheet)


def person(m, x, y, facing, pose, shirt, pants, hat=None, extra=None, skin=SKIN, seat=1.8):
    """A blocky harbor figure ~5 studs tall. pose: "stand", "sit" (on something `seat` high), "push" (arms out)."""
    M = frame(x, y, TOP, facing)
    if pose == "sit":
        hip = seat
        for side in (-0.5, 0.5):
            box(m, M, pants, (0.9, 2.0, 0.9), (side, -0.55, hip + 0.45))
            box(m, M, pants, (0.9, 0.9, hip), (side, -1.1, hip / 2))
            box(m, M, DARK, (0.95, 1.2, 0.35), (side, -1.3, 0.17))
        torso_z = hip + 0.9
    else:
        stride = 22 if pose == "push" else 0
        for side, sw in ((-0.5, stride), (0.5, -stride)):
            box(m, M, pants, (0.9, 0.9, 2.0), (side, -0.35 * math.sin(math.radians(sw)), 1.0), (sw, 0, 0))
            box(m, M, DARK, (0.95, 1.2, 0.35), (side, -0.75 * math.sin(math.radians(sw)) - 0.1, 0.17))
        torso_z = 2.0
    lean = 18 if pose == "push" else 0
    T = M @ h.mat((0, 0, torso_z), (lean, 0, 0))  # the body from the hips up, leaning forward when pushing
    box(m, T, shirt, (2.0, 1.0, 2.0), (0, 0, 1.0))
    if pose in ("push", "mend"):
        for side in (-1.45, 1.45):
            box(m, T, shirt, (0.9, 1.4, 0.9), (side, -0.7, 1.6))
            box(m, T, skin, (0.9, 0.8, 0.9), (side * 0.9, -1.75, 1.55))
    elif pose == "sit" and extra == "mend":
        for side in (-1.3, 1.3):
            box(m, T, shirt, (0.9, 1.4, 0.9), (side, -0.6, 1.35), (20, 0, 0))
            box(m, T, skin, (0.85, 0.8, 0.85), (side * 0.75, -1.5, 1.05))
    elif extra == "crossed":
        for side in (-1.45, 1.45):
            box(m, T, shirt, (0.9, 0.9, 1.3), (side, 0, 1.35))
        box(m, T, skin, (2.4, 0.6, 0.6), (0, -0.75, 0.9))
        box(m, T, shirt, (2.2, 0.62, 0.62), (0, -0.7, 1.05))
    else:
        for side in (-1.45, 1.45):
            box(m, T, shirt, (0.9, 0.9, 1.3), (side, 0, 1.35))
            box(m, T, skin, (0.9, 0.9, 0.7), (side, 0, 0.35))
    box(m, T, skin, (1.15, 1.1, 1.15), (0, 0, 2.6))  # the head
    for side in (-0.26, 0.26):
        box(m, T, DARK, (0.13, 0.06, 0.16), (side, -0.56, 2.7))
    if extra == "beard":
        box(m, T, WHITE, (1.05, 0.3, 0.65), (0, -0.6, 2.25))
        box(m, T, WHITE, (0.8, 0.12, 0.14), (0, -0.6, 2.55))
    if extra == "apron":
        box(m, T, ("Fabric", "E9DDBF"), (1.7, 0.08, 1.6), (0, -0.54, 0.75))
    if hat == "cap":
        box(m, T, ("Fabric", "2C3442"), (1.25, 1.2, 0.35), (0, 0.05, 3.33))
        box(m, T, ("Fabric", "2C3442"), (1.2, 0.5, 0.08), (0, -0.75, 3.18))
    elif hat == "captain":
        box(m, T, ("Fabric", "1F2A3A"), (1.3, 1.3, 0.45), (0, 0, 3.38))
        box(m, T, ("Fabric", "1F2A3A"), (1.3, 0.55, 0.08), (0, -0.82, 3.2))
        box(m, T, BRASS, (0.4, 0.06, 0.2), (0, -0.66, 3.4))
    elif hat == "scarf":
        box(m, T, ("Fabric", "E6E2DA"), (1.25, 1.2, 0.4), (0, 0.06, 3.32))
        box(m, T, ("Fabric", "E6E2DA"), (1.0, 0.3, 0.9), (0, 0.55, 2.8))
    return M


def cat(m, x, y, facing):
    M = frame(x, y, TOP, facing)
    orange, white = ("SmoothPlastic", "C47A3A"), ("SmoothPlastic", "EDE6D6")
    box(m, M, orange, (0.55, 1.2, 0.6), (0, 0.1, 0.35))
    box(m, M, white, (0.5, 0.4, 0.5), (0, -0.45, 0.4))
    box(m, M, orange, (0.55, 0.5, 0.5), (0, -0.55, 0.9))
    for side in (-0.17, 0.17):
        box(m, M, orange, (0.14, 0.12, 0.2), (side, -0.55, 1.22))
    box(m, M, orange, (0.14, 1.0, 0.14), (0.2, 0.9, 0.2), (0, 0, 30))


# ---------------------------------------------------------------- the whole town


def build():
    m = h.Model("SpawnHarbor")
    rng = random.Random(29)
    quay(m, rng)

    # the plaza under the table
    tx, ty = X(0.5), Y(0.64)
    h.cylinder(m, PLAZA_EDGE, 10.4, 0.2, (tx, ty, TOP), n=28)
    h.cylinder(m, PLAZA, 9.8, 0.24, (tx, ty, TOP), n=28)

    # 5 / 7: the row of townhouses across the back, the tavern at the left end
    ridges = []
    x = -W / 2 + 2.0
    for k, (w, hh) in enumerate(((11.0, 8.2), (11.0, 9.0), (11.5, 8.4), (10.5, 9.4), (11.5, 8.6), (11.0, 8.0))):
        cx = x + w / 2
        ridge = townhouse(m, cx, HOUSE_Y, w, HOUSE_D, hh, WALLS[k], SHUTTER[k], rng, tavern=(k == 0))
        ridges.append((cx, ridge))
        x += w
    for (cx, ridge), turn in zip(ridges[1::2], (15, 200, 80)):
        gull(m, cx + 1.5, HOUSE_Y, TOP + ridge, turn)

    # 1: the spawn, a lamp post each side (11 studs in front of the houses: room for the camera behind the player)
    spawn_mark(m, X(0.5), Y(0.4))

    # 2: the captains' table under the canopy, bunting from the canopy to the houses
    posts = table_and_canopy(m, tx, ty)
    for i in range(4):
        bunting(m, posts[i], posts[(i + 1) % 4], flags=9, sag=0.9)
    house_front = HOUSE_Y - HOUSE_D / 2
    bunting(m, posts[0], (X(0.14), house_front - 0.2, TOP + 7.2), flags=10, sag=1.4)
    bunting(m, posts[1], (X(0.86), house_front - 0.2, TOP + 7.2), flags=10, sag=1.4)

    # 6 and 3: the fish market left of the spawn, the Chandler's stall right of it (seen from the sea)
    fish_market(m, X(0.26), Y(0.44), 14)
    chandler_stall(m, X(0.75), Y(0.44), -14)

    # benches at the front, facing the sea; crates and barrels; the net drying on the right
    bench(m, X(0.27), Y(0.83), 0)
    bench(m, X(0.73), Y(0.83), 0)
    crates_and_barrels(m, [(X(0.08), Y(0.66), "crates"), (X(0.11), Y(0.86), "barrels"), (X(0.86), Y(0.88), "barrels"),
                           (X(0.12), Y(0.30), "barrels"), (X(0.93), Y(0.32), "crates")], rng)
    net_frame(m, X(0.87), Y(0.66), -8)
    notice_board(m, X(0.62), Y(0.27), 0)

    # 9 and 8: the pier from the right edge out and back to the lighthouse on its rocks
    edge = W / 2
    pier(m, [(edge + 0.2, Y(0.6)), (edge + 8.5, Y(0.6)), (edge + 8.5, Y(0.08))])
    lighthouse(m, edge + 9.5, D / 2 + 3.0)
    dinghy(m, edge + 13.2, Y(0.5), -0.15, 8, oars=False)
    dinghy(m, edge + 13.0, Y(0.22), -0.15, -6)
    rope(m, (edge + 10.0, Y(0.5), TOP - 0.2), (edge + 12.8, Y(0.5) - 2.6, 0.9), sag=0.4, segments=2)
    rope(m, (edge + 10.0, Y(0.22), TOP - 0.2), (edge + 12.7, Y(0.22) - 2.6, 0.9), sag=0.4, segments=2)

    # 10: the dinghy at the front steps, tied to an iron post
    dinghy(m, X(0.62), -D / 2 - 4.0, -0.15, 90)
    h.cylinder(m, h.IRON, 0.32, 0.8, (5.0, -D / 2 + 1.0, TOP), n=8, r_top=0.38)
    rope(m, (5.0, -D / 2 + 1.0, TOP + 0.6), (X(0.62) - 2.4, -D / 2 - 4.0, 1.0), sag=0.5, segments=3)

    # 4: the big ship moored along the left side (the real ShipLarge from assets/Ships, placed by the preview), its
    # mooring lines from two bollards
    ship_x = -W / 2 - 6.2
    m.anchors["ship"] = h.Vector((ship_x, -2.0, 0))
    for y0, y1 in ((-14.3, -11.0), (11.8, 8.0)):
        rope(m, (-W / 2 + 0.9, y0, TOP + 1.45), (ship_x + 3.2, y1, TOP + 0.4), sag=0.8, segments=3)

    # lamp posts round the edge and at the corners of the houses' street
    for x0, y0 in ((X(0.03), Y(0.96)), (X(0.97), Y(0.96)), (X(0.03), Y(0.42)), (X(0.97), Y(0.5)), (X(0.38), Y(0.95)), (X(0.62), Y(0.95))):
        h.lantern(m, (x0, y0, TOP), height=6.0, arm=True)
        solid((0.5, 0.5, 6.0), (x0, y0, TOP + 3.0))

    # harbor folk: a fisherman mending a net by the ship, a dockworker rolling a barrel, the fish seller behind her
    # counter, an old sailor on a bench by the Chandler with a cat
    fx, fy = X(0.08), Y(0.5)
    h.box(m, h.WOOD_2, (1.6, 1.6, 1.6), (fx, fy, TOP + 0.8), (0, 0, 10))
    person(m, fx, fy, 90, "sit", ("Fabric", "6B5A48"), ("Fabric", "3A4250"), hat="cap", extra="mend", seat=1.6)
    h.box(m, h.ROPE, (2.6, 2.0, 0.3), (fx + 2.2, fy, TOP + 0.15), (0, 0, 20))
    h.box(m, h.ROPE, (1.6, 0.1, 1.4), (fx + 1.8, fy, TOP + 1.3), (0, 20, 90))
    for k in range(3):
        h.box(m, ("SmoothPlastic", "B5534A" if k % 2 else "E6E2DA"), (0.35, 0.35, 0.35), (fx + 2.6 + k * 0.5, fy - 0.6 + k * 0.4, TOP + 0.45))
    solid((2.4, 2.4, 4.6), (fx, fy, TOP + 2.3))

    dx, dy = X(0.38), Y(0.22)
    person(m, dx, dy, 90, "push", ("Fabric", "C8B48C"), ("Fabric", "4A3A2C"), hat="cap")
    bm = frame(dx, dy, TOP, 90)
    cyl(m, bm, h.WOOD_2, 0.75, 1.7, (-0.85, -2.6, 0.75), (0, 90, 0), n=10, r_top=0.7)  # lying on its side
    cyl(m, bm, h.IRON, 0.78, 0.1, (-0.5, -2.6, 0.75), (0, 90, 0), n=10)
    cyl(m, bm, h.IRON, 0.78, 0.1, (0.4, -2.6, 0.75), (0, 90, 0), n=10)
    solid((4.6, 2.4, 5.0), (dx + 1.4, dy, TOP + 2.5))

    seller = frame(X(0.26), Y(0.44), TOP, 14) @ h.Vector((0, 1.25, 0))  # behind her counter
    person(m, seller.x, seller.y, 14, "stand", ("Fabric", "8E6B5A"), ("Fabric", "3E4A5C"), hat="scarf", extra="apron")

    ox, oy = X(0.88), Y(0.31)
    bench(m, ox, oy, 0)
    person(m, ox - 0.9, oy + 0.1, 0, "sit", ("Fabric", "1F2A3A"), ("Fabric", "2C3442"), hat="captain", extra="beard", seat=1.85, skin=SKIN_2)
    cat(m, ox + 1.7, oy - 1.6, -30)
    return m


def main():
    town = build()
    h.write_luau([town], {"SpawnHarbor": (0, 0, 0, 0)})
    t = town.triangles()
    solids = write_colliders()
    h.OUT = os.path.join(HERE, "out")
    h.export_glb([town])
    os.replace(os.path.join(h.OUT, "HarborKit.glb"), os.path.join(h.OUT, "SpawnHarbor.glb"))
    print(f"SPAWN REPORT\nSpawnHarbor: {t} triangles (budget {BUDGET}, {'ok' if t <= BUDGET else 'OVER BUDGET'}), "
          f"{len(town.parts)} pieces, {len(town.lamps)} lamps, {solids} colliders, out/SpawnHarbor.glb")


main()
