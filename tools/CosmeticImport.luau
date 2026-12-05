--!strict
-- Q22 Stage C: turns Studio's Import 3D of the three cosmetics GLBs (art/production/cosmetics/export_cosmetics_glb.py:
-- cosmetics_figureheads.glb, cosmetics_lanterns.glb, cosmetics_banners.glb; Scale Unit Stud, pivot at the scene origin,
-- each model then moved to the origin) into one model per cosmetic for src/client/Match/CosmeticArt.luau.
--
-- Edit mode, after the three imports left their models in the Workspace (any names):
--   require(game.ServerStorage.Tools.CosmeticImport:Clone()).pack()
-- Output: ServerStorage.CosmeticsPack/<id> (Config/Cosmetics ids: "fig-gull", "lantern-moon", "banner-anchor"), then
-- saved one file each to assets/CosmeticsV2/<id>.rbxm (ReplicatedStorage.Assets.CosmeticsV2).
--
-- A cosmetic model: attributes Slot ("figurehead" | "lantern" | "banner") and Mount (the v2 ship's Root attachment it
-- sits on: Figurehead, LanternStern, Banner). Children: one Model per detail level (LOD0, LOD1, LOD2; lanterns have
-- LOD0 and LOD1, banners LOD0 only). Everything is in the mount's frame, in the v2 ship's studs (the ship at scale 1, 17
-- studs long): the pivot is the mount. A lantern's LOD0 has an Attachment "Glow" per flame (a light is added in game).
-- A banner's LOD0 holds its own RootPart and bone chain (<name>_Hoist, <name>_Fly1..6) for the wind (Stage D).

local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local CosmeticImport = {}

