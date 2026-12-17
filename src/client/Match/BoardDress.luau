--!strict
-- The board's sea and lines as the approved board v5 renders show them (Q23 audit, 5 Dec 2026; Studio evidence in
-- art/production/INTEGRATION-AUDIT.md). Development switches (TestBuild.devSwitches; removing one puts today's look
-- back at once, on this screen only: nothing here touches the server's parts or the rules):
--   DevSeaV2 = true    the sea: a moody blue-green instead of the dark navy, less sky mirror (the Q22 glare fix stays:
--                      the water stays Plastic), two faint seamless layers for slow colour drift and long swell, and
--                      round every island the approved shallow-water tint and shore foam (pictures computed from the
--                      island's own coast, art/production/islands/export_board_dress_glb.py).
--   DevLinesV2 = true  the 45 lanes as the approved dashes (one mesh, from 1.5 studs outside a ring to 1.5 outside the
--                      other) instead of today's solid strips that ran under the art rings. The ownership rings follow
--                      the same switch (Match/IslandArt: the approved torus, one part per island instead of 32).
-- Assets: ReplicatedStorage.Assets.BoardDress (meshes) and Match/BoardDressData (picture ids), both from one Import 3D
-- of board_dress.glb under the game's owner.
-- Q24 (owners' review of Q23):
--   DevSeaQ24 = true   with DevSeaV2: the sea becomes four opaque tiles of one grid whose colour is in its vertex
--                      colours (art/production/islands/export_board_q24_glb.py): deep blue-green with broad soft
--                      variation, lighter coastal shelves that follow each real coast and loose banks between islands.
--                      No see-through layer (the mottle Texture is not made): cheaper than Q23 and no tiling pattern.
--                      The Q23 shallow and foam pictures stay on top. The water part stays underneath (the harbor).
--   DevLanesQ24 = true with DevLinesV2: thinner dashes, three widths of the same dashes (1.3 / 0.9 / 0.55 studs)
--                      shown by camera distance, so the lanes read on a phone at full zoom and stay thin up close.
-- Assets: ReplicatedStorage.Assets.BoardQ24 (one Import 3D of board_q24.glb).
-- Q29 (owners' Q28 finding: the open sea read near-black, about rgb(5, 20, 22) on screen):
--   DevSeaQ29 = "A" | "B" | "C"  with DevSeaQ24: which sea tiles. "A" = the Q24 tiles as reviewed in Q28 (the baseline
--                      and the rollback); "B" = lighter blue-green open water and deep ocean, restrained variation; "C" =
--                      as B with richer depth, soft streaks along the wind and more sky in the water (the sunset
--                      reflection follows the camera from every seat). Same grid, same shelves and decals, still opaque,
--                      still Plastic (the seat-2 glare fix). art/production/islands/export_sea_q29_glb.py.
-- Assets: ReplicatedStorage.Assets.BoardQ29 (one Import 3D of board_q29_sea.glb).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local RunService = game:GetService("RunService")

local TestBuild = require(script.Parent.Parent.TestBuild)
local StrategyCamera = require(script.Parent.StrategyCamera)
local Data = require(script.Parent.BoardDressData)

local BoardDress = {}

-- the look, tuned in Studio Play against the approved renders (Media/q23-audit): one place to change it
BoardDress.SEA = Color3.fromRGB(20, 47, 51) -- deep water (board v5 sea: #14333a..#1b3e41 under a 48-degree sun;
-- Studio's low sun and ambient light it up, so the part colour sits darker than the render's pixels)
BoardDress.SEA_REFLECTANCE = 0.08 -- today 0.2: the sky's clouds made dark navy blotches
BoardDress.MOTTLE = { colour = Color3.fromRGB(48, 92, 92), transparency = 0.82, studs = 900 }
-- the long swell layer: off (nil). Measured in Studio Play (6 Dec, Intel HD 520): 1.2 ms render GPU for a layer that
-- had to be tuned nearly invisible, because at a visible strength it streaks at grazing angles (worst from seat 2).
-- To try it again: { colour = Color3.fromRGB(150, 182, 180), transparency = 0.94, studs = 256 }
BoardDress.SWELL = nil :: { colour: Color3, transparency: number, studs: number }?
BoardDress.SHALLOW = { colour = Color3.fromRGB(62, 116, 110), transparency = 0.45 }
BoardDress.FOAM = { colour = Color3.fromRGB(208, 216, 214), transparency = 0.4 } -- restrained (Q23 brief)
BoardDress.LANE = { colour = Color3.fromRGB(188, 198, 200), transparency = 0.3 }

-- Q24
BoardDress.Q24 = {
	-- multiplies the vertex colours (exported x1.3): 196 shows them as made. 182 in Studio Play (6 Dec): at 196 the
	-- shelves read too turquoise under Studio's low sun
	SEA_TINT = Color3.fromRGB(182, 182, 182),
	SEA_Y = 0.03, -- the tiles' surface: over the water part (0), under the shore pictures (0.055)
	-- each tile's vertex-box centre (board_q24.json); Import 3D turned the meshes 180 degrees about Y, so they turn back
	TILES = {
		SeaQ24_1 = Vector3.new(-512, 0, 512),
		SeaQ24_2 = Vector3.new(512, 0, 512),
		SeaQ24_3 = Vector3.new(-512, 0, -512),
		SeaQ24_4 = Vector3.new(512, 0, -512),
	},
	LANES = {
		far = { colour = Color3.fromRGB(186, 194, 194), transparency = 0.35 },
		mid = { colour = Color3.fromRGB(186, 194, 194), transparency = 0.42 },
		near = { colour = Color3.fromRGB(186, 194, 194), transparency = 0.5 },
	},
	FAR_AT = 380, -- camera distance (studs): the far dashes beyond this, the near ones under NEAR_AT, mid between
	NEAR_AT = 160,
	BAND = 25, -- hysteresis, so a level doesn't flicker at the threshold
}

-- Q29: the tint (multiplies the vertex colours, 255 = as made) and how much sky the water mirrors, per variant.
-- Calibrated in Studio Play (17 Dec, all six seats): the screen is not linear in the part colour (Roblox's tone curve
-- crushes dark colours, which is why the Q24 sea read near-black), so the tint was set from two measured points to put
-- open water near the brief's #16404D and the deep ocean near #102D3A on screen.
BoardDress.Q29 = {
	B = { tint = Color3.fromRGB(162, 160, 170), reflectance = 0.08 },
	C = { tint = Color3.fromRGB(158, 156, 166), reflectance = 0.2 }, -- chosen (Q29): the sunset sky in the water
} :: { [string]: { tint: Color3, reflectance: number } }

local function q24(): Folder?
	local a = ReplicatedStorage:FindFirstChild("Assets")
	local d = a and a:FindFirstChild("BoardQ24")
	return if d and d:IsA("Folder") then d else nil
end

local function q29(): Folder?
	local a = ReplicatedStorage:FindFirstChild("Assets")
	local d = a and a:FindFirstChild("BoardQ29")
	return if d and d:IsA("Folder") then d else nil
end

-- "A" (the Q24 tiles), "B" or "C"; "B"/"C" only when their tiles were imported
function BoardDress.seaVariant(): string
	local v = Workspace:GetAttribute("DevSeaQ29")
	local d = q29()
	if (v == "B" or v == "C") and d and d:FindFirstChild(`SeaQ29{v}_4`) then
		return v
	end
	return "A"
end

local function dress(): Folder?
	local a = ReplicatedStorage:FindFirstChild("Assets")
	local d = a and a:FindFirstChild("BoardDress")
	return if d and d:IsA("Folder") then d else nil
end

function BoardDress.seaEnabled(): boolean
	return TestBuild.devSwitches() and Workspace:GetAttribute("DevSeaV2") == true and Data.mottle ~= ""
end

function BoardDress.seaQ24Enabled(): boolean
	local d = q24()
	return BoardDress.seaEnabled() and Workspace:GetAttribute("DevSeaQ24") == true and d ~= nil and d:FindFirstChild("SeaQ24_4") ~= nil
end

function BoardDress.lanesQ24Enabled(): boolean
	local d = q24()
	return BoardDress.linesEnabled() and Workspace:GetAttribute("DevLanesQ24") == true and d ~= nil
		and d:FindFirstChild("BoardLanes_far") ~= nil and d:FindFirstChild("BoardLanes_near") ~= nil
end

function BoardDress.linesEnabled(): boolean
	local d = dress()
	return TestBuild.devSwitches() and Workspace:GetAttribute("DevLinesV2") == true and d ~= nil and d:FindFirstChild("BoardLanes") ~= nil
end

-- a ring template ("Ring_home_owned" ...) for IslandArt, or nil when the lines switch is off
function BoardDress.ringTemplate(kind: string, owned: boolean): MeshPart?
	if not BoardDress.linesEnabled() then
		return nil
	end
	local m = (dress() :: Folder):FindFirstChild(`Ring_{kind}_{if owned then "owned" else "free"}`)
	return if m and m:IsA("MeshPart") then m else nil
end

local function water(): BasePart?
	local bay = Workspace:FindFirstChild("Bay")
	local sea = bay and bay:FindFirstChild("Sea")
	local w = sea and sea:FindFirstChild("Water")
	return if w and w:IsA("BasePart") then w else nil
end

local function plain(name: string, size: Vector3, cf: CFrame): Part
	local p = Instance.new("Part")
	p.Name = name
	p.Anchored = true
	p.CanCollide = false
	p.CanQuery = false
	p.CanTouch = false
	p.CastShadow = false
	p.Transparency = 1
	p.Size = size
	p.CFrame = cf
	return p
end

-- ---------------------------------------------------------------- the sea
local seaSaved: { [string]: any }? = nil
local seaFolder: Folder? = nil

local function seaOff()
	local w = water()
	if w and seaSaved then
		w.Color = seaSaved.Color
		w.Reflectance = seaSaved.Reflectance
		w.LocalTransparencyModifier = 0
		for _, t in w:GetChildren() do
			if t:IsA("Texture") and t:GetAttribute("SeaV2") then
				t:Destroy()
			end
		end
	end
	seaSaved = nil
	if seaFolder then
		seaFolder:Destroy()
		seaFolder = nil
	end
end

local function layer(w: BasePart, name: string, image: string, look: { colour: Color3, transparency: number, studs: number })
	local t = Instance.new("Texture")
	t.Name = name
	t.Face = Enum.NormalId.Top
	t.Texture = image
	t.Color3 = look.colour
	t.Transparency = look.transparency
	t.StudsPerTileU = look.studs
	t.StudsPerTileV = look.studs
	t:SetAttribute("SeaV2", true)
	t.Parent = w
end

local function decal(part: BasePart, image: string, look: { colour: Color3, transparency: number })
	local d = Instance.new("Decal")
	d.Face = Enum.NormalId.Top
	d.Texture = image
	d.Color3 = look.colour
	d.Transparency = look.transparency
	d.Parent = part
end

local function seaOn()
	local w = water()
	if not w or seaSaved then
		return
	end
	seaSaved = { Color = w.Color, Reflectance = w.Reflectance }
	w.Color = BoardDress.SEA
	w.Reflectance = BoardDress.SEA_REFLECTANCE
	local tiles = BoardDress.seaQ24Enabled()
	if not tiles then
		layer(w, "SeaMottle", Data.mottle, BoardDress.MOTTLE)
	end
	if BoardDress.SWELL then
		layer(w, "SeaSwell", Data.swell, BoardDress.SWELL)
	end
	local f = Instance.new("Folder")
	f.Name = "ClientSeaV2"
	for id, sq in Data.squares do
		local p = plain(id, Vector3.new(sq.side, 0.05, sq.side), CFrame.new(sq.x, 0.055, sq.z) * CFrame.Angles(0, sq.turn, 0))
		local sh, fo = Data.shallow[id], Data.foam[id]
		if sh then
			decal(p, sh, BoardDress.SHALLOW)
		end
		if fo then
			decal(p, fo, BoardDress.FOAM)
		end
		p.Parent = f
	end
	local variant = if tiles then BoardDress.seaVariant() else "A"
	if tiles then
		local src = if variant == "A" then q24() :: Folder else q29() :: Folder
		local look = BoardDress.Q29[variant]
		-- Studio only: DevSeaQ29Tint (a grey level, 0-255) and DevSeaQ29Refl (0-1) try other values in one Play session
		local tryTint, tryRefl = Workspace:GetAttribute("DevSeaQ29Tint"), Workspace:GetAttribute("DevSeaQ29Refl")
		if look and RunService:IsStudio() and (type(tryTint) == "number" or type(tryRefl) == "number") then
			local n = if type(tryTint) == "number" then math.clamp(tryTint, 0, 245) else nil
			look = {
				tint = if n then Color3.fromRGB(n, math.max(0, n - 2), n + 8) else look.tint,
				reflectance = if type(tryRefl) == "number" then math.clamp(tryRefl, 0, 1) else look.reflectance,
			}
		end
		for name, centre in BoardDress.Q24.TILES do
			local tileName = if variant == "A" then name else (string.gsub(name, "Q24", "Q29" .. variant))
			local m = (src:FindFirstChild(tileName) :: MeshPart):Clone()
			m.Name = name
			m.Anchored = true
			m.CanCollide = false
			m.CanQuery = false
			m.CanTouch = false
			m.CastShadow = false
			m.Material = Enum.Material.Plastic -- as the water part: no white sun sheen at seat 2 (Q22 proposal D)
			m.Reflectance = if look then look.reflectance else BoardDress.SEA_REFLECTANCE
			m.Color = if look then look.tint else BoardDress.Q24.SEA_TINT
			m.CFrame = CFrame.new(centre.X, BoardDress.Q24.SEA_Y, centre.Z) * CFrame.Angles(0, math.pi, 0)
			m.Parent = f
		end
	end
	-- the four tiles cover the whole 2048-stud water part, so it is not drawn under them (Studio Play, 6 Dec: drawn
	-- twice it cost about 0.5 ms render GPU). Collision and the harbor are untouched (a client-only draw setting).
	if tiles then
		w.LocalTransparencyModifier = 1
	end
	f:SetAttribute("Q24", tiles)
	f:SetAttribute("Q29", variant)
	f.Parent = Workspace
	seaFolder = f
end

-- ---------------------------------------------------------------- the lanes
local lanes: BasePart? = nil
local hiddenStrips: { BasePart } = {}
local q24Lanes: { [string]: BasePart } = {}
local laneLevel: string? = nil
local laneConn: RBXScriptConnection? = nil

-- which lane width for this camera distance (with a dead band round each threshold)
function BoardDress.laneLevel(current: string?, d: number): string
	local Q = BoardDress.Q24
	local want = if d >= Q.FAR_AT then "far" elseif d < Q.NEAR_AT then "near" else "mid"
	if current == nil or current == want then
		return want
	end
	if current == "far" and d > Q.FAR_AT - Q.BAND then
		return "far"
	end
	if current == "near" and d < Q.NEAR_AT + Q.BAND then
		return "near"
	end
	if current == "mid" and d < Q.FAR_AT + Q.BAND and d >= Q.NEAR_AT - Q.BAND then
		return "mid"
	end
	return want
end

-- Q26: below CLOSE_FADE.from studs of zoom the near lanes fade, down to CLOSE_FADE.keep of their opacity at
-- CLOSE_FADE.to (the closest zoom), so the dashes do not cut across a miniature harbor. Only with DevIslandLod0.
BoardDress.CLOSE_FADE = { from = 100, to = 30, keep = 0.35 }

function BoardDress.closeOpacity(d: number): number
	local f = BoardDress.CLOSE_FADE
	local t = math.clamp((d - f.to) / (f.from - f.to), 0, 1)
	return f.keep + (1 - f.keep) * t * t * (3 - 2 * t)
end

local function showLaneLevel(level: string)
	if level == laneLevel then
		return
	end
	laneLevel = level
	for name, m in q24Lanes do
		m.Transparency = if name == level then BoardDress.Q24.LANES[name].transparency else 1
	end
end

local function linesOff()
	if lanes and not lanes:GetAttribute("Q24") then
		lanes:Destroy()
	end
	lanes = nil
	for _, m in q24Lanes do
		m:Destroy()
	end
	table.clear(q24Lanes)
	laneLevel = nil
	if laneConn then
		laneConn:Disconnect()
		laneConn = nil
	end
	for _, p in hiddenStrips do
		if p.Parent then
			p.LocalTransparencyModifier = 0
		end
	end
	table.clear(hiddenStrips)
end

local function linesOn()
	if lanes then
		return
	end
	if BoardDress.lanesQ24Enabled() then
		local src = q24() :: Folder
		for _, level in { "far", "mid", "near" } do
			local t = src:FindFirstChild("BoardLanes_" .. level)
			if t and t:IsA("MeshPart") then
				local m = t:Clone()
				m.Name = "BoardLanes_" .. level
				m.Anchored = true
				m.CanCollide = false
				m.CanQuery = false
				m.CanTouch = false
				m.CastShadow = false
				m.Material = Enum.Material.SmoothPlastic
				m.Color = BoardDress.Q24.LANES[level].colour
				m.Transparency = 1
				m.CFrame = CFrame.new(0, 0.16, 0) * CFrame.Angles(0, math.pi, 0) -- as the Q23 lanes (Import 3D turn)
				m:SetAttribute("Q24", true)
				m.Parent = Workspace
				q24Lanes[level] = m
			end
		end
		local acc = 1
		laneConn = RunService.Heartbeat:Connect(function(dt)
			acc += dt
			if acc < 0.2 then
				return
			end
			acc = 0
			local d = if StrategyCamera.isActive() then StrategyCamera.distance() else 600
			showLaneLevel(BoardDress.laneLevel(laneLevel, d))
			local near = q24Lanes.near
			if near and laneLevel == "near" then
				local fade = TestBuild.devSwitches() and Workspace:GetAttribute("DevIslandLod0") == true
				local o = if fade then BoardDress.closeOpacity(d) else 1
				near.Transparency = 1 - (1 - BoardDress.Q24.LANES.near.transparency) * o
			end
		end)
		showLaneLevel("far")
		lanes = q24Lanes.far
	else
		local d = dress() :: Folder
		local m = (d:FindFirstChild("BoardLanes") :: MeshPart):Clone()
		m.Anchored = true
		m.CanCollide = false
		m.CanQuery = false
		m.CanTouch = false
		m.CastShadow = false
		m.Material = Enum.Material.SmoothPlastic
		m.Color = BoardDress.LANE.colour
		m.Transparency = BoardDress.LANE.transparency
		-- the mesh is centred on the bay; just over the shore pictures (top 0.08). Import 3D turns every model 180 degrees
		-- about Y, so it is turned back (without it the three centre islands' lanes land mirrored; checked in Studio)
		m.CFrame = CFrame.new(0, 0.16, 0) * CFrame.Angles(0, math.pi, 0)
		m.Parent = Workspace
		lanes = m
	end
	local bay = Workspace:FindFirstChild("Bay")
	local old = bay and bay:FindFirstChild("Lanes")
	if old then
		for _, p in old:GetDescendants() do
			if p:IsA("BasePart") then
				p.LocalTransparencyModifier = 1
				table.insert(hiddenStrips, p)
			end
		end
	end
end

local onLines: (() -> ())? = nil

local function apply()
	if seaFolder and (seaFolder:GetAttribute("Q24") ~= BoardDress.seaQ24Enabled()
		or (BoardDress.seaQ24Enabled() and seaFolder:GetAttribute("Q29") ~= BoardDress.seaVariant())) then
		seaOff()
	end
	if lanes and (next(q24Lanes) ~= nil) ~= BoardDress.lanesQ24Enabled() then
		linesOff()
	end
	if BoardDress.seaEnabled() then
		seaOn()
	else
		seaOff()
	end
	if BoardDress.linesEnabled() then
		linesOn()
	else
		linesOff()
	end
end

-- `linesChanged` runs after the lines switch flips (IslandArt rebuilds its rings).
function BoardDress.init(linesChanged: (() -> ())?)
	onLines = linesChanged
	Workspace:GetAttributeChangedSignal("DevSeaV2"):Connect(apply)
	Workspace:GetAttributeChangedSignal("DevSeaQ24"):Connect(apply)
	Workspace:GetAttributeChangedSignal("DevSeaQ29"):Connect(apply)
	local function retry()
		if RunService:IsStudio() then
			seaOff()
			apply()
		end
	end
	Workspace:GetAttributeChangedSignal("DevSeaQ29Tint"):Connect(retry)
	Workspace:GetAttributeChangedSignal("DevSeaQ29Refl"):Connect(retry)
	Workspace:GetAttributeChangedSignal("DevLanesQ24"):Connect(apply)
	Workspace:GetAttributeChangedSignal("DevLinesV2"):Connect(function()
		apply()
		if onLines then
			onLines()
		end
	end)
	task.defer(function()
		local bay = Workspace:WaitForChild("Bay", 60)
		if bay then
			bay:WaitForChild("Sea", 60)
			bay:WaitForChild("Lanes", 60)
		end
		local a = ReplicatedStorage:WaitForChild("Assets", 30)
		if a then
			a:WaitForChild("BoardDress", 30)
			a:WaitForChild("BoardQ24", 10)
			if Workspace:GetAttribute("DevSeaQ29") ~= nil then
				a:WaitForChild("BoardQ29", 10)
			end
		end
		apply()
	end)
end

return BoardDress
