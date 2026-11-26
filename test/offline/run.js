// Offline tests: runs the game's .spec files with the official Luau CLI, no Studio needed.
// Only pure modules work here (the rules, the AI, configs): anything that needs real Instances, players or
// remotes is tested in Studio with the dev command runTests.
//
//   node test/offline/run.js [filter]
//
// Needs luau.exe in test/offline/bin/ (git-ignored) or LUAU set to its path. Download it once, nothing gets installed:
//   gh release download -R luau-lang/luau --pattern luau-windows.zip   (unzip into test/offline/bin/)
// How it works: this script packs every .luau file of the Rojo tree into one Luau file as strings, with small
// stand-ins for game, script, Random, Color3 and task; `require` loads a module from those strings. The harness
// gives specs the same `t` as src/server/Tests/TestRunner.luau (test, expect.*).
// Lesson: roblox-brain/lessons/test-a-module-offline-with-the-luau-cli.md

const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");

const ROOT = path.resolve(__dirname, "..", "..");
const LUAU = process.env.LUAU || path.join(__dirname, "bin", "luau.exe"); // bin/ is git-ignored
const filter = process.argv[2] || "";

// Rojo's mapping (default.project.json).
const ROOTS = [
  ["ReplicatedStorage/Shared", "src/shared"],
  ["ServerScriptService/Server", "src/server"],
  ["StarterPlayer/StarterPlayerScripts/Client", "src/client"],
  ["ServerStorage/Tools", "tools"],
];

const sources = {}; // instance path -> source
const children = {}; // instance path -> child names
function addChild(parent, name) {
  children[parent] = children[parent] || [];
  if (!children[parent].includes(name)) children[parent].push(name);
}
function walk(instPath, dir) {
  for (const e of fs.readdirSync(path.join(ROOT, dir), { withFileTypes: true })) {
    if (e.isDirectory()) {
      addChild(instPath, e.name);
      walk(instPath + "/" + e.name, dir + "/" + e.name);
    } else if (e.name.endsWith(".luau")) {
      const name = e.name.replace(/\.(server|client)\.luau$/, "").replace(/\.luau$/, "");
      const src = fs.readFileSync(path.join(ROOT, dir, e.name), "utf8").replace(/\r\n/g, "\n");
      if (name === "init") {
        sources[instPath] = src;
      } else {
        addChild(instPath, name);
        sources[instPath + "/" + name] = src;
      }
    }
  }
}
for (const [inst, dir] of ROOTS) {
  const parts = inst.split("/");
  for (let i = 1; i < parts.length; i++) addChild(parts.slice(0, i).join("/"), parts[i]);
  walk(inst, dir);
}

function longString(s) {
  let level = 1;
  while (s.includes("]" + "=".repeat(level) + "]")) level++;
  const eq = "=".repeat(level);
  return "[" + eq + "[\n" + s + "]" + eq + "]";
}

let lua = "local SOURCES = {}\nlocal CHILDREN = {}\n";
for (const [k, v] of Object.entries(sources)) lua += `SOURCES[${JSON.stringify(k)}] = ${longString(v)}\n`;
for (const [k, v] of Object.entries(children)) lua += `CHILDREN[${JSON.stringify(k)}] = ${JSON.stringify(v).replace("[", "{").replace(/\]$/, "}")}\n`;
lua += `local FILTER = ${JSON.stringify(filter)}\n`;
lua += fs.readFileSync(path.join(__dirname, "harness.luau"), "utf8");

const out = path.join(require("os").tmpdir(), "tidewright-offline-tests.luau");
fs.writeFileSync(out, lua);
if (!fs.existsSync(LUAU)) {
  console.error("luau.exe not found at " + LUAU + " (set LUAU, see the top of this file)");
  process.exit(2);
}
const r = spawnSync(LUAU, [out], { encoding: "utf8" });
process.stdout.write(r.stdout || "");
process.stderr.write(r.stderr || "");
process.exit(r.status === null ? 1 : r.status);
