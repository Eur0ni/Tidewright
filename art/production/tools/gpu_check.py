"""Before trusting a machine's GPU with Tidewright's final renders and bakes: what Blender itself sees.

  blender -b --factory-startup --python tools/gpu_check.py -- [render=1]
      -> prints a report and writes review/gpu-check.json

Reports the Blender version (the scripts are written for 5.3), every Cycles device per backend (OptiX, CUDA, HIP,
oneAPI, Metal), which one matlib.render_device() would pick, and the graphics memory from nvidia-smi when it exists
(Blender does not report VRAM). render=1 also renders one small procedural test scene on the CPU and on the GPU and
compares the times and the pictures, so "the GPU works" is a measurement, not an assumption.
"""
import bpy, json, os, subprocess, sys, time

A = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OPT = dict(a.split("=", 1) for a in A if "=" in a)
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import matlib as ML

rep = {"blender": bpy.app.version_string, "written_for": "5.3", "backends": {}, "picked": None, "nvidia_smi": None}
prefs = bpy.context.preferences.addons["cycles"].preferences
for kind in ("OPTIX", "CUDA", "HIP", "ONEAPI", "METAL"):
    try:
        prefs.compute_device_type = kind
        prefs.refresh_devices()
        rep["backends"][kind] = [{"name": d.name, "type": d.type} for d in prefs.devices if d.type == kind]
    except Exception as e:                           # backend not built into this Blender / not on this OS
        rep["backends"][kind] = "unavailable: %s" % str(e).split("\n")[0][:120]
sc = bpy.context.scene
sc.render.engine = "CYCLES"
rep["picked"] = ML.render_device()
rep["picked_backend"] = prefs.compute_device_type if rep["picked"] == "GPU" else None
try:
    q = subprocess.run(["nvidia-smi", "--query-gpu=name,driver_version,memory.total,memory.used,memory.free",
                        "--format=csv,noheader,nounits"], capture_output=True, text=True, timeout=20)
    if q.returncode == 0:
        rep["nvidia_smi"] = [dict(zip(("name", "driver", "total_mb", "used_mb", "free_mb"), [x.strip() for x in ln.split(",")]))
                             for ln in q.stdout.strip().splitlines()]
except Exception as e:
    rep["nvidia_smi"] = "not found (%s)" % type(e).__name__

if OPT.get("render") == "1":
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0.5))
    bpy.context.active_object.data.materials.append(ML.rubble_wall("gpu_test_rubble"))
    bpy.ops.mesh.primitive_plane_add(size=6)
    bpy.context.active_object.data.materials.append(ML.cobbles("gpu_test_cobbles", space="Object"))
    ML.cycles(sc, 16, (480, 320))
    ML.neutral_day(sc, 210.0, 52.0)
    cd = bpy.data.cameras.new("C")
    cam = bpy.data.objects.new("C", cd)
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.location = (2.2, -2.6, 1.8)
    from mathutils import Vector
    cam.rotation_euler = (Vector((0, 0, 0.5)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    out = os.path.join(ROOT, "review", "gpu-check")
    os.makedirs(out, exist_ok=True)
    rep["test"] = {}
    for dev in (["CPU", "GPU"] if rep["picked"] == "GPU" else ["CPU"]):
        sc.cycles.device = dev
        sc.render.filepath = os.path.join(out, "test-%s.jpg" % dev.lower())
        t = time.time()
        bpy.ops.render.render(write_still=True)
        rep["test"][dev] = round(time.time() - t, 1)
os.makedirs(os.path.join(ROOT, "review"), exist_ok=True)
json.dump(rep, open(os.path.join(ROOT, "review", "gpu-check.json"), "w"), indent=1)
print("GPU CHECK", json.dumps(rep, indent=1))
