"""The four harbor landmarks, revised after review ("structurally good, but they look too similar"). Same kit and
construction rules as build_buildings.py; each one now says what it is before you read a sign.

- merchant-house-v2: a substantial Georgian merchant's house: five bays, a projecting centre bay with a pediment and
  an oculus, a doorcase with pilasters under an iron balcony, a raised ground floor up six steps with railings,
  banded (rusticated) ground floor, tall first-floor windows with stone surrounds and hoods, a bracketed cornice,
  paired chimney stacks, and a forecourt terrace with a balustrade.
- tavern-v2: a wide arched door under a timber veranda with benches, a table and hanging lanterns, a bow window,
  a big hanging sign on a scrolled bracket at the corner, barrels outside.
- chandler-shop-v2: a full shopfront (two display windows with goods, recessed door, pilasters, a long fascia with a
  name board and a ship's wheel), a deep canvas awning with a scalloped edge, an anchor, oars, rope coils on pegs,
  a lantern sign, goods outside. Its stall (the shop's interaction point) is not moved: see README.
- warehouse-v2: a cargo building: three loading doors stacked in the gable under a hoist beam with pulley, rope and
  hook, a timber loading dock at cart-bed height with steps, a ramp and a fender, a wall crane on the dock, cart
  doors on the long side, buttresses and iron tie plates, a ridge vent, crates, barrels and sacks on the dock.

  blender -b --factory-startup --python build_landmarks.py -- [names]   ->  <name>/<name>.blend + facts
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import harborkit as H
from harborkit import K, X, Y, Z, block, prism, window, door, quoins, gable_roof, chimney
import build_buildings as BB
import build_kit as BK
import bmesh
from mathutils import Vector, Matrix


# ------------------------------------------------------------------ shared details
def architrave(G, x, z, w, h, y0=0.0, hood=True, key=False):
    """A dressed stone surround round a window opening, with a cornice hood (and keystone) over it."""
    t, pr = 0.16, 0.06
    block(G["Dressed"], (x - w / 2 - t, y0 - pr, z - 0.02), (x - w / 2, y0 + 0.02, z + h))
    block(G["Dressed"], (x + w / 2, y0 - pr, z - 0.02), (x + w / 2 + t, y0 + 0.02, z + h))
    block(G["Dressed"], (x - w / 2 - t, y0 - pr, z + h), (x + w / 2 + t, y0 + 0.02, z + h + t))
    block(G["Dressed"], (x - w / 2 - t - 0.04, y0 - 0.11, z - 0.1), (x + w / 2 + t + 0.04, y0 + 0.02, z - 0.02))
    if hood:
        block(G["Dressed"], (x - w / 2 - t - 0.12, y0 - 0.24, z + h + t), (x + w / 2 + t + 0.12, y0 + 0.02, z + h + t + 0.12))
    if key:
        block(G["Dressed"], (x - 0.1, y0 - 0.1, z + h - 0.06), (x + 0.1, y0 + 0.02, z + h + t + 0.04))


def railing(G, pts, h=0.95, step=0.14, r=0.012):
    """An iron railing along a polyline (each point carries its own floor height): top and bottom rails, balusters,
    a heavier post at each corner."""
    pts = [Vector(p) for p in pts]
    K.tube(G["Iron"], [p + Z * h for p in pts], 0.022, n=6)
    K.tube(G["Iron"], [p + Z * 0.1 for p in pts], 0.014, n=6)
    for p in pts:
        K.tube(G["Iron"], [p, p + Z * (h + 0.04)], 0.026, n=6)
    for a, b in zip(pts, pts[1:]):
        n = max(1, int((b - a).length / step))
        for i in range(1, n):
            q = a.lerp(b, i / n)
            K.tube(G["Iron"], [q + Z * 0.1, q + Z * h], r, n=4)


def wall_lamp(G, x, y_face, z, out=-1):
    K.beam(G["Iron"], Vector((x, y_face, z + 0.45)), Vector((x, y_face + out * 0.42, z + 0.45)), 0.04, 0.03, up=Z)
    K.tube(G["Iron"], [Vector((x, y_face, z + 0.1)), Vector((x, y_face + out * 0.2, z + 0.2)), Vector((x, y_face + out * 0.4, z + 0.43))], 0.015, n=6)
    BK._hanging_lantern(G, Vector((x, y_face + out * 0.42, z + 0.43)), 0.55)


def tie_plate(G, x, y_face, z, face=-1):
    """An S-shaped iron tie-rod plate (it holds the floor beams to the wall)."""
    p = Vector((x, y_face + face * 0.02, z))
    path = [p + Vector((0, 0, 0.32 * math.sin(t) * 1.0)) + Vector((0.18 * math.sin(2 * t), 0, 0)) for t in [math.pi * (k / 10 - 0.5) for k in range(11)]]
    K.tube(G["Iron"], path, 0.025, n=6)
    K.lathe(G["Iron"], [(0, 0), (0.04, 0), (0.04, 0.03), (0, 0.05)], 6, p, axis=(0, face, 0))


# ------------------------------------------------------------------ merchant house
def merchant_house(name):
    W, D, FL, pitch = 13.2, 9.6, 0.9, 38
    fh = (3.3, 3.3, 2.7)
    EH = FL + sum(fh) + 0.35
    sl = math.tan(math.radians(pitch))
    RH = EH + (D / 2) * sl
    G = K.Geo()
    extra_parts = []
    cut_m, cut_p = bmesh.new(), bmesh.new()
    mass = H.gable_mass(W, D, EH, RH)
    block(G["Dressed"], (-0.08, -0.08, 0), (W + 0.08, D + 0.08, FL + 0.05))           # raised ground floor plinth
    xs = [W * (i + 0.5) / 5 for i in range(5)]
    xc, pw, py = W / 2, 3.6, -0.5
    z1, z2 = FL + fh[0], FL + fh[0] + fh[1]
    # the projecting centre bay with its pediment (a separate stone mass, cut for its own openings)
    pbm = bmesh.new()
    block(pbm, (xc - pw / 2, py, 0), (xc + pw / 2, 0.3, EH))
    ped_h = 1.65
    prism(pbm, [(xc - pw / 2 - 0.12, EH), (xc + pw / 2 + 0.12, EH), (xc, EH + ped_h)], X, Z, Y, py, 2.3)
    pav = K.obj_from_bm("Pavilion", pbm, "Stone")
    block(G["Dressed"], (xc - pw / 2 - 0.08, py - 0.08, 0), (xc + pw / 2 + 0.08, 0.0, FL + 0.05))
    # centre bay: door up six steps, doorcase, balcony and french window, a window above, the oculus
    door(G, cut_p, xc, FL, 1.4, 2.85, wall_face_y=py, depth=0.34, steps=6, step_h=FL / 6, voussoirs=9)
    for s in (-1, 1):
        px = xc + s * (0.7 + 0.42)
        block(G["Dressed"], (px - 0.16, py - 0.2, FL), (px + 0.16, py + 0.02, FL + 3.22))
        block(G["Dressed"], (px - 0.21, py - 0.25, FL), (px + 0.21, py + 0.02, FL + 0.3))        # pilaster bases
        block(G["Dressed"], (px - 0.21, py - 0.25, FL + 3.0), (px + 0.21, py + 0.02, FL + 3.22))  # capitals
        railing(G, [(xc + s * 1.45, py - 2.16 - 0.15, 0.0), (xc + s * 1.45, py - 0.15, FL)], h=0.9)
    block(G["Dressed"], (xc - 1.45, py - 0.3, FL + 3.22), (xc + 1.45, py + 0.02, FL + 3.42))      # entablature
    block(G["Dressed"], (xc - 1.3, py - 0.95, FL + 3.42), (xc + 1.3, py, FL + 3.54))              # balcony slab
    for s in (-1, 1):                                                                         # its consoles
        prism(G["Dressed"], [(py, FL + 3.42), (py - 0.85, FL + 3.42), (py - 0.2, FL + 2.85), (py, FL + 2.85)], Y, Z, X,
              xc + s * 1.05 - 0.09, xc + s * 1.05 + 0.09)
    railing(G, [(xc - 1.2, py - 0.02, FL + 3.54), (xc - 1.2, py - 0.88, FL + 3.54), (xc + 1.2, py - 0.88, FL + 3.54),
                (xc + 1.2, py - 0.02, FL + 3.54)], h=0.95)
    window(G, cut_p, xc, FL + 3.58, 1.3, 2.4, wall_face_y=py, panes=(2, 4), shutters=False, lintel=False, sill=False)
    architrave(G, xc, FL + 3.58, 1.3, 2.4, py, hood=True, key=True)
    window(G, cut_p, xc, z2 + 0.6, 1.05, 1.5, wall_face_y=py, panes=(2, 3), shutters=False, lintel=False)
    architrave(G, xc, z2 + 0.6, 1.05, 1.5, py, hood=False, key=True)
    oz = EH + 0.72
    K.lathe(cut_p, [(0, -0.3), (0.42, -0.3), (0.42, 0.3), (0, 0.3)], 16, (xc, py, oz), axis=(0, 1, 0), flat=False)
    K.torus(G["Dressed"], Vector((xc, py - 0.03, oz)), (0, 1, 0), 0.5, 0.09, 16, 6)
    K.lathe(G["Glass"], [(0, -0.01), (0.42, -0.01), (0.42, 0.01), (0, 0.01)], 16, (xc, py + 0.22, oz), axis=(0, 1, 0), flat=False)
    for a in (0, 90):
        d = Vector((math.cos(math.radians(a)), 0, math.sin(math.radians(a))))
        K.beam(G["WinFrame"], Vector((xc, py + 0.2, oz)) - d * 0.42, Vector((xc, py + 0.2, oz)) + d * 0.42, 0.04, 0.03, up=Y)
    # pediment: raking cornices, a horizontal cornice under it, a little roof back into the main roof
    for s in (-1, 1):
        a = Vector((xc + s * (pw / 2 + 0.2), py - 0.06, EH - 0.02))
        b = Vector((xc, py - 0.06, EH + ped_h + 0.06))
        K.beam(G["Dressed"], a, b, 0.22, 0.24, up=Vector((-s * ped_h, 0, pw / 2 + 0.2)).normalized())
        n = Vector((s * ped_h, 0, pw / 2 + 0.3)).normalized()
        qa, qb = (xc + s * (pw / 2 + 0.34), EH - 0.04), (xc, EH + ped_h + 0.14)
        quad = [qa, qb, (qb[0] - n.x * 0.12, qb[1] - n.z * 0.12), (qa[0] - n.x * 0.12, qa[1] - n.z * 0.12)]
        prism(G["Roof"], quad, X, Z, Y, py - 0.3, 2.6)
    block(G["Dressed"], (xc - pw / 2 - 0.2, py - 0.3, EH - 0.28), (xc + pw / 2 + 0.2, py + 0.02, EH - 0.02))
    # outer bays: banded ground floor, tall first-floor windows with surrounds and hoods, plain second floor
    for i, x in enumerate(xs):
        if i == 2:
            continue
        window(G, cut_m, x, FL + 0.75, 1.1, 1.75, panes=(2, 3), shutters=False, lintel=True)
        window(G, cut_m, x, z1 + 0.45, 1.2, 2.2, panes=(2, 4), shutters=False, lintel=False)
        architrave(G, x, z1 + 0.45, 1.2, 2.2, 0.0, hood=True)
        window(G, cut_m, x, z2 + 0.6, 1.05, 1.5, panes=(2, 3), shutters=False, lintel=False)
        architrave(G, x, z2 + 0.6, 1.05, 1.5, 0.0, hood=False)
    zz = FL + 0.1
    while zz < z1 - 0.35:                                     # rustication, stopping at openings and the centre bay
        win = FL + 0.6 < zz + 0.4 and zz < FL + 0.75 + 1.75 + 0.3
        gaps = [(xc - pw / 2 - 0.02, xc + pw / 2 + 0.02)] + ([(x - 0.78, x + 0.78) for i, x in enumerate(xs) if i != 2] if win else [])
        x0 = 0.0
        for g0, g1 in sorted(gaps) + [(W, W)]:
            if g0 - x0 > 0.2:
                block(G["Dressed"], (x0 + 0.02, -0.05, zz), (g0 - 0.02, 0.0, zz + 0.4))
            x0 = max(x0, g1)
        for g0, g1 in ((xc - pw / 2, xc - 1.32), (xc + 1.32, xc + pw / 2)):     # the centre bay's own banding
            block(G["Dressed"], (g0 + 0.02, py - 0.05, zz), (g1 - 0.02, py, zz + 0.4))
        zz += 0.46
    for zc_ in (z1 - 0.08, z2 - 0.08):                        # string courses
        block(G["Dressed"], (-0.05, -0.08, zc_), (W + 0.05, 0.0, zc_ + 0.18))
        block(G["Dressed"], (xc - pw / 2 - 0.05, py - 0.08, zc_), (xc + pw / 2 + 0.05, py, zc_ + 0.18))
    # bracketed cornice under the eaves
    block(G["Dressed"], (-0.1, -0.34, EH - 0.5), (W + 0.1, 0.0, EH - 0.3))
    k = 0
    while 0.25 + k * 0.55 < W:
        mx = 0.25 + k * 0.55
        if not (xc - pw / 2 - 0.1 < mx < xc + pw / 2 + 0.1):
            block(G["Dressed"], (mx - 0.06, -0.28, EH - 0.72), (mx + 0.06, 0.0, EH - 0.5))
        k += 1
    for side, x in ((-1, 0.0), (1, W)):
        quoins(G, x, 0.0, FL + 0.05, EH - 0.5, side)
        BB.quoins_back(G, x, D, FL + 0.05, EH, side)
    for side, x in ((-1, xc - pw / 2), (1, xc + pw / 2)):
        quoins(G, x, py, FL + 0.05, EH - 0.3, side, wrap=False)
    # back: three floors of plain windows and a back door
    for zb in (FL + 0.9, z1 + 0.8, z2 + 0.7):
        for xb in (W * 0.2, W * 0.5, W * 0.8):
            if zb == FL + 0.9 and abs(xb - W * 0.5) < 0.1:
                continue
            window(G, cut_m, xb, zb, 1.0, 1.4, wall_face_y=D, face=1, panes=(2, 3), shutters=False)
    door(G, cut_m, W * 0.5, FL, 1.0, 2.2, wall_face_y=D, face=1, arch=False, steps=6, step_h=FL / 6)
    for M_ in (Matrix.Translation((0, D, 0)) @ Matrix.Rotation(math.radians(-90), 4, "Z"),   # left gable, faces -X
               Matrix.Translation((W, 0, 0)) @ Matrix.Rotation(math.radians(90), 4, "Z")):  # right gable, faces +X
        Gg, cg = K.Geo(), bmesh.new()
        for k, (zb, (ww, hh)) in enumerate(((FL + 0.9, (0.95, 1.5)), (z1 + 0.7, (1.0, 1.9)), (z2 + 0.65, (0.95, 1.4)))):
            # 3 Dec evening (Q4: "the side windows are plain"): the same surrounds as the front, a hood over the
            # principal (first) floor; the ground floor keeps its lintel, as on the front
            window(Gg, cg, D / 2, zb, ww, hh, panes=(2, 3), shutters=False, lintel=k == 0)
            if k:
                architrave(Gg, D / 2, zb, ww, hh, 0.0, hood=k == 1)
        bmesh.ops.transform(cg, matrix=M_, verts=cg.verts)
        for bmx in Gg.bms.values():
            bmesh.ops.transform(bmx, matrix=M_, verts=bmx.verts)
        cut_m.from_mesh(bpy_mesh_from_bm(cg))
        extra_parts.extend(Gg.build("Gable"))
    mass = H.cut(mass, cut_m)
    H.set_mat(mass, "Stone")
    pav = H.cut(pav, cut_p)
    H.set_mat(pav, "Stone")
    gable_roof(G, W, D, EH, RH, ov=0.4, verge=0.22, downpipe_x=0.3)
    for x in (2.4, W - 2.4):
        H.dormer(G, None, x, 1.15, EH, RH, D, w=1.3, h=1.3)
    for cx in (0.55, W - 0.55):                              # paired stacks at both gables
        for cy in (D / 2 - 2.2, D / 2 + 2.2):
            zr = EH + (D / 2 - abs(cy - D / 2)) * sl
            chimney(G, cx, cy, EH - 0.3, zr + 1.5, w=1.0, d=0.7, pots=3)
    for s in (-1, 1):
        wall_lamp(G, xc + s * 1.75, py, FL + 1.9)
    # forecourt terrace: the house stands on a terrace above the street (assembled harbor); a balustrade with
    # piers and ball finials along its front edge, open in the middle for the steps down
    ty = -5.2
    for xa, xb in ((-0.6, xc - 1.6), (xc + 1.6, W + 0.6)):
        block(G["Dressed"], (xa, ty - 0.2, 0.0), (xb, ty + 0.2, 0.18))
        block(G["Dressed"], (xa, ty - 0.24, 0.78), (xb, ty + 0.24, 0.92))
        n = int((xb - xa) / 0.32)
        for i in range(n):
            bx = xa + (xb - xa) * (i + 0.5) / n
            K.lathe(G["Dressed"], [(0, 0.18), (0.09, 0.18), (0.06, 0.3), (0.1, 0.5), (0.06, 0.7), (0.09, 0.78), (0, 0.78)], 8, (bx, ty, 0), flat=False)
        for px in (xa, xb):
            block(G["Dressed"], (px - 0.3, ty - 0.3, 0.0), (px + 0.3, ty + 0.3, 1.15))
            K.lathe(G["Dressed"], [(0, 1.15), (0.14, 1.15), (0.08, 1.25)] + [(0.18 * math.sin(math.radians(a)), 1.43 - 0.18 * math.cos(math.radians(a))) for a in range(30, 181, 30)], 10, (px, ty, 0), flat=False)
    block(G["Ground"], (-0.6, ty + 0.2, -0.02), (W + 0.6, -0.08, 0.0))                     # forecourt paving
    return [mass, pav] + G.build(name) + extra_parts, {"W": W, "D": D, "eave_m": round(EH, 2), "ridge_m": round(RH, 2), "storeys": 3,
                                         "pitch_deg": pitch, "floor_level_m": FL, "centre_bay_projection_m": -py,
                                         "pediment_m": ped_h, "terrace_front_m": ty}


# ------------------------------------------------------------------ tavern
def inn_gable(G, s, w=3.6, gable_h=1.5, rise=1.9):
    """3 Dec evening (Q4: "the tavern keeps the townhouse massing"): one big gable over the door bay, its face in the
    wall plane just behind the gutter, framed in exposed oak with plaster between (sole plate, posts, a head rail over
    a pair of windows, a tie beam, a king post and raking struts in the triangle) under its own slate roof running
    back into the main roof. No townhouse in the row has one: the inn is told from the far quay by its roofline."""
    W, D, EH, RH = s["W"], s["D"], s["EH"], s["RH"]
    xc = s["door_x"]
    sl = (RH - EH) / (D / 2)
    zb, ze = EH - 0.15, EH + gable_h
    zr = ze + rise
    yb = (zr + 0.2 - EH) / sl                      # back to where the main roof rises above its ridge
    hw = w / 2
    bm = bmesh.new()
    prism(bm, [(xc - hw, zb), (xc + hw, zb), (xc + hw, ze), (xc, zr), (xc - hw, ze)], X, Z, Y, 0.0, yb)
    body = K.obj_from_bm("InnGable", bm, "Plaster")
    dcut = bmesh.new()
    wz, wh = EH + 0.22, 0.95
    for sx in (-1, 1):
        window(G, dcut, xc + sx * 0.75, wz, 0.8, wh, wall_face_y=0.0, depth=0.12, panes=(2, 3), shutters=False,
               lintel=False, sill=True)
    G.objs.append(H.cut(body, dcut, "innwin"))
    H.set_mat(body, "Plaster")
    T = G["Timber"]
    up = Vector((0, 1, 0))

    def member(a, b, wd=0.15):
        K.beam(T, Vector((a[0], -0.03, a[1])), Vector((b[0], -0.03, b[1])), 0.07, wd, up=up)
    member((xc - hw + 0.02, EH + 0.1), (xc + hw - 0.02, EH + 0.1), 0.17)          # sole plate
    for px in (xc - hw + 0.09, xc + hw - 0.09, xc):                                 # corner posts, middle post
        member((px, EH + 0.1), (px, ze), 0.16)
    for sx in (-1, 1):
        member((xc + sx * 1.22, EH + 0.1), (xc + sx * 1.22, ze), 0.12)              # studs beside the windows
        member((xc + sx * (hw - 0.12), EH + 0.18), (xc + sx * 1.3, wz + wh), 0.11)  # a brace in each outer panel
        member((xc + sx * 0.08, zr - 0.62), (xc + sx * (hw - 0.35), ze + 0.06), 0.13)  # raking struts
    member((xc - hw + 0.1, wz + wh + 0.08), (xc + hw - 0.1, wz + wh + 0.08), 0.12)  # head rail
    member((xc - hw - 0.05, ze), (xc + hw + 0.05, ze), 0.2)                          # tie beam
    member((xc, ze), (xc, zr - 0.22), 0.16)                                          # king post
    # the gable's roof, barge boards with a little drop finial, a ridge cap into the main roof
    ov = 0.32
    for sx in (-1, 1):
        a = Vector((xc + sx * (hw + 0.28), -ov, ze - 0.14))
        b = Vector((xc, -ov, zr + 0.03))
        n = Vector((sx * rise, 0, hw + 0.28)).normalized()
        quad = [(a.x, a.z), (b.x, b.z), (b.x - n.x * 0.12, b.z - n.z * 0.12), (a.x - n.x * 0.12, a.z - n.z * 0.12)]
        prism(G["Roof"], quad, X, Z, Y, -ov, yb)
        K.beam(T, Vector((a.x, -ov - 0.03, a.z - 0.06)), Vector((b.x, -ov - 0.03, b.z - 0.03)), 0.24, 0.05, up=Z)
    K.tube(G["Roof"], [Vector((xc, -ov, zr + 0.06)), Vector((xc, yb, zr + 0.06))], 0.08, n=8)
    K.beam(T, Vector((xc, -ov - 0.05, zr - 0.05)), Vector((xc, -ov - 0.05, zr - 0.62)), 0.09, 0.09, up=Y)


def tavern_extra(G, cutters, s):
    W, D, EH, FL, xs = s["W"], s["D"], s["EH"], s["FL"], s["xs"]
    inn_gable(G, s)
    x = xs[0]
    # bow window on the left bay: a real opening behind it, a stone base, glazing on three faces, a little roof
    block(cutters, (x - 0.8, -0.2, FL + 0.55), (x + 0.8, 0.3, FL + 2.35))
    out = [(x - 1.15, 0.0), (x - 0.8, -0.78), (x + 0.8, -0.78), (x + 1.15, 0.0)]
    prism(G["Dressed"], out, X, Y, Z, 0.0, FL + 0.5)
    big = [(x - 1.22, 0.0), (x - 0.84, -0.86), (x + 0.84, -0.86), (x + 1.22, 0.0)]
    prism(G["WinFrame"], big, X, Y, Z, FL + 0.5, FL + 0.6)
    prism(G["WinFrame"], big, X, Y, Z, FL + 2.3, FL + 2.52)
    for a, b in zip(out, out[1:]):
        a3, b3 = Vector((a[0], a[1], 0)), Vector((b[0], b[1], 0))
        e = (b3 - a3).normalized()
        nrm = Vector((e.y, -e.x, 0))
        K.box(G["Glass"], (a3 + b3) / 2 - nrm * 0.03 + Z * (FL + 1.45), e, nrm, Z, (b3 - a3).length / 2 - 0.05, 0.01, 0.85)
        seg = (b3 - a3).length
        for t in (0.0, 1.0):                                  # corner posts
            p = a3.lerp(b3, t) + nrm * 0.0
            K.beam(G["WinFrame"], p + Z * (FL + 0.6), p + Z * (FL + 2.3), 0.08, 0.08, up=nrm)
        for k in range(1, max(2, int(seg / 0.3))):            # glazing bars: small panes, in front of the glass
            p = a3.lerp(b3, k / max(2, int(seg / 0.3))) + nrm * 0.0
            K.beam(G["WinFrame"], p + Z * (FL + 0.6), p + Z * (FL + 2.3), 0.035, 0.035, up=nrm)
        for zz in (FL + 1.17, FL + 1.74):
            K.beam(G["WinFrame"], a3 + Z * zz, b3 + Z * zz, 0.035, 0.035, up=Z)
    prism(G["Roof"], [(0.0, FL + 2.98), (-0.98, FL + 2.52), (-0.98, FL + 2.62), (0.0, FL + 3.08)], Y, Z, X, x - 1.3, x + 1.3)
    # the veranda over the door and the right bay: posts on pads, beam, braces, a slate lean-to with rafters
    x0, x1, dp = xs[0] + 1.5, W - 0.25, 2.3
    hb = FL + 2.75
    posts = [x0, (x0 + x1) / 2, x1]
    for px in posts:
        block(G["Dressed"], (px - 0.18, -dp - 0.18, 0.0), (px + 0.18, -dp + 0.18, 0.15))
        K.beam(G["Timber"], Vector((px, -dp, 0.15)), Vector((px, -dp, hb)), 0.18, 0.18, up=X)
        for d in (-1, 1):
            if (px == x0 and d < 0) or (px == x1 and d > 0):
                continue
            K.beam(G["Timber"], Vector((px, -dp, hb - 0.55)), Vector((px + d * 0.5, -dp, hb - 0.02)), 0.1, 0.1, up=Vector((0, 1, 0)))
    K.beam(G["Timber"], Vector((x0 - 0.2, -dp, hb + 0.1)), Vector((x1 + 0.2, -dp, hb + 0.1)), 0.22, 0.14, up=Z)
    for px in (x0, x1):
        K.beam(G["Timber"], Vector((px, 0.0, hb + 0.25)), Vector((px, -dp - 0.1, hb + 0.25)), 0.1, 0.16, up=Z)
    zw = FL + 3.42
    k = 0
    while x0 - 0.1 + k * 0.6 <= x1 + 0.1:
        rx = x0 - 0.1 + k * 0.6
        K.beam(G["Timber"], Vector((rx, 0.0, zw - 0.12)), Vector((rx, -dp - 0.3, hb + 0.26)), 0.1, 0.07, up=Z)
        k += 1
    prism(G["Roof"], [(0.0, zw), (-dp - 0.42, hb + 0.3), (-dp - 0.42, hb + 0.42), (0.0, zw + 0.12)], Y, Z, X, x0 - 0.35, x1 + 0.35)
    scal = [(x0 - 0.35 + (x1 - x0 + 0.7) * i / 24, hb + 0.28 - (0.0 if i % 2 == 0 else 0.12)) for i in range(25)]
    prism(G["Timber"], scal + [(x1 + 0.35, hb + 0.45), (x0 - 0.35, hb + 0.45)], X, Z, Y, -dp - 0.46, -dp - 0.42)
    for px in ((x0 + posts[1]) / 2, (posts[1] + x1) / 2):
        K.tube(G["Iron"], [Vector((px, -dp, hb)), Vector((px, -dp, hb - 0.25))], 0.012, n=5)
        BK._hanging_lantern(G, Vector((px, -dp, hb - 0.25)), 0.5)
    # outside: a bench against the wall, a trestle table and a bench on the street side; barrels by the bow window
    tx = xs[2]
    BK.bench(G, at=(tx, -0.62, 0.0), L=1.9)
    block(G["Timber"], (tx - 0.95, -1.62, 0.72), (tx + 0.95, -1.02, 0.78))
    for s in (-1, 1):
        for d in (-1, 1):
            K.beam(G["Timber"], Vector((tx + s * 0.7, -1.32 + d * 0.25, 0.0)), Vector((tx + s * 0.7, -1.32, 0.72)), 0.07, 0.07, up=X)
    block(G["Timber"], (tx - 0.9, -2.12, 0.42), (tx + 0.9, -1.88, 0.47))
    for s in (-1, 1):
        block(G["Timber"], (tx + s * 0.7 - 0.04, -2.1, 0.0), (tx + s * 0.7 + 0.04, -1.9, 0.42))
    for bx, by in ((0.25, -1.25), (0.9, -1.55), (0.45, -2.05)):
        BK.barrel(G, at=(bx, by, 0.0))
    BK.barrel(G, at=(x + 0.2, -2.2, 0.0))
    K.lathe(G["Timber"], [(0, 0.9), (0.42, 0.9), (0.42, 0.95), (0, 0.95)], 12, (x + 0.2, -2.2, 0), flat=False)
    # the big sign at the corner: a scrolled iron bracket, a board on chains, a carved tankard on top
    sx_, sz = 0.42, FL + 3.75
    K.beam(G["Iron"], Vector((sx_, 0.02, sz)), Vector((sx_, -1.75, sz)), 0.06, 0.05, up=Z)
    K.tube(G["Iron"], [Vector((sx_, 0.0, sz - 0.8)), Vector((sx_, -0.4, sz - 0.55)), Vector((sx_, -0.85, sz - 0.2)), Vector((sx_, -1.15, sz - 0.03))], 0.022, n=6)
    path = [Vector((sx_, -0.62 - 0.18 * math.cos(t), sz - 0.32 - 0.18 * math.sin(t) * (1 - t / 9))) for t in [k * 0.45 for k in range(14)]]
    K.tube(G["Iron"], path, 0.014, n=5)
    for yy in (-1.6, -0.75):
        K.tube(G["Iron"], [Vector((sx_, yy, sz - 0.03)), Vector((sx_, yy, sz - 0.28))], 0.01, n=4)
    block(G["Timber"], (sx_ - 0.04, -1.68, sz - 1.08), (sx_ + 0.04, -0.67, sz - 0.28))
    block(G["Timber"], (sx_ - 0.06, -1.72, sz - 0.33), (sx_ + 0.06, -0.63, sz - 0.27))
    block(G["Timber"], (sx_ - 0.06, -1.72, sz - 1.12), (sx_ + 0.06, -0.63, sz - 1.06))
    K.lathe(G["Brass"], [(0, 0), (0.11, 0), (0.12, 0.2), (0.11, 0.26), (0, 0.26)], 10, (sx_, -1.2, sz + 0.03), flat=False)
    K.torus(G["Brass"], Vector((sx_, -1.07, sz + 0.15)), (1, 0, 0), 0.06, 0.015, 10, 5)


# ------------------------------------------------------------------ chandler
def anchor(G, base, lean=0.12, s=1.0):
    """A ship's anchor stood against a wall: shank, ring, stock (crosswise), curved arms with flukes."""
    b = Vector(base)
    top = b + Vector((0, lean, 1.45 * s))
    K.beam(G["Iron"], b + Vector((0, 0, 0.12 * s)), top, 0.07 * s, 0.07 * s, up=Vector((1, 0, 0)))
    K.torus(G["Iron"], top + Vector((0, 0.01, 0.12 * s)), (1, 0, 0), 0.11 * s, 0.022 * s, 12, 5)
    st = b + Vector((0, lean * 0.8, 1.2 * s))
    K.beam(G["Timber"], st - Vector((0, 0.45 * s, 0)), st + Vector((0, 0.45 * s, 0)), 0.09 * s, 0.09 * s, up=Z)
    arc = K.arc(b + Vector((0, 0, 0.5 * s)), Vector((1, 0, 0)), Z, 0.45 * s, 200, 340, 10)
    K.sweep(G["Iron"], arc, K.chamfer_rect(0.07 * s, 0.06 * s), up=Vector((0, 1, 0)))
    for p, sg in ((arc[0], -1), (arc[-1], 1)):
        prism(G["Iron"], [(p.x, p.z + 0.02), (p.x + sg * 0.16 * s, p.z + 0.2 * s), (p.x + sg * 0.02, p.z + 0.26 * s)], X, Z, Y, p.y - 0.015, p.y + 0.015)


