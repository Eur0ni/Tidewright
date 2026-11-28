// Textures made from the cut pieces: a blank card, the OWNED label alone, the Buy button without its word.
const I = require('./img');
const path = require('path');
const T = path.join(__dirname, '..', 'textures') + '/';
// blank card: the tag rows replaced by the clean parchment above them, mirrored
const buy = I.load(T + 'card-buy-raw.png');
const blank = I.crop(buy, 0, 0, buy.w, buy.h);
for (let r = 129; r <= 187; r++) for (let x = 0; x < buy.w; x++) I.set(blank, x, r, I.get(buy, x, 256 - r));
I.save(blank, T + 'card-blank.png');
// the OWNED label
const owned = I.load(T + 'card-owned-raw.png');
I.save(I.crop(owned, 17, 141, 164, 36), T + 'owned-label.png');
// Buy buttons: both ends kept, the middle a blend between them (no word)
function clean(name, out, capL, capR) {
  const src = I.load(T + name), sw = 16, o = I.create(capL + sw + (src.w - capR), src.h);
  I.paste(o, I.crop(src, 0, 0, capL, src.h), 0, 0);
  for (let k = 0; k < sw; k++) for (let y = 0; y < src.h; y++) {
    const a = I.get(src, capL, y), b = I.get(src, capR, y), t = k / (sw - 1);
    I.set(o, capL + k, y, a.map((v, q) => v + (b[q] - v) * t));
  }
  I.paste(o, I.crop(src, capR, 0, src.w - capR, src.h), capL + sw, 0);
  I.save(o, T + out);
  console.log(out, o.w, o.h);
}
clean('buy-raw.png', 'buy.png', 52, 206);
clean('buy-pressed-raw.png', 'buy-pressed.png', 52, 206);
const pv = I.create(700, 260, [60, 80, 100, 255]);
I.paste(pv, blank, 10, 10); I.paste(pv, I.load(T + 'owned-label.png'), 230, 10);
I.paste(pv, I.load(T + 'buy.png'), 230, 70); I.paste(pv, I.load(T + 'buy-pressed.png'), 230, 170);
I.save(pv, path.join(__dirname, 'pv-derive.png'));
