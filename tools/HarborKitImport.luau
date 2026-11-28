--!strict
-- Phase 3 ("put it in", 28 Nov 2026): turns Studio's Import 3D of prototypes/phase3-harbor/out/HarborKit.glb into one
-- Model per island, dock and ship, ready to live in assets/ (Islands/, Props/, Ships/) and be placed by
-- tools/BuildWorld and the client's BoardView.
--
-- The harbor-town lobby comes the same way ("put it in", 28 Nov 2026): Import 3D of
-- prototypes/harbor-town/out/HarborTown.glb, then split() gives Props/HarborTown (its pieces keep their own colours: the
-- captains' cushions aren't a "Banner"; its colliders come from tools/LobbyColliders, built by tools/BuildWorld).
--
-- Edit mode, after Import 3D of HarborKit.glb (Scale Unit: Stud) left a model "Scene" (or "HarborKit") in the Workspace:
--   require(game.ServerStorage.Tools.HarborKitImport:Clone()).split()
-- Output: ServerStorage.HarborKitImport/{Islands,Props,Ships}/<Id>. Each model has:
--   * an invisible anchored "Root" part at the model's origin: its PrimaryPart and pivot (water level, front at -Z)
--   * MeshParts named <Material>_<hex>, painted from their names (the importer drops material colours), except the
--     island's pale rim "Flag" (BoardView paints it in the owner's colour), the island's "Banner" and the ship's "Sail"
--   * PointLights in Attachments "Lamp1".. and Attachments "Dock" / "Fort" on the Root, from the Blender data
--     (tools/Prototypes/Phase3HarborData)
-- Then save the place and write the models to assets/ (Check when back/MERGE_STEPS.txt or the PR describes how).

local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

type ModelData = { pieces: { { material: string, color: string, verts: string, tris: string } }, lamps: { Vector3 }, anchors: { [string]: Vector3 }, triangles: number }
local Data: { models: { [string]: ModelData } } = { models = {} }
for _, source in { "Phase3HarborData", "LobbyData" } do
	local data = require((ServerStorage :: any).Tools.Prototypes[source]:Clone()) :: { models: { [string]: ModelData } }
	for id, model in data.models do
		Data.models[id] = model
	end
end

local HarborKitImport = {}

HarborKitImport.CATEGORY = {
	Island = "Islands",
	IslandGreat = "Islands",
	IslandCove = "Islands",
	IslandReef = "Islands",
	Dock = "Props",
	Ship = "Ships",
	ShipSmall = "Ships",
	ShipLarge = "Ships",
	HarborTown = "Props",
}

local REFLECT: { [string]: number } = { Basalt = 0.14, Metal = 0.12 } -- wet stone shines a little
local LAMP_COLOR = Color3.fromRGB(255, 181, 106)
local RIM = "Slate_A39C8F"
local PAINT = "Fabric_D55E00"

-- The middle of a piece's points in the Blender data (Roblox axes, round the model's origin).
local function dataMiddle(piece: { verts: string }): Vector3
	local lo, hi = Vector3.one * math.huge, -Vector3.one * math.huge
	local v = {}
	for n in string.gmatch(piece.verts, "%S+") do
		table.insert(v, tonumber(n) :: number)
	end
	for i = 1, #v, 3 do
		local p = Vector3.new(v[i], v[i + 1], v[i + 2])
		lo, hi = lo:Min(p), hi:Max(p)
	end
	return (lo + hi) / 2
end

local function partName(id: string, material: string, hex: string): string
	local name = `{material}_{hex}`
	local category = HarborKitImport.CATEGORY[id]
	if name == RIM and category == "Islands" then
		return "Flag"
	elseif name == PAINT and category == "Ships" then
		return "Sail"
	elseif name == PAINT and category == "Islands" then
		return "Banner"
	end
	return name
end

