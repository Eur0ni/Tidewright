-- MythPlan (Q27 Phase 6): a legendary sighting is extremely rare, at most one a match, far from every lane, island and
-- ring, never in the first or the last turns, and the same for every client.
return function(t)
	local expect = t.expect
	local P = t.loadClient("Match/Ambient/MythPlan", {})
	local islands = {}
	local function add(id, x, z, r)
		table.insert(islands, { id = id, x = x, z = z, r = r })
	end
	for k = 1, 6 do
		local a = (k - 1) * math.pi / 3 + math.pi
		add("H" .. k, math.sin(a) * 300, math.cos(a) * 300, 13)
		add("C" .. k, math.sin(a + math.pi / 6) * 300, math.cos(a + math.pi / 6) * 300, 9)
		add("R" .. k, math.sin(a) * 170, math.cos(a) * 170, 7)
	end
	add("G1", 30, -52, 12)
	add("G2", 30, 52, 12)
	add("G3", -60, 0, 12)
	-- the lanes of Shared/Config/Map (same pattern)
	local lanes = {}
	local function wrap(k)
		return (k - 1) % 6 + 1
	end
	for k = 1, 6 do
		table.insert(lanes, { "H" .. k, "R" .. k })
		table.insert(lanes, { "H" .. k, "C" .. k })
		table.insert(lanes, { "H" .. k, "C" .. wrap(k - 1) })
		table.insert(lanes, { "R" .. k, "C" .. k })
		table.insert(lanes, { "R" .. k, "C" .. wrap(k - 1) })
		table.insert(lanes, { "R" .. k, "R" .. wrap(k + 1) })
	end
	for g = 1, 3 do
		table.insert(lanes, { "G" .. g, "R" .. (2 * g - 1) })
		table.insert(lanes, { "G" .. g, "R" .. (2 * g) })
		table.insert(lanes, { "G" .. g, "G" .. (g % 3 + 1) })
	end
	local segs = P.segments(islands, lanes)

	t.test("45 lanes become 45 segments", function()
		expect.equal(#segs, 45)
	end)

	t.test("rare: about one match in twenty for either legend combined (Q29), never more than one sighting a match", function()
		expect.equal(P.CHANCE, 0.05)
		local n, kraken, serpent = 0, 0, 0
		for m = 1, 6000 do
			local s = P.forMatch(m, islands, segs)
			if s then
				n += 1
				if s.kind == "kraken" then
					kraken += 1
				else
					serpent += 1
				end
			end
		end
		-- one combined roll: the total is ~5%, not 5% for each (which would give ~10%)
		expect.truthy(n > 6000 * 0.035 and n < 6000 * 0.065, "sightings in 6000 matches: " .. n)
		expect.truthy(kraken > n * 0.3 and serpent > n * 0.3, "kraken " .. kraken .. ", serpent " .. serpent)
	end)

	t.test("every sighting is far from lanes and islands, at the bay's edge, in the middle turns", function()
		local kinds = {}
		for m = 1, 8000 do
			local s = P.forMatch(m, islands, segs)
			if s then
				kinds[s.kind] = true
				local c = P.clearance(s.x, s.z, islands, segs)
				expect.truthy(c >= P.CLEAR, "match " .. m .. " clearance " .. c)
				local d = math.sqrt(s.x * s.x + s.z * s.z)
				expect.truthy(d >= P.EDGE_MIN - 1e-6 and d <= P.EDGE_MAX + 1e-6, "edge distance " .. d)
				expect.truthy(s.turn >= P.TURNS[1] and s.turn <= P.TURNS[2], "turn " .. s.turn)
				expect.truthy(s.dur > 10 and s.dur < 40, "duration " .. s.dur) -- Q29: kraken 32-38 s
			end
		end
		expect.truthy(kinds.kraken and kinds.serpent, "both creatures occur")
	end)

	t.test("the same match gives the same sighting at the same server time", function()
		for m = 1, 400 do
			local a, b = P.forMatch(m, islands, segs), P.forMatch(m, islands, segs)
			if a then
				expect.equal(a.x, b.x)
				expect.equal(a.kind, b.kind)
				local s1, e1 = P.window(a, 5000)
				local s2, e2 = P.window(b, 5000)
				expect.equal(s1, s2)
				expect.equal(e1, e2)
				expect.truthy(s1 < 5000, "starts before the phase ends")
			end
		end
	end)

	t.test("the Studio trigger finds a clear spot toward the camera", function()
		for k = 1, 50 do
			local a = k * 0.7
			local s = P.devNow(if k % 2 == 0 then "kraken" else "serpent", 1000 + k, math.sin(a) * 200, math.cos(a) * 200, islands, segs)
			expect.truthy(s ~= nil, "found a spot")
			if s then
				expect.truthy(P.clearance(s.x, s.z, islands, segs) >= P.CLEAR, "clear")
				expect.equal(s.lead, 0)
			end
		end
	end)
end
