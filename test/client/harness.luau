-- Appended by test/client/run.js after SOURCES (src/client modules by path, e.g. "Ui/PhoneFirst") and SPECS.

-- Runs a client module's real source with `env` as its globals (anything not in env comes from the Luau CLI).
-- A module whose source starts with --!strict and uses `export type` works: the module is a chunk of its own.
local function loadClient(rel: string, env: { [string]: any }): any
	local source = SOURCES[rel]
	assert(source, `client tests: no module src/client/{rel}.luau`)
	local fn, err = loadstring(source, "=" .. rel)
	assert(fn, err)
	setfenv(fn, setmetatable(env, { __index = getfenv(0) }))
	return fn()
end

-- A signal stand-in that really fires (specs can call :Fire to imitate Roblox).
local function signal()
	local fns = {}
	return {
		Connect = function(_, fn)
			table.insert(fns, fn)
			return { Disconnect = function() table.remove(fns, table.find(fns, fn) or 0) end }
		end,
		Fire = function(_, ...)
			for _, fn in table.clone(fns) do
				fn(...)
			end
		end,
	}
end

local function fmt(v)
	return if type(v) == "string" then string.format("%q", v) else tostring(v)
end
local expect = {}
function expect.equal(actual, expected)
	if actual ~= expected then
		error(`expected {fmt(expected)}, got {fmt(actual)}`, 2)
	end
end
function expect.truthy(value)
	if not value then
		error(`expected something truthy, got {fmt(value)}`, 2)
	end
end
function expect.falsy(value)
	if value then
		error(`expected nothing (falsy), got {fmt(value)}`, 2)
	end
end
function expect.deepEqual(actual, expected)
	local function eq(a, b)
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

local run, passed, failures = 0, 0, {}
for _, spec in SPECS do
	local t = {
		expect = expect,
		loadClient = loadClient,
		signal = signal,
		source = function(rel: string): string -- a module's text, to check what can't be run here
			return assert(SOURCES[rel], rel)
		end,
	}
	function t.test(caseName, fn)
		run += 1
		local ok, err = pcall(fn)
		if ok then
			passed += 1
			print(`[PASS] {spec.name} > {caseName}`)
		else
			table.insert(failures, `{spec.name} > {caseName}: {err}`)
			print(`[FAIL] {spec.name} > {caseName} | {err}`)
		end
	end
	local fn, err = loadstring(spec.source, "=" .. spec.name)
	local built = false
	if fn then
		local ok, result = pcall(fn)
		if ok and type(result) == "function" then
			built, err = pcall(result, t)
		else
			err = if ok then "the spec must return function(t)" else result
		end
	end
	if not built then
		run += 1
		table.insert(failures, `{spec.name}: {err}`)
		print(`[FAIL] {spec.name} | could not run: {err}`)
	end
end
print(`[SUMMARY] {run} run, {passed} passed, {#failures} failed`)
if #failures > 0 then
	error("client tests failed", 0)
end
