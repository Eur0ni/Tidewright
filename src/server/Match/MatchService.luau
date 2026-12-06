--!strict
-- One table of six seats per server (docs/DESIGN.md 4.2 and 4.5). Humans who press Set Sail get seats, AI captains
-- fill the rest. Each turn: Orders (timer, ends early when every human is Ready) -> Tide (all moves play) -> Report.
-- The server holds the board and every order; clients only say what they want, and each gets View.payload: the one
-- fog-safe builder. Pacts are offered and agreed in PactService; callouts go through TalkService.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Pacts = require(ReplicatedStorage.Shared.Pacts)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local BotCaptain = require(script.Parent.BotCaptain)
local BotDiplomat = require(script.Parent.BotDiplomat)
local View = require(script.Parent.View)
local PactService = require(script.Parent.PactService)
local TalkService = require(script.Parent.TalkService)
local Rejoin = require(script.Parent.Rejoin)
local VisualScenarios = require(script.Parent.VisualScenarios)
local Check = require(script.Parent.Parent.Util.Check)
local RateLimit = require(script.Parent.Parent.Util.RateLimit)
local Analytics = require(script.Parent.Parent.Analytics)

local MatchService = {}

type Seat = PactService.Seat

local state = {
	phase = "lobby", -- "lobby" | "orders" | "tide" | "report" | "over"
	endsAt = 0,
	board = nil :: Rules.Board?,
	seats = {} :: { Seat },
	pending = {} :: { View.Pending },
	events = {} :: { Rules.Event },
	before = nil :: Rules.Board?, -- the board before the last Tide (for the animation)
	serial = 0,
	match = 0,
	-- dev only (DevTools `scenario vis...`, Match/VisualScenarios): fixed orders per turn and seat instead of the AI's
	-- plan, unlisted seats hold, no AI offers. nil in every real match.
	devScript = nil :: VisualScenarios.Script?,
}
MatchService.state = state

local timers = {
	orders = Balance.ORDERS_SECONDS,
	tide = Balance.TIDE_SECONDS,
	report = Balance.REPORT_SECONDS,
	over = Balance.OVER_SECONDS,
}
MatchService.timers = timers
MatchService.autoplay = false -- dev: AI plans the human seats too
local rng = Random.new() -- the AI's plans
local rngLock = Random.new() -- the AI's choices at the lock (betrayal, promises)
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
MatchService.seatOf = seatOf

function MatchService.snapshot(): View.Snapshot
	local seats: { View.SeatInfo } = {}
	for i, seat in state.seats do
		seats[i] = { kind = seat.kind, name = seat.name, userId = seat.userId, ready = seat.ready }
	end
	return {
		phase = state.phase,
		endsAt = state.endsAt,
		serial = state.serial,
		match = state.match,
		board = state.board,
		before = state.before,
		events = state.events,
		seats = seats,
		pending = state.pending,
		offers = PactService.openOffers(),
	}
end

local function send(player: Player)
	Remotes.get("MatchState"):FireClient(player, View.payload(MatchService.snapshot(), seatOf(player) or 0))
end

local function broadcast()
	state.serial += 1
	local snapshot = MatchService.snapshot()
	for _, player in Players:GetPlayers() do
		Remotes.get("MatchState"):FireClient(player, View.payload(snapshot, seatOf(player) or 0))
	end
end
MatchService.broadcast = broadcast

