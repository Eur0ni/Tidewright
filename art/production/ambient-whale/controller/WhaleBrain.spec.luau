--!strict
-- WhaleBrain (same `t` as src/server/Tests/TestRunner.luau; offline:
-- node art/production/islands/integration/test_offline.js art/production/ambient-whale/controller).

local WhaleBrain = require(script.Parent.WhaleBrain)
local WhalePath = require(script.Parent.WhalePath)

-- a repeatable random sequence (a small LCG), as the game would pass Random.new(seed)
local function rng(seed: number): () -> number
	local s = seed
	return function()
		s = (s * 1103515245 + 12345) % 2147483648
		return s / 2147483648
	end
end

local function run(b: WhaleBrain.Brain, seconds: number, dt: number): { { t: number, e: WhaleBrain.Event } }
	local log = {}
	local time = 0
	for _ = 1, math.floor(seconds / dt) do
		time += dt
		for _, e in WhaleBrain.step(b, dt) do
			table.insert(log, { t = time, e = e })
		end
	end
	return log
end

local function name(e: WhaleBrain.Event): string
	return if e.kind == "play" then "play " .. tostring(e.clip) else e.kind
end

return function(t)
	local expect = t.expect

	t.test("the route: a closed loop it follows at the set speed", function()
		local b = WhaleBrain.new({ path = WhalePath, random = rng(1), firstSurface = 1e9 })
		local x0, z0 = b.x, b.z
		run(b, 10, 1 / 30)
		expect.truthy(math.abs(b.s - WhaleBrain.SPEED.Under * 10) < 1e-6)
		local moved = math.sqrt((b.x - x0) ^ 2 + (b.z - z0) ^ 2)
		expect.truthy(moved > 59 and moved <= 60.0001) -- 60 studs along a gentle curve
		local r = math.sqrt(b.x ^ 2 + b.z ^ 2)
		expect.truthy(r > 365 and r < 395) -- outside the homes and coves, inside the start view
		b.s = b.total - 1
		WhaleBrain.step(b, 1)
		expect.truthy(b.s < 10) -- round the loop and on again
	end)

	t.test("the cycle, in order, with one spout 4 s into each surfacing and the water cues", function()
		local b = WhaleBrain.new({ path = WhalePath, random = rng(7) })
		local log = run(b, 600, 1 / 30)
		local want = { "show", "play Surface", "foam", "spout", "play Swim", "play Dive", "foam", "splash", "hide" }
		expect.truthy(#log >= 27) -- at least three full cycles in ten minutes
		local surfaceAt = 0
		for i, l in log do
			expect.equal(name(l.e), want[(i - 1) % #want + 1])
			if l.e.kind == "play" and l.e.clip == "Surface" then
				surfaceAt = l.t
			elseif l.e.kind == "spout" then
				expect.truthy(math.abs(l.t - surfaceAt - WhaleBrain.SPOUT_AT) <= 1 / 30 + 1e-9)
			end
		end
	end)

	t.test("Q22 sync: any frame rate gives the same whale", function()
		local a = WhaleBrain.new({ path = WhalePath, random = rng(11) })
		local c = WhaleBrain.new({ path = WhalePath, random = rng(11) })
		local la, lc = run(a, 400, 1 / 60), run(c, 400, 1 / 7)
		expect.equal(a.state, c.state)
		expect.truthy(math.abs(a.timer - c.timer) < 1e-6)
		expect.truthy(math.abs(a.s - c.s) < 1e-4)
		expect.equal(#la, #lc) -- the same events, in the same number
	end)

	t.test("Q22 sync: a late joiner (atTime) sees the whale that the others have been watching", function()
		local seed, tm = 23, 517.25
		local watched = WhaleBrain.new({ path = WhalePath, random = rng(seed) })
		local r0 = rng(seed) -- the same sequence the late joiner gets
		local late = WhaleBrain.atTime({ path = WhalePath, random = rng(seed) }, tm)
		-- the watcher: the same start as atTime (new, then the start point from the next random number), stepped live
		watched = WhaleBrain.new({ path = WhalePath, random = r0 })
		watched.s = r0() * watched.total
		run(watched, tm, 1 / 60)
		expect.equal(late.state, watched.state)
		expect.truthy(math.abs(late.timer - watched.timer) < 1e-3)
		expect.truthy(math.abs(late.s - watched.s) < 0.05)
		local clip, pos, shown = WhaleBrain.clipNow(late)
		expect.equal(shown, late.state ~= "Under")
		if clip == "Swim" then
			expect.truthy(pos >= 0 and pos < WhaleBrain.CLIPS.Swim)
		end
	end)

	t.test("surfacing intervals are random within the range, and the same seed repeats them", function()
		local function gaps(seed: number): { number }
			local b = WhaleBrain.new({ path = WhalePath, random = rng(seed) })
			local out, hid = {}, nil
			for _, l in run(b, 1200, 1 / 10) do
				if l.e.kind == "hide" then
					hid = l.t
				elseif l.e.kind == "show" and hid then
					table.insert(out, l.t - hid)
				end
			end
			return out
		end
		local a, b, c = gaps(3), gaps(3), gaps(4)
		expect.truthy(#a >= 5)
		local differ = false
		for i, g in a do
			expect.truthy(g >= WhaleBrain.UNDER[1] - 0.11 and g <= WhaleBrain.UNDER[2] + 0.11)
			expect.equal(g, b[i])
			if c[i] and math.abs(c[i] - g) > 1 then
				differ = true
			end
		end
		expect.truthy(differ)
		local swims = {}
		local w = WhaleBrain.new({ path = WhalePath, random = rng(11) })
		local start = 0
		for _, l in run(w, 1500, 1 / 10) do
			if l.e.kind == "play" and l.e.clip == "Swim" then
				start = l.t
			elseif l.e.kind == "play" and l.e.clip == "Dive" then
				swims[math.floor((l.t - start) / WhaleBrain.CLIPS.Swim + 0.5)] = true
			end
		end
		expect.truthy(swims[2] and swims[3] and swims[4]) -- 2, 3 and 4 loops all happen
		expect.equal(swims[1], nil)
		expect.equal(swims[5], nil)
	end)

	t.test("it stays under while the place is not clear, and surfaces once it is", function()
		local clear = false
		local b = WhaleBrain.new({
			path = WhalePath,
			random = rng(5),
			firstSurface = 5,
			canSurface = function()
				return clear
			end,
		})
		expect.equal(#run(b, 30, 1 / 30), 0)
		expect.equal(b.state, "Under")
		clear = true
		local log = run(b, WhaleBrain.RETRY + 0.1, 1 / 30)
		expect.equal(name(log[1].e), "show")
		expect.equal(b.state, "Surface")
	end)

	t.test("clearOf: a ship close by blocks surfacing", function()
		local ships = { { x = 0, z = 380, r = 30 } }
		local can = WhaleBrain.clearOf(function()
			return ships
		end)
		expect.equal(can(0, 395), false)
		expect.equal(can(0, 330), true)
		ships = {}
		expect.equal(can(0, 395), true)
	end)

	t.test("it turns smoothly and heads along the route", function()
		local b = WhaleBrain.new({ path = WhalePath, random = rng(9), firstSurface = 1e9 })
		local last = b.heading
		for _ = 1, 3000 do
			WhaleBrain.step(b, 1 / 30)
			local d = math.abs((b.heading - last + math.pi) % (2 * math.pi) - math.pi)
			expect.truthy(d <= WhaleBrain.TURN_RATE / 30 + 1e-9)
			last = b.heading
		end
		-- round the loop: travel is at a right angle to the line from the middle
		local radial = math.atan2(b.x, b.z)
		local off = math.abs((b.heading - radial + math.pi) % (2 * math.pi) - math.pi)
		expect.truthy(math.abs(off - math.pi / 2) < math.rad(15))
	end)

	t.test("a long freeze (a 40 s hitch) moves the cycle on without breaking it", function()
		local b = WhaleBrain.new({ path = WhalePath, random = rng(2), firstSurface = 1 })
		local events = WhaleBrain.step(b, 40)
		expect.truthy(#events >= 4)
		expect.equal(name(events[1]), "show")
		expect.truthy(b.timer < b.duration)
		local log = run(b, 300, 1 / 30)
		expect.truthy(#log > 0)
	end)
end
