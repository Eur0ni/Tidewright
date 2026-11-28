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
local Workspace = game:GetService("Workspace")

local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local MatchState = require(script.Parent.Parent.Match.MatchState)
local Style = require(script.Parent.Style)
local Strings = require(script.Parent.Strings)

local Tips = {}

local player = Players.LocalPlayer
local gui: ScreenGui
local card: Frame
local cardTitle: TextLabel
local cardText: TextLabel
local goal: Frame
local queue: { string } = {}
local showing: string? = nil
local shownThisSession: { [string]: boolean } = {}
local goalMatch = 0 -- the match the goal banner was shown for
local hideToken = 0

local CARD_X = 10
local CARD_Y = 224 -- under the captains list (it ends at y 212)
local CARD_W = 236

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
		Position = UDim2.fromOffset(-CARD_W - 20, CARD_Y),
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

-- Shows the next queued tip, if none is up.
function Tips.next()
	if showing or #queue == 0 or not MatchState.inMatch() then
		return
	end
	local id = table.remove(queue, 1) :: string
	local tip = Strings.TIPS[id]
	if not tip then
		return
	end
	showing = id
	shownThisSession[id] = true
	Remotes.get("TipSeen"):FireServer(id)
	cardTitle.Text = tip.title
	cardText.Text = tip.text
	card.Visible = true
	card.Position = UDim2.fromOffset(-CARD_W - 20, CARD_Y)
	TweenService:Create(card, TweenInfo.new(0.24, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
		Position = UDim2.fromOffset(CARD_X, CARD_Y),
	}):Play()
	hideToken += 1
	local token = hideToken
	task.delay(15, function()
		if hideToken == token then
			hideCard()
		end
	end)
end

-- Queues a tip if this player has never seen it.
function Tips.offer(id: string)
	if seen(id) or table.find(queue, id) or showing == id or MatchState.mySeat == 0 then
		return
	end
	table.insert(queue, id)
	Tips.next()
end

local function showGoal()
	goal.Visible = true
	goal.Size = UDim2.fromOffset(20, 64)
	TweenService:Create(goal, TweenInfo.new(0.35, Enum.EasingStyle.Quint, Enum.EasingDirection.Out), {
		Size = UDim2.fromOffset(460, 64),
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
	local scale = Instance.new("UIScale")
	scale.Parent = gui
	local function rescale()
		scale.Scale = math.clamp(Workspace.CurrentCamera.ViewportSize.Y / 760, 0.72, 1.25) -- the same as MatchHud
	end
	rescale()
	Workspace.CurrentCamera:GetPropertyChangedSignal("ViewportSize"):Connect(rescale)

	-- The tip card: a parchment note on a wooden plate, brass title, and a Got it button.
	card = Style.plate("Tip", UDim2.fromOffset(CARD_W, 0), UDim2.fromOffset(CARD_X, CARD_Y))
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
	card.Parent = gui

	-- The goal banner: under the turn clock (y 90), gone before any offer card can arrive (6 s).
	goal = Style.plate("Goal", UDim2.fromOffset(460, 64), UDim2.new(0.5, 0, 0, 90), Vector2.new(0.5, 0))
	goal.ClipsDescendants = true
	goal.Visible = false
	local goalTitle = Style.label("Title", Strings.GOAL, Style.MID, Style.BRASS)
	goalTitle.TextXAlignment = Enum.TextXAlignment.Center
	goalTitle.Size = UDim2.new(0, 440, 0, 26)
	goalTitle.Position = UDim2.new(0.5, -220, 0, 8)
	goalTitle.Parent = goal
	local goalSub = Style.label("Sub", Strings.GOAL_SUB, Style.SMALL)
	goalSub.TextXAlignment = Enum.TextXAlignment.Center
	goalSub.Size = UDim2.new(0, 440, 0, 20)
	goalSub.Position = UDim2.new(0.5, -220, 0, 36)
	goalSub.Parent = goal
	goal.Parent = gui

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
			if #MatchState.offers > 0 and goal.Visible then
				goal.Visible = false -- an offer card takes that spot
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
