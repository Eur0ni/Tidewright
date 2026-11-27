--!strict
-- One table of six seats per server (docs/DESIGN.md 4.2 and 4.5). Humans who press Set Sail get seats, AI captains
-- fill the rest. Each turn: Orders (timer, ends early when every human is Ready) -> Tide (all moves play) -> Report.
-- The server holds the board and every order; clients only say what they want and get the whole state back.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local BotCaptain = require(script.Parent.BotCaptain)
local RateLimit = require(script.Parent.Parent.Util.RateLimit)
local DevTools = require(script.Parent.Parent.Util.DevTools)
local Analytics = require(script.Parent.Parent.Analytics)

local MatchService = {}

type Seat = { kind: string, name: string, userId: number, player: Player?, ready: boolean }
type Pending = { moves: { [number]: Rules.Order }, builds: { string } }

local state = {
	phase = "lobby", -- "lobby" | "orders" | "tide" | "report" | "over"
	endsAt = 0,
	board = nil :: Rules.Board?,
	seats = {} :: { Seat },
	pending = {} :: { Pending },
	events = {} :: { Rules.Event },
	before = nil :: { [string]: any }?, -- the board before the last Tide (for the animation)
	serial = 0,
	match = 0,
}

local timers = {
	orders = Balance.ORDERS_SECONDS,
	tide = Balance.TIDE_SECONDS,
	report = Balance.REPORT_SECONDS,
	over = Balance.OVER_SECONDS,
}
local autoplay = false -- dev: AI plans the human seats too
local rng = Random.new()
local firstOrder: { [Player]: boolean } = {}

local function now(): number
	return workspace:GetServerTimeNow()
end

local function seatOf(player: Player): number?
	for i, seat in state.seats do
		if seat.player == player then
			return i
		end
	end
	return nil
end

local function payload(player: Player): { [string]: any }
	local mySeat = seatOf(player)
	local seats = {}
	for i, seat in state.seats do
		seats[i] = { kind = seat.kind, name = seat.name, userId = seat.userId, ready = seat.ready }
	end
	local mine = nil
	if mySeat and state.pending[mySeat] and state.phase == "orders" then
		local moves = {}
		for shipId, order in state.pending[mySeat].moves do
			table.insert(moves, { ship = shipId, kind = order.kind, to = order.to, target = order.ship })
		end
		mine = { moves = moves, builds = table.clone(state.pending[mySeat].builds) }
	end
	return {
		serial = state.serial,
		match = state.match,
		phase = state.phase,
		endsAt = state.endsAt,
		board = if state.board then Rules.toWire(state.board) else nil,
		before = state.before,
		events = if state.phase == "tide" or state.phase == "report" or state.phase == "over" then state.events else {},
		seats = seats,
		mySeat = mySeat or 0,
		mine = mine,
	}
end

local function send(player: Player)
	Remotes.get("MatchState"):FireClient(player, payload(player))
end

local function broadcast()
	state.serial += 1
	for _, player in Players:GetPlayers() do
		send(player)
	end
end

local function humansLeft(): number
	local n = 0
	for _, seat in state.seats do
		if seat.kind == "human" then
			n += 1
		end
	end
	return n
end

local function allHumansReady(): boolean
	for _, seat in state.seats do
		if seat.kind == "human" and not seat.ready then
			return false
		end
	end
	return true
end

local function setPhase(phase: string, seconds: number)
	state.phase = phase
	state.endsAt = now() + seconds
	broadcast()
end

-- Waits until the phase's time is up (or `early()` says stop), checking 4 times a second.
local function waitPhase(match: number, early: (() -> boolean)?): boolean
	while now() < state.endsAt do
		if state.match ~= match then
			return false
		end
		if early and early() then
			break
		end
		task.wait(0.25)
	end
	return state.match == match
end

local function onboard(seatIndex: number, step: string)
	local seat = state.seats[seatIndex]
	if seat and seat.player then
		Analytics.onboarding(seat.player, step)
	end
end

