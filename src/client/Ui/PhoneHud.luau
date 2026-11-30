--!strict
-- The phone-first match HUD, Layout B "the Ship's Log" (prototypes/phone-first-hud): the approved phone design
-- direction, off for players until approved for them; switch: Ui/PhoneFirst (Studio: DevPhoneFirst = "on").
-- Made for a phone held sideways in two hands. The bay is round, so the sea left and right of it is free:
--   right hand, the Ship's Log: turn and clock, coin and islands; the chosen island's orders in two columns of
--     thumb-sized buttons; Ready at the bottom (the biggest, brightest thing on the screen).
--   left hand, diplomacy (bottom left): Captains (opens the captains' ledger), Pacts (the wax seal; an offer opens as a
--     parchment card above it), Rules.
--   top middle: teaching (Ui/Coach, Ui/Tips) and the short report lines.
-- Nothing covers the bay's middle and no two cards share a place. Screen points, no UIScale: primary buttons are at least
-- 44 x 44. Every action is the PC HUD's own call (Ui/MatchHud panel buttons and Ready, Ui/PactCards answers, the Rules
-- card), so no rule changes. The PC HUD steps aside while this one is active (MatchHud.stepAside).
-- Opening animations (proposed in words, prototypes/phone-first-hud/README.md): the orders unfold downward from under the
-- log's header like a page turning down; the offer card slides in from the left edge with the paper rustle; the captains'
-- ledger rises from the bottom-left buttons; the seal button gives one small bounce when a new offer arrives.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local TweenService = game:GetService("TweenService")
local GuiService = game:GetService("GuiService")
local Workspace = game:GetService("Workspace")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Pacts = require(ReplicatedStorage.Shared.Pacts)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local Seats = require(ReplicatedStorage.Shared.Config.Seats)
local SoundLevels = require(ReplicatedStorage.Shared.SoundLevels)
local MatchState = require(script.Parent.Parent.Match.MatchState)
local Orders = require(script.Parent.Parent.Match.Orders)
local StrategyCamera = require(script.Parent.Parent.Match.StrategyCamera)
local Style = require(script.Parent.Style)
local Skin = require(script.Parent.Skin)
local Icons = require(script.Parent.Icons)
local MatchHud = require(script.Parent.MatchHud)
local PactCards = require(script.Parent.PactCards)
local RulesCard = require(script.Parent.RulesCard)
local PhoneFirst = require(script.Parent.PhoneFirst)

local PhoneHud = {}

local M = 8 -- edge margin
local LOG_W = 150
local ROBLOX_W = 170 -- the top bar's left end: Roblox's own menu and chat buttons
local BUTTON_ICON: { [string]: string } = {
	Hold = "anchor",
	Support = "oars",
	AskHelp = "seal",
	Blockade = "chain",
	Launch = "ship",
	Fort = "tower",
	Peace = "knot",
}

local gui: ScreenGui
local root: Frame
local header: ImageLabel
local turnLabel: TextLabel
local clockLabel: TextLabel
local coinRow: Frame
local coinLabel: TextLabel
local islandsLabel: TextLabel
local ordersPlate: ImageLabel
local ordersTitle: TextLabel
local ordersHint: TextLabel
local slip: ImageLabel
local slipText: TextLabel
local ready: Style.Button
local captainsButton: Style.Button
local pactsButton: Style.Button
local pactsSeal: ImageLabel
local pactsCount: TextLabel
local rulesButton: Style.Button
local offerCard: ImageLabel
local offerSeal: ImageLabel
local offerTitle: TextLabel
local offerText: TextLabel
local offerMore: TextLabel
local agree: Style.Button
local no: Style.Button
local ledger: ImageLabel
local ledgerRows: Frame
local toasts: Frame
local ring: Frame
local ringScale: UIScale

local orderButtons: { [string]: Style.Button } = {}
local orderIcons: { [string]: GuiObject } = {}
local page = 1
local pageIsland: string? = nil
local ledgerOpen = false
local offerOpen = false
local seenOffer: number? = nil
local pointTarget: any = nil
local lastSelected: string? = nil
local unfoldUntil = 0 -- the orders plate's opening animation runs until then
local ordersFullH = 200 -- the orders plate's height when open (place())

local function short(): boolean
	return root.AbsoluteSize.Y < 340
end

-- Where the root's top-left is on the whole screen. Roblox measures AbsolutePosition from under its top bar, even for
-- this layer that ignores the bar; camera points (WorldToViewportPoint) and PhoneFirst.rects are whole-screen points.
local function origin(): Vector2
	return root.AbsolutePosition + Vector2.new(0, GuiService:GetGuiInset().Y)
end

local function label(name: string, text: string, size: number, color: Color3?, parent: Instance): TextLabel
	local l = Style.label(name, text, size, color)
	l.Parent = parent
	return l
end

local function fitText(l: TextLabel | TextButton, max: number, min: number?)
	l.TextScaled = true
	local c = l:FindFirstChildOfClass("UITextSizeConstraint") or Instance.new("UITextSizeConstraint")
	c.MaxTextSize = max
	c.MinTextSize = min or 9
	c.Parent = l
end

local function ownerName(seat: number): string
	if seat == MatchState.mySeat then
		return "You"
	end
	local info = MatchState.seats[seat]
	return if info then info.name else `Captain {seat}`
end