function HarborKitImport.split(): string
	-- Import 3D names the model after its "Name" box: "Scene" unless changed (roblox-brain lesson import-3d-scene-wrapper)
	local pack = Workspace:FindFirstChild("HarborKit") or Workspace:FindFirstChild("HarborTown") or Workspace:FindFirstChild("Scene")
	if not pack then
		return "no Workspace.HarborKit / HarborTown / Scene: Import 3D a pack (HarborKit.glb or HarborTown.glb) first"
	end
	-- group the imported parts by model id ("<Id>__...")
	local groups: { [string]: { BasePart } } = {}
	local origins: { [string]: Vector3 } = {}
	for _, d in pack:GetDescendants() do
		if d:IsA("BasePart") then
			local id, rest = string.match(d.Name, "^(.-)__(.+)$")
			if id and Data.models[id] then
				if rest == "Point_Origin" then
					origins[id] = d.Position
				else
					groups[id] = groups[id] or {}
					table.insert(groups[id], d)
				end
			end
		end
	end
	local out = ServerStorage:FindFirstChild("HarborKitImport")
	if out then
		out:Destroy()
	end
	local folder = Instance.new("Folder")
	folder.Name = "HarborKitImport"
	local lines = {}
	for id, parts in groups do
		local origin = origins[id]
		if not origin then
			table.insert(lines, `{id}: no origin marker, skipped`)
			continue
		end
		local model = Data.models[id]
		-- Which way round did the importer bring it? Compare piece middles with the data (as built, and turned 180).
		local expected: { [string]: Vector3 } = {}
		for _, piece in model.pieces do
			expected[`{piece.material}__{piece.material == "Neon" and "N" or "C"}_{piece.color}`] = dataMiddle(piece)
		end
		local errAsIs, errTurned, count = 0, 0, 0
		for _, p in parts do
			local key = string.match(p.Name, "^.-__(.+)$") :: string
			local want = expected[key]
			if want then
				local got = p.Position - origin
				errAsIs += (got - want).Magnitude
				errTurned += (Vector3.new(-got.X, got.Y, -got.Z) - want).Magnitude
				count += 1
			end
		end
		local turn = if errTurned < errAsIs then CFrame.Angles(0, math.pi, 0) else CFrame.identity
		-- the model: a Root at the origin, every piece moved so the origin sits at (0, 0, 0)
		local m = Instance.new("Model")
		m.Name = id
		local root = Instance.new("Part")
		root.Name = "Root"
		root.Anchored = true
		root.CanCollide = false
		root.CanQuery = false
		root.CanTouch = false
		root.Transparency = 1
		root.Size = Vector3.new(1, 1, 1)
		root.CFrame = CFrame.identity
		root.Parent = m
		for _, p in parts do
			local key = string.match(p.Name, "^.-__(.+)$") :: string
			local material, kind, hex = string.match(key, "^(%a+)__([CN])_(%x+)$")
			if not (material and kind and hex) then
				continue
			end
			local local_ = turn * (CFrame.new(-origin) * p.CFrame)
			p.Name = partName(id, material, hex)
			p.Anchored = true
			p.CanCollide = false
			p.CanQuery = false
			p.CanTouch = false
			p.Color = Color3.fromHex(hex)
			p.Material = (Enum.Material :: any)[material] or Enum.Material.SmoothPlastic
			p.Reflectance = REFLECT[material] or 0
			p.CastShadow = material ~= "Neon"
			p.CFrame = local_
			p.Parent = m
		end
		for i, pos in model.lamps do
			local a = Instance.new("Attachment")
			a.Name = `Lamp{i}`
			a.Position = pos
			local light = Instance.new("PointLight")
			light.Color = LAMP_COLOR
			light.Range = 16
			light.Brightness = 1.4
			light.Shadows = true
			light.Parent = a
			a.Parent = root
		end
		for name, pos in model.anchors do
			local a = Instance.new("Attachment")
			a.Name = string.upper(string.sub(name, 1, 1)) .. string.sub(name, 2) -- "dock" -> "Dock"
			a.Position = pos
			a.Parent = root
		end
		m.PrimaryPart = root
		local category = HarborKitImport.CATEGORY[id]
		local sub = folder:FindFirstChild(category) or Instance.new("Folder")
		sub.Name = category
		sub.Parent = folder
		m.Parent = sub
		table.insert(lines, string.format("%s: %d pieces, %s (fit as-is %.1f, turned %.1f over %d)", id, #m:GetChildren() - 1, if turn == CFrame.identity then "as built" else "turned 180", errAsIs, errTurned, count))
	end
	folder.Parent = ServerStorage
	table.sort(lines)
	return table.concat(lines, "\n")
end

return HarborKitImport
