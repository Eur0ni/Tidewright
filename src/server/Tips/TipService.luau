--!strict
-- Which tips a player has seen (Jakub's onboarding pass, 28 Nov). Saved in PlayerData (TipsSeen), shown to the
-- client as the player attribute "TipsSeen" ("ready,coin,..."), so every tip shows once ever, also after a rejoin.
-- Remote TipSeen(tipId): the client says a tip was shown. Checked: rate limit, a string, one of shared/TipIds.
-- Dev command (Studio): resetTips — the player sees every tip again.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Remotes = require(ReplicatedStorage.Shared.Remotes)
local TipIds = require(ReplicatedStorage.Shared.TipIds)
local PlayerData = require(script.Parent.Parent.Data.PlayerData)
local RateLimit = require(script.Parent.Parent.Util.RateLimit)
local DevTools = require(script.Parent.Parent.Util.DevTools)
local Analytics = require(script.Parent.Parent.Analytics)

local TipService = {}

local KNOWN: { [string]: boolean } = {}
for _, id in TipIds do
	KNOWN[id] = true
end

-- The attribute the client reads: the seen ids in TipIds order, comma-separated.
local function publish(player: Player, seen: { [string]: boolean })
	local list = {}
	for _, id in TipIds do
		if seen[id] then
			table.insert(list, id)
		end
	end
	player:SetAttribute("TipsSeen", table.concat(list, ","))
end

function TipService.init()
	local limiter = RateLimit.new(1, 8) -- a few tips can show close together at a turn start

	PlayerData.onLoaded(function(player: Player, data: any)
		if type(data.TipsSeen) ~= "table" then
			data.TipsSeen = {}
		end
		publish(player, data.TipsSeen)
	end)

	Remotes.get("TipSeen").OnServerEvent:Connect(function(player: Player, tipId: unknown)
		if not limiter.allow(player) then
			return
		end
		if type(tipId) ~= "string" or not KNOWN[tipId] then
			return
		end
		local data = PlayerData.get(player) :: any
		if not data then
			return
		end
		if type(data.TipsSeen) ~= "table" then
			data.TipsSeen = {} -- in case a tip arrives before onLoaded ran
		end
		if not data.TipsSeen[tipId] then
			data.TipsSeen[tipId] = true
			publish(player, data.TipsSeen)
			-- one custom event name for all tips (Roblox allows 100 names); the tip id in the first field shows which
			-- tips new players reach on the Creator Dashboard (nothing is sent from Studio)
			Analytics.event(player, "Tip seen", 1, tipId)
		end
	end)

	DevTools.register("resetTips", function(player: Player?)
		local target = player
		if not target then
			return "resetTips needs a player"
		end
		local data = PlayerData.get(target) :: any
		if data then
			data.TipsSeen = {}
			publish(target, data.TipsSeen)
		end
		return "tips reset"
	end)
end

return TipService
