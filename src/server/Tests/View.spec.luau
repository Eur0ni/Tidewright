--!strict
-- View (src/server/Match/View.luau): fog turns, sight, the allowlist payload, the event filter, the bot view, the
-- GiveOrder visibility check and the audit (docs/PHASE2-SPEC.md 4 and 9.2). The big checks run on 40 seeded AI
-- matches with random peace and help deals, fog on turns 4 and 8.
-- Lanes used here (Config/Map):
--   H1: R1 C1 C6 | R1: H1 C1 C6 R2 R6 G1 | C1: H1 H2 R1 R2 | G2: R3 R4 G1 G3 | H3: R3 C2 C3 | C6: H1 H6 R1 R6

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Pacts = require(ReplicatedStorage.Shared.Pacts)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local View = require(script.Parent.Parent.Match.View)
local BotCaptain = require(script.Parent.Parent.Match.BotCaptain)

-- Swaps the fog turns for one check (no yields inside, so a live match never sees the swap).
local B = Balance :: any
local function withFog(turns: { number }, fn: () -> ())
	local old = B.FOG_TURNS
	B.FOG_TURNS = turns
	local ok, err = pcall(fn)
	B.FOG_TURNS = old
	if not ok then
		error(err, 0)
	end
end

-- A board with no ships and no owners; `ships` = { {seat, island}, ... } get ids 1, 2, 3... and own their island.
local function board(ships: { { any } }, turn: number?): Rules.Board
	local b = Rules.newBoard(6)
	b.ships = {}
	b.nextShip = 1
	b.turn = turn or 1
	for id in b.owners do
		b.owners[id] = 0
	end
	for _, entry in ships do
		local seat, island = entry[1] :: number, entry[2] :: string
		b.ships[b.nextShip] = { id = b.nextShip, owner = seat, at = island }
		b.owners[island] = seat
		b.nextShip += 1
	end
	return b
end

local function peace(b: Rules.Board, x: number, y: number): Rules.Board
	return Rules.addPact(b, { id = 0, kind = "peace", from = x, to = y, turn = b.turn })
end
local function help(b: Rules.Board, asker: number, ship: number, island: string, helper: number): Rules.Board
	return Rules.addPact(b, { id = 0, kind = "help", from = asker, to = helper, turn = b.turn, ship = ship, island = island })
end

local SEATS: { View.SeatInfo } = {}
for i = 1, 6 do
	SEATS[i] = { kind = "bot", name = `Captain {i}`, userId = 0, ready = true }
end

local function noOrders(): { View.Pending }
	local list = {}
	for i = 1, 6 do
		list[i] = { moves = {}, builds = {}, forts = {} }
	end
	return list
end

local function snap(
	phase: string,
	b: Rules.Board?,
	before: Rules.Board?,
	events: { Rules.Event }?,
	pending: { View.Pending }?,
	offers: { Pacts.Offer }?
): View.Snapshot
	return {
		phase = phase,
		endsAt = 100,
		serial = 7,
		match = 3,
		board = b,
		before = before,
		events = events or {},
		seats = SEATS,
		pending = pending or noOrders(),
		offers = offers or {},
	}
end

local function ids(ships: { any }): { number }
	local list = {}
	for _, ship in ships do
		table.insert(list, ship.id)
	end
	table.sort(list)
	return list
end

local function sorted(sight: View.Sight): { string }
	local list = {}
	for island in sight do
		table.insert(list, island)
	end
	table.sort(list)
	return list
end

local function total(b: Rules.Board): number
	local n = 0
	for _ in b.ships do
		n += 1
	end
	return n
end

local function deepCopy(value: any): any
	if type(value) ~= "table" then
		return value
	end
	local out = {}
	for k, v in value do
		out[k] = deepCopy(v)
	end
	return out
end

