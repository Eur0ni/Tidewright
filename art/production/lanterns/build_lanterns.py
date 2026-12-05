"""The six stern lanterns, after art/TIDEWRIGHT_Art_Pack/06_Lanterns/Model_Sheets (front, side and top views) and
Ship_Previews (how they hang on the ship). Stage A: geometry only.

Each model is the lantern AND what holds it, ready to swap at ATT_Lantern_Stern (the top of the taffrail rail):
- Brass, Sea Green, Harbor Red, Moonlight, Storm hang from a forged iron gooseneck that clamps the rail and reaches
  0.62 m aft, so the lantern hangs free behind the stern (Ship_Previews/brass_lantern_ship.png).
- Twin Lanterns: the iron bar bracket from its sheet (backplate, square bar with faceted ends, scrolls, strap
  collars). On the ship the bar runs along the taffrail and the two lanterns hang at the quarters, above the Port and
  Starboard lantern mounts (Ship_Previews/twin_lanterns_ship.png); two stays carry the long bar.
Sizes are measured off the sheets (pixels to metres) at a real stern-lantern scale for this 40 m ship: about 1.1-1.3 m
tall, 0.55-0.66 m wide.

  blender -b --factory-startup --python build_lanterns.py -- [names...]      (default: all six)
writes <name>/<name>_lantern.blend and <name>/<name>_lantern-facts.json
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lankit as K
import lods
import bmesh
from mathutils import Vector, Matrix

X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))


# ------------------------------------------------------------------ shared pieces
def solid(G, mat, profile, n, flat=True, centre=(0, 0, 0), phase=None):
    """A closed solid of revolution from a profile that starts and ends on the axis."""
    pr = [(0.0, profile[0][1])] + list(profile) + [(0.0, profile[-1][1])]
    K.lathe(G[mat], pr, n, centre, flat=flat, phase=phase)


def shell(G, mat, n, r_bot, r_top, z0, z1, t=0.006, flat=True, phase=None):
    """A thin closed shell (glass): outer surface r, inner r - t, open top and bottom joined into a band."""
    K.lathe(G[mat], [(r_bot - t, z0), (r_bot, z0), (r_top, z1), (r_top - t, z1)], n, flat=flat, phase=phase, loop=True)


def posts(G, mat, n, r_bot, r_top, z0, z1, w, t, out=0.0, phase=None):
    """Corner posts of an n-sided body (r = apothem of the glass), proud by `out`."""
    cb, _ = K.ngon_corners(n, r_bot, z0, phase=phase)
    ct, _ = K.ngon_corners(n, r_top, z1, phase=phase)
    for a, b in zip(cb, ct):
        ra = Vector((a.x, a.y, 0)).normalized()
        K.beam(G[mat], a + ra * out, b + ra * out, t, w, up=ra)


def ribs(G, mat, n, r0, z0, r1, z1, w, t, phase=None):
    """Straps down the corners of a roof, from the eave (apothem r0 at z0) to the top (r1 at z1)."""
    c0, _ = K.ngon_corners(n, r0, z0, phase=phase)
    c1, _ = K.ngon_corners(n, r1, z1, phase=phase)
    for a, b in zip(c0, c1):
        ra = Vector((a.x, a.y, 0)).normalized()
        d = (b - a).normalized()
        nrm = (ra - d * ra.dot(d)).normalized()
        K.beam(G[mat], a + nrm * (t * 0.3), b + nrm * (t * 0.3), t, w, up=nrm)


def band_rivets(G, mat, n, r, z, rr, corners=True, mids=False, pair=None, phase=None):
    cs, fl = K.ngon_corners(n, r, z, phase=phase)
    R = r / math.cos(math.pi / n)
    for i in range(n):
        if corners:
            c = cs[i]
            ra = Vector((c.x, c.y, 0)).normalized()
            K.rivet(G[mat], c + ra * 0.002, ra, rr)
        if mids:
            K.rivet(G[mat], fl[i] * r + Vector((0, 0, z)), fl[i], rr)
        if pair:                       # two rivets on each flat, `pair` (0-1) of the way from its centre to the corners
            a, b = cs[i], cs[(i + 1) % n]
            m = (a + b) / 2
            for s in (-1, 1):
                p = m + (b - a) * (s * pair / 2)
                K.rivet(G[mat], p, fl[i], rr)


def ring_handle(G, mat, z_centre, R, r, plane_normal=Y, n_major=18):
    K.torus(G[mat], (0, 0, z_centre), plane_normal, R, r, n_major, 6)


def barrel(G, mat, centre, axis, r, half, n=10):
    a = Vector(axis).normalized()
    c = Vector(centre)
    K.lathe(G[mat], [(0, -half), (r * 0.85, -half), (r, -half + r * 0.2), (r, half - r * 0.2), (r * 0.85, half), (0, half)],
            n, c, axis=a, flat=False)


def door(G, mat, n, r, z0, z1, rr=0.012):
    """The access door is the aft (+Y) pane: two hinge knuckles with leaves on one corner post, a latch on the other."""
    K.TAG = 1                                           # hinges and latch: close-up detail (LOD1 drops them)
    cs, _ = K.ngon_corners(n, r, 0.0)
    fc = [c for c in cs if c.y > 0]
    hinge, latch = max(fc, key=lambda c: c.x), min(fc, key=lambda c: c.x)
    e = (latch - hinge).normalized()
    out = Vector((0, 1, 0))
    for zz in (z0 + 0.22 * (z1 - z0), z1 - 0.22 * (z1 - z0)):
        p = hinge + out * 0.03 + Z * zz
        barrel(G, mat, p, Z, rr, 0.03, n=8)
        K.box(G[mat], p + e * 0.03 - out * 0.008, e, out, Z, 0.03, 0.004, 0.022)
    p = latch + out * 0.022 + Z * ((z0 + z1) / 2) - e * 0.03
    K.box(G[mat], p, e, out, Z, 0.022, 0.006, 0.012)
    barrel(G, mat, p + out * 0.012, out, 0.009, 0.008, n=8)
    K.TAG = 0


# ------------------------------------------------------------------ the six lanterns (local frame: z = 0 at the bottom)
def brass():
    """Hexagonal brass lantern: riveted bands, corner posts, clear glass, hex roof with corner straps, a round vented
    chimney, a flared cap and a big ring on a barrel knuckle. 1.14 m tall, 0.6 m across."""
    G = K.Geo()
    solid(G, "Frame", [(0.262, 0.0), (0.275, 0.012), (0.275, 0.093), (0.262, 0.105)], 6)          # base band
    shell(G, "Glass", 6, 0.252, 0.252, 0.105, 0.59)
    posts(G, "Frame", 6, 0.252, 0.252, 0.105, 0.59, 0.04, 0.034, out=0.006)
    solid(G, "Frame", [(0.262, 0.59), (0.272, 0.598), (0.272, 0.637), (0.262, 0.645)], 6)        # top band
    solid(G, "Frame", [(0.268, 0.645), (0.150, 0.75)], 6)                                          # roof
    ribs(G, "Frame", 6, 0.268, 0.645, 0.150, 0.75, 0.034, 0.014)
    band_rivets(G, "Frame", 6, 0.275, 0.052, 0.016, corners=True, mids=True)
    band_rivets(G, "Frame", 6, 0.272, 0.617, 0.016, corners=True)
    solid(G, "Frame", [(0.150, 0.75), (0.150, 0.762)], 20, flat=False)                             # drum collar
    G.objs.append(K.vent_drum("Drum", 20, 0.142, 0.012, 0.762, 0.83, 10, 0.022, 0.05, 0.796, flat=False))
    solid(G, "Frame", [(0.158, 0.83), (0.158, 0.845), (0.07, 0.905), (0.055, 0.915)], 20, flat=False)  # flared cap
    solid(G, "Frame", [(0.05, 0.915), (0.05, 0.952), (0.04, 0.962)], 16, flat=False)                # boss
    barrel(G, "Frame", (0, 0, 0.978), X, 0.018, 0.03)
    ring_handle(G, "Frame", 1.055, 0.07, 0.0125)
    door(G, "Frame", 6, 0.262, 0.105, 0.59)
    glow = K.lamp(G, 0.105, 1.15)
    return G, {"hang": 1.125, "hang_r": 0.0125, "glow": [glow], "radius": 0.32}


def sea_green():
    """Hexagonal bronze lantern with green glass in framed panes: deep riveted bands top and bottom (two rivets each
    side of every corner), a short hex roof, a round vented drum, a dome and a ring. 1.12 m tall, 0.65 m across."""
    G = K.Geo()
    solid(G, "Frame", [(0.235, 0.0), (0.262, 0.045), (0.262, 0.053)], 6)                            # tapered foot
    solid(G, "Frame", [(0.292, 0.053), (0.300, 0.061), (0.300, 0.119), (0.292, 0.127)], 6)          # bottom band
    shell(G, "Glass", 6, 0.262, 0.262, 0.127, 0.549)
    posts(G, "Frame", 6, 0.262, 0.262, 0.127, 0.549, 0.052, 0.03, out=0.008)
    _, fl = K.ngon_corners(6, 0.262, 0.0)
    cs0, _ = K.ngon_corners(6, 0.266, 0.0)
    for i in range(6):                                  # each pane sits in its own inner frame (a bead round the glass)
        a, b = cs0[i], cs0[(i + 1) % 6]
        e = (b - a).normalized()
        f = fl[i]
        half = (b - a).length / 2 - 0.045
        m = (a + b) / 2
        for zz in (0.142, 0.534):
            K.beam(G["Frame"], m - e * half + Z * zz, m + e * half + Z * zz, 0.012, 0.02, up=f)
        for s in (-1, 1):
            p = m + e * (s * (half - 0.01))
            K.beam(G["Frame"], p + Z * 0.142, p + Z * 0.534, 0.012, 0.02, up=f)
    solid(G, "Frame", [(0.292, 0.549), (0.300, 0.557), (0.300, 0.615), (0.292, 0.623)], 6)          # top band
    solid(G, "Frame", [(0.285, 0.623), (0.165, 0.735)], 6)                                          # roof
    ribs(G, "Frame", 6, 0.285, 0.623, 0.165, 0.735, 0.036, 0.014)
    band_rivets(G, "Frame", 6, 0.300, 0.09, 0.018, corners=False, pair=0.78)
    band_rivets(G, "Frame", 6, 0.300, 0.586, 0.018, corners=False, pair=0.78)
    band_rivets(G, "Frame", 6, 0.287, 0.632, 0.015, corners=True)
    solid(G, "Frame", [(0.158, 0.735), (0.158, 0.75)], 20, flat=False)
    G.objs.append(K.vent_drum("Drum", 20, 0.148, 0.012, 0.75, 0.823, 9, 0.024, 0.048, 0.786, flat=False))
    dome = [(0.155, 0.823), (0.155, 0.836)] + [(0.135 * math.cos(math.radians(a)), 0.836 + 0.085 * math.sin(math.radians(a)))
                                               for a in (0, 25, 50, 70, 85)]
    solid(G, "Frame", dome, 20, flat=False)
    solid(G, "Frame", [(0.035, 0.915), (0.035, 0.94), (0.028, 0.948)], 12, flat=False)
    barrel(G, "Frame", (0, 0, 0.962), X, 0.018, 0.034)
    ring_handle(G, "Frame", 1.045, 0.07, 0.0125)
    door(G, "Frame", 6, 0.27, 0.127, 0.549)
    glow = K.lamp(G, 0.127, 1.1)
    return G, {"hang": 1.115, "hang_r": 0.0125, "glow": [glow], "radius": 0.35}


def harbor_red():
    """Copper lantern with red glass and a brass frame: a round copper base with brass rings, brass straps up every
    corner and round the glass, riveted at the crossings, a copper hex roof, a tall vented copper drum, a stepped dome
    and a tall brass bail on pivot lugs. 1.16 m tall, 0.6 m across."""
    G = K.Geo()
    solid(G, "Trim", [(0.272, 0.0), (0.272, 0.028), (0.262, 0.033)], 20, flat=False)               # base: brass foot ring
    solid(G, "Frame", [(0.258, 0.033), (0.258, 0.098), (0.266, 0.103)], 20, flat=False)            # copper drum
    solid(G, "Trim", [(0.27, 0.103), (0.27, 0.115)], 20, flat=False)
    solid(G, "Trim", [(0.258, 0.115), (0.264, 0.12), (0.264, 0.143), (0.258, 0.148)], 6)            # bottom band
    shell(G, "Glass", 6, 0.252, 0.252, 0.148, 0.56)
    posts(G, "Frame", 6, 0.252, 0.252, 0.148, 0.56, 0.03, 0.026, out=0.004)                         # copper corners
    _, fl = K.ngon_corners(6, 0.252, 0.0)
    cs0, _ = K.ngon_corners(6, 0.254, 0.0)
    for i in range(6):                                  # brass straps: up both sides of each pane and across it
        a, b = cs0[i], cs0[(i + 1) % 6]
        e = (b - a).normalized()
        f = fl[i]
        half = (b - a).length / 2
        m = (a + b) / 2 + f * 0.004
        for s in (-1, 1):
            p = m + e * (s * (half - 0.04))
            K.beam(G["Trim"], p + Z * 0.15, p + Z * 0.558, 0.012, 0.026, up=f)
            for zz in (0.17, 0.538):
                K.rivet(G["Trim"], p + Z * zz + f * 0.006, f, 0.012)
        for zz in (0.17, 0.538):
            K.beam(G["Trim"], m - e * (half - 0.02) + Z * zz, m + e * (half - 0.02) + Z * zz, 0.012, 0.024, up=f)
    solid(G, "Trim", [(0.262, 0.56), (0.27, 0.566), (0.27, 0.611), (0.262, 0.617)], 6)               # top band
    band_rivets(G, "Trim", 6, 0.27, 0.588, 0.013, corners=True)
    band_rivets(G, "Trim", 6, 0.264, 0.131, 0.012, corners=True)
    solid(G, "Frame", [(0.266, 0.617), (0.158, 0.733)], 6)                                           # copper roof
    ribs(G, "Frame", 6, 0.266, 0.617, 0.158, 0.733, 0.03, 0.012)
    G.objs.append(K.vent_drum("Drum", 20, 0.148, 0.012, 0.733, 0.854, 9, 0.026, 0.06, 0.79, flat=False))
    solid(G, "Frame", [(0.155, 0.854), (0.155, 0.866), (0.125, 0.869), (0.125, 0.884), (0.097, 0.887), (0.097, 0.9)]
          + [(0.08 * math.cos(math.radians(a)), 0.9 + 0.045 * math.sin(math.radians(a))) for a in (0, 30, 60, 85)],
          20, flat=False)                                                                            # stepped dome
    piv = 0.896
    for s in (-1, 1):                                   # pivot lugs, pins, and the bail's eyes round them
        K.box(G["Trim"], (s * 0.12, 0, piv), X, Y, Z, 0.03, 0.013, 0.022)
        barrel(G, "Trim", (s * 0.158, 0, piv), X, 0.011, 0.016, n=8)
        K.torus(G["Trim"], (s * 0.158, 0, piv), X, 0.017, 0.006, 10, 6)
    legs = 1.01
    path = [Vector((-0.158, 0, piv + 0.017))] + [Vector((-0.158, 0, legs))]
    path += K.arc((0, 0, legs), X, Z, 0.158, 180, 0, 14)[1:-1]
    path += [Vector((0.158, 0, legs)), Vector((0.158, 0, piv + 0.017))]
    K.tube(G["Trim"], path, 0.012, n=8, up=Y)
    door(G, "Trim", 6, 0.262, 0.148, 0.56, 0.011)
    glow = K.lamp(G, 0.148, 1.1)
    return G, {"hang": legs + 0.158, "hang_r": 0.012, "glow": [glow], "radius": 0.31}


def moonlight():
    """Round pewter lantern with frosted pale-blue glass: a riveted round base, a faceted glass cylinder in a cage
    (four bowed bars and two hoops, riveted at the crossings), a riveted cone roof, a square-windowed drum, a cone cap,
    a chain link and an S-hook. 1.30 m tall, 0.55 m across."""
    G = K.Geo()
    solid(G, "Frame", [(0.274, 0.0), (0.274, 0.024), (0.255, 0.03), (0.255, 0.1), (0.264, 0.106), (0.264, 0.133)],
          20, flat=False)
    for i in range(8):
        a = math.radians(22.5 + 45 * i)
        d = Vector((math.cos(a), math.sin(a), 0))
        K.rivet(G["Frame"], d * 0.264 + Z * 0.12, d, 0.012)
    shell(G, "Glass", 12, 0.228, 0.228, 0.133, 0.68)
    solid(G, "Frame", [(0.24, 0.133), (0.24, 0.141)], 20, flat=False)
    for i in range(4):                                  # the cage: four bars with rounded corners top and bottom
        a = math.radians(90 * i)
        d = Vector((math.cos(a), math.sin(a), 0))
        prof = [(0.20, 0.135), (0.234, 0.15), (0.251, 0.19), (0.251, 0.62), (0.234, 0.66), (0.20, 0.69)]
        K.sweep(G["Frame"], [d * r + Z * z for r, z in prof], K.chamfer_rect(0.014, 0.026), up=d)
    for zz in (0.274, 0.522):                           # the hoops
        K.lathe(G["Frame"], [(0.25, zz - 0.012), (0.262, zz - 0.012), (0.262, zz + 0.012), (0.25, zz + 0.012)], 24,
                flat=False, loop=True)
        for i in range(4):
            a = math.radians(90 * i)
            d = Vector((math.cos(a), math.sin(a), 0))
            K.rivet(G["Frame"], d * 0.262 + Z * zz, d, 0.014)
    solid(G, "Frame", [(0.262, 0.68), (0.262, 0.71)], 20, flat=False)                                # top band
    solid(G, "Frame", [(0.274, 0.71), (0.274, 0.722), (0.10, 0.81)], 20, flat=False)                  # cone roof
    for i in range(8):
        a = math.radians(22.5 + 45 * i)
        d = Vector((math.cos(a), math.sin(a), 0))
        nrm = (d * 0.088 + Z * 0.174).normalized()
        K.rivet(G["Frame"], d * 0.215 + Z * 0.7505 + nrm * 0.001, nrm, 0.012)
    G.objs.append(K.vent_drum("Drum", 20, 0.097, 0.01, 0.81, 0.917, 8, 0.026, 0.036, 0.866, flat=False, round_ends=False))
    solid(G, "Frame", [(0.12, 0.917), (0.12, 0.929), (0.035, 0.995), (0.03, 1.0)], 20, flat=False)    # cone cap
    K.torus(G["Frame"], (0, 0, 1.012), Y, 0.016, 0.007, 10, 6)                                      # cap eye
    link = [Vector((0, 0.022 * math.cos(t), 1.045 + 0.036 * math.sin(t))) for t in
            (2 * math.pi * k / 16 for k in range(16))]
    K.tube(G["Frame"], link, 0.007, n=6, closed=True, up=X)                                          # chain link
    K.torus(G["Frame"], (0, 0, 1.078), Y, 0.015, 0.007, 10, 6)                                       # hook's eye
    zc, rc = 1.19, 0.065
    path = [Vector((0, 0, 1.093)), Vector((0, 0, 1.115)), Vector((0.02, 0, 1.145)), Vector((0.05, 0, 1.17))]
    path += K.arc((0, 0, zc), X, Z, rc, 10, 228, 18)
    K.tube(G["Frame"], path, 0.012, n=8, up=Y)
    tip = path[-1]
    solid(G, "Frame", [(0.018 * math.sin(math.radians(a)), -0.018 * math.cos(math.radians(a))) for a in (20, 60, 100, 140, 165)],
          8, flat=False, centre=tip)
    glow = K.lamp(G, 0.141, 1.1)
    return G, {"hang": zc + rc, "hang_r": 0.012, "glow": [glow], "radius": 0.28}


def storm():
    """Heavy hexagonal iron storm lantern: a stepped riveted plinth, thick corner posts, guard bars across every face
    in two rows (glass in three rows), a tall strapped and riveted hex roof, a hex vented drum, a low pyramid cap and a
    square bail with a grip sleeve on hex-nut pivots. 1.21 m tall, 0.66 m across."""
    G = K.Geo()
    solid(G, "Frame", [(0.30, 0.0), (0.30, 0.048), (0.29, 0.056), (0.284, 0.06), (0.284, 0.089)], 6)  # plinth
    band_rivets(G, "Frame", 6, 0.30, 0.026, 0.014, corners=False, pair=0.6)
    shell(G, "Glass", 6, 0.268, 0.268, 0.089, 0.64)
    posts(G, "Frame", 6, 0.268, 0.268, 0.089, 0.64, 0.056, 0.04, out=0.01)
    _, fl = K.ngon_corners(6, 0.268, 0.0)
    cs0, _ = K.ngon_corners(6, 0.276, 0.0)
    for i in range(6):                                  # two guard bars across each face
        a, b = cs0[i], cs0[(i + 1) % 6]
        f = fl[i]
        for zz in (0.27, 0.46):
            K.beam(G["Frame"], a + Z * zz, b + Z * zz, 0.02, 0.034, up=f)
    cs1, _ = K.ngon_corners(6, 0.268, 0.0)
    for c in cs1:                                       # rivets on the posts where the bars cross
        ra = Vector((c.x, c.y, 0)).normalized()
        for zz in (0.27, 0.46):
            K.rivet(G["Frame"], c + ra * 0.03 + Z * zz, ra, 0.014)
    solid(G, "Frame", [(0.296, 0.64), (0.302, 0.646), (0.302, 0.661), (0.296, 0.667)], 6)             # top band
    solid(G, "Frame", [(0.300, 0.667), (0.150, 0.872)], 6)                                           # tall roof
    ribs(G, "Frame", 6, 0.300, 0.667, 0.150, 0.872, 0.04, 0.016)
    c0, fr = K.ngon_corners(6, 0.300, 0.667)
    c1, _ = K.ngon_corners(6, 0.150, 0.872)
    for i in range(6):                                  # rivets along each roof strap and at the middle of each face
        a, b = c0[i], c1[i]
        ra = Vector((a.x, a.y, 0)).normalized()
        d = (b - a).normalized()
        nrm = (ra - d * ra.dot(d)).normalized()
        for t in (0.25, 0.6):
            K.rivet(G["Frame"], a.lerp(b, t) + nrm * 0.011, nrm, 0.011)
        fa, fb = (c0[i] + c0[(i + 1) % 6]) / 2, (c1[i] + c1[(i + 1) % 6]) / 2
        fn = (fr[i] * 0.205 + Z * 0.150).normalized()
        K.rivet(G["Frame"], fa.lerp(fb, 0.3) + fn * 0.001, fn, 0.011)
    G.objs.append(K.vent_drum("Drum", 6, 0.146, 0.012, 0.872, 0.97, 12, 0.022, 0.05, 0.92, round_ends=False,
                              slot_phase=15))
    solid(G, "Frame", [(0.162, 0.97), (0.162, 0.985), (0.03, 1.05)], 6)                              # pyramid cap
    solid(G, "Frame", [(0.022, 1.05), (0.022, 1.06), (0.012, 1.068)], 8, flat=False)
    piv = 0.92
    for s in (-1, 1):                                   # pivot lugs with hex nuts at the drum's corners
        K.box(G["Frame"], (s * 0.175, 0, piv), X, Y, Z, 0.025, 0.018, 0.03)
        K.torus(G["Frame"], (s * 0.212, 0, piv), X, 0.02, 0.008, 10, 6)
        K.lathe(G["Frame"], [(0, 0), (0.024, 0), (0.024, 0.018), (0, 0.018)], 6, (s * 0.222, 0, piv), axis=(s, 0, 0))
    top, rr = 1.195, 0.055
    path = [Vector((-0.212, 0, piv + 0.02)), Vector((-0.212, 0, top - rr))]
    path += K.arc((-0.212 + rr, 0, top - rr), X, Z, rr, 180, 90, 6)[1:]
    path += K.arc((0.212 - rr, 0, top - rr), X, Z, rr, 90, 0, 6)
    path += [Vector((0.212, 0, piv + 0.02))]
    K.tube(G["Frame"], path, 0.013, n=8, up=Y)
    barrel(G, "Frame", (0, 0, top), X, 0.022, 0.1, n=10)                                             # grip sleeve
    for s in (-1, 1):
        K.lathe(G["Frame"], [(0, -0.008), (0.027, -0.008), (0.027, 0.008), (0, 0.008)], 6, (s * 0.108, 0, top), axis=X)
    door(G, "Frame", 6, 0.284, 0.089, 0.64, 0.014)
    glow = K.lamp(G, 0.089, 1.15)
    return G, {"hang": top, "hang_r": 0.022, "glow": [glow], "radius": 0.35}


def twin_lantern(G):
    """One of the Twin Lanterns: octagonal brass, tapered body (wider at the top), frosted glass, a flared roof, a
    vented drum, a dome and a ring. 0.84 m tall, 0.46 m across the eaves."""
    solid(G, "Frame", [(0.13, 0.0), (0.168, 0.06), (0.176, 0.066)], 8)                               # tapered foot
    solid(G, "Frame", [(0.176, 0.066), (0.182, 0.072), (0.182, 0.137), (0.176, 0.143)], 8)            # base band
    band_rivets(G, "Frame", 8, 0.182, 0.104, 0.011, corners=False, mids=True)
    shell(G, "Glass", 8, 0.152, 0.193, 0.143, 0.484)
    posts(G, "Frame", 8, 0.152, 0.193, 0.143, 0.484, 0.026, 0.022, out=0.004)
    solid(G, "Frame", [(0.198, 0.484), (0.204, 0.49), (0.204, 0.5), (0.198, 0.506)], 8)               # top band
    band_rivets(G, "Frame", 8, 0.204, 0.495, 0.007, corners=True)
    roof = [(0.228, 0.506), (0.228, 0.52), (0.19, 0.545), (0.15, 0.575), (0.115, 0.605), (0.09, 0.627)]
    solid(G, "Frame", roof, 8)
    c0, _ = K.ngon_corners(8, 0.228, 0.52)
    for i, c in enumerate(c0):                          # ribs following the flared roof's corners
        pts = []
        for r, z in roof[1:]:
            cc, _ = K.ngon_corners(8, r, z)
            ra = Vector((cc[i].x, cc[i].y, 0)).normalized()
            pts.append(cc[i] + ra * 0.004 + Z * 0.004)
        K.sweep(G["Frame"], pts, K.chamfer_rect(0.012, 0.022), up=Z)
    solid(G, "Frame", [(0.092, 0.627), (0.092, 0.637)], 16, flat=False)
    G.objs.append(K.vent_drum("Drum", 20, 0.085, 0.01, 0.637, 0.712, 10, 0.016, 0.026, 0.674, flat=False))
    dome = [(0.09, 0.712), (0.09, 0.72)] + [(0.078 * math.cos(math.radians(a)), 0.72 + 0.05 * math.sin(math.radians(a)))
                                           for a in (0, 30, 55, 75, 88)]
    solid(G, "Frame", dome, 20, flat=False)
    barrel(G, "Frame", (0, 0, 0.778), X, 0.014, 0.022, n=8)
    ring_handle(G, "Frame", 0.81, 0.04, 0.009, n_major=16)
    return K.lamp(G, 0.143, 0.85)


# ------------------------------------------------------------------ brackets (mount frame: origin on the rail top)
def rail_clamp(G, x, width=0.026):
    """A strap clamped round the taffrail rail (centre 0.11 below the top), with bolt heads at its ends."""
    rt = K.rail_top(x)
    a, b = K.rail_top(x - width / 2) - Z * K.RAIL_R, K.rail_top(x + width / 2) - Z * K.RAIL_R
    c = rt - Z * K.RAIL_R
    # a solid cast saddle round the rail (inner 0.104, outer 0.136: the hexagonal rail sits inside it), open underneath
    sec = [(0.136 * math.sin(math.radians(t)), -0.136 * math.cos(math.radians(t))) for t in range(-30, 211, 20)]
    sec += [(0.104 * math.sin(math.radians(t)), -0.104 * math.cos(math.radians(t))) for t in range(210, -31, -20)]
    f = K.sweep(G["Bracket"], [a, b], sec, up=Z)
    bmesh.ops.recalc_face_normals(G["Bracket"], faces=f)
    for t in (-30, 210):                                  # bolts through the saddle's lips
        d = Vector((0, math.cos(math.radians(t)), math.sin(math.radians(t))))
        K.rivet(G["Bracket"], c + d * 0.12, d, 0.013)
    return rt


def gooseneck(G, eye_y, arm_z):
    """Forged iron gooseneck: rail clamps and a saddle, a square post, a bend aft, the arm with an eye underneath and a
    knob at the end, a curved brace inside the bend. Returns the eye's bottom (centreline) point."""
    rail_clamp(G, 0.0, 0.17)
    K.box(G["Bracket"], (0, 0, 0.03), X, Y, Z, 0.06, 0.06, 0.012)
    Rb = 0.26
    hp = arm_z - Rb
    path = [Vector((0, 0, 0.02)), Vector((0, 0, hp))]
    path += K.arc((0, Rb, hp), Y, Z, Rb, 180, 90, 10)[1:]
    path += [Vector((0, eye_y + 0.1, arm_z))]
    n = len(path)
    scales = [1.0 - 0.28 * i / (n - 1) for i in range(n)]
    K.sweep(G["Bracket"], path, K.chamfer_rect(0.062, 0.062), up=X, scales=scales)
    for zc in (0.05, hp - 0.03):                        # collars
        K.box(G["Bracket"], (0, 0, zc), X, Y, Z, 0.042, 0.042, 0.012)
    Rc = 0.42                                           # brace: a larger curve inside the bend
    K.tube(G["Bracket"], K.arc((0, Rc, arm_z - Rc), Y, Z, Rc, 180, 90, 12), 0.015, n=8, up=X)
    end = Vector((0, eye_y + 0.1, arm_z))
    K.lathe(G["Bracket"], [(0, 0), (0.026, 0), (0.033, 0.012), (0.033, 0.03), (0.02, 0.048), (0, 0.056)], 8, end,
            axis=Y, flat=False)
    arm_half = 0.062 * scales[-1] / 2
    Re, re = 0.042, 0.011
    ze = arm_z - arm_half - Re + re + 0.004
    K.torus(G["Bracket"], (0, eye_y, ze), X, Re, re, 16, 8)
    return Vector((0, eye_y, ze - Re)), re


