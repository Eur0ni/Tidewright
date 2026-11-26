--!strict
-- Tidewright's UI style guide (roblox-brain/ui/README.md): everything looks like it belongs on a captain's chart
-- table. Material: dark oiled wood plates with a brass edge, parchment text. One font (Merriweather), three sizes,
-- one outline, one corner family (small, squared: wood and brass, not candy), one depth recipe (a darker lip of the
-- element's own colour, 4 px below). Palette 70/20/10: wood / parchment / brass. Green = ready or planned.

local Style = {}

Style.FONT = Font.new("rbxasset://fonts/families/Merriweather.json", Enum.FontWeight.Bold)
Style.FONT_REGULAR = Font.new("rbxasset://fonts/families/Merriweather.json", Enum.FontWeight.Regular)

Style.BIG, Style.MID, Style.SMALL = 28, 18, 14

Style.WOOD = Color3.fromRGB(52, 38, 27)
Style.WOOD_DARK = Color3.fromRGB(33, 23, 16)
Style.PARCHMENT = Color3.fromRGB(233, 221, 191)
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

-- A wooden plate with a brass edge (solid: never see-through behind text).
function Style.plate(name: string, size: UDim2, position: UDim2, anchor: Vector2?): Frame
	local f = Instance.new("Frame")
	f.Name = name
	f.Size = size
	f.Position = position
	f.AnchorPoint = anchor or Vector2.zero
	f.BackgroundColor3 = Style.WOOD
	f.BorderSizePixel = 0
	Style.corner(f)
	Style.stroke(f)
	return f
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
	return l
end

export type Button = { frame: Frame, face: TextButton, setColor: (Color3) -> (), setText: (string) -> () }

-- A pressable button: a face over a darker lip of its own colour; pressing sinks the face into the lip.
function Style.button(name: string, text: string, size: UDim2, color: Color3, textColor: Color3?): Button
	local holder = Instance.new("Frame")
	holder.Name = name
	holder.Size = size
	holder.BackgroundColor3 = darker(color)
	holder.BorderSizePixel = 0
	Style.corner(holder)
	local face = Instance.new("TextButton")
	face.Name = "Face"
	face.AutoButtonColor = false
	face.Size = UDim2.new(1, 0, 1, -Style.LIP)
	face.BackgroundColor3 = color
	face.BorderSizePixel = 0
	face.FontFace = Style.FONT
	face.TextSize = Style.MID
	face.TextColor3 = textColor or Style.INK
	face.Text = text
	Style.corner(face)
	Style.stroke(face, Style.INK, 1.5)
	face.Parent = holder
	face.MouseButton1Down:Connect(function()
		face.Position = UDim2.fromOffset(0, Style.LIP - 1)
	end)
	local function up()
		face.Position = UDim2.fromOffset(0, 0)
	end
	face.MouseButton1Up:Connect(up)
	face.MouseLeave:Connect(up)
	return {
		frame = holder,
		face = face,
		setColor = function(c: Color3)
			face.BackgroundColor3 = c
			holder.BackgroundColor3 = darker(c)
		end,
		setText = function(t: string)
			face.Text = t
		end,
	}
end

return Style
