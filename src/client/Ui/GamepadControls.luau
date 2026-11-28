--!strict
-- Playing a match with a controller (Xbox, PlayStation, a pad on a PC; docs/DESIGN.md 4 "phone and console UI",
-- 28 Nov 2026). Roblox's own conventions, nothing to learn twice:
--   left stick    pan the bay            right stick   zoom          (Match/StrategyCamera)
--   A             choose what's under the crosshair in the middle of the screen (an island, your ship, a target)
--   D-pad up      into the buttons: an offer card first, then the island panel, then Ready. In there the D-pad moves
--                 between buttons (Roblox's own selection), A presses, B goes back to the bay
--   X             Ready on / off             Y   the Rules of the bay
--   B             close a card (Rules, a tip), else let go of the selected island
-- The crosshair and the button pictures (PadIcons: Xbox letters or PlayStation shapes) only show while a controller is
-- being used (Device.usingGamepad), so mouse and touch players never see them. In the lobby nothing is taken over:
-- A still jumps.

local ContextActionService = game:GetService("ContextActionService")
local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local MatchState = require(script.Parent.Parent.Match.MatchState)
local Orders = require(script.Parent.Parent.Match.Orders)
local StrategyCamera = require(script.Parent.Parent.Match.StrategyCamera)
local Device = require(script.Parent.Device)
local PadIcons = require(script.Parent.PadIcons)
local Style = require(script.Parent.Style)
local MatchHud = require(script.Parent.MatchHud)
local RulesCard = require(script.Parent.RulesCard)
local Tips = require(script.Parent.Tips)
local Chandler = require(script.Parent.Parent.Lobby.Chandler)

local GamepadControls = {}

local ACTION = "TidewrightPad"
local PRIORITY = Enum.ContextActionPriority.High.Value

local player = Players.LocalPlayer
local reticle: Frame

local function inPlay(): boolean
	return MatchState.inMatch() and MatchState.phase ~= "over"
end

-- Is this GUI object on screen (it and every parent visible, its ScreenGui on)?
local function shown(o: Instance?): boolean
	local node = o
	while node and node ~= player.PlayerGui do
		if node:IsA("GuiObject") and not node.Visible then
			return false
		elseif node:IsA("LayerCollector") and not node.Enabled then
			return false
		end
		node = node.Parent
	end
	return node ~= nil
end

-- The button "Face" of a Style.button frame called `name`, if it's on screen.
local function face(root: Instance?, name: string): GuiButton?
	if not root then
		return nil
	end
	for _, d in root:GetDescendants() do
		if d.Name == name and d:IsA("Frame") then
			local f = d:FindFirstChild("Face")
			if f and f:IsA("GuiButton") and shown(f) then
				return f
			end
		end
	end
	return nil
end

-- Where D-pad up starts: a break warning's "Keep peace", an offer's "Agree", the island panel's first button, Ready.
local function firstButton(): GuiButton?
	local hud = player.PlayerGui:FindFirstChild("MatchHud")
	local pick = face(hud, "Keep") or face(hud, "Agree")
	if pick then
		return pick
	end
	local row = hud and hud:FindFirstChild("Buttons", true)
	if row then
		local best: GuiButton?, order = nil, math.huge
		for _, frame in row:GetChildren() do
			local f = frame:FindFirstChild("Face")
			if frame:IsA("GuiObject") and f and f:IsA("GuiButton") and shown(f) and frame.LayoutOrder < order then
				best, order = f, frame.LayoutOrder
			end
		end
		if best then
			return best
		end
	end
	return face(hud, "Ready")
end

local function handle(_: string, state: Enum.UserInputState, input: InputObject): Enum.ContextActionResult
	if not inPlay() then
		return Enum.ContextActionResult.Pass -- the lobby is Roblox's as usual (A jumps)
	end
	if state ~= Enum.UserInputState.Begin then
		return Enum.ContextActionResult.Pass
	end
	local key = input.KeyCode
	local inButtons = GuiService.SelectedObject ~= nil
	if key == Enum.KeyCode.ButtonA then
		if inButtons then
			return Enum.ContextActionResult.Pass -- Roblox presses the selected button
		end
		StrategyCamera.tapCenter()
	elseif key == Enum.KeyCode.ButtonB then
		if inButtons then
			GuiService.SelectedObject = nil
		elseif Chandler.isOpen() then
			Chandler.close()
		elseif RulesCard.isOpen() then
			RulesCard.setOpen(false)
		elseif not Tips.dismiss() then
			Orders.tap(nil)
		end
	elseif key == Enum.KeyCode.ButtonX then
		MatchHud.pressReady()
	elseif key == Enum.KeyCode.ButtonY then
		RulesCard.setOpen(not RulesCard.isOpen())
	elseif key == Enum.KeyCode.DPadUp then
		if inButtons then
			return Enum.ContextActionResult.Pass -- moving between buttons
		end
		local first = firstButton()
		if first then
			GuiService.SelectedObject = first
		end
	end
	return Enum.ContextActionResult.Sink
end

-- The crosshair: a brass ring with a dot in the middle of the screen (what A chooses).
local function buildReticle()
	local gui = Instance.new("ScreenGui")
	gui.Name = "GamepadReticle"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = true -- the true middle of the screen, the point StrategyCamera.tapCenter uses
	gui.DisplayOrder = 1
	reticle = Instance.new("Frame")
	reticle.Name = "Ring"
	reticle.AnchorPoint = Vector2.new(0.5, 0.5)
	reticle.Position = UDim2.fromScale(0.5, 0.5)
	reticle.Size = UDim2.fromOffset(34, 34)
	reticle.BackgroundTransparency = 1
	reticle.Visible = false
	Style.corner(reticle, 17)
	Style.stroke(reticle, Style.BRASS, 2.5)
	local dot = Instance.new("Frame")
	dot.Name = "Dot"
	dot.AnchorPoint = Vector2.new(0.5, 0.5)
	dot.Position = UDim2.fromScale(0.5, 0.5)
	dot.Size = UDim2.fromOffset(6, 6)
	dot.BackgroundColor3 = Style.BRASS
	dot.BorderSizePixel = 0
	Style.corner(dot, 3)
	Style.stroke(dot, Style.INK, 1)
	dot.Parent = reticle
	PadIcons.attach(reticle, Enum.KeyCode.ButtonA, 26, UDim2.new(1, 16, 1, 6))
	reticle.Parent = gui
	gui.Parent = player:WaitForChild("PlayerGui")
end

local function refresh()
	if reticle then
		reticle.Visible = Device.usingGamepad() and inPlay() and GuiService.SelectedObject == nil
	end
end

-- Button pictures next to Ready (X) and Rules (Y); PadIcons shows them only while a controller is used.
local function addHints()
	task.spawn(function()
		local gui = player:WaitForChild("PlayerGui")
		local hud = gui:WaitForChild("MatchHud", 30)
		local ready = hud and hud:FindFirstChild("Ready", true)
		if ready and ready:IsA("GuiObject") and not ready:FindFirstChild("PadIcon") then
			PadIcons.attach(ready, Enum.KeyCode.ButtonX, 30, UDim2.fromOffset(4, 4), Vector2.new(0.5, 0.5))
		end
		local rules = gui:WaitForChild("RulesCard", 30)
		local button = rules and rules:FindFirstChild("RulesButton", true)
		if button and button:IsA("GuiObject") and not button:FindFirstChild("PadIcon") then
			PadIcons.attach(button, Enum.KeyCode.ButtonY, 26, UDim2.fromOffset(4, 4), Vector2.new(0.5, 0.5))
		end
	end)
end

function GamepadControls.init()
	buildReticle()
	addHints()
	ContextActionService:BindActionAtPriority(ACTION, handle, false, PRIORITY,
		Enum.KeyCode.ButtonA, Enum.KeyCode.ButtonB, Enum.KeyCode.ButtonX, Enum.KeyCode.ButtonY, Enum.KeyCode.DPadUp)
	MatchState.onChanged(function()
		refresh()
		if not inPlay() and GuiService.SelectedObject then
			GuiService.SelectedObject = nil
		end
	end)
	Device.onChanged(refresh)
	UserInputService.LastInputTypeChanged:Connect(refresh)
	GuiService:GetPropertyChangedSignal("SelectedObject"):Connect(refresh)
	refresh()
	-- Studio only: the Workspace attribute DevPadPress = "ButtonA#1" presses that button (the part after # only makes
	-- a repeat press a new value). Tests and recordings: the MCP can't press controller buttons. Never in a live game.
	if RunService:IsStudio() then
		Workspace:GetAttributeChangedSignal("DevPadPress"):Connect(function()
			local value = Workspace:GetAttribute("DevPadPress")
			if type(value) == "string" and value ~= "" then
				local ok, key = pcall(function()
					return (Enum.KeyCode :: any)[string.split(value, "#")[1]]
				end)
				if ok and key then
					handle(ACTION, Enum.UserInputState.Begin, { KeyCode = key } :: any)
				end
			end
		end)
	end
end

return GamepadControls
