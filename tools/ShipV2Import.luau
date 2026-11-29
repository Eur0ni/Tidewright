--!strict
-- The v2 ship (the Blender model, prototypes/blender-ship): turns Studio's import of the six ShipV2 .glb files into
-- models the game can use behind the developer switch (src/client/Match/ShipArt.luau). The v1 ship is not touched.
--
-- Edit mode, after File > Import of roblox_export/ShipV2_LOD0/1/2.glb and ShipV2_Looks_LOD0/1/2.glb left six
-- models called "Scene" in the Workspace:
--   require(game.ServerStorage.Tools.ShipV2Import:Clone()).build()
-- Output: ServerStorage.ShipV2Import, then written to assets/ShipsV2 (see prototypes/blender-ship/README.md):
--   ShipV2_LOD0, ShipV2_LOD1, ShipV2_LOD2   Models. "Root" (invisible, anchored) is the PrimaryPart and pivot: the
--                                           waterline midship, front (the bow) at -Z. Attachments on Root: Figurehead,
--                                           LanternStern, LanternPort, LanternStarboard, Banner, CaptainPennant.
--                                           One MeshPart per material, named after it (Sail, Hull_Planks, Captain...).
--   Looks_LOD0, Looks_LOD1                  Models holding one SurfaceAppearance per cosmetic material, named
--                                           "Sail.crimson", "Hull_Planks.white"...: cloned onto the parts.
--   Looks_LOD2                              a Configuration with one attribute per look ("Sail_crimson",
--                                           "Body_white"): the board piece is colour only, so a look is a TextureID.
-- Everything is checked against tools/Prototypes/ShipV2Data (written by export_roblox.py): part names, sizes and
-- where each part sits. build() returns a report; nothing is written when a ship fails its check.

local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")
local AssetService = game:GetService("AssetService")

type PartData = { tris: number, centre: Vector3, size: Vector3, material: string }
type LodData = { min: Vector3, max: Vector3, parts: { [string]: PartData }, looks: { string } }
local Data = require((ServerStorage :: any).Tools.Prototypes.ShipV2Data:Clone()) :: {
	scale: number,
	attachments: { [string]: Vector3 },
	axes: { [string]: { right: Vector3, up: Vector3 } }?,
	lods: { [number]: LodData },
}

local ShipV2Import = {}

local TWO_SIDED = { Sail = true, Banner = true, Captain = true } -- cloth is one sheet of faces
local OUTPUT = "ShipV2Import"

-- The 24 ways to turn a box so its sides stay along the axes.
local function rotations(): { CFrame }
	local list = {}
	local axes = { Vector3.xAxis, -Vector3.xAxis, Vector3.yAxis, -Vector3.yAxis, Vector3.zAxis, -Vector3.zAxis }
	for _, x in axes do
		for _, y in axes do
			if math.abs(x:Dot(y)) < 0.5 then
				table.insert(list, CFrame.fromMatrix(Vector3.zero, x, y, x:Cross(y)))
			end
		end
	end
	return list
end

local function meshParts(model: Instance): { MeshPart }
	local list = {}
	for _, d in model:GetDescendants() do
		if d:IsA("MeshPart") then
			table.insert(list, d)
		end
	end
	return list
end

-- The world bounds of some parts, from their corners.
local function bounds(parts: { MeshPart }): (Vector3, Vector3)
	local lo, hi = Vector3.one * math.huge, -Vector3.one * math.huge
	for _, p in parts do
		local h = p.Size / 2
		for _, sx in { -1, 1 } do
			for _, sy in { -1, 1 } do
				for _, sz in { -1, 1 } do
					local w = p.CFrame:PointToWorldSpace(Vector3.new(h.X * sx, h.Y * sy, h.Z * sz))
					lo, hi = lo:Min(w), hi:Max(w)
				end
			end
		end
	end
	return lo, hi
end

-- Which LOD is this imported ship? By its part names.
local function whichLod(parts: { MeshPart }): number?
	local names = {}
	for _, p in parts do
		names[p.Name] = true
	end
	if names.Body then
		return 2
	elseif names.Hull_Planks then
		return if names.Deadeye then 0 else 1
	end
	return nil
end

-- How wide is this picture? (Tells the 1024 looks of LOD0 from the 512 looks of LOD1.)
local function imageWidth(content: string): number
	local ok, image = pcall(function()
		return AssetService:CreateEditableImageAsync(Content.fromUri(content))
	end)
	if ok and image then
		local editable = image :: EditableImage
		local width = editable.Size.X
		editable:Destroy()
		return width
	end
	return 0
end

local function clean(part: MeshPart, lod: number)
	part.Anchored = true
	part.CanCollide = false
	part.CanQuery = false
	part.CanTouch = false
	part.Massless = true
	part.CastShadow = lod == 0 -- only the close-up ship throws shadows
	part.DoubleSided = TWO_SIDED[part.Name] == true
	part.Material = Enum.Material.SmoothPlastic
	part.Color = Color3.new(1, 1, 1) -- textures are not tinted; the captain's cloth is tinted at run time
end

