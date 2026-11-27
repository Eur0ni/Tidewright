--!strict
-- Whole matches of six AI captains with pacts (docs/PHASE2-SPEC.md 9.3), played in the same order as live: views,
-- diplomacy (offers answered at once), contexts and plans, resolve. Fixed seeds: rngPlan = Random.new(seed),
-- rngTalk = Random.new(seed + 7919), fog on turns 4 and 8.
--
-- Always checked (offline and in Studio): every match ends with a winner, every bot order is legal on the true
-- board, every ship stands on its owner's island at the start of each turn, one ship per island, no broken pact
-- stays standing, no AI offers to a captain who wronged it, no break the AI didn't choose, fog payloads pass the
-- audit, the same seed plays the same match. Offline only (Roblox's Random differs from the offline stand-in): the
-- 100-seed bands, the seat splits and the diplomacy-off baseline.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local BotMatch = require(script.Parent.BotMatch)

local OFFLINE = (Instance :: any) == nil

local function percentile(list: { number }, p: number): number
	local sorted = table.clone(list)
	table.sort(sorted)
	return sorted[math.max(1, math.ceil(#sorted * p))]
end

local function round(x: number): number
	return math.floor(x * 10 + 0.5) / 10
end

return function(t)
	local expect = t.expect
	local SEEDS = if OFFLINE then 100 else 40
	local leaderWon: { [number]: boolean } = {} -- base run: did the turn-8 leader win? (reused by the baseline)
	local traces: { [number]: { string } } = {}

	t.test(`{SEEDS} AI matches with pacts: legal, every break chosen, fog audited, the same seed plays the same`, function()
		local n = SEEDS
		local sum: { [string]: number } = {}
		local coins: { number } = {}
		local wins: { [number]: number } = {}
		local withBreak, oathWins, early = 0, 0, 0
		for seed = 1, n do
			local board, s = BotMatch.play(seed, { diplomacy = true, audit = true })
			leaderWon[seed] = board.winner == s.leader8
			traces[seed] = s.trace
			expect.truthy(board.over)
			expect.truthy(board.winner >= 1 and board.winner <= 6)
			for k, v in s :: any do
				if type(v) == "number" then
					sum[k] = (sum[k] or 0) + v
				end
			end
			for _, c in s.coin do
				table.insert(coins, c)
			end
			wins[board.winner] = (wins[board.winner] or 0) + 1
			if #board.breaks > 0 then
				withBreak += 1
				if Rules.breaksBy(board, board.winner) > 0 then
					oathWins += 1
				end
			end
			if s.turns < Balance.MAX_TURNS then
				early += 1
			end
		end
		local function per(k: string): number
			return round((sum[k] or 0) / n)
		end
		local most = 0
		for _, w in wins do
			most = math.max(most, w)
		end
		local keptRate = if sum.kept + sum.helpBroken > 0 then sum.kept / (sum.kept + sum.helpBroken) else 1
		print(
			`[Bots] {n} matches with pacts (Phase 1 in brackets): {early} won early; per match `
				.. `captures {per("capture")} (18.6), late {per("late")} (5.6), launches {per("build")} (12.3), `
				.. `pushed+sunk {round((sum.pushed + sum.sunk) / n)} (7.6), forts {per("fort")} razed {per("razed")}, `
				.. `blockades {per("blockade")}, end coin median {percentile(coins, 0.5)} p90 {percentile(coins, 0.9)} (63/87), `
				.. `peace made {per("made")} renewed {per("renewed")}, pairs at peace per turn `
				.. `{round(sum.peaceTurns / 2 / sum.turns)}, help kept {per("kept")} ({math.floor(keptRate * 100)}%), `
				.. `peace breaks {per("peaceBroken")}, matches with a break {math.floor(withBreak / n * 100)}%, `
				.. `Oathbreakers win {if withBreak > 0 then math.floor(oathWins / withBreak * 100) else 0}% of those, `
				.. `most wins by one seat {math.floor(most / n * 100)}% (20%), {sum.audited} fog payloads audited`
		)
		expect.truthy(sum.audited > 0)
		expect.truthy(per("capture") > 10) -- they still spread out and fight
		expect.truthy(sum.fort > 0 and sum.blockade > 0 and sum.made > 0)

		-- The same seed twice: identical boards and events every turn.
		local a = { trace = traces[3] }
		local _, b = BotMatch.play(3, { diplomacy = true })
		expect.equal(#a.trace, #b.trace)
		for i, line in a.trace do
			expect.equal(line, b.trace[i])
		end

		if OFFLINE then
			-- The bands (PHASE2-SPEC 9.3), measured with the real code.
			expect.truthy(per("capture") >= 14 and per("late") >= 4.5)
			expect.truthy(per("build") >= 7 and per("build") <= 14 and (sum.pushed + sum.sunk) / n >= 3.5)
			expect.truthy(per("fort") >= 10 and per("fort") <= 22 and per("razed") >= 0.2)
			expect.truthy(per("blockade") >= 25 and per("blockade") <= 60)
			expect.truthy(percentile(coins, 0.5) <= 36 and percentile(coins, 0.9) <= 55)
			expect.truthy(per("made") >= 4 and per("made") <= 10 and per("renewed") >= 1 and per("renewed") <= 5)
			expect.truthy(sum.peaceTurns / 2 / sum.turns <= 2.5)
			expect.truthy(per("kept") >= 1 and keptRate >= 0.85)
			expect.truthy(per("peaceBroken") >= 0.25 and per("peaceBroken") <= 1.5)
			expect.truthy(withBreak / n >= 0.35 and withBreak / n <= 0.75)
			expect.truthy(withBreak == 0 or oathWins / withBreak <= 0.25)
			expect.truthy(most / n <= 0.3)
		end
	end)

	if OFFLINE then
		t.test("pacts change who wins: pact users beat loners over 4 seat splits; the no-pacts baseline", function()
			local splits = { { 1, 2, 3 }, { 4, 5, 6 }, { 1, 3, 5 }, { 2, 4, 6 } }
			local userWins, played = 0, 0
			for _, list in splits do
				local set: { [number]: boolean } = {}
				for _, seat in list do
					set[seat] = true
				end
				for seed = 1, 100 do
					local board = BotMatch.play(seed, { diplomacy = true, pactSeats = set })
					played += 1
					if set[board.winner] then
						userWins += 1
					end
				end
			end
			local leaderOn, leaderOff, lateOff, changed = 0, 0, 0, 0
			for seed = 1, 100 do
				local off, sOff = BotMatch.play(seed, { diplomacy = false })
				local noisy = BotMatch.play(seed, { diplomacy = false, extraDraw = true })
				if leaderWon[seed] then
					leaderOn += 1
				end
				if off.winner == sOff.leader8 then
					leaderOff += 1
				end
				lateOff += sOff.late
				if noisy.winner ~= off.winner then
					changed += 1
				end
			end
			print(
				`[Bots] pact users win {math.floor(userWins / played * 100)}% of {played} (50% = no effect); turn-8 leader wins `
					.. `{leaderOn}% with diplomacy, {leaderOff}% without (Phase 1 75%); late captures without diplomacy `
					.. `{round(lateOff / 100)}; one extra dice roll at turn 6 changes {changed}% of winners`
			)
			expect.truthy(userWins / played >= 0.54)
		end)
	end
end
