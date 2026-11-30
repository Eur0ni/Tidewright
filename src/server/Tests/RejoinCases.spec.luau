--!strict
-- More rejoin cases for draft PR #7 (a review by Jakub's Claude, 30 Nov 2026): leaving and coming back at every phase,
-- repeated reconnects, two connections for one seat, the match over, and what the seat keeps. Rejoin is pure (it only
-- changes the seats table), so these run offline. Two helpers below copy MatchService's own rules (marked): if those
-- lines change in MatchService, change them here too.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Rejoin = require(script.Parent.Parent.Match.Rejoin)

local function seats(): { Rejoin.Seat }
	return {
		{ kind = "human", name = "Ann", userId = 101, player = "AnnPlayer", ready = false },
		{ kind = "bot", name = "Captain Marrow", userId = 0, player = nil, ready = true },
		{ kind = "human", name = "Bob", userId = 202, player = "BobPlayer", ready = false },
		{ kind = "bot", name = "Widow Carrow", userId = 0, player = nil, ready = true },
	}
end

-- MatchService.runMatch, at every turn start: `seat.ready = seat.kind == "bot"`.
local function turnStart(s: { Rejoin.Seat })
	for _, seat in s do
		seat.ready = seat.kind == "bot"
	end
end

-- MatchService's allHumansReady: the orders phase ends early when every human seat is ready.
local function allHumansReady(s: { Rejoin.Seat }): boolean
	for _, seat in s do
		if seat.kind == "human" and not seat.ready then
			return false
		end
	end
	return true
end

local function deepCopy(v: any): any
	if type(v) ~= "table" then
		return v
	end
	local c = {}
	for k, x in v do
		c[k] = deepCopy(x)
	end
	return c
end

return function(t)
	local expect = t.expect

	t.test("leaving during the Tide: the AI holds the seat; back during the Tide, not ready for the next turn", function()
		local s = seats()
		s[3].ready = true -- Bob was ready, the Tide is running
		Rejoin.takeOver(s[3])
		expect.equal(s[3].kind, "bot")
		expect.equal(Rejoin.reclaim(s, 202, "BobAgain", "Bob"), 3)
		turnStart(s) -- the next turn
		expect.equal(s[3].ready, false)
		expect.falsy(allHumansReady(s)) -- the turn waits for Bob (or the clock)
	end)

	t.test("leaving during the orders phase: the AI is ready at once, so the others aren't kept waiting", function()
		local s = seats()
		s[1].ready = true -- Ann is ready, Bob is still choosing
		expect.falsy(allHumansReady(s))
		Rejoin.takeOver(s[3])
		expect.truthy(allHumansReady(s))
	end)

	t.test("rejoining during a new turn's orders phase: not ready, the turn waits for them again", function()
		local s = seats()
		Rejoin.takeOver(s[3])
		turnStart(s)
		s[1].ready = true
		expect.truthy(allHumansReady(s)) -- Bob is away: only Ann counts
		Rejoin.reclaim(s, 202, "BobAgain", "Bob")
		expect.equal(s[3].ready, false)
		expect.falsy(allHumansReady(s))
	end)

	t.test("repeated reconnects: five leave-and-return cycles leave one clean seat", function()
		local s = seats()
		for i = 1, 5 do
			Rejoin.takeOver(s[3])
			expect.equal(s[3].name, "Bob (AI)")
			expect.equal(Rejoin.reclaim(s, 202, `Bob#{i}`, "Bob"), 3)
		end
		expect.equal(s[3].kind, "human")
		expect.equal(s[3].name, "Bob")
		expect.equal(s[3].player, "Bob#5")
		expect.equal(s[3].userId, 202)
	end)

	t.test("two people can't claim one seat: only the captain who sat there gets it back", function()
		local s = seats()
		Rejoin.takeOver(s[3])
		expect.equal(Rejoin.reclaim(s, 101, "AnnAgain", "Ann"), 1) -- Ann's account only ever gets HER seat (1), not Bob's
		expect.equal(Rejoin.reclaim(s, 303, "Cid", "Cid"), nil) -- Cid never sat here
		expect.equal(s[3].kind, "bot")
		expect.equal(Rejoin.reclaim(s, 202, "BobAgain", "Bob"), 3)
		expect.equal(Rejoin.reclaim(s, 202, "BobAgain", "Bob"), nil) -- the same connection again: nothing changes
		expect.equal(s[3].player, "BobAgain")
	end)

	t.test("PROPOSED: a new connection while the old one is still listed takes the seat over", function()
		-- Roblox may add the new Player before it removes the old one (a quick reconnect after a dropped connection).
		-- PR #7 as it is: reclaim sees a human seat and returns nil; then PlayerRemoving(old) hands the seat to the AI
		-- and the returning captain only watches. Proposed: the same userId with a different Player takes the seat;
		-- PlayerRemoving(old) then finds no seat for the old Player (seatOf compares Players) and changes nothing.
		local s = seats()
		expect.equal(Rejoin.reclaim(s, 202, "BobNewConnection", "Bob"), 3)
		expect.equal(s[3].player, "BobNewConnection")
		expect.equal(s[3].kind, "human")
		expect.equal(s[3].ready, false)
	end)

	t.test("PROPOSED: no rejoin before or after a match (Rejoin.matchRunning)", function()
		local running = (Rejoin :: any).matchRunning
		expect.truthy(running) -- the check moves out of MatchService so it can be tested
		expect.falsy(running("lobby", false))
		expect.falsy(running("lobby", true))
		expect.falsy(running("over", true)) -- the match ended: the player just sees the result and the lobby
		expect.falsy(running("orders", false))
		for _, phase in { "orders", "tide", "report" } do
			expect.truthy(running(phase, true))
		end
	end)

	t.test("the seat keeps its number, so its ships, islands, coin and pacts come back untouched", function()
		local board = Rules.newBoard(4) -- everything a seat owns is keyed by its number on the board
		local before = deepCopy(board)
		local s = seats()
		Rejoin.takeOver(s[1]) -- Ann leaves too
		Rejoin.takeOver(s[3])
		local seat = Rejoin.reclaim(s, 202, "BobAgain", "Bob")
		expect.equal(seat, 3)
		expect.deepEqual(board, before) -- Rejoin never touches the board (ships, owners, coin, pacts)
		expect.equal(s[1].kind, "bot") -- Ann's seat stays with the AI until she comes back
	end)
end
