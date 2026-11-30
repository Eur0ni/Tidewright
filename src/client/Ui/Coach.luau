--!strict
-- The first-match coach (a PROTOTYPE of docs/DESIGN.md 6, "Onboarding"): it teaches the first turn by watching real
-- play, one short card at a time, and moves on when the player does the thing: tap your harbor, give a ship an order,
-- press Ready, watch the Tide, read what happened, and (whenever the first one arrives) what a peace offer means.
-- It never gives orders or changes a rule; the match is an ordinary one.
-- Switch (Studio only, off for every player): Workspace attribute DevTutorial = "on" (first match only: finished
-- lessons are saved like tips, Ui/CoachProgress, so a rejoin carries on and a finished coach never repeats) or "replay"
-- (from lesson 1 every match). For players later, once Jakub approves: the same memory, and Coach.replay() for a
-- "replay the lessons" button.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")
local Players = game:GetService("Players")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local MatchState = require(script.Parent.Parent.Match.MatchState)
local Orders = require(script.Parent.Parent.Match.Orders)
local Style = require(script.Parent.Style)
local Layout = require(script.Parent.Layout)
local PhoneFirst = require(script.Parent.PhoneFirst)
local TestBuild = require(script.Parent.Parent.TestBuild)
local Tips = require(script.Parent.Tips) -- Tips asks the coach back only at run time, so no require loop
local CoachProgress = require(script.Parent.CoachProgress)
local Remotes = require(ReplicatedStorage.Shared.Remotes)

local Coach = {}

type Step = {
	title: string,
	text: () -> string,
	done: () -> boolean, -- true = this step is finished, show the next
	button: boolean?, -- a "Got it" button (steps that only explain)
}

local gui: ScreenGui
local card: ImageLabel
local stepLabel: TextLabel
local titleLabel: TextLabel
local textLabel: TextLabel
local okButton: Style.Button

local current = 0 -- the step showing (0 = none)
local matchSeen = -1 -- the match the coach is running for
local acknowledged = false -- "Got it" pressed for the current step
local tideTurn = 0 -- the turn whose Tide the player has watched
local tideResult: string? = nil -- what happened to my ships in that Tide (read while its events were there)
local trustShown = false
local trustAcknowledged = false
local waiting = false -- phone-first: the card waits while the goal banner has the teaching strip (still "active")
local recheck = false -- a re-check of the wait is already scheduled
local seen: CoachProgress.Seen = {} -- finished lessons (from the player attribute TipsSeen)
local replaying = false -- this match teaches from lesson 1, whatever was finished
local replayNext = false -- Coach.replay(): the next match replays
local pendingStart: number? = nil -- the lesson this match starts at, once its moment comes (CoachProgress.canStart)

function Coach.enabled(): boolean
	local mode = Workspace:GetAttribute("DevTutorial")
	return TestBuild.devSwitches() and (mode == "on" or mode == "replay") -- Studio, or the private test copy
end

local function home(): Map.Island
	return Map.get(Map.home(math.max(MatchState.mySeat, 1))) :: Map.Island
end

local function hasMove(): boolean
	for _, order in MatchState.pendingMoves() do
		if order.kind == "move" then
			return true
		end
	end
	return false
end

local function amReady(): boolean
	local me = MatchState.seats[MatchState.mySeat]
	return me ~= nil and me.ready == true
end

-- What happened to my ships in the Tide I just watched, in one line.
local function result(): string
	local me = MatchState.mySeat
	for _, e in MatchState.events do
		if e.kind == "capture" and e.seat == me and e.island then
			local island = Map.get(e.island) :: Map.Island
			return `You took {island.name}. It pays you every turn from now on, and it counts towards the {Balance.WIN_ISLANDS} you need.`
		end
	end
	for _, e in MatchState.events do
		if e.kind == "bounce" and e.seat == me then
			return "Your ship was blocked. Equal strength stops both ships; a second ship supporting yours makes it stronger."
		end
	end
	return "Every ship moved at the same moment. At the end of each turn, every island pays its owner coin."
end