def spline(ctrl, n_per=6):
    """Catmull-Rom curve through the control points."""
    P = [Vector(p) for p in ctrl]
    P = [P[0] * 2 - P[1]] + P + [P[-1] * 2 - P[-2]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n_per):
            t = k / n_per
            out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2])
    return out


def hull_y(z):
    """The transom planking below the taffrail mouldings, in the mount frame (survey_transom.py: it leans aft 0.32 m
    per metre of height; valid for z -1.05 .. -0.6)."""
    return -0.130 + 0.32 * (z + 0.7)


TRANSOM_N = Vector((0, 0.954, -0.300)).normalized()


def scroll(bm, centre, e, R0, turns_deg, shrink=0.72, w=0.03, t=0.016, a0=90.0, n=28):
    """A flat forged scroll in the vertical plane through `centre` along horizontal direction e: it starts at angle
    a0 (90 = straight above the centre) and winds clockwise (seen with e to the right) inward."""
    e = Vector(e).normalized()
    pn = e.cross(Z)
    path = []
    for i in range(n + 1):
        f = i / n
        a = math.radians(a0 - turns_deg * f)
        r = R0 * (1 - shrink * f)
        path.append(Vector(centre) + r * (math.cos(a) * e + math.sin(a) * Z))
    K.sweep(bm, path, K.rect(w, t), up=pn)
    return path


