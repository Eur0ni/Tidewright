--!strict
-- Leaving and rejoining a match (docs/DESIGN.md 4.2): an AI captain takes the seat, and gives it back.

local Rejoin = require(script.Parent.Parent.Match.Rejoin)

local function seats(): { Rejoin.Seat }
	return {
		{ kind = "human", name = "Ann", userId = 101, player = "AnnPlayer", ready = true },
		{ kind = "bot", name = "Captain Marrow", userId = 0, player = nil, ready = true },
		{ kind = "human", name = "Bob", userId = 202, player = "BobPlayer", ready = false },
	}
end

return function(t)
	local expect = t.expect

	t.test("leaving: an AI captain takes the seat, marked AI, ready, userId kept", function()
		local s = seats()
		Rejoin.takeOver(s[1])
		expect.equal(s[1].kind, "bot")
		expect.equal(s[1].player, nil)
		expect.equal(s[1].ready, true)
		expect.equal(s[1].name, "Ann (AI)")
		expect.equal(s[1].userId, 101)
		Rejoin.takeOver(s[1]) -- a second call never adds a second "(AI)"
		expect.equal(s[1].name, "Ann (AI)")
	end)

	t.test("rejoining: the same player gets their own seat back, not ready, with their name", function()
		local s = seats()
		Rejoin.takeOver(s[3])
		local seat = Rejoin.reclaim(s, 202, "BobAgain", "Bob")
		expect.equal(seat, 3)
		expect.equal(s[3].kind, "human")
		expect.equal(s[3].player, "BobAgain")
		expect.equal(s[3].ready, false)
		expect.equal(s[3].name, "Bob")
	end)

	t.test("rejoining: nobody else's seat, never an AI captain's own seat, never a seat still played", function()
		local s = seats()
		expect.equal(Rejoin.reclaim(s, 303, "Stranger", "Stranger"), nil) -- never sat here
		expect.equal(Rejoin.reclaim(s, 0, "Zero", "Zero"), nil) -- AI seats have userId 0
		expect.equal(Rejoin.reclaim(s, 101, "AnnPlayer", "Ann"), nil) -- Ann's own connection: already seated
		-- (a NEW connection of Ann's account takes the seat over: RejoinCases.spec, review of 30 Nov)
		expect.equal(s[2].kind, "bot")
		expect.equal(s[1].player, "AnnPlayer")
	end)
end
