"""Check that tidewright_ship.blend is a usable source file: it opens, all three LODs have every object, material
slot and UV map, every texture the materials use is found, the cosmetic variants are there, the attachment empties
are intact, and a mesh can be edited, saved and re-opened. Writes verify_report.txt next to the .blend.

blender -b tidewright_ship.blend --factory-startup --python verify_blend.py
The edit is made in memory and saved to a temporary copy, never over the source.
"""
import bpy
import bmesh
import os
import tempfile

EXPECT_SLOTS = {
    "Hull": ["Hull_Bottom", "Hull_Planks"], "Hull_Trim": ["Trim"], "Hull_Inner": ["Bulwark_Inner", "Deck"],
    "Windows": ["Glass"], "Spars": ["Spar_Wood", "Spar_Dark"], "Rigging": ["Rope_Standing", "Rope_Running", "Deadeye"],
    "Ironwork": ["Iron"], "Fittings": ["Fitting_Wood", "Brass"], "Boat": ["Boat_Wood"], "Sails": ["Sail"],
    "Cosmetic_Lantern": ["Brass", "Lantern_Glass"], "Cosmetic_Banner": ["Banner"], "Captain_Pennant": ["Captain_Colour"],
}
REQUIRED = {0: list(EXPECT_SLOTS), 1: list(EXPECT_SLOTS),
            2: ["Hull", "Hull_Trim", "Hull_Inner", "Spars", "Rigging", "Sails", "Cosmetic_Banner", "Captain_Pennant"]}
EXPECT_EMPTIES = {"ATT_Figurehead": "figurehead", "ATT_Lantern_Stern": "lantern", "ATT_Lantern_Port": "lantern_twin",
                  "ATT_Lantern_Starboard": "lantern_twin", "ATT_Banner": "banner", "ATT_CaptainPennant": "captain_colour"}
SAILS = ["plain", "crimson", "striped", "night", "charter", "gull"]
HULLS = ["tarred", "white", "green", "copper", "blue", "ember"]

src = bpy.data.filepath
lines = [f"Source: {os.path.basename(src)} ({os.path.getsize(src) / 1024:.0f} KB), opened in Blender {bpy.app.version_string}"]
ok = True


def check(cond, text):
    global ok
    lines.append(("PASS  " if cond else "FAIL  ") + text)
    ok = ok and cond


root = bpy.data.objects.get("Ship")
check(root is not None and root.type == 'EMPTY', "root empty 'Ship' (origin: midship on the waterline)")
for lod in (0, 1, 2):
    lines.append("")
    lines.append(f"LOD{lod} (collection 'LOD{lod}'): objects, triangles, material slots, UVs")
    coll = bpy.data.collections.get(f"LOD{lod}")
    check(coll is not None, f"collection LOD{lod} exists")
    total = 0
    for name in REQUIRED[lod]:
        ob = bpy.data.objects.get(f"{name}_LOD{lod}")
        if ob is None or ob.type != 'MESH':
            check(False, f"{name}_LOD{lod}: missing")
            continue
        me = ob.data
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        total += tris
        slots = [s.material.name if s.material else "(empty)" for s in ob.material_slots]
        errors = me.validate(verbose=False)
        has_uv = len(me.uv_layers) == 1 and me.uv_layers[0].name == "UVMap"
        check(slots == EXPECT_SLOTS[name] and not errors and has_uv and ob.parent == root,
              f"{ob.name}: {tris} tris; slots {slots}; UVMap; mesh valid")
    lines.append(f"      LOD{lod} total: {total} triangles")

lines.append("")
lines.append("LOD2_Roblox (the board piece as it will be imported: 3 parts, 1 material each):")
rc = bpy.data.collections.get("LOD2_Roblox")
check(rc is not None, "collection LOD2_Roblox exists (made by bake_lod2.py)")
if rc:
    total = 0
    for name in ("Body_LOD2R", "Sails_LOD2R", "Captain_Pennant_LOD2R"):
        ob = bpy.data.objects.get(name)
        if ob is None:
            check(False, f"{name}: missing")
            continue
        me = ob.data
        tris = sum(len(p.vertices) - 2 for p in me.polygons)
        total += tris
        uv = me.uv_layers[0].data
        lo = min(min(d.uv.x, d.uv.y) for d in uv)
        hi = max(max(d.uv.x, d.uv.y) for d in uv)
        check(len(ob.material_slots) == 1 and len(me.uv_layers) == 1 and lo >= -1e-4 and hi <= 1 + 1e-4,
              f"{name}: {tris} tris; 1 material ({ob.material_slots[0].material.name}); UVs inside 0-1 ({lo:.2f}..{hi:.2f})")
    lines.append(f"      LOD2_Roblox total: {total} triangles")
    check(all(bpy.data.materials.get("Body_LOD2." + k) for k in HULLS), "6 baked hull atlases: " + ", ".join("Body_LOD2." + k for k in HULLS))

