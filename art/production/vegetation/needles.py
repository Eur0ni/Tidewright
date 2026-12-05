"""Needle textures for the pine prototype (4 Dec, Q12 review: "alpha-textured needle clusters").

  blender -b --factory-startup --python vegetation/needles.py

Writes vegetation/tex/ (game-ready sizes, PNG):
  needle_cards_color.png   1024 RGBA, straight alpha: a 2 x 2 atlas of needle sprays seen from above
                           (0,0) clump of tufts  (1,0) branchlet with three tufts  (0,1) one big tuft
                           (1,1) sparse branchlet with old needles (inner crown)
                           Dense brushes, see-through only at their spiky edges: at street distance a needle is far
                           thinner than a pixel, so a sparse spray dissolves into haze (first try, 4 Dec) and the
                           mipmaps a game uses far away would thin it further
  needle_cards_normal.png  1024, tangent space (OpenGL, +Y up), each needle a little rounded cylinder
  needle_cards_rough.png   1024
  needle_mass_*.png        512, tiles left-right: the opaque crown cores (v = 0 the shaded underside with hanging
                           needles, v = 1 the sunlit top with needles pointing up and out)
  needle_cards_preview.jpg the atlas over grey, for the review sheet

Drawn with numpy straight into texture space (no bake, no seams): every needle is an anti-aliased stroke that tapers to
its tip and curves a little forward, drawn back to front (darker needles behind, sunlit ones in front). Supersampled 2x.
The colour under transparent pixels is filled outward from the needles, so filtering never shows a dark or light halo.
"""
import bpy
import math
import os
import random
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "tex")
SS = 2


def hexc(h):
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (1, 3, 5)], np.float32)


class Canvas:
    """Premultiplied layers: colour, alpha, tangent-space normal xy, roughness."""

    def __init__(self, w, h, wrap_x=False, base=None, base_rough=1.0):
        self.w, self.h, self.wrap_x = w, h, wrap_x
        self.C = np.zeros((h, w, 3), np.float32)
        self.A = np.zeros((h, w), np.float32)
        self.N = np.zeros((h, w, 2), np.float32)
        self.R = np.zeros((h, w), np.float32)
        if base is not None:                               # an opaque ground (the crown-core texture)
            self.C[:] = base
            self.A[:] = 1.0
            self.R[:] = base_rough

    def stroke(self, pts, w0, w1, c0, c1, rough, flat=0.85):
        pts = np.asarray(pts, np.float32)
        pad = max(w0, w1) * 0.5 + 2.0
        x0, y0 = np.floor(pts.min(0) - pad).astype(int)
        x1, y1 = np.ceil(pts.max(0) + pad).astype(int)
        y0, y1 = max(y0, 0), min(y1, self.h)
        if not self.wrap_x:
            x0, x1 = max(x0, 0), min(x1, self.w)
        if x1 <= x0 or y1 <= y0:
            return
        ys, xs = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        px, py = xs + 0.5, ys + 0.5
        seg = pts[1:] - pts[:-1]
        slen = np.maximum(np.linalg.norm(seg, axis=1), 1e-6)
        cum = np.concatenate([[0.0], np.cumsum(slen)])
        total = cum[-1]
        best = np.full(px.shape, 1e9, np.float32)
        bt = np.zeros(px.shape, np.float32)
        bs = np.zeros(px.shape, np.float32)
        bdx = np.zeros(px.shape, np.float32)
        bdy = np.zeros(px.shape, np.float32)
        for i in range(len(seg)):
            ax, ay = pts[i]
            dx, dy = seg[i] / slen[i]
            t = np.clip((px - ax) * dx + (py - ay) * dy, 0.0, slen[i])
            qx, qy = px - (ax + dx * t), py - (ay + dy * t)
            d = np.sqrt(qx * qx + qy * qy)
            m = d < best
            best = np.where(m, d, best)
            bt = np.where(m, (cum[i] + t) / total, bt)
            bs = np.where(m, np.sign(dx * qy - dy * qx) * d, bs)
            bdx = np.where(m, dx, bdx)
            bdy = np.where(m, dy, bdy)
        half = 0.5 * (w0 + (w1 - w0) * bt)
        cov = np.clip(half - best + 0.5, 0.0, 1.0)
        cov *= np.clip((1.0 - bt) * total / 1.5 + 0.35, 0.0, 1.0)          # a soft point, not a cut end
        if not cov.any():
            return
        s = np.clip(bs / np.maximum(half, 0.5), -1.0, 1.0) * flat
        col = c0[None, None, :] + (c1 - c0)[None, None, :] * bt[..., None]
        nx, ny = -bdy * s, bdx * s
        cols = np.arange(x0, x1) % self.w if self.wrap_x else np.arange(x0, x1)
        rows = np.arange(y0, y1)
        ix = np.ix_(rows, cols)
        k = cov
        self.C[ix] = col * k[..., None] + self.C[ix] * (1 - k[..., None])
        self.A[ix] = k + self.A[ix] * (1 - k)
        self.N[ix] = np.stack([nx, ny], -1) * k[..., None] + self.N[ix] * (1 - k[..., None])
        self.R[ix] = rough * k + self.R[ix] * (1 - k)


