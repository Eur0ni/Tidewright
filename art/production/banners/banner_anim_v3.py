"""Banner wind animation prototype v3 (4 Dec, Q14): three wind states on the approved rig, checked and exported.

  blender -b <name>/<name>_banner_stageb.blend --factory-startup --python banner_anim_v3.py -- <name>
  -> <name>/<name>_banner_anim_v3.blend (actions Wind_Calm, Wind_Breeze, Wind_Fresh), <name>/anim-v3-facts.json,
     <name>/export/ (FBX for Roblox and the wind numbers for a code-driven player)

The banner geometry, cloth, baked material and 7-bone rig are the approved stage-B ones; nothing in the mesh changes.
What v3 adds:
- Three states, each one seamless loop at 30 fps (the last frame equals the first on every channel, as Roblox needs):
    Calm    in harbour, the ship moored: 3 s, the fly end swings about 11% of the cloth length, long slow waves.
    Breeze  the v2 loop (2 s, 20-25%), kept as it was reviewed.
    Fresh   under way at sea: 1.5 s, about 28%, faster, a little more flutter at the fly end and twist (the first
            try, 30% with short waves, stretched the cloth 4.8%: the waves are now longer, so neighbouring bones
            turn together).
  Each banner keeps its own wave (phase, wave length, ripple timing from its design numbers), so six ships side by
  side never move in step.
- The same checks for every state: cloth stretch and squash against the rest pose (no cloth stretches visibly; the
  limit used is 3%), the hoist must not move (the cloth stays on the staff), the fly swing, and animkit.loop_errors.
- Export, two routes (a decision for review; README):
    Animation asset: <name>_model.fbx (mesh + bones, rest pose) for the 3D importer, and one clip FBX per state
      (bones only) for the Animation Editor's import; publishing them is a Studio step for the game's owner.
    Code-driven (recommended): <name>_wind.json, the numbers of the three states; a small client script turns each
      bone by the same formula every frame (Bone.Transform), so the wind can change smoothly between states and no
      animation has to be uploaded. The bone axes after Roblox's import still have to be checked in Studio.
"""
import bpy, os, sys, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
BRAIN = os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "roblox-brain", "tools", "blender-anim"))
sys.path.insert(0, BRAIN)
import build_banners as BB
import animkit as AK

NAME = sys.argv[sys.argv.index("--") + 1]
OUT = os.path.join(HERE, NAME)
EXP = os.path.join(OUT, "export")
os.makedirs(EXP, exist_ok=True)
title, pattern, L, H, tipr, notch, amp, waves, phase, droop = BB.BANNERS[NAME]
FPS = 30
BONES = 7
# state: frames, target fly swing (share of the length), twist, lift, ripple and wave-length factors
STATES = {
    "Calm": dict(frames=90, swing=0.11, twist=0.035, lift=0.008, ripple_k=0.6, lag_k=0.85),
    "Breeze": dict(frames=60, swing=None, twist=0.05, lift=0.012, ripple_k=1.0, lag_k=1.0),      # v2 as reviewed
    "Fresh": dict(frames=45, swing=0.28, twist=0.055, lift=0.01, ripple_k=1.1, lag_k=0.8),     # long waves: less stretch
}
MAX_STRETCH = 3.0

sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == "ARMATURE")
ban = next(o for o in sc.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers))
names = [b.name for b in arm.data.bones]
assert len(names) == BONES and names[0] == "Hoist", names


def wind():
    """The banner's own wave (as banner_stageb.wind, v2)."""
    p, w = phase, waves
    return {"offset": 2 * math.pi * p, "lag": 0.70 + 0.2 * w, "ripple": 0.16 + 0.22 * p, "ripple_phase": 0.6 + 5.0 * p,
            "twist_phase": 1.2 + 3.0 * p, "lift_phase": 4.0 * p, "swing": 0.20 + 0.05 * p}


