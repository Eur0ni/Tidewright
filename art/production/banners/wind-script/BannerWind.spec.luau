--!strict
-- BannerWind + BannerWindDriver (same `t` as src/server/Tests/TestRunner.luau; offline:
-- node art/production/islands/integration/test_offline.js art/production/banners/wind-script).

local BannerWind = require(script.Parent.BannerWind)
local Driver = require(script.Parent.BannerWindDriver)
local Data = require(script.Parent.BannerWindData)

local FPS = 30

-- the _wind.json formula written out again on its own, for one bone at `time` seconds into a steady state
local function clip(w: any, st: string, time: number, k: number): (number, number, number)
	local P = w.states[st]
	local t = 2 * math.pi * time / P.loop_s + w.offset
	local g = 0.45 + 0.55 * k / 6
	local side = P.A * g * math.sin(t - k * P.lag) + P.ripple * P.A * g * (k / 6) ^ 2 * math.sin(2 * t - 2 * k * P.lag + w.ripple_phase)
	local twist = P.T * g * math.sin(t - k * P.lag + w.twist_phase)
	local lift = P.Lf * g * math.sin(2 * t - k * P.lag + w.lift_phase)
	return lift, twist, side
end

-- the biggest change of any bone angle from one frame to the next over `seconds`
local function maxStep(r: BannerWind.Runner, seconds: number): number
	local last = {}
	for k = 1, 6 do
		local a, b, c = BannerWind.pose(r, k)
		last[k] = { a, b, c }
	end
	local worst = 0
	for _ = 1, math.floor(seconds * FPS) do
		BannerWind.step(r, 1 / FPS)
		for k = 1, 6 do
			local a, b, c = BannerWind.pose(r, k)
			worst = math.max(worst, math.abs(a - last[k][1]), math.abs(b - last[k][2]), math.abs(c - last[k][3]))
			last[k] = { a, b, c }
		end
	end
	return worst
end

local function p(x: number, y: number, z: number): Driver.Point
	return { X = x, Y = y, Z = z }
end

