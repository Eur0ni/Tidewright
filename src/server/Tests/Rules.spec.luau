--!strict
-- The rules engine (src/shared/Rules.luau) on small hand-made boards. Lanes used here (Config/Map):
--   H1: R1 C1 C6 | R1: H1 C1 C6 R2 R6 G1 | C1: H1 H2 R1 R2 | R2: H2 C1 C2 R1 R3 G1 | G1: R1 R2 G2 G3
--   H2: R2 C1 C2 | C2: H2 H3 R2 R3
-- The Phase 2 cases (docs/PHASE2-SPEC.md 9.1) come after the Phase 1 ones.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local Scenarios = require(script.Parent.Parent.Match.Scenarios)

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

local function move(to: string): Rules.Order
	return { kind = "move", to = to }
end
local function support(ship: number): Rules.Order
	return { kind = "support", ship = ship }
end

local function kinds(events: { Rules.Event }): { string }
	local list = {}
	for _, e in events do
		table.insert(list, e.kind)
	end
	return list
end

-- Phase 2 helpers.
local function supportTo(ship: number, to: string): Rules.Order
	return { kind = "support", ship = ship, to = to }
end
local function blockade(to: string): Rules.Order
	return { kind = "blockade", to = to }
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

-- Runs fn with one Balance value changed, then puts the old value back (even when fn fails).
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

