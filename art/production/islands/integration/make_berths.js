// Generates ArtBerthData.luau: the art berth (where a ship rests at its island's harbor mouth) for all 21 islands,
// by the same rule as build_board_v5.py's berth_angle (the harbor direction from the manifest, turned at most 30
// degrees to keep 25 degrees clear of every lane), plus the island centres (Map.luau's place()), ring radii and lanes.
// Checks itself against the 14 berths the manifest already has. Run: node make_berths.js
// The ship lies along the coast, as BoardView.berth does today. Where its hull would come within 1.5 studs of an
// order arrow (the reefs, next to the lane to their home), it is turned 15 degrees: the end nearer that lane swings
// out to sea and becomes the bow. Its centre stays on the manifest berth.
const fs = require('fs');
const path = require('path');
const HERE = __dirname;
const manifest = require(path.join(HERE, '..', 'board', 'board-v5-manifest.json')).islands;

const SIZE = { home: 22, great: 19, cove: 14, reef: 13 };
const place = (r, deg) => { const a = deg * Math.PI / 180; return [Math.round(Math.sin(a) * r * 10) / 10, Math.round(-Math.cos(a) * r * 10) / 10]; };
const ISL = [];
for (let k = 1; k <= 6; k++) {
  ISL.push(['H' + k, 'home', ...place(300, (k - 1) * 60)]);
  ISL.push(['C' + k, 'cove', ...place(300, (k - 1) * 60 + 30)]);
  ISL.push(['R' + k, 'reef', ...place(170, (k - 1) * 60)]);
}
for (let g = 1; g <= 3; g++) ISL.push(['G' + g, 'great', ...place(60, (g - 1) * 120 + 30)]);
const wrap = (k) => ((k - 1) % 6 + 6) % 6 + 1;
const LANES = [];
for (let k = 1; k <= 6; k++) {
  LANES.push(['H' + k, 'R' + k], ['H' + k, 'C' + k], ['H' + k, 'C' + wrap(k - 1)], ['R' + k, 'C' + k], ['R' + k, 'C' + wrap(k - 1)], ['R' + k, 'R' + wrap(k + 1)]);
}
for (let g = 1; g <= 3; g++) LANES.push(['G' + g, 'R' + (2 * g - 1)], ['G' + g, 'R' + (2 * g)], ['G' + g, 'G' + (g % 3 + 1)]);
if (ISL.length !== 21 || LANES.length !== 45) throw new Error('topology changed');

// Blender plane: x = Roblox x, y = -Roblox z (as build_board_v5)
const POS = Object.fromEntries(ISL.map(([id, , x, z]) => [id, [x, -z]]));
const KIND = Object.fromEntries(ISL.map(([id, kind]) => [id, kind]));
const laneDirs = (id) => LANES.filter(([a, b]) => a === id || b === id).map(([a, b]) => {
  const o = POS[a === id ? b : a], c = POS[id]; return Math.atan2(o[1] - c[1], o[0] - c[0]);
});
const angDiff = (t, l) => Math.abs((((t - l + Math.PI) % (2 * Math.PI)) + 2 * Math.PI) % (2 * Math.PI) - Math.PI);
function berthAngle(id, face) {
  const lns = laneDirs(id);
  const gap = (t) => Math.min(...lns.map((l) => angDiff(t, l)));
  let best = null, bestKey = null;
  for (let o = -30; o <= 30; o += 2) {                          // python: max() keeps the first of equal keys
    const t = face + o * Math.PI / 180;
    const key = [Math.round(Math.min(gap(t), 25 * Math.PI / 180) * 1000) / 1000, -Math.abs(t - face)];
    if (!bestKey || key[0] > bestKey[0] || (key[0] === bestKey[0] && key[1] > bestKey[1])) { best = t; bestKey = key; }
  }
  return [best, gap(best)];
}

const HULL = 17, HALF_BEAM = 2.5, ARROW_HALF = 0.7, GAP = 2, TILT = 15, NEAR = 1.5;
function segDist(p1, p2, q1, q2) {
  const d = (p, a, b) => { const abx = b[0] - a[0], abz = b[1] - a[1]; const t = Math.max(0, Math.min(1, ((p[0] - a[0]) * abx + (p[1] - a[1]) * abz) / (abx * abx + abz * abz))); return Math.hypot(p[0] - a[0] - t * abx, p[1] - a[1] - t * abz); };
  const cross = (o, a, b) => (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0]);
  const inter = Math.sign(cross(p1, p2, q1)) !== Math.sign(cross(p1, p2, q2)) && Math.sign(cross(q1, q2, p1)) !== Math.sign(cross(q1, q2, p2));
  return inter ? 0 : Math.min(d(p1, q1, q2), d(p2, q1, q2), d(q1, p1, p2), d(q2, p1, p2));
}
const RB = Object.fromEntries(ISL.map(([id, kind, x, z]) => [id, { x, z, ring: SIZE[kind] * 1.12 + 3.0 }]));     // Roblox
const arrowEnd = (a, b) => { const A = RB[a], B = RB[b]; const dx = B.x - A.x, dz = B.z - A.z, l = Math.hypot(dx, dz); return [A.x + dx / l * (A.ring + GAP), A.z + dz / l * (A.ring + GAP)]; };
function bow(id, bx, bz, ox, oz) {
  // the game's convention: the bow along out x up = (-oz, ox)
  let lx = -oz, lz = ox;
  const hull = (hx, hz) => [[bx - hx * HULL / 2, bz - hz * HULL / 2], [bx + hx * HULL / 2, bz + hz * HULL / 2]];
  const clear = (hx, hz) => Math.min(...LANES.map(([a, b]) => segDist(...hull(hx, hz), arrowEnd(a, b), arrowEnd(b, a)))) - HALF_BEAM - ARROW_HALF;
  if (clear(lx, lz) >= NEAR) return [lx, lz, 0, clear(lx, lz)];
  let near = 1e9, side = 1;                                        // the tangent side of the nearest lane
  for (const [a, b] of LANES) if (a === id || b === id) {
    const o = RB[a === id ? b : a], c = RB[id]; const dx = o.x - c.x, dz = o.z - c.z, l = Math.hypot(dx, dz);
    const ang = Math.acos(Math.max(-1, Math.min(1, (dx * ox + dz * oz) / l)));
    if (ang < near) { near = ang; side = Math.sign(dx * lx + dz * lz) || 1; }
  }
  const t = TILT * Math.PI / 180;
  const hx = lx * side * Math.cos(t) + ox * Math.sin(t), hz = lz * side * Math.cos(t) + oz * Math.sin(t);
  return [hx, hz, TILT, clear(hx, hz)];
}

