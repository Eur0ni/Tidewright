"""Figurehead 6: The Kraken. After art/TIDEWRIGHT_Art_Pack/05_Figureheads/Model_Sheets/kraken_four_views.png:
a carved octopus-like kraken: a domed mantle leaning back, big lidded eyes, and eight arms that curl into
spirals (two up beside the head, two outward at the middle, two down the corbel, two wrapping back to the stem).

The mantle and the arms (tapering tubes ending in spirals) are fused into one carved surface; the eyes and lids are
crisp parts; the corbel carries it on the stem. Rigging cut per part.

  blender -b --factory-startup --python build_kraken_fig.py        (writes kraken/kraken_figurehead.blend)
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figkit as K
from mathutils import Vector

K.clear_scene()
OUT = os.path.join(K.HERE, "kraken")
os.makedirs(OUT, exist_ok=True)
F = K.Frame((0, -15.24, 3.95), 10)
B = K.blob_el
mantle = K.sculpt("Mantle", [
    B(F, 0.62, 0.42, 0, (0.23, 0.24, 0.31), pitch=32),   # the dome, leaning back
    B(F, 0.80, 0.10, 0, (0.24, 0.20, 0.20)),             # the head, where the eyes sit
], resolution=0.016)


def arm(name, start, mid, curl_centre, curl_r, side, plane="side", turns=1.15, r0=0.105):
    """A tapering arm from under the head out to a spiral curl. plane 'side' curls in the side view (a, b);
    'front' curls in the front view (b, c)."""
    pts = [F.P(*start), F.P(*mid)]
    ca, cb, cc = curl_centre
    for i in range(14):
        t = i / 13
        ang = math.radians(200 - 360 * turns * t) * (1 if side >= 0 else -1)
        r = curl_r * (1 - 0.72 * t)
        if plane == "side":
            pts.append(F.P(ca + r * math.cos(ang), cb + r * math.sin(ang), cc))
        else:
            pts.append(F.P(ca, cb + r * math.sin(ang), cc + r * math.cos(ang) * (1 if side >= 0 else -1)))
    radii = [r0, r0 * 0.85] + [r0 * 0.75 * (1 - 0.8 * i / 13) + 0.012 for i in range(14)]
    return K.tube(name, pts, radii, resolution=3, bevel_res=3)


arms = []
for s in (1, -1):
    arms.append(arm("ArmUp", (0.86, 0.0, s * 0.10), (0.85, 0.05, s * 0.32), (0.74, 0.30, s * 0.42), 0.17, s, "front"))
    arms.append(arm("ArmOut", (0.86, -0.04, s * 0.12), (0.70, -0.18, s * 0.33), (0.58, -0.38, s * 0.38), 0.16, s, "front"))
    arms.append(arm("ArmDown", (0.84, -0.06, s * 0.06), (0.62, -0.38, s * 0.10), (0.42, -0.64, s * 0.12), 0.14, s, "side"))
    arms.append(arm("ArmBack", (0.80, -0.02, s * 0.15), (0.45, -0.10, s * 0.26), (0.18, -0.28, s * 0.24), 0.10, s, "side",
                    r0=0.065))
raw = K.join("KrakenRaw", [mantle] + arms)
high, low = K.finish(raw, voxel=0.012, smooth_iters=2, target_tris=3400)
__import__("bpy").data.objects.remove(high)
parts = [low]

for s in (1, -1):                        # big round eyes with a heavy lid ring
    c = F.P(0.99, 0.14, s * 0.215)
    parts.append(K.tube("Eye", [c - F.side * s * 0.03, c + F.side * s * 0.015], [0.048, 0.04], resolution=1, bevel_res=3))
    ring = [c + F.fwd * (0.062 * math.cos(t)) + F.up * (0.054 * math.sin(t))
            for t in (2 * math.pi * k / 12 for k in range(13))]
    parts.append(K.tube("Lid", ring, [0.013] * 13, resolution=2, bevel_res=2, caps=False))

E = 0.06


def corbel_w(z):
    return 0.10 + 0.08 * max(0.0, min(1.0, (z - 3.10) / 0.6))


parts.append(K.cut_clear(K.profile_solid("Corbel", [
    (K.stem_y(3.10) + E, 3.10), (K.stem_y(3.5) + E, 3.5), (K.stem_y(3.85) + E, 3.88), (-15.45, 3.86),
    (-15.62, 3.62), (-15.48, 3.36), (-15.34, 3.20), (-15.25, 3.10)], 1.0, bevel=0.02, resolution=3, width_fn=corbel_w)))

ob = K.join("Figurehead_Kraken_LOD0", parts)
tris = K.triangles(ob)
lo = Vector([min(v.co[i] for v in ob.data.vertices) for i in range(3)])
hi = Vector([max(v.co[i] for v in ob.data.vertices) for i in range(3)])
K.to_mount_space(ob)
facts = {"name": "The Kraken", "triangles": tris, "size_m (x, y, z)": [round(v, 2) for v in hi - lo],
         "world_bbox_min": [round(v, 3) for v in lo], "world_bbox_max": [round(v, 3) for v in hi],
         "origin": "ATT_Figurehead (25 deg about X)",
         "build": "mantle + eight curling arms (fused) + eyes and lids + corbel; rigging cut"}
print("FACT", facts)
K.save(os.path.join(OUT, "kraken_figurehead.blend"), [ob], facts, "Figurehead_Kraken")