return function(t)
	local expect = t.expect

	t.test("a steady state is the approved clip, frame by frame, on all six banners", function()
		for name, w in Data do
			local banner = BannerWind.fromWind(w)
			for st, P in w.states do
				local r = BannerWind.new(banner, st)
				local worst = 0
				for f = 0, math.floor(P.loop_s * FPS) do
					for k = 1, 6 do
						local a, b, c = BannerWind.pose(r, k)
						local x, y, z = clip(w, st, f / FPS, k)
						worst = math.max(worst, math.abs(a - x), math.abs(b - y), math.abs(c - z))
					end
					BannerWind.step(r, 1 / FPS)
				end
				if worst > 1e-9 then
					error(("%s %s differs from the clip by %g"):format(tostring(name), tostring(st), worst))
				end
			end
		end
	end)

	t.test("each state loops: one loop later the pose is the same", function()
		local banner = BannerWind.fromWind(Data["lighthouse"])
		for st, P in Data["lighthouse"].states do
			local r = BannerWind.new(banner, st)
			local a0, b0, c0 = BannerWind.pose(r, 6)
			for _ = 1, 4 do
				BannerWind.step(r, P.loop_s / 4)
			end
			local a1, b1, c1 = BannerWind.pose(r, 6)
			expect.truthy(math.abs(a1 - a0) + math.abs(b1 - b0) + math.abs(c1 - c0) < 1e-9)
		end
	end)

	t.test("a wind change never jumps: no frame moves more than the faster state does on its own", function()
		local banner = BannerWind.fromWind(Data["anchor"])
		local steady = maxStep(BannerWind.new(banner, "Breeze"), 4)
		for _, pair in { { "Calm", "Fresh" }, { "Fresh", "Calm" }, { "Breeze", "Calm" }, { "Calm", "Breeze" } } do
			local r = BannerWind.new(banner, pair[1])
			maxStep(r, 1.3)
			BannerWind.setState(r, pair[2])
			local during = maxStep(r, BannerWind.BLEND_TIME + 0.5)
			if during > steady * 1.15 then
				error(("%s -> %s: %g per frame, the Breeze alone %g"):format(pair[1], pair[2], during, steady))
			end
		end
	end)

	t.test("a change in the middle of a change starts from what is showing", function()
		local r = BannerWind.new(BannerWind.fromWind(Data["anchor"]), "Calm")
		BannerWind.setState(r, "Fresh")
		BannerWind.step(r, 0.6)
		local before = { BannerWind.pose(r, 5) }
		BannerWind.setState(r, "Breeze")
		local after = { BannerWind.pose(r, 5) }
		for i = 1, 4 do
			expect.truthy(math.abs(before[i] - after[i]) < 1e-12)
		end
		BannerWind.step(r, BannerWind.BLEND_TIME)
		expect.equal(r.blend, 1)
		expect.equal(BannerWind.params(r).loop_s, Data["anchor"].states.Breeze.loop_s)
	end)

	t.test("the drape: the drops add up to the measured share in Calm, a third in Breeze, none in Fresh", function()
		local function total(name: string, st: string): number
			local r = BannerWind.new(BannerWind.fromWind(Data[name]), st)
			local s = 0
			for k = 1, 6 do
				local _, _, _, d = BannerWind.pose(r, k)
				s += d
			end
			return s
		end
		expect.truthy(math.abs(total("anchor", "Calm") - 0.03) < 1e-12)
		expect.truthy(math.abs(total("gull-and-wave", "Calm") - 0.02) < 1e-12) -- its cloth stretched more at 3%
		expect.truthy(math.abs(total("anchor", "Breeze") - 0.01) < 1e-12)
		expect.equal(total("anchor", "Fresh"), 0)
		local b = BannerWind.fromWind(Data["anchor"])
		expect.truthy(math.abs(b.lengthRatio - 3.7 / 3.1302) < 1e-9)
	end)

	t.test("driver: poses come less often with distance, and stop far away", function()
		local count: { [string]: number } = {}
		local d = Driver.new({
			apply = function(id, k)
				if k == 1 then
					count[id] = (count[id] or 0) + 1
				end
			end,
			rest = function() end,
		})
		local banner = BannerWind.fromWind(Data["anchor"])
		d:add("near", banner, p(0, 0, 100), "Breeze")
		d:add("mid", banner, p(0, 0, 300), "Breeze")
		d:add("far", banner, p(0, 0, 500), "Breeze")
		d:add("beyond", banner, p(0, 0, 900), "Breeze")
		for _ = 1, 60 do
			d:update(1 / 60, p(0, 0, 0))
		end
		expect.equal(count.near, 60)
		expect.truthy(count.mid >= 19 and count.mid <= 21)
		expect.truthy(count.far >= 7 and count.far <= 9)
		expect.equal(count.beyond, nil)
	end)

	t.test("driver: at most maxActive banners a frame, the nearest first", function()
		local got: { [string]: boolean } = {}
		local d = Driver.new({
			maxActive = 12,
			apply = function(id)
				got[id] = true
			end,
			rest = function() end,
		})
		local banner = BannerWind.fromWind(Data["anchor"])
		for i = 1, 20 do
			d:add("b" .. i, banner, p(0, 0, 40 + i * 5), "Calm")
		end
		expect.equal(d:update(1 / 60, p(0, 0, 0)), 12)
		expect.truthy(got.b1 and got.b12)
		expect.equal(got.b13, nil)
	end)

	t.test("driver: remove and destroy put bones back to rest, and nothing is posed after", function()
		local applied, rested = 0, {}
		local d = Driver.new({
			apply = function()
				applied += 1
			end,
			rest = function(id)
				table.insert(rested, id)
			end,
		})
		local banner = BannerWind.fromWind(Data["anchor"])
		d:add("a", banner, p(0, 0, 50), "Calm")
		d:add("b", banner, p(0, 0, 60), "Calm")
		d:add("never", banner, p(0, 0, 5000), "Calm") -- too far: never posed, so nothing to put back
		d:update(1 / 60, p(0, 0, 0))
		d:remove("a")
		expect.equal(rested[1], "a")
		applied = 0
		d:update(1 / 60, p(0, 0, 0))
		expect.equal(applied, 6) -- only b: 6 bones
		d:setState(nil, "Fresh")
		d:destroy()
		expect.equal(#rested, 2)
		expect.equal(rested[2], "b")
		applied = 0
		d:update(1 / 60, p(0, 0, 0))
		expect.equal(applied, 0)
	end)
end