def twin_bracket_v2(G, lantern_x=1.853, hang_y=0.42):
    """Twin Lanterns, revised after review (the v1 bar read as a plain rod): the ship preview's stern ironwork.
    - a shaped backplate standing on the taffrail (cast saddle round the rail) with a cast boss where the arms spring;
    - a strap plate bolted to the transom planking below the mouldings, four bolts;
    - two swan-neck arms, tapering forged square bar, rising, then sweeping aft and out to the quarters, each ending in
      a crook that curls back under itself; the lantern hangs from a link at the bottom of the crook;
    - a curved brace from the strap plate sweeping up and out under each arm (it carries the arm into the hull), with
      a collar where it meets the arm;
    - flat forged scrolls filling the space between arm and brace.
    The lanterns stay where v1 had them (x +/-1.853, 0.42 m aft), clear of the hull."""
    bm = G["Bracket"]
    pts = [(-0.13, -0.02), (0.13, -0.02), (0.13, 0.44), (0.105, 0.46), (0.105, 0.50), (0.07, 0.54), (-0.07, 0.54),
           (-0.105, 0.50), (-0.105, 0.46), (-0.13, 0.44)]
    front = [bm.verts.new((x, 0.022, z)) for x, z in pts]
    back = [bm.verts.new((x, -0.022, z)) for x, z in pts]
    plate = [bm.faces.new(front), bm.faces.new(list(reversed(back)))]
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        plate.append(bm.faces.new((back[i], back[j], front[j], front[i])))
    bmesh.ops.recalc_face_normals(bm, faces=plate)
    rail_clamp(G, 0.0, 0.28)
    for x, z in ((-0.08, 0.10), (0.08, 0.10), (0, 0.50)):
        K.rivet(bm, (x, 0.022, z), Y, 0.017)
    arm_z = 0.43
    K.box(bm, (0, 0.05, arm_z), X, Y, Z, 0.085, 0.03, 0.05)                                     # cast boss
    K.lathe(bm, [(0.03, 0), (0.014, 0.022), (0, 0.028)], 4, (0, 0.08, arm_z), axis=Y, phase=45)
    # the strap plate on the planking
    z_top, z_bot = -0.62, -1.0
    outline = [(-0.12, z_top), (0.12, z_top), (0.12, z_bot + 0.09), (0.05, z_bot), (-0.05, z_bot), (-0.12, z_bot + 0.09)]
    fr = [bm.verts.new((x, hull_y(z) + 0.004 + 0.028, z)) for x, z in outline]
    bk = [bm.verts.new((x, hull_y(z) + 0.004, z)) for x, z in outline]
    sp = [bm.faces.new(fr), bm.faces.new(list(reversed(bk)))]
    for i in range(len(outline)):
        j = (i + 1) % len(outline)
        sp.append(bm.faces.new((bk[i], bk[j], fr[j], fr[i])))
    bmesh.ops.recalc_face_normals(bm, faces=sp)
    for x, z in ((-0.07, z_top - 0.06), (0.07, z_top - 0.06), (-0.07, z_bot + 0.12), (0.07, z_bot + 0.12)):
        K.rivet(bm, Vector((x, hull_y(z) + 0.032, z)), TRANSOM_N, 0.02)
    hangs = []
    for s in (-1, 1):
        sx = Vector((s, 0, 0))
        # arm: springs from the boss, rises, sweeps aft and out to the quarter, then the crook
        ctrl = [(s * 0.06, 0.05, arm_z), (s * 0.40, 0.10, arm_z + 0.05), (s * 0.85, 0.22, arm_z + 0.09),
                (s * 1.30, 0.34, arm_z + 0.105), (s * 1.66, 0.405, arm_z + 0.09), (s * lantern_x, hang_y, arm_z + 0.055)]
        arm = spline(ctrl, 6)
        cz = arm_z + 0.055 - 0.085
        crook = K.arc((s * lantern_x, hang_y, cz), sx, Z, 0.085, 90, -140, 14)
        path = arm + crook[1:]
        n = len(path)
        na = len(arm)
        scales = [1.0 - 0.26 * min(i, na) / na - 0.14 * max(0, i - na) / (n - na) for i in range(n)]
        K.sweep(bm, path, K.chamfer_rect(0.054, 0.054), up=Z, scales=scales)
        tip, tdir = path[-1], (path[-1] - path[-2]).normalized()
        K.lathe(bm, [(0, -0.004), (0.022, 0.0), (0.026, 0.016), (0.016, 0.032), (0, 0.036)], 8, tip, axis=tdir, flat=False)
        half = 0.054 * scales[na + 7] / 2                         # bar half-size at the bottom of the crook
        bottom_z = cz - 0.085
        Rl, rl = 0.034, 0.009
        lz = bottom_z - half - (Rl - rl)
        K.torus(bm, (s * lantern_x, hang_y, lz), X, Rl, rl, 16, 8)                                 # the link
        hangs.append(Vector((s * lantern_x, hang_y, lz - Rl)))
        for x in (0.32, 1.50):                                                                    # collars
            p = min(arm, key=lambda q: abs(q.x - s * x))
            k = arm.index(p)
            d = (arm[min(k + 1, na - 1)] - arm[max(k - 1, 0)]).normalized()
            K.sweep(bm, [p - d * 0.016, p + d * 0.016], K.chamfer_rect(0.07, 0.07), up=Z)
        # brace: from the strap plate, out and up under the arm
        y0 = hull_y(-0.88) + 0.032 + 0.022
        bctrl = [(s * 0.07, y0, -0.88), (s * 0.20, -0.06, -0.78), (s * 0.42, 0.10, -0.54), (s * 0.72, 0.245, -0.20),
                 (s * 1.00, 0.33, 0.14), (s * 1.22, 0.37, arm_z + 0.04)]
        brace = spline(bctrl, 6)
        nb = len(brace)
        K.sweep(bm, brace, K.chamfer_rect(0.042, 0.042), up=X, scales=[1.0 - 0.2 * i / (nb - 1) for i in range(nb)])
        K.box(bm, brace[0], X, TRANSOM_N, TRANSOM_N.cross(X), 0.04, 0.018, 0.05)                 # cast foot
        K.rivet(bm, brace[0] + TRANSOM_N * 0.02 + Vector((0, 0, 0.03)), TRANSOM_N, 0.014)
        pa = min(arm, key=lambda q: abs(q.x - s * 1.22))
        d = (arm[arm.index(pa) + 1] - arm[arm.index(pa) - 1]).normalized()
        K.sweep(bm, [pa - d * 0.02, pa + d * 0.02], K.chamfer_rect(0.075, 0.075), up=Z)            # meeting collar
        # scrolls: one hanging from the arm, one rising from the brace
        for x, R0, turns in ((0.62, 0.15, 470), (1.02, 0.10, 430)):
            p = min(arm, key=lambda q: abs(q.x - s * x))
            k = arm.index(p)
            e = arm[k + 1] - arm[k - 1]
            e = Vector((e.x, e.y, 0)).normalized()
            under = p.z - 0.054 * scales[k] / 2
            scroll(bm, Vector((p.x, p.y, under - R0)), e, R0, turns)
        pb = min(brace, key=lambda q: abs(q.x - s * 0.55))
        e = Vector((pb.x, pb.y, 0)) - Vector((0, 0.0, 0))
        e = Vector((s, 0.25, 0)).normalized()
        scroll(bm, pb + Vector((0, 0, 0.13)), e, 0.11, 400, a0=-90.0)
    return hangs, 0.009


