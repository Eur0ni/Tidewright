"""Figurehead 2: The Gull. After art/TIDEWRIGHT_Art_Pack/05_Figureheads/Model_Sheets/gull_four_views.png:
a carved gull sitting on a scroll, wings folded with their long primaries crossing over the tail, head up, with a
strong hooked beak. Pass 3.

Pass 5 (5 Dec, consolidated review: "approved with minor corrections"; it read a little like a pigeon): a narrower,
flat-crowned head that runs forward into the beak as a wedge (a brow volume between skull and beak), carried a
little higher on a slimmer neck; a longer, finer beak with the hooked tip and the gonys; smaller eyes set into the
head instead of round knobs. Wings, scroll and mount unchanged.

- The scroll is built like the Plain Bow's: a throat band that coils on a solid volute under the chest, and a neck
  let into the stem.
- The body (head, neck, chest, back, tail) is sculpted from blended volumes and fused with a voxel remesh.
- The wings are layered feather plates fused in a second pass with light smoothing, so their cuts stay crisp.
- The beak and eyes are added after fusing, so they keep their shape.

  blender -b --factory-startup --python build_gull_fig.py        (writes gull/gull_figurehead.blend)
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figkit as K
from mathutils import Vector

K.clear_scene()
OUT = os.path.join(K.HERE, "gull")
os.makedirs(OUT, exist_ok=True)
F = K.Frame((0, -15.30, 3.98), 12)
B = K.blob_el

# ---------------------------------------------------------------- body: one fused sculpt
body_els = [
    B(F, 0.42, 0.22, 0, (0.16, 0.57, 0.17), pitch=2),     # body, long, slim and level-backed
    B(F, 0.85, 0.21, 0, (0.14, 0.19, 0.175), pitch=28),   # chest (pass 5: less of a pigeon's breast)
    B(F, 1.03, 0.49, 0, (0.085, 0.095, 0.24), pitch=65),  # neck, rising (pass 5: slimmer, longer)
    B(F, 1.14, 0.74, 0, (0.078, 0.165, 0.085), pitch=-14),  # head: smaller, narrow, flat-crowned, held higher (pass 5)
    B(F, 1.24, 0.73, 0, (0.055, 0.095, 0.058), pitch=-22),  # brow: the wedge from the crown into the beak (pass 5)
    B(F, -0.12, 0.20, 0, (0.11, 0.24, 0.035), pitch=-6),  # tail
    B(F, 1.18, 0.775, 0.08, (0.018, 0.022, 0.017), neg=True),   # eye sockets (pass 5: smaller, on the narrow head)
    B(F, 1.18, 0.775, -0.08, (0.018, 0.022, 0.017), neg=True),
]
body = K.sculpt("GullBody", body_els, resolution=0.014)
body_high, body_low = K.finish(body, voxel=0.012, smooth_iters=4, target_tris=1500)
__import__("bpy").data.objects.remove(body_high)

# ---------------------------------------------------------------- wings: layered feather plates, crisp
# Three rows on each side, each row a little proud of the one under it so every feather edge casts a carved step:
# short rounded coverts high on the shoulder, secondaries along the middle, and long primaries running back to
# cross over the tail. Added after the body is fused, so the cuts stay crisp.
# the fused body's real surface, measured: (a, b, |x|) of every vertex in the carving's axes
_BODY = [((v.co - F.o).dot(F.fwd), (v.co - F.o).dot(F.up), abs(v.co.x)) for v in body_low.data.vertices]


def body_side(a, b):
    """How far out the body's skin is at (a, b) on the carving's side: the feathers are laid on it, not in it."""
    near = [x for (va, vb, x) in _BODY if abs(va - a) < 0.05 and abs(vb - b) < 0.07]
    if not near:
        near = [x for (va, vb, x) in _BODY if abs(va - a) < 0.12] or [0.03]
    return max(near)


def feather(name, s, a0, a1, b0, b1, w, layer, cross=False, th=0.024):
    path, wd, hws = [], [], []
    for i in range(6):
        t = i / 5
        a = a0 + (a1 - a0) * t
        b = b0 + (b1 - b0) * t
        x = body_side(a, b) - 0.004 + 0.011 * layer
        if cross:  # the primaries' tips run in over the tail and cross the other wing's
            x = x * (1 - 0.75 * t ** 1.6)
        path.append(F.P(a, b, s * x))
        hws.append(w * (0.70, 0.95, 1.0, 0.92, 0.70, 0.28)[i])  # rounded at both ends, the root blending in
    return K.plate(name, path, F.up, F.side * s, hws, th, sides=6)


wing_parts = []
for s in (1, -1):
    # layer 0, underneath: three long primaries reaching back past the tail, fanned so their lower edges step
    for k in range(3):
        wing_parts.append(feather("Primary", s, 0.45 - 0.04 * k, -0.30 - 0.06 * k, 0.30 - 0.03 * k, 0.27 - 0.025 * k,
                                  0.060, 0, th=0.03))
    # layer 1: four secondaries in rows stepping down the side
    for k in range(4):
        wing_parts.append(feather("Second", s, 0.74 - 0.04 * k, 0.04 - 0.05 * k, 0.24 - 0.035 * k, 0.21 - 0.03 * k,
                                  0.055, 1, th=0.03))
    # layer 2, on top: three rounded coverts at the shoulder
    for k in range(3):
        wing_parts.append(feather("Covert", s, 0.88 - 0.03 * k, 0.44 - 0.05 * k, 0.31 - 0.04 * k, 0.29 - 0.04 * k,
                                  0.062, 2, th=0.032))

# ---------------------------------------------------------------- the scroll under the chest (as on the Plain Bow)
E = 0.06
VC, R0, PITCH, TURNS = (-15.72, 3.66), 0.25, 0.10, 1.4
path, rad = [(-15.08, 3.32), (-15.22, 3.34), (-15.40, 3.37), (-15.58, 3.40)], [None] * 4
for i in range(int(TURNS * 360 / 15) + 1):
    ph = 180 - 15 * i
    r = R0 - PITCH * (180 - ph) / 360
    a = math.radians(ph)
    path.append((VC[0] - r * math.sin(a), VC[1] + r * math.cos(a)))
    rad.append(r)
inward, hw, th = [], [], []
for i, p in enumerate(path):
    a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
    ty, tz = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(ty, tz) or 1.0
    ny, nz = -tz / ln, ty / ln
    if rad[i] is not None:
        if (VC[0] - p[0]) * ny + (VC[1] - p[1]) * nz < 0:
            ny, nz = -ny, -nz
        hw.append(0.135 - 0.02 * (1 - rad[i] / R0))
        th.append(0.86 * PITCH * (rad[i] / R0) ** 0.15)
    else:
        if nz < 0:
            ny, nz = -ny, -nz
        hw.append(0.13)
        th.append(0.09)
    inward.append((ny, nz))
parts = [body_low] + wing_parts + [K.band("ScrollBand", path, inward, hw, th, corner=0.02)]
parts.append(K.tube("ScrollDisc", [(-0.11, VC[0], VC[1]), (0.11, VC[0], VC[1])], [R0 - 0.02, R0 - 0.02],
                    resolution=1, bevel_res=5))
parts.append(K.profile_solid("ScrollNeck", [
    (K.stem_y(3.28) + E, 3.28), (K.stem_y(3.7) + E, 3.70), (K.stem_y(4.0) + E, 4.05), (-15.30, 4.12),
    (-15.62, 3.98), (-15.80, 3.86), (-15.66, 3.50), (-15.30, 3.36), (-15.08, 3.30)], 0.085, bevel=0.02, resolution=3))

# ---------------------------------------------------------------- crisp details, added after fusing
# pass 5: a long, fine beak (about 1.3 head lengths, as on the sheet): straight culmen, the hooked tip, and the
# lower mandible with its gonys angle; the eyes are small beads in their sockets, measured on the fused head
parts.append(K.tube("BeakUp", [F.P(1.28, 0.734), F.P(1.38, 0.726), F.P(1.48, 0.714), F.P(1.56, 0.702), F.P(1.60, 0.687),
                               F.P(1.606, 0.669), F.P(1.597, 0.657)],
                    [0.056, 0.047, 0.037, 0.027, 0.018, 0.010, 0.004], resolution=4, bevel_res=3))
parts.append(K.tube("BeakLow", [F.P(1.28, 0.696), F.P(1.38, 0.682), F.P(1.46, 0.674), F.P(1.51, 0.677), F.P(1.55, 0.683)],
                    [0.041, 0.034, 0.027, 0.018, 0.007], resolution=3, bevel_res=2))   # with the gull's gonys bump
ex = body_side(1.18, 0.775)
for c in (1, -1):
    parts.append(K.tube("Eye", [F.P(1.18, 0.775, c * (ex - 0.014)), F.P(1.18, 0.775, c * (ex + 0.003))], [0.019, 0.015],
                        resolution=1, bevel_res=2))

# the rigging cut, on each part near the ropes on its own (a boolean on overlapping shells drops some of them)
parts = [K.cut_clear(p) if p.name.startswith("Scroll") else p for p in parts]
SLOTS = ["Body", "Wing", "Beak", "Eye"]             # Stage B part slots (the scroll is carved with the body)
K.tag_parts(parts, [("Primary", 1), ("Second", 1), ("Covert", 1), ("Beak", 2), ("Eye", 3)])
ob = K.join("Figurehead_Gull_LOD0", parts)
tris = K.triangles(ob)
lo = Vector([min(v.co[i] for v in ob.data.vertices) for i in range(3)])
hi = Vector([max(v.co[i] for v in ob.data.vertices) for i in range(3)])
K.to_mount_space(ob)
facts = {"name": "The Gull", "pass": 5, "triangles": tris, "size_m (x, y, z)": [round(v, 2) for v in hi - lo],
         "world_bbox_min": [round(v, 3) for v in lo], "world_bbox_max": [round(v, 3) for v in hi],
         "origin": "ATT_Figurehead (25 deg about X)", "slots": SLOTS,
         "build": "body sculpt (fused, smoothed) + layered carved feather plates (3 rows, stepped) + scroll band/disc/neck + beak and eyes after fusing; rigging cut"}
print("FACT", facts)
K.save(os.path.join(OUT, "gull_figurehead.blend"), [ob], facts, "Figurehead_Gull")
