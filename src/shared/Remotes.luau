--!strict
-- The one place RemoteEvents are created (server) and fetched (server and client).
-- Every client -> server remote must be validated and rate limited on the server (RateLimit).
-- Write each remote's direction and arguments next to its name.
-- From roblox-brain/modules/Remotes.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")

local FOLDER_NAME = "Remotes"
local EVENT_NAMES = {
	"Notify", -- server -> client: (text: string) a short message toast
	"RequestPurchase", -- client -> server: (itemId: string) buy an item
	-- The match (src/server/Match/MatchService.luau)
	"MatchState", -- server -> client: (state: table) the whole table: phase, timer, board (Rules.toWire), seats, my orders
	"SetSail", -- client -> server: () start a match at the table (lobby or after a match)
	"GiveOrder", -- client -> server: (shipId: number, kind: string, target: string | number | nil) one ship's order
	"PlanBuild", -- client -> server: (island: string, on: boolean) launch a new ship there this turn
	"Ready", -- client -> server: (on: boolean) my orders are done
}

local Remotes = {}

-- Server only, once, before anything uses a remote.
function Remotes.init()
	assert(RunService:IsServer(), "Remotes.init must run on the server")
	local folder = Instance.new("Folder")
	folder.Name = FOLDER_NAME
	for _, name in EVENT_NAMES do
		local event = Instance.new("RemoteEvent")
		event.Name = name
		event.Parent = folder
	end
	folder.Parent = ReplicatedStorage
end

function Remotes.get(name: string): RemoteEvent
	assert(table.find(EVENT_NAMES, name), `Unknown remote "{name}"`)
	local folder = ReplicatedStorage:WaitForChild(FOLDER_NAME)
	return folder:WaitForChild(name) :: RemoteEvent
end

return Remotes
