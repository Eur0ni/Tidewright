--!strict
-- WhaleFx (same `t` as src/server/Tests/TestRunner.luau; offline:
-- node art/production/islands/integration/test_offline.js art/production/ambient-whale/controller).

local WhaleBrain = require(script.Parent.WhaleBrain)
local WhaleFx = require(script.Parent.WhaleFx)

return function(t)
	local expect = t.expect

	t.test("every cue the brain sends has an effect, and every effect a texture", function()
		local kinds = {}
		for _, list in WhaleBrain.CUES do
			for _, c in list do
				kinds[c.kind] = true
			end
		end
		for kind in kinds do
			expect.truthy(WhaleFx.SPECS[kind] ~= nil)
		end
		for _, s in WhaleFx.SPECS do
			expect.truthy(WhaleFx.TEXTURES[s.texture] ~= nil)
			expect.truthy(s.lifetime[1] <= s.lifetime[2] and s.speed[1] <= s.speed[2])
			expect.truthy((s.count ~= nil) ~= (s.rate ~= nil)) -- a burst or a stream, not both
			expect.equal(s.size[1][1], 0)
			expect.equal(s.transparency[#s.transparency][1], 1)
			expect.equal(s.transparency[#s.transparency][2], 1) -- fades out, never pops
		end
	end)

	t.test("the wake runs only while the whale is at the surface", function()
		expect.equal(WhaleFx.WAKE.Under, 0)
		for _, state in { "Surface", "Swim", "Dive" } do
			expect.truthy(WhaleFx.WAKE[state] > 0)
		end
	end)

	t.test("within the particle budget, and half on phones", function()
		local full, phone = WhaleFx.peakAlive(1), WhaleFx.peakAlive(0.5)
		expect.truthy(full <= WhaleFx.BUDGET)
		expect.truthy(phone <= WhaleFx.BUDGET / 2 + 4)
		expect.equal(WhaleFx.count("spout", 0.01), 1) -- a burst never rounds away to nothing
	end)

	t.test("the splash comes as the flukes go down, after the foam of the dive", function()
		local dive = WhaleBrain.CUES.Dive
		expect.equal(dive[1].kind, "foam")
		expect.equal(dive[2].kind, "splash")
		expect.truthy(dive[2].t > dive[1].t and dive[2].t < WhaleBrain.CLIPS.Dive)
	end)
end
