--!strict
-- The match HUD (docs/DESIGN.md 7), ranked: 1 the turn clock and Ready, 2 the selected island's orders,
-- 3 my coin and islands, 4 the captains, 5 messages. Lobby: one Set Sail button. Over: who won.
-- Phone: everything scales with the screen height (Ui/Layout), the middle stays free for the bay; the banner and the
-- hint narrow so they stay between the side columns. Console: in the TV safe area, 10% bigger (Ui/Layout).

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
local Style = require(script.Parent.Style)
local PactCards = require(script.Parent.PactCards)
local Callouts = require(script.Parent.Callouts)
local Pacts = require(ReplicatedStorage.Shared.Pacts)
local Lines = require(ReplicatedStorage.Shared.Config.Lines)
local Strings = require(script.Parent.Strings)
local Icons = require(script.Parent.Icons)
local Layout = require(script.Parent.Layout)

local MatchHud = {}

local gui: ScreenGui
local screen: Frame -- the layer's frame (Ui/Layout): the whole screen, or a console's TV safe area
local top: Frame
local turnLabel: TextLabel
local phaseLabel: TextLabel
local coinLabel: TextLabel
local islandsLabel: TextLabel
local captains: Frame
local panel: Frame
local panelTitle: TextLabel
local panelInfo: TextLabel
local panelHint: TextLabel
local buttons: { [string]: Style.Button } = {} -- the island panel's buttons; at most 4 show at once
local peaceSeat = 0 -- the captain the Offer peace button is for
local helpSeat = 0 -- the captain the Ask for help button asks
local page = 1 -- the panel row's page when more than 4 buttons apply (More ▶ / ◀ Back)
local pageIsland: string? = nil -- the island the page belongs to (a new tap starts on page 1)
-- The panel buttons that carry a drawn icon (Ui/Icons) left of their text.
local BUTTON_ICON: { [string]: string } = { AskHelp = "anchor", Blockade = "chain", Fort = "tower", Peace = "knot" }
local buttonRow: Frame
local refresh: () -> () -- defined below
local fit: () -> () -- defined below
local readyButton: Style.Button
local sailButton: Style.Button
local banner: TextLabel
local hint: TextLabel
local toasts: Frame

local function ownerName(seat: number): string
	if seat == 0 then
		return "Nobody"
	end
	local info = MatchState.seats[seat]
	local name = if info then info.name else `Seat {seat}`
	return if seat == MatchState.mySeat then "You" else name
end

local function toast(text: string, color: Color3?)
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