-- ---------------------------------------------------------------- toasts (top middle, never under a control)
local function toast(text: string, color: Color3?)
	local l = Style.label("Toast", text, 13, color)
	l.Size = UDim2.new(1, 0, 0, 0)
	l.AutomaticSize = Enum.AutomaticSize.Y
	l.TextWrapped = true
	l.TextXAlignment = Enum.TextXAlignment.Center
	l.TextStrokeTransparency = 0.1
	l.TextStrokeColor3 = Style.INK
	l.LayoutOrder = -math.floor(os.clock() * 1000)
	l.Active = false
	l.Parent = toasts
	local lines = {}
	for _, c in toasts:GetChildren() do
		if c:IsA("TextLabel") then
			table.insert(lines, c)
		end
	end
	if #lines > 3 then
		table.sort(lines, function(a, b)
			return a.LayoutOrder > b.LayoutOrder
		end)
		lines[1]:Destroy()
	end
	task.delay(5, function()
		if l.Parent then
			local t = TweenService:Create(l, TweenInfo.new(0.4), { TextTransparency = 1, TextStrokeTransparency = 1 })
			t:Play()
			t.Completed:Wait()
			l:Destroy()
		end
	end)
end
PhoneHud.toast = toast

-- ---------------------------------------------------------------- the coach's ring
local function placeRing()
	local t = pointTarget
	if t == nil or not gui.Enabled then
		ring.Visible = false
		return
	end
	if typeof(t) == "Vector3" then
		local p, on = Workspace.CurrentCamera:WorldToViewportPoint(t)
		local o = origin()
		ring.Visible = on
		ring.Size = UDim2.fromOffset(54, 54)
		ring.Position = UDim2.fromOffset(p.X - o.X, p.Y - o.Y)
		local corner = ring:FindFirstChildOfClass("UICorner") :: UICorner
		corner.CornerRadius = UDim.new(1, 0)
	elseif typeof(t) == "Instance" and t:IsA("GuiObject") then
		local g = t :: GuiObject
		-- the offer card closed during the trust lesson: point at the Pacts seal that opens it again
		if g == PhoneFirst.targets.Agree and not PhoneFirst.shown(g) then
			g = pactsButton.frame
		end
		ring.Visible = PhoneFirst.shown(g) and g.AbsoluteSize.X > 0
		-- AbsolutePosition: both measured from under the top bar, whatever layer they are in
		local c = g.AbsolutePosition + g.AbsoluteSize / 2 - root.AbsolutePosition
		ring.Size = UDim2.fromOffset(g.AbsoluteSize.X + 14, g.AbsoluteSize.Y + 14)
		ring.Position = UDim2.fromOffset(c.X, c.Y)
		local corner = ring:FindFirstChildOfClass("UICorner") :: UICorner
		corner.CornerRadius = UDim.new(0, 10)
	else
		ring.Visible = false
	end
end

-- ---------------------------------------------------------------- layout
local function rects()
	local w, h = root.AbsoluteSize.X, root.AbsoluteSize.Y
	local o = origin()
	local logX = w - M - LOG_W
	local bs = if short() then 46 else 48
	PhoneFirst.rects.log = { x = o.X + logX, y = o.Y + M, w = LOG_W, h = h - 2 * M }
	PhoneFirst.rects.left = { x = o.X + M, y = o.Y + h - M - bs, w = 3 * bs + 12, h = bs }
	PhoneFirst.rects.map = { x = o.X + M + 3 * bs + 20, y = o.Y, w = logX - (M + 3 * bs + 20) - 8, h = h }
	PhoneFirst.rects.teach = { x = o.X + ROBLOX_W, y = o.Y, w = logX - 8 - ROBLOX_W, h = 100 }
end

local function place()
	local w, h = root.AbsoluteSize.X, root.AbsoluteSize.Y
	if w <= 0 then
		return
	end
	local small = short()
	local logX = w - M - LOG_W
	local panel = MatchHud.panelState()
	local collapsed = small and panel ~= nil
	local headH = if collapsed then 34 else 72
	header.Position = UDim2.fromOffset(logX, M)
	header.Size = UDim2.fromOffset(LOG_W, headH)
	turnLabel.Position = UDim2.fromOffset(14, if collapsed then 6 else 9)
	turnLabel.Size = UDim2.fromOffset(if collapsed then 84 else 90, 20)
	clockLabel.Position = UDim2.fromOffset(if collapsed then 62 else 82, if collapsed then 7 else 11)
	clockLabel.Size = UDim2.fromOffset(if collapsed then 40 else 56, 18)
	coinRow.Position = UDim2.fromOffset(if collapsed then 100 else 12, if collapsed then 6 else 38)
	islandsLabel.Visible = not collapsed
	local readyH = if small then 54 else 60
	ready.frame.Position = UDim2.fromOffset(logX, h - M - readyH)
	ready.frame.Size = UDim2.fromOffset(LOG_W, readyH)
	local midTop = M + headH + 8
	local midBottom = h - M - readyH - 8
	ordersPlate.Position = UDim2.fromOffset(logX, midTop)
	ordersFullH = midBottom - midTop
	if os.clock() > unfoldUntil then -- not while it unfolds
		ordersPlate.Size = UDim2.fromOffset(LOG_W, ordersFullH)
	end
	slip.Position = UDim2.fromOffset(logX + 6, midTop + 4)
	-- the left hand
	local bs = if small then 46 else 48
	for i, b in { captainsButton, pactsButton, rulesButton } do
		b.frame.Size = UDim2.fromOffset(bs, bs)
		b.frame.Position = UDim2.fromOffset(M + (i - 1) * (bs + 6), h - M - bs)
	end
	local band = GuiService:GetGuiInset().Y
	local cardW = if small then 150 else 158
	offerCard.Position = UDim2.fromOffset(M, band + 8)
	offerCard.Size = UDim2.fromOffset(cardW, h - M - bs - 10 - (band + 8))
	ledger.Position = UDim2.fromOffset(M, band + 8)
	ledger.Size = UDim2.fromOffset(if small then 226 else 250, h - M - (band + 8))
	-- the report lines: top middle, under the coach's card when it shows
	local teachX = ROBLOX_W
	local teachW = logX - 8 - ROBLOX_W
	local top = band + 4
	for _, name in { "CoachCard", "TipCard", "Goal" } do
		local c = PhoneFirst.targets[name]
		if c and c.Visible and c.AbsoluteSize.Y > 0 then
			top = math.max(top, c.AbsolutePosition.Y + c.AbsoluteSize.Y + 6 - root.AbsolutePosition.Y)
		end
	end
	toasts.Position = UDim2.fromOffset(teachX, top)
	toasts.Size = UDim2.fromOffset(teachW, 90)
	rects()
