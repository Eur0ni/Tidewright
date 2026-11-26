--!strict
-- Builds the whole map in Edit mode. In the Studio command bar:
--   require(game.ServerStorage.Tools.BuildWorld:Clone())
-- (the Clone skips require's cache). Then save the place (Ctrl+S). The place file is not in Git,
-- so everything on the map must come from scripts here (and props from assets/Props.rbxm).
--
-- Phase 1 "grey bay": plain rock islands from Config/Map, sea lanes drawn on the water, a dock to stand on.
-- Phase 3 replaces the islands with Jakub's models (same names and attributes, so the game code doesn't change).

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)

local BUILT_MARK = "BuiltAt"

-- A second press while building would build twice (lesson builder-pressed-twice-mixes).
if (Workspace:GetAttribute(BUILT_MARK) or 0) > os.time() - 3 then
	warn("[BuildWorld] Built a moment ago: wait a few seconds")
	return nil
end
Workspace:SetAttribute(BUILT_MARK, os.time())

for _, name in { "Bay", "Dock", "Baseplate" } do
	local old = Workspace:FindFirstChild(name)
	if old then
		old:Destroy()
	end
end
local oldSpawn = Workspace:FindFirstChildOfClass("SpawnLocation")
if oldSpawn then
	oldSpawn:Destroy()
end

local WATER_Y = 0
local SIZE = { home = 22, great = 19, cove = 14, reef = 13 }
local HEIGHT = { home = 9, great = 8, cove = 6, reef = 4 }
local ROCK = Color3.fromRGB(86, 88, 92)
local ROCK_TOP = Color3.fromRGB(104, 106, 100)
local WATER = Color3.fromRGB(38, 64, 82)
local LANE = Color3.fromRGB(120, 146, 160)

local function part(props: { [string]: any }): Part
	local p = Instance.new("Part")
	p.Anchored = true
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Material = Enum.Material.SmoothPlastic
	for key, value in props do
		(p :: any)[key] = value
	end
	return p
end

local function cylinder(name: string, radius: number, height: number, centre: Vector3, color: Color3, material: Enum.Material): Part
	return part({
		Name = name,
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(height, radius * 2, radius * 2),
		CFrame = CFrame.new(centre) * CFrame.Angles(0, 0, math.rad(90)),
		Color = color,
		Material = material,
	})
end

local bay = Instance.new("Folder")
bay.Name = "Bay"

-- The water: one big plane. Ships and islands sit on it.
local water = part({
	Name = "Water",
	Size = Vector3.new(2048, 1, 2048),
	CFrame = CFrame.new(0, WATER_Y - 0.5, 0),
	Color = WATER,
	Material = Enum.Material.SmoothPlastic,
	Reflectance = 0.08,
	CanCollide = true,
})
water.Parent = bay

-- Sea lanes: faint strips between island edges, so players see where ships can go.
local lanes = Instance.new("Folder")
lanes.Name = "Lanes"
for _, lane in Map.LANES do
	local a, b = Map.get(lane[1]) :: Map.Island, Map.get(lane[2]) :: Map.Island
	local pa, pb = Vector3.new(a.x, WATER_Y + 0.05, a.z), Vector3.new(b.x, WATER_Y + 0.05, b.z)
	local length = (pb - pa).Magnitude - SIZE[a.kind] - SIZE[b.kind]
	if length > 1 then
		local mid = pa + (pb - pa).Unit * (SIZE[a.kind] + length / 2)
		local strip = part({
			Name = `{lane[1]}-{lane[2]}`,
			Size = Vector3.new(1.6, 0.1, length),
			CFrame = CFrame.lookAt(mid, pb),
			Color = LANE,
			Transparency = 0.35,
			CanCollide = false,
			CanQuery = false,
			CastShadow = false,
		})
		strip.Parent = lanes
	end
end
lanes.Parent = bay