def twin_bracket(G, bar_z, bar_y, lantern_x):
    """The Twin Lanterns' iron bar: a shaped backplate standing on the rail (clamped), a knuckle and an arm aft, the
    long square bar with faceted pointed ends, a pair of scrolls under the middle, strap collars with hanging loops,
    and a stay at each end down to the rail."""
    pts = [(-0.12, -0.02), (0.12, -0.02), (0.12, 0.40), (0.10, 0.415), (0.10, 0.45), (0.065, 0.48), (-0.065, 0.48),
           (-0.10, 0.45), (-0.10, 0.415), (-0.12, 0.40)]
    bm = G["Bracket"]
    front = [bm.verts.new((x, 0.02, z)) for x, z in pts]
    back = [bm.verts.new((x, -0.02, z)) for x, z in pts]
    plate = [bm.faces.new(front), bm.faces.new(list(reversed(back)))]
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        plate.append(bm.faces.new((back[i], back[j], front[j], front[i])))
    bmesh.ops.recalc_face_normals(bm, faces=plate)
    rail_clamp(G, 0.0, 0.26)
    for x, z in ((-0.075, 0.09), (0.075, 0.09), (0, 0.43)):
        K.rivet(bm, (x, 0.02, z), Y, 0.016)
    K.box(bm, (0, 0.045, bar_z), X, Y, Z, 0.04, 0.025, 0.04)                                       # knuckle
    K.beam(bm, Vector((0, 0.06, bar_z)), Vector((0, bar_y, bar_z)), 0.046, 0.046, up=X)                # arm aft
    K.box(bm, (0, bar_y, bar_z), X, Y, Z, 0.038, 0.038, 0.038)                                       # junction
    K.lathe(bm, [(0.028, 0), (0.012, 0.024), (0, 0.028)], 4, (0, bar_y + 0.038, bar_z), axis=Y, phase=45)
    L = lantern_x + 0.2
    K.beam(bm, Vector((-L, bar_y, bar_z)), Vector((L, bar_y, bar_z)), 0.046, 0.046, up=Z)              # the bar
    for s in (-1, 1):                                   # faceted pointed ends, collars on the bar
        K.lathe(bm, [(0, 0), (0.03, 0.0), (0.036, 0.02), (0.036, 0.07), (0.02, 0.1), (0, 0.118)], 8,
                (s * L, bar_y, bar_z), axis=(s, 0, 0))
        for x in (0.3, L - 0.08):
            K.box(bm, (s * x, bar_y, bar_z), X, Y, Z, 0.012, 0.03, 0.03)
    for s in (-1, 1):                                   # scrolls under the middle: hug the bar, curl inward
        cx = s * 0.25
        path = []
        for i in range(31):
            t = i / 30
            a = math.radians(120 - 400 * t) if s > 0 else math.radians(60 + 400 * t)
            r = 0.22 * (1 - 0.7 * t)
            path.append(Vector((cx + r * math.cos(a), bar_y, bar_z - 0.2 + r * math.sin(a))))
        K.sweep(bm, path, K.rect(0.03, 0.022), up=Y)
    K.beam(bm, Vector((0, bar_y, bar_z - 0.03)), Vector((0, bar_y, bar_z - 0.30)), 0.03, 0.026, up=Y)  # drop strap
    K.lathe(bm, [(0, 0), (0.02, 0.0), (0.024, 0.02), (0.012, 0.045), (0, 0.05)], 8, (0, bar_y, bar_z - 0.30), axis=(0, 0, -1),
            flat=False)
    hangs = []
    for s in (-1, 1):                                   # strap collars round the bar, each with a hanging loop
        x = s * lantern_x
        loop = [Vector((x, bar_y + yy, bar_z + zz)) for yy, zz in
                ((-0.031, 0.031), (0.031, 0.031), (0.031, -0.031), (0.022, -0.085), (0.0, -0.105), (-0.022, -0.085),
                 (-0.031, -0.031))]
        K.sweep(bm, loop, K.rect(0.032, 0.008), closed=True, up=X)
        hangs.append(Vector((x, bar_y, bar_z - 0.105)))
    for s in (-1, 1):                                   # stays from the rail up to the bar
        x = s * 1.25
        rt = rail_clamp(G, x, 0.07)
        K.tube(bm, [rt + Z * 0.01, Vector((x, bar_y, bar_z - 0.023))], 0.016, n=8, up=X)
    return hangs, 0.004


