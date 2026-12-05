"""Ambient sperm whale, Stage A: geometry only (no materials, no rig yet). Version 2.

The side profile is MEASURED, not guessed: reference/male16_profile.csv is the top and bottom edge of the 16 m
physically mature male in the CC BY-SA 4.0 scale chart by Steveoc 86 (Wikimedia Commons), traced column by column
at 30.4 px per metre. The body's top line, belly line and hump follow it; the widths (seen from above) are estimated
from top-view anatomy and are the part to judge by eye. Separate from the carved Whale figurehead.

  blender -b --factory-startup --python build_whale.py -- <dir>        (writes <dir>/ambient_whale.blend)

Frame (like the ship): head toward -Y, up +Z, metres, the whale's left side is +X. Origin on the body 6.5 m behind
the snout, about the centre of mass, so the animation can pitch and roll round it.
"""
import bpy, bmesh, math, os, sys, json, csv
from mathutils import Vector, Matrix

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
DIR = os.path.abspath(ARGS[0] if ARGS else os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
ORIGIN_D = 6.5
Z_SHIFT = 1.40  # the chart's head top (at 4 m) sits 1.40 m above the body's centre line


def Y(d):
    return d - ORIGIN_D


def sgnpow(v, p):
    return math.copysign(abs(v) ** p, v)


# ------------------------------------------------------------------ the measured side profile
with open(os.path.join(HERE, "reference", "male16_profile.csv")) as f:
    rows = [(float(r["d_m"]), float(r["top_m"]), float(r["bot_m"])) for r in csv.DictReader(f)]
top0 = max(r[1] for r in rows)
REF_D = [r[0] for r in rows]
REF_T = [r[1] - top0 + Z_SHIFT for r in rows]
REF_B = [r[2] - top0 + Z_SHIFT for r in rows]


def smooth(vals, k=4):
    out = []
    for i in range(len(vals)):
        a, b = max(0, i - k), min(len(vals), i + k + 1)
        out.append(sum(vals[a:b]) / (b - a))
    return out


# 1 px = 3.3 cm, so smooth the pixel steps away, but keep the nose sharp (less smoothing near the front)
REF_T_S = [t if d < 0.3 else s for d, t, s in zip(REF_D, REF_T, smooth(REF_T, 6))]
REF_B_S = [b if d < 0.3 else s for d, b, s in zip(REF_D, REF_B, smooth(REF_B, 6))]
# the chart draws the hump as a sharp triangle; a real one is low and rounded: smooth that stretch much more
_hump = smooth(REF_T, 16)
REF_T_S = [hv if 9.0 < d < 11.8 else t for d, t, hv in zip(REF_D, REF_T_S, _hump)]


def lerp_table(xs, ys):
    def f(x):
        if x <= xs[0]:
            return ys[0]
        if x >= xs[-1]:
            return ys[-1]
        lo, hi = 0, len(xs) - 1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if xs[mid] <= x:
                lo = mid
            else:
                hi = mid
        t = (x - xs[lo]) / (xs[hi] - xs[lo])
        return ys[lo] + (ys[hi] - ys[lo]) * t
    return f


ref_top = lerp_table(REF_D, REF_T_S)
ref_bot = lerp_table(REF_D, REF_B_S)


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


def table(rows_):
    cols = list(zip(*rows_))
    return [pchip(list(cols[0]), list(c)) for c in cols[1:]]


# ------------------------------------------------------------------ plan (estimated) and cross-section shape
# d, half width, squareness (2 = ellipse, 3 = boxy), chin narrowing (how much the lower half pinches in, for the
# keel-like underside of the head where the jaw sits), sideways skew of the snout to the left (the asymmetric head)
PLAN = [
    (0.00, 0.34, 2.4, 0.05, 0.05),
    (0.10, 0.58, 2.7, 0.10, 0.05),
    (0.30, 0.72, 2.9, 0.18, 0.045),
    (0.60, 0.80, 3.0, 0.30, 0.04),
    (1.00, 0.86, 3.0, 0.40, 0.03),
    (2.00, 0.95, 3.0, 0.44, 0.015),  # a tall block that pinches into a narrow chin over the jaw
    (3.00, 1.02, 2.9, 0.44, 0.0),
    (4.00, 1.10, 2.7, 0.38, 0.0),
    (5.00, 1.19, 2.45, 0.20, 0.0),
    (5.70, 1.25, 2.3, 0.10, 0.0),   # end of the head (~35% of the length)
    (6.60, 1.30, 2.15, 0.04, 0.0),
    (7.60, 1.30, 2.1, 0.03, 0.0),
    (8.60, 1.24, 2.05, 0.03, 0.0),
    (9.60, 1.12, 2.0, 0.03, 0.0),
    (10.40, 0.98, 2.0, 0.04, 0.0),
    (11.20, 0.82, 2.0, 0.05, 0.0),
    (12.20, 0.60, 2.0, 0.06, 0.0),
    (13.20, 0.42, 2.0, 0.08, 0.0),   # the tail stock: deep and narrow
    (14.10, 0.29, 2.0, 0.08, 0.0),
    (14.60, 0.24, 2.0, 0.06, 0.0),
    (15.05, 0.22, 2.2, 0.0, 0.0),
]
pw, psq, pchin, pskew = table(PLAN)


# The lower jaw sits under the head: the chart's belly line under the head is the jaw, so the head's own underside
# is that line raised by JAW_GAP, and the jaw fills it (its bottom = the chart's line).
def jaw_gap(d):
    if d < 0.9 or d > 6.2:
        return 0.0
    if d < 1.9:
        return 0.20 * (d - 0.9) / 1.0
    if d > 5.2:
        return 0.20 * (6.2 - d) / 1.0
    return 0.20


# the knuckles behind the hump (the chart's hump itself is in the measured top line) and the keel under the tail stock
KNUCKLES = [(11.20, 0.050, 0.55), (11.75, 0.045, 0.52), (12.30, 0.040, 0.50), (12.85, 0.032, 0.48), (13.40, 0.025, 0.45)]
KEEL = (12.3, 14.9, 0.10)


def bump(d, centre, length):
    x = (d - centre) / (length / 2)
    return 0.0 if abs(x) >= 1 else (1 - x * x) ** 2


def keel_at(d):
    a, b, depth = KEEL
    if d <= a or d >= b:
        return 0.0
    return depth * math.sin(math.pi * (d - a) / (b - a)) ** 0.7


SEG = 28
# rings: dense on the nose (the blunt front's curve) and along the knuckles; even elsewhere so the spine bends well
STATIONS = [0.0, 0.015, 0.04, 0.08, 0.13, 0.20, 0.29, 0.40, 0.55, 0.72, 0.92, 1.15, 1.55, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0,
            6.6, 7.2, 7.8, 8.4, 9.0, 9.5, 9.9, 10.3, 10.7, 11.0, 11.2, 11.45, 11.75, 12.0, 12.3, 12.55, 12.85, 13.1,
            13.4, 13.7, 14.0, 14.3, 14.6, 14.85, 15.05]


def body_ring(d):
    w, n, chin, skew = pw(d), psq(d), pchin(d), pskew(d)
    top, bot = ref_top(d), ref_bot(d) + jaw_gap(d)
    zc, h = (top + bot) / 2, (top - bot) / 2
    pts = []
    for k in range(SEG):
        th = math.pi / 2 + 2 * math.pi * k / SEG
        c, s = math.cos(th), math.sin(th)
        x = w * sgnpow(c, 2 / n)
        if s < 0:
            x *= 1 - chin * (-s) ** 1.5
        z = zc + h * sgnpow(s, 2 / n)
        up = max(0.0, 1 - (abs(math.atan2(c, s)) / math.radians(22)) ** 2)  # knuckles on the ridge only
        dn = max(0.0, 1 - (abs(math.atan2(c, -s)) / math.radians(25)) ** 2)
        z += sum(hh * bump(d, cc, ln) for cc, hh, ln in KNUCKLES) * up ** 1.5 - keel_at(d) * dn ** 1.5
        pts.append(Vector((x + skew * (0.6 + 0.4 * s), Y(d), z)))
    return pts


def loft(bm, rings, cap_start=None, cap_end=None):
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


def make_object(name, bm, smooth_=True):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    scene.collection.objects.link(ob)
    for p in me.polygons:
        p.use_smooth = smooth_
    return ob


def surface_x(d, z, side):
    """Where the body's side is at length d and height z (for placing the eyes and fins on the skin)."""
    ring = body_ring(d)
    best = min(range(SEG), key=lambda k: abs(ring[k].z - z) + (0 if ring[k].x * side > 0 else 99))
    return ring[best].x


# ------------------------------------------------------------------ body
bm = bmesh.new()
rings = [body_ring(d) for d in STATIONS]
nose_mid = (ref_top(0) + ref_bot(0)) / 2
loft(bm, rings, cap_start=Vector((pskew(0) * 0.6, Y(-0.025), nose_mid)), cap_end=Vector((0, Y(15.12), ref_top(15.05) - 0.25)))
body = make_object("Body", bm)

# ------------------------------------------------------------------ lower jaw: long and narrow, set under the head
JAW_STATIONS = [1.05, 1.15, 1.35, 1.7, 2.1, 2.6, 3.1, 3.6, 4.1, 4.6, 5.0, 5.35, 5.7, 6.0]
JSEG = 12
bm = bmesh.new()
jrings = []
for d in JAW_STATIONS:
    t = (d - 1.05) / (6.0 - 1.05)
    w = 0.06 + 0.30 * min(1.0, t * 1.6) ** 0.7 - 0.10 * max(0.0, (t - 0.85) / 0.15)  # narrow tip, wide at the hinge
    bot = ref_bot(d)
    top = ref_bot(d) + jaw_gap(d) + 0.10  # overlaps into the head a little: no gap on the mouth line
    if d > 5.35:  # behind the corner of the mouth the jaw sinks into the throat
        top = bot + (top - bot) * max(0.35, 1 - (d - 5.35) / 0.65)
    zc, h = (top + bot) / 2, max(0.04, (top - bot) / 2)
    jrings.append([Vector((w * sgnpow(math.cos(a), 2 / 2.4), Y(d), zc + h * sgnpow(math.sin(a), 2 / 2.4)))
                   for a in (math.pi / 2 + 2 * math.pi * k / JSEG for k in range(JSEG))])
loft(bm, jrings, cap_start=Vector((0, Y(0.98), ref_bot(1.05) + 0.05)), cap_end=Vector((0, Y(6.08), ref_bot(6.0) + 0.06)))
jaw = make_object("Jaw", bm)


# ------------------------------------------------------------------ eyes: small, low on the head, just behind and
# above the corner of the mouth. An eyelid bulge with the eyeball set into it.
def eye(side):
    d, z = 5.50, ref_bot(5.5) + jaw_gap(5.5) + 0.42
    x = surface_x(d, z, side)
    centre = Vector((x - side * 0.05, Y(d), z))
    out = Vector((side, -0.15, 0.05)).normalized()
    rot = out.to_track_quat("Z", "Y").to_matrix().to_4x4()
    bm = bmesh.new()
    # the lid: a flattened ring bulge
    bmesh.ops.create_uvsphere(bm, u_segments=12, v_segments=8, radius=1.0,
                              matrix=Matrix.Translation(centre) @ rot @ Matrix.Diagonal((0.20, 0.13, 0.09, 1)))
    lid = make_object("EyeLid_L" if side > 0 else "EyeLid_R", bm)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.06,
                              matrix=Matrix.Translation(centre + out * 0.075) @ rot @ Matrix.Diagonal((1.2, 0.8, 0.6, 1)))
    ball = make_object("Eye_L" if side > 0 else "Eye_R", bm)
    return [lid, ball]


