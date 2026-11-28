// Cut the Tidewright HUD textures out of ChatGPT's style sheet (prototypes/hud-chart-table/reference).
// Run: node cut.js <repo>  -> writes prototypes/hud-chart-table/textures/*.png and previews here.
const I = require('./img');
const path = require('path');
const fs = require('fs');

const repo = process.argv[2];
const ref = path.join(repo, 'prototypes/hud-chart-table/reference/3-style-sheet-1672x941.png');
const outDir = path.join(repo, 'prototypes/hud-chart-table/textures');
fs.mkdirSync(outDir, { recursive: true });
const sheet = I.load(ref);
const out = (name, img) => { I.save(img, path.join(outDir, name)); console.log('wrote', name, `${img.w}x${img.h}`); };

const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
const clamp01 = (v) => Math.max(0, Math.min(1, v));
const smooth = (e0, e1, x) => { const t = clamp01((x - e0) / (e1 - e0)); return t * t * (3 - 2 * t); };

// ---------- 1. the wood plate (9-slice) ----------
const plate = I.crop(sheet, 63, 247, 421, 151);
out('plate.png', plate);
{
  const IN = [14, 12, 407, 143]; // inside the border
  const frame = I.crop(plate, 0, 0, plate.w, plate.h);
  const brass = (c) => c[0] > 110 && c[0] - c[2] > 55 && 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2] > 80;
  const keep = new Uint8Array(plate.w * plate.h);
  for (let y = 0; y < plate.h; y++) for (let x = 0; x < plate.w; x++) {
    const inside = x >= IN[0] && x < IN[2] && y >= IN[1] && y < IN[3];
    const corner = (x < 52 || x >= plate.w - 52) && (y < 52 || y >= plate.h - 52);
    keep[y * plate.w + x] = !inside || (corner && brass(I.get(plate, x, y))) ? 1 : 0;
  }
  // grow the kept brass by 2 px so its dark outline and shadow stay
  const grown = keep.slice();
  for (let y = 0; y < plate.h; y++) for (let x = 0; x < plate.w; x++) {
    if (keep[y * plate.w + x]) continue;
    const corner = (x < 54 || x >= plate.w - 54) && (y < 54 || y >= plate.h - 54);
    if (!corner) continue;
    for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) {
      const xx = x + dx, yy = y + dy;
      if (xx >= 0 && yy >= 0 && xx < plate.w && yy < plate.h && keep[yy * plate.w + xx]) grown[y * plate.w + x] = 1;
    }
  }
  for (let y = 0; y < plate.h; y++) for (let x = 0; x < plate.w; x++) {
    if (!grown[y * plate.w + x]) { const c = I.get(frame, x, y); I.set(frame, x, y, [c[0], c[1], c[2], 0]); }
  }
  out('plate-frame.png', frame);
  // seamless wood: the clean middle of the plate, cross-faded at the wrap both ways
  const src = I.crop(plate, 54, 16, 313, 119), ov = 36;
  const tw = src.w - ov, th = src.h - ov;
  const tile = I.create(tw, th);
  for (let y = 0; y < th; y++) for (let x = 0; x < tw; x++) {
    const px = (xx, yy) => I.get(src, xx, yy);
    const fx = x < ov ? x / ov : 1, fy = y < ov ? y / ov : 1;
    const a = px(x, y), b = px(x + tw, y), c = px(x, y + th), d = px(x + tw, y + th);
    const col = [0, 1, 2].map((k) => {
      const top = b[k] + (a[k] - b[k]) * fx, bot = d[k] + (c[k] - d[k]) * fx;
      return bot + (top - bot) * fy;
    });
    I.set(tile, x, y, [...col, 255]);
  }
  out('wood.png', tile);
}

// ---------- 2. the parchment card: inner crop + a torn, darkened edge drawn here ----------
function noise1(seed) {
  const ph = [0, 1, 2, 3, 4].map((k) => (Math.sin(seed * 12.9898 + k * 78.233) * 43758.5453) % 1);
  return (t) => 0.5 + 0.22 * Math.sin(t * 0.21 + ph[0] * 6.28) + 0.14 * Math.sin(t * 0.53 + ph[1] * 6.28)
    + 0.09 * Math.sin(t * 1.31 + ph[2] * 6.28) + 0.05 * Math.sin(t * 2.9 + ph[3] * 6.28);
}
function torn(img, depth, burn) {
  const n = [noise1(1), noise1(2), noise1(3), noise1(4)];
  const o = I.create(img.w, img.h);
  for (let y = 0; y < img.h; y++) for (let x = 0; x < img.w; x++) {
    const sides = [[x, y, 0], [img.w - 1 - x, y, 1], [y, x, 2], [img.h - 1 - y, x, 3]];
    let alpha = 1, dark = 1;
    for (const [d, t, k] of sides) {
      const j = ((Math.sin((t + 7 * k) * 91.7) * 43758.5453) % 1 + 1) % 1;
      const edge = depth * n[k](t) + (j - 0.5) * 2.2;
      alpha = Math.min(alpha, smooth(edge - 0.7, edge + 0.7, d));
      dark = Math.min(dark, 0.6 + 0.4 * smooth(edge, edge + burn, d));
    }
    const c = I.get(img, x, y);
    I.set(o, x, y, [c[0] * dark, c[1] * dark * 0.98, c[2] * dark * 0.94, 255 * alpha]);
  }
  return o;
}
out('card.png', torn(I.crop(sheet, 532, 252, 353, 137), 6, 10));