def curve(p0, d, length, bend, n=6):
    """A gently curving polyline from p0 in direction d; bend turns it (radians over the whole length)."""
    pts = [np.array(p0, np.float32)]
    a = math.atan2(d[1], d[0])
    step = length / n
    for i in range(n):
        a += bend / n
        pts.append(pts[-1] + step * np.array([math.cos(a), math.sin(a)], np.float32))
    return np.array(pts)


def inside(pts, lo, hi):
    """Cut the stroke where it leaves the cell (so no needle crosses into the next spray)."""
    keep = [pts[0]]
    for p in pts[1:]:
        if not (lo[0] <= p[0] <= hi[0] and lo[1] <= p[1] <= hi[1]):
            break
        keep.append(p)
    return np.array(keep) if len(keep) >= 2 else None


NEEDLE = {   # (base colour, tip colour): behind, middle, sunlit front; old needles; twig
    "back": (hexc("#1d2716"), hexc("#304026")),
    "mid": (hexc("#27341d"), hexc("#475832")),
    "front": (hexc("#32422a"), hexc("#677548")),
    "old": (hexc("#5e4f33"), hexc("#86704a")),
    "twig": (hexc("#3e3226"), hexc("#5a4835")),
}


def jitter(c, rng, amt=0.12):
    return np.clip(c * rng.uniform(1 - amt, 1 + amt) + rng.uniform(-0.015, 0.015), 0, 1).astype(np.float32)


def shoot(cv, rng, lo, hi, base, ang, length, bend, n, nlen, spread, start=0.3, tip=60, old=0.0, tw=(7.0, 3.0)):
    """One shoot: a twig, needles along its outer part (denser towards the end) and a brush at the tip.
    Needles leave the twig forwards at up to `spread` degrees and curve a little further forwards; some point at the
    viewer or away (drawn shorter: foreshortened)."""
    tw_pts = inside(curve(base, (math.cos(ang), math.sin(ang)), length, bend), lo, hi)
    if tw_pts is None:
        return
    seg = np.diff(tw_pts, axis=0)
    cum = np.concatenate([[0], np.cumsum(np.linalg.norm(seg, axis=1))])
    L = cum[-1]

    def at(t):
        s = t * L
        i = min(int(np.searchsorted(cum, s, side="right")) - 1, len(seg) - 1)
        f = (s - cum[i]) / max(np.linalg.norm(seg[i]), 1e-6)
        return tw_pts[i] + seg[i] * f, math.atan2(seg[i][1], seg[i][0])

    layers = {"back": [], "mid": [], "front": []}
    for k in range(n + tip):
        if k < n:
            t = start + (1 - start) * (rng.random() ** 0.6)
            off = math.radians(rng.uniform(20, spread)) * rng.choice((-1, 1))
            ln = nlen * rng.uniform(0.75, 1.15)
        else:                                               # the tip brush: a fan round the shoot's end
            t = rng.uniform(0.9, 1.0)
            off = math.radians(rng.uniform(-spread * 0.8, spread * 0.8))
            ln = nlen * rng.uniform(0.8, 1.25)
        p, a = at(t)
        ln *= rng.choice((1.0, 1.0, 1.0, rng.uniform(0.45, 0.8)))       # foreshortened
        layer = rng.choices(("back", "mid", "front"), (0.38, 0.37, 0.25))[0]
        kind = "old" if rng.random() < old else layer
        layers[layer].append((p, a + off, ln, -0.35 * math.copysign(1, off) * rng.uniform(0.2, 1.0), kind))
    for layer in ("back", "mid"):
        for p, a, ln, b, kind in layers[layer]:
            draw_needle(cv, rng, lo, hi, p, a, ln, b, kind)
    c0, c1 = NEEDLE["twig"]
    cv.stroke(tw_pts, tw[0] * SS, tw[1] * SS, jitter(c0, rng, 0.05), jitter(c1, rng, 0.05), 0.85, flat=0.95)
    for p, a, ln, b, kind in layers["front"]:
        draw_needle(cv, rng, lo, hi, p, a, ln, b, kind)