local function runMatch(match: number)
	while state.match == match and state.board and not (state.board :: Rules.Board).over do
		local board = state.board :: Rules.Board
		state.pending = {}
		for i, seat in state.seats do
			state.pending[i] = { moves = {}, builds = {} }
			seat.ready = seat.kind == "bot"
		end
		state.events = {}
		setPhase("orders", timers.orders)
		if not waitPhase(match, allHumansReady) then
			return
		end
		if humansLeft() == 0 then
			break
		end

		-- Lock: AI captains plan now (they never see human orders: everyone moves at once).
		local orders: Rules.Orders = { moves = {}, builds = {} }
		for i, seat in state.seats do
			local pending = state.pending[i]
			if seat.kind == "bot" or autoplay then
				local plan = BotCaptain.plan(board, i, rng)
				pending = { moves = plan.moves, builds = plan.builds }
			end
			for shipId, order in pending.moves do
				orders.moves[shipId] = order
			end
			orders.builds[i] = pending.builds
		end
		state.before = Rules.toWire(board)
		local after, events = Rules.resolve(board, orders)
		state.board = after
		state.events = events
		for _, event in events do
			if event.kind == "capture" and event.seat then
				onboard(event.seat, "First capture")
			elseif event.kind == "build" and event.seat then
				onboard(event.seat, "First build")
			end
		end
		if after.turn == 6 then
			for i in state.seats do
				onboard(i, "Turn 6")
			end
		end

		setPhase("tide", timers.tide)
		if not waitPhase(match) then
			return
		end
		if after.over then
			break
		end
		setPhase("report", timers.report)
		if not waitPhase(match) then
			return
		end
	end
	if state.match ~= match then
		return
	end
	for i in state.seats do
		onboard(i, "Match finished")
	end
	setPhase("over", timers.over)
	if waitPhase(match) then
		state.phase = "lobby"
		state.board = nil
		state.seats = {}
		state.before = nil
		state.events = {}
		broadcast()
	end
end

