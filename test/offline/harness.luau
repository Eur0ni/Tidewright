-- Appended by run.js after SOURCES, CHILDREN and FILTER. Stand-ins for the Roblox bits the pure modules use.

local nodes = {}
local cache = {}

local function makeNode(path: string)
	if nodes[path] then
		return nodes[path]
	end
	local name = string.match(path, "([^/]+)$") or path
	local node = { Name = name, __path = path }
	setmetatable(node, {
		__index = function(self, key)
			local childPath = path .. "/" .. tostring(key)
			if SOURCES[childPath] or CHILDREN[childPath] then
				return makeNode(childPath)
			end
			if key == "Parent" then
				local parentPath = string.match(path, "^(.*)/[^/]+$")
				return if parentPath then makeNode(parentPath) else nil
			end
			return nil
		end,
	})
	function node:FindFirstChild(child: string)
		local childPath = path .. "/" .. child
		return if SOURCES[childPath] or CHILDREN[childPath] then makeNode(childPath) else nil
	end
	function node:WaitForChild(child: string)
		local found = node:FindFirstChild(child)
		assert(found, `offline: {path} has no child {child}`)
		return found
	end
	function node:GetChildren()
		local list = {}
		for _, child in CHILDREN[path] or {} do
			table.insert(list, makeNode(path .. "/" .. child))
		end
		return list
	end
	function node:IsA(class: string)
		return (class == "ModuleScript" or class == "LuaSourceContainer") and SOURCES[path] ~= nil
	end
	function node:Clone()
		return node
	end
	function node:Destroy() end
	function node:GetFullName()
		return (string.gsub(path, "/", "."))
	end
	nodes[path] = node
	return node
end

-- Signals and services: enough for modules to load, never fired.
local function signal()
	return {
		Connect = function()
			return { Disconnect = function() end }
		end,
		Once = function()
			return { Disconnect = function() end }
		end,
		Wait = function() end,
	}
end

local services = {
	ReplicatedStorage = makeNode("ReplicatedStorage"),
	ServerScriptService = makeNode("ServerScriptService"),
	ServerStorage = makeNode("ServerStorage"),
	StarterPlayer = makeNode("StarterPlayer"),
	Players = { GetPlayers = function() return {} end, PlayerAdded = signal(), PlayerRemoving = signal() },
	RunService = {
		IsStudio = function() return true end,
		IsServer = function() return true end,
		IsClient = function() return false end,
		Heartbeat = signal(),
	},
}
local game = {
	GetService = function(_, name: string)
		local s = services[name]
		assert(s, `offline: no stand-in for service {name}`)
		return s
	end,
}

-- Random.new(seed): a small deterministic generator (not Roblox's numbers, but repeatable).
local RandomStub = {}
function RandomStub.new(seed: number?)
	local state = math.floor(seed or 1) % 2147483646 + 1
	local r = {}
	local function nextState()
		state = (state * 48271) % 2147483647
		return state
	end
	function r:NextNumber(a: number?, b: number?)
		local x = (nextState() - 1) / 2147483646
		if a and b then
			return a + (b - a) * x
		end
		return x
	end
	function r:NextInteger(a: number, b: number)
		return a + (nextState() % (b - a + 1))
	end
	return r
end

local Color3Stub = {
	fromRGB = function(r, g, b) return { R = r / 255, G = g / 255, B = b / 255 } end,
	new = function(r, g, b) return { R = r, G = g, B = b } end,
}

local taskStub = {
	wait = function() return 0 end,
	spawn = function(f, ...) f(...) end,
	defer = function(f, ...) f(...) end,
	delay = function() end,
}

local function load(node)
	local path = node.__path
	if cache[path] ~= nil then
		return cache[path]
	end
	local source = SOURCES[path]
	assert(source, `offline: no module at {path}`)
	local fn, err = loadstring(source, "=" .. path)
	assert(fn, err)
	local env = setmetatable({
		script = node,
		game = game,
		workspace = { GetServerTimeNow = function() return os.clock() end },
		require = load,
		Random = RandomStub,
		Color3 = Color3Stub,
		task = taskStub,
	}, { __index = getfenv(0) })
	setfenv(fn, env)
	local result = fn()
	cache[path] = result
	return result
end

-- The same `t` as src/server/Tests/TestRunner.luau.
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
function expect.contains(list, value)
	if not table.find(list, value) then
		error(`expected the list to contain {fmt(value)}`, 2)
	end
end

local run, passed, failures = 0, 0, {}
local specs = {}
for _, name in CHILDREN["ServerScriptService/Server/Tests"] or {} do
	if string.sub(name, -5) == ".spec" and (FILTER == "" or string.find(name, FILTER, 1, true)) then
		table.insert(specs, name)
	end
end
table.sort(specs)
for _, name in specs do
	local t = { expect = expect }
	function t.test(caseName, fn)
		run += 1
		local ok, err = pcall(fn)
		if ok then
			passed += 1
			print(`[PASS] {name} > {caseName}`)
		else
			table.insert(failures, `{name} > {caseName}: {err}`)
			print(`[FAIL] {name} > {caseName} | {err}`)
		end
	end
	local ok, spec = pcall(load, makeNode("ServerScriptService/Server/Tests/" .. name))
	local built, err = false, spec
	if ok and type(spec) == "function" then
		built, err = pcall(spec, t)
	end
	if not built then
		run += 1
		table.insert(failures, `{name}: {err}`)
		print(`[FAIL] {name} | could not run offline: {err}`)
	end
end
print(`[SUMMARY] {run} run, {passed} passed, {#failures} failed`)
if #failures > 0 then
	error("offline tests failed", 0)
end