# ------------------------------------------------------------------ assemble, place on the mount, save
BUILDERS = {"brass": brass, "sea-green": sea_green, "harbor-red": harbor_red, "moonlight": moonlight, "storm": storm}
TITLES = {"brass": "Brass Lantern", "sea-green": "Sea Green", "harbor-red": "Harbor Red", "moonlight": "Moonlight",
          "storm": "Storm Lantern", "twin": "Twin Lanterns", "twin-v1": "Twin Lanterns (v1 bar)"}
BOTTOM = -0.45      # every single lantern hangs with its lower part in front of the stern, free of it
EYE_Y = 0.72
SCALE = 1.3         # sheet proportions, sized up to a big ship's poop lantern so the cosmetic reads at game distance


def build_single(name):
    K.clear_scene()
    G, info = BUILDERS[name]()
    lantern_objs = G.build("L")
    for ob in lantern_objs:
        ob.data.transform(Matrix.Scale(SCALE, 4))
    info = dict(info, hang=info["hang"] * SCALE, hang_r=info["hang_r"] * SCALE, glow=[g * SCALE for g in info["glow"]])
    H = info["hang"]
    # the eye's bottom wire must rest on the handle: handle top centreline = eye bottom centreline + both wire radii
    Gb = K.Geo()
    eye_drop = 0.062 * 0.72 / 2 + 0.042 * 2 - 0.011 - 0.004     # arm_z minus the eye's bottom centreline
    arm_z = BOTTOM + H - (0.011 + info["hang_r"]) + eye_drop
    eye_bottom, re = gooseneck(Gb, EYE_Y, arm_z)
    lift = eye_bottom.z + re + info["hang_r"] - H
    K.translate(lantern_objs, (0, EYE_Y, lift))
    glows = [g + Vector((0, EYE_Y, lift)) for g in info["glow"]]
    return finish(name, lantern_objs + Gb.build("B"), glows, {"bracket": "iron gooseneck on the taffrail, eye 0.72 m aft",
                                                              "lantern_height_m": round(H + info["hang_r"], 3), "lantern_scale_vs_sheet_size": SCALE,
                                                              "lantern_bottom_below_rail_m": round(-lift, 3)})


