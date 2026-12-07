# lifekit: small tools for the living-world animals (Q27). Bodies are lofts of measured cross-sections (width, upper and
# lower depth, centre height along the body), fins are lens-section outlines, every vertex is weighted to the bones by
# its place along the body, and the colours are painted straight into a cylindrical UV map (no bake, no Cycles).
# Blender 5.3, run with --factory-startup. Units: studs (Import 3D: Scale Unit Stud).
import math

import bpy
import numpy as np
from mathutils import Vector


def clear():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m)
    for a in list(bpy.data.armatures):
        bpy.data.armatures.remove(a)


class Mesh:
    """Vertices, faces with per-corner UVs, and bone weights, built up and then made into one object."""

    def __init__(self):
        self.v, self.f, self.uv, self.w = [], [], [], []

    def vert(self, p, weights):
        self.v.append(Vector(p))
        self.w.append(dict(weights))
        return len(self.v) - 1

    def face(self, idx, uvs):
        self.f.append(list(idx))
        self.uv.append([tuple(u) for u in uvs])

    def tris(self):
        return sum(len(f) - 2 for f in self.f)

    def to_object(self, name, mat, arm=None):
        me = bpy.data.meshes.new(name)
        me.from_pydata([tuple(p) for p in self.v], [], self.f)
        me.update()
        uvl = me.uv_layers.new(name="UVMap")
        k = 0
        for poly, uvs in zip(me.polygons, self.uv):
            for li, uv in zip(poly.loop_indices, uvs):
                uvl.data[li].uv = uv
            k += 1
        for p in me.polygons:
            p.use_smooth = True
        me.materials.append(mat)
        ob = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(ob)
        if arm is not None:
            groups = {}
            for i, ws in enumerate(self.w):
                tot = sum(ws.values()) or 1.0
                for b, x in ws.items():
                    if x <= 0:
                        continue
                    g = groups.get(b) or ob.vertex_groups.new(name=b)
                    groups[b] = g
                    g.add([i], x / tot, "REPLACE")
            mod = ob.modifiers.new("Armature", "ARMATURE")
            mod.object = arm
            ob.parent = arm
        return ob


def ring_point(ax, s, theta):
    """A point on a cross-section: s = (y, w, ht, hb, zc); theta 0 at the back (dorsal), pi at the belly."""
    y, w, ht, hb, zc = s
    c = math.cos(theta)
    h = ht if c > 0 else hb
    return Vector((w * math.sin(theta), y, zc + h * c))


def loft(m, stations, n, v0, v1, weight_at, tip_front=None, tip_back=None, u0=0.0, u1=1.0):
    """stations: [(t, y, w, ht, hb, zc)], front to back. UV: u = theta / 2pi in [u0, u1], v = t in [v0, v1].
    weight_at(t) -> {bone: weight}. Optional tip vertices (y, z) close the ends."""
    rings = []
    for (t, y, w, ht, hb, zc) in stations:
        ring = []
        for k in range(n + 1):                                        # the seam vertex is doubled for the UVs
            th = 2 * math.pi * k / n
            p = ring_point(None, (y, w, ht, hb, zc), th)
            ring.append(m.vert(p, weight_at(t)))
        rings.append((t, ring))
    for (ta, ra), (tb, rb) in zip(rings, rings[1:]):
        for k in range(n):
            ua, ub = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n
            va, vb = v0 + (v1 - v0) * ta, v0 + (v1 - v0) * tb
            m.face([ra[k], rb[k], rb[k + 1], ra[k + 1]], [(ua, va), (ua, vb), (ub, vb), (ub, va)])
    if tip_front is not None:
        t0, r0 = rings[0]
        tip = m.vert((0, tip_front[0], tip_front[1]), weight_at(0.0))
        for k in range(n):
            ua, ub = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n
            m.face([tip, r0[k], r0[k + 1]], [((ua + ub) / 2, v0), (ua, v0 + (v1 - v0) * t0), (ub, v0 + (v1 - v0) * t0)])
    if tip_back is not None:
        t1, r1 = rings[-1]
        tip = m.vert((0, tip_back[0], tip_back[1]), weight_at(1.0))
        for k in range(n):
            ua, ub = u0 + (u1 - u0) * k / n, u0 + (u1 - u0) * (k + 1) / n
            m.face([r1[k + 1], r1[k], tip], [(ub, v0 + (v1 - v0) * t1), (ua, v0 + (v1 - v0) * t1), ((ua + ub) / 2, v1)])
    return rings


