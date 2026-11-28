// List the pieces on the parts sheet: everything that isn't the flat grey background, as bounding boxes (big ones only).
const I = require('./img');
const img = I.load(process.argv[2]);
const bg = I.get(img, 5, 5);
const dist = (c) => Math.hypot(c[0] - bg[0], c[1] - bg[1], c[2] - bg[2]);
const W = img.w, H = img.h;
const fg = new Uint8Array(W * H);
for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) fg[y * W + x] = dist(I.get(img, x, y)) > 18 ? 1 : 0;
const seen = new Uint8Array(W * H), boxes = [];
for (let i = 0; i < W * H; i++) {
  if (!fg[i] || seen[i]) continue;
  let x0 = W, y0 = H, x1 = 0, y1 = 0, n = 0; const st = [i]; seen[i] = 1;
  while (st.length) {
    const j = st.pop(), x = j % W, y = (j / W) | 0; n++;
    x0 = Math.min(x0, x); y0 = Math.min(y0, y); x1 = Math.max(x1, x); y1 = Math.max(y1, y);
    for (let dy = -1; dy <= 1; dy++) for (let dx = -1; dx <= 1; dx++) {
      const xx = x + dx, yy = y + dy; if (xx < 0 || yy < 0 || xx >= W || yy >= H) continue;
      const k = yy * W + xx; if (fg[k] && !seen[k]) { seen[k] = 1; st.push(k); }
    }
  }
  if (n > 1500) boxes.push([x0, y0, x1 - x0 + 1, y1 - y0 + 1, n]);
}
boxes.sort((a, b) => (Math.round(a[1] / 120) - Math.round(b[1] / 120)) || a[0] - b[0]);
console.log('bg', bg.slice(0, 3).join(','));
boxes.forEach((b, k) => console.log(k, b.join(' ')));
