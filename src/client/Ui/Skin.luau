--!strict
-- The chart-table look (Jakub's ChatGPT mockups, 28 Nov 2026; prototypes/hud-chart-table, Figma "Tidewright HUD").
-- Textures cut from the style sheet (dark stained wood with brass corners, parchment with rivets, wax, five button
-- states, ten icons) and drawn as 9-slices, so every plate and button keeps crisp corners at any size. Uploaded from
-- Jakub's Studio on 28 Nov 2026 (the cutting script: prototypes/hud-chart-table/README.md).
--   Skin.plate(name, size, position, anchor) -> ImageLabel   a wooden plate; tall ones switch to the tall texture
--   Skin.slice(image, kind)                                   any ImageLabel/ImageButton as one of the 9-slices
--   Skin.icon(name, size) -> ImageLabel                       coin island anchor oars chain ship knot brokenChain seal padlock
--   Skin.seal(size, colour) -> ImageLabel                     the wax seal, tinted in a captain's colour
--   Skin.dot(size, colour) -> Frame                           a captain's colour dot (enamel)
--   Skin.divider(height) -> Frame                             a thin brass groove between items on a plate

local Skin = {}

Skin.IMAGE = {
	plate = "rbxassetid://125320410181498",
	plateTall = "rbxassetid://120629075309668",
	card = "rbxassetid://106780546480995",
	seal = "rbxassetid://74818227450837",
	wood = "rbxassetid://100268778176348",
	woodPressed = "rbxassetid://77418639737105",
	locked = "rbxassetid://135082843466931",
	green = "rbxassetid://94345948765097",
	gold = "rbxassetid://110660000905984",
	icons = "rbxassetid://107244155364479",
}

-- The text colours the mockup uses (sampled from it).
Skin.CREAM = Color3.fromRGB(238, 228, 208) -- names, numbers, button words on wood
Skin.TAN = Color3.fromRGB(220, 189, 150) -- the second line ("Orders 0:52", "· Yours")
Skin.INK = Color3.fromRGB(36, 22, 11) -- writing on parchment
Skin.READY_INK = Color3.fromRGB(67, 34, 4) -- the engraved word on the gold Ready plate
Skin.SHADOW = Color3.fromRGB(14, 9, 5) -- the dark edge under cream text

type Slice = { center: Rect, scale: number }
-- Each texture's stretchy middle (in its own pixels) and how big its corners draw (1 = the texture's own size).
local SLICE: { [string]: Slice } = {
	plate = { center = Rect.new(48, 48, 373, 103), scale = 0.48 },
	plateTall = { center = Rect.new(48, 48, 373, 372), scale = 0.48 },
	card = { center = Rect.new(44, 34, 309, 103), scale = 0.76 },
	wood = { center = Rect.new(26, 14, 42, 58), scale = 0.72 },
	woodPressed = { center = Rect.new(28, 14, 44, 55), scale = 0.72 },
	locked = { center = Rect.new(22, 14, 38, 53), scale = 0.72 },
	green = { center = Rect.new(30, 14, 46, 54), scale = 0.66 },
	gold = { center = Rect.new(40, 14, 64, 63), scale = 1.1 },
}
local SIZE: { [string]: Vector2 } = {
	plate = Vector2.new(421, 151),
	plateTall = Vector2.new(421, 420),
	card = Vector2.new(353, 137),
	wood = Vector2.new(72, 72),
	woodPressed = Vector2.new(75, 69),
	locked = Vector2.new(63, 67),
	green = Vector2.new(87, 68),
	gold = Vector2.new(106, 77),
}

-- A piece's size in the HUD's own pixels: its Size when that is plain pixels (known before it is on screen), else what
-- it measures on screen divided by the layer's UIScale (the slices draw in the HUD's own pixels).
function Skin.size(g: GuiObject): (number, number)
	local s = g.Size
	if s.X.Scale == 0 and s.Y.Scale == 0 and g.AutomaticSize == Enum.AutomaticSize.None then
		return s.X.Offset, s.Y.Offset
	end
	local gui = g:FindFirstAncestorOfClass("ScreenGui") or g:FindFirstAncestorOfClass("BillboardGui")
	local uiScale = gui and gui:FindFirstChildOfClass("UIScale")
	local px = if uiScale then uiScale.Scale else 1
	return g.AbsoluteSize.X / px, g.AbsoluteSize.Y / px
end

-- The corners shrink when the piece is too small for them (a short plate on a small phone), never overlap.
local function fitCorners(image: ImageLabel | ImageButton, kind: string)
	local s = SLICE[kind]
	local size = SIZE[kind]
	local c = s.center
	local edgesX = c.Min.X + (size.X - c.Max.X)
	local edgesY = c.Min.Y + (size.Y - c.Max.Y)
	local w, h = Skin.size(image)
	if w <= 0 or h <= 0 then
		return
	end
	image.SliceScale = math.max(0.05, math.min(s.scale, (h - 2) / edgesY, (w - 2) / edgesX))
end

function Skin.slice(image: ImageLabel | ImageButton, kind: string)
	local s = SLICE[kind]
	assert(s, `no 9-slice called {kind}`)
	image.BackgroundTransparency = 1
	image.Image = Skin.IMAGE[kind]
	image.ScaleType = Enum.ScaleType.Slice
	image.SliceCenter = s.center
	image.SliceScale = s.scale
	image:SetAttribute("Skin", kind)
	if not image:GetAttribute("SkinWatched") then
		image:SetAttribute("SkinWatched", true)
		local function refit()
			local k = image:GetAttribute("Skin")
			if type(k) == "string" and SLICE[k] then
				fitCorners(image, k)
			end
		end
		image:GetPropertyChangedSignal("Size"):Connect(refit)
		image:GetPropertyChangedSignal("AbsoluteSize"):Connect(refit)
	end
	fitCorners(image, kind)
