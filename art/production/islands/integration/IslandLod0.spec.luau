--!strict
-- IslandLod0: close-up detail for at most two islands, with hysteresis and a triangle budget (same `t` as the game's
-- TestRunner; offline: node art/production/islands/integration/test_offline.js).

local IslandLod0 = require(script.Parent.IslandLod0)

local function p(x: number, y: number, z: number): IslandLod0.Point
	return { X = x, Y = y, Z = z }
end

-- the real board centres (Config/Map place()) for the islands these tests use
local T = IslandLod0.TRIS
local BOARD: { [string]: IslandLod0.Island } = {
	H1 = { centre = p(0, 0, -300), tris = T.home },
	R1 = { centre = p(0, 0, -170), tris = T.reef },
	C1 = { centre = p(150, 0, -259.8), tris = T.cove },
	C6 = { centre = p(-150, 0, -259.8), tris = T.cove },
	G1 = { centre = p(30, 0, -52), tris = T.great },
	G2 = { centre = p(30, 0, 52), tris = T.great },
	G3 = { centre = p(-60, 0, 0), tris = T.great },
}

local function ids(state: IslandLod0.State): string
	local list = {}
	for id in state.active do
		table.insert(list, id)
	end
	table.sort(list)
	return table.concat(list, ",")
end

-- the strategy camera looking at `focus` from `distance` studs, 52 degrees down (StrategyCamera)
local function cam(focus: IslandLod0.Point, distance: number): IslandLod0.Point
	local a = math.rad(52)
	return p(focus.X, distance * math.sin(a), focus.Z + distance * math.cos(a))
end

return function(t)
	local expect = t.expect

	t.test("the start view (600) and the 300 / 140 zooms show no LOD0", function()
		for _, dist in { 600, 300, 140 } do
			local s = IslandLod0.newState()
			IslandLod0.update(s, cam(BOARD.H1.centre, dist), BOARD)
			expect.equal(ids(s), "")
		end
	end)

	t.test("the 30 and 60 zooms over an island always show it (a near neighbour may share the limit)", function()
		for _, dist in { 30, 60 } do
			for id, island in BOARD do
				local s = IslandLod0.newState()
				IslandLod0.update(s, cam(island.centre, dist), BOARD)
				expect.truthy(s.active[id])
			end
		end
		-- the outer ring (homes, coves, reefs) is far apart: there the zoomed island is alone
		for _, id in { "H1", "C1", "C6" } do
			local s = IslandLod0.newState()
			IslandLod0.update(s, cam(BOARD[id].centre, 30), BOARD)
			expect.equal(ids(s), id)
		end
	end)

	t.test("hysteresis: in at 90, out only past 120", function()
		local s = IslandLod0.newState()
		local levels = {}
		for _, dist in { 130, 100, 91, 89, 100, 119, 121, 100, 89 } do
			IslandLod0.update(s, cam(BOARD.R1.centre, dist), { R1 = BOARD.R1 })
			table.insert(levels, if s.active.R1 then "0" else "-")
		end
		expect.equal(table.concat(levels, ""), "---000--0")
	end)

	t.test("a camera wobbling at the edge does not flicker", function()
		local s = IslandLod0.newState()
		local changes = 0
		for i = 0, 300 do
			changes += #IslandLod0.update(s, cam(BOARD.C1.centre, 105 + 14 * math.sin(i * 0.9)), BOARD) -- 91..119
		end
		expect.equal(changes, 0) -- it never came inside 90, and never left a band it was not in
		changes += #IslandLod0.update(s, cam(BOARD.C1.centre, 60), BOARD)
		for i = 0, 300 do
			changes += #IslandLod0.update(s, cam(BOARD.C1.centre, 100 + 19 * math.sin(i * 0.9)), BOARD) -- 81..119
		end
		expect.equal(changes, 1) -- only the step to 60
	end)

	t.test("never more than MAX islands or BUDGET triangles, from anywhere on the board", function()
		for _, max in { 1, 2 } do
			local s = IslandLod0.newState()
			for x = -320, 320, 20 do
				for z = -320, 320, 20 do
					for _, h in { 10, 40, 70 } do
						IslandLod0.update(s, p(x, h, z), BOARD, { max = max })
						local n, tris = 0, 0
						for id in s.active do
							n += 1
							tris += BOARD[id].tris
						end
						assert(n <= max, ("%d islands at %d,%d,%d"):format(n, x, h, z))
						assert(tris <= IslandLod0.BUDGET, ("%d triangles at %d,%d,%d"):format(tris, x, h, z))
					end
				end
			end
		end
	end)

	t.test("the middle of the bay: three great ports almost equally near, the two nearest", function()
		local s = IslandLod0.newState()
		IslandLod0.update(s, p(0, 30, 0), BOARD) -- G3 67.08, G1 and G2 67.11 (tie: by id)
		expect.equal(ids(s), "G1,G3")
		IslandLod0.update(s, p(0, 30, 0), BOARD, { max = 1 }) -- a phone: one
		expect.equal(ids(s), "G3")
	end)

	t.test("a newcomer replaces the farthest only when clearly closer (MARGIN)", function()
		local two = { G1 = BOARD.G1, G3 = BOARD.G3 }
		local s = IslandLod0.newState()
		IslandLod0.update(s, p(30, 30, -40), two, { max = 1 }) -- right over G1
		expect.equal(ids(s), "G1")
		-- drift toward G3: G3 gets nearer, but until it beats G1 by 15 studs G1 keeps it
		local swaps = 0
		for k = 0, 30 do
			local x = 30 - k * 3
			local z = -40 + k * (40 / 30)
			swaps += #IslandLod0.update(s, p(x, 30, z), two, { max = 1 })
		end
		expect.equal(ids(s), "G3")
		expect.equal(swaps, 2) -- one swap = G1 out + G3 in, once
	end)

	t.test("the same camera always gives the same islands (ties by id)", function()
		local a, b = IslandLod0.newState(), IslandLod0.newState()
		local eq = { A = { centre = p(10, 0, 0), tris = 1000 }, B = { centre = p(-10, 0, 0), tris = 1000 } }
		IslandLod0.update(a, p(0, 20, 0), eq, { max = 1 })
		IslandLod0.update(b, p(0, 20, 0), eq, { max = 1 })
		expect.equal(ids(a), "A")
		expect.equal(ids(b), "A")
	end)
end
