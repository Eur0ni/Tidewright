--!strict
-- The Chandler's big preview with the real ship (part of the v2 ship test, Match/ShipArt): for a sail or hull item
-- it draws the close-up v2 ship (LOD0) in a ViewportFrame over the painting, upright (no heel), wearing that item
-- with the free look in the other slot. With DevCosmeticArt on (Match/CosmeticArt), a figurehead, lantern or banner is
-- drawn on the ship too, the camera close on its mount. Everything else, and everything while the switch is v1, keeps
-- the painting.
-- Only the picture changes: the item list, prices, owned / buy / locked states and Buy are the shop's own.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Seats = require(ReplicatedStorage.Shared.Config.Seats)
local ShipArt = require(script.Parent.Parent.Match.ShipArt)
local CosmeticArt = require(script.Parent.Parent.Match.CosmeticArt)
local MatchState = require(script.Parent.Parent.Match.MatchState)

local ShipPreview = {}

local NAME = "ShipPreview"
local SKY_TOP = Color3.fromRGB(214, 168, 112) -- late-afternoon sky over the grey-blue sea (BuildWorld's light)
local SKY_LOW = Color3.fromRGB(96, 112, 120)
local SEA = Color3.fromRGB(46, 66, 80)
-- where the camera looks for a part on the ship (scale 1): from the mount, which way and how far it stands
local CLOSE = {
	figurehead = { mount = "Figurehead", offset = Vector3.new(0, -0.05, -0.25), from = Vector3.new(0.85, 0.15, -0.5), distance = 3.2 },
	lantern = { mount = "LanternStern", offset = Vector3.new(0, 0.15, 0.25), from = Vector3.new(0.75, 0.25, 0.6), distance = 2.8 },
	banner = { mount = "Banner", offset = Vector3.new(0, 0.42, -0.75), from = Vector3.new(1, 0.08, -0.15), distance = 3.6 },
} :: { [string]: { mount: string, offset: Vector3, from: Vector3, distance: number } }
local WIDE = { ["lantern-twin"] = 1.35 } -- parts wider than the others: the camera steps back

-- "sails-crimson" -> sail "crimson"; "hull-copper" -> hull "copper"; anything else -> nil
local function lookOf(id: string): (string?, string?)
	local sail = string.match(id, "^sails%-(%w+)$")
	if sail then
		return sail, nil
	end
	local hull = string.match(id, "^hull%-(%w+)$")
	return nil, hull
end

local function frame(holder: ImageLabel): ViewportFrame
	local existing = holder:FindFirstChild(NAME)
	if existing and existing:IsA("ViewportFrame") then
		return existing
	end
	-- The sky is its own frame behind the ship: a UIGradient on the ViewportFrame itself tints everything in it, and
	-- made the ship nearly black (seen 30 Nov).
	local sky = Instance.new("Frame")
	sky.Name = NAME .. "Sky"
	sky.Size = UDim2.fromScale(1, 1)
	sky.BackgroundColor3 = Color3.new(1, 1, 1)
	sky.BorderSizePixel = 0
	local skyGradient = Instance.new("UIGradient")
	skyGradient.Rotation = 90
	skyGradient.Color = ColorSequence.new(SKY_TOP, SKY_LOW)
	skyGradient.Parent = sky
	sky.Parent = holder
	local v = Instance.new("ViewportFrame")
	v.Name = NAME
	v.Size = UDim2.fromScale(1, 1)
	v.BackgroundTransparency = 1
	v.BorderSizePixel = 0
	v.ZIndex = sky.ZIndex + 1
	-- a ViewportFrame has no sky light or sun: a strong ambient and a warm key light from the camera's side
	v.Ambient = Color3.fromRGB(205, 192, 176)
	v.LightColor = Color3.fromRGB(255, 236, 206)
	v.LightDirection = Vector3.new(-1, -0.75, 0.2)
	local camera = Instance.new("Camera")
	camera.FieldOfView = 34
	camera.Parent = v
	v.CurrentCamera = camera
	v.Parent = holder
	return v
end

-- Draws the item in the preview. Returns true when it drew the ship (the shop then hides the painting).
function ShipPreview.draw(holder: ImageLabel, item: { id: string }): boolean
	local sail, hull = lookOf(item.id)
	local slot = CosmeticArt.slotOf(item.id)
	local colour = Seats.color(math.max(MatchState.mySeat, 1))
	local ship = nil
	if sail or hull then
		ship = ShipArt.closeUp(sail, hull, colour)
	elseif slot and CosmeticArt.enabled() then
		ship = ShipArt.closeUp(nil, nil, colour, { [slot] = item.id } :: any)
	end
	if not ship then
		for _, name in { NAME, NAME .. "Sky" } do
			local old = holder:FindFirstChild(name)
			if old then
				old:Destroy()
			end
		end
		return false
	end
	local v = frame(holder)
	for _, c in v:GetChildren() do
		if c:IsA("Model") or c:IsA("BasePart") then
			c:Destroy()
		end
	end
	ship:PivotTo(CFrame.new())
	ship.Parent = v
	local water = Instance.new("Part")
	water.Name = "Water"
	water.Anchored = true
	water.Size = Vector3.new(400, 0.2, 400)
	-- a hull item shows a strip below the waterline too (the Copper Bottom's copper; the ship stays upright)
	water.CFrame = CFrame.new(0, if hull then -0.7 else -0.1, 0)
	water.Color = SEA
	water.Material = Enum.Material.SmoothPlastic
	water.Parent = v
	-- a broadside three-quarter view from starboard (the bow is -Z, to the left of the picture): the ship fills the
	-- wide frame from keel to pennant, upright
	local camera = v.CurrentCamera :: Camera
	local close = slot and CLOSE[slot]
	local root = ship:FindFirstChild("Root")
	local mount = close and root and root:FindFirstChild(close.mount)
	if close and mount and mount:IsA("Attachment") then
		-- close on the part: the bow, the stern rail or the masthead
		local target = mount.WorldPosition + close.offset
		camera.CFrame = CFrame.lookAt(target + close.from.Unit * close.distance * (WIDE[item.id] or 1), target)
		return true
	end
	local target = Vector3.new(0, 6.4, -0.6)
	camera.CFrame = CFrame.lookAt(target + Vector3.new(0.92, 0.12, -0.37).Unit * 24, target)
	return true
end

return ShipPreview