end

-- A wooden plate. Solid (never see-through behind text). Taller than about half its width -> the tall texture, so the
-- grain isn't stretched.
function Skin.plate(name: string, size: UDim2, position: UDim2, anchor: Vector2?): ImageLabel
	local p = Instance.new("ImageLabel")
	p.Name = name
	p.Size = size
	p.Position = position
	p.AnchorPoint = anchor or Vector2.zero
	p.BorderSizePixel = 0
	local function pick()
		local w, h = Skin.size(p)
		local tall = h > w * 0.55 and h > 130
		local want = if tall then "plateTall" else "plate"
		if p:GetAttribute("Skin") ~= want then
			Skin.slice(p, want)
		end
	end
	Skin.slice(p, "plate")
	pick()
	p:GetPropertyChangedSignal("Size"):Connect(pick)
	p:GetPropertyChangedSignal("AbsoluteSize"):Connect(pick)
	return p
end

-- The parchment card (offers, warnings).
function Skin.card(name: string, size: UDim2): ImageLabel
	local c = Instance.new("ImageLabel")
	c.Name = name
	c.Size = size
	c.BorderSizePixel = 0
	Skin.slice(c, "card")
	return c
end

local ICON_CELL: { [string]: Vector2 } = {
	coin = Vector2.new(0, 0),
	island = Vector2.new(128, 0),
	anchor = Vector2.new(256, 0),
	oars = Vector2.new(384, 0),
	chain = Vector2.new(512, 0),
	ship = Vector2.new(0, 128),
	knot = Vector2.new(128, 128),
	brokenChain = Vector2.new(256, 128),
	seal = Vector2.new(384, 128),
	padlock = Vector2.new(512, 128),
}

function Skin.hasIcon(name: string): boolean
	return ICON_CELL[name] ~= nil
end

function Skin.icon(name: string, size: number): ImageLabel
	local cell = ICON_CELL[name]
	assert(cell, `no icon called {name}`)
	local i = Instance.new("ImageLabel")
	i.Name = "Icon"
	i.BackgroundTransparency = 1
	i.Size = UDim2.fromOffset(size, size)
	i.Image = Skin.IMAGE.icons
	i.ImageRectOffset = cell
	i.ImageRectSize = Vector2.new(128, 128)
	return i
end

-- The texture is light grey wax: ImageColor3 multiplies it into the captain's colour, shading kept.
function Skin.seal(size: number, colour: Color3): ImageLabel
	local s = Instance.new("ImageLabel")
	s.Name = "Seal"
	s.BackgroundTransparency = 1
	s.Size = UDim2.fromOffset(size, size)
	s.Image = Skin.IMAGE.seal
	s.ImageColor3 = colour
	return s
end

function Skin.dot(size: number, colour: Color3): Frame
	local d = Instance.new("Frame")
	d.Name = "Dot"
	d.Size = UDim2.fromOffset(size, size)
	d.BackgroundColor3 = colour
	d.BorderSizePixel = 0
	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.5, 0)
	corner.Parent = d
	local stroke = Instance.new("UIStroke")
	stroke.Color = Skin.SHADOW
	stroke.Transparency = 0.35
	stroke.Thickness = 1.5
	stroke.Parent = d
	-- enamel: lighter top left, a touch darker at the bottom
	local g = Instance.new("UIGradient")
	g.Rotation = 60
	g.Color = ColorSequence.new(Color3.new(1, 1, 1), Color3.fromRGB(150, 150, 150))
	g.Parent = d
	local shine = Instance.new("Frame")
	shine.Name = "Shine"
	shine.BackgroundColor3 = Color3.new(1, 1, 1)
	shine.BackgroundTransparency = 0.7
	shine.BorderSizePixel = 0
	shine.Size = UDim2.fromScale(0.36, 0.28)
	shine.Position = UDim2.fromScale(0.2, 0.14)
	local sc = Instance.new("UICorner")
	sc.CornerRadius = UDim.new(0.5, 0)
	sc.Parent = shine
	shine.Parent = d
	return d
end

function Skin.divider(height: number): Frame
	local f = Instance.new("Frame")
	f.Name = "Divider"
	f.Size = UDim2.fromOffset(2, height)
	f.BackgroundColor3 = Color3.fromRGB(158, 120, 66)
	f.BorderSizePixel = 0
	local g = Instance.new("UIGradient")
	g.Rotation = 90
	g.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 1),
		NumberSequenceKeypoint.new(0.5, 0),
		NumberSequenceKeypoint.new(1, 1),
	})
	g.Parent = f
	return f
end

-- The dark edge under cream text on wood (the mockup's soft drop shadow), as a thin see-through outline.
function Skin.textEdge(label: TextLabel | TextButton, colour: Color3?, transparency: number?)
	local s = Instance.new("UIStroke")
	s.Name = "TextEdge"
	s.ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual
	s.Color = colour or Skin.SHADOW
	s.Transparency = transparency or 0.45
	s.Thickness = 1.2
	s.Parent = label
end

return Skin