def pose(f, N, A_side, st, wv):
    """Bone rotations (lift, twist, side) at frame f of an N-frame loop: a wave travelling from hoist to fly."""
    t = 2 * math.pi * f / N + wv["offset"]
    lag = wv["lag"] * st["lag_k"]
    out = []
    for k in range(BONES):
        if k == 0:
            out.append((0.0, 0.0, 0.0))
            continue
        g = 0.45 + 0.55 * k / (BONES - 1)
        rip = wv["ripple"] * st["ripple_k"]
        side = A_side * g * math.sin(t - k * lag) + rip * A_side * g * (k / (BONES - 1)) ** 2 * math.sin(2 * t - 2 * k * lag + wv["ripple_phase"])
        twist = st["twist"] * g * math.sin(t - k * lag + wv["twist_phase"])
        lift = st["lift"] * g * math.sin(2 * t - k * lag + wv["lift_phase"])
        out.append((lift, twist, side))
    return out


def key_action(state, N, A_side, st, wv):
    act = bpy.data.actions.new("Wind_" + state)
    act.use_fake_user = True
    AK.assign(arm, act)
    for pb in arm.pose.bones:
        pb.rotation_mode = "XYZ"
    for f in range(N + 1):                           # 0..N: frame N is frame 0 again (Roblox does not blend them)
        for pb, r in zip((arm.pose.bones[n] for n in names), pose(f, N, A_side, st, wv)):
            pb.rotation_euler = r
            pb.keyframe_insert("rotation_euler", frame=f)
    AK.set_interpolation(arm, "LINEAR")              # keyed on every frame: no overshoot between keys
    return act


def measure(N):
    """Every other frame: the worst stretch and squash of a cloth edge, the hoist's movement, the fly tip's swing."""
    me = ban.data
    gi = [i for i, m in enumerate(me.materials) if m and m.name.startswith("Banner_Cloth")]
    cv = {v for p in me.polygons if p.material_index in gi for v in p.vertices}
    edges = [(e.vertices[0], e.vertices[1]) for e in me.edges if e.vertices[0] in cv and e.vertices[1] in cv]
    rest = [v.co.copy() for v in me.vertices]
    rl = [(rest[a] - rest[b]).length for a, b in edges]
    ys = [rest[i].y for i in cv]
    y0 = max(ys)
    hoist = [i for i in cv if abs(rest[i].y - y0) < 1e-4]
    tip = min(cv, key=lambda i: rest[i].y)
    ws = wc = hm = 0.0
    tips = []
    for f in range(0, N + 1, 2):
        sc.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = ban.evaluated_get(dg)
        m2 = ev.to_mesh()
        co = [v.co.copy() for v in m2.vertices]
        for (a, b), l0 in zip(edges, rl):
            if l0 > 1e-6:
                r = (co[a] - co[b]).length / l0
                ws, wc = max(ws, r - 1), max(wc, 1 - r)
        hm = max(hm, max((co[i] - rest[i]).length for i in hoist))
        tips.append(co[tip].x)
        ev.to_mesh_clear()
    sc.frame_set(0)
    return {"max_stretch_pct": round(100 * ws, 2), "max_squash_pct": round(100 * wc, 2), "hoist_max_move_m": round(hm, 5),
            "tip_swing_m": round(max(tips) - min(tips), 3), "tip_swing_of_length": round((max(tips) - min(tips)) / L, 3)}


wv = wind()
facts = {"name": title, "version": "v3", "bones": BONES, "fps": FPS, "cloth_length_m": L, "wind": {k: round(v, 3) for k, v in wv.items()},
         "triangles": sum(len(p.vertices) - 2 for p in ban.data.polygons), "states": {}}
for act in list(bpy.data.actions):
    bpy.data.actions.remove(act)
