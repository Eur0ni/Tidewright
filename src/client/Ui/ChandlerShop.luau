--!strict
-- The Chandler's Ledger: the lobby's cosmetics shop (docs/DESIGN.md 2.1 and 7), a leather shop book on the Chandler's
-- counter, rebuilt part by part from Jakub's ChatGPT pictures (prototypes/chandler-shop: the references, the cutting
-- scripts, the comparison). Textures uploaded from Jakub's Studio on 28 Nov 2026.
--   Shop.build(parent, options) -> Ledger   draws it inside a full-screen frame (laid out at 1366 x 768, scaled to fit)
--   ledger.open() / ledger.close()         the opening: the closed book rises, its cover folds over the spine and
--                                           lands on the left, the ribbons drop in; closing: the book sinks away
--   ledger.markOwned(id)                   after the server sold it: OWNED and the wax seal "Yours" stamp the card
--   ledger.note(text)                      one line of ink under Buy ("not enough Silver", "soon")
-- The items are placeholders (Shop.DEMO, the Sails page) until the server has the cosmetics list, Silver on the player
-- and a BuyCosmetic remote (Notes for Claude in docs/DESIGN.md); the pictures are ChatGPT's paintings until the
-- preview shows the player's own ship.

local TweenService = game:GetService("TweenService")

local Style = require(script.Parent.Style)
local Skin = require(script.Parent.Skin)

local Shop = {}

Shop.IMAGE = {
	bookOpen = "rbxassetid://118471060582968",
	bookClosed = "rbxassetid://101246027500128",
	cardBlank = "rbxassetid://103634791676241",
	cardLocked = "rbxassetid://95701029766092",
	owned = "rbxassetid://92281260085169",
	seal = "rbxassetid://85556507426191",
	priceTag = "rbxassetid://78883860609855",
	corner = "rbxassetid://131578343935049",
	close = "rbxassetid://106868049907321",
	buy = "rbxassetid://98528728632052",
	buyPressed = "rbxassetid://97789388492770",
}
local RIBBONS: { { name: string, image: string } } = {
	{ name = "Sails", image = "rbxassetid://128300553195254" },
	{ name = "Hull", image = "rbxassetid://127491645618307" },
	{ name = "Figureheads", image = "rbxassetid://128051779436070" },
	{ name = "Lanterns", image = "rbxassetid://137116888222267" },
	{ name = "Banners", image = "rbxassetid://113993991465355" },
}

export type Item = {
	id: string,
	category: string, -- a ribbon's name: Sails, Hull, Figureheads, Lanterns, Banners
	name: string,
	line: string,
	price: number,
	picture: string, -- the painting, shown whole on the left page
	focus: number?, -- where the card's window into the painting sits, 0 = left edge, 1 = right edge (0.5 if nil)
	state: string, -- "owned" | "buy" | "locked"
	reason: string?,
}

-- One painting per item from Jakub's ChatGPT art pack (29 Nov 2026; cut by prototypes/chandler-shop/tools/cut-items.js,
-- uploaded from Jakub's Studio). Crimson Canvas is the template the others were painted from.
local PICTURE: { [string]: string } = {
	["sails-plain"] = "rbxassetid://102408547030554",
	["sails-crimson"] = "rbxassetid://94817498168740",
	["sails-striped"] = "rbxassetid://85325064175930",
	["sails-night"] = "rbxassetid://101531133985603",
	["sails-charter"] = "rbxassetid://80850545497056",
	["sails-gull"] = "rbxassetid://74037416775730",
	["hull-tarred"] = "rbxassetid://92116422101989",
	["hull-white"] = "rbxassetid://110227809131315",
	["hull-green"] = "rbxassetid://101353558862940",
	["hull-copper"] = "rbxassetid://76014164367990",
	["hull-blue"] = "rbxassetid://105714045679007",
	["hull-ember"] = "rbxassetid://135544653308760",
	["fig-plain"] = "rbxassetid://132234762058602",
	["fig-gull"] = "rbxassetid://73593468214409",
	["fig-serpent"] = "rbxassetid://121126921612264",
	["fig-whale"] = "rbxassetid://82668062170652",
	["fig-lady"] = "rbxassetid://131906771534652",
	["fig-kraken"] = "rbxassetid://77734660560595",
	["lantern-brass"] = "rbxassetid://122405678752623",
	["lantern-green"] = "rbxassetid://116638563745524",
	["lantern-red"] = "rbxassetid://110977269075151",
	["lantern-moon"] = "rbxassetid://89202286560273",
	["lantern-twin"] = "rbxassetid://114224627633717",
	["lantern-storm"] = "rbxassetid://82386601620341",
	["banner-plain"] = "rbxassetid://73512088139704",
	["banner-gull"] = "rbxassetid://115529403961935",
	["banner-anchor"] = "rbxassetid://91668262835664",
	["banner-compass"] = "rbxassetid://94192870961083",
	["banner-oars"] = "rbxassetid://77481806816149",
	["banner-lighthouse"] = "rbxassetid://94210587848499",
}

