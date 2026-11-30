--!strict
-- Teaching in the match (Jakub's onboarding pass, 28 Nov): the goal banner at the start of every match, and the
-- just-in-time tips, each shown ONCE EVER, the first time it matters (ids in shared/TipIds, words in Ui/Strings).
-- Seen tips are saved by the server (TipService, player attribute "TipsSeen"); a tip shown is reported at once.
--
-- Where: the tip card sits on the left under the captains list, the goal banner under the turn clock, so neither
-- covers the clock, Ready (bottom right), the island panel (bottom middle) or the toasts (right). One tip at a time;
-- the next waits until the card is closed ("Got it") or has been up for 15 s.
-- Opening animations (decided while Jakub was away, see Check when back/REPORT.md): the tip card slides in from the
-- left edge like a note pinned to the chart; the goal banner unrolls sideways from the middle like a pennant.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local MatchState = require(script.Parent.Parent.Match.MatchState)
local Orders = require(script.Parent.Parent.Match.Orders)
local Style = require(script.Parent.Style)
local Strings = require(script.Parent.Strings)
local Layout = require(script.Parent.Layout)
local PhoneFirst = require(script.Parent.PhoneFirst)

local Tips = {}

local player = Players.LocalPlayer
local gui: ScreenGui
local card: ImageLabel
local cardTitle: TextLabel
local cardText: TextLabel
local goal: ImageLabel
local queue: { string } = {}
local showing: string? = nil
local shownThisSession: { [string]: boolean } = {}
local goalMatch = 0 -- the match the goal banner was shown for
local hideToken = 0
local shownAt = 0 -- os.clock() when the current tip appeared

local CARD_W = 228
-- Right of the captains list (Ui/MatchHud: 10 from the edge, 243 wide, times Layout.k on a phone): level with the
-- list's top on a PC (under the offer card), under the clock on a phone. It covers neither the list nor the clock.
-- The slim phone HUD prototype (Ui/MatchHud, Studio-only DevPhoneHud = "v2"): the captains list is a narrow strip,
-- so the card sits right of it at the top, a little smaller, instead of over the middle of the bay.
local SLIM_CARD = 0.85
local function slim(): boolean
	return Layout.compact() and game:GetService("RunService"):IsStudio()
		and game:GetService("Workspace"):GetAttribute("DevPhoneHud") == "v2"
end
local function cardX(): number
	if PhoneFirst.active() then -- the phone-first HUD's teaching strip, top middle (the screen's middle until measured)
		local teach = PhoneFirst.rects.teach
		local middle = if teach then PhoneFirst.toHud(teach.x + teach.w / 2, 0).X else Layout.width() / 2
		return middle - CARD_W / 2
	end
	return if slim() then 10 + math.round(90 * Layout.k()) + 10 else 10 + math.round(243 * Layout.k()) + 10
end
local function cardY(): number
	if slim() or PhoneFirst.active() then
		return 8
	end
	return if Layout.compact() then 8 + math.round(96 * Layout.k()) + 10 else 112
end
local function cardScale(c: GuiObject)
	local existing = c:FindFirstChild("SlimScale")
	if slim() then
		local s = if existing and existing:IsA("UIScale") then existing else Instance.new("UIScale")
		s.Name = "SlimScale"
		s.Scale = SLIM_CARD
		s.Parent = c
	elseif existing then
		existing:Destroy()
	end
end
local GOAL_W = 420

-- Is the goal banner up? (The phone-first coach waits for it: one teaching card at a time.)
function Tips.goalShowing(): boolean
	return goal ~= nil and goal.Visible
end

local function seen(id: string): boolean
	if shownThisSession[id] then
		return true
	end
	local list = player:GetAttribute("TipsSeen")
	if type(list) == "string" then
		for _, s in string.split(list, ",") do
			if s == id then
				return true
			end
		end
	end
	return false
end
Tips.seen = seen

