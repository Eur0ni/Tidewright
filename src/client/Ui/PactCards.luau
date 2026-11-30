--!strict
-- The pact cards (docs/PHASE2-SPEC.md 7.3, items 3 and 4), parchment with a wax seal (Ui/Skin textures, Jakub's mockup):
--   Offer card: top middle between the clock and the coin plate, one offer at a time ("1 more" as plain text, never a
--     badge), the seal in the offering captain's colour. Agree (green) / No. It slides down from the top with a small
--     paper flutter. Agree is grey + lock with the reason when the offer can't be agreed right now. Cards only exist
--     in the orders phase. On a phone or a narrow screen (Layout.offerOnTop is false) it's a taller card in the right
--     column under the coin plate (it covers the messages there while it's up), so the bay's middle stays clear.
--   Confirm card: rises where the island panel sits before an order breaks a pact. Keep (green, the default) or
--     Break it. It settles like a wax seal (scale 1.08 -> 1).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Pacts = require(ReplicatedStorage.Shared.Pacts)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local Seats = require(ReplicatedStorage.Shared.Config.Seats)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local SoundLevels = require(ReplicatedStorage.Shared.SoundLevels)
local MatchState = require(script.Parent.Parent.Match.MatchState)
local Orders = require(script.Parent.Parent.Match.Orders)
local Style = require(script.Parent.Style)
local Layout = require(script.Parent.Layout)
local Skin = require(script.Parent.Skin)
local PhoneFirst = require(script.Parent.PhoneFirst)
local AnswerGuard = require(script.Parent.AnswerGuard)

local PactCards = {}

local offerCard: ImageLabel
local offerSeal: ImageLabel
local offerDivider: Frame
local offerText: TextLabel
local offerMore: TextLabel
local agreeButton: Style.Button
local noButton: Style.Button
local shownOffer: number? = nil
local allowAnswer = AnswerGuard.new(3) -- one answer per offer, even after a double tap
-- a card never opens under the finger that just answered, and ignores taps in its first moment (both HUDs' cards)
local gate = AnswerGuard.card(0.6)

local confirmCard: ImageLabel
local confirmScale: UIScale
local confirmText: TextLabel
local keepButton: Style.Button
local breakButton: Style.Button
local onBreak: (() -> ())? = nil

local function name(seat: number): string
	local info = MatchState.seats[seat]
	return if info then info.name else `Captain {seat}`
end

local function islandName(id: string?): string
	local info = if id then Map.get(id) else nil
	return if info then info.name else "?"
end

local function seal(parent: GuiObject, colour: Color3): ImageLabel
	local s = Skin.seal(66, colour)
	s.ZIndex = 3
	s.Parent = parent
	return s
end

local function parchment(name: string, size: UDim2): ImageLabel
	local card = Skin.card(name, size)
	card.ZIndex = 2
	card.Visible = false
	return card
end

local function body(card: GuiObject, height: number): TextLabel
	local t = Style.label("Text", "", Style.MID, Skin.INK)
	t.TextWrapped = true
	t.TextScaled = true
	local fitText = Instance.new("UITextSizeConstraint")
	fitText.Name = "Fit"
	fitText.MaxTextSize = 24
	fitText.MinTextSize = 12
	fitText.Parent = t
	t.Size = UDim2.new(1, -44, 0, height)
	t.ZIndex = 3
	t.Parent = card
	return t
end

-- Why this offer can't be agreed now, or nil.
local function blocked(offer: Pacts.Offer): string?
	local board = MatchState.board
	if not board then
		return "No match"
	end
	local ok, reason
	if offer.kind == "peace" then
		ok, reason = Pacts.checkPeace(board, offer.from, MatchState.mySeat)
	else
		ok, reason = Pacts.checkHelp(board, offer.from, offer.ship :: number, offer.island :: string, MatchState.mySeat)
	end
	return if ok then nil else reason
end

local function offerWords(offer: Pacts.Offer): string
	local board = MatchState.board :: Rules.Board
	local from = name(offer.from)
	if offer.kind == "peace" then
		if Pacts.peaceBetween(board, offer.from, MatchState.mySeat) then
			return `{from} wants to keep the peace · 3 more turns · +{Balance.TRADE_COIN} each`
		end
		return `{from} offers peace · 3 turns · +{Balance.TRADE_COIN} each`
	end
	local mine = Pacts.helperShip(board, MatchState.mySeat, offer.ship :: number, offer.island :: string, MatchState.pendingMoves())
	local at = if mine and board.ships[mine] then islandName(board.ships[mine].at) else "?"
	return `{from} asks for help taking {islandName(offer.island)} · your ship at {at} would support it`
end

-- The card's place and shape (times Layout.k on a phone): top middle 578 x 106 between the clock (10 + 266) and the coin
-- plate (404 + 10), or the right column under the coin plate, 404 x 170 (the words wrap to two lines, buttons below).
local function px(v: number): number
	return math.round(v * Layout.k())
end

local function offerAt(dy: number): UDim2
	if Layout.offerOnTop() then
		local left, right = 10 + 266, Layout.width() - 10 - 404
		return UDim2.new(0, math.round((left + right) / 2), 0, 4 + dy)
	end
	return UDim2.new(1, -10, 0, 8 + px(61) + 8 + dy)
end

local function shapeOffer()
	local onTop = Layout.offerOnTop()
	offerCard.AnchorPoint = Vector2.new(if onTop then 0.5 else 1, 0)
	if onTop then
		offerCard.Size = UDim2.fromOffset(578, 106)
		offerSeal.Size = UDim2.fromOffset(74, 74)
		offerSeal.Position = UDim2.fromOffset(20, 16)
		offerText.Position = UDim2.fromOffset(104, 10)
		offerText.Size = UDim2.new(1, -120, 0, 36)
		noButton.frame.AnchorPoint = Vector2.zero
		noButton.frame.Position = UDim2.fromOffset(162, 50)
		noButton.frame.Size = UDim2.fromOffset(118, 42)
		offerDivider.Visible = true
		offerDivider.Position = UDim2.fromOffset(300, 53)
		agreeButton.frame.AnchorPoint = Vector2.zero
		agreeButton.frame.Position = UDim2.fromOffset(320, 50)
		agreeButton.frame.Size = UDim2.fromOffset(139, 42)
		offerMore.Position = UDim2.fromOffset(470, 60)
		offerMore.Size = UDim2.fromOffset(90, 22)
	else
		offerCard.Size = UDim2.fromOffset(px(404), px(170))
		offerSeal.Size = UDim2.fromOffset(px(66), px(66))
		offerSeal.Position = UDim2.fromOffset(px(14), px(14))
		offerText.Position = UDim2.fromOffset(px(90), px(12))
		offerText.Size = UDim2.new(1, -px(104), 0, px(78))
		noButton.frame.AnchorPoint = Vector2.new(0, 1)
		noButton.frame.Position = UDim2.new(0, px(90), 1, -px(16))
		noButton.frame.Size = UDim2.fromOffset(px(118), px(46))
		offerDivider.Visible = false
		agreeButton.frame.AnchorPoint = Vector2.new(1, 1)
		agreeButton.frame.Position = UDim2.new(1, -px(16), 1, -px(16))
		agreeButton.frame.Size = UDim2.fromOffset(px(150), px(46))
		offerMore.Position = UDim2.fromOffset(px(14), px(92))
		offerMore.Size = UDim2.fromOffset(px(70), px(20))
	end
	local fitText = offerText:FindFirstChild("Fit") :: UITextSizeConstraint
	fitText.MaxTextSize = if onTop then 27 else px(21)
	noButton.face.TextSize = if onTop then 26 else px(21)
	if offerCard.Visible then
		offerCard.Position = offerAt(0)
	end
end

local function showOffer()
	if PhoneFirst.active() then -- the phone-first HUD shows offers in its own card (Ui/PhoneHud)
		offerCard.Visible = false
		shownOffer = nil
		return
	end
	local offers = MatchState.offers
	local offer = if MatchState.phase == "orders" then offers[1] else nil
	if not offer then
		offerCard.Visible = false
		shownOffer = nil
		return
	end
	offerText.Text = offerWords(offer)
	offerSeal.ImageColor3 = Seats.color(offer.from)
	offerMore.Text = if #offers > 1 then `{#offers - 1} more` else ""
	local why = blocked(offer)
	agreeButton.setText(if why then `🔒 {why}` else "Agree")
	agreeButton.setColor(if why then Style.LOCKED else Style.GREEN)
	agreeButton.face.TextSize = if why then Style.SMALL else (if Layout.offerOnTop() then 26 else px(21))
	agreeButton.face.TextWrapped = true
	if shownOffer ~= offer.id then
		local wait = gate.waitBeforeOpen(os.clock())
		if wait > 0 then -- just answered another offer: this one opens a moment later, never under the same click
			offerCard.Visible = false
			task.delay(wait + 0.05, showOffer)
			return
		end
		shownOffer = offer.id
		gate.opened(os.clock())
		offerCard.Visible = true
		-- Slides down from under the clock, with a small paper flutter and a soft rustle.
		SoundLevels.play("Paper", 0.35)
		shapeOffer()
		offerCard.Position = offerAt(-36)
		offerCard.Rotation = -3
		TweenService:Create(offerCard, TweenInfo.new(0.2, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
			Position = offerAt(0),
			Rotation = 0,
		}):Play()
	end
end

-- Returns true when the answer went to the server.
local function answer(yes: boolean): boolean
	local offer = MatchState.offers[1]
	if not offer then
		return false
	end
	if not gate.acceptsTap(os.clock()) then
		return false -- the card only just opened, or another offer was only just answered: a stray second tap
	end
	if yes and blocked(offer) then
		-- A refusal says why: the button shakes.
		local f = agreeButton.frame
		local x = f.Position
		TweenService:Create(f, TweenInfo.new(0.05, Enum.EasingStyle.Linear, Enum.EasingDirection.InOut, 3, true), {
			Position = x + UDim2.fromOffset(6, 0),
		}):Play()
		return false
	end
	if not allowAnswer(offer.id, os.clock()) then
		return false -- a second tap on the same offer before the server's reply arrived
	end
	Remotes.get("AnswerPact"):FireServer(offer.id, yes)
	gate.answered(os.clock())
	offerCard.Visible = false
	return true
end
-- for the phone-first HUD's own offer card (Ui/PhoneHud): the same words, the same checks, the same answer
PactCards.answer = answer
PactCards.gate = gate
PactCards.words = offerWords
PactCards.blocked = blocked

function PactCards.closeConfirm()
	confirmCard.Visible = false
	onBreak = nil
end

function PactCards.isConfirming(): boolean
	return confirmCard.Visible
end

-- Before an order breaks `pact`: ask. `yes` sends the order anyway.
function PactCards.confirm(pact: Pacts.Pact, yes: () -> ())
	local me = MatchState.mySeat
	local other = if pact.a == me then pact.b else pact.a
	if pact.kind == "peace" then
		confirmText.Text = `Break your peace with {name(other)}? Sending a ship into their island breaks it, even if it `
			.. `bounces. You'll be marked Oathbreaker: -{Balance.BREAK_PENALTY} from your score for the rest of the match.`
		keepButton.setText("Keep peace")
	else
		confirmText.Text = `Break your promise to {name(other)}? You'll be marked Oathbreaker: -{Balance.BREAK_PENALTY} from your score.`
		keepButton.setText("Keep promise")
	end
	onBreak = yes
	local map = PhoneFirst.rects.map
	if PhoneFirst.active() and map then -- the middle of the free bay, clear of the Ship's Log and Ready
		local c = PhoneFirst.toHud(map.x + map.w / 2, map.y + map.h / 2)
		confirmCard.AnchorPoint = Vector2.new(0.5, 0.5)
		confirmCard.Position = UDim2.fromOffset(c.X, c.Y)
		confirmCard.Size = UDim2.fromOffset(450, 180)
	else
		confirmCard.AnchorPoint = Vector2.new(0.5, 1)
		confirmCard.Position = UDim2.new(0.5, 0, 1, -12)
		confirmCard.Size = UDim2.fromOffset(520, 170)
	end
	confirmCard.Visible = true
	-- Settles like a wax seal.
	confirmScale.Scale = 1.08
	TweenService:Create(confirmScale, TweenInfo.new(0.15, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Scale = 1 }):Play()
end

function PactCards.init(gui: GuiObject) -- the HUD's Screen frame (Ui/Layout)
	-- The offer card.
	offerCard = parchment("OfferCard", UDim2.fromOffset(578, 106))
	offerSeal = seal(offerCard, Style.BRASS)
	offerText = body(offerCard, 36)
	offerText.TextXAlignment = Enum.TextXAlignment.Center
	offerMore = Style.label("More", "", Style.SMALL, Skin.INK)
	offerMore.FontFace = Style.FONT_REGULAR
	offerMore.ZIndex = 3
	offerMore.Parent = offerCard
	noButton = Style.button("No", "No", UDim2.fromOffset(118, 42), Style.WOOD, Style.PARCHMENT)
	noButton.frame.ZIndex = 3
	noButton.face.ZIndex = 3
	noButton.face.Activated:Connect(function()
		answer(false)
	end)
	noButton.frame.Parent = offerCard
	offerDivider = Instance.new("Frame")
	offerDivider.Name = "Divider"
	offerDivider.BackgroundColor3 = Color3.fromRGB(92, 70, 48)
	offerDivider.BorderSizePixel = 0
	offerDivider.Size = UDim2.fromOffset(2, 36)
	offerDivider.ZIndex = 3
	offerDivider.Parent = offerCard
	agreeButton = Style.button("Agree", "Agree", UDim2.fromOffset(139, 42), Style.GREEN)
	agreeButton.frame.ZIndex = 3
	agreeButton.face.ZIndex = 3
	agreeButton.face.Activated:Connect(function()
		answer(true)
	end)
	agreeButton.frame.Parent = offerCard
	shapeOffer()
	Layout.onChanged(shapeOffer)
	offerCard.Parent = gui

	-- The confirm card (where the island panel sits).
	confirmCard = parchment("ConfirmCard", UDim2.fromOffset(520, 170))
	confirmCard.AnchorPoint = Vector2.new(0.5, 1)
	confirmCard.Position = UDim2.new(0.5, 0, 1, -12)
	confirmCard.ZIndex = 5
	confirmScale = Instance.new("UIScale")
	confirmScale.Parent = confirmCard
	local s = seal(confirmCard, Color3.fromRGB(150, 48, 40)) -- a red seal: an oath
	s.Size = UDim2.fromOffset(60, 60)
	s.Position = UDim2.fromOffset(16, 14)
	confirmText = body(confirmCard, 80)
	confirmText.Position = UDim2.fromOffset(88, 14)
	confirmText.Size = UDim2.new(1, -104, 0, 80)
	local fitConfirm = confirmText:FindFirstChild("Fit") :: UITextSizeConstraint
	fitConfirm.MaxTextSize = 18
	breakButton = Style.button("Break", "Break it", UDim2.fromOffset(150, 50), Style.WOOD_DARK, Color3.fromRGB(231, 140, 112))
	breakButton.frame.AnchorPoint = Vector2.new(0, 1)
	breakButton.frame.Position = UDim2.new(0, 88, 1, -16)
	breakButton.face.Activated:Connect(function()
		local yes = onBreak
		PactCards.closeConfirm()
		if yes then
			yes()
		end
	end)
	breakButton.frame.Parent = confirmCard
	keepButton = Style.button("Keep", "Keep peace", UDim2.fromOffset(180, 50), Style.GREEN)
	keepButton.frame.AnchorPoint = Vector2.new(1, 1)
	keepButton.frame.Position = UDim2.new(1, -18, 1, -16)
	keepButton.face.Activated:Connect(PactCards.closeConfirm)
	keepButton.frame.Parent = confirmCard
	confirmCard.Parent = gui

	Orders.confirm = PactCards.confirm
	MatchState.onChanged(function()
		if MatchState.phase ~= "orders" then
			PactCards.closeConfirm()
		end
		showOffer()
	end)
	PhoneFirst.onChanged(showOffer) -- the phone-first switch or the screen changed: one offer card, never two
	showOffer()
end

return PactCards