local STEPS: { Step } = {
	{
		title = "Your harbor",
		text = function()
			return `{home().name}, the island with the gold ring, is yours. It pays {Balance.INCOME.home} coin every turn. Tap it.`
		end,
		done = function()
			return Orders.selected == home().id or hasMove()
		end,
	},
	{
		title = "Give an order",
		text = function()
			return "Your ship is moored there. The glowing islands are one sea lane away: tap one to sail there."
		end,
		done = hasMove,
	},
	{
		title = "Press Ready",
		text = function()
			return "Orders are secret. When every captain is ready, all ships move at once."
		end,
		done = function()
			return amReady() or MatchState.phase ~= "orders"
		end,
	},
	{
		title = "The Tide",
		text = function()
			return "Watch: every ship moves at the same moment. The stronger side wins a fight; a tie stops both."
		end,
		done = function()
			return tideTurn > 0 and MatchState.phase == "orders"
		end,
	},
	{
		title = "What happened",
		text = function()
			return tideResult or result()
		end,
		done = function()
			return acknowledged
		end,
		button = true,
	},
}

-- Where the card sits: top middle, clear of the bay's middle. PC: at the top (the clock is top left, the coin plate
-- top right), below the offer card while one is up. Phone: under the clock, which sits top middle there.
local low = false -- phone-first: the card moved down because its target sits under the top strip
local function cardY(): number
	if PhoneFirst.active() then -- the teaching strip, top middle (or the bottom middle when its target is up there)
		return if low then Layout.height() - card.Size.Y.Offset - 8 else 8
	end
	if Layout.compact() then
		return 8 + math.round(96 * Layout.k()) + 8
	end
	return if #MatchState.offers > 0 then 8 + 130 else 8
end