local function hideCard()
	if not showing then
		return
	end
	showing = nil
	hideToken += 1
	local t = TweenService:Create(card, TweenInfo.new(0.18, Enum.EasingStyle.Quad, Enum.EasingDirection.In), {
		Position = UDim2.fromOffset(-CARD_W - 20, cardY()),
	})
	t:Play()
	t.Completed:Once(function()
		if not showing then
			card.Visible = false
		end
	end)
	task.delay(0.6, function()
		Tips.next()
	end)
end

-- A controller's B closes the tip card (Ui/GamepadControls).
function Tips.dismiss(): boolean
	if showing then
		hideCard()
		return true
	end
	return false
end

-- One pending "try again" at a time (every call of Tips.next while the coach taught used to add another loop).
local retryPending = false
local function retryLater(seconds: number)
	if retryPending then
		return
	end
	retryPending = true
	task.delay(seconds, function()
		retryPending = false
		Tips.next()
	end)
end

-- Shows the next queued tip, if none is up.
function Tips.next()
	if showing or #queue == 0 or not MatchState.inMatch() then
		return
	end
	-- the first-match coach prototype is teaching: one teaching card at a time (tried again when it hides)
	local coach = script.Parent:FindFirstChild("Coach")
	if coach and coach:IsA("ModuleScript") and (require(coach) :: any).active() then
		retryLater(3)
		return
	end
	-- the phone-first HUD's teaching strip holds one card: the goal banner goes first
	if PhoneFirst.active() and goal and goal.Visible then
		retryLater(2)
		return
	end
	local id = table.remove(queue, 1) :: string
	local tip = Strings.TIPS[id]
	if not tip then
		return
	end
	showing = id
	shownAt = os.clock()
	shownThisSession[id] = true
	Remotes.get("TipSeen"):FireServer(id)
	cardTitle.Text = tip.title
	cardText.Text = tip.text
	card.Visible = true
	cardScale(card)
	card.Position = UDim2.fromOffset(-CARD_W - 20, cardY())
	TweenService:Create(card, TweenInfo.new(0.24, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
		Position = UDim2.fromOffset(cardX(), cardY()),
	}):Play()
	hideToken += 1
	local token = hideToken
	task.delay(if #queue > 0 then 8 else 15, function() -- quicker when another tip waits
		if hideToken == token then
			hideCard()
		end
	end)
end

-- Queues a tip if this player has never seen it. A tip that has been up 6 s steps aside for a waiting one, so a
-- late tip (the Oathbreaker one after the last Tide) still shows before the match ends.
function Tips.offer(id: string)
	if seen(id) or table.find(queue, id) or showing == id or MatchState.mySeat == 0 then
		return
	end
	table.insert(queue, id)
	if showing then
		local age = os.clock() - shownAt
		if age >= 6 then
			hideCard()
		else
			local current = showing
			task.delay(6 - age, function()
				if showing == current and #queue > 0 then
					hideCard()
				end
			end)
		end
		return
	end
	Tips.next()
end

local function showGoal()
	if PhoneFirst.active() then -- the phone-first HUD's teaching strip, top middle (the harbor is at the bottom)
		goal.AnchorPoint = Vector2.new(0.5, 0)
		goal.Position = UDim2.new(0.5, 0, 0, 8)
	else
		goal.AnchorPoint = Vector2.new(0.5, 1)
		goal.Position = UDim2.new(0.5, 0, 1, -58)
	end
	goal.Visible = true
	goal.Size = UDim2.fromOffset(20, 64)
	TweenService:Create(goal, TweenInfo.new(0.35, Enum.EasingStyle.Quint, Enum.EasingDirection.Out), {
		Size = UDim2.fromOffset(GOAL_W, 64),
	}):Play()
	task.delay(6, function()
		local t = TweenService:Create(goal, TweenInfo.new(0.25), { Size = UDim2.fromOffset(20, 64) })
		t:Play()
		t.Completed:Once(function()
			goal.Visible = false
		end)
	end)
end

