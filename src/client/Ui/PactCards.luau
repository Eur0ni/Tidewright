--!strict
-- The pact cards (docs/PHASE2-SPEC.md 7.3, items 3 and 4), parchment with a wax seal:
--   Offer card: under the clock, one offer at a time ("1 more" as plain text, never a badge). Agree (green) / No.
--     It slides down from under the clock with a small paper flutter. Agree is grey + lock with the reason when the
--     offer can't be agreed right now. Cards only exist in the orders phase. On a screen too short for the card and
--     the island panel in the middle (the smallest phones, Ui/Layout), it's a narrower, taller card in the right column
--     under the coin plate (it covers the messages there while it's up), so the bay's middle stays clear.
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

local PactCards = {}

local OFFER_Y = 94 -- its seal (10 above the card) clears the clock (8 + 74)
-- The middle needs the card (OFFER_Y + 150), a gap and the island panel (150 + 12 from the bottom).
local SHORT = OFFER_Y + 150 + 12 + 162
local offerCard: Frame
local offerSeal: Frame
local offerText: TextLabel
local offerMore: TextLabel
local agreeButton: Style.Button
local noButton: Style.Button
local shownOffer: number? = nil

local confirmCard: Frame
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

local function seal(parent: Frame): Frame
	local s = Instance.new("Frame")
	s.Name = "Seal"
	s.Size = UDim2.fromOffset(34, 34)
	s.Position = UDim2.fromOffset(-8, -10)
	s.BorderSizePixel = 0
	s.ZIndex = 3
	Style.corner(s, 17)
	Style.stroke(s, Style.INK, 1.5)
	local shine = Instance.new("Frame") -- light from the top left
	shine.Size = UDim2.fromOffset(12, 8)
	shine.Position = UDim2.fromOffset(7, 6)
	shine.BackgroundColor3 = Color3.new(1, 1, 1)
	shine.BackgroundTransparency = 0.6
	shine.BorderSizePixel = 0
	shine.ZIndex = 4
	Style.corner(shine, 4)
	shine.Parent = s
	s.Parent = parent
	return s
end

local function parchment(name: string, size: UDim2): Frame
	local card = Instance.new("Frame")
	card.Name = name
	card.Size = size
	card.BackgroundColor3 = Style.PARCHMENT
	card.BorderSizePixel = 0
	card.ZIndex = 2
	card.Visible = false
	Style.corner(card)
	Style.stroke(card, Style.INK, 2)
	return card
end

local function body(card: Frame, height: number): TextLabel
	local t = Style.label("Text", "", Style.SMALL, Style.INK)
	t.FontFace = Style.FONT_REGULAR
	t.TextWrapped = true
	t.TextYAlignment = Enum.TextYAlignment.Top
	t.Position = UDim2.fromOffset(32, 12)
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
			return `{from} wants to keep the peace · 3 more turns · +{Balance.TRADE_COIN} coin each a turn`
		end
		return `{from} offers peace · 3 turns · +{Balance.TRADE_COIN} coin each a turn · neither of you sails into the other's islands`
	end
	local mine = Pacts.helperShip(board, MatchState.mySeat, offer.ship :: number, offer.island :: string, MatchState.pendingMoves())
	local at = if mine and board.ships[mine] then islandName(board.ships[mine].at) else "?"
	return `{from} asks for help taking {islandName(offer.island)}. Your ship at {at} would support it (its order changes).`
end

-- The card's place and shape: under the clock (360 x 150), or on a short screen the right column (240 x 200: the text
-- wraps to more lines, "1 more" under it, No and Agree side by side).
local function offerShort(): boolean
	return Layout.height() < SHORT
end

local function offerAt(dy: number): UDim2
	if offerShort() then
		local y = if Layout.topRowRoom() then 96 else 146 -- the seal clears the coin plate (or the Rules button under it)
		return UDim2.new(1, -10, 0, y + dy)
	end
	return UDim2.new(0.5, 0, 0, OFFER_Y + dy)
end

local function shapeOffer()
	local short = offerShort()
	offerCard.AnchorPoint = Vector2.new(if short then 1 else 0.5, 0)
	offerCard.Size = if short then UDim2.fromOffset(240, 200) else UDim2.fromOffset(360, 150)
	offerText.Size = UDim2.new(1, -44, 0, if short then 92 else 58)
	offerMore.Position = if short then UDim2.new(0, 32, 0, 106) else UDim2.new(0, 14, 1, -40)
	noButton.frame.Position = if short then UDim2.new(1, -136, 1, -10) else UDim2.new(1, -164, 1, -10)
	noButton.frame.Size = UDim2.fromOffset(if short then 84 else 90, 64)
	agreeButton.frame.Size = UDim2.fromOffset(if short then 116 else 140, 64)
	if offerCard.Visible then
		offerCard.Position = offerAt(0)
	end