return function(t)
	local expect = t.expect

	t.test("the map has 21 islands, two-way lanes, and is all connected", function()
		expect.equal(#Map.ISLANDS, 21)
		for _, lane in Map.LANES do
			expect.truthy(Map.adjacent(lane[1], lane[2]))
			expect.truthy(Map.adjacent(lane[2], lane[1]))
		end
		local seen, queue = { H1 = true }, { "H1" }
		while #queue > 0 do
			for _, n in Map.neighbours(table.remove(queue) :: string) do
				if not seen[n] then
					seen[n] = true
					table.insert(queue, n)
				end
			end
		end
		local count = 0
		for _ in seen do
			count += 1
		end
		expect.equal(count, 21)
		expect.deepEqual(Map.neighbours("H1"), { "C1", "C6", "R1" })
		expect.deepEqual(Map.neighbours("R1"), { "C1", "C6", "G1", "H1", "R2", "R6" })
	end)

	t.test("a new board: home and reef each, a ship on each, start coin", function()
		local b = Rules.newBoard(6)
		expect.equal(#Rules.shipIds(b), 12)
		for seat = 1, 6 do
			expect.equal(Rules.islandCount(b, seat), 2)
			expect.equal(b.owners[`H{seat}`], seat)
			expect.equal(b.owners[`R{seat}`], seat)
			expect.equal(b.coin[seat], Balance.START_COIN)
		end
		expect.equal(Rules.income(b, 1), Balance.INCOME.home + Balance.INCOME.reef)
	end)

	t.test("moving to a free island takes it", function()
		local b = board({ { 1, "R1" } })
		local after = Rules.resolve(b, { moves = { [1] = move("G1") }, builds = {} })
		expect.equal(after.ships[1].at, "G1")
		expect.equal(after.owners.G1, 1)
		expect.equal(after.owners.R1, 1) -- you keep an island you leave
	end)

	t.test("two ships into the same island: nobody gets in", function()
		local b = board({ { 1, "R1" }, { 2, "R2" } })
		local after, events = Rules.resolve(b, { moves = { [1] = move("G1"), [2] = move("G1") }, builds = {} })
		expect.equal(after.ships[1].at, "R1")
		expect.equal(after.ships[2].at, "R2")
		expect.equal(after.owners.G1, 0)
		expect.contains(kinds(events), "bounce")
	end)

	t.test("an attack without help fails against a ship that stays", function()
		local b = board({ { 1, "R1" }, { 2, "R2" } })
		local after = Rules.resolve(b, { moves = { [1] = move("R2") }, builds = {} })
		expect.equal(after.ships[1].at, "R1")
		expect.equal(after.ships[2].at, "R2")
		expect.equal(after.owners.R2, 2)
	end)

	t.test("a supported attack wins, the beaten ship is pushed to its own island", function()
		local b = board({ { 1, "R1" }, { 1, "C1" }, { 2, "R2" } })
		b.owners.H2 = 2
		local after, events = Rules.resolve(b, { moves = { [1] = move("R2"), [2] = support(1) }, builds = {} })
		expect.equal(after.ships[1].at, "R2")
		expect.equal(after.owners.R2, 1)
		expect.equal(after.ships[3].at, "H2")
		expect.contains(kinds(events), "pushed")
		expect.contains(kinds(events), "capture")
	end)

	t.test("a beaten ship with nowhere to go sinks", function()
		local b = board({ { 1, "R1" }, { 1, "C1" }, { 2, "R2" }, { 2, "H2" }, { 2, "C2" }, { 2, "R3" }, { 2, "G1" } })
		local after, events = Rules.resolve(b, { moves = { [1] = move("R2"), [2] = support(1) }, builds = {} })
		expect.equal(after.ships[3], nil)
		expect.contains(kinds(events), "sunk")
		expect.equal(after.ships[1].at, "R2")
	end)

	t.test("attacking the helper cuts its support", function()
		local b = board({ { 1, "R1" }, { 1, "C1" }, { 2, "R2" }, { 2, "H2" } })
		local after, events = Rules.resolve(b, { moves = { [1] = move("R2"), [2] = support(1), [4] = move("C1") }, builds = {} })
		expect.contains(kinds(events), "cut")
		expect.equal(after.ships[1].at, "R1")
		expect.equal(after.ships[3].at, "R2")
		expect.equal(after.ships[4].at, "H2")
	end)

	t.test("head to head with equal strength: both stay", function()
		local b = board({ { 1, "R1" }, { 2, "R2" } })
		local after = Rules.resolve(b, { moves = { [1] = move("R2"), [2] = move("R1") }, builds = {} })
		expect.equal(after.ships[1].at, "R1")
		expect.equal(after.ships[2].at, "R2")
	end)

	t.test("head to head: the supported ship wins and the other is pushed", function()
		local b = board({ { 1, "R1" }, { 1, "G1" }, { 2, "R2" } })
		local after = Rules.resolve(b, { moves = { [1] = move("R2"), [2] = support(1), [3] = move("R1") }, builds = {} })
		expect.equal(after.ships[1].at, "R2")
		expect.truthy(after.ships[3] == nil or after.ships[3].at ~= "R2")
	end)

	t.test("you can't push out your own ship", function()
		local b = board({ { 1, "R1" }, { 1, "C1" }, { 1, "R2" } })
		local after = Rules.resolve(b, { moves = { [1] = move("R2"), [2] = support(1) }, builds = {} })
		expect.equal(after.ships[1].at, "R1")
		expect.equal(after.ships[3].at, "R2")
	end)

	t.test("a ring of ships moving one step round all go", function()
		local b = board({ { 1, "R1" }, { 2, "C1" }, { 3, "R2" } })
		local after = Rules.resolve(b, { moves = { [1] = move("C1"), [2] = move("R2"), [3] = move("R1") }, builds = {} })
		expect.equal(after.ships[1].at, "C1")
		expect.equal(after.ships[2].at, "R2")
		expect.equal(after.ships[3].at, "R1")
	end)

	t.test("a ship follows one that leaves", function()
		local b = board({ { 1, "R1" }, { 2, "R2" } })
		local after = Rules.resolve(b, { moves = { [1] = move("R2"), [2] = move("C2") }, builds = {} })
		expect.equal(after.ships[1].at, "R2")
		expect.equal(after.ships[2].at, "C2")
	end)

	t.test("an order to an island too far away counts as hold", function()
		local b = board({ { 1, "H1" } })
		expect.falsy((Rules.checkOrder(b, 1, 1, move("G1"))))
		local after = Rules.resolve(b, { moves = { [1] = move("G1") }, builds = {} })
		expect.equal(after.ships[1].at, "H1")
	end)

	t.test("you can't order another captain's ship", function()
		local b = board({ { 1, "R1" }, { 2, "R2" } })
		expect.falsy((Rules.checkOrder(b, 1, 2, move("C2"))))
	end)

	t.test("launching a ship costs coin and needs an empty harbor", function()
		local b = board({ { 1, "R1" } })
		b.owners.H1 = 1
		b.coin[1] = 10
		local after, events = Rules.resolve(b, { moves = {}, builds = { [1] = { "H1" } } })
		expect.equal(Rules.shipCount(after, 1), 2)
		expect.contains(kinds(events), "build")
		-- 10 - 4 for the ship, then income: home 3 + reef 1.
		expect.equal(after.coin[1], 10 - Balance.SHIP_COST + 4)

		local busy = board({ { 1, "H1" } })
		busy.coin[1] = 10
		local after2 = Rules.resolve(busy, { moves = {}, builds = { [1] = { "H1" } } })
		expect.equal(Rules.shipCount(after2, 1), 1)
	end)

	t.test("no launch without coin, a great port, or supply", function()
		local b = board({ { 1, "R1" } })
		b.owners.H1 = 1
		b.coin[1] = 3
		expect.falsy((Rules.checkBuild(b, 1, "H1", {})))
		b.coin[1] = 20
		expect.truthy((Rules.checkBuild(b, 1, "H1", {})))
		expect.falsy((Rules.checkBuild(b, 1, "R1", {}))) -- reefs don't launch ships
		-- 2 islands -> at most 3 ships: 1 now, so two launches fit and a third does not.
		b.owners.G1 = 1
		b.ships[2] = { id = 2, owner = 1, at = "G1" }
		b.nextShip = 3
		expect.truthy((Rules.checkBuild(b, 1, "H1", {})))
		b.ships[3] = { id = 3, owner = 1, at = "C1" }
		b.ships[4] = { id = 4, owner = 1, at = "C6" }
		b.owners.C1, b.owners.C6 = 1, 1
		-- 5 islands -> 6 ships; 4 now.
		expect.truthy((Rules.checkBuild(b, 1, "H1", {})))
		expect.falsy((Rules.checkBuild(b, 1, "H1", { "H1" })))
		-- Two more ships at sea on islands nobody owns: 6 ships for 5 islands, so no more launches.
		b.ships[5] = { id = 5, owner = 1, at = "R2" }
		b.ships[6] = { id = 6, owner = 1, at = "R6" }
		expect.falsy((Rules.checkBuild(b, 1, "H1", {})))
	end)

	t.test("eleven islands win at once", function()
		local b = board({ { 1, "R1" } })
		local ten = { "H1", "R1", "C1", "C6", "R2", "R6", "H2", "H6", "C2", "C5" }
		for _, id in ten do
			b.owners[id] = 1
		end
		local after, events = Rules.resolve(b, { moves = { [1] = move("G1") }, builds = {} })
		expect.truthy(after.over)
		expect.equal(after.winner, 1)
		expect.contains(kinds(events), "win")
	end)

	t.test("after the last turn the most islands win", function()
		local b = board({ { 1, "R1" }, { 2, "R2" }, { 2, "G1" } })
		b.turn = Balance.MAX_TURNS
		local after = Rules.resolve(b, { moves = {}, builds = {} })
		expect.truthy(after.over)
		expect.equal(after.winner, 2)
		expect.equal(after.turn, Balance.MAX_TURNS)
	end)

	t.test("resolve never changes the board it is given", function()
		local b = Rules.newBoard(6)
		local before = Rules.toWire(b)
		Rules.resolve(b, { moves = { [1] = move("C1") }, builds = { [1] = { "H1" } } })
		expect.deepEqual(Rules.toWire(b), before)
	end)

	t.test("a board survives the trip to the client", function()
		local b = Rules.newBoard(4)
		local back = Rules.fromWire(Rules.toWire(b))
		expect.deepEqual(Rules.toWire(back), Rules.toWire(b))
		expect.equal(back.ships[3].at, b.ships[3].at)
	end)

	-- Phase 2 (docs/PHASE2-SPEC.md 9.1).

	t.test("P2 1. support names a place: it applies only where the helped ship goes", function()
		-- Seat 1 on R1 helps seat 2's ship on R2 into G1, against seat 3's ship from G2.
		local b = board({ { 1, "R1" }, { 2, "R2" }, { 3, "G2" } })
		local ok, why = Rules.checkOrder(b, 1, 1, support(2))
		expect.falsy(ok)
		expect.equal(why, "Pick where that ship is going")
		expect.truthy((Rules.checkOrder(b, 1, 1, supportTo(2, "G1"))))
		expect.equal(select(2, Rules.checkOrder(b, 1, 1, supportTo(2, "C2"))), "Can't help there") -- not next to R1
		expect.equal(select(2, Rules.checkOrder(b, 1, 1, supportTo(2, "R1"))), "Can't help there") -- its own island
		expect.equal(select(2, Rules.checkOrder(b, 1, 1, supportTo(2, "H1"))), "Can't help there") -- ship 2 can't go there

		local helped = Rules.resolve(b, { moves = { [2] = move("G1"), [3] = move("G1"), [1] = supportTo(2, "G1") }, builds = {} })
		expect.equal(helped.ships[2].at, "G1")
		-- Named R2 (staying), but the ship sails: the support doesn't apply and both moves bounce.
		local wrong = Rules.resolve(b, { moves = { [2] = move("G1"), [3] = move("G1"), [1] = supportTo(2, "R2") }, builds = {} })
		expect.equal(wrong.ships[2].at, "R2")
		expect.equal(wrong.owners.G1, 0)
		-- A foreign support without a place counts as hold.
		local unnamed = Rules.resolve(b, { moves = { [2] = move("G1"), [3] = move("G1"), [1] = support(2) }, builds = {} })
		expect.equal(unnamed.ships[2].at, "R2")

		-- Your own ship needs no place, as in Phase 1.
		local own = board({ { 1, "R1" }, { 1, "C1" }, { 2, "R2" } })
		expect.truthy((Rules.checkOrder(own, 1, 2, support(1))))
	end)

	t.test("P2 2. blockade: no pay, no launch, no fort; cut by any foreign move into the blockader's island", function()
		-- Seat 1 on C1 blockades seat 2's empty home H2, where seat 2 plans a ship and a fort.
		local b = board({ { 1, "C1" }, { 2, "R2" } })
		b.owners.H2 = 2
		b.turn = 4
		b.coin[2] = 20
		local after, events = Rules.resolve(b, { moves = { [1] = blockade("H2") }, builds = { [2] = { "H2" } }, forts = { [2] = { "H2" } } })
		local e = find(events, "blockade") :: Rules.Event
		expect.truthy(e)
		expect.equal(e.ship, 1)
		expect.equal(e.seat, 1)
		expect.equal(e.from, "C1")
		expect.equal(e.island, "H2")
		expect.equal(e.by, 2)
		expect.equal(e.amount, Balance.INCOME.home)
		expect.equal(Rules.shipCount(after, 2), 1) -- nothing launched
		expect.falsy(after.forts.H2) -- no fort
		expect.equal(after.coin[2], 20 + Balance.INCOME.reef) -- only R2 paid; the ship and fort coin is kept
		-- Without the blockade both are built.
		local free = Rules.resolve(b, { moves = {}, builds = { [2] = { "H2" } }, forts = { [2] = { "H2" } } })
		expect.equal(Rules.shipCount(free, 2), 2)
		expect.truthy(free.forts.H2)
		expect.equal(free.coin[2], 20 - Balance.SHIP_COST - Balance.FORT_COST + Balance.INCOME.home + Balance.INCOME.reef)

		-- A move from the blockaded island itself cuts it, even though it bounces.
		local c = board({ { 1, "C1" }, { 2, "H2" } })
		c.turn = 4
		local cut, cutEvents = Rules.resolve(c, { moves = { [1] = blockade("H2"), [2] = move("C1") }, builds = {} })
		expect.equal(cut.ships[2].at, "H2")
		expect.contains(kinds(cutEvents), "bounce")
		local cutEvent = find(cutEvents, "cut") :: Rules.Event
		expect.truthy(cutEvent)
		expect.equal(cutEvent.ship, 1)
		expect.equal(cutEvent.island, "C1")
		expect.falsy(find(cutEvents, "blockade"))
		expect.equal(cut.coin[2], c.coin[2] + Balance.INCOME.home)
		-- So does a third captain's move.
		local d = board({ { 1, "C1" }, { 2, "H2" }, { 3, "R2" } })
		d.turn = 4
		local third, thirdEvents = Rules.resolve(d, { moves = { [1] = blockade("H2"), [3] = move("C1") }, builds = {} })
		expect.contains(kinds(thirdEvents), "cut")
		expect.falsy(find(thirdEvents, "blockade"))
		expect.equal(third.coin[2], d.coin[2] + Balance.INCOME.home)

		-- Own, nobody's and far islands are refused; so is a blockade before turn 4, or with the switch off.
		local r = board({ { 1, "C1" }, { 2, "H2" } })
		r.owners.R1 = 1
		r.turn = 4
		local function why(o: Rules.Order): string?
			return select(2, Rules.checkOrder(r, 1, 1, o))
		end
		expect.truthy((Rules.checkOrder(r, 1, 1, blockade("H2"))))
		expect.equal(why(blockade("R1")), "Blockade another captain's island")
		expect.equal(why(blockade("R2")), "Blockade another captain's island")
		expect.equal(why(blockade("R3")), "Blockade an island next to your ship")
		r.turn = 3
		expect.equal(why(blockade("H2")), "No blockades yet")
		local early = Rules.resolve(r, { moves = { [1] = blockade("H2") }, builds = {} })
		expect.equal(early.coin[2], r.coin[2] + Balance.INCOME.home)
		r.turn = 4
		withBalance("BLOCKADE", false, function()
			expect.equal(why(blockade("H2")), "No blockades yet")
			local _, offEvents = Rules.resolve(r, { moves = { [1] = blockade("H2") }, builds = {} })
			expect.falsy(find(offEvents, "blockade"))
		end)
	end)

	t.test("P2 3. a blockading ship defends like a hold, gets hold support, and is pushed when beaten", function()
		local a = board({ { 1, "C1" }, { 2, "H2" } })
		a.turn = 4
		local held = Rules.resolve(a, { moves = { [1] = blockade("H2"), [2] = move("C1") }, builds = {} })
		expect.equal(held.ships[1].at, "C1")
		expect.equal(held.owners.C1, 1)

		-- 2 against a supported blockader (2): it stays.
		local s = board({ { 1, "C1" }, { 2, "H2" }, { 2, "R2" }, { 1, "R1" } })
		s.turn = 4
		local supported = Rules.resolve(s, {
			moves = { [1] = blockade("H2"), [2] = move("C1"), [3] = supportTo(2, "C1"), [4] = support(1) },
			builds = {},
		})
		expect.equal(supported.ships[1].at, "C1")
		expect.equal(supported.ships[2].at, "H2")

		-- 2 against a lone blockader: it is pushed home, and its blockade was cut.
		local p = board({ { 1, "C1" }, { 2, "H2" }, { 2, "R2" } })
		p.owners.H1 = 1
		p.turn = 4
		local beaten, events = Rules.resolve(p, { moves = { [1] = blockade("H2"), [2] = move("C1"), [3] = supportTo(2, "C1") }, builds = {} })
		expect.equal(beaten.ships[2].at, "C1")
		expect.equal(beaten.ships[1].at, "H1")
		expect.contains(kinds(events), "pushed")
		expect.contains(kinds(events), "cut")
		expect.falsy(find(events, "blockade"))
	end)

	t.test("P2 4. forts: a held fort needs 3, an empty one falls to 1, own ships go in freely", function()
		-- Seat 2 holds a fort on R2; seat 1 attacks from R1 with help from C1 and G1.
		local b = board({ { 2, "R2" }, { 1, "R1" }, { 1, "C1" }, { 1, "G1" } })
		b.forts.R2 = true
		local two = Rules.resolve(b, { moves = { [2] = move("R2"), [3] = support(2) }, builds = {} })
		expect.equal(two.owners.R2, 2)
		expect.equal(two.ships[2].at, "R1")
		local three = Rules.resolve(b, { moves = { [2] = move("R2"), [3] = support(2), [4] = support(2) }, builds = {} })
		expect.equal(three.owners.R2, 1)
		expect.equal(three.ships[2].at, "R2")

		-- An empty fort island falls to 1 (FORT_EMPTY_DEFENDS = false), and stops 1 with the switch on.
		local e = board({ { 1, "R1" } })
		e.owners.R2 = 2
		e.forts.R2 = true
		local taken = Rules.resolve(e, { moves = { [1] = move("R2") }, builds = {} })
		expect.equal(taken.owners.R2, 1)
		withBalance("FORT_EMPTY_DEFENDS", true, function()
			local stopped = Rules.resolve(e, { moves = { [1] = move("R2") }, builds = {} })
			expect.equal(stopped.owners.R2, 2)
			expect.equal(stopped.ships[1].at, "R1")
			-- Your own fort never stops your own ships.
			local own = board({ { 1, "R1" } })
			own.owners.R2 = 1
			own.forts.R2 = true
			local home = Rules.resolve(own, { moves = { [1] = move("R2") }, builds = {} })
			expect.equal(home.ships[1].at, "R2")
		end)

		-- Head to head into a held fort needs the other's strength + 2.
		local tie = Rules.resolve(b, { moves = { [1] = move("R1"), [2] = move("R2"), [3] = support(2) }, builds = {} })
		expect.equal(tie.ships[1].at, "R2")
		expect.equal(tie.ships[2].at, "R1")
		local through = Rules.resolve(b, { moves = { [1] = move("R1"), [2] = move("R2"), [3] = support(2), [4] = support(2) }, builds = {} })
		expect.equal(through.ships[2].at, "R2")
		expect.equal(through.owners.R2, 1)

		-- A fort still defends on the turn its ship sails out: 1 bounces, 2 follows it in.
		local s = board({ { 2, "R2" }, { 1, "R1" }, { 1, "C1" } })
		s.forts.R2 = true
		local stopped = Rules.resolve(s, { moves = { [1] = move("C2"), [2] = move("R2") }, builds = {} })
		expect.equal(stopped.ships[1].at, "C2")
		expect.equal(stopped.ships[2].at, "R1")
		expect.equal(stopped.owners.R2, 2)
		local follow = Rules.resolve(s, { moves = { [1] = move("C2"), [2] = move("R2"), [3] = support(2) }, builds = {} })
		expect.equal(follow.ships[2].at, "R2")
		expect.equal(follow.owners.R2, 1)
	end)

	t.test("P2 5. a ring through a foreign held fort fails all the way round", function()
		local b = board({ { 1, "R1" }, { 2, "C1" }, { 3, "R2" } })
		b.forts.C1 = true
		local after, events = Rules.resolve(b, { moves = { [1] = move("C1"), [2] = move("R2"), [3] = move("R1") }, builds = {} })
		expect.equal(after.ships[1].at, "R1")
		expect.equal(after.ships[2].at, "C1")
		expect.equal(after.ships[3].at, "R2")
		expect.equal(count(events, "bounce"), 3)
		expect.equal(count(events, "capture"), 0)
	end)

	t.test("P2 6. capture burns the fort; pushes skip foreign forts and partner islands, or sink", function()
		local b = board({ { 2, "R2" }, { 1, "R1" }, { 1, "C1" }, { 1, "G1" } })
		b.forts.R2 = true
		local after, events = Rules.resolve(b, { moves = { [2] = move("R2"), [3] = support(2), [4] = support(2) }, builds = {} })
		expect.falsy(after.forts.R2)
		local razed = find(events, "razed") :: Rules.Event
		expect.truthy(razed)
		expect.equal(razed.island, "R2")
		expect.equal(razed.seat, 1)
		expect.equal(razed.by, 2)

		-- Seat 2's ship on R2 is beaten; its only free neighbour is seat 3's empty R3.
		local function pushBoard(): Rules.Board
			local p = board({ { 1, "R1" }, { 1, "C1" }, { 2, "R2" }, { 2, "H2" }, { 2, "C2" }, { 3, "G1" } })
			p.owners.R3 = 3
			return p
		end
		local attack: Rules.Orders = { moves = { [1] = move("R2"), [2] = support(1) }, builds = {} }
		local open = Rules.resolve(pushBoard(), attack)
		expect.equal(open.ships[3].at, "R3")
		local fort = pushBoard()
		fort.forts.R3 = true
		local sunkFort, fortEvents = Rules.resolve(fort, attack)
		expect.equal(sunkFort.ships[3], nil)
		expect.contains(kinds(fortEvents), "sunk")
		local peace = Rules.addPact(pushBoard(), { id = 1, kind = "peace", from = 2, to = 3, turn = 1 })
		local sunkPeace, peaceEvents = Rules.resolve(peace, attack)
		expect.equal(sunkPeace.ships[3], nil)
		expect.contains(kinds(peaceEvents), "sunk")
		expect.falsy(find(peaceEvents, "broken")) -- a push never breaks a pact
	end)

	t.test("P2 7. fort cost and plans: 6, 9, 12; ships paid first; never on a lost island; from turn 3", function()
		local b = board({ { 1, "R1" } })
		b.owners.H1 = 1
		b.owners.C1 = 1
		b.turn = 3
		expect.equal(Rules.fortCost(b, 1, 0), 6)
		expect.equal(Rules.fortCost(b, 1, 1), 9)
		expect.equal(Rules.fortCost(b, 1, 2), 12)
		b.forts.C1 = true
		expect.equal(Rules.fortsOwned(b, 1), 1)
		expect.equal(Rules.fortCost(b, 1, 0), 9)
		b.forts.C1 = nil
		expect.equal(Rules.planCost(b, 1, 2, { "H1", "R1" }), 2 * Balance.SHIP_COST + 6 + 9)

		b.coin[1] = 9
		local function why(island: string, forts: { string }, ships: { string }): string?
			return select(2, Rules.checkFort(b, 1, island, forts, ships))
		end
		expect.truthy((Rules.checkFort(b, 1, "R1", {}, {})))
		expect.equal(why("R1", {}, { "H1" }), "A fort costs 6 coin") -- 4 + 6 > 9
		expect.equal(why("H1", { "R1" }, {}), "A fort costs 9 coin") -- 6 + 9 > 9
		expect.equal(why("R2", {}, {}), "Not your island")
		expect.equal(why("R1", { "R1" }, {}), "Already building a fort here")
		b.forts.C1 = true
		expect.equal(why("C1", {}, {}), "Already has a fort")
		b.forts.C1 = nil
		b.turn = 2
		expect.equal(why("R1", {}, {}), "Forts from turn 3")
		b.turn = 3
		-- A launch counts the forts already planned.
		expect.truthy((Rules.checkBuild(b, 1, "H1", {})))
		expect.falsy((Rules.checkBuild(b, 1, "H1", {}, { "R1" })))

		-- Ships are paid first: with 8 coin, a ship and a fort, only the ship is built.
		local pay = board({ { 1, "R1" } })
		pay.owners.H1 = 1
		pay.turn = 3
		pay.coin[1] = 8
		local paid, payEvents = Rules.resolve(pay, { moves = {}, builds = { [1] = { "H1" } }, forts = { [1] = { "R1" } } })
		expect.equal(Rules.shipCount(paid, 1), 2)
		expect.falsy(paid.forts.R1)
		expect.equal(paid.coin[1], 8 - Balance.SHIP_COST + Balance.INCOME.home + Balance.INCOME.reef)
		expect.falsy(find(payEvents, "fort"))
		-- With 10, both; the second planned fort (9 more) is not built and costs nothing.
		pay.coin[1] = 10
		pay.owners.C1 = 1
		local both, bothEvents = Rules.resolve(pay, { moves = {}, builds = { [1] = { "H1" } }, forts = { [1] = { "R1", "C1" } } })
		expect.equal(Rules.shipCount(both, 1), 2)
		expect.truthy(both.forts.R1)
		expect.falsy(both.forts.C1)
		local fortEvent = find(bothEvents, "fort") :: Rules.Event
		expect.equal(fortEvent.amount, 6)
		expect.equal(count(bothEvents, "fort"), 1)
		expect.equal(both.coin[1], 0 + Rules.income(both, 1))
		-- Two planned ships both launch when the plan was affordable.
		local two = board({ { 1, "R1" } })
		two.owners.H1, two.owners.G1, two.owners.C1 = 1, 1, 1
		two.coin[1] = 8
		expect.truthy((Rules.checkBuild(two, 1, "G1", { "H1" })))
		local launched = Rules.resolve(two, { moves = {}, builds = { [1] = { "H1", "G1" } } })
		expect.equal(Rules.shipCount(launched, 1), 3)

		-- No fort on an island lost this turn, and no coin spent.
		local lost = board({ { 1, "R2" }, { 2, "C1" }, { 2, "G1" } })
		lost.turn = 3
		lost.coin[1] = 20
		local gone, goneEvents = Rules.resolve(lost, { moves = { [2] = move("R2"), [3] = support(2) }, builds = {}, forts = { [1] = { "R2" } } })
		expect.equal(gone.owners.R2, 2)
		expect.falsy(gone.forts.R2)
		expect.falsy(find(goneEvents, "fort"))
		expect.equal(gone.coin[1], 20 + Rules.income(gone, 1))

		-- Not before turn 3.
		local early = board({ { 1, "R1" } })
		early.turn = 2
		early.coin[1] = 20
		local notYet = Rules.resolve(early, { moves = {}, builds = {}, forts = { [1] = { "R1" } } })
		expect.falsy(notYet.forts.R1)
		expect.equal(notYet.coin[1], 20 + Balance.INCOME.reef)

		-- A fort defends only from the next turn.
		local new = board({ { 2, "R2" }, { 1, "R1" }, { 1, "C1" } })
		new.turn = 3
		new.coin[2] = 20
		local attack = { [2] = move("R2"), [3] = support(2) }
		local same = Rules.resolve(new, { moves = attack, builds = {}, forts = { [2] = { "R2" } } })
		expect.equal(same.owners.R2, 1)
		expect.falsy(same.forts.R2)
		local built = Rules.resolve(new, { moves = {}, builds = {}, forts = { [2] = { "R2" } } })
		expect.truthy(built.forts.R2)
		local later = Rules.resolve(built, { moves = attack, builds = {} })
		expect.equal(later.owners.R2, 2)
	end)

	t.test("P2 8. score = islands - broken pacts; ties go to coin, ships, the lower seat; the win uses the score", function()
		local b = board({ { 1, "R1" }, { 2, "R2" } })
		b.owners.H1, b.owners.C1 = 1, 1 -- seat 1: 3 islands
		b.owners.H2 = 2 -- seat 2: 2 islands
		b.breaks = { { turn = 1, breaker = 1, victim = 2, what = "peace" } }
		expect.equal(Rules.breaksBy(b, 1), 1)
		expect.equal(Rules.breaksBy(b, 2), 0)
		expect.equal(Rules.score(b, 1), 2)
		expect.equal(Rules.score(b, 2), 2)
		b.coin[1], b.coin[2], b.coin[3] = 5, 6, 0
		expect.deepEqual(Rules.standings(b), { 2, 1, 3 }) -- equal score: more coin
		b.coin[1] = 6
		b.ships[3] = { id = 3, owner = 2, at = "H2" }
		b.nextShip = 4
		expect.deepEqual(Rules.standings(b), { 2, 1, 3 }) -- equal coin: more ships
		b.ships[3] = nil
		expect.deepEqual(Rules.standings(b), { 1, 2, 3 }) -- all equal: the lower seat

		-- 11 islands with one broken pact is a score of 10: no win yet. 12 islands is.
		local w = board({ { 1, "R1" } })
		for _, id in { "H1", "R1", "C1", "C6", "R2", "R6", "H2", "H6", "C2", "C5" } do
			w.owners[id] = 1
		end
		w.breaks = { { turn = 1, breaker = 1, victim = 2, what = "peace" } }
		local after = Rules.resolve(w, { moves = { [1] = move("G1") }, builds = {} })
		expect.equal(Rules.islandCount(after, 1), 11)
		expect.equal(Rules.score(after, 1), 10)
		expect.falsy(after.over)
		expect.equal(after.turn, 2)
		w.owners.C4 = 1
		local won = Rules.resolve(w, { moves = { [1] = move("G1") }, builds = {} })
		expect.truthy(won.over)
		expect.equal(won.winner, 1)
	end)

	t.test("P2 9. resolve never changes its input (forts, pacts, breaks too); wire round trip; same in, same out", function()
		local b = Rules.newBoard(6)
		b.turn = 4
		b.forts.H1 = true
		b = Rules.addPact(b, { id = 1, kind = "peace", from = 1, to = 2, turn = 4 })
		b = Rules.addPact(b, { id = 2, kind = "peace", from = 3, to = 4, turn = 4 })
		b.breaks = { { turn = 2, breaker = 5, victim = 6, what = "peace" } }
		b.coin[1] = 30
		-- Seat 1's reef ship blockades its partner's reef (a break), two ships race for C1, seat 3 launches, seat 1 forts.
		local orders: Rules.Orders = {
			moves = { [1] = move("C1"), [2] = blockade("R2"), [3] = move("C1"), [5] = move("C3") },
			builds = { [3] = { "H3" } },
			forts = { [1] = { "R1" } },
		}
		local before = Rules.toWire(b)
		local after, events = Rules.resolve(b, orders)
		expect.deepEqual(Rules.toWire(b), before)
		expect.equal(#b.breaks, 1)
		expect.equal(#b.pacts, 2)
		expect.falsy(b.forts.R1)
		expect.equal(#after.breaks, 2)
		expect.equal(#after.pacts, 1)
		expect.truthy(after.forts.R1)
		expect.equal(events[1].kind, "broken")
		local again, eventsAgain = Rules.resolve(b, orders)
		expect.deepEqual(Rules.toWire(again), Rules.toWire(after))
		expect.deepEqual(eventsAgain, events)

		local back = Rules.fromWire(Rules.toWire(after))
		expect.deepEqual(Rules.toWire(back), Rules.toWire(after))
		expect.truthy(back.forts.H1)
		expect.truthy(back.forts.R1)
		expect.equal(back.nextPact, after.nextPact)
		expect.deepEqual(back.pacts, after.pacts)
		expect.deepEqual(back.breaks, after.breaks)
		-- A wire without the Phase 2 fields gets the defaults.
		local old = Rules.toWire(Rules.newBoard(4))
		old.forts, old.pacts, old.nextPact, old.breaks = nil, nil, nil, nil
		local fresh = Rules.fromWire(old)
		expect.deepEqual(fresh.forts, {})
		expect.deepEqual(fresh.pacts, {})
		expect.equal(fresh.nextPact, 1)
		expect.deepEqual(fresh.breaks, {})
	end)

	t.test("P2 10. trade: a standing peace pays +1 each, in its last turn too, not on the turn it breaks", function()
		local b = Rules.addPact(board({ { 1, "R1" }, { 2, "R2" } }), { id = 1, kind = "peace", from = 1, to = 2, turn = 1 })
		expect.equal(b.pacts[1].untilTurn, 3)
		local quiet: Rules.Orders = { moves = {}, builds = {} }
		local t1, e1 = Rules.resolve(b, quiet)
		expect.equal(t1.coin[1], b.coin[1] + Balance.INCOME.reef + Balance.TRADE_COIN)
		expect.equal(t1.coin[2], b.coin[2] + Balance.INCOME.reef + Balance.TRADE_COIN)
		expect.equal(count(e1, "trade"), 2)
		local trade = find(e1, "trade") :: Rules.Event
		expect.equal(trade.seat, 1)
		expect.equal(trade.by, 2)
		local t2 = Rules.resolve(t1, quiet)
		local t3, e3 = Rules.resolve(t2, quiet) -- its last turn: paid, then it ends
		expect.equal(count(e3, "trade"), 2)
		local kindsOf3 = kinds(e3)
		local tradeAt, expiredAt = table.find(kindsOf3, "trade") :: number, table.find(kindsOf3, "expired") :: number
		expect.truthy(tradeAt < expiredAt)
		expect.equal(#t3.pacts, 0)
		local _, e4 = Rules.resolve(t3, quiet)
		expect.equal(count(e4, "trade"), 0)
		-- Seat 1 sails into seat 2's R2 (it bounces): broken, so no trade for either side.
		local broken, eb = Rules.resolve(b, { moves = { [1] = move("R2") }, builds = {} })
		expect.equal(count(eb, "trade"), 0)
		expect.equal(broken.coin[2], b.coin[2] + Balance.INCOME.reef)
	end)

	t.test("P2 11. every ship stands on its owner's island after pushes, captures and launches", function()
		local b = board({ { 1, "R1" }, { 1, "C1" }, { 2, "R2" }, { 3, "G2" } })
		b.owners.H1 = 1
		b.coin[1] = 10
		local after, events = Rules.resolve(b, { moves = { [1] = move("R2"), [2] = support(1), [4] = move("G1") }, builds = { [1] = { "H1" } } })
		expect.contains(kinds(events), "pushed")
		expect.contains(kinds(events), "capture")
		expect.contains(kinds(events), "build")
		local at = {}
		for _, ship in after.ships do
			expect.equal(after.owners[ship.at], ship.owner)
			expect.falsy(at[ship.at])
			at[ship.at] = true
		end
	end)

	t.test("P2 12. pacts change who wins: help into a fort (scenario helpfort)", function()
		local s = Scenarios.helpfort()
		local results: { [string]: { after: Rules.Board, events: { Rules.Event } } } = {}
		for _, v in s.variants do
			local after, events = Rules.resolve(v.board, v.orders)
			expect.truthy(after.over)
			expect.equal(after.winner, v.winner)
			results[v.id] = { after = after, events = events }
		end
		local alone = results.alone
		expect.equal(alone.after.owners.G1, 3)
		expect.contains(kinds(alone.events), "bounce")
		expect.equal(Rules.score(alone.after, 3), 6)
		expect.equal(Rules.score(alone.after, 1), 5)

		local kept = results.kept
		expect.equal(kept.events[1].kind, "kept")
		expect.equal(kept.events[1].seat, 2)
		expect.equal(kept.events[1].by, 1)
		expect.equal(kept.after.owners.G1, 1)
		expect.contains(kinds(kept.events), "razed")
		expect.equal(Rules.score(kept.after, 1), 6)
		expect.equal(Rules.score(kept.after, 3), 5)

		local broken = results.broken
		local e = broken.events[1]
		expect.equal(e.kind, "broken")
		expect.equal(e.seat, 2)
		expect.equal(e.by, 1)
		expect.equal(e.what, "help")
		expect.equal(e.island, "G1")
		expect.equal(broken.after.owners.G1, 3)
		expect.equal(Rules.breaksBy(broken.after, 2), 1)
		expect.equal(Rules.score(broken.after, 2), Rules.islandCount(broken.after, 2) - 1)
	end)

	t.test("P2 13. pacts change who wins: the -1 (scenario oath)", function()
		local s = Scenarios.oath()
		expect.equal(Rules.islandCount(s.board, 1), 7)
		expect.equal(Rules.islandCount(s.board, 2), 8)
		for _, v in s.variants do
			local after = Rules.resolve(v.board, v.orders)
			expect.truthy(after.over)
			expect.equal(after.winner, v.winner)
			expect.equal(Rules.islandCount(after, 1), 8)
			if v.id == "peace" then
				expect.equal(Rules.breaksBy(after, 1), 1)
				expect.equal(Rules.score(after, 1), 7)
			else
				expect.equal(Rules.breaksBy(after, 1), 0)
				expect.equal(Rules.score(after, 1), 8)
				expect.equal(Rules.score(after, 2), 8)
				expect.truthy(after.coin[1] > after.coin[2])
			end
		end
	end)
end