-- Islands: a Model per island, named by its id. The client colours "Flag" by owner and clicks "Land".
local islands = Instance.new("Folder")
islands.Name = "Islands"
for _, island in Map.ISLANDS do
	local model = Instance.new("Model")
	model.Name = island.id
	model:SetAttribute("IslandId", island.id)
	model:SetAttribute("Kind", island.kind)
	local radius, height = SIZE[island.kind], HEIGHT[island.kind]
	local base = Vector3.new(island.x, WATER_Y, island.z)

	local land = cylinder("Land", radius, height, base + Vector3.new(0, height / 2 - 1, 0), ROCK, Enum.Material.Slate)
	land.Parent = model
	local top = cylinder("Top", radius * 0.82, 1, base + Vector3.new(0, height - 0.5, 0), ROCK_TOP, Enum.Material.Rock)
	top.Parent = model
	local flag = cylinder("Flag", radius * 0.55, 0.4, base + Vector3.new(0, height + 0.2, 0), Color3.fromRGB(120, 116, 106), Enum.Material.SmoothPlastic)
	flag.CanQuery = true
	flag.Parent = model
	if island.kind == "home" or island.kind == "great" then
		-- A lighthouse-ish pillar marks the places that launch ships.
		local tower = part({
			Name = "Tower",
			Size = Vector3.new(3, 10, 3),
			CFrame = CFrame.new(base + Vector3.new(radius * 0.45, height + 5, 0)),
			Color = Color3.fromRGB(196, 190, 176),
			Material = Enum.Material.Concrete,
		})
		tower.Parent = model
		local lamp = part({
			Name = "Lamp",
			Shape = Enum.PartType.Ball,
			Size = Vector3.new(3, 3, 3),
			CFrame = CFrame.new(base + Vector3.new(radius * 0.45, height + 11, 0)),
			Color = Color3.fromRGB(255, 214, 140),
			Material = Enum.Material.Neon,
			CanCollide = false,
		})
		local light = Instance.new("PointLight")
		light.Color = Color3.fromRGB(255, 200, 130)
		light.Range = 26
		light.Brightness = 1.2
		light.Parent = lamp
		lamp.Parent = model
	end

	local label = Instance.new("BillboardGui")
	label.Name = "Label"
	label.Size = UDim2.fromOffset(120, 18)
	label.StudsOffsetWorldSpace = Vector3.new(0, height + 6, 0)
	-- Drawn over the world: from the high camera the island's near edge would cut a name in half. (The MCP's
	-- screen_capture leaves always-on-top labels out of its pictures; players do see them.)
	label.AlwaysOnTop = true
	label.MaxDistance = 900
	label.LightInfluence = 0
	local text = Instance.new("TextLabel")
	text.BackgroundTransparency = 1
	text.Size = UDim2.fromScale(1, 1)
	text.FontFace = Font.new("rbxasset://fonts/families/Merriweather.json", Enum.FontWeight.Bold)
	text.TextScaled = true
	text.TextColor3 = Color3.fromRGB(236, 226, 200)
	text.TextStrokeTransparency = 0.2
	text.TextStrokeColor3 = Color3.fromRGB(20, 16, 12)
	text.Text = island.name
	text.Parent = label
	label.Parent = land

	model.PrimaryPart = land
	model.Parent = islands
end
islands.Parent = bay
bay.Parent = Workspace

-- The dock (lobby for now): a wooden pier south of the bay where players spawn.
local dock = Instance.new("Model")
dock.Name = "Dock"
local deck = part({
	Name = "Deck",
	Size = Vector3.new(60, 2, 40),
	CFrame = CFrame.new(0, 3, 430),
	Color = Color3.fromRGB(92, 70, 50),
	Material = Enum.Material.WoodPlanks,
})
deck.Parent = dock
local spawn = Instance.new("SpawnLocation")
spawn.Name = "Spawn"
spawn.Anchored = true
spawn.Size = Vector3.new(10, 1, 10)
spawn.CFrame = CFrame.new(0, 4.5, 440)
spawn.Transparency = 1
spawn.CanCollide = false
spawn.Duration = 0
spawn.Parent = dock
dock.PrimaryPart = deck
dock.Parent = Workspace

-- Dusk light with a thin fog, so the whole bay still reads from the strategy camera (lesson far-objects-in-fog).
Lighting.ClockTime = 17.7
Lighting.Brightness = 2.6
Lighting.ExposureCompensation = 0.5
Lighting.Ambient = Color3.fromRGB(92, 98, 110)
Lighting.OutdoorAmbient = Color3.fromRGB(132, 140, 152)
for _, child in Lighting:GetChildren() do
	if child:IsA("Atmosphere") then
		child:Destroy() -- the Baseplate template can have two (lesson duplicate-lighting)
	end
end
local atmosphere = Instance.new("Atmosphere")
atmosphere.Density = 0.28
atmosphere.Offset = 0.1
atmosphere.Color = Color3.fromRGB(150, 160, 172)
atmosphere.Decay = Color3.fromRGB(80, 92, 108)
atmosphere.Glare = 0
atmosphere.Haze = 1.4
atmosphere.Parent = Lighting

print(`[BuildWorld] Built {#Map.ISLANDS} islands, {#Map.LANES} lanes and the dock. Save the place (Ctrl+S).`)
return nil
