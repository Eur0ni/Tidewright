"""The living whale: rig and motion prototype (5 Dec, consolidated review: "a swim, surface, breathe, spout and dive
prototype, and gameplay LODs; decorative only").

  blender -b ambient_whale_stageb.blend --factory-startup --python rig_whale.py -- anim

- A small skeleton: Root (pivot just behind the head, where a sperm whale's weight sits), Head, Jaw, Fin_L, Fin_R and
  a chain down the back to the flukes (Spine1, Spine2, Tail1, Tail2, Flukes). Bones point along the body (+Y, the
  head and jaw -Y), roll 0, so a turn about a bone's X is a vertical bend: whales beat their flukes up and down.
- Skin weights: the jaw, fins and flukes follow their own bones (from the model's part groups, kept renamed
  Part_<name>); the body blends along its length between the chain's bones. LOD1 and LOD2 copy LOD0's weights from
  the nearest vertex, so all three bend the same.
- Three actions at 30 fps, in place (the game moves the whale along its path; only the rise and the dive's descent
  are in the clips, as Root height):
    Swim     120 frames, loop: a travelling wave, small at the head and growing to the flukes, a gentle bob.
    Surface  300 frames, once: rises nose-up from 3.2 m down, levels at the surface, breathes at frame 120 (the
             game puffs the spout at ATT_Spout then), rests with a slow, small stroke.
    Dive     240 frames, once: rounds its back, the head goes down, the flukes lift clear of the water and slide
             under.
- Writes anim/whale_rig.fbx (mesh LOD0 + bones, no motion), anim/whale_<action>.fbx (one action each, Roblox's FBX
  settings from roblox-brain animkit), anim/whale-motion.json (frames, events, loop check) and
  ambient_whale_rigged.blend (LOD0/1/2 skinned, the actions kept).
"""
import bpy, os, sys, math, json
from mathutils import Vector
from mathutils.kdtree import KDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "..", "..", "roblox-brain", "tools", "blender-anim"))
import animkit as AK

A = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.join(HERE, A[0] if A else "anim")
os.makedirs(OUT, exist_ok=True)
sc = bpy.context.scene
sc.render.fps = 30
lods = {o.name[-4:]: o for o in sc.objects if o.type == "MESH" and o.name.startswith("AmbientWhale_LOD")}
L0 = lods["LOD0"]
for o in lods.values():
    o.location = (0, 0, 0)
gname = {g.index: g.name for g in L0.vertex_groups}


def part_of(v):
    if not v.groups:
        return "Body"
    g = max(v.groups, key=lambda e: e.weight)
    return gname.get(g.group, "Body")


def mid_z(y0, half=0.3):
    zs = [v.co.z for v in L0.data.vertices if abs(v.co.y - y0) < half and part_of(v) == "Body"]
    return (max(zs) + min(zs)) / 2 if zs else 0.0