-- The demo stock (prices from docs/DESIGN.md 3.2: sails 800, hulls and figureheads 2,000, lanterns and banners 300).
-- The first of each page is what every ship has from the start. Until the server sends Config/Cosmetics.
type Extra = { focus: number?, reason: string? }
local function item(category: string, id: string, name: string, line: string, price: number, state: string, extra: Extra?): Item
	return {
		category = category,
		id = id,
		name = name,
		line = line,
		price = price,
		picture = PICTURE[id] or "",
		focus = extra and extra.focus,
		state = state,
		reason = extra and extra.reason,
	}
end
local BOW: Extra = { focus = 0.62 } -- figureheads, lanterns and banners sit right of the middle
Shop.DEMO = {
	item("Sails", "sails-plain", "Plain Canvas", "Undyed sailcloth", 0, "owned"),
	item("Sails", "sails-crimson", "Crimson Canvas", "Sails dyed in harbor red", 800, "buy", { focus = 0.45 }),
	item("Sails", "sails-striped", "Striped Storm", "Blue and cream, storm stripes", 800, "buy"),
	item("Sails", "sails-night", "Night Sails", "Black canvas for dark waters", 800, "buy"),
	item("Sails", "sails-charter", "Charter Sails", "Sea green, a gold edge, a compass", 0, "locked", { reason = "Harbor Charter" }),
	item("Sails", "sails-gull", "Gull Sails", "A gull painted on cream", 800, "buy"),
	item("Hull", "hull-tarred", "Tarred Oak", "Dark oak, sealed with tar", 0, "owned"),
	item("Hull", "hull-white", "Whitewashed", "Pale boards, worn by salt", 2000, "buy"),
	item("Hull", "hull-green", "Harbor Green", "Painted the harbor's green", 2000, "buy"),
	item("Hull", "hull-copper", "Copper Bottom", "Green copper below the waterline", 2000, "buy"),
	item("Hull", "hull-blue", "Blue and Brass", "Navy boards, brass nails", 0, "locked", { reason = "Sea Chest" }),
	item("Hull", "hull-ember", "Ember Black", "A black hull, one red stripe", 2000, "buy"),
	item("Figureheads", "fig-plain", "Plain Bow", "A carved scroll", 0, "owned", BOW),
	item("Figureheads", "fig-gull", "The Gull", "A white gull, wings swept back", 2000, "buy", { focus = 0.55 }),
	item("Figureheads", "fig-serpent", "Sea Serpent", "Green coils round the bow", 2000, "buy", BOW),
	item("Figureheads", "fig-whale", "The Whale", "A sperm whale carved in oak", 2000, "buy", { focus = 0.66 }),
	item("Figureheads", "fig-lady", "Lady of the Lantern", "She lights the way home", 2000, "buy", BOW),
	item("Figureheads", "fig-kraken", "The Kraken", "Arms wrapped round the bow", 2000, "buy", BOW),
	item("Lanterns", "lantern-brass", "Brass Lantern", "Warm light, polished brass", 0, "owned", { focus = 0.66 }),
	item("Lanterns", "lantern-green", "Sea Green", "Green glass, a cool glow", 300, "buy", { focus = 0.68 }),
	item("Lanterns", "lantern-red", "Harbor Red", "Red glass, a deep glow", 300, "buy", { focus = 0.68 }),
	item("Lanterns", "lantern-moon", "Moonlight", "A cold silver light", 300, "buy", { focus = 0.66 }),
	item("Lanterns", "lantern-twin", "Twin Lanterns", "Two lights on the stern", 500, "buy", BOW),
	item("Lanterns", "lantern-storm", "Storm Lantern", "Caged glass for rough nights", 300, "buy", { focus = 0.38 }),
	item("Banners", "banner-plain", "Plain Pennant", "A cream swallow-tail", 0, "owned", BOW),
	item("Banners", "banner-gull", "Gull and Wave", "A gull over one blue wave", 300, "buy", BOW),
	item("Banners", "banner-anchor", "Anchor", "A dark anchor on cream", 300, "buy", BOW),
	item("Banners", "banner-compass", "Compass Rose", "Eight points on deep blue", 300, "buy", BOW),
	item("Banners", "banner-oars", "Crossed Oars", "Two oars on green", 300, "buy", BOW),
	item("Banners", "banner-lighthouse", "Lighthouse", "Flown by admirals", 0, "locked", { focus = 0.62, reason = "Admiral badge" }),
}

