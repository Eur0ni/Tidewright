"""Shared toolkit for the six stern lanterns (Blender 5.x, run headless).

Hard-surface parts are built straight in bmesh with exact dimensions (metres), so edges stay crisp and the triangle
count stays under control:
- lathe(): a profile turned round an axis, with n sides (6 = a hexagonal frame, 24 = round). With flat=True the
  radius is the distance to the flat, and a flat always faces aft (+Y, the camera behind the ship).
- sweep(): any cross-section swept along a path (round bar, square forged bar, strap), with parallel-transport frames.
- torus(), rivet() (a low dome), beam() (a chamfered square bar between two points).
- vent_drum(): a chimney drum with real slots cut through it (exact boolean), so you see the dark inside.
Every face carries a material slot from MATS (Frame, Trim = a second metal, Glass, Bracket, Lamp, Wick) for Stage B.

The mount: origin = ATT_Lantern_Stern on the approved ship (the top of the round taffrail rail at the stern's centre),
+Y aft, +Z up. rail_top(x) gives the top of that rail along the stern arch (measured, see survey_stern.py).
"""
import bpy, bmesh, math, os, json
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
MATS = ["Frame", "Trim", "Glass", "Bracket", "Lamp", "Wick"]
CLAY = {"Frame": (0.80, 0.66, 0.46, 1), "Trim": (0.88, 0.78, 0.55, 1), "Glass": (0.80, 0.86, 0.88, 0.32), "Bracket": (0.36, 0.36, 0.38, 1),
        "Lamp": (0.70, 0.60, 0.45, 1), "Wick": (0.95, 0.94, 0.90, 1)}
MOUNT_WORLD = Vector((0.0, 14.2, 5.67))
XS, ZT = 2.2236, 5.0           # stern half width at the rail, rail height at the sides (build_ship.py arch)


def rail_top(x):
    """Top of the taffrail rail at x, relative to the mount (the arch rises 0.45 m to the centre)."""
    f = max(-1.0, min(1.0, x / XS))
    z_arch = ZT + 0.45 * (1 - f * f) + 0.05
    y_arch = 14.26 + 0.3195 * (z_arch - 5.5)
    return Vector((x, y_arch - 0.06 - MOUNT_WORLD.y, z_arch + 0.17 - MOUNT_WORLD.z))


RAIL_R = 0.11
TAG = 0            # while 1, every face made is tagged as close-up detail (face attribute "lod" = 1)


def tag(bm, faces, force=False):
    """Mark faces as close-up detail: LOD1 drops them (rivets, hinges, latches, the oil lamp) and keeps everything
    else with the same UVs, so LOD0 and LOD1 share one texture set."""
    if not (TAG or force):
        return faces
    lay = bm.faces.layers.int.get("lod")       # made up front by layers(): adding it later would void face refs
    for f in faces:
        f[lay] = 1
    return faces


def layers(bm, lod=False):
    """Make the UV layer (and the LOD tag layer) before any face exists: adding a layer later voids the Python
    references to faces already made."""
    if bm.loops.layers.uv.get("UVMap") is None:
        bm.loops.layers.uv.new("UVMap")
    if (lod or TAG) and bm.faces.layers.int.get("lod") is None:
        bm.faces.layers.int.new("lod")


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for m in MATS:
        mat = bpy.data.materials.new(m)
        mat.diffuse_color = CLAY[m]


def materials():
    return [bpy.data.materials[m] for m in MATS]


class Geo:
    """Collects geometry per material in one bmesh each; extra objects (boolean parts) go in .objs."""

    def __init__(self):
        self.bms = {m: bmesh.new() for m in MATS}
        for bm in self.bms.values():
            layers(bm, lod=True)
        self.objs = []

    def __getitem__(self, mat):
        return self.bms[mat]

    def build(self, name):
        obs = []
        for m, bm in self.bms.items():
            if len(bm.faces):
                obs.append(obj_from_bm("%s_%s" % (name, m), bm, m))
            else:
                bm.free()
        return obs + self.objs


