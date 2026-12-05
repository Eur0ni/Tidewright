--!strict
-- ArtBerths (same `t` as src/server/Tests/TestRunner.luau; offline:
-- node art/production/islands/integration/test_offline.js).

local ArtBerths = require(script.Parent.ArtBerths)

type P = ArtBerths.Point

local HALF_BEAM = ArtBerths.SHIP_BEAM / 2
local ARROW_HALF = 0.7 -- the move arrow is 1.4 studs wide (BoardView.drawOrders)

local function pointSeg(p: P, a: P, b: P): number
	local abx, abz = b.x - a.x, b.z - a.z
	local t = math.clamp(((p.x - a.x) * abx + (p.z - a.z) * abz) / (abx * abx + abz * abz), 0, 1)
	return math.sqrt((p.x - a.x - t * abx) ^ 2 + (p.z - a.z - t * abz) ^ 2)
end

local function cross(o: P, a: P, b: P): number
	return (a.x - o.x) * (b.z - o.z) - (a.z - o.z) * (b.x - o.x)
end

local function segSeg(p1: P, p2: P, q1: P, q2: P): number
	local s = function(v: number): number
		return if v > 0 then 1 elseif v < 0 then -1 else 0
	end
	if s(cross(p1, p2, q1)) ~= s(cross(p1, p2, q2)) and s(cross(q1, q2, p1)) ~= s(cross(q1, q2, p2)) then
		return 0
	end
	return math.min(pointSeg(p1, q1, q2), pointSeg(p2, q1, q2), pointSeg(q1, p1, p2), pointSeg(q2, p1, p2))
end

local function centre(id: string): P
	local i = ArtBerths.island(id)
	return { x = i.x, z = i.z }
end

-- Map.luau's place(), to check the data against the game's map
local function place(radius: number, degrees: number): (number, number)
	local a = math.rad(degrees)
	return math.round(math.sin(a) * radius * 10) / 10, math.round(-math.cos(a) * radius * 10) / 10
end

