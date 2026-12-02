"""Lantern LODs, made from LOD0 so they never drift from the approved shape.

LOD0  shop and spawn-harbor close-ups: everything (rivets, hinges, latch, oil lamp, vent slots).
LOD1  harbor and match distance: LOD0 minus the faces tagged as close-up detail (face attribute "lod" = 1). Every
      face it keeps is the same face as in LOD0, so it uses the same UVs and the same texture set (no extra memory).
LOD2  strategy board (the lantern is a few pixels): a hexagonal envelope turned from LOD0's own outline (the widest
      point of the lantern at each height), glass band coloured as glass, and the bracket decimated to a bent bar.
      Flat colours, no textures.
"""
import bpy, bmesh, math
from mathutils import Vector
import lankit as K


def lod1(ob, target=1400):
    """Detail faces dropped, then an edge-collapse decimation down to `target` triangles that keeps UV seams and
    material borders (so the LOD0 texture set still fits)."""
    me = ob.data.copy()
    bm = bmesh.new()
    bm.from_mesh(me)
    lay = bm.faces.layers.int.get("lod")
    if lay is not None:
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f[lay] == 1], context="FACES")
        bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(ob.name.replace("_LOD0", "_LOD1"), me)
    bpy.context.scene.collection.objects.link(o)
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    if tris > target:
        md = o.modifiers.new("D", "DECIMATE")
        md.decimate_type = "COLLAPSE"
        md.ratio = target / tris
        md.delimit = {"SEAM", "MATERIAL", "UV"} if hasattr(md, "delimit") else md.delimit
        try:
            md.use_collapse_triangulate = True
        except Exception:
            pass
        dg = bpy.context.evaluated_depsgraph_get()
        dec = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        o.modifiers.clear()
        old = o.data
        o.data = dec
        dec.name = old.name
        bpy.data.meshes.remove(old)
        for p in dec.polygons:
            p.use_smooth = True
        dec.set_sharp_from_angle(angle=math.radians(40))
    return o


def _envelope(bm, pts, glass_z, n=6, bins=12):
    cx = sum(p.x for p in pts) / len(pts)
    cy = sum(p.y for p in pts) / len(pts)
    z0, z1 = min(p.z for p in pts), max(p.z for p in pts)
    prof = []
    for i in range(bins + 1):
        za, zb = z0 + (z1 - z0) * (i - 0.5) / bins, z0 + (z1 - z0) * (i + 0.5) / bins
        rs = [math.hypot(p.x - cx, p.y - cy) for p in pts if za <= p.z <= zb]
        r = max(rs) if rs else 0.02
        prof.append((max(r * math.cos(math.pi / n), 0.012), z0 + (z1 - z0) * i / bins))
    prof = [(0.0, z0)] + prof + [(0.0, z1)]
    faces = K.lathe(bm, prof, n, (cx, cy, 0), flat=True)
    gi = K.MATS.index("Glass")
    fi = K.MATS.index("Frame")
    for f in faces:
        zc = f.calc_center_median().z
        f.material_index = gi if glass_z[0] + 0.02 < zc < glass_z[1] - 0.02 else fi
    return faces


def lod2(ob, clusters=1, bracket_tris=90):
    me = ob.data
    mi = {m: K.MATS.index(m) for m in K.MATS}
    body = [p for p in me.polygons if p.material_index not in (mi["Bracket"],)]
    bm = bmesh.new()
    groups = [[]] if clusters == 1 else [[], []]
    gz = [[1e9, -1e9] for _ in groups]
    for p in body:
        k = 0 if clusters == 1 else (0 if p.center.x < 0 else 1)
        for vi in p.vertices:
            groups[k].append(me.vertices[vi].co.copy())
        if p.material_index == mi["Glass"]:
            gz[k][0] = min(gz[k][0], p.center.z)
            gz[k][1] = max(gz[k][1], p.center.z)
    for pts, g in zip(groups, gz):
        _envelope(bm, pts, g)
    # the bracket: its faces only, decimated to a bent bar
    bb = bmesh.new()
    bb.from_mesh(me)
    bmesh.ops.delete(bb, geom=[f for f in bb.faces if f.material_index != mi["Bracket"]], context="FACES")
    bmesh.ops.delete(bb, geom=[v for v in bb.verts if not v.link_faces], context="VERTS")
    tmp = bpy.data.meshes.new("tmpB")
    bb.to_mesh(tmp)
    bb.free()
    to = bpy.data.objects.new("tmpB", tmp)
    bpy.context.scene.collection.objects.link(to)
    tris = sum(len(p.vertices) - 2 for p in tmp.polygons)
    if tris > bracket_tris:
        md = to.modifiers.new("D", "DECIMATE")
        md.ratio = max(0.01, bracket_tris / tris)
        dg = bpy.context.evaluated_depsgraph_get()
        dec = bpy.data.meshes.new_from_object(to.evaluated_get(dg))
    else:
        dec = tmp.copy()
    bm.from_mesh(dec)
    bpy.data.objects.remove(to)
    for m_ in (tmp, dec):
        if m_.users == 0:
            bpy.data.meshes.remove(m_)
    out = bpy.data.meshes.new(ob.name.replace("_LOD0", "_LOD2"))
    bm.normal_update()
    bm.to_mesh(out)
    bm.free()
    for m in K.materials():
        out.materials.append(m)
    for p in out.polygons:
        p.use_smooth = False
    o = bpy.data.objects.new(out.name, out)
    bpy.context.scene.collection.objects.link(o)
    return o
