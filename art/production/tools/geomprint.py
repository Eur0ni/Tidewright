"""Geometry fingerprint of a .blend, per material slot: triangle count, bounding box and a hash of the triangles'
corner positions (rounded to 0.1 mm, order-free). Compare two prints to prove a rebuild changed only what it meant to.
  blender -b <file.blend> --factory-startup --python geomprint.py -- <out.json>
"""
import bpy, bmesh, sys, json, hashlib
from collections import defaultdict
out = sys.argv[sys.argv.index("--") + 1]
tris = defaultdict(list)
for o in bpy.context.scene.objects:
    if o.type != "MESH" or o.name.startswith("ScalePlayer"):
        continue
    bm = bmesh.new()
    bm.from_mesh(o.data)
    bm.transform(o.matrix_world)
    bmesh.ops.triangulate(bm, faces=bm.faces[:])
    for f in bm.faces:
        m = o.data.materials[f.material_index].name.split(".")[0] if o.data.materials else "None"
        corners = sorted(tuple(round(c * 10000) for c in v.co) for v in f.verts)
        tris[m].append(tuple(corners))
    bm.free()
res = {}
for m, ts in sorted(tris.items()):
    ts.sort()
    h = hashlib.sha1(repr(ts).encode()).hexdigest()[:16]
    xs = [c for t in ts for c in t]
    lo = [min(c[i] for c in xs) / 10000 for i in range(3)]
    hi = [max(c[i] for c in xs) / 10000 for i in range(3)]
    res[m] = {"tris": len(ts), "hash": h, "lo": lo, "hi": hi}
json.dump(res, open(out, "w"), indent=1)
print("PRINT", out, sum(v["tris"] for v in res.values()), "tris")