def draw_needle(cv, rng, lo, hi, p, a, ln, b, kind):
    pts = inside(curve(p, (math.cos(a), math.sin(a)), ln, b, n=4), lo, hi)
    if pts is None:
        return
    c0, c1 = NEEDLE[kind]
    w = rng.uniform(2.6, 3.6) * SS
    cv.stroke(pts, w, w * 0.35, jitter(c0, rng), jitter(c1, rng), 0.62 if kind != "old" else 0.8)


def cell_box(cx, cy, size):
    m = 6 * SS
    return (cx * size + m, cy * size + m), ((cx + 1) * size - m, (cy + 1) * size - m)


def tuft(cv, rng, lo, hi, base, ang, length, n, nlen, spread, tw=(6.0, 3.0), old=0.0):
    """A dense pine tuft: a short shoot carrying a brush of long needles along its outer half and fanned round its
    end; hundreds of needles, so the middle is solid and only the rim is spiky."""
    shoot(cv, rng, lo, hi, base, ang, length, rng.uniform(-0.15, 0.15), n, nlen, spread, start=0.4, tip=int(n * 0.9),
          old=old, tw=tw)


def card_atlas():
    S = 512 * SS
    cv = Canvas(2 * S, 2 * S)
    up = math.pi / 2
    # (0,0) clump: five overlapping tufts on a short forked twig, filling the card (the main crown card)
    rng = random.Random(11)
    lo, hi = cell_box(0, 0, S)
    b = (lo[0] + 0.5 * S, lo[1] + 2)
    for (dx, t, a, ln) in ((-0.17, 0.3, 28, 0.36), (0.18, 0.34, -30, 0.34), (-0.08, 0.5, 12, 0.34), (0.1, 0.52, -14, 0.33), (0.0, 0.62, 0, 0.3)):
        p = (b[0] + dx * S * 0.3, b[1] + t * 0.55 * S)
        tuft(cv, rng, lo, hi, p, up + math.radians(a), ln * S, 210, 0.26 * S, 70, tw=(5.0, 2.5))
    shoot(cv, rng, lo, hi, b, up, 0.4 * S, 0.0, 40, 0.2 * S, 50, start=0.5, tip=20, tw=(7.0, 4.0))
    # (1,0) branchlet: a twig with three dense tufts (side, side, end)
    rng = random.Random(23)
    lo, hi = cell_box(1, 0, S)
    b = (lo[0] + 0.5 * S, lo[1] + 2)
    shoot(cv, rng, lo, hi, b, up - 0.04, 0.6 * S, 0.08, 60, 0.18 * S, 55, start=0.3, tip=10, tw=(7.0, 3.5))
    for (dx, t, a, ln) in ((-0.1, 0.32, 38, 0.36), (0.1, 0.45, -36, 0.36), (0.0, 0.6, -3, 0.36)):
        p = (b[0] + dx * S, b[1] + t * S)
        tuft(cv, rng, lo, hi, p, up + math.radians(a), ln * S, 220, 0.27 * S, 68, tw=(5.0, 2.5))
    # (0,1) tuft: one big dense fan (close-up edges, crown tops)
    rng = random.Random(37)
    lo, hi = cell_box(0, 1, S)
    b = (lo[0] + 0.5 * S, lo[1] + 2)
    shoot(cv, rng, lo, hi, b, up, 0.55 * S, 0.0, 340, 0.36 * S, 80, start=0.3, tip=360, tw=(8.0, 4.0))
    # (1,1) sparse: a thin branchlet, fewer needles, some old brown ones (inner crown, lower branches, gaps)
    rng = random.Random(41)
    lo, hi = cell_box(1, 1, S)
    b = (lo[0] + 0.5 * S, lo[1] + 2)
    for t, side in ((0.4, 1), (0.6, -1), (0.78, 1)):
        p = (b[0], b[1] + t * 0.85 * S)
        shoot(cv, rng, lo, hi, p, up + side * math.radians(rng.uniform(40, 55)), 0.28 * S, -side * 0.3, 40, 0.15 * S, 60,
              start=0.4, tip=30, old=0.18, tw=(4.0, 2.0))
    shoot(cv, rng, lo, hi, b, up + 0.08, 0.85 * S, -0.15, 60, 0.16 * S, 55, start=0.35, tip=50, old=0.12, tw=(6.0, 3.0))
    return cv


