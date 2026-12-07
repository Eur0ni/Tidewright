// Q26: writes tools/IslandCloseupData.luau from the Blender facts (closeup/islands/<ID>-facts.json: where each approved
// building goes, its colourway) and the export reports (roblox_export/closeup/<ID>.json: the new meshes and their
// Import 3D centres). Every island that has both is written.
//   node art/production/islands/closeup/closeup_data.js
const fs = require("fs");
const path = require("path");
const HERE = __dirname;
const ROOT = path.resolve(HERE, "..", "..", "..", "..");
const EXP = path.join(ROOT, "art", "production", "roblox_export", "closeup");
const ORDER = ["H1", "H2", "H3", "H4", "H5", "H6", "G1", "G2", "G3", "C1", "C2", "C3", "C4", "C5", "C6", "R1", "R2", "R3", "R4", "R5", "R6"];
const v3 = (a) => `Vector3.new(${a.map((x) => +x.toFixed(4)).join(", ")})`;
let out = `--!strict
-- Made by art/production/islands/closeup/closeup_data.js from closeup/islands/<ID>-facts.json and the export reports: do
-- not edit by hand. The Q26 close-inspection islands (development only): per island, where each approved harbor
-- building stands (its LOD1 mesh-box centre in world studs, yaw about Y in radians, scale times the true-scale
-- building in tools/HarborV2Art, colourway: IslandCloseup.PALETTES) and the new Blender meshes
-- (assets/BoardCloseup/<id>Ground.rbxm, their centres). Used by tools/IslandCloseup.luau.

export type Building = { building: string, centre: Vector3, yaw: number, scale: number, variant: number }
export type Ground = { name: string, centre: Vector3, triangles: number }
export type Fort = { kind: string, at: Vector3, yaw: number, skirt: string, skirtCentre: Vector3 } -- Q28 close-up fort
export type FortKind = { body: string, flag: string, bodyCentre: Vector3, flagCentre: Vector3, pole: Vector3, triangles: number }
export type Spot = { kind: string, at: Vector3, dir: Vector3, root: Vector3? } -- Q28: where harbor folk and birds can be
export type Island = { kind: string, buildings: { Building }, ground: { Ground }, triangles: { [string]: number }, life: { Spot }?, fort: Fort? }

local Data = {}

Data.ISLANDS = {
`;
const FP = path.join(EXP, "forts.json");
const FORTS = fs.existsSync(FP) ? JSON.parse(fs.readFileSync(FP, "utf8")) : { kinds: {}, islands: {} };
let n = 0;
const missing = [];
for (const id of ORDER) {
  const fp = path.join(HERE, "islands", id + "-facts.json");
  const rp = path.join(EXP, id + ".json");
  if (!fs.existsSync(fp) || !fs.existsSync(rp)) {
    missing.push(id);
    continue;
  }
  const facts = JSON.parse(fs.readFileSync(fp, "utf8"));
  const rep = JSON.parse(fs.readFileSync(rp, "utf8"));
  const ground = rep.meshes.reduce((s, m) => s + m.triangles, 0);
  const total = ground + facts.triangles.buildings;
  out += `\t${id} = {\n\t\tkind = "${facts.kind}",\n\t\tbuildings = {\n`;
  for (const b of facts.buildings) {
    out += `\t\t\t{ building = "${b.building}", centre = ${v3(b.roblox_centre)}, yaw = ${b.roblox_yaw}, scale = ${b.roblox_scale}, variant = ${b.variant || 0} }, -- plot ${b.plot} (${b.kind})\n`;
  }
  out += `\t\t},\n\t\tground = {\n`;
  for (const m of rep.meshes) {
    out += `\t\t\t{ name = "${m.name}", centre = ${v3(m.centre_roblox)}, triangles = ${m.triangles} },\n`;
  }
  out += `\t\t},\n\t\ttriangles = { ground = ${ground}, buildings = ${facts.triangles.buildings}, total = ${total} },\n`;
  out += "\t\tlife = {\n";
  for (const [kind, rows] of Object.entries(facts.life || {})) {
    for (const s of rows) {
      out += `\t\t\t{ kind = "${kind}", at = ${v3(s.p)}, dir = ${v3([s.dir[0], 0, s.dir[1]])}` + (s.root ? `, root = ${v3(s.root)}` : "") + " },\n";
    }
  }
  out += "\t\t},\n";
  const fo = FORTS.islands[id];
  if (fo) {
    out += `\t\tfort = { kind = "${fo.kind}", at = ${v3(fo.point_roblox)}, yaw = ${fo.yaw}, skirt = "${fo.skirt}", skirtCentre = ${v3(fo.skirt_centre)} },\n`;
  }
  out += "\t},\n";
  n += 1;
}
out += `} :: { [string]: Island }

-- Q28: the shared detailed forts (closeup/build_forts_close.py; assets/BoardCloseup/Forts.rbxm), centres in the fort's
-- own frame (origin at the fort pad's centre, gate toward +X)
Data.FORTS = {
`;
for (const [kind, k] of Object.entries(FORTS.kinds)) {
  if (!k.body) continue;
  out += `\t${kind} = { body = "${k.body}", flag = "${k.flag}", bodyCentre = ${v3(k.body_centre)}, flagCentre = ${v3(k.flag_centre)}, pole = ${v3(k.pole)}, triangles = ${k.triangles} },\n`;
}
out += `} :: { [string]: FortKind }

return Data
`;
const dst = path.join(ROOT, "tools", "IslandCloseupData.luau");
fs.writeFileSync(dst, out);
console.log("wrote", dst, n, "islands", missing.length ? "missing " + missing.join(",") : "");