local function build()
	gui = Instance.new("ScreenGui")
	gui.Name = "Teaching"
	gui.ResetOnSpawn = false
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	gui.DisplayOrder = 2 -- over the HUD's plates, under the rules card
	local screen = Layout.attach(gui) -- the same scale as the HUD; a console's TV safe area (Ui/Layout)

	-- The tip card: a parchment note on a wooden plate, brass title, and a Got it button.
	card = Style.plate("Tip", UDim2.fromOffset(CARD_W, 0), UDim2.fromOffset(cardX(), cardY()))
	card.AutomaticSize = Enum.AutomaticSize.Y
	card.Visible = false
	Style.pad(card, 10)
	local list = Instance.new("UIListLayout")
	list.SortOrder = Enum.SortOrder.LayoutOrder
	list.Padding = UDim.new(0, 6)
	list.Parent = card
	cardTitle = Style.label("Title", "", Style.MID, Style.BRASS)
	cardTitle.TextWrapped = true
	cardTitle.AutomaticSize = Enum.AutomaticSize.Y
	cardTitle.LayoutOrder = 1
	cardTitle.Parent = card
	cardText = Style.label("Text", "", Style.SMALL)
	cardText.TextWrapped = true
	cardText.AutomaticSize = Enum.AutomaticSize.Y
	cardText.Size = UDim2.new(1, 0, 0, 0)
	cardText.LayoutOrder = 2
	cardText.Parent = card
	local ok = Style.button("GotIt", Strings.GOT_IT, UDim2.fromOffset(110, 44), Style.PARCHMENT)
	ok.frame.LayoutOrder = 3
	ok.face.Activated:Connect(hideCard)
	ok.frame.Parent = card
	card.Parent = screen

	-- The goal banner: bottom middle, where the island panel opens later (nothing is selected at the very start of a
	-- match), above the "Tap one of your ships" hint. Under the clock it covered the captains list on narrow screens.
	-- 420 wide: on a 667 x 315 phone (926 px at 0.72) it spans 253-673, clear of the tip card (ends 246) and Ready.
	goal = Style.plate("Goal", UDim2.fromOffset(GOAL_W, 64), UDim2.new(0.5, 0, 1, -58), Vector2.new(0.5, 1))
	goal.ClipsDescendants = true
	goal.Visible = false
	-- the phone-first HUD keeps its report lines under whichever teaching card is up
	PhoneFirst.targets.TipCard = card
	PhoneFirst.targets.Goal = goal
	local goalTitle = Style.label("Title", Strings.GOAL, Style.MID, Style.BRASS)
	goalTitle.TextXAlignment = Enum.TextXAlignment.Center
	goalTitle.TextScaled = true -- one line whatever the language
	goalTitle.Size = UDim2.new(0, GOAL_W - 20, 0, 24)
	goalTitle.Position = UDim2.new(0.5, -(GOAL_W - 20) / 2, 0, 8)
	local fit = Instance.new("UITextSizeConstraint")
	fit.MaxTextSize = Style.MID
	fit.Parent = goalTitle
	goalTitle.Parent = goal
	local goalSub = Style.label("Sub", Strings.GOAL_SUB, Style.SMALL)
	goalSub.TextXAlignment = Enum.TextXAlignment.Center
	goalSub.TextScaled = true
	goalSub.Size = UDim2.new(0, GOAL_W - 20, 0, 18)
	goalSub.Position = UDim2.new(0.5, -(GOAL_W - 20) / 2, 0, 36)
	local fitSub = Instance.new("UITextSizeConstraint")
	fitSub.MaxTextSize = Style.SMALL
	fitSub.Parent = goalSub
	goalSub.Parent = goal
	goal.Parent = screen

	gui.Parent = player:WaitForChild("PlayerGui")
end

-- Is one of my ships next to another captain's island (so Blockade is on the panel)?
local function canBlockade(): boolean
	local board = MatchState.board
	local me = MatchState.mySeat
	if not board or not Balance.BLOCKADE or board.turn < Balance.BLOCKADE_FROM_TURN then
		return false
	end
	for _, ship in board.ships do
		if ship.owner == me then
			for _, n in Map.neighbours(ship.at) do
				local owner = board.owners[n]
				if owner ~= 0 and owner ~= me then
					return true
				end
			end
		end
	end
	return false
end

-- The strategy tips (29 Nov): each looks at the board as I plan my orders.
local function countIslands(board: any, seat: number): number
	local n = 0
	for _, owner in board.owners do
		if owner == seat then
			n += 1
		end
	end
	return n
