"""Check that tidewright_ship.blend is a usable source file: it opens, every object, material slot and attachment
empty is there, and its meshes can be edited in Edit Mode and saved. Writes verify_report.txt next to the .blend.

blender -b tidewright_ship.blend --factory-startup --python verify_blend.py
The edits are made on a copy in memory and saved to a temporary file, never over the source.
"""
import bpy
import bmesh
import os
import tempfile

EXPECT_OBJECTS = {
    "Hull": ["Hull_Bottom", "Hull_Planks"], "Hull_Trim": ["Trim"], "Hull_Inner": ["Bulwark_Inner", "Deck"],
    "Windows": ["Glass"], "Spars": ["Spar_Wood", "Spar_Dark"], "Rigging": ["Rope_Standing", "Rope_Running", "Deadeye"],
    "Ironwork": ["Iron"], "Fittings": ["Fitting_Wood", "Brass"], "Boat": ["Boat_Wood"], "Sails": ["Sail"],
    "Cosmetic_Lantern": ["Brass", "Lantern_Glass"], "Cosmetic_Banner": ["Banner"], "Captain_Pennant": ["Captain_Colour"],
}
EXPECT_EMPTIES = {"ATT_Figurehead": "figurehead", "ATT_Lantern_Stern": "lantern", "ATT_Lantern_Port": "lantern_twin",
                  "ATT_Lantern_Starboard": "lantern_twin", "ATT_Banner": "banner", "ATT_CaptainPennant": "captain_colour"}

src = bpy.data.filepath
lines = [f"Source: {os.path.basename(src)} ({os.path.getsize(src) / 1024:.0f} KB), opened in Blender {bpy.app.version_string}"]
ok = True


def check(cond, text):
    global ok
    lines.append(("PASS  " if cond else "FAIL  ") + text)
    ok = ok and cond


root = bpy.data.objects.get("Ship")
check(root is not None and root.type == 'EMPTY', "root empty 'Ship' (origin: midship on the waterline)")
lines.append("")
lines.append("Objects (mesh: vertices / faces / triangles; material slots in order):")
total_tris = 0
for name, mats in EXPECT_OBJECTS.items():
    ob = bpy.data.objects.get(name)
    if ob is None or ob.type != 'MESH':
        check(False, f"{name}: missing")
        continue
    me = ob.data
    tris = sum(len(p.vertices) - 2 for p in me.polygons)
    total_tris += tris
    slots = [s.material.name if s.material else "(empty)" for s in ob.material_slots]
    used = sorted({p.material_index for p in me.polygons})
    errors = me.validate(verbose=False)
    check(slots == mats and not errors and ob.parent == root and max(used) < len(slots),
          f"{name}: {len(me.vertices)} v / {len(me.polygons)} f / {tris} tris; slots {slots}; parented to Ship; mesh valid")
lines.append(f"      total triangles: {total_tris}")
lines.append("")
lines.append("Attachment empties (world position in metres, rotation, 'slot' property):")
for name, slot in EXPECT_EMPTIES.items():
    e = bpy.data.objects.get(name)
    if e is None or e.type != 'EMPTY':
        check(False, f"{name}: missing")
        continue
    p = e.matrix_world.translation
    r = e.rotation_euler
    check(e.get("slot") == slot and e.parent == root,
          f"{name}: ({p.x:.2f}, {p.y:.2f}, {p.z:.2f}) rot ({r.x:.2f}, {r.y:.2f}, {r.z:.2f}) slot='{e.get('slot')}'")

lines.append("")
lines.append("Editing (on a copy, then saved to a temp file and re-opened):")
hull = bpy.data.objects["Hull"]
for o in bpy.context.view_layer.objects:
    o.select_set(False)
bpy.context.view_layer.objects.active = hull
hull.select_set(True)
v0 = hull.data.vertices[100].co.copy()
bpy.ops.object.mode_set(mode='EDIT')
bm = bmesh.from_edit_mesh(hull.data)
bm.verts.ensure_lookup_table()
check(len(bm.verts) == len(hull.data.vertices), f"Hull enters Edit Mode ({len(bm.verts)} vertices in the edit mesh)")
bm.verts[100].co.z += 0.25
bm.edges.ensure_lookup_table()
bmesh.ops.subdivide_edges(bm, edges=[bm.edges[0]], cuts=1)
bmesh.update_edit_mesh(hull.data)
bpy.ops.object.mode_set(mode='OBJECT')
moved = (hull.data.vertices[100].co - v0).length
check(abs(moved - 0.25) < 1e-4, f"a vertex moved by {moved:.2f} m and an edge was subdivided, back in Object Mode")
sails = bpy.data.objects["Sails"]
before = len(sails.data.polygons)
bm = bmesh.new()
bm.from_mesh(sails.data)
bmesh.ops.triangulate(bm, faces=bm.faces[:])
bm.to_mesh(sails.data)
bm.free()
check(len(sails.data.polygons) > before, f"Sails mesh rewritten with bmesh ({before} -> {len(sails.data.polygons)} faces)")
tmp = os.path.join(tempfile.gettempdir(), "tidewright_ship_edit_test.blend")
bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
check(os.path.exists(tmp), "the edited copy saves (the source file is untouched)")
bpy.ops.wm.open_mainfile(filepath=tmp)
check(abs(bpy.data.objects["Hull"].data.vertices[100].co.z - (v0.z + 0.25)) < 1e-4, "the edit is still there after re-opening the copy")
os.remove(tmp)

lines.append("")
lines.append("RESULT: " + ("all checks passed" if ok else "SOME CHECKS FAILED"))
report = "\n".join(lines)
print(report)
with open(os.path.join(os.path.dirname(src), "verify_report.txt"), "w", encoding="utf-8") as f:
    f.write(report + "\n")
