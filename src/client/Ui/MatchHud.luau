--!strict
-- The match HUD (docs/DESIGN.md 7), ranked: 1 the turn clock and Ready, 2 the selected island's orders,
-- 3 my coin and islands, 4 the captains, 5 messages. Lobby: one Set Sail button. Over: who won.
-- The look and places follow Jakub's ChatGPT mockup (prototypes/hud-chart-table, Figma "Tidewright HUD"): wooden plates
-- with brass corners (Ui/Skin), the clock top left over the captains list, the coin plate top right with Rules in it,
-- the island panel bottom middle, the gold Ready bottom right. Phones (Layout.compact): the clock top middle and the
-- island buttons stacked; the middle stays free for the bay. Console: in the TV safe area, 10% bigger (Ui/Layout).

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local Seats = require(ReplicatedStorage.Shared.Config.Seats)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local MatchState = require(script.Parent.Parent.Match.MatchState)
local Orders = require(script.Parent.Parent.Match.Orders)
local FortDefence = require(script.Parent.Parent.Match.FortDefence)
local Style = require(script.Parent.Style)
local PactCards = require(script.Parent.PactCards)
local Callouts = require(script.Parent.Callouts)
local Pacts = require(ReplicatedStorage.Shared.Pacts)
local Lines = require(ReplicatedStorage.Shared.Config.Lines)
local Strings = require(script.Parent.Strings)
local Icons = require(script.Parent.Icons)
local Layout = require(script.Parent.Layout)
local Skin = require(script.Parent.Skin)
local PhoneFirst = require(script.Parent.PhoneFirst)

local MatchHud = {}
-- the phone-first HUD's report lines (Ui/PhoneHud sets it; used only while Ui/PhoneFirst is active)
MatchHud.toastSink = nil :: ((string, Color3?) -> ())?

local gui: ScreenGui
local screen: Frame -- the layer's frame (Ui/Layout): the whole screen, or a console's TV safe area
local top: ImageLabel
local turnLabel: TextLabel
local phaseLabel: TextLabel
local mine: ImageLabel
local coinIcon: ImageLabel
local coinLabel: TextLabel
local islandIcon: ImageLabel
local islandsLabel: TextLabel
local mineDividers: { Frame } = {}
local captains: ImageLabel
local captainsPad: UIPadding
local panel: ImageLabel
local panelTitle: TextLabel
local panelHint: TextLabel
local K = 1 -- the compact pieces' size on the smallest phones (Layout.k); 1 on a PC
local COMPACT = false -- the phone arrangement (Layout.compact)
local buttons: { [string]: Style.Button } = {} -- the island panel's buttons; at most 4 show at once
local peaceSeat = 0 -- the captain the Offer peace button is for
local helpSeat = 0 -- the captain the Ask for help button asks
local page = 1 -- the panel row's page when more than 4 buttons apply (More ▶ / ◀ Back)
local pageIsland: string? = nil -- the island the page belongs to (a new tap starts on page 1)
-- The panel buttons' icons: from the style sheet (Ui/Skin), the fort from Ui/Icons (the sheet has none).
local BUTTON_ICON: { [string]: string } = {
	Hold = "anchor",
	Support = "oars",
	AskHelp = "seal",
	Blockade = "chain",
	Launch = "ship",
	Fort = "tower",
	Peace = "knot",
}
local buttonIcons: { [string]: GuiObject } = {}
local buttonRow: Frame
local refresh: () -> () -- defined below
local fit: () -> () -- defined below
local readyButton: Style.Button
local sailButton: Style.Button
local banner: TextLabel
local hint: TextLabel
local toasts: Frame
local actions: { [string]: () -> () } = {} -- the island panel's button actions by key (MatchHud.pressPanel)
local lastShow: { string } = {} -- the panel's buttons before paging (MatchHud.panelState)
local panelOpen = false
local refreshedListeners: { () -> () } = {}

-- The slim phone HUD (a PROTOTYPE, prototypes/phone-hud): Studio only, Workspace attribute DevPhoneHud = "v2"; off for
-- every player. On a phone (Layout.compact) it shrinks the clock, the coin plate and the captains list to SLIM_SCALE
-- (a UIScale each, so their own layouts stay as they are), folds the captains list into a strip of colour, marks and
-- score (tap it for the names), and keeps the toasts above Ready. Ready and the island buttons keep their full size.
local SLIM_SCALE = 0.78
local captainsOpen = false
local captainsToggle: TextButton? = nil

local function slim(): boolean
	return COMPACT and RunService:IsStudio() and game:GetService("Workspace"):GetAttribute("DevPhoneHud") == "v2"
end

local function setScale(frame: GuiObject, s: number)
	local existing = frame:FindFirstChild("SlimScale")
	if s == 1 then
		if existing then
			existing:Destroy()
		end
		return
	end
	local scale = if existing and existing:IsA("UIScale") then existing else Instance.new("UIScale")
	scale.Name = "SlimScale"
	scale.Scale = s
	scale.Parent = frame
end

local function ownerName(seat: number): string
	if seat == 0 then
		return "Nobody"
	end
	local info = MatchState.seats[seat]
	local name = if info then info.name else `Seat {seat}`
	return if seat == MatchState.mySeat then "You" else name
end

local function toast(text: string, color: Color3?)
	local sink = MatchHud.toastSink
	if sink and PhoneFirst.active() then -- the phone-first HUD shows its own report lines
		sink(text, color)
		return
	end
	local l = Style.label("Toast", text, Style.SMALL, color)
	l.Size = UDim2.new(1, 0, 0, 0)
	l.AutomaticSize = Enum.AutomaticSize.Y
	l.TextWrapped = true
	l.TextXAlignment = Enum.TextXAlignment.Right
	l.TextStrokeTransparency = 0.1
	l.TextStrokeColor3 = Style.INK
	l.LayoutOrder = -math.floor(os.clock() * 1000)
	l.Parent = toasts
	task.delay(5, function()
		local t = TweenService:Create(l, TweenInfo.new(0.4), { TextTransparency = 1, TextStrokeTransparency = 1 })
		t:Play()
		t.Completed:Wait()
		l:Destroy()
	end)
	local list = toasts:GetChildren()
	local labels = {}
	for _, c in list do
		if c:IsA("TextLabel") then
			table.insert(labels, c)
		end
	end
	if #labels > 4 then -- wrapped lines can take two rows: 4 fit above the panel
		table.sort(labels, function(a, b)
			return a.LayoutOrder > b.LayoutOrder
		end)
		labels[1]:Destroy()
	end
