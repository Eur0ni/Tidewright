"""Board island kit v3 (4 Dec, Q14): the settlement pieces in the spawn harbor's palette, with variety, and the
approved board pine. Studs. Used by build_board_v3.py through the hooks in dressing.py; islandkit.py (v2) is unchanged.

Why: the Q7/Q8 review notes say house variety is low at board scale and the clay colours make grass, rock and roofs
close in value. At the board's closest camera a house is about 20 pixels tall, so what reads is the footprint, the
height, the roof shape and the colour, not detail.
- Houses: four types from the same placement (cottage, house, tall townhouse, house with a lower wing), walls in
  limewash, cream or dressed stone, roofs mostly slate with some weathered red tile (as the harbor), a chimney, the
  windows and door on the front as dark insets (about 50-70 triangles).
- Stores: timber-clad with a slate roof and a dark cart door at the gable.
- The lighthouse and the tower keep their v2 shapes (materials only).
- Pines: vegetation/pines2 LOD2 (approved for the board in Q13: about 100 triangles, a few soft masses on a trunk),
  built as one object per island so its soft foliage normals survive (the island mesh is joined through bmesh).
The type and colour of a house come from its position (a hash), so the layout's random draws, and therefore every
island's layout, stay exactly as in board v2.
"""
import math, os, sys
import bmesh
import islandkit as I
from islandkit import K, X, Y, Z
from mathutils import Vector

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "vegetation"))
import pines2 as P2

for m, c in (("WallCream", (0.85, 0.78, 0.62, 1)), ("WallStone", (0.58, 0.55, 0.50, 1)), ("RoofTile", (0.52, 0.30, 0.22, 1)),
             ("Window", (0.10, 0.11, 0.12, 1))):
    if m not in K.MATS:
        K.MATS.append(m)
        K.CLAY[m] = c


def _hash(at, salt=0):
    x, y = at[0], at[1]
    return int(abs(math.sin(x * 12.9898 + y * 78.233 + salt * 37.719) * 43758.5453)) % 1000


# footprints placed on the current island (build_board_v3 empties it per island): a bigger type (cottage, wing)
# falls back to the plain house when it would touch a neighbour
PLACED = []
FALLBACKS = [0]


def _corners(c, yaw, hw, hd):
    co, si = math.cos(yaw), math.sin(yaw)
    return [Vector((c.x + co * x - si * y, c.y + si * x + co * y, 0)) for x, y in ((-hw, -hd), (hw, -hd), (hw, hd), (-hw, hd))]


def _overlap(a, b):
    """Two footprints (corner lists) overlap: no separating axis among their edge normals."""
    for poly in (a, b):
        for i in range(4):
            e = poly[(i + 1) % 4] - poly[i]
            n = Vector((-e.y, e.x, 0))
            pa = [n.dot(p) for p in a]
            pb = [n.dot(p) for p in b]
            if max(pa) < min(pb) or max(pb) < min(pa):
                return False
    return True


def _fits(fp):
    return not any(_overlap(fp, q) for q in PLACED)


def _gable(G, mat, o, R, w, d, wall, roof, over=0.15, eave=0.25):
    pts = [(-d / 2 - eave, wall - 0.1), (d / 2 + eave, wall - 0.1), (0, wall + roof)]
    bm = G[mat]
    v0 = [bm.verts.new(o + R @ Vector((-w / 2 - over, p, q))) for p, q in pts]
    v1 = [bm.verts.new(o + R @ Vector((w / 2 + over, p, q))) for p, q in pts]
    fs = [bm.faces.new(v0), bm.faces.new(list(reversed(v1)))]
    for i in range(3):
        j = (i + 1) % 3
        fs.append(bm.faces.new((v0[i], v0[j], v1[j], v1[i])))
    bmesh.ops.recalc_face_normals(bm, faces=fs)


