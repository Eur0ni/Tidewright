--!strict
-- Fixed boards and fixed orders for the visual checks of the board art (Q25 brief, 6 Dec 2026). Development only:
-- loaded by the DevTools `scenario <id>` command in Studio, never by a live server. Pure (Rules and Map only), so
-- VisualScenarios.spec plays every scripted turn offline and checks it gives the events the check needs.
--
-- Why scripted orders: the AI captains plan with randomness, so "two ships bounce on C1" or "every colour next to my
-- ship" would only happen by luck. A scenario gives each listed seat its exact orders for a turn (MatchService uses
-- them at the lock instead of the AI's plan, or instead of the human's own orders when the seat is listed); seats that
-- are not listed hold, and the AI makes no pact offers. The rules themselves are untouched: Rules.resolve plays the
-- orders exactly as in a real match.
--
-- Ship ids on the standard start board (Rules.newBoard): seat k has ship 2k-1 on its home H{k} and ship 2k on its
-- reef R{k}. Lanes (Config/Map): H{k}: R{k} C{k} C{k-1} | R{k}: H{k} C{k} C{k-1} R{k-1} R{k+1} (+ G for R1..R6)
-- | G{g}: R{2g-1} R{2g} G{g+1} G{g-1}.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Map = require(ReplicatedStorage.Shared.Config.Map)

export type SeatOrders = { moves: { [number]: Rules.Order }, builds: { string }, forts: { string } } -- as View.Pending

export type Script = {
	turns: { [number]: { [number]: SeatOrders } }, -- turn -> seat -> orders for that seat
	quiet: boolean, -- no AI pact offers (they cover the screen and change nothing the check needs)
}

export type Visual = {
	id: string,
	title: string,
	board: Rules.Board,
	script: Script,
	check: { string }, -- what to look at, in order (shown by the command, repeated in docs)
	expect: { [number]: { { kind: string, to: string? } } }, -- per scripted turn: events the resolve must contain
}

local VisualScenarios = {}

local function holdAll(): SeatOrders
	return { moves = {}, builds = {}, forts = {} }
end

local function moves(list: { [number]: string }): SeatOrders
	local m = {}
	for ship, to in list do
		m[ship] = { kind = "move", to = to }
	end
	return { moves = m, builds = {}, forts = {} }
end

-- Forts and labels: a fort on every island kind, flying every seat's colour, plus owned islands without a fort next
-- to them for contrast. Turn 3 (so it is not the opening board); nobody moves.
function VisualScenarios.visforts(): Visual
	local b = Rules.newBoard(6)
	b.turn = 3
	local owned = { C2 = 2, G1 = 3, C3 = 3, R4 = 4, G2 = 5, C6 = 6, C1 = 1 }
	for id, seat in owned do
		b.owners[id] = seat
	end
	for _, id in { "H1", "C2", "G1", "R4", "G2", "C6" } do
		b.forts[id] = true -- a fort needs an owner: every one of these is owned above or by the start board
	end
	return {
		id = "visforts",
		title = "Forts on every island kind, in every colour",
		board = b,
		script = { turns = {}, quiet = true },
		check = {
			"forts: H1 (seat 1, home), C2 (2, cove), G1 (3, great port), R4 (4, reef), G2 (5, great), C6 (6, cove)",
			"no fort on C1 (seat 1), C3 (seat 3): the badge must not show there",
			"labels at 600 / 300 / 140 / 60 / 30 studs: names, fort badges, nothing on top of the HUD",
		},
		expect = {},
	}
end

-- Contested islands: on turn 1 two pairs of equal ships sail into the same empty cove and bounce (C1: seats 1 and 2,
-- C4: seats 4 and 5); seat 3 takes C3 unopposed (a capture, not contested). From turn 2 the zigzag must show on C1
-- and C4 only.
function VisualScenarios.viscontest(): Visual
	local b = Rules.newBoard(6)
	return {
		id = "viscontest",
		title = "Two bounces (C1, C4) and one capture (C3)",
		board = b,
		script = {
			turns = {
				[1] = {
					[1] = moves({ [2] = "C1" }), -- R1 -> C1
					[2] = moves({ [4] = "C1" }), -- R2 -> C1 (R2-C1 lane)
					[3] = moves({ [5] = "C3" }), -- H3 -> C3
					[4] = moves({ [8] = "C4" }), -- R4 -> C4
					[5] = moves({ [10] = "C4" }), -- R5 -> C4 (R5-C4 lane)
				},
			},
			quiet = true,
		},
		check = {
			"press Ready (or skipPhase): during the Tide both ships sail to C1 and back, both to C4 and back",
			"turn 2: the contested zigzag on C1 and C4, none on C3 (taken by seat 3) or anywhere else",
			"the zigzag readable at 600 and 140 studs and on the phone preview",
		},
		expect = {
			[1] = { { kind = "bounce", to = "C1" }, { kind = "bounce", to = "C4" }, { kind = "capture" } },
		},
	}