-- the untextured pieces, in Roblox materials (lantern glass from art/production/lanterns/schemes.py)
local GLASS: { [string]: Color3 } = {
	brass = Color3.fromHex("f2ead8"),
	green = Color3.fromHex("4f9a74"),
	red = Color3.fromHex("b0281c"),
	moon = Color3.fromHex("c8dcf0"),
	twin = Color3.fromHex("f0ece4"),
	storm = Color3.fromHex("dfe8dc"),
}
local BRACKET = Color3.fromRGB(58, 56, 54) -- worn iron, the ship's own fitting
local STAFF = Color3.fromRGB(96, 72, 50) -- the flagstaff's oiled wood
local FITTINGS = Color3.fromRGB(52, 50, 48) -- the staff's iron cap and rings
local HEM: { [string]: Color3 } = { -- from cosmetics.json (Blender's hem colours, linear -> sRGB by eye)
	plain = Color3.fromRGB(240, 230, 214),
	gull = Color3.fromRGB(232, 218, 190),
	anchor = Color3.fromRGB(236, 224, 200),
	compass = Color3.fromRGB(76, 104, 132),
	oars = Color3.fromRGB(90, 130, 94),
	lighthouse = Color3.fromRGB(86, 104, 132),
}
local GLOWS: { [string]: { Vector3 } } = { -- cosmetics.json "glows": the flame centres in the mount frame (studs)
	brass = { Vector3.new(0, 0.0257, 0.3068) },
	green = { Vector3.new(0, 0.0309, 0.3068) },
	red = { Vector3.new(0, 0.0426, 0.3068) },
	moon = { Vector3.new(0, 0.0387, 0.3068) },
	twin = { Vector3.new(-0.7896, -0.143, 0.179), Vector3.new(0.7896, -0.143, 0.179) },
	storm = { Vector3.new(0, 0.0168, 0.3068) },
}
local MOUNT = { figurehead = "Figurehead", lantern = "LanternStern", banner = "Banner" }

local function decorate(p: BasePart)
	p.Anchored = true
	p.CanCollide = false
	p.CanTouch = false
	p.CanQuery = false
	p.Massless = true
end

local function slotOf(id: string): string?
	if string.sub(id, 1, 4) == "fig-" then
		return "figurehead"
	elseif string.sub(id, 1, 8) == "lantern-" then
		return "lantern"
	elseif string.sub(id, 1, 7) == "banner-" then
		return "banner"
	end
	return nil
end

local function holder(parent: Instance, name: string): Model
	local h = parent:FindFirstChild(name)
	if not h then
		local m = Instance.new("Model")
		m.Name = name
		m.WorldPivot = CFrame.new()
		m.Parent = parent
		h = m
	end
	return h :: Model
end

-- glows: { [lantern short name] = { Vector3 } } from cosmetics.json (nil: the brass lantern's alone)
function CosmeticImport.pack(glows: { [string]: { Vector3 } }?): string
	glows = glows or GLOWS
	local pack = Instance.new("Folder")
	pack.Name = "CosmeticsPack"
	local imports = {}
	for _, m in Workspace:GetChildren() do
		if m:IsA("Model") and not m:FindFirstChild("Humanoid") then
			local mp = m:FindFirstChildWhichIsA("MeshPart", true)
			if mp and slotOf(string.match(mp.Name, "^([%w%-]+)_LOD") or "") then
				table.insert(imports, m)
			end
		end
	end
	local count, items = 0, {}
	for _, m in imports do
		m:PivotTo(CFrame.new())
		local rootPart = m:FindFirstChild("RootPart")
		for _, d in m:GetDescendants() do
			if not d:IsA("MeshPart") then
				continue
			end
			local id, lod, part = string.match(d.Name, "^([%w%-]+)_(LOD%d)_(%w+)$")
			local slot = id and slotOf(id)
			if not (id and lod and part and slot) then
				continue
			end
			local short = string.match(id, "^%w+%-(%w+)$") or id
			local item = pack:FindFirstChild(id) :: Model?
			if not item then
				local new = Instance.new("Model")
				new.Name = id
				new.WorldPivot = CFrame.new()
				new:SetAttribute("Slot", slot)
				new:SetAttribute("Mount", MOUNT[slot])
				new.Parent = pack
				item = new
				table.insert(items, id)
			end
			local level = holder(item :: Model, lod)
			decorate(d)
			d.CastShadow = lod ~= "LOD2"
			if part == "Glass" then
				d.Material = Enum.Material.Glass
				d.Color = GLASS[short] or Color3.new(1, 1, 1)
				d.Transparency = 0.35
				d.CastShadow = false
			elseif part == "Bracket" then
				d.Material = Enum.Material.Metal
				d.Color = BRACKET
			elseif part == "Staff" then
				d.Material = Enum.Material.Wood
				d.Color = STAFF
			elseif part == "Fittings" then
				d.Material = Enum.Material.Metal
				d.Color = FITTINGS
			elseif part == "Hem" then
				d.Material = Enum.Material.Fabric
				d.Color = HEM[short] or Color3.new(1, 1, 1)
				d.DoubleSided = true
			elseif part == "Cloth" then
				d.DoubleSided = true
			end
			d.Name = part
			d.Parent = level
			count += 1
			if slot == "lantern" and lod == "LOD0" and part == "Body" then
				for i, at in (glows :: any)[short] or {} do
					local a = Instance.new("Attachment")
					a.Name = "Glow"
					a:SetAttribute("Index", i)
					a.CFrame = d.CFrame:Inverse() * CFrame.new(at)
					a.Parent = d
				end
			end
		end
		-- banners: each rig's bones go to its own RootPart inside the banner's LOD0
		if rootPart and rootPart:IsA("BasePart") then
			for _, bone in rootPart:GetChildren() do
				local short = bone:IsA("Bone") and string.match(bone.Name, "^(%w+)_Hoist$")
				local item = short and pack:FindFirstChild("banner-" .. short)
				if item then
					local level = holder(item :: Model, "LOD0")
					local r = rootPart:Clone()
					r:ClearAllChildren()
					r.Name = "RootPart"
					decorate(r)
					r.Transparency = 1
					r.Parent = level
					bone.Parent = r
				end
			end
		end
	end
	for _, m in imports do
		m:Destroy()
	end
	pack.Parent = ServerStorage
	table.sort(items)
	return `packed {count} MeshParts into {#items} cosmetics: {table.concat(items, ", ")}`
end

return CosmeticImport
