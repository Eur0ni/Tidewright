"""Count what each LOD costs in Roblox terms: MeshParts, triangles, textures and texture memory.

blender -b tidewright_ship.blend --factory-startup --python audit_assets.py       (writes audit.json and prints a table)

Roblox facts this is based on (to be re-checked in Studio at import, not assumed):
- A MeshPart shows ONE material (one SurfaceAppearance), so a mesh with several material slots imports as several
  MeshParts. "parts_as_built" counts that. "parts_merged" is the count when faces are grouped by material first.
- No batching or instancing is assumed: every MeshPart is counted as its own draw.
- Texture memory is given uncompressed (RGBA, 8 bits, with mip maps = width x height x 4 x 4/3). Roblox compresses
  textures on the GPU, so the real figure is lower; this is the safe upper bound to budget with.
"""
import bpy
import json
import os

HERE = os.path.dirname(os.path.abspath(bpy.data.filepath))
EXPORT = os.path.join(HERE, "textures", "export")
MASTER = os.path.join(HERE, "textures")


def png_size(path):
    with open(path, "rb") as fh:
        head = fh.read(24)
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def mem(w, h):
    return w * h * 4 * 4 / 3 / (1024 * 1024)


def images_of(mat):
    return sorted({os.path.basename(bpy.path.abspath(n.image.filepath)) for n in mat.node_tree.nodes
                   if n.type == 'TEX_IMAGE' and n.image}) if mat and mat.node_tree else []


def audit(coll_name, folder, colour_only=False):
    objs = [o for o in bpy.data.collections[coll_name].objects if o.type == 'MESH']
    tris = 0
    slots = 0
    mats = {}
    for o in objs:
        me = o.data
        tris += sum(len(p.vertices) - 2 for p in me.polygons)
        used = {p.material_index for p in me.polygons}
        slots += len(used)
        for i in used:
            m = o.material_slots[i].material
            mats[m.name] = m
    files = set()
    for m in mats.values():
        for f in images_of(m):
            if colour_only and not f.endswith("_albedo.png") and not f.startswith("body_"):
                continue
            files.add(f)
    sized = {}
    for f in sorted(files):
        p = os.path.join(EXPORT, folder, f)
        if not os.path.exists(p):
            p = os.path.join(MASTER, f)
        sized[f] = png_size(p)
    master_mb = sum(mem(*png_size(os.path.join(MASTER, f))) for f in files if os.path.exists(os.path.join(MASTER, f)))
    by_size = {}
    for f, (w, h) in sized.items():
        by_size["%dx%d" % (w, h)] = by_size.get("%dx%d" % (w, h), 0) + 1
    return {"objects": len(objs), "tris": tris, "parts_as_built": slots, "parts_merged": len(mats),
            "materials": sorted(mats), "textures": len(sized), "by_size": by_size,
            "texture_mb": round(sum(mem(w, h) for (w, h) in sized.values()), 1), "texture_mb_all_1024": round(master_mb, 1)}


out = {"LOD0": audit("LOD0", "lod0"), "LOD1": audit("LOD1", "lod1"),
       "LOD2_as_built": audit("LOD2", "lod2", colour_only=True)}
if bpy.data.collections.get("LOD2_Roblox"):
    r = audit("LOD2_Roblox", "lod2")
    # default look: the body atlas (512) + one sail colour map (256); the pennant has no texture
    r["textures"] = 2
    r["by_size"] = {"512x512": 1, "256x256": 1}
    r["texture_mb"] = round(mem(512, 512) + mem(256, 256), 2)
    r["texture_mb_all_cosmetics"] = round(6 * mem(512, 512) + 6 * mem(256, 256), 1)
    out["LOD2_Roblox"] = r
# every sail and hull cosmetic loaded at once (worst case in a match where all are in use), per LOD
for lod, folder, detail, support in (("LOD0", "lod0", 1024, 512), ("LOD1", "lod1", 512, 256)):
    extra = 0.0
    for f in os.listdir(os.path.join(EXPORT, folder)):
        if f.startswith(("sail_", "planks_", "trim_", "copper_")):
            extra += mem(*png_size(os.path.join(EXPORT, folder, f)))
    out[lod]["texture_mb_all_cosmetics"] = round(extra, 1)
with open(os.path.join(HERE, "audit.json"), "w") as fh:
    json.dump(out, fh, indent=1)
for k, v in out.items():
    print("AUDIT", k, {kk: vv for kk, vv in v.items() if kk != "materials"})