def obj_from_bm(name, bm, mat=None, sharp_deg=40):
    me = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(me)
    bm.free()
    for m in materials():
        me.materials.append(m)
    for p in me.polygons:
        if mat is not None:
            p.material_index = MATS.index(mat)
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(sharp_deg))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def _basis(axis):
    a = Vector(axis).normalized()
    h = Vector((0, 0, 1)) if abs(a.z) < 0.9 else Vector((1, 0, 0))
    u = h.cross(a).normalized()
    v = a.cross(u)
    return u, v, a  # u x v = a


def ngon_phase(n):
    """Angle (deg) of the first corner so that a flat faces +Y (aft)."""
    return (90.0 - 180.0 / n) % (360.0 / n)


def lathe(bm, profile, n=6, centre=(0, 0, 0), axis=(0, 0, 1), flat=True, phase=None, loop=False, cap=False):
    """profile: [(r, z)] bottom to top. r = 0 makes a pole. loop=True joins the last ring to the first (a closed
    solid section such as a hollow band). cap=True closes open first/last rings with n-gons."""
    layers(bm)
    c = Vector(centre)
    if tuple(axis) == (0, 0, 1):
        u, v, a = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
    else:
        u, v, a = _basis(axis)
    ph = math.radians(ngon_phase(n) if phase is None else phase)
    k = 1.0 / math.cos(math.pi / n) if flat else 1.0
    rings = []
    for r, z in profile:
        if r <= 1e-9:
            rings.append([bm.verts.new(c + a * z)])
        else:
            R = r * k
            rings.append([bm.verts.new(c + a * z + u * (R * math.cos(ph + 2 * math.pi * i / n))
                                       + v * (R * math.sin(ph + 2 * math.pi * i / n))) for i in range(n)])
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if loop else [])
    # UVs in metres: U round the turned part (at its widest radius), V along the profile
    uvl = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    rmax = max([r for r, _ in profile] + [1e-3]) * k
    vs = [0.0]
    for (ra, za), (rb, zb) in zip(profile, profile[1:] + ([profile[0]] if loop else [])):
        vs.append(vs[-1] + math.hypot((rb - ra) * k, zb - za))
    faces = []
    for pi_, (r0, r1) in enumerate(pairs):
        for i in range(n):
            j = (i + 1) % n
            if len(r0) == 1 and len(r1) == 1:
                continue
            if len(r0) == 1:
                f = bm.faces.new((r0[0], r1[j], r1[i]))
                uvs = [((i + 0.5) / n, vs[pi_]), ((i + 1) / n, vs[pi_ + 1]), (i / n, vs[pi_ + 1])]
            elif len(r1) == 1:
                f = bm.faces.new((r0[i], r0[j], r1[0]))
                uvs = [(i / n, vs[pi_]), ((i + 1) / n, vs[pi_]), ((i + 0.5) / n, vs[pi_ + 1])]
            else:
                f = bm.faces.new((r0[i], r0[j], r1[j], r1[i]))
                uvs = [(i / n, vs[pi_]), ((i + 1) / n, vs[pi_]), ((i + 1) / n, vs[pi_ + 1]), (i / n, vs[pi_ + 1])]
            for lp, (a_, b_) in zip(f.loops, uvs):
                lp[uvl].uv = (a_ * 2 * math.pi * rmax, b_)
            faces.append(f)
    if cap and not loop:
        if len(rings[0]) > 1:
            faces.append(bm.faces.new(list(reversed(rings[0]))))
        if len(rings[-1]) > 1:
            faces.append(bm.faces.new(rings[-1]))
    return tag(bm, faces)


def circle(r, n=8):
    return [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]


def chamfer_rect(w, t, c=None):
    """Chamfered rectangle w (along N) x t (along B), CCW."""
    c = min(w, t) * 0.18 if c is None else c
    hw, ht = w / 2, t / 2
    return [(hw, -ht + c), (hw, ht - c), (hw - c, ht), (-hw + c, ht), (-hw, ht - c), (-hw, -ht + c), (-hw + c, -ht),
            (hw - c, -ht)]