eyes = eye(1) + eye(-1)


# ------------------------------------------------------------------ blowhole: one S-shaped slit, front left of the head
def blowhole():
    d0, x0 = 0.55, 0.30
    pts = []
    for i in range(13):
        t = i / 12
        # an S: two opposite arcs along the length, about 45 cm long and 12 cm wide
        x = x0 + 0.06 * math.sin(t * 2 * math.pi)
        d = d0 - 0.10 + 0.45 * t
        pts.append((x, d))
    bm = bmesh.new()
    # two raised lips either side of the slit, each a low rounded strip
    for side in (-1, 1):
        rings_ = []
        for i, (x, d) in enumerate(pts):
            tx = pts[min(i + 1, 12)][0] - pts[max(i - 1, 0)][0]
            td = pts[min(i + 1, 12)][1] - pts[max(i - 1, 0)][1]
            nx, nd = td, -tx
            ln = math.hypot(nx, nd)
            nx, nd = nx / ln, nd / ln
            cx, cd = x + side * 0.035 * nx, d + side * 0.035 * nd
            ztop = ref_top(cd) - 0.01
            taper = math.sin(math.pi * (i / 12)) ** 0.5
            ring = []
            for a in range(6):
                ang = math.pi * a / 5
                r = 0.03 * taper + 0.004
                ring.append(Vector((cx + nx * r * math.cos(ang), Y(cd + nd * r * math.cos(ang)), ztop + 0.035 * taper * math.sin(ang))))
            rings_.append(ring)
        vr = [[bm.verts.new(p) for p in r] for r in rings_]
        for a, b in zip(vr, vr[1:]):
            for k in range(5):
                bm.faces.new((a[k], a[k + 1], b[k + 1], b[k]))
    return make_object("Blowhole", bm)


