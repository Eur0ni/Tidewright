--!strict
-- The "Rules of the bay" card (Jakub's onboarding pass, 28 Nov): the whole game, one line per rule (Ui/Strings.RULES),
-- reachable any time from the Rules button (lobby and match). Rules the player has already met as a tip get a small
-- brass mark, so the card also "collects" the tips.
-- Where: the button sits between the turn clock and the coin plate (top), clear of both and of Ready. The card opens
-- in the middle over the bay and fits a 315-point-high phone (y 90 + 330 px = 420 of the 437 px a 315-point phone has
-- at the HUD's 0.72 scale); it scrolls.
-- Opening animation (decided while Jakub was away, see Check when back/REPORT.md): it unrolls downward from its top
-- edge like a sea chart; closing rolls it back up.

local Players = game:GetService("Players")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local MatchState = require(script.Parent.Parent.Match.MatchState)
local Style = require(script.Parent.Style)
local Strings = require(script.Parent.Strings)
local Tips = require(script.Parent.Tips)

local RulesCard = {}

local CARD_W, CARD_H = 520, 330

-- Which tip teaches which rule (so a met tip marks its rule on the card).
local TIP_FOR: { [string]: string } = {
	["A turn"] = "ready",
	Coin = "coin",
	Ships = "coin",
	Fights = "blocked",
	Support = "blocked",
	Forts = "fort",
	Fog = "fog",
	Blockade = "blockade",
	["Broken pacts"] = "oath",
}

local gui: ScreenGui
local card: Frame
local button: Style.Button
local rows: { { frame: Frame, title: string } } = {}
local open = false

local function refreshMarks()
	for _, row in rows do
		local tip = TIP_FOR[row.title]
		local mark = row.frame:FindFirstChild("Met") :: GuiObject?
		if mark then
			mark.Visible = tip ~= nil and Tips.seen(tip)
		end
	end
end

local function setOpen(on: boolean)
	if on == open then
		return
	end
	open = on
	if on then
		refreshMarks()
		card.Visible = true
		card.Size = UDim2.fromOffset(CARD_W, 0)
		TweenService:Create(card, TweenInfo.new(0.3, Enum.EasingStyle.Quint, Enum.EasingDirection.Out), {
			Size = UDim2.fromOffset(CARD_W, CARD_H),
		}):Play()
	else
		local t = TweenService:Create(card, TweenInfo.new(0.18, Enum.EasingStyle.Quad, Enum.EasingDirection.In), {
			Size = UDim2.fromOffset(CARD_W, 0),
		})
		t:Play()
		t.Completed:Once(function()
			if not open then
				card.Visible = false
			end
		end)
	end
end
RulesCard.setOpen = setOpen
function RulesCard.isOpen(): boolean
	return open
end

local function build()
	gui = Instance.new("ScreenGui")
	gui.Name = "RulesCard"
	gui.ResetOnSpawn = false
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.DisplayOrder = 3
	local scale = Instance.new("UIScale")
	scale.Parent = gui

	-- The button: left of the coin plate (170 wide, 10 from the right edge) when the top row has room between it and
	-- the turn clock (300 wide, centred); on a narrower screen, just under the coin plate.
	button = Style.button("RulesButton", Strings.RULES_BUTTON, UDim2.fromOffset(84, 64), Style.PARCHMENT)
	button.frame.AnchorPoint = Vector2.new(1, 0)
	button.face.Activated:Connect(function()
		setOpen(not open)
	end)
	button.frame.Parent = gui

	local function rescale()
		local view = Workspace.CurrentCamera.ViewportSize
		scale.Scale = math.clamp(view.Y / 760, 0.72, 1.25) -- the same as MatchHud
		local width = view.X / scale.Scale -- the HUD's own pixels
		local roomOnTop = width / 2 + 150 + 10 + 84 <= width - 190
		if roomOnTop then
			button.frame.Size = UDim2.fromOffset(84, 64)
			button.frame.Position = UDim2.new(1, -190, 0, 8)
		else
			button.frame.Size = UDim2.fromOffset(84, 44)
			button.frame.Position = UDim2.new(1, -10, 0, 88)
		end
	end
	rescale()
	Workspace.CurrentCamera:GetPropertyChangedSignal("ViewportSize"):Connect(rescale)

	card = Style.plate("Rules", UDim2.fromOffset(CARD_W, CARD_H), UDim2.new(0.5, 0, 0, 90), Vector2.new(0.5, 0))
	card.ClipsDescendants = true
	card.Visible = false
	local title = Style.label("Title", Strings.RULES_TITLE, Style.BIG, Style.BRASS)
	title.Position = UDim2.fromOffset(16, 10)
	title.Size = UDim2.new(1, -140, 0, 34)
	title.Parent = card
	local close = Style.button("Close", Strings.CLOSE, UDim2.fromOffset(100, 44), Style.PARCHMENT)
	close.frame.AnchorPoint = Vector2.new(1, 0)
	close.frame.Position = UDim2.new(1, -12, 0, 10)
	close.face.Activated:Connect(function()
		setOpen(false)
	end)
	close.frame.Parent = card

	local list = Instance.new("ScrollingFrame")
	list.Name = "List"
	list.BackgroundTransparency = 1
	list.BorderSizePixel = 0
	list.Position = UDim2.fromOffset(16, 62)
	list.Size = UDim2.new(1, -28, 1, -74)
	list.CanvasSize = UDim2.new()
	list.AutomaticCanvasSize = Enum.AutomaticSize.Y
	list.ScrollBarThickness = 6
	list.ScrollBarImageColor3 = Style.BRASS
	local layout = Instance.new("UIListLayout")
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Padding = UDim.new(0, 8)
	layout.Parent = list
	for i, rule in Strings.RULES do
		local row = Instance.new("Frame")
		row.Name = "Rule" .. i
		row.LayoutOrder = i
		row.BackgroundTransparency = 1
		row.Size = UDim2.new(1, -10, 0, 0)
		row.AutomaticSize = Enum.AutomaticSize.Y
		local head = Style.label("Head", rule.title, Style.SMALL + 1, Style.BRASS)
		head.FontFace = Style.FONT
		head.Size = UDim2.fromOffset(120, 22)
		head.Parent = row
		local text = Style.label("Text", rule.text, Style.SMALL)
		text.TextWrapped = true
		text.Size = UDim2.new(1, -150, 0, 0)
		text.AutomaticSize = Enum.AutomaticSize.Y
		text.Position = UDim2.fromOffset(128, 1)
		text.Parent = row
		-- a small brass dot when the player has met this rule as a tip
		local met = Instance.new("Frame")
		met.Name = "Met"
		met.Size = UDim2.fromOffset(8, 8)
		met.Position = UDim2.new(1, -10, 0, 7)
		met.BackgroundColor3 = Style.BRASS
		met.BorderSizePixel = 0
		met.Visible = false
		Style.corner(met, 4)
		met.Parent = row
		row.Parent = list
		table.insert(rows, { frame = row, title = rule.title })
	end
	list.Parent = card
	card.Parent = gui
	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
end

function RulesCard.init()
	build()
	-- Keep the button out of the over screen's banner; everything else may open it any time.
	MatchState.onChanged(function()
		button.frame.Visible = MatchState.phase ~= "over"
		if MatchState.phase == "over" then
			setOpen(false)
		end
	end)
end

return RulesCard