-- Can this go through a RemoteEvent unchanged? Every table is a list or has only string keys; no NaN, inf or
-- functions. Returns the path to the first bad value.
local function wireSafe(value: any, where: string): (boolean, string?)
	local function bad(v: any): string?
		local kind = type(v)
		if kind == "number" then
			return if v == v and v ~= math.huge and v ~= -math.huge then nil else ""
		elseif kind == "string" or kind == "boolean" then
			return nil
		elseif kind ~= "table" then
			return ""
		end
		local n, strings = 0, 0
		for k in v do
			n += 1
			if type(k) == "string" then
				strings += 1
			end
		end
		if strings ~= n and not (strings == 0 and n == #v) then
			return " (mixed keys or holes)"
		end
		for k, item in v do
			local found = bad(item)
			if found then
				return `.{tostring(k)}{found}`
			end
		end
		return nil
	end
	local found = bad(value)
	return found == nil, if found then where .. found else nil
end

local function pick(list: { Rules.Event }, indices: { number }, edit: ((number, Rules.Event) -> ())?): { Rules.Event }
	local out = {}
	for _, i in indices do
		local e = table.clone(list[i])
		if edit then
			edit(i, e)
		end
		table.insert(out, e)
	end
	return out
end

-- Every ship with a legal order (Rules.checkOrder, not View's sight) that moves into, blockades or supports an
-- attack on an island of each seat.
local function threats(b: Rules.Board): { [number]: { number } }
	local out: { [number]: { number } } = {}
	for seat = 1, b.seats do
		out[seat] = {}
	end
	local shipIds = Rules.shipIds(b)
	-- The ships that could be helped into or on each island: on it or one lane away (a support's place rule).
	local near: { [string]: { number } } = {}
	for _, info in Map.ISLANDS do
		near[info.id] = {}
		for _, id in shipIds do
			local at = b.ships[id].at
			if at == info.id or Map.adjacent(at, info.id) then
				table.insert(near[info.id], id)
			end
		end
	end
	for _, id in shipIds do
		local ship = b.ships[id]
		local hits: { [number]: boolean } = {}
		for _, info in Map.ISLANDS do
			local x = info.id
			local owner = b.owners[x]
			if owner ~= 0 and owner ~= ship.owner and not hits[owner] then
				local can = Rules.checkOrder(b, ship.owner, id, { kind = "move", to = x })
					or Rules.checkOrder(b, ship.owner, id, { kind = "blockade", to = x })
				if not can then
					for _, other in near[x] do
						if other ~= id and Rules.checkOrder(b, ship.owner, id, { kind = "support", ship = other, to = x }) then
							can = true
							break
						end
					end
				end
				if can then
					hits[owner] = true
					table.insert(out[owner], id)
				end
			end
		end
	end
	return out
end

-- 40 AI matches (Phase 1 AI on View.botBoard, fog on turns 4 and 8) with random peace deals, help promises (kept
-- 70% of the time) and open offers. Each turn gives an orders snapshot (the board as at the lock) and a Tide
-- snapshot (the resolved board, the board before it, every event).
type Played = { orders: { View.Snapshot }, tides: { View.Snapshot } }

local function playMatch(seed: number): Played
	local rng = Random.new(seed)
	local talk = Random.new(seed + 7919)
	local b = Rules.newBoard(6)
	local played: Played = { orders = {}, tides = {} }
	local before: Rules.Board? = nil
	local lastEvents: { Rules.Event } = {}
	local nextOffer = 1
	while not b.over do
		for _ = 1, 2 do
			local x, y = talk:NextInteger(1, 6), talk:NextInteger(1, 6)
			if talk:NextNumber() < 0.4 and (Pacts.checkPeace(b, x, y)) then
				b = peace(b, x, y)
			end
		end
		local pending: { View.Pending } = {}
		local orders: Rules.Orders = { moves = {}, builds = {} }
		for seat = 1, 6 do
			local plan = BotCaptain.plan(View.botBoard(b, seat), seat, rng)
			pending[seat] = { moves = plan.moves, builds = plan.builds, forts = {} }
			for shipId, o in plan.moves do
				assert(Rules.checkOrder(b, seat, shipId, o), `bot {seat} gave a bad order to ship {shipId}`)
				orders.moves[shipId] = o
			end
			orders.builds[seat] = plan.builds
		end
		local offers: { Pacts.Offer } = {}
		for _, id in Rules.shipIds(b) do
			local o = orders.moves[id]
			local roll = talk:NextNumber()
			if o and o.kind == "move" and roll < 0.4 then
				local ship = b.ships[id]
				local to = o.to :: string
				local candidates = Pacts.helpCandidates(b, ship.owner, id, to) -- empty in the fog
				if #candidates > 0 then
					local helper = candidates[talk:NextInteger(1, #candidates)]
					if roll < 0.3 then
						b = help(b, ship.owner, id, to, helper)
						local keeper = Pacts.helperShip(b, helper, id, to, pending[helper].moves)
						local keep: Rules.Order = { kind = "support", ship = id, to = to }
						if keeper and talk:NextNumber() < 0.7 and Rules.checkOrder(b, helper, keeper, keep) then
							orders.moves[keeper] = keep
							pending[helper].moves[keeper] = keep
						end
					else
						table.insert(offers, { id = nextOffer, kind = "help", from = ship.owner, to = helper, turn = b.turn, ship = id, island = to })
						nextOffer += 1
					end
				end
			end
		end
		for _ = 1, 3 do
			local x, y = talk:NextInteger(1, 6), talk:NextInteger(1, 6)
			if (Pacts.checkPeace(b, x, y)) then
				table.insert(offers, { id = nextOffer, kind = "peace", from = x, to = y, turn = b.turn })
				nextOffer += 1
			end
		end
		table.insert(played.orders, snap("orders", b, before, lastEvents, pending, offers))
		local after, events = Rules.resolve(b, orders)
		table.insert(played.tides, snap(if after.over then "over" else "tide", after, b, events))
		before, lastEvents, b = b, events, after
	end
	return played
end

local cache: { Played }? = nil
local function matches(): { Played }
	if not cache then
		local list = {}
		withFog({ 4, 8 }, function()
			for seed = 1, 40 do
				table.insert(list, playMatch(seed))
			end
		end)
		cache = list
	end
	return cache :: { Played }
end

return function(t)
	local expect = t.expect

	t.test("FOG_TURNS: checked at load; sorted whole turns from 2 to 12, never two in a row; {} is no fog", function()
		expect.truthy((View.checkFogTurns())) -- the real list (View checked it when it loaded, too)
		for _, ok in { {}, { 4, 8 }, { 2 }, { 12 }, { 2, 4, 6, 8, 10, 12 } } do
			expect.truthy((View.checkFogTurns(ok)))
		end
		local function reason(list: any): string?
			local ok, why = View.checkFogTurns(list)
			expect.falsy(ok)
			return why
		end
		local range = `Fog turns must be from 2 to {Balance.MAX_TURNS}`
		expect.equal(reason({ 8, 4 }), "Fog turns must be sorted")
		expect.equal(reason({ 4, 4 }), "Fog turns must be sorted")
		expect.equal(reason({ 4, 5 }), "Fog turns can't be next to each other")
		expect.equal(reason({ 1 }), range)
		expect.equal(reason({ 0, 4 }), range)
		expect.equal(reason({ 4, Balance.MAX_TURNS + 1 }), range)
		expect.equal(reason({ 4.5 }), "Fog turns must be whole turns")
		expect.equal(reason({ "4" }), "Fog turns must be whole turns")
		expect.equal(reason({ 0 / 0 }), "Fog turns must be whole turns")
		expect.equal(reason({ turn = 4 }), "Fog turns must be a list")
		expect.equal(reason(4), "Fog turns must be a list")
		-- DevTools swaps the list, then checks the live one.
		local b = Rules.newBoard(6)
		b.turn = 2
		withFog({ 2 }, function()
			expect.truthy((View.checkFogTurns()))
			expect.truthy(View.fogged(b))
		end)
		withFog({ 3, 4 }, function()
			expect.falsy((View.checkFogTurns()))
		end)
	end)

	t.test("fogged: keyed to the board's turn, never once the match is over; {} turns it off", function()
		withFog({ 4, 8 }, function()
			local b = Rules.newBoard(6)
			for turn = 1, Balance.MAX_TURNS do
				b.turn = turn
				expect.equal(View.fogged(b), turn == 4 or turn == 8)
			end
			b.turn = 8
			b.over = true
			expect.falsy(View.fogged(b))
		end)
		withFog({}, function()
			local b = Rules.newBoard(6)
			b.turn = 4
			expect.falsy(View.fogged(b))
		end)
	end)

	t.test("sight: seat 1 on a new board sees 7 islands; an onlooker sees nothing; it follows the flags", function()
		local b = Rules.newBoard(6)
		expect.deepEqual(sorted(View.sight(b, 1)), { "C1", "C6", "G1", "H1", "R1", "R2", "R6" })
		expect.deepEqual(View.sight(b, 0), {})
		expect.deepEqual(View.sight(b, 7), {})
		b.owners.C1 = 1
		expect.deepEqual(sorted(View.sight(b, 1)), { "C1", "C6", "G1", "H1", "H2", "R1", "R2", "R6" })
	end)

	t.test("payload, clear turn: every ship, no nextShip/nextPact, help pacts and offers only for their seats", function()
		withFog({ 4, 8 }, function()
			-- Ships 1 H1 (seat 1), 2 R1 (1), 3 R2 (2), 4 R3 (3), 5 R4 (4), 6 G2 (5). Turn 3: clear, fog next turn.
			local b = board({ { 1, "H1" }, { 1, "R1" }, { 2, "R2" }, { 3, "R3" }, { 4, "R4" }, { 5, "G2" } }, 3)
			b.forts.R1 = true
			b = peace(b, 1, 2)
			b = help(b, 3, 4, "G2", 4) -- seat 3's ship at R3 sails to G2; seat 4 helps
			local offers: { Pacts.Offer } = {
				{ id = 1, kind = "peace", from = 2, to = 1, turn = 3 },
				{ id = 2, kind = "peace", from = 1, to = 5, turn = 3 },
				{ id = 3, kind = "help", from = 5, to = 6, turn = 3, ship = 6, island = "R4" },
			}
			local pending = noOrders()
			pending[1] = { moves = { [2] = { kind = "move", to = "C1" }, [3] = { kind = "hold" } }, builds = { "H1" }, forts = {} }
			local tideEvents: { Rules.Event } = { { kind = "income", seat = 1, amount = 4 } }
			local s = snap("orders", b, Rules.newBoard(6), tideEvents, pending, offers)

			local p1 = View.payload(s, 1)
			expect.equal(p1.mySeat, 1)
			expect.equal(p1.serial, 7)
			expect.deepEqual(ids(p1.board.ships), { 1, 2, 3, 4, 5, 6 })
			expect.equal(p1.board.nextShip, nil)
			expect.equal(p1.board.nextPact, nil)
			expect.deepEqual(p1.board.forts, { "R1" })
			expect.equal(#p1.board.pacts, 1)
			expect.equal(p1.board.pacts[1].kind, "peace")
			expect.deepEqual(p1.offers, { { id = 1, kind = "peace", from = 2, to = 1 } })
			expect.deepEqual(p1.sent, { { id = 2, kind = "peace", from = 1, to = 5 } })
			-- Only my own ships' orders (ship 3 is seat 2's), and nothing from the last Tide in the orders phase.
			expect.deepEqual(p1.mine, { moves = { { ship = 2, kind = "move", to = "C1" } }, builds = { "H1" }, forts = {} })
			expect.deepEqual(p1.events, {})
			expect.equal(p1.before, nil)
			expect.equal(p1.fog, nil)
			expect.equal(p1.fogNext, true)
			expect.deepEqual(p1.shipCounts, { 2, 1, 1, 1, 1, 0 })
			expect.deepEqual(p1.standings, Rules.standings(b))
			expect.deepEqual(p1.seats[1], { kind = "bot", name = "Captain 1", userId = 0, ready = true })

			-- The help pact goes only to its two seats; help offers only to theirs.
			expect.equal(#View.payload(s, 3).board.pacts, 2)
			expect.equal(#View.payload(s, 4).board.pacts, 2)
			expect.deepEqual(View.payload(s, 6).offers, { { id = 3, kind = "help", from = 5, to = 6, ship = 6, island = "R4" } })
			expect.deepEqual(View.payload(s, 5).sent, { { id = 3, kind = "help", from = 5, to = 6, ship = 6, island = "R4" } })
			local p0 = View.payload(s, 0)
			expect.equal(#p0.board.pacts, 1)
			expect.deepEqual(p0.offers, {})
			expect.deepEqual(p0.sent, {})
			expect.equal(p0.mine, nil)
			for seat = 0, 6 do
				local ok, problems = View.audit(View.payload(s, seat), b, seat, s)
				expect.truthy(ok)
				expect.deepEqual(problems, {})
			end

			-- The Tide: events (privacy only) and the full board before it; no orders.
			local tide = snap("tide", b, Rules.newBoard(6), tideEvents, pending, offers)
			local t1 = View.payload(tide, 1)
			expect.deepEqual(t1.events, tideEvents)
			expect.deepEqual(View.payload(tide, 2).events, {})
			expect.equal(#t1.before.ships, 12)
			expect.equal(t1.mine, nil)
			expect.truthy((View.audit(t1, b, 1, tide)))

			-- The client decodes it with Rules.fromWire, as before.
			local back = Rules.fromWire(p1.board)
			expect.equal(back.ships[4].at, "R3")
			expect.equal(back.nextShip, 7)
			expect.truthy(back.forts.R1)
			expect.equal(#back.pacts, 1)
			expect.deepEqual(back.breaks, {})

			-- Built from scratch: changing the payload changes nothing on the server.
			p1.board.owners.H1 = 6
			p1.board.coin[1] = 99
			p1.board.ships[1].at = "G3"
			table.insert(p1.board.pacts, { id = 9 })
			table.insert(p1.standings, 9)
			expect.equal(b.owners.H1, 1)
			expect.equal(b.coin[1], Balance.START_COIN)
			expect.equal(b.ships[1].at, "H1")
			expect.equal(#b.pacts, 2)
			expect.truthy(wireSafe(View.payload(s, 1), "payload"))
			expect.truthy(wireSafe(t1, "payload"))
		end)
	end)

	t.test("payload, fog window: own ships and ships in sight; counts and standings from the full board", function()
		withFog({ 4, 8 }, function()
			-- Ships 1 H1 (seat 1), 2 R1 (1), 3 R2 (2), 4 H3 (3), 5 G2 (4), 6 C6 (6). Seat 1 sees R2 and C6 only.
			local b = board({ { 1, "H1" }, { 1, "R1" }, { 2, "R2" }, { 3, "H3" }, { 4, "G2" }, { 6, "C6" } }, 4)
			b.forts.G2 = true
			b.breaks = { { turn = 2, breaker = 3, victim = 2, what = "peace" } }
			b = peace(b, 1, 3) -- peace is made in the fog too
			local before = board({ { 1, "H1" }, { 1, "R1" }, { 2, "R2" }, { 3, "R3" }, { 4, "G2" }, { 6, "C6" } }, 3)
			local s = snap("tide", b, before)

			local p1 = View.payload(s, 1)
			expect.deepEqual(ids(p1.board.ships), { 1, 2, 3, 6 })
			expect.deepEqual(p1.shipCounts, { 2, 1, 1, 1, 0, 1 })
			expect.deepEqual(p1.standings, Rules.standings(b))
			expect.deepEqual(p1.fog, { sight = { "C1", "C6", "G1", "H1", "R1", "R2", "R6" } })
			expect.equal(p1.fogNext, false)
			-- Public in the fog: flags, forts, coin, peace and breaks.
			expect.deepEqual(p1.board.forts, { "G2" })
			expect.equal(p1.board.owners.H3, 3)
			expect.deepEqual(p1.board.coin, b.coin)
			expect.equal(#p1.board.pacts, 1)
			expect.deepEqual(p1.board.breaks, b.breaks)
			-- before is B(T-1): a clear board, sent in full.
			expect.equal(p1.before.turn, 3)
			expect.deepEqual(ids(p1.before.ships), { 1, 2, 3, 4, 5, 6 })

			expect.deepEqual(ids(View.payload(s, 3).board.ships), { 4 })
			expect.deepEqual(ids(View.payload(s, 4).board.ships), { 5 })
			-- Your own ships always show, even off your islands (the 1.2 invariant says never, a DevTools board may).
			local odd = Rules.copy(b)
			odd.ships[7] = { id = 7, owner = 1, at = "G3" }
			odd.nextShip = 8
			expect.deepEqual(ids(View.payload(snap("orders", odd), 1).board.ships), { 1, 2, 3, 6, 7 })
			expect.truthy(View.botBoard(odd, 1).ships[7] ~= nil)
			expect.truthy((View.checkShip(odd, 1, 7)))
			local p0 = View.payload(s, 0)
			expect.deepEqual(p0.board.ships, {})
			expect.deepEqual(p0.fog, { sight = {} })
			expect.deepEqual(p0.shipCounts, { 2, 1, 1, 1, 0, 1 })
			for seat = 0, 6 do
				local ok, problems = View.audit(View.payload(s, seat), b, seat, s)
				expect.truthy(ok)
				expect.deepEqual(problems, {})
			end

			-- A `before` that isn't the clear B(T-1) is never sent in a fog window.
			expect.equal(View.payload(snap("tide", b, b), 1).before, nil)
			expect.equal(View.payload(snap("tide", b, board({}, 2)), 1).before, nil)
			-- Orders in the fog: no before, no events; still filtered.
			local orders = View.payload(snap("orders", b, before, { { kind = "win", seat = 1 } }), 1)
			expect.equal(orders.before, nil)
			expect.deepEqual(orders.events, {})
			expect.deepEqual(ids(orders.board.ships), { 1, 2, 3, 6 })
			-- Over: the fog is gone and everything shows.
			local over = Rules.copy(b)
			over.over = true
			local shown = View.payload(snap("over", over, before), 1)
			expect.deepEqual(ids(shown.board.ships), { 1, 2, 3, 4, 5, 6 })
			expect.equal(shown.fog, nil)
			expect.equal(shown.before.turn, 3)
		end)
	end)

	-- Seat 1's sight on the fog board above: C1 C6 G1 H1 R1 R2 R6.
	local SIGHT1: View.Sight = { C1 = true, C6 = true, G1 = true, H1 = true, R1 = true, R2 = true, R6 = true }
	local EVENTS: { Rules.Event } = {
		{ kind = "kept", seat = 3, by = 4, pact = 2, what = "help", island = "G2" }, -- 1
		{ kind = "broken", seat = 4, by = 3, pact = 3, what = "help", island = "G2" }, -- 2
		{ kind = "broken", seat = 2, by = 1, pact = 1, what = "peace", island = "R1" }, -- 3
		{ kind = "cut", ship = 5, seat = 4, island = "R4" }, -- 4: out of sight
		{ kind = "cut", ship = 3, seat = 2, island = "R2" }, -- 5
		{ kind = "move", ship = 2, seat = 1, from = "R1", to = "G2" }, -- 6: seat 1's own, into the mist
		{ kind = "move", ship = 4, seat = 3, from = "R3", to = "G2" }, -- 7: out of sight
		{ kind = "move", ship = 3, seat = 2, from = "R2", to = "C1" }, -- 8
		{ kind = "bounce", ship = 6, seat = 5, from = "G2", to = "G1" }, -- 9: from out of sight
		{ kind = "bounce", ship = 7, seat = 6, from = "C6", to = "R1" }, -- 10
		{ kind = "pushed", ship = 10, seat = 4, from = "G1", to = "G2" }, -- 11: out of sight
		{ kind = "pushed", ship = 11, seat = 6, from = "R6", to = "C6" }, -- 12
		{ kind = "sunk", ship = 8, seat = 5, island = "R6" }, -- 13
		{ kind = "sunk", ship = 12, seat = 5, island = "R4" }, -- 14: out of sight
		{ kind = "capture", ship = 4, seat = 3, island = "G2", by = 5 }, -- 15: the flag shows, the ship doesn't
		{ kind = "capture", ship = 3, seat = 2, island = "C1", by = 0 }, -- 16
		{ kind = "razed", island = "G2", seat = 3, by = 5 }, -- 17
		{ kind = "blockade", ship = 9, seat = 2, from = "R2", island = "R3", by = 3, amount = 1 }, -- 18
		{ kind = "blockade", ship = 13, seat = 3, from = "R3", island = "R2", by = 2, amount = 1 }, -- 19: from out
		{ kind = "build", ship = 14, seat = 3, island = "H3" }, -- 20: out of sight
		{ kind = "build", ship = 15, seat = 6, island = "H6" }, -- 21: out of sight
		{ kind = "fort", seat = 4, island = "R4", amount = 6 }, -- 22
		{ kind = "income", seat = 1, amount = 4 }, -- 23
		{ kind = "income", seat = 2, amount = 3 }, -- 24
		{ kind = "trade", seat = 1, by = 2, amount = 1 }, -- 25
		{ kind = "trade", seat = 2, by = 1, amount = 1 }, -- 26
		{ kind = "expired", seat = 1, by = 2, pact = 1, what = "peace" }, -- 27
		{ kind = "win", seat = 3 }, -- 28
		{ kind = "secret", seat = 1, island = "H3" }, -- 29: not a known kind
	}

	t.test("events, every turn: kept and a broken help's island only to their seats; income and trade to their own", function()
		local function helpIsland(i: number, e: Rules.Event)
			if i == 2 then
				e.island = nil
			end
		end
		local all = {}
		for i = 2, 28 do
			if i ~= 24 and i ~= 26 then
				table.insert(all, i)
			end
		end
		expect.deepEqual(View.events(EVENTS, 1, nil), pick(EVENTS, all, helpIsland))
		-- The two seats of the help pacts get them in full.
		local three = View.events(EVENTS, 3, nil)
		expect.deepEqual(three[1], EVENTS[1])
		expect.deepEqual(three[2], EVENTS[2])
		local four = View.events(EVENTS, 4, nil)
		expect.deepEqual(four[1], EVENTS[1])
		expect.deepEqual(four[2], EVENTS[2])
		-- Coin lines go to their own seat only.
		local two = View.events(EVENTS, 2, nil)
		local coinLines = {}
		for _, e in two do
			if e.kind == "income" or e.kind == "trade" then
				table.insert(coinLines, e)
			end
		end
		expect.deepEqual(coinLines, { EVENTS[24], EVENTS[26] })
		-- An onlooker: no private lines at all.
		expect.deepEqual(View.events(EVENTS, 0, nil), pick(EVENTS, { 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 27, 28 }, helpIsland))
	end)

	t.test("events in the fog: the 4.4 table; seat 1's own events always in full; an onlooker sees no ship", function()
		expect.deepEqual(
			View.events(EVENTS, 1, SIGHT1),
			pick(EVENTS, { 2, 3, 5, 6, 8, 10, 12, 13, 15, 16, 17, 18, 22, 23, 25, 27, 28 }, function(i, e)
				if i == 2 then
					e.island = nil
				elseif i == 15 then
					e.ship = nil
				end
			end)
		)
		expect.deepEqual(
			View.events(EVENTS, 0, {}),
			pick(EVENTS, { 2, 3, 15, 16, 17, 22, 27, 28 }, function(i, e)
				if i == 2 or i == 3 then
					e.island = nil
				elseif i == 15 or i == 16 then
					e.ship = nil
				end
			end)
		)
		-- The events passed in are never changed.
		expect.equal(EVENTS[15].ship, 4)
		expect.equal(EVENTS[2].island, "G2")
	end)

	t.test("events in the fog: a bounce or cut of a ship then pushed out of sight is not sent", function()
		local list: { Rules.Event } = {
			{ kind = "cut", ship = 7, seat = 6, island = "C6" },
			{ kind = "cut", ship = 5, seat = 2, island = "C1" },
			{ kind = "bounce", ship = 3, seat = 2, from = "R2", to = "R1" },
			{ kind = "pushed", ship = 3, seat = 2, from = "R2", to = "R3" }, -- out of sight
			{ kind = "pushed", ship = 7, seat = 6, from = "C6", to = "R6" }, -- in sight
			{ kind = "pushed", ship = 5, seat = 2, from = "C1", to = "H2" }, -- out of sight
		}
		expect.deepEqual(View.events(list, 1, SIGHT1), pick(list, { 1, 5 }))
		expect.deepEqual(View.events(list, 1, nil), list)
		expect.deepEqual(View.events(list, 2, {}), pick(list, { 2, 3, 4, 6 })) -- seat 2's own, even seeing nothing
	end)

	t.test("botBoard: hidden ships go in the fog, other pairs' help pacts always; the true board stays whole", function()
		withFog({ 4, 8 }, function()
			local fogged = board({ { 1, "H1" }, { 1, "R1" }, { 2, "R2" }, { 3, "H3" }, { 4, "G2" }, { 6, "C6" } }, 4)
			local view = View.botBoard(fogged, 1)
			expect.deepEqual(ids(view.ships), { 1, 2, 3, 6 })
			expect.deepEqual(ids(View.botBoard(fogged, 0).ships), {})
			expect.equal(total(fogged), 6)
			expect.deepEqual(view.owners, fogged.owners)
			-- A bot planning on its view gives orders that hold on the true board.
			local plan = BotCaptain.plan(view, 1, Random.new(5))
			for shipId, o in plan.moves do
				expect.truthy((Rules.checkOrder(fogged, 1, shipId, o)))
			end

			local clear = board({ { 1, "H1" }, { 1, "R1" }, { 2, "R2" }, { 3, "R3" }, { 4, "R4" }, { 5, "G2" } }, 3)
			clear = peace(clear, 1, 2)
			clear = help(clear, 3, 4, "G2", 4)
			local one = View.botBoard(clear, 1)
			expect.equal(total(one), 6)
			expect.equal(#one.pacts, 1)
			expect.equal(one.pacts[1].kind, "peace")
			expect.equal(#View.botBoard(clear, 3).pacts, 2)
			expect.equal(#View.botBoard(clear, 4).pacts, 2)
			expect.equal(#clear.pacts, 2)
		end)
	end)

	t.test("GiveOrder visibility: a hidden ship and a missing id get the same text; seen and own ships pass", function()
		withFog({ 4, 8 }, function()
			local fogged = board({ { 1, "H1" }, { 1, "R1" }, { 2, "R2" }, { 3, "H3" }, { 4, "G2" }, { 6, "C6" } }, 4)
			for _, id in { 4, 5, 99, 0, -1, 0 / 0, "4", nil :: any } do
				local ok, reason = View.checkShip(fogged, 1, id)
				expect.falsy(ok)
				expect.equal(reason, "Pick a ship you can see")
			end
			expect.truthy((View.checkShip(fogged, 1, 3))) -- R2, next to R1
			expect.truthy((View.checkShip(fogged, 1, 6))) -- C6
			expect.truthy((View.checkShip(fogged, 1, 1))) -- my own
			expect.truthy((View.checkShip(fogged, 4, 5))) -- my own, far from everyone
			-- In a clear turn every ship can be seen; a missing one still gets the same text.
			local clear = Rules.copy(fogged)
			clear.turn = 3
			expect.truthy((View.checkShip(clear, 1, 4)))
			local ok, reason = View.checkShip(clear, 1, 99)
			expect.falsy(ok)
			expect.equal(reason, View.HIDDEN_SHIP)
		end)
	end)

	t.test("fairness: in the fog you see every ship that could hit one of your islands (40 AI matches)", function()
		local boards, checked = 0, 0
		for _, played in matches() do
			for _, s in played.orders do
				local b = s.board :: Rules.Board
				if b.turn >= 2 then
					withFog({ b.turn }, function()
						boards += 1
						local danger = threats(b)
						for seat = 1, b.seats do
							local seen: { [number]: boolean } = {}
							for _, ship in View.payload(s, seat).board.ships do
								seen[ship.id] = true
							end
							local view = View.botBoard(b, seat)
							for _, id in danger[seat] do
								checked += 1
								if not seen[id] or not view.ships[id] or not View.checkShip(b, seat, id) then
									error(`turn {b.turn}: seat {seat} can't see ship {id}, which can hit its islands`)
								end
							end
						end
					end)
				end
			end
		end
		print(`[View] fairness: {boards} fogged boards, {checked} threatening ships, all in view`)
		expect.truthy(boards >= 400)
		expect.truthy(checked > 1000)
	end)

	t.test("audit passes for 6 seats and an onlooker: every fog-window board of 40 AI matches, every board of 10", function()
		local audited, fogPayloads, hidden, dropped = 0, 0, 0, 0
		withFog({ 4, 8 }, function()
			for m, played in matches() do
				for _, list in { played.orders, played.tides } do
					for _, snapshot in list do
						local b = snapshot.board :: Rules.Board
						local fog = View.fogged(b)
						-- Clear turns (help pacts and offers live there) in the first 10 matches: a Report is the same
						-- payload as its Tide, so only fog windows play both.
						local phases = if snapshot.phase == "tide" and fog then { "tide", "report" } else { snapshot.phase }
						for _, phase in if fog or m <= 10 then phases else {} do
							local s = table.clone(snapshot)
							s.phase = phase
							for seat = 0, 6 do
								local payload = View.payload(s, seat)
								local ok, problems = View.audit(payload, b, seat, s)
								if not ok then
									error(`turn {b.turn} {phase}, seat {seat}: {table.concat(problems, "; ")}`)
								end
								local safe, where = wireSafe(payload, "payload")
								if not safe then
									error(`turn {b.turn} {phase}, seat {seat}: not safe for a remote at {where}`)
								end
								audited += 1
								if fog then
									fogPayloads += 1
									hidden += total(b) - #payload.board.ships
									dropped += #s.events - #payload.events
								end
							end
						end
					end
				end
			end
		end)
		print(
			`[View] audit: {audited} payloads clean, {fogPayloads} in fog windows; per fog payload `
				.. `{math.round(hidden / math.max(fogPayloads, 1) * 10) / 10} ships hidden, `
				.. `{math.round(dropped / math.max(fogPayloads, 1) * 10) / 10} events held back`
		)
		expect.truthy(fogPayloads >= 40 * 3 * 7) -- at least the turn-4 window (Tide, Report, Orders) of every match
		expect.truthy(hidden > fogPayloads) -- the fog really hides ships
	end)

	t.test("audit catches every kind of leak (checklist 4.5), and an onlooker getting any ship in the fog", function()
		withFog({ 4, 8 }, function()
			-- A real fog-window Tide in which seat 1 can't see every ship.
			local s: View.Snapshot? = nil
			for _, played in matches() do
				for _, snapshot in played.tides do
					local b = snapshot.board :: Rules.Board
					if not s and View.fogged(b) and #View.payload(snapshot, 1).board.ships < total(b) then
						s = snapshot
					end
				end
			end
			local snapshot = s :: View.Snapshot
			local truth = snapshot.board :: Rules.Board
			local good = View.payload(snapshot, 1)
			local ok, problems = View.audit(good, truth, 1, snapshot)
			expect.truthy(ok)
			expect.deepEqual(problems, {})

			local sight = View.sight(truth, 1)
			local hiddenShip: Rules.Ship? = nil
			for _, id in Rules.shipIds(truth) do
				local ship = truth.ships[id]
				if not hiddenShip and ship.owner ~= 1 and not sight[ship.at] then
					hiddenShip = ship
				end
			end
			local h = hiddenShip :: Rules.Ship
			-- Each leak, and the problem line the audit must give for it (so every check is tested on its own).
			local leaks: { { any } } = {
				{ "the whole board (Rules.toWire)", function(p)
					p.board = Rules.toWire(truth)
				end, "board has a field outside the allowlist: nextShip" },
				{ "nextShip on the board", function(p)
					p.board.nextShip = truth.nextShip
				end, "payload.board.nextShip is sent" },
				{ "nextPact on before", function(p)
					p.before.nextPact = 3
				end, "payload.before.nextPact is sent" },
				{ "nextShip tucked into a list no allowlist covers", function(p)
					p.board.coin = { nextShip = truth.nextShip }
				end, "nextShip is sent" },
				{ "a field outside the allowlist", function(p)
					p.secret = true
				end, "payload has a field outside the allowlist: secret" },
				{ "a ship with an extra field", function(p)
					p.board.ships[1].order = "move"
				end, "board.ships[1] has a field outside the allowlist: order" },
				{ "a hidden ship", function(p)
					table.insert(p.board.ships, { id = h.id, owner = h.owner, at = h.at })
				end, "is out of sight" },
				{ "a hidden ship drawn somewhere in sight", function(p)
					table.insert(p.board.ships, { id = h.id, owner = h.owner, at = "H1" })
				end, "is out of sight" },
				{ "a ship at the wrong island", function(p)
					p.board.ships[1].at = if p.board.ships[1].at == "G3" then "G2" else "G3"
				end, "isn't where the true board has it" },
				{ "a visible ship left out", function(p)
					table.remove(p.board.ships, 1)
				end, "should be sent and isn't" },
				{ "another pair's help pact", function(p)
					table.insert(p.board.pacts, { id = 99, kind = "help", a = 2, b = 3, from = 3, untilTurn = 3, ship = h.id, island = "G1" })
				end, "help pact 99 of other captains" },
				{ "a peace that isn't on the board", function(p)
					table.insert(p.board.pacts, { id = 98, kind = "peace", a = 1, b = 2, from = 1, untilTurn = 3 })
				end, "pact 98 isn't on the true board" },
				{ "an owner changed", function(p)
					p.board.owners.H1 = if p.board.owners.H1 == 6 then 5 else 6
				end, "board.owners aren't the true ones" },
				{ "an offer to another seat", function(p)
					table.insert(p.offers, { id = 7, kind = "peace", from = 2, to = 3 })
				end, "offers[1] is an offer without this seat" },
				{ "another seat's sent offer", function(p)
					table.insert(p.sent, { id = 8, kind = "peace", from = 2, to = 1 })
				end, "sent[1] is an offer without this seat" },
				{ "a help offer in the fog", function(p)
					table.insert(p.offers, { id = 9, kind = "help", from = 2, to = 1, ship = 3, island = "R1" })
				end, "a help offer in the fog" },
				{ "before is the fogged board", function(p)
					p.before = deepCopy(p.board)
				end, "before in a fog window isn't the clear board B(T-1)" },
				{ "the Tide's data in the orders phase", function(p)
					p.phase = "orders"
				end, "before is sent outside the Tide" },
				{ "a move out of sight", function(p)
					table.insert(p.events, { kind = "move", ship = h.id, seat = h.owner, from = h.at, to = h.at })
				end, "breaks the fog table" },
				{ "an event naming a ship now out of sight", function(p)
					table.insert(p.events, { kind = "bounce", ship = h.id, seat = h.owner, from = "H1", to = "R1" })
				end, "now out of sight" },
				{ "another seat's income", function(p)
					table.insert(p.events, { kind = "income", seat = 2, amount = 3 })
				end, "of seat 2 is private" },
				{ "kept for other seats", function(p)
					table.insert(p.events, { kind = "kept", seat = 2, by = 3, pact = 1, what = "help", island = "R2" })
				end, "goes only to its two seats" },
				{ "a broken help pact's island for other seats", function(p)
					table.insert(p.events, { kind = "broken", seat = 2, by = 3, pact = 1, what = "help", island = "R2" })
				end, "a broken help pact's island goes only to its two seats" },
				{ "an event kind nobody knows", function(p)
					table.insert(p.events, { kind = "secret", seat = 1 })
				end, "is not a known kind" },
				{ "an invented event", function(p)
					table.insert(p.events, { kind = "win", seat = 1 })
				end, "isn't one of the true events" },
				{ "no fog sight", function(p)
					p.fog = nil
				end, "fog is missing" },
				{ "someone else's sight", function(p)
					p.fog = { sight = { "H4" } }
				end, "fog.sight isn't this seat's sight" },
				{ "ship counts from the filtered board", function(p)
					local counts = { 0, 0, 0, 0, 0, 0 }
					for _, ship in p.board.ships do
						counts[ship.owner] += 1
					end
					p.shipCounts = counts
				end, "shipCounts aren't from the full board" },
				{ "standings from the filtered board", function(p)
					p.standings = { p.standings[6], p.standings[5], p.standings[4], p.standings[3], p.standings[2], p.standings[1] }
				end, "standings aren't from the full board" },
				{ "orders outside the orders phase", function(p)
					p.mine = { moves = {}, builds = {}, forts = {} }
				end, "orders are sent outside the orders phase" },
				{ "orders of a ship that isn't mine", function(p)
					p.mine = { moves = { { ship = h.id, kind = "hold" } }, builds = {}, forts = {} }
				end, "isn't an order for this seat's ship" },
				{ "orders naming a hidden ship", function(p)
					p.mine = { moves = { { ship = p.board.ships[1].id, kind = "support", target = h.id } }, builds = {}, forts = {} }
				end, "names a ship this seat can't see" },
				{ "mySeat of another seat", function(p)
					p.mySeat = 2
				end, "mySeat isn't this seat" },
			}
			-- A real event that the filter held back, sent anyway.
			for _, e in snapshot.events do
				if e.kind == "move" and e.seat ~= 1 and not sight[e.to :: string] then
					table.insert(leaks, { "a real move into the mist", function(p)
						table.insert(p.events, table.clone(e))
					end, "breaks the fog table" })
					break
				end
			end
			for _, leak in leaks do
				local p = deepCopy(good)
				leak[2](p)
				local caught, found = View.audit(p, truth, 1, snapshot)
				if caught or not string.find(table.concat(found, " | "), leak[3], 1, true) then
					error(`the audit missed: {leak[1]} (wanted "{leak[3]}", got: {table.concat(found, "; ")})`)
				end
			end

			-- An onlooker sees nothing in the fog; any ship at all is a leak.
			local onlooker = View.payload(snapshot, 0)
			expect.deepEqual(onlooker.board.ships, {})
			expect.truthy((View.audit(onlooker, truth, 0, snapshot)))
			table.insert(onlooker.board.ships, table.clone(truth.ships[Rules.shipIds(truth)[1]]))
			local fine, lines = View.audit(onlooker, truth, 0, snapshot)
			expect.falsy(fine)
			expect.truthy(string.find(table.concat(lines, " "), "onlooker", 1, true) ~= nil)
		end)
	end)
end
