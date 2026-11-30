// The Ledger's item pictures (29 Nov 2026): one painting per item from Jakub's ChatGPT art pack
// (art/TIDEWRIGHT_Art_Pack, not in Git: 182 MB). Each painting is 1774 x 887 with a torn parchment edge; this cuts the
// edge off, crops to the big preview's shape (500 x 245 on the left page) and saves 1000 x 490 JPGs in textures/items/.
// The cards on the right page show a part of the same picture (ChandlerShop.luau, `focus`), so one upload per item.
// Crimson Canvas keeps its old picture (the template ChatGPT copied; there's no bigger one).
// Run: node prototypes/chandler-shop/tools/cut-items.js
const { execFileSync } = require('child_process');
const fs = require('fs');
const path = require('path');

const REPO = path.resolve(__dirname, '..', '..', '..');
const PACK = path.join(REPO, 'art', 'TIDEWRIGHT_Art_Pack');
const OUT = path.join(__dirname, '..', 'textures', 'items');

const ITEMS = [
  ['sails-plain', '03_Sails/Ship_Previews/plain_canvas_ship.png'],
  ['sails-striped', '03_Sails/Ship_Previews/striped_storm_ship.png'],
  ['sails-night', '03_Sails/Ship_Previews/night_sails_ship.png'],
  ['sails-charter', '03_Sails/Ship_Previews/charter_sails_ship.png'],
  ['sails-gull', '03_Sails/Ship_Previews/gull_sails_ship.png'],
  ['hull-tarred', '04_Hulls/Ship_Previews/tarred_oak_hull_ship.png'],
  ['hull-white', '04_Hulls/Ship_Previews/whitewashed_hull_ship.png'],
  ['hull-green', '04_Hulls/Ship_Previews/harbor_green_hull_ship.png'],
  ['hull-copper', '04_Hulls/Ship_Previews/copper_bottom_hull_ship.png'],
  ['hull-blue', '04_Hulls/Ship_Previews/blue_and_brass_hull_ship.png'],
  ['hull-ember', '04_Hulls/Ship_Previews/ember_black_hull_ship.png'],
  ['fig-plain', '05_Figureheads/Ship_Previews/plain_bow_ship.png'],
  ['fig-gull', '05_Figureheads/Ship_Previews/gull_ship.png'],
  ['fig-serpent', '05_Figureheads/Ship_Previews/sea_serpent_ship.png'],
  ['fig-whale', '05_Figureheads/Ship_Previews/whale_ship.png'],
  ['fig-lady', '05_Figureheads/Ship_Previews/lady_of_the_lantern_ship.png'],
  ['fig-kraken', '05_Figureheads/Ship_Previews/kraken_ship.png'],
  ['lantern-brass', '06_Lanterns/Ship_Previews/brass_lantern_ship.png'],
  ['lantern-green', '06_Lanterns/Ship_Previews/sea_green_lantern_ship.png'],
  ['lantern-red', '06_Lanterns/Ship_Previews/harbor_red_lantern_ship.png'],
  ['lantern-moon', '06_Lanterns/Ship_Previews/moonlight_lantern_ship.png'],
  ['lantern-twin', '06_Lanterns/Ship_Previews/twin_lanterns_ship.png'],
  ['lantern-storm', '06_Lanterns/Ship_Previews/storm_lantern_ship.png'],
  ['banner-plain', '07_Banners/Ship_Previews/plain_pennant_ship.png'],
  ['banner-gull', '07_Banners/Ship_Previews/gull_wave_banner_ship.png'],
  ['banner-anchor', '07_Banners/Ship_Previews/anchor_banner_ship.png'],
  ['banner-compass', '07_Banners/Ship_Previews/compass_banner_ship.png'],
  ['banner-oars', '07_Banners/Ship_Previews/crossed_oars_banner_ship.png'],
  ['banner-lighthouse', '07_Banners/Ship_Previews/lighthouse_banner_ship.png'],
];

const EDGE = 36; // the torn parchment border, in source pixels
const W = 1000, H = 490; // the preview's shape (500 x 245), at twice the size

fs.mkdirSync(OUT, { recursive: true });
for (const [id, rel] of ITEMS) {
  const src = path.join(PACK, rel);
  const [sw, sh] = execFileSync('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height', '-of', 'csv=p=0', src])
    .toString().trim().split(',').map(Number);
  const ih = sh - 2 * EDGE;
  const iw = Math.round((ih * W) / H);
  const x = Math.round((sw - iw) / 2);
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', src, '-vf', `crop=${iw}:${ih}:${x}:${EDGE},scale=${W}:${H}:flags=lanczos`, '-q:v', '2', path.join(OUT, `${id}.jpg`)]);
  console.log(id);
}