end
MatchHud.toast = toast

-- Ready on / off: the Ready button, and a controller's X (Ui/GamepadControls).
function MatchHud.pressReady()
	if MatchState.phase ~= "orders" or MatchState.mySeat == 0 then
		return
	end
	local me = MatchState.seats[MatchState.mySeat]
	Remotes.get("Ready"):FireServer(not (me and me.ready))
end

export type PanelButton = { key: string, text: string, color: Color3 }
export type PanelState = { title: string, hint: string, buttons: { PanelButton } }

-- The chosen island's panel as this HUD worked it out (title, hint, every button that applies, before paging), for the
-- phone-first HUD (Ui/PhoneHud); nil when no panel shows.
function MatchHud.panelState(): PanelState?
	if not panelOpen then
		return nil
	end
	local list: { PanelButton } = {}
	for _, key in lastShow do
		local b = buttons[key]
		if b then
			table.insert(list, { key = key, text = b.face.Text, color = b.getColor() })
		end
	end
	return { title = panelTitle.Text, hint = panelHint.Text, buttons = list }
end

-- Presses a panel button by its key, exactly as a tap on this HUD's button does.
function MatchHud.pressPanel(key: string)
	local action = actions[key]
	if action then
		action()
	end
end

-- fn() after every refresh of this HUD (the phone-first HUD redraws from it).
function MatchHud.onRefreshed(fn: () -> ())
	table.insert(refreshedListeners, fn)
end

-- A number in the HUD's own pixels times K (the compact pieces shrink on the smallest phones).
local function px(v: number): number
	return math.round(v * K)
end

local function centred(name: string, text: string, size: number, color: Color3?): TextLabel
	local l = Style.label(name, text, size, color)
	l.TextXAlignment = Enum.TextXAlignment.Center
	l.TextScaled = true
	local fitText = Instance.new("UITextSizeConstraint")
	fitText.Name = "Fit"
	fitText.MaxTextSize = size
	fitText.Parent = l
	return l
end

local function maxText(l: TextLabel | TextButton, size: number)
	local c = l:FindFirstChild("Fit") :: UITextSizeConstraint?
	if c then
		c.MaxTextSize = size
	else
		l.TextSize = size
	end
end

