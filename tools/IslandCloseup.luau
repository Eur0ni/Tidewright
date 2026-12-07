--!strict
-- Q26 close-inspection islands (development only, behind DevIslandLod0): builds ReplicatedStorage.BoardCloseup.<id>,
-- a Model whose child "LOD0" is the island's close-up detail that Match/IslandArt shows (IslandLod0: at most two
-- islands, one on phones, within 90 studs of the camera, gone past 120). Edit mode, after BuildWorld:
--   require(game.ServerStorage.Tools.IslandCloseup:Clone()).build("H1")
-- DevBuild.on() calls it for every island in IslandCloseupData.
--
-- What goes in (art/production/islands/closeup, Blender is the source of every placement):
-- - the approved harbor buildings, cloned from tools/HarborV2Art (their LOD1 MeshParts: the meshes and textures the
--   spawn harbor already uploaded, so no new building asset and no new texture memory), scaled to the miniature and
--   placed where H1_closeup.blend has them. Each source building is measured in its own frame
--   (HarborV2Data.BUILDINGS_BOX yaw): its LOD1 box centre goes to the Blender box centre;
-- - the new Blender meshes (terrain, quay, pier, paths, walls, rocks, pines): assets/BoardCloseup/<id>Ground.
-- Nothing collides or takes touches; only the terrain answers raycasts (the camera keeps its eye above it).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local ServerStorage = game:GetService("ServerStorage")

local IslandCloseup = {}

-- Q27 living harbors: chimney tops and the lighthouse lamp of each building, in the building's own frame at true scale
-- (studs from its box centre, before the miniature scale). Measured in Studio by raycasting the close-up copies
-- (stone standing above the roof); the same building gives the same points on every island. The client
-- (Match/Ambient/HarborLife) puts thin smoke on the "Chimney" attachments whose Smoke attribute is true and a soft
-- turning light on "Lamp". Warehouses have no chimney.
IslandCloseup.MARKS = {
	ChandlerShop = { Vector3.new(-11.0, 15.7, 2.4) },
	Tavern = { Vector3.new(-13.4, 16.0, 1.9), Vector3.new(13.0, 15.2, 3.7) },
	FishermanCottage = { Vector3.new(-15.1, 9.6, -0.9) },
	TownhouseWide = { Vector3.new(-12.7, 14.1, -0.9) },
	TownhouseNarrow = { Vector3.new(6.8, 18.3, 0.7) },
	HarborHouse = { Vector3.new(-9.1, 14.9, -0.7), Vector3.new(8.8, 14.1, 1.5) },
	MerchantHouse = { Vector3.new(-18.8, 19.8, -2.7), Vector3.new(16.1, 19.8, 10.8) },
}
IslandCloseup.LAMP = { Lighthouse = Vector3.new(0, 21.4, 0) }

-- (required as a Clone, so script.Parent is nil: the data modules are found in ServerStorage.Tools)
local function tool(name: string): any
	return require((ServerStorage :: any).Tools:FindFirstChild(name):Clone())
end

local function data(): any
	return tool("IslandCloseupData")
end

local function harborData(): any
	return tool("HarborV2Data")
end

local function parts(root: Instance): { BasePart }
	local list = {}
	for _, d in root:GetDescendants() do
		if d:IsA("BasePart") then
			table.insert(list, d)
		end
	end
	return list
end

-- the LOD1 parts' box in the frame R (corners of every part)
local function boxIn(R: CFrame, list: { BasePart }): (Vector3, Vector3)
	local lo = Vector3.new(math.huge, math.huge, math.huge)
	local hi = -lo
	for _, p in list do
		local h = p.Size / 2
		for _, sx in { -1, 1 } do
			for _, sy in { -1, 1 } do
				for _, sz in { -1, 1 } do
					local w = p.CFrame:PointToWorldSpace(Vector3.new(h.X * sx, h.Y * sy, h.Z * sz))
					local l = R:PointToObjectSpace(w)
					lo, hi = lo:Min(l), hi:Max(l)
				end
			end
		end
	end
	return lo, hi
end

-- the part colour under the pine textures (as tools/HarborV2.LOOK): the needle core's alpha shows it (Overlay) and the
-- trunk has no image at all; left alone, Import 3D's grey makes white trees
local PINE_LOOK: { [string]: { any } } = {
	NeedleCore = { Enum.Material.LeafyGrass, Color3.fromRGB(60, 74, 44) },
	NeedleCards = { Enum.Material.LeafyGrass, Color3.fromRGB(64, 80, 46) },
	Trunk = { Enum.Material.Wood, Color3.fromRGB(86, 66, 50) },
}

-- colourways for a building that repeats in one place (data "variant"; index 1 = as approved). Keys are the baked
-- material sets, the SurfaceAppearance names; mul multiplies its Color, set replaces it. In step with
-- art/production/islands/closeup/build_closeup.py PALETTES.
type Tint = { op: string, c: Color3 }
local function mul(r: number, g: number, b: number): Tint
	return { op = "mul", c = Color3.new(r, g, b) }