local function build()
	local player = Players.LocalPlayer
	gui = Instance.new("ScreenGui")
	gui.Name = "MatchHud"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = false
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling

	screen = Layout.attach(gui)

	-- 1. The turn clock (top middle).
	top = Style.plate("Clock", UDim2.fromOffset(300, 74), UDim2.new(0.5, 0, 0, 8), Vector2.new(0.5, 0))
	turnLabel = Style.label("Turn", "Turn 1 of 12", Style.BIG)
	turnLabel.TextXAlignment = Enum.TextXAlignment.Center
	turnLabel.Position = UDim2.fromOffset(0, 6)
	turnLabel.Parent = top
	phaseLabel = Style.label("Phase", "Give your orders  0:75", Style.MID, Style.BRASS)
	phaseLabel.TextXAlignment = Enum.TextXAlignment.Center
	phaseLabel.Position = UDim2.fromOffset(0, 42)
	phaseLabel.Parent = top
	top.Parent = screen

	-- 3. My coin and islands (top right).
	local mine = Style.plate("Mine", UDim2.fromOffset(170, 74), UDim2.new(1, -10, 0, 8), Vector2.new(1, 0))
	Style.pad(mine, 8)
	coinLabel = Style.label("Coin", "4 coin", Style.MID, Style.BRASS)
	coinLabel.Parent = mine
	islandsLabel = Style.label("Islands", "2 / 11 islands", Style.MID)
	islandsLabel.Position = UDim2.fromOffset(0, 28)
	islandsLabel.Parent = mine
	mine.Parent = screen

	-- 4. Captains (left).
	captains = Style.plate("Captains", UDim2.fromOffset(260, 16 + 6 * 28 + 5 * 4), UDim2.fromOffset(10, 8))
	Style.pad(captains, 8)
	local layout = Instance.new("UIListLayout")
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Padding = UDim.new(0, 4)
	layout.Parent = captains
	captains.Parent = screen

	-- 2. The selected island and its orders (bottom middle).
	panel = Style.plate("Island", UDim2.fromOffset(440, 150), UDim2.new(0.5, 0, 1, -12), Vector2.new(0.5, 1))
	Style.pad(panel, 10)
	panelTitle = Style.label("Title", "", Style.MID)
	panelTitle.Parent = panel
	panelInfo = Style.label("Info", "", Style.SMALL)
	panelInfo.Position = UDim2.fromOffset(0, 26)
	panelInfo.Parent = panel
	panelHint = Style.label("Hint", "", Style.SMALL, Style.BRASS)
	panelHint.Position = UDim2.fromOffset(0, 46)
	panelHint.Parent = panel
	local row = Instance.new("Frame")
	row.Name = "Buttons"
	row.BackgroundTransparency = 1
	row.Size = UDim2.new(1, 0, 0, 64)
	row.Position = UDim2.new(0, 0, 1, -64)
	local rowLayout = Instance.new("UIListLayout")
	rowLayout.FillDirection = Enum.FillDirection.Horizontal
	rowLayout.Padding = UDim.new(0, 8)
	rowLayout.SortOrder = Enum.SortOrder.LayoutOrder
	rowLayout.Parent = row
	row.Parent = panel
	buttonRow = row
	-- 64 px tall (46 pt on a phone). Order on the row = LayoutOrder.
	local specs: { { any } } = { -- name, text, width, action
		{ "Hold", "Hold", 86, Orders.hold },
		{ "Support", "Support", 104, Orders.startSupport },
		{ "AskHelp", "Ask for help", 120, function()
			if helpSeat > 0 then
				Orders.askHelp(helpSeat)
			end
		end },
		{ "Blockade", "Blockade", 112, Orders.startBlockade },
		{ "Launch", `Launch  {Balance.SHIP_COST}`, 112, Orders.toggleBuild },
		{ "Fort", "Fort", 104, Orders.toggleFort },
		{ "Peace", "Offer peace", 150, function()
			if peaceSeat > 0 then
				Orders.offerPeace(peaceSeat)
			end
		end },
		{ "Callout", "Callout ▶", 120, function()
			Callouts.open(Orders.selected)
		end },
		{ "More", "More ▶", 96, function()
			page = 2
			refresh()
		end },
		{ "Back", "◀ Back", 96, function()
			page = 1
			refresh()
		end },
	}
	for i, spec in specs do
		local b = Style.button(spec[1], spec[2], UDim2.fromOffset(spec[3], 64), Style.PARCHMENT)
		b.frame.LayoutOrder = if spec[1] == "Back" then 0 else i -- Back first on page 2, More last on page 1
		b.frame.Visible = false
		b.face.TextWrapped = true
		local kind = BUTTON_ICON[spec[1]]
		if kind then
			-- the drawn icon on the left; the text keeps the rest and shrinks only when it must
			local pad = Instance.new("UIPadding")
			pad.PaddingLeft = UDim.new(0, 30)
			pad.PaddingRight = UDim.new(0, 4)
			pad.Parent = b.face
			local icon = Icons.make(kind, 24)
			icon.AnchorPoint = Vector2.new(0, 0.5)
			icon.Position = UDim2.new(0, -26, 0.5, 0)
			icon.Parent = b.face
			b.face.TextScaled = true
			local fit = Instance.new("UITextSizeConstraint")
			fit.MaxTextSize = Style.MID
			fit.Parent = b.face
		end
		b.face.Activated:Connect(spec[4])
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

	-- 1. Ready (bottom right, near the right thumb).
	readyButton = Style.button("Ready", "Ready", UDim2.fromOffset(150, 64), Style.BRASS)
	readyButton.frame.AnchorPoint = Vector2.new(1, 1)
	readyButton.frame.Position = UDim2.new(1, -14, 1, -14)
	readyButton.face.TextSize = Style.BIG
	readyButton.face.Activated:Connect(MatchHud.pressReady)
	readyButton.frame.Parent = screen

	-- Lobby: Set Sail.
	sailButton = Style.button("SetSail", "Set Sail", UDim2.fromOffset(240, 72), Style.BRASS)
	sailButton.frame.AnchorPoint = Vector2.new(0.5, 1)
	sailButton.frame.Position = UDim2.new(0.5, 0, 1, -40)
	sailButton.face.TextSize = Style.BIG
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
	-- Beside the offer card (its right edge is x 643 of 926 at 667 x 315), under the coin plate, clear of the panel.
	toasts.Position = UDim2.new(1, -10, 0, 90)
	toasts.Size = UDim2.fromOffset(260, 170)
	local toastLayout = Instance.new("UIListLayout")
	toastLayout.SortOrder = Enum.SortOrder.LayoutOrder
	toastLayout.Parent = toasts
	toasts.Parent = screen

	Layout.onChanged(function()
		fit()
	end)
	PactCards.init(screen)
	Callouts.init(screen, toast)
	gui.Parent = player:WaitForChild("PlayerGui")
