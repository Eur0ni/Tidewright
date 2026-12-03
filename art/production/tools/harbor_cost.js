// What a whole spawn harbor layout costs: triangles, MeshParts (one per material), texture sets and memory.
//   node tools/harbor_cost.js            (from art/production)  -> harbor/composed/harbor-cost.json + a printed table
// Inputs: harbor/composed/<A|B>/layout-facts.json (groups), the building facts (triangles by material) and the LOD files
// (harbor/<b>/<b>-lods.json). ESTIMATES, not Roblox measurements: nothing here has been imported and profiled in Roblox.
const fs = require('fs');
const path = require('path');
const H = path.join(__dirname, '..', 'harbor');
const read = p => JSON.parse(fs.readFileSync(p, 'utf8'));
const S = 5 / 1.75;

// the nine buildings both layouts place, with their positions (harbor/compose_harbor.py, the L table)
const LAYOUT = {
  A: { spawn: [5.5, 3.0], b: [['warehouse-v2', [-23.0, 10.0], -Math.PI / 2], ['tavern-v2', [-8.6, 9.0], 0], ['harbor-house', [2.3, 10.0], 0],
       ['chandler-shop-v2', [10.2, 9.3], -0.08], ['townhouse-wide', [19.4, 8.7], -0.32], ['townhouse-narrow', [-7.4, 19.4], 0],
       ['fisherman-cottage', [21.0, 18.6], -0.3], ['merchant-house-v2', [-1.8, 27.0], 0], ['lighthouse', [38.5, 13.5], 0]] },
  B: { spawn: [8.5, 1.4], b: [['warehouse-v2', [-17.6, 8.0], -Math.PI / 2], ['tavern-v2', [-6.0, 7.5], 0], ['harbor-house', [4.8, 8.4], 0],
       ['chandler-shop-v2', [12.6, 7.4], -0.25], ['townhouse-narrow', [-6.6, 16.6], 0], ['townhouse-wide', [14.5, 16.2], -0.28],
       ['fisherman-cottage', [-15.5, 17.2], 0.15], ['merchant-house-v2', [1.0, 24.6], 0], ['lighthouse', [31.0, 10.5], 0]] },
};
const APPROVED = ['harbor-house', 'townhouse-narrow', 'townhouse-wide', 'fisherman-cottage', 'lighthouse'];
const NEAR_M = 20;                  // proposal: LOD0 within 20 m (57 studs) of the spawn, LOD1 beyond
const MAP_MB = { 1024: 1024 * 1024 * 4 * 4 / 3 / 1048576, 512: 512 * 512 * 4 * 4 / 3 / 1048576 };   // RGBA + mips, upper bound
const SET_MAPS = 4;                 // SurfaceAppearance: colour, normal, roughness, metalness

function facts(name) {
  const dir = path.join(H, name);
  const f = read(path.join(dir, `${name}-facts.json`));
  const lp = path.join(dir, `${name}-lods.json`);
  const lods = fs.existsSync(lp) ? read(lp) : null;
  return { name, tris: f.triangles, mats: Object.keys(f.triangles_by_material).length, W: f.W || 6.8, D: f.D || 6.8,
           lod1: lods ? lods.lod1 : null, approved: APPROVED.includes(name) };
}
const avgRatio = (() => {           // LOD1 / LOD0 of the approved houses (not the lighthouse: it keeps almost all)
  const r = ['harbor-house', 'townhouse-narrow', 'townhouse-wide', 'fisherman-cottage'].map(facts).filter(b => b.lod1).map(b => b.lod1 / b.tris);
  return r.length ? r.reduce((a, b) => a + b, 0) / r.length : 0.66;
})();

const out = { note: 'Estimates from the Blender sources. Not measured in Roblox: no layout has been imported or profiled yet.',
              near_m: NEAR_M, lod1_ratio_used_for_unapproved: +avgRatio.toFixed(3), layouts: {} };
