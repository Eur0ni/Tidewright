// The board look (29 Nov 2026, Jakub: "the playing board is very one color like and bland, the sea could move, there
// could be sperm whales"). Paints the sea under the 21 islands as pictures for Roblox, from Config/Map's positions:
//   out/sea-paint.png  1024 x 1024, one pixel per stud, the bay's middle at the centre: deep teal water over the
//                      board, darker towards the edge (fading out to the plain water), turquoise shallows, sand and
//                      broken foam round every island, kelp beds, sandbars, rocks with foam (never on a sea lane).
//                      One flat part carries it, so it's drawn even when low graphics quality hides far islands.
//   out/waves-a.png    512 x 512, seamless: soft wave highlights (scrolled slowly over the water)
//   out/waves-b.png    256 x 256, seamless: fine ripples and sun glints (scrolled the other way)
// Run: node prototypes/board-look/make-sea.js
const { execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const OUT = path.join(__dirname, 'out');
fs.mkdirSync(OUT, { recursive: true });

// ---------------------------------------------------------------- the map (src/shared/Config/Map.luau)
const RADIUS = { home: 300, cove: 300, reef: 170, great: 60 };
const SIZE = { home: 22, great: 19, cove: 14, reef: 13 }; // tools/BuildWorld: an island's radius on the water
const place = (r, deg) => { const a = (deg * Math.PI) / 180; return [Math.round(Math.sin(a) * r * 10) / 10, Math.round(-Math.cos(a) * r * 10) / 10]; };
const islands = [];
for (let k = 1; k <= 6; k++) {
  islands.push({ id: `H${k}`, kind: 'home', xz: place(RADIUS.home, (k - 1) * 60) });
  islands.push({ id: `C${k}`, kind: 'cove', xz: place(RADIUS.cove, (k - 1) * 60 + 30) });
  islands.push({ id: `R${k}`, kind: 'reef', xz: place(RADIUS.reef, (k - 1) * 60) });
}
for (let g = 1; g <= 3; g++) islands.push({ id: `G${g}`, kind: 'great', xz: place(RADIUS.great, (g - 1) * 120 + 30) });
const byId = Object.fromEntries(islands.map((i) => [i.id, i]));
const wrap = (k) => ((k - 1) % 6 + 6) % 6 + 1;
const lanes = [];
for (let k = 1; k <= 6; k++) {
  lanes.push([`H${k}`, `R${k}`], [`H${k}`, `C${k}`], [`H${k}`, `C${wrap(k - 1)}`], [`R${k}`, `C${k}`], [`R${k}`, `C${wrap(k - 1)}`], [`R${k}`, `R${wrap(k + 1)}`]);
}
for (let g = 1; g <= 3; g++) lanes.push([`G${g}`, `R${2 * g - 1}`], [`G${g}`, `R${2 * g}`], [`G${g}`, `G${(g % 3) + 1}`]);

function laneDistance(x, z) {
  let best = Infinity;
  for (const [a, b] of lanes) {
    const [ax, az] = byId[a].xz, [bx, bz] = byId[b].xz;
    const dx = bx - ax, dz = bz - az;
    const t = Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / (dx * dx + dz * dz)));
    best = Math.min(best, Math.hypot(x - (ax + dx * t), z - (az + dz * t)));
  }
  return best;
}

// ---------------------------------------------------------------- noise (seamless when `period` divides the grid)
function rng(seed) { let s = seed >>> 0; return () => ((s = (s * 1664525 + 1013904223) >>> 0) / 4294967296); }
function makeNoise(seed, period) {
  const r = rng(seed);
  const grid = new Float32Array(period * period).map(() => r());
  const at = (i, j) => grid[((j % period) + period) % period * period + (((i % period) + period) % period)];
  const fade = (t) => t * t * (3 - 2 * t);
  return (x, y) => {
    const i = Math.floor(x), j = Math.floor(y), fx = fade(x - i), fy = fade(y - j);
    const a = at(i, j) + (at(i + 1, j) - at(i, j)) * fx;
    const b = at(i, j + 1) + (at(i + 1, j + 1) - at(i, j + 1)) * fx;
    return a + (b - a) * fy;
  };
}
function fbm(noises, x, y, scale) {
  let v = 0, amp = 0.5, total = 0;
  noises.forEach((n, o) => { v += n(x * scale * 2 ** o, y * scale * 2 ** o) * amp; total += amp; amp *= 0.5; });
  return v / total;
}