def ships_wheel(G, c, R=0.45, axis=(0, 1, 0)):
    c = Vector(c)
    K.torus(G["Door"], c, axis, R, 0.035, 24, 6)
    K.lathe(G["Brass"], [(0, -0.06), (0.09, -0.06), (0.09, 0.06), (0, 0.06)], 10, c, axis=axis, flat=False)
    for i in range(8):
        a = math.radians(22.5 + 45 * i)
        d = Vector((math.cos(a), 0, math.sin(a)))
        K.tube(G["Door"], [c + d * 0.08, c + d * (R + 0.15)], 0.018, n=6)
        K.lathe(G["Door"], [(0, 0), (0.025, 0.0), (0.03, 0.05), (0, 0.08)], 6, c + d * (R + 0.13), axis=d, flat=False)


def lucam(G, s, xc=6.0, hw=0.85, proj=0.95, h_below=0.75, h_above=0.9, rise=0.9):
    """3 Dec evening (Q4: "the Chandler keeps the townhouse massing"): a lucam, the boarded hoist housing of a sail
    loft, projecting from the front slope over the street on two timber struts, with a pair of loading doors, a hoist
    beam out of its gable with a pulley, rope and hook. It stands between the first-floor windows (clear of the open
    shutters and the lintels) and its body hides the eave, fascia and gutter where they pass through it."""
    D, EH, RH = s["D"], s["EH"], s["RH"]
    sl = (RH - EH) / (D / 2)
    zb, ze = EH - h_below, EH + h_above
    zr = ze + rise
    yb = (zr + 0.2 - EH) / sl
    T = G["Timber"]
    prism(T, [(xc - hw, zb), (xc + hw, zb), (xc + hw, ze), (xc, zr), (xc - hw, ze)], X, Z, Y, -proj, yb)
    for zz in [zb + 0.18 * k for k in range(1, int((ze - zb) / 0.18) + 1)]:        # weatherboard laps on the cheeks
        for sx in (-1, 1):
            block(T, (xc + sx * hw - (0.0 if sx > 0 else 0.025), -proj, zz - 0.025),
                  (xc + sx * hw + (0.025 if sx > 0 else 0.0), max(0.0, (zz - EH) / sl), zz))   # up to the roof
    # the loading doors: a frame, two ledged leaves (one ajar), strap hinges, a sill with a worn iron edge
    x0, x1, z0, z1 = xc - 0.6, xc + 0.6, zb + 0.12, ze - 0.06
    for a, b in (((x0 - 0.1, z0 - 0.08), (x1 + 0.1, z0)), ((x0 - 0.1, z1), (x1 + 0.1, z1 + 0.1)),
                 ((x0 - 0.1, z0), (x0, z1)), ((x1, z0), (x1 + 0.1, z1))):
        block(T, (a[0], -proj - 0.06, a[1]), (b[0], -proj + 0.01, b[1]))
    block(G["Door"], (x0, -proj - 0.03, z0), (xc - 0.01, -proj + 0.01, z1))
    K.box(G["Door"], Vector((xc + 0.36, -proj - 0.2, (z0 + z1) / 2)), Vector((0.8, 0.6, 0)),     # the right leaf,
          Vector((-0.6, 0.8, 0)), Z, 0.3, 0.02, (z1 - z0) / 2)                                    # swung open
    with H.detail():
        for zz in (z0 + 0.25, z1 - 0.3):
            block(G["Iron"], (x0 + 0.02, -proj - 0.045, zz), (x0 + 0.45, -proj - 0.03, zz + 0.05))
    block(G["Iron"], (x0 - 0.1, -proj - 0.1, z0 - 0.02), (x1 + 0.1, -proj - 0.06, z0 + 0.02))
    # the bearer and struts that carry it
    block(T, (xc - hw - 0.05, -proj - 0.04, zb - 0.16), (xc + hw + 0.05, -proj + 0.16, zb))
    for sx in (-1, 1):
        px = xc + sx * 0.35
        K.beam(T, Vector((px, 0.0, zb - 0.95)), Vector((px, -proj + 0.08, zb - 0.08)), 0.12, 0.12, up=X)
        block(T, (px - 0.07, -0.08, zb - 1.2), (px + 0.07, 0.0, zb - 0.75))               # wall post the strut sits on
    # its roof, barge boards, the hoist beam with a pulley, rope and hook
    ov = 0.18
    for sx in (-1, 1):
        a = Vector((xc + sx * (hw + 0.2), -proj - ov, ze - 0.12))
        b = Vector((xc, -proj - ov, zr + 0.03))
        n = Vector((sx * rise, 0, hw + 0.2)).normalized()
        quad = [(a.x, a.z), (b.x, b.z), (b.x - n.x * 0.1, b.z - n.z * 0.1), (a.x - n.x * 0.1, a.z - n.z * 0.1)]
        prism(G["Roof"], quad, X, Z, Y, -proj - ov, yb)
        K.beam(T, Vector((a.x, -proj - ov - 0.02, a.z - 0.05)), Vector((b.x, -proj - ov - 0.02, b.z - 0.02)), 0.2, 0.04, up=Z)
    zh = zr - 0.32
    K.beam(T, Vector((xc, 0.3, zh)), Vector((xc, -proj - 0.85, zh)), 0.16, 0.18, up=X)
    py = -proj - 0.7
    K.lathe(T, [(0, -0.04), (0.14, -0.04), (0.14, 0.04), (0, 0.04)], 12, (xc, py, zh - 0.25), axis=(1, 0, 0), flat=False)
    K.tube(G["Iron"], [Vector((xc, py, zh - 0.09)), Vector((xc, py, zh - 0.25))], 0.018, n=5)
    K.tube(G["Cloth"], [Vector((xc, py - 0.13, zh - 0.25)), Vector((xc, py - 0.13, zb - 0.55))], 0.02, n=6)
    K.tube(G["Iron"], [Vector((xc, py - 0.13, zb - 0.55)), Vector((xc, py - 0.13, zb - 0.72)), Vector((xc + 0.07, py - 0.13, zb - 0.8)),
                       Vector((xc + 0.11, py - 0.13, zb - 0.72))], 0.02, n=6)
    K.tube(G["Cloth"], [Vector((xc, py + 0.13, zh - 0.25)), Vector((xc, -proj - 0.12, z0 + 0.5)), Vector((xc + hw - 0.1, -proj - 0.08, z0 + 0.35))], 0.02, n=6)