end

local function strategyTips(board: any, me: number)
	local mine: { any } = {}
	local shipOn: { [string]: number } = {} -- island -> the owner of the ship on it
	for _, ship in board.ships do
		shipOn[ship.at] = ship.owner
		if ship.owner == me then
			table.insert(mine, ship)
		end
	end
	-- an empty island next to one of my ships
	for _, ship in mine do
		for _, n in Map.neighbours(ship.at) do
			if board.owners[n] == 0 and shipOn[n] == nil then
				Tips.offer("grab")
				break
			end
		end
	end
	-- enough coin and room for another ship
	local islands = countIslands(board, me)
	if board.turn >= 2 and (board.coin[me] or 0) >= Balance.SHIP_COST and #mine < islands + 1 then
		Tips.offer("launch")
	end
	-- two of my ships next to the same island held by another captain (or with another captain's ship on it)
	local near: { [string]: number } = {}
	for _, ship in mine do
		for _, n in Map.neighbours(ship.at) do
			local owner = board.owners[n]
			local other = (owner ~= 0 and owner ~= me) or (shipOn[n] ~= nil and shipOn[n] ~= me)
			if other then
				near[n] = (near[n] or 0) + 1
				if near[n] >= 2 then
					Tips.offer("twoships")
				end
			end
		end
	end
	-- an enemy ship next to my home harbor while none of mine is on it
	local home = Map.home(me)
	if board.owners[home] == me and shipOn[home] ~= me then
		for _, n in Map.neighbours(home) do
			if shipOn[n] ~= nil and shipOn[n] ~= me then
				Tips.offer("guard")
				break
			end
		end
	end
	-- another captain's island next to one of mine, from turn 3
	if board.turn >= 3 then
		for island, owner in board.owners do
			if owner == me then
				for _, n in Map.neighbours(island) do
					local other = board.owners[n]
					if other ~= 0 and other ~= me then
						Tips.offer("peace")
						break
					end
				end
			end
		end
	end
	-- another captain three islands from winning
	for seat = 1, board.seats do
		if seat ~= me and countIslands(board, seat) >= Balance.WIN_ISLANDS - 3 then
			Tips.offer("leader")
			break
		end
	end
	if board.turn >= Balance.MAX_TURNS - 1 then
		Tips.offer("lastturns")
	end
end

-- What happened in the last Tide that a tip explains (called a moment after the Tide, with the report).
local function afterTide(events: { any })
	local me = MatchState.mySeat
	for _, e in events do
		if e.kind == "bounce" and e.seat == me then
			Tips.offer("blocked")
		elseif e.kind == "broken" and e.seat == me then
			Tips.offer("oath")
		end
	end
end

function Tips.init()
	build()
	Orders.onChanged(function()
		if Orders.selected ~= nil and goal.Visible then
			goal.Visible = false -- the island panel opens where the goal banner sits
		end
	end)
	MatchState.onChanged(function(phaseChanged: boolean)
		local board = MatchState.board
		if not MatchState.inMatch() or not board or MatchState.mySeat == 0 then
			queue = {}
			if showing then
				hideCard()
			end
			return
		end
		if MatchState.phase == "orders" then
			-- The goal, at the start of every match (not once ever: it's the one thing to always know).
			if board.turn == 1 and goalMatch ~= MatchState.match then
				goalMatch = MatchState.match
				showGoal()
			end
			Tips.offer("ready")
			if board.turn >= 2 then
				Tips.offer("coin")
			end
			if board.turn >= Balance.FORT_FROM_TURN then
				Tips.offer("fort")
			end
			if MatchState.fogNext or MatchState.fog then
				Tips.offer("fog")
			end
			if canBlockade() then
				Tips.offer("blockade")
			end
			strategyTips(board, MatchState.mySeat)
			if Orders.selected ~= nil and goal.Visible then
				goal.Visible = false -- the island panel opens in that spot
			end
		elseif phaseChanged and MatchState.phase == "tide" then
			local events = MatchState.events
			task.delay(3.5, function()
				afterTide(events)
			end)
		end
	end)
end

return Tips
