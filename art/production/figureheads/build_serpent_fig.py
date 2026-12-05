"""Figurehead 3: Sea Serpent. After art/TIDEWRIGHT_Art_Pack/05_Figureheads/Model_Sheets/sea_serpent_four_views.png:
a carved serpent whose body coils in a loop on its bracket and rises in an S to a crested, dragon-like head facing
forward.

Pass 2 (5 Dec, consolidated review: "geometry revision required"). Kept: the S pose, the coil and the attachment
(the body path and the corbel are pass 1's). New:
- a dragon head: skull, heavy brow ridges over carved almond eyes with lids, jaw hinges, a long muzzle with a
  nostril ridge and nostrils, a lower jaw and chin, a carved mouth line;
- a tall crest of blades fanning back from the brow over the skull, a serrated dorsal crest down the back of the
  neck, and a webbed frill fan with carved ribs behind each jaw;
- neck anatomy: carved belly plates (scutes) down the front of the S, the rest of the scales left to the normal map;
- a more ornamental coil: the tail now ends in a tapering curl under the loop.
Pass 3 (6 Dec, conditional approval, one focused correction): the neck tapers to the head (0.20 to 0.104; from the
front it was an even column), the lower coil is about 13% tighter, and the tail now ends in a big spiral lying on the
right flank of the bracket, as on the model sheet (1.75 turns, a thick outer turn to a fine tip). The old curl hung under
the coil, below the bobstay clearance line, so the rigging cut took most of it. The tail's spiral takes the place of the
bracket's right-hand wave scroll (same centre); the bracket itself and its left scroll are unchanged.
Head, crests, fins, frills, belly plates and the mount are pass 2's.
Stage B tags (6 Dec): the belly plates, the bracket and its scroll are the pale Belly slot (the sheet's bare weathered
wood); the body, head and tail are green paint, and a soft-edged pale band runs down the front of the neck (a bake-only
vertex weight, so its edge does not follow the triangles).
The body and head are fused (voxel remesh); everything else is a crisp part placed on the fused surface (ray cast).
Parts are tagged for Stage B (Body, Belly, Fin, Eye). Rigging cut per part near the ropes.

  blender -b --factory-startup --python build_serpent_fig.py        (writes sea-serpent/sea_serpent_figurehead.blend)
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figkit as K
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

K.clear_scene()
OUT = os.path.join(K.HERE, "sea-serpent")
os.makedirs(OUT, exist_ok=True)
F = K.Frame((0, -15.24, 3.92), 12)
B = K.blob_el

# ---- the body: one loop that crosses from side to side, then an S up to the head (pass 3: a tighter loop, a neck
# that tapers to the head)
LOOP_C, LOOP_R, LOOP_SIDE = (0.40, -0.45), (0.235, 0.215), 0.095
path, radii = [], []
for i in range(15):
    t = i / 14
    ang = math.radians(-100 + 360 * t)
    path.append(F.P(LOOP_C[0] + LOOP_R[0] * math.cos(ang), LOOP_C[1] + LOOP_R[1] * math.sin(ang), LOOP_SIDE * math.cos(math.pi * t)))
    radii.append(0.07 + 0.13 * t)
S_CURVE = [(0.64, -0.10, -0.05, 0.20), (0.50, 0.14, -0.02, 0.165), (0.58, 0.38, 0.0, 0.132), (0.74, 0.54, 0.0, 0.106),
           (0.86, 0.60, 0.0, 0.09)]
for (a, b, c, r) in S_CURVE:
    path.append(F.P(a, b, c))
    radii.append(r)
body = K.tube("Body", path, radii, resolution=4, bevel_res=4)

# ---- the head (pass 2): a dragon skull
head_els = [
    B(F, 0.97, 0.655, 0, (0.12, 0.17, 0.11), pitch=-4),            # skull
    B(F, 0.94, 0.58, 0.07, (0.06, 0.09, 0.07)),                     # jaw hinges / cheeks
    B(F, 0.94, 0.58, -0.07, (0.06, 0.09, 0.07)),
    B(F, 1.06, 0.735, 0.072, (0.045, 0.085, 0.03), pitch=-14),      # brow ridges over the eyes
    B(F, 1.06, 0.735, -0.072, (0.045, 0.085, 0.03), pitch=-14),
    B(F, 1.22, 0.625, 0, (0.07, 0.17, 0.06), pitch=-9),             # muzzle
    B(F, 1.37, 0.605, 0, (0.055, 0.055, 0.045), pitch=-9),          # muzzle tip
    B(F, 1.34, 0.645, 0.028, (0.02, 0.03, 0.018)),                  # nostril ridge
    B(F, 1.34, 0.645, -0.028, (0.02, 0.03, 0.018)),
    B(F, 1.13, 0.525, 0, (0.065, 0.19, 0.04), pitch=-11),           # lower jaw
    B(F, 1.29, 0.515, 0, (0.045, 0.06, 0.03), pitch=-11),           # chin
    B(F, 1.21, 0.565, 0, (0.10, 0.20, 0.010), pitch=-10, neg=True), # the mouth line, closed
    B(F, 1.04, 0.68, 0.095, (0.03, 0.04, 0.025), neg=True),         # eye sockets
    B(F, 1.04, 0.68, -0.095, (0.03, 0.04, 0.025), neg=True),
    B(F, 1.385, 0.64, 0.025, (0.012, 0.012, 0.012), neg=True),      # nostrils
    B(F, 1.385, 0.64, -0.025, (0.012, 0.012, 0.012), neg=True),
]
head = K.sculpt("Head", head_els, resolution=0.012)
raw = K.join("SerpentRaw", [body, head])
high, low = K.finish(raw, voxel=0.010, smooth_iters=2, target_tris=3400)
bpy.data.objects.remove(high)
parts = [low]
_mw = low.matrix_world
BVH = BVHTree.FromPolygons([_mw @ v.co for v in low.data.vertices], [p.vertices[:] for p in low.data.polygons])


def surface(origin, d):
    """Where a ray from `origin` along `d` meets the fused body and head (two-sided)."""
    loc, nrm, i, dist = BVH.ray_cast(origin, d.normalized(), 3.0)
    return loc


def V(a, b):
    return F.fwd * a + F.up * b


def neck(u):
    """The S curve as a Catmull-Rom spline through its points: (point, tangent, front normal, radius); u in 0..4."""
    pts = [S_CURVE[0]] + S_CURVE + [S_CURVE[-1]]
    k = min(3, int(u))
    t = u - k
    p0, p1, p2, p3 = (Vector(x[:2]) for x in pts[k:k + 4])
    r0, r1 = pts[k + 1][3], pts[k + 2][3]
    pos = 0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)
    tan = 0.5 * ((-p0 + p2) + 2 * (2 * p0 - 5 * p1 + 4 * p2 - p3) * t + 3 * (-p0 + 3 * p1 - 3 * p2 + p3) * t * t)
    tan.normalize()
    front = Vector((tan.y, -tan.x))                     # the belly side: forward on the S, under the throat
    return F.P(pos.x, pos.y), V(tan.x, tan.y), V(front.x, front.y), r0 + (r1 - r0) * t


# ---- belly plates: carved ridges across the front of the S, from the coil up to the throat
for k in range(13):
    c, tan, front, r = neck(0.15 + 3.55 * k / 12)
    arc = []
    for j in range(9):
        th = math.radians(-72 + 144 * j / 8)
        d = front * math.cos(th) + F.side * math.sin(th)
        h = surface(c, d)
        arc.append((h if h else c + d * r) + d * 0.002)
    parts.append(K.tube("Scute", arc, [0.006] + [0.0095] * 7 + [0.006], resolution=2, bevel_res=1))

# ---- the dorsal crest down the back of the neck: blades leaning back towards the tail, growing towards the head
for k in range(11):                     # (first try: thin spikes like a hedgehog; now broad leaf fins that overlap)
    u = 0.45 + 3.25 * k / 10
    c, tan, front, r = neck(u)
    back = -front
    base = surface(c, back) or c + back * r
    h = 0.06 + 0.05 * k / 10
    pth = [base - back * 0.012, base + back * h * 0.45 - tan * h * 0.25, base + back * h * 0.85 - tan * h * 0.55,
           base + back * h - tan * h * 0.8]
    parts.append(K.plate("Spine", pth, tan, F.side, [0.05, 0.05, 0.03, 0.004], 0.016, sides=6))

# ---- the head crest: tall blades fanning back from the brow over the skull (the sheet's spiky crown of fins)
for k, (a, lean, ln) in enumerate(((1.05, 32, 0.17), (0.98, 44, 0.25), (0.90, 54, 0.28), (0.82, 64, 0.22))):
    base = surface(F.P(a, 1.3), -F.up) or F.P(a, 0.77)
    d = F.up * math.cos(math.radians(lean)) - F.fwd * math.sin(math.radians(lean))
    w = d.cross(F.side).normalized()
    pth = [base - d * 0.015, base + d * ln * 0.35, base + d * ln * 0.75, base + d * ln]
    parts.append(K.plate("Crest", pth, w, F.side, [0.06, 0.068, 0.045, 0.006], 0.018, sides=6))   # broad leaf blades
    parts.append(K.tube("Rib", [base + d * 0.02 + F.side * 0.012, base + d * ln * 0.9 + F.side * 0.008], [0.009, 0.003],
                        resolution=1, bevel_res=1))
    parts.append(K.tube("Rib", [base + d * 0.02 - F.side * 0.012, base + d * ln * 0.9 - F.side * 0.008], [0.009, 0.003],
                        resolution=1, bevel_res=1))

# ---- the frill fans behind the jaws: four webbed blades each side, a carved rib along each
for s in (1, -1):
    root = surface(F.P(0.88, 0.63, s * 0.6), -F.side * s) or F.P(0.88, 0.63, s * 0.11)
    for k, (ang, ln) in enumerate(((52, 0.27), (24, 0.33), (-4, 0.32), (-32, 0.25))):   # (bigger: the sheet's fans)
        d = (-F.fwd * math.cos(math.radians(ang)) + F.up * math.sin(math.radians(ang)) + F.side * s * 0.38).normalized()
        nrm = (F.side * s - d * d.dot(F.side * s)).normalized()       # the fan's face, turned outwards
        w = nrm.cross(d).normalized()
        pth = [root - d * 0.01, root + d * ln * 0.5, root + d * ln]
        parts.append(K.plate("Frill", pth, w, nrm, [0.06, 0.058, 0.007], 0.012, sides=6))
        parts.append(K.tube("Rib", [root + nrm * 0.012, root + d * ln * 0.55 + nrm * 0.011, root + d * ln * 0.96 + nrm * 0.006],
                            [0.011, 0.008, 0.003], resolution=2, bevel_res=1))

# ---- carved eyes: an almond eyeball set in the socket, an upper and a lower lid
for s in (1, -1):
    h = surface(F.P(1.04, 0.68, s * 0.6), -F.side * s) or F.P(1.04, 0.68, s * 0.09)
    c = h - F.side * s * 0.006
    parts.append(K.tube("Eye", [c + F.fwd * (0.032 * t) for t in (-1.0, -0.6, 0.0, 0.6, 1.0)],
                        [0.004, 0.015, 0.019, 0.015, 0.004], resolution=2, bevel_res=2))
    for lid, (amp, lift, rad) in (("LidUp", (0.022, 0.003, 0.008)), ("LidLow", (-0.017, -0.002, 0.006))):
        arc = [c + F.side * s * 0.008 + F.fwd * (0.04 * math.cos(t)) + F.up * (amp * math.sin(t) + lift)
               for t in (math.pi * k / 7 for k in range(8))]
        parts.append(K.tube(lid, arc, [rad * (0.45 + 0.55 * math.sin(math.pi * k / 7)) for k in range(8)],
                            resolution=2, bevel_res=1))

# ---- the tail (pass 3): a big spiral on the right flank of the bracket, centred where the right wave scroll was,
# winding out to its lowest point and running forward along the coil's underside into the loop's first point (it runs
# on a little past it, so neither tube end shows). All of it is well above the bobstay clearance line.
TAIL_R, TURNS, NT, TAIL_THICK = 0.135, 1.75, 30, 0.052
SCROLL_C = (-15.48, 3.45)                                # the bracket's wave scroll centre (world y, z)
_a0 = math.radians(-100)
_first = (LOOP_C[0] + LOOP_R[0] * math.cos(_a0), LOOP_C[1] + LOOP_R[1] * math.sin(_a0))
_d = Vector((0.0, SCROLL_C[0], SCROLL_C[1])) - F.o
TAIL_C = (_d.dot(F.fwd), _d.dot(F.up))
_zc = SCROLL_C[1]
_zcut = 2.5 + (-14.455 - (SCROLL_C[0] + TAIL_R * F.up.y)) / 1.9617 + 0.08 / 0.891
tail, trad = [], []


def tail_side(z_world):
    """On the bracket's flank: its half-width at that height plus most of the tail's own thickness."""
    return 0.09 + 0.08 * max(0.0, min(1.0, (z_world - 3.10) / 0.5)) + 0.032


for i in range(NT):
    dl = TURNS * (1 - i / (NT - 1))                      # turns still to go to the lowest point (the tip is innermost)
    ph = math.radians(-90 - 360 * dl)
    r = TAIL_R * (0.2 + 0.8 * (1 - dl / TURNS))
    p = F.P(TAIL_C[0] + r * math.cos(ph), TAIL_C[1] + r * math.sin(ph))
    tail.append(p + F.side * tail_side(p.z))
    trad.append(0.012 + (TAIL_THICK - 0.012) * (i / (NT - 1)) ** 1.15)
_s0 = tail_side(tail[-1].z)
for k in (1, 2, 3):                                      # forward along the coil's underside to the loop's first point
    t = k / 4
    a = TAIL_C[0] + (_first[0] - TAIL_C[0]) * t
    b = (TAIL_C[1] - TAIL_R) + (_first[1] - TAIL_C[1] + TAIL_R) * (3 * t * t - 2 * t ** 3)
    tail.append(F.P(a, b, _s0 + (LOOP_SIDE - _s0) * (3 * t * t - 2 * t ** 3)))
    trad.append(TAIL_THICK + (0.07 - TAIL_THICK) * t)
tail.append(F.P(_first[0], _first[1], LOOP_SIDE))
trad.append(0.07)
tail.append(F.P(_first[0] + 0.05, _first[1] - 0.004, LOOP_SIDE))   # on into the body: hides both tube ends
trad.append(0.068)
print("TAIL centre (frame)", [round(v, 3) for v in TAIL_C], "world z", round(_zc, 3), "clear line", round(_zcut, 3))
parts.append(K.cut_clear(K.tube("Tail", tail, trad, resolution=3, bevel_res=3)))

# ---- the corbel on the stem, with a wave scroll on each side (pass 1, unchanged)
E = 0.06


def corbel_w(z):
    return 0.09 + 0.08 * max(0.0, min(1.0, (z - 3.10) / 0.5))


corbel = K.profile_solid("Corbel", [
    (K.stem_y(3.10) + E, 3.10), (K.stem_y(3.45) + E, 3.45), (K.stem_y(3.75) + E, 3.75), (-15.45, 3.72),
    (-15.70, 3.62), (-15.55, 3.38), (-15.35, 3.20), (-15.25, 3.10)], 1.0, bevel=0.02, resolution=3, width_fn=corbel_w)
parts.append(K.cut_clear(corbel))
for s in (-1,):                                          # (the right side carries the tail's spiral)
    x = s * (corbel_w(3.45) + 0.012)
    sp = K.spiral_points((-15.48, 3.45), x, 0.13, 0.02, math.radians(70), 1.25, n=18, clockwise=(s > 0))
    parts.append(K.cut_clear(K.tube("Wave", sp, [0.034 - 0.02 * i / 18 for i in range(19)], resolution=1, bevel_res=1)))

SLOTS = ["Body", "Belly", "Fin", "Eye"]                 # Stage B part slots (lids are carved with the body)
K.tag_parts(parts, [("Scute", 1), ("Spine", 2), ("Crest", 2), ("Frill", 2), ("Rib", 2), ("Eye", 3), ("Corbel", 1), ("Wave", 1)])

ob = K.join("Figurehead_SeaSerpent_LOD0", parts)


def belly_weights(ob):
    """The sheet's pale belly: a band down the front of the neck, soft-edged. A per-vertex weight ("bake_belly", 0..1)
    from how squarely the surface faces the front of the S, fading in above the coil; the Body material blends its paint
    to pale wood by it when Stage B bakes. Bake-only data: stage_b.py deletes it before the game meshes are saved."""
    def ss(a, b, x):
        t = max(0.0, min(1.0, (x - a) / (b - a)))
        return t * t * (3 - 2 * t)
    us = [0.02 + 3.76 * i / 149 for i in range(150)]
    samples = [(u,) + neck(u) for u in us]
    at = ob.data.attributes.new("bake_belly", "FLOAT", "POINT")
    n = 0
    for v in ob.data.vertices:
        u, pt, tan, front, r = min(samples, key=lambda sm: (sm[1] - v.co).length_squared)
        w = 0.0
        if (pt - v.co).length < r * 1.45 + 0.03:
            w = ss(0.52, 0.74, v.normal.dot(front)) * ss(0.05, 0.35, u)
        at.data[v.index].value = w
        n += w > 0.5
    return n


print("BELLY verts", belly_weights(ob))
tris = K.triangles(ob)
lo = Vector([min(v.co[i] for v in ob.data.vertices) for i in range(3)])
hi = Vector([max(v.co[i] for v in ob.data.vertices) for i in range(3)])
K.to_mount_space(ob)
facts = {"name": "Sea Serpent", "pass": 3, "triangles": tris, "size_m (x, y, z)": [round(v, 2) for v in hi - lo],
         "world_bbox_min": [round(v, 3) for v in lo], "world_bbox_max": [round(v, 3) for v in hi],
         "origin": "ATT_Figurehead (25 deg about X)", "slots": SLOTS,
         "build": "pass 1 coil and S + dragon head sculpt (fused) + belly scutes, dorsal and head crests, rib frills, lidded eyes (ray cast onto the surface) + tail curl + corbel with wave scrolls; rigging cut per part"}
print("FACT", facts)
K.save(os.path.join(OUT, "sea_serpent_figurehead.blend"), [ob], facts, "Figurehead_SeaSerpent")