end
local function set(r: number, g: number, b: number): Tint
	return { op = "set", c = Color3.new(r, g, b) }
end
IslandCloseup.PALETTES = {
	{},
	{ LIMEWASH = mul(1.0, 0.86, 0.66), PLASTER = mul(1.0, 0.86, 0.66), TRIM = mul(1.0, 0.93, 0.85), RUBBLE = mul(1.0, 0.92, 0.8),
		SLATE = mul(0.8, 0.8, 0.86), PAINTED_DOOR = set(0.06, 0.16, 0.09), PAINTED_SHUTTER = set(0.06, 0.16, 0.09) },
	{ LIMEWASH = mul(0.86, 0.9, 0.96), PLASTER = mul(0.86, 0.9, 0.96), RUBBLE = mul(0.88, 0.86, 0.84), SLATE = mul(1.06, 0.92, 0.8),
		PAINTED_DOOR = set(0.3, 0.06, 0.04), PAINTED_SHUTTER = set(0.3, 0.06, 0.04) },
	{ LIMEWASH = mul(1.0, 0.84, 0.78), PLASTER = mul(1.0, 0.84, 0.78), TRIM = mul(0.95, 0.9, 0.88), RUBBLE = mul(0.92, 0.9, 0.92),
		SLATE = mul(0.7, 0.72, 0.75), PAINTED_DOOR = set(0.05, 0.08, 0.2), PAINTED_SHUTTER = set(0.05, 0.08, 0.2) },
	{ LIMEWASH = mul(0.94, 0.88, 0.76), PLASTER = mul(0.94, 0.88, 0.76), RUBBLE = mul(1.04, 0.98, 0.9), SLATE = mul(0.9, 0.95, 1.05),
		PAINTED_DOOR = set(0.18, 0.12, 0.06) },
} :: { { [string]: Tint } }