local function notify(player: Player, text: string)
	Remotes.get("Notify"):FireClient(player, text)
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
		state.pending = {}
		for i, seat in state.seats do
			state.pending[i] = { moves = {}, builds = {}, forts = {} }
			seat.ready = seat.kind == "bot"
		end
		state.events = {}
		setPhase("orders", timers.orders)
		PactService.turnStart(match)
		if not waitPhase(match, allHumansReady) then
			return
		end
		if humansLeft() == 0 then
			break
		end

		-- The lock. NO YIELDS from here until setPhase("tide"): a pact agreed a moment ago must be on the board
		-- that resolves, and nothing may change it in between.
		local board = state.board :: Rules.Board -- RE-READ: AnswerPact replaced the board during orders
		PactService.lock()
		local orders: Rules.Orders = { moves = {}, builds = {}, forts = {} }
		local scripted = if state.devScript then VisualScenarios.ordersFor(state.devScript, board.turn, #state.seats) else nil
		for i, seat in state.seats do
			local pending = state.pending[i]
			if scripted then
				pending = scripted[i] -- a dev visual check: the scenario's orders, nothing random
			elseif seat.kind == "bot" or MatchService.autoplay then
				-- AI captains plan now, on their own view (they never see anyone's orders: everyone moves at once).
				local view = View.botBoard(board, i)
				local ctx = BotDiplomat.context(view, i, rngLock)
				local plan = BotCaptain.plan(view, i, rng, ctx)
				pending = { moves = plan.moves, builds = plan.builds, forts = plan.forts }
			end
			for shipId, order in pending.moves do
				orders.moves[shipId] = order
			end
			orders.builds[i] = pending.builds;
			(orders.forts :: { [number]: { string } })[i] = pending.forts
		end
		state.before = board
		local after, events = Rules.resolve(board, orders)
		state.board = after
		state.events = events
		PactService.afterResolve(after, events)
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

-- Starts a match with these humans (at most 6), AI captains in the other seats. `board` = a fixed start board
-- (DevTools scenarios); its seat count wins. `devScript` = fixed orders for a visual check (VisualScenarios), dev only.
function MatchService.start(humans: { Player }, seatCount: number?, board: Rules.Board?, devScript: VisualScenarios.Script?)
	local count = if board then board.seats else seatCount or Balance.SEATS
	state.devScript = devScript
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
	state.board = board or Rules.newBoard(count)
	state.before = nil
	PactService.reset()
	task.spawn(runMatch, state.match)
end

local function canAct(player: Player): (number?, View.Pending?)
	local seat = seatOf(player)
	if not seat or state.phase ~= "orders" then
		return nil, nil
	end
	return seat, state.pending[seat]
end

local ORDER_KINDS = { move = true, hold = true, support = true, blockade = true, clear = true }

local function pactName(pact: Pacts.Pact, seat: number): string
	local other = if pact.a == seat then pact.b else pact.a
	local name = if state.seats[other] then state.seats[other].name else `Captain {other}`
	return if pact.kind == "peace" then `That breaks your peace with {name}` else `That breaks your promise to {name}`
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

	local function onGiveOrder(player: Player, shipId: unknown, kind: unknown, target: unknown, place: unknown, confirm: unknown)
		if not limit.allow(player) then
			return
		end
		if not Check.int(shipId, 1, 1e6) or type(kind) ~= "string" or not ORDER_KINDS[kind] then
			return
		end
		if confirm ~= nil and type(confirm) ~= "boolean" then
			return
		end
		local seat, pending = canAct(player)
		local board = state.board
		if not seat or not pending or not board then
			return
		end
		local id = shipId :: number
		local order: Rules.Order? = nil
		if kind == "move" or kind == "blockade" then
			if not Check.islandId(target) then
				return
			end
			order = { kind = kind, to = target :: string }
		elseif kind == "support" then
			if not Check.int(target, 1, 1e6) or (place ~= nil and not Check.islandId(place)) then
				return
			end
			-- Visibility first: a hidden ship and a missing one get the same text (nothing leaks in the fog).
			local seen, why = View.checkShip(board, seat, target)
			if not seen then
				notify(player, why or View.HIDDEN_SHIP)
				return
			end
			order = { kind = "support", ship = target :: number, to = place :: string? }
		elseif kind == "hold" then
			order = { kind = "hold" }
		end
		if order then
			local ok, reason = Rules.checkOrder(board, seat, id, order)
			if not ok then
				notify(player, reason or "Can't do that")
				return
			end
		elseif not (board.ships[id] and board.ships[id].owner == seat) then
			return -- clear: only my own ships
		end
		-- A pact this one change would break needs the player's yes (the confirm card).
		local breach = Pacts.newBreach(board, seat, pending.moves, id, order)
		if breach and confirm ~= true then
			notify(player, pactName(breach, seat))
			return
		end
		pending.moves[id] = order
		PactService.orderChanged(seat, id, order)
		if not firstOrder[player] then
			firstOrder[player] = true
			Analytics.onboarding(player, "First order")
		end
		broadcast() -- an open help offer may have closed; everyone's list stays right
	end

	local function onPlanBuild(player: Player, island: unknown, on: unknown)
		if not limit.allow(player) or not Check.islandId(island) or type(on) ~= "boolean" then
			return
		end
		local seat, pending = canAct(player)
		if not seat or not pending or not state.board then
			return
		end
		local index = table.find(pending.builds, island :: string)
		if not on then
			if index then
				table.remove(pending.builds, index)
			end
		elseif not index then
			local ok, reason = Rules.checkBuild(state.board :: Rules.Board, seat, island :: string, pending.builds, pending.forts)
			if not ok then
				notify(player, reason or "Can't launch a ship there")
				return
			end
			table.insert(pending.builds, island :: string)
		end
		send(player)
	end

	local function onPlanFort(player: Player, island: unknown, on: unknown)
		if not limit.allow(player) or not Check.islandId(island) or type(on) ~= "boolean" then
			return
		end
		local seat, pending = canAct(player)
		if not seat or not pending or not state.board then
			return
		end
		local index = table.find(pending.forts, island :: string)
		if not on then
			if index then
				table.remove(pending.forts, index)
			end
		elseif not index then
			local ok, reason = Rules.checkFort(state.board :: Rules.Board, seat, island :: string, pending.forts, pending.builds)
			if not ok then
				notify(player, reason or "Can't build a fort there")
				return
			end
			table.insert(pending.forts, island :: string)
		end
		send(player)
	end

	local function onReady(player: Player, on: unknown)
		if not limit.allow(player) or type(on) ~= "boolean" then
			return
		end
		local seat = canAct(player)
		if seat then
			state.seats[seat].ready = on
			broadcast()
		end
	end

	Remotes.get("GiveOrder").OnServerEvent:Connect(onGiveOrder)
	Remotes.get("PlanBuild").OnServerEvent:Connect(onPlanBuild)
	Remotes.get("PlanFort").OnServerEvent:Connect(onPlanFort)
	Remotes.get("Ready").OnServerEvent:Connect(onReady)
	MatchService._handlers = { GiveOrder = onGiveOrder, PlanBuild = onPlanBuild, PlanFort = onPlanFort, Ready = onReady }

	PactService.init({ state = state :: any, broadcast = broadcast, notify = notify, seatOf = seatOf, now = now })
	TalkService.init({
		seatOf = seatOf,
		running = function()
			return state.board ~= nil and state.phase ~= "lobby" and state.phase ~= "over"
		end,
	})

	Players.PlayerAdded:Connect(function(player)
		Analytics.onboarding(player, "Loaded")
		-- Back in a match they left: the AI captain gives their seat back (Rejoin).
		local running = Rejoin.matchRunning(state.phase, state.board ~= nil)
		if running and Rejoin.reclaim(state.seats :: any, player.UserId, player, player.DisplayName) then
			broadcast()
			return
		end
		send(player)
	end)
	Players.PlayerRemoving:Connect(function(player)
		firstOrder[player] = nil
		local seat = seatOf(player)
		if seat then
			-- An AI captain takes the seat for the rest of the match, with its pacts and promises.
			Rejoin.takeOver(state.seats[seat] :: any)
			PactService.onSeatLeft(seat)
			broadcast()
		end
	end)

	require(script.Parent.MatchDevTools).init(MatchService)
end

MatchService._handlers = {} :: { [string]: (...any) -> () }

return MatchService
