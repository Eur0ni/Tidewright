"""Checks for the script-driven banner wind (Q20, priority 6; dev-only prototype in banners/wind-script/).
1. The runtime formula (BannerWind.luau, from <name>_wind.json) reproduces the approved Wind_* clips bone by bone.
2. Extra drape in Calm (the review asked for "a little more"): first as a bend of the bones (X rotation, "lift"),
   which bends the cloth in its own plane and stretches it; then as a sag, each bone lowered a little more toward the
   fly end (a shear, as cloth really hangs). Which axis is down, the drop and the stretch for each amount.
3. Calm before and after the drape, from the side and the v2 preview camera (Workbench, the baked texture).
  blender -b <name>/<name>_banner_anim_v3.blend --factory-startup --python wind_script_check.py -- <name>
  -> <name>/wind_script/check.json, calm-side.png, calm-drape-side.png, calm-sheet.png, calm-drape-sheet.png
The file is not saved.
"""
import bpy, os, sys, math, json
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "roblox-brain", "tools", "blender-anim")))
import animkit as AK
NAME = sys.argv[sys.argv.index("--") + 1:][0]
OUT = os.path.join(HERE, NAME, "wind_script")
os.makedirs(OUT, exist_ok=True)
W = json.load(open(os.path.join(HERE, NAME, "export", NAME + "_wind.json")))
sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == "ARMATURE")
ban = next(o for o in sc.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers))
names = W["bones"]
assert [b.name for b in arm.data.bones] == names, [b.name for b in arm.data.bones]
FPS = W["fps"]
STRETCH_LIMIT = 2.5                                   # % (v3 kept every state under 3)


def pose(time, st, drape=0.0):
    """(lift, twist, side) per bone: the _wind.json formula, plus `drape` radians per bone growing to the fly end
    (the bend test only; the drape that is kept is the sag in sag_locs)."""
    P = W["states"][st]
    t = 2 * math.pi * time / P["loop_s"] + W["offset"]
    out = [(0.0, 0.0, 0.0)]
    for k in range(1, len(names)):
        g = 0.45 + 0.55 * k / 6
        lag = P["lag"]
        side = P["A"] * g * math.sin(t - k * lag) + P["ripple"] * P["A"] * g * (k / 6) ** 2 * math.sin(2 * t - 2 * k * lag + W["ripple_phase"])
        twist = P["T"] * g * math.sin(t - k * lag + W["twist_phase"])
        lift = P["Lf"] * g * math.sin(2 * t - k * lag + W["lift_phase"]) + drape * k / 6
        out.append((lift, twist, side))
    return out


facts = {"banner": NAME, "formula_vs_clip": {}}
for pb in arm.pose.bones:
    pb.rotation_mode = "XYZ"
