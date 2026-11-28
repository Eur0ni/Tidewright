// plate-tall.png: the seamless wood under the see-through frame, baked into one tall 9-slice picture
const I = require('./img');
const T = 'C:/Users/jakub/Documents/RobloxGames/Tidewright/prototypes/hud-chart-table/textures/';
const wood = I.load(T + 'wood.png'), frame = I.load(T + 'plate-frame.png');
const W = 421, H = 420;
const out = I.create(W, H);
for (let y = 0; y < H; y++) for (let x = 0; x < W; x++) {
  const inside = x >= 6 && x < W - 6 && y >= 5 && y < H - 5;
  if (inside) I.set(out, x, y, I.get(wood, x % wood.w, y % wood.h));
}
I.paste(out, I.slice9(frame, [48, 48, 373, 103], W, H, 1), 0, 0);
I.save(out, T + 'plate-tall.png');
const meta = require(T + 'slices.json');
meta.slices['plate-tall'] = { size: [W, H], center: [48, 48, W - 48, H - 48] };
require('fs').writeFileSync(T + 'slices.json', JSON.stringify(meta, null, 1));
console.log('ok');
