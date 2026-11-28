// Tiny RGBA image toolkit: ffmpeg does the file formats, JS does the pixels.
const { execFileSync } = require('child_process');

function probe(path) {
  const out = execFileSync('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', path]).toString().trim();
  const [w, h] = out.split(',').map(Number);
  return { w, h };
}

function load(path) {
  const { w, h } = probe(path);
  const data = execFileSync('ffmpeg', ['-v', 'error', '-i', path, '-f', 'rawvideo', '-pix_fmt', 'rgba', '-'], { maxBuffer: 1 << 30 });
  return { w, h, data: new Uint8Array(data.buffer, data.byteOffset, data.length) };
}

function save(img, path) {
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${img.w}x${img.h}`, '-i', '-', '-pix_fmt', 'rgba', path], { input: Buffer.from(img.data) });
}

function create(w, h, fill = [0, 0, 0, 0]) {
  const data = new Uint8Array(w * h * 4);
  for (let i = 0; i < w * h; i++) data.set(fill, i * 4);
  return { w, h, data };
}

function get(img, x, y) {
  x = Math.max(0, Math.min(img.w - 1, x | 0)); y = Math.max(0, Math.min(img.h - 1, y | 0));
  const i = (y * img.w + x) * 4;
  return [img.data[i], img.data[i + 1], img.data[i + 2], img.data[i + 3]];
}

function set(img, x, y, c) {
  if (x < 0 || y < 0 || x >= img.w || y >= img.h) return;
  img.data.set(c.map((v) => Math.max(0, Math.min(255, Math.round(v)))), (y * img.w + x) * 4);
}

function crop(img, x, y, w, h) {
  const out = create(w, h);
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) set(out, i, j, get(img, x + i, y + j));
  return out;
}

// paste src into dst at (x, y), alpha-blended
function paste(dst, src, x, y) {
  for (let j = 0; j < src.h; j++) for (let i = 0; i < src.w; i++) {
    const s = get(src, i, j); const a = s[3] / 255;
    if (a <= 0) continue;
    const d = get(dst, x + i, y + j);
    const da = d[3] / 255; const oa = a + da * (1 - a);
    const mix = (k) => (s[k] * a + d[k] * da * (1 - a)) / (oa || 1);
    set(dst, x + i, y + j, [mix(0), mix(1), mix(2), oa * 255]);
  }
}

// bilinear resize
function resize(img, w, h) {
  const out = create(w, h);
  for (let j = 0; j < h; j++) for (let i = 0; i < w; i++) {
    const fx = ((i + 0.5) * img.w) / w - 0.5, fy = ((j + 0.5) * img.h) / h - 0.5;
    const x0 = Math.floor(fx), y0 = Math.floor(fy), tx = fx - x0, ty = fy - y0;
    const c = [0, 0, 0, 0];
    const p = [[x0, y0, (1 - tx) * (1 - ty)], [x0 + 1, y0, tx * (1 - ty)], [x0, y0 + 1, (1 - tx) * ty], [x0 + 1, y0 + 1, tx * ty]];
    let aw = 0;
    for (const [x, y, wt] of p) { const s = get(img, x, y); const a = s[3] / 255; for (let k = 0; k < 3; k++) c[k] += s[k] * wt * a; c[3] += s[3] * wt; aw += wt * a; }
    set(out, i, j, [c[0] / (aw || 1), c[1] / (aw || 1), c[2] / (aw || 1), c[3]]);
  }
  return out;
}

module.exports = { load, save, create, get, set, crop, paste, resize, probe };

// Roblox-style 9-slice: corners keep their size (times scale), edges stretch one way, the centre both ways
function slice9(img, c, W, H, scale = 1) {
  const [x0, y0, x1, y1] = c;
  const L = x0 * scale, T = y0 * scale, R = (img.w - x1) * scale, B = (img.h - y1) * scale;
  const out = module.exports.create(W, H);
  const map = (v, total, a, b, srcA, srcB, srcTotal) => {
    if (v < a) return (v / a) * srcA;
    if (v >= total - b) return srcB + ((v - (total - b)) / b) * (srcTotal - srcB);
    return srcA + ((v - a) / Math.max(1e-6, total - a - b)) * (srcB - srcA);
  };
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const sx = map(x + 0.5, W, L, R, x0, x1, img.w), sy = map(y + 0.5, H, T, B, y0, y1, img.h);
    module.exports.set(out, x, y, module.exports.get(img, Math.floor(sx), Math.floor(sy)));
  }
  return out;
}
module.exports.slice9 = slice9;
