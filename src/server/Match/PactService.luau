--!strict
-- Pact offers and AI diplomacy, live (docs/PHASE2-SPEC.md 2.2, 6.8, 5.4). The pacts themselves live on the board
-- (Rules.addPact); this module holds what is only server state: open offers, declines, sent counts, the AI's timers
-- and what AI captains say. MatchService owns the match and gives this module its state through `init`.
--
-- Every delayed closure re-checks the match, the phase and the turn before it acts (lesson
-- bots-follow-the-old-world): a timer from an old turn never touches a new one.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Pacts = require(ReplicatedStorage.Shared.Pacts)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local Lines = require(ReplicatedStorage.Shared.Config.Lines)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local BotDiplomat = require(script.Parent.BotDiplomat)
local View = require(script.Parent.View)
local Check = require(script.Parent.Parent.Util.Check)
local RateLimit = require(script.Parent.Parent.Util.RateLimit)
local Analytics = require(script.Parent.Parent.Analytics)

local AI = Balance.AI

local PactService = {}

-- What MatchService shares (its own state table and helpers).
export type Seat = { kind: string, name: string, userId: number, player: Player?, ready: boolean }
export type Api = {
	state: {
		phase: string,
		endsAt: number,
		board: Rules.Board?,
		seats: { Seat },
		pending: { View.Pending },
		match: number,
	},
	broadcast: () -> (),
	notify: (Player, string) -> (),
	seatOf: (Player) -> number?,
	now: () -> number,
}

local api: Api = nil :: any
local open: { Pacts.Offer } = {}
local declined: { Pacts.Offer } = {}
local sent: { Pacts.Sent } = {}
local nextId = 1
local token = 0 -- bumped every turn start and lock: stale timers see a different token
local turnOf = 0
local rngTalk = Random.new()
local linesThisTurn = 0
local lastLeaderLine = -math.huge -- turn of the last gang-up line

local function seatName(seat: number): string
	local s = api.state.seats[seat]
	return if s then s.name else `Captain {seat}`
end

local function playerAt(seat: number): Player?
	local s = api.state.seats[seat]
	return if s and s.kind == "human" then s.player else nil
end

local function isHuman(seat: number): boolean
	return playerAt(seat) ~= nil
end

local function humans(): { [number]: boolean }
	local out: { [number]: boolean } = {}
	for i in api.state.seats do
		out[i] = isHuman(i)
	end
	return out
end

-- Is this still the orders phase of the turn the closure was made for?
local function current(t: number, match: number): boolean
	local board = api.state.board
	return t == token and api.state.match == match and api.state.phase == "orders" and board ~= nil and board.turn == turnOf
end

local function removeOpen(offer: Pacts.Offer)
	local i = table.find(open, offer)
	if i then
		table.remove(open, i)
	end
end

-- An AI line. Private lines go only to the human they are said to; public lines to everyone at the table.
local function say(seat: number, key: string, args: { [string]: any }, to: number?, delay: boolean?)
	local line = Lines.CAPTAIN[key]
	if not line or linesThisTurn >= AI.LINES_PER_TURN then
		return
	end
	if line.to == "private" and not (to and isHuman(to)) then
		return
	end
	linesThisTurn += 1
	local match = api.state.match
	local function fire()
		if api.state.match ~= match then
			return
		end
		local remote = Remotes.get("CaptainLine")
		if line.to == "private" then
			local player = playerAt(to :: number)
			if player then
				remote:FireClient(player, seat, key, args)
			end
		else
			remote:FireAllClients(seat, key, args)
		end
	end
	if delay == false then
		fire()
	else
		task.delay(1.5 + rngTalk:NextNumber() * 2.5, fire)
	end
end

local function toast(seat: number, text: string)
	local player = playerAt(seat)
	if player then
		api.notify(player, text)
	end
end

-- Is the offer still valid on the current board? Returns the reason if not.
local function valid(board: Rules.Board, offer: Pacts.Offer): (boolean, string?)
	if offer.turn ~= board.turn then
		return false, "That offer is from another turn"
	end
	if offer.kind == "peace" then
		return Pacts.checkPeace(board, offer.from, offer.to)
	end
	local ok, reason = Pacts.checkHelp(board, offer.from, offer.ship :: number, offer.island :: string, offer.to)
	if not ok then
		return false, reason
	end
	-- A human asker's ship must still have that move pending.
	if isHuman(offer.from) then
		local pending = api.state.pending[offer.from]
		local o = pending and pending.moves[offer.ship :: number]
		if not (o and o.kind == "move" and o.to == offer.island) then
			return false, "That ship no longer sails there"
		end
	end
	return true
