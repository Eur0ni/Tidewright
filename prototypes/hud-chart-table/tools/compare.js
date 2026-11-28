// node compare.js ref.png ours.png out.png  -> each HUD part: the mockup on the left, ours on the right
const I = require('./img');
const [refP, oursP, outP, scaleArg] = process.argv.slice(2);
const ref = I.load(refP), ours = I.load(oursP);
const parts = [[0, 0, 360, 540], [550, 0, 750, 145], [1320, 0, 524, 100], [415, 670, 1000, 183], [1410, 685, 434, 168]];
const gap = 12, sc = +(scaleArg || 0.8);
const rows = parts.map(([x, y, w, h]) => [I.resize(I.crop(ref, x, y, w, h), Math.round(w * sc), Math.round(h * sc)), I.resize(I.crop(ours, x, y, w, h), Math.round(w * sc), Math.round(h * sc))]);
// two columns of rows: left column the first two parts... simple: stack rows
const W = Math.max(...rows.map(([a, b]) => a.w + b.w + 3 * gap));
const H = rows.reduce((s, [a]) => s + a.h + gap, gap);
const out = I.create(W, H, [24, 24, 24, 255]);
let y = gap;
for (const [a, b] of rows) { I.paste(out, a, gap, y); I.paste(out, b, 2 * gap + a.w, y); y += a.h + gap; }
I.save(out, outP);
console.log(outP, W, H);
