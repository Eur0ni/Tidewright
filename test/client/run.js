// Client logic tests: runs test/client/*.spec.luau with the official Luau CLI, no Studio needed.
//
//   node test/client/run.js [filter]
//
// For client modules whose decisions can be checked without real Instances (switches, pure helpers). A spec loads a
// module's real source with its own stand-ins: `loadClient("Ui/PhoneFirst", env)` runs src/client/Ui/PhoneFirst.luau
// with `env` (game, script, require, ...) as its globals, so the spec decides what GetService, script.Parent and
// require return. Specs get the same `t` as src/server/Tests/TestRunner.luau (t.test, t.expect.*).
// Uses test/offline/bin/luau.exe (or LUAU). Server and rules specs stay in test/offline/run.js.

const fs = require("fs");
const path = require("path");
const os = require("os");
const { spawnSync } = require("child_process");

const ROOT = path.resolve(__dirname, "..", "..");
const LUAU = process.env.LUAU || path.join(ROOT, "test", "offline", "bin", "luau.exe");
const filter = process.argv[2] || "";

function longString(s) {
  let level = 1;
  while (s.includes("]" + "=".repeat(level) + "]")) level++;
  const eq = "=".repeat(level);
  return "[" + eq + "[\n" + s + "]" + eq + "]";
}
function read(file) {
  return fs.readFileSync(file, "utf8").replace(/\r\n/g, "\n");
}

// src/client modules by their path ("Ui/PhoneFirst"), src/shared ones under "Shared/" ("Shared/TipIds").
const sources = {};
function walk(dir, rel) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    if (e.isDirectory()) walk(path.join(dir, e.name), rel + e.name + "/");
    else if (e.name.endsWith(".luau")) sources[rel + e.name.replace(/\.(server|client)\.luau$/, "").replace(/\.luau$/, "")] = read(path.join(dir, e.name));
  }
}
walk(path.join(ROOT, "src", "client"), "");
walk(path.join(ROOT, "src", "shared"), "Shared/");

const specs = fs.readdirSync(__dirname).filter((f) => f.endsWith(".spec.luau") && f.includes(filter)).sort();
let lua = "local SOURCES = {}\nlocal SPECS = {}\n";
for (const [k, v] of Object.entries(sources)) lua += `SOURCES[${JSON.stringify(k)}] = ${longString(v)}\n`;
for (const s of specs) lua += `table.insert(SPECS, { name = ${JSON.stringify(s.replace(/\.luau$/, ""))}, source = ${longString(read(path.join(__dirname, s)))} })\n`;
lua += read(path.join(__dirname, "harness.luau"));

const out = path.join(os.tmpdir(), "tidewright-client-tests.luau");
fs.writeFileSync(out, lua);
if (!fs.existsSync(LUAU)) {
  console.error("luau.exe not found at " + LUAU + " (see test/offline/run.js)");
  process.exit(2);
}
const r = spawnSync(LUAU, [out], { encoding: "utf8" });
process.stdout.write(r.stdout || "");
process.stderr.write(r.stderr || "");
process.exit(r.status === null ? 1 : r.status);
