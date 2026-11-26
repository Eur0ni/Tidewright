--!strict
-- Fixed boards that show pacts changing who wins (docs/PHASE2-SPEC.md 9.1 #12 and #13). Pure: Rules.spec plays
-- them offline, and the DevTools `scenario` command loads them for the video. Each scenario has a start board
-- (for live play) and variants: a board, the orders of the last turn, and who wins.
--
-- Lanes used here (Config/Map): G1: R1 R2 G2 G3 | C3: H3 H4 R3 R4

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Pacts = require(ReplicatedStorage.Shared.Pacts)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)

export type Variant = {
	id: string,
	board: Rules.Board, -- the board the orders are given on
	orders: Rules.Orders,
	winner: number, -- who wins after resolve (the last turn)
	note: string,
}

export type Scenario = {
	id: string,
	title: string,
	board: Rules.Board, -- the start board for live play
	offer: Pacts.Offer?, -- the pact the story turns on (already on the board, or one to make live)
	ships: { [string]: number }, -- named ship ids
	variants: { Variant },
}

local Scenarios = {}

-- A board on the last turn with no ships and no owners; `islands` = { [seat] = { island ids } }, `ships` = { {seat,
-- island}, ... } get ids 1, 2, 3... (each ship stands on an island its seat owns).
local function lastTurn(seats: number, islands: { { string } }, ships: { { any } }, coin: number): Rules.Board
	local b = Rules.newBoard(seats)
	b.turn = Balance.MAX_TURNS
	b.ships = {}
	b.nextShip = 1
	for id in b.owners do
		b.owners[id] = 0
	end
	for seat, list in islands do
		for _, island in list do
			b.owners[island] = seat
		end
	end
	for _, entry in ships do
		local seat, island = entry[1] :: number, entry[2] :: string
		assert(b.owners[island] == seat, `scenario ship on {island} must stand on its own island`)
		b.ships[b.nextShip] = { id = b.nextShip, owner = seat, at = island }
		b.nextShip += 1
	end
	for seat = 1, seats do
		b.coin[seat] = coin
	end
	return b
end

-- 9.1 #12, help into a fort. Turn 12. Seat 3 holds fortified Old Light (G1) with a ship and leads 6-5. Seat 1 sails
-- R1 -> G1 with its own support from G2: 2 against 1 + fort = 2, a bounce, and seat 3 wins. With seat 2's kept
-- promise from R2 the attack is 3 and seat 1 takes G1 and wins 6-5. If seat 2 breaks the promise, seat 3 wins and
-- seat 2 is marked (-1).
function Scenarios.helpfort(): Scenario
	local base = lastTurn(6, {
		{ "H1", "R1", "C1", "C6", "G2" }, -- seat 1: 5 islands
		{ "H2", "R2" }, -- seat 2
		{ "G1", "G3", "H3", "R3", "C2", "C3" }, -- seat 3: 6 islands, the fort on G1
		{ "H4", "R4" },
		{ "H5", "R5" },
		{ "H6", "R6" },
	}, {
		{ 1, "R1" }, -- 1: the attacker
		{ 1, "G2" }, -- 2: seat 1's own support
		{ 2, "R2" }, -- 3: seat 2's helper
		{ 3, "G1" }, -- 4: the defender in the fort
		{ 4, "H4" },
		{ 5, "H5" },
		{ 6, "H6" },
	}, 10)
	base.forts.G1 = true
	local offer: Pacts.Offer = { id = 1, kind = "help", from = 1, to = 2, turn = base.turn, ship = 1, island = "G1" }
	local pacted = Rules.addPact(base, offer)

	local alone: Rules.Orders = {
		moves = { [1] = { kind = "move", to = "G1" }, [2] = { kind = "support", ship = 1 } },
		builds = {},
		forts = {},
	}
	local kept: Rules.Orders = {
		moves = {
			[1] = { kind = "move", to = "G1" },
			[2] = { kind = "support", ship = 1 },
			[3] = { kind = "support", ship = 1, to = "G1" },
		},
		builds = {},
		forts = {},
	}
	return {
		id = "helpfort",
		title = "Help into a fort",
		board = base,
		offer = offer,
		ships = { attacker = 1, support = 2, helper = 3, defender = 4 },
		variants = {
			{ id = "alone", board = base, orders = alone, winner = 3, note = "2 against 1 + fort: the attack bounces, seat 3 wins 6-5" },
			{ id = "kept", board = pacted, orders = kept, winner = 1, note = "seat 2 keeps its promise: 3 > 2, seat 1 takes G1 and wins 6-5" },
			{ id = "broken", board = pacted, orders = alone, winner = 3, note = "seat 2 breaks its promise: a bounce, seat 3 wins, seat 2 scores -1" },
		},
	}
end

-- 9.1 #13, the -1. Turn 12. Seat 1 has 7 islands and 20 coin, seat 2 has 8 islands and 5 coin, and seat 1 is at
-- peace with seat 3. Seat 1's ship on Widow's Step (C3) can take an empty island of seat 3 (R3) or of seat 4 (R4).
-- Into seat 3's: 8 islands - 1 broken pact = 7, so seat 2 wins. Into seat 4's: 8 against 8, coin decides, seat 1 wins.
function Scenarios.oath(): Scenario
	local base = lastTurn(6, {
		{ "H1", "R1", "C1", "C3", "C6", "G1", "G2" }, -- seat 1: 7 islands
		{ "H2", "R2", "C2", "C4", "C5", "R5", "R6", "G3" }, -- seat 2: 8 islands
		{ "H3", "R3" }, -- seat 3: at peace with seat 1
		{ "H4", "R4" },
		{ "H5" },
		{ "H6" },
	}, {
		{ 1, "C3" }, -- 1: the ship that chooses
		{ 1, "H1" },
		{ 2, "H2" },
		{ 2, "G3" },
		{ 3, "H3" },
		{ 4, "H4" },
		{ 5, "H5" },
		{ 6, "H6" },
	}, 10)
	base.coin[1] = 20
	base.coin[2] = 5
	local offer: Pacts.Offer = { id = 1, kind = "peace", from = 1, to = 3, turn = base.turn }
	local board = Rules.addPact(base, offer)
	return {
		id = "oath",
		title = "The -1",
		board = board,
		offer = offer,
		ships = { chooser = 1 },
		variants = {
			{
				id = "peace",
				board = board,
				orders = { moves = { [1] = { kind = "move", to = "R3" } }, builds = {}, forts = {} },
				winner = 2,
				note = "seat 1 breaks the peace for R3: 8 islands - 1 = 7, seat 2 wins with 8",
			},
			{
				id = "nopact",
				board = board,
				orders = { moves = { [1] = { kind = "move", to = "R4" } }, builds = {}, forts = {} },
				winner = 1,
				note = "seat 1 takes R4 (no pact): 8 against 8, seat 1 has more coin and wins",
			},
		},
	}
end

-- Every scenario by id, for the DevTools `scenario <id>` command.
Scenarios.ALL = {
	helpfort = Scenarios.helpfort,
	oath = Scenarios.oath,
}

return Scenarios
