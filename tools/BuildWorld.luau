--!strict
-- Builds the whole map in Edit mode. In the Studio command bar:
--   require(game.ServerStorage.Tools.BuildWorld:Clone())
-- (the Clone skips require's cache). Then save the place (Ctrl+S). The place file is not in Git,
-- so everything on the map must come from scripts here (and props from assets/Props.rbxm).
--
-- Phase 1 "grey bay": plain rock islands from Config/Map, sea lanes drawn on the water, a dock to stand on.
-- Phase 3 (Jakub: "put it in", 28 Nov 2026): the islands are Jakub's Blender models from ReplicatedStorage.Assets
-- (assets/Islands/*.rbxm, assets/Props/Dock.rbxm; made by prototypes/phase3-harbor/harbor.py and
-- tools/HarborKitImport.luau), with the same names and attributes, so the game code doesn't change: an invisible
-- "Land" for taps and the name label, the pale stone rim as "Flag" (painted in the owner's colour by the client), a
-- pier on the harbors. Without the assets it falls back to the grey blocks. The light is the prototype's "afternoon".
-- The lobby is Jakub's harbor town (assets/Props/HarborTown.rbxm) with its colliders from tools/LobbyColliders.

local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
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
local WATER = Color3.fromRGB(46, 66, 80) -- the afternoon look's sea (Phase 1: 38, 64, 82)
local LANE = Color3.fromRGB(120, 146, 160)
local KIND_MODEL = { home = "Island", great = "IslandGreat", cove = "IslandCove", reef = "IslandReef" }

-- A Phase 3 model from ReplicatedStorage.Assets (not cloned), or nil.
local function asset(category: string, id: string): Model?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local folder = assets and assets:FindFirstChild(category)
	local model = folder and folder:FindFirstChild(id)
	return if model and model:IsA("Model") then model else nil
end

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
-- The place streams instances (default.project.json: StreamingEnabled), and a client keeps what is near its
-- character, which stands on the lobby dock, up to ~740 studs from the far harbors the strategy camera shows. A low-
-- memory phone could drop far islands, so every part of the board is in Persistent models: always on every client.
local PERSISTENT = Enum.ModelStreamingMode.Persistent

-- The water: one big plane. Ships and islands sit on it.
local water = part({
	Name = "Water",
	Size = Vector3.new(2048, 1, 2048),
	CFrame = CFrame.new(0, WATER_Y - 0.5, 0),
	Color = WATER,
	-- Plastic, not SmoothPlastic (Q22 proposal D, approved for the development build): SmoothPlastic's sun highlight
	-- was a white sheen across seat 2's start view. Same sun, camera and warm look (art/production/islands/
	-- integration/lighting/README.md). To undo: SmoothPlastic again and rebuild the map.
	Material = Enum.Material.Plastic,
	Reflectance = 0.2, -- mirrors the sunset a little (Phase 1: 0.08)
	CanCollide = true,
})
local sea = Instance.new("Model")
sea.Name = "Sea"
sea.ModelStreamingMode = PERSISTENT
water.Parent = sea
sea.Parent = bay

-- Sea lanes: faint strips between island edges, so players see where ships can go.
local lanes = Instance.new("Model") -- a Model (not a Folder) so it can be Persistent
lanes.Name = "Lanes"
lanes.ModelStreamingMode = PERSISTENT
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
local phase3 = 0
for _, island in Map.ISLANDS do
	local radius, height = SIZE[island.kind], HEIGHT[island.kind]
	local base = Vector3.new(island.x, WATER_Y, island.z)
	local art = asset("Islands", KIND_MODEL[island.kind])
	local model: Model
	local land: Part
	if art then
		-- Phase 3: Jakub's island. Its quay (front, -Z) faces along the coast, so the berth (where a ship rests, on
		-- the side towards the bay's middle; great ports: outwards; BoardView.berth) stays clear of the pier.
		phase3 += 1
		model = art:Clone()
		local root = model:FindFirstChild("Root") :: BasePart
		model.PrimaryPart = root -- Rojo can lose it (roblox-brain lesson rojo-rbxm-loses-primarypart)
		local toMiddle = if base.Magnitude > 1 then -base.Unit else Vector3.new(0, 0, 1)
		if island.kind == "great" then
			toMiddle = -toMiddle
		end
		local along = toMiddle:Cross(Vector3.yAxis)
		model:PivotTo(CFrame.lookAt(base, base + along))
		local dockPoint = root:FindFirstChild("Dock") :: Attachment?
		local pier = asset("Props", "Dock")
		if dockPoint and pier then
			local p = pier:Clone()
			p.PrimaryPart = p:FindFirstChild("Root") :: BasePart
			p:PivotTo(root.CFrame * CFrame.new(dockPoint.Position))
			p.Name = "Pier"
			p.Parent = model
		end
		-- the invisible tap target and label holder, as on the grey islands
		land = cylinder("Land", radius, height, base + Vector3.new(0, height / 2 - 1, 0), ROCK, Enum.Material.Slate)
		land.Transparency = 1
		land.CanCollide = false
		land.Parent = model
	else
		model = Instance.new("Model")
		land = cylinder("Land", radius, height, base + Vector3.new(0, height / 2 - 1, 0), ROCK, Enum.Material.Slate)
		land.Parent = model
	end
	model.Name = island.id
	model.ModelStreamingMode = PERSISTENT
	model:SetAttribute("IslandId", island.id)
	model:SetAttribute("Kind", island.kind)
	if not art then
		local top = cylinder("Top", radius * 0.82, 1, base + Vector3.new(0, height - 0.5, 0), ROCK_TOP, Enum.Material.Rock)
		top.Parent = model
		local flag = cylinder("Flag", radius * 0.55, 0.4, base + Vector3.new(0, height + 0.2, 0), Color3.fromRGB(120, 116, 106), Enum.Material.SmoothPlastic)
		flag.CanQuery = true
		flag.Parent = model
	end
	if not art and (island.kind == "home" or island.kind == "great") then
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

	if not art then
		model.PrimaryPart = land
	end
	model.Parent = islands
end
islands.Parent = bay
bay.Parent = Workspace

-- The lobby: Jakub's harbor town ("put it in", 28 Nov 2026; assets/Props/HarborTown.rbxm, made by
-- prototypes/harbor-town/lobby.py and tools/HarborKitImport): a stone quay where the Phase 1 deck was, a row of houses,
-- the Harbormaster's table with six chairs in the captains' colours, the Lock bell, market stalls, a net, a crane and a
-- moored ship. Its pieces don't collide: tools/LobbyColliders (written by lobby.py from the same numbers) are the
-- invisible quay, steps, walls, roofs and furniture players bump into. Players spawn behind the table, facing it and
-- the bay. Without the asset: the Phase 1 wooden deck.
local LOBBY = CFrame.new(0, WATER_Y, 430) -- the town's origin: the water under the quay's middle; its front (-Z) faces the bay
local dock = Instance.new("Model")
dock.Name = "Dock"
local town = asset("Props", "HarborTown")
local spawnAt = CFrame.new(0, 4.5, 440)
-- Q22 Stage A (development switch DevHarborV2, read when the world is built): the approved Blender harbor, layout B
-- (tools/HarborV2, art in tools/HarborV2Art). Without its art: today's town.
local harborV2 = if Workspace:GetAttribute("DevHarborV2") == true then require((ServerStorage :: any).Tools.HarborV2:Clone()) else nil
local v2Spawn: CFrame? = nil
if harborV2 and harborV2.art() then
	local large = asset("Ships", "ShipLarge")
	local moored: Model? = nil
	if large then
		local s = large:Clone()
		s.PrimaryPart = s:FindFirstChild("Root") :: BasePart
		for _, p in s:GetChildren() do
			if p:IsA("BasePart") and p.Name == "Sail" then
				p.Color = Color3.fromRGB(210, 199, 174)
			end
		end
		moored = s
	end
	v2Spawn = harborV2.build(dock, LOBBY, moored)
end
if v2Spawn then
	spawnAt = v2Spawn
elseif town then
	local t = town:Clone()
	t.PrimaryPart = t:FindFirstChild("Root") :: BasePart
	t:PivotTo(LOBBY)
	t.Name = "Town"
	t.Parent = dock
	type Solid = { name: string?, shape: string, size: Vector3, at: Vector3, yaw: number }
	local solids: { Solid } = require((ServerStorage :: any).Tools.LobbyColliders:Clone())
	local colliders = Instance.new("Folder")
	colliders.Name = "Colliders"
	for i, solid in solids do
		local c: BasePart = if solid.shape == "Wedge" then Instance.new("WedgePart") else Instance.new("Part")
		c.Name = solid.name or (if i == 1 then "Quay" else "Collider") -- Chair1..6: src/client/Lobby/Chairs
		c.Anchored = true
		c.CanCollide = true
		c.CanTouch = false
		c.CastShadow = false
		c.Transparency = 1
		local at = LOBBY * CFrame.new(solid.at) * CFrame.Angles(0, math.rad(solid.yaw), 0)
		if solid.shape == "Cylinder" then
			local p = c :: Part
			p.Shape = Enum.PartType.Cylinder -- a Roblox cylinder lies along X: stand it up
			p.Size = Vector3.new(solid.size.Y, solid.size.X, solid.size.Z)
			p.CFrame = at * CFrame.Angles(0, 0, math.rad(90))
		else
			c.Size = solid.size
			c.CFrame = at
		end
		c.Parent = colliders
	end
	colliders.Parent = dock
	dock.PrimaryPart = colliders:FindFirstChild("Quay") :: BasePart
	-- the large ship moored by the crane, as in the prototype, its sails plain canvas (no captain's colour here)
	local ship = asset("Ships", "ShipLarge")
	if ship then
		local s = ship:Clone()
		s.PrimaryPart = s:FindFirstChild("Root") :: BasePart
		s:PivotTo(LOBBY * CFrame.new(-16, 0, -33) * CFrame.Angles(0, math.rad(90), 0))
		for _, p in s:GetChildren() do
			if p:IsA("BasePart") and p.Name == "Sail" then
				p.Color = Color3.fromRGB(210, 199, 174)
			end
		end
		s.Name = "MooredShip"
		s.Parent = dock
	end
	spawnAt = LOBBY * CFrame.new(0, 4.5, 4) -- between the stalls, the table and its chairs ahead, the bay beyond
else
	local deck = part({
		Name = "Deck",
		Size = Vector3.new(60, 2, 40),
		CFrame = CFrame.new(0, 3, 430),
		Color = Color3.fromRGB(92, 70, 50),
		Material = Enum.Material.WoodPlanks,
	})
	deck.Parent = dock
	dock.PrimaryPart = deck
end
local spawn = Instance.new("SpawnLocation")
spawn.Name = "Spawn"
spawn.Anchored = true
spawn.Size = Vector3.new(6, 1, 6)
spawn.CFrame = spawnAt -- facing -Z: the table and the bay
spawn.Transparency = 1
spawn.CanCollide = false
spawn.Duration = 0
spawn.Parent = dock
dock.Parent = Workspace

-- The light: the Phase 3 prototype's "afternoon" look (Check when back/phase3-prototype/4-which-light.jpg): the sun
-- still up at 16:35, warm, a thin sea fog, a sunset sky. Of the five looks tried, it and "golden" (17:20) were the ones
-- that read from the strategy camera; dusk at 17:45 left the islands a few dark pixels (lesson clocktime-dusk-goes-black).
-- Golden was tried first in the real bay: from the strategy camera it turned the whole bay brown and the owners' rims
-- faded into it; afternoon keeps a slate sea and clear rims. (Golden: ClockTime 17.35, Brightness 2.8, Exposure 0.45,
-- Ambient 84,80,84, OutdoorAmbient 136,126,122, atmosphere colour 170,150,140, decay 140,104,82, glare 0.8, haze 1.3.)
Lighting.ClockTime = 16.6
Lighting.Brightness = 3
Lighting.ExposureCompensation = 0.3
Lighting.Ambient = Color3.fromRGB(90, 90, 96)
Lighting.OutdoorAmbient = Color3.fromRGB(140, 138, 140)
Lighting.EnvironmentDiffuseScale = 1
Lighting.EnvironmentSpecularScale = 1
for _, child in Lighting:GetChildren() do
	if child:IsA("Atmosphere") or child:IsA("Sky") or child.Name == "BayGrade" or child.Name == "BayBloom" then
		child:Destroy() -- the Baseplate template can have two atmospheres (lesson duplicate-lighting)
	end
end
local atmosphere = Instance.new("Atmosphere")
atmosphere.Density = 0.28 -- FogView adds to it on fog turns
atmosphere.Offset = 0.15
atmosphere.Color = Color3.fromRGB(176, 170, 168)
atmosphere.Decay = Color3.fromRGB(150, 120, 100)
atmosphere.Glare = 0.5
atmosphere.Haze = 1.2
atmosphere.Parent = Lighting
-- "Classical Sunset Sky" by 93i Interactive (Creator Store 15502592084): an original render under Creative Commons
-- Attribution-ShareAlike, so the game's credits / description must name 93i Interactive. Seen in the lobby and in low
-- views; the strategy camera looks too far down to see the sky.
local sky = Instance.new("Sky")
sky.SkyboxBk = "rbxassetid://15502525195"
sky.SkyboxDn = "rbxassetid://15502522797"
sky.SkyboxFt = "rbxassetid://15502524520"
sky.SkyboxLf = "rbxassetid://15502522129"
sky.SkyboxRt = "rbxassetid://15502523711"
sky.SkyboxUp = "rbxassetid://15502526102"
sky.CelestialBodiesShown = false
sky.StarCount = 0
sky.Parent = Lighting
local grade = Instance.new("ColorCorrectionEffect")
grade.Name = "BayGrade"
grade.Contrast = 0.08
grade.Saturation = -0.05
grade.TintColor = Color3.fromRGB(255, 248, 240)
grade.Parent = Lighting
local bloom = Instance.new("BloomEffect")
bloom.Name = "BayBloom"
bloom.Intensity = 0.55
bloom.Size = 28
bloom.Threshold = 1.3 -- only lanterns and windows bloom
bloom.Parent = Lighting

print(`[BuildWorld] Built {#Map.ISLANDS} islands ({phase3} from Jakub's models), {#Map.LANES} lanes and the dock. Save the place (Ctrl+S).`)
return nil