local INK = Skin.INK
local W, H = 1366, 768

local function img(name: string, image: string, size: UDim2, pos: UDim2, parent: Instance): ImageLabel
	local i = Instance.new("ImageLabel")
	i.Name = name
	i.BackgroundTransparency = 1
	i.Image = image
	i.Size = size
	i.Position = pos
	i.Parent = parent
	return i
end

local function sliced(i: ImageLabel | ImageButton, center: Rect, scale: number)
	i.ScaleType = Enum.ScaleType.Slice
	i.SliceCenter = center
	i.SliceScale = scale
end

local function text(name: string, s: string, size: number, color: Color3, pos: UDim2, box: UDim2, parent: Instance, font: Font?): TextLabel
	local l = Style.label(name, s, size, color)
	l.FontFace = font or Style.FONT
	l.TextXAlignment = Enum.TextXAlignment.Center
	l.Position = pos
	l.Size = box
	l.Parent = parent
	return l
end

-- 1240 -> "1,240"
local function commas(n: number): string
	local s = tostring(math.floor(n))
	while true do
		local done
		s, done = string.gsub(s, "^(-?%d+)(%d%d%d)", "%1,%2")
		if done == 0 then
			return s
		end
	end
end

local function coinTag(parent: Instance, price: number, pos: UDim2, size: Vector2, fontSize: number): ImageLabel
	local tag = img("PriceTag", Shop.IMAGE.priceTag, UDim2.fromOffset(size.X, size.Y), pos, parent)
	sliced(tag, Rect.new(24, 20, 215, 70), size.Y / 90)
	local coin = Skin.icon("coin", math.round(size.Y * 0.78))
	coin.AnchorPoint = Vector2.new(0, 0.5)
	coin.Position = UDim2.new(0, math.round(size.Y * 0.32), 0.5, 0)
	coin.Parent = tag
	text("Price", commas(price), fontSize, Skin.CREAM, UDim2.new(0, size.Y * 1.05, 0, 0), UDim2.new(1, -size.Y * 1.3, 1, 0), tag)
	return tag
end

export type Ledger = {
	root: Frame,
	open: () -> (),
	close: () -> (),
	isOpen: () -> boolean,
	select: (Item) -> (),
	markOwned: (string) -> (),
	note: (string) -> (),
}

export type Options = {
	silver: () -> number?, -- the player's Silver, or nil while the server doesn't send it
	onBuy: (Item) -> (), -- Buy was pressed for this item
	onClose: (() -> ())?,
	-- optional: draw this item in the big preview (it gets the preview frame); true = drawn, so the painting hides.
	-- Used by the v2 ship test (Ui/ShipPreview); nil or false keeps the painting.
	preview: ((holder: ImageLabel, item: Item) -> boolean)?,
}

