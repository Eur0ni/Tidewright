--!strict
-- The match HUD (docs/DESIGN.md 7), ranked: 1 the turn clock and Ready, 2 the selected island's orders,
-- 3 my coin and islands, 4 the captains, 5 messages. Lobby: one Set Sail button. Over: who won.
-- Phone: everything scales with the screen height, the middle stays free for the bay.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local Seats = require(ReplicatedStorage.Shared.Config.Seats)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local MatchState = require(script.Parent.Parent.Match.MatchState)
local Orders = require(script.Parent.Parent.Match.Orders)
local Style = require(script.Parent.Style)

local MatchHud = {}

local gui: ScreenGui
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
local holdButton: Style.Button
local supportButton: Style.Button
local buildButton: Style.Button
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
	l.Size = UDim2.new(1, 0, 0, 22)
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
	if #labels > 5 then
		table.sort(labels, function(a, b)
			return a.LayoutOrder > b.LayoutOrder
		end)
		labels[1]:Destroy()
	end
end
MatchHud.toast = toast

local function build()
	local player = Players.LocalPlayer
	gui = Instance.new("ScreenGui")
	gui.Name = "MatchHud"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = false
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling

	local scale = Instance.new("UIScale")
	scale.Parent = gui
	local function rescale()
		local h = Workspace.CurrentCamera.ViewportSize.Y
		scale.Scale = math.clamp(h / 760, 0.72, 1.25)
	end
	rescale()
	Workspace.CurrentCamera:GetPropertyChangedSignal("ViewportSize"):Connect(rescale)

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
	top.Parent = gui

	-- 3. My coin and islands (top right).
	local mine = Style.plate("Mine", UDim2.fromOffset(170, 74), UDim2.new(1, -10, 0, 8), Vector2.new(1, 0))
	Style.pad(mine, 8)
	coinLabel = Style.label("Coin", "4 coin", Style.MID, Style.BRASS)
	coinLabel.Parent = mine
	islandsLabel = Style.label("Islands", "2 / 11 islands", Style.MID)
	islandsLabel.Position = UDim2.fromOffset(0, 28)
	islandsLabel.Parent = mine
	mine.Parent = gui

	-- 4. Captains (left).
	captains = Style.plate("Captains", UDim2.fromOffset(210, 16 + 6 * 28 + 5 * 4), UDim2.fromOffset(10, 8))
	Style.pad(captains, 8)
	local layout = Instance.new("UIListLayout")
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Padding = UDim.new(0, 4)
	layout.Parent = captains
	captains.Parent = gui

	-- 2. The selected island and its orders (bottom middle).
	panel = Style.plate("Island", UDim2.fromOffset(420, 132), UDim2.new(0.5, 0, 1, -12), Vector2.new(0.5, 1))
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
	row.Size = UDim2.new(1, 0, 0, 46)
	row.Position = UDim2.new(0, 0, 1, -46)
	local rowLayout = Instance.new("UIListLayout")
	rowLayout.FillDirection = Enum.FillDirection.Horizontal
	rowLayout.Padding = UDim.new(0, 10)
	rowLayout.Parent = row
	row.Parent = panel
	holdButton = Style.button("Hold", "Hold", UDim2.fromOffset(110, 46), Style.PARCHMENT)
	holdButton.face.Activated:Connect(Orders.hold)
	holdButton.frame.Parent = row
	supportButton = Style.button("Support", "Support", UDim2.fromOffset(120, 46), Style.PARCHMENT)
	supportButton.face.Activated:Connect(Orders.startSupport)
	supportButton.frame.Parent = row
	buildButton = Style.button("Launch", `Launch ship  {Balance.SHIP_COST}`, UDim2.fromOffset(160, 46), Style.PARCHMENT)
	buildButton.face.Activated:Connect(Orders.toggleBuild)
	buildButton.frame.Parent = row
	panel.Parent = gui

	hint = Style.label("Hint", "Tap one of your ships, then an island next to it", Style.MID)
	hint.TextXAlignment = Enum.TextXAlignment.Center
	hint.AnchorPoint = Vector2.new(0.5, 1)
	hint.Position = UDim2.new(0.5, 0, 1, -20)
	hint.Size = UDim2.fromOffset(560, 26)
	hint.TextStrokeTransparency = 0
	hint.TextStrokeColor3 = Style.INK
	hint.Parent = gui

	-- 1. Ready (bottom right, near the right thumb).
	readyButton = Style.button("Ready", "Ready", UDim2.fromOffset(150, 64), Style.BRASS)
	readyButton.frame.AnchorPoint = Vector2.new(1, 1)
	readyButton.frame.Position = UDim2.new(1, -14, 1, -14)
	readyButton.face.TextSize = Style.BIG
	readyButton.face.Activated:Connect(function()
		local me = MatchState.seats[MatchState.mySeat]
		Remotes.get("Ready"):FireServer(not (me and me.ready))
	end)
	readyButton.frame.Parent = gui

	-- Lobby: Set Sail.
	sailButton = Style.button("SetSail", "Set Sail", UDim2.fromOffset(240, 72), Style.BRASS)
	sailButton.frame.AnchorPoint = Vector2.new(0.5, 1)
	sailButton.frame.Position = UDim2.new(0.5, 0, 1, -40)
	sailButton.face.TextSize = Style.BIG
	sailButton.face.Activated:Connect(function()
		Remotes.get("SetSail"):FireServer()
	end)
	sailButton.frame.Parent = gui

	banner = Style.label("Banner", "", Style.BIG)
	banner.TextXAlignment = Enum.TextXAlignment.Center
	banner.AnchorPoint = Vector2.new(0.5, 0)
	banner.Position = UDim2.new(0.5, 0, 0, 92)
	banner.Size = UDim2.fromOffset(600, 40)
	banner.TextStrokeTransparency = 0
	banner.TextStrokeColor3 = Style.INK
	banner.Parent = gui

	toasts = Instance.new("Frame")
	toasts.Name = "Toasts"
	toasts.BackgroundTransparency = 1
	toasts.AnchorPoint = Vector2.new(1, 0)
	toasts.Position = UDim2.new(1, -10, 0, 90)
	toasts.Size = UDim2.fromOffset(320, 140)
	local toastLayout = Instance.new("UIListLayout")
	toastLayout.SortOrder = Enum.SortOrder.LayoutOrder
	toastLayout.Parent = toasts
	toasts.Parent = gui

	gui.Parent = player:WaitForChild("PlayerGui")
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
	local order = Rules.standings(board)
	for rank, seat in order do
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
		local isMe = seat == MatchState.mySeat
		local name = Style.label("Name", (if isMe then "You" else (info and info.name or "?")), Style.SMALL, if isMe then Style.BRASS else Style.PARCHMENT)
		name.FontFace = if isMe then Style.FONT else Style.FONT_REGULAR
		name.Position = UDim2.fromOffset(24, 3)
		name.Size = UDim2.new(1, -90, 0, 22)
		name.TextTruncate = Enum.TextTruncate.AtEnd
		name.Parent = row
		local stat = Style.label("Islands", `{Rules.islandCount(board, seat)}`, Style.MID)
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

