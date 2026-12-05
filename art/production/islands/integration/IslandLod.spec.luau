--!strict
-- IslandLod: the 300-stud switch with hysteresis (same `t` as src/server/Tests/TestRunner.luau; offline:
-- node art/production/islands/integration/test_offline.js).

local IslandLod = require(script.Parent.IslandLod)

local function p(x: number, y: number, z: number): IslandLod.Point
	return { X = x, Y = y, Z = z }
end

return function(t)
	local expect = t.expect

	t.test("first frame: the plain 300-stud threshold", function()
		expect.equal(IslandLod.nextLevel(nil, 120), 1)
		expect.equal(IslandLod.nextLevel(nil, 299.9), 1)
		expect.equal(IslandLod.nextLevel(nil, 300), 2)
		expect.equal(IslandLod.nextLevel(nil, 700), 2)
	end)

	t.test("hysteresis: LOD1 holds to 325, LOD2 holds to 275", function()
		expect.equal(IslandLod.nextLevel(1, 310), 1)
		expect.equal(IslandLod.nextLevel(1, 325), 1)
		expect.equal(IslandLod.nextLevel(1, 325.1), 2)
		expect.equal(IslandLod.nextLevel(2, 290), 2)
		expect.equal(IslandLod.nextLevel(2, 275), 2)
		expect.equal(IslandLod.nextLevel(2, 274.9), 1)
	end)

	t.test("a camera wobbling around 300 does not flicker", function()
		local state: IslandLod.State = {}
		local centres = { H4 = p(0, 0, 300) }
		local switches = 0
		for i = 0, 200 do
			local d = 300 + 20 * math.sin(i * 0.7) -- 280..320, inside the band
			switches += #IslandLod.update(state, p(0, d, 300), centres)
		end
		expect.equal(switches, 1) -- only the first frame sets it
	end)

	t.test("zooming in and out switches once each way", function()
		local state: IslandLod.State = {}
		local centres = { R4 = p(0, 0, 170) }
		local levels = {}
		for _, d in { 600, 400, 330, 310, 290, 270, 200, 140, 200, 290, 320, 330, 600 } do
			IslandLod.update(state, p(0, d, 170), centres)
			table.insert(levels, state.R4)
		end
		-- 600..290 stay LOD2 (above 275), 270 drops in, 290 and 320 hold LOD1 (below 325), 330 goes out
		expect.equal(table.concat(levels, ""), "2222211111122")
	end)

	t.test("several islands: changed ids are sorted and only the ones that changed", function()
		local state: IslandLod.State = {}
		local centres = { H4 = p(0, 0, 300), R4 = p(0, 0, 170), G2 = p(30, 0, 52) }
		local first = IslandLod.update(state, p(0, 110, 386), centres) -- the closest zoom over H4
		expect.equal(table.concat(first, ","), "G2,H4,R4")
		expect.equal(state.H4, 1)
		expect.equal(state.R4, 1)
		expect.equal(state.G2, 2)
		local again = IslandLod.update(state, p(0, 110, 386), centres)
		expect.equal(#again, 0)
	end)

	t.test("distance is 3D", function()
		expect.equal(IslandLod.distance(p(0, 0, 0), p(3, 4, 12)), 13)
	end)
end