const smooth = (e0, e1, x) => { const t = Math.max(0, Math.min(1, (x - e0) / (e1 - e0))); return t * t * (3 - 2 * t); };
const hex = (h) => [parseInt(h.slice(0, 2), 16), parseInt(h.slice(2, 4), 16), parseInt(h.slice(4, 6), 16)];

// An RGBA canvas painted in layers ("over" blending, straight alpha).
function canvas(w, h) { return { w, h, c: new Float32Array(w * h * 3), a: new Float32Array(w * h) }; }
function over(cv, i, rgb, alpha) {
  if (alpha <= 0) return;
  const a0 = cv.a[i], a = alpha + a0 * (1 - alpha);
  for (let k = 0; k < 3; k++) cv.c[i * 3 + k] = (rgb[k] * alpha + cv.c[i * 3 + k] * a0 * (1 - alpha)) / (a || 1);
  cv.a[i] = a;
}
function save(cv, file) {
  const buf = Buffer.alloc(cv.w * cv.h * 4);
  for (let i = 0; i < cv.w * cv.h; i++) {
    for (let k = 0; k < 3; k++) buf[i * 4 + k] = Math.max(0, Math.min(255, Math.round(cv.c[i * 3 + k])));
    buf[i * 4 + 3] = Math.max(0, Math.min(255, Math.round(cv.a[i] * 255)));
  }
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${cv.w}x${cv.h}`, '-i', '-', '-pix_fmt', 'rgba', path.join(OUT, file)], { input: buf });
  console.log(file);
}

// ---------------------------------------------------------------- the sea paint
const N = 1024; // px = studs; pixel (i, j) is at world x = i - 512, z = j - 512 (the picture's top edge at -Z)
const DEEP = hex('1F5560'), MID = hex('2A6E73'), SHALLOW = hex('45A3A0'), SAND = hex('C6B78C'), FOAM = hex('EEF2EE');
const KELP = hex('2C4A2E'), BAR = hex('86BDA8'), ROCK = hex('3A3F42'), AQUA = hex('7CC8B8'), DEEP_LIGHT = hex('2B6670'), DEEP_DARK = hex('183F4A');
const n1 = [0, 1, 2, 3].map((o) => makeNoise(11 + o, 256));
const n2 = [0, 1, 2].map((o) => makeNoise(41 + o, 256));
const sea = canvas(N, N);

// kelp beds and sandbars: blobs placed in open water, away from lanes and islands (seeded, a little irregular)
const R = rng(29);
const blobs = [];
function openSpot(minR, maxR, clearLane, clearIsland) {
  for (let tries = 0; tries < 400; tries++) {
    const a = R() * Math.PI * 2, r = minR + R() * (maxR - minR);
    const x = Math.sin(a) * r, z = -Math.cos(a) * r;
    if (laneDistance(x, z) < clearLane) continue;
    if (islands.some((is) => Math.hypot(x - is.xz[0], z - is.xz[1]) < SIZE[is.kind] + clearIsland)) continue;
    return [x, z];
  }
  return null;
}
for (let k = 0; k < 9; k++) { const s = openSpot(90, 360, 30, 34); if (s) blobs.push({ kind: 'kelp', x: s[0], z: s[1], rx: 30 + R() * 22, rz: 14 + R() * 10, rot: R() * Math.PI }); }
for (let k = 0; k < 5; k++) { const s = openSpot(200, 400, 24, 34); if (s) blobs.push({ kind: 'bar', x: s[0], z: s[1], rx: 26 + R() * 16, rz: 6 + R() * 4, rot: R() * Math.PI }); }
const rocks = [];
for (let k = 0; k < 16; k++) { const s = openSpot(80, 390, 16, 22); if (s) rocks.push({ x: s[0], z: s[1], r: 1.5 + R() * 2.5 }); }
// the wreck lies on the first sandbar (BoardLook.luau puts its hull there)
const wreck = blobs.find((b) => b.kind === 'bar');

for (let j = 0; j < N; j++) {
  for (let i = 0; i < N; i++) {
    // Roblox lays a decal on a part's Top face turned half round from the file (seen in a playtest: the great ports'
    // sand sat mirrored), so the picture's left column is +X and its top row +Z.
    const x = N / 2 - 0.5 - i, z = N / 2 - 0.5 - j, idx = j * N + i;
    const r = Math.hypot(x, z);
    const wobble = fbm(n1, x, z, 1 / 64);
    // the board's water: deep teal, fading out into the plain (darker) water beyond the ring of harbors
    over(sea, idx, DEEP, 1 - smooth(360, 505, r + (wobble - 0.5) * 60));
    // slow patches of lighter and darker water, as cloud shadows and currents
    const patch = fbm(n1, x + 300, z - 200, 1 / 140);
    over(sea, idx, DEEP_LIGHT, 0.5 * smooth(0.55, 0.75, patch) * (1 - smooth(340, 470, r)));
    over(sea, idx, DEEP_DARK, 0.45 * (1 - smooth(0.25, 0.45, patch)) * (1 - smooth(340, 470, r)));
    // a lighter band of mid-depth water round each island, then shallows, sand and foam at the shore
    for (const is of islands) {
      const d = Math.hypot(x - is.xz[0], z - is.xz[1]) - SIZE[is.kind];
      if (d > 90) continue;
      const edge = (fbm(n2, x, z, 1 / 18) - 0.5) * 10 + (fbm(n1, x, z, 1 / 40) - 0.5) * 22; // a ragged shoreline
      over(sea, idx, MID, 0.55 * (1 - smooth(10, 85, d + edge * 2)));
      over(sea, idx, SHALLOW, 0.9 * (1 - smooth(2, 28 + (is.kind === 'home' ? 8 : 0), d + edge)));
      over(sea, idx, AQUA, 0.8 * (1 - smooth(0, 9, d + edge * 0.6)));
      over(sea, idx, SAND, 0.95 * (1 - smooth(-1, 5, d + edge * 0.5)));
      const foam = Math.exp(-(((d + edge * 0.4 - 3.5) / 1.4) ** 2)) * smooth(0.35, 0.65, fbm(n2, x * 3, z * 3, 1 / 10));
      over(sea, idx, FOAM, 0.75 * foam);
    }
    for (const b of blobs) {
      const dx = x - b.x, dz = z - b.z, c = Math.cos(b.rot), s = Math.sin(b.rot);
      const u = (dx * c + dz * s) / b.rx, v = (-dx * s + dz * c) / b.rz;
      const e = Math.hypot(u, v);
      if (e > 1.6) continue;
      const grain = fbm(n1, x, z, b.kind === 'kelp' ? 1 / 5 : 1 / 14);
      if (b.kind === 'kelp') over(sea, idx, KELP, 0.7 * (1 - smooth(0.5, 1.3, e + (fbm(n2, x, z, 1 / 20) - 0.5))) * smooth(0.36, 0.52, fbm(n1, x, z, 1 / 7)));
      else over(sea, idx, BAR, 0.7 * (1 - smooth(0.45, 1.3, e + (grain - 0.5) * 0.6)));
    }
    for (const rk of rocks) {
      const d = Math.hypot(x - rk.x, z - rk.z);
      if (d > rk.r + 8) continue;
      over(sea, idx, SHALLOW, 0.5 * (1 - smooth(rk.r, rk.r + 7, d)));
      over(sea, idx, FOAM, 0.6 * Math.exp(-(((d - rk.r - 1.2) / 1.0) ** 2)));
      over(sea, idx, ROCK, d < rk.r ? 0.95 : 0);
    }
  }
}
save(sea, 'sea-paint.png');
fs.writeFileSync(path.join(OUT, 'sea-features.json'), JSON.stringify({ rocks, wreck, blobs }, null, 1));
// open water where whales surface (far from lanes and islands), for tools/Prototypes/BoardLook.luau
const whaleSpots = [];
for (let k = 0; k < 40 && whaleSpots.length < 6; k++) { const sp = openSpot(110, 340, 34, 48); if (sp && whaleSpots.every(([x, z]) => Math.hypot(x - sp[0], z - sp[1]) > 90)) whaleSpots.push(sp); }
const f1 = (v) => (Math.round(v * 10) / 10).toString();
const lua = [
  '--!strict',
  "-- Made by prototypes/board-look/make-sea.js (with out/sea-paint.png): don't edit by hand, run it again.",
  "-- Where the painted rocks, the wreck's sandbar and open water for whales are, in studs round the bay's middle.",
  '',
  'return {',
  '\trocks = {',
  ...rocks.map((r) => `\t\t{ x = ${f1(r.x)}, z = ${f1(r.z)}, r = ${f1(r.r)} },`),
  '\t},',
  `\twreck = { x = ${f1(wreck.x)}, z = ${f1(wreck.z)}, yaw = ${f1((-wreck.rot * 180) / Math.PI)} },`,
  '\twhales = {',
  ...whaleSpots.map(([x, z]) => `\t\t{ x = ${f1(x)}, z = ${f1(z)} },`),
  '\t},',
  '}',
  '',
];
fs.writeFileSync(path.join(__dirname, '..', '..', 'tools', 'Prototypes', 'BoardLookData.luau'), lua.join('\n'));
console.log('BoardLookData.luau', whaleSpots.length, 'whale spots');

// ---------------------------------------------------------------- the moving waves (seamless tiles)
// Thin wave crests: `lines` wavy lines across the tile, bent by noise and broken into dashes. Every term repeats exactly
// once per tile (whole numbers of lines, noise with the tile's period), so the tiles join without a seam.
function waves(file, size, period, lines, alphaMax, seed, glints) {
  const cv = canvas(size, size);
  const bend = [0, 1, 2].map((o) => makeNoise(seed + o, period * 2 ** o));
  const dash = [0, 1].map((o) => makeNoise(seed + 10 + o, period * 2 * 2 ** o));
  for (let j = 0; j < size; j++) for (let i = 0; i < size; i++) {
    const u = (i / size) * period, v = j / size;
    const phase = v * lines + 1.2 * fbm(bend, u, v * period, 1);
    const s = 0.5 + 0.5 * Math.sin(2 * Math.PI * phase);
    const crest = smooth(0.9, 0.99, s) * smooth(0.45, 0.7, fbm(dash, u * 2, v * period * 2, 1));
    let a = alphaMax * crest;
    if (glints) {
      const g = makeGlint(i, j, size, seed);
      a = Math.max(a, g);
    }
    over(cv, j * size + i, [245, 250, 252], a);
  }
  save(cv, file);
}
const glintCache = {};
function makeGlint(i, j, size, seed) {
  const key = `${size}:${seed}`;
  if (!glintCache[key]) {
    const r = rng(seed * 7), pts = [];
    for (let k = 0; k < 90; k++) pts.push([r() * size, r() * size, 0.6 + r() * 1.6]);
    glintCache[key] = pts;
  }
  let a = 0;
  for (const [px, py, s] of glintCache[key]) {
    let dx = Math.abs(i - px), dy = Math.abs(j - py);
    dx = Math.min(dx, size - dx); dy = Math.min(dy, size - dy);
    a = Math.max(a, 0.55 * Math.exp(-((dx / (s * 1.8)) ** 2 + (dy / s) ** 2)));
  }
  return a;
}
waves('waves-a.png', 512, 4, 6, 0.35, 101, false);
waves('waves-b.png', 256, 4, 9, 0.18, 202, true);
