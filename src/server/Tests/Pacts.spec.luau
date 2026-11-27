--!strict
-- Pacts (src/shared/Pacts.luau): what breaks, keeps and voids a pact, the offer checks and limits, and a property
-- test that the confirm-card prediction (Pacts.newBreach) agrees with Rules.resolve (docs/PHASE2-SPEC.md 9.2).
-- Lanes used here (Config/Map):
--   R1: H1 C1 C6 R2 R6 G1 | C1: H1 H2 R1 R2 | R2: H2 C1 C2 R1 R3 G1 | G1: R1 R2 G2 G3 | H2: R2 C1 C2

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Pacts = require(ReplicatedStorage.Shared.Pacts)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local BotCaptain = require(script.Parent.Parent.Match.BotCaptain)

-- A board with no ships and no owners; `ships` = { {seat, island}, ... } get ids 1, 2, 3...
local function board(ships: { { any } }, seats: number?): Rules.Board
	local b = Rules.newBoard(seats or 3)
	b.ships = {}
	b.nextShip = 1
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

local function move(to: string): Rules.Order
	return { kind = "move", to = to }
end
local function support(ship: number): Rules.Order
	return { kind = "support", ship = ship }
end
local function supportTo(ship: number, to: string): Rules.Order
	return { kind = "support", ship = ship, to = to }
end
local function blockade(to: string): Rules.Order
	return { kind = "blockade", to = to }
end

local function kinds(events: { Rules.Event }): { string }
	local list = {}
	for _, e in events do
		table.insert(list, e.kind)
	end
	return list
end
local function find(events: { Rules.Event }, kind: string): Rules.Event?
	for _, e in events do
		if e.kind == kind then
			return e
		end
	end
	return nil
end
local function count(events: { Rules.Event }, kind: string): number
	local n = 0
	for _, e in events do
		if e.kind == kind then
			n += 1
		end
	end
	return n
end

local B = Balance :: any
local function withBalance(key: string, value: any, fn: () -> ())
	local old = B[key]
	B[key] = value
	local ok, err = pcall(fn)
	B[key] = old
	if not ok then
		error(err, 0)
	end
end

local QUIET: Rules.Orders = { moves = {}, builds = {} }

-- Every legal order for one ship (checked by Rules.checkOrder), by kind.
local function legalOrders(b: Rules.Board, ship: Rules.Ship): { [string]: { Rules.Order } }
	local byKind: { [string]: { Rules.Order } } = { hold = { { kind = "hold" } }, move = {}, support = {}, blockade = {} }
	local function add(o: Rules.Order)
		if Rules.checkOrder(b, ship.owner, ship.id, o) then
			table.insert(byKind[o.kind], o)
		end
	end
	for _, n in Map.neighbours(ship.at) do
		add({ kind = "move", to = n })
		add({ kind = "blockade", to = n })
	end
	for _, id in Rules.shipIds(b) do
		local other = b.ships[id]
		if id ~= ship.id then
			add({ kind = "support", ship = id })
			add({ kind = "support", ship = id, to = other.at })
			for _, n in Map.neighbours(other.at) do
				add({ kind = "support", ship = id, to = n })
			end
		end
	end
	return byKind
end

