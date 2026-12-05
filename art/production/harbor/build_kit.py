"""Harbor infrastructure and props kit, after 02_Spawn_Harbor (prop reference, eye level, plan). Metres, origin at
each piece's base centre (quay pieces: the top front edge; +Y is inland, the sea is at -Y).
Writes harbor_kit.blend with one object per piece (Kit_<name>) and kit-facts.json.

Gameplay dimensions kept from today's harbor (tools/Prototypes, town.py, studs / 2.857): captains' table top
radius 1.5 m (8.6 studs across) at 1.05 m (3 studs), six chairs on a 2.2 m ring (6.3 studs), canopy posts at
+/-3.2 x +/-3.0 m, 3.2 m tall.

  blender -b --factory-startup --python build_kit.py
"""
import sys, os, math, random, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harborkit as H
from harborkit import K, X, Y, Z, block, prism
import bmesh
from mathutils import Vector, Matrix

WATER = -2.0          # sea level below the quay top
PIECES = {}


def piece(fn):
    PIECES[fn.__name__] = fn
    return fn


def ring_pts(c, r, z, n, a0=0.0):
    return [Vector((c[0] + r * math.cos(a0 + 2 * math.pi * i / n), c[1] + r * math.sin(a0 + 2 * math.pi * i / n), z)) for i in range(n)]


# ------------------------------------------------------------------ quay and pier
@piece
def quay_wall(G, L=6.0, top=0.0, base=-3.6, seed=3):
    """Straight quay wall: coursed ashlar face (blocks with joints), coping slabs proud of the face, the fill behind,
    a rubble footing at the base below the water."""
    rng = random.Random(seed)
    block(G["Stone"], (-L / 2, 0.05, base), (L / 2, 2.5, top - 0.28))
    z, k = base + 0.4, 0
    while z < top - 0.3:
        hh = min(0.46, top - 0.28 - z)
        x = -L / 2 + (0.0 if k % 2 == 0 else -0.55)
        while x < L / 2:
            w = rng.uniform(0.9, 1.25)
            xa, xb = max(x, -L / 2), min(x + w, L / 2)
            if xb - xa > 0.15:
                block(G["Stone"], (xa + 0.012, 0.0, z + 0.012), (xb - 0.012, 0.07, z + hh - 0.012))
            x += w
        z += hh
        k += 1
    x = -L / 2
    while x < L / 2 - 0.1:
        w = min(1.2, L / 2 - x)
        block(G["Dressed"], (x + 0.01, -0.12, top - 0.28), (x + w - 0.01, 0.75, top))
        x += w
    prism(G["Stone"], [(-0.7, base - 0.3), (0.05, base - 0.3), (0.05, base + 0.45), (-0.25, base + 0.3)], Y, Z, X, -L / 2, L / 2)


@piece
def quay_corner(G, top=0.0, base=-3.6):
    """Outer corner: big dressed quoin blocks on the arris, coping returning round it, a cast-iron bollard."""
    block(G["Stone"], (-1.5, 0.05, base), (1.5, 2.5, top - 0.28))
    block(G["Stone"], (1.45, -0.05, base), (2.5, 2.5, top - 0.28)) if False else None
    z, k = base + 0.4, 0
    while z < top - 0.3:
        hh = min(0.46, top - 0.28 - z)
        ln = 0.9 if k % 2 == 0 else 0.5
        block(G["Dressed"], (1.5 - ln, -0.02, z + 0.012), (1.52, 0.07 + (0.5 if k % 2 == 0 else 0.9), z + hh - 0.012))
        block(G["Stone"], (-1.5, 0.0, z + 0.012), (1.5 - ln - 0.02, 0.06, z + hh - 0.012))
        z += hh
        k += 1
    block(G["Dressed"], (-1.5, -0.12, top - 0.28), (1.62, 0.75, top))
    block(G["Dressed"], (0.87, 0.75, top - 0.28), (1.62, 2.5, top))
    bollard(G, (1.0, 0.25, top))


def bollard(G, at, scale=1.0):
    s = scale
    x, y, z = at
    K.lathe(G["Iron"], [(0, z), (0.19 * s, z), (0.2 * s, z + 0.05 * s), (0.15 * s, z + 0.1 * s), (0.13 * s, z + 0.42 * s),
                        (0.18 * s, z + 0.5 * s), (0.2 * s, z + 0.56 * s), (0.12 * s, z + 0.62 * s), (0, z + 0.63 * s)],
            12, (x, y, 0), flat=False)


@piece
def quay_steps(G, top=0.0, width=1.3):
    """Stone landing steps built out from the wall face, running down parallel to it to a landing just above the
    water; a mooring ring in the wall at the foot."""
    n = 12
    rise = (top - (WATER + 0.25)) / n
    run = 0.32
    for i in range(n):
        zt = top - (i + 1) * rise
        xa = -i * run
        block(G["Dressed"], (xa - run - 0.02, -width, zt - rise), (xa + 0.02, 0.0, zt))
        block(G["Stone"], (xa - run, -width, WATER - 1.2), (xa, -0.02, zt - rise))
    block(G["Dressed"], (-n * run - 1.4, -width, WATER + 0.25 - 0.3), (-n * run, 0.0, WATER + 0.25))
    block(G["Stone"], (-n * run - 1.4, -width, WATER - 1.2), (-n * run, -0.02, WATER - 0.05))
    K.torus(G["Iron"], Vector((-n * run - 0.7, -0.05, WATER + 0.85)), (0, 1, 0), 0.12, 0.022, 12, 6)
    K.lathe(G["Iron"], [(0, -0.06), (0.05, -0.06), (0.05, 0.02), (0, 0.02)], 8, (-n * run - 0.7, 0, WATER + 0.98), axis=(0, -1, 0))


@piece
def slipway(G, top=0.0, L=8.0, width=4.0):
    """A sloping stone slipway from the quay down into the sea, with kerbs."""
    drop = top - (WATER - 0.8)
    prism(G["Dressed"], [(0.0, top - 0.02), (0.0, top - 0.6), (-L, WATER - 1.4), (-L, WATER - 0.8)], Y, Z, X, -width / 2, width / 2)
    for s in (-1, 1):
        prism(G["Stone"], [(0.0, top + 0.12), (0.0, top - 0.6), (-L, WATER - 1.4), (-L, WATER - 0.68)], Y, Z, X,
              s * width / 2 - 0.25 if s > 0 else -width / 2, width / 2 if s > 0 else -width / 2 + 0.25)


