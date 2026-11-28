--!strict
-- The fog on this client (docs/PHASE2-SPEC.md 4.6). The server already hides far ships (View.payload); this only
-- shows the player where they can't see: a pale mist on the water around every island outside their sight (the
-- island and its flag stay above it), a thicker Atmosphere, and a line when the fog rolls in and when it lifts.
-- Everything is client-only (Workspace.ClientFog). Ship fades are in BoardView.playTide.

local Lighting = game:GetService("Lighting")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local MatchState = require(script.Parent.MatchState)
local Layout = require(script.Parent.Parent.Ui.Layout)

local FogView = {}

local SIZE = { home = 22, great = 19, cove = 14, reef = 13 } -- same as tools/BuildWorld
local MIST = Color3.fromRGB(196, 202, 206)
local MIST_ALPHA = 0.35
local EXTRA_DENSITY = 0.15 -- thin enough that the far bay still reads (lesson far-objects-in-fog)

local folder: Folder
local discs: { [string]: Part } = {}
local fogged = false
local baseDensity: number? = nil
local line: TextLabel

local function say(text: string)
	line.Text = text
	line.TextTransparency = 1
	line.TextStrokeTransparency = 1
	TweenService:Create(line, TweenInfo.new(0.5), { TextTransparency = 0, TextStrokeTransparency = 0.2 }):Play()
	task.delay(3, function()
		if line.Text == text then
			TweenService:Create(line, TweenInfo.new(0.8), { TextTransparency = 1, TextStrokeTransparency = 1 }):Play()
		end
	end)
end

local function density(extra: number)
	local atmosphere = Lighting:FindFirstChildOfClass("Atmosphere")
	if not atmosphere then
		return
	end
	baseDensity = baseDensity or atmosphere.Density
	TweenService:Create(atmosphere, TweenInfo.new(2), { Density = (baseDensity :: number) + extra }):Play()
end

local function disc(id: string): Part
	local info = Map.get(id) :: Map.Island
	local r = SIZE[info.kind] + 14
	local p = Instance.new("Part")
	p.Name = id
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Shape = Enum.PartType.Cylinder
	p.Size = Vector3.new(1.5, r * 2, r * 2)
	p.CFrame = CFrame.new(info.x, 1.6, info.z) * CFrame.Angles(0, 0, math.rad(90))
	p.Color = MIST
	p.Material = Enum.Material.SmoothPlastic
	p.Transparency = 1
	p.Parent = folder
	TweenService:Create(p, TweenInfo.new(1.5), { Transparency = MIST_ALPHA }):Play()
	return p
end

local function clearDiscs()
	for id, p in discs do
		discs[id] = nil
		local t = TweenService:Create(p, TweenInfo.new(1.2), { Transparency = 1 })
		t.Completed:Once(function()
			p:Destroy()
		end)
		t:Play()
	end
end

local function refresh()
	local raw = MatchState.raw
	local sightList = if MatchState.inMatch() and raw and raw.fog then raw.fog.sight else nil
	if sightList then
		local sight: { [string]: boolean } = {}
		for _, id in sightList do
			sight[id] = true
		end
		for _, info in Map.ISLANDS do
			local hidden = not sight[info.id]
			if hidden and not discs[info.id] then
				discs[info.id] = disc(info.id)
			elseif not hidden and discs[info.id] then
				discs[info.id]:Destroy()
				discs[info.id] = nil
			end
		end
		if not fogged then
			fogged = true
			density(EXTRA_DENSITY)
			say("Fog rolls in")
		end
	elseif fogged then
		fogged = false
		clearDiscs()
		density(0)
		if MatchState.inMatch() then
			say("The fog lifts")
		end
	end
end

function FogView.init()
	folder = Instance.new("Folder")
	folder.Name = "ClientFog"
	folder.Parent = Workspace

	local gui = Instance.new("ScreenGui")
	gui.Name = "FogLine"
	gui.ResetOnSpawn = false
	gui.DisplayOrder = 2
	line = Instance.new("TextLabel")
	line.Name = "Line"
	line.BackgroundTransparency = 1
	line.AnchorPoint = Vector2.new(0.5, 0)
	line.Position = UDim2.new(0.5, 0, 0, 170) -- under the turn banner (92 + 72)
	line.TextWrapped = true
	local function fit()
		line.Size = UDim2.fromOffset(Layout.middle(500), 40)
	end
	fit()
	Layout.onChanged(fit)
	line.FontFace = Font.new("rbxasset://fonts/families/Merriweather.json", Enum.FontWeight.Bold)
	line.TextSize = 28
	line.TextColor3 = Color3.fromRGB(233, 221, 191)
	line.TextStrokeColor3 = Color3.fromRGB(26, 18, 11)
	line.TextTransparency = 1
	line.TextStrokeTransparency = 1
	line.Text = ""
	line.Parent = Layout.attach(gui) -- the HUD's scale; a console's TV safe area
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")

	MatchState.onChanged(refresh)
end

return FogView