-- Starts a match with these humans (at most 6), AI captains in the other seats.
function MatchService.start(humans: { Player }, seatCount: number?)
	local count = seatCount or Balance.SEATS
	state.match += 1
	state.seats = {}
	local names = table.clone(BotCaptain.NAMES)
	for i = 1, count do
		local player = humans[i]
		if player then
			state.seats[i] = { kind = "human", name = player.DisplayName, userId = player.UserId, player = player, ready = false }
			Analytics.onboarding(player, "Seated")
		else
			local name = table.remove(names, rng:NextInteger(1, #names)) or `Captain {i}`
			state.seats[i] = { kind = "bot", name = name, userId = 0, player = nil, ready = true }
		end
	end
	state.board = Rules.newBoard(count)
	state.before = nil
	task.spawn(runMatch, state.match)
end

local function canAct(player: Player): (number?, Pending?)
	local seat = seatOf(player)
	if not seat or state.phase ~= "orders" then
		return nil, nil
	end
	return seat, state.pending[seat]
end

local function notify(player: Player, text: string)
	Remotes.get("Notify"):FireClient(player, text)
end

function MatchService.init()
	local limit = RateLimit.new(10, 25)

	Remotes.get("SetSail").OnServerEvent:Connect(function(player)
		if not limit.allow(player) or (state.phase ~= "lobby" and state.phase ~= "over") then
			return
		end
		local humans = Players:GetPlayers()
		table.sort(humans, function(a, b)
			return a == player or (b ~= player and a.UserId < b.UserId)
		end)
		MatchService.start(humans)
	end)

	Remotes.get("GiveOrder").OnServerEvent:Connect(function(player, shipId: unknown, kind: unknown, target: unknown)
		if not limit.allow(player) then
			return
		end
		local seat, pending = canAct(player)
		if not seat or not pending or not state.board or type(shipId) ~= "number" or type(kind) ~= "string" then
			return
		end
		local order: Rules.Order
		if kind == "move" and type(target) == "string" and #target <= 4 then
			order = { kind = "move", to = target }
		elseif kind == "support" and type(target) == "number" then
			order = { kind = "support", ship = target }
		elseif kind == "hold" then
			order = { kind = "hold" }
		elseif kind == "clear" then
			pending.moves[shipId] = nil
			send(player)
			return
		else
			return
		end
		local ok, reason = Rules.checkOrder(state.board :: Rules.Board, seat, shipId, order)
		if not ok then
			notify(player, reason or "Can't do that")
			return
		end
		pending.moves[shipId] = order
		if not firstOrder[player] then
			firstOrder[player] = true
			Analytics.onboarding(player, "First order")
		end
		send(player)
	end)

	Remotes.get("PlanBuild").OnServerEvent:Connect(function(player, island: unknown, on: unknown)
		if not limit.allow(player) then
			return
		end
		local seat, pending = canAct(player)
		if not seat or not pending or not state.board or type(island) ~= "string" or type(on) ~= "boolean" then
			return
		end
		local index = table.find(pending.builds, island)
		if not on then
			if index then
				table.remove(pending.builds, index)
			end
		elseif not index then
			local ok, reason = Rules.checkBuild(state.board :: Rules.Board, seat, island, pending.builds)
			if not ok then
				notify(player, reason or "Can't launch a ship there")
				return
			end
			table.insert(pending.builds, island)
		end
		send(player)
	end)

	Remotes.get("Ready").OnServerEvent:Connect(function(player, on: unknown)
		if not limit.allow(player) or type(on) ~= "boolean" then
			return
		end
		local seat = canAct(player)
		if seat then
			state.seats[seat].ready = on
			broadcast()
		end
	end)

	Players.PlayerAdded:Connect(function(player)
		Analytics.onboarding(player, "Loaded")
		send(player)
	end)
	Players.PlayerRemoving:Connect(function(player)
		firstOrder[player] = nil
		local seat = seatOf(player)
		if seat then
			-- An AI captain takes the seat for the rest of the match.
			local s = state.seats[seat]
			s.kind, s.player, s.ready, s.name = "bot", nil, true, `{s.name} (AI)`
			broadcast()
		end
	end)

	-- Dev commands (Studio only, through ServerStorage.DevTools).
	DevTools.register("startMatch", function(player, seats: number?)
		MatchService.start({ player }, seats)
		return `match {state.match} started`
	end)
	DevTools.register("timers", function(_, orders: number?, tide: number?, report: number?)
		timers.orders = orders or Balance.ORDERS_SECONDS
		timers.tide = tide or Balance.TIDE_SECONDS
		timers.report = report or Balance.REPORT_SECONDS
		timers.over = if orders then 3 else Balance.OVER_SECONDS
		return `orders {timers.orders}s, tide {timers.tide}s, report {timers.report}s`
	end)
	DevTools.register("autoplay", function(_, on: boolean?)
		autoplay = on ~= false
		return `autoplay {autoplay}`
	end)
	DevTools.register("skipPhase", function()
		state.endsAt = now()
		return state.phase
	end)
	DevTools.register("matchInfo", function()
		local board = state.board
		if not board then
			return `phase {state.phase}, no board`
		end
		local parts = { `phase {state.phase}, turn {board.turn}, over {board.over}, winner {board.winner}` }
		for i, seat in state.seats do
			table.insert(parts, `{i} {seat.name} ({seat.kind}): {Rules.islandCount(board, i)} islands, {Rules.shipCount(board, i)} ships, {board.coin[i]} coin`)
		end
		return table.concat(parts, "\n")
	end)
	DevTools.register("pending", function(player)
		local seat = seatOf(player)
		local pending = seat and state.pending[seat]
		if not pending then
			return "no seat or no orders phase"
		end
		local parts = {}
		for shipId, order in pending.moves do
			table.insert(parts, `ship {shipId}: {order.kind} {order.to or order.ship or ""}`)
		end
		table.insert(parts, `builds: {table.concat(pending.builds, ", ")}`)
		return table.concat(parts, "\n")
	end)
end

return MatchService