end

-- Every ownership colour next to one ship: seat 1's reef ship (ship 2 on R1) has six lanes, and each leads to an
-- island of a different seat. Everything else is out of reach. Nobody moves, so the board stays for as long as needed.
VisualScenarios.COLOURS = { H1 = 1, R2 = 2, C1 = 3, C6 = 4, G1 = 5, R6 = 6 }
function VisualScenarios.viscolours(): Visual
	local b = Rules.newBoard(6)
	for id, seat in VisualScenarios.COLOURS do
		b.owners[id] = seat
	end
	return {
		id = "viscolours",
		title = "Every colour next to ship 2 (R1); valid and invalid destinations",
		board = b,
		script = { turns = {}, quiet = true },
		check = {
			"select every island: H1 (you), R2 (blue), C1 (yellow), C6 (green), G1 (pink), R6 (white), C2 (free)",
			"tap ship 2 on R1: H1 R2 C1 C6 G1 R6 are valid destinations, nothing else",
			"with ship 2 chosen, tap C2, H2 and G2: each must be refused (invalid destination)",
		},
		expect = {},
	}
end

-- The camera during turn resolution: two scripted turns with ships crossing the whole bay at once (ten moves,
-- captures everywhere and one bounce on G1), so the Tide lasts and the camera can be moved, zoomed and turned
-- while ships sail.
function VisualScenarios.vistide(): Visual
	local b = Rules.newBoard(6)
	local t1: { [number]: SeatOrders } = {}
	local t2: { [number]: SeatOrders } = {}
	for k = 1, 6 do
		local home, reef = 2 * k - 1, 2 * k
		local list: { [number]: string } = { [home] = `C{k}` } -- H{k} -> C{k}: six captures
		if k == 1 or k == 2 then
			list[reef] = "G1" -- R1 and R2 both into G1: a bounce
		elseif k == 3 or k == 5 then
			list[reef] = `G{(k + 1) / 2}` -- R3 -> G2, R5 -> G3: captures in the middle
		end -- R4 and R6 hold
		t1[k] = moves(list)
		t2[k] = moves({ [home] = `H{k}` }) -- the cove ship sails home again: a second, shorter tide
	end
	return {
		id = "vistide",
		title = "Ten moves at once, then six ships home",
		board = b,
		script = { turns = { [1] = t1, [2] = t2 }, quiet = true },
		check = {
			"during each Tide: zoom from 600 to 30 and back, pan, turn (Phase B), press Whole bay",
			"no jump, no fight between the camera and the ships' glide, labels follow",
			"turn 2: the zigzag on G1 only",
		},
		expect = {
			[1] = { { kind = "bounce", to = "G1" }, { kind = "capture" } },
			[2] = { { kind = "move" } },
		},
	}
end

VisualScenarios.ALL = {
	visforts = VisualScenarios.visforts,
	viscontest = VisualScenarios.viscontest,
	viscolours = VisualScenarios.viscolours,
	vistide = VisualScenarios.vistide,
}

-- The orders for one turn: every seat holds unless the script names it (a dev check must not depend on the AI).
function VisualScenarios.ordersFor(script: Script, turn: number, seats: number): { [number]: SeatOrders }
	local out = {}
	local listed = script.turns[turn] or {}
	for seat = 1, seats do
		out[seat] = listed[seat] or holdAll()
	end
	return out
end

-- every island id next to `island` (Config/Map lanes), sorted
function VisualScenarios.neighbours(island: string): { string }
	local list = {}
	for _, lane in Map.LANES do
		if lane[1] == island then
			table.insert(list, lane[2])
		elseif lane[2] == island then
			table.insert(list, lane[1])
		end
	end
	table.sort(list)
	return list
end

return VisualScenarios
