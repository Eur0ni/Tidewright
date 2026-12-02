"""Harbor buildings from the kit, after art/TIDEWRIGHT_Art_Pack/02_Spawn_Harbor (eye level + overhead plan):
two-storey stone townhouses with slate roofs, dormers, end chimneys, plank shutters, arched doors up stone steps,
flower boxes; a tavern with a sign; the Chandler; a lighthouse on the rocks. "harbor-house" is the quality
benchmark; the others vary width, storeys, roof pitch, openings, chimneys and add-ons from the same rules.

  blender -b --factory-startup --python build_buildings.py -- [names]   ->  <name>/<name>.blend + facts
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harborkit as H
from harborkit import K, X, Y, Z, block, prism, window, door, quoins, gable_roof, chimney
import bmesh
from mathutils import Vector, Matrix


def quoins_back(G, x, D, z0, z1, side):
    z, j = z0, 0
    while z < z1 - 0.1:
        hh = min(0.32, z1 - z)
        lf, ls = (0.46, 0.26) if j % 2 == 0 else (0.26, 0.46)
        xa, xb = sorted((x + side * 0.025, x - side * lf))
        block(G["Dressed"], (xa, D - ls, z + 0.012), (xb, D + 0.03, z + hh - 0.012))
        z += hh
        j += 1


def hanging_sign(G, x, z, reach=1.25):
    """An iron bracket off the wall with a scroll brace, a board hanging on two short chains (board faces the street
    both ways, perpendicular to the facade)."""
    K.beam(G["Iron"], Vector((x, 0.02, z)), Vector((x, -reach, z)), 0.05, 0.04, up=Z)
    K.tube(G["Iron"], [Vector((x, 0.0, z - 0.55)), Vector((x, -0.3, z - 0.38)), Vector((x, -0.62, z - 0.12)),
                       Vector((x, -0.8, z - 0.02))], 0.018, n=6)
    K.lathe(G["Iron"], [(0, 0), (0.035, 0), (0.035, 0.04), (0, 0.06)], 6, (x, -reach, z), axis=(0, -1, 0))
    for yy in (-reach + 0.12, -0.42):
        K.tube(G["Iron"], [Vector((x, yy, z - 0.02)), Vector((x, yy, z - 0.2))], 0.01, n=4)
    block(G["Timber"], (x - 0.035, -reach + 0.04, z - 0.95), (x + 0.035, -0.34, z - 0.2))
    block(G["Timber"], (x - 0.05, -reach + 0.02, z - 0.24), (x + 0.05, -0.32, z - 0.19))


def porch(G, x, FL, w=2.1, depth=1.5, h=2.95):
    """A timber porch over the door: two posts on stone pads, a beam, side beams back to the wall, a little gabled
    roof whose ridge runs out from the wall."""
    for s in (-1, 1):
        px = x + s * w / 2
        block(G["Dressed"], (px - 0.16, -depth - 0.16, 0), (px + 0.16, -depth + 0.16, 0.18))
        K.beam(G["Timber"], Vector((px, -depth, 0.18)), Vector((px, -depth, h)), 0.16, 0.16, up=X)
        K.beam(G["Timber"], Vector((px, 0.0, h + 0.06)), Vector((px, -depth - 0.12, h + 0.06)), 0.12, 0.2, up=X)
        K.beam(G["Timber"], Vector((px, -depth, h - 0.55)), Vector((px, -depth + 0.5, h + 0.02)), 0.08, 0.08, up=X)
    K.beam(G["Timber"], Vector((x - w / 2 - 0.15, -depth, h + 0.06)), Vector((x + w / 2 + 0.15, -depth, h + 0.06)),
           0.2, 0.12, up=Z)
    rise = 0.75
    for s in (-1, 1):
        a = (x + s * (w / 2 + 0.3), h + 0.12)
        b = (x, h + 0.12 + rise)
        n = Vector((s * rise, 0, w / 2 + 0.3)).normalized()
        prism(G["Roof"], [a, b, (b[0] - n.x * 0.1, b[1] - n.z * 0.1), (a[0] - n.x * 0.1, a[1] - n.z * 0.1)], X, Z, Y,
              -depth - 0.3, 0.05)
    prism(G["Timber"], [(x - w / 2 - 0.25, h + 0.16), (x + w / 2 + 0.25, h + 0.16), (x, h + 0.1 + rise)], X, Z, Y,
          -depth - 0.25, -depth - 0.2)


def shopfront(G, cutters, sx0, sx1, FL):
    """A projecting timber shopfront: stall riser, pilasters, big multi-pane display glass, fascia with a sign board,
    cornice, and a canvas awning on iron brackets."""
    block(cutters, (sx0 + 0.1, -0.1, 0.55), (sx1 - 0.1, 0.25, FL + 2.5))
    block(G["Timber"], (sx0, -0.42, 0.0), (sx1, 0.0, FL + 0.6))
    for xx in (sx0, sx1):
        block(G["Timber"], (xx - 0.13, -0.48, 0.0), (xx + 0.13, 0.0, FL + 3.0))
    block(G["Glass"], (sx0 + 0.13, -0.36, FL + 0.6), (sx1 - 0.13, -0.33, FL + 2.55))
    n = max(2, int((sx1 - sx0) / 0.55))
    for i in range(1, n):
        xx = sx0 + (sx1 - sx0) * i / n
        block(G["Timber"], (xx - 0.025, -0.4, FL + 0.6), (xx + 0.025, -0.33, FL + 2.55))
    block(G["Timber"], (sx0, -0.4, FL + 2.08), (sx1, -0.33, FL + 2.14))
    block(G["Timber"], (sx0, -0.4, FL + 0.6), (sx1, -0.3, FL + 0.68))
    block(G["Timber"], (sx0 - 0.18, -0.52, FL + 2.55), (sx1 + 0.18, 0.0, FL + 3.0))
    block(G["Timber"], (sx0 - 0.24, -0.6, FL + 3.0), (sx1 + 0.24, 0.0, FL + 3.1))
    block(G["Plaster"], (sx0 + 0.25, -0.55, FL + 2.63), (sx1 - 0.25, -0.52, FL + 2.92))
    z0, z1, out = FL + 3.25, FL + 2.65, 1.5
    prism(G["Cloth"], [(-0.62, z0), (-0.62 - out, z1), (-0.62 - out, z1 - 0.03), (-0.62, z0 - 0.03)], Y, Z, X, sx0 - 0.1, sx1 + 0.1)
    block(G["Cloth"], (sx0 - 0.1, -0.62 - out - 0.02, z1 - 0.25), (sx1 + 0.1, -0.62 - out + 0.01, z1))
    for xx in (sx0 - 0.05, sx1 + 0.05):
        K.tube(G["Iron"], [Vector((xx, 0.0, FL + 2.75)), Vector((xx, -0.62 - out, z1 - 0.02))], 0.015, n=6)


def lean_to(G, x0, D, side=-1, w=2.6, h_low=2.1, h_high=3.0):
    """A timber lean-to (net store) against a gable: posts, boarded walls, a plank door, a mono-pitch roof."""
    xa, xb = (x0 - w, x0) if side < 0 else (x0, x0 + w)
    xo = xa if side < 0 else xb
    sec = [(xa, 0.0), (xb, 0.0), (xb, h_high if side < 0 else h_low), (xa, h_low if side < 0 else h_high)]
    prism(G["Timber"], sec, X, Z, Y, 0.6, D - 0.6)
    block(G["Dressed"], (xa - 0.05, 0.55, 0.0), (xb + 0.05, D - 0.55, 0.15))
    for k in range(1, 9):                                 # weatherboards: lapped boards read as ledges
        zz = k * 0.25
        if zz < h_low - 0.1:
            block(G["Timber"], (xa - 0.02, 0.56, zz - 0.03), (xb, 0.6, zz))
            block(G["Timber"], (xo - 0.02 * (1 if side < 0 else -1) - 0.02, 0.6, zz - 0.03), (xo + 0.02, D - 0.6, zz))
    for yy in (0.6, D - 0.6):
        K.beam(G["Timber"], Vector((xo, yy, 0.15)), Vector((xo, yy, h_low)), 0.14, 0.14, up=X)
    dx = (xa + xb) / 2
    block(G["Timber"], (dx - 0.5, 0.52, 0.15), (dx + 0.5, 0.6, 1.95))
    block(G["Iron"], (dx - 0.45, 0.5, 0.5), (dx + 0.2, 0.52, 0.55))
    block(G["Iron"], (dx - 0.45, 0.5, 1.5), (dx + 0.2, 0.52, 1.55))
    lo, hi = (h_low, h_high) if side < 0 else (h_high, h_low)
    xr0, xr1 = xa - 0.3 * (1 if side < 0 else 0), xb + 0.3 * (1 if side > 0 else 0)
    zr0 = lo + 0.05 - (0.3 * (h_high - h_low) / w if side < 0 else 0)
    zr1 = hi + 0.05 - (0.3 * (h_high - h_low) / w if side > 0 else 0)
    prism(G["Roof"], [(xr0, zr0), (xr1, zr1), (xr1, zr1 + 0.1), (xr0, zr0 + 0.1)], X, Z, Y, 0.35, D - 0.35)


def townhouse(name, W=7.4, D=7.2, storeys=2, floor_h=(2.8, 2.6), pitch=42, FL=0.48, door_x=None, bays=2,
              win_w=(1.05, 1.0, 0.9), win_h=(1.5, 1.4, 1.2), door_w=1.1, door_h=2.35, dormers=1, dormer_h=1.25,
              chimneys=("right", "left"), string_course=True, back=True, flower_boxes=(1,), gable_window=True,
              lamp=True, rustication=False, shop=False, sign=False, porch_on=False, lean=None, quoins_on=True,
              shutters_on=True, gf_skip=(), extra=None):
    """gf_skip: bay indices with no ground-floor window (a landmark adds its own front there); extra(G, cutters, spec)
    adds landmark parts and openings before the stone mass is cut."""
    G = K.Geo()
    cutters = bmesh.new()
    EH = FL + sum(floor_h[:storeys]) + 0.35
    RH = EH + (D / 2) * math.tan(math.radians(pitch))
    mass = H.gable_mass(W, D, EH, RH)
    block(G["Dressed"], (-0.06, -0.06, 0), (W + 0.06, D + 0.06, max(0.3, FL + 0.02)))
    block(G["Dressed"], (-0.05, -0.05, max(0.27, FL - 0.01)), (W + 0.05, D + 0.05, max(0.33, FL + 0.05)))
    xs = [W * (i + 0.5) / bays for i in range(bays)]
    door_x = xs[0] if door_x is None else door_x
    steps = max(1, round(FL / 0.16))
    door(G, cutters, door_x, FL, door_w, door_h, steps=steps, step_h=FL / steps)
    if shop:
        others = [x for x in xs if abs(x - door_x) > 0.8]
        shopfront(G, cutters, min(others) - W / bays / 2 + 0.35, max(others) + W / bays / 2 - 0.35, FL)
    else:
        for i, x in enumerate(xs):
            if abs(x - door_x) > 0.8 and i not in gf_skip:
                window(G, cutters, x, FL + 0.85, win_w[0], win_h[0], panes=(2, 3), box=0 in flower_boxes,
                       shutters=shutters_on)
    z = FL + floor_h[0]
    for k in range(1, storeys):
        for x in xs:
            window(G, cutters, x, z + 0.75, win_w[min(k, 2)], win_h[min(k, 2)], panes=(2, 3), box=k in flower_boxes,
                   shutters=shutters_on and k < 2)
        z += floor_h[k]
    if string_course:
        for k in range(1, storeys):
            zz = FL + sum(floor_h[:k]) - 0.08
            block(G["Dressed"], (-0.04, -0.06, zz), (W + 0.04, 0.0, zz + 0.15))
    if rustication:                                       # banded ground floor: horizontal joints read as big blocks
        zz = 0.6
        while zz < FL + floor_h[0] - 0.3:
            gaps = sorted([(door_x - door_w / 2 - 0.35, door_x + door_w / 2 + 0.35)] +
                          [(x - win_w[0] / 2 - 0.2 - win_w[0] / 2 - 0.05, x + win_w[0] / 2 + 0.2 + win_w[0] / 2 + 0.05)
                           for x in xs if abs(x - door_x) > 0.8 and FL + 0.75 < zz + 0.36 and zz < FL + 0.85 + win_h[0] + 0.25])
            x0 = 0.0
            for g0, g1 in gaps + [(W, W)]:
                if g0 - x0 > 0.2:
                    block(G["Dressed"], (x0 + 0.02, -0.04, zz), (g0 - 0.02, 0.0, zz + 0.36))
                x0 = max(x0, g1)
            zz += 0.42
    if quoins_on:
        for side, x in ((-1, 0.0), (1, W)):
            quoins(G, x, 0.0, max(0.33, FL + 0.05), EH, side)
            quoins_back(G, x, D, max(0.33, FL + 0.05), EH, side)
    if back:
        window(G, cutters, W * 0.7, FL + 0.95, 0.85, 1.2, wall_face_y=D, face=1, panes=(2, 2), shutters=False)
        if storeys > 1:
            window(G, cutters, W * 0.3, FL + floor_h[0] + 0.85, 0.85, 1.2, wall_face_y=D, face=1, panes=(2, 2), shutters=False)
            window(G, cutters, W * 0.7, FL + floor_h[0] + 0.85, 0.85, 1.2, wall_face_y=D, face=1, panes=(2, 2), shutters=False)
        door(G, cutters, W * 0.28, FL, 0.95, 2.15, wall_face_y=D, face=1, arch=False, steps=steps, step_h=FL / steps)
    if gable_window and "left" not in chimneys:
        block(cutters, (-0.2, D / 2 - 0.35, EH + 0.6), (0.18, D / 2 + 0.35, EH + 1.45))
        block(G["Timber"], (0.14, D / 2 - 0.35, EH + 0.6), (0.2, D / 2 + 0.35, EH + 1.45))
        block(G["Glass"], (0.12, D / 2 - 0.29, EH + 0.66), (0.15, D / 2 + 0.29, EH + 1.39))
        block(G["Dressed"], (-0.05, D / 2 - 0.47, EH + 1.45), (0.0, D / 2 + 0.47, EH + 1.65))
        block(G["Dressed"], (-0.08, D / 2 - 0.42, EH + 0.52), (0.0, D / 2 + 0.42, EH + 0.6))
    if extra is not None:
        extra(G, cutters, {"W": W, "D": D, "EH": EH, "RH": RH, "FL": FL, "xs": xs, "door_x": door_x, "floor_h": floor_h})
    mass = H.cut(mass, cutters)
    H.set_mat(mass, "Stone")
    gable_roof(G, W, D, EH, RH, ov=0.42, verge=0.22, downpipe_x=W - 0.3)
    for i in range(dormers):
        H.dormer(G, None, W * (i + 0.5) / dormers, 1.15, EH, RH, D, h=dormer_h, pitch_rise=0.55 if dormer_h > 1 else 0.4)
    for c in chimneys:
        cx = W - 0.5 if c == "right" else 0.5
        big = c == "right"
        chimney(G, cx, D / 2 + (0.0 if big else 0.4), EH - 0.3, RH + (1.15 if big else 0.9), w=0.95 if big else 0.75,
                pots=2 if big else 1)
    if lamp:
        lx = door_x + (door_w / 2 + 0.45) * (1 if door_x < W * 0.6 else -1)
        lz = FL + 2.0
        K.beam(G["Iron"], Vector((lx, 0.0, FL + 2.45)), Vector((lx, -0.42, FL + 2.45)), 0.04, 0.03, up=Z)
        K.tube(G["Iron"], [Vector((lx, 0.0, FL + 2.1)), Vector((lx, -0.2, FL + 2.2)), Vector((lx, -0.4, FL + 2.43))], 0.015, n=6)
        K.lathe(G["Iron"], [(0, lz + 0.42), (0.03, lz + 0.42), (0.15, lz + 0.33), (0.13, lz + 0.31)], 6, (lx, -0.42, 0))
        K.lathe(G["Glass"], [(0.1, lz + 0.05), (0.12, lz + 0.31)], 6, (lx, -0.42, 0), cap=True)
        K.lathe(G["Iron"], [(0, lz), (0.11, lz), (0.11, lz + 0.05), (0, lz + 0.05)], 6, (lx, -0.42, 0))
    if sign:
        hanging_sign(G, door_x + (door_w / 2 + 1.0) * (-1 if door_x > W * 0.4 else 1) if not shop else W - 0.6, FL + 3.05 if storeys > 1 else EH - 0.15)
    if porch_on:
        porch(G, door_x, FL)
    if lean:
        lean_to(G, 0.0 if lean == "left" else W, D, side=-1 if lean == "left" else 1)
    return [mass] + G.build(name), {"W": W, "D": D, "eave_m": round(EH, 2), "ridge_m": round(RH, 2), "storeys": storeys,
                                    "pitch_deg": pitch, "floor_level_m": FL}


def warehouse(name, W=11.0, D=14.0, EH=7.6, pitch=40):
    """A harbor warehouse with its gable to the quay: big plank doors on the ground floor, a loading door above with
    a landing ledge, a timber hoist beam with a knee brace, pulley, rope and hook under the apex, an oculus vent,
    stone buttresses and slit vents down the long walls."""
    G = K.Geo()
    cutters = bmesh.new()
    RH = EH + (W / 2) * math.tan(math.radians(pitch))
    bm = bmesh.new()
    prism(bm, [(0, 0), (W, 0), (W, EH), (W / 2, RH), (0, EH)], X, Z, Y, 0.0, D)
    mass = K.obj_from_bm("Mass", bm, "Stone")
    block(G["Dressed"], (-0.06, -0.06, 0), (W + 0.06, D + 0.06, 0.35))
    door(G, cutters, W / 2, 0.2, 3.0, 3.4, arch=False, steps=1, step_h=0.2, depth=0.4)
    block(G["Timber"], (W / 2 - 0.02, -0.33, 0.25), (W / 2 + 0.02, -0.3, 3.55))
    door(G, cutters, W / 2, 4.3, 1.6, 2.3, arch=False, steps=0)
    block(G["Timber"], (W / 2 - 1.0, -0.6, 4.12), (W / 2 + 1.0, 0.0, 4.3))
    for s in (-1, 1):
        K.beam(G["Timber"], Vector((W / 2 + s * 0.85, 0.0, 3.6)), Vector((W / 2 + s * 0.85, -0.55, 4.12)), 0.1, 0.1, up=X)
        window(G, cutters, W / 2 + s * 3.3, 1.3, 0.9, 1.1, panes=(2, 2), shutters=True)
        window(G, cutters, W / 2 + s * 3.3, 4.6, 0.8, 1.0, panes=(2, 2), shutters=False)
    K.lathe(cutters, [(0, -0.2), (0.45, -0.2), (0.45, 0.3), (0, 0.3)], 16, (W / 2, 0, EH + 1.5), axis=(0, 1, 0), flat=False)
    K.torus(G["Dressed"], Vector((W / 2, -0.02, EH + 1.5)), (0, 1, 0), 0.55, 0.1, 16, 6)
    zh = EH + 0.35                                      # hoist beam out of the gable over the loading door
    K.beam(G["Timber"], Vector((W / 2, 1.0, zh)), Vector((W / 2, -1.6, zh)), 0.26, 0.26, up=X)
    K.beam(G["Timber"], Vector((W / 2, 0.0, zh - 1.1)), Vector((W / 2, -1.0, zh - 0.12)), 0.16, 0.16, up=X)
    K.torus(G["Iron"], Vector((W / 2, -1.4, zh - 0.3)), (1, 0, 0), 0.14, 0.035, 12, 6)
    K.tube(G["Cloth"], [Vector((W / 2, -1.27, zh - 0.25)), Vector((W / 2, -1.27, 2.4))], 0.022, n=6)
    K.tube(G["Cloth"], [Vector((W / 2, -1.53, zh - 0.25)), Vector((W / 2, -1.53, 4.6)), Vector((W / 2 + 0.6, -0.3, 4.4))], 0.022, n=6)
    K.tube(G["Iron"], [Vector((W / 2, -1.27, 2.4)), Vector((W / 2, -1.27, 2.2)), Vector((W / 2 + 0.08, -1.27, 2.1)),
                       Vector((W / 2 + 0.12, -1.27, 2.2))], 0.02, n=6)
    for x0, face in ((0.0, -1), (W, 1)):                # buttresses and slit vents down the long walls
        for k in range(4):
            yy = D * (k + 0.5) / 4
            xa, xb = sorted((x0, x0 + face * 0.45))
            prism(G["Stone"], [(0, 0), (0.6, 0), (0.6, EH * 0.55), (0, EH * 0.8)], Y, Z, X, xa, xb) if False else None
            sec = [(0.0, 0.0), (0.45, 0.0), (0.45, EH * 0.5), (0.0, EH * 0.78)]
            prism(G["Stone"], [((x0 + face * p), q) for p, q in sec], X, Z, Y, yy - 0.3, yy + 0.3)
            if k < 3:
                ys = D * (k + 1) / 4
                xa, xb = sorted((x0 - face * 0.25, x0 + face * 0.2))
                block(cutters, (xa, ys - 0.12, 2.0), (xb, ys + 0.12, 3.2))
                block(cutters, (xa, ys - 0.12, 5.0), (xb, ys + 0.12, 6.2))
    for side, x in ((-1, 0.0), (1, W)):
        quoins(G, x, 0.0, 0.35, EH, side)
    mass = H.cut(mass, cutters)
    H.set_mat(mass, "Stone")
    Gr = K.Geo()
    gable_roof(Gr, D, W, EH, RH, ov=0.45, verge=0.35, downpipe_x=1.2)
    roof = Gr.build("R")
    Mtx = Matrix.Translation((W, 0, 0)) @ Matrix.Rotation(math.radians(90), 4, "Z")
    for o in roof:
        o.data.transform(Mtx)
    return [mass] + G.build(name) + roof, {"W": W, "D": D, "eave_m": EH, "ridge_m": round(RH, 2), "gable_to_quay": True}


def lighthouse(name):
    """A harbor light on the rocks: stepped octagonal base, a tapering white tower with an arched door and staggered
    windows, a corbelled gallery with an iron railing, an octagonal glazed lantern room with mullions, a lens, a
    domed cap with a vent ball and a vane."""
    G = K.Geo()
    cutters = bmesh.new()
    K.lathe(G["Dressed"], [(0, 0), (3.4, 0), (3.4, 0.55), (3.15, 0.6), (3.15, 1.0), (0, 1.0)], 8)
    bm = bmesh.new()
    prof = [(0, 1.0), (2.6, 1.0)] + [(2.6 - 0.62 * (t / 10) ** 1.1, 1.0 + 11.0 * t / 10) for t in range(1, 11)] + [(0, 12.0)]
    K.lathe(bm, prof, 24, flat=False)
    mass = K.obj_from_bm("Tower", bm, "Plaster")
    door(G, cutters, 0.0, 1.0, 1.05, 2.3, wall_face_y=-2.58, depth=0.6, steps=0, voussoirs=7)
    for zz, w in ((4.3, 0.6), (7.4, 0.55), (10.0, 0.5)):
        r = 2.6 - 0.62 * ((zz - 1) / 11) ** 1.1
        window(G, cutters, 0.0, zz, w, 0.95, wall_face_y=-r + 0.03, depth=0.32, panes=(1, 2), shutters=False, sill=True)
    mass = H.cut(mass, cutters)
    H.set_mat(mass, "Plaster")
    for i in range(16):                                   # corbels under the gallery
        a = 2 * math.pi * i / 16
        d = Vector((math.cos(a), math.sin(a), 0))
        t = Vector((-d.y, d.x, 0))
        prism(G["Dressed"], [(1.85, 11.35), (2.62, 11.95), (2.62, 12.0), (1.85, 12.0)],
              d, Z, t, -0.16, 0.16)
    K.lathe(G["Dressed"], [(0, 12.0), (2.75, 12.0), (2.75, 12.22), (0, 12.22)], 24, flat=False)
    for i in range(20):                                   # railing
        a = 2 * math.pi * i / 20
        p = Vector((2.6 * math.cos(a), 2.6 * math.sin(a), 12.22))
        K.tube(G["Iron"], [p, p + Z * 1.0], 0.022, n=6)
    for zz, r in ((13.22, 0.03), (12.72, 0.02)):
        K.torus(G["Iron"], Vector((0, 0, zz)), (0, 0, 1), 2.6, r, 32, 6)
    K.lathe(G["Plaster"], [(0, 12.22), (1.45, 12.22), (1.45, 12.95), (0, 12.95)], 8)
    K.lathe(G["Glass"], [(1.28, 12.95), (1.32, 12.95), (1.32, 14.7), (1.28, 14.7)], 8, loop=True)
    cs, _ = K.ngon_corners(8, 1.34, 0.0)
    for c in cs:                                          # mullions
        ra = Vector((c.x, c.y, 0)).normalized()
        K.beam(G["Iron"], c + Z * 12.95, c + Z * 14.7, 0.07, 0.06, up=ra)
    for zz in (12.95, 13.85, 14.7):
        K.lathe(G["Iron"], [(1.3, zz - 0.04), (1.42, zz - 0.04), (1.42, zz + 0.04), (1.3, zz + 0.04)], 8, loop=True)
    K.lathe(G["Iron"], [(0, 14.72), (1.6, 14.72), (1.6, 14.85), (1.2, 15.3), (0.6, 15.75), (0.18, 15.95), (0, 15.95)], 8)
    K.lathe(G["Iron"], [(0.2 * math.sin(math.radians(a)), 16.15 - 0.2 * math.cos(math.radians(a))) for a in range(0, 181, 30)], 10, flat=False)
    K.tube(G["Iron"], [Vector((0, 0, 16.3)), Vector((0, 0, 17.0))], 0.025, n=6)
    prism(G["Iron"], [(-0.4, 16.8), (0.45, 16.8), (0.3, 16.95), (-0.4, 16.95)], X, Z, Y, -0.01, 0.01)
    K.lathe(G["Iron"], [(0, 12.95), (0.35, 12.95), (0.25, 13.4), (0, 13.4)], 8)
    K.lathe(G["Glass"], [(0, 13.4), (0.45, 13.45), (0.55, 13.85), (0.45, 14.3), (0, 14.35)], 12, flat=False)
    block(G["Iron"], (-0.35, -1.48, 12.22), (0.35, -1.4, 12.9))
    return [mass] + G.build(name), {"tower_m": 12.0, "total_m": 17.0, "base_d_m": 6.8}


BUILDINGS = {
    "harbor-house": (townhouse, dict()),
    "townhouse-narrow": (townhouse, dict(W=5.8, D=7.0, storeys=3, floor_h=(2.8, 2.6, 2.4), pitch=45, bays=2, dormers=0,
                                         chimneys=("left",), door_x=4.2, flower_boxes=(1, 2), string_course=False)),
    "townhouse-wide": (townhouse, dict(W=9.2, D=7.4, bays=3, door_x=4.6, dormers=2, pitch=38, chimneys=("right",),
                                       flower_boxes=(0, 1), gable_window=True, FL=0.32)),
    "merchant-house": (townhouse, dict(W=11.0, D=9.0, storeys=3, floor_h=(3.0, 3.1, 2.6), pitch=40, FL=0.64, bays=3,
                                       door_x=5.5, win_w=(1.1, 1.15, 1.0), win_h=(1.6, 1.95, 1.3), door_w=1.35,
                                       door_h=2.8, dormers=2, rustication=True, flower_boxes=(1,))),
    "fisherman-cottage": (townhouse, dict(W=8.2, D=5.6, storeys=1, floor_h=(2.5,), pitch=45, FL=0.16, bays=3, door_x=4.1,
                                          win_w=(0.85,), win_h=(1.05,), door_w=0.95, door_h=2.05, dormers=1, dormer_h=0.9,
                                          chimneys=("right",), string_course=False, back=True, flower_boxes=(0,),
                                          lean="left", gable_window=False)),
    "tavern": (townhouse, dict(W=9.6, D=8.2, bays=3, door_x=4.8, pitch=40, dormers=2, porch_on=True, sign=True,
                               chimneys=("right", "left"), flower_boxes=(1,), FL=0.32)),
    "chandler-shop": (townhouse, dict(W=8.0, D=7.4, bays=2, door_x=2.0, pitch=44, dormers=1, shop=True, sign=True,
                                      chimneys=("right",), flower_boxes=(1,), FL=0.16)),
    "warehouse": (warehouse, dict()),
    "lighthouse": (lighthouse, dict()),
}


def build(name):
    H.clear_scene()
    fn, kw = BUILDINGS[name]
    parts, spec = fn(name, **kw)
    G = K.Geo()
    H.player(G, kw.get("W", 7.4) + 1.2 if fn is townhouse else (12.4 if fn is warehouse else 4.2), -2.2, 0, 0.3)
    scale = G.build("ScalePlayer")
    out = os.path.join(H.HERE, name)
    ob, facts = H.finish("Building_" + "".join(w.title() for w in name.split("-")), parts, out, {"name": name, **spec})
    H.save(os.path.join(out, name + ".blend"), [ob] + scale, facts)


if __name__ == "__main__":
    ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for n in (ARGS or list(BUILDINGS)):
        build(n)