return function(t)
	local expect = t.expect

	t.test("the data is the game's map: 21 islands at Map.luau's centres, the same 45 lanes", function()
		expect.equal(#ArtBerths.ISLANDS, 21)
		expect.equal(#ArtBerths.LANES, 45)
		local want: { [string]: { number } } = {}
		for k = 1, 6 do
			want["H" .. k] = { place(300, (k - 1) * 60) }
			want["C" .. k] = { place(300, (k - 1) * 60 + 30) }
			want["R" .. k] = { place(170, (k - 1) * 60) }
		end
		for g = 1, 3 do
			want["G" .. g] = { place(60, (g - 1) * 120 + 30) }
		end
		for _, i in ArtBerths.ISLANDS do
			expect.equal(i.x, want[i.id][1])
			expect.equal(i.z, want[i.id][2])
		end
		local seen: { [string]: boolean } = {}
		for _, lane in ArtBerths.LANES do
			local key = if lane[1] < lane[2] then lane[1] .. lane[2] else lane[2] .. lane[1]
			expect.truthy(not seen[key])
			seen[key] = true
			expect.truthy(want[lane[1]] ~= nil and want[lane[2]] ~= nil)
		end
	end)

	t.test("a ship at its berth floats on open water: clear of its own ring and far from every other island", function()
		for _, i in ArtBerths.ISLANDS do
			local s, b = ArtBerths.hull(ArtBerths.berth(i.id))
			for _, j in ArtBerths.ISLANDS do
				local gap = pointSeg(centre(j.id), s, b) - j.ring - HALF_BEAM
				expect.truthy(gap >= (if j == i then 0.9 else 50))
			end
		end
	end)

	t.test("no ship lies across a lane, and arrows pass the ships (the reefs' bows by a hair)", function()
		for _, i in ArtBerths.ISLANDS do
			local s, b = ArtBerths.hull(ArtBerths.berth(i.id))
			for _, lane in ArtBerths.LANES do
				expect.truthy(segSeg(s, b, centre(lane[1]), centre(lane[2])) - HALF_BEAM > 0.2) -- the lane line
				local from, to = ArtBerths.arrow(lane[1], lane[2])
				local gap = segSeg(s, b, from, to) - HALF_BEAM - ARROW_HALF
				-- the reefs sit 25-29 degrees off the lane to their home: the arrow's edge may touch the bow by up to
				-- 0.35 studs (under a pixel at the start view); everywhere else there is open water
				expect.truthy(gap >= (if i.kind == "reef" then -0.4 else 1.5))
			end
		end
	end)

	t.test("the reefs (and two great ports) turn 15 degrees out to sea; the others lie along the coast", function()
		for _, i in ArtBerths.ISLANDS do
			local along = math.abs(i.look.x * i.out.x + i.look.z * i.out.z) -- 0 = along the coast
			if i.tiltDeg == 0 then
				expect.truthy(along < 1e-4)
			else
				expect.truthy(math.abs(along - math.sin(math.rad(i.tiltDeg))) < 1e-3)
			end
			if i.kind == "reef" then
				expect.equal(i.tiltDeg, 15)
			end
			expect.truthy(math.abs(i.look.x ^ 2 + i.look.z ^ 2 - 1) < 1e-4)
		end
	end)

	t.test("two or three ships at one island for a moment: moored side by side, never touching", function()
		for _, i in ArtBerths.ISLANDS do
			local hulls = {}
			for slot = 0, 2 do
				local s, b = ArtBerths.hull(ArtBerths.berth(i.id, slot))
				table.insert(hulls, { s, b })
				expect.truthy(pointSeg(centre(i.id), s, b) - i.ring - HALF_BEAM >= 0.9)
				for _, lane in ArtBerths.LANES do
					local from, to = ArtBerths.arrow(lane[1], lane[2])
					expect.truthy(segSeg(s, b, from, to) - HALF_BEAM - ARROW_HALF >= (if slot == 0 and i.kind == "reef" then -0.4 else 1.0))
				end
			end
			expect.truthy(segSeg(hulls[1][1], hulls[1][2], hulls[2][1], hulls[2][2]) - 2 * HALF_BEAM >= 1.5)
			expect.truthy(segSeg(hulls[2][1], hulls[2][2], hulls[3][1], hulls[3][2]) - 2 * HALF_BEAM >= 1.5)
		end
	end)

	t.test("ships of different islands are far apart (selection never mixes them up)", function()
		for _, i in ArtBerths.ISLANDS do
			local s1, b1 = ArtBerths.hull(ArtBerths.berth(i.id))
			for _, j in ArtBerths.ISLANDS do
				if j ~= i then
					local s2, b2 = ArtBerths.hull(ArtBerths.berth(j.id))
					expect.truthy(segSeg(s1, b1, s2, b2) > 100)
				end
			end
		end
	end)

	t.test("arrows run along the lane and start and end just outside both rings", function()
		for _, lane in ArtBerths.LANES do
			local a, b = lane[1], lane[2]
			local ca, cb = centre(a), centre(b)
			for _, dir in { { a, b, ca, cb }, { b, a, cb, ca } } do
				local from, to = ArtBerths.arrow(dir[1] :: string, dir[2] :: string)
				local c1, c2 = dir[3] :: P, dir[4] :: P
				local function dist(p: P, c: P): number
					return math.sqrt((p.x - c.x) ^ 2 + (p.z - c.z) ^ 2)
				end
				expect.truthy(math.abs(dist(from, c1) - ArtBerths.island(dir[1] :: string).ring - ArtBerths.ARROW_GAP) < 1e-6)
				expect.truthy(math.abs(dist(to, c2) - ArtBerths.island(dir[2] :: string).ring - ArtBerths.ARROW_GAP) < 1e-6)
				expect.truthy(math.abs(cross(c1, c2, from)) < 1e-6 and math.abs(cross(c1, c2, to)) < 1e-6) -- on the lane
				expect.truthy(dist(from, to) > 50)
				local _, part = ArtBerths.arrow(dir[1] :: string, dir[2] :: string, 0.6) -- the blockade arrow
				expect.truthy(math.abs(dist(from, part) - 0.6 * dist(from, to)) < 1e-6)
			end
		end
	end)

	t.test("purely visual: the answer depends on the island only, and an unknown island fails loudly", function()
		local a, b = ArtBerths.berth("R3"), ArtBerths.berth("R3")
		expect.equal(a.x, b.x)
		expect.equal(a.z, b.z)
		expect.truthy(not pcall(function()
			return ArtBerths.berth("X9")
		end))
	end)
end
