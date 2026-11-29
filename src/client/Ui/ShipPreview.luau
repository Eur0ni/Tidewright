--!strict
-- The Chandler's big preview with the real ship (part of the v2 ship test, Match/ShipArt): for a sail or hull item
-- it draws the close-up v2 ship (LOD0) in a ViewportFrame over the painting, upright (no heel), wearing that item
-- with the free look in the other slot. Everything else, and everything while the switch is v1, keeps the painting.
-- Only the picture changes: the item list, prices, owned / buy / locked states and Buy are the shop's own.

local ReplicatedStorage = game:GetService("ReplicatedStorage")

local Seats = require(ReplicatedStorage.Shared.Config.Seats)
local ShipArt = require(script.Parent.Parent.Match.ShipArt)
local MatchState = require(script.Parent.Parent.Match.MatchState)

local ShipPreview = {}

local NAME = "ShipPreview"
local SKY_TOP = Color3.fromRGB(214, 168, 112) -- late-afternoon sky over the grey-blue sea (BuildWorld's light)
local SKY_LOW = Color3.fromRGB(96, 112, 120)
local SEA = Color3.fromRGB(46, 66, 80)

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
	local v = Instance.new("ViewportFrame")
	v.Name = NAME
	v.Size = UDim2.fromScale(1, 1)
	v.BackgroundColor3 = Color3.new(1, 1, 1)
	v.BorderSizePixel = 0
	-- a ViewportFrame has no sky light or sun: a strong ambient and a warm key light from the camera's side
	v.Ambient = Color3.fromRGB(205, 192, 176)
	v.LightColor = Color3.fromRGB(255, 236, 206)
	v.LightDirection = Vector3.new(-1, -0.75, 0.2)
	local sky = Instance.new("UIGradient")
	sky.Rotation = 90
	sky.Color = ColorSequence.new(SKY_TOP, SKY_LOW)
	sky.Parent = v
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
	local ship = if sail or hull then ShipArt.closeUp(sail, hull, Seats.color(math.max(MatchState.mySeat, 1))) else nil
	if not ship then
		local old = holder:FindFirstChild(NAME)
		if old then
			old:Destroy()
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
	water.CFrame = CFrame.new(0, -0.1, 0)
	water.Color = SEA
	water.Material = Enum.Material.SmoothPlastic
	water.Parent = v
	-- a broadside three-quarter view from starboard (the bow is -Z, to the left of the picture): the ship fills the
	-- wide frame from keel to pennant, upright
	local camera = v.CurrentCamera :: Camera
	local target = Vector3.new(0, 6.4, -0.6)
	camera.CFrame = CFrame.lookAt(target + Vector3.new(0.92, 0.12, -0.37).Unit * 24, target)
	return true
end

return ShipPreview
