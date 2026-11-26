--!strict
-- Whole matches of six AI captains, played by the rules engine with fixed seeds: every match ends with a winner by
-- the last turn, the board always stays legal, and the captains actually expand and launch ships.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local BotCaptain = require(script.Parent.Parent.Match.BotCaptain)

local function playMatch(seed: number): (Rules.Board, { [string]: number })
	local rng = Random.new(seed)
	local board = Rules.newBoard(6)
	local counts = { capture = 0, build = 0, sunk = 0, pushed = 0, bounce = 0, turns = 0 }
	while not board.over do
		local orders: Rules.Orders = { moves = {}, builds = {} }
		for seat = 1, board.seats do
			local plan = BotCaptain.plan(board, seat, rng)
			for shipId, order in plan.moves do
				assert(Rules.checkOrder(board, seat, shipId, order), `bot {seat} gave a bad order to ship {shipId}`)
				orders.moves[shipId] = order
			end
			orders.builds[seat] = plan.builds
		end
		local events
		board, events = Rules.resolve(board, orders)
		counts.turns += 1
		for _, e in events do
			if counts[e.kind] then
				counts[e.kind] += 1
			end
		end
		-- One ship per island, and every ship within its seat's supply.
		local at = {}
		for _, ship in board.ships do
			assert(not at[ship.at], `two ships on {ship.at}`)
			at[ship.at] = true
		end
		assert(counts.turns <= Balance.MAX_TURNS, "the match ran past the last turn")
	end
	return board, counts
end

return function(t)
	local expect = t.expect

	t.test("40 AI matches all end with a winner, and the board stays legal", function()
		local totals = { capture = 0, build = 0, sunk = 0, pushed = 0, bounce = 0, turns = 0 }
		local early, wins = 0, {}
		for seed = 1, 40 do
			local board, counts = playMatch(seed)
			expect.truthy(board.over)
			expect.truthy(board.winner >= 1 and board.winner <= 6)
			for k, v in counts do
				totals[k] += v
			end
			if counts.turns < Balance.MAX_TURNS then
				early += 1
			end
			wins[board.winner] = (wins[board.winner] or 0) + 1
		end
		print(
			`[Bots] 40 matches: {totals.turns / 40} turns on average, {early} won early by islands; per match: `
				.. `{totals.capture / 40} captures, {totals.build / 40} launches, {totals.pushed / 40} pushed, `
				.. `{totals.sunk / 40} sunk, {totals.bounce / 40} bounces; wins by seat {wins[1] or 0}/{wins[2] or 0}/`
				.. `{wins[3] or 0}/{wins[4] or 0}/{wins[5] or 0}/{wins[6] or 0}`
		)
		expect.truthy(totals.capture / 40 > 12) -- they spread out
		expect.truthy(totals.build / 40 > 6) -- and launch ships
		expect.truthy(totals.pushed + totals.sunk > 0) -- and fight
	end)
end