-- One imported ship -> a model in the game's frame. Returns the model, or nil and why not.
local function buildShip(source: Model, lod: number, report: { string }): Model?
	local data = Data.lods[lod]
	local parts = meshParts(source)
	local byName: { [string]: MeshPart } = {}
	for _, p in parts do
		byName[p.Name] = p
	end
	for name in data.parts do
		if not byName[name] then
			table.insert(report, `LOD{lod}: part {name} is missing from the import`)
			return nil
		end
	end
	local lo, hi = bounds(parts)
	local centre = (lo + hi) / 2
	local wantSize = data.max - data.min
	local wantCentre = (data.min + data.max) / 2
	-- Find the turn that puts every part where the Blender data says it is (relative to the middle of the ship).
	local best: CFrame? = nil
	local bestError = math.huge
	for _, turn in rotations() do
		local size = (turn * (hi - lo)):Abs()
		local factor = wantSize.Magnitude / size.Magnitude
		local sum = 0
		for name, want in data.parts do
			local got = turn * ((byName[name].Position - centre) * factor)
			sum += (got - (want.centre - wantCentre)).Magnitude
		end
		if sum < bestError then
			best, bestError = turn, sum
		end
	end
	local turn = best :: CFrame
	local factor = wantSize.Magnitude / (hi - lo).Magnitude
	local average = bestError / #parts
	if average > 0.15 then
		table.insert(report, `LOD{lod}: the parts do not sit where the Blender data says (average {string.format("%.2f", average)} studs off)`)
		return nil
	end
	-- The game's frame in the world: a model point p sits at frame * p.
	local frame = CFrame.new(centre) * turn:Inverse() * CFrame.new(-wantCentre * (1 / factor))
	local model = Instance.new("Model")
	model.Name = `ShipV2_LOD{lod}`
	local root = Instance.new("Part")
	root.Name = "Root"
	root.Size = Vector3.one
	root.Transparency = 1
	root.Anchored = true
	root.CanCollide = false
	root.CanQuery = false
	root.CanTouch = false
	root.CFrame = frame
	root.Parent = model
	for name in data.parts do
		local part = byName[name]:Clone()
		clean(part, lod)
		part.Parent = model
	end
	model.PrimaryPart = root
	if math.abs(factor - 1) > 0.01 then
		model:ScaleTo(factor)
		table.insert(report, `LOD{lod}: scaled by {string.format("%.3f", factor)} to its size in studs`)
	end
	model:PivotTo(CFrame.new(0, 0, 0))
	for name, at in Data.attachments do
		local a = Instance.new("Attachment")
		a.Name = name
		local turn = Data.axes and Data.axes[name]
		-- turned mounts (the figurehead leans with the stem) keep their Blender turn; the rest face the ship's way
		a.CFrame = if turn then CFrame.fromMatrix(at, turn.right, turn.up) else CFrame.new(at)
		a.Parent = root
	end
	-- the check: every part where and as big as the data says
	local worst = 0
	for name, want in data.parts do
		local part = model:FindFirstChild(name) :: MeshPart
		worst = math.max(worst, (part.Position - want.centre).Magnitude, ((root.CFrame:VectorToObjectSpace(part.CFrame:VectorToWorldSpace(part.Size))):Abs() - want.size).Magnitude)
	end
	local textured = 0
	for _, p in meshParts(model) do
		if p.TextureID ~= "" or p:FindFirstChildWhichIsA("SurfaceAppearance") then
			textured += 1
		end
	end
	table.insert(report, `LOD{lod}: {#meshParts(model)} parts, {textured} textured, worst part {string.format("%.2f", worst)} studs from the Blender data, size {tostring((data.max - data.min))}`)
	return model
end

local function lookName(partName: string): string
	-- "Look__Sail__crimson" -> "Sail.crimson"; "Look__Hull_Planks__white" -> "Hull_Planks.white"
	local slot, id = string.match(partName, "^Look__(.+)__(%w+)$")
	return `{slot}.{id}`
end

function ShipV2Import.build(): string
	local report: { string } = {}
	local old = ServerStorage:FindFirstChild(OUTPUT)
	if old then
		old:Destroy()
	end
	local out = Instance.new("Folder")
	out.Name = OUTPUT
	local ships, looks = 0, 0
	for _, source in Workspace:GetChildren() do
		if not source:IsA("Model") then
			continue
		end
		local parts = meshParts(source)
		if #parts == 0 then
			continue
		end
		if string.sub(parts[1].Name, 1, 6) == "Look__" then
			-- a sheet of looks
			local isBoard = false
			local plain: MeshPart? = nil
			for _, p in parts do
				isBoard = isBoard or string.find(p.Name, "Body_LOD2", 1, true) ~= nil
				if p.Name == "Look__Sail__plain" then
					plain = p
				end
			end
			if isBoard then
				local config = Instance.new("Configuration")
				config.Name = "Looks_LOD2"
				for _, p in parts do
					local name = string.gsub(string.gsub(lookName(p.Name), "Body_LOD2", "Body"), "%.", "_")
					config:SetAttribute(name, p.TextureID)
				end
				config.Parent = out
				table.insert(report, `Looks_LOD2: {#parts} looks as texture ids`)
			else
				local sa = plain and plain:FindFirstChildWhichIsA("SurfaceAppearance")
				local width = if sa then imageWidth(sa.ColorMap) else 0
				local lod = if width >= 1000 then 0 else 1
				local holder = Instance.new("Model")
				holder.Name = `Looks_LOD{lod}`
				local count = 0
				for _, p in parts do
					local appearance = p:FindFirstChildWhichIsA("SurfaceAppearance")
					if appearance then
						local copy = appearance:Clone()
						copy.Name = lookName(p.Name)
						copy.Parent = holder
						count += 1
					else
						table.insert(report, `Looks_LOD{lod}: {p.Name} came in without a SurfaceAppearance`)
					end
				end
				holder.Parent = out
				table.insert(report, `Looks_LOD{lod}: {count} of {#parts} looks (plain sail picture is {width} px wide)`)
			end
			looks += 1
		else
			local lod = whichLod(parts)
			if lod then
				local model = buildShip(source, lod, report)
				if model then
					model.Parent = out
					ships += 1
				end
			end
		end
	end
	out.Parent = ServerStorage
	table.insert(report, 1, `ShipV2Import: {ships} ships and {looks} look sheets -> ServerStorage.{OUTPUT}`)
	return table.concat(report, "\n")
end

return ShipV2Import
