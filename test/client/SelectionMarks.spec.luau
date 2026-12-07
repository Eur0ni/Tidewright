-- SelectionMarks (Q28): the contested zigzag shows on islands where moves bounced in the last Tide, and it stays
-- through the next order phase (the server sends that phase with no events), until the next Tide replaces it.
-- The sequence below is the one the viscontest scenario produced in Studio Play (C1 and C4 bounce, C3 captured).
return function(t)
	local expect = t.expect
	local services = {
		Players = { LocalPlayer = {} },
		ReplicatedStorage = { Shared = { Config = { Map = "Map" } } },
		RunService = {},
		UserInputService = {},
		Workspace = { GetAttribute = function() return nil end },
	}
	local mods = { Map = {}, MatchState = {}, StrategyCamera = {}, TestBuild = {} }
	local SM = t.loadClient("Match/SelectionMarks", {
		game = { GetService = function(_, n) return assert(services[n], n) end },
		script = { Parent = { MatchState = "MatchState", StrategyCamera = "StrategyCamera", Parent = { TestBuild = "TestBuild" } } },
		require = function(x) return assert(mods[x], tostring(x)) end,
		Color3 = { fromRGB = function(r, g, b) return { r, g, b } end, new = function(r, g, b) return { r, g, b } end },
	})

	local tide2 = {
		{ kind = "bounce", to = "C1" }, { kind = "bounce", to = "C1" }, { kind = "move", to = "C3" },
		{ kind = "bounce", to = "C4" }, { kind = "bounce", to = "C4" }, { kind = "capture" }, { kind = "income" },
	}

	t.test("bounces become contested islands, sorted, once each; moves and captures do not", function()
		local list = SM.contested(tide2)
		expect.equal(#list, 2)
		expect.equal(list[1], "C1")
		expect.equal(list[2], "C4")
	end)

	t.test("the marks stay through the next order phase of the same turn", function()
		local list, mem = SM.remember(nil, 1, 2, tide2) -- turn 2 Tide
		expect.equal(#list, 2)
		list, mem = SM.remember(mem, 1, 2, tide2) -- turn 2 Report (same events)
		expect.equal(#list, 2)
		list, mem = SM.remember(mem, 1, 2, {}) -- turn 2 orders: no events from the server
		expect.equal(#list, 2)
		expect.equal(list[1], "C1")
	end)

	t.test("the next Tide replaces them (none when nothing bounced)", function()
		local _, mem = SM.remember(nil, 1, 2, tide2)
		local list = SM.remember(mem, 1, 3, { { kind = "income" } })
		expect.equal(#list, 0)
	end)

	t.test("a new match or another turn without events shows none", function()
		local _, mem = SM.remember(nil, 1, 2, tide2)
		expect.equal(#(SM.remember(mem, 2, 2, {})), 0)
		expect.equal(#(SM.remember(mem, 1, 4, {})), 0)
	end)

	t.test("line width follows the camera distance within its limits", function()
		expect.equal(SM.width(10), 0.35)
		expect.equal(SM.width(5000), 2.6)
		expect.truthy(SM.width(300) > SM.width(140))
	end)
end
