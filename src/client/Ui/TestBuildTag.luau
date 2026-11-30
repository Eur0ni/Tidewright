--!strict
-- A small "TEST BUILD" tag at the top middle while the place is the private test copy (TestBuild). Never takes a tap.

local Players = game:GetService("Players")
local Workspace = game:GetService("Workspace")

local TestBuild = require(script.Parent.Parent.TestBuild)
local Style = require(script.Parent.Style)

local TestBuildTag = {}

function TestBuildTag.init()
	local gui = Instance.new("ScreenGui")
	gui.Name = "TestBuildTag"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = true
	gui.DisplayOrder = 50
	local tag = Instance.new("TextLabel")
	tag.Name = "Tag"
	tag.AnchorPoint = Vector2.new(0.5, 0)
	tag.Position = UDim2.new(0.5, 0, 0, 4)
	tag.Size = UDim2.fromOffset(190, 18)
	tag.BackgroundColor3 = Color3.fromRGB(26, 17, 10)
	tag.BackgroundTransparency = 0.35
	tag.BorderSizePixel = 0
	tag.Text = "TEST BUILD · not the real game"
	tag.TextColor3 = Color3.fromRGB(231, 196, 122)
	tag.TextSize = 11
	tag.FontFace = Style.FONT_REGULAR
	tag.Active = false
	tag.Parent = gui
	local function show()
		gui.Enabled = TestBuild.on()
	end
	show()
	Workspace:GetAttributeChangedSignal("TestBuild"):Connect(show)
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
end

return TestBuildTag
