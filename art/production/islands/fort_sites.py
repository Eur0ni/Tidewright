"""Ground under candidate fort sites (no geometry, no render): for each island kind and site, the highest and lowest
ground under the bastion trace, how much of it is land, and how tall the foundation would be on the low side.
Used to pick the fort construction sites of kit v6 (forts appear only when a player builds one).
Run: blender -b --factory-startup --python fort_sites.py
"""
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_kit_v5 as KIT
import settle_v4 as S4

V = KIT.LF.V
CANDIDATES = {
    "home": [("east headland", V(11.2, -7.6), 5.0), ("west hill", V(-9.0, 4.0), 5.0), ("north hill", V(4.0, 8.6), 5.4),
             ("east shoulder", V(11.0, 2.0), 5.0)],
    "great": [("NE hill", V(7.6, 6.0), 6.0), ("NE hill top", V(8.5, 7.0), 5.6), ("east headland", V(10.6, -6.0), 4.6)],
    "cove": [("west hill", V(-7.4, 2.2), 4.2), ("east hill", V(7.2, 2.0), 4.2), ("west point", V(-8.6, -4.0), 3.8)],
    "reef": [("main rise", V(2.5, -0.8), 4.0), ("west rise", V(-4.5, 3.0), 3.8), ("east end", V(7.2, 5.6), 3.6),
             ("south-west", V(-6.0, -5.2), 3.4)],
}

for kind, cands in CANDIDATES.items():
    L, plan = getattr(KIT, kind)()
    plan.pop("fort", None)
    KIT.plan_island(L, plan)                                        # quays, pads and the rest, but no fort pad
    for name, c, Rf in cands:
        gd = (plan["anchor"] - c) if plan.get("anchor") is not None else V(0, -1)
        yaw = math.atan2(gd.y, gd.x) + math.pi / 5
        tr = S4.bastion_trace(c, Rf, 5, yaw)
        inner = S4.scale_from(c, tr, -1.05)
        samp = [c] + inner + [c + (p - c) * 0.5 for p in tr]
        hi = max(L.height(p.x, p.y) for p in samp)
        base = [L.height(p.x, p.y) for p in S4.scale_from(c, tr, 0.5)]
        land = sum(1 for h in base if h > 0.05) / len(base)
        z = max(hi - 1.05, 0.35)
        dist = c.length + Rf
        print("SITE %-5s %-14s hi %5.2f  low %5.2f  land %3.0f%%  foundation %4.1f  reach %4.1f/%4.1f" % (
            kind, name, hi, min(base), land * 100, z - 0.5 - min(base) + 0.6, dist, KIT.SIZE[kind] * 1.12 + 3 - 1.6))
print("DONE")