function Shop.build(parent: GuiObject, options: Options): Ledger
	local root = Instance.new("Frame")
	root.Name = "ChandlerShop"
	root.BackgroundTransparency = 1
	root.Size = UDim2.fromScale(1, 1)
	root.Parent = parent
	local dim = Instance.new("Frame") -- the lobby behind, darkened so the book stands out
	dim.Name = "Dim"
	dim.BackgroundColor3 = Color3.new(0, 0, 0)
	dim.BackgroundTransparency = 0.25
	dim.BorderSizePixel = 0
	dim.Size = UDim2.fromScale(1, 1)
	dim.Parent = root
	-- everything is laid out at 1366 x 768 and scaled to fit the screen
	local stage = Instance.new("Frame")
	stage.Name = "Stage"
	stage.BackgroundTransparency = 1
	stage.AnchorPoint = Vector2.new(0.5, 0.5)
	stage.Position = UDim2.fromScale(0.5, 0.5)
	stage.Size = UDim2.fromOffset(W, H)
	stage.Parent = root
	local fit = Instance.new("UIScale")
	fit.Parent = stage
	local function refit()
		local abs = root.AbsoluteSize
		if abs.X > 0 then
			fit.Scale = math.min(abs.X / W, abs.Y / H)
		end
	end
	root:GetPropertyChangedSignal("AbsoluteSize"):Connect(refit)
	refit()

	-- the plates above the book
	local brand = Style.plate("Brand", UDim2.fromOffset(278, 65), UDim2.fromOffset(15, 10))
	brand.Parent = stage
	text("Name", "TIDEWRIGHT", 34, Skin.CREAM, UDim2.fromOffset(0, 8), UDim2.new(1, 0, 0, 46), brand, Style.FONT_HEAVY)
	local title = Style.plate("Title", UDim2.fromOffset(578, 71), UDim2.fromOffset(395, 8))
	title.Parent = stage
	text("Text", "THE CHANDLER'S LEDGER", 38, Skin.CREAM, UDim2.fromOffset(0, 10), UDim2.new(1, 0, 0, 50), title, Style.FONT_HEAVY)
	local silver = Style.plate("Silver", UDim2.fromOffset(163, 56), UDim2.fromOffset(1105, 11))
	silver.Parent = stage
	local coin = Skin.icon("coin", 38)
	coin.Position = UDim2.fromOffset(16, 9)
	coin.Parent = silver
	local silverText = text("Amount", "1,240", 30, Skin.CREAM, UDim2.fromOffset(56, 8), UDim2.fromOffset(96, 40), silver)

	-- the book: the closed one (for the opening) and the open spread
	local book = Instance.new("Frame")
	book.Name = "Book"
	book.BackgroundTransparency = 1
	book.Position = UDim2.fromOffset(44, 108)
	book.Size = UDim2.fromOffset(1280, 660)
	book.Parent = stage
	local leftClip = Instance.new("Frame") -- the left half, revealed as the cover lands
	leftClip.Name = "LeftHalf"
	leftClip.BackgroundTransparency = 1
	leftClip.ClipsDescendants = true
	leftClip.AnchorPoint = Vector2.new(1, 0)
	leftClip.Position = UDim2.fromScale(0.5, 0)
	leftClip.Size = UDim2.fromScale(0.5, 1)
	leftClip.Parent = book
	local rightHalf = Instance.new("Frame")
	rightHalf.Name = "RightHalf"
	rightHalf.BackgroundTransparency = 1
	rightHalf.ClipsDescendants = true
	rightHalf.Position = UDim2.fromScale(0.5, 0)
	rightHalf.Size = UDim2.fromScale(0.5, 1)
	rightHalf.Parent = book
	local spreadL = img("Spread", Shop.IMAGE.bookOpen, UDim2.fromOffset(1280, 660), UDim2.new(1, 0, 0, 0), leftClip)
	spreadL.AnchorPoint = Vector2.new(0.5, 0)
	local spreadR = img("Spread", Shop.IMAGE.bookOpen, UDim2.fromOffset(1280, 660), UDim2.new(0, 0, 0, 0), rightHalf)
	spreadR.AnchorPoint = Vector2.new(0.5, 0)
	local pageL = Instance.new("Frame") -- content layers, in book space
	pageL.Name = "LeftPage"
	pageL.BackgroundTransparency = 1
	pageL.Size = UDim2.fromScale(1, 1)
	pageL.Parent = book
	local pageR = pageL:Clone()
	pageR.Name = "RightPage"
	pageR.Parent = book
	local closed = img("Closed", Shop.IMAGE.bookClosed, UDim2.fromOffset(540, 656), UDim2.fromScale(0.5, 0), book)
	closed.Visible = false

	-- the ribbons (categories), hanging over the top of the book
	local ribbonX = { 292, 448, 609, 783, 946 }
	local ribbons: { ImageButton } = {}
	local chosen = 1
	local fillPage: () -> () -- below
	local selectFirst: () -> () -- below: the page's first item to buy goes on the left page
	local function placeRibbons()
		for i, r in ribbons do
			local on = i == chosen
			r.Size = UDim2.fromOffset(if on then 134 else 124, if on then 122 else 110)
			r.Position = UDim2.fromOffset(ribbonX[i] - (if on then 5 else 0), if on then 98 else 88)
			r.ImageColor3 = if on then Color3.new(1, 1, 1) else Color3.fromRGB(205, 200, 195)
			r.ZIndex = if on then 4 else 3
		end
	end
	for i, rb in RIBBONS do
		local r = Instance.new("ImageButton")
		r.Name = rb.name
		r.BackgroundTransparency = 1
		r.Image = rb.image
		r.AutoButtonColor = false
		r.Parent = stage
		r.Activated:Connect(function()
			chosen = i
			placeRibbons()
			fillPage()
			selectFirst()
		end)
		ribbons[i] = r
	end
	placeRibbons()
	local closeButton = Instance.new("ImageButton")
	closeButton.Name = "Close"
	closeButton.BackgroundTransparency = 1
	closeButton.Image = Shop.IMAGE.close
	closeButton.Size = UDim2.fromOffset(54, 50)
	closeButton.Position = UDim2.fromOffset(1181 - 44, 170 - 108)
	closeButton.Parent = book

	-- the left page: who sells it, the chosen item big, its price and Buy
	local head = img("Head", Shop.IMAGE.cardBlank, UDim2.fromOffset(462, 56), UDim2.fromOffset(174 - 44, 221 - 108), pageL)
	sliced(head, Rect.new(24, 30, 185, 175), 0.32)
	text("Chandler", "The Chandler", 34, INK, UDim2.fromOffset(18, 6), UDim2.fromOffset(270, 44), head)
	local mini = Style.plate("Silver", UDim2.fromOffset(145, 39), UDim2.fromOffset(289, 8))
	mini.Parent = head
	local miniCoin = Skin.icon("coin", 28)
	miniCoin.Position = UDim2.fromOffset(12, 5)
	miniCoin.Parent = mini
	local miniText = text("Amount", "1,240", 25, Skin.CREAM, UDim2.fromOffset(44, 3), UDim2.fromOffset(92, 32), mini)
	local big = img("Preview", "", UDim2.fromOffset(500, 245), UDim2.fromOffset(145 - 44, 282 - 108), pageL)
	big.ScaleType = Enum.ScaleType.Crop
	local namePlate = img("NamePlate", Shop.IMAGE.cardBlank, UDim2.fromOffset(430, 78), UDim2.fromOffset(191 - 44, 531 - 108), pageL)
	sliced(namePlate, Rect.new(24, 30, 185, 175), 0.34)
	local itemName = text("Name", "", 34, INK, UDim2.fromOffset(0, 6), UDim2.new(1, 0, 0, 40), namePlate)
	local itemLine = text("Line", "", 20, INK, UDim2.fromOffset(0, 44), UDim2.new(1, 0, 0, 24), namePlate, Font.new(Style.FONT_REGULAR.Family, Enum.FontWeight.Regular, Enum.FontStyle.Italic))
	local bigPriceHolder = Instance.new("Frame")
	bigPriceHolder.Name = "BigPrice"
	bigPriceHolder.BackgroundTransparency = 1
	bigPriceHolder.Parent = pageL
	local buyButton = Instance.new("ImageButton")
	buyButton.Name = "Buy"
	buyButton.BackgroundTransparency = 1
	buyButton.AutoButtonColor = false
	buyButton.Image = Shop.IMAGE.buy
	buyButton.PressedImage = Shop.IMAGE.buyPressed
	sliced(buyButton, Rect.new(52, 18, 68, 68), 0.95)
	buyButton.Size = UDim2.fromOffset(236, 82)
	buyButton.Position = UDim2.fromOffset(352, 618 - 108)
	buyButton.Parent = pageL
	local buyText = text("Label", "Buy", 54, Skin.READY_INK, UDim2.fromOffset(0, 4), UDim2.new(1, 0, 1, -8), buyButton, Style.FONT_HEAVY)
	Skin.textEdge(buyText, Color3.fromRGB(255, 231, 160), 0.55)
	local note = text("Note", "", 15, INK, UDim2.fromOffset(150, 596), UDim2.fromOffset(450, 22), pageL, Font.new(Style.FONT_REGULAR.Family, Enum.FontWeight.Regular, Enum.FontStyle.Italic))
	note.TextWrapped = true
	-- the page corners
	local function corner(name: string, flip: boolean, pos: UDim2, label: string)
		local c = Instance.new("ImageButton")
		c.Name = name
		c.BackgroundTransparency = 1
		c.AutoButtonColor = false
		c.Image = Shop.IMAGE.corner
		c.Size = UDim2.fromOffset(132, 86)
		c.Position = pos
		if flip then -- a negative rect size mirrors the picture
			c.ImageRectOffset = Vector2.new(170, 0)
			c.ImageRectSize = Vector2.new(-170, 158)
		end
		c.Parent = book
		local l = text("Label", label, 12, INK, UDim2.fromOffset(if flip then 4 else 40, 46), UDim2.fromOffset(88, 32), c)
		l.TextWrapped = true
		local a = text("Arrow", if flip then "◀" else "▶", 20, INK, UDim2.fromOffset(if flip then 34 else 70, 22), UDim2.fromOffset(28, 24), c)
		a.TextColor3 = Color3.fromRGB(40, 28, 18)
	end
	-- the texture curls up to the right: mirrored for the left page's corner (it lifts up to the left), as it is on the right
	corner("Previous", true, UDim2.fromOffset(92, 536), "PREVIOUS\nPAGE")
	corner("Next", false, UDim2.fromOffset(1058, 536), "NEXT\nPAGE")

	-- the right page: the cards
	local cards: { [string]: ImageButton } = {}
	local selected: Item = Shop.DEMO[2]
	local select: (Item) -> () -- below
	local function cardFoot(card: ImageButton, item: Item)
		local old = card:FindFirstChild("Foot")
		if old then
			old:Destroy()
		end
		local foot = Instance.new("Frame")
		foot.Name = "Foot"
		foot.BackgroundTransparency = 1
		foot.Size = UDim2.new(1, 0, 0, 52)
		foot.Position = UDim2.new(0, 0, 1, -56)
		foot.Parent = card
		if item.state == "owned" then
			img("Owned", Shop.IMAGE.owned, UDim2.fromOffset(112, 25), UDim2.fromOffset(10, 16), foot) -- the word is on the label
			local seal = img("Seal", Shop.IMAGE.seal, UDim2.fromOffset(54, 54), UDim2.new(1, -62, 0, -6), foot)
			seal.ZIndex = 3
		elseif item.state == "locked" then
			local lockTag = Instance.new("ImageLabel")
			lockTag.Name = "Reason"
			lockTag.Size = UDim2.fromOffset(140, 30)
			lockTag.Position = UDim2.new(0.5, -70, 0, 14)
			lockTag.Parent = foot
			Skin.slice(lockTag, "locked")
			text("Text", item.reason or "Locked", 15, Color3.fromRGB(226, 221, 212), UDim2.new(), UDim2.fromScale(1, 1), lockTag)
		else
			coinTag(foot, item.price, UDim2.new(0.5, -58, 0, 12), Vector2.new(116, 36), 23)
		end
	end
	local function makeCard(item: Item, i: number)
		local col, row = (i - 1) % 3, (i - 1) // 3
		local card = Instance.new("ImageButton")
		card.Name = item.id
		card.BackgroundTransparency = 1
		card.AutoButtonColor = false
		card.Image = Shop.IMAGE.cardBlank -- locked: the same card in grey (the locked texture has its own padlock baked in)
		card.ImageColor3 = if item.state == "locked" then Color3.fromRGB(196, 192, 186) else Color3.new(1, 1, 1)
		sliced(card, Rect.new(24, 30, 185, 175), 0.62)
		card.Size = UDim2.fromOffset(176, 207)
		card.Position = UDim2.fromOffset(694 - 44 + col * 183, 233 - 108 + row * 217)
		card.Parent = pageR
		local cardName = text("Name", item.name, 19, INK, UDim2.fromOffset(6, 8), UDim2.new(1, -12, 0, 24), card)
		cardName.TextScaled = true -- "Lady of the Lantern" is wider than the card at 19
		local fitName = Instance.new("UITextSizeConstraint")
		fitName.MaxTextSize = 19
		fitName.Parent = cardName
		-- a window (150 x 108) into the painting (220 x 108 at this height), slid to the item's focus
		local window = Instance.new("Frame")
		window.Name = "Window"
		window.BackgroundTransparency = 1
		window.ClipsDescendants = true
		window.Size = UDim2.new(1, -26, 0, 108)
		window.Position = UDim2.fromOffset(13, 36)
		window.Parent = card
		local paintW = math.round(108 * 1000 / 490)
		local shift = math.clamp(75 - (item.focus or 0.5) * paintW, 150 - paintW, 0)
		local pic = img("Picture", item.picture, UDim2.fromOffset(paintW, 108), UDim2.fromOffset(shift, 0), window)
		pic.ScaleType = Enum.ScaleType.Crop
		if item.state == "locked" then
			pic.ImageColor3 = Color3.fromRGB(170, 170, 170)
			pic.ImageTransparency = 0.35
			local lock = Skin.icon("padlock", 56)
			lock.AnchorPoint = Vector2.new(0.5, 0.5)
			lock.Position = UDim2.new(0.5, 0, 0, 36 + 54)
			lock.Parent = card
		end
		cardFoot(card, item)
		card.Activated:Connect(function()
			if item.state ~= "locked" then
				select(item)
			end
		end)
		cards[item.id] = card
	end
	local empty = text("Empty", "The Chandler is still stocking this page.", 22, INK, UDim2.fromOffset(660, 300), UDim2.fromOffset(520, 60), pageR, Font.new(Style.FONT_REGULAR.Family, Enum.FontWeight.Regular, Enum.FontStyle.Italic))
	empty.TextWrapped = true
	function fillPage()
		for _, c in cards do
			c:Destroy()
		end
		table.clear(cards)
		local n = 0
		for _, item in Shop.DEMO do
			if item.category == RIBBONS[chosen].name and n < 6 then
				n += 1
				makeCard(item, n)
			end
		end
		empty.Visible = n == 0
	end
	fillPage()

	function select(item: Item)
		selected = item
		local drawn = options.preview ~= nil and options.preview(big, item)
		big.Image = if drawn then "" else item.picture
		itemName.Text = item.name
		itemLine.Text = item.line
		bigPriceHolder:ClearAllChildren()
		buyButton.Visible = item.state == "buy"
		if item.state == "buy" then
			coinTag(bigPriceHolder, item.price, UDim2.fromOffset(196, 629 - 108), Vector2.new(136, 47), 30)
		end
	end
	select(selected)
	function selectFirst()
		local first: Item? = nil
		for _, it in Shop.DEMO do
			if it.category == RIBBONS[chosen].name then
				if it.state == "buy" then
					select(it)
					return
				end
				first = first or it
			end
		end
		if first then
			select(first)
		end
	end

	-- Buying: the screen only asks (options.onBuy); after the server sold it, markOwned turns the price into OWNED
	-- and the wax seal stamps down on the card.
	local function markOwned(id: string)
		local item: Item? = nil
		for _, it in Shop.DEMO do
			if it.id == id then
				item = it
			end
		end
		if not item then
			return
		end
		item.state = "owned"
		note.Text = ""
		local card = cards[item.id]
		if not card then
			select(item)
			return
		end
		cardFoot(card, item)
		local seal = (card:FindFirstChild("Foot") :: Frame):FindFirstChild("Seal") :: ImageLabel
		local home = seal.Size
		seal.Size = UDim2.fromOffset(home.X.Offset * 1.7, home.Y.Offset * 1.7)
		seal.Rotation = -14
		seal.ImageTransparency = 1
		TweenService:Create(seal, TweenInfo.new(0.16, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
			Size = home,
			Rotation = -4,
			ImageTransparency = 0,
		}):Play()
		select(item)
	end
	buyButton.Activated:Connect(function()
		if selected.state == "buy" then
			options.onBuy(selected)
		end
	end)

	-- Opening: the closed book rises to where its right half will be, the cover swings over the spine to the left,
	-- then the ribbons drop in and the pages fill.
	local function setOpenParts(visible: boolean)
		for _, g in { leftClip, rightHalf, pageL, pageR, closeButton } do
			g.Visible = visible
		end
		for _, r in ribbons do
			r.Visible = visible
		end
	end
	local function showSilver()
		local amount = options.silver()
		local shown = if amount then commas(amount) else "-"
		silverText.Text = shown
		miniText.Text = shown
	end
	local isOpen = false
	local function open()
		isOpen = true
		note.Text = ""
		showSilver()
		select(selected) -- the preview follows the ship art switch, which may have changed since the last visit
		root.Visible = true
		setOpenParts(false)
		dim.BackgroundTransparency = 1
		TweenService:Create(dim, TweenInfo.new(0.2), { BackgroundTransparency = 0.25 }):Play()
		closed.Visible = true
		closed.AnchorPoint = Vector2.zero
		closed.Size = UDim2.fromOffset(540, 656)
		closed.Position = UDim2.new(0.5, 0, 0, 760)
		local rise = TweenService:Create(closed, TweenInfo.new(0.32, Enum.EasingStyle.Back, Enum.EasingDirection.Out), {
			Position = UDim2.new(0.5, 0, 0, 2),
		})
		rise:Play()
		rise.Completed:Wait()
		-- the cover folds toward the spine...
		rightHalf.Visible = true
		pageR.Visible = true
		local fold = TweenService:Create(closed, TweenInfo.new(0.14, Enum.EasingStyle.Quad, Enum.EasingDirection.In), {
			Size = UDim2.fromOffset(0, 656),
		})
		fold:Play()
		fold.Completed:Wait()
		closed.Visible = false
		-- ...and lands on the left
		leftClip.Visible = true
		leftClip.Size = UDim2.fromScale(0, 1)
		TweenService:Create(leftClip, TweenInfo.new(0.16, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
			Size = UDim2.fromScale(0.5, 1),
		}):Play()
		task.wait(0.16)
		pageL.Visible = true
		closeButton.Visible = true
		for i, r in ribbons do
			local home = r.Position
			r.Visible = true
			r.Position = home - UDim2.fromOffset(0, 40)
			TweenService:Create(r, TweenInfo.new(0.18, Enum.EasingStyle.Back, Enum.EasingDirection.Out, 0, false, (i - 1) * 0.04), {
				Position = home,
			}):Play()
		end
	end
	local function close()
		if not isOpen then
			return
		end
		isOpen = false
		local t = TweenService:Create(stage, TweenInfo.new(0.18, Enum.EasingStyle.Quad, Enum.EasingDirection.In), {
			Position = UDim2.new(0.5, 0, 1.6, 0),
		})
		TweenService:Create(dim, TweenInfo.new(0.18), { BackgroundTransparency = 1 }):Play()
		t:Play()
		t.Completed:Wait()
		root.Visible = false
		stage.Position = UDim2.fromScale(0.5, 0.5)
		if options.onClose then
			options.onClose()
		end
	end
	closeButton.Activated:Connect(function()
		task.spawn(close)
	end)
	root.Visible = false
	return {
		root = root,
		open = function()
			task.spawn(open)
		end,
		close = function()
			task.spawn(close)
		end,
		isOpen = function()
			return isOpen
		end,
		select = select,
		markOwned = markOwned,
		note = function(t: string)
			note.Text = t
		end,
	}
end

return Shop
