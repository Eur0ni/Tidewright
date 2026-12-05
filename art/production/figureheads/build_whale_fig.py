"""Figurehead 4: The Whale (carved oak; the living whale in the bay is a separate asset). Pass 2, matched to
art/TIDEWRIGHT_Art_Pack/05_Figureheads/Model_Sheets/whale_four_views.png: an elegant carved ornament, not a sea
monster.

- The head is the sheet's squared block, with a slight overhang at the brow.
- A short, narrow lower jaw opens only a little on one row of small, even, blunt teeth.
- Carved eyes have a lid ring; paddle fins hang down and back.
- Below the head, a tapering corbel carved with curling wave scrolls carries it on the stem.

Pass 3 (5 Dec, consolidated review: "approved with minor corrections"): the forehead flows into the back of the
head (the block is shorter behind, the brow overlaps it more, and a sloping nape takes the top line down to the
corbel, so no box corner or ledge shows); the eye is a carved almond with upper and lower lids under a brow line
instead of a ball in a ring; the corbel's scrolls are broad carved volutes (a band coiled on a disc, like the Plain
Bow's) with three leaf ribs down its front, as on the sheet. Size, mouth, teeth, fins and mount unchanged.

The head is sculpted from blended volumes and fused (voxel remesh). The corbel, wave scrolls, teeth and eyes are
clean modelled parts added after, so they stay crisp. Rigging cut per part; the back is let into the stem.

  blender -b --factory-startup --python build_whale_fig.py        (writes whale/whale_figurehead.blend)
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figkit as K
from mathutils import Vector

K.clear_scene()
OUT = os.path.join(K.HERE, "whale")
os.makedirs(OUT, exist_ok=True)
F = K.Frame((0, -15.22, 4.04), 8)
B = K.blob_el
els = [
    B(F, 1.06, 0.13, 0, (0.26, 0.68, 0.40), kind="CUBE", round_=0.10),    # the squared head block, brow included (pass 3:
                                                                           # one block, so no ledge; shorter behind)
    B(F, 0.50, 0.22, 0, (0.235, 0.30, 0.27), pitch=-24),                   # the nape: the top line sloping down behind
    B(F, 0.24, 0.0, 0, (0.21, 0.27, 0.28), pitch=-10),                     # the back of the head, rounding down
    B(F, 0.90, -0.40, 0, (0.11, 0.34, 0.07), pitch=-11),                   # the short jaw, ending under the snout
    B(F, 0.98, -0.31, 0, (0.19, 0.38, 0.048), pitch=-3, neg=True),         # the mouth, open only a little
    B(F, 0.34, -0.30, 0.30, (0.04, 0.29, 0.13), pitch=-140, yaw=-22),      # paddle fins, back and down, splayed
    B(F, 0.34, -0.30, -0.30, (0.04, 0.29, 0.13), pitch=-140, yaw=22),
]
head = K.sculpt("WhaleHead", els, resolution=0.018)
head_high, head_low = K.finish(head, voxel=0.013, smooth_iters=3, target_tris=2000)
__import__("bpy").data.objects.remove(head_high)
parts = [head_low]
# pass 3: the fused head's real side at the eye (the volumes add up there), so the carved eye sits on the surface
_HEAD = [((v.co - F.o).dot(F.fwd), (v.co - F.o).dot(F.up), abs(v.co.x)) for v in head_low.data.vertices]
EYE_X = max(x for (a, b, x) in _HEAD if abs(a - 0.55) < 0.06 and abs(b - 0.03) < 0.06)

# teeth: one row of small, even, blunt teeth along the lower jaw
for s in (1, -1):
    for i in range(8):
        base = F.P(0.64 + 0.075 * i, -0.335, s * 0.062)
        parts.append(K.tube("Tooth", [base, base + F.up * 0.042], [0.016, 0.007], resolution=1, bevel_res=1))
# carved eyes (pass 3): an almond eyeball lying along the head, an upper lid (heavier) and a lower lid meeting at
# both corners, and a carved brow line above, as on the sheet
for s in (1, -1):
    c = F.P(0.55, 0.03, s * (EYE_X - 0.012))
    ball = [c + F.fwd * (0.05 * t) for t in (-1.0, -0.6, 0.0, 0.6, 1.0)]
    parts.append(K.tube("Eye", ball, [0.006, 0.022, 0.027, 0.022, 0.006], resolution=2, bevel_res=2))
    for lid, (amp, lift, rad) in (("LidUp", (0.032, 0.004, 0.012)), ("LidLow", (-0.026, -0.003, 0.009))):
        arc = [c + F.side * s * 0.012 + F.fwd * (0.062 * math.cos(t)) + F.up * (amp * math.sin(t) + lift)
               for t in (math.pi * k / 7 for k in range(8))]
        parts.append(K.tube(lid, arc, [rad * (0.45 + 0.55 * math.sin(math.pi * k / 7)) for k in range(8)],
                            resolution=2, bevel_res=1))
    brow = [c + F.side * s * 0.004 + F.fwd * (0.09 * math.cos(t) - 0.01) + F.up * (0.058 * math.sin(t) + 0.012)
            for t in (math.pi * (0.1 + 0.8 * k / 7) for k in range(8))]
    parts.append(K.tube("Brow", brow, [0.012 * (0.4 + 0.6 * math.sin(math.pi * k / 7)) for k in range(8)],
                        resolution=2, bevel_res=1))

# the corbel under the head, tapering to the stem, with curling wave scrolls on its sides
E = 0.06


def corbel_w(z):  # wide under the head, narrowing to a foot on the stem (the sheet's front view)
    return 0.09 + 0.12 * max(0.0, min(1.0, (z - 3.15) / 0.65))


corbel = K.profile_solid("Corbel", [
    (K.stem_y(3.15) + E, 3.15), (K.stem_y(3.5) + E, 3.5), (K.stem_y(3.9) + E, 3.92), (-15.60, 3.95),
    (-15.88, 3.80), (-15.74, 3.52), (-15.48, 3.32), (-15.30, 3.15)], 1.0, bevel=0.02, resolution=3, width_fn=corbel_w)
parts.append(K.cut_clear(corbel))
# pass 3: two broad carved volutes on each side (a band rising from the corbel's foot and coiling 1.25 turns on a
# disc, like the Plain Bow's scroll), the upper one under the head, the lower one nearer the foot; the band's turns
# nearly touch, leaving a narrow carved groove
def volute(name, vc, r0, pitch, turns, lead, xw):
    path, rad = list(lead), [None] * len(lead)
    for i in range(int(turns * 360 / 15) + 1):
        ph = 180 - 15 * i
        r = r0 - pitch * (180 - ph) / 360
        a = math.radians(ph)
        path.append((vc[0] - r * math.sin(a), vc[1] + r * math.cos(a)))
        rad.append(r)
    inward, hw, th = [], [], []
    for i, p in enumerate(path):
        a, b = path[max(0, i - 1)], path[min(len(path) - 1, i + 1)]
        ty, tz = b[0] - a[0], b[1] - a[1]
        ln = math.hypot(ty, tz) or 1.0
        ny, nz = -tz / ln, ty / ln
        if rad[i] is not None:
            if (vc[0] - p[0]) * ny + (vc[1] - p[1]) * nz < 0:
                ny, nz = -ny, -nz
            th.append(0.86 * pitch * (rad[i] / r0) ** 0.15)
            hw.append(xw + 0.05 - 0.02 * (1 - rad[i] / r0))      # 5 cm proud of the corbel: it reads past the fins
        else:
            if ny < 0:                    # in the lead "inside" is aft, towards the stem
                ny, nz = -ny, -nz
            th.append(0.08)
            hw.append(xw + 0.04)
        inward.append((ny, nz))
    out = [K.band(name, path, inward, hw, th, corner=0.016)]
    out.append(K.tube(name + "Disc", [(-xw, vc[0], vc[1]), (xw, vc[0], vc[1])], [r0 - 0.02, r0 - 0.02],
                      resolution=1, bevel_res=3))
    return out


for (nm, vc, r0, pitch, lead) in (
        ("VoluteUp", (-15.76, 3.62), 0.18, 0.10, [(-15.46, 3.36), (-15.56, 3.40), (-15.65, 3.43), (-15.72, 3.44)]),
        ("VoluteLow", (-15.56, 3.34), 0.15, 0.085, [(-15.26, 3.12), (-15.36, 3.15), (-15.45, 3.18), (-15.52, 3.19)])):
    for p in volute(nm, vc, r0, pitch, 1.25, lead, corbel_w(vc[1])):
        parts.append(K.cut_clear(p))
# three leaf ribs down the corbel's front, from under the jaw to the foot: the middle one straight, the outer two
# splaying out over the volutes
front = [(-15.86, 3.84), (-15.80, 3.70), (-15.72, 3.55), (-15.60, 3.42), (-15.46, 3.30), (-15.33, 3.19)]
for xo, rad in ((0.0, 0.032), (0.075, 0.024), (-0.075, 0.024)):
    pts = [Vector((xo * (0.5 + 0.5 * (1 - i / 5)), y - 0.012, z)) for i, (y, z) in enumerate(front)]
    parts.append(K.cut_clear(K.tube("Rib", pts, [rad * (1.0 - 0.6 * i / 5) for i in range(6)], resolution=2,
                                    bevel_res=2)))

SLOTS = ["Paint", "Teeth", "Eye"]                    # Stage B part slots (lids, brow and corbel are painted)
K.tag_parts(parts, [("Tooth", 1), ("Eye", 2)])
ob = K.join("Figurehead_Whale_LOD0", parts)
tris = K.triangles(ob)
lo = Vector([min(v.co[i] for v in ob.data.vertices) for i in range(3)])
hi = Vector([max(v.co[i] for v in ob.data.vertices) for i in range(3)])
K.to_mount_space(ob)
facts = {"name": "The Whale (figurehead)", "pass": 3, "triangles": tris,
         "size_m (x, y, z)": [round(v, 2) for v in hi - lo], "world_bbox_min": [round(v, 3) for v in lo],
         "world_bbox_max": [round(v, 3) for v in hi], "origin": "ATT_Figurehead (25 deg about X)", "slots": SLOTS,
         "build": "head sculpt (fused; pass 3 nape and overlapping brow) + teeth + almond eyes with lids and brow + corbel with banded volutes on discs and leaf ribs; rigging cut per part"}
print("FACT", facts)
K.save(os.path.join(OUT, "whale_figurehead.blend"), [ob], facts, "Figurehead_Whale")
