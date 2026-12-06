// Q26: writes tools/IslandCloseupData.luau from the Blender facts (H1-closeup-facts.json: where each approved building
// goes) and the export report (h1_closeup.json: the new meshes and their Import 3D centres).
//   node art/production/islands/closeup/closeup_data.js [export_dir]   (default art/production/roblox_export/closeup_h1)
const fs = require("fs");
const path = require("path");
const HERE = __dirname;
const ROOT = path.resolve(HERE, "..", "..", "..", "..");
const EXP = process.argv[2] ? path.resolve(process.argv[2]) : path.join(ROOT, "art", "production", "roblox_export", "closeup_h1");
const facts = JSON.parse(fs.readFileSync(path.join(HERE, "H1-closeup-facts.json"), "utf8"));
const rep = fs.existsSync(path.join(EXP, "h1_closeup.json")) ? JSON.parse(fs.readFileSync(path.join(EXP, "h1_closeup.json"), "utf8")) : { meshes: [] };
const v3 = (a) => `Vector3.new(${a.map((x) => +x.toFixed(4)).join(", ")})`;
let out = `--!strict
-- Made by art/production/islands/closeup/closeup_data.js from closeup/H1-closeup-facts.json and the export report: do
-- not edit by hand. The Q26 close-inspection islands (development only): per island, where each approved harbor
-- building stands (its LOD1 mesh-box centre in world studs, yaw about Y in radians, scale times the true-scale
-- building in tools/HarborV2Art) and the new Blender meshes (assets/BoardCloseup/<id>Ground.rbxm, their centres).
-- Used by tools/IslandCloseup.luau.

export type Building = { building: string, centre: Vector3, yaw: number, scale: number }
export type Ground = { name: string, centre: Vector3, triangles: number }
export type Island = { buildings: { Building }, ground: { Ground }, triangles: { [string]: number } }

local Data = {}

Data.ISLANDS = {
	${facts.island} = {
		buildings = {
`;
for (const b of facts.buildings) {
  out += `			{ building = "${b.building}", centre = ${v3(b.roblox_centre)}, yaw = ${b.roblox_yaw}, scale = ${b.roblox_scale} }, -- plot ${b.plot}${b.kind ? " (" + b.kind + ")" : ""}\n`;
}
out += `		},
		ground = {
`;
for (const m of rep.meshes) {
  out += `			{ name = "${m.name}", centre = ${v3(m.centre_roblox)}, triangles = ${m.triangles} },\n`;
}
const t = facts.triangles;
out += `		},
		triangles = { terrain = ${t.terrain}, dress = ${t.dress}, pines = ${t.pines}, buildings = ${t.buildings}, total = ${t.total} },
	},
} :: { [string]: Island }

return Data
`;
const dst = path.join(ROOT, "tools", "IslandCloseupData.luau");
fs.writeFileSync(dst, out);
console.log("wrote", dst, facts.buildings.length, "buildings,", rep.meshes.length, "ground meshes");