// ---------- 3. background removal for things on the beige page ----------
function keyOut(img, opts = {}) {
  // the page is warm, pale parchment with a vignette and soft shadows: classify by colour family, not one colour
  const lum = (c) => 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2];
  const sat = (c) => (Math.max(c[0], c[1], c[2]) - Math.min(c[0], c[1], c[2])) / Math.max(1, Math.max(c[0], c[1], c[2]));
  const isBg = (c) => {
    const warm = c[0] >= c[1] - 6 && c[1] >= c[2] - 6 && c[0] - c[2] >= 14 && c[0] - c[2] <= 115;
    return warm && sat(c) <= (opts.maxSat ?? 0.46) && lum(c) >= (opts.minLum ?? 95) && lum(c) <= (opts.maxLum ?? 255);
  };
  const bg = new Uint8Array(img.w * img.h);
  const stack = [];
  const push = (x, y) => { const i = y * img.w + x; if (!bg[i] && isBg(I.get(img, x, y))) { bg[i] = 1; stack.push(i); } };
  for (let x = 0; x < img.w; x++) { push(x, 0); push(x, img.h - 1); }
  for (let y = 0; y < img.h; y++) { push(0, y); push(img.w - 1, y); }
  while (stack.length) {
    const i = stack.pop(); const x = i % img.w, y = (i / img.w) | 0;
    if (x > 0) push(x - 1, y); if (x < img.w - 1) push(x + 1, y); if (y > 0) push(x, y - 1); if (y < img.h - 1) push(x, y + 1);
  }
  if (opts.holes) {
    const seen = new Uint8Array(img.w * img.h);
    for (let start = 0; start < img.w * img.h; start++) {
      if (bg[start] || seen[start] || !isBg(I.get(img, start % img.w, (start / img.w) | 0))) continue;
      const comp = [start]; seen[start] = 1;
      for (let q = 0; q < comp.length; q++) {
        const i = comp[q], x = i % img.w, y = (i / img.w) | 0;
        for (const [xx, yy] of [[x - 1, y], [x + 1, y], [x, y - 1], [x, y + 1]]) {
          if (xx < 0 || yy < 0 || xx >= img.w || yy >= img.h) continue;
          const j = yy * img.w + xx;
          if (!seen[j] && !bg[j] && isBg(I.get(img, xx, yy))) { seen[j] = 1; comp.push(j); }
        }
      }
      if (comp.length >= opts.holes) for (const i of comp) bg[i] = 1;
    }
  }
  const o = I.create(img.w, img.h);
  for (let y = 0; y < img.h; y++) for (let x = 0; x < img.w; x++) {
    const i = y * img.w + x; const c = I.get(img, x, y);
    if (bg[i]) continue;
    // the background right next to this pixel (for a soft edge without a pale fringe)
    let n = 0; const lb = [0, 0, 0];
    for (let dy = -2; dy <= 2; dy++) for (let dx = -2; dx <= 2; dx++) {
      const xx = x + dx, yy = y + dy;
      if (xx >= 0 && yy >= 0 && xx < img.w && yy < img.h && bg[yy * img.w + xx]) { const q = I.get(img, xx, yy); lb[0] += q[0]; lb[1] += q[1]; lb[2] += q[2]; n++; }
    }
    let a = 1, un = c;
    if (n > 0) {
      const m = lb.map((v) => v / n);
      a = Math.max(0.2, smooth(8, 70, dist(c, m)));
      un = [0, 1, 2].map((k) => (c[k] - (1 - a) * m[k]) / a);
    }
    I.set(o, x, y, [un[0], un[1], un[2], 255 * a]);
  }
  return trim(o);
}
function trim(img) {
  let x0 = img.w, y0 = img.h, x1 = -1, y1 = -1;
  for (let y = 0; y < img.h; y++) for (let x = 0; x < img.w; x++) if (I.get(img, x, y)[3] > 8) {
    x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y);
  }
  return I.crop(img, x0, y0, x1 - x0 + 1, y1 - y0 + 1);
}
// fit into a square cell (keeps the aspect, centred, a little padding)
function cell(img, size, pad) {
  const s = Math.min((size - 2 * pad) / img.w, (size - 2 * pad) / img.h);
  const r = I.resize(img, Math.round(img.w * s), Math.round(img.h * s));
  const c = I.create(size, size);
  I.paste(c, r, Math.round((size - r.w) / 2), Math.round((size - r.h) / 2));
  return c;
}