def fin(m, outline, origin, ua, va, thick, weights, uv_top, uv_bot, core=0.55):
    """A lens-section fin. outline: closed [(u, v)] in body units, laid out on axes ua (chord) and va (span) from
    origin; normal = ua x va. The core ring (core of the way to the edge) is thick, the edge sharp. uv_top / uv_bot:
    (u0, v0, u1, v1) rectangles; the outline's own (u, v) span them. weights: dict or f(u, v) -> dict."""
    o, ua, va = Vector(origin), Vector(ua).normalized(), Vector(va).normalized()
    nrm = ua.cross(va).normalized()
    us = [p[0] for p in outline]
    vs = [p[1] for p in outline]
    umin, umax, vmin, vmax = min(us), max(us), min(vs), max(vs)
    cu, cv = sum(us) / len(us), sum(vs) / len(vs)

    def uvof(rect, u, v):
        x0, y0, x1, y1 = rect
        return (x0 + (x1 - x0) * (u - umin) / max(1e-6, umax - umin), y0 + (y1 - y0) * (v - vmin) / max(1e-6, vmax - vmin))

    def wt(u, v):
        return weights(u, v) if callable(weights) else weights

    def at(u, v, off):
        return o + ua * u + va * v + nrm * off

    edge = [m.vert(at(u, v, 0), wt(u, v)) for (u, v) in outline]
    inner = [(cu + (u - cu) * core, cv + (v - cv) * core) for (u, v) in outline]
    top = [m.vert(at(u, v, thick / 2), wt(u, v)) for (u, v) in inner]
    bot = [m.vert(at(u, v, -thick / 2), wt(u, v)) for (u, v) in inner]
    ct = m.vert(at(cu, cv, thick / 2), wt(cu, cv))
    cb = m.vert(at(cu, cv, -thick / 2), wt(cu, cv))
    n = len(outline)
    for i in range(n):
        j = (i + 1) % n
        (eu0, ev0), (eu1, ev1) = outline[i], outline[j]
        (iu0, iv0), (iu1, iv1) = inner[i], inner[j]
        m.face([edge[i], edge[j], top[j], top[i]], [uvof(uv_top, eu0, ev0), uvof(uv_top, eu1, ev1), uvof(uv_top, iu1, iv1), uvof(uv_top, iu0, iv0)])
        m.face([top[i], top[j], ct], [uvof(uv_top, iu0, iv0), uvof(uv_top, iu1, iv1), uvof(uv_top, cu, cv)])
        m.face([edge[j], edge[i], bot[i], bot[j]], [uvof(uv_bot, eu1, ev1), uvof(uv_bot, eu0, ev0), uvof(uv_bot, iu0, iv0), uvof(uv_bot, iu1, iv1)])
        m.face([bot[j], bot[i], cb], [uvof(uv_bot, iu1, iv1), uvof(uv_bot, iu0, iv0), uvof(uv_bot, cu, cv)])


def blend_along(stations):
    """weight_at(t) from [(t, bone)]: linear between neighbouring bones."""
    def f(t):
        if t <= stations[0][0]:
            return {stations[0][1]: 1.0}
        for (ta, ba), (tb, bb) in zip(stations, stations[1:]):
            if t <= tb:
                k = (t - ta) / (tb - ta)
                k = k * k * (3 - 2 * k)
                return {ba: 1 - k, bb: k} if ba != bb else {ba: 1.0}
        return {stations[-1][1]: 1.0}
    return f


def armature(name, bones):
    """bones: [(name, head, tail, parent or None)] in object space."""
    ad = bpy.data.armatures.new(name)
    ob = bpy.data.objects.new(name, ad)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    made = {}
    for bn, h, t, par in bones:
        eb = ad.edit_bones.new(bn)
        eb.head, eb.tail = Vector(h), Vector(t)
        if par:
            eb.parent = made[par]
        made[bn] = eb
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob


def material(name, img, rough_img=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = img
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    if rough_img is not None:
        r = nt.nodes.new("ShaderNodeTexImage")
        r.image = rough_img
        r.image.colorspace_settings.name = "Non-Color"
        nt.links.new(r.outputs["Color"], b.inputs["Roughness"])
    else:
        b.inputs["Roughness"].default_value = 0.5
    return m


def paint(name, res, fn, path):
    """fn(u, v) with numpy arrays (v = 0 at the bottom of the image) -> (r, g, b) arrays in 0..1 (sRGB)."""
    u, v = np.meshgrid((np.arange(res) + 0.5) / res, (np.arange(res) + 0.5) / res)
    r, g, b = fn(u, v)
    px = np.stack([np.clip(r, 0, 1), np.clip(g, 0, 1), np.clip(b, 0, 1), np.ones_like(r)], axis=-1).astype(np.float32)
    img = bpy.data.images.new(name, res, res, alpha=False)
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    return img


def hexc(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def ss(a, b, x):
    k = np.clip((x - a) / (b - a), 0, 1)
    return k * k * (3 - 2 * k)


def mix(c0, c1, k):
    return tuple(a + (b - a) * k for a, b in zip(c0, c1))


def noise(u, v, f, seed=0):
    """Cheap value noise for skin variation (numpy, tileable in u)."""
    rng = np.random.default_rng(seed)
    g = rng.random((f + 1, f + 1))
    g[:, -1] = g[:, 0]
    x, y = u * f, v * f
    i, j = np.floor(x).astype(int) % f, np.clip(np.floor(y).astype(int), 0, f - 1)
    fx, fy = x - np.floor(x), y - np.floor(y)
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = g[j, i] * (1 - fx) + g[j, i + 1] * fx
    b = g[j + 1, i] * (1 - fx) + g[j + 1, i + 1] * fx
    return a * (1 - fy) + b * fy


def export_glb(path, objs):
    for o in bpy.context.scene.objects:
        o.select_set(o in objs)
    bpy.context.view_layer.objects.active = objs[0]
    kw = dict(filepath=path, export_format="GLB", use_selection=True, export_yup=True, export_apply=False,
              export_materials="EXPORT", export_cameras=False, export_lights=False, export_animations=False,
              export_extras=False, export_skins=True, export_image_format="AUTO")
    props = bpy.ops.export_scene.gltf.get_rna_type().properties.keys()
    if "export_vertex_color" in props:
        kw["export_vertex_color"] = "NONE"
    if "export_rest_position_armature" in props:
        kw["export_rest_position_armature"] = True
    if "export_def_bones" in props:
        kw["export_def_bones"] = False
    bpy.ops.export_scene.gltf(**kw)
