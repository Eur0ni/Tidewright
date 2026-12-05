--!strict
-- Q22 Stage A: the approved spawn harbor (layout B, look v2) as the lobby, behind the switch DevHarborV2. The switch
-- acts when the world is built: tools/BuildWorld calls HarborV2.build() instead of building today's harbor town when
-- Workspace.DevHarborV2 is true (DevBuild.on() sets it and builds again). Without the art it falls back to the town.
--
-- Art: tools/HarborV2Art (ServerStorage, never sent to clients until built): one model per building (LOD0 and LOD1)
-- and one per town group, packed by HarborV2.pack() in Edit mode from Studio's Import 3D of
-- art/production/roblox_export/harbor/harbor_buildings.glb and harbor_town.glb (art/production/harbor/export_harbor_glb.py).
-- Data: tools/HarborV2Data (art/production/harbor/harbor_data.js): the gameplay points and the building colliders.
-- The lobby's contract stays the same: Workspace.Dock > Colliders > Chair1..6 and Chandler (src/client/Lobby), Dock >
-- MooredShip (HarborShip), Dock > Spawn.
-- Collision: players walk on the quay, paving, terrace, rocks and the hill (their own meshes, precise collision); each
-- building is one invisible box round its walls (foot to wall top); the table, chairs and stalls are boxes as today;
-- every other piece (props, canopy, pines, roofs, details) is decoration and does not collide.

local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local HarborV2 = {}

local function data(): any
	return require((ServerStorage :: any).Tools.HarborV2Data:Clone())
end