end

-- An accepted offer goes on the board, with its side effects (2.2).
local function accept(offer: Pacts.Offer): (boolean, string?)
	local board = api.state.board
	if not board then
		return false, "No match"
	end
	local ok, reason = valid(board, offer)
	if not ok then
		return false, reason
	end
	local renewal: Pacts.Pact? = nil
	if offer.kind == "peace" then
		local _, _, r = Pacts.checkPeace(board, offer.from, offer.to)
		renewal = r
	end
	board = Rules.addPact(board, offer)
	api.state.board = board
	removeOpen(offer)
	if offer.kind == "peace" then
		if renewal then
			for _, seat in { offer.from, offer.to } do
				local other = if seat == offer.from then offer.to else offer.from
				toast(seat, `Peace with {seatName(other)} kept for 3 more turns`)
			end
			return true
		end
		-- Both humans' orders that would attack the new partner now hold.
		for _, seat in { offer.from, offer.to } do
			local other = if seat == offer.from then offer.to else offer.from
			local pending = api.state.pending[seat]
			if pending and isHuman(seat) then
				for _, id in Rules.shipIds(board) do
					local ship = board.ships[id]
					local o = pending.moves[id]
					if ship.owner == seat and o and Pacts.hostile(board, board.owners, ship, o) == other then
						pending.moves[id] = { kind = "hold" }
						local info = Map.get(ship.at)
						toast(seat, `Peace made: your ship at {if info then info.name else ship.at} now holds`)
					end
				end
				Analytics.onboarding(playerAt(seat) :: Player, "First pact")
			end
		end
		for _, player in Players:GetPlayers() do
			api.notify(player, `{seatName(offer.from)} and {seatName(offer.to)} made peace`)
		end
	else
		local helper = offer.to
		local pending = api.state.pending[helper]
		if pending and isHuman(helper) then
			local ship = Pacts.helperShip(board, helper, offer.ship :: number, offer.island :: string, pending.moves)
			if ship then
				pending.moves[ship] = { kind = "support", ship = offer.ship, to = offer.island }
			end
		end
		for _, seat in { offer.from, offer.to } do
			if isHuman(seat) then
				Analytics.onboarding(playerAt(seat) :: Player, "First pact")
			end
		end
		local info = Map.get(offer.island :: string)
		toast(offer.from, `{seatName(helper)} will help you take {if info then info.name else offer.island}`)
	end
	return true
end

local function decline(offer: Pacts.Offer)
	removeOpen(offer)
	table.insert(declined, offer)
end

-- An AI answers an offer addressed to it.
local function aiAnswer(offer: Pacts.Offer)
	local board = api.state.board :: Rules.Board
	local view = View.botBoard(board, offer.to)
	local yes, key = BotDiplomat.answer(view, offer.to, offer, rngTalk, BotDiplomat.draft(view, offer.to, rngTalk), {
		humans = humans(),
	})
	if yes and accept(offer) then
		say(offer.to, if offer.kind == "help" then "accept_help" else "accept_peace", {}, offer.from)
	else
		decline(offer)
		say(offer.to, key, {}, offer.from)
		toast(offer.from, `{seatName(offer.to)} said no`)
	end
end

-- Send an offer (from a human or an AI). Returns false and the reason if it isn't allowed.
local function propose(offer: Pacts.Offer): (boolean, string?)
	local board = api.state.board
	if not board then
		return false, "No match"
	end
	local ok, reason = valid(board, offer)
	if not ok then
		return false, reason
	end
	local toHuman = isHuman(offer.to)
	local allowed, why = Pacts.admit(open, offer, sent, declined, api.now(), toHuman)
	if not allowed then
		return false, why
	end
	offer.id = nextId
	nextId += 1
	table.insert(open, offer)
	table.insert(sent, { from = offer.from, at = api.now() })
	if not toHuman then
		local t, match = token, api.state.match
		local wait = if api.state.endsAt - api.now() < 3
			then 0
			else AI.ANSWER_DELAY[1] + rngTalk:NextNumber() * (AI.ANSWER_DELAY[2] - AI.ANSWER_DELAY[1])
		-- An AI proposer to an AI is answered at once; a human waits a moment, as if the captain reads it.
		if isHuman(offer.from) then
			task.delay(wait, function()
				if current(t, match) and table.find(open, offer) then
					aiAnswer(offer)
					api.broadcast()
				end
			end)
		else
			aiAnswer(offer)
		end
	end
	return true