end

-- ---------------------------------------------------------------- the orders (the log's middle)
local function orderButton(key: string): Style.Button
	local b = orderButtons[key]
	if b then
		return b
	end
	b = Style.button(key, key, UDim2.fromOffset(66, 44), Style.PARCHMENT)
	b.face.TextWrapped = true
	fitText(b.face, 12, 9)
	local pad = Instance.new("UIPadding")
	pad.PaddingLeft, pad.PaddingRight = UDim.new(0, 4), UDim.new(0, 4)
	pad.PaddingBottom = UDim.new(0, 3)
	pad.Parent = b.face
	local kind = BUTTON_ICON[key]
	if kind then
		local icon: GuiObject = if Skin.hasIcon(kind) then Skin.icon(kind, 20) else Icons.make(kind, 20)
		icon.Name = "Icon"
		icon.AnchorPoint = Vector2.new(0.5, 0)
		icon.Position = UDim2.new(0.5, 0, 0, 3)
		icon.ZIndex = 2
		icon.Parent = b.frame
		orderIcons[key] = icon
		pad.PaddingTop = UDim.new(0, 22)
	end
	b.face.Activated:Connect(function()
		if key == "More" then
			page = 2
			PhoneHud.refresh()
		elseif key == "Back" then
			page = 1
			PhoneHud.refresh()
		else
			MatchHud.pressPanel(key)
		end
	end)
	b.frame.Parent = ordersPlate
	orderButtons[key] = b
	return b
end

local function showOrders(panel: MatchHud.PanelState?)
	if not panel then
		ordersPlate.Visible = false
		pageIsland = nil
		return
	end
	local island = Orders.selected
	if island ~= pageIsland then
		pageIsland = island
		page = 1
		if not ordersPlate.Visible then
			-- unfolds downward from under the header, like a page turning down
			ordersPlate.Visible = true
			unfoldUntil = os.clock() + 0.25
			local full = UDim2.fromOffset(LOG_W, ordersFullH)
			ordersPlate.Size = UDim2.fromOffset(LOG_W, 30)
			TweenService:Create(ordersPlate, TweenInfo.new(0.2, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Size = full }):Play()
		end
	end
	ordersPlate.Visible = true
	ordersTitle.Text = panel.title
	ordersHint.Text = panel.hint
	local keys: { string } = {}
	local texts: { [string]: string } = {}
	local colors: { [string]: Color3 } = {}
	for _, b in panel.buttons do
		table.insert(keys, b.key)
		texts[b.key] = b.text
		colors[b.key] = b.color
	end
	-- phone words: "Ask Old Brannoch for help" -> "Ask Brannoch" (a surname is enough on a thumb-sized button)
	local ask = texts.AskHelp
	if ask then
		local function surname(n: string): string
			return string.match(n, "(%S+)$") or n
		end
		local who = string.match(ask, "^Ask (.+) for help$")
		local asked = string.match(ask, "^Asked (.+)…$")
		local helps = string.match(ask, "^(.+) will help$")
		texts.AskHelp = if who then `Ask {surname(who)}` elseif asked then `Asked {surname(asked)}…` elseif helps then `{surname(helps)} helps` else ask
	end
	-- how many 66 x 44 buttons fit, two to a row (from the plate's full height, not its size mid-animation). If they
	-- would spill onto a second page, the hint line gives its room to another row.
	local function fits(top: number, gap: number): number
		return math.max(1, math.floor((ordersFullH - top - 6 + gap) / (44 + gap))) * 2
	end
	local top, gap = 48, 6
	local capacity = fits(top, gap)
	if capacity < #keys and fits(26, 4) > capacity then
		top, gap, capacity = 26, 4, fits(26, 4)
	end
	ordersHint.Visible = top > 30
	local shown = keys
	if #keys > capacity then
		shown = {}
		if page == 1 then
			for i = 1, capacity - 1 do
				table.insert(shown, keys[i])
			end
			table.insert(shown, "More")
		else
			table.insert(shown, "Back")
			for i = capacity, #keys do
				if #shown < capacity then
					table.insert(shown, keys[i])
				end
			end
		end
	else
		page = 1
	end
	texts.More, texts.Back = "More ▶", "◀ Back" -- the game's font has ▶ / ◀ (not ▸ / ◂)
	for _, b in orderButtons do
		b.frame.Visible = false
	end
	for i, key in shown do
		local b = orderButton(key)
		b.setText(texts[key] or key)
		b.setColor(colors[key] or Style.PARCHMENT)
		b.frame.Size = UDim2.fromOffset(66, 44)
		b.frame.Position = UDim2.fromOffset(6 + ((i - 1) % 2) * 72, top + ((i - 1) // 2) * (44 + gap))
		b.frame.Visible = true
	end
end

-- The quiet slip in the log while no island is chosen: how many of my ships have orders.
local function showSlip(panel: MatchHud.PanelState?)
	local board = MatchState.board
	local me = MatchState.mySeat
	if panel or not board or me == 0 then
		slip.Visible = false
		return
	end
	slip.Visible = true
	local mine, ordered = 0, 0
	for id, ship in board.ships do
		if ship.owner == me then
			mine += 1
			if MatchState.orders[id] then
				ordered += 1
			end
		end
	end
	local info = MatchState.seats[me]
	local line: string
	if MatchState.phase == "tide" then
		line = "The tide turns…"
	elseif MatchState.phase == "report" then
		line = "Next turn soon"
	elseif info and info.ready then
		line = "Orders sealed.\nTap Ready to change them."
	else
		line = if mine > ordered then "Tap one of your ships to command it." else "All ships have orders."
	end
	slipText.Text = if MatchState.phase == "orders" then `Ships with orders <b>{ordered} of {mine}</b>\n{line}` else line
end

-- ---------------------------------------------------------------- header and Ready
local function clockText(): string
	local seconds = math.ceil(MatchState.timeLeft())
	local clock = string.format("%d:%02d", seconds // 60, seconds % 60)
	if MatchState.phase == "orders" then
		return if MatchState.fog then `Fog {clock}` else clock
	elseif MatchState.phase == "tide" then
		return "Tide"
	elseif MatchState.phase == "report" then
		return "…"
	end
	return ""
end

local function showHeader(collapsed: boolean)
	local board = MatchState.board
	if not board then
		return
	end
	turnLabel.Text = if collapsed then `T {board.turn}/{Balance.MAX_TURNS}` else `Turn {board.turn} / {Balance.MAX_TURNS}`
	clockLabel.Text = clockText()
	clockLabel.TextColor3 = if MatchState.fog then Color3.fromRGB(176, 196, 206) else Style.TAN
	local me = MatchState.mySeat
	if me > 0 then
		local left = Orders.coinLeft()
		local reserved = board.coin[me] - left
		coinLabel.Text = if reserved > 0 then `{left}<font size="11" color="#DCBD96"> +{reserved}</font>` else `{board.coin[me]}`
		local breaks = Rules.breaksBy(board, me)
		islandsLabel.Text = if breaks > 0
			then `{Rules.score(board, me)}/{Balance.WIN_ISLANDS}<font size="10" color="#E7A08C"> -{breaks * Balance.BREAK_PENALTY}</font>`
			else `{Rules.islandCount(board, me)}/{Balance.WIN_ISLANDS}`
	end
	local me2 = MatchState.seats[me]
	local isReady = me2 ~= nil and me2.ready
	ready.frame.Visible = MatchState.phase == "orders" and me > 0
	ready.setText(if isReady then "Ready ✓" else "Ready")
	ready.setColor(if isReady then Style.GREEN else Style.BRASS)
	ready.face.TextSize = if isReady then 22 else (if short() then 26 else 30)
end

-- ---------------------------------------------------------------- diplomacy: the seal button and the offer card
local function showOffer()
	local offers = if MatchState.phase == "orders" then MatchState.offers else {}
	local offer = offers[1]
	pactsSeal.ImageColor3 = if offer then Seats.color(offer.from) else Color3.fromRGB(168, 133, 74)
	pactsCount.Text = if #offers > 1 then `{#offers}` else ""
	if not offer then
		offerCard.Visible = false
		offerOpen = false
		seenOffer = nil
		return
	end
	if seenOffer ~= offer.id then
		local wait = PactCards.gate.waitBeforeOpen(os.clock())
		if wait > 0 then -- just answered another offer: this one opens a moment later, never under the same finger
			offerCard.Visible = false
			task.delay(wait + 0.05, PhoneHud.refresh)
			return
		end
		seenOffer = offer.id
		offerOpen = not ledgerOpen -- a new offer opens its card, unless the captains' ledger is open
		-- the seal gives one small bounce
		local s = pactsSeal:FindFirstChildOfClass("UIScale") or Instance.new("UIScale")
		s.Parent = pactsSeal
		s.Scale = 1.3
		TweenService:Create(s, TweenInfo.new(0.35, Enum.EasingStyle.Back, Enum.EasingDirection.Out), { Scale = 1 }):Play()
		if offerOpen then
			PactCards.gate.opened(os.clock())
			SoundLevels.play("Paper", 0.35)
			offerCard.Visible = true
			local home = UDim2.fromOffset(M, GuiService:GetGuiInset().Y + 8) -- its place (place()), not a half-done slide
			offerCard.Position = home - UDim2.fromOffset(offerCard.Size.X.Offset + 12, 0)
			TweenService:Create(offerCard, TweenInfo.new(0.22, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Position = home }):Play()
		end
	end
	offerCard.Visible = offerOpen and not ledgerOpen
	offerSeal.ImageColor3 = Seats.color(offer.from)
	offerTitle.Text = if offer.kind == "peace" then "A peace offer" else "A call for help"
	offerText.Text = PactCards.words(offer)
	offerMore.Text = if #offers > 1 then `{#offers - 1} more` else ""
	local why = PactCards.blocked(offer)
	agree.setText(if why then `🔒 {why}` else "Agree")
	agree.setColor(if why then Style.LOCKED else Style.GREEN)
	agree.face.TextSize = if why then 11 else 15
end

-- Agree / No on this card: it closes at once (Ui/PactCards' guard drops a second tap on the same offer); a refused
-- Agree shakes this card's button (the PC card's own button is hidden here).
local function answer(yes: boolean)
	local offer = MatchState.offers[1]
	if not offer then
		return
	end
	if yes and PactCards.blocked(offer) then
		local f = agree.frame
		local x = f.Position
		TweenService:Create(f, TweenInfo.new(0.05, Enum.EasingStyle.Linear, Enum.EasingDirection.InOut, 3, true), {
			Position = x + UDim2.fromOffset(6, 0),
		}):Play()
		return
	end
	if PactCards.answer(yes) then -- false: a stray tap the gate dropped (the card stays)
		offerOpen = false
		offerCard.Visible = false
	end
end

-- ---------------------------------------------------------------- the captains' ledger
local function helpWith(board: Rules.Board, me: number, seat: number): boolean
	for _, pact in board.pacts do
		if pact.kind == "help" and pact.from == board.turn and ((pact.a == me and pact.b == seat) or (pact.a == seat and pact.b == me)) then
			return true
		end
	end
	return false
end

local function badge(parent: Instance, kind: string, text: string, color: Color3, order: number)
	local holder = Instance.new("Frame")
	holder.Name = kind
	holder.BackgroundTransparency = 1
	holder.Size = UDim2.fromOffset(if text ~= "" then 34 else 24, 24)
	holder.LayoutOrder = order
	local icon = Skin.icon(kind, 22)
	icon.Parent = holder
	if text ~= "" then
		local n = label("Count", text, 11, color, holder)
		n.Position = UDim2.fromOffset(20, 10)
		n.Size = UDim2.fromOffset(16, 14)
	end
	holder.Parent = parent
end

local function showLedger()
	ledger.Visible = ledgerOpen
	if not ledgerOpen then
		return
	end
	for _, c in ledgerRows:GetChildren() do
		if c:IsA("Frame") then
			c:Destroy()
		end
	end
	local board = MatchState.board
	if not board then
		return
	end
	local me = MatchState.mySeat
	local rowH = if short() then 26 else 38 -- six rows fit under the title on a 315-point phone
	for rank, seat in MatchState.standings do
		local info = MatchState.seats[seat]
		local row = Instance.new("Frame")
		row.Name = `Seat{seat}`
		row.LayoutOrder = rank
		row.BackgroundTransparency = 1
		row.Size = UDim2.new(1, 0, 0, rowH)
		local dot = Skin.dot(math.round(rowH * 0.55), Seats.color(seat))
		dot.AnchorPoint = Vector2.new(0, 0.5)
		dot.Position = UDim2.new(0, 0, 0.5, 0)
		dot.Parent = row
		local full = if seat == me then "You" else (if info then info.name else "?")
		local isBot = info ~= nil and info.kind == "bot" and seat ~= me
		local name = label("Name", if isBot then `{full} <font size="9" color="#DCBD96">AI</font>` else full, 13, Style.PARCHMENT, row)
		name.RichText = true
		name.FontFace = Style.FONT
		name.TextTruncate = Enum.TextTruncate.AtEnd
		name.AnchorPoint = Vector2.new(0, 0.5)
		name.Position = UDim2.new(0, math.round(rowH * 0.55) + 8, 0.5, 0)
		name.Size = UDim2.new(1, -(math.round(rowH * 0.55) + 8 + 96), 0, 18)
		local marks = Instance.new("Frame")
		marks.Name = "Marks"
		marks.BackgroundTransparency = 1
		marks.AnchorPoint = Vector2.new(1, 0.5)
		marks.Position = UDim2.new(1, -26, 0.5, 0)
		marks.Size = UDim2.fromOffset(70, 24)
		local list = Instance.new("UIListLayout")
		list.FillDirection = Enum.FillDirection.Horizontal
		list.HorizontalAlignment = Enum.HorizontalAlignment.Right
		list.VerticalAlignment = Enum.VerticalAlignment.Center
		list.Padding = UDim.new(0, 2)
		list.Parent = marks
		marks.Parent = row
		local markW = 0
		local peace = if me > 0 and seat ~= me then Pacts.peaceBetween(board, me, seat) else nil
		if peace then
			badge(marks, "knot", `{peace.untilTurn - board.turn + 1}`, Style.BRASS, 1)
			markW += 36
		end
		if me > 0 and seat ~= me and helpWith(board, me, seat) then
			badge(marks, "oars", "", Style.PARCHMENT, 2)
			markW += 26
		end
		local breaks = Rules.breaksBy(board, seat)
		if breaks > 0 then
			badge(marks, "brokenChain", `-{breaks * Balance.BREAK_PENALTY}`, Color3.fromRGB(231, 160, 140), 3)
			markW += 36
		end
		if MatchState.phase == "orders" and info and info.kind == "human" then
			local tick = label("Ready", if info.ready then "✓" else "…", 13, if info.ready then Style.GREEN else Style.LOCKED, marks)
			tick.Size = UDim2.fromOffset(12, 18)
			tick.LayoutOrder = 4
			markW += 14
		end
		-- the name gets whatever the marks and the score leave
		name.Size = UDim2.new(1, -(math.round(rowH * 0.55) + 8 + 28 + markW), 0, 18)
		local score = label("Score", `{Rules.score(board, seat)}`, 16, Color3.fromRGB(232, 213, 184), row)
		score.FontFace = Style.FONT
		score.TextXAlignment = Enum.TextXAlignment.Right
		score.AnchorPoint = Vector2.new(1, 0.5)
		score.Position = UDim2.new(1, 0, 0.5, 0)
		score.Size = UDim2.fromOffset(22, 20)
		local groove = Instance.new("Frame")
		groove.Name = "Groove"
		groove.BorderSizePixel = 0
		groove.BackgroundColor3 = Color3.fromRGB(26, 17, 10)
		groove.BackgroundTransparency = 0.2
		groove.Size = UDim2.new(1, 0, 0, 1)
		groove.Position = UDim2.new(0, 0, 1, -1)
		groove.Visible = rank < #MatchState.standings
		groove.Parent = row
		row.Parent = ledgerRows
	end
end

local function setLedger(on: boolean)
	if on == ledgerOpen then
		return
	end
	ledgerOpen = on
	-- the coach's card steps out of the way while the ledger is open (they would meet on a small phone)
	PhoneFirst.ledgerOpen = on
	local coach = PhoneFirst.refreshCoach
	if coach then
		task.spawn(coach)
	end
	if on then
		offerCard.Visible = false
		showLedger()
		-- rises from the buttons at the bottom left
		local home = UDim2.fromOffset(M, GuiService:GetGuiInset().Y + 8) -- its place (place()), not a half-done slide
		ledger.Position = home + UDim2.fromOffset(0, 40)
		TweenService:Create(ledger, TweenInfo.new(0.2, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Position = home }):Play()
	else
		ledger.Visible = false
		showOffer()
	end
end
PhoneHud.setLedger = setLedger

-- ---------------------------------------------------------------- refresh
function PhoneHud.refresh()
	local on = PhoneFirst.active()
	gui.Enabled = on
	if not on then
		-- off (the match ended, or the switch or the screen changed): forget this match's state, so the next match
		-- starts clean (offer ids start again at 1 in every match; the coach reads PhoneFirst.ledgerOpen)
		ledgerOpen = false
		ledger.Visible = false
		if PhoneFirst.ledgerOpen then
			PhoneFirst.ledgerOpen = false
			local coach = PhoneFirst.refreshCoach
			if coach then
				task.spawn(coach)
			end
		end
		offerOpen = false
		offerCard.Visible = false
		seenOffer = nil
		lastSelected = nil
		pageIsland = nil
		page = 1
		return
	end
	local panel = MatchHud.panelState()
	place()
	showHeader(short() and panel ~= nil)
	showOrders(panel)
	showSlip(panel)
	showOffer()
	showLedger()
	-- keep the chosen island out from under the side columns (the log, the left buttons)
	local selected = Orders.selected
	if selected and selected ~= lastSelected then
		local info = Map.get(selected)
		local map = PhoneFirst.rects.map
		if info and map then
			StrategyCamera.keepInView(Vector3.new(info.x, 4, info.z), map.x + 30, map.y + 20, map.x + map.w - 30, map.y + map.h - 30)
		end
	end
	lastSelected = selected
end

-- ---------------------------------------------------------------- build
local function build()
	gui = Instance.new("ScreenGui")
	gui.Name = "PhoneHud"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = true -- the top bar's right end is free: the log starts at the very top
	gui.ScreenInsets = Enum.ScreenInsets.DeviceSafeInsets -- clear of a notch and the home indicator
	gui.DisplayOrder = 1
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.Enabled = false
	root = Instance.new("Frame")
	root.Name = "Root"
	root.BackgroundTransparency = 1
	root.Size = UDim2.fromScale(1, 1)
	root.Parent = gui

	-- the log's header: turn and clock, coin and islands
	header = Style.plate("Header", UDim2.fromOffset(LOG_W, 72), UDim2.fromOffset(0, M))
	turnLabel = label("Turn", "Turn 1 / 12", 14, Style.PARCHMENT, header)
	turnLabel.FontFace = Style.FONT
	clockLabel = label("Clock", "1:15", 12, Style.TAN, header)
	clockLabel.TextXAlignment = Enum.TextXAlignment.Right
	coinRow = Instance.new("Frame")
	coinRow.Name = "Purse"
	coinRow.BackgroundTransparency = 1
	coinRow.Size = UDim2.fromOffset(130, 26)
	local coinIcon = Skin.icon("coin", 22)
	coinIcon.Position = UDim2.fromOffset(0, 2)
	coinIcon.Parent = coinRow
	coinLabel = label("Coin", "4", 15, Style.PARCHMENT, coinRow)
	coinLabel.FontFace = Style.FONT
	coinLabel.RichText = true
	coinLabel.Position = UDim2.fromOffset(25, 3)
	coinLabel.Size = UDim2.fromOffset(32, 20)
	local islandIcon = Skin.icon("island", 24)
	islandIcon.Position = UDim2.fromOffset(56, 1)
	islandIcon.Parent = coinRow
	islandsLabel = label("Islands", "2/11", 13, Style.PARCHMENT, coinRow)
	islandsLabel.FontFace = Style.FONT
	islandsLabel.RichText = true
	islandsLabel.Position = UDim2.fromOffset(82, 4)
	islandsLabel.Size = UDim2.fromOffset(50, 18)
	coinRow.Parent = header
	header.Parent = root
	islandsLabel:GetPropertyChangedSignal("Visible"):Connect(function()
		islandIcon.Visible = islandsLabel.Visible
	end)

	-- the orders
	ordersPlate = Style.plate("Orders", UDim2.fromOffset(LOG_W, 200), UDim2.fromOffset(0, 88))
	ordersPlate.ClipsDescendants = true
	ordersPlate.Visible = false
	ordersTitle = label("Title", "", 13, Style.PARCHMENT, ordersPlate)
	ordersTitle.RichText = true
	ordersTitle.FontFace = Style.FONT
	ordersTitle.Position = UDim2.fromOffset(12, 8)
	ordersTitle.Size = UDim2.new(1, -20, 0, 18)
	fitText(ordersTitle, 13, 9)
	ordersHint = label("Hint", "", 10, Style.TAN, ordersPlate)
	ordersHint.FontFace = Style.FONT_REGULAR
	ordersHint.TextWrapped = true
	ordersHint.TextYAlignment = Enum.TextYAlignment.Top
	ordersHint.Position = UDim2.fromOffset(12, 26)
	ordersHint.Size = UDim2.new(1, -20, 0, 24)
	fitText(ordersHint, 10, 8)
	ordersPlate.Parent = root

	-- the slip while nothing is chosen
	slip = Skin.card("Slip", UDim2.fromOffset(LOG_W - 12, 62))
	slipText = label("Text", "", 11, Skin.INK, slip)
	slipText.FontFace = Style.FONT_REGULAR
	slipText.RichText = true
	slipText.TextWrapped = true
	slipText.TextYAlignment = Enum.TextYAlignment.Top
	slipText.Position = UDim2.fromOffset(12, 8)
	slipText.Size = UDim2.new(1, -22, 1, -12)
	slip.Parent = root

	-- Ready
	ready = Style.button("Ready", "Ready", UDim2.fromOffset(LOG_W, 60), Style.BRASS)
	ready.face.FontFace = Style.FONT_HEAVY
	ready.face.Activated:Connect(MatchHud.pressReady)
	ready.frame.Parent = root
	PhoneFirst.targets.Ready = ready.frame

	-- the left hand
	captainsButton = Style.button("Captains", "", UDim2.fromOffset(48, 48), Style.PARCHMENT)
	local dots = Instance.new("Frame")
	dots.Name = "Dots"
	dots.BackgroundTransparency = 1
	dots.AnchorPoint = Vector2.new(0.5, 0.5)
	dots.Position = UDim2.fromScale(0.5, 0.5)
	dots.Size = UDim2.fromOffset(32, 21)
	local grid = Instance.new("UIGridLayout")
	grid.CellSize = UDim2.fromOffset(9, 9)
	grid.CellPadding = UDim2.fromOffset(2.5, 3)
	grid.Parent = dots
	for seat = 1, 6 do
		local d = Skin.dot(9, Seats.color(seat))
		d.LayoutOrder = seat
		d.Parent = dots
	end
	dots.Parent = captainsButton.frame
	captainsButton.face.ZIndex = 3
	captainsButton.face.Activated:Connect(function()
		setLedger(not ledgerOpen)
	end)
	captainsButton.frame.Parent = root

	pactsButton = Style.button("Pacts", "", UDim2.fromOffset(48, 48), Style.PARCHMENT)
	pactsSeal = Skin.seal(28, Color3.fromRGB(168, 133, 74))
	pactsSeal.AnchorPoint = Vector2.new(0.5, 0.5)
	pactsSeal.Position = UDim2.fromScale(0.5, 0.5)
	pactsSeal.Parent = pactsButton.frame
	pactsCount = label("Count", "", 12, Style.PARCHMENT, pactsButton.frame)
	pactsCount.FontFace = Style.FONT
	pactsCount.TextXAlignment = Enum.TextXAlignment.Right
	pactsCount.Position = UDim2.new(1, -16, 1, -20)
	pactsCount.Size = UDim2.fromOffset(10, 14)
	pactsButton.face.ZIndex = 3
	pactsButton.face.Activated:Connect(function()
		if MatchState.phase == "orders" and #MatchState.offers > 0 then
			if ledgerOpen then
				setLedger(false)
				offerOpen = true -- from the captains' ledger straight to the offer, never to nothing
			else
				offerOpen = not offerOpen
			end
			offerCard.Visible = offerOpen
		else
			toast("No pact offers waiting. Offer peace from another captain's island.", Style.PARCHMENT)
		end
	end)
	pactsButton.frame.Parent = root

	rulesButton = Style.button("Rules", "Rules", UDim2.fromOffset(48, 48), Style.PARCHMENT)
	rulesButton.face.TextSize = 12
	rulesButton.face.Activated:Connect(function()
		RulesCard.setOpen(not RulesCard.isOpen())
	end)
	rulesButton.frame.Parent = root

	-- the offer card (left column, above the buttons)
	offerCard = Skin.card("OfferCard", UDim2.fromOffset(158, 200))
	offerCard.ZIndex = 4
	offerCard.Visible = false
	offerSeal = Skin.seal(40, Style.BRASS)
	offerSeal.Position = UDim2.fromOffset(12, 10)
	offerSeal.ZIndex = 5
	offerSeal.Parent = offerCard
	offerTitle = label("Title", "", 13, Skin.INK, offerCard)
	offerTitle.FontFace = Style.FONT
	offerTitle.TextWrapped = true
	offerTitle.Position = UDim2.fromOffset(58, 12)
	offerTitle.Size = UDim2.new(1, -66, 0, 34)
	offerTitle.ZIndex = 5
	offerText = label("Text", "", 12, Skin.INK, offerCard)
	offerText.FontFace = Style.FONT_REGULAR
	offerText.TextWrapped = true
	offerText.TextYAlignment = Enum.TextYAlignment.Top
	offerText.Position = UDim2.fromOffset(14, 54)
	offerText.Size = UDim2.new(1, -28, 1, -54 - 58)
	offerText.ZIndex = 5
	fitText(offerText, 12, 9)
	offerMore = label("More", "", 10, Color3.fromRGB(90, 74, 56), offerCard)
	offerMore.FontFace = Style.FONT_REGULAR
	offerMore.TextXAlignment = Enum.TextXAlignment.Right
	offerMore.Position = UDim2.new(1, -60, 0, 2)
	offerMore.Size = UDim2.fromOffset(50, 12)
	offerMore.ZIndex = 5
	no = Style.button("No", "No", UDim2.fromOffset(62, 44), Style.WOOD, Style.PARCHMENT)
	no.frame.AnchorPoint = Vector2.new(0, 1)
	no.frame.Position = UDim2.new(0, 10, 1, -10)
	no.frame.Size = UDim2.new(0.5, -14, 0, 44)
	no.frame.ZIndex = 5
	no.face.ZIndex = 5
	no.face.TextSize = 15
	no.face.Activated:Connect(function()
		answer(false)
	end)
	no.frame.Parent = offerCard
	agree = Style.button("Agree", "Agree", UDim2.fromOffset(62, 44), Style.GREEN)
	agree.frame.AnchorPoint = Vector2.new(1, 1)
	agree.frame.Position = UDim2.new(1, -10, 1, -10)
	agree.frame.Size = UDim2.new(0.5, -14, 0, 44)
	agree.frame.ZIndex = 5
	agree.face.ZIndex = 5
	agree.face.TextWrapped = true
	agree.face.Activated:Connect(function()
		answer(true)
	end)
	agree.frame.Parent = offerCard
	offerCard.Parent = root
	PhoneFirst.targets.Agree = agree.frame

	-- the captains' ledger (covers the left column while open)
	ledger = Style.plate("Ledger", UDim2.fromOffset(250, 240), UDim2.fromOffset(M, 66))
	ledger.ZIndex = 6
	ledger.Visible = false
	local ledgerTitle = label("Title", "Captains", 14, Color3.fromRGB(231, 196, 122), ledger)
	ledgerTitle.FontFace = Style.FONT
	ledgerTitle.Position = UDim2.fromOffset(16, 12)
	ledgerTitle.Size = UDim2.fromOffset(120, 20)
	local close = Style.button("Close", "×", UDim2.fromOffset(44, 44), Style.PARCHMENT) -- the font has × (not ✕)
	close.frame.AnchorPoint = Vector2.new(1, 0)
	close.frame.Position = UDim2.new(1, -8, 0, 6)
	close.face.TextSize = 17
	close.face.Activated:Connect(function()
		setLedger(false)
	end)
	close.frame.Parent = ledger
	ledgerRows = Instance.new("Frame")
	ledgerRows.Name = "Rows"
	ledgerRows.BackgroundTransparency = 1
	ledgerRows.Position = UDim2.fromOffset(14, 52)
	ledgerRows.Size = UDim2.new(1, -28, 1, -60)
	local rowsLayout = Instance.new("UIListLayout")
	rowsLayout.SortOrder = Enum.SortOrder.LayoutOrder
	rowsLayout.Parent = ledgerRows
	ledgerRows.Parent = ledger
	ledger.Parent = root

	-- the report lines
	toasts = Instance.new("Frame")
	toasts.Name = "Toasts"
	toasts.BackgroundTransparency = 1
	toasts.Active = false
	local toastLayout = Instance.new("UIListLayout")
	toastLayout.SortOrder = Enum.SortOrder.LayoutOrder
	toastLayout.HorizontalAlignment = Enum.HorizontalAlignment.Center
	toastLayout.Parent = toasts
	toasts.Parent = root

	-- the coach's ring: brass, pulsing, never takes a tap
	ring = Instance.new("Frame")
	ring.Name = "CoachRing"
	ring.AnchorPoint = Vector2.new(0.5, 0.5)
	ring.BackgroundTransparency = 1
	ring.Active = false
	ring.ZIndex = 20
	ring.Visible = false
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(1, 0)
	corner.Parent = ring
	local stroke = Instance.new("UIStroke")
	stroke.Color = Color3.fromRGB(241, 197, 106)
	stroke.Thickness = 3
	stroke.Parent = ring
	ringScale = Instance.new("UIScale")
	ringScale.Parent = ring
	TweenService:Create(ringScale, TweenInfo.new(0.7, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, -1, true), { Scale = 1.12 }):Play()
	ring.Parent = root

	gui.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
end

function PhoneHud.init()
	build()
	PhoneFirst.setPointer(function(target: any)
		pointTarget = target
		placeRing()
	end)
	MatchHud.toastSink = toast
	MatchHud.onRefreshed(PhoneHud.refresh)
	PhoneFirst.onChanged(function()
		task.defer(PhoneHud.refresh)
	end)
	root:GetPropertyChangedSignal("AbsoluteSize"):Connect(function()
		task.defer(PhoneHud.refresh)
	end)
	local last = 0
	RunService.RenderStepped:Connect(function()
		if not gui.Enabled then
			return
		end
		placeRing()
		local now = os.clock()
		if now - last > 0.25 then
			last = now
			clockLabel.Text = clockText()
			place()
		end
	end)
	PhoneHud.refresh()
end

return PhoneHud