end

-- A drawn icon (Ui/Icons) with a short number beside it: the gold knot of peace with the turns left, the broken
-- chain of an Oathbreaker with its "-1", the anchor of help this turn (no number). Returns the width it took.
local ICON = 24
local function iconBadge(parent: Instance, name: string, kind: string, text: string, color: Color3, x: number): number
	local width = if text ~= "" then ICON + 16 else ICON
	local holder = Instance.new("Frame")
	holder.Name = name
	holder.BackgroundTransparency = 1
	holder.Size = UDim2.fromOffset(width, ICON)
	holder.Position = UDim2.new(1, x - width, 0, 2)
	local icon = Icons.make(kind, ICON)
	icon.Parent = holder
	if text ~= "" then
		local n = Style.label("Count", text, 13, color)
		n.TextXAlignment = Enum.TextXAlignment.Left
		n.TextStrokeColor3 = Style.INK
		n.TextStrokeTransparency = 0.2
		n.Position = UDim2.fromOffset(ICON + 1, 3)
		n.Size = UDim2.fromOffset(16, 20)
		n.Parent = holder
	end
	holder.Parent = parent
	return width + 4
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
	for rank, seat in MatchState.standings do
		local info = MatchState.seats[seat]
		local row = Instance.new("Frame")
		row.Name = `Seat{seat}`
		row.LayoutOrder = rank
		row.BackgroundTransparency = 1
		row.Size = UDim2.new(1, 0, 0, 28)
		local swatch = Instance.new("Frame")
		swatch.Size = UDim2.fromOffset(16, 16)
		swatch.Position = UDim2.fromOffset(0, 6)
		swatch.BackgroundColor3 = Seats.color(seat)
		swatch.BorderSizePixel = 0
		Style.corner(swatch, 3)
		Style.stroke(swatch, Style.INK, 1)
		swatch.Parent = row
		local isMe = seat == me
		local label = if isMe then "You" else (info and info.name or "?")
		if info and info.kind == "bot" and not isMe then
			label ..= " · AI"
		end
		local name = Style.label("Name", label, Style.SMALL, if isMe then Style.BRASS else Style.PARCHMENT)
		name.FontFace = if isMe then Style.FONT else Style.FONT_REGULAR
		name.Position = UDim2.fromOffset(24, 3)
		name.Size = UDim2.new(1, -86, 0, 22) -- shortened below for each badge
		name.TextTruncate = Enum.TextTruncate.AtEnd
		name.Parent = row
		-- Icons sit left of the score, from the right; the name gets whatever is left.
		local right = -62
		-- Peace with me: a gold knot with the turns left (this one counts too).
		local peace = if me > 0 and not isMe then Pacts.peaceBetween(board, me, seat) else nil
		if peace then
			right -= iconBadge(row, "Peace", "knot", `{peace.untilTurn - board.turn + 1}`, Style.BRASS, right)
		end
		-- Helping each other this turn: an anchor.
		if me > 0 and not isMe and helpWith(board, me, seat) then
			right -= iconBadge(row, "Help", "anchor", "", Style.PARCHMENT, right)
		end
		-- Oathbreaker: a broken chain with the score it cost.
		local breaks = Rules.breaksBy(board, seat)
		if breaks > 0 then
			right -= iconBadge(row, "Oath", "broken", `-{breaks * Balance.BREAK_PENALTY}`, Color3.fromRGB(231, 160, 140), right)
		end
		name.Size = UDim2.new(1, right - 26, 0, 22)
		local stat = Style.label("Score", `{Rules.score(board, seat)}`, Style.MID)
		stat.TextXAlignment = Enum.TextXAlignment.Right
		stat.Position = UDim2.new(1, -60, 0, 1)
		stat.Size = UDim2.fromOffset(34, 24)
		stat.Parent = row
		if MatchState.phase == "orders" and info and info.kind == "human" then
			local ready = Style.label("Ready", if info.ready then "✓" else "…", Style.MID, if info.ready then Style.GREEN else Style.LOCKED)
			ready.TextXAlignment = Enum.TextXAlignment.Right
			ready.Position = UDim2.new(1, -22, 0, 1)
			ready.Size = UDim2.fromOffset(20, 24)
			ready.Parent = row
		end
		row.Parent = captains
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
		buttonRow.Position = UDim2.new(0, if page == 2 then 40 else -40, 1, -64)
		TweenService:Create(buttonRow, TweenInfo.new(0.15, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
			Position = UDim2.new(0, 0, 1, -64),
		}):Play()
	end