local function refreshPanel()
	local board = MatchState.board
	local island = Orders.selected
	if not board or not island then
		panel.Visible = false
		hint.Visible = MatchState.phase == "orders" and MatchState.mySeat > 0
		return
	end
	panel.Visible = true
	hint.Visible = false
	local info = Map.get(island) :: Map.Island
	local owner = board.owners[island]
	local pays = (Balance.INCOME :: any)[info.kind]
	panelTitle.Text = info.name
	panelTitle.TextColor3 = if owner > 0 then Seats.color(owner) else Style.PARCHMENT
	local kindName = ({ home = "Home harbor", great = "Great port", cove = "Cove", reef = "Reef" } :: any)[info.kind]
	panelInfo.Text = `{kindName} · {ownerName(owner)} · pays {pays} coin a turn`
	local ship = Orders.selectedShip()
	local canOrder = Orders.canOrder()
	holdButton.frame.Visible = ship ~= nil and canOrder
	supportButton.frame.Visible = ship ~= nil and canOrder
	if ship and canOrder then
		local order = MatchState.orders[ship.id]
		if Orders.supportMode then
			panelHint.Text = "Tap the ship to help (yours or another captain's)."
		elseif order and order.kind == "move" and order.to then
			panelHint.Text = `Sailing to {(Map.get(order.to) :: Map.Island).name}. Tap another island to change.`
		elseif order and order.kind == "support" then
			panelHint.Text = "Supporting. Tap an island to sail instead."
		else
			panelHint.Text = "Tap a glowing neighbour to sail there."
		end
		supportButton.setColor(if Orders.supportMode then Style.GREEN else Style.PARCHMENT)
		holdButton.setColor(if order and order.kind == "hold" then Style.GREEN else Style.PARCHMENT)
	else
		local there = Rules.shipAt(board, island)
		panelHint.Text = if there then `{ownerName(there.owner)}'s ship is here.` else ""
	end
	local canBuild = Orders.canBuildHere()
	buildButton.frame.Visible = canBuild
	if canBuild then
		local planned = table.find(MatchState.builds, island) ~= nil
		local affordable = board.coin[MatchState.mySeat] >= Balance.SHIP_COST * (#MatchState.builds + 1)
		buildButton.setText(if planned then "Launching ✓" else `Launch ship  {Balance.SHIP_COST}`)
		buildButton.setColor(if planned then Style.GREEN elseif affordable then Style.PARCHMENT else Style.LOCKED)
	end
end

local function phaseText(): string
	local seconds = math.ceil(MatchState.timeLeft())
	local clock = string.format("%d:%02d", seconds // 60, seconds % 60)
	if MatchState.phase == "orders" then
		return if MatchState.mySeat > 0 then `Give your orders  {clock}` else `Captains are planning  {clock}`
	elseif MatchState.phase == "tide" then
		return "The tide turns"
	elseif MatchState.phase == "report" then
		return "Next turn soon"
	elseif MatchState.phase == "over" then
		return "Match over"
	end
	return ""
end

local function refresh()
	local board = MatchState.board
	local inMatch = MatchState.inMatch()
	top.Visible = inMatch
	captains.Visible = inMatch
	sailButton.frame.Visible = MatchState.phase == "lobby" or MatchState.phase == "over"
	sailButton.setText(if MatchState.phase == "over" then "Sail again" else "Set Sail")
	local mine = gui:FindFirstChild("Mine") :: Frame
	mine.Visible = inMatch and MatchState.mySeat > 0
	readyButton.frame.Visible = MatchState.phase == "orders" and MatchState.mySeat > 0
	if not inMatch or not board then
		panel.Visible = false
		hint.Visible = false
		banner.Text = if MatchState.phase == "lobby" then "The harbor is quiet. Set sail when you're ready." else ""
		return
	end
	turnLabel.Text = `Turn {board.turn} of {Balance.MAX_TURNS}`
	if MatchState.mySeat > 0 then
		local seat = MatchState.mySeat
		local reserved = Balance.SHIP_COST * #MatchState.builds
		coinLabel.Text = if reserved > 0 then `{board.coin[seat] - reserved} coin (+{reserved} set aside)` else `{board.coin[seat]} coin`
		islandsLabel.Text = `{Rules.islandCount(board, seat)} / {Balance.WIN_ISLANDS} islands`
		local me = MatchState.seats[seat]
		local ready = me and me.ready
		readyButton.setText(if ready then "Ready ✓" else "Ready")
		readyButton.setColor(if ready then Style.GREEN else Style.BRASS)
	end
	if MatchState.phase == "over" then
		local winner = board.winner
		banner.Text = if winner == MatchState.mySeat then "You rule the bay!" else `{ownerName(winner)} rules the bay`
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
			toast(`Blocked at {(Map.get(e.to) :: Map.Island).name}`, Style.PARCHMENT)
		elseif e.kind == "income" and e.seat == me then
			toast(`+{e.amount} coin`, Style.BRASS)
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