def rect(w, t):
    return [(w / 2, -t / 2), (w / 2, t / 2), (-w / 2, t / 2), (-w / 2, -t / 2)]


def _frames(path, closed, up):
    n = len(path)
    T = []
    for i in range(n):
        if closed:
            a, b = path[(i - 1) % n], path[(i + 1) % n]
        else:
            a, b = path[max(i - 1, 0)], path[min(i + 1, n - 1)]
        T.append((b - a).normalized())
    up = Vector(up) if up is not None else Vector((0, 0, 1))
    if abs(T[0].dot(up.normalized())) > 0.97:
        up = Vector((1, 0, 0)) if abs(T[0].x) < 0.9 else Vector((0, 1, 0))
    N = (up - T[0] * up.dot(T[0])).normalized()
    Ns = [N]
    for i in range(1, n):
        N = T[i - 1].rotation_difference(T[i]) @ N
        N = (N - T[i] * N.dot(T[i])).normalized()
        Ns.append(N)
    return T, Ns, [T[i].cross(Ns[i]) for i in range(n)]


def sweep(bm, path, section, closed=False, caps=True, scales=None, up=None):
    """section: [(u, v)] CCW, u along the frame normal (starts close to `up`), v along the binormal."""
    layers(bm)
    path = [Vector(p) for p in path]
    T, N, B = _frames(path, closed, up)
    rings = []
    for i, p in enumerate(path):
        s = scales[i] if scales is not None else 1.0
        sx, sy = (s, s) if not isinstance(s, tuple) else s
        rings.append([bm.verts.new(p + N[i] * (u * sx) + B[i] * (v * sy)) for u, v in section])
    m = len(section)
    # UVs in metres: U along the path (the grain of a beam, plank or bar), V round the section
    uvl = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    su = [0.0]
    for a, b in zip(path, path[1:] + ([path[0]] if closed else [])):
        su.append(su[-1] + (b - a).length)
    sec = [Vector((u, v)) for u, v in section]
    sv = [0.0]
    for k in range(m):
        sv.append(sv[-1] + (sec[(k + 1) % m] - sec[k]).length)
    faces = []
    pairs = list(zip(rings, rings[1:])) + ([(rings[-1], rings[0])] if closed else [])
    for i, (r0, r1) in enumerate(pairs):
        for k in range(m):
            j = (k + 1) % m
            f = bm.faces.new((r0[k], r0[j], r1[j], r1[k]))
            for lp, uv in zip(f.loops, ((su[i], sv[k]), (su[i], sv[k + 1]), (su[i + 1], sv[k + 1]), (su[i + 1], sv[k]))):
                lp[uvl].uv = uv
            faces.append(f)
    if caps and not closed:
        f0 = bm.faces.new(list(reversed(rings[0])))
        f1 = bm.faces.new(rings[-1])
        for f, idx in ((f0, list(reversed(range(m)))), (f1, list(range(m)))):
            for lp, kk in zip(f.loops, idx):
                lp[uvl].uv = (sec[kk].y, sec[kk].x)
        faces += [f0, f1]
    return tag(bm, faces)


def tube(bm, path, r, n=8, closed=False, caps=True, up=None):
    if isinstance(r, (list, tuple)):
        return sweep(bm, path, circle(1.0, n), closed, caps, scales=list(r), up=up)
    return sweep(bm, path, circle(r, n), closed, caps, up=up)


def beam(bm, p0, p1, w, t, up, chamfer=True):
    return sweep(bm, [p0, p1], chamfer_rect(w, t) if chamfer else rect(w, t), up=up)


def arc(centre, u, v, r, a0, a1, n):
    """Points on a circle: centre + r (cos a u + sin a v), a from a0 to a1 (deg)."""
    c, u, v = Vector(centre), Vector(u), Vector(v)
    return [c + r * (math.cos(math.radians(a0 + (a1 - a0) * i / n)) * u + math.sin(math.radians(a0 + (a1 - a0) * i / n)) * v)
            for i in range(n + 1)]