blow = blowhole()


# ------------------------------------------------------------------ pectoral fins: short, rounded paddles, low behind
# the eye. The root ring is wider and sits inside the body, so the fin grows out of the skin.
def fin(side):
    root_d, root_z = 6.15, ref_bot(6.15) + 0.62
    root = Vector((surface_x(root_d, root_z, side) - side * 0.18, Y(root_d), root_z))
    length_dir = Vector((side * 1.0, 0.85, -0.80)).normalized()
    chord_dir = (Vector((0, 1, 0)) - length_dir * length_dir.y).normalized()
    thick_dir = length_dir.cross(chord_dir).normalized() * side
    LEN, C0, T0 = 1.45, 0.80, 0.18
    us = [0.0, 0.08, 0.18, 0.32, 0.48, 0.63, 0.77, 0.88, 0.95]
    xs = [0.05, 0.2, 0.42, 0.65, 0.85]
    rings_ = []
    for u in us:
        flare = 1.0 + 0.35 * max(0.0, 1 - u / 0.18) ** 2  # wider root, blended into the body
        c = C0 * math.sqrt(max(0.0, 1 - u ** 2.6)) * (1 - 0.10 * u) * flare
        t = T0 * (1 - 0.70 * u) * (1.0 + 0.4 * max(0.0, 1 - u / 0.18) ** 2)
        le = -c * 0.45 + 0.08 * u
        centre = root + length_dir * (u * LEN)
        ring = [centre + chord_dir * le]
        for x in xs:
            ring.append(centre + chord_dir * (le + x * c) + thick_dir * (t / 2) * 2.0 * math.sqrt(x) * (1 - x) ** 0.9)
        ring.append(centre + chord_dir * (le + c))
        for x in reversed(xs):
            ring.append(centre + chord_dir * (le + x * c) - thick_dir * (t / 2) * 2.0 * math.sqrt(x) * (1 - x) ** 0.9)
        rings_.append(ring)
    tip = root + length_dir * LEN + chord_dir * 0.06
    bm = bmesh.new()
    loft(bm, rings_, cap_end=tip, cap_start=root + chord_dir * 0.0)
    return make_object("Fin_L" if side > 0 else "Fin_R", bm)