def chandler_extra(G, cutters, s):
    W, FL = s["W"], s["FL"]
    lucam(G, s)
    H.dormer(G, None, 2.4, 1.15, s["EH"], s["RH"], s["D"], h=1.25, pitch_rise=0.55)
    for a, b in ((0.35, 3.55), (5.45, 8.65)):                # two display windows
        block(cutters, (a + 0.12, -0.1, 0.62), (b - 0.12, 0.3, FL + 2.5))
        block(G["WinFrame"], (a, -0.38, 0.0), (b, 0.0, 0.62))
        block(G["WinFrame"], (a, -0.44, 0.62), (b, -0.24, 0.7))
        block(G["Glass"], (a + 0.12, -0.3, 0.7), (b - 0.12, -0.27, FL + 2.45))
        n = 5
        for i in range(1, n):
            xx = a + (b - a) * i / n
            block(G["WinFrame"], (xx - 0.025, -0.33, 0.7), (xx + 0.025, -0.25, FL + 2.45))
        block(G["WinFrame"], (a + 0.12, -0.33, FL + 1.95), (b - 0.12, -0.25, FL + 2.01))
        block(G["WinFrame"], (a + 0.12, -0.33, FL + 2.45), (b - 0.12, -0.2, FL + 2.55))
        # goods in the window: rope coils, a lantern, bottles, a folded sail on the display board
        block(G["Timber"], (a + 0.15, -0.22, 0.62), (b - 0.15, 0.25, 0.72))
        BK.rope_coil(G, at=(a + 0.6, 0.02, 0.72), r0=0.08, r1=0.24, layers=2, rr=0.026)
        BK._hanging_lantern(G, Vector((a + 1.6, 0.02, 1.62)), 0.55)
        for k in range(4):
            K.lathe(G["Glass"], [(0, 0), (0.05, 0), (0.05, 0.2), (0.02, 0.26), (0.02, 0.3), (0, 0.3)], 8, (b - 0.9 + k * 0.13, 0.05, 0.72), flat=False)
        block(G["Cloth"], (a + 2.1, -0.15, 0.72), (a + 2.7, 0.2, 0.9))
    for xx in (0.2, 3.7, 5.3, 8.8):                          # pilasters
        block(G["WinFrame"], (xx - 0.15, -0.48, 0.0), (xx + 0.15, 0.0, FL + 2.62))
    block(G["WinFrame"], (-0.02, -0.52, FL + 2.62), (W + 0.02, 0.0, FL + 3.08))   # fascia
    block(G["Plaster"], (0.55, -0.55, FL + 2.68), (W - 0.55, -0.52, FL + 3.0))    # name board
    block(G["WinFrame"], (-0.14, -0.64, FL + 3.08), (W + 0.14, 0.0, FL + 3.2))    # cornice
    ships_wheel(G, (4.5, -0.66, FL + 2.85), 0.4)
    # the awning: canvas from over the cornice out to a scalloped valance, on iron brackets
    z0, z1, yo = FL + 2.58, FL + 2.08, -2.15                  # below the fascia: name board and wheel stay in view
    block(G["WinFrame"], (0.05, -0.62, z0 - 0.02), (W - 0.05, -0.48, z0 + 0.12))   # the awning box
    prism(G["Cloth"], [(-0.5, z0), (yo, z1), (yo, z1 - 0.03), (-0.5, z0 - 0.03)], Y, Z, X, 0.05, W - 0.05)
    scal = [(0.05 + (W - 0.1) * i / 30, z1 - 0.03 - (0.0 if i % 2 == 0 else 0.16)) for i in range(31)]
    prism(G["Cloth"], scal + [(W - 0.05, z1), (0.05, z1)], X, Z, Y, yo - 0.02, yo + 0.01)
    for xx in (0.2, 3.7, 5.3, 8.8):
        K.tube(G["Iron"], [Vector((xx, -0.48, FL + 2.3)), Vector((xx, yo + 0.05, z1 - 0.04))], 0.016, n=6)
    # maritime trade on the street: an anchor, crossed oars, rope coils on pegs, barrels, crates, a coil on the ground
    anchor(G, (6.0, -0.75, 0.0), lean=0.14)
    for xx in (0.2, 8.8):
        K.tube(G["Iron"], [Vector((xx, -0.48, FL + 1.75)), Vector((xx, -0.62, FL + 1.78))], 0.015, n=5)
        for k in range(3):
            K.torus(G["Cloth"], Vector((xx, -0.6, FL + 1.45 - k * 0.02)), (0, 1, 0), 0.26 - k * 0.03, 0.026, 16, 5)
    for sgn in (-1, 1):                                      # crossed oars between the first-floor windows
        c = Vector((3.0, -0.06, FL + 4.85))
        d = Vector((sgn * 0.5, 0, 0.86)).normalized()
        K.beam(G["Door"], c - d * 1.0, c + d * 0.7, 0.05, 0.04, up=Vector((0, 1, 0)))
        K.box(G["Door"], c - d * 1.15, Vector((d.z, 0, -d.x)), Vector((0, 1, 0)), d, 0.08, 0.015, 0.28)
    BK.barrel(G, at=(8.1, -1.3, 0.0))
    BK.barrel(G, at=(8.5, -1.95, 0.0), h=0.7, r=0.26)
    BK.crate_at(G, (0.9, -1.4, 0.0), (0.8, 0.7, 0.6), 0.15)
    BK.crate_at(G, (0.95, -1.35, 0.6), (0.6, 0.55, 0.45), -0.2)
    BK.rope_coil(G, at=(2.1, -1.2, 0.0))
    K.tube(G["Door"], [Vector((3.5, -0.62, 0.02)), Vector((3.62, -0.5, 2.3))], 0.025, n=6)       # an oar against the pilaster
    K.box(G["Door"], Vector((3.51, -0.61, 0.32)), Vector((1, 0, 0)), Vector((0, 1, 0)), Z, 0.08, 0.015, 0.3)
    # the lantern sign on the right return, above the awning
    BB.hanging_sign(G, W - 0.4, FL + 4.7)
    BK._hanging_lantern(G, Vector((W - 0.4, -1.2, FL + 4.68)), 0.45)