def torus(bm, centre, normal, R, r, n_major=16, n_minor=8):
    u, v, a = _basis(normal)
    path = [Vector(centre) + R * (math.cos(2 * math.pi * i / n_major) * u + math.sin(2 * math.pi * i / n_major) * v)
            for i in range(n_major)]
    return sweep(bm, path, circle(r, n_minor), closed=True, up=a)


def rivet(bm, p, nrm, r, segs=None):
    """A low round-headed rivet (open underneath, sunk 2 mm into the surface). 8 sides when big, 6 when small."""
    layers(bm, lod=True)
    segs = segs or (8 if r >= 0.014 else 6)
    u, v, a = _basis(nrm)
    p = Vector(p) - a * 0.002
    base = [bm.verts.new(p + r * (math.cos(2 * math.pi * i / segs) * u + math.sin(2 * math.pi * i / segs) * v))
            for i in range(segs)]
    mid = [bm.verts.new(p + a * (0.5 * r) + 0.78 * r * (math.cos(2 * math.pi * i / segs) * u
                                                       + math.sin(2 * math.pi * i / segs) * v)) for i in range(segs)]
    top = bm.verts.new(p + a * (0.68 * r))
    fs = []
    uvl = bm.loops.layers.uv.get("UVMap") or bm.loops.layers.uv.new("UVMap")
    for i in range(segs):
        j = (i + 1) % segs
        fs.append(bm.faces.new((base[i], base[j], mid[j], mid[i])))
        fs.append(bm.faces.new((mid[i], mid[j], top)))
    for f in fs:                                       # a small planar patch: rivets read as one spot of metal
        for lp in f.loops:
            d = lp.vert.co - p
            lp[uvl].uv = (d.dot(u), d.dot(v))
    tag(bm, fs, force=True)


def box(bm, centre, X, Y, Z, hx, hy, hz):
    """Oriented box; X, Y, Z unit axes (right-handed)."""
    c, X, Y, Z = Vector(centre), Vector(X), Vector(Y), Vector(Z)
    return sweep(bm, [c - Z * hz, c + Z * hz], [(hx, -hy), (hx, hy), (-hx, hy), (-hx, -hy)], up=X)


def ngon_corners(n, r, z, flat=True, phase=None):
    """Corner points of an n-gon (apothem r if flat) at height z, and the outward normals of the flats."""
    ph = math.radians(ngon_phase(n) if phase is None else phase)
    R = r / math.cos(math.pi / n) if flat else r
    corners = [Vector((R * math.cos(ph + 2 * math.pi * i / n), R * math.sin(ph + 2 * math.pi * i / n), z)) for i in range(n)]
    flats = [Vector((math.cos(ph + math.pi * (2 * i + 1) / n), math.sin(ph + math.pi * (2 * i + 1) / n), 0)) for i in range(n)]
    return corners, flats


def apply_boolean(ob, cutter, op="DIFFERENCE"):
    m = ob.modifiers.new("B", "BOOLEAN")
    m.operation, m.solver, m.object = op, "EXACT", cutter
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    old = ob.data
    ob.modifiers.clear()
    ob.data = me
    bpy.data.meshes.remove(old)
    cme = cutter.data
    bpy.data.objects.remove(cutter)
    bpy.data.meshes.remove(cme)
    return ob


def vent_drum(name, n, r_out, wall, z0, z1, slots, slot_w, slot_h, slot_z, mat="Frame", flat=True, phase=None,
              round_ends=True, centre=(0, 0, 0), slot_phase=None):
    """A hollow chimney drum (n sides) with `slots` openings cut right through its wall."""
    bm = bmesh.new()
    lathe(bm, [(r_out - wall, z0), (r_out, z0), (r_out, z1), (r_out - wall, z1)], n, centre, flat=flat, phase=phase,
          loop=True)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = obj_from_bm(name, bm, mat)
    cb = bmesh.new()
    c = Vector(centre)
    if round_ends:
        hc = slot_h / 2 - slot_w / 2
        sec = [(hc + slot_w / 2 * math.sin(math.pi * i / 6), slot_w / 2 * math.cos(math.pi * i / 6)) for i in range(7)]
        sec += [(-hc - slot_w / 2 * math.sin(math.pi * i / 6), -slot_w / 2 * math.cos(math.pi * i / 6)) for i in range(7)]
    else:
        sec = rect(slot_h, slot_w)
    sp = (math.radians(ngon_phase(n) if phase is None else phase) + math.pi / n) if slot_phase is None else math.radians(slot_phase)
    for i in range(slots):
        a = sp + 2 * math.pi * i / slots
        d = Vector((math.cos(a), math.sin(a), 0))
        p = c + Vector((0, 0, slot_z))
        f = sweep(cb, [p + d * (r_out * 0.5), p + d * (r_out * 1.4)], sec, up=(0, 0, 1))
    bmesh.ops.recalc_face_normals(cb, faces=cb.faces)
    cut = obj_from_bm(name + "_cut", cb)
    apply_boolean(ob, cut)
    for p in ob.data.polygons:
        p.material_index = MATS.index(mat)
    return ob