fin_l, fin_r = fin(1), fin(-1)

# ------------------------------------------------------------------ flukes: broad, horizontal, swept, notched
HALF_SPAN = 2.20
FLUKE = [  # s (0 centre .. 1 tip), leading edge d, trailing edge d (notch at the centre at 16.0 m)
    (0.00, 14.72, 16.00),
    (0.05, 14.76, 16.12),
    (0.12, 14.85, 16.22),
    (0.30, 15.08, 16.30),
    (0.50, 15.38, 16.34),
    (0.70, 15.72, 16.36),
    (0.85, 15.98, 16.36),
    (0.95, 16.17, 16.35),
    (1.00, 16.30, 16.30),
]
fle, fte = table(FLUKE)
FZ = ref_top(15.05) - 0.40  # the flukes leave the tail stock at its middle
XS = [0.04, 0.14, 0.3, 0.5, 0.7, 0.88]
S = [0.0, 0.03, 0.07, 0.12, 0.2, 0.3, 0.42, 0.55, 0.68, 0.8, 0.9, 0.97]
SPAN = [-s for s in reversed(S[1:])] + S


def fluke_ring(s):
    a = abs(s)
    le, te = fle(a), fte(a)
    c = te - le
    th = 0.40 * (1 - a) ** 0.85 + 0.03
    z0 = FZ - 0.06 * a ** 2
    x = s * HALF_SPAN
    ring = [Vector((x, Y(le), z0))]
    for f_ in XS:
        ring.append(Vector((x, Y(le + f_ * c), z0 + (th / 2) * 2.0 * math.sqrt(f_) * (1 - f_) ** 0.9)))
    ring.append(Vector((x, Y(te), z0)))
    for f_ in reversed(XS):
        ring.append(Vector((x, Y(le + f_ * c), z0 - (th / 2) * 2.0 * math.sqrt(f_) * (1 - f_) ** 0.9)))
    return ring


