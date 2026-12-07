-- AmbientPlan (Q27 living world): the dolphin pods, gull groups and fish schools come from the match number and the
-- server clock only, so every client agrees; pods swim open water, clear of every island, at most one at a time.
return function(t)
	local expect = t.expect
	local P = t.loadClient("Match/Ambient/AmbientPlan", {})
	t.test("harbor boats row on the island's quiet side, away from every lane", function()
		local at = { A = { x = 0, z = 0 }, N = { x = 0, z = 10 }, E = { x = 10, z = 0 }, S = { x = 0, z = -10 } }
		local lanes = { { "A", "N" }, { "E", "A" }, { "A", "S" }, { "N", "E" } }
		local mid, gap = P.quietSide("A", at, lanes)
		-- lanes go north (0), east (pi/2) and south (pi): the free side is west (3pi/2), a half-turn wide
		expect.truthy(math.abs(mid - 3 * math.pi / 2) < 1e-6, "west, got " .. mid)
		expect.truthy(math.abs(gap - math.pi) < 1e-6, "gap " .. gap)
		local m2, g2 = P.quietSide("Z", at, lanes)
		expect.truthy(m2 == 0 and g2 > 6, "an island with no lanes: anywhere")
	end)
	local islands = {
	{ id = "H1", x = 0, z = -300, r = 13 },
	{ id = "C1", x = 150, z = -259.8, r = 9 },
	{ id = "R1", x = 0, z = -170, r = 7 },
	{ id = "H2", x = 259.8, z = -150, r = 13 },
	{ id = "C2", x = 300, z = 0, r = 9 },
	{ id = "R2", x = 147.2, z = -85, r = 7 },
	{ id = "H3", x = 259.8, z = 150, r = 13 },
	{ id = "C3", x = 150, z = 259.8, r = 9 },
	{ id = "R3", x = 147.2, z = 85, r = 7 },
	{ id = "H4", x = 0, z = 300, r = 13 },
	{ id = "C4", x = -150, z = 259.8, r = 9 },
	{ id = "R4", x = 0, z = 170, r = 7 },
	{ id = "H5", x = -259.8, z = 150, r = 13 },
	{ id = "C5", x = -300, z = 0, r = 9 },
	{ id = "R5", x = -147.2, z = 85, r = 7 },
	{ id = "H6", x = -259.8, z = -150, r = 13 },
	{ id = "C6", x = -150, z = -259.8, r = 9 },
	{ id = "R6", x = -147.2, z = -85, r = 7 },
	{ id = "G1", x = 30, z = -52, r = 12 },
	{ id = "G2", x = 30, z = 52, r = 12 },
	{ id = "G3", x = -60, z = 0, r = 12 },
	}

	t.test("the same match and time give the same pod; another match differs somewhere", function()
		local same, differ = 0, 0
		for k = 0, 40 do
			local now = 1.7e9 + k * 97
			local a, b = P.podAt(7, islands, now), P.podAt(7, islands, now)
			expect.equal(a ~= nil, b ~= nil)
			if a and b then
				expect.equal(a.x, b.x)
				expect.equal(a.count, b.count)
				same += 1
			end
			local c = P.podAt(8, islands, now)
			if (a == nil) ~= (c == nil) or (a and c and a.x ~= c.x) then
				differ += 1
			end
		end
		expect.truthy(same > 0)
		expect.truthy(differ > 0)
	end)

	t.test("every pod route stays in open water, 3 to 5 dolphins, at most one per five-minute slot", function()
		local pods = 0
		for k = 0, 200 do
			local now = 1.7e9 + k * P.SLOT
			local pod = P.nextPod(3, islands, now)
			if pod then
				pods += 1
				expect.truthy(pod.count >= 3 and pod.count <= 5)
				expect.truthy(pod.stop - pod.start <= 110)
				expect.equal(math.floor(pod.start / P.SLOT), math.floor(pod.stop / P.SLOT))
				local s = pod.start
				while s <= pod.stop do
					local x, z = P.routeAt(pod, s)
					expect.truthy(P.openWater(x, z, islands, 6.5))
					s += 2
				end
			end
		end
		expect.truthy(pods > 50) -- most slots have one
	end)

	t.test("most of the time there is no pod (rare enough to notice)", function()
		local live = 0
		for s = 0, 3600, 5 do
			if P.podAt(11, islands, 1.7e9 + s) then
				live += 1
			end
		end
		local share = live / (3600 / 5)
		expect.truthy(share > 0.05 and share < 0.4)
	end)

	t.test("gulls on great ports, coves, homes and reefs; fish only off coves and reefs, in the water", function()
		local c = P.colonies(5, islands)
		expect.equal(#c, 21)
		local s = P.schools(5, islands)
		expect.equal(#s, 12)
		for _, sc in s do
			local kind = string.sub(sc.island, 1, 1)
			expect.truthy(kind == "C" or kind == "R")
			for _, i in islands do
				if i.id == sc.island then
					local d = math.sqrt((sc.x - i.x) ^ 2 + (sc.z - i.z) ^ 2)
					expect.truthy(d > i.r + 2)
				end
			end
		end
	end)

	t.test("visitors: uncommon, one at a time, clear of every island, a humpback breaches inside its visit", function()
		local n, kinds, breaches = 0, {}, 0
		for m = 1, 40 do
			for k = 0, 5 do
				local v = P.visitorInSlot(m, islands, k)
				if v then
					n += 1
					kinds[v.kind] = true
					expect.truthy(v.start >= k * P.VISIT_SLOT and v.stop <= (k + 1) * P.VISIT_SLOT, "inside its slot")
					for s = v.start, v.stop, 4 do
						local x, z = P.routeAt(v, s)
						expect.truthy(P.openWater(x, z, islands, 13.9), "open water at " .. s)
					end
					if v.breach > 0 then
						breaches += 1
						expect.equal(v.kind, "humpback")
						expect.truthy(v.breach >= v.start + 25 and v.breach <= v.stop - 25, "breach away from the ends")
					end
				end
			end
		end
		expect.truthy(n > 240 * 0.2 and n < 240 * 0.5, "visitors in 240 slots: " .. n)
		expect.truthy(kinds.humpback and kinds.shark, "both kinds")
		expect.truthy(breaches > 0, "some humpbacks breach")
		local v = P.visitorInSlot(7, islands, 2)
		if v then
			expect.equal(P.visitorAt(7, islands, (v.start + v.stop) / 2).start, v.start)
		end
	end)
end