-- The town's plain materials (the Blender look-dev recipes) as Roblox materials and colours, matched by eye to the
-- approved renders (composed/B/renders_v4). Buildings keep their baked texture sets.
HarborV2.LOOK = {
	Ground = { Enum.Material.Cobblestone, Color3.fromRGB(122, 114, 102) },
	Stone = { Enum.Material.Rock, Color3.fromRGB(150, 140, 124) },
	Dressed = { Enum.Material.Limestone, Color3.fromRGB(182, 172, 154) },
	Rock = { Enum.Material.Rock, Color3.fromRGB(120, 114, 102) },
	Iron = { Enum.Material.Metal, Color3.fromRGB(54, 52, 50) },
	Brass = { Enum.Material.Metal, Color3.fromRGB(168, 134, 72) },
	Timber = { Enum.Material.WoodPlanks, Color3.fromRGB(108, 84, 62) },
	Bark = { Enum.Material.Wood, Color3.fromRGB(86, 66, 50) },
	Cloth = { Enum.Material.Fabric, Color3.fromRGB(216, 206, 184) },
	Glass = { Enum.Material.Glass, Color3.fromRGB(150, 168, 172) },
	Plaster = { Enum.Material.Plaster, Color3.fromRGB(226, 218, 200) },
	Clay = { Enum.Material.ClayRoofTiles, Color3.fromRGB(160, 98, 68) },
	NeedleCore = { Enum.Material.LeafyGrass, Color3.fromRGB(60, 74, 44) },
	NeedleCards = { Enum.Material.LeafyGrass, Color3.fromRGB(64, 80, 46) },
	Shrub = { Enum.Material.Grass, Color3.fromRGB(96, 98, 54) },
} :: { [string]: { any } }
HarborV2.HILL = { Enum.Material.Grass, Color3.fromRGB(98, 100, 60) } :: { any }
HarborV2.LANTERN_GLASS = Color3.fromRGB(255, 214, 150)
HarborV2.WALK = { ground = true, quay = true, hill = true, buildings = true } -- groups players walk on
HarborV2.NOT_WALK = { pines = true, gorse = true } -- name prefixes in those groups that stay decoration
local PLATFORM = "platform" -- the only walkable piece of the "places" group (the table's raised floor)

local function walkable(name: string, group: string): boolean
	if group == "places" then
		return string.sub(name, 1, #PLATFORM) == PLATFORM
	end
	if not HarborV2.WALK[group] then
		return false
	end
	local prefix = string.match(name, "^(%a+)") or ""
	return not HarborV2.NOT_WALK[prefix]
end

local function decorate(p: BasePart)
	p.Anchored = true
	p.CanCollide = false
	p.CanTouch = false
	p.CanQuery = false
end

-- Edit mode, after Import 3D of harbor_buildings.glb and harbor_town.glb (Scale Unit Stud, Set Pivot to Scene Origin)
-- left one or two models in the Workspace (any name; their MeshParts are matched by name to HarborV2Data). Makes
-- ServerStorage.HarborV2Pack: Buildings/<Id>/{LOD0, LOD1} and Town/<group>. Then save each model to tools/HarborV2Art.
function HarborV2.pack(): string
	local Data = data()
	local pack = Instance.new("Folder")
	pack.Name = "HarborV2Pack"
	local buildings = Instance.new("Folder")
	buildings.Name = "Buildings"
	buildings.Parent = pack
	local town = Instance.new("Folder")
	town.Name = "Town"
	town.Parent = pack
	local found, unknown = 0, {}
	local imports = {}
	for _, m in Workspace:GetChildren() do
		if m:IsA("Model") and m:FindFirstChildWhichIsA("MeshPart", true) and not m:FindFirstChild("Humanoid") then
			local any = m:FindFirstChildWhichIsA("MeshPart", true) :: MeshPart
			if Data.BUILDINGS[any.Name] or Data.TOWN[any.Name] then
				table.insert(imports, m)
			end
		end
	end
	local function holder(parent: Instance, name: string): Model
		local h = parent:FindFirstChild(name)
		if not h then
			local new = Instance.new("Model")
			new.Name = name
			new.Parent = parent
			h = new
		end
		return h :: Model
	end
	for _, m in imports do
		for _, d in m:GetDescendants() do
			if not d:IsA("MeshPart") then
				continue
			end
			local b = Data.BUILDINGS[d.Name]
			local t = Data.TOWN[d.Name]
			if b then
				decorate(d)
				d.CastShadow = b.lod == "LOD0"
				local sa = d:FindFirstChildOfClass("SurfaceAppearance")
				if sa then
					pcall(function()
						(sa :: any).Color = b.tint -- the house's own shade of the shared set
					end)
				end
				if not b.textured then
					d.Material = Enum.Material.Glass
					d.Color = if b.set == "LANTERNGLASS" then HarborV2.LANTERN_GLASS else (b.color or Color3.new(1, 1, 1))
					d.Transparency = 0.25
				end
				d.Name = b.set
				d.Parent = holder(holder(buildings, b.id), b.lod)
				found += 1
			elseif t then
				decorate(d)
				local look = if t.group == "hill" then HarborV2.HILL else (HarborV2.LOOK[t.material] or HarborV2.LOOK.Stone)
				d.Material = look[1]
				d.Color = look[2]
				if t.material == "Glass" then
					d.Transparency = 0.35
				end
				for _, sa in d:GetChildren() do
					if sa:IsA("SurfaceAppearance") then
						sa:Destroy() -- the town pieces have no texture maps
					end
				end
				if walkable(d.Name, t.group) then
					d.CanCollide = true
					d.CanQuery = true
					d.CollisionFidelity = Enum.CollisionFidelity.PreciseConvexDecomposition
				end
				d.Parent = holder(town, t.group)
				found += 1
			else
				table.insert(unknown, d.Name)
			end
		end
	end
	for _, m in imports do
		m:Destroy()
	end
	pack.Parent = ServerStorage
	return `packed {found} MeshParts into ServerStorage.HarborV2Pack; {#unknown} unknown {table.concat(unknown, ", ", 1, math.min(#unknown, 8))}`
end

-- The art, ready to clone: ServerStorage.Tools.HarborV2Art, or nil.
function HarborV2.art(): Folder?
	local tools = ServerStorage:FindFirstChild("Tools")
	local art = tools and tools:FindFirstChild("HarborV2Art")
	return if art and art:IsA("Folder") and #art:GetChildren() > 0 then art else nil
end

local function box(name: string, size: Vector3, cf: CFrame, parent: Instance): Part
	local c = Instance.new("Part")
	c.Name = name
	c.Anchored = true
	c.CanCollide = true
	c.CanTouch = false
	c.CastShadow = false
	c.Transparency = 1
	c.Size = size
	c.CFrame = cf
	c.Parent = parent
	return c
end

-- Builds the harbor into `dock` at `lobby` (the water under the quay's middle, the sea side towards -Z). Returns the
-- spawn's CFrame, or nil without the art (BuildWorld then builds today's town).
function HarborV2.build(dock: Model, lobby: CFrame, mooredShip: Model?): CFrame?
	local art = HarborV2.art()
	if not art then
		return nil
	end
	local Data = data()
	local town = Instance.new("Model")
	town.Name = "Town"
	local root = Instance.new("Part")
	root.Name = "Root"
	root.Anchored = true
	root.CanCollide = false
	root.CanQuery = false
	root.CanTouch = false
	root.Transparency = 1
	root.Size = Vector3.new(1, 1, 1)
	root.CFrame = CFrame.new()
	root.Parent = town
	town.PrimaryPart = root
	for _, piece in art:GetChildren() do
		local copy = piece:Clone()
		if copy:IsA("Model") and copy:FindFirstChild("LOD1") then
			(copy :: any).LOD1:Destroy() -- LOD0 only for now (LOD1 waits for a client LOD switch: Stage E measures first)
		end
		copy.Parent = town
	end
	town:PivotTo(lobby)
	town.Parent = dock

	local colliders = Instance.new("Folder")
	colliders.Name = "Colliders"
	for _, b in Data.BUILDINGS_BOX do
		box(b.name, b.size, lobby * CFrame.new(b.centre) * CFrame.Angles(0, math.rad(b.yaw), 0), colliders)
	end
	-- the captains' table (a short cylinder as today: 1.5 m radius at 1.05 m) and its six chairs
	local floor = Data.CHAIRS[1].Y
	local tableTop = box("Collider", Vector3.new(3, 8.6, 8.6), lobby * CFrame.new(Data.TABLE.centre.X, floor + 1.5, Data.TABLE.centre.Z) * CFrame.Angles(0, 0, math.rad(90)), colliders)
	tableTop.Shape = Enum.PartType.Cylinder
	local centre = Vector3.new(Data.TABLE.centre.X, floor, Data.TABLE.centre.Z)
	for i, at in Data.CHAIRS do
		local seat = Vector3.new(at.X, floor + 1.75 / 2, at.Z)
		box(`Chair{i}`, Vector3.new(2.2, 1.75, 2.2), lobby * CFrame.lookAt(seat, Vector3.new(centre.X, seat.Y, centre.Z)), colliders)
	end
	box("Chandler", Data.CHANDLER.size, lobby * CFrame.new(Data.CHANDLER.centre), colliders)
	box("Collider", Data.FISH.size, lobby * CFrame.new(Data.FISH.centre), colliders)
	colliders.Parent = dock
	dock.PrimaryPart = (colliders:FindFirstChildWhichIsA("BasePart") :: BasePart)

	-- the moored ship where the layout put it, along Z, bow to the sea, at the approved ship's true size (the layout is
	-- true scale; src/client/Lobby/HarborShip moors the v2 ship at the same size)
	if mooredShip then
		local _, size = mooredShip:GetBoundingBox()
		if size.Z > 0.01 and Data.SHIP_LENGTH > 0 then
			mooredShip:ScaleTo(mooredShip:GetScale() * Data.SHIP_LENGTH / size.Z)
		end
		mooredShip:PivotTo(lobby * CFrame.new(Data.SHIP))
		mooredShip.Name = "MooredShip"
		mooredShip.Parent = dock
	end
	dock:SetAttribute("HarborV2", true)
	return lobby * CFrame.new(Data.SPAWN + Vector3.new(0, 0.6, 0))
end

return HarborV2
