"""Measure why a baked tile shows its repeat: broad brightness drift across the tile vs a line at the seam.

  blender -b --factory-startup --python bake/tile_check.py -- <SET> [file=color.png]
Prints 8 x 8 block means of the low-passed luminance (a drift shows as a gradient or a bright/dark corner), the
luminance step across the wrap (left column vs right column, top row vs bottom row) against the step between
neighbouring columns inside the tile, and the overall spread.
"""
import bpy, os, sys
import numpy as np

A = sys.argv[sys.argv.index("--") + 1:]
SET = A[0]
OPT = dict(a.split("=", 1) for a in A[1:] if "=" in a)
HERE = os.path.dirname(os.path.abspath(__file__))
path = os.path.join(HERE, "sets", SET, OPT.get("file", "color.png"))
img = bpy.data.images.load(path)
w, h = img.size
px = np.array(img.pixels[:], dtype=np.float32).reshape(h, w, 4)
lum = px[..., :3].mean(axis=2).astype(np.float64)
fy = np.fft.fftfreq(h)[:, None]
fx = np.fft.fftfreq(w)[None, :]
sig = w / 12.0
low = np.real(np.fft.ifft2(np.fft.fft2(lum) * np.exp(-2.0 * np.pi ** 2 * sig ** 2 * (fx ** 2 + fy ** 2))))
blocks = low.reshape(8, h // 8, 8, w // 8).mean(axis=(1, 3))
print("TILE", SET, w, h, "mean %.3f" % lum.mean(), "low-pass spread (max-min) %.3f" % (low.max() - low.min()))
for r in blocks[::-1]:
    print("  " + " ".join("%.3f" % v for v in r))
cols = lum.mean(axis=0)
rows = lum.mean(axis=1)
inner_c = np.abs(np.diff(cols)).mean()
inner_r = np.abs(np.diff(rows)).mean()
print("WRAP step: columns %.4f (inner mean %.4f), rows %.4f (inner mean %.4f)" % (abs(cols[0] - cols[-1]), inner_c, abs(rows[0] - rows[-1]), inner_r))
band = 24
edge = np.concatenate([lum[:band].ravel(), lum[-band:].ravel(), lum[:, :band].ravel(), lum[:, -band:].ravel()]).mean()
centre = lum[h // 4: 3 * h // 4, w // 4: 3 * w // 4].mean()
print("EDGE band mean %.4f vs centre %.4f" % (edge, centre))
