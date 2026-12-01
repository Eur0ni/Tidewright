"""Ambient sperm whale, Stage A: geometry only (no materials, no rig yet).

Builds one clean quad mesh from measured cross-sections (a loft along the body), saves ambient_whale.blend, then
renders untextured clay views for the geometry review. Separate from the carved Whale figurehead.

  blender -b --factory-startup --python build_whale.py -- <dir>        (writes <dir>/ambient_whale.blend + renders/)

Frame (like the ship): head toward -Y, up +Z, metres, the whale's left side is +X. Origin on the body's centre line
6.5 m behind the snout (about the centre of mass), so the animation can pitch and roll round it.
An adult male: 16 m long, flukes 4.6 m across.
"""
import bpy, bmesh, math, os, sys, json
from mathutils import Vector, Matrix

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DIR = os.path.abspath(ARGS[0] if ARGS else os.path.dirname(os.path.abspath(__file__)))
os.makedirs(os.path.join(DIR, "renders"), exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
ORIGIN_D = 6.5  # metres behind the snout


def Y(d):
    return d - ORIGIN_D


# ------------------------------------------------------------------ smooth interpolation (monotone cubic, no bumps)
def pchip(xs, ys):
    n = len(xs)
    h = [xs[i + 1] - xs[i] for i in range(n - 1)]
    s = [(ys[i + 1] - ys[i]) / h[i] for i in range(n - 1)]
    m = [0.0] * n
    m[0], m[-1] = s[0], s[-1]
    for i in range(1, n - 1):
        if s[i - 1] * s[i] <= 0:
            m[i] = 0.0
        else:
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            m[i] = (w1 + w2) / (w1 / s[i - 1] + w2 / s[i])

    def f(x):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        i = max(k for k in range(n - 1) if xs[k] <= x)
        t = (x - xs[i]) / h[i]
        t2, t3 = t * t, t * t * t
        return ((2 * t3 - 3 * t2 + 1) * ys[i] + (t3 - 2 * t2 + t) * h[i] * m[i]
                + (-2 * t3 + 3 * t2) * ys[i + 1] + (t3 - t2) * h[i] * m[i + 1])
    return f


def table(rows):
    cols = list(zip(*rows))
    return [pchip(list(cols[0]), list(c)) for c in cols[1:]]


def sgnpow(v, p):
    return math.copysign(abs(v) ** p, v)


# ------------------------------------------------------------------ body: side profile and plan, metres from the snout
# d, half width, top, bottom, squareness (2 = ellipse, 3 = boxy). The head (to ~4.8 m) is a tall, boxy block with a
# level top and a blunt front face; the body is round; the tail stock is deep and narrow.
BODY = [
    (0.00, 0.42, 1.22, -0.55, 2.6),
    (0.10, 0.84, 1.52, -0.95, 2.9),
    (0.35, 1.04, 1.65, -1.12, 3.1),
    (0.90, 1.15, 1.70, -1.27, 3.1),
    (2.00, 1.25, 1.72, -1.42, 3.0),
    (3.00, 1.31, 1.72, -1.52, 2.85),
    (4.00, 1.39, 1.70, -1.58, 2.6),
    (4.80, 1.46, 1.63, -1.60, 2.35),
    (5.60, 1.52, 1.58, -1.62, 2.2),
    (6.60, 1.55, 1.55, -1.62, 2.1),
    (7.60, 1.54, 1.54, -1.60, 2.05),
    (8.60, 1.47, 1.50, -1.52, 2.0),
    (9.60, 1.32, 1.44, -1.40, 2.0),
    (10.60, 1.08, 1.34, -1.25, 2.0),
    (11.60, 0.80, 1.18, -1.07, 2.0),
    (12.60, 0.50, 0.98, -0.88, 2.0),   # the tail stock: deep and narrow right up to the flukes
    (13.40, 0.32, 0.74, -0.70, 2.0),
    (14.10, 0.20, 0.48, -0.46, 2.0),
    (14.50, 0.15, 0.30, -0.28, 2.0),
]
bw, btop, bbot, bsq = table(BODY)

# the low dorsal hump about two thirds back, then the "knuckles" along the tail stock's ridge (d, height, length)
RIDGE = [(10.00, 0.22, 2.20), (11.25, 0.070, 0.70), (11.85, 0.060, 0.65), (12.40, 0.050, 0.60), (12.90, 0.040, 0.55),
         (13.35, 0.030, 0.50)]
KEEL = (11.9, 14.3, 0.12)  # a keel under the tail stock: from, to, depth


def bump(d, centre, length):
    x = (d - centre) / (length / 2)
    return 0.0 if abs(x) >= 1 else (1 - x * x) ** 2


def ridge_at(d):
    return sum(hgt * bump(d, c, ln) for c, hgt, ln in RIDGE)


def keel_at(d):
    a, b, depth = KEEL
    if d <= a or d >= b:
        return 0.0
    t = (d - a) / (b - a)
    return depth * math.sin(math.pi * t) ** 0.7


SEG = 24  # vertices round the body; one sits on the top line and one on the bottom line (for the ridge and keel)
# denser along the ridge, with a ring on each knuckle's peak (11.25, 11.85, 12.40, 12.90, 13.35)
STATIONS = [0.0, 0.04, 0.10, 0.20, 0.35, 0.60, 0.90, 1.40, 2.00, 2.70, 3.40, 4.10, 4.80, 5.50, 6.30, 7.10, 7.90, 8.70,
            9.20, 9.60, 10.00, 10.40, 10.80, 11.05, 11.25, 11.55, 11.85, 12.15, 12.40, 12.65, 12.90, 13.10, 13.35,
            13.60, 13.85, 14.10, 14.30, 14.50]


def body_ring(d):
    w, top, bot, n = bw(d), btop(d), bbot(d), bsq(d)
    zc, h = (top + bot) / 2, (top - bot) / 2
    pts = []
    for k in range(SEG):
        th = math.pi / 2 + 2 * math.pi * k / SEG
        c, s = math.cos(th), math.sin(th)
        x = w * sgnpow(c, 2 / n)
        z = zc + h * sgnpow(s, 2 / n)
        # ridge on top (within ~35 deg of the top line), keel underneath (within ~25 deg)
        up = max(0.0, 1 - (abs(math.atan2(c, s)) / math.radians(35)) ** 2)
        dn = max(0.0, 1 - (abs(math.atan2(c, -s)) / math.radians(25)) ** 2)
        z += ridge_at(d) * up ** 1.5 - keel_at(d) * dn ** 1.5
        pts.append(Vector((x, Y(d), z)))
    return pts


def loft(bm, rings, cap_start=None, cap_end=None):
    """Quads between equal rings; optional single-vertex caps (triangle fans) at the ends."""
    vr = [[bm.verts.new(p) for p in r] for r in rings]
    n = len(rings[0])
    for a, b in zip(vr, vr[1:]):
        for k in range(n):
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    if cap_start is not None:
        tip = bm.verts.new(cap_start)
        for k in range(n):
            bm.faces.new((tip, vr[0][(k + 1) % n], vr[0][k]))
    if cap_end is not None:
        tip = bm.verts.new(cap_end)
        for k in range(n):
            bm.faces.new((tip, vr[-1][k], vr[-1][(k + 1) % n]))
    return vr


def make_object(name, bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = True
    return ob


# ------------------------------------------------------------------ body
bm = bmesh.new()
rings = [body_ring(d) for d in STATIONS]
front_mid = (btop(0) + bbot(0)) / 2
loft(bm, rings, cap_start=Vector((0, Y(-0.05), front_mid + 0.25)), cap_end=Vector((0, Y(14.62), 0)))
body = make_object("Body", bm)

# ------------------------------------------------------------------ lower jaw: long, narrow, underslung
JAW = [  # d, half width, top, bottom
    (0.85, 0.09, -1.12, -1.30),
    (1.20, 0.16, -1.18, -1.46),
    (2.00, 0.24, -1.30, -1.62),
    (3.00, 0.30, -1.38, -1.72),
    (4.00, 0.35, -1.45, -1.76),
    (4.70, 0.37, -1.48, -1.72),
    (5.20, 0.30, -1.46, -1.58),
]
jw, jtop, jbot = table(JAW)
JSEG = 12
bm = bmesh.new()
jrings = []
for d in [0.85, 0.95, 1.2, 1.6, 2.0, 2.5, 3.0, 3.5, 4.0, 4.4, 4.7, 5.0, 5.2]:
    w, top, bot = jw(d), jtop(d), jbot(d)
    zc, h = (top + bot) / 2, (top - bot) / 2
    jrings.append([Vector((w * sgnpow(math.cos(t), 2 / 2.3), Y(d), zc + h * sgnpow(math.sin(t), 2 / 2.3)))
                   for t in (math.pi / 2 + 2 * math.pi * k / JSEG for k in range(JSEG))])
loft(bm, jrings, cap_start=Vector((0, Y(0.78), -1.22)), cap_end=Vector((0, Y(5.28), -1.52)))
jaw = make_object("Jaw", bm)


# ------------------------------------------------------------------ pectoral fins: small paddles, low behind the jaw
def fin(side):
    """side = +1 (left, +X) or -1 (right). Root just inside the body, pointing out, back and down."""
    root_d = 5.45
    root = Vector((side * (bw(root_d) - 0.22), Y(root_d), -0.80))
    length_dir = Vector((side * 1.0, 0.80, -0.90)).normalized()  # held down and back, close to the body
    chord_dir = (Vector((0, 1, 0)) - length_dir * length_dir.y).normalized()  # back along the body
    thick_dir = length_dir.cross(chord_dir).normalized() * side
    LEN, C0, T0 = 1.50, 0.82, 0.17  # short, broad paddles
    us = [0.0, 0.12, 0.25, 0.4, 0.55, 0.7, 0.82, 0.92, 0.97]
    xs = [0.05, 0.2, 0.42, 0.65, 0.85]
    rings = []
    for u in us:
        c = C0 * math.sqrt(max(0.0, 1 - u ** 2.4)) * (1 - 0.12 * u)
        t = T0 * (1 - 0.72 * u)
        le = -C0 * 0.45 + 0.10 * u  # leading edge nearly straight
        centre = root + length_dir * (u * LEN)
        ring = [centre + chord_dir * le]
        for x in xs:  # upper surface front to back
            ring.append(centre + chord_dir * (le + x * c) + thick_dir * (t / 2) * 2.0 * math.sqrt(x) * (1 - x) ** 0.9)
        ring.append(centre + chord_dir * (le + c))
        for x in reversed(xs):  # lower surface back to front
            ring.append(centre + chord_dir * (le + x * c) - thick_dir * (t / 2) * 2.0 * math.sqrt(x) * (1 - x) ** 0.9)
        rings.append(ring)
    tip = root + length_dir * LEN + chord_dir * (-C0 * 0.45 + 0.1 + 0.04)
    bm = bmesh.new()
    loft(bm, rings, cap_end=tip, cap_start=root + chord_dir * (-C0 * 0.45 + C0 * 0.45))
    return make_object("Fin_L" if side > 0 else "Fin_R", bm)


fin_l, fin_r = fin(1), fin(-1)

# ------------------------------------------------------------------ flukes: horizontal, swept, notched, ~4.6 m across
HALF_SPAN = 2.30
FLUKE = [  # s (0 centre .. 1 tip), leading edge d, trailing edge d
    (0.00, 14.25, 15.42),
    (0.05, 14.30, 15.66),
    (0.12, 14.38, 15.80),
    (0.30, 14.62, 15.90),
    (0.50, 14.92, 15.94),
    (0.70, 15.24, 15.95),
    (0.85, 15.50, 15.93),
    (0.95, 15.70, 15.88),
    (1.00, 15.80, 15.80),
]
fle, fte = table(FLUKE)
XS = [0.04, 0.14, 0.3, 0.5, 0.7, 0.88]
S = [0.0, 0.03, 0.07, 0.12, 0.2, 0.3, 0.42, 0.55, 0.68, 0.8, 0.9, 0.97]
SPAN = [-s for s in reversed(S[1:])] + S


def fluke_ring(s):
    a = abs(s)
    le, te = fle(a), fte(a)
    c = te - le
    th = 0.36 * (1 - a) ** 0.8 + 0.03
    droop = -0.10 * a ** 2  # the tips sit a little lower than the root
    x = s * HALF_SPAN
    ring = [Vector((x, Y(le), droop))]
    for f in XS:
        ring.append(Vector((x, Y(le + f * c), droop + (th / 2) * 2.0 * math.sqrt(f) * (1 - f) ** 0.9)))
    ring.append(Vector((x, Y(te), droop)))
    for f in reversed(XS):
        ring.append(Vector((x, Y(le + f * c), droop - (th / 2) * 2.0 * math.sqrt(f) * (1 - f) ** 0.9)))
    return ring


bm = bmesh.new()
tipd = fle(1.0)
loft(bm, [fluke_ring(s) for s in SPAN],
     cap_start=Vector((-HALF_SPAN, Y(tipd), -0.10)), cap_end=Vector((HALF_SPAN, Y(tipd), -0.10)))
flukes = make_object("Flukes", bm)

# ------------------------------------------------------------------ one mesh, a vertex group per part (for the rig)
parts = [body, jaw, fin_l, fin_r, flukes]
for ob in parts:
    vg = ob.vertex_groups.new(name=ob.name)
    vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
bpy.ops.object.select_all(action="DESELECT")
for ob in parts:
    ob.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.join()
whale = bpy.context.view_layer.objects.active
whale.name = whale.data.name = "AmbientWhale_LOD0"

# where effects and the rig attach (empties, parented to the whale)
blow_d = 0.50
ATTACH = {
    # the single blowhole: front of the head, on the left (+X); the spout goes forward and to the left
    "ATT_Spout": (Vector((0.38, Y(blow_d), btop(blow_d) - 0.02)), Vector((0.35, -0.75, 0.75))),
    "ATT_FlukePivot": (Vector((0, Y(14.20), 0)), Vector((0, 1, 0))),  # where the tail stock bends into the flukes
    "ATT_JawHinge": (Vector((0, Y(4.75), -1.48)), Vector((0, -1, 0))),
}
for name, (loc, direction) in ATTACH.items():
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = "SINGLE_ARROW"
    e.empty_display_size = 0.8
    e.location = loc
    e.rotation_euler = direction.normalized().to_track_quat("Z", "Y").to_euler()
    scene.collection.objects.link(e)
    e.parent = whale

# ------------------------------------------------------------------ facts
dg = bpy.context.evaluated_depsgraph_get()
ev = whale.evaluated_get(dg)
me = ev.to_mesh()
me.calc_loop_triangles()
tris = len(me.loop_triangles)
lo = Vector([min(v.co[i] for v in me.vertices) for i in range(3)])
hi = Vector([max(v.co[i] for v in me.vertices) for i in range(3)])
quads = sum(1 for p in me.polygons if len(p.vertices) == 4)
ev.to_mesh_clear()
bm = bmesh.new()
bm.from_mesh(whale.data)
nonmanifold = sum(1 for e in bm.edges if not e.is_manifold)
bm.free()
per_part = {}
for g in whale.vertex_groups:
    per_part[g.name] = sum(1 for v in whale.data.vertices if any(x.group == g.index for x in v.groups))
facts = {
    "triangles": tris,
    "faces": len(whale.data.polygons),
    "quads": quads,
    "vertices": len(whale.data.vertices),
    "vertices_per_part": per_part,
    "non_manifold_edges": nonmanifold,
    "size_m (x across, y long, z tall)": [round(v, 2) for v in (hi - lo)],
    "bbox_min_m": [round(v, 2) for v in lo],
    "bbox_max_m": [round(v, 2) for v in hi],
    "attachments_m": {k: [round(c, 3) for c in v[0]] for k, v in ATTACH.items()},
}
with open(os.path.join(DIR, "whale-facts.json"), "w") as f:
    json.dump(facts, f, indent=1)
for k, v in facts.items():
    print("FACT", k, v)

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DIR, "ambient_whale.blend"), relative_remap=True)
print("SAVED", os.path.join(DIR, "ambient_whale.blend"))
