--!strict
-- The match icons (Jakub's onboarding pass, 28 Nov; docs/PHASE2-SPEC.md 7.3), replacing the lettered badges:
--   knot    peace (a gold knot)         broken  Oathbreaker (a broken chain)
--   anchor  help this turn              tower   fort
--   chain   blockade
-- Built from the UI's own shapes (rings and rounded blocks with the ink outline, brass / iron / rust / stone, a light
-- edge on top), so they need no upload and match the wood-and-brass style at any size.
-- The same icons are also drawn as a picture sheet (art/icons/PactIcons.png, art/icons/pact-icons.js). Once that file
-- is uploaded (its folder needs approving in Studio: Assistant Settings -> MCP Permissions), put the id in SHEET and
-- Icons.make uses the pictures instead.

local Style = require(script.Parent.Style)

local Icons = {}

Icons.SHEET = "" -- e.g. "rbxassetid://123" for art/icons/PactIcons.png (640 x 128, cells: knot broken anchor tower chain)
local CELL: { [string]: number } = { knot = 0, broken = 1, anchor = 2, tower = 3, chain = 4 }

local INK = Style.INK
local BRASS = Style.BRASS
local BRASS_LIGHT = Color3.fromRGB(240, 211, 138)
local IRON = Color3.fromRGB(110, 118, 128)
local IRON_LIGHT = Color3.fromRGB(169, 177, 186)
local RUST = Color3.fromRGB(176, 92, 70)
local RUST_LIGHT = Color3.fromRGB(231, 160, 140)
local STONE = Color3.fromRGB(154, 146, 133)
local STONE_LIGHT = Color3.fromRGB(201, 193, 178)

-- All shapes are placed in a 24 x 24 grid and scaled to the icon's size.
local function at(parent: Instance, s: number, x: number, y: number, w: number, h: number): Frame
	local f = Instance.new("Frame")
	f.BorderSizePixel = 0
	f.BackgroundTransparency = 1
	f.Position = UDim2.fromOffset(x * s, y * s)
	f.Size = UDim2.fromOffset(w * s, h * s)
	f.Parent = parent
	return f
end

-- A solid block with the ink outline and a light top edge.
local function block(parent: Instance, s: number, x: number, y: number, w: number, h: number, color: Color3, light: Color3, radius: number?): Frame
	local f = at(parent, s, x, y, w, h)
	f.BackgroundTransparency = 0
	f.BackgroundColor3 = color
	Style.corner(f, math.max(1, (radius or 1) * s))
	Style.stroke(f, INK, math.max(1, 1.1 * s))
	local shine = at(f, s, 1, 0.6, math.max(0.5, w - 2), 0.8)
	shine.BackgroundTransparency = 0.25
	shine.BackgroundColor3 = light
	Style.corner(shine, s)
	return f
end

-- A ring (a chain link or a knot loop): a coloured band with ink on both sides.
local function ring(parent: Instance, s: number, x: number, y: number, w: number, h: number, color: Color3, thick: number, rot: number?): Frame
	local holder = at(parent, s, x, y, w, h)
	holder.Rotation = rot or 0
	local outer = at(holder, s, 0, 0, w, h)
	Style.corner(outer, math.min(w, h) * s / 2)
	Style.stroke(outer, INK, (thick + 1.4) * s)
	local band = at(holder, s, 0, 0, w, h)
	Style.corner(band, math.min(w, h) * s / 2)
	Style.stroke(band, color, thick * s)
	return holder
end

local DRAW: { [string]: (Frame, number) -> () } = {
	knot = function(f, s)
		-- a rope bow: two loops tilted out from a knot in the middle, two tails hanging down
		ring(f, s, 2, 4, 10, 12, BRASS, 2.4, -22)
		ring(f, s, 12, 4, 10, 12, BRASS, 2.4, 22)
		block(f, s, 10, 15, 4, 4, Style.BRASS_DARK, BRASS_LIGHT, 2)
		block(f, s, 6, 19, 4, 2.4, BRASS, BRASS_LIGHT, 1)
		block(f, s, 14, 19, 4, 2.4, BRASS, BRASS_LIGHT, 1)
	end,
	broken = function(f, s)
		-- two links pulled apart, with chips flying from the break
		ring(f, s, 0, 12, 10, 6, RUST, 2.2, -30)
		ring(f, s, 14, 6, 10, 6, RUST, 2.2, -30)
		block(f, s, 10.6, 6.5, 2, 2, RUST_LIGHT, RUST_LIGHT, 0.5).Rotation = 20
		block(f, s, 11.6, 15.5, 2, 2, RUST_LIGHT, RUST_LIGHT, 0.5).Rotation = -15
	end,
	anchor = function(f, s)
		ring(f, s, 9, 1, 6, 6, IRON, 1.8)
		block(f, s, 10.8, 6, 2.4, 14, IRON, IRON_LIGHT, 1)
		block(f, s, 6, 8, 12, 2.4, IRON, IRON_LIGHT, 1)
		-- the arms: the bottom half of a ring, clipped
		local clip = at(f, s, 3, 14, 18, 8)
		clip.ClipsDescendants = true
		ring(clip, s, 0, -10, 18, 18, IRON, 2.2)
		block(f, s, 2, 13, 3.4, 3.4, IRON, IRON_LIGHT, 0.6).Rotation = 45
		block(f, s, 18.6, 13, 3.4, 3.4, IRON, IRON_LIGHT, 0.6).Rotation = 45
	end,
	tower = function(f, s)
		block(f, s, 6, 8, 12, 14, STONE, STONE_LIGHT, 1)
		block(f, s, 5, 3, 3.4, 6, STONE_LIGHT, Color3.new(1, 1, 1), 0.5)
		block(f, s, 10.3, 3, 3.4, 6, STONE_LIGHT, Color3.new(1, 1, 1), 0.5)
		block(f, s, 15.6, 3, 3.4, 6, STONE_LIGHT, Color3.new(1, 1, 1), 0.5)
		block(f, s, 9.8, 14, 4.4, 8, Style.WOOD, Style.WOOD, 2)
	end,
	chain = function(f, s)
		ring(f, s, 0, 9, 9, 6, IRON, 2)
		ring(f, s, 7.5, 9, 9, 6, IRON_LIGHT, 2)
		ring(f, s, 15, 9, 9, 6, IRON, 2)
	end,
}

-- An icon of `kind`, `size` px square (24 is the design size), not parented.
function Icons.make(kind: string, size: number): GuiObject
	if Icons.SHEET ~= "" and CELL[kind] then
		local image = Instance.new("ImageLabel")
		image.Name = "Icon"
		image.BackgroundTransparency = 1
		image.Image = Icons.SHEET
		image.ImageRectOffset = Vector2.new(CELL[kind] * 128, 0)
		image.ImageRectSize = Vector2.new(128, 128)
		image.Size = UDim2.fromOffset(size, size)
		return image
	end
	local f = Instance.new("Frame")
	f.Name = "Icon"
	f.BackgroundTransparency = 1
	f.Size = UDim2.fromOffset(size, size)
	local draw = DRAW[kind]
	if draw then
		draw(f, size / 24)
	end
	return f
end

return Icons