end

local function showOffer()
	local offers = MatchState.offers
	local offer = if MatchState.phase == "orders" then offers[1] else nil
	if not offer then
		offerCard.Visible = false
		shownOffer = nil
		return
	end
	offerText.Text = offerWords(offer)
	offerSeal.BackgroundColor3 = Seats.color(offer.from)
	offerMore.Text = if #offers > 1 then `{#offers - 1} more` else ""
	local why = blocked(offer)
	agreeButton.setText(if why then `🔒 {why}` else "Agree")
	agreeButton.setColor(if why then Style.LOCKED else Style.GREEN)
	agreeButton.face.TextSize = if why then Style.SMALL else Style.MID
	agreeButton.face.TextWrapped = true
	if shownOffer ~= offer.id then
		shownOffer = offer.id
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

local function answer(yes: boolean)
	local offer = MatchState.offers[1]
	if not offer then
		return
	end
	if yes and blocked(offer) then
		-- A refusal says why: the button shakes.
		local f = agreeButton.frame
		local x = f.Position
		TweenService:Create(f, TweenInfo.new(0.05, Enum.EasingStyle.Linear, Enum.EasingDirection.InOut, 3, true), {
			Position = x + UDim2.fromOffset(6, 0),
		}):Play()
		return
	end
	Remotes.get("AnswerPact"):FireServer(offer.id, yes)
	offerCard.Visible = false
end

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
	confirmCard.Visible = true
	-- Settles like a wax seal.
	confirmScale.Scale = 1.08
	TweenService:Create(confirmScale, TweenInfo.new(0.15, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), { Scale = 1 }):Play()
end

function PactCards.init(gui: GuiObject) -- the HUD's Screen frame (Ui/Layout)
	-- The offer card.
	offerCard = parchment("OfferCard", UDim2.fromOffset(360, 150))
	offerCard.AnchorPoint = Vector2.new(0.5, 0)
	offerCard.Position = UDim2.new(0.5, 0, 0, OFFER_Y)
	offerSeal = seal(offerCard)
	offerText = body(offerCard, 58)
	offerMore = Style.label("More", "", Style.SMALL, Style.WOOD)
	offerMore.FontFace = Style.FONT_REGULAR
	offerMore.Position = UDim2.new(0, 14, 1, -40)
	offerMore.Size = UDim2.fromOffset(70, 20)
	offerMore.ZIndex = 3
	offerMore.Parent = offerCard
	noButton = Style.button("No", "No", UDim2.fromOffset(90, 64), Style.WOOD, Style.PARCHMENT)
	noButton.frame.AnchorPoint = Vector2.new(1, 1)
	noButton.frame.Position = UDim2.new(1, -164, 1, -10)
	noButton.frame.ZIndex = 3
	noButton.face.ZIndex = 3
	noButton.face.Activated:Connect(function()
		answer(false)
	end)
	noButton.frame.Parent = offerCard
	agreeButton = Style.button("Agree", "Agree", UDim2.fromOffset(140, 64), Style.GREEN)
	agreeButton.frame.AnchorPoint = Vector2.new(1, 1)
	agreeButton.frame.Position = UDim2.new(1, -12, 1, -10)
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
	confirmCard = parchment("ConfirmCard", UDim2.fromOffset(420, 160))
	confirmCard.AnchorPoint = Vector2.new(0.5, 1)
	confirmCard.Position = UDim2.new(0.5, 0, 1, -12)
	confirmCard.ZIndex = 5
	confirmScale = Instance.new("UIScale")
	confirmScale.Parent = confirmCard
	local s = seal(confirmCard)
	s.BackgroundColor3 = Color3.fromRGB(128, 40, 32)
	confirmText = body(confirmCard, 70)
	breakButton = Style.button("Break", "Break it", UDim2.fromOffset(150, 64), Style.WOOD_DARK, Color3.fromRGB(214, 120, 96))
	breakButton.frame.AnchorPoint = Vector2.new(0, 1)
	breakButton.frame.Position = UDim2.new(0, 14, 1, -10)
	breakButton.face.Activated:Connect(function()
		local yes = onBreak
		PactCards.closeConfirm()
		if yes then
			yes()
		end
	end)
	breakButton.frame.Parent = confirmCard
	keepButton = Style.button("Keep", "Keep peace", UDim2.fromOffset(170, 64), Style.GREEN)
	keepButton.frame.AnchorPoint = Vector2.new(1, 1)
	keepButton.frame.Position = UDim2.new(1, -14, 1, -10)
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
	showOffer()
end

return PactCards
