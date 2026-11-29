--!strict
-- The Phase 3 prototype in Studio (Jakub's onboarding day, 28 Nov 2026): one home island, its dock and one medium
-- ship from Blender (prototypes/phase3-harbor/harbor.py), with a foggy dusk look. A PROTOTYPE: it stands in its own
-- clearly named folder 3000 studs from the real bay and changes nothing in the game. Jakub looks first and says
-- "put it in" (then the models go through Import 3D and replace the bay's blocks).
--
-- Edit mode, through the Studio MCP or the command bar:
--   local P = require(game.ServerStorage.Tools.Prototypes.Phase3Harbor:Clone())
--   P.build()      -- builds (or rebuilds) the folder; the meshes are made in code (EditableMesh), nothing is uploaded
--   P.view(1)      -- the prototype's dusk light + a camera: 1 harbor, 2 zoomed-in game tilt, 3 at the water,
--                     4 exactly the game's camera; P.view(4, "bluehour") = another look (P.LOOKS lists them)
--   P.buildBay({ ownerRim = true })  -- the whole bay: 21 islands at their real places, docks, lanes, ships; P.view(5..7)
--   P.buildSpawn() -- the reworked spawn harbor (prototypes/spawn-harbor, 29 Nov 2026); P.view(12..15);
--                     P.buildSpawn({ colliders = true }) also shows what players would bump into, in see-through red
--   P.view(0)      -- puts the game's own lighting back (do this before saving the place)
--   P.remove()     -- deletes the folder
-- Meshes made in code are not saved with the place: after reopening Studio, run P.build() again.

local AssetService = game:GetService("AssetService")
local Lighting = game:GetService("Lighting")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

type Piece = { material: string, color: string, verts: string, tris: string }
type ModelData = { pieces: { Piece }, lamps: { Vector3 }, anchors: { [string]: Vector3 }, triangles: number }
-- a fresh copy each time, so a regenerated data file is read again
local Data: { models: { [string]: ModelData }, scene: { [string]: CFrame } } =
	require((ServerStorage :: any).Tools.Prototypes.Phase3HarborData:Clone())
-- the harbor-town lobby prototype (prototypes/harbor-town/lobby.py)
local LobbyData: { models: { [string]: ModelData }, scene: { [string]: CFrame } } =
	require((ServerStorage :: any).Tools.Prototypes.LobbyData:Clone())

-- the real map and captain colours (pure data modules)
local Map = require((ReplicatedStorage :: any).Shared.Config.Map:Clone())
local Seats = require((ReplicatedStorage :: any).Shared.Config.Seats:Clone())

local P = {}

P.FOLDER = "PROTOTYPE_Phase3_Harbor (not the real bay)"
P.ORIGIN = Vector3.new(3000, 0, 0) -- the bay's water ends at 1024
P.BAY_FOLDER = "PROTOTYPE_Phase3_Bay (not the real bay)"
P.BAY_ORIGIN = Vector3.new(3000, 0, 2500) -- the whole prototype bay, its water clear of the harbor's
P.LOBBY_FOLDER = "PROTOTYPE_HarborTown_Lobby (not in the game)"
P.LOBBY_ORIGIN = Vector3.new(3000, 0, -2500)
P.SPAWN_FOLDER = "PROTOTYPE_SpawnHarbor (not in the game)"
P.SPAWN_ORIGIN = Vector3.new(3000, 0, -5000) -- its water clear of the lobby prototype's
P.SPAWN_SHIP_YAW = 0 -- degrees: the moored ShipLarge along the quay's side, its bow towards the front (-Z)

local UV_STUDS = 6 -- one repeat of a material's grain every 6 studs
local REFLECT: { [string]: number } = { Basalt = 0.14, Metal = 0.12 } -- wet stone shines a little
local LAMP_COLOR = Color3.fromRGB(255, 181, 106)

local function numbers(s: string): { number }
	local t = {}
	for n in string.gmatch(s, "%S+") do
		table.insert(t, tonumber(n) :: number)
	end
	return t
end

-- One piece -> one MeshPart (flat normals: the faceted look; box-projected UVs so the material's grain shows).
local function meshPart(piece: Piece, at: CFrame): MeshPart?
	local mesh = AssetService:CreateEditableMesh()
	local v = numbers(piece.verts)
	local points = {}
	local lo, hi = Vector3.one * math.huge, -Vector3.one * math.huge
	for i = 1, #v, 3 do
		local p = Vector3.new(v[i], v[i + 1], v[i + 2])
		lo, hi = lo:Min(p), hi:Max(p)
		table.insert(points, p)
	end
	-- The mesh keeps the points as given (measured: not moved to their middle), so centre them here and put the part
	-- at that middle; otherwise every piece sits shifted by its own centre (the roof floated over the walls).
	local middle = (lo + hi) / 2
	local ids = {}
	for _, p in points do
		table.insert(ids, mesh:AddVertex(p - middle))
	end
	local t = numbers(piece.tris)
	for i = 1, #t, 3 do
		local a, b, c = ids[t[i]], ids[t[i + 1]], ids[t[i + 2]]
		local pa, pb, pc = mesh:GetPosition(a), mesh:GetPosition(b), mesh:GetPosition(c)
		local n = (pb - pa):Cross(pc - pa)
		if n.Magnitude > 1e-6 then
			n = n.Unit
			local face = mesh:AddTriangle(a, b, c)
			local nid = mesh:AddNormal(n)
			mesh:SetFaceNormals(face, { nid, nid, nid })
			local ax, ay, az = math.abs(n.X), math.abs(n.Y), math.abs(n.Z)
			local function uv(p: Vector3): Vector2
				if ay >= ax and ay >= az then
					return Vector2.new(p.X, p.Z) / UV_STUDS
				elseif ax >= az then
					return Vector2.new(p.Z, p.Y) / UV_STUDS
				end
				return Vector2.new(p.X, p.Y) / UV_STUDS
			end
			mesh:SetFaceUVs(face, { mesh:AddUV(uv(pa)), mesh:AddUV(uv(pb)), mesh:AddUV(uv(pc)) })
		end
	end
	local ok, part = pcall(function()
		return AssetService:CreateMeshPartAsync(Content.fromObject(mesh))
	end)
	if not ok then
		warn("[Phase3Harbor] mesh failed:", part)
		return nil
	end
	local mp = part :: MeshPart
	mp.Name = `{piece.material}_{piece.color}`
	mp.Anchored = true
	mp.CanCollide = false
	mp.CanQuery = false
	mp.CanTouch = false
	mp.Color = Color3.fromHex(piece.color)
	mp.Material = (Enum.Material :: any)[piece.material]
	mp.Reflectance = REFLECT[piece.material] or 0
	mp.CastShadow = piece.material ~= "Neon"
	mp.CFrame = at * CFrame.new(middle)
	return mp
end

local function remove(name: string)
	local old = Workspace:FindFirstChild(name)
	if old then
		old:Destroy()
	end
end

function P.remove()
	remove(P.FOLDER)
	remove(P.BAY_FOLDER)
	remove(P.LOBBY_FOLDER)
	remove(P.SPAWN_FOLDER)
end

-- One model from the data, at the origin (WorldPivot = identity), with a PointLight in every lamp. Clone it to place it:
-- clones share the meshes (roblox-brain/lessons/editablemesh-blocked-in-playtest), so a whole bay stays light.
local function template(name: string, source: any?): Model
	local model = (source or Data).models[name]
	local m = Instance.new("Model")
	m.Name = name
	for _, piece in model.pieces do
		local mp = meshPart(piece, CFrame.identity)
		if mp then
			mp.Parent = m
		end
	end
	for i, p in model.lamps do
		local holder = Instance.new("Part")
		holder.Name = `Lamp{i}`
		holder.Anchored = true
		holder.CanCollide = false
		holder.CanQuery = false
		holder.CanTouch = false
		holder.Transparency = 1
		holder.Size = Vector3.new(0.2, 0.2, 0.2)
		holder.CFrame = CFrame.new(p)
		local light = Instance.new("PointLight")
		light.Color = LAMP_COLOR
		light.Range = 16
		light.Brightness = 1.4
		light.Shadows = true
		light.Parent = holder
		holder.Parent = m
	end
	m.WorldPivot = CFrame.identity
	return m
end

local PAINT = "Fabric_D55E00" -- the captain's colour: sails, pennants, banners
local RIM = "Slate_A39C8F" -- the pale stone rim round an island's top
local RIM_COLOR = Color3.fromHex("A39C8F")

-- A placed copy, painted for its owner (0 = nobody): banners and sails in the captain's colour; with `ownerRim`, the
-- island's stone rim too (an outline in the owner's colour, readable from the game camera).
local function place(templates: { [string]: Model }, name: string, at: CFrame, owner: number, ownerRim: boolean?, source: any?): Model
	local t = templates[name]
	if not t then
		t = template(name, source)
		templates[name] = t
	end
	local m = t:Clone()
	m:PivotTo(at)
	local colour = Seats.color(owner)
	for _, part in m:GetChildren() do
		if part:IsA("MeshPart") then
			if part.Name == PAINT then
				part.Color = colour
			elseif part.Name == RIM and ownerRim and owner > 0 then
				part.Color = colour:Lerp(RIM_COLOR, 0.2) -- painted stone, not plastic
			end
		end
	end
	return m
end

local function water(at: CFrame): Part
	local w = Instance.new("Part")
	w.Name = "Water"
	w.Anchored = true
	w.CanQuery = false
	w.Size = Vector3.new(2048, 1, 2048) -- as big as the bay's: its edge showed from the game camera
	w.CFrame = at * CFrame.new(0, -0.5, 0)
	w.Color = Color3.fromRGB(32, 46, 56) -- view() sets it per look
	w.Material = Enum.Material.SmoothPlastic
	w.Reflectance = 0.34
	return w
end

-- The single harbor: the home island, its dock and a medium ship (Data.scene).
function P.build(): string
	remove(P.FOLDER)
	local folder = Instance.new("Folder")
	folder.Name = P.FOLDER
	local centre = CFrame.new(P.ORIGIN)
	local templates = {}
	local lines = {}
	for name, offset in Data.scene do
		local m = place(templates, name, centre * offset, 1)
		m.Parent = folder
		table.insert(lines, `{name} {Data.models[name].triangles} triangles`)
	end
	water(centre).Parent = folder
	folder.Parent = Workspace
	return "built: " .. table.concat(lines, ", ")
end

local KIND_MODEL: { [string]: string } = { home = "Island", great = "IslandGreat", cove = "IslandCove", reef = "IslandReef" }
local KIND_RADIUS: { [string]: number } = { home = 22, great = 19, cove = 14, reef = 13 } -- tools/BuildWorld SIZE
local SHIP_SIDE: { [string]: number } = { ShipSmall = 5.2, Ship = 6.6, ShipLarge = 8.4 } -- moored beside the pier

-- The whole bay as the prototype would make it: all 21 islands of Config/Map at their real places (harbors facing the
-- middle), docks, faint sea lanes like the real bay, and the start of a match: each captain owns their home and reef,
-- with a medium ship at the home pier and a small one sailing to the reef; three large ships near the great ports.
-- opts.ownerRim = true paints owned islands' rims in the captain's colour (the banners always are).
function P.buildBay(opts: { ownerRim: boolean? }?): string
	local ownerRim = opts ~= nil and opts.ownerRim == true
	remove(P.BAY_FOLDER)
	local folder = Instance.new("Folder")
	folder.Name = P.BAY_FOLDER
	folder:SetAttribute("OwnerRim", ownerRim)
	local centre = CFrame.new(P.BAY_ORIGIN)
	local templates = {}
	local islandAt: { [string]: CFrame } = {}
	local triangles = 0
	local function add(name: string, at: CFrame, owner: number)
		place(templates, name, at, owner, ownerRim).Parent = folder
		triangles += Data.models[name].triangles
	end
	local function owner(island: any): number
		if island.kind == "home" then
			return island.seat
		elseif island.kind == "reef" then
			return tonumber(string.sub(island.id, 2)) or 0
		end
		return 0
	end
	for _, island in Map.ISLANDS do
		local pos = (centre * CFrame.new(island.x, 0, island.z)).Position
		local at = if (pos - centre.Position).Magnitude > 1 then CFrame.lookAt(pos, centre.Position) else CFrame.new(pos)
		islandAt[island.id] = at
		local name = KIND_MODEL[island.kind]
		add(name, at, owner(island))
		local dock = Data.models[name].anchors.dock
		if dock then
			local dockAt = at * CFrame.new(dock)
			add("Dock", dockAt, owner(island))
			if island.kind == "home" then
				add("Ship", dockAt * CFrame.new(-SHIP_SIDE.Ship, 0, -10.4), island.seat)
			end
		end
	end
	-- small ships sailing from each home to its reef, large ones near the great ports
	for k = 1, 6 do
		local home, reef = islandAt[`H{k}`].Position, islandAt[`R{k}`].Position
		local mid = home:Lerp(reef, 0.55) + (reef - home).Unit:Cross(Vector3.yAxis) * 14
		add("ShipSmall", CFrame.lookAt(mid, mid + (reef - home)), k)
	end
	for g = 1, 3 do
		local k = 2 * g - 1
		local from, to = islandAt[`R{k}`].Position, islandAt[`G{g}`].Position
		local at = from:Lerp(to, 0.6)
		add("ShipLarge", CFrame.lookAt(at, to), k)
	end
	-- faint sea lanes between island edges, as in the real bay
	local lanes = Instance.new("Folder")
	lanes.Name = "Lanes"
	for _, lane in Map.LANES do
		local a, b = Map.get(lane[1]) :: any, Map.get(lane[2]) :: any
		local pa = (centre * CFrame.new(a.x, 0.05, a.z)).Position
		local pb = (centre * CFrame.new(b.x, 0.05, b.z)).Position
		local length = (pb - pa).Magnitude - KIND_RADIUS[a.kind] - KIND_RADIUS[b.kind] - 8
		if length > 1 then
			local mid = pa + (pb - pa).Unit * (KIND_RADIUS[a.kind] + 4 + length / 2)
			local strip = Instance.new("Part")
			strip.Name = `{lane[1]}-{lane[2]}`
			strip.Anchored = true
			strip.CanCollide = false
			strip.CanQuery = false
			strip.CastShadow = false
			strip.Size = Vector3.new(1.6, 0.1, length)
			strip.CFrame = CFrame.lookAt(mid, pb)
			strip.Color = Color3.fromRGB(120, 146, 160)
			strip.Material = Enum.Material.SmoothPlastic
			strip.Transparency = 0.45
			strip.Parent = lanes
		end
	end
	lanes.Parent = folder
	water(centre).Parent = folder
	folder.Parent = Workspace
	return `bay built: 21 islands, 9 docks, 15 ships, {triangles} triangles (rims in owner colours: {ownerRim})`
end

-- The harbor-town lobby (prototype): the stone quay, houses, the Harbormaster's table with six captains' chairs, the
-- Lock bell, the notice board; a real large ship (assets/Ships) moored by the steps. Cameras 9 and 10.
function P.buildLobby(): string
	remove(P.LOBBY_FOLDER)
	local folder = Instance.new("Folder")
	folder.Name = P.LOBBY_FOLDER
	local centre = CFrame.new(P.LOBBY_ORIGIN)
	local templates = {}
	place(templates, "HarborTown", centre, 0, false, LobbyData).Parent = folder
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local ship = assets and assets:FindFirstChild("Ships") and assets.Ships:FindFirstChild("ShipLarge")
	if ship then
		local s = ship:Clone()
		s.PrimaryPart = s:FindFirstChild("Root") :: BasePart
		s:PivotTo(centre * CFrame.new(-16, 0, -33) * CFrame.Angles(0, math.rad(90), 0))
		for _, p in s:GetChildren() do
			if p:IsA("BasePart") and p.Name == "Sail" then
				p.Color = Seats.color(1)
			end
		end
		s.Parent = folder
	end
	water(centre).Parent = folder
	folder.Parent = Workspace
	return `lobby built: {LobbyData.models.HarborTown.triangles} triangles`
end

-- The reworked spawn harbor (prototypes/spawn-harbor/town.py, from Jakub's ChatGPT pictures): the square of townhouses,
-- the tavern, the captains' table under its canopy, the fish market and the Chandler, the pier and the lighthouse,
-- harbor folk; the real ShipLarge moored along its side. opts.colliders: the colliders in see-through red.
function P.buildSpawn(opts: { colliders: boolean? }?): string
	local data = require((ServerStorage :: any).Tools.Prototypes.SpawnHarborData:Clone())
	remove(P.SPAWN_FOLDER)
	local folder = Instance.new("Folder")
	folder.Name = P.SPAWN_FOLDER
	local centre = CFrame.new(P.SPAWN_ORIGIN)
	place({}, "SpawnHarbor", centre, 0, false, data).Parent = folder
	local anchors = data.models.SpawnHarbor.anchors
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local ship = assets and assets:FindFirstChild("Ships") and assets.Ships:FindFirstChild("ShipLarge")
	if ship and anchors.ship then
		local s = ship:Clone()
		s.PrimaryPart = s:FindFirstChild("Root") :: BasePart
		s:PivotTo(centre * CFrame.new(anchors.ship) * CFrame.Angles(0, math.rad(P.SPAWN_SHIP_YAW), 0))
		for _, p in s:GetChildren() do
			if p:IsA("BasePart") and p.Name == "Sail" then
				p.Color = Color3.fromRGB(210, 199, 174) -- plain canvas in the lobby, as the game's
			end
		end
		s.Parent = folder
	end
	if opts and opts.colliders then
		local solids = require((ServerStorage :: any).Tools.Prototypes.SpawnHarborColliders:Clone())
		local shown = Instance.new("Folder")
		shown.Name = "Colliders"
		for _, solid in solids do
			local c: BasePart = if solid.shape == "Wedge" then Instance.new("WedgePart") else Instance.new("Part")
			c.Name = solid.name or "Collider"
			c.Anchored = true
			c.CanCollide = false
			c.CanQuery = false
			c.Transparency = 0.6
			c.Color = Color3.fromRGB(220, 60, 60)
			c.Material = Enum.Material.SmoothPlastic
			local at = centre * CFrame.new(solid.at) * CFrame.Angles(0, math.rad(solid.yaw), 0)
			if solid.shape == "Cylinder" then
				local p = c :: Part
				p.Shape = Enum.PartType.Cylinder
				p.Size = Vector3.new(solid.size.Y, solid.size.X, solid.size.Z)
				p.CFrame = at * CFrame.Angles(0, 0, math.rad(90))
			else
				c.Size = solid.size
				c.CFrame = at
			end
			c.Parent = shown
		end
		shown.Parent = folder
	end
	water(centre).Parent = folder
	folder.Parent = Workspace
	return `spawn harbor built: {data.models.SpawnHarbor.triangles} triangles, {#data.models.SpawnHarbor.lamps} lamps`
end

-- The prototype's looks, to compare how the harbor reads, above all from the game's high camera. All at dusk
-- (ClockTime <= 17.8: roblox-brain/lessons/clocktime-dusk-goes-black). Every look sets the same Lighting and
-- Atmosphere properties, so the game's own values are saved once and put back by view(0).
--   dusk      the first prototype: last light, thin sea fog, the lanterns do the warm work (dark from high up)
--   bluehour  the same hour, a brighter cool sky light and a lighter, less mirror-like sea
--   golden    a little earlier: the low sun still on the stone, warm
--   moonlit   cold silver light, low saturation, the lanterns glow most
--   afternoon the readable end of the scale: ClockTime 16.6, the sun still up
local function rgb(r: number, g: number, b: number): Color3
	return Color3.fromRGB(r, g, b)
end

type Look = {
	lighting: { [string]: any },
	atmosphere: { [string]: any },
	water: { color: Color3, reflectance: number },
	grade: { contrast: number, saturation: number, tint: Color3 },
}

local LOOKS: { [string]: Look } = {
	dusk = {
		lighting = { ClockTime = 17.75, Brightness = 2.4, ExposureCompensation = 0.5, Ambient = rgb(60, 64, 80), OutdoorAmbient = rgb(104, 106, 124), EnvironmentDiffuseScale = 0.7, EnvironmentSpecularScale = 0.9 },
		-- heavy haze (3+) turned everything black over the sky picture
		atmosphere = { Density = 0.34, Offset = 0.15, Color = rgb(150, 142, 152), Decay = rgb(122, 92, 80), Glare = 0.5, Haze = 1.2 },
		water = { color = rgb(32, 46, 56), reflectance = 0.34 }, -- picks up the sunset sky (0.16 read as black)
		grade = { contrast = 0.12, saturation = -0.12, tint = rgb(232, 236, 255) },
	},
	bluehour = {
		lighting = { ClockTime = 17.75, Brightness = 2.6, ExposureCompensation = 0.75, Ambient = rgb(84, 92, 112), OutdoorAmbient = rgb(132, 142, 168), EnvironmentDiffuseScale = 1, EnvironmentSpecularScale = 0.8 },
		atmosphere = { Density = 0.3, Offset = 0.2, Color = rgb(140, 150, 172), Decay = rgb(104, 96, 110), Glare = 0.3, Haze = 1 },
		water = { color = rgb(48, 68, 84), reflectance = 0.18 },
		grade = { contrast = 0.1, saturation = -0.08, tint = rgb(228, 236, 255) },
	},
	golden = {
		lighting = { ClockTime = 17.35, Brightness = 2.8, ExposureCompensation = 0.45, Ambient = rgb(84, 80, 84), OutdoorAmbient = rgb(136, 126, 122), EnvironmentDiffuseScale = 0.9, EnvironmentSpecularScale = 0.9 },
		atmosphere = { Density = 0.3, Offset = 0.15, Color = rgb(170, 150, 140), Decay = rgb(140, 104, 82), Glare = 0.8, Haze = 1.3 },
		water = { color = rgb(44, 60, 70), reflectance = 0.22 },
		grade = { contrast = 0.1, saturation = -0.04, tint = rgb(255, 244, 232) },
	},
	moonlit = {
		-- the first try (Brightness 1.8, exposure 0.85) was near-black from the game camera
		lighting = { ClockTime = 17.8, Brightness = 2.4, ExposureCompensation = 1, Ambient = rgb(90, 104, 134), OutdoorAmbient = rgb(140, 160, 200), EnvironmentDiffuseScale = 0.8, EnvironmentSpecularScale = 1 },
		atmosphere = { Density = 0.32, Offset = 0.1, Color = rgb(112, 126, 156), Decay = rgb(70, 78, 104), Glare = 0.1, Haze = 1.2 },
		water = { color = rgb(40, 60, 84), reflectance = 0.12 },
		grade = { contrast = 0.16, saturation = -0.3, tint = rgb(214, 226, 255) },
	},
	afternoon = {
		-- the readable end of the scale: the sun still up, warm, long shadows
		lighting = { ClockTime = 16.6, Brightness = 3, ExposureCompensation = 0.3, Ambient = rgb(90, 90, 96), OutdoorAmbient = rgb(140, 138, 140), EnvironmentDiffuseScale = 1, EnvironmentSpecularScale = 1 },
		atmosphere = { Density = 0.28, Offset = 0.15, Color = rgb(176, 170, 168), Decay = rgb(150, 120, 100), Glare = 0.5, Haze = 1.2 },
		water = { color = rgb(46, 66, 80), reflectance = 0.2 },
		grade = { contrast = 0.08, saturation = -0.05, tint = rgb(255, 248, 240) },
	},
}
P.LOOKS = { "dusk", "bluehour", "golden", "moonlit", "afternoon" }
local SAVED_LIGHTING = LOOKS.dusk.lighting -- the property names every look sets
local SAVED_ATMOSPHERE = LOOKS.dusk.atmosphere

local MADE = "Phase3PrototypeLook" -- effects this module made (removed again by view(0))

-- A sunset sky for the preview only: "Classical Sunset Sky" by 93i Interactive (Creator Store 15502592084, an
-- original render, Creative Commons Attribution-ShareAlike: credit them if it ever ships). Checked: one Sky, nothing
-- else inside. Only its picture ids are kept here; view(0) removes it. (The game's camera looks too far down to see it.)
local SKY: { [string]: string } = {
	SkyboxBk = "rbxassetid://15502525195",
	SkyboxDn = "rbxassetid://15502522797",
	SkyboxFt = "rbxassetid://15502524520",
	SkyboxLf = "rbxassetid://15502522129",
	SkyboxRt = "rbxassetid://15502523711",
	SkyboxUp = "rbxassetid://15502526102",
}

local function save(target: Instance, props: { [string]: any }, prefix: string, store: Instance)
	for prop in props do
		if store:GetAttribute(prefix .. prop) == nil then
			store:SetAttribute(prefix .. prop, (target :: any)[prop])
		end
	end
end

local function restore(target: Instance, props: { [string]: any }, prefix: string, store: Instance)
	for prop in props do
		local old = store:GetAttribute(prefix .. prop)
		if old ~= nil then
			(target :: any)[prop] = old
			store:SetAttribute(prefix .. prop, nil)
		end
	end
end

local function made(className: string, name: string): Instance
	local existing = Lighting:FindFirstChild(name)
	if existing then
		return existing
	end
	local new = Instance.new(className)
	new.Name = name
	new:SetAttribute(MADE, true)
	new.Parent = Lighting
	return new
end

-- { frame, field of view, "harbor" or "bay" } round that scene's centre
-- The game camera: StrategyCamera looks 52 degrees down with a field of view of 50, 560-600 studs from its focus.
local function gameCamera(focus: Vector3, distance: number): CFrame
	local pitch = math.rad(52)
	return CFrame.lookAt(focus + Vector3.new(0, math.sin(pitch) * distance, -math.cos(pitch) * distance), focus)
end
local H1 = Vector3.new(0, 0, -300) -- Saltmere, seat 1's home (Config/Map)
local CAMERAS: { { any } } = {
	-- 1: the harbor, three-quarters from the sea, at a sailor's height, the low sun behind the camera
	{ CFrame.lookAt(Vector3.new(-40, 16, -76), Vector3.new(0, 5, -24)), 55, "harbor" },
	-- 2: the game's tilt, zoomed in on one island
	{ CFrame.lookAt(Vector3.new(0, 96, -95), Vector3.new(0, 0, -20)), 55, "harbor" },
	-- 3: low at the water by the moored ship
	{ CFrame.lookAt(Vector3.new(-26, 4, -58), Vector3.new(-5, 6, -35)), 55, "harbor" },
	-- 4: exactly the game's camera at its starting zoom, on the harbor
	{ gameCamera(Vector3.new(0, 0, -10), 600), 50, "harbor" },
	-- 5: the prototype bay from the game's camera as a match starts for seat 1 (measured in a playtest: the camera
	--    looks at a point 180 studs from the middle towards your home, 600 studs away)
	{ gameCamera(Vector3.new(0, 0, -180), 600), 50, "bay" },
	-- 6: the game's camera zoomed in on seat 1's home harbor
	{ gameCamera(H1 + Vector3.new(0, 0, 40), 300), 50, "bay" },
	-- 7: low over the water in front of seat 1's harbor, looking along the coast
	{ CFrame.lookAt(H1 + Vector3.new(-70, 16, 78), H1 + Vector3.new(10, 6, 20)), 55, "bay" },
	-- 9 / 10 are the lobby's (below); 8: a great port (Old Light: lighthouse and little town) and the coves beyond
	{ CFrame.lookAt(Vector3.new(30, 0, -52) + Vector3.new(-62, 26, -40), Vector3.new(30, 4, -52)), 55, "bay" },
	-- 9: the lobby as a player spawns: behind the table, looking out over the quay to the sea
	{ CFrame.lookAt(Vector3.new(4, 10.5, 15), Vector3.new(-1, 6, -12)), 60, "lobby" },
	-- 10: the whole harbor town from the sea
	{ CFrame.lookAt(Vector3.new(-40, 20, -64), Vector3.new(0, 6, 2)), 55, "lobby" },
	-- 11: high over the boardwalk, the whole quay: houses, stalls, the net, the crane
	{ CFrame.lookAt(Vector3.new(0, 26, -38), Vector3.new(0, 2, 6)), 60, "lobby" },
	-- 12-15: the reworked spawn harbor. 12: a player just spawned (Roblox's camera behind them), looking out to sea
	{ CFrame.lookAt(Vector3.new(0, 11, 15.5), Vector3.new(0, 6.5, -8)), 70, "spawn" },
	-- 13: from high over the sea in front, as ChatGPT's numbered plan
	{ CFrame.lookAt(Vector3.new(0, 70, -78), Vector3.new(0, 2, -2)), 38, "spawn" },
	-- 14: at eye level in front of the table, looking back at the houses, as ChatGPT's scene
	{ CFrame.lookAt(Vector3.new(-6, 8.5, -27), Vector3.new(2, 7, 10)), 50, "spawn" },
	-- 15: from the sea, three-quarters, past the moored ship
	{ CFrame.lookAt(Vector3.new(62, 22, -66), Vector3.new(0, 6, 0)), 55, "spawn" },
}

-- view(0) = the game's lighting back; view(1..4, look) = a prototype look (default "dusk") and a camera.
-- The game's own values are kept as attributes on Lighting itself (not on the prototype folder: P.build() makes a new
-- folder, and once that threw the saved values away, so view(0) "restored" the prototype's dusk).
function P.view(which: number, lookName: string?): string
	local cam = CAMERAS[which] or CAMERAS[1]
	local harbor, bay = Workspace:FindFirstChild(P.FOLDER), Workspace:FindFirstChild(P.BAY_FOLDER)
	local lobby = Workspace:FindFirstChild(P.LOBBY_FOLDER)
	local spawnHarbor = Workspace:FindFirstChild(P.SPAWN_FOLDER)
	local scene = if cam[3] == "bay" then bay elseif cam[3] == "lobby" then lobby elseif cam[3] == "spawn" then spawnHarbor else harbor
	if which ~= 0 and not scene then
		return if cam[3] == "bay"
			then "build it first: P.buildBay()"
			elseif cam[3] == "lobby" then "build it first: P.buildLobby()"
			elseif cam[3] == "spawn" then "build it first: P.buildSpawn()"
			else "build it first: P.build()"
	end
	local store: Instance = Lighting
	local atmosphere = Lighting:FindFirstChildOfClass("Atmosphere")
	if which == 0 then
		restore(Lighting, SAVED_LIGHTING, "Phase3Saved_", store)
		if atmosphere then
			restore(atmosphere, SAVED_ATMOSPHERE, "Phase3SavedAtmosphere_", store)
		end
		for _, child in Lighting:GetChildren() do
			if child:GetAttribute(MADE) then
				child:Destroy()
			end
		end
		return "the game's lighting is back"
	end
	local name = lookName or "dusk"
	local look = LOOKS[name]
	if not look then
		return "looks: " .. table.concat(P.LOOKS, ", ")
	end
	save(Lighting, SAVED_LIGHTING, "Phase3Saved_", store)
	for prop, value in look.lighting do
		(Lighting :: any)[prop] = value
	end
	if atmosphere then
		save(atmosphere, SAVED_ATMOSPHERE, "Phase3SavedAtmosphere_", store)
	else
		atmosphere = made("Atmosphere", "PrototypeAtmosphere") :: Atmosphere
	end
	for prop, value in look.atmosphere do
		(atmosphere :: any)[prop] = value
	end
	local grade = made("ColorCorrectionEffect", "PrototypeGrade") :: ColorCorrectionEffect
	grade.Contrast = look.grade.contrast
	grade.Saturation = look.grade.saturation
	grade.TintColor = look.grade.tint
	local bloom = made("BloomEffect", "PrototypeBloom") :: BloomEffect
	bloom.Intensity = 0.55
	bloom.Size = 28
	bloom.Threshold = 1.3
	if not Lighting:FindFirstChild("PrototypeSky") then
		local sky = made("Sky", "PrototypeSky") :: Sky
		for prop, id in SKY do
			(sky :: any)[prop] = id
		end
		sky.CelestialBodiesShown = false
		sky.StarCount = 0
	end
	for _, folder in { harbor, bay, lobby, spawnHarbor } do
		local water = if folder then folder:FindFirstChild("Water") :: BasePart? else nil
		if water then
			water.Color = look.water.color
			water.Reflectance = look.water.reflectance
		end
	end
	-- In Edit mode Studio's camera keeps its type; setting the focus with the frame keeps it looking where we say.
	local origin = if cam[3] == "bay"
		then P.BAY_ORIGIN
		elseif cam[3] == "lobby" then P.LOBBY_ORIGIN
		elseif cam[3] == "spawn" then P.SPAWN_ORIGIN
		else P.ORIGIN
	local frame = CFrame.new(origin) * (cam[1] :: CFrame)
	local camera = Workspace.CurrentCamera
	camera.FieldOfView = cam[2] :: number
	camera.CFrame = frame
	camera.Focus = frame * CFrame.new(0, 0, -40)
	return `prototype look {name}, camera {which}`
end

return P