-- A random legal order, leaning towards moves and supports so pacts get tested hard.
local function randomOrder(b: Rules.Board, ship: Rules.Ship, rng: Random): Rules.Order
	local byKind = legalOrders(b, ship)
	local roll = rng:NextNumber()
	local kind = if roll < 0.45 then "move" elseif roll < 0.7 then "support" elseif roll < 0.85 then "blockade" else "hold"
	local list = byKind[kind]
	if #list == 0 then
		list = byKind.hold
	end
	return list[rng:NextInteger(1, #list)]
end

local function brokenBy(events: { Rules.Event }, seat: number): { [number]: boolean }
	local set: { [number]: boolean } = {}
	for _, e in events do
		if e.kind == "broken" and e.seat == seat then
			set[e.pact :: number] = true
		end
	end
	return set
end

local function sameOrder(a: Rules.Order, b: Rules.Order): boolean
	return a.kind == b.kind and a.to == b.to and a.ship == b.ship
end

return function(t)
	local expect = t.expect

	t.test("peace: a move into the partner's island breaks it, even a bounce; the record comes first", function()
		local b = peace(board({ { 1, "R1" }, { 2, "R2" } }), 1, 2)
		local id = b.pacts[1].id
		local after, events = Rules.resolve(b, { moves = { [1] = move("R2") }, builds = {} })
		expect.equal(after.ships[1].at, "R1") -- it bounced
		local e = events[1]
		expect.equal(e.kind, "broken")
		expect.equal(e.seat, 1)
		expect.equal(e.by, 2)
		expect.equal(e.pact, id)
		expect.equal(e.what, "peace")
		expect.equal(e.island, "R2")
		expect.equal(#after.pacts, 0)
		expect.deepEqual(after.breaks, { { turn = 1, breaker = 1, victim = 2, what = "peace" } })
		expect.equal(Rules.score(after, 1), Rules.islandCount(after, 1) - 1)
	end)

	t.test("peace: a blockade of the partner breaks it; so does a foreign support named into it, even cut", function()
		local b = board({ { 1, "C1" }, { 2, "H2" } })
		b.turn = 4
		b = peace(b, 1, 2)
		local _, events = Rules.resolve(b, { moves = { [1] = blockade("H2") }, builds = {} })
		expect.equal(events[1].kind, "broken")
		expect.equal(events[1].seat, 1)
		expect.equal(events[1].island, "H2")
		expect.equal(count(events, "broken"), 1)
		-- Still a break when a third captain cuts the blockade (and that captain breaks nothing).
		local cutBoard = board({ { 1, "C1" }, { 2, "H2" }, { 3, "R2" } })
		cutBoard.turn = 4
		cutBoard = peace(cutBoard, 1, 2)
		local _, cutEvents = Rules.resolve(cutBoard, { moves = { [1] = blockade("H2"), [3] = move("C1") }, builds = {} })
		expect.equal(cutEvents[1].kind, "broken")
		expect.equal(cutEvents[1].seat, 1)
		expect.equal(count(cutEvents, "broken"), 1)
		expect.contains(kinds(cutEvents), "cut")
		expect.falsy(find(cutEvents, "blockade"))

		-- Seat 1 on C1 supports seat 3's attack from R3 into partner seat 2's R2; seat 4 cuts the support.
		local s = peace(board({ { 1, "C1" }, { 2, "R2" }, { 3, "R3" }, { 4, "H2" } }, 4), 1, 2)
		local after, sEvents = Rules.resolve(s, { moves = { [3] = move("R2"), [1] = supportTo(3, "R2"), [4] = move("C1") }, builds = {} })
		expect.equal(sEvents[1].kind, "broken")
		expect.equal(sEvents[1].seat, 1)
		expect.equal(sEvents[1].by, 2)
		expect.equal(sEvents[1].island, "R2")
		expect.contains(kinds(sEvents), "cut")
		expect.equal(Rules.breaksBy(after, 1), 1)
		-- Supporting the partner's own ship where it stays is no break.
		local friend = peace(board({ { 1, "C1" }, { 2, "R2" } }), 1, 2)
		local _, fEvents = Rules.resolve(friend, { moves = { [1] = supportTo(2, "R2") }, builds = {} })
		expect.falsy(find(fEvents, "broken"))
	end)

	t.test("peace: supporting your own ship is judged by its move; racing for a free island is no break", function()
		-- Seat 1 on R1 sails into free C1 with help from H1: no break. Into partner R2 with help from C1: one break.
		local b = peace(board({ { 1, "R1" }, { 1, "H1" }, { 2, "R2" }, { 1, "C6" } }), 1, 2)
		local _, free = Rules.resolve(b, { moves = { [1] = move("C1"), [2] = support(1) }, builds = {} })
		expect.falsy(find(free, "broken"))
		local c = peace(board({ { 1, "R1" }, { 1, "C1" }, { 2, "R2" } }), 1, 2)
		local after, attack = Rules.resolve(c, { moves = { [1] = move("R2"), [2] = support(1) }, builds = {} })
		expect.equal(count(attack, "broken"), 1)
		expect.equal(attack[1].island, "R2")
		expect.equal(after.owners.R2, 1)

		-- Both partners race for G1: a bounce, no break, and trade is paid.
		local r = peace(board({ { 1, "R1" }, { 2, "R2" } }), 1, 2)
		local raced, rEvents = Rules.resolve(r, { moves = { [1] = move("G1"), [2] = move("G1") }, builds = {} })
		expect.equal(raced.owners.G1, 0)
		expect.falsy(find(rEvents, "broken"))
		expect.equal(count(rEvents, "trade"), 2)
		expect.equal(#raced.pacts, 1)
	end)

	t.test("peace: both sides attacking gives two breaks", function()
		local b = peace(board({ { 1, "R1" }, { 2, "R2" } }), 1, 2)
		local after, events = Rules.resolve(b, { moves = { [1] = move("R2"), [2] = move("R1") }, builds = {} })
		expect.equal(events[1].kind, "broken")
		expect.equal(events[1].seat, 1)
		expect.equal(events[2].kind, "broken")
		expect.equal(events[2].seat, 2)
		expect.equal(#after.breaks, 2)
		expect.equal(Rules.breaksBy(after, 1), 1)
		expect.equal(Rules.breaksBy(after, 2), 1)
		expect.equal(#after.pacts, 0)
	end)

	t.test("peace length: t..t+2, then expired; renewal in its last turn adds 3; not on turn 12", function()
		local b = peace(board({ { 1, "R1" }, { 2, "R3" } }), 1, 2)
		local pact = b.pacts[1]
		expect.equal(pact.from, 1)
		expect.equal(pact.untilTurn, 3)
		local b2 = Rules.resolve(b, QUIET)
		expect.equal(#b2.pacts, 1)
		local early, earlyWhy = Pacts.checkPeace(b2, 1, 2)
		expect.falsy(early)
		expect.equal(earlyWhy, "You're already at peace")
		local b3 = Rules.resolve(b2, QUIET)
		expect.equal(b3.turn, 3)
		-- Its last turn: no renewal, and it ends after this turn's trade.
		local _, ended = Rules.resolve(b3, QUIET)
		local e = find(ended, "expired") :: Rules.Event
		expect.truthy(e)
		expect.equal(e.seat, 1)
		expect.equal(e.by, 2)
		expect.equal(e.pact, pact.id)
		expect.equal(e.what, "peace")
		-- Renewed in its last turn (either side may offer): the same pact, now to turn 6.
		local ok, _, renewal = Pacts.checkPeace(b3, 2, 1)
		expect.truthy(ok)
		expect.equal((renewal :: Pacts.Pact).id, pact.id)
		local renewed = Rules.addPact(b3, { id = 7, kind = "peace", from = 2, to = 1, turn = 3 })
		expect.equal(#renewed.pacts, 1)
		expect.equal(renewed.pacts[1].id, pact.id)
		expect.equal(renewed.pacts[1].untilTurn, 6)
		expect.equal(renewed.nextPact, b3.nextPact)
		local b4, e3 = Rules.resolve(renewed, QUIET)
		expect.falsy(find(e3, "expired"))
		expect.equal(#b4.pacts, 1)
		expect.equal(#b3.pacts, 1) -- addPact copied the board
		expect.equal(b3.pacts[1].untilTurn, 3)

		-- Made on turn 11 it lasts to 12, and turn 12 can't renew it.
		local late = board({ { 1, "R1" }, { 2, "R3" } })
		late.turn = 11
		late = peace(late, 1, 2)
		expect.equal(late.pacts[1].untilTurn, Balance.MAX_TURNS)
		local last = Rules.resolve(late, QUIET)
		expect.equal(last.turn, 12)
		local renew12, why12 = Pacts.checkPeace(last, 1, 2)
		expect.falsy(renew12)
		expect.equal(why12, "You're already at peace")

		-- A renewal is allowed at MAX_PEACE.
		local full = peace(peace(board({ { 1, "R1" }, { 2, "R3" }, { 3, "R5" } }, 4), 1, 2), 1, 3)
		full = Rules.resolve(Rules.resolve(full, QUIET), QUIET)
		expect.equal(full.turn, 3)
		expect.equal(Pacts.peaceCount(full, 1), Balance.MAX_PEACE)
		expect.truthy((Pacts.checkPeace(full, 1, 2)))
		expect.equal(select(2, Pacts.checkPeace(full, 1, 4)), "You can have peace with 2 captains at a time")
	end)

	t.test("checkPeace: every reason, in order, and the clash with this turn's help promises", function()
		local b = board({ { 1, "R1" }, { 2, "R2" }, { 3, "G1" }, { 4, "R4" } }, 4)
		local function why(x: number, y: number): string?
			return select(2, Pacts.checkPeace(b, x, y))
		end
		expect.truthy((Pacts.checkPeace(b, 1, 2)))
		expect.equal(why(1, 1), "Pick another captain")
		expect.equal(why(1, 5), "Pick another captain")
		expect.equal(why(1, 0), "Pick another captain")
		b = peace(peace(b, 1, 2), 1, 3)
		expect.equal(why(2, 1), "You're already at peace")
		expect.equal(why(1, 4), "You can have peace with 2 captains at a time")
		expect.equal(why(4, 1), "They already have peace with 2 captains")
		b.over = true
		expect.equal(why(2, 1), "The match is over")
		expect.equal(why(2, 4), "The match is over")

		-- Seat 3 promised to help seat 1 take seat 2's R2: seats 2 and 3 can't make peace this turn.
		local h = help(board({ { 1, "R1" }, { 2, "R2" }, { 3, "G1" } }), 1, 1, "R2", 3)
		expect.equal(select(2, Pacts.checkPeace(h, 3, 2)), "You promised help against them this turn")
		expect.equal(select(2, Pacts.checkPeace(h, 2, 3)), "You promised help against them this turn")
		expect.truthy((Pacts.checkPeace(h, 1, 2))) -- the asker may (its own move would then be the break)
		local nextTurn = Rules.resolve(h, QUIET)
		expect.truthy((Pacts.checkPeace(nextTurn, 3, 2)))
	end)

	t.test("help: kept (even cut or failed), void, broken, and any ship of the helper keeps it", function()
		-- Seat 1's ship on R1 attacks seat 3's R2; seat 2 helps from C1 (or G1); seat 3's H2 ship can cut C1.
		local base = board({ { 1, "R1" }, { 3, "R2" }, { 2, "C1" }, { 2, "G1" }, { 3, "H2" } })
		local b = help(base, 1, 1, "R2", 2)
		local id = b.pacts[1].id

		local kept, keptEvents = Rules.resolve(b, { moves = { [1] = move("R2"), [3] = supportTo(1, "R2") }, builds = {} })
		local e = keptEvents[1]
		expect.equal(e.kind, "kept")
		expect.equal(e.seat, 2)
		expect.equal(e.by, 1)
		expect.equal(e.pact, id)
		expect.equal(e.what, "help")
		expect.equal(e.island, "R2")
		expect.equal(kept.owners.R2, 1)
		expect.equal(#kept.pacts, 0) -- help lasts one turn

		local cut, cutEvents = Rules.resolve(b, { moves = { [1] = move("R2"), [3] = supportTo(1, "R2"), [5] = move("C1") }, builds = {} })
		expect.equal(cutEvents[1].kind, "kept")
		expect.equal(count(cutEvents, "cut"), 1)
		expect.equal(cut.owners.R2, 3) -- the attack failed, the promise still counts
		expect.equal(#cut.breaks, 0)

		local void, voidEvents = Rules.resolve(b, { moves = { [1] = move("C6") }, builds = {} })
		expect.falsy(find(voidEvents, "kept"))
		expect.falsy(find(voidEvents, "broken"))
		expect.equal(#void.breaks, 0)
		expect.equal(#void.pacts, 0)

		local broken, brokenEvents = Rules.resolve(b, { moves = { [1] = move("R2") }, builds = {} })
		local be = brokenEvents[1]
		expect.equal(be.kind, "broken")
		expect.equal(be.seat, 2)
		expect.equal(be.by, 1)
		expect.equal(be.what, "help")
		expect.equal(be.island, "R2")
		expect.equal(Rules.score(broken, 2), Rules.islandCount(broken, 2) - 1)
		expect.deepEqual(broken.breaks, { { turn = 1, breaker = 2, victim = 1, what = "help" } })

		local other, otherEvents = Rules.resolve(b, { moves = { [1] = move("R2"), [4] = supportTo(1, "R2") }, builds = {} })
		expect.equal(otherEvents[1].kind, "kept")
		expect.equal(other.owners.R2, 1)
		-- A support of the right ship to the wrong place doesn't keep it.
		local _, wrongEvents = Rules.resolve(b, { moves = { [1] = move("R2"), [4] = supportTo(1, "R1") }, builds = {} })
		expect.equal(wrongEvents[1].kind, "broken")
	end)

	t.test("checkHelp: reach, own island, their island, partner's island, one per ship, fog, no ship to help", function()
		local b = board({ { 1, "R1" }, { 3, "R2" }, { 2, "C1" }, { 2, "G2" } }, 4)
		b.owners.C6 = 1
		b.owners.G1 = 2
		local function why(ship: number, island: string, helper: number): string?
			return select(2, Pacts.checkHelp(b, 1, ship, island, helper))
		end
		expect.truthy((Pacts.checkHelp(b, 1, 1, "R2", 2)))
		expect.equal(why(2, "R1", 2), "Not your ship")
		expect.equal(why(1, "R3", 2), "That ship can't sail there")
		expect.equal(why(1, "R1", 2), "That ship can't sail there")
		expect.equal(why(1, "R2", 1), "Pick another captain")
		expect.equal(why(1, "C6", 2), "That's your own island")
		expect.equal(why(1, "G1", 2), "They won't help take their own island")
		expect.equal(why(1, "R2", 4), "No ship of theirs can reach")
		expect.deepEqual(Pacts.helpCandidates(b, 1, 1, "R2"), { 2 })
		local p = peace(b, 2, 3)
		expect.equal(select(2, Pacts.checkHelp(p, 1, 1, "R2", 2)), "They're at peace with that captain")
		expect.deepEqual(Pacts.helpCandidates(p, 1, 1, "R2"), {})
		local h = help(b, 1, 1, "R2", 2)
		expect.equal(select(2, Pacts.checkHelp(h, 1, 1, "R2", 2)), "That ship already asked for help")
		-- Fog turns: no help (the reason doesn't depend on ships). With fog off, turn 4 is clear.
		b.turn = 4
		expect.equal(why(1, "R2", 2), "No help in the fog")
		expect.truthy(Pacts.isFogTurn(4))
		withBalance("FOG_TURNS", {}, function()
			expect.falsy(Pacts.isFogTurn(4))
			expect.truthy((Pacts.checkHelp(b, 1, 1, "R2", 2)))
		end)
		withBalance("HELP_IN_FOG", true, function()
			expect.truthy((Pacts.checkHelp(b, 1, 1, "R2", 2)))
		end)
		b.over = true
		expect.equal(why(1, "R2", 2), "The match is over")
	end)

	t.test("helperShip prefers a ship with no order or a hold, otherwise the lowest id", function()
		-- Seat 2 has ships on C1 (id 2) and G1 (id 3), both next to R2; seat 2's ship on H1 (id 4) is not.
		local b = board({ { 1, "R1" }, { 2, "C1" }, { 2, "G1" }, { 2, "H1" }, { 3, "R2" } })
		expect.equal(Pacts.helperShip(b, 2, 1, "R2"), 2)
		expect.equal(Pacts.helperShip(b, 2, 1, "R2", {}), 2)
		expect.equal(Pacts.helperShip(b, 2, 1, "R2", { [2] = { kind = "hold" } }), 2)
		expect.equal(Pacts.helperShip(b, 2, 1, "R2", { [2] = move("H2") }), 3)
		expect.equal(Pacts.helperShip(b, 2, 1, "R2", { [2] = move("H2"), [3] = { kind = "hold" } }), 3)
		expect.equal(Pacts.helperShip(b, 2, 1, "R2", { [2] = move("H2"), [3] = move("G2") }), 2)
		expect.equal(Pacts.helperShip(b, 3, 1, "R2"), nil) -- seat 3's only ship stands on R2 itself
	end)

	t.test("admit: one open offer per pair, 3 a turn, the cooldown, no repeat after no, 2 open to a human", function()
		local offer: Pacts.Offer = { id = 1, kind = "peace", from = 1, to = 2, turn = 1 }
		expect.truthy((Pacts.admit({}, offer, {}, {}, 100)))
		local reverse = { { id = 2, kind = "help", from = 2, to = 1, turn = 1 } }
		expect.equal(select(2, Pacts.admit(reverse, offer, {}, {}, 100)), "There's already an offer between you")
		local three = { { from = 1, at = 0 }, { from = 1, at = 20 }, { from = 1, at = 40 } }
		expect.equal(select(2, Pacts.admit({}, offer, three, {}, 100)), "You can send 3 offers a turn")
		expect.truthy((Pacts.admit({}, offer, { { from = 1, at = 0 }, { from = 1, at = 20 } }, {}, 100)))
		local recent = { { from = 1, at = 95 } }
		expect.equal(select(2, Pacts.admit({}, offer, recent, {}, 100)), "Wait a moment before the next offer")
		expect.truthy((Pacts.admit({}, offer, recent, {}, 95 + Balance.OFFER_COOLDOWN)))
		expect.truthy((Pacts.admit({}, offer, { { from = 3, at = 99 } }, {}, 100))) -- another captain's send
		local declined = { { id = 3, kind = "peace", from = 1, to = 2, turn = 1 } }
		expect.equal(select(2, Pacts.admit({}, offer, {}, declined, 100)), "They said no to that this turn")
		local helpOffer: Pacts.Offer = { id = 4, kind = "help", from = 1, to = 2, turn = 1, ship = 1, island = "R2" }
		expect.truthy((Pacts.admit({}, helpOffer, {}, declined, 100))) -- another kind
		local busy = { { id = 5, kind = "peace", from = 3, to = 2, turn = 1 }, { id = 6, kind = "peace", from = 4, to = 2, turn = 1 } }
		expect.equal(select(2, Pacts.admit(busy, offer, {}, {}, 100)), "They have offers waiting")
		expect.truthy((Pacts.admit(busy, offer, {}, {}, 100, false))) -- an AI answers within seconds
		expect.truthy((Pacts.admit({ busy[1] }, offer, {}, {}, 100)))
	end)

	t.test("newBreach: the one change that newly breaks a peace or a help promise", function()
		local b = peace(board({ { 1, "R1" }, { 1, "C1" }, { 2, "R2" }, { 3, "G1" } }), 1, 2)
		local p = b.pacts[1]
		expect.equal(Pacts.newBreach(b, 1, {}, 1, move("R2")), p)
		expect.equal(Pacts.newBreach(b, 1, {}, 1, move("C6")), nil)
		expect.equal(Pacts.newBreach(b, 1, {}, 1, nil), nil)
		-- Already broken by another order: the second attack breaks nothing new.
		expect.equal(Pacts.newBreach(b, 1, { [1] = move("R2") }, 2, move("R2")), nil)
		-- Taking the attack back un-breaks it (nothing new is broken).
		expect.equal(Pacts.newBreach(b, 1, { [1] = move("R2") }, 1, { kind = "hold" }), nil)
		-- The partner's side is judged for the partner only.
		expect.equal(Pacts.newBreach(b, 2, {}, 3, move("R1")), p)
		expect.equal(Pacts.newBreach(b, 2, {}, 3, move("G1")), nil)

		-- Help: seat 2 promised to support seat 1's R1 ship into seat 3's G1.
		local h = help(board({ { 1, "R1" }, { 2, "R2" }, { 2, "C1" }, { 3, "G1" }, { 2, "G2" } }), 1, 1, "G1", 2)
		local hp = h.pacts[1]
		local keeping = { [2] = supportTo(1, "G1") }
		expect.equal(Pacts.newBreach(h, 2, keeping, 2, { kind = "hold" }), hp)
		expect.equal(Pacts.newBreach(h, 2, keeping, 2, supportTo(1, "R1")), hp)
		expect.equal(Pacts.newBreach(h, 2, keeping, 3, move("H1")), nil) -- another ship: still kept
		-- Give the support to another ship first, then the first ship is free.
		local both = { [2] = supportTo(1, "G1"), [5] = supportTo(1, "G1") }
		expect.equal(Pacts.newBreach(h, 2, both, 2, move("H2")), nil)
		-- The asker changing its own move only voids the pact: never a breach for the asker.
		expect.equal(Pacts.newBreach(h, 1, { [1] = move("G1") }, 1, move("C6")), nil)
	end)

	t.test("newBreach agrees with resolve on 200 random order sets on bot boards", function()
		local sets, peaceChecks, helpChecks, predicted = 0, 0, 0, 0
		for seed = 1, 20 do
			-- A Phase 1 AI match gives realistic boards for turns 1..10.
			local botRng = Random.new(seed)
			local played = Rules.newBoard(6)
			local boards: { Rules.Board } = {}
			while not played.over and #boards < 10 do
				table.insert(boards, played)
				local orders: Rules.Orders = { moves = {}, builds = {} }
				for seat = 1, played.seats do
					local plan = BotCaptain.plan(played, seat, botRng)
					for shipId, o in plan.moves do
						orders.moves[shipId] = o
					end
					orders.builds[seat] = plan.builds
				end
				played = Rules.resolve(played, orders)
			end
			for index, start in boards do
				sets += 1
				local rng = Random.new(seed * 1000 + index)
				local b = start
				-- A few peaces between random pairs.
				for _ = 1, 3 do
					local x, y = rng:NextInteger(1, b.seats), rng:NextInteger(1, b.seats)
					if Pacts.checkPeace(b, x, y) then
						b = peace(b, x, y)
					end
				end
				-- Random legal orders for every ship.
				local orders: Rules.Orders = { moves = {}, builds = {} }
				for _, id in Rules.shipIds(b) do
					orders.moves[id] = randomOrder(b, b.ships[id], rng)
				end
				-- Help pacts for some moves into other captains' islands; the helper keeps it 60% of the time.
				for _, id in Rules.shipIds(b) do
					local o = orders.moves[id]
					local ship = b.ships[id]
					if o.kind == "move" and rng:NextNumber() < 0.5 then
						local candidates = Pacts.helpCandidates(b, ship.owner, id, o.to :: string)
						if #candidates > 0 then
							local helper = candidates[rng:NextInteger(1, #candidates)]
							b = help(b, ship.owner, id, o.to :: string, helper)
							if rng:NextNumber() < 0.6 then
								local mine: { [number]: Rules.Order } = {}
								for _, other in Rules.shipIds(b) do
									if b.ships[other].owner == helper then
										mine[other] = orders.moves[other]
									end
								end
								local keeper = Pacts.helperShip(b, helper, id, o.to :: string, mine) :: number
								local keep = supportTo(id, o.to :: string)
								assert(Rules.checkOrder(b, helper, keeper, keep), "a helper's support must be legal")
								-- Never take a ship that asked for help itself: every asker must still sail.
								local asking = false
								for _, pact in b.pacts do
									if pact.kind == "help" and pact.ship == keeper then
										asking = true
									end
								end
								if not asking then
									orders.moves[keeper] = keep
								end
							end
						end
					end
				end

				local base, baseEvents = Rules.resolve(b, orders)
				for _, ship in base.ships do
					assert(base.owners[ship.at] == ship.owner, "a ship stands on another captain's island")
				end
				-- The seats in any pact, and their orders.
				local inPact: { [number]: boolean } = {}
				for _, pact in b.pacts do
					inPact[pact.a], inPact[pact.b] = true, true
				end
				for seat = 1, b.seats do
					if inPact[seat] then
						local pending: { [number]: Rules.Order } = {}
						local mine: { number } = {}
						for _, id in Rules.shipIds(b) do
							if b.ships[id].owner == seat then
								pending[id] = orders.moves[id]
								table.insert(mine, id)
							end
						end
						local baseBroken = brokenBy(baseEvents, seat)

						-- Built up from all-hold one order at a time, the peaces newBreach flags are exactly the
						-- peaces resolve breaks.
						local built: { [number]: Rules.Order } = {}
						local flagged: { [number]: boolean } = {}
						for _, id in mine do
							local p = Pacts.newBreach(b, seat, built, id, pending[id])
							if p and p.kind == "peace" then
								flagged[p.id] = true
							end
							built[id] = pending[id]
						end
						for _, pact in b.pacts do
							if pact.kind == "peace" and (pact.a == seat or pact.b == seat) then
								peaceChecks += 1
								expect.equal(flagged[pact.id] == true, baseBroken[pact.id] == true)
							end
						end

						-- Every single change: newBreach names a pact exactly when resolve breaks one more.
						for _, id in mine do
							local alt = randomOrder(b, b.ships[id], rng)
							if not sameOrder(alt, pending[id]) then
								local p = Pacts.newBreach(b, seat, pending, id, alt)
								local changed = table.clone(orders.moves)
								changed[id] = alt
								local _, events = Rules.resolve(b, { moves = changed, builds = {} })
								local newly: { [number]: boolean } = {}
								local any = false
								for pactId in brokenBy(events, seat) do
									if not baseBroken[pactId] then
										newly[pactId] = true
										any = true
									end
								end
								expect.equal(p ~= nil, any)
								if p then
									predicted += 1
									expect.truthy(newly[p.id])
									if p.kind == "help" then
										helpChecks += 1
									end
								end
							end
						end
					end
				end
			end
		end
		print(`[Pacts] {sets} order sets: {peaceChecks} peace verdicts matched, {predicted} predicted breaks confirmed ({helpChecks} help)`)
		expect.equal(sets, 200)
		expect.truthy(peaceChecks > 100)
		expect.truthy(predicted > 50)
		expect.truthy(helpChecks > 5)
	end)
end
