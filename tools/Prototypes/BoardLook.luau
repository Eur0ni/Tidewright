--!strict
-- The board look, a PROTOTYPE (29 Nov 2026; Jakub: "the playing board is very one color like and bland, the sea could
-- move, there could be like sperm whales"). It dresses the real bay in Edit mode, in its own clearly named folder, and
-- changes nothing for good: remove() puts the water back as it was. Jakub looks first and says "put it in".
--
--   local B = require(game.ServerStorage.Tools.Prototypes.BoardLook:Clone())
--   B.build()     -- the painted sea (prototypes/board-look/make-sea.js: shallows, sand and foam round every island,
--                    kelp, sandbars, rocks, darker water at the edge), two layers of moving waves, rocks out of the
--                    water, a wreck on a sandbar, three sperm whales (one spouting, one diving with its tail up, one
--                    under), small fishing boats and buoys out past the harbors
--   B.view(1)     -- the game's camera as a match starts for seat 1; 2 = zoomed in on seat 1's harbor; 3 = the far side
--   B.remove()    -- deletes the folder and puts the water back (do this before saving the place)
-- In Run mode the waves move, the whales surface, spout and dive, the boats drift and the buoys bob (the folder's
-- "Animate" script). The painted sea is one flat part: drawn even when low graphics quality hides far islands.

local ServerStorage = game:GetService("ServerStorage")
local Workspace = game:GetService("Workspace")

local Data = require((ServerStorage :: any).Tools.Prototypes.BoardLookData:Clone())

local B = {}

B.FOLDER = "PROTOTYPE_BoardLook (not in the game)"
-- Uploaded from Jakub's Studio (prototypes/board-look/out).
B.SEA_PAINT = "rbxassetid://106572938970629"
B.WAVES_A = "rbxassetid://102329147287583"
B.WAVES_B = "rbxassetid://125490980951009"
B.WATER = Color3.fromRGB(22, 48, 58) -- the plain water past the painted board (the paint fades into it)
B.WATER_DROP = 0.3 -- the real water sinks this much while the prototype is up, so the paint sits clear above it

local WHALE = Color3.fromRGB(62, 70, 80)
local WHALE_BELLY = Color3.fromRGB(88, 96, 104)
local WET_WOOD = Color3.fromRGB(52, 41, 32)
local ROCK = Color3.fromRGB(92, 94, 94)

local function part(props: { [string]: any }, parent: Instance): BasePart
	local className = props.ClassName or "Part"
	local p = Instance.new(className) :: BasePart
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	for k, v in props do
		if k ~= "ClassName" then
			(p :: any)[k] = v
		end
	end
	p.Parent = parent
	return p
end

local function waterPart(): BasePart?
	local bay = Workspace:FindFirstChild("Bay")
	local sea = bay and bay:FindFirstChild("Sea")
	return sea and sea:FindFirstChild("Water") :: BasePart?
end

-- The moving waves: two seamless textures on a face, scrolled the opposite ways by the Animate script.
local function waves(on: BasePart, z: number)
	for i, spec in { { B.WAVES_A, 64, 0.8 }, { B.WAVES_B, 32, 0.55 } } do -- faint: tuned in a playtest
		local t = Instance.new("Texture")
		t.Name = if i == 1 then "WavesA" else "WavesB"
		t.Face = Enum.NormalId.Top
		t.Texture = spec[1] :: string
		t.StudsPerTileU = spec[2] :: number
		t.StudsPerTileV = spec[2] :: number
		t.Transparency = spec[3] :: number
		t.ZIndex = z + i
		t.Parent = on
	end
end

-- A sperm whale of plain parts (it reads from the game's high camera): the big square head, a tapering body, the
-- tail stock and flat flukes, a low hump on its back, and a spout of spray at the front of its head. Its pivot is
-- the middle of the body; it faces -Z.
local function whale(parent: Instance, name: string): Model
	local m = Instance.new("Model")
	m.Name = name
	local root = part({ Name = "Root", Size = Vector3.new(1, 1, 1), Transparency = 1 }, m)
	-- every piece a smooth stretched sphere (a SpecialMesh fills the part's box), so the back that shows is a whale's
	local function piece(n: string, size: Vector3, at: CFrame, color: Color3?)
		local p = part({ Name = n, Size = size, Color = color or WHALE, Material = Enum.Material.SmoothPlastic, CFrame = at }, m)
		local mesh = Instance.new("SpecialMesh")
		mesh.MeshType = Enum.MeshType.Sphere
		mesh.Parent = p
	end
	piece("Body", Vector3.new(6.0, 5.0, 20), CFrame.new(0, 0, 1))
	piece("Head", Vector3.new(5.8, 5.4, 11), CFrame.new(0, 0.4, -7.5)) -- the big blunt head
	piece("Brow", Vector3.new(5.0, 4.0, 4), CFrame.new(0, 0.7, -12.2))
	piece("Jaw", Vector3.new(2.0, 1.4, 9), CFrame.new(0, -2.3, -8.0), WHALE_BELLY)
	piece("Hump", Vector3.new(1.8, 1.6, 3.4), CFrame.new(0, 2.3, 4.0))
	piece("Stock", Vector3.new(2.8, 2.4, 9), CFrame.new(0, -0.2, 11.0))
	piece("FlukeL", Vector3.new(4.6, 0.5, 2.6), CFrame.new(-2.2, -0.3, 15.4) * CFrame.Angles(0, math.rad(-22), 0))
	piece("FlukeR", Vector3.new(4.6, 0.5, 2.6), CFrame.new(2.2, -0.3, 15.4) * CFrame.Angles(0, math.rad(22), 0))
	piece("FinL", Vector3.new(2.8, 0.4, 1.4), CFrame.new(-3.1, -1.5, -2.5) * CFrame.Angles(0, math.rad(-25), math.rad(-20)))
	piece("FinR", Vector3.new(2.8, 0.4, 1.4), CFrame.new(3.1, -1.5, -2.5) * CFrame.Angles(0, math.rad(25), math.rad(20)))
	local blow = Instance.new("Attachment")
	blow.Name = "Blow"
	blow.Position = Vector3.new(-0.8, 2.9, -12.2)
	blow.Parent = root
	local spray = Instance.new("ParticleEmitter")
	spray.Name = "Spout"
	spray.Rate = 0 -- the Animate script puffs it (Emit)
	spray.Speed = NumberRange.new(16, 22)
	spray.SpreadAngle = Vector2.new(10, 10)
	spray.Lifetime = NumberRange.new(1.4, 2.2)
	spray.Acceleration = Vector3.new(0, -6, 0)
	spray.Drag = 1.2
	spray.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1.2), NumberSequenceKeypoint.new(1, 6) })
	spray.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.25), NumberSequenceKeypoint.new(1, 1) })
	spray.Color = ColorSequence.new(Color3.fromRGB(235, 240, 242))
	spray.LightEmission = 0.2
	spray.Parent = blow
	m.PrimaryPart = root
	m.Parent = parent
	return m