// ---------- 4. the wax seal, made light grey so code can tint it in the captain's colour ----------
const sealRaw = keyOut(I.crop(sheet, 926, 234, 176, 176), { t1: 34, t2: 80 });
out('seal-original.png', sealRaw);
{
  // luminance, scaled so the wax's middle tone lands near white: ImageColor3 then gives the captain's colour
  const lums = [];
  for (let y = 0; y < sealRaw.h; y++) for (let x = 0; x < sealRaw.w; x++) {
    const c = I.get(sealRaw, x, y); if (c[3] > 200) lums.push(0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2]);
  }
  lums.sort((a, b) => a - b);
  const mid = lums[Math.floor(lums.length * 0.6)];
  const g = I.create(sealRaw.w, sealRaw.h);
  for (let y = 0; y < sealRaw.h; y++) for (let x = 0; x < sealRaw.w; x++) {
    const c = I.get(sealRaw, x, y); const l = 0.3 * c[0] + 0.59 * c[1] + 0.11 * c[2];
    const v = 255 * Math.min(1, Math.pow(l / mid, 0.9) * 0.9);
    I.set(g, x, y, [v, v, v, c[3]]);
  }
  out('seal.png', cell(g, 160, 2));
}

// ---------- 5. buttons: the frame kept, the words and icon taken out (a clean strip in the middle) ----------
// [name, x, y, w, h, leftCap, strip start, strip width, right cap start]  (all relative to the crop)
const buttons = [
  ['button-wood', 59, 529, 202, 72, 26, 26, 16, 172],
  ['button-wood-pressed', 282, 532, 196, 69, 28, 28, 16, 165],
  ['button-locked', 497, 532, 193, 67, 22, 22, 16, 168],
  ['button-green', 709, 532, 191, 68, 30, 30, 16, 150],
  ['button-gold', 917, 523, 217, 77, 40, 40, 24, 175],
];
const slices = {};
for (const [name, x, y, w, h, capL, s0, sw, capR] of buttons) {
  const src = I.crop(sheet, x, y, w, h);
  const rightW = w - capR;
  const o = I.create(capL + sw + rightW, h);
  I.paste(o, I.crop(src, 0, 0, capL, h), 0, 0);
  for (let k = 0; k < sw; k++) {
    const t = sw === 1 ? 0 : k / (sw - 1);
    for (let yy = 0; yy < h; yy++) {
      const a = I.get(src, s0, yy), b = I.get(src, capR, yy);
      I.set(o, capL + k, yy, a.map((v, q) => v + (b[q] - v) * t));
    }
  }
  I.paste(o, I.crop(src, capR, 0, rightW, h), capL + sw, 0);
  out(name + '.png', o);
  slices[name] = { size: [o.w, o.h], center: [capL, 14, capL + sw, h - 14] };
}
slices.plate = { size: [plate.w, plate.h], center: [48, 48, plate.w - 48, plate.h - 48] };

// ---------- 6. icons: ten cells of 128 px on one sheet (5 x 2) ----------
const iconRects = [
  ['coin', 73, { maxSat: 0.6, minLum: 60 }], ['island', 233], ['anchor', 392, { maxSat: 0.55, minLum: 70 }], ['oars', 550], ['chain', 707, { maxSat: 0.55, minLum: 70 }],
  ['ship', 863, { maxSat: 0.46, minLum: 95, maxLum: 201 }], ['knot', 1020], ['brokenChain', 1177], ['seal', 1335], ['padlock', 1491, { maxSat: 0.6, minLum: 60, holes: 40 }],
];
const iconSheet = I.create(640, 256);
const iconIndex = {};
iconRects.forEach(([name, tx, opts], k) => {
  const raw = I.crop(sheet, tx + 9, 747, 112, 107);
  const keyed = keyOut(raw, opts || {});
  const c = cell(keyed, 128, 4);
  const cx = (k % 5) * 128, cy = Math.floor(k / 5) * 128;
  I.paste(iconSheet, c, cx, cy);
  fs.mkdirSync(path.join(outDir, 'icons'), { recursive: true });
  I.save(c, path.join(outDir, 'icons', name + '.png'));
  iconIndex[name] = [cx, cy];
});
out('icons.png', iconSheet);

fs.writeFileSync(path.join(outDir, 'slices.json'), JSON.stringify({ slices, icons: iconIndex, iconSize: 128 }, null, 1));

// ---------- previews on dark wood and on sky, to see fringes ----------
function preview(name, file, colours) {
  const img = I.load(path.join(outDir, file));
  const pv = I.create(img.w * colours.length + 10 * (colours.length + 1), img.h + 20, [40, 40, 40, 255]);
  colours.forEach((col, k) => {
    const bgc = I.create(img.w, img.h, [...col, 255]);
    I.paste(bgc, img, 0, 0);
    I.paste(pv, bgc, 10 + k * (img.w + 10), 10);
  });
  I.save(pv, path.join(__dirname, 'pv-' + name + '.png'));
}
preview('icons', 'icons.png', [[52, 30, 18], [120, 140, 160]]);
preview('seal', 'seal-original.png', [[52, 30, 18], [200, 170, 150]]);
preview('card', 'card.png', [[70, 90, 110], [30, 30, 30]]);
console.log(JSON.stringify(slices));
