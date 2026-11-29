--!strict
-- Which ship model the board shows. "v1" is the ship in the game today and the default. "v2" is the Blender ship
-- (prototypes/blender-ship, imported by tools/ShipV2Import into Assets.ShipsV2): a TEST, behind a developer-only
-- switch, so nothing changes for players.
--
-- The switch (Studio only): set the Workspace attribute DevShipArt = "v2" before a match starts. Optional:
--   DevShipLooks = "mix"            every captain gets a different sail and hull (to test that cosmetics never hide
--                                   whose ship it is), or "crimson,copper" = that sail and hull for everyone
--   DevShipRing  = "base" | "thin"  force the small-screen or the PC captain ring
-- Undo: clear DevShipArt (or delete this file's call in BoardView.makeShip). The v1 models are not touched.
--
-- A v2 board ship is: Root (invisible, the pivot: waterline, bow at -Z), the captain ring, and ONE of two detail
-- levels, picked from how far the strategy camera is: LOD2 (3 parts) for the whole board, LOD1 when zoomed in.
-- Cosmetics only swap textures on the Sail and hull parts. The captain's pennant and ring take the seat colour and
-- are not part of any look, so a cosmetic can never change whose ship it reads as.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Seats = require(ReplicatedStorage.Shared.Config.Seats)
local Layout = require(script.Parent.Parent.Ui.Layout)

local ShipArt = {}

local HIDDEN = "AlwaysHidden" -- BoardView's fades skip parts with this attribute
local SAILS = { "plain", "crimson", "night", "striped", "gull", "charter" }
local HULLS = { "tarred", "white", "copper", "green", "blue", "ember" }
local NEAR, FAR = 225, 265 -- camera distance (studs): closer than NEAR shows LOD1, farther than FAR shows LOD2
local PITCH_SIN = math.sin(math.rad(52)) -- the strategy camera looks 52 degrees down (StrategyCamera.luau)
local SEA = Color3.fromRGB(46, 66, 80) -- tools/BuildWorld WATER

type Look = { sail: string, hull: string }
type Entry = { model: Model, root: BasePart, lods: { [number]: Model }, shown: number }
local entries: { Entry } = {}
local level = 2

local function assets(): Instance?
	local folder = ReplicatedStorage:FindFirstChild("Assets")
	return folder and folder:FindFirstChild("ShipsV2")
end

-- Is the v2 test on? Only in Studio, only with the attribute, and only when the models are there.
function ShipArt.enabled(): boolean
	if not RunService:IsStudio() or Workspace:GetAttribute("DevShipArt") ~= "v2" then
		return false
	end
	local folder = assets()
	return folder ~= nil and folder:FindFirstChild("ShipV2_LOD2") ~= nil and folder:FindFirstChild("ShipV2_LOD1") ~= nil
end

local function look(seat: number): Look
	local dev = Workspace:GetAttribute("DevShipLooks")
	if dev == "mix" then
		local k = (math.max(seat, 1) - 1) % 6 + 1
		return { sail = SAILS[k], hull = HULLS[k] }
	elseif type(dev) == "string" then
		local sail, hull = string.match(dev, "^(%w+),(%w+)$")
		if sail and hull then
			return { sail = sail, hull = hull }
		end
	end
	return { sail = "plain", hull = "tarred" }
end

-- LOD1: a look is a ready-made SurfaceAppearance, cloned onto the part.
local function dress1(model: Model, wear: Look)
	local folder = assets()
	local looks = folder and folder:FindFirstChild("Looks_LOD1")
	if not looks then
		return
	end
	for part, name in { Sail = `Sail.{wear.sail}`, Hull_Planks = `Hull_Planks.{wear.hull}`, Hull_Bottom = `Hull_Bottom.{wear.hull}`, Trim = `Trim.{wear.hull}` } do
		local target = model:FindFirstChild(part)
		local source = looks:FindFirstChild(name)
		if target and source then
			local old = target:FindFirstChildWhichIsA("SurfaceAppearance")
			if old then
				old:Destroy()
			end
			source:Clone().Parent = target
		end
	end
end

-- LOD2: colour only, so a look is a texture id.
local function dress2(model: Model, wear: Look)
	local folder = assets()
	local looks = folder and folder:FindFirstChild("Looks_LOD2")
	if not looks then
		return
	end
	for part, name in { Sail = `Sail_{wear.sail}`, Body = `Body_{wear.hull}` } do
		local target = model:FindFirstChild(part)
		local id = looks:GetAttribute(name)
		if target and target:IsA("MeshPart") and type(id) == "string" then
			target.TextureID = id
		end
	end
end

-- The captain's own cloth: never part of a look.
local function captain(model: Model, colour: Color3)
	local cloth = model:FindFirstChild("Captain")
	if cloth and cloth:IsA("MeshPart") then
		local appearance = cloth:FindFirstChildWhichIsA("SurfaceAppearance")
		if appearance then
			appearance.Color = colour
		else
			cloth.Color = colour
		end
	end
end

-- The captain ring: a matte oval on the water round the hull. No collisions, ignored by taps (CanQuery off).
-- "thin" (PC): a rim only; the middle is sea-coloured. "base" (small screens): a wider rim and a see-through plate,
-- because a thin rim is under half a point wide on a phone.
local function ring(root: BasePart, colour: Color3, parent: Instance)
	local style = Workspace:GetAttribute("DevShipRing")
	local base = if style == "base" then true elseif style == "thin" then false else Layout.compact()
	local function oval(name: string, long: number, wide: number, lift: number, c: Color3, transparency: number)
		local p = Instance.new("Part")
		p.Name = name
		p.Shape = Enum.PartType.Cylinder
		p.Size = Vector3.new(0.06, wide, long)
		p.Material = Enum.Material.SmoothPlastic
		p.Color = c
		p.Transparency = transparency
		p.Anchored = true
		p.CanCollide = false
		p.CanQuery = false
		p.CanTouch = false
		p.CastShadow = false
		p.CFrame = root.CFrame * CFrame.new(0, lift, -1.2) * CFrame.Angles(0, 0, math.rad(90))
		p.Parent = parent
	end
	if base then
		oval("CaptainRing", 17.6, 8.2, 0.14, colour, 0)
		oval("CaptainRingPlate", 15.6, 6.2, 0.17, colour:Lerp(SEA, 0.55), 0)
	else
		oval("CaptainRing", 15.8, 6.6, 0.14, colour, 0)
		oval("CaptainRingPlate", 14.6, 5.4, 0.17, SEA, 0)
	end
end

local function show(entry: Entry, lod: number)
	if entry.shown == lod then
		return
	end
	-- BoardView fades a ship by setting the Transparency of the parts it can see, so the detail level coming in takes
	-- over the one going out: a ship fading into the fog never pops back fully visible when the camera zooms.
	local alpha = 0
	local old = entry.lods[entry.shown]
	if old then
		for _, p in old:GetDescendants() do
			if p:IsA("BasePart") and not p:GetAttribute(HIDDEN) then
				alpha = p.Transparency
				break
			end
		end
		old.Parent = nil
	end
	local new = entry.lods[lod]
	for _, p in new:GetDescendants() do
		if p:IsA("BasePart") and not p:GetAttribute(HIDDEN) then
			p.Transparency = alpha
		end
	end
	new:PivotTo(entry.root.CFrame)
	new.Parent = entry.model
	entry.shown = lod
end

-- A v2 board ship for this seat, or nil when the test is off (the caller then builds the v1 ship).
function ShipArt.make(seat: number): Model?
	if not ShipArt.enabled() then
		return nil
	end
	local folder = assets() :: Instance
	local colour = Seats.color(seat)
	local wear = look(seat)
	local model = Instance.new("Model")
	local root = Instance.new("Part")
	root.Name = "Root"
	root.Size = Vector3.one
	root.Transparency = 1
	root.Anchored = true
	root.CanCollide = false
	root.CanQuery = false
	root.CanTouch = false
	root:SetAttribute(HIDDEN, true)
	root.Parent = model
	local lods: { [number]: Model } = {}
	for lod, name in { [1] = "ShipV2_LOD1", [2] = "ShipV2_LOD2" } do
		local copy = (folder:FindFirstChild(name) :: Model):Clone()
		copy.Name = `Art{lod}`
		local inner = copy:FindFirstChild("Root")
		if inner and inner:IsA("BasePart") then
			inner:SetAttribute(HIDDEN, true)
		end
		if lod == 1 then
			dress1(copy, wear)
		else
			dress2(copy, wear)
		end
		captain(copy, colour)
		lods[lod] = copy
	end
	ring(root, colour, model)
	local entry: Entry = { model = model, root = root, lods = lods, shown = 0 }
	show(entry, level)
	table.insert(entries, entry)
	model.AncestryChanged:Connect(function(_, parent)
		if parent == nil then
			local at = table.find(entries, entry)
			if at then
				table.remove(entries, at)
			end
			for _, spare in entry.lods do
				spare:Destroy()
			end
		end
	end)
	return model
end

-- One check for all ships: the strategy camera's distance decides the detail level (with a dead band).
RunService.Heartbeat:Connect(function()
	if #entries == 0 then
		return
	end
	local camera = Workspace.CurrentCamera
	local distance = camera.CFrame.Position.Y / PITCH_SIN
	local want = level
	if distance < NEAR then
		want = 1
	elseif distance > FAR then
		want = 2
	end
	if want ~= level then
		level = want
	end
	for _, entry in entries do
		if entry.shown ~= level and entry.model.Parent then
			show(entry, level)
		end
	end
end)

return ShipArt
