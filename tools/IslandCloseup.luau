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
			c.Parent = group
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
		g.Parent = lod0
	else
		table.insert(missing, id .. "Ground (assets/BoardCloseup)")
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