def lamp(G, z0, scale=1.0, wick=True):
    """The oil lamp inside: a round fount, a burner collar with a gallery, and a flat braided wick (close-up detail:
    LOD1 drops it; the flame and light stay)."""
    global TAG
    TAG = 1
    s = scale
    lathe(G["Lamp"], [(0, z0), (0.085 * s, z0), (0.095 * s, z0 + 0.012 * s), (0.095 * s, z0 + 0.065 * s),
                      (0.075 * s, z0 + 0.088 * s), (0.045 * s, z0 + 0.098 * s), (0.045 * s, z0 + 0.105 * s),
                      (0.052 * s, z0 + 0.11 * s), (0.052 * s, z0 + 0.122 * s), (0.047 * s, z0 + 0.126 * s), (0.047 * s, z0 + 0.136 * s), (0.052 * s, z0 + 0.14 * s), (0.052 * s, z0 + 0.15 * s), (0.04 * s, z0 + 0.158 * s),
                      (0.026 * s, z0 + 0.16 * s), (0, z0 + 0.16 * s)], 12, flat=False)
    if wick:
        box(G["Wick"], (0, 0, z0 + 0.16 * s + 0.04 * s), (1, 0, 0), (0, 1, 0), (0, 0, 1), 0.013 * s, 0.0035 * s, 0.04 * s)
    TAG = 0
    return Vector((0, 0, z0 + 0.16 * s + 0.09 * s))   # where the flame (and the PointLight) goes


def join(name, objs):
    bm = bmesh.new()
    for ob in objs:
        tmp = ob.data.copy()
        tmp.transform(ob.matrix_world)
        bm.from_mesh(tmp)
        bpy.data.meshes.remove(tmp)
    for ob in objs:
        me = ob.data
        bpy.data.objects.remove(ob)
        if me.users == 0:
            bpy.data.meshes.remove(me)
    ob = obj_from_bm(name, bm, None)
    return ob


def triangles(ob):
    return sum(len(p.vertices) - 2 for p in ob.data.polygons)


def translate(objs, d):
    for ob in objs:
        ob.data.transform(Matrix.Translation(Vector(d)))


def save(path, ob, facts, collection_name, glows, extra=()):
    coll = bpy.data.collections.new(collection_name)
    bpy.context.scene.collection.children.link(coll)
    for o in [ob] + list(extra):
        for c in list(o.users_collection):
            c.objects.unlink(o)
        coll.objects.link(o)
    att = bpy.data.objects.new("ATT_Lantern_Stern", None)
    att.empty_display_type, att.empty_display_size = "ARROWS", 0.3
    coll.objects.link(att)
    for i, g in enumerate(glows):
        e = bpy.data.objects.new("GLOW_%d" % (i + 1), None)
        e.empty_display_type, e.empty_display_size = "SPHERE", 0.05
        e.location = g
        coll.objects.link(e)
    facts["glow_points_m"] = [[round(v, 3) for v in g] for g in glows]
    with open(os.path.splitext(path)[0] + "-facts.json", "w") as f:
        json.dump(facts, f, indent=1)
    bpy.ops.wm.save_as_mainfile(filepath=path, relative_remap=True)
    print("SAVED", path)