local function build()
	local player = Players.LocalPlayer
	gui = Instance.new("ScreenGui")
	gui.Name = "MatchHud"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = false
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling

	screen = Layout.attach(gui)

	-- 1. The turn clock (top left over the captains; a phone: top middle). Places and sizes: fit().
	top = Style.plate("Clock", UDim2.fromOffset(266, 96), UDim2.fromOffset(10, 8))
	turnLabel = centred("Turn", "Turn 1 / 12", 30)
	turnLabel.Parent = top
	phaseLabel = centred("Phase", "Orders 1:15", 24, Style.TAN)
	phaseLabel.Parent = top
	top.Parent = screen

	-- 3. My coin and islands (top right; the Rules button sits at its right end, Ui/RulesCard).
	mine = Style.plate("Mine", UDim2.fromOffset(404, 61), UDim2.new(1, -10, 0, 8), Vector2.new(1, 0))
	coinIcon = Skin.icon("coin", 42)
	coinIcon.Parent = mine
	coinLabel = centred("Coin", "4", 29)
	coinLabel.RichText = true
	coinLabel.TextXAlignment = Enum.TextXAlignment.Left
	coinLabel.Parent = mine
	islandIcon = Skin.icon("island", 50)
	islandIcon.Parent = mine
	islandsLabel = centred("Islands", "2 / 11", 29)
	islandsLabel.RichText = true
	islandsLabel.TextXAlignment = Enum.TextXAlignment.Left
	islandsLabel.Parent = mine
	for i = 1, 2 do
		local d = Skin.divider(36)
		d.Parent = mine
		mineDividers[i] = d
	end
	mine.Parent = screen

	-- 4. Captains (left, under the clock): one row per seat (refreshCaptains).
	captains = Style.plate("Captains", UDim2.fromOffset(243, 306), UDim2.fromOffset(10, 112))
	captainsPad = Instance.new("UIPadding")
	captainsPad.Parent = captains
	local layout = Instance.new("UIListLayout")
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = captains
	captains.Parent = screen

	-- 2. The selected island and its orders (bottom middle): its name and owner, one line of help, up to 4 buttons.
	panel = Style.plate("Island", UDim2.fromOffset(781, 132), UDim2.new(0.5, 0, 1, -10), Vector2.new(0.5, 1))
	panelTitle = centred("Title", "", 26)
	panelTitle.RichText = true
	panelTitle.Parent = panel
	panelHint = centred("Hint", "", 15, Style.TAN)
	panelHint.FontFace = Style.FONT_REGULAR
	panelHint.Parent = panel
	local row = Instance.new("Frame")
	row.Name = "Buttons"
	row.BackgroundTransparency = 1
	local rowLayout = Instance.new("UIListLayout")
	rowLayout.Name = "RowLayout"
	rowLayout.FillDirection = Enum.FillDirection.Horizontal
	rowLayout.HorizontalAlignment = Enum.HorizontalAlignment.Center
	rowLayout.Padding = UDim.new(0, 12)
	rowLayout.SortOrder = Enum.SortOrder.LayoutOrder
	rowLayout.Parent = row
	row.Parent = panel
	buttonRow = row
	-- Order on the row = LayoutOrder. Sizes: fit() (PC: icon left of the words; phone: icon over the word).
	local specs: { { any } } = { -- name, text, action
		{ "Hold", "Hold", Orders.hold },
		{ "Support", "Support", Orders.startSupport },
		{ "AskHelp", "Ask for help", function()
			if helpSeat > 0 then
				Orders.askHelp(helpSeat)
			end
		end },
		{ "Blockade", "Blockade", Orders.startBlockade },
		{ "Launch", `Launch {Balance.SHIP_COST}`, Orders.toggleBuild },
		{ "Fort", "Fort", Orders.toggleFort },
		{ "Peace", "Offer peace", function()
			if peaceSeat > 0 then
				Orders.offerPeace(peaceSeat)
			end
		end },
		{ "Callout", "Callout ▶", function()
			Callouts.open(Orders.selected)
		end },
		{ "More", "More ▶", function()
			page = 2
			refresh()
		end },
		{ "Back", "◀ Back", function()
			page = 1
			refresh()
		end },
	}
	for i, spec in specs do
		local b = Style.button(spec[1], spec[2], UDim2.fromOffset(171, 58), Style.PARCHMENT)
		b.frame.LayoutOrder = if spec[1] == "Back" then 0 else i -- Back first on page 2, More last on page 1
		b.frame.Visible = false
		b.face.TextWrapped = true
		b.face.TextScaled = true
		local fitText = Instance.new("UITextSizeConstraint")
		fitText.Name = "Fit"
		fitText.MaxTextSize = 21
		fitText.Parent = b.face
		local pad = Instance.new("UIPadding")
		pad.Name = "Pad"
		pad.Parent = b.face
		local kind = BUTTON_ICON[spec[1]]
		if kind then
			local icon: GuiObject = if Skin.hasIcon(kind) then Skin.icon(kind, 40) else Icons.make(kind, 40)
			icon.Name = "Icon"
			icon.Parent = b.frame
			buttonIcons[spec[1]] = icon
		end
		actions[spec[1]] = spec[3]
		b.face.Activated:Connect(spec[3])
		b.frame.Parent = row
		buttons[spec[1]] = b
	end
	panel.Parent = screen

	hint = Style.label("Hint", Strings.FIRST_HINT, Style.MID)
	hint.TextXAlignment = Enum.TextXAlignment.Center
	hint.AnchorPoint = Vector2.new(0.5, 1)
	hint.Position = UDim2.new(0.5, 0, 1, -20)
	hint.Size = UDim2.fromOffset(560, 26)
	hint.TextStrokeTransparency = 0
	hint.TextStrokeColor3 = Style.INK
	hint.Parent = screen

	-- 1. Ready (bottom right, near the right thumb): the gold plate, the brightest thing on screen.
	readyButton = Style.button("Ready", "Ready", UDim2.fromOffset(326, 113), Style.BRASS)
	readyButton.frame.AnchorPoint = Vector2.new(1, 1)
	readyButton.frame.Position = UDim2.new(1, -10, 1, -10)
	readyButton.face.FontFace = Style.FONT_HEAVY
	readyButton.face.TextSize = 60
	readyButton.face.Activated:Connect(MatchHud.pressReady)
	readyButton.frame.Parent = screen

	-- Lobby: Set Sail (gold too).
	sailButton = Style.button("SetSail", "Set Sail", UDim2.fromOffset(300, 96), Style.BRASS)
	sailButton.frame.AnchorPoint = Vector2.new(0.5, 1)
	sailButton.frame.Position = UDim2.new(0.5, 0, 1, -40)
	sailButton.face.FontFace = Style.FONT_HEAVY
	sailButton.face.TextSize = 44
	sailButton.face.Activated:Connect(function()
		Remotes.get("SetSail"):FireServer()
	end)
	sailButton.frame.Parent = screen

	banner = Style.label("Banner", "", Style.BIG)
	banner.TextXAlignment = Enum.TextXAlignment.Center
	banner.AnchorPoint = Vector2.new(0.5, 0)
	banner.Position = UDim2.new(0.5, 0, 0, 92)
	banner.Size = UDim2.fromOffset(640, 72) -- two lines fit: the lobby's "what this game is" line wraps
	banner.TextWrapped = true
	banner.TextYAlignment = Enum.TextYAlignment.Top
	banner.TextStrokeTransparency = 0
	banner.TextStrokeColor3 = Style.INK
	banner.Parent = screen

	toasts = Instance.new("Frame")
	toasts.Name = "Toasts"
	toasts.BackgroundTransparency = 1
	toasts.AnchorPoint = Vector2.new(1, 0)
	-- Under the coin plate, clear of the panel (on a phone the offer card covers it while it's up).
	toasts.Position = UDim2.new(1, -10, 0, 90)
	toasts.Size = UDim2.fromOffset(260, 170)
	local toastLayout = Instance.new("UIListLayout")
	toastLayout.SortOrder = Enum.SortOrder.LayoutOrder
	toastLayout.Parent = toasts
	toasts.Parent = screen

	Layout.onChanged(function()
		refresh() -- refresh() calls fit() first
	end)
	-- the slim phone HUD prototype's switch (Studio only), live
	game:GetService("Workspace"):GetAttributeChangedSignal("DevPhoneHud"):Connect(function()
		captainsOpen = false
		refresh()
	end)
	-- the phone-first HUD's Studio override (DevPhoneFirst): its plates come back when it goes off mid-match
	game:GetService("Workspace"):GetAttributeChangedSignal("DevPhoneFirst"):Connect(function()
		captainsOpen = false
		refresh()
	end)
	PactCards.init(screen)
	Callouts.init(screen, toast)
	gui.Parent = player:WaitForChild("PlayerGui")
end

-- A pact mark in a captain's row (Ui/Skin icons): the gold knot of peace with the turns left, the broken chain of an
-- Oathbreaker with its "-1", the oars of help this turn (no number). From the right; returns the width it took.
local function iconBadge(parent: Instance, name: string, kind: string, text: string, color: Color3, x: number): number
	local size = px(42)
	local width = if text ~= "" then size + px(12) else size
	local holder = Instance.new("Frame")
	holder.Name = name
	holder.BackgroundTransparency = 1
	holder.Size = UDim2.fromOffset(width, size)
	holder.AnchorPoint = Vector2.new(0, 0.5)
	holder.Position = UDim2.new(1, x - width, 0.5, 0)
	local icon = Skin.icon(kind, size)
	icon.Parent = holder
	if text ~= "" then
		local n = Style.label("Count", text, px(13), color)
		n.TextXAlignment = Enum.TextXAlignment.Left
		n.Position = UDim2.new(0, size - px(2), 1, -px(17))
		n.Size = UDim2.fromOffset(px(18), px(16))
		n.Parent = holder
	end
	holder.Parent = parent
	return width + px(2)
end

-- Is `seat` helping me this turn, or am I helping them (an agreed help pact; only the two of them ever see it)?
local function helpWith(board: Rules.Board, me: number, seat: number): boolean
	for _, pact in board.pacts do
		if pact.kind == "help" and pact.from == board.turn and ((pact.a == me and pact.b == seat) or (pact.a == seat and pact.b == me)) then
			return true
		end
	end
	return false
end

local ROW = 47 -- a captain's row (times K)

local function refreshCaptains()
	for _, c in captains:GetChildren() do
		if c:IsA("Frame") then
			c:Destroy()
		end
	end
	local board = MatchState.board
	if not board then
		return
	end
	local me = MatchState.mySeat
	local count = #MatchState.standings
	captains.Size = UDim2.fromOffset(px(243), px(24 + math.max(count, 1) * ROW))
	local strip = slim() and not captainsOpen -- the slim phone HUD's folded list: no names
	local stripNeed = 0 -- the widest row's marks and score (from the right), for the strip's width
	for rank, seat in MatchState.standings do
		local info = MatchState.seats[seat]
		local row = Instance.new("Frame")
		row.Name = `Seat{seat}`
		row.LayoutOrder = rank
		row.BackgroundTransparency = 1
		row.Size = UDim2.new(1, 0, 0, px(ROW))
		local dot = Skin.dot(px(26), Seats.color(seat))
		dot.AnchorPoint = Vector2.new(0, 0.5)
		dot.Position = UDim2.new(0, px(4), 0.5, 0)
		dot.Parent = row
		local isMe = seat == me
		-- short names, as in the mockup: "Captain Marrow" -> "Marrow"; AI captains get a small "AI" after it
		local full = if isMe then "You" else (info and info.name or "?")
		local short = string.gsub(full, "^Captain ", "")
		if info and info.kind == "bot" and not isMe then -- "Mistress Penrose", "Old Brannoch": the surname is enough
			short = string.match(full, "(%S+)$") or short
		end
		local label = if info and info.kind == "bot" and not isMe
			then `{short} <font size="{px(12)}" color="#DCBD96">AI</font>`
			else short
		local name = Style.label("Name", label, px(24), Style.PARCHMENT)
		name.RichText = true
		name.FontFace = Style.FONT
		name.AnchorPoint = Vector2.new(0, 0.5)
		name.Position = UDim2.new(0, px(40), 0.5, 0)
		name.TextTruncate = Enum.TextTruncate.AtEnd
		name.Parent = row
		-- Marks sit left of the score, from the right; the name gets whatever is left.
		local right = -px(36)
		-- Ready this turn (people only): a small green tick by the score.
		if MatchState.phase == "orders" and info and info.kind == "human" then
			local ready = Style.label("Ready", if info.ready then "✓" else "…", px(16), if info.ready then Style.GREEN else Style.LOCKED)
			ready.TextXAlignment = Enum.TextXAlignment.Right
			ready.AnchorPoint = Vector2.new(0, 0.5)
			ready.Position = UDim2.new(1, right - px(16), 0.5, 0)
			ready.Size = UDim2.fromOffset(px(16), px(22))
			ready.Parent = row
			right -= px(18)
		end
		-- Peace with me: a gold knot with the turns left (this one counts too).
		local peace = if me > 0 and not isMe then Pacts.peaceBetween(board, me, seat) else nil
		if peace then
			right -= iconBadge(row, "Peace", "knot", `{peace.untilTurn - board.turn + 1}`, Style.BRASS, right)
		end
		-- Helping each other this turn: crossed oars.
		if me > 0 and not isMe and helpWith(board, me, seat) then
			right -= iconBadge(row, "Help", "oars", "", Style.PARCHMENT, right)
		end
		-- Oathbreaker: a broken chain with the score it cost.
		local breaks = Rules.breaksBy(board, seat)
		if breaks > 0 then
			right -= iconBadge(row, "Oath", "brokenChain", `-{breaks * Balance.BREAK_PENALTY}`, Color3.fromRGB(231, 160, 140), right)
		end
		name.Size = UDim2.new(1, right - px(44), 0, px(26))
		name.Visible = not strip
		stripNeed = math.max(stripNeed, -right)
		local stat = Style.label("Score", `{Rules.score(board, seat)}`, px(30), Color3.fromRGB(232, 213, 184))
		stat.FontFace = Style.FONT
		stat.TextXAlignment = Enum.TextXAlignment.Right
		stat.AnchorPoint = Vector2.new(1, 0.5)
		stat.Position = UDim2.new(1, -px(2), 0.5, 0)
		stat.Size = UDim2.fromOffset(px(32), px(30))
		stat.Parent = row
		-- the groove between rows (none under the last)
		if rank < count then
			for i, colour in { Color3.fromRGB(26, 17, 10), Color3.fromRGB(122, 88, 59) } do
				local g = Instance.new("Frame")
				g.Name = "Groove"
				g.BorderSizePixel = 0
				g.BackgroundColor3 = colour
				g.BackgroundTransparency = 0.15
				g.Size = UDim2.new(1, 0, 0, 1)
				g.Position = UDim2.new(0, 0, 1, i - 2)
				g.Parent = row
			end
		end
		row.Parent = captains
	end
	-- The slim phone HUD: the strip is as wide as the dot plus the widest marks and score; a tap opens the names.
	if strip then
		captains.Size = UDim2.fromOffset(px(4 + 26 + 8) + stripNeed + px(24), captains.Size.Y.Offset)
	end
	if slim() then
		local toggle = captainsToggle
		if not toggle then
			local t = Instance.new("TextButton")
			t.Name = "CaptainsToggle"
			t.Text = ""
			t.BackgroundTransparency = 1
			t.ZIndex = 10
			t.Activated:Connect(function()
				captainsOpen = not captainsOpen
				refresh()
			end)
			t.Parent = screen
			captainsToggle = t
			toggle = t
		end
		local s = SLIM_SCALE
		toggle.Position = captains.Position
		toggle.Size = UDim2.fromOffset(captains.Size.X.Offset * s, captains.Size.Y.Offset * s)
		toggle.Visible = captains.Visible
	elseif captainsToggle then
		captainsToggle.Visible = false
	end
end

-- Shows these panel buttons (in their fixed order). More than 4: page 1 is the first 3 and More ▶, page 2 the rest
-- and ◀ Back. Turning the page slides the row sideways, like a ledger page.
local shownPage = 1
local function showButtons(names: { string })
	local list = names
	if #names > 4 then
		list = {}
		if page == 1 then
			for i = 1, 3 do
				table.insert(list, names[i])
			end
			table.insert(list, "More")
		else
			table.insert(list, "Back")
			for i = 4, math.min(#names, 6) do
				table.insert(list, names[i])
			end
		end
	else
		page = 1
	end
	for key, b in buttons do
		b.frame.Visible = table.find(list, key) ~= nil
	end
	if page ~= shownPage then
		shownPage = page
		local home = buttonRow.Position
		buttonRow.Position = home + UDim2.fromOffset(if page == 2 then 40 else -40, 0)
		TweenService:Create(buttonRow, TweenInfo.new(0.15, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
			Position = home,
		}):Play()
	end
end

local function refreshPanel()
	local board = MatchState.board
	local island = Orders.selected
	if not board or not island or PactCards.isConfirming() then
		panel.Visible = false
		lastShow = {}
		panelOpen = false
		Callouts.close()
		pageIsland = nil
		hint.Visible = MatchState.phase == "orders" and MatchState.mySeat > 0 and not PactCards.isConfirming()
		return
	end
	panel.Visible = true
	hint.Visible = false
	if island ~= pageIsland then
		pageIsland = island
		page = 1
		Callouts.close()
	end
	local me = MatchState.mySeat
	local info = Map.get(island) :: Map.Island
	local owner = board.owners[island]
	local pays = (Balance.INCOME :: any)[info.kind]
	local fort = if board.forts[island] then " · fort" else ""
	local whose = if owner > 0 and owner == me then "Yours" elseif owner > 0 then ownerName(owner) else "Free"
	local whoseColour = if owner > 0 and owner ~= me then Seats.color(owner) else Style.TAN
	panelTitle.Text = `{info.name} <font color="#{whoseColour:ToHex()}">· {whose}</font>`
	-- the fort defence badge beside the title (development switch DevFortDefence, Match/FortDefence)
	FortDefence.panel(panelTitle, island, if COMPACT then 1 else 1.3)
	local kindName = ({ home = "Home harbor", great = "Great port", cove = "Cove", reef = "Reef" } :: any)[info.kind]
	local infoText = `{kindName}{fort} · pays {pays} coin a turn`
	local ship = Orders.selectedShip()
	local canOrder = Orders.canOrder()
	local show: { string } = {}
	for _, b in buttons do
		b.setColor(Style.PARCHMENT)
	end
	if ship and canOrder then
		local order = MatchState.orders[ship.id]
		table.insert(show, "Hold")
		table.insert(show, "Support")
		buttons.Hold.setColor(if order and order.kind == "hold" then Style.GREEN else Style.PARCHMENT)
		buttons.Support.setColor(if Orders.mode == "support" or Orders.mode == "place" then Style.GREEN else Style.PARCHMENT)
		-- Ask for help: this ship sails somewhere another captain could help (clear turns only).
		local state, helper = Orders.helpState(ship)
		local candidates = Orders.helpCandidates(ship)
		if state or #candidates > 0 or (MatchState.fog and order and order.kind == "move") then
			table.insert(show, "AskHelp")
			helpSeat = 0
			if state == "agreed" then
				buttons.AskHelp.setText(`{ownerName(helper :: number)} will help`)
				buttons.AskHelp.setColor(Style.GREEN)
			elseif state == "asked" then
				buttons.AskHelp.setText(`Asked {ownerName(helper :: number)}…`)
			elseif MatchState.fog then
				buttons.AskHelp.setText("🔒 No help in the fog")
				buttons.AskHelp.setColor(Style.LOCKED)
			else
				helpSeat = candidates[1]
				buttons.AskHelp.setText(`Ask {ownerName(helpSeat)} for help`)
			end
		end
		if #Orders.blockadeTargets(ship) > 0 then
			table.insert(show, "Blockade")
			local on = Orders.mode == "blockade" or (order ~= nil and order.kind == "blockade")
			buttons.Blockade.setColor(if on then Style.GREEN else Style.PARCHMENT)
		end
		if Orders.mode == "support" then
			panelHint.Text = "Tap the ship to help (yours or another captain's)."
		elseif Orders.mode == "place" then
			panelHint.Text = "Pick the island it is going to."
		elseif Orders.mode == "blockade" then
			panelHint.Text = "Tap a glowing island: it pays nothing and launches nothing this turn."
		elseif order and order.kind == "move" and order.to then
			panelHint.Text = `Sailing to {(Map.get(order.to) :: Map.Island).name}. Tap another island to change.`
		elseif order and order.kind == "support" then
			panelHint.Text = if order.to then `Supporting into {(Map.get(order.to) :: Map.Island).name}.` else "Supporting. Tap an island to sail instead."
		elseif order and order.kind == "blockade" and order.to then
			panelHint.Text = `Blockading {(Map.get(order.to) :: Map.Island).name}.`
		else
			panelHint.Text = "Tap a glowing neighbour to sail there."
		end
	else
		local there = Rules.shipAt(board, island)
		panelHint.Text = if there and there.owner ~= me then `{ownerName(there.owner)}'s ship is here.` else ""
	end
	if panelHint.Text == "" then
		panelHint.Text = infoText
	end
	local left = Orders.coinLeft()
	if Orders.canBuildHere() then
		table.insert(show, "Launch")
		local planned = table.find(MatchState.builds, island) ~= nil
		buttons.Launch.setText(if planned then "Launching ✓" else `Launch {Balance.SHIP_COST}`)
		buttons.Launch.setColor(if planned then Style.GREEN elseif left >= Balance.SHIP_COST then Style.PARCHMENT else Style.LOCKED)
	end
	if Orders.canFortHere() then
		table.insert(show, "Fort")
		local planned = table.find(MatchState.forts, island) ~= nil
		local price = Orders.fortPrice()
		buttons.Fort.setText(if planned then "Fort ✓" else `Fort {price}`)
		buttons.Fort.setColor(if planned then Style.GREEN elseif left >= price then Style.PARCHMENT else Style.LOCKED)
	end
	-- Another captain's island: offer peace (or keep it, in its last turn).
	if canOrder and owner > 0 and owner ~= me then
		local peace = Pacts.peaceBetween(board, me, owner)
		local ok, reason = Pacts.checkPeace(board, me, owner)
		local asked = false
		for _, o in MatchState.sent do
			if o.kind == "peace" and o.to == owner then
				asked = true
			end
		end
		table.insert(show, "Peace")
		peaceSeat = 0
		if asked then
			buttons.Peace.setText("Offer sent…")
		elseif ok then
			peaceSeat = owner
			buttons.Peace.setText(if peace then "Keep the peace" else "Offer peace")
		elseif peace then
			buttons.Peace.setText(`At peace · {peace.untilTurn - board.turn + 1} turns`)
			buttons.Peace.setColor(Style.LOCKED)
		else
			buttons.Peace.setText(`🔒 {reason or "Not now"}`)
			buttons.Peace.setColor(Style.LOCKED)
		end
	end
	-- Callout ▶: any island, any phase of a running match, for a seated captain.
	if me > 0 and MatchState.phase ~= "over" then
		table.insert(show, "Callout")
	end
	lastShow = show
	panelOpen = true
	showButtons(show)
end

local function phaseText(): string
	local seconds = math.ceil(MatchState.timeLeft())
	local clock = string.format("%d:%02d", seconds // 60, seconds % 60)
	if MatchState.phase == "orders" then
		local fog = if MatchState.fog then " · Fog" elseif MatchState.fogNext then " · Fog next turn" else ""
		return (if MatchState.mySeat > 0 then `Orders {clock}` else `Planning {clock}`) .. fog
	elseif MatchState.phase == "tide" then
		return "The tide turns"
	elseif MatchState.phase == "report" then
		return "Next turn soon"
	elseif MatchState.phase == "over" then
		return "Match over"
	end
	return ""
end

-- Places and sizes that depend on the screen (Ui/Layout): the PC arrangement from the mockup, or the phone one.
-- The banner and the hint stay between the captains list and the right column.
local function placePanelButton(key: string, b: Style.Button, w: number, h: number)
	b.frame.Size = UDim2.fromOffset(w, h)
	local icon = buttonIcons[key]
	local pad = b.face:FindFirstChild("Pad") :: UIPadding
	if icon then
		if COMPACT then -- the icon over the word
			local s = math.round(h * 0.46)
			icon.Size = UDim2.fromOffset(s, s)
			icon.AnchorPoint = Vector2.new(0.5, 0)
			icon.Position = UDim2.new(0.5, 0, 0, math.round(h * 0.08))
			pad.PaddingTop = UDim.new(0, math.round(h * 0.54))
			pad.PaddingBottom = UDim.new(0, math.round(h * 0.08))
			pad.PaddingLeft, pad.PaddingRight = UDim.new(0, px(6)), UDim.new(0, px(6))
		else -- the icon left of the words
			local s = math.round(h * 0.7)
			icon.Size = UDim2.fromOffset(s, s)
			icon.AnchorPoint = Vector2.new(0, 0.5)
			icon.Position = UDim2.new(0, px(12), 0.5, 0)
			pad.PaddingLeft = UDim.new(0, px(12) + s + px(6))
			pad.PaddingRight = UDim.new(0, px(10))
			pad.PaddingTop, pad.PaddingBottom = UDim.new(0, px(6)), UDim.new(0, px(8))
		end
		icon.ZIndex = 2
	else
		pad.PaddingLeft, pad.PaddingRight = UDim.new(0, px(10)), UDim.new(0, px(10))
		pad.PaddingTop, pad.PaddingBottom = UDim.new(0, px(6)), UDim.new(0, px(8))
	end
	maxText(b.face, if COMPACT then px(18) else 24)
end

function fit()
	COMPACT = Layout.compact()
	K = Layout.k()
	local width, height = Layout.width(), Layout.height()
	local inMatch = MatchState.inMatch()
	local count = math.max(#MatchState.standings, if inMatch then 1 else 6)
	local listH = px(24 + count * ROW)
	local listW = px(243)

	-- the clock
	top.Size = UDim2.fromOffset(px(266), px(96))
	if COMPACT then
		local left, right = 10 + listW, width - 10 - px(404)
		top.AnchorPoint = Vector2.new(0.5, 0)
		top.Position = UDim2.fromOffset(math.round((left + right) / 2), 8)
	else
		top.AnchorPoint = Vector2.zero
		top.Position = UDim2.fromOffset(10, 8)
	end
	turnLabel.Position = UDim2.fromOffset(px(12), px(10))
	turnLabel.Size = UDim2.new(1, -px(24), 0, px(36))
	maxText(turnLabel, px(36))
	phaseLabel.Position = UDim2.fromOffset(px(12), px(50))
	phaseLabel.Size = UDim2.new(1, -px(24), 0, px(30))
	maxText(phaseLabel, px(28))

	-- the coin plate: coin | islands | (Rules, Ui/RulesCard)
	mine.Size = UDim2.fromOffset(px(404), px(61))
	coinIcon.Size = UDim2.fromOffset(px(42), px(42))
	coinIcon.Position = UDim2.fromOffset(px(14), px(9))
	coinLabel.Position = UDim2.fromOffset(px(62), px(12))
	coinLabel.Size = UDim2.fromOffset(px(76), px(36))
	maxText(coinLabel, px(34))
	mineDividers[1].Size = UDim2.fromOffset(2, px(36))
	mineDividers[1].Position = UDim2.fromOffset(px(140), px(12))
	islandIcon.Size = UDim2.fromOffset(px(50), px(50))
	islandIcon.Position = UDim2.fromOffset(px(150), px(5))
	islandsLabel.Position = UDim2.fromOffset(px(204), px(12))
	islandsLabel.Size = UDim2.fromOffset(px(86), px(36))
	maxText(islandsLabel, px(34))
	mineDividers[2].Size = UDim2.fromOffset(2, px(36))
	mineDividers[2].Position = UDim2.fromOffset(px(294), px(12))

	-- the captains (rows are rebuilt in refreshCaptains)
	captains.Size = UDim2.fromOffset(listW, listH)
	captains.Position = UDim2.fromOffset(10, if COMPACT then 8 else 8 + px(96) + 8)
	captainsPad.PaddingTop, captainsPad.PaddingBottom = UDim.new(0, px(12)), UDim.new(0, px(12))
	captainsPad.PaddingLeft, captainsPad.PaddingRight = UDim.new(0, px(12)), UDim.new(0, px(12))
	local s = if slim() then SLIM_SCALE else 1
	for _, frame in { top, mine, captains } do
		setScale(frame, s)
	end
	local listBottom = captains.Position.Y.Offset + listH * s

	-- Ready (and Set Sail)
	local readyW, readyH = if COMPACT then px(311) else 326, if COMPACT then px(108) else 113
	readyButton.frame.Size = UDim2.fromOffset(readyW, readyH)
	readyButton.face.TextSize = math.round(readyH * 0.65)
	sailButton.frame.Size = UDim2.fromOffset(px(300), px(96))
	sailButton.face.TextSize = px(44)

	-- the island panel: as wide as 4 buttons; bottom middle, clear of Ready and (on a phone) of the captains list
	local bw, bh = if COMPACT then px(122) else 171, if COMPACT then px(97) else 58
	local gap = if COMPACT then px(8) else 12
	local pw = 4 * bw + 3 * gap + 2 * (if COMPACT then px(14) else 30)
	local titleH = if COMPACT then px(24) else 30
	local hintH = if COMPACT then px(17) else 20
	local ph = px(6) + titleH + hintH + px(6) + bh + px(12)
	panel.Size = UDim2.fromOffset(pw, ph)
	local panelTop = height - 10 - ph
	local minX = if listBottom > panelTop - 8 then 10 + listW + 10 else 10
	local maxX = width - 10 - readyW - 12 - pw
	local x = math.clamp(math.round(width / 2 - pw / 2), minX, math.max(minX, maxX))
	panel.AnchorPoint = Vector2.new(0, 1)
	panel.Position = UDim2.new(0, x, 1, -10)
	panelTitle.Position = UDim2.fromOffset(px(16), px(6))
	panelTitle.Size = UDim2.new(1, -px(32), 0, titleH)
	maxText(panelTitle, if COMPACT then px(23) else 32)
	panelHint.Position = UDim2.fromOffset(px(16), px(6) + titleH)
	panelHint.Size = UDim2.new(1, -px(32), 0, hintH)
	maxText(panelHint, if COMPACT then px(14) else 15)
	buttonRow.Position = UDim2.fromOffset(0, px(6) + titleH + hintH + px(6))
	buttonRow.Size = UDim2.new(1, 0, 0, bh)
	local rowLayout = buttonRow:FindFirstChild("RowLayout") :: UIListLayout
	rowLayout.Padding = UDim.new(0, gap)
	for key, b in buttons do
		placePanelButton(key, b, bw, bh)
	end

	banner.Size = UDim2.fromOffset(if inMatch then Layout.middle(640) else math.clamp(width - 40, 240, 640), 72)
	hint.Size = UDim2.fromOffset(Layout.middle(560), 26)
	local toastsTop = 8 + px(61) * s + 12
	toasts.Position = UDim2.new(1, -10, 0, toastsTop)
	if slim() then
		-- never under Ready (at 667 x 315 they overlapped, measured 29 Nov): as tall as the room above it
		local room = height - 10 - readyH - 8 - toastsTop
		toasts.Size = UDim2.fromOffset(260, math.max(40, math.min(170, room)))
		toasts.ClipsDescendants = true
	else
		toasts.Size = UDim2.fromOffset(260, 170)
		toasts.ClipsDescendants = false
	end
end

local function refreshAll()
	local board = MatchState.board
	local inMatch = MatchState.inMatch()
	fit()
	top.Visible = inMatch
	captains.Visible = inMatch
	if captainsToggle and not inMatch then
		captainsToggle.Visible = false
	end
	sailButton.frame.Visible = MatchState.phase == "lobby" or MatchState.phase == "over"
	sailButton.setText(if MatchState.phase == "over" then "Sail again" else "Set Sail")
	mine.Visible = inMatch and MatchState.mySeat > 0
	readyButton.frame.Visible = MatchState.phase == "orders" and MatchState.mySeat > 0
	if not inMatch or not board then
		panel.Visible = false
		hint.Visible = false
		banner.Text = if MatchState.phase == "lobby" then Strings.LOBBY else ""
		return
	end
	turnLabel.Text = `Turn {board.turn} / {Balance.MAX_TURNS}`
	if MatchState.mySeat > 0 then
		local seat = MatchState.mySeat
		local left = Orders.coinLeft()
		local reserved = board.coin[seat] - left
		-- coin left to spend, and what this turn's orders set aside in small tan writing
		coinLabel.Text = if reserved > 0
			then `{left} <font size="{px(16)}" color="#DCBD96">+{reserved} set</font>`
			else `{board.coin[seat]}`
		local breaks = Rules.breaksBy(board, seat)
		islandsLabel.Text = if breaks > 0
			then `{Rules.score(board, seat)} / {Balance.WIN_ISLANDS} <font size="{px(15)}" color="#E7A08C">-{breaks * Balance.BREAK_PENALTY}</font>`
			else `{Rules.islandCount(board, seat)} / {Balance.WIN_ISLANDS}`
		local me = MatchState.seats[seat]
		local ready = me and me.ready
		readyButton.setText(if ready then "Ready ✓" else "Ready")
		readyButton.setColor(if ready then Style.GREEN else Style.BRASS)
	end
	if MatchState.phase == "over" then
		local winner = board.winner
		local breaks = Rules.breaksBy(board, winner)
		local count = if breaks > 0
			then ` · {Rules.islandCount(board, winner)} islands - {breaks} broken = {Rules.score(board, winner)}`
			else ""
		banner.Text = (if winner == MatchState.mySeat then "You rule the bay" else `{ownerName(winner)} rules the bay`) .. count
		banner.TextColor3 = Seats.color(winner)
	else
		banner.Text = ""
	end
	refreshCaptains()
	refreshPanel()
end

-- The phone-first HUD (Ui/PhoneHud, on phones; switch Ui/PhoneFirst) draws its own: these plates step aside. The
-- panel's buttons still work out what applies (MatchHud.panelState); the offer and confirm cards are Ui/PactCards'.
local function stepAside()
	local away = PhoneFirst.active()
	if away then
		top.Visible = false
		mine.Visible = false
		captains.Visible = false
		panel.Visible = false
		readyButton.frame.Visible = false
		hint.Visible = false
		if captainsToggle then
			captainsToggle.Visible = false
		end
	end
	toasts.Visible = not away
end

function refresh()
	refreshAll()
	stepAside()
	for _, fn in refreshedListeners do
		task.spawn(fn)
	end
end

-- Short report lines after each Tide: what happened to me, and big news.
local function report(events: { Rules.Event })
	local me = MatchState.mySeat
	for _, e in events do
		if e.kind == "capture" and e.island then
			local name = (Map.get(e.island) :: Map.Island).name
			if e.seat == me then
				toast(`You took {name}`, Style.GREEN)
			elseif e.by == me then
				toast(`{ownerName(e.seat or 0)} took your {name}`, Seats.color(e.seat or 0))
			elseif (Map.get(e.island) :: Map.Island).kind ~= "reef" and (Map.get(e.island) :: Map.Island).kind ~= "cove" then
				toast(`{ownerName(e.seat or 0)} took {name}`, Seats.color(e.seat or 0))
			end
		elseif e.kind == "sunk" and e.seat == me then
			toast("One of your ships sank", Style.LOCKED)
		elseif e.kind == "pushed" and e.seat == me then
			toast("One of your ships was pushed back", Style.PARCHMENT)
		elseif e.kind == "bounce" and e.seat == me and e.to then
			-- why it failed: "Blocked at Gull Cove: 1 vs 2" (the fog hides the other side's strength)
			toast(Strings.blocked(e.amount, (e :: any).power, (Map.get(e.to) :: Map.Island).name, MatchState.fog), Style.PARCHMENT)
		elseif e.kind == "income" and e.seat == me then
			toast(`+{e.amount} coin`, Style.BRASS)
		elseif e.kind == "trade" and e.seat == me then
			toast(`+{e.amount} coin (trade with {ownerName(e.by or 0)})`, Style.BRASS)
		elseif e.kind == "broken" then
			local what = if e.what == "help" then "promise" else "peace"
			if e.by == me then
				toast(`{ownerName(e.seat or 0)} broke the {what} with you`, Color3.fromRGB(214, 120, 96))
			elseif e.seat == me then
				toast(`You broke the {what} with {ownerName(e.by or 0)}: -{Balance.BREAK_PENALTY}`, Color3.fromRGB(214, 120, 96))
			else
				toast(`{ownerName(e.seat or 0)} broke a {what}`, Style.PARCHMENT)
			end
		elseif e.kind == "kept" and e.by == me then
			toast(`{ownerName(e.seat or 0)} kept their word`, Style.GREEN)
		elseif e.kind == "expired" and (e.seat == me or e.by == me) then
			toast(`Peace with {ownerName(if e.seat == me then e.by or 0 else e.seat or 0)} ended`, Style.PARCHMENT)
		elseif e.kind == "razed" and e.by == me and e.island then
			toast(`Your fort at {(Map.get(e.island) :: Map.Island).name} burned`, Style.LOCKED)
		elseif e.kind == "fort" and e.seat == me and e.island then
			toast(`Fort built at {(Map.get(e.island) :: Map.Island).name}`, Style.GREEN)
		elseif e.kind == "blockade" and e.island then
			local name = (Map.get(e.island) :: Map.Island).name
			if e.by == me then
				toast(`{name} paid nothing and launched nothing`, Style.LOCKED)
			elseif e.seat == me then
				toast(`Your blockade of {name} held`, Style.GREEN)
			end
		end
	end
end

function MatchHud.init()
	build()
	MatchState.onChanged(function(phaseChanged)
		if phaseChanged and MatchState.phase == "tide" then
			task.delay(3, function()
				report(MatchState.events)
			end)
		end
		refresh()
	end)
	Orders.onChanged(refresh)
	Remotes.get("Notify").OnClientEvent:Connect(function(text: string)
		toast(text, Style.PARCHMENT)
	end)
	Remotes.get("CaptainLine").OnClientEvent:Connect(function(seat: number, key: string, args: { [string]: any })
		if not MatchState.inMatch() then
			return
		end
		-- Real names in the slots ("You broke their word" reads wrong).
		local function seatName(seat: number): string
			local info = MatchState.seats[seat]
			return if info then info.name else ownerName(seat)
		end
		local names: { [string]: string } = {}
		if type(args) == "table" then
			if type(args.to) == "number" then
				names.to = seatName(args.to)
			end
			if type(args.captain) == "number" then
				names.captain = seatName(args.captain)
			end
			if type(args.island) == "string" and Map.get(args.island) then
				names.island = (Map.get(args.island) :: Map.Island).name
			end
		end
		local text = Lines.fill(key, names)
		if text then
			toast(`{ownerName(seat)} (AI): {text}`, Seats.color(seat))
		end
	end)
	local last = 0
	RunService.Heartbeat:Connect(function()
		local now = os.clock()
		if now - last > 0.25 and MatchState.inMatch() then
			last = now
			phaseLabel.Text = phaseText()
		end
	end)
	refresh()
end

return MatchHud