def pile(G, x, y, top, bottom=WATER - 2.2, r=0.15):
    K.lathe(G["Timber"], [(0, bottom), (r, bottom), (r * 0.95, top - 0.05), (r * 0.8, top), (0, top)], 8, (x, y, 0), flat=False)


@piece
def pier_section(G, L=4.0, W=2.6, deck=0.0, rail=True, seed=5):
    """A straight pier bay: a pile bent at each end (two piles, a cap beam, X-bracing), three stringers, deck
    planks across with gaps, a rope rail on posts along one side."""
    rng = random.Random(seed)
    for yy in (0.0, L):
        for s in (-1, 1):
            pile(G, s * (W / 2 - 0.2), yy, deck - 0.3)
        block(G["Timber"], (-W / 2 - 0.05, yy - 0.12, deck - 0.52), (W / 2 + 0.05, yy + 0.12, deck - 0.3))
        for s in (-1, 1):
            K.beam(G["Timber"], Vector((s * (W / 2 - 0.2), yy + 0.17, deck - 0.55)), Vector((-s * (W / 2 - 0.2), yy + 0.17, WATER - 0.4)), 0.07, 0.16, up=Y)
    for s in (-1, 1):                                     # longitudinal diagonal braces under the deck
        K.beam(G["Timber"], Vector((s * (W / 2 - 0.2), 0.15, deck - 0.6)), Vector((s * (W / 2 - 0.2), L - 0.15, WATER - 0.4)), 0.07, 0.16, up=X)
    for x in (-W / 2 + 0.25, 0.0, W / 2 - 0.25):
        block(G["Timber"], (x - 0.08, 0.0, deck - 0.3), (x + 0.08, L, deck - 0.08))
    y = 0.0
    while y < L - 0.05:
        w = 0.2
        dz = rng.uniform(-0.008, 0.008)
        block(G["Timber"], (-W / 2 + rng.uniform(-0.04, 0.02), y + 0.008, deck - 0.08 + dz), (W / 2 + rng.uniform(-0.02, 0.04), y + w - 0.008, deck + dz))
        y += w
    if rail:
        for yy in (0.1, L / 2, L - 0.1):
            K.beam(G["Timber"], Vector((W / 2 - 0.08, yy, deck - 0.3)), Vector((W / 2 - 0.08, yy, deck + 1.0)), 0.12, 0.12, up=X)
            K.torus(G["Cloth"], Vector((W / 2 - 0.08, yy, deck + 0.95)), (0, 0, 1), 0.08, 0.025, 8, 5)
        pts = []
        for i in range(17):
            t = i / 16
            yy = 0.1 + (L - 0.2) * t
            seg = (t * 2) % 1
            pts.append(Vector((W / 2 - 0.08, yy, deck + 0.95 - 0.12 * math.sin(math.pi * seg))))
        K.tube(G["Cloth"], pts, 0.028, n=6)


@piece
def pier_end(G, L=4.0, W=2.6, deck=0.0):
    """The pier head: a bay with a ladder down to the water and two timber mooring posts."""
    pier_section(G, L, W, deck, rail=False, seed=9)
    for s in (-1, 1):
        pile(G, s * (W / 2 - 0.25), L - 0.2, deck + 0.9, r=0.17)
        K.torus(G["Cloth"], Vector((s * (W / 2 - 0.25), L - 0.2, deck + 0.55)), (0, 0, 1), 0.2, 0.04, 10, 5)
    for s in (-1, 1):
        K.beam(G["Timber"], Vector((s * 0.25, L + 0.08, WATER - 0.6)), Vector((s * 0.25, L + 0.08, deck + 0.9)), 0.07, 0.07, up=Y)
    zz = WATER - 0.4
    while zz < deck - 0.1:
        K.beam(G["Timber"], Vector((-0.25, L + 0.08, zz)), Vector((0.25, L + 0.08, zz)), 0.05, 0.05, up=Z)
        zz += 0.3


# ------------------------------------------------------------------ props
@piece
def barrel(G, h=0.9, r=0.32, at=(0, 0, 0)):
    x, y, z = at
    re = r * 0.84
    prof = [(0, z)] + [(re + (r - re) * math.sin(math.pi * t / 8), z + h * t / 8) for t in range(9)] + [(0, z + h)]
    K.lathe(G["Timber"], prof, 14, (x, y, 0), flat=False)
    for t in (0.07, 0.24, 0.76, 0.93):                    # iron hoops wrapped round the staves
        rr = re + (r - re) * math.sin(math.pi * t) + 0.006
        K.lathe(G["Iron"], [(rr - 0.012, z + h * t - 0.022), (rr, z + h * t - 0.022), (rr, z + h * t + 0.022), (rr - 0.012, z + h * t + 0.022)],
                14, (x, y, 0), flat=False, loop=True)
    K.lathe(G["Timber"], [(re - 0.03, z + h - 0.02), (re - 0.03, z + h - 0.035)], 14, (x, y, 0), flat=False, cap=True)


@piece
def half_barrel(G, at=(0, 0, 0)):
    x, y, z = at
    h, r = 0.42, 0.33
    K.lathe(G["Timber"], [(0, z), (r * 0.9, z), (r, z + h), (r - 0.03, z + h), (r * 0.88, z + 0.05), (0, z + 0.05)], 14, (x, y, 0), flat=False)
    for t in (0.15, 0.8):
        rr = r * 0.9 + r * 0.1 * t + 0.006
        K.lathe(G["Iron"], [(rr - 0.012, z + h * t - 0.02), (rr, z + h * t - 0.02), (rr, z + h * t + 0.02), (rr - 0.012, z + h * t + 0.02)], 14, (x, y, 0), flat=False, loop=True)