end

-- A small fishing boat (no sail, so nobody takes it for a captain's ship): a red or green hull, a white wheelhouse.
local function boat(parent: Instance, name: string, hull: Color3): Model
	local m = Instance.new("Model")
	m.Name = name
	local root = part({ Name = "Root", Size = Vector3.new(3.2, 1.4, 6), Color = hull, Material = Enum.Material.Wood }, m)
	part({ ClassName = "WedgePart", Name = "Bow", Size = Vector3.new(3.2, 1.4, 2.4), Color = hull, Material = Enum.Material.Wood,
		CFrame = CFrame.new(0, 0, -4.2) * CFrame.Angles(0, math.rad(180), 0) }, m)
	part({ Name = "House", Size = Vector3.new(2, 1.6, 2), Color = Color3.fromRGB(226, 220, 206), Material = Enum.Material.Wood,
		CFrame = CFrame.new(0, 1.5, 1.2) }, m)
	part({ Name = "Roof", Size = Vector3.new(2.3, 0.2, 2.3), Color = Color3.fromRGB(60, 60, 64), CFrame = CFrame.new(0, 2.4, 1.2) }, m)
	part({ Name = "Pole", Size = Vector3.new(0.2, 3.2, 0.2), Color = Color3.fromRGB(60, 48, 38), CFrame = CFrame.new(0, 2.2, -1.6) }, m)
	m.PrimaryPart = root
	m.Parent = parent
	return m
end

local function buoy(parent: Instance, name: string, at: Vector3): Model
	local m = Instance.new("Model")
	m.Name = name
	local root = part({ Name = "Root", Size = Vector3.new(2.2, 1.2, 1.2), Color = Color3.fromRGB(176, 52, 44), Shape = Enum.PartType.Cylinder,
		CFrame = CFrame.new(at) * CFrame.Angles(0, 0, math.rad(90)) }, m)
	part({ Name = "Band", Size = Vector3.new(0.5, 1.25, 1.25), Color = Color3.fromRGB(232, 228, 220), Shape = Enum.PartType.Cylinder,
		CFrame = CFrame.new(at + Vector3.new(0, 0.5, 0)) * CFrame.Angles(0, 0, math.rad(90)) }, m)
	part({ Name = "Top", Size = Vector3.new(0.6, 0.6, 0.6), Color = Color3.fromRGB(176, 52, 44), Shape = Enum.PartType.Ball,
		CFrame = CFrame.new(at + Vector3.new(0, 1.3, 0)) }, m)
	m.PrimaryPart = root :: BasePart
	m.Parent = parent
	return m
end

-- What moves in Run mode. A plain script source, so it runs from the prototype folder without Rojo.
local ANIMATE = [[
local RunService = game:GetService("RunService")
local folder = script.Parent
local t0 = os.clock()
local whales = {}
for _, w in folder.Whales:GetChildren() do table.insert(whales, w) end
local spots = {}
for _, s in folder.WhaleSpots:GetChildren() do table.insert(spots, s.Value) end
-- each whale: surface, swim and spout, dive with its tail up, stay under, come up somewhere else
for i, w in whales do
	task.spawn(function()
		local spout = w.Root.Blow.Spout
		local k = i
		task.wait((i - 1) * 7)
		while w.Parent do
			local at = spots[k % #spots + 1]
			k += 2
			local heading = math.random() * math.pi * 2
			local dir = Vector3.new(math.sin(heading), 0, math.cos(heading))
			local function pose(pos, pitch)
				w:PivotTo(CFrame.lookAt(pos, pos - dir) * CFrame.Angles(math.rad(pitch), 0, 0))
			end
			local pos = at - Vector3.new(0, 9, 0)
			for t = 0, 1, 1 / 90 do pose(at + Vector3.new(0, -9 + 7.1 * t, 0), 0) task.wait() end
			pos = at - Vector3.new(0, 1.9, 0)
			for step = 1, 14 * 30 do
				pos -= dir * (3.5 / 30)
				pose(pos + Vector3.new(0, math.sin(step / 30 * 1.3) * 0.15, 0), 0)
				if step % 150 == 30 then spout:Emit(28) end
				task.wait(1 / 30)
			end
			for t = 0, 1, 1 / 75 do pos -= dir * 0.05 pose(pos - Vector3.new(0, 1.5 * t, 0), -38 * t) task.wait() end
			for t = 0, 1, 1 / 90 do pos -= dir * 0.08 pose(pos - Vector3.new(0, 1.5 + 12 * t, 0), -38 - 20 * t) task.wait() end
			pose(Vector3.new(0, -60, 0), 0)
			task.wait(6 + math.random() * 8)
		end
	end)
end
local boats = folder.Boats:GetChildren()
local buoys = folder.Buoys:GetChildren()
local buoyHome = {}
for _, b in buoys do buoyHome[b] = b:GetPivot() end
local textures = {}
for _, d in folder:GetDescendants() do if d:IsA("Texture") then table.insert(textures, d) end end
RunService.Heartbeat:Connect(function()
	local t = os.clock() - t0
	for _, tex in textures do
		if tex.Name == "WavesA" then tex.OffsetStudsU = t * 1.6 tex.OffsetStudsV = t * 0.7
		else tex.OffsetStudsU = -t * 2.6 tex.OffsetStudsV = t * 1.1 end
	end
	for i, b in boats do
		local r, a = 410 + i * 14, t * 0.004 * (i % 2 == 0 and 1 or -1) + i * 2.1
		local p = Vector3.new(math.sin(a) * r, 0.5 + math.sin(t * 1.4 + i) * 0.12, math.cos(a) * r)
		local ahead = Vector3.new(math.cos(a), 0, -math.sin(a)) * (i % 2 == 0 and 1 or -1)
		b:PivotTo(CFrame.lookAt(p, p - ahead) * CFrame.Angles(math.sin(t * 1.1 + i) * 0.04, 0, math.sin(t * 0.9 + i) * 0.05))
	end
	for i, b in buoys do
		b:PivotTo(buoyHome[b] * CFrame.new(0, math.sin(t * 1.7 + i) * 0.25, 0) * CFrame.Angles(math.sin(t * 1.3 + i) * 0.08, 0, 0))
	end
end)
]]

function B.remove(): string
	local old = Workspace:FindFirstChild(B.FOLDER)
	if old then
		old:Destroy()
	end
	local water = waterPart()
	if water and water:GetAttribute("BoardLookSavedColor") ~= nil then
		water.Color = water:GetAttribute("BoardLookSavedColor") :: Color3
		water.CFrame = water:GetAttribute("BoardLookSavedCFrame") :: CFrame
		water:SetAttribute("BoardLookSavedColor", nil)
		water:SetAttribute("BoardLookSavedCFrame", nil)
	end
	return "board look removed, the water is back"
end

function B.build(): string
	B.remove()
	local water = waterPart()
	if not water then
		return "no Bay.Sea.Water: build the world first (tools/BuildWorld)"
	end
	water:SetAttribute("BoardLookSavedColor", water.Color)
	water:SetAttribute("BoardLookSavedCFrame", water.CFrame)
	water.Color = B.WATER
	water.CFrame = water.CFrame - Vector3.new(0, B.WATER_DROP, 0)
	local top = water.Position.Y + water.Size.Y / 2 + B.WATER_DROP -- the water line islands and ships sit on

	local folder = Instance.new("Folder")
	folder.Name = B.FOLDER
	-- waves over the whole sea, under the paint; the paint (and waves again, over it) on the board
	local outer = part({ Name = "Waves", Size = Vector3.new(2048, 0.05, 2048), Transparency = 1, CastShadow = false,
		CFrame = CFrame.new(0, top - 0.15 - 0.025, 0) }, folder)
	waves(outer, 0)
	local paint = part({ Name = "SeaPaint", Size = Vector3.new(1024, 0.05, 1024), Transparency = 1, CastShadow = false,
		CFrame = CFrame.new(0, top + 0.02 - 0.025, 0) }, folder)
	local decal = Instance.new("Decal")
	decal.Name = "Paint"
	decal.Face = Enum.NormalId.Top
	decal.Texture = B.SEA_PAINT
	decal.ZIndex = 1
	decal.Parent = paint
	waves(paint, 1)

	-- rocks breaking the surface where the paint has them
	local rocks = Instance.new("Folder")
	rocks.Name = "Rocks"
	local rng = Random.new(29)
	for i, r in Data.rocks do
		for k = 1, 2 do -- a smooth boulder and a smaller one leaning on it (stretched spheres, not blocks)
			local s = r.r * (if k == 1 then 1 else 0.6)
			local rock = part({ Name = `Rock{i}_{k}`, Size = Vector3.new(s * 2.0, s * 1.2 + 0.8, s * 1.6), Color = ROCK, Material = Enum.Material.Slate,
				CFrame = CFrame.new(r.x + (k - 1) * s * 0.9, top - 0.15, r.z + (k - 1) * s * 0.6)
					* CFrame.Angles(rng:NextNumber(-0.25, 0.25), rng:NextNumber(0, math.pi), rng:NextNumber(-0.25, 0.25)) }, rocks)
			local mesh = Instance.new("SpecialMesh")
			mesh.MeshType = Enum.MeshType.Sphere
			mesh.Parent = rock
		end
	end
	rocks.Parent = folder

	-- the wreck on its sandbar: a broken hull lying on its side, ribs, a snapped mast
	local wreck = Instance.new("Model")
	wreck.Name = "Wreck"
	local w = CFrame.new(Data.wreck.x, top, Data.wreck.z) * CFrame.Angles(0, math.rad(Data.wreck.yaw), 0)
	part({ Name = "Hull", Size = Vector3.new(4, 2.4, 13), Color = WET_WOOD, Material = Enum.Material.Wood,
		CFrame = w * CFrame.new(0, -0.6, 0) * CFrame.Angles(0, 0, math.rad(24)) }, wreck)
	part({ ClassName = "WedgePart", Name = "Bow", Size = Vector3.new(4, 2.4, 4), Color = WET_WOOD, Material = Enum.Material.Wood,
		CFrame = w * CFrame.new(0.4, -0.9, -8.2) * CFrame.Angles(0, math.rad(180), math.rad(24)) }, wreck)
	part({ Name = "Stern", Size = Vector3.new(3.6, 2.0, 4), Color = WET_WOOD, Material = Enum.Material.Wood,
		CFrame = w * CFrame.new(-1.4, -1.0, 9.0) * CFrame.Angles(math.rad(8), math.rad(14), math.rad(-30)) }, wreck)
	for k = 0, 3 do
		part({ Name = `Rib{k}`, Size = Vector3.new(0.35, 2.6, 0.35), Color = WET_WOOD, Material = Enum.Material.Wood,
			CFrame = w * CFrame.new(1.6, 0.6, -3 + k * 2.2) * CFrame.Angles(0, 0, math.rad(-12)) }, wreck)
	end
	part({ Name = "Mast", Size = Vector3.new(0.6, 6.5, 0.6), Color = WET_WOOD, Material = Enum.Material.Wood,
		CFrame = w * CFrame.new(-0.6, 1.4, -1.0) * CFrame.Angles(math.rad(-30), 0, math.rad(20)) }, wreck)
	wreck.Parent = folder

	-- whales: one spouting at the surface, one diving with its tail up, one under (Run mode: they take turns)
	local whales = Instance.new("Folder")
	whales.Name = "Whales"
	local spots = Instance.new("Folder")
	spots.Name = "WhaleSpots"
	for i, s in Data.whales do
		local v = Instance.new("Vector3Value")
		v.Name = `Spot{i}`
		v.Value = Vector3.new(s.x, top, s.z)
		v.Parent = spots
	end
	spots.Parent = folder
	local a, b = Data.whales[1], Data.whales[3]
	local surfacing = whale(whales, "Whale1")
	surfacing:PivotTo(CFrame.new(a.x, top - 1.9, a.z) * CFrame.Angles(0, math.rad(35), 0))
	local diving = whale(whales, "Whale2")
	diving:PivotTo(CFrame.new(b.x, top - 3.0, b.z) * CFrame.Angles(0, math.rad(-60), 0) * CFrame.Angles(math.rad(-40), 0, 0))
	local under = whale(whales, "Whale3")
	under:PivotTo(CFrame.new(0, top - 60, 0))
	whales.Parent = folder

	-- out past the harbors: fishing boats and a ring of buoys
	local boats = Instance.new("Folder")
	boats.Name = "Boats"
	for i, colour in { Color3.fromRGB(150, 50, 42), Color3.fromRGB(52, 92, 70), Color3.fromRGB(150, 50, 42) } do
		local bt = boat(boats, `Boat{i}`, colour)
		local ang = i * 2.1
		local r = 410 + i * 14
		bt:PivotTo(CFrame.new(math.sin(ang) * r, top + 0.5, math.cos(ang) * r) * CFrame.Angles(0, ang, 0))
	end
	boats.Parent = folder
	local buoys = Instance.new("Folder")
	buoys.Name = "Buoys"
	for k = 1, 6 do
		local ang = math.rad(k * 60 + 15)
		buoy(buoys, `Buoy{k}`, Vector3.new(math.sin(ang) * 372, top + 0.4, -math.cos(ang) * 372))
	end
	buoys.Parent = folder

	local animate = Instance.new("Script")
	animate.Name = "Animate"
	animate.Source = ANIMATE
	animate.Parent = folder
	folder.Parent = Workspace
	local missing = if B.SEA_PAINT == "" then " (pictures not uploaded yet: set B.SEA_PAINT, B.WAVES_A, B.WAVES_B)" else ""
	return `board look built: {#Data.rocks} rocks, a wreck, 3 whales, 3 boats, 6 buoys{missing}`
end

-- The game's camera (Match/StrategyCamera: 52 degrees down, field of view 50) on the real bay.
local function gameCamera(focus: Vector3, distance: number, fromAngle: number): CFrame
	local pitch = math.rad(52)
	local back = Vector3.new(math.sin(math.rad(fromAngle)), 0, -math.cos(math.rad(fromAngle)))
	return CFrame.lookAt(focus + Vector3.new(0, math.sin(pitch) * distance, 0) + back * math.cos(pitch) * distance, focus)
end

function B.view(which: number): string
	local camera = Workspace.CurrentCamera
	local frames = {
		gameCamera(Vector3.new(0, 0, -180), 600, 0), -- 1: a match starts for seat 1 (its home at 0, -300)
		gameCamera(Vector3.new(0, 0, -260), 300, 0), -- 2: zoomed in on seat 1's harbor
		gameCamera(Vector3.new(0, 0, 180), 600, 180), -- 3: from seat 4's side, across the bay
	}
	local frame = frames[which] or frames[1]
	camera.FieldOfView = 50
	camera.CFrame = frame
	camera.Focus = frame * CFrame.new(0, 0, -200)
	return `board look camera {which}`
end

return B
