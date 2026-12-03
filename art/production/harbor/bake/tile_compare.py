"""Before/after look at a wall-sized repeat of baked tiles: the checker test from the Q12 review.

  blender -b --factory-startup --python bake/tile_compare.py -- out=<jpg> SET[:kmax:strength] ...
  ... -- split=1 SET ...   writes sets/<SET>/repeat5x5_q12.jpg and repeat5x5_q13.jpg instead (for the review sheet)
For each SET: left = color_src.png with the old finishing (equalize only), right = with flatten(kmax, strength)
added, both repeated 5 x 5 (about a house wall). Uses the same functions as bake_sets.py (copied: that file runs
on import).
"""
import bpy, os, sys
import numpy as np

A = sys.argv[sys.argv.index("--") + 1:]
OPT = dict(a.split("=", 1) for a in A if "=" in a)
SETS = [a for a in A if "=" not in a]
HERE = os.path.dirname(os.path.abspath(__file__))
EQ = {"DRESSED": (0.3, 0.4, 1.6), "RUBBLE": (0.35, 0.6, 2.4), "LIMEWASH": (0.35, 0.6, 2.4), "PLASTER": (0.35, 0.6, 2.4)}


def load(p):
    im = bpy.data.images.load(p)
    im.colorspace_settings.name = "sRGB"
    w, h = im.size
    a = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4)
    bpy.data.images.remove(im)
    return a


def lum(c):
    return c[..., :3].mean(axis=2).astype(np.float64)


def equalize_gain(col, sigma_px, strength):
    l = lum(col)
    h, w = l.shape
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    gk = np.exp(-2.0 * (np.pi ** 2) * (sigma_px ** 2) * (fx ** 2 + fy ** 2))
    blur = np.real(np.fft.ifft2(np.fft.fft2(l) * gk))
    return ((l.mean() / np.maximum(blur, 1e-4)) ** strength).astype(np.float32)


def flatten_gain(col, kmax, strength):
    l = lum(col)
    F = np.fft.fft2(l)
    h, w = l.shape
    ky = np.abs(np.fft.fftfreq(h) * h)[:, None]
    kx = np.abs(np.fft.fftfreq(w) * w)[None, :]
    keep = (np.maximum(kx, ky) <= kmax + 0.01) & ((kx + ky) > 0)
    low = np.real(np.fft.ifft2(np.where(keep, F, 0.0)))
    m = l.mean()
    return (m / np.maximum(m + strength * low, 1e-4)).astype(np.float32)


def gained(c, g):
    o = c.copy()
    o[..., :3] = np.clip(c[..., :3] * g[..., None], 0, 1)
    return o


rows = []
for spec in SETS:
    p = spec.split(":")
    name = p[0]
    k = int(p[1]) if len(p) > 1 else 3
    st = float(p[2]) if len(p) > 2 else 1.0
    src = load(os.path.join(HERE, "sets", name, "color_src.png"))
    T = src.shape[1]
    eq = EQ.get(name)
    g0 = equalize_gain(src, eq[0] / eq[2] * T, eq[1]) if eq else np.ones(src.shape[:2], np.float32)
    a = gained(src, g0)
    b = gained(src, g0 * flatten_gain(a, k, st))
    step = 6
    pa = np.tile(a[::step, ::step], (5, 5, 1))
    pb = np.tile(b[::step, ::step], (5, 5, 1))
    if OPT.get("split"):
        for arr, tag in ((pa, "q12"), (pb, "q13")):
            hh, ww = arr.shape[:2]
            im = bpy.data.images.new("r", ww, hh, alpha=False)
            im.colorspace_settings.name = "sRGB"
            im.pixels.foreach_set(arr.ravel())
            im.filepath_raw = os.path.join(HERE, "sets", name, "repeat5x5_%s.jpg" % tag)
            im.file_format = "JPEG"
            im.save()
            bpy.data.images.remove(im)
        continue
    gap = np.ones((pa.shape[0], 12, 4), np.float32)
    rows.append(np.concatenate([pa, gap, pb], axis=1))
    print("SET", name, "old low-pass spread / new: see tile_check;", "k", k, "strength", st)
if OPT.get("split"):
    raise SystemExit(0)
sheet = np.concatenate([np.concatenate([r, np.ones((12, r.shape[1], 4), np.float32)], axis=0) for r in rows], axis=0)
h, w = sheet.shape[:2]
img = bpy.data.images.new("cmp", w, h, alpha=False)
img.colorspace_settings.name = "sRGB"
img.pixels[:] = sheet.ravel()
img.filepath_raw = OPT["out"]
img.file_format = "JPEG"
img.save()
print("WROTE", OPT["out"], w, h)