def mass_tile():
    """The opaque crown-core texture: a dark interior with needles all over it; hanging needles below, needles
    pointing up and out above, lighter towards the top (the sunlit side of a tuft)."""
    S = 512 * SS
    v = (np.arange(S, dtype=np.float32) / S)[:, None, None]
    base = np.broadcast_to(hexc("#22301a") * (1 - v) + hexc("#34452a") * v, (S, S, 3)).astype(np.float32)
    cv = Canvas(S, S, wrap_x=True, base=base, base_rough=0.9)
    rng = random.Random(53)
    lo, hi = (-1e9, 2.0), (1e9, S - 2.0)
    for k in range(4200):
        y = rng.random() ** 0.85 * S
        x = rng.random() * S
        f = y / S
        if f < 0.45:                                       # underside: needles hang down
            a = -math.pi / 2 + math.radians(rng.uniform(-35, 35))
        else:                                              # top: up and out
            a = math.pi / 2 + math.radians(rng.uniform(-70, 70))
        layer = rng.choices(("back", "mid", "front"), (0.35 + 0.3 * (1 - f), 0.4, 0.25 + 0.3 * f))[0]
        c0, c1 = NEEDLE[layer]
        shade = 0.85 + 0.2 * f
        pts = inside(curve((x, y), (math.cos(a), math.sin(a)), 0.13 * S * rng.uniform(0.7, 1.2),
                           rng.uniform(-0.3, 0.3), n=4), lo, hi)
        if pts is None:
            continue
        w = rng.uniform(2.2, 3.0) * SS
        cv.stroke(pts, w, w * 0.35, jitter(c0 * shade, rng), jitter(c1 * shade, rng), 0.62)
    return cv


def fill_colour(C, A):
    """Straight colour, with the colour under transparent pixels filled outward from the needles (blurred
    premultiplied colour over blurred alpha, at growing radii)."""
    h, w = A.shape
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.fftfreq(w)[None, :]
    out = np.where(A[..., None] > 1e-4, C / np.maximum(A[..., None], 1e-4), 0.0)
    have = A > 0.02
    for sig in (2.0, 6.0, 18.0, 54.0, 160.0):
        g = np.exp(-2.0 * np.pi ** 2 * sig ** 2 * (fx ** 2 + fy ** 2))
        bA = np.real(np.fft.ifft2(np.fft.fft2(A) * g))
        bC = np.stack([np.real(np.fft.ifft2(np.fft.fft2(C[..., i]) * g)) for i in range(3)], -1)
        fill = bC / np.maximum(bA[..., None], 1e-6)
        ok = (~have) & (bA > 1e-3)
        out[ok] = fill[ok]
        have = have | ok
    return np.clip(out, 0, 1).astype(np.float32)


def down(a):
    """Box-filter 2x down (the supersampling)."""
    h, w = a.shape[:2]
    return a.reshape(h // SS, SS, w // SS, SS, *a.shape[2:]).mean(axis=(1, 3))


def save(arr, name, cs, fmt="PNG", alpha=False):
    h, w = arr.shape[:2]
    if arr.ndim == 2:
        arr = np.repeat(arr[..., None], 3, axis=2)
    if arr.shape[2] == 3:
        arr = np.concatenate([arr, np.ones((h, w, 1), np.float32)], axis=2)
    img = bpy.data.images.new(name, w, h, alpha=alpha)
    img.colorspace_settings.name = cs
    if alpha:
        img.alpha_mode = "STRAIGHT"
    img.pixels.foreach_set(arr.astype(np.float32).ravel())
    img.filepath_raw = os.path.join(OUT, name)
    img.file_format = fmt
    img.save()
    bpy.data.images.remove(img)
    print("WROTE", name, w, h)


def finish(cv, prefix, alpha):
    A = down(cv.A)
    C = down(cv.C)
    N = down(cv.N)
    R = down(cv.R)
    if alpha:
        col = fill_colour(C, A)
        save(np.concatenate([col, A[..., None]], axis=2), prefix + "_color.png", "sRGB", alpha=True)
    else:
        save(np.clip(C, 0, 1), prefix + "_color.png", "sRGB")
    nxy = np.where(A[..., None] > 1e-4, N / np.maximum(A[..., None], 1e-4), 0.0)
    nz = np.sqrt(np.clip(1.0 - (nxy ** 2).sum(-1), 0.0, 1.0))
    save(np.concatenate([nxy * 0.5 + 0.5, nz[..., None] * 0.5 + 0.5], axis=2), prefix + "_normal.png", "Non-Color")
    rough = np.where(A > 1e-4, R / np.maximum(A, 1e-4), 1.0)
    save(np.clip(rough, 0, 1), prefix + "_rough.png", "Non-Color")
    return C, A


os.makedirs(OUT, exist_ok=True)
C, A = finish(card_atlas(), "needle_cards", True)
grey = np.full(C.shape, 0.62, np.float32)
save(np.clip(C + grey * (1 - A[..., None]), 0, 1), "needle_cards_preview.jpg", "sRGB", fmt="JPEG")
finish(mass_tile(), "needle_mass", False)
