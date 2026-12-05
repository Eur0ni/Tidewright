"""Harbor architecture kit (Blender 5.x, headless). Metres; a Roblox player (5 studs) = 1.75 m, so 1 m = 2.86 studs.

A building is a solid stone mass with real recessed openings (exact boolean), then crisp parts set into and onto it:
window frames with glazing bars and glass at the back of the reveal, stone lintels and sills, plank shutters on
hinges, an arched door with voussoirs, quoins, a plinth, a pitched roof with real thickness, overhangs, fascia,
exposed rafter tails, barge boards, a ridge, gutters and a downpipe, chimneys with caps and pots, dormers.
Local frame: x along the street, the front facade at y = 0 faces -Y, z = 0 is the ground (quay paving).
"""
import bpy, bmesh, math, os, sys, json, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "lanterns"))
import lankit as K
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
STUDS_PER_M = 5 / 1.75
K.MATS[:] = ["Stone", "Dressed", "Roof", "Timber", "Glass", "Iron", "Clay", "Plaster", "Cloth", "Ground",
           "Shutter", "Door", "WinFrame", "Brass", "Plant"]     # Stage B: painted shutters, doors, frames split out
K.CLAY.clear()
K.CLAY.update({"Stone": (0.74, 0.71, 0.66, 1), "Dressed": (0.84, 0.82, 0.77, 1), "Roof": (0.38, 0.40, 0.43, 1),
               "Timber": (0.46, 0.38, 0.31, 1), "Glass": (0.20, 0.23, 0.26, 1), "Iron": (0.18, 0.18, 0.19, 1),
               "Clay": (0.66, 0.42, 0.32, 1), "Plaster": (0.86, 0.84, 0.79, 1), "Cloth": (0.85, 0.80, 0.68, 1),
               "Ground": (0.56, 0.54, 0.50, 1), "Shutter": (0.46, 0.38, 0.31, 1), "Door": (0.46, 0.38, 0.31, 1),
               "WinFrame": (0.46, 0.38, 0.31, 1), "Brass": (0.18, 0.18, 0.19, 1), "Plant": (0.85, 0.80, 0.68, 1)})
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
clear_scene = K.clear_scene


def prism(bm, outline, P, Q, A, a0, a1):
    """Extrude a 2D outline [(p, q)] (in the plane spanned by P, Q) along A from a0 to a1. Closed solid."""
    K.layers(bm)
    P, Q, A = Vector(P), Vector(Q), Vector(A)
    v0 = [bm.verts.new(P * p + Q * q + A * a0) for p, q in outline]
    v1 = [bm.verts.new(P * p + Q * q + A * a1) for p, q in outline]
    fs = [bm.faces.new(v0), bm.faces.new(list(reversed(v1)))]
    n = len(outline)
    uvl = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    per = [0.0]
    for i in range(n):
        a, b = outline[i], outline[(i + 1) % n]
        per.append(per[-1] + math.hypot(b[0] - a[0], b[1] - a[1]))
    for f, vs in ((fs[0], v0), (fs[1], list(reversed(v1)))):        # ends: U along Q (a door's planks run up)
        for lp in f.loops:
            k = (vs.index(lp.vert))
            p_, q_ = outline[k] if f is fs[0] else outline[n - 1 - k]
            lp[uvl].uv = (q_, p_)
    for i in range(n):
        j = (i + 1) % n
        f = bm.faces.new((v0[i], v0[j], v1[j], v1[i]))
        for lp, uv in zip(f.loops, ((a0, per[i]), (a0, per[i + 1]), (a1, per[i + 1]), (a1, per[i]))):
            lp[uvl].uv = uv
        fs.append(f)
    bmesh.ops.recalc_face_normals(bm, faces=fs)
    return fs


def block(bm, lo, hi):
    """Axis-aligned box from corner lo to corner hi, swept along its longest side, so its UVs (metres) run along the
    length: the grain of a plank, beam, batten or shutter board follows the piece."""
    lo, hi = Vector(lo), Vector(hi)
    c = (lo + hi) / 2
    h = (hi - lo) / 2
    if h.x >= h.y and h.x >= h.z:
        return K.box(bm, c, Y, Z, X, h.y, h.z, h.x)
    if h.y >= h.x and h.y >= h.z:
        return K.box(bm, c, Z, X, Y, h.z, h.x, h.y)
    return K.box(bm, c, X, Y, Z, h.x, h.y, h.z)


