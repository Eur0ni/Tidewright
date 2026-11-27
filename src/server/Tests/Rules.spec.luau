--!strict
-- The rules engine (src/shared/Rules.luau) on small hand-made boards. Lanes used here (Config/Map):
--   H1: R1 C1 C6 | R1: H1 C1 C6 R2 R6 G1 | C1: H1 H2 R1 R2 | R2: H2 C1 C2 R1 R3 G1 | G1: R1 R2 G2 G3

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)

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
end
