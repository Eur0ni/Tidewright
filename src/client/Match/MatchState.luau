--!strict
-- The latest table state from the server (Remotes "MatchState"), plus a Changed signal. Everything on the client
-- reads the match from here; nothing here decides anything.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Pacts = require(ReplicatedStorage.Shared.Pacts)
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
MatchState.forts = {} :: { string } -- forts I plan this turn
MatchState.offers = {} :: { Pacts.Offer } -- open offers addressed to me
MatchState.sent = {} :: { Pacts.Offer } -- open offers I sent
MatchState.standings = {} :: { number } -- seats, first to last (from the full board)
MatchState.shipCounts = {} :: { number } -- ships per seat (from the full board: fog hides ships, not counts)
MatchState.fog = false -- this board is a fog view (ships outside my sight are missing)
MatchState.fogNext = false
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
	local forts: { string } = {}
	if raw.mine then
		for _, o in raw.mine.moves do
			orders[o.ship] = o
		end
		builds = raw.mine.builds
		forts = raw.mine.forts or {}
	end
	MatchState.orders = orders
	MatchState.builds = builds
	MatchState.forts = forts
	MatchState.offers = raw.offers or {}
	MatchState.sent = raw.sent or {}
	MatchState.standings = raw.standings or (if MatchState.board then Rules.standings(MatchState.board) else {})
	MatchState.shipCounts = raw.shipCounts or {}
	MatchState.fog = raw.fog ~= nil
	MatchState.fogNext = raw.fogNext == true
	changed:Fire(phaseChanged)
end

-- My pending orders as Rules orders (for Pacts.newBreach on the client).
function MatchState.pendingMoves(): { [number]: Rules.Order }
	local out: { [number]: Rules.Order } = {}
	for id, o in MatchState.orders do
		out[id] = { kind = o.kind, to = o.to, ship = o.target }
	end
	return out
end

function MatchState.init()
	Remotes.get("MatchState").OnClientEvent:Connect(apply)
end

return MatchState
