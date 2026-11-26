--!strict
-- Controller button pictures on buttons (Jakub, 2026-11-13: "I'm trying with the PS4 controller but I don't know how to
-- click anything"). Roblox's UserInputService:GetImageForKeyCode gives the picture for the controller that's plugged in:
-- PlayStation shapes on a PS4/PS5 pad, Xbox letters on an Xbox pad. A picture only shows while a controller is being
-- used (Device.usingGamepad), so mouse and touch players never see it.

local UserInputService = game:GetService("UserInputService")

local Device = require(script.Parent.Device)

local PadIcons = {}

local all: { { image: ImageLabel, key: Enum.KeyCode } } = {}

local function refresh()
	local show = Device.usingGamepad()
	for _, entry in all do
		if show then
			entry.image.Image = UserInputService:GetImageForKeyCode(entry.key)
		end
		entry.image.Visible = show
	end
end

-- A button picture for `key` on `parent` (e.g. R2 on the HOLD button). Returns the ImageLabel.
function PadIcons.attach(parent: Instance, key: Enum.KeyCode, size: number, position: UDim2, anchor: Vector2?): ImageLabel
	local image = Instance.new("ImageLabel")
	image.Name = "PadIcon"
	image.BackgroundTransparency = 1
	image.ScaleType = Enum.ScaleType.Fit
	image.Size = UDim2.fromOffset(size, size)
	image.Position = position
	image.AnchorPoint = anchor or Vector2.new(0.5, 0.5)
	image.ZIndex = 8
	image.Visible = false
	image.Parent = parent
	table.insert(all, { image = image, key = key })
	refresh()
	return image
end

-- The picture for `key` right now (for a hint line).
function PadIcons.image(key: Enum.KeyCode): string
	return UserInputService:GetImageForKeyCode(key)
end

Device.onChanged(refresh)
UserInputService.GamepadConnected:Connect(refresh)

return PadIcons
