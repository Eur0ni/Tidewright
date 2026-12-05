// Offline test of the development-only integration modules in this folder (they are outside the Rojo tree, so
// test/offline/run.js does not see them). Uses the same official Luau CLI (test/offline/bin/luau.exe, git-ignored).
//   node art/production/islands/integration/test_offline.js [folder]   (default: this folder; also used for
//   art/production/banners/wind-script and art/production/ambient-whale/controller)
// Packs each module and its .spec as strings into one Luau file; `require(script.Parent.X)` loads module X; the spec
// gets the same `t` as the game's TestRunner (test, expect.equal, expect.truthy). Exit code 1 if any test fails.
const fs = require("fs");
const path = require("path");
const { spawnSync } = require("child_process");

const HERE = process.argv[2] ? path.resolve(process.argv[2]) : __dirname;
const ROOT = path.resolve(__dirname, "..", "..", "..", "..");
const LUAU = process.env.LUAU || path.join(ROOT, "test", "offline", "bin", "luau.exe");
const mods = fs.readdirSync(HERE).filter((f) => f.endsWith(".luau") && !f.endsWith(".spec.luau"));
const specs = fs.readdirSync(HERE).filter((f) => f.endsWith(".spec.luau"));
const str = (s) => "[==========[" + s + "]==========]";

let src = "local SOURCES = {}\n";
for (const m of mods) src += `SOURCES[${JSON.stringify(m.replace(/\.luau$/, ""))}] = ${str(fs.readFileSync(path.join(HERE, m), "utf8"))}\n`;
src += `
local cache = {}
local function load(name)
  if cache[name] then return cache[name] end
  local f = assert(loadstring(assert(SOURCES[name], "no module " .. name), "=" .. name))
  local env = setmetatable({ script = { Parent = setmetatable({}, { __index = function(_, k) return { __module = k } end }) } }, { __index = _G })
  env.require = function(m) return load(m.__module) end
  setfenv(f, env)
  cache[name] = f()
  return cache[name]
end
local passed, failed = 0, 0
local t = { expect = {} }
function t.expect.equal(a, b) if a ~= b then error(("expected %s, got %s"):format(tostring(b), tostring(a)), 2) end end
function t.expect.truthy(v) if not v then error("expected a true value", 2) end end
function t.test(name, fn)
  local ok, err = pcall(fn)
  if ok then passed += 1; print("  ok    " .. name) else failed += 1; print("  FAIL  " .. name .. ": " .. tostring(err)) end
end
`;
for (const s of specs) {
  src += `print(${JSON.stringify(s)})\ndo\n  local f = assert(loadstring(${str(fs.readFileSync(path.join(HERE, s), "utf8"))}, "=${s}"))\n`;
  src += `  local env = setmetatable({ script = { Parent = setmetatable({}, { __index = function(_, k) return { __module = k } end }) } }, { __index = _G })\n`;
  src += `  env.require = function(m) return load(m.__module) end\n  setfenv(f, env)\n  f()(t)\nend\n`;
}
src += `print(("%d passed, %d failed"):format(passed, failed))\nif failed > 0 then error("tests failed") end\n`;
const out = path.join(require("os").tmpdir(), "tidewright-integration-tests.luau");
fs.writeFileSync(out, src);
const r = spawnSync(LUAU, [out], { encoding: "utf8" });
process.stdout.write(r.stdout || "");
process.stderr.write(r.stderr || "");
process.exit(r.status === 0 ? 0 : 1);