bm = bmesh.new()
tipd = fle(1.0)
loft(bm, [fluke_ring(s) for s in SPAN],
     cap_start=Vector((-HALF_SPAN, Y(tipd), FZ - 0.06)), cap_end=Vector((HALF_SPAN, Y(tipd), FZ - 0.06)))
flukes = make_object("Flukes", bm)

# ------------------------------------------------------------------ one mesh, a vertex group per part (for the rig)
parts = [body, jaw, fin_l, fin_r, flukes, blow] + eyes
for ob in parts:
    vg = ob.vertex_groups.new(name=ob.name.split("_")[0] if ob.name.startswith(("EyeLid", "Eye_")) else ob.name)
    vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
bpy.ops.object.select_all(action="DESELECT")
for ob in parts:
    ob.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.join()
whale = bpy.context.view_layer.objects.active
whale.name = whale.data.name = "AmbientWhale_LOD0"

ATTACH = {
    "ATT_Spout": (Vector((0.30, Y(0.55), ref_top(0.55) + 0.02)), Vector((0.40, -0.70, 0.75))),  # forward and left
    "ATT_FlukePivot": (Vector((0, Y(14.6), FZ)), Vector((0, 1, 0))),
    "ATT_JawHinge": (Vector((0, Y(5.35), ref_bot(5.35) + 0.25)), Vector((0, -1, 0))),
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
ev.to_mesh_clear()
bm = bmesh.new()
bm.from_mesh(whale.data)
open_edges = sum(1 for e in bm.edges if not e.is_manifold)
bm.free()
per_part = {g.name: sum(1 for v in whale.data.vertices if any(x.group == g.index for x in v.groups))
            for g in whale.vertex_groups}
head_end = 5.70
facts = {
    "triangles": tris,
    "faces": len(whale.data.polygons),
    "vertices": len(whale.data.vertices),
    "vertices_per_part": per_part,
    "open_edges (blowhole lips are open strips by design)": open_edges,
    "size_m (x across, y long, z tall)": [round(v, 2) for v in (hi - lo)],
    "length_snout_to_notch_m": 16.0,
    "head_length_share": round(head_end / 16.0, 3),
    "measured_profile": "reference/male16_profile.csv (Steveoc 86, CC BY-SA 4.0)",
    "attachments_m": {k: [round(c, 3) for c in v[0]] for k, v in ATTACH.items()},
}
with open(os.path.join(DIR, "whale-facts.json"), "w") as f:
    json.dump(facts, f, indent=1)
for k, v in facts.items():
    print("FACT", k, v)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(DIR, "ambient_whale.blend"), relative_remap=True)
print("SAVED", os.path.join(DIR, "ambient_whale.blend"))
