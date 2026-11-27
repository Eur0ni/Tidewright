--!strict
-- Callouts: the phone quick lines (docs/PHASE2-SPEC.md 5.3). Five fixed presets from Config/Lines, each pinned to an
-- island, sent to the whole table. Roblox's preset rules: filtered on every send (per receiver), one send per 10 s,
-- shown outside the chat window with a "system preset" tag (the client does that). If filtering fails, nothing is
-- sent. Typed chat is Roblox's own (RBXGeneral); private pair channels are cut for now (Roblox's /whisper stays).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TextService = game:GetService("TextService")

local Lines = require(ReplicatedStorage.Shared.Config.Lines)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local Check = require(script.Parent.Parent.Util.Check)
local RateLimit = require(script.Parent.Parent.Util.RateLimit)

local TalkService = {}

export type Api = {
	seatOf: (Player) -> number?,
	running: () -> boolean,
}

function TalkService.init(api: Api)
	local limit = RateLimit.new(1 / Balance.CALLOUT_SECONDS, 1)

	local function onCallout(player: Player, lineId: unknown, island: unknown)
		if not limit.allow(player) then
			return
		end
		local line = Lines.callout(lineId)
		if not line or not Check.islandId(island) then
			return
		end
		local seat = api.seatOf(player)
		if not seat or not api.running() then
			return
		end
		task.spawn(function()
			local ok, result = pcall(function()
				return TextService:FilterStringAsync(line.text, player.UserId, Enum.TextFilterContext.PublicChat)
			end)
			if not ok or not result then
				return
			end
			for _, receiver in Players:GetPlayers() do
				local fine, text = pcall(function()
					return (result :: TextFilterResult):GetNonChatStringForUserAsync(receiver.UserId)
				end)
				if fine and type(text) == "string" and text ~= "" then
					Remotes.get("CalloutShown"):FireClient(receiver, seat, line.id, island :: string, text)
				end
			end
		end)
	end

	Remotes.get("Callout").OnServerEvent:Connect(onCallout)
	TalkService._handlers = { Callout = onCallout }
end

TalkService._handlers = {} :: { [string]: (...any) -> () }

return TalkService