local function tint(p: BasePart, variant: number)
	local pal = IslandCloseup.PALETTES[variant % #IslandCloseup.PALETTES + 1]
	local t = pal[p.Name]
	local sa = p:FindFirstChildOfClass("SurfaceAppearance")
	if not t or not sa then
		return
	end
	local c = sa.Color
	sa.Color = if t.op == "set" then t.c else Color3.new(c.R * t.c.R, c.G * t.c.G, c.B * t.c.B)
end

local function quiet(p: BasePart, query: boolean)
	p.Anchored = true
	p.CanCollide = false
	p.CanTouch = false
	p.CanQuery = query
end

-- returns the model and a short report
function IslandCloseup.build(id: string): (Model?, string)
	local D = data()
	local spec = D.ISLANDS[id]
	if not spec then
		return nil, `no close-up data for {id}`
	end
	local tools = ServerStorage:FindFirstChild("Tools")
	local art = tools and tools:FindFirstChild("HarborV2Art")
	if not art then
		return nil, "tools/HarborV2Art missing"
	end
	local yaws: { [string]: number } = {}
	for _, b in harborData().BUILDINGS_BOX do
		yaws[b.name] = math.rad(b.yaw)
	end

	local folder = ReplicatedStorage:FindFirstChild("BoardCloseup")
	if not folder then
		folder = Instance.new("Folder")
		folder.Name = "BoardCloseup"
		folder.Parent = ReplicatedStorage
	end
	local old = (folder :: Instance):FindFirstChild(id)
	if old then
		old:Destroy()
	end
	local model = Instance.new("Model")
	model.Name = id
	local lod0 = Instance.new("Model")
	lod0.Name = "LOD0"
	lod0:SetAttribute("Triangles", spec.triangles.total)

	local made, missing = 0, {}
	for i, b in spec.buildings do
		local src = art:FindFirstChild(b.building)
		local lod1 = src and src:FindFirstChild("LOD1")
		if not lod1 then
			table.insert(missing, b.building)
			continue
		end
		local list = parts(lod1)
		local R = CFrame.Angles(0, yaws[b.building] or 0, 0)
		local lo, hi = boxIn(R, list)
		local srcFrame = CFrame.new(R:PointToWorldSpace((lo + hi) / 2)) * R
		local target = CFrame.new(b.centre) * CFrame.Angles(0, b.yaw, 0)
		local k = b.scale
		local group = Instance.new("Model")
		group.Name = `{b.building}_{i}`
		for _, p in list do
			local c = p:Clone()
			local rel = srcFrame:ToObjectSpace(p.CFrame)
			c.Size = p.Size * k
			c.CFrame = target * CFrame.new(rel.Position * k) * rel.Rotation
			c.CastShadow = true
			quiet(c, false)
			tint(c, b.variant or 0)
			c.Parent = group
		end
		-- Q27: chimney and lamp attachments (on the building's first part; positions in that part's frame)
		local host = group:FindFirstChildWhichIsA("BasePart")
		if host then
			for j, at in IslandCloseup.MARKS[b.building] or {} do
				local m = Instance.new("Attachment")
				m.Name = "Chimney"
				m.Position = host.CFrame:PointToObjectSpace(target:PointToWorldSpace(at * k))
				m:SetAttribute("Smoke", (i * 7 + j * 3) % 5 < 3) -- about three chimneys in five smoke
				m.Parent = host
			end
			local lamp = IslandCloseup.LAMP[b.building]
			if lamp then
				local m = Instance.new("Attachment")
				m.Name = "Lamp"
				m.Position = host.CFrame:PointToObjectSpace(target:PointToWorldSpace(lamp * k))
				m.Parent = host
			end
		end
		group.Parent = lod0
		made += 1
	end

	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local packs = assets and assets:FindFirstChild("BoardCloseup")
	local ground = packs and packs:FindFirstChild(id .. "Ground")
	local nGround = 0
	if ground then
		-- the pack holds the meshes as Import 3D left them: each at its vertex-box centre, turned 180 degrees about Y
		-- (lessons/import-turn-hits-world-placed-packs). Put each at its Blender centre and turn it back.
		local centres: { [string]: Vector3 } = {}
		for _, gm in spec.ground do
			centres[gm.name] = gm.centre
		end
		local g = ground:Clone()
		g.Name = "Ground"
		for _, p in parts(g) do
			local key = (p.Name:gsub("%.%d+$", ""))
			local at = centres[key]
			if at then
				p.CFrame = CFrame.new(at) * p.CFrame.Rotation * CFrame.Angles(0, math.pi, 0)
			else
				table.insert(missing, "centre of " .. key)
			end
			quiet(p, key:find("Terrain") ~= nil)
			for kind, look in PINE_LOOK do
				if key:find("_" .. kind) then
					p.Material, p.Color = look[1], look[2]
				end
			end
			p.CastShadow = true
			nGround += 1
		end
		-- Q28: where harbor folk and birds can be (Match/Ambient/Townsfolk): Attachments "Folk" on the terrain part,
		-- Kind = pier / cargo / rack / boat / perch / crane, Dir = the way it faces, Root = a pier's landward end
		local host = g:FindFirstChild(id .. "C_Terrain", true)
		if host and host:IsA("BasePart") then
			for i, s in (spec :: any).life or {} do
				local m = Instance.new("Attachment")
				m.Name = "Folk"
				m.Position = host.CFrame:PointToObjectSpace(s.at)
				m:SetAttribute("Kind", s.kind)
				m:SetAttribute("Dir", s.dir)
				m:SetAttribute("Index", i)
				if s.root then
					m:SetAttribute("Root", s.root)
				end
				m.Parent = host
			end
		end
		g.Parent = lod0
	else
		table.insert(missing, id .. "Ground (assets/BoardCloseup)")
	end
	-- Q28: the detailed fort (shared per kind) on its island's own foundation skirt, as a Model "Fort" in LOD0; the
	-- game (Match/IslandArt) takes it out of each close-up copy and shows it only where a fort stands
	local fspec = (spec :: any).fort
	local fpack = packs and packs:FindFirstChild("Forts")
	local fkind = fspec and (D :: any).FORTS and (D :: any).FORTS[fspec.kind]
	if fspec and fpack and fkind then
		local fort = Instance.new("Model")
		fort.Name = "Fort"
		local base = CFrame.new(fspec.at) * CFrame.Angles(0, fspec.yaw, 0)
		-- as with the ground: Import 3D left each mesh at its own centre, turned 180 degrees about Y
		local function put(src: string, name: string, at: CFrame): BasePart?
			local p = fpack:FindFirstChild(src)
			if not (p and p:IsA("BasePart")) then
				table.insert(missing, "fort part " .. src)
				return nil
			end
			local c = p:Clone()
			c.Name = name
			c.CFrame = at * p.CFrame.Rotation * CFrame.Angles(0, math.pi, 0)
			quiet(c, false)
			c.CastShadow = true
			c.Parent = fort
			return c
		end
		put(fkind.body, "Body", base * CFrame.new(fkind.bodyCentre))
		local flag = put(fkind.flag, "FortFlag", base * CFrame.new(fkind.flagCentre))
		if flag then
			flag.CastShadow = false
			flag.Material = Enum.Material.Fabric
			local pole = Instance.new("Attachment") -- the flag swings about its pole (Match/Ambient/Townsfolk)
			pole.Name = "Pole"
			pole.Position = flag.CFrame:PointToObjectSpace((base * CFrame.new(fkind.pole)).Position)
			pole.Parent = flag
		end
		put(fspec.skirt, "Skirt", CFrame.new(fspec.skirtCentre))
		fort.Parent = lod0
	elseif fspec then
		table.insert(missing, "Forts pack (assets/BoardCloseup/Forts.rbxm)")
	end
	lod0.Parent = model
	model.Parent = folder
	return model, `{id}: {made} buildings, {nGround} ground parts, {spec.triangles.total} triangles` .. (if #missing > 0
		then ", missing " .. table.concat(missing, ", ")
		else "")
end

function IslandCloseup.buildAll(): string
	local out = {}
	for id in data().ISLANDS do
		local _, msg = IslandCloseup.build(id)
		table.insert(out, msg)
	end
	return table.concat(out, "; ")
end

return IslandCloseup
