--!strict
-- The private test copy for real phones (docs/TESTS-WHEN-UNLOCKED.md tests 2, 3, 6 and 7). Some switches are Workspace
-- attributes that only work in Studio: DevPhoneFirst (Ui/PhoneFirst), DevTutorial (Ui/Coach), DevShipArt (Match/ShipArt).
-- A place whose Workspace has the attribute TestBuild = true lets them work on a real phone too.
-- ONLY the private test copy's place file has it (Tidewright-PhoneTest.rbxl, published as its own private experience).
-- The real game's place never has it, so its players keep every default. While it is on, Ui/TestBuildTag shows a
-- small "TEST BUILD" tag, so a test copy can't be mistaken for the real game. Tests: test/client/TestBuild.spec.

local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local TestBuild = {}

-- Is this the private test copy? (exactly true: a typo or another value never counts)
function TestBuild.on(): boolean
	return Workspace:GetAttribute("TestBuild") == true
end

-- May the Dev* switch attributes be read? In Studio, or in the private test copy.
function TestBuild.devSwitches(): boolean
	return RunService:IsStudio() or TestBuild.on()
end

return TestBuild
