// Type-checks the pure development-only modules of a folder with the official luau-analyze (git-ignored, in
// test/offline/bin). Roblox-style `require(script.Parent.X)` is rewritten to `require("./X")` in a temporary copy,
// so modules that require each other check together. Files ending in Roblox.luau use Roblox APIs and are skipped
// (they need Studio).
//   node art/production/islands/integration/analyze_offline.js [folder]   (default: this folder)
const fs = require("fs");
const os = require("os");
const path = require("path");
const { spawnSync } = require("child_process");

const HERE = process.argv[2] ? path.resolve(process.argv[2]) : __dirname;
const ROOT = path.resolve(__dirname, "..", "..", "..", "..");
const ANALYZE = process.env.LUAU_ANALYZE || path.join(ROOT, "test", "offline", "bin", "luau-analyze.exe");
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "tidewright-analyze-"));
const files = fs.readdirSync(HERE).filter((f) => f.endsWith(".luau") && !f.endsWith("Roblox.luau"));
for (const f of files) {
  let s = fs.readFileSync(path.join(HERE, f), "utf8");
  s = s.replace(/require\(script\.Parent\.(\w+)\)/g, 'require("./$1")');
  // the specs get the test object untyped, as in the game's TestRunner
  s = s.replace(/^return function\(t\)$/m, "return function(t: any)");
  fs.writeFileSync(path.join(tmp, f.replace(/\.spec\.luau$/, "_spec.luau")), s);
}
const r = spawnSync(ANALYZE, fs.readdirSync(tmp).map((f) => path.join(tmp, f)), { encoding: "utf8" });
const out = ((r.stdout || "") + (r.stderr || "")).split(tmp + path.sep).join("");
process.stdout.write(out || `${files.length} files clean\n`);
fs.rmSync(tmp, { recursive: true, force: true });
process.exit(r.status === 0 ? 0 : 1);