# 1. the formula against the approved clips
for st, P in W["states"].items():
    act = bpy.data.actions["Wind_" + st]
    AK.assign(arm, act)
    N = int(round(P["loop_s"] * FPS))
    worst = 0.0
    for f in range(0, N + 1, max(1, N // 9)):
        sc.frame_set(f)
        for pb_name, r in zip(names, pose(f / FPS, st)):
            e = arm.pose.bones[pb_name].rotation_euler
            worst = max(worst, max(abs(e[i] - r[i]) for i in range(3)))
    facts["formula_vs_clip"][st] = {"frames": N, "max_error_rad": round(worst, 6), "ok": worst < 1e-3}
sc.frame_set(0)

# 2. drape: measured on the evaluated mesh with the clip switched off. Blender ignores the location of a connected
# bone, so the chain is disconnected for this test (nothing moves at rest; Roblox bones have no such lock)
arm.animation_data.action = None
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
for eb in arm.data.edit_bones:
    eb.use_connect = False
bpy.ops.object.mode_set(mode="OBJECT")
me = ban.data
gi = [i for i, m in enumerate(me.materials) if m and m.name.startswith("Banner_Cloth")]
cv = {v for p in me.polygons if p.material_index in gi for v in p.vertices} or set(range(len(me.vertices)))
edges = [(e.vertices[0], e.vertices[1]) for e in me.edges if e.vertices[0] in cv and e.vertices[1] in cv]
rest = [v.co.copy() for v in me.vertices]
rl = [(rest[a] - rest[b]).length for a, b in edges]
tip = min(cv, key=lambda i: rest[i].y)
L = max(rest[i].y for i in cv) - rest[tip].y


def measure(rots, locs=None):
    for i, (n, r) in enumerate(zip(names, rots)):
        arm.pose.bones[n].rotation_euler = r
        arm.pose.bones[n].location = locs[i] if locs else (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    ev = ban.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m2 = ev.to_mesh()
    co = [v.co.copy() for v in m2.vertices]
    ws = wc = 0.0
    for (a, b), l0 in zip(edges, rl):
        if l0 > 1e-6:
            q = (co[a] - co[b]).length / l0
            ws, wc = max(ws, q - 1), max(wc, 1 - q)
    z = co[tip].z
    ev.to_mesh_clear()
    return z, 100 * ws, 100 * wc


z0, _, _ = measure([(0.0, 0.0, 0.0)] * len(names))
zp, _, _ = measure([(0.0, 0.0, 0.0)] + [(0.05 * k / 6, 0.0, 0.0) for k in range(1, len(names))])
SIGN = -1.0 if zp > z0 else 1.0                       # the sign of "lift" that lowers the fly end
facts["drape_sign"] = SIGN
facts["lift_plus_moves_tip_z_m"] = round(zp - z0, 4)
P = W["states"]["Calm"]
samples = [P["loop_s"] * i / 12 for i in range(12)]
base = None
cands = []
for D in (0.0, 0.02, 0.035, 0.05, 0.065, 0.08):
    zs, wsx, wcx = [], 0.0, 0.0
    for tm in samples:
        z, s1, s2 = measure(pose(tm, "Calm", SIGN * D))
        zs.append(z)
        wsx, wcx = max(wsx, s1), max(wcx, s2)
    zm = sum(zs) / len(zs)
    base = zm if base is None else base
    cands.append({"drape_rad": D, "extra_drop_m": round(base - zm, 4), "extra_drop_of_length": round((base - zm) / L, 4),
                  "max_stretch_pct": round(wsx, 2), "max_squash_pct": round(wcx, 2)})
span = (arm.data.bones[names[-1]].head_local - arm.data.bones[names[0]].head_local).length
facts.update({"cloth_length_m": round(L, 3), "bone_span_m": round(span, 4), "bend_candidates": cands, "stretch_limit_pct": STRETCH_LIMIT})
# the sag: bone k lowered by drop * (k/6)^2 in total, as increments in each bone's own rest frame (children follow)
rest0 = [(0.0, 0.0, 0.0)] * len(names)
axis_test = {}
for ax in range(3):
    loc = [(0.0, 0.0, 0.0)] * (len(names) - 1) + [tuple(0.1 if i == ax else 0.0 for i in range(3))]
    axis_test[ax] = measure(rest0, loc)[0] - z0
AX = max(axis_test, key=lambda a: abs(axis_test[a]))
DOWN = -1.0 if axis_test[AX] > 0 else 1.0
facts["sag_axis"] = {"bone_local_axis": "XYZ"[AX], "down_sign": DOWN, "tip_dz_for_0.1": {"XYZ"[a]: round(v, 4) for a, v in axis_test.items()}}


def sag_locs(drop):
    out = []
    for k in range(len(names)):
        inc = drop * ((k / 6) ** 2 - (max(k - 1, 0) / 6) ** 2) if k > 0 else 0.0
        out.append(tuple(DOWN * inc if i == AX else 0.0 for i in range(3)))
    return out


sags = []
for frac in (0.0, 0.02, 0.03, 0.04, 0.05, 0.06):
    zs, wsx, wcx = [], 0.0, 0.0
    for tm in samples:
        z, s1, s2 = measure(pose(tm, "Calm"), sag_locs(frac * L))
        zs.append(z)
        wsx, wcx = max(wsx, s1), max(wcx, s2)
    zm = sum(zs) / len(zs)
    sags.append({"drop_of_length": frac, "drop_m": round(frac * L, 3), "extra_drop_m": round(base - zm, 4),
                 "max_stretch_pct": round(wsx, 2), "max_squash_pct": round(wcx, 2)})
ok = [c for c in sags if c["max_stretch_pct"] <= STRETCH_LIMIT and c["max_squash_pct"] <= STRETCH_LIMIT and 0 < c["drop_of_length"] <= 0.03]   # "a little": at most 3%, the same as make_data.js
pick = min(ok, key=lambda c: abs(c["drop_of_length"] - 0.045)) if ok else sags[0]   # "a little": about 4.5% of the length
facts.update({"sag_candidates": sags, "drape_pick": pick})
SAG = sag_locs(pick["drop_of_length"] * L)

# 3. Calm with the drape as a temporary action, then pictures
N = int(round(P["loop_s"] * FPS))
act = bpy.data.actions.new("Wind_CalmDrape")
AK.assign(arm, act)
for f in range(N + 1):
    for n, r, lc in zip(names, pose(f / FPS, "Calm"), SAG):
        pb = arm.pose.bones[n]
        pb.rotation_euler = r
        pb.location = lc
        pb.keyframe_insert("rotation_euler", frame=f)
        pb.keyframe_insert("location", frame=f)
AK.set_interpolation(arm, "LINEAR")
pts = [ban.matrix_world @ v.co for v in me.vertices]
lo = Vector([min(p[i] for p in pts) for i in range(3)])
hi = Vector([max(p[i] for p in pts) for i in range(3)])
c = (lo + hi) / 2
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading
sh.light, sh.color_type, sh.show_cavity, sh.show_shadows, sh.shadow_intensity = "STUDIO", "TEXTURE", True, True, 0.4
sh.show_backface_culling = False
sc.display.light_direction = (0.5, 0.3, 0.8)
sc.display.render_aa = "8"
sc.world = sc.world or bpy.data.worlds.new("W")
sc.world.color = (0.66, 0.74, 0.80)
sc.view_settings.view_transform = "Standard"
sc.render.resolution_x, sc.render.resolution_y = 960, 540
cd = bpy.data.cameras.new("C")
cam = bpy.data.objects.new("C", cd)
sc.collection.objects.link(cam)
cd.lens = 35
eye = Vector((L * 0.95, 0.35 * L, c.z + 0.55 * L))  # the v2/v3 preview camera
cam.location = eye
cam.rotation_euler = (Vector((0, c.y + 0.05 * L, c.z - 0.1 * L)) - eye).to_track_quat("-Z", "Y").to_euler()
sd = bpy.data.cameras.new("S")
sd.type, sd.ortho_scale = "ORTHO", L * 1.3
side = bpy.data.objects.new("S", sd)
sc.collection.objects.link(side)
side.location = (hi.x + 6.0, c.y, c.z - 0.1 * L)
side.rotation_euler = (math.pi / 2, 0.0, math.pi / 2)  # from +X, level: the drape shows as the fly end's height
for a, label in ((bpy.data.actions["Wind_Calm"], "calm"), (act, "calm-drape")):
    for pb in arm.pose.bones:
        pb.location = (0.0, 0.0, 0.0)
    AK.assign(arm, a)
    facts[label + "-side"] = AK.contact_sheet(os.path.join(OUT, label + "-side.png"), 0, N - N // 4, count=4, columns=4, size=400, camera=side)
    facts[label + "-sheet"] = AK.contact_sheet(os.path.join(OUT, label + "-sheet.png"), 0, N - N // 4, count=4, columns=4, size=400, camera=cam)
json.dump(facts, open(os.path.join(OUT, "check.json"), "w"), indent=1)
print("WINDCHECK", json.dumps({k: facts[k] for k in ("formula_vs_clip", "sag_axis", "drape_pick")}))