-- The card is as tall as its words (and the button), measured once the text has been laid out.
local function resizeCard()
	if not card then
		return
	end
	-- Got it: at least 44 points tall on a phone (the HUD's 0.72 scale made it 29, too small to tap reliably)
	local bh = if Layout.compact() then math.ceil(44 / Layout.scale()) else 40
	okButton.frame.Size = UDim2.fromOffset(if Layout.compact() then 130 else 120, bh)
	local words = textLabel.TextBounds.Y
	card.Size = UDim2.fromOffset(Layout.middle(460), 58 + words + (if okButton.frame.Visible then bh + 22 else 18))
end

-- The label stays tall (a short label reports clipped text bounds) and the card follows the words' real height, also
-- when the text is laid out a frame later (the TextBounds signal, Coach.init).
local function fitHeight()
	textLabel.Size = UDim2.new(1, -36, 0, 400)
	resizeCard()
	task.defer(resizeCard)
end

local function show(index: number)
	current = index
	low = false -- each lesson starts in the top strip; pointNow moves it down if its target is up there
	acknowledged = false
	local step = STEPS[index]
	stepLabel.Text = `Lesson {index} of {#STEPS}`
	titleLabel.Text = step.title
	textLabel.Text = step.text()
	okButton.frame.Visible = step.button == true
	card.Visible = true
	fitHeight()
	local y = cardY()
	card.Position = UDim2.new(0.5, 0, 0, y + 12)
	card.ImageTransparency = 0.2
	TweenService:Create(card, TweenInfo.new(0.22, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
		Position = UDim2.new(0.5, 0, 0, y),
		ImageTransparency = 0,
	}):Play()
end

local function showTrust(kind: string?)
	trustShown = true
	current = -1
	stepLabel.Text = "Trust"
	if kind == "help" then
		titleLabel.Text = "A call for help"
		textLabel.Text = `A captain asks your ship to support theirs this turn: two ships beat one. Agree, and keep your word: a broken promise is public, and an Oathbreaker loses {Balance.BREAK_PENALTY} from their score.`
	else
		titleLabel.Text = "A peace offer"
		textLabel.Text = `Peace: no attacks on each other for {Balance.PEACE_TURNS} turns, and +{Balance.TRADE_COIN} coin each every turn it holds. You may break it, but everyone sees: an Oathbreaker loses {Balance.BREAK_PENALTY} from their score, and AI captains stop trusting them.`
	end
	okButton.frame.Visible = true
	card.Visible = true
	fitHeight()
	card.Position = UDim2.new(0.5, 0, 0, cardY())
end

-- Is the coach showing a card? (Ui/Tips holds its once-ever tips back meanwhile: one teaching card at a time.)
function Coach.active(): boolean
	return card ~= nil and (card.Visible or waiting)
end

local function hide()
	card.Visible = false
	current = 0
end

-- A finished lesson is saved like a tip (the TipSeen remote; the server takes only ids in shared/TipIds).
local function save(id: string)
	if seen[id] then
		return
	end
	seen[id] = true
	Remotes.get("TipSeen"):FireServer(id)
end

-- Teach again from lesson 1 in the next match (nothing saved is erased). For a later "Replay the lessons" button.
function Coach.replay()
	replayNext = true
end

local function updateInner()
	if not Coach.enabled() or not MatchState.inMatch() or MatchState.mySeat == 0 then
		if card.Visible then
			hide()
		end
		return
	end
	if MatchState.match ~= matchSeen then -- a new match (or a rejoin): start at the first lesson not finished
		matchSeen = MatchState.match
		tideTurn = 0
		tideResult = nil
		trustShown, trustAcknowledged = false, false
		replaying = replayNext or Workspace:GetAttribute("DevTutorial") == "replay"
		replayNext = false
		seen = CoachProgress.parse(Players.LocalPlayer:GetAttribute("TipsSeen"))
		pendingStart = CoachProgress.startAt(seen, replaying)
		if card.Visible then
			hide()
		end
	end
	if (MatchState.phase == "tide" or MatchState.phase == "report") and MatchState.board then
		tideTurn = MatchState.board.turn
		-- the Tide's events are only there during the Tide and the report: read what happened to me now
		if tideResult == nil and #MatchState.events > 0 then
			tideResult = result()
		end
	end
	if current == -1 then
		if trustAcknowledged or #MatchState.offers == 0 then
			save(CoachProgress.TRUST) -- read (or the offer answered): it never shows again
			hide()
		end
		return
	end
	if pendingStart and current == 0 then -- this match's first lesson, once its moment comes
		if CoachProgress.canStart(pendingStart, MatchState.phase, tideTurn > 0) then
			local first = pendingStart
			pendingStart = nil
			show(first)
			return
		end
	end
	if current > 0 then
		local step = STEPS[current]
		if step.done() then
			local id = CoachProgress.idOf(current)
			if id then
				save(id)
			end
			if current < #STEPS then
				show(current + 1)
			else
				hide()
			end
		elseif current == 5 then
			local line = tideResult or result()
			if textLabel.Text ~= line then
				textLabel.Text = line
				fitHeight()
			end
		end
	end
	-- the trust card: when the first offer is up and the first-turn lessons are done (checked after they move on, so
	-- an offer that came in during them shows straight after "Got it")
	if current == 0 and not trustShown and #MatchState.offers > 0 and CoachProgress.showTrust(seen, replaying) then
		showTrust(MatchState.offers[1].kind)
	end
end

-- Phone-first: a brass ring on the real control each lesson needs (Ui/PhoneHud draws it). Lesson 1 your harbor,
-- 2 a glowing neighbour (a free one first), 3 Ready, trust the Agree button. The card never covers its target.
local function pointNow()
	if not PhoneFirst.active() or not card or not card.Visible then
		PhoneFirst.pointAt(nil)
		return
	end
	local target: any = nil
	if current == 1 then
		local h = home()
		target = Vector3.new(h.x, 4, h.z)
	elseif current == 2 then
		local from = Orders.selected or home().id
		local board = MatchState.board
		local pick: string? = nil
		for _, id in Map.neighbours(from) do
			if board and board.owners[id] == 0 then
				pick = id
				break
			end
		end
		pick = pick or Map.neighbours(from)[1]
		local info = if pick then Map.get(pick) else nil
		target = if info then Vector3.new(info.x, 4, info.z) else nil
	elseif current == 3 then
		target = PhoneFirst.targets.Ready
	elseif current == -1 then
		target = PhoneFirst.targets.Agree
	end
	PhoneFirst.pointAt(target)
	-- never over its target: an island under the top strip sends the card to the bottom middle
	local wantLow = false
	if typeof(target) == "Vector3" then
		local p = Workspace.CurrentCamera:WorldToViewportPoint(target)
		local q = PhoneFirst.toHud(p.X, p.Y)
		wantLow = q.Y < 8 + card.Size.Y.Offset + 30 and math.abs(q.X - Layout.width() / 2) < card.Size.X.Offset / 2 + 30
	end
	if wantLow ~= low then
		low = wantLow
		card.Position = UDim2.new(0.5, 0, 0, cardY())
	end
end

local function update()
	updateInner()
	if PhoneFirst.active() and (Tips.goalShowing() or PhoneFirst.ledgerOpen) and current ~= 0 then
		card.Visible = false
		waiting = true
		if not recheck then -- one pending re-check at a time (each update while waiting used to add another loop)
			recheck = true
			task.delay(1, function()
				recheck = false
				update()
			end)
		end
	elseif waiting then
		waiting = false
		if current ~= 0 then
			card.Visible = true
		end
	end
	pointNow()
end

function Coach.init()
	local player = Players.LocalPlayer
	gui = Instance.new("ScreenGui")
	gui.Name = "Coach"
	gui.ResetOnSpawn = false
	gui.IgnoreGuiInset = false
	gui.DisplayOrder = 3 -- over the HUD, under the shop and the Rules card
	gui.ZIndexBehavior = Enum.ZIndexBehavior.Sibling
	local screen = Layout.attach(gui)

	card = Style.plate("CoachCard", UDim2.fromOffset(Layout.middle(460), 132), UDim2.new(0.5, 0, 0, 150), Vector2.new(0.5, 0))
	card.Visible = false
	card.Parent = screen
	PhoneFirst.targets.CoachCard = card
	stepLabel = Style.label("Step", "", 15, Style.TAN)
	stepLabel.Position = UDim2.fromOffset(18, 10)
	stepLabel.Size = UDim2.new(1, -36, 0, 18)
	stepLabel.Parent = card
	titleLabel = Style.label("Title", "", 24, Style.BRASS)
	titleLabel.FontFace = Style.FONT
	titleLabel.Position = UDim2.fromOffset(18, 28)
	titleLabel.Size = UDim2.new(1, -36, 0, 28)
	titleLabel.Parent = card
	textLabel = Style.label("Text", "", 17, Style.PARCHMENT)
	textLabel.FontFace = Style.FONT_REGULAR
	textLabel.TextWrapped = true
	textLabel.TextYAlignment = Enum.TextYAlignment.Top
	textLabel.Position = UDim2.fromOffset(18, 58)
	textLabel.Size = UDim2.new(1, -36, 1, -66)
	textLabel.Parent = card
	okButton = Style.button("GotIt", "Got it", UDim2.fromOffset(120, 40), Style.PARCHMENT)
	okButton.frame.AnchorPoint = Vector2.new(1, 1)
	okButton.frame.Position = UDim2.new(1, -14, 1, -12)
	okButton.frame.Visible = false
	okButton.face.Activated:Connect(function()
		if current == -1 then
			trustAcknowledged = true
		else
			acknowledged = true
		end
		update()
	end)
	okButton.frame.Parent = card
	textLabel:GetPropertyChangedSignal("TextBounds"):Connect(resizeCard)
	PhoneFirst.refreshCoach = update

	MatchState.onChanged(update)
	Orders.onChanged(update)
	Workspace:GetAttributeChangedSignal("DevTutorial"):Connect(function()
		matchSeen = -1
		update()
	end)
	-- the saved lessons can arrive after the match does (a rejoin straight into a match): skip what is finished
	player:GetAttributeChangedSignal("TipsSeen"):Connect(function()
		if replaying then
			return
		end
		seen = CoachProgress.parse(player:GetAttribute("TipsSeen"))
		local start = CoachProgress.startAt(seen, false)
		if current > 0 and (start == nil or start > current) then
			hide()
			pendingStart = start
		elseif current == 0 and pendingStart then
			pendingStart = start
		end
		update()
	end)
	gui.Parent = player:WaitForChild("PlayerGui")
end

return Coach