end

local function refreshPanel()
	local board = MatchState.board
	local island = Orders.selected
	if not board or not island or PactCards.isConfirming() then
		panel.Visible = false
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
	panelTitle.Text = if owner > 0 and owner ~= me then `{info.name} · {ownerName(owner)}` else info.name
	panelTitle.TextColor3 = if owner > 0 then Seats.color(owner) else Style.PARCHMENT
	local kindName = ({ home = "Home harbor", great = "Great port", cove = "Cove", reef = "Reef" } :: any)[info.kind]
	panelInfo.Text = `{kindName}{fort} · {ownerName(owner)} · pays {pays} coin a turn`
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
	local left = Orders.coinLeft()
	if Orders.canBuildHere() then
		table.insert(show, "Launch")
		local planned = table.find(MatchState.builds, island) ~= nil
		buttons.Launch.setText(if planned then "Launching ✓" else `Launch  {Balance.SHIP_COST}`)
		buttons.Launch.setColor(if planned then Style.GREEN elseif left >= Balance.SHIP_COST then Style.PARCHMENT else Style.LOCKED)
	end
	if Orders.canFortHere() then
		table.insert(show, "Fort")
		local planned = table.find(MatchState.forts, island) ~= nil
		local price = Orders.fortPrice()
		buttons.Fort.setText(if planned then "Fort ✓" else `Fort  {price}`)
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
	showButtons(show)
end

local function phaseText(): string
	local seconds = math.ceil(MatchState.timeLeft())
	local clock = string.format("%d:%02d", seconds // 60, seconds % 60)
	if MatchState.phase == "orders" then
		local fog = if MatchState.fog then " · Fog" elseif MatchState.fogNext then " · Fog next turn" else ""
		return (if MatchState.mySeat > 0 then `Give your orders  {clock}` else `Captains are planning  {clock}`) .. fog
	elseif MatchState.phase == "tide" then
		return "The tide turns"
	elseif MatchState.phase == "report" then
		return "Next turn soon"
	elseif MatchState.phase == "over" then
		return "Match over"
	end
	return ""
end

-- Widths that depend on the screen: in a match the banner and the hint stay between the captains list and the right
-- column (a phone has room for ~420 of their 640 / 560); in the lobby the banner may use the width.
function fit()
	local inMatch = MatchState.inMatch()
	banner.Size = UDim2.fromOffset(if inMatch then Layout.middle(640) else math.clamp(Layout.width() - 40, 240, 640), 72)
	hint.Size = UDim2.fromOffset(Layout.middle(560), 26)
end

function refresh()
	local board = MatchState.board
	local inMatch = MatchState.inMatch()
	fit()
	top.Visible = inMatch
	captains.Visible = inMatch
	sailButton.frame.Visible = MatchState.phase == "lobby" or MatchState.phase == "over"
	sailButton.setText(if MatchState.phase == "over" then "Sail again" else "Set Sail")
	local mine = screen:FindFirstChild("Mine") :: Frame
	mine.Visible = inMatch and MatchState.mySeat > 0
	readyButton.frame.Visible = MatchState.phase == "orders" and MatchState.mySeat > 0
	if not inMatch or not board then
		panel.Visible = false
		hint.Visible = false
		banner.Text = if MatchState.phase == "lobby" then Strings.LOBBY else ""
		return
	end
	turnLabel.Text = `Turn {board.turn} of {Balance.MAX_TURNS}`
	if MatchState.mySeat > 0 then
		local seat = MatchState.mySeat
		local left = Orders.coinLeft()
		local reserved = board.coin[seat] - left
		coinLabel.Text = if reserved > 0 then `{left} coin (+{reserved} set aside)` else `{board.coin[seat]} coin`
		local breaks = Rules.breaksBy(board, seat)
		islandsLabel.Text = if breaks > 0
			then `Score {Rules.score(board, seat)}/{Balance.WIN_ISLANDS} · {Rules.islandCount(board, seat)} -{breaks * Balance.BREAK_PENALTY}`
			else `{Rules.islandCount(board, seat)} / {Balance.WIN_ISLANDS} islands`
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