const out = [];
let worst = 0;
for (const [id, kind, x, z] of ISL) {
  const m = manifest[id];
  const face = m.harbor_faces_deg * Math.PI / 180;
  const [b, g] = berthAngle(id, face);
  const r = SIZE[kind] * 1.12 + 3.0 + 4.6;
  const c = POS[id];
  const p = [c[0] + Math.cos(b) * r, c[1] + Math.sin(b) * r];
  const rec = {
    id, kind, x, z, ring: Math.round((SIZE[kind] * 1.12 + 3.0) * 100) / 100,
    bx: Math.round(p[0] * 100) / 100, bz: Math.round(-p[1] * 100) / 100,          // back to Roblox
    ox: Math.round(Math.cos(b) * 1e5) / 1e5, oz: Math.round(-Math.sin(b) * 1e5) / 1e5,
    gap: Math.round(g * 180 / Math.PI * 10) / 10, harbor: m.harbor_faces_deg,
  };
  const [lx, lz, tilt, clr] = bow(id, rec.bx, rec.bz, rec.ox, rec.oz);
  rec.lx = Math.round(lx * 1e5) / 1e5; rec.lz = Math.round(lz * 1e5) / 1e5; rec.tilt = tilt; rec.clear = Math.round(clr * 100) / 100;
  if (Math.abs(rec.ring - m.ring_radius) > 0.06) throw new Error(`${id}: ring ${rec.ring} vs manifest ${m.ring_radius}`);
  if (m.berth_art) {
    const d = Math.hypot(rec.bx - m.berth_art.roblox[0], rec.bz - m.berth_art.roblox[1]);
    worst = Math.max(worst, d);
    if (d > 0.02) throw new Error(`${id}: berth ${rec.bx},${rec.bz} vs manifest ${m.berth_art.roblox}`);
  }
  out.push(rec);
}

const L = [];
L.push('--!strict');
L.push('-- GENERATED by make_berths.js from ../board/board-v5-manifest.json: do not edit. The art berth of every island (a ship');
L.push('-- resting at its harbor mouth, kept 25 degrees off the lanes where it can), the island centres (Map.luau place()),');
L.push('-- the ownership ring radius (the art coast stays inside it) and the 45 lanes. Roblox studs, x and z.');
L.push('-- out = the unit direction from the island centre to its berth; look = the bow (along the coast, or turned');
L.push('-- tiltDeg out to sea where the hull would touch an order arrow).');
L.push('');
L.push('export type Island = { id: string, kind: string, x: number, z: number, ring: number, berth: { x: number, z: number }, out: { x: number, z: number }, look: { x: number, z: number }, tiltDeg: number, laneGapDeg: number }');
L.push('');
L.push('local ISLANDS: { Island } = {');
for (const r of out) {
  L.push(`\t{ id = "${r.id}", kind = "${r.kind}", x = ${r.x}, z = ${r.z}, ring = ${r.ring}, berth = { x = ${r.bx}, z = ${r.bz} }, out = { x = ${r.ox}, z = ${r.oz} }, look = { x = ${r.lx}, z = ${r.lz} }, tiltDeg = ${r.tilt}, laneGapDeg = ${r.gap} },`);
}
L.push('}');
L.push('');
L.push('local LANES: { { string } } = {');
for (const [a, b] of LANES) L.push(`\t{ "${a}", "${b}" },`);
L.push('}');
L.push('');
L.push('return { islands = ISLANDS, lanes = LANES }');
fs.writeFileSync(path.join(HERE, 'ArtBerthData.luau'), L.join('\n') + '\n');
// the same data as JSON, for draw_berths.ps1 (the review diagram); berth_game_now from the manifest for comparison
fs.writeFileSync(path.join(HERE, 'artberths.json'), JSON.stringify({ islands: out.map((r) => ({ ...r, game: (manifest[r.id].berth_game_now || {}).roblox || null })), lanes: LANES }, null, 1));
console.log(`ArtBerthData.luau: ${out.length} islands, ${LANES.length} lanes; the 14 manifest berths match within ${worst.toFixed(3)} studs`);
console.log('lane gaps (deg):', out.map((r) => r.id + ' ' + r.gap).join(', '));
console.log('turned out to sea:', out.filter((r) => r.tilt).map((r) => r.id).join(', ') || 'none');
console.log('hull to nearest arrow edge (studs):', out.map((r) => r.id + ' ' + r.clear).join(', '));