def crate_at(G, c, s, rot=0.0):
    """A boarded crate: a core box, frame boards on every edge standing proud, a diagonal brace on each side."""
    cx, cy, cz = c
    R = Matrix.Rotation(rot, 3, "Z")
    hx, hy, hz = s[0] / 2, s[1] / 2, s[2] / 2
    o = Vector((cx, cy, cz + hz))
    K.box(G["Timber"], o, R @ X, R @ Y, Z, hx - 0.01, hy - 0.01, hz - 0.01)
    b = 0.07
    corners = [Vector((sx * (hx - b / 2), sy * (hy - b / 2), sz * (hz - b / 2))) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    for i, a in enumerate(corners):
        for j, bb in enumerate(corners):
            if j > i and sum(1 for k in range(3) if abs(a[k] - bb[k]) > 1e-6) == 1:
                d = (bb - a)
                up = Z if abs(d.normalized().z) < 0.5 else X
                K.beam(G["Timber"], o + R @ (a - d.normalized() * b / 2), o + R @ (bb + d.normalized() * b / 2), b, b * 0.8, up=R @ up)
    for sy in (-1, 1):
        K.beam(G["Timber"], o + R @ Vector((-hx + b, sy * (hy + 0.008), -hz + b)), o + R @ Vector((hx - b, sy * (hy + 0.008), hz - b)), 0.022, b * 0.9, up=R @ Vector((0, sy, 0)))


@piece
def crates(G):
    crate_at(G, (0, 0, 0), (0.9, 0.9, 0.9), 0.05)
    crate_at(G, (1.0, 0.1, 0), (0.75, 0.75, 0.6), -0.2)
    crate_at(G, (0.05, 0.05, 0.9), (0.7, 0.7, 0.55), 0.3)
    crate_at(G, (0.5, 0.95, 0), (0.6, 0.6, 0.5), 0.6)


@piece
def rope_coil(G, at=(0, 0, 0), r0=0.12, r1=0.32, layers=3, rr=0.032):
    x, y, z = at
    pts = []
    for L in range(layers):
        turns = 3.2
        for i in range(int(turns * 10)):
            t = i / (turns * 10)
            a = 2 * math.pi * turns * t
            r = r0 + (r1 - r0) * (t if L % 2 == 0 else 1 - t)
            pts.append(Vector((x + r * math.cos(a), y + r * math.sin(a), z + rr + L * rr * 1.8)))
    pts.append(pts[-1] + Vector((0.35, -0.1, -0.03)))
    K.tube(G["Cloth"], pts, rr, n=5)


@piece
def timber_bollard(G, at=(0, 0, 0)):
    """Dockside timber pile bollard with rope turns, two cork buoys and an oar leaning on it."""
    x, y, z = at
    K.lathe(G["Timber"], [(0, z), (0.24, z), (0.24, z + 1.0), (0.2, z + 1.06), (0, z + 1.08)], 10, (x, y, 0), flat=False)
    for k in range(3):
        K.torus(G["Cloth"], Vector((x, y, z + 0.4 + k * 0.07)), (0, 0, 1), 0.26, 0.035, 12, 5)
    rope_coil(G, (x + 0.5, y - 0.2, z), 0.1, 0.28, 2)
    for dx, dy, r in ((-0.45, -0.25, 0.17), (-0.2, -0.5, 0.13)):
        K.lathe(G["Clay"], [(r * math.sin(math.radians(a)), z + r - r * math.cos(math.radians(a))) for a in range(0, 181, 30)], 10, (x + dx, y + dy, 0), flat=False)
    K.tube(G["Timber"], [Vector((x + 0.3, y - 0.35, z)), Vector((x + 0.12, y - 0.05, z + 1.45))], 0.022, n=6)
    prism(G["Timber"], [(-0.07, 0), (0.07, 0), (0.05, 0.5), (-0.05, 0.5)], X, Z, Y, -0.01, 0.01) if False else None
    K.box(G["Timber"], Vector((x + 0.33, y - 0.4, z + 0.22)), Vector((0.98, 0, 0.2)).normalized(), Y, Vector((-0.2, 0, 0.98)).normalized(), 0.065, 0.012, 0.24)


@piece
def lamp_post(G, at=(0, 0, 0), h=3.3):
    """Harbor lamp post: a stone pad, an iron post with a collar and base, a scroll arm, a hanging lantern."""
    x, y, z = at
    K.lathe(G["Dressed"], [(0, z), (0.3, z), (0.3, z + 0.12), (0.22, z + 0.18), (0, z + 0.18)], 8, (x, y, 0))
    K.lathe(G["Iron"], [(0, z + 0.18), (0.13, z + 0.18), (0.13, z + 0.32), (0.07, z + 0.45), (0.055, z + h), (0.08, z + h + 0.05),
                        (0.05, z + h + 0.2), (0, z + h + 0.24)], 10, (x, y, 0), flat=False)
    K.tube(G["Iron"], [Vector((x, y, z + h - 0.05)), Vector((x + 0.25, y, z + h + 0.12)), Vector((x + 0.55, y, z + h + 0.1)),
                       Vector((x + 0.62, y, z + h - 0.02))], 0.025, n=6)
    K.tube(G["Iron"], [Vector((x, y, z + h - 0.45)), Vector((x + 0.15, y, z + h - 0.35)), Vector((x + 0.35, y, z + h - 0.1)),
                       Vector((x + 0.3, y, z + h - 0.25)), Vector((x + 0.22, y, z + h - 0.2))], 0.015, n=6)
    lx, lz = x + 0.62, z + h - 0.12
    K.lathe(G["Iron"], [(0, lz), (0.04, lz), (0.2, lz - 0.12), (0.17, lz - 0.15)], 6, (lx, y, 0))
    K.lathe(G["Glass"], [(0.13, lz - 0.55), (0.16, lz - 0.15)], 6, (lx, y, 0), cap=True)
    K.lathe(G["Iron"], [(0, lz - 0.62), (0.13, lz - 0.62), (0.14, lz - 0.55), (0, lz - 0.55)], 6, (lx, y, 0))


@piece
def bench(G, at=(0, 0, 0), L=1.9):
    """A worn harbor bench: three seat planks and two back planks on framed timber ends with arms."""
    x, y, z = at
    for s in (-1, 1):
        ex = x + s * (L / 2 - 0.12)
        K.beam(G["Timber"], Vector((ex, y - 0.22, z)), Vector((ex, y - 0.22, z + 0.66)), 0.09, 0.09, up=X)
        K.beam(G["Timber"], Vector((ex, y + 0.2, z)), Vector((ex, y + 0.24, z + 0.95)), 0.09, 0.09, up=X)
        K.beam(G["Timber"], Vector((ex, y - 0.28, z + 0.44)), Vector((ex, y + 0.24, z + 0.44)), 0.07, 0.09, up=Z)
        K.beam(G["Timber"], Vector((ex, y - 0.3, z + 0.66)), Vector((ex, y + 0.22, z + 0.68)), 0.06, 0.1, up=Z)
        K.beam(G["Timber"], Vector((ex, y - 0.22, z + 0.12)), Vector((ex, y + 0.2, z + 0.12)), 0.05, 0.06, up=Z)
    for k in range(3):
        yy = y - 0.2 + k * 0.14
        block(G["Timber"], (x - L / 2, yy - 0.06, z + 0.48), (x + L / 2, yy + 0.06, z + 0.52))
    for zz in (0.68, 0.86):
        block(G["Timber"], (x - L / 2 + 0.05, y + 0.21 + (zz - 0.68) * 0.04, z + zz - 0.05), (x + L / 2 - 0.05, y + 0.24 + (zz - 0.68) * 0.04, z + zz + 0.05))


@piece
def captain_chair(G, at=(0, 0, 0), facing=0.0):
    """A tall-backed captain's chair (seat 0.5 m), a padded cushion (the captain's colour later), facing +Y."""
    x, y, z = at
    R = Matrix.Rotation(facing, 3, "Z")
    o = Vector((x, y, z))

    def bm_(a, b, w, t, up):
        K.beam(G["Timber"], o + R @ Vector(a), o + R @ Vector(b), w, t, up=R @ Vector(up))
    for sx in (-1, 1):
        bm_((sx * 0.23, 0.2, 0), (sx * 0.23, 0.2, 0.46), 0.06, 0.06, (1, 0, 0))
        bm_((sx * 0.23, -0.22, 0), (sx * 0.23, -0.26, 1.15), 0.065, 0.065, (1, 0, 0))
        bm_((sx * 0.23, -0.22, 0.15), (sx * 0.23, 0.2, 0.15), 0.04, 0.05, (0, 0, 1))
    bm_((-0.26, 0.0, 0.43), (0.26, 0.0, 0.43), 0.46, 0.05, (0, 1, 0))
    K.box(G["Cloth"], o + R @ Vector((0, 0.0, 0.5)), R @ X, R @ Y, Z, 0.22, 0.21, 0.035)
    for zz in (0.62, 0.8, 0.98):
        bm_((-0.23, -0.24 - (zz - 0.6) * 0.04, zz), (0.23, -0.24 - (zz - 0.6) * 0.04, zz), 0.1, 0.03, (0, 1, 0))
    bm_((-0.27, -0.27, 1.13), (0.27, -0.27, 1.13), 0.07, 0.06, (0, 1, 0))
    K.box(G["Cloth"], o + R @ Vector((0, -0.21, 0.82)), R @ X, R @ Y, Z, 0.17, 0.025, 0.17)


@piece
def captains_table(G, at=(0, 0, 0)):
    """The six-seat captains' table: a round planked top (1.5 m radius at 1.05 m) with an iron band and rivets on a
    drum pedestal with a footed base; chart, log book, spyglass and a lantern on it; six chairs on the 2.2 m ring."""
    x, y, z = at
    zt = z + 1.05
    K.lathe(G["Timber"], [(0, zt - 0.1), (1.48, zt - 0.1), (1.5, zt - 0.08), (1.5, zt), (0, zt)], 32, (x, y, 0), flat=False)
    for k in range(-5, 6):                                # plank joints across the top
        xx = x + k * 0.27
        half = math.sqrt(max(0.0, 1.49 ** 2 - (k * 0.27) ** 2))
        block(G["Timber"], (xx - 0.005, y - half, zt), (xx + 0.005, y + half, zt + 0.004))
    K.lathe(G["Iron"], [(1.5, zt - 0.085), (1.512, zt - 0.085), (1.512, zt - 0.03), (1.5, zt - 0.03)], 32, (x, y, 0), flat=False, loop=True)
    for p in ring_pts((x, y), 1.512, zt - 0.058, 16):
        K.rivet(G["Iron"], p, Vector((p.x - x, p.y - y, 0)).normalized(), 0.014)
    K.lathe(G["Timber"], [(0, z), (0.62, z), (0.62, z + 0.1), (0.36, z + 0.16), (0.3, z + 0.3), (0.3, zt - 0.22), (0.42, zt - 0.14),
                          (0.42, zt - 0.1), (0, zt - 0.1)], 12, (x, y, 0), flat=False)
    for zz in (z + 0.4, zt - 0.32):
        K.lathe(G["Iron"], [(0.3, zz - 0.03), (0.315, zz - 0.03), (0.315, zz + 0.03), (0.3, zz + 0.03)], 12, (x, y, 0), flat=False, loop=True)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        d = Vector((math.cos(a), math.sin(a), 0))
        K.beam(G["Timber"], Vector((x, y, z + 0.06)) + d * 0.3, Vector((x, y, z + 0.06)) + d * 0.85, 0.12, 0.12, up=Z)
    K.box(G["Plaster"], Vector((x - 0.15, y + 0.1, zt + 0.006)), Vector((math.cos(0.14), math.sin(0.14), 0)), Vector((-math.sin(0.14), math.cos(0.14), 0)), Z, 0.6, 0.42, 0.004)
    K.box(G["Timber"], Vector((x - 0.5, y - 0.55, zt + 0.04)), Vector((math.cos(-0.2), math.sin(-0.2), 0)), Vector((math.sin(0.2), math.cos(0.2), 0)), Z, 0.2, 0.14, 0.04)
    K.lathe(G["Iron"], [(0, -0.3), (0.025, -0.3), (0.03, 0.0), (0.035, 0.3), (0, 0.3)], 8, (x + 0.2, y + 0.75, zt + 0.035), axis=(1, 0.25, 0), flat=False)
    lx, ly = x + 0.6, y - 0.45
    K.lathe(G["Iron"], [(0, zt), (0.09, zt), (0.09, zt + 0.03), (0, zt + 0.03)], 6, (lx, ly, 0))
    K.lathe(G["Glass"], [(0.07, zt + 0.03), (0.07, zt + 0.22)], 6, (lx, ly, 0), cap=True)
    K.lathe(G["Iron"], [(0, zt + 0.22), (0.1, zt + 0.22), (0.03, zt + 0.32), (0, zt + 0.32)], 6, (lx, ly, 0))
    for k in range(6):
        a = math.radians(k * 60 + 30)
        cx, cy = x + 2.2 * math.sin(a), y - 2.2 * math.cos(a)
        captain_chair(G, (cx, cy, z), facing=math.atan2(-(x - cx), (y - cy)))


@piece
def meeting_canopy(G, at=(0, 0, 0)):
    """The meeting canopy: four squared posts on stone pads, rope lashings, beams round the top, a sail sagging
    between them, a lantern hanging over the table (posts at +/-3.2 x +/-3.0 m, 3.2 m tall)."""
    x, y, z = at
    px, py, top = 3.2, 3.0, z + 3.2
    corners = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = x + sx * px, y + sy * py
            block(G["Dressed"], (cx - 0.25, cy - 0.25, z), (cx + 0.25, cy + 0.25, z + 0.22))
            K.beam(G["Timber"], Vector((cx, cy, z + 0.22)), Vector((cx, cy, top + 0.2)), 0.24, 0.24, up=X)
            for zz in (top - 0.45, top - 0.33, top - 0.21):
                K.torus(G["Cloth"], Vector((cx, cy, zz)), (0, 0, 1), 0.155, 0.035, 10, 5)
            corners.append(Vector((cx, cy, top + 0.12)))
    for (a, b) in ((0, 1), (2, 3), (0, 2), (1, 3)):
        K.beam(G["Timber"], corners[a] - Z * 0.1, corners[b] - Z * 0.1, 0.16, 0.2, up=Z)
    bm = G["Cloth"]
    n = 10
    grid = []
    for i in range(n + 1):
        row = []
        for j in range(n + 1):
            u, v = i / n, j / n
            px_ = x - px + 2 * px * u
            py_ = y - py + 2 * py * v
            sag = 0.7 * math.sin(math.pi * u) * math.sin(math.pi * v)
            row.append(bm.verts.new((px_, py_, top + 0.2 - sag)))
        grid.append(row)
    for i in range(n):
        for j in range(n):
            bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
            bm.faces.new((grid[i][j + 1], grid[i + 1][j + 1], grid[i + 1][j], grid[i][j])) if False else None
    K.tube(G["Cloth"], [Vector((x, y, top - 0.5)), Vector((x, y, top - 1.25))], 0.02, n=5)
    lz = top - 1.25
    K.lathe(G["Iron"], [(0, lz), (0.03, lz), (0.18, lz - 0.12), (0.15, lz - 0.15)], 6, (x, y, 0))
    K.lathe(G["Glass"], [(0.12, lz - 0.5), (0.14, lz - 0.15)], 6, (x, y, 0), cap=True)
    K.lathe(G["Iron"], [(0, lz - 0.56), (0.12, lz - 0.56), (0.13, lz - 0.5), (0, lz - 0.5)], 6, (x, y, 0))


SEAT_HEX = ["D55E00", "56B4E9", "F0E442", "009E73", "CC79A7", "EDE6D6"]


@piece
def meeting_canopy_v2(G, at=(0, 0, 0)):
    """The captains' meeting canopy, revised after review (v1 read as a flat rectangular shelter): the art pack's
    "Frame Awning" (prop reference #2) and the eye-level painting.
    - four heavy squared posts (0.26 m) on stone footings with an iron shoe, at the same places (+/-3.2 x +/-3.0 m);
    - a timber frame on top: two long beams and two cross beams halved over the posts with chamfered, projecting ends,
      a light ridge pole across the middle that carries the lantern; curved knee braces at every post, high enough to
      walk under (lowest point 2.45 m);
    - rope lashings round each post head (helical turns, not rings);
    - a heavy canvas thrown over the frame: it sags between the beams and the ridge, falls over the beams as a deep
      valance with real folds and a scalloped, hemmed edge, and is tied down at the corners with rope;
    - a ship's lantern hanging on a chain over the table (bottom at 2.3 m, clear of heads and of the view across the
      table), two more on iron brackets on the sea-side posts;
    - no pennants hanging off it (they blocked the seated view); the six-colour bunting is strung higher nearby.
    Table, chairs and the six named seats are untouched (they are separate pieces)."""
    x, y, z = at
    px, py = 3.2, 3.0
    top = z + 3.25                          # top of the long beams
    pw = 0.26
    corners = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            cx, cy = x + sx * px, y + sy * py
            # footing: a dressed stone with a chamfered top, an iron shoe round the post foot
            K.lathe(G["Dressed"], [(0, z), (0.36, z), (0.36, z + 0.2), (0.28, z + 0.3), (0, z + 0.3)], 4, (cx, cy, 0), phase=45)
            block(G["Iron"], (cx - pw / 2 - 0.015, cy - pw / 2 - 0.015, z + 0.3), (cx + pw / 2 + 0.015, cy + pw / 2 + 0.015, z + 0.55))
            K.beam(G["Timber"], Vector((cx, cy, z + 0.3)), Vector((cx, cy, top - 0.02)), pw, pw, up=X)
            corners.append((sx, sy, cx, cy))
            # rope lashing: a helix of turns round the post head
            turns, r0 = 5, pw * 0.86                  # clears the post corners (0.184) by the rope radius
            pts = [Vector((cx + r0 * math.cos(t), cy + r0 * math.sin(t), top - 0.62 + 0.3 * t / (2 * math.pi * turns)))
                   for t in [2 * math.pi * turns * k / (turns * 8) for k in range(turns * 8 + 1)]]
            K.tube(G["Cloth"], pts, 0.028, n=5)
    # long beams (along x) on top, cross beams (along y) below them, halved: ends project and are chamfered
    for sy in (-1, 1):
        yy = y + sy * py
        K.beam(G["Timber"], Vector((x - px - 0.3, yy, top - 0.13)), Vector((x + px + 0.3, yy, top - 0.13)), 0.24, 0.2, up=Z)
    for sx in (-1, 1):
        xx = x + sx * px
        K.beam(G["Timber"], Vector((xx, y - py - 0.25, top - 0.33)), Vector((xx, y + py + 0.25, top - 0.33)), 0.22, 0.18, up=Z)
    K.beam(G["Timber"], Vector((x, y - py - 0.1, top + 0.32)), Vector((x, y + py + 0.1, top + 0.32)), 0.14, 0.14, up=Z)  # ridge
    for sy in (-1, 1):                      # short king posts carry the ridge on the long beams
        K.beam(G["Timber"], Vector((x, y + sy * py, top - 0.03)), Vector((x, y + sy * py, top + 0.25)), 0.14, 0.14, up=X)
    # knee braces: curved timbers from each post up to the beams in both directions
    for sx, sy, cx, cy in corners:
        for d in (Vector((-sx, 0, 0)), Vector((0, -sy, 0))):
            zt = top - 0.23 if d.x else top - 0.42
            p0 = Vector((cx, cy, z + 2.45)) + d * (pw / 2)
            p2 = Vector((cx, cy, zt)) + d * 0.85
            mid = Vector((cx, cy, zt)) + d * 0.22 + Vector((0, 0, -0.18))
            path = [p0.lerp(mid, t) * (1 - t) + mid.lerp(p2, t) * t for t in [k / 8 for k in range(9)]]
            K.sweep(G["Timber"], path, K.chamfer_rect(0.14, 0.12), up=d.cross(Z))
    # the canvas: a grid over the frame. Inside: sags between the long beams (at +/-py) and the ridge (x = 0) along x,
    # and between front and back along y. Outside the beams it rolls over and falls as a valance with folds.
    bm = G["Cloth"]
    K.layers(bm)
    uvl = bm.loops.layers.uv.get("UVMap")
    OV = 0.9                                 # parameter length of the overhang: the roll over the beams + the fall
    REACH, drop = 0.48, 0.45                 # how far out it rolls (past the beam ends at 0.25-0.3); valance depth:
    #                                          the hem stays at 2.82 m, above a seated player's follow camera
    zc = top + 0.02

    def roll(e):
        """horizontal reach and fall (0..1) for an overhang parameter e (0 at the beam edge, 1 at the hem)."""
        if e <= 0.35:
            return REACH * math.sin(e / 0.35 * math.pi / 2), 0.0
        return REACH, smooth_((e - 0.35) / 0.65)

    def smooth_(t):
        t = max(0.0, min(1.0, t))
        return t * t * (3 - 2 * t)

    def surf(u, v):
        """u, v in -1..1; sin-mapped so the rows crowd at the edges, where the cloth rolls and falls."""
        X_ = math.copysign((px + OV) * math.sin(abs(u) * math.pi / 2), u)
        Y_ = math.copysign((py + OV) * math.sin(abs(v) * math.pi / 2), v)
        ax, ay = abs(X_), abs(Y_)
        fx = min(ax, px) / px
        if ax <= px and ay <= py:            # inside: high over the ridge and the long beams, sagging between
            ridge = 0.4 * (1 - fx) ** 1.5
            sag = 0.45 * math.sin(math.pi * fx) * math.cos(math.pi * ay / (2 * py))
            return Vector((x + X_, y + Y_, zc + ridge - sag))
        ex = max(0.0, ax - px) / OV
        ey = max(0.0, ay - py) / OV
        hx, fx_fall = roll(min(ex, 1.0))
        hy, fy_fall = roll(min(ey, 1.0))
        base = zc + (0.4 * (1 - fx) ** 1.5 if ex == 0.0 else 0.0)        # front and back edges carry the ridge over
        fall = max(fx_fall, fy_fall)
        along = Y_ if ex > ey else X_
        calm = 1 - smooth_(min(ex, ey) / 0.25)        # corners: no folds, an even hem (no saw-tooth)
        hem = drop * (1 + 0.06 * calm * math.sin(2 * math.pi * along / 0.9 + 0.7))
        fold = 0.045 * calm * math.sin(2 * math.pi * along / 0.42) * fall
        X2 = math.copysign(min(ax, px) + hx + (fold if ex > ey else 0.0), X_)
        Y2 = math.copysign(min(ay, py) + hy + (fold if ey >= ex else 0.0), Y_)
        return Vector((x + X2, y + Y2, base + 0.01 - hem * fall))

    nx, ny = 32, 30
    grid = [[bm.verts.new(surf(-1 + 2 * i / nx, -1 + 2 * j / ny)) for j in range(ny + 1)] for i in range(nx + 1)]
    cf = []
    for i in range(nx):
        for j in range(ny):
            f = bm.faces.new((grid[i][j], grid[i + 1][j], grid[i + 1][j + 1], grid[i][j + 1]))
            for lp, (a, b) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[uvl].uv = (grid[a][b].co.x - x, grid[a][b].co.y - y)
            cf.append(f)
    dup = bmesh.ops.duplicate(bm, geom=cf)
    bmesh.ops.reverse_faces(bm, faces=[g for g in dup["geom"] if isinstance(g, bmesh.types.BMFace)])    # corner ties: a rope from each cloth corner down to its post
    for sx, sy, cx, cy in corners:
        c = surf(sx, sy)
        K.tube(G["Cloth"], [c, Vector((cx + sx * 0.16, cy + sy * 0.16, top - 0.7))], 0.022, n=6)
    # the hanging lantern over the table, on a chain from the ridge
    lz = z + 2.95
    for k in range(6):
        zc_ = top + 0.22 - k * 0.09
        K.torus(G["Iron"], Vector((x, y, zc_)), (1, 0, 0) if k % 2 else (0, 1, 0), 0.03, 0.007, 8, 5)
    hang = Vector((x, y, top + 0.22 - 6 * 0.09))
    _hanging_lantern(G, hang, 0.72)
    # two bracket lanterns on the sea-side posts (-Y), facing out over the plaza
    for sx in (-1, 1):
        cx, cy = x + sx * px, y - py
        a = Vector((cx, cy - pw / 2, z + 2.35))
        K.tube(G["Iron"], [a, a + Vector((0, -0.25, 0.1)), a + Vector((0, -0.42, 0.06)), a + Vector((0, -0.46, -0.02))], 0.018, n=6)
        K.tube(G["Iron"], [a + Vector((0, 0, -0.32)), a + Vector((0, -0.2, -0.12)), a + Vector((0, -0.3, 0.05))], 0.012, n=6)
        _hanging_lantern(G, a + Vector((0, -0.46, -0.04)), 0.5)
    # six pennants in the captain colours along the front beam (one per seat), on a rope
    # (no pennants on the canopy: hanging below the hem they cut across the seated players' view of the table;
    # the six-colour bunting is its own prop, strung higher in the harbor)


def bm_flag(bm, p, w, h):
    K.layers(bm)
    a = bm.verts.new(p + Vector((-w / 2, 0, 0)))
    b = bm.verts.new(p + Vector((w / 2, 0, 0)))
    c = bm.verts.new(p + Vector((0, 0.01, -h)))
    f1 = bm.faces.new((a, b, c))
    a2, b2, c2 = (bm.verts.new(v.co) for v in (a, b, c))      # the back face needs its own vertices
    f2 = bm.faces.new((c2, b2, a2))
    return a, b, c


def _hanging_lantern(G, top_pt, s=0.7):
    """A ship's lantern (the Brass Lantern's shape, simplified) hanging from top_pt; s = height in metres."""
    x, y, z = top_pt
    k = s / 1.0
    K.torus(G["Iron"], Vector((x, y, z - 0.04 * k)), (0, 1, 0), 0.04 * k, 0.008, 10, 5)
    prof_top = [(0, z - 0.08 * k), (0.06 * k, z - 0.08 * k), (0.07 * k, z - 0.16 * k), (0.12 * k, z - 0.2 * k),
                (0.2 * k, z - 0.3 * k), (0.2 * k, z - 0.33 * k)]
    K.lathe(G["Brass"], prof_top, 6, (x, y, 0))
    K.lathe(G["Glass"], [(0.17 * k, z - 0.33 * k), (0.17 * k, z - 0.8 * k)], 6, (x, y, 0), cap=True)
    for cx, cy in [(math.cos(math.radians(30 + 60 * i)), math.sin(math.radians(30 + 60 * i))) for i in range(6)]:
        r = 0.19 * k
        K.beam(G["Brass"], Vector((x + cx * r, y + cy * r, z - 0.8 * k)), Vector((x + cx * r, y + cy * r, z - 0.33 * k)), 0.025 * k, 0.025 * k, up=Vector((cx, cy, 0)))
    K.lathe(G["Brass"], [(0, z - 0.92 * k), (0.15 * k, z - 0.92 * k), (0.2 * k, z - 0.86 * k), (0.2 * k, z - 0.8 * k), (0, z - 0.8 * k)], 6, (x, y, 0))


@piece
def chandler_stall(G, at=(0, 0, 0)):
    """The Chandler's supply stall (its counter is the shop's interaction point): four posts, a planked counter with
    a front panel, shelves behind with rope and folded sailcloth, a sloped canvas roof with a scalloped valance, a
    hanging sign with a lantern on a bracket, paint pots, an oar."""
    x, y, z = at
    W, D, H = 3.2, 1.8, 2.5
    for sx in (-1, 1):
        for sy, hh in ((-1, H), (1, H + 0.45)):
            K.beam(G["Timber"], Vector((x + sx * W / 2, y + sy * D / 2, z)), Vector((x + sx * W / 2, y + sy * D / 2, z + hh)), 0.14, 0.14, up=X)
    block(G["Timber"], (x - W / 2, y - D / 2 - 0.05, z), (x + W / 2, y - D / 2 + 0.55, z + 0.95))
    block(G["Timber"], (x - W / 2 - 0.08, y - D / 2 - 0.12, z + 0.95), (x + W / 2 + 0.08, y - D / 2 + 0.6, z + 1.02))
    for k in range(1, 6):
        xx = x - W / 2 + W * k / 6
        block(G["Timber"], (xx - 0.006, y - D / 2 - 0.06, z + 0.06), (xx + 0.006, y - D / 2 - 0.05, z + 0.9))
    block(G["Timber"], (x - W / 2, y + D / 2 - 0.06, z), (x + W / 2, y + D / 2 + 0.02, z + H + 0.4))
    for zz in (0.6, 1.25, 1.85):
        block(G["Timber"], (x - W / 2 + 0.08, y + D / 2 - 0.5, z + zz - 0.04), (x + W / 2 - 0.08, y + D / 2 - 0.06, z + zz))
    rope_coil(G, (x - 0.9, y + D / 2 - 0.28, z + 1.25), 0.06, 0.2, 2, 0.025)
    rope_coil(G, (x - 0.4, y + D / 2 - 0.28, z + 1.25), 0.06, 0.2, 3, 0.025)
    for k in range(3):
        block(G["Cloth"], (x + 0.2, y + D / 2 - 0.45, z + 1.85 + k * 0.09), (x + 1.2, y + D / 2 - 0.12, z + 1.85 + k * 0.09 + 0.08))
    for k, dx in enumerate((-0.9, -0.6, -0.3)):
        K.lathe(G["Clay"], [(0, z + 1.02), (0.09, z + 1.02), (0.09, z + 1.2), (0, z + 1.2)], 8, (x + dx, y - D / 2 + 0.2, 0), flat=False)
    prism(G["Cloth"], [(y - D / 2 - 0.35, z + H - 0.1), (y + D / 2 + 0.1, z + H + 0.55), (y + D / 2 + 0.1, z + H + 0.52), (y - D / 2 - 0.35, z + H - 0.13)],
          Y, Z, X, x - W / 2 - 0.15, x + W / 2 + 0.15)
    for k in range(8):                                    # scalloped valance
        xx = x - W / 2 - 0.15 + (W + 0.3) * (k + 0.5) / 8
        prism(G["Cloth"], [(xx - (W + 0.3) / 16, z + H - 0.1), (xx + (W + 0.3) / 16, z + H - 0.1), (xx, z + H - 0.32)], X, Z, Y,
              y - D / 2 - 0.36, y - D / 2 - 0.34)
    sx = x - W / 2 - 0.1
    K.beam(G["Iron"], Vector((sx, y - D / 2, z + H - 0.2)), Vector((sx - 0.75, y - D / 2, z + H - 0.2)), 0.04, 0.04, up=Z)
    block(G["Timber"], (sx - 0.7, y - D / 2 - 0.03, z + H - 0.95), (sx - 0.15, y - D / 2 + 0.03, z + H - 0.35))
    K.tube(G["Timber"], [Vector((x + W / 2 + 0.2, y - D / 2 - 0.2, z)), Vector((x + W / 2 + 0.05, y - D / 2 + 0.05, z + 1.9))], 0.025, n=6)
    barrel(G, 0.8, 0.28, (x + W / 2 + 0.55, y, z))
    crate_at(G, (x - W / 2 - 0.5, y - 0.2, z), (0.6, 0.6, 0.55), 0.2)


@piece
def fish_stall(G, at=(0, 0, 0)):
    """Fish market table: a trestle table with two angled ice trays, crates of baskets underneath, four posts with a
    striped awning (stripes as alternating raised strips)."""
    x, y, z = at
    W, D = 2.6, 1.1
    for sx in (-1, 1):
        for sy in (-1, 1):
            K.beam(G["Timber"], Vector((x + sx * (W / 2), y + sy * D / 2, z)), Vector((x + sx * (W / 2), y + sy * D / 2, z + 2.3)), 0.1, 0.1, up=X)
    block(G["Timber"], (x - W / 2, y - D / 2, z + 0.82), (x + W / 2, y + D / 2, z + 0.88))
    for s in (-1, 1):
        prism(G["Timber"], [(y - D / 2 + 0.05, z + 0.88), (y + 0.05, z + 1.1), (y + 0.05, z + 1.14), (y - D / 2 + 0.05, z + 0.94)], Y, Z, X,
              x + (0.03 if s > 0 else -W / 2 + 0.05), x + (W / 2 - 0.05 if s > 0 else -0.03))
        for k in range(5):
            xx = x + s * (0.25 + k * 0.22)
            K.lathe(G["Plaster"], [(0, -0.2), (0.04, -0.15), (0.05, 0.05), (0.02, 0.2), (0, 0.22)], 6, (xx, y - 0.2, z + 1.01), axis=(0, 1, 0.45), flat=False)
    block(G["Timber"], (x - W / 2 + 0.05, y - D / 2, z + 0.15), (x + W / 2 - 0.05, y + D / 2, z + 0.2))
    for k in range(3):
        K.lathe(G["Timber"], [(0, 0), (0.18, 0), (0.24, 0.3), (0.22, 0.31), (0, 0.31)], 10, (x - 0.8 + k * 0.8, y, z + 0.2), flat=False)
    for k in range(10):
        xx = x - W / 2 - 0.1 + (W + 0.2) * k / 10
        thick = 0.03 if k % 2 == 0 else 0.02
        prism(G["Cloth"], [(y - D / 2 - 0.3, z + 2.15), (y + D / 2 + 0.1, z + 2.55), (y + D / 2 + 0.1, z + 2.55 - thick), (y - D / 2 - 0.3, z + 2.15 - thick)],
              Y, Z, X, xx, xx + (W + 0.2) / 10)


@piece
def dinghy(G, at=(0, 0, 0), L=3.8, B=1.35):
    """A clinker rowing dinghy lofted from sections: hull with a sheer, a transom, gunwale rails, three thwarts,
    two oars."""
    x, y, z = at
    bm = G["Timber"]
    n, m = 14, 7
    rings = []
    for i in range(n + 1):
        t = i / n
        yy = -L / 2 + L * t
        half = B / 2 * (math.sin(math.pi * min(1.0, t * 1.05)) ** 0.6) * (1 - 0.15 * t) + (0.38 if t > 0.98 else 0)
        half = max(half, 0.02) if t < 0.99 else B / 2 * 0.62
        depth = 0.55 - 0.12 * math.sin(math.pi * t)
        sheer = 0.12 * (2 * t - 1) ** 2
        ring = []
        for j in range(m + 1):
            a = math.pi * j / m
            xx = -half * math.cos(a)
            zz = sheer - depth * math.sin(a) ** 0.8
            ring.append(bm.verts.new((x + xx, y + yy, z + 0.55 + zz)))
        rings.append(ring)
    for i in range(n):
        for j in range(m):
            bm.faces.new((rings[i][j], rings[i][j + 1], rings[i + 1][j + 1], rings[i + 1][j]))
    bm.faces.new(rings[-1])
    for s in (-1, 0):
        pts = [r[0 if s == -1 else m].co.copy() + Vector((0, 0, 0.02)) for r in rings]
        K.tube(bm, pts, 0.03, n=5)
    for k in (0.3, 0.55, 0.8):
        i = int(k * n)
        a, b = rings[i][1].co, rings[i][m - 1].co
        block(bm, (min(a.x, b.x) + 0.02, y - L / 2 + L * k - 0.1, z + 0.45), (max(a.x, b.x) - 0.02, y - L / 2 + L * k + 0.1, z + 0.49))
    for s in (-1, 1):
        K.tube(bm, [Vector((x + s * 0.2, y - 0.6, z + 0.5)), Vector((x + s * 0.35, y + 1.1, z + 0.5))], 0.022, n=5)


@piece
def basket(G, at=(0, 0, 0)):
    x, y, z = at
    K.lathe(G["Timber"], [(0, z), (0.2, z), (0.28, z + 0.28), (0.3, z + 0.3), (0.27, z + 0.3), (0.25, z + 0.27), (0, z + 0.27)], 12, (x, y, 0), flat=False)
    for t in (0.1, 0.2):
        K.lathe(G["Timber"], [(0.22 + t * 0.25, z + t + 0.0), (0.23 + t * 0.25, z + t + 0.0), (0.23 + t * 0.25, z + t + 0.02), (0.22 + t * 0.25, z + t + 0.02)], 12, (x, y, 0), flat=False, loop=True)
    for s in (-1, 1):
        K.tube(G["Timber"], [Vector((x + s * 0.27, y - 0.08, z + 0.3)), Vector((x + s * 0.33, y, z + 0.38)), Vector((x + s * 0.27, y + 0.08, z + 0.3))], 0.015, n=5)


@piece
def spawn_rose(G, at=(0, 0, 0)):
    """The spawn mark: a brass compass rose set flush into a ring of dressed stone."""
    x, y, z = at
    K.lathe(G["Dressed"], [(0, z), (1.3, z), (1.3, z + 0.02), (0, z + 0.02)], 32, (x, y, 0), flat=False)
    K.lathe(G["Iron"], [(1.05, z + 0.02), (1.12, z + 0.02), (1.12, z + 0.03), (1.05, z + 0.03)], 32, (x, y, 0), flat=False, loop=True)
    for k in range(8):
        a = math.pi / 4 * k
        L = 1.0 if k % 2 == 0 else 0.6
        d = Vector((math.cos(a), math.sin(a), 0))
        t = Vector((-d.y, d.x, 0))
        pts = [Vector((x, y, 0)) + d * L, Vector((x, y, 0)) + t * 0.12, Vector((x, y, 0)) - t * 0.12]
        prism(G["Iron"], [(p.x, p.y) for p in pts], X, Y, Z, z + 0.02, z + 0.035)


@piece
def bunting(G, at=(0, 0, 0), L=6.0):
    """Rope bunting with six flags (the captain colours later)."""
    x, y, z = at
    pts = [Vector((x - L / 2 + L * i / 16, y, z - 0.5 * math.sin(math.pi * i / 16))) for i in range(17)]
    K.tube(G["Cloth"], pts, 0.012, n=4)
    for k in range(6):
        t = (k + 1) / 7
        p = Vector((x - L / 2 + L * t, y, z - 0.5 * math.sin(math.pi * t)))
        prism(G["Plaster"], [(p.x - 0.18, p.z - 0.01), (p.x + 0.18, p.z - 0.01), (p.x + 0.16, p.z - 0.52), (p.x - 0.16, p.z - 0.5)], X, Z, Y, y - 0.005, y + 0.005)


@piece
def iron_bollard(G, at=(0, 0, 0)):
    bollard(G, at)


def build_all():
    H.clear_scene()
    facts = {}
    objs = []
    for name, fn in PIECES.items():
        G = K.Geo()
        fn(G)
        parts = G.build(name)
        ob = K.join("Kit_" + name, parts)
        facts[name] = {"triangles": K.triangles(ob)}
        lo = Vector([min(v.co[i] for v in ob.data.vertices) for i in range(3)])
        hi = Vector([max(v.co[i] for v in ob.data.vertices) for i in range(3)])
        facts[name]["size_m"] = [round(v, 2) for v in hi - lo]
        objs.append(ob)
    H.save(os.path.join(H.HERE, "harbor_kit.blend"), objs, {"pieces": facts, "water_m": WATER,
                                                             "note": "quay pieces: origin on the top front edge"})


if __name__ == "__main__":
    build_all()