class detail:
    """`with detail():` tags every face made inside as close-up detail (face attribute "lod" = 1, the lanterns'
    system): LOD1 drops those faces and keeps every other face exactly, so LOD0 and LOD1 share UVs and textures.
    Tagging adds no geometry: LOD0 stays as approved."""

    def __enter__(self):
        self.prev = K.TAG
        K.TAG = 1

    def __exit__(self, *exc):
        K.TAG = self.prev


def arch_outline(w, h, n=8):
    """Doorway outline in (x, z): straight jambs to h - w/2, then a round arch."""
    r = w / 2
    pts = [(-r, 0.0), (r, 0.0)]
    for i in range(n + 1):
        a = math.pi * i / n
        pts.append((r * math.cos(a), h - r + r * math.sin(a)))
    return pts


def cut(ob, cutters_bm, name="cut"):
    if not len(cutters_bm.faces):
        cutters_bm.free()
        return ob
    c = K.obj_from_bm(name, cutters_bm, "Stone")
    ob = K.apply_boolean(ob, c)
    for p in ob.data.polygons:                    # the cut makes new 90-degree edges round every opening: mark them
        p.use_smooth = True                       # sharp, or the shading blends across the reveals (smears)
    ob.data.set_sharp_from_angle(angle=math.radians(40))
    return ob


def set_mat(ob, mat):
    for p in ob.data.polygons:
        p.material_index = K.MATS.index(mat)


# ------------------------------------------------------------------ openings
def window(G, cutters, x, z, w, h, wall_face_y=0.0, depth=0.22, panes=(2, 3), shutters=True, lintel=True, sill=True,
           face=-1, box=False, shutter_open=1.0):
    """A window centred at x with its sill at z on a facade at y = wall_face_y facing `face` (-1 = -Y)."""
    out = Vector((0, face, 0))
    y0 = wall_face_y
    inner = y0 - face * depth                     # the back of the reveal
    block(cutters, (x - w / 2, min(y0 + face * 0.2, inner), z), (x + w / 2, max(y0 + face * 0.2, inner), z + h))
    ft = 0.07                                     # frame
    yf = inner + face * 0.04
    bmw = G["WinFrame"]
    # 3 Dec: no two pieces share a face plane where they overlap (coplanar overlaps rendered as black squares at every
    # joint in Cycles and bake, and z-fight in Roblox). The stiles run between the rails; the glazing bars stop at the
    # frame and sit back from its face (uprights 4 mm, cross bars 7 mm) like real joinery. Same outline as approved.
    for a, b in (((x - w / 2, z), (x + w / 2, z + ft)), ((x - w / 2, z + h - ft), (x + w / 2, z + h)),
                 ((x - w / 2, z + ft), (x - w / 2 + ft, z + h - ft)), ((x + w / 2 - ft, z + ft), (x + w / 2, z + h - ft))):
        block(bmw, (a[0], min(inner, yf), a[1]), (b[0], max(inner, yf), b[1]))
    cols, rows = panes
    yv, yh = yf - face * 0.004, yf - face * 0.007  # outer faces of the uprights and the cross bars, set back
    for i in range(1, cols):                      # glazing bars
        xx = x - w / 2 + w * i / cols
        block(bmw, (xx - 0.018, min(inner, yv), z + ft), (xx + 0.018, max(inner, yv), z + h - ft))
    for j in range(1, rows):
        zz = z + h * j / rows
        block(bmw, (x - w / 2 + ft, min(inner, yh), zz - 0.018), (x + w / 2 - ft, max(inner, yh), zz + 0.018))
    block(G["Glass"], (x - w / 2 + ft, inner - 0.01 if face < 0 else inner, z + ft), (x + w / 2 - ft, inner + 0.01 if face < 0 else inner + 0.02, z + h - ft))
    if lintel:
        block(G["Dressed"], (x - w / 2 - 0.12, min(y0, y0 + face * 0.04), z + h), (x + w / 2 + 0.12, max(y0, y0 + face * 0.04), z + h + 0.24))
    if sill:                                      # 3 Dec: starts at the wall face (its hidden 5 cm tail into the wall
        # lay in the plane of the reveal floor and z-fought there); the part you see is unchanged
        block(G["Dressed"], (x - w / 2 - 0.08, min(y0 + face * 0.09, y0), z - 0.09), (x + w / 2 + 0.08, max(y0 + face * 0.09, y0), z))
    if box:                                       # a flower box on the sill
        block(G["Timber"], (x - w / 2 + 0.02, min(y0 + face * 0.32, y0 + face * 0.09), z), (x + w / 2 - 0.02, max(y0 + face * 0.32, y0 + face * 0.09), z + 0.2))
        for k in range(5):                        # the plants stay in LOD1: colour that reads across the harbor
            K.lathe(G["Plant"], [(0, 0), (0.09, 0.02), (0.1, 0.1), (0.05, 0.16), (0, 0.17)], 6,
                    (x - w / 2 + 0.12 + k * (w - 0.24) / 4, y0 + face * 0.2, z + 0.18), flat=False)
    if shutters:
        sw = w / 2
        def yr(a, b):
            return min(y0 + face * a, y0 + face * b), max(y0 + face * a, y0 + face * b)
        for s in (-1, 1):                         # plank leaves hinged at the opening's edges, open flat to the wall
            xa, xb = sorted((x + s * (w / 2 + 0.03), x + s * (w / 2 + 0.03 + sw)))
            ya, yb = yr(0.0, 0.045)
            block(G["Shutter"], (xa, ya, z + 0.02), (xb, yb, z + h - 0.02))
            for zz in (z + 0.2, z + h - 0.2):    # ledges (battens) and strap hinges back to the hinge pins
                ya, yb = yr(0.045, 0.075)
                block(G["Shutter"], (xa + 0.04, ya, zz - 0.05), (xb - 0.04, yb, zz + 0.05))   # ledges stay in LOD1
                with detail():                    # LOD1: straps and pins go
                    ya, yb = yr(0.075, 0.085)
                    hx = x + s * (w / 2 + 0.03)
                    block(G["Iron"], (min(hx, hx + s * 0.34), ya, zz - 0.02), (max(hx, hx + s * 0.34), yb, zz + 0.02))
                    ya, yb = yr(-0.01, 0.06)
                    block(G["Iron"], (hx - 0.025, ya, zz - 0.035), (hx + 0.025, yb, zz + 0.035))


