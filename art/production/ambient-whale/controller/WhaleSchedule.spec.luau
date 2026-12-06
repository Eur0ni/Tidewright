--!strict
-- WhaleSchedule (same `t` as src/server/Tests/TestRunner.luau; offline:
-- node art/production/islands/integration/test_offline.js art/production/ambient-whale/controller).
-- What "every player sees the same whale" means here: clients that started at different moments, stepped at
-- different frame rates, and a client that joins late all have the same watch, state and position at the same time.

local WhaleBrain = require(script.Parent.WhaleBrain)
local WhalePath = require(script.Parent.WhalePath)
local WhaleSchedule = require(script.Parent.WhaleSchedule)

local function rng(seed: number): () -> number
	local s = seed
	return function()
		s = (s * 1103515245 + 12345) % 2147483648
		return s / 2147483648
	end
end

-- as the game builds it (WhaleRoblox), with the test's repeatable random numbers in place of Random.new(seed)
local function build(seed: number, t: number): WhaleBrain.Brain
	return WhaleBrain.atTime({ path = WhalePath, random = rng(seed) }, t)
end

local NOW0 = 1796500000 -- a server time near today's (seconds)
local MATCH = 7

-- a client that joins at `from` and plays frames of `dt` until `to`; returns its watch and how often it changed
local function play(from: number, to: number, dt: number): (WhaleSchedule.Watch, number)
	local w = WhaleSchedule.at(from, MATCH, build)
	local now, swaps = from, 0
	while now < to - 1e-9 do
		local d = math.min(dt, to - now)
		now += d
		local nw, _, swapped = WhaleSchedule.step(w, now, d, MATCH, build)
		if swapped then
			-- the old whale must be under water when it hands over (it never vanishes in plain sight)
			assert(w.brain.state == "Under", "the old whale was still at the surface at the hand-over")
			swaps += 1
		end
		w = nw
	end
	return w, swaps
end

local function same(a: WhaleSchedule.Watch, b: WhaleSchedule.Watch, label: string)
	if a.k ~= b.k or a.brain.state ~= b.brain.state or math.abs(a.brain.x - b.brain.x) > 0.05
		or math.abs(a.brain.z - b.brain.z) > 0.05 or math.abs(a.brain.timer - b.brain.timer) > 0.02 then
		error(("%s: watch %d %s (%.2f, %.2f) t%.2f vs watch %d %s (%.2f, %.2f) t%.2f"):format(label, a.k, a.brain.state,
			a.brain.x, a.brain.z, a.brain.timer, b.k, b.brain.state, b.brain.x, b.brain.z, b.brain.timer), 2)
	end
end

return function(t: any)
	t.test("Q23 sync: two clients that started at different times show the same whale across a watch change", function()
		local P = WhaleSchedule.PERIOD
		local boundary = (math.floor(NOW0 / P) + 1) * P
		local a = play(boundary - 300, boundary + 200, 1 / 60) -- in the match since 5 minutes before, 60 fps
		local b = play(boundary - 37.3, boundary + 200, 1 / 24) -- joined later, a slow phone
		same(a, b, "60 fps vs 24 fps")
		local late = WhaleSchedule.at(boundary + 200, MATCH, build) -- joins right now
		same(a, late, "watching vs just joined")
	end)

	t.test("Q23 sync: a client joining inside the hand-over window agrees with the watchers", function()
		local P = WhaleSchedule.PERIOD
		for n = 1, 40 do
			local boundary = (math.floor(NOW0 / P) + n) * P
			for _, into in { 0.05, 3.3, 12.7, 25, 39.9 } do
				local watcher = play(boundary - 50, boundary + into, 1 / 30)
				local late = WhaleSchedule.at(boundary + into, MATCH, build)
				same(watcher, late, ("boundary %d, %.2f s in"):format(n, into))
			end
		end
	end)

	t.test("Q23 sync: the hand-over never has to cut a whale at the surface (HOLD is long enough)", function()
		local P = WhaleSchedule.PERIOD
		for n = 1, 300 do
			local k = math.floor(NOW0 / P) + n
			local old = build(WhaleSchedule.seed(MATCH, k - 1), P)
			local waited = 0
			while old.state ~= "Under" do
				WhaleBrain.step(old, 0.1)
				waited += 0.1
			end
			assert(waited < WhaleSchedule.HOLD, ("watch %d: %.1f s at the surface after the boundary"):format(k, waited))
		end
	end)

	t.test("Q23: seeds differ between watches and matches, and stay valid Random seeds", function()
		local seen = {}
		for m = 1, 5 do
			for k = 2993000, 2993060 do
				local s = WhaleSchedule.seed(m, k)
				t.expect.truthy(s >= 1 and s <= 2147483646 and s == math.floor(s))
				t.expect.truthy(seen[s] == nil)
				seen[s] = true
			end
		end
	end)

	t.test("Q25 dev seek: nextShow finds the moment the whale breaks the surface", function()
		for n = 0, 30 do
			local now = NOW0 + n * 97.3
			local at = WhaleSchedule.nextShow(now, MATCH, build)
			assert(at ~= nil and at > now, ("start %.1f: no surfacing found"):format(now))
			-- a client that starts just before `at` sees the whale under water, one that starts just after sees it up
			local _, _, before = WhaleBrain.clipNow(WhaleSchedule.at(at - 0.5, MATCH, build).brain)
			local _, _, after = WhaleBrain.clipNow(WhaleSchedule.at(at + 0.5, MATCH, build).brain)
			t.expect.equal(before, false)
			t.expect.truthy(after)
		end
	end)

end
