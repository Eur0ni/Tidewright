--!strict
-- The report's "why a move failed" numbers (Jakub's onboarding pass, 28 Nov): a bounce event carries its own strength
-- (`amount`) and what stopped it (`power`), so the HUD can say "Blocked: 1 vs 2 at Gull Cove". View never sends
-- `power` in a fog window (it would count hidden supporters).
-- Lanes used: H1: R1 C1 C6 | R1: H1 C1 C6 R2 R6 G1 | C1: H1 H2 R1 R2 | R2: H2 C1 C2 R1 R3 G1 | H2: R2 C1 C2

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local View = require(script.Parent.Parent.Match.View)

local function board(ships: { { any } }): Rules.Board
	local b = Rules.newBoard(3)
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

local function bounceOf(events: { Rules.Event }, ship: number): Rules.Event?
	for _, e in events do
		if e.kind == "bounce" and e.ship == ship then
			return e
		end
	end
	return nil
end

return function(t)
	local expect = t.expect

	t.test("a race for an empty island: both bounce, 1 vs 1", function()
		local b = board({ { 1, "H1" }, { 2, "H2" } })
		local _, events = Rules.resolve(b, { moves = { [1] = { kind = "move", to = "C1" }, [2] = { kind = "move", to = "C1" } }, builds = {} })
		local e = bounceOf(events, 1) :: Rules.Event
		expect.truthy(e)
		expect.equal(e.amount, 1)
		expect.equal(e.power, 1)
	end)

	t.test("an attack on a held island: 1 vs 1, then 1 vs 2 with a supported hold, then 1 vs 2 with a fort", function()
		local b = board({ { 1, "R1" }, { 2, "C1" } })
		local _, events = Rules.resolve(b, { moves = { [1] = { kind = "move", to = "C1" } }, builds = {} })
		local e = bounceOf(events, 1) :: Rules.Event
		expect.equal(e.amount, 1)
		expect.equal(e.power, 1)

		local b2 = board({ { 1, "R1" }, { 2, "C1" }, { 2, "R2" } })
		local _, events2 = Rules.resolve(b2, { moves = { [1] = { kind = "move", to = "C1" }, [3] = { kind = "support", ship = 2 } }, builds = {} })
		expect.equal((bounceOf(events2, 1) :: Rules.Event).power, 2)

		local b3 = board({ { 1, "R1" }, { 2, "C1" } })
		b3.forts.C1 = true
		local _, events3 = Rules.resolve(b3, { moves = { [1] = { kind = "move", to = "C1" } }, builds = {} })
		expect.equal((bounceOf(events3, 1) :: Rules.Event).power, 2)
	end)

	t.test("a supported attack that still fails says 2 vs 2", function()
		local b = board({ { 1, "R1" }, { 1, "H1" }, { 2, "C1" }, { 2, "R2" } })
		local moves = {
			[1] = { kind = "move", to = "C1" },
			[2] = { kind = "support", ship = 1 },
			[4] = { kind = "support", ship = 3 },
		}
		local _, events = Rules.resolve(b, { moves = moves, builds = {} })
		local e = bounceOf(events, 1) :: Rules.Event
		expect.equal(e.amount, 2)
		expect.equal(e.power, 2)
	end)

	t.test("your own ship in the way: no opposing strength", function()
		local b = board({ { 1, "H1" }, { 1, "R1" } })
		local _, events = Rules.resolve(b, { moves = { [1] = { kind = "move", to = "R1" } }, builds = {} })
		local e = bounceOf(events, 1) :: Rules.Event
		expect.truthy(e)
		expect.equal(e.amount, 1)
		expect.equal(e.power, nil)
	end)

	t.test("View sends a bounce's opposing strength on clear turns, never in a fog window", function()
		local events: { Rules.Event } = { { kind = "bounce", ship = 1, seat = 1, from = "R1", to = "C1", amount = 1, power = 2 } }
		local clear = View.events(events, 1, nil)
		expect.equal(clear[1].power, 2)
		expect.equal(clear[1].amount, 1)
		local fogged = View.events(events, 1, { R1 = true, C1 = true })
		expect.equal(fogged[1].power, nil)
		expect.equal(fogged[1].amount, 1)
	end)
end
