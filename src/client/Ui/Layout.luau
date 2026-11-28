--!strict
-- How every HUD layer fits the screen (docs/DESIGN.md 7 "phone and console UI", roblox-brain modules/DeviceLayout).
-- One scale for all layers, and on a console the TV safe area:
--   Layout.attach(gui) -> Frame   puts the shared UIScale on a ScreenGui and a "Screen" frame in it; build the layer
--                                 inside that frame (positions from its edges, as before). PC, phone and tablet: the
--                                 frame is the whole screen. Console: 92% of it, centred (TVs cut the edges off), and
--                                 everything 10% bigger (read from the couch).
--   Layout.width()                the frame's width in the HUD's own pixels (for "is there room" maths)
--   Layout.middle(want)           how wide a line or card in the top middle may be: `want`, or less on a narrow
--                                 screen so it stays between the captains list (left) and the coin plate / messages
--                                 (right), both SIDE wide
--   Layout.height()               the frame's height in the HUD's own pixels (under Roblox's top bar)
--   Layout.topRowRoom()           whether the Rules button fits in the top row between the clock and the coin plate
--   Layout.onChanged(fn)          after the screen size or the device kind changes (the frames are already updated)
-- Phones keep the PC layout at 72% (the smallest that reads); the touch thumbstick and jump button are hidden during
-- a match (the character can't walk), so the bottom corners are free for Ready.

local GuiService = game:GetService("GuiService")
local Workspace = game:GetService("Workspace")

local Device = require(script.Parent.Device)

local Layout = {}

local SAFE = 0.92 -- a console's share of the screen inside the TV safe area
Layout.SIDE = 10 + 260 + 8 -- the captains list (10 from the edge, 260 wide) and a gap; the right column matches it

type Attached = { scale: UIScale, screen: Frame }
local attached: { Attached } = {}
local listeners: { () -> () } = {}

local function viewport(): Vector2
	local camera = Workspace.CurrentCamera
	return if camera then camera.ViewportSize else Vector2.new(1280, 720)
end

local function share(): number
	return if Device.kind() == "console" then SAFE else 1
end

function Layout.scale(): number
	local height = viewport().Y * share()
	if Device.kind() == "console" then
		return math.clamp(height / 760 * 1.1, 0.8, 1.6)
	end
	return math.clamp(height / 760, 0.72, 1.25)
end

function Layout.width(): number
	return viewport().X * share() / Layout.scale()
end

function Layout.height(): number
	return (viewport().Y - GuiService:GetGuiInset().Y) * share() / Layout.scale()
end

-- The top row: the clock (300 wide, centred), the Rules button (84) 10 left of the coin plate (170, 10 from the edge).
function Layout.topRowRoom(): boolean
	local width = Layout.width()
	return width / 2 + 150 + 10 + 84 <= width - 190
end

-- The HUD's two arrangements (Figma "Tidewright HUD"): on a PC the one from Jakub's mockup (the clock top left over the
-- captains list, the offer card top middle); on a short screen (phones) the clock top middle, the offer card in the
-- right column and the island panel's buttons stacked (icon over the word). Layout.k() shrinks the compact pieces on
-- the smallest phones so they still fit side by side.
function Layout.compact(): boolean
	return Layout.height() < 600
end

function Layout.k(): number
	return if Layout.compact() then math.clamp(Layout.height() / 461, 0.78, 1) else 1
end

-- The offer card (578 wide) fits in the top middle between the clock (10 + 266) and the coin plate (404 + 10).
function Layout.offerOnTop(): boolean
	return not Layout.compact() and Layout.width() >= 276 + 578 + 414 + 24
end

function Layout.middle(want: number): number
	return math.max(math.min(want, Layout.width() - 2 * Layout.SIDE), 240)
end

local function apply(a: Attached)
	a.scale.Scale = Layout.scale()
	local s = share()
	a.screen.Size = UDim2.fromScale(s, s)
end

function Layout.attach(gui: ScreenGui): Frame
	local scale = Instance.new("UIScale")
	scale.Name = "LayoutScale"
	local screen = Instance.new("Frame")
	screen.Name = "Screen"
	screen.BackgroundTransparency = 1
	screen.AnchorPoint = Vector2.new(0.5, 0.5)
	screen.Position = UDim2.fromScale(0.5, 0.5)
	local a = { scale = scale, screen = screen }
	apply(a)
	table.insert(attached, a)
	scale.Parent = gui
	screen.Parent = gui
	return screen
end

function Layout.onChanged(fn: () -> ())
	table.insert(listeners, fn)
end

local function changed()
	for _, a in attached do
		apply(a)
	end
	for _, fn in listeners do
		task.spawn(fn)
	end
end

local camera = Workspace.CurrentCamera
if camera then
	camera:GetPropertyChangedSignal("ViewportSize"):Connect(changed)
end
Device.onChanged(changed)

return Layout
