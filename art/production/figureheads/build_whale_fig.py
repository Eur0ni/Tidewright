"""Figurehead 4: The Whale (carved oak; the living whale in the bay is a separate asset). Pass 2, matched to
art/TIDEWRIGHT_Art_Pack/05_Figureheads/Model_Sheets/whale_four_views.png: an elegant carved ornament, not a sea
monster.

- The head is the sheet's squared block, with a slight overhang at the brow.
- A short, narrow lower jaw opens only a little on one row of small, even, blunt teeth.
- Carved eyes have a lid ring; paddle fins hang down and back.
- Below the head, a tapering corbel carved with curling wave scrolls carries it on the stem.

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
    B(F, 0.92, 0.12, 0, (0.26, 0.78, 0.40), kind="CUBE", round_=0.07),    # the squared head block
    B(F, 1.52, 0.21, 0, (0.25, 0.22, 0.32), kind="CUBE", round_=0.08),    # the brow, a touch forward
    B(F, 0.22, 0.02, 0, (0.22, 0.28, 0.30)),                               # the back of the head, rounding down
    B(F, 0.90, -0.40, 0, (0.11, 0.34, 0.07), pitch=-11),                   # the short jaw, ending under the snout
    B(F, 0.98, -0.31, 0, (0.19, 0.38, 0.048), pitch=-3, neg=True),         # the mouth, open only a little
    B(F, 0.34, -0.30, 0.30, (0.04, 0.29, 0.13), pitch=-140, yaw=-22),      # paddle fins, back and down, splayed
    B(F, 0.34, -0.30, -0.30, (0.04, 0.29, 0.13), pitch=-140, yaw=22),
    B(F, 0.55, 0.03, 0.265, (0.05, 0.06, 0.04), neg=True),                 # eye sockets
    B(F, 0.55, 0.03, -0.265, (0.05, 0.06, 0.04), neg=True),
]
head = K.sculpt("WhaleHead", els, resolution=0.018)
head_high, head_low = K.finish(head, voxel=0.013, smooth_iters=3, target_tris=2000)
__import__("bpy").data.objects.remove(head_high)
parts = [head_low]

# teeth: one row of small, even, blunt teeth along the lower jaw
for s in (1, -1):
    for i in range(8):
        base = F.P(0.64 + 0.075 * i, -0.335, s * 0.062)
        parts.append(K.tube("Tooth", [base, base + F.up * 0.042], [0.016, 0.007], resolution=1, bevel_res=1))
# carved eyes: the ball and a lid ring round it
for s in (1, -1):
    c = F.P(0.55, 0.03, s * 0.255)
    parts.append(K.tube("Eye", [c - F.side * s * 0.02, c + F.side * s * 0.022], [0.034, 0.028], resolution=1, bevel_res=3))
    ring = [c + F.side * s * 0.012 + F.fwd * (0.052 * math.cos(t)) + F.up * (0.040 * math.sin(t))
            for t in (2 * math.pi * k / 12 for k in range(13))]
    parts.append(K.tube("Lid", ring, [0.011] * 13, resolution=2, bevel_res=2, caps=False))

# the corbel under the head, tapering to the stem, with curling wave scrolls on its sides
E = 0.06


def corbel_w(z):  # wide under the head, narrowing to a foot on the stem (the sheet's front view)
    return 0.09 + 0.12 * max(0.0, min(1.0, (z - 3.15) / 0.65))


corbel = K.profile_solid("Corbel", [
    (K.stem_y(3.15) + E, 3.15), (K.stem_y(3.5) + E, 3.5), (K.stem_y(3.9) + E, 3.92), (-15.60, 3.95),
    (-15.88, 3.80), (-15.74, 3.52), (-15.48, 3.32), (-15.30, 3.15)], 1.0, bevel=0.02, resolution=3, width_fn=corbel_w)
parts.append(K.cut_clear(corbel))
for s in (1, -1):  # two big curling wave scrolls on each side, directly under the head
    for (cy, cz, r0, turns) in ((-15.64, 3.70, 0.17, 1.25), (-15.46, 3.42, 0.13, 1.2)):
        x = s * (corbel_w(cz) + 0.014)
        sp = K.spiral_points((cy, cz), x, r0, 0.025, math.radians(70), turns, n=18, clockwise=(s > 0))
        parts.append(K.cut_clear(K.tube("Wave", sp, [0.038 - 0.02 * i / 18 for i in range(19)], resolution=1,
                                        bevel_res=1)))

ob = K.join("Figurehead_Whale_LOD0", parts)
tris = K.triangles(ob)
lo = Vector([min(v.co[i] for v in ob.data.vertices) for i in range(3)])
hi = Vector([max(v.co[i] for v in ob.data.vertices) for i in range(3)])
K.to_mount_space(ob)
facts = {"name": "The Whale (figurehead)", "pass": 2, "triangles": tris,
         "size_m (x, y, z)": [round(v, 2) for v in hi - lo], "world_bbox_min": [round(v, 3) for v in lo],
         "world_bbox_max": [round(v, 3) for v in hi], "origin": "ATT_Figurehead (25 deg about X)",
         "build": "head sculpt (fused) + teeth + eyes and lids + corbel with wave scrolls; rigging cut per part"}
print("FACT", facts)
K.save(os.path.join(OUT, "whale_figurehead.blend"), [ob], facts, "Figurehead_Whale")