lines.append("")
lines.append("Materials and textures:")
missing = []
used = set()
for mat in bpy.data.materials:
    if not mat.node_tree:
        continue
    for n in mat.node_tree.nodes:
        if n.type == 'TEX_IMAGE' and n.image:
            used.add(n.image.name)
            if not os.path.exists(bpy.path.abspath(n.image.filepath)):
                missing.append(n.image.name)
check(not missing, f"every texture file is found ({len(used)} images used by the materials){'; missing: ' + ', '.join(missing) if missing else ''}")
sizes = sorted({f"{bpy.data.images[i].size[0]}x{bpy.data.images[i].size[1]}" for i in used})
lines.append(f"      texture sizes: {', '.join(sizes)}")
check(all(bpy.data.materials.get("Sail." + k) for k in SAILS), "6 sail cosmetics: " + ", ".join("Sail." + k for k in SAILS))
check(all(bpy.data.materials.get(f"{s}.{k}") for k in HULLS for s in ("Hull_Planks", "Hull_Bottom", "Trim")),
      "6 hull cosmetics x 3 slots (Hull_Planks / Hull_Bottom / Trim): " + ", ".join(HULLS))
cap = bpy.data.materials.get("Captain_Colour")
check(cap is not None and cap.node_tree.nodes.get("CaptainTint") is not None and not any(
    m.name.startswith("Captain_Colour.") for m in bpy.data.materials),
    "Captain_Colour is one reserved material with a tint (no cosmetic variant of it exists)")

lines.append("")
lines.append("Attachment empties (world position in metres, 'slot' property):")
for name, slot in EXPECT_EMPTIES.items():
    e = bpy.data.objects.get(name)
    if e is None or e.type != 'EMPTY':
        check(False, f"{name}: missing")
        continue
    p = e.matrix_world.translation
    check(e.get("slot") == slot and e.parent == root, f"{name}: ({p.x:.2f}, {p.y:.2f}, {p.z:.2f}) slot='{e.get('slot')}'")

lines.append("")
lines.append("Editing (in memory, then saved to a temp copy and re-opened):")
hull = bpy.data.objects["Hull_LOD0"]
for o in bpy.context.view_layer.objects:
    o.select_set(False)
bpy.context.view_layer.objects.active = hull
hull.select_set(True)
v0 = hull.data.vertices[100].co.copy()
bpy.ops.object.mode_set(mode='EDIT')
bm = bmesh.from_edit_mesh(hull.data)
bm.verts.ensure_lookup_table()
check(len(bm.verts) == len(hull.data.vertices), f"Hull_LOD0 enters Edit Mode ({len(bm.verts)} vertices)")
bm.verts[100].co.z += 0.25
bm.edges.ensure_lookup_table()
bmesh.ops.subdivide_edges(bm, edges=[bm.edges[0]], cuts=1)
bmesh.update_edit_mesh(hull.data)
bpy.ops.object.mode_set(mode='OBJECT')
moved = (hull.data.vertices[100].co - v0).length
check(abs(moved - 0.25) < 1e-4, f"a vertex moved by {moved:.2f} m and an edge was subdivided")
tmp = os.path.join(tempfile.gettempdir(), "tidewright_ship_edit_test.blend")
bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
check(os.path.exists(tmp), "the edited copy saves (the source file is untouched)")
bpy.ops.wm.open_mainfile(filepath=tmp)
check(abs(bpy.data.objects["Hull_LOD0"].data.vertices[100].co.z - (v0.z + 0.25)) < 1e-4, "the edit is still there after re-opening")
os.remove(tmp)

lines.append("")
lines.append("RESULT: " + ("all checks passed" if ok else "SOME CHECKS FAILED"))
report = "\n".join(lines)
print(report)
with open(os.path.join(os.path.dirname(src), "verify_report.txt"), "w", encoding="utf-8") as f:
    f.write(report + "\n")
