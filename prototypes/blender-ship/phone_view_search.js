// Which phone start view shows the most islands clear of the HUD? (node phone_view_search.js)
// Same maths as render_board.py: the strategy camera (52 degrees down, vertical field of view 50), the 21 islands
// from Config/Map.luau, and the phone HUD plates from MatchHud.fit() on an 844 x 390 pt screen (scale 0.72, top bar 58).
const rad = (d) => d * Math.PI / 180;
const place = (r, deg) => [Math.round(Math.sin(rad(deg)) * r * 10) / 10, -Math.round(-Math.cos(rad(deg)) * r * 10) / 10]; // Blender x, y
const ISL = {};
for (let k = 1; k <= 6; k++) { ISL['H' + k] = place(300, (k - 1) * 60); ISL['C' + k] = place(300, (k - 1) * 60 + 30); ISL['R' + k] = place(170, (k - 1) * 60); }
for (let g = 1; g <= 3; g++) ISL['G' + g] = place(60, (g - 1) * 120 + 30);
const W = 844, H = 390, c = Math.cos(rad(52)), s = Math.sin(rad(52)), t = Math.tan(rad(25));
const HUD = { captains: [7.2, 63.8, 182.2, 284.1], clock: [268.3, 63.8, 459.8, 132.9], coin: [545.9, 63.8, 836.8, 107.7], ready: [612.9, 305.0, 836.8, 382.8] };
const PANEL = [215.4, 266.2, 604.2, 382.8];
function project(p, focus, d) {
  const rel = [p[0] - focus[0], p[1] - (focus[1] + c * d), -(s * d)];
  const depth = rel[1] * -c + rel[2] * -s;
  const x = -rel[0] / depth / (t * W / H), y = (rel[1] * -s + rel[2] * c) / depth / t;
  return [(x * 0.5 + 0.5) * W, (0.5 - y * 0.5) * H, depth];
}
function score(d, f, dx) {
  const focus = [dx, 300 * f];
  const out = { clear: [], hud: [], off: [], panel: [] };
  for (const [id, p] of Object.entries(ISL)) {
    const [px, py] = project(p, focus, d);
    if (px < 0 || px > W || py < 58 || py > H) { out.off.push(id); continue; }
    const under = Object.values(HUD).some(([x0, y0, x1, y1]) => px >= x0 && px <= x1 && py >= y0 && py <= y1);
    if (under) out.hud.push(id);
    else { out.clear.push(id); if (px >= PANEL[0] && px <= PANEL[2] && py >= PANEL[1] && py <= PANEL[3]) out.panel.push(id); }
  }
  const a = project(focus, focus, d), b = project([focus[0] + 17, focus[1]], focus, d);
  out.ship = Math.abs(b[0] - a[0]);
  return out;
}
const show = (label, d, f, dx) => { const r = score(d, f, dx); console.log(`${label}: distance ${d}, towards home ${f}, sideways ${dx} -> clear ${r.clear.length}/21, under HUD [${r.hud}], off screen [${r.off}], under the island panel when open [${r.panel}], ship ${r.ship.toFixed(1)} pt`); return r; };
show('Game today (StrategyCamera.start)', 600, 0.6, 0);
for (const d of [760, 600, 520, 440]) {
  let best = null;
  for (let f = -0.2; f <= 0.8; f += 0.02) for (let dx = -120; dx <= 120; dx += 5) {
    const r = score(d, f, dx);
    const home = r.clear.includes('H1') && r.clear.includes('R1');
    const val = r.clear.length * 100 + (home ? 50 : 0) - r.panel.length;
    if (!best || val > best.val) best = { val, f: Math.round(f * 100) / 100, dx };
  }
  show(`Best at distance ${d}`, d, best.f, best.dx);
}