end

-- An AI's offers for this turn, built from a fresh draft (its promises may have changed since orders began).
local function aiOffers(seat: number)
	local board = api.state.board :: Rules.Board
	local view = View.botBoard(board, seat)
	local draft = BotDiplomat.draft(view, seat, rngTalk)
	for _, offer in BotDiplomat.offers(view, seat, rngTalk, draft, { humans = humans() }) do
		local renewal = offer.kind == "peace" and Pacts.peaceBetween(board, offer.from, offer.to) ~= nil
		if propose(offer) and isHuman(offer.to) then
			if offer.kind == "help" then
				say(seat, "ask_help", { island = offer.island }, offer.to, false)
			else
				say(seat, if renewal then "renew" else "offer_peace", { to = offer.to }, offer.to, false)
			end
		end
	end
end

-- Orders start: fresh offer state, and each AI's offers on a timer (6-20 s in, so players read the board first).
function PactService.turnStart(match: number)
	local board = api.state.board :: Rules.Board
	open, declined, sent = {}, {}, {}
	token += 1
	turnOf = board.turn
	linesThisTurn = 0
	local t = token
	local dev = (api.state :: any).devScript -- a dev visual check (VisualScenarios): no AI offers when it asks for quiet
	if dev and dev.quiet then
		return
	end
	for i, seat in api.state.seats do
		if seat.kind == "bot" then
			local wait = AI.OFFER_DELAY[1] + rngTalk:NextNumber() * (AI.OFFER_DELAY[2] - AI.OFFER_DELAY[1])
			local orders = api.state.endsAt - api.now()
			wait = math.min(wait, math.max(0, orders - 4)) -- short dev timers: still before the lock
			task.delay(wait, function()
				if current(t, match) and api.state.seats[i].kind == "bot" then
					aiOffers(i)
					api.broadcast()
				end
			end)
		end
	end
end

-- The lock: every open offer closes, every timer is cancelled. No yields.
function PactService.lock()
	for _, offer in open do
		if isHuman(offer.from) then
			toast(offer.from, `{seatName(offer.to)} didn't answer in time`)
		end
	end
	open = {}
	token += 1
end

-- A human's order for a ship changed: an open help offer for it is withdrawn when it no longer sails there, and an
-- accepted one is off (it will be void at resolve).
function PactService.orderChanged(seat: number, shipId: number, order: Rules.Order?)
	local board = api.state.board
	if not board then
		return
	end
	local sails = function(island: string?): boolean
		return order ~= nil and order.kind == "move" and order.to == island
	end
	for i = #open, 1, -1 do
		local offer = open[i]
		if offer.kind == "help" and offer.from == seat and offer.ship == shipId and not sails(offer.island) then
			table.remove(open, i)
		end
	end
	for _, pact in board.pacts do
		if pact.kind == "help" and pact.from == board.turn and pact.a == seat and pact.ship == shipId and not sails(pact.island) then
			local info = Map.get(pact.island :: string)
			toast(seat, `Your help from {seatName(pact.b)} is off: that ship no longer sails to {if info then info.name else pact.island}`)
		end
	end
end

-- After the Tide: what AI captains say about broken and kept pacts, the gang-up and the fog.
function PactService.afterResolve(after: Rules.Board, events: { Rules.Event })
	linesThisTurn = 0
	for _, e in events do
		local breaker, victim = e.seat :: number, e.by :: number
		if e.kind == "broken" then
			if not isHuman(victim) and api.state.seats[victim] then
				say(victim, "betrayed", { captain = breaker })
			end
			if not isHuman(breaker) then
				if e.what == "peace" then
					say(breaker, "broke_peace", {})
				else
					say(breaker, "broke_help", {}, victim)
				end
			end
		elseif e.kind == "kept" and not isHuman(victim) and isHuman(breaker) then
			say(victim, "thanks_kept", { to = breaker }, breaker) -- e.seat = the helper, e.by = the asker
		end
	end
	if after.over then
		return
	end
	local leader, gang = BotDiplomat.leader(after)
	if gang and after.turn - lastLeaderLine >= 3 then
		for i, seat in api.state.seats do
			if seat.kind == "bot" and i ~= leader then
				lastLeaderLine = after.turn
				say(i, "leader", { captain = leader })
				break
			end
		end
	end
	if Pacts.isFogTurn(after.turn) then
		for i, seat in api.state.seats do
			if seat.kind == "bot" then
				say(i, "fog", {})
				break
			end
		end
	end