# ------------------------------------------------------------------ warehouse
def warehouse_v2(name, W=12.0, D=16.0, EH=8.4, pitch=40):
    G = K.Geo()
    cutters = bmesh.new()
    RH = EH + (W / 2) * math.tan(math.radians(pitch))
    DK = 0.95                                               # dock (cart bed) height
    bm = bmesh.new()
    prism(bm, [(0, 0), (W, 0), (W, EH), (W / 2, RH), (0, EH)], X, Z, Y, 0.0, D)
    mass = K.obj_from_bm("Mass", bm, "Stone")
    block(G["Dressed"], (-0.06, -0.06, 0), (W + 0.06, D + 0.06, 0.35))
    xc = W / 2
    # gable: cart doors onto the dock, two loading doors stacked above, a loft door in the gable, a hoist over them
    door(G, cutters, xc, DK, 3.4, 3.5, arch=False, steps=0, depth=0.45)
    block(G["Door"], (xc - 0.02, -0.38, DK + 0.05), (xc + 0.02, -0.34, DK + 3.45))
    block(G["Timber"], (xc - 2.1, -0.12, DK + 3.5), (xc + 2.1, 0.06, DK + 3.85))           # oak lintel beam
    for zl, (w, h) in ((DK + 4.35, (1.8, 2.3)), (EH + 0.25, (1.5, 2.0))):
        door(G, cutters, xc, zl, w, h, arch=False, steps=0, depth=0.4)
        block(G["Timber"], (xc - w / 2 - 0.25, -0.55, zl - 0.18), (xc + w / 2 + 0.25, 0.0, zl))  # landing sill
        for s in (-1, 1):
            K.beam(G["Timber"], Vector((xc + s * (w / 2 + 0.1), 0.0, zl - 0.9)), Vector((xc + s * (w / 2 + 0.1), -0.5, zl - 0.18)), 0.1, 0.1, up=X)
            block(G["Iron"], (xc + s * (w / 2 + 0.05) - 0.03, -0.06, zl + 0.1), (xc + s * (w / 2 + 0.05) + 0.03, -0.01, zl + h - 0.1))
    for s in (-1, 1):
        window(G, cutters, xc + s * 3.6, 1.6, 0.9, 1.1, panes=(1, 1), shutters=True)
        for k in range(4):
            K.tube(G["Iron"], [Vector((xc + s * 3.6 - 0.3 + k * 0.2, -0.1, 1.6)), Vector((xc + s * 3.6 - 0.3 + k * 0.2, -0.1, 2.7))], 0.012, n=4)
        window(G, cutters, xc + s * 3.6, 5.1, 0.85, 1.0, panes=(2, 2), shutters=True)
    zh = RH - 1.1
    K.beam(G["Timber"], Vector((xc, 1.2, zh)), Vector((xc, -2.0, zh)), 0.3, 0.3, up=X)            # cathead
    K.beam(G["Timber"], Vector((xc, 0.0, zh - 1.4)), Vector((xc, -1.3, zh - 0.15)), 0.18, 0.18, up=X)
    K.lathe(G["Timber"], [(0, -0.05), (0.2, -0.05), (0.2, 0.05), (0, 0.05)], 12, (xc, -1.75, zh - 0.35), axis=(1, 0, 0), flat=False)
    K.tube(G["Iron"], [Vector((xc, -1.75, zh - 0.12)), Vector((xc, -1.75, zh - 0.35))], 0.02, n=5)
    K.tube(G["Cloth"], [Vector((xc, -1.55, zh - 0.35)), Vector((xc, -1.55, DK + 2.3))], 0.024, n=6)
    K.tube(G["Cloth"], [Vector((xc, -1.95, zh - 0.35)), Vector((xc, -1.95, DK + 4.2)), Vector((xc + 0.9, -0.5, DK + 4.6))], 0.024, n=6)
    K.tube(G["Iron"], [Vector((xc, -1.55, DK + 2.3)), Vector((xc, -1.55, DK + 2.1)), Vector((xc + 0.08, -1.55, DK + 2.0)), Vector((xc + 0.13, -1.55, DK + 2.1))], 0.022, n=6)
    BK.barrel(G, at=(xc, -1.55, DK + 1.15), h=0.8, r=0.28)                                       # a barrel on the hook
    K.tube(G["Cloth"], [Vector((xc - 0.25, -1.55, DK + 1.95)), Vector((xc, -1.55, DK + 2.05)), Vector((xc + 0.25, -1.55, DK + 1.95))], 0.016, n=5)
    # the loading dock: timber deck on posts, stone footing, fender, steps at both ends, a ramp on one side
    dy = -3.4
    block(G["Stone"], (0.3, dy, 0.0), (W - 0.3, dy + 0.5, DK - 0.25))
    block(G["Timber"], (0.3, dy - 0.05, DK - 0.12), (W - 0.3, 0.0, DK))
    for k in range(int((W - 0.6) / 0.24)):
        xx = 0.3 + k * 0.24
        block(G["Timber"], (xx + 0.005, dy - 0.04, DK - 0.005), (xx + 0.235, -0.02, DK + 0.025))
    for xx in (0.5, xc - 2.2, xc + 2.2, W - 0.5):
        K.beam(G["Timber"], Vector((xx, dy + 0.2, 0.0)), Vector((xx, dy + 0.2, DK - 0.1)), 0.24, 0.24, up=X)
    block(G["Timber"], (0.3, dy - 0.22, DK - 0.55), (W - 0.3, dy - 0.04, DK - 0.12))             # fender
    for xx in (2.0, W - 2.0):
        BK.bollard(G, Vector((xx, dy + 0.3, DK)), 0.8)
    for i in range(4):                                       # steps at the left end
        zt = DK - i * DK / 4
        block(G["Dressed"], (-0.9 - 0.32 * i, dy, zt - DK / 4), (0.3, -0.4, zt))
    ramp = [(W - 0.3, 0.0), (W + 3.2, 0.0), (W + 3.2, 0.06), (W - 0.3, DK)]
    prism(G["Timber"], ramp, X, Z, Y, dy, -0.5)
    # a wall crane on the dock: post, jib out over the quay edge, brace, pulley, rope and hook
    cx, cy = W - 1.4, dy + 0.5
    K.beam(G["Timber"], Vector((cx, cy, DK)), Vector((cx, cy, DK + 4.6)), 0.3, 0.3, up=X)
    K.beam(G["Timber"], Vector((cx, cy + 0.15, DK + 4.3)), Vector((cx, cy - 3.0, DK + 4.3)), 0.24, 0.2, up=X)
    K.beam(G["Timber"], Vector((cx, cy, DK + 2.4)), Vector((cx, cy - 1.9, DK + 4.2)), 0.16, 0.16, up=X)
    block(G["Iron"], (cx - 0.18, cy - 0.18, DK + 4.05), (cx + 0.18, cy + 0.18, DK + 4.12))
    K.lathe(G["Timber"], [(0, -0.05), (0.18, -0.05), (0.18, 0.05), (0, 0.05)], 12, (cx, cy - 2.8, DK + 4.05), axis=(1, 0, 0), flat=False)
    K.tube(G["Cloth"], [Vector((cx, cy - 2.98, DK + 4.05)), Vector((cx, cy - 2.98, DK + 1.2))], 0.022, n=6)
    K.tube(G["Cloth"], [Vector((cx, cy - 2.62, DK + 4.05)), Vector((cx, cy - 0.3, DK + 1.6)), Vector((cx, cy - 0.16, DK + 1.2))], 0.022, n=6)
    K.tube(G["Iron"], [Vector((cx, cy - 2.98, DK + 1.2)), Vector((cx, cy - 2.98, DK + 1.0)), Vector((cx + 0.08, cy - 2.98, DK + 0.9)), Vector((cx + 0.13, cy - 2.98, DK + 1.0))], 0.022, n=6)
    # cargo on the dock: crates, barrels, sacks
    for (x, y, z, sx, sy, sz, r) in ((1.2, -1.2, DK, 0.9, 0.9, 0.9, 0.1), (2.2, -1.0, DK, 0.8, 0.8, 0.6, -0.2), (1.3, -1.15, DK + 0.9, 0.7, 0.7, 0.55, 0.3),
                                     (10.0, -1.0, DK, 0.9, 0.8, 0.7, 0.05)):
        BK.crate_at(G, (x, y, z), (sx, sy, sz), r)
    for bx, by in ((3.4, -1.0), (4.0, -1.5), (3.6, -2.1), (11.0, -1.3)):
        BK.barrel(G, at=(bx, by, DK))
    for k in range(5):
        sx_, sy_ = 8.2 + (k % 3) * 0.45, -0.9 - (k // 3) * 0.5
        K.lathe(G["Cloth"], [(0, 0), (0.2, 0.01), (0.24, 0.12), (0.2, 0.3), (0.08, 0.4), (0, 0.42)], 8, (sx_, sy_, DK + (0.0 if k < 3 else 0.32)), flat=False)
    # long side (+X, the street): buttresses on both long walls; two arched cart doors, windows in two rows and iron
    # tie plates on the street side, built in the kit's frame (openings face -Y) and turned onto the +X wall
    nb = max(3, round(D / 4.0))                              # bays down the long walls, buttresses between them
    bw = D / nb
    for k in range(1, nb):
        yy = bw * k
        sec = [(0.0, 0.0), (0.55, 0.0), (0.55, EH * 0.48), (0.0, EH * 0.8)]
        prism(G["Stone"], [((W + p), q) for p, q in sec], X, Z, Y, yy - 0.32, yy + 0.32)
        prism(G["Stone"], [((0.0 - p), q) for p, q in sec], X, Z, Y, yy - 0.32, yy + 0.32)
    Gs = K.Geo()
    cs = bmesh.new()
    doors = {nb // 2} | ({nb // 2 - 1} if nb >= 4 else set())
    for k in range(nb):
        ys = bw * (k + 0.5)
        if k in doors:
            door(Gs, cs, ys, 0.25, min(2.6, bw - 1.3), 3.3, steps=1, step_h=0.25, depth=0.45, voussoirs=11)
        else:
            window(Gs, cs, ys, 1.4, 0.9, 1.2, panes=(2, 2), shutters=True)
        window(Gs, cs, ys, 4.9, 0.85, 1.1, panes=(2, 2), shutters=True)
        tie_plate(Gs, ys + bw * 0.3, 0.0, 4.35)
        tie_plate(Gs, ys + bw * 0.3, 0.0, 7.6)
    R = Matrix.Translation((W, 0, 0)) @ Matrix.Rotation(math.radians(90), 4, "Z")
    bmesh.ops.transform(cs, matrix=R, verts=cs.verts)
    for bmx in Gs.bms.values():
        bmesh.ops.transform(bmx, matrix=R, verts=bmx.verts)
    for o in Gs.objs:
        o.data.transform(R)
    side = Gs.build("Side")
    cutters.from_mesh(bpy_mesh_from_bm(cs))
    for side_, x in ((-1, 0.0), (1, W)):
        quoins(G, x, 0.0, 0.35, EH, side_)
    mass = H.cut(mass, cutters)
    H.set_mat(mass, "Stone")
    Gr = K.Geo()
    gable_roof(Gr, D, W, EH, RH, ov=0.45, verge=0.35, downpipe_x=1.2)
    roof = Gr.build("R")
    Mtx = Matrix.Translation((W, 0, 0)) @ Matrix.Rotation(math.radians(90), 4, "Z")
    for o in roof:
        o.data.transform(Mtx)
    # ridge vent: a louvred timber box on the ridge
    vy = D / 2
    block(G["Timber"], (xc - 0.6, vy - 1.2, RH - 0.2), (xc + 0.6, vy + 1.2, RH + 0.75))
    for k in range(6):
        zz = RH - 0.1 + k * 0.13
        for s in (-1, 1):
            block(G["Timber"], (xc + s * 0.6 - 0.04 + s * 0.04, vy - 1.15, zz), (xc + s * 0.6 + 0.04 + s * 0.04, vy + 1.15, zz + 0.05))
    prism(G["Roof"], [(xc - 0.85, RH + 0.72), (xc + 0.85, RH + 0.72), (xc, RH + 1.15)], X, Z, Y, vy - 1.35, vy + 1.35)
    # 3 Dec evening (Q4: "the warehouse roof is large and plain"): a loft dormer on the street slope with a hoist beam
    # (the long side has the cart doors), and cast-iron roof lights on both slopes, which also explain how the loft
    # floors get daylight
    Gd = K.Geo()
    sl = (RH - EH) / (W / 2)
    zf = H.dormer(Gd, None, D / 2, 1.6, EH, RH, W, w=2.2, h=1.9, pitch_rise=0.9)
    zr_d = zf + 1.9 + 0.9
    hz, xd = zr_d - 0.35, D / 2                       # the hoist beam reaches past the eave: the rope falls clear of
    K.beam(Gd["Timber"], Vector((xd, 2.0, hz)), Vector((xd, -0.95, hz)), 0.18, 0.2, up=X)   # gutter and buttress
    K.lathe(Gd["Timber"], [(0, -0.04), (0.15, -0.04), (0.15, 0.04), (0, 0.04)], 12, (xd, -0.75, hz - 0.27), axis=(1, 0, 0), flat=False)
    K.tube(Gd["Iron"], [Vector((xd, -0.75, hz - 0.1)), Vector((xd, -0.75, hz - 0.27))], 0.018, n=5)
    K.tube(Gd["Cloth"], [Vector((xd, -0.9, hz - 0.27)), Vector((xd, -0.9, 3.4))], 0.022, n=6)
    K.tube(Gd["Iron"], [Vector((xd, -0.9, 3.4)), Vector((xd, -0.9, 3.22)), Vector((xd + 0.08, -0.9, 3.12)), Vector((xd + 0.13, -0.9, 3.22))], 0.022, n=6)
    K.tube(Gd["Cloth"], [Vector((xd, -0.6, hz - 0.27)), Vector((xd, -0.45, zf + 0.35)), Vector((xd - 0.9, 0.9, zf + 0.25))], 0.02, n=6)
    for o in Gd.build("Loft"):
        o.data.transform(Mtx)
        roof.append(o)
    L = math.hypot(1.0, sl)
    for side_x, ys_ in ((1, (3.0, 13.0)), (-1, (3.5, 8.0, 12.5))):
        for yy in ys_:
            d = 2.7
            x = W - d if side_x > 0 else d
            n = Vector((side_x * sl, 0, 1)) / L
            u = Vector((-side_x, 0, sl)) / L
            c = Vector((x, yy, EH + d * sl + 0.02))
            A_ = Y if side_x > 0 else -Y                  # right-handed (A_, u, n) so the faces point outwards
            K.box(G["Iron"], c + n * 0.05, A_, u, n, 0.46, 0.62, 0.05)
            K.box(G["Glass"], c + n * 0.105, A_, u, n, 0.4, 0.56, 0.008)
            K.box(G["Iron"], c + n * 0.12, A_, u, n, 0.02, 0.56, 0.012)
    return [mass] + G.build(name) + side + roof, {"W": W, "D": D, "eave_m": EH, "ridge_m": round(RH, 2),
                                                 "dock_height_m": DK, "dock_depth_m": -dy, "gable_to_quay": True}


def bpy_mesh_from_bm(bm):
    import bpy
    me = bpy.data.meshes.new("tmpcut")
    bm.to_mesh(me)
    bm.free()
    return me


LANDMARKS = {
    "merchant-house-v2": (merchant_house, dict()),
    "tavern-v2": (BB.townhouse, dict(W=10.4, D=8.4, bays=3, door_x=5.2, pitch=42, dormers=0, porch_on=False, sign=False,
                                     door_w=1.5, door_h=2.5, chimneys=("right", "left"), flower_boxes=(1,), FL=0.3,
                                     floor_h=(3.1, 2.7), gf_skip=(0,), extra=tavern_extra)),
    "chandler-shop-v2": (BB.townhouse, dict(W=9.0, D=7.6, bays=3, door_x=4.5, pitch=44, dormers=0, shop=False, sign=False,
                                            floor_h=(3.3, 2.6), chimneys=("right",), flower_boxes=(1,), FL=0.16,
                                            gf_skip=(0, 2), lamp=False, extra=chandler_extra)),
    "warehouse-v2": (warehouse_v2, dict()),
}


def build(name):
    H.clear_scene()
    fn, kw = LANDMARKS[name]
    parts, spec = fn(name, **kw)
    G = K.Geo()
    W = spec.get("W", 8)
    H.player(G, W + 1.3, -2.6, 0, 0.3)
    scale = G.build("ScalePlayer")
    out = os.path.join(H.HERE, name)
    ob, facts = H.finish("Building_" + "".join(w.title() for w in name.split("-")), parts, out, {"name": name, **spec})
    H.save(os.path.join(out, name + ".blend"), [ob] + scale, facts)
    print("FACT", name, facts["triangles"], facts["size_m"])


if __name__ == "__main__":
    ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for n in (ARGS or list(LANDMARKS)):
        build(n)
