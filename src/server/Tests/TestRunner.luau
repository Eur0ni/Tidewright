--!strict
-- Automated tests of the game rules. Each Tests/<Name>.spec module returns function(t) and uses:
--   t.test(name, fn)   one case; a failing expect (or any error) fails only that case
--   t.expect           equal, truthy, falsy, deepEqual, contains
-- Dev command (Studio): runTests [filter]. Returns "N run, P passed, F failed" and prints [PASS]/[FAIL] lines.
-- The rules are pure, so these tests need no player and change nothing in the running game.
-- (Same harness as Snow Day Shovelers, without the save handling.)

local DevTools = require(script.Parent.Parent.Util.DevTools)

local TestRunner = {}

local function fmt(v: any): string
	return if type(v) == "string" then string.format("%q", v) else tostring(v)
end

local expect = {}
function expect.equal(actual: any, expected: any)
	if actual ~= expected then
		error(`expected {fmt(expected)}, got {fmt(actual)}`, 2)
	end
end
function expect.truthy(value: any)
	if not value then
		error(`expected something truthy, got {fmt(value)}`, 2)
	end
end
function expect.falsy(value: any)
	if value then
		error(`expected nothing (falsy), got {fmt(value)}`, 2)
	end
end
function expect.deepEqual(actual: any, expected: any)
	local function eq(a: any, b: any): boolean
		if a == b then
			return true
		end
		if type(a) ~= "table" or type(b) ~= "table" then
			return false
		end
		for k, v in a do
			if not eq(v, b[k]) then
				return false
			end
		end
		for k in b do
			if a[k] == nil then
				return false
			end
		end
		return true
	end
	if not eq(actual, expected) then
		error("tables are not deeply equal", 2)
	end
end
function expect.contains(list: { any }, value: any)
	if not table.find(list, value) then
		error(`expected the list to contain {fmt(value)}`, 2)
	end
end

function TestRunner.run(filter: string?): string
	local run, passed, failures = 0, 0, {}
	local specs = {}
	for _, module in script.Parent:GetChildren() do
		if module:IsA("ModuleScript") and module.Name:sub(-5) == ".spec" and (not filter or module.Name:find(filter, 1, true)) then
			table.insert(specs, module)
		end
	end
	table.sort(specs, function(a, b)
		return a.Name < b.Name
	end)
	for _, module in specs do
		local t = { expect = expect }
		function t.test(name: string, fn: () -> ())
			run += 1
			local ok, err = pcall(fn)
			if ok then
				passed += 1
				print(`[PASS] {module.Name} > {name}`)
			else
				table.insert(failures, `{module.Name} > {name}: {err}`)
				warn(`[FAIL] {module.Name} > {name} | {err}`)
			end
		end
		-- A clone next to the original, so a changed spec runs fresh (require caches by instance) and its
		-- script.Parent paths still work. Removed right after.
		local clone = module:Clone()
		clone.Name = module.Name .. "_run"
		clone.Parent = module.Parent
		local ok, spec = pcall(require, clone)
		clone:Destroy()
		local built, err = false, spec
		if ok and type(spec) == "function" then
			built, err = pcall(spec, t)
		end
		if not built then
			run += 1
			table.insert(failures, `{module.Name}: {err}`)
			warn(`[FAIL] {module.Name} | could not run: {err}`)
		end
	end
	local summary = `{run} run, {passed} passed, {#failures} failed`
	print(`[SUMMARY] {summary}`)
	return if #failures == 0 then summary else summary .. "\n" .. table.concat(failures, "\n")
end

function TestRunner.init()
	DevTools.register("runTests", function(_, filter: string?)
		return TestRunner.run(filter)
	end)
end

return TestRunner
