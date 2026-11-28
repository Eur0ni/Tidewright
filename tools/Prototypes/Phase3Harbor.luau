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
--   P.view(0)      -- puts the game's own lighting back (do this before saving the place)
--   P.remove()     -- deletes the folder
-- Meshes made in code are not saved with the place: after reopening Studio, run P.build() again.

local AssetService = game:GetService("AssetService")
local Lighting = game:GetService("Lighting")
local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

type Piece = { material: string, color: string, verts: string, tris: string }
type ModelData = { pieces: { Piece }, lamps: { Vector3 }, triangles: number }
-- a fresh copy each time, so a regenerated data file is read again
local Data: { models: { [string]: ModelData }, scene: { [string]: CFrame } } =
	require((ServerStorage :: any).Tools.Prototypes.Phase3HarborData:Clone())

local P = {}

P.FOLDER = "PROTOTYPE_Phase3_Harbor (not the real bay)"
P.ORIGIN = Vector3.new(3000, 0, 0) -- the bay's water ends at 1024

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

function P.remove()
	local old = Workspace:FindFirstChild(P.FOLDER)
	if old then
		old:Destroy()
	end
end

function P.build(): string
	P.remove()
	local folder = Instance.new("Folder")
	folder.Name = P.FOLDER
	local centre = CFrame.new(P.ORIGIN)
	local lines = {}
	for name, model in Data.models do
		local at = centre * Data.scene[name]
		local m = Instance.new("Model")
		m.Name = name
		for _, piece in model.pieces do
			local mp = meshPart(piece, at)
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
			holder.CFrame = at * CFrame.new(p)
			local light = Instance.new("PointLight")
			light.Color = LAMP_COLOR
			light.Range = 16
			light.Brightness = 1.4
			light.Shadows = true
			light.Parent = holder
			holder.Parent = m
		end
		m.WorldPivot = at
		m.Parent = folder
		table.insert(lines, `{name} {model.triangles} triangles`)
	end
	-- Its own water (the bay's plane ends at 1024): dark, a little reflective, like the bay's.
	local water = Instance.new("Part")
	water.Name = "Water"
	water.Anchored = true
	water.CanQuery = false
	water.Size = Vector3.new(2048, 1, 2048) -- as big as the bay's: its edge showed from the game camera
	water.CFrame = centre * CFrame.new(0, -0.5, 0)
	water.Color = Color3.fromRGB(32, 46, 56) -- view() sets it per look
	water.Material = Enum.Material.SmoothPlastic
	water.Reflectance = 0.34 -- picks up the sunset sky (0.16 read as black)
	water.Parent = folder
	folder.Parent = Workspace
	return "built: " .. table.concat(lines, ", ")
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

-- { frame, field of view } round the prototype's centre
local CAMERAS: { { any } } = {
	-- 1: the harbor, three-quarters from the sea, at a sailor's height, the low sun behind the camera
	{ CFrame.lookAt(Vector3.new(-40, 16, -76), Vector3.new(0, 5, -24)), 55 },
	-- 2: the game's tilt, zoomed in on one island
	{ CFrame.lookAt(Vector3.new(0, 96, -95), Vector3.new(0, 0, -20)), 55 },
	-- 3: low at the water by the moored ship
	{ CFrame.lookAt(Vector3.new(-26, 4, -58), Vector3.new(-5, 6, -35)), 55 },
	-- 4: exactly the game's camera at its starting zoom (StrategyCamera: 600 studs, 52 degrees down, field of view 50)
	{ CFrame.lookAt(Vector3.new(0, 473, -379), Vector3.new(0, 0, -10)), 50 },
}

-- view(0) = the game's lighting back; view(1..4, look) = a prototype look (default "dusk") and a camera.
-- The game's own values are kept as attributes on Lighting itself (not on the prototype folder: P.build() makes a new
-- folder, and once that threw the saved values away, so view(0) "restored" the prototype's dusk).
function P.view(which: number, lookName: string?): string
	local folder = Workspace:FindFirstChild(P.FOLDER)
	if not folder then
		return "build it first: P.build()"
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
	local water = folder:FindFirstChild("Water") :: BasePart?
	if water then
		water.Color = look.water.color
		water.Reflectance = look.water.reflectance
	end
	-- In Edit mode Studio's camera keeps its type; setting the focus with the frame keeps it looking where we say.
	local cam = CAMERAS[which] or CAMERAS[1]
	local frame = CFrame.new(P.ORIGIN) * (cam[1] :: CFrame)
	local camera = Workspace.CurrentCamera
	camera.FieldOfView = cam[2] :: number
	camera.CFrame = frame
	camera.Focus = frame * CFrame.new(0, 0, -40)
	return `prototype look {name}, camera {which}`
end

return P