def build_twin(version="twin"):
    K.clear_scene()
    Gb = K.Geo()
    LX = 1.853
    if version == "twin-v1":
        hangs, wire = twin_bracket(Gb, 0.40, 0.42, LX)
        desc = "v1: iron bar on a backplate standing on the taffrail, two stays to the rail"
    else:
        hangs, wire = twin_bracket_v2(Gb, LX, 0.42)
        desc = ("v2: backplate on the taffrail and a strap plate bolted to the transom; swan-neck arms with crooks, "
                "curved braces from the strap plate, forged scrolls")
    parts = Gb.build("B")
    glows = []
    TS = 1.2
    for h in hangs:
        G = K.Geo()
        glow = twin_lantern(G) * TS
        objs = G.build("T")
        for ob in objs:
            ob.data.transform(Matrix.Scale(TS, 4))
        H, hr = (0.81 + 0.04) * TS, 0.009 * TS
        d = Vector((h.x, h.y, h.z + wire + hr - H))
        K.translate(objs, d)
        glows.append(glow + d)
        parts += objs
    return finish(version, parts, glows, {"bracket": desc + "; lanterns at the quarters (x +/-1.853, above the "
                                                            "Port/Starboard mounts), 0.42 m aft",
                                          "lantern_height_m": round(0.849 * TS, 3)})


