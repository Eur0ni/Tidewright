--!strict
-- Tidewright's UI style guide (roblox-brain/ui/README.md): everything looks like it belongs on a captain's chart
-- table. Material: dark stained wood plates with brass corners, parchment cards with a wax seal (the textures and
-- their 9-slices are in Ui/Skin, cut from Jakub's ChatGPT style sheet, 28 Nov 2026). One font (Merriweather), cream
-- words on wood with a soft dark edge, ink on parchment. Buttons: wood (normal), pressed wood, grey + lock (locked),
-- green (agree / planned), gold (Ready, the one thing to press). Palette 70/20/10: wood / parchment / brass.

local Skin = require(script.Parent.Skin)

local Style = {}

Style.FONT = Font.new("rbxasset://fonts/families/Merriweather.json", Enum.FontWeight.Bold)
Style.FONT_REGULAR = Font.new("rbxasset://fonts/families/Merriweather.json", Enum.FontWeight.Regular)
Style.FONT_HEAVY = Font.new("rbxasset://fonts/families/Merriweather.json", Enum.FontWeight.Heavy)

Style.BIG, Style.MID, Style.SMALL = 28, 18, 14

Style.WOOD = Color3.fromRGB(52, 38, 27)
Style.WOOD_DARK = Color3.fromRGB(33, 23, 16)
Style.PARCHMENT = Skin.CREAM -- words on wood (and the "normal button" colour: the wood texture)
Style.TAN = Skin.TAN -- the quieter second line
Style.BRASS = Color3.fromRGB(210, 166, 74)
Style.BRASS_DARK = Color3.fromRGB(140, 104, 38)
Style.GREEN = Color3.fromRGB(78, 159, 91)
Style.GREEN_DARK = Color3.fromRGB(46, 102, 56)
Style.LOCKED = Color3.fromRGB(110, 106, 100)
Style.INK = Color3.fromRGB(26, 18, 11)

Style.CORNER = 6
Style.LIP = 4

local function darker(c: Color3): Color3
	local h, s, v = c:ToHSV()
	return Color3.fromHSV(h, math.min(1, s * 1.1), v * 0.62)
end
Style.darker = darker

function Style.corner(parent: GuiObject, radius: number?)
	local c = Instance.new("UICorner")
	c.CornerRadius = UDim.new(0, radius or Style.CORNER)
	c.Parent = parent
end

function Style.stroke(parent: GuiObject, color: Color3?, thickness: number?)
	local s = Instance.new("UIStroke")
	s.Color = color or Style.BRASS_DARK
	s.Thickness = thickness or 2
	s.ApplyStrokeMode = Enum.ApplyStrokeMode.Border
	s.Parent = parent
end

function Style.pad(parent: GuiObject, px: number)
	local p = Instance.new("UIPadding")
	p.PaddingLeft, p.PaddingRight = UDim.new(0, px), UDim.new(0, px)
	p.PaddingTop, p.PaddingBottom = UDim.new(0, px), UDim.new(0, px)
	p.Parent = parent
end

-- A wooden plate with brass corners (solid: never see-through behind text). An ImageLabel: put text and buttons in it.
function Style.plate(name: string, size: UDim2, position: UDim2, anchor: Vector2?): ImageLabel
	return Skin.plate(name, size, position, anchor)
end

function Style.label(name: string, text: string, size: number, color: Color3?): TextLabel
	local l = Instance.new("TextLabel")
	l.Name = name
	l.BackgroundTransparency = 1
	l.FontFace = if size >= Style.MID then Style.FONT else Style.FONT_REGULAR
	l.TextSize = size
	l.TextColor3 = color or Style.PARCHMENT
	l.Text = text
	l.TextXAlignment = Enum.TextXAlignment.Left
	l.Size = UDim2.new(1, 0, 0, size + 6)
	local c = color or Style.PARCHMENT
	if c.R + c.G + c.B > 1.5 then -- light words sit on wood or the bay: the soft dark edge keeps them readable
		Skin.textEdge(l)
	end
	return l
end

export type Button = { frame: Frame, face: TextButton, setColor: (Color3) -> (), setText: (string) -> (), getColor: () -> Color3 }

-- Which button texture a colour means: green = agree / planned, brass = Ready (gold), locked = grey, anything else wood.
local function kindFor(color: Color3): string
	if color == Style.GREEN or color == Style.GREEN_DARK then
		return "green"
	elseif color == Style.BRASS then
		return "gold"
	elseif color == Style.LOCKED then
		return "locked"
	end
	return "wood"
end

-- A pressable button: a 9-slice texture (Ui/Skin) with the words on top. Pressing: wood shows its pressed texture,
-- the others sink 2 px. `textColor` is for wood buttons only (the No / Break words); the rest pick their own.
function Style.button(name: string, text: string, size: UDim2, color: Color3, textColor: Color3?): Button
	local holder = Instance.new("Frame")
	holder.Name = name
	holder.Size = size
	holder.BackgroundTransparency = 1
	holder.BorderSizePixel = 0
	local skin = Instance.new("ImageLabel")
	skin.Name = "Skin"
	skin.Size = UDim2.fromScale(1, 1)
	skin.ZIndex = 0
	skin.Parent = holder
	local face = Instance.new("TextButton")
	face.Name = "Face"
	face.AutoButtonColor = false
	face.BackgroundTransparency = 1
	face.Size = UDim2.fromScale(1, 1)
	face.FontFace = Style.FONT
	face.TextSize = Style.MID
	face.Text = text
	face.Parent = holder
	local edge = Instance.new("UIStroke")
	edge.Name = "TextEdge"
	edge.ApplyStrokeMode = Enum.ApplyStrokeMode.Contextual
	edge.Thickness = 1.2
	edge.Parent = face
	local kind = kindFor(color)
	local current = color
	local pressed = false
	local function paint()
		Skin.slice(skin, if pressed and kind == "wood" then "woodPressed" else kind)
		if kind == "gold" then
			face.TextColor3 = Skin.READY_INK
			edge.Color = Color3.fromRGB(255, 231, 160) -- engraved: a light edge round dark letters
			edge.Transparency = 0.55
		else
			face.TextColor3 = if kind == "locked"
				then Color3.fromRGB(222, 217, 208)
				elseif kind == "wood" and textColor then textColor
				else Skin.CREAM
			edge.Color = Skin.SHADOW
			edge.Transparency = 0.4
		end
		local sink = if pressed then (if kind == "wood" then 1 else 2) else 0
		face.Position = UDim2.fromOffset(0, sink)
		skin.Position = UDim2.fromOffset(0, if kind == "wood" then 0 else sink)
	end
	paint()
	face.MouseButton1Down:Connect(function()
		pressed = true
		paint()
	end)
	local function up()
		if pressed then
			pressed = false
			paint()
		end
	end
	face.MouseButton1Up:Connect(up)
	face.MouseLeave:Connect(up)
	return {
		frame = holder,
		face = face,
		setColor = function(c: Color3)
			current = c
			local k = kindFor(c)
			if k ~= kind then
				kind = k
				paint()
			end
		end,
		setText = function(t: string)
			face.Text = t
		end,
		getColor = function(): Color3
			return current
		end,
	}
end

return Style
