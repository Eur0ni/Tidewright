--!strict
-- The latest table state from the server (Remotes "MatchState"), plus a Changed signal. Everything on the client
-- reads the match from here; nothing here decides anything.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Remotes = require(ReplicatedStorage.Shared.Remotes)

export type SeatInfo = { kind: string, name: string, userId: number, ready: boolean }
export type MyOrder = { ship: number, kind: string, to: string?, target: number? }

local MatchState = {}

MatchState.raw = nil :: { [string]: any }?
MatchState.board = nil :: Rules.Board?
MatchState.before = nil :: Rules.Board?
MatchState.phase = "lobby"
MatchState.mySeat = 0
MatchState.seats = {} :: { SeatInfo }
MatchState.orders = {} :: { [number]: MyOrder } -- my ships' orders, by ship id
MatchState.builds = {} :: { string }
MatchState.events = {} :: { Rules.Event }
MatchState.endsAt = 0
MatchState.serial = -1
MatchState.match = 0

local changed = Instance.new("BindableEvent")
-- fn(phaseChanged: boolean): called after every update.
function MatchState.onChanged(fn: (boolean) -> ()): RBXScriptConnection
	return changed.Event:Connect(fn)
end

function MatchState.inMatch(): boolean
	return MatchState.board ~= nil and MatchState.phase ~= "lobby"
end

function MatchState.timeLeft(): number
	return math.max(0, MatchState.endsAt - workspace:GetServerTimeNow())
end

local function apply(raw: { [string]: any })
	local oldTurn = if MatchState.board then MatchState.board.turn else 0
	local newTurn = if raw.board then raw.board.turn else 0
	local phaseChanged = raw.phase ~= MatchState.phase or raw.match ~= MatchState.match or newTurn ~= oldTurn
	MatchState.raw = raw
	MatchState.phase = raw.phase
	MatchState.endsAt = raw.endsAt
	MatchState.serial = raw.serial
	MatchState.match = raw.match
	MatchState.mySeat = raw.mySeat
	MatchState.seats = raw.seats or {}
	MatchState.events = raw.events or {}
	MatchState.board = if raw.board then Rules.fromWire(raw.board) else nil
	MatchState.before = if raw.before then Rules.fromWire(raw.before) else nil
	local orders: { [number]: MyOrder } = {}
	local builds: { string } = {}
	if raw.mine then
		for _, o in raw.mine.moves do
			orders[o.ship] = o
		end
		builds = raw.mine.builds
	end
	MatchState.orders = orders
	MatchState.builds = builds
	changed:Fire(phaseChanged)
end

function MatchState.init()
	Remotes.get("MatchState").OnClientEvent:Connect(apply)
end

return MatchState