def door(G, cutters, x, z, w, h, wall_face_y=0.0, depth=0.34, face=-1, arch=True, voussoirs=9, steps=2, step_h=0.16):
    """An arched (or square) doorway: reveal, plank door with strap hinges and a ring, voussoirs and jamb stones,
    stone steps up to it from the ground. z = threshold height."""
    y0 = wall_face_y
    inner = y0 - face * depth
    outline = arch_outline(w, h) if arch else [(-w / 2, 0), (w / 2, 0), (w / 2, h), (-w / 2, h)]
    sh = [(x + p, z + q) for p, q in outline]
    prism(cutters, sh, X, Z, Y, min(y0 + face * 0.2, inner), max(y0 + face * 0.2, inner))
    leaf = [(x + p * 0.98, z + q * 0.99) for p, q in outline]
    prism(G["Door"], leaf, X, Z, Y, min(inner, inner + face * 0.07), max(inner, inner + face * 0.07))
    yl = inner + face * 0.07
    with detail():                                # LOD1: the leaf stays; plank strips, straps and the ring go
        for k in range(5):                        # planks: shallow vertical grooves read as separate boards
            xx = x - w / 2 + w * (k + 0.5) / 5
            block(G["Door"], (xx - 0.004, min(yl, yl + face * 0.01), z + 0.05), (xx + 0.004, max(yl, yl + face * 0.01), z + h - w / 2 - 0.02))
        for zz in (z + 0.35, z + h - w / 2 - 0.15):  # strap hinges
            block(G["Iron"], (x - w / 2 + 0.02, min(yl, yl + face * 0.015), zz - 0.03), (x + w * 0.25, max(yl, yl + face * 0.015), zz + 0.03))
        K.torus(G["Brass"], Vector((x + w * 0.3, yl + face * 0.03, z + 1.0)), (0, 1, 0), 0.06, 0.012, 12, 6)
    if arch:                                      # voussoirs round the arch, keystone proud
        r = w / 2
        zc = z + h - r
        for i in range(voussoirs):
            a0, a1 = math.pi * i / voussoirs, math.pi * (i + 1) / voussoirs
            ro = r + (0.32 if i == voussoirs // 2 else 0.26)
            pts = [(x + r * math.cos(a0), zc + r * math.sin(a0)), (x + ro * math.cos(a0), zc + ro * math.sin(a0)),
                   (x + ro * math.cos(a1), zc + ro * math.sin(a1)), (x + r * math.cos(a1), zc + r * math.sin(a1))]
            pr = 0.06 if i == voussoirs // 2 else 0.035
            prism(G["Dressed"], pts, X, Z, Y, min(y0 + face * pr, y0 - face * 0.02), max(y0 + face * pr, y0 - face * 0.02))
        jz = z
        k = 0
        while jz < zc - 0.05:                     # jamb stones, alternating long and short
            hh = min(0.3, zc - jz)
            ln = 0.34 if k % 2 == 0 else 0.22
            for s in (-1, 1):                     # 3 Dec: from the wall face out (the hidden 2 cm tail into the wall
                xa = x + s * w / 2                # shared the reveal's side plane and z-fought); the visible stone is unchanged
                block(G["Dressed"], (min(xa, xa + s * ln), min(y0 + face * 0.03, y0), jz + 0.01),
                      (max(xa, xa + s * ln), max(y0 + face * 0.03, y0), jz + hh - 0.01))
            jz += hh
            k += 1
    else:
        block(G["Timber"], (x - w / 2 - 0.15, min(y0, y0 + face * 0.06), z + h), (x + w / 2 + 0.15, max(y0, y0 + face * 0.06), z + h + 0.25))
    for i in range(steps):                        # steps up from the ground
        top = z - i * step_h
        yy = y0 + face * (0.36 * (i + 1))
        block(G["Dressed"], (x - w / 2 - 0.25 - 0.08 * i, min(y0, yy), top - step_h), (x + w / 2 + 0.25 + 0.08 * i, max(y0, yy), top))


# ------------------------------------------------------------------ masses, roofs, chimneys
def gable_mass(W, D, EH, RH, x0=0.0, y0=0.0):
    """The stone mass: a pentagon section (front wall, back wall, gables) extruded along the street."""
    bm = bmesh.new()
    prism(bm, [(y0, 0), (y0 + D, 0), (y0 + D, EH), (y0 + D / 2, RH), (y0, EH)], Y, Z, X, x0, x0 + W)
    return K.obj_from_bm("Mass", bm, "Stone")


def plinth(G, W, D, h=0.5, proud=0.06, x0=0.0, y0=0.0, front_only=False):
    block(G["Dressed"], (x0 - proud, y0 - proud, 0), (x0 + W + proud, y0 + D + proud, h))
    K.lathe(G["Dressed"], [], 4) if False else None


def quoins(G, x, y_face, z0, z1, side, wrap=True):
    """Corner stones up a front corner at x (side -1 = left end, +1 = right end of a front facing -Y), alternating
    long and short on the front and the opposite on the return, 25-30 mm proud."""
    z = z0
    k = 0
    while z < z1 - 0.1:
        hh = min(0.32, z1 - z)
        lf = 0.46 if k % 2 == 0 else 0.26
        ls = (0.26 if k % 2 == 0 else 0.46) if wrap else 0.0
        xa, xb = sorted((x + side * 0.025, x - side * lf))
        block(G["Dressed"], (xa, y_face - 0.03, z + 0.012), (xb, y_face + ls, z + hh - 0.012))
        z += hh
        k += 1


def gable_roof(G, W, D, EH, RH, ov=0.4, verge=0.25, t=0.16, rafter_step=0.55, x0=0.0, y0=0.0, gutters=True,
               downpipe_x=None):
    """Two roof slabs with real thickness and overhangs, a ridge, fascia, exposed rafter tails, barge boards at the
    gables, half-round gutters on brackets and a downpipe."""
    run = D / 2
    rise = RH - EH
    L = math.hypot(run, rise)
    sl = rise / run
    xa, xb = x0 - verge, x0 + W + verge
    for s in (-1, 1):                             # s = -1 front slope, +1 back slope
        ye = y0 + (D / 2) + s * (run + ov)        # eave edge (with overhang)
        ze = EH - ov * sl
        yr, zr = y0 + D / 2, RH
        n = Vector((0, s * rise / L, run / L))    # outward normal of the slope
        top = [(ye, ze + 0.02), (yr, zr + 0.02)]
        pts = [Vector((0, yy, zz)) for yy, zz in top]
        # 3 Dec: the two slabs meet in a vertical mitre at the ridge. A square-cut end lay in the other slab's top
        # plane on a 45 degree roof and z-fought along the ridge; the top surfaces are unchanged
        quad = [pts[0], pts[1], pts[1] - Z * (t * L / run), pts[0] - n * t]
        prism(G["Roof"], [(q.y, q.z) for q in quad], Y, Z, X, xa, xb)
        # fascia along the eave
        f0 = Vector((0, ye, ze)) - n * t
        block(G["Timber"], (xa, min(ye, ye - s * 0.04), ze - t - 0.16), (xb, max(ye, ye - s * 0.04), ze - t + 0.03))
        # rafter tails under the overhang, from the wall line out to the fascia
        nx = int((xb - xa) / rafter_step)
        yw = y0 + (D / 2) + s * run               # wall line
        with detail():                            # LOD1: rafter tails go (the fascia and the slab's edge stay)
            for i in range(1, nx):
                xx = xa + (xb - xa) * i / nx
                p0 = Vector((xx, yw - s * 0.05, EH - 0.02))
                p1 = Vector((xx, ye - s * 0.05, ze - t))
                K.beam(G["Timber"], p0 - Z * 0.07, p1 - Z * 0.07, 0.07, 0.12, up=X)
        if gutters:
            gy = ye + s * 0.08
            K.tube(G["Iron"], [Vector((xa + 0.05, gy, ze - t - 0.05)), Vector((xb - 0.05, gy, ze - t - 0.05))], 0.065, n=8)
            with detail():                        # LOD1: the gutter stays, its brackets go
                for i in range(0, nx + 1, 2):
                    xx = xa + 0.1 + (xb - xa - 0.2) * i / nx
                    block(G["Iron"], (xx - 0.015, min(ye, gy + s * 0.07), ze - t - 0.12), (xx + 0.015, max(ye, gy + s * 0.07), ze - t - 0.1))
            if downpipe_x is not None and s < 0:
                px = downpipe_x
                K.tube(G["Iron"], [Vector((px, gy, ze - t - 0.08)), Vector((px, y0 - 0.12, ze - t - 0.45)),
                                   Vector((px, y0 - 0.12, 0.35)), Vector((px, y0 - 0.3, 0.12))], 0.045, n=8)
    # ridge: a rounded cap along the top
    K.tube(G["Roof"], [Vector((xa, y0 + D / 2, RH + 0.04)), Vector((xb, y0 + D / 2, RH + 0.04))], 0.1, n=8)
    # barge boards following the verges at both gable ends
    for xx in (xa, xb):
        for s in (-1, 1):
            ye = y0 + (D / 2) + s * (run + ov)
            p0 = Vector((xx, ye, EH - ov * sl - 0.02))
            p1 = Vector((xx, y0 + D / 2, RH))
            K.beam(G["Timber"], p0, p1, 0.24, 0.05, up=Vector((0, 0, 1)))


def chimney(G, x, y, z_base, z_top, w=0.9, d=0.62, pots=2):
    block(G["Stone"], (x - w / 2, y - d / 2, z_base), (x + w / 2, y + d / 2, z_top))
    block(G["Dressed"], (x - w / 2 - 0.07, y - d / 2 - 0.07, z_top - 0.05), (x + w / 2 + 0.07, y + d / 2 + 0.07, z_top + 0.1))
    block(G["Dressed"], (x - w / 2 - 0.04, y - d / 2 - 0.04, z_top - 0.5), (x + w / 2 + 0.04, y + d / 2 + 0.04, z_top - 0.4))
    for k in range(pots):
        px = x + (k - (pots - 1) / 2) * (w / pots)
        K.lathe(G["Clay"], [(0, z_top + 0.1), (0.13, z_top + 0.1), (0.11, z_top + 0.35), (0.12, z_top + 0.42),
                            (0.08, z_top + 0.42), (0.08, z_top + 0.2), (0, z_top + 0.2)], 10, (px, y, 0), flat=False)


def dormer(G, cutters, xc, y_front, EH, RH, D, w=1.3, h=1.25, y0=0.0, pitch_rise=0.55):
    """A gabled dormer on the front slope: cheeks, front wall with a window, its own little roof running back into
    the main roof."""
    run = D / 2
    sl = (RH - EH) / run
    zf = EH + (y_front - y0) * sl                  # the main roof surface at the dormer front
    zb = zf - 0.15
    ze = zf + h                                    # dormer eave
    zr = ze + pitch_rise
    yb = y0 + (zr + 0.2 - EH) / sl                 # back to where the main roof rises above the dormer ridge
    dbm = bmesh.new()
    prism(dbm, [(xc - w / 2 - 0.1, zb), (xc + w / 2 + 0.1, zb), (xc + w / 2 + 0.1, ze), (xc, zr), (xc - w / 2 - 0.1, ze)],
          X, Z, Y, y_front, yb)
    body = K.obj_from_bm("Dormer", dbm, "Plaster")
    dcut = bmesh.new()
    window(G, dcut, xc, zf + 0.12, w - 0.45, h - 0.38, wall_face_y=y_front, depth=0.12, panes=(2, 2), shutters=False,
           lintel=False, sill=True)
    G.objs.append(cut(body, dcut, "dcut"))
    set_mat(body, "Plaster")
    for s in (-1, 1):                             # dormer roof slabs
        a = Vector((xc + s * (w / 2 + 0.22), y_front - 0.18, ze - 0.12))
        b = Vector((xc, y_front - 0.18, zr + 0.03))
        n = Vector((s * pitch_rise, 0, w / 2 + 0.22)).normalized()
        quad = [(a.x, a.z), (b.x, b.z), (b.x - n.x * 0.1, b.z - n.z * 0.1), (a.x - n.x * 0.1, a.z - n.z * 0.1)]
        prism(G["Roof"], quad, X, Z, Y, y_front - 0.18, yb)
        K.beam(G["Timber"], Vector((a.x, y_front - 0.2, a.z - 0.05)), Vector((b.x, y_front - 0.2, b.z - 0.02)), 0.18, 0.04, up=Z)
    return zf


def player(G, x, y, z=0.0, face=0.0):
    """A blocky Roblox-proportion figure, 1.75 m (5 studs), for scale. Uses the Cloth slot."""
    c, sn = math.cos(face), math.sin(face)
    R = Matrix(((c, -sn, 0), (sn, c, 0), (0, 0, 1)))

    def bx(lo, hi):
        lo, hi = Vector(lo), Vector(hi)
        cc = R @ ((lo + hi) / 2) + Vector((x, y, z))
        h = (hi - lo) / 2
        K.box(G["Cloth"], cc, R @ X, R @ Y, Z, h.x, h.y, h.z)
    bx((-0.18, -0.1, 0), (-0.02, 0.1, 0.7))
    bx((0.02, -0.1, 0), (0.18, 0.1, 0.7))
    bx((-0.22, -0.12, 0.7), (0.22, 0.12, 1.32))
    bx((-0.36, -0.09, 0.72), (-0.23, 0.09, 1.32))
    bx((0.23, -0.09, 0.72), (0.36, 0.09, 1.32))
    bx((-0.15, -0.14, 1.36), (0.15, 0.14, 1.75))


def finish(name, parts, out_dir, facts):
    ob = K.join(name, parts)
    lo = Vector([min(v.co[i] for v in ob.data.vertices) for i in range(3)])
    hi = Vector([max(v.co[i] for v in ob.data.vertices) for i in range(3)])
    per = {}
    for p in ob.data.polygons:
        m = K.MATS[p.material_index]
        per[m] = per.get(m, 0) + len(p.vertices) - 2
    facts.update({"object": name, "triangles": K.triangles(ob), "triangles_by_material": per,
                  "size_m": [round(v, 2) for v in hi - lo], "size_studs": [round(v * STUDS_PER_M, 1) for v in hi - lo]})
    os.makedirs(out_dir, exist_ok=True)
    return ob, facts


def save(path, objs, facts):
    coll = bpy.data.collections.new(os.path.splitext(os.path.basename(path))[0])
    bpy.context.scene.collection.children.link(coll)
    for ob in objs:
        for c in list(ob.users_collection):
            c.objects.unlink(ob)
        coll.objects.link(ob)
    with open(os.path.splitext(path)[0] + "-facts.json", "w") as f:
        json.dump(facts, f, indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=path, relative_remap=True)
    print("FACT", json.dumps(facts))
