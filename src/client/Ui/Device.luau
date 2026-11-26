--!strict
-- Phone, tablet, PC or console, so the HUD can lay itself out per screen (from Airplanes, 2026-11-13:
-- src/client/Ui/Device.luau).
--   phone:   a touch screen whose short side is under 500 points (phones held sideways are about 315-430 high under the
--            Roblox top bar)
--   tablet:  any other touch screen (iPads)
--   console: Roblox's TV mode, GuiService:IsTenFootInterface() (Xbox, PlayStation)
--   pc:      mouse and keyboard
-- Phones and tablets share the touch layout (isTouch); consoles get the PC layout bigger, in the TV safe area, and
-- controller support (usingGamepad: hints, window selection). A DEV preview fakes any of them on a PC (setPreview): the
-- HUD shrinks to that screen's size in the middle (see README.md). `slot(name)` gives a button's place per kind: fill
-- SLOTS in for your game.

local GuiService = game:GetService("GuiService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

export type Kind = "phone" | "tablet" | "pc" | "console"
export type Preview = { kind: Kind, size: Vector2 }

local PHONE_SHORT_SIDE = 500

local Device = {}

-- Where each button of a side column sits, per kind (positions inside that column's container). Example from Airplanes'
-- right column: one column on a PC and a console, a 2x2 grid under the boss pill on a touch screen (with gaps measured on
-- screen: the pill's real height with its shadow, each button's depth and the picture sticking up above it, README "Gaps").
local SLOTS: { [string]: { [string]: UDim2 } } = {
	pc = {
		first = UDim2.new(1, -4, 0, 128),
		second = UDim2.new(1, -4, 0, 236),
		third = UDim2.new(1, -4, 0, 340),
		fourth = UDim2.new(1, -4, 0, 444),
	},
	touch = {
		first = UDim2.new(1, 0, 0, 121),
		second = UDim2.new(1, -176, 0, 121),
		third = UDim2.new(1, 0, 0, 236),
		fourth = UDim2.new(1, -176, 0, 236),
	},
}

local preview: Preview? = nil
local changed = Instance.new("BindableEvent")
local lastKind: Kind? = nil
local lastGamepad = false

local function screenSize(): Vector2
	local camera = Workspace.CurrentCamera
	return if camera then camera.ViewportSize else Vector2.new(1280, 720)
end

function Device.kind(): Kind
	if preview then
		return preview.kind
	end
	if GuiService:IsTenFootInterface() then
		return "console"
	end
	if UserInputService.TouchEnabled and not UserInputService.MouseEnabled then
		local size = screenSize()
		return if math.min(size.X, size.Y) < PHONE_SHORT_SIDE then "phone" else "tablet"
	end
	return "pc"
end

function Device.isTouch(): boolean
	local kind = Device.kind()
	return kind == "phone" or kind == "tablet"
end

-- Playing with a controller right now (a console, or a gamepad on a PC).
function Device.usingGamepad(): boolean
	if Device.kind() == "console" then
		return true
	end
	return UserInputService:GetLastInputType().Name:sub(1, 7) == "Gamepad"
end

function Device.preview(): Preview?
	return preview
end

-- The DEV preview on a PC: nil turns it off.
function Device.setPreview(new: Preview?)
	preview = new
	lastKind = Device.kind()
	changed:Fire()
end

-- Runs `fn` whenever the kind, the preview or the controller use changes. Call it once yourself too.
function Device.onChanged(fn: () -> ())
	changed.Event:Connect(fn)
end

function Device.slot(name: string): UDim2
	local slots = if Device.isTouch() then SLOTS.touch else SLOTS.pc
	return slots[name] or SLOTS.pc[name] or UDim2.new()
end

local function check()
	local kind = Device.kind()
	local gamepad = Device.usingGamepad()
	if kind ~= lastKind or gamepad ~= lastGamepad then
		lastKind = kind
		lastGamepad = gamepad
		changed:Fire()
	end
end

lastKind = Device.kind()
lastGamepad = Device.usingGamepad()
local camera = Workspace.CurrentCamera
if camera then
	camera:GetPropertyChangedSignal("ViewportSize"):Connect(check)
end
UserInputService.LastInputTypeChanged:Connect(check)

return Device