def fin_bone(group):
    vs = [v.co for v in L0.data.vertices if part_of(v) == group]
    root = sorted(vs, key=lambda c: abs(c.x))[: max(3, len(vs) // 10)]
    tip = sorted(vs, key=lambda c: -abs(c.x))[: max(3, len(vs) // 10)]
    return sum(root, Vector()) / len(root), sum(tip, Vector()) / len(tip)


# ---------------------------------------------------------------- the skeleton
Y = {"root": -1.0, "s1": 0.6, "s2": 3.0, "t1": 5.2, "t2": 6.9, "fl": 8.1, "end": 9.7, "snout": -6.2}
P = {k: Vector((0.0, y, mid_z(min(max(y, -6.0), 9.3)))) for k, y in Y.items()}
jaw_hinge = bpy.data.objects["ATT_JawHinge"].matrix_world.translation.copy()
fl_root, fl_tip = fin_bone("Fin_L")
fr_root, fr_tip = fin_bone("Fin_R")
arm_data = bpy.data.armatures.new("AmbientWhale_Rig")
arm = bpy.data.objects.new("AmbientWhale_Rig", arm_data)
sc.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
for o in sc.objects:
    o.select_set(o == arm)
bpy.ops.object.mode_set(mode="EDIT")
eb = arm_data.edit_bones
BONES = [("Root", "root", "s1", None), ("Head", "root", "snout", "Root"), ("Spine1", "s1", "s2", "Root"),
         ("Spine2", "s2", "t1", "Spine1"), ("Tail1", "t1", "t2", "Spine2"), ("Tail2", "t2", "fl", "Tail1"),
         ("Flukes", "fl", "end", "Tail2")]
for name, h, t, parent in BONES:
    b = eb.new(name)
    b.head, b.tail, b.roll = P[h], P[t], 0.0
    if parent:
        b.parent = eb[parent]
for name, h, t, parent in (("Jaw", jaw_hinge, Vector((0.0, -5.6, jaw_hinge.z - 0.12)), "Head"),
                           ("Fin_L", fl_root, fl_tip, "Root"), ("Fin_R", fr_root, fr_tip, "Root")):
    b = eb.new(name)
    b.head, b.tail, b.roll = h, t, 0.0
    b.parent = eb[parent]
bpy.ops.object.mode_set(mode="OBJECT")
for pb in arm.pose.bones:
    pb.rotation_mode = "XYZ"
# with roll 0 every bone's local Z is world up, so a positive turn about local X lifts the bone's far end (the tail
# end of a spine bone, the snout of the Head bone): one sign for all.
PITCH_SIGN = {b.name: 1.0 for b in arm_data.bones}

# ---------------------------------------------------------------- skin weights
CENTRES = [(-3.0, "Head"), (-0.2, "Root"), (1.8, "Spine1"), (4.1, "Spine2"), (6.05, "Tail1"), (7.5, "Tail2"),
           (8.9, "Flukes")]
RIGID = {"Jaw": "Jaw", "Fin_L": "Fin_L", "Fin_R": "Fin_R", "Flukes": "Flukes", "Eye": "Head", "EyeLid": "Head",
         "Blowhole": "Head"}


def body_weights(y):
    if y <= CENTRES[0][0]:
        return {CENTRES[0][1]: 1.0}
    if y >= CENTRES[-1][0]:
        return {CENTRES[-1][1]: 1.0}
    for (y0, b0), (y1, b1) in zip(CENTRES, CENTRES[1:]):
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0)
            t = t * t * (3 - 2 * t)                       # smooth hand-over between neighbours
            return {b0: 1.0 - t, b1: t}


W0 = []
for v in L0.data.vertices:
    p = part_of(v)
    W0.append({RIGID[p]: 1.0} if p in RIGID else body_weights(v.co.y))
kd = KDTree(len(L0.data.vertices))
for i, v in enumerate(L0.data.vertices):
    kd.insert(v.co, i)
kd.balance()
bone_names = [b.name for b in arm_data.bones]
for key, o in lods.items():
    for g in list(o.vertex_groups):
        if not g.name.startswith("Part_"):
            g.name = "Part_" + g.name
    groups = {n: o.vertex_groups.new(name=n) for n in bone_names}
    for v in o.data.vertices:
        _, i, _ = kd.find(v.co)
        for bn, w in W0[i].items():
            if w > 1e-4:
                groups[bn].add([v.index], w, "REPLACE")
    m = o.modifiers.new("Armature", "ARMATURE")
    m.object = arm
    o.parent = arm


# ---------------------------------------------------------------- the actions
CHAIN = [("Head", 1.0, math.pi), ("Spine1", 1.5, 0.3), ("Spine2", 3.0, 0.8), ("Tail1", 5.0, 1.4), ("Tail2", 7.0, 2.0),
         ("Flukes", 12.0, 2.7)]


def key(bone, frame, pitch=None, z=None, flap=None):
    pb = arm.pose.bones[bone]
    if pitch is not None:
        pb.rotation_euler = (math.radians(pitch) * PITCH_SIGN[bone], 0.0, 0.0)
        pb.keyframe_insert("rotation_euler", frame=frame)
    if flap is not None:
        pb.rotation_euler = (math.radians(flap), 0.0, 0.0)
        pb.keyframe_insert("rotation_euler", frame=frame)
    if z is not None:
        pb.location = (0.0, 0.0, z)
        pb.keyframe_insert("location", frame=frame)


def new_action(name):
    if arm.animation_data:
        arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.location = (0, 0, 0)
        pb.rotation_euler = (0, 0, 0)
    return name


def finish_action(name, start, end):
    act = arm.animation_data.action
    act.name = name
    act.use_fake_user = True
    act.frame_range = (start, end)
    return act


def stroke(frame, period, amp, extra=None, step_from=None):
    """The swim wave at one frame: each chain bone's pitch (degrees), plus `extra` added per bone."""
    t = frame / period
    out = {}
    for bone, a, ph in CHAIN:
        out[bone] = amp * a * math.sin(2 * math.pi * t - ph) + (extra or {}).get(bone, 0.0)
    return out


def ease(k0, k1, f0, f1, f):
    if f <= f0:
        return k0
    if f >= f1:
        return k1
    t = (f - f0) / (f1 - f0)
    return k0 + (k1 - k0) * t * t * (3 - 2 * t)


actions = {}
# Swim: 4 s loop (Q22 review, 6 Dec: "slightly stronger" - the stroke 1.3x, the body's heave and pitch with it)
SWIM_AMP = 1.3
new_action("Swim")
for f in range(0, 121, 5):
    for bone, p in stroke(f, 120, SWIM_AMP).items():
        key(bone, f, pitch=p)
    key("Root", f, z=0.065 * math.sin(2 * math.pi * f / 120 - 0.4), pitch=0.8 * math.sin(2 * math.pi * f / 120 - 1.0))
    for fin, ph in (("Fin_L", 0.5), ("Fin_R", 0.5)):
        key(fin, f, flap=4.0 * math.sin(2 * math.pi * f / 120 - ph))
actions["Swim"] = finish_action("Swim", 0, 120)
AK.make_cyclic(arm)
loop_bad = AK.loop_errors(arm, 0, 120)

# Surface: rise nose-up, level, breathe at 120, rest
new_action("Surface")
for f in range(0, 301, 5):
    amp = ease(0.9, 0.4, 90, 140, f)
    for bone, p in stroke(f, 150, amp).items():
        key(bone, f, pitch=p)
    z = ease(-3.2, 0.0, 0, 105, f) + (0.04 * math.sin(2 * math.pi * f / 150) if f > 105 else 0.0)
    nose = ease(-12.0, -6.0, 0, 70, f) if f < 70 else ease(-6.0, 0.0, 70, 112, f)
    key("Root", f, z=z, pitch=nose)
    for fin in ("Fin_L", "Fin_R"):
        key(fin, f, flap=ease(8.0, 2.0, 0, 110, f) * math.sin(2 * math.pi * f / 150 - 0.5))
actions["Surface"] = finish_action("Surface", 0, 300)

# Dive: round the back, head down, flukes up, slide under
new_action("Dive")
DIVE = [  # frame, root pitch (+ = nose down), root z, arch (Spine1, Spine2), tail lift (Tail1, Tail2, Flukes)
    # Q22 review (6 Dec): a rounder hump as the head goes down (the arch peaks at -10/-12, was -6/-6) and the flukes
    # lifted higher as it slides under (8/11/14, was 6/8/10): with the body's 60 deg they stand near vertical
    (0, 0.0, 0.0, (0, 0), (0, 0, 0)), (40, 8.0, -0.2, (-6, -9), (0, 0, 0)), (90, 30.0, -1.5, (-10, -12), (-3, -1, 0)),
    (140, 60.0, -6.8, (-3, -3), (8, 11, 14)), (175, 75.0, -10.0, (0, 0), (4, 6, 8)), (240, 80.0, -16.0, (0, 0), (0, 0, 0))]


def dive_at(f):
    for (f0, *a), (f1, *b) in zip(DIVE, DIVE[1:]):
        if f0 <= f <= f1:
            t = (f - f0) / (f1 - f0)
            t = t * t * (3 - 2 * t)
            lerp = lambda x, y: x + (y - x) * t
            return (lerp(a[0], b[0]), lerp(a[1], b[1]), tuple(map(lerp, a[2], b[2])), tuple(map(lerp, a[3], b[3])))
    return DIVE[-1][1:]


for f in range(0, 241, 5):
    pitch, z, (s1, s2), (t1, t2, fl) = dive_at(f)
    amp = ease(0.6, 0.15, 30, 130, f)
    extra = {"Head": -0.5 * pitch * 0.1, "Spine1": s1, "Spine2": s2, "Tail1": t1, "Tail2": t2, "Flukes": fl}
    for bone, p in stroke(f, 120, amp, extra).items():
        key(bone, f, pitch=p)
    key("Root", f, z=z, pitch=pitch)                  # Root points +Y: its far end up (+) is tail up, nose down
    for fin in ("Fin_L", "Fin_R"):
        key(fin, f, flap=ease(0.0, -18.0, 40, 140, f))   # the fins tuck in as it dives
actions["Dive"] = finish_action("Dive", 0, 240)

# ---------------------------------------------------------------- exports
for o in sc.objects:
    o.select_set(o in (arm, L0))
bpy.context.view_layer.objects.active = arm
arm.animation_data.action = None
for pb in arm.pose.bones:
    pb.location = (0, 0, 0)
    pb.rotation_euler = (0, 0, 0)
bpy.ops.export_scene.fbx(filepath=os.path.join(OUT, "whale_rig.fbx"), use_selection=True,
                         object_types={"ARMATURE", "MESH"}, apply_scale_options="FBX_SCALE_UNITS", axis_forward="Z",
                         axis_up="Y", add_leaf_bones=False, bake_anim=False, path_mode="COPY", embed_textures=True)
frames = {}
for name, act in actions.items():
    AK.assign(arm, act)
    s, e = int(act.frame_range[0]), int(act.frame_range[1])
    AK.export_fbx(os.path.join(OUT, "whale_%s.fbx" % name.lower()), arm, [L0], s, e)
    frames[name] = [s, e]
motion = {"fps": 30, "actions": frames, "loop": {"Swim": True, "Surface": False, "Dive": False},
          "events": {"Surface": {"Spout": 120}}, "spout_attachment": "ATT_Spout (on the Head bone)",
          "swim_loop_errors": loop_bad, "bones": bone_names,
          "lod_triangles": {k: sum(len(p.vertices) - 2 for p in o.data.polygons) for k, o in lods.items()},
          "units": "metres (FBX units scale); the game decides the whale's scale (board: 1.5x)",
          "in_place": "forward travel is the game's (the model's pivot moves along a path); clips hold only Root height"}
with open(os.path.join(OUT, "whale-motion.json"), "w") as fh:
    json.dump(motion, fh, indent=1)
arm.animation_data.action = None
spout = bpy.data.objects.get("ATT_Spout")
if spout:                                             # the spout point rides on the head
    mw = spout.matrix_world.copy()
    spout.parent, spout.parent_type, spout.parent_bone = arm, "BONE", "Head"
    spout.matrix_world = mw
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "ambient_whale_rigged.blend"), check_existing=False)
print("MOTION", json.dumps(motion))