def finish(name, parts, glows, extra):
    ob = K.join("Lantern_%s_LOD0" % "".join(w.title() for w in name.split("-")), parts)
    out = os.path.join(K.HERE, name)
    os.makedirs(out, exist_ok=True)
    lo = Vector([min(v.co[i] for v in ob.data.vertices) for i in range(3)])
    hi = Vector([max(v.co[i] for v in ob.data.vertices) for i in range(3)])
    per_mat = {}
    for p in ob.data.polygons:
        m = K.MATS[p.material_index]
        per_mat[m] = per_mat.get(m, 0) + len(p.vertices) - 2
    facts = {"name": TITLES[name], "object": ob.name, "triangles": K.triangles(ob), "triangles_by_material": per_mat,
             "size_m (x, y, z)": [round(v, 2) for v in hi - lo], "bbox_min_m": [round(v, 3) for v in lo],
             "bbox_max_m": [round(v, 3) for v in hi], "origin": "ATT_Lantern_Stern (top of the taffrail rail)"}
    facts.update(extra)
    l1 = lods.lod1(ob, target=3000 if name.startswith("twin") else 1400)
    l2 = lods.lod2(ob, clusters=2 if name.startswith("twin") else 1)
    facts["lods"] = {"LOD0 (shop, spawn close-up)": K.triangles(ob), "LOD1 (harbor, match)": K.triangles(l1),
                     "LOD2 (strategy board)": K.triangles(l2)}
    print("FACT", facts)
    K.save(os.path.join(out, "%s_lantern.blend" % name), ob, facts, "Lantern_" + name, glows, extra=(l1, l2))
    return facts


ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for nm in (ARGS or list(BUILDERS) + ["twin"]):
    build_twin(nm) if nm.startswith("twin") else build_single(nm)
