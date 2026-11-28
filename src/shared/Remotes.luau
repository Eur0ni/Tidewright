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
	"MatchState", -- server -> client: (state: table) View.payload for this seat (the only builder; fog-safe)
	"SetSail", -- client -> server: () start a match at the table (lobby or after a match)
	"GiveOrder", -- client -> server: (shipId: number, kind: string, target: string | number | nil, place: string?,
	--   confirm: boolean?) kind = move / hold / support / blockade / clear. move, blockade: target = island id;
	--   support: target = ship id, place = where that ship goes (needed for another captain's ship);
	--   confirm = true when the player agreed to break a pact (the server refuses a breach without it)
	"PlanBuild", -- client -> server: (island: string, on: boolean) launch a new ship there this turn
	"PlanFort", -- client -> server: (island: string, on: boolean) build a fort there this turn
	"Ready", -- client -> server: (on: boolean) my orders are done
	-- Pacts (src/server/Match/PactService.luau, docs/PHASE2-SPEC.md 2 and 7.1)
	"ProposePact", -- client -> server: (toSeat: number, kind: string, shipId: number?) kind = peace / help; help
	--   names my ship with a pending move (the island is read from that order)
	"AnswerPact", -- client -> server: (offerId: number, accept: boolean) an offer addressed to me
	"CaptainLine", -- server -> client: (seat: number, key: string, args: { to: number?, captain: number?,
	--   island: string? }) an AI captain speaks; the client builds the text from Config/Lines
	-- Callouts (src/server/Match/TalkService.luau, spec 5.3)
	"Callout", -- client -> server: (lineId: string, island: string) a quick line pinned to an island, to the table
	"CalloutShown", -- server -> client: (fromSeat: number, lineId: string, island: string, text: string) text is
	--   already filtered for this receiver
	-- Tips (src/server/Tips/TipService.luau, Jakub's onboarding pass 28 Nov)
	"TipSeen", -- client -> server: (tipId: string) a tip was shown; one of shared/TipIds; saved so it never repeats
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
