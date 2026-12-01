"""Figurehead 1: Plain Bow. A carved scroll on the stem head, after
art/TIDEWRIGHT_Art_Pack/05_Figureheads/Model_Sheets/plain_bow_four_views.png and Ship_Previews/plain_bow_ship.png.

Built the way a carver lays out a scroll:
- a solid neck whose back is let into the stem;
- one continuous band that rises up the front edge (the throat), rolls forward over the top of the volute and coils
  inward 1.5 turns, a little wider than the neck so it stands proud as the border, with a groove between the turns;
- an eye boss in the middle of the coil, and a plinth at the foot.

  blender -b --factory-startup --python build_plain_bow.py        (writes plain-bow/plain_bow.blend)
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import figkit as K
from mathutils import Vector

K.clear_scene()
OUT = os.path.join(K.HERE, "plain-bow")
os.makedirs(OUT, exist_ok=True)
E = 0.06                 # the back is let 6 cm into the stem
VC = (-15.86, 4.12)      # centre of the coil (world y, z)
R0, PITCH, TURNS = 0.40, 0.165, 1.5


def neck_w(z):           # half width: narrow at the foot, full at the scroll (the sheet's front view)
    t = max(0.0, min(1.0, (z - 2.95) / 1.15))
    return 0.13 + 0.075 * t ** 0.8


# ---- the band's path: up the throat, then round the coil (phi measured from the top, positive towards the bow)
def coil(phi_deg):
    travelled = (180.0 - phi_deg) / 360.0
    r = R0 - PITCH * travelled
    a = math.radians(phi_deg)
    return (VC[0] - r * math.sin(a), VC[1] + r * math.cos(a)), r


throat = [(-15.10, 2.97), (-15.16, 3.08), (-15.28, 3.24), (-15.44, 3.40), (-15.62, 3.55), (-15.78, 3.66)]
path = list(throat)
radii = [None] * len(throat)
phis = [180 - i * 7.5 for i in range(int(TURNS * 360 / 7.5) + 1)]  # 180 (bottom) -> 90 (bow side) -> 0 (top) -> ...
for ph in phis:
    p, r = coil(ph)
    path.append(p)
    radii.append(r)

# inward direction at each station: towards the stem in the throat, towards the coil's centre on the coil
inward = []
for i, p in enumerate(path):
    a = path[max(0, i - 1)]
    b = path[min(len(path) - 1, i + 1)]
    ty, tz = b[0] - a[0], b[1] - a[1]
    ln = math.hypot(ty, tz) or 1.0
    ny, nz = -tz / ln, ty / ln          # tangent turned 90 deg; flip it to point inside
    if radii[i] is not None:
        if (VC[0] - p[0]) * ny + (VC[1] - p[1]) * nz < 0:
            ny, nz = -ny, -nz
    else:
        if ny < 0:                      # in the throat "inside" is aft (towards the stem, +y)
            ny, nz = -ny, -nz
    inward.append((ny, nz))

half_w, thick = [], []
for i, p in enumerate(path):
    if radii[i] is None:
        half_w.append(neck_w(p[1]) + 0.022)
        thick.append(0.14)
    else:
        f = radii[i] / R0
        half_w.append(neck_w(4.1) + 0.030 - 0.025 * (1 - f))
        thick.append(0.86 * PITCH * f ** 0.15)  # turns nearly touch: a narrow carved groove between them
band = K.band("Band", path, inward, half_w, thick, corner=0.024)

# ---- the neck: the solid between the stem and the band, finishing under the coil
neck_outline = [
    (K.stem_y(2.95) + E, 2.95), (K.stem_y(3.40) + E, 3.40), (K.stem_y(3.85) + E, 3.85), (K.stem_y(4.0) + E, 4.05),
    (-15.10, 4.30), (-15.35, 4.42), (-15.62, 4.40), (-15.72, 4.20), (-15.70, 3.92), (-15.62, 3.62),
    (-15.42, 3.42), (-15.26, 3.24), (-15.16, 3.07), (-15.10, 2.95),
]
neck = K.profile_solid("Neck", neck_outline, 1.0, bevel=0.02, resolution=4, width_fn=lambda z: neck_w(z))

# ---- the eye of the coil: a turned boss on each side, and a plinth at the foot
eye_r = R0 - PITCH * TURNS - 0.02
# the volute is a solid disc; the band coils on its faces (so the grooves are recesses, never holes)
disc = K.tube("Disc", [(-neck_w(4.12), VC[0], VC[1]), (neck_w(4.12), VC[0], VC[1])], [R0 - 0.03, R0 - 0.03],
              resolution=1, bevel_res=6)
parts = [neck, band, disc]
for side in (1, -1):
    x = side * (neck_w(4.12) + 0.005)
    parts.append(K.tube("Eye%+d" % side, [(x - side * 0.04, VC[0], VC[1]), (x + side * 0.05, VC[0], VC[1])],
                        [eye_r * 0.9, eye_r * 0.75], resolution=2, bevel_res=3))
parts.append(K.profile_solid("Plinth", [(K.stem_y(2.94) + E, 2.94), (K.stem_y(3.02) + E, 3.02), (-15.12, 3.02),
                                        (-15.10, 2.94)], 0.155, bevel=0.010, resolution=1, sharp=True))

ob = K.join("Figurehead_PlainBow_LOD0", parts)
tris = K.triangles(ob)
lo = Vector([min(v.co[i] for v in ob.data.vertices) for i in range(3)])
hi = Vector([max(v.co[i] for v in ob.data.vertices) for i in range(3)])
K.to_mount_space(ob)
facts = {"name": "Plain Bow", "triangles": tris, "size_m (x, y, z)": [round(v, 2) for v in hi - lo],
         "world_bbox_min": [round(v, 3) for v in lo], "world_bbox_max": [round(v, 3) for v in hi],
         "origin": "ATT_Figurehead (25 deg about X)", "studs_per_m": 0.4261,
         "build": "neck (profile) + one swept band (throat and a 1.5-turn coil) + eye bosses + plinth"}
print("FACT", facts)
K.save(os.path.join(OUT, "plain_bow.blend"), [ob], facts, "Figurehead_PlainBow")
