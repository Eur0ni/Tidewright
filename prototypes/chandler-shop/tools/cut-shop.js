// Cut the Chandler's Ledger textures out of ChatGPT's parts sheet (flat grey background) and the item pictures out of
// the desktop picture. Run from this folder: node cut-shop.js
const I = require('./img');
const fs = require('fs');
const path = require('path');

const REF = path.join(__dirname, '..', 'reference');
const OUT = path.join(__dirname, '..', 'textures');
fs.mkdirSync(OUT, { recursive: true });
const sheet = I.load(path.join(REF, '4-parts-sheet.png'));
const desk = I.load(path.join(REF, '1-desktop.png'));
const BG = I.get(sheet, 5, 5);
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2]);
const smooth = (e0, e1, x) => { const t = Math.max(0, Math.min(1, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t); };
const save = (name, img) => { I.save(img, path.join(OUT, name)); console.log('wrote', name, `${img.w}x${img.h}`); };

// the flat grey (and any soft grey shadow on it) flood-filled from the crop's edges, soft edges un-mixed
function keyOut(img) {
  const isBg = (c) => {
    if (dist(c, BG) < 24) return true;
    const grey = Math.abs(c[0] - c[1]) < 7 && Math.abs(c[1] - c[2]) < 7;
    const l = (c[0] + c[1] + c[2]) / 3;
    return grey && l > 150 && l < BG[0] + 4; // a soft shadow on the grey
  };
  const W = img.w, H = img.h, bg = new Uint8Array(W * H), st = [];
  const push = (x, y) => { const i = y * W + x; if (!bg[i] && isBg(I.get(img, x, y))) { bg[i] = 1; st.push(i); } };
  for (let x = 0; x < W; x++) { push(x, 0); push(x, H - 1); }
  for (let y = 0; y < H; y++) { push(0, y); push(W - 1, y); }
  while (st.length) {
    const i = st.pop(), x = i % W, y = (i / W) | 0;
    if (x > 0) push(x - 1, y); if (x < W - 1) push(x + 1, y); if (y > 0) push(x, y - 1); if (y < H - 1) push(x, y + 1);
  }
  const o = I.create(W, H);
  for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
    const i = y * W + x; if (bg[i]) continue;
    const c = I.get(img, x, y);
    let near = false;
    for (let dy = -1; dy <= 1 && !near; dy++) for (let dx = -1; dx <= 1; dx++) {
      const xx = x + dx, yy = y + dy;
      if (xx >= 0 && yy >= 0 && xx < W && yy < H && bg[yy * W + xx]) { near = true; break; }
    }
    let a = 1, un = c;
    if (near) {
      a = Math.max(0.25, smooth(10, 60, dist(c, BG)));
      un = [0, 1, 2].map((k) => (c[k] - (1 - a) * BG[k]) / a);
    }
    I.set(o, x, y, [un[0], un[1], un[2], 255 * a]);
  }
  return o;
}
const piece = (x, y, w, h, m = 3) => keyOut(I.crop(sheet, x - m, y - m, w + 2 * m, h + 2 * m));

// boxes found by find-parts.js
save('book-closed.png', piece(61, 12, 237, 289));
save('book-open.png', piece(392, 12, 570, 293));
save('counter.png', piece(1033, 46, 594, 235));
const ribbons = [['ribbon-blank', 84, 359, 172, 153], ['ribbon-sails', 360, 358, 174, 157], ['ribbon-hull', 619, 359, 178, 152],
  ['ribbon-figureheads', 879, 358, 181, 154], ['ribbon-lanterns', 1146, 359, 183, 154], ['ribbon-banners', 1420, 358, 182, 154]];
for (const [n, x, y, w, h] of ribbons) save(n + '.png', piece(x, y, w, h));
const cardOwned = piece(66, 563, 201, 197);
const cardBuy = piece(348, 563, 203, 197);
save('card-owned-raw.png', cardOwned);
save('card-buy-raw.png', cardBuy);
save('card-locked.png', piece(628, 564, 204, 196));
save('seal-yours.png', piece(900, 576, 178, 180));
save('price-tag.png', piece(1151, 624, 233, 84));
save('page-corner.png', piece(1440, 592, 164, 152));
save('close.png', piece(73, 819, 89, 82));
save('buy-raw.png', piece(235, 821, 245, 80));
save('buy-pressed-raw.png', piece(530, 821, 245, 82));
const icons = [['sail', 823, 807, 113, 96], ['hull', 984, 821, 126, 73], ['figurehead', 1152, 813, 113, 91], ['lantern', 1348, 803, 67, 100], ['banner', 1496, 814, 120, 90]];
const iconSheet = I.create(640, 128);
icons.forEach(([n, x, y, w, h], k) => {
  const p = piece(x, y, w, h);
  const s = Math.min(120 / p.w, 120 / p.h);
  const r = I.resize(p, Math.round(p.w * s), Math.round(p.h * s));
  I.paste(iconSheet, r, k * 128 + Math.round((128 - r.w) / 2), Math.round((128 - r.h) / 2));
});
save('icons.png', iconSheet);

// item pictures from the desktop picture (the prototype's stand-ins; the game will show the real ship)
const pics = [['pic-crimson-big', 186, 352, 598, 288], ['pic-plain', 862, 330, 190, 135], ['pic-crimson', 1086, 330, 190, 135],
  ['pic-striped', 1310, 330, 190, 135], ['pic-night', 862, 596, 190, 135], ['pic-charter', 1088, 596, 190, 135], ['pic-gull', 1314, 596, 190, 135]];
for (const [n, x, y, w, h] of pics) save(n + '.png', I.crop(desk, x, y, w, h));