actions = {}
for state, st in STATES.items():
    N = st["frames"]
    target = st["swing"] if st["swing"] is not None else wv["swing"]
    a0 = 0.16
    act = key_action(state, N, a0, st, wv)            # calibrate: measure the swing, scale the sideways amplitude
    m = measure(N)
    A = a0 * target / max(m["tip_swing_of_length"], 1e-3)
    bpy.data.actions.remove(act)
    act = key_action(state, N, A, st, wv)
    m = measure(N)
    tries = 0
    while (m["max_stretch_pct"] > MAX_STRETCH or m["max_squash_pct"] > MAX_STRETCH) and tries < 4:
        st = dict(st, ripple_k=st["ripple_k"] * 0.85)  # over the limit: less flutter, same swing (compass rose, Breeze)
        bpy.data.actions.remove(act)
        act = key_action(state, N, A, st, wv)
        m = measure(N)
        tries += 1
    STATES[state] = st
    errs = AK.loop_errors(arm, 0, N)
    m.update({"frames": N, "loop_s": round(N / FPS, 3), "side_amplitude_rad": round(A, 4), "twist_rad": st["twist"],
              "lift_rad": st["lift"], "ripple": round(wv["ripple"] * st["ripple_k"], 3), "lag": round(wv["lag"] * st["lag_k"], 3),
              "loop_errors": len(errs), "ripple_reduced_times": tries, "stretch_ok": m["max_stretch_pct"] <= MAX_STRETCH and m["max_squash_pct"] <= MAX_STRETCH,
              "hoist_ok": m["hoist_max_move_m"] < 1e-3})
    facts["states"][state] = m
    actions[state] = act
    print("STATE", state, json.dumps(m))

# ---- export: the model once, then one clip per state (bones only)
for o in bpy.context.view_layer.objects:
    o.select_set(False)
AK.assign(arm, actions["Breeze"])
sc.frame_set(0)
model = os.path.join(EXP, "%s_model.fbx" % NAME)
AK.export_fbx(model, arm, meshes=[ban], start=0, end=STATES["Breeze"]["frames"])
clips = {}
for state, act in actions.items():
    AK.assign(arm, act)
    p = os.path.join(EXP, "%s_wind_%s.fbx" % (NAME, state.lower()))
    AK.export_fbx(p, arm, meshes=(), start=0, end=STATES[state]["frames"])
    clips[state] = os.path.basename(p)
facts["export"] = {"model": os.path.basename(model), "clips": clips,
                   "sizes_kb": {os.path.basename(f): round(os.path.getsize(os.path.join(EXP, f)) / 1024)
                                for f in [os.path.basename(model)] + list(clips.values())}}
# the numbers a code-driven player needs (per bone: rotation about the bone's own X, Y, Z in radians)
code = {"banner": NAME, "bones": names, "fps": FPS, "formula": "t = 2*pi*time/loop_s + offset; bone k>0: g = 0.45 + 0.55*k/6; "
        "side = A*g*sin(t - k*lag) + ripple*A*g*(k/6)^2*sin(2t - 2k*lag + ripple_phase); twist = T*g*sin(t - k*lag + twist_phase); "
        "lift = Lf*g*sin(2t - k*lag + lift_phase); Blender XYZ euler (lift, twist, side) in the bone's rest frame",
        "offset": round(wv["offset"], 4), "ripple_phase": round(wv["ripple_phase"], 4), "twist_phase": round(wv["twist_phase"], 4),
        "lift_phase": round(wv["lift_phase"], 4),
        "states": {s: {"loop_s": facts["states"][s]["loop_s"], "A": facts["states"][s]["side_amplitude_rad"], "T": STATES[s]["twist"],
                       "Lf": STATES[s]["lift"], "ripple": facts["states"][s]["ripple"], "lag": facts["states"][s]["lag"]} for s in STATES}}
with open(os.path.join(EXP, "%s_wind.json" % NAME), "w") as f:
    json.dump(code, f, indent=1)
with open(os.path.join(OUT, "anim-v3-facts.json"), "w") as f:
    json.dump(facts, f, indent=1)
print("FACT", json.dumps(facts))
AK.assign(arm, actions["Calm"])
sc.frame_start, sc.frame_end = 0, STATES["Calm"]["frames"]
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, "%s_banner_anim_v3.blend" % NAME), relative_remap=True)