def _inset(G, o, R, cx, cz, hw, hh, d):
    """A dark window or door just proud of the front wall (local y = -d/2), facing the water."""
    bm = G["Window"]
    y = -d / 2 - 0.03
    vs = [bm.verts.new(o + R @ Vector((cx + sx * hw, y, cz + sz * hh))) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    bm.faces.new(vs)


def house(G, at, yaw, w=3.0, d=2.4, wall=2.2, roof=1.4, chimney=True):
    """A board house of one of four types (from its position), in the harbor palette."""
    h = _hash(at)
    R = I._rot3(yaw)
    o = Vector(at)
    kind = ("cottage", "house", "house", "townhouse", "wing")[h % 5]
    wall_m = ("Plaster", "Plaster", "WallCream", "WallStone")[(h // 5) % 4]
    roof_m = "RoofTile" if (h // 20) % 10 < 3 else "Roof"
    w0, d0, wall0, roof0 = w, d, wall, roof
    if kind == "cottage":                              # low and long, the ridge along it
        w, wall, roof = w * 1.2, wall * 0.78, roof * 0.95
    elif kind == "townhouse":                          # narrow and tall, a steep roof
        w, d, wall, roof = w * 0.78, d * 1.08, wall * 1.35, roof * 1.15
    m = 0.35                                           # eaves and a little gap
    if kind == "wing":
        s_ = 1 if h % 2 else -1
        fp = _corners(o + R @ Vector((s_ * 0.75, 0.0, 0)), yaw, w / 2 + 0.75 + m, d / 2 + m)
    else:
        fp = _corners(o, yaw, w / 2 + m, d / 2 + m)
    if kind in ("cottage", "wing") and not _fits(fp):
        kind, w, d, wall, roof = "house", w0, d0, wall0, roof0
        fp = _corners(o, yaw, w / 2 + m, d / 2 + m)
        FALLBACKS[0] += 1
    PLACED.append(fp)
    K.box(G[wall_m], o + Z * (wall / 2 - 0.3), R @ X, R @ Y, Z, w / 2, d / 2, wall / 2 + 0.3)
    _gable(G, roof_m, o, R, w, d, wall, roof)
    if kind == "wing":                                 # a lower wing at one end, its ridge across
        s = 1 if h % 2 else -1
        wo = o + R @ Vector((s * (w / 2 + 0.75), 0.35, 0))
        ww, wd, wh = 1.5, d * 0.8, wall * 0.72
        K.box(G[wall_m], wo + Z * (wh / 2 - 0.6), R @ X, R @ Y, Z, ww / 2, wd / 2, wh / 2 + 0.6)   # deeper: the ground may fall
        _gable(G, roof_m, wo, I._rot3(yaw + math.pi / 2), wd, ww, wh, roof * 0.7, 0.1, 0.15)
    # the front (local -y faces the water): a door, a window beside it, an upper row when the walls are tall
    _inset(G, o, R, 0.0 if kind == "townhouse" else -w * 0.2, 0.42, 0.22, 0.42, d)
    if kind != "townhouse":
        _inset(G, o, R, w * 0.22, 1.05, 0.2, 0.22, d)
    rows = [1.45, wall - 0.6] if kind == "townhouse" else ([wall - 0.65] if wall > 2.2 else [])
    for zc in rows:
        for cx in ([0.0] if kind == "townhouse" else [-w * 0.25, w * 0.25]):
            _inset(G, o, R, cx, zc, 0.2, 0.22, d)
    if chimney:
        c = o + R @ Vector(((w / 2 - 0.45) * (1 if h % 3 else -1), 0.25, 0))
        K.box(G["Stone"], c + Z * (wall + roof * 0.7), R @ X, R @ Y, Z, 0.25, 0.25, roof * 0.55)


def store(G, at, yaw, w=5.0, d=3.4):
    """A long timber-clad store, a slate roof, a dark cart door on the side that faces the water."""
    R = I._rot3(yaw)
    o = Vector(at)
    wall, roof = 2.6, 1.6
    K.box(G["Timber"], o + Z * (wall / 2 - 0.3), R @ X, R @ Y, Z, w / 2, d / 2, wall / 2 + 0.3)
    _gable(G, "Roof", o, R, w, d, wall, roof)
    _inset(G, o, R, 0.0, 0.8, 0.75, 0.8, d)           # the cart door on the front, facing the water
    PLACED.append(_corners(o, yaw, w / 2 + 0.35, d / 2 + 0.35))


class Pines:
    """The approved board pine (pines2 LOD2) for one island, collected in world space and built as one object."""

    def __init__(self, centre):
        self.centre = Vector(centre)
        self.todo = []
        self.n = 0
        self.cleared = 0
        self.dropped = 0

    def add(self, at, height, kind, seed, wind):
        self.todo.append((Vector(at), height, kind, seed, wind))  # built at the end: a fort placed earlier can clear it
        self.n += 1

    def build(self, name, coll, keep_out=None, height=None):
        """keep_out = (x, y, radius) in island coordinates: a tree whose trunk stands inside it (inside a fort's walls)
        moves out along its own direction to just past the radius, on the ground there (height(x, y)); one in the water
        is dropped. (A pine stood in the C3 fort courtyard in the Q14 preview; the first fix deleted every tree within
        9 studs, which stripped the reef R5 bare: moving them keeps the groves.)"""
        import bpy
        self.M = P2.Mesh()
        for at, height_t, kind, seed, wind in self.todo:
            if keep_out:
                c = Vector((keep_out[0], keep_out[1], 0.0))
                d = Vector((at.x, at.y, 0.0)) - c
                if d.length < keep_out[2]:
                    d = d.normalized() if d.length > 1e-3 else Vector((1.0, 0.0, 0.0))
                    p = c + d * (keep_out[2] + 1.0)
                    z = height(p.x, p.y) if height else at.z
                    self.cleared += 1
                    if z < 0.8:
                        self.dropped += 1
                        continue
                    at = Vector((p.x, p.y, z - 0.2))
            self.M.extend(P2.pine(kind, height_t, seed, "lod2", wind=wind, at=at + self.centre, heading=seed * 0.37))
        self.n -= self.dropped
        mats = [bpy.data.materials.get(n) or bpy.data.materials.new(n) for n in ("Trunk", "Pine", "Pine")]
        return self.M.build(name, mats, coll)