end

-- A seat left: its open offers close (its pacts stay on the board; the AI that takes over inherits them).
function PactService.onSeatLeft(seat: number)
	for i = #open, 1, -1 do
		if open[i].from == seat or open[i].to == seat then
			table.remove(open, i)
		end
	end
end

-- A new match.
function PactService.reset()
	open, declined, sent = {}, {}, {}
	token += 1
	nextId = 1
	rngTalk = Random.new()
	lastLeaderLine = -math.huge
end

function PactService.openOffers(): { Pacts.Offer }
	return open
end

-- For DevTools: an AI's offers right now (`kind` nil = whatever it wants; else only that kind, to `to`).
function PactService.botOffer(seat: number, kind: string, to: number): string
	local board = api.state.board
	if not board or api.state.phase ~= "orders" then
		return "only in the orders phase"
	end
	local offer: Pacts.Offer = { id = 0, kind = kind, from = seat, to = to, turn = board.turn }
	if kind == "help" then
		-- The first ship of the AI next to an island of someone else that `to` can help into.
		for _, id in Rules.shipIds(board) do
			local ship = board.ships[id]
			if ship.owner == seat then
				for _, n in Map.neighbours(ship.at) do
					if board.owners[n] ~= seat and (Pacts.checkHelp(board, seat, id, n, to)) then
						offer.ship, offer.island = id, n
						break
					end
				end
			end
			if offer.ship then
				break
			end
		end
		if not offer.ship then
			return "no help this AI could ask you for now"
		end
	end
	local ok, reason = propose(offer)
	if ok then
		if kind == "help" then
			say(seat, "ask_help", { island = offer.island }, to, false)
		else
			say(seat, "offer_peace", { to = to }, to, false)
		end
		api.broadcast()
		return `offer {offer.id} sent`
	end
	return `refused: {reason}`
end

function PactService.init(shared: Api)
	api = shared
	local limit = RateLimit.new(0.5, 3)

	local function onPropose(player: Player, toSeat: unknown, kind: unknown, shipId: unknown)
		if not limit.allow(player) then
			return
		end
		local state = api.state
		if not Check.int(toSeat, 1, #state.seats) or (kind ~= "peace" and kind ~= "help") then
			return
		end
		local seat = api.seatOf(player)
		local board = state.board
		if not seat or state.phase ~= "orders" or not board or toSeat == seat then
			return
		end
		local offer: Pacts.Offer = { id = 0, kind = kind :: string, from = seat, to = toSeat :: number, turn = board.turn }
		if kind == "help" then
			if View.fogged(board) then
				api.notify(player, "No help in the fog")
				return
			end
			if not Check.int(shipId, 1, 1e6) then
				return
			end
			local o = state.pending[seat] and state.pending[seat].moves[shipId :: number]
			local ship = board.ships[shipId :: number]
			if not ship or ship.owner ~= seat or not o or o.kind ~= "move" then
				api.notify(player, "Give that ship a move first")
				return
			end
			offer.ship, offer.island = shipId :: number, o.to
		end
		local ok, reason = propose(offer)
		if not ok then
			api.notify(player, reason or "Can't offer that")
		end
		api.broadcast()
	end

	local function onAnswer(player: Player, offerId: unknown, yes: unknown)
		if not limit.allow(player) then
			return
		end
		if not Check.int(offerId, 1, 1e9) or type(yes) ~= "boolean" then
			return
		end
		local seat = api.seatOf(player)
		local board = api.state.board
		if not seat or api.state.phase ~= "orders" or not board then
			return
		end
		local offer: Pacts.Offer? = nil
		for _, o in open do
			if o.id == offerId and o.to == seat and o.turn == board.turn then
				offer = o
			end
		end
		if not offer then
			return
		end
		if yes then
			local ok, reason = accept(offer)
			if not ok then
				api.notify(player, reason or "That can't be agreed now")
				decline(offer)
			end
		else
			decline(offer)
			toast(offer.from, `{seatName(seat)} said no`)
		end
		api.broadcast()
	end

	Remotes.get("ProposePact").OnServerEvent:Connect(onPropose)
	Remotes.get("AnswerPact").OnServerEvent:Connect(onAnswer)
	PactService._handlers = { ProposePact = onPropose, AnswerPact = onAnswer }
end

PactService._handlers = {} :: { [string]: (...any) -> () }

return PactService
