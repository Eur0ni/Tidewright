-- TestBuild: the Dev* switches work in Studio and in the private test copy (Workspace TestBuild = true), nowhere else.
-- Also: every switch that matters on a real phone asks TestBuild (not RunService:IsStudio() alone).
return function(t)
	local expect = t.expect

	local function load(studio: boolean, mark: any)
		local services = {
			RunService = { IsStudio = function() return studio end },
			Workspace = { GetAttribute = function(_, k) return if k == "TestBuild" then mark else nil end },
		}
		return t.loadClient("TestBuild", { game = { GetService = function(_, n) return assert(services[n], n) end } })
	end

	t.test("the real game: no switches", function()
		local TB = load(false, nil)
		expect.falsy(TB.on())
		expect.falsy(TB.devSwitches())
	end)

	t.test("Studio: switches on, not a test copy", function()
		local TB = load(true, nil)
		expect.falsy(TB.on())
		expect.truthy(TB.devSwitches())
	end)

	t.test("the private test copy: switches on", function()
		local TB = load(false, true)
		expect.truthy(TB.on())
		expect.truthy(TB.devSwitches())
	end)

	t.test("only exactly true counts", function()
		for _, almost in { "true", 1, "on", false } do
			expect.falsy(load(false, almost).devSwitches())
		end
	end)

	t.test("Layout B, the coach and Ship V2 read their switch through TestBuild", function()
		expect.truthy(string.find(t.source("Ui/PhoneFirst"), "if TestBuild.devSwitches() then", 1, true))
		expect.truthy(string.find(t.source("Ui/Coach"), "return TestBuild.devSwitches() and", 1, true))
		expect.truthy(string.find(t.source("Match/ShipArt"), "if TestBuild.devSwitches() then", 1, true))
		expect.truthy(string.find(t.source("init"), "TestBuildTag.init()", 1, true)) -- the "TEST BUILD" tag
	end)
end
