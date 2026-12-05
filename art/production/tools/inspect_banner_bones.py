# Writes each banner bone's rest axes in the armature's world space (and the posed rotation of the wind clip at one
# frame) to a text file, to check the wind script's frame assumption
# (src/client/Match/Wind/BannerWindRoblox: Y along the bone, Z up, X = Y x Z).
# blender -b <banner>_banner_stageb.blend --factory-startup --python tools/inspect_banner_bones.py -- <out.txt> [frame]
import sys
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out = argv[0] if argv else "bones.txt"
frame = int(argv[1]) if len(argv) > 1 else 12
f = lambda v: "(%.3f %.3f %.3f)" % (v.x, v.y, v.z)
lines = ["blender " + bpy.app.version_string, "frame %d" % frame]
bpy.context.scene.frame_set(frame)
for ob in bpy.data.objects:
    if ob.type != 'ARMATURE':
        continue
    act = ob.animation_data.action if ob.animation_data else None
    lines.append("ARMATURE %s action %s" % (ob.name, act.name if act else None))
    for b in ob.data.bones:
        m = ob.matrix_world.to_3x3() @ b.matrix_local.to_3x3()
        lines.append("BONE %s x %s y %s z %s" % (b.name, f(m.col[0].normalized()), f(m.col[1].normalized()), f(m.col[2].normalized())))
        pb = ob.pose.bones[b.name]
        lines.append("  pose euler %s mode %s" % (f(pb.rotation_euler), pb.rotation_mode))
with open(out, "w") as fh:
    fh.write("\n".join(lines) + "\n")
print("wrote", out)
