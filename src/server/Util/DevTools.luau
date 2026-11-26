--!strict
-- Studio-only test commands. The Roblox Studio MCP runs code in its own Luau VM, so it can't
-- reach our modules directly; it calls this BindableFunction instead:
--   game.ServerStorage.DevTools:Invoke("help")                     --> every command's name
--   game.ServerStorage.DevTools:Invoke("getData", player)          --> a copy of the player's data
--   game.ServerStorage.DevTools:Invoke("setField", player, "coins", 5000)
-- ServerStorage.DevTools never exists in live servers, and clients can't see ServerStorage.
-- Each system registers its own commands: DevTools.register("addCoins", function(player, n) ... end)
-- From roblox-brain/modules/DevTools.

local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local ServerStorage = game:GetService("ServerStorage")

local PlayerData = require(script.Parent.Parent.Data.PlayerData)

type Command = (Player, ...any) -> any

local commands: { [string]: Command } = {}

local DevTools = {}

-- Adds a command. Call it from any server module (safe in live servers: nothing is created there).
function DevTools.register(name: string, fn: Command)
	assert(commands[name] == nil, `Dev command "{name}" already exists`)
	commands[name] = fn
end

local function deepCopy(value: any): any
	if type(value) ~= "table" then
		return value
	end
	local copy = {}
	for k, v in value do
		copy[k] = deepCopy(v)
	end
	return copy
end

DevTools.register("help", function()
	local names = {}
	for name in commands do
		table.insert(names, name)
	end
	table.sort(names)
	return table.concat(names, ", ")
end)

DevTools.register("getData", function(player)
	local data = PlayerData.get(player)
	return if data then deepCopy(data) else nil
end)

-- Sets a top-level number, string or boolean field in the player's data (e.g. "coins", 5000).
-- Systems that mirror the field to attributes won't notice: add a proper command for those.
DevTools.register("setField", function(player, field, value)
	local data = PlayerData.get(player) :: any
	if not data or data[field] == nil or type(data[field]) ~= type(value) then
		return false
	end
	data[field] = value
	return true
end)

-- The first player in the server (handy from the MCP: there is only one in a playtest).
DevTools.register("firstPlayer", function()
	local player = Players:GetPlayers()[1]
	return if player then player.Name else nil
end)

function DevTools.init()
	if not RunService:IsStudio() then
		return
	end
	local hook = Instance.new("BindableFunction")
	hook.Name = "DevTools"
	hook.OnInvoke = function(command: string, player: Player?, ...: any): any
		local fn = commands[command]
		assert(fn, `Unknown dev command "{command}" (try "help")`)
		return fn((player or Players:GetPlayers()[1]) :: Player, ...)
	end
	hook.Parent = ServerStorage
end

return DevTools