for (const [v, L] of Object.entries(LAYOUT)) {
  const lf = read(path.join(H, 'composed', v, 'layout-facts.json'));
  const rows = L.b.map(([name, loc, rot]) => {
    const b = facts(name);
    const cx = loc[0] + Math.cos(rot) * b.W / 2 - Math.sin(rot) * b.D / 2;
    const cy = loc[1] + Math.sin(rot) * b.W / 2 + Math.cos(rot) * b.D / 2;
    const dist = Math.hypot(cx - L.spawn[0], cy - L.spawn[1]);
    const lod1 = b.lod1 != null ? b.lod1 : Math.round(b.tris * avgRatio);
    const near = dist <= NEAR_M;
    return { name, approved: b.approved, dist_m: +dist.toFixed(1), dist_studs: Math.round(dist * S), lod0: b.tris,
             lod1, lod1_is_estimate: b.lod1 == null, used: near ? 'LOD0' : 'LOD1', tris_used: near ? b.tris : lod1, materials: b.mats };
  });
  const g = lf.triangles_by_group;
  const other = g.ground + g.quay + g.props + g.places + g.players;
  const sum = k => rows.reduce((a, r) => a + r[k], 0);
  const parts_now = sum('materials');
  out.layouts[v] = {
    buildings: rows,
    buildings_all_lod0: sum('lod0'), buildings_all_lod1: sum('lod1'), buildings_mixed: sum('tris_used'),
    ground_quay_props_places_players: other, ship_lod0: g.ship,
    whole_layout_all_lod0: sum('lod0') + other + g.ship, whole_layout_mixed: sum('tris_used') + other + g.ship,
    building_meshparts_now: parts_now,                                  // one MeshPart per material and building
    building_meshparts_with_atlases: rows.length * 6,                   // masonry, roof, painted wood, metal, glass, plants
    building_meshparts_both_lods_loaded: 2 * rows.length * 6,
  };
}
// texture sets: shared atlases (PERFORMANCE.md, step 3) against one unique set per material and building
const shared = { sets: 8, what: 'masonry x3 (bare rubble, limewash, warm stone), roof, painted wood (palettes as atlas regions), metal, glass, plants' };
const nBuild = LAYOUT.B.b.length;
const uniqueSets = LAYOUT.B.b.map(([n]) => facts(n).mats).reduce((a, b) => a + b, 0);
out.textures = {
  method: 'uncompressed upper bound, RGBA with mip maps, 4 maps per SurfaceAppearance (as PERFORMANCE.md); Roblox compresses textures, so the real figure is lower and must be measured in Studio',
  shared_atlases: { ...shared, mb_1024: +(shared.sets * SET_MAPS * MAP_MB[1024]).toFixed(0), mb_with_512_lod1_copies: +(shared.sets * SET_MAPS * (MAP_MB[1024] + MAP_MB[512])).toFixed(0) },
  unique_per_material_and_building: { sets: uniqueSets, buildings: nBuild, mb_1024: +(uniqueSets * SET_MAPS * MAP_MB[1024]).toFixed(0) },
};
fs.writeFileSync(path.join(H, 'composed', 'harbor-cost.json'), JSON.stringify(out, null, 1));
const fmt = n => n.toLocaleString('en-US');
for (const [v, r] of Object.entries(out.layouts)) {
  console.log(`\nLayout ${v} (spawn view; LOD0 within ${NEAR_M} m)`);
  for (const b of r.buildings) console.log(`  ${b.name.padEnd(18)} ${String(b.dist_m).padStart(5)} m  LOD0 ${fmt(b.lod0).padStart(6)}  LOD1 ${fmt(b.lod1).padStart(6)}${b.lod1_is_estimate ? '*' : ' '} -> ${b.used}  ${b.materials} materials`);
  console.log(`  buildings: all LOD0 ${fmt(r.buildings_all_lod0)}, mixed ${fmt(r.buildings_mixed)}, all LOD1 ${fmt(r.buildings_all_lod1)}`);
  console.log(`  whole layout incl. ship LOD0 ${fmt(r.ship_lod0)} and ground/quay/props/places ${fmt(r.ground_quay_props_places_players)}: all LOD0 ${fmt(r.whole_layout_all_lod0)}, mixed ${fmt(r.whole_layout_mixed)}`);
  console.log(`  building MeshParts: now ${r.building_meshparts_now}, with atlases ${r.building_meshparts_with_atlases} (${r.building_meshparts_both_lods_loaded} if both LODs stay loaded)`);
}
const t = out.textures;
console.log(`\nTextures (upper bound): shared ${t.shared_atlases.sets} sets ${t.shared_atlases.mb_1024} MB (${t.shared_atlases.mb_with_512_lod1_copies} MB with 512 copies); unique per material and building ${t.unique_per_material_and_building.sets} sets ${t.unique_per_material_and_building.mb_1024} MB`);
console.log('* LOD1 estimated (landmarks are still in geometry review: no LOD1 built for them)');
