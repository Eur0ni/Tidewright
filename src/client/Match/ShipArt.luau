--!strict
-- Which ship model the board shows. "v1" is the ship in the game today and the default. "v2" is the Blender ship
-- (prototypes/blender-ship, imported by tools/ShipV2Import into Assets.ShipsV2): a TEST, behind a developer-only
-- switch, so nothing changes for players.
--
-- The switch: ShipArt.DEFAULT ("v1"; for everyone). In Studio, the Workspace attribute DevShipArt = "v2" / "v1"
-- overrides it at any time; the board, the harbor ship (Lobby/HarborShip) and the shop preview (Ui/ShipPreview)
-- redraw at once. Optional:
--   DevShipLooks = "mix"            every captain gets a different sail and hull (to test that cosmetics never hide
--                                   whose ship it is), or "crimson,copper" = that sail and hull for everyone
--   DevShipRing  = "base" | "thin"  force the small-screen or the PC captain ring
--   DevCosmeticArt = true           the approved figureheads, stern lanterns and banners on the ship (Match/CosmeticArt;
--                                   with DevShipLooks = "mix" every seat wears different ones)
-- Undo: clear DevShipArt (or delete this file's call in BoardView.makeShip). The v1 models are not touched.
--
-- A v2 board ship is: Root (invisible, the pivot: waterline, bow at -Z), the captain ring, and ONE of two detail
-- levels, picked from how far the strategy camera is: LOD2 (3 parts) for the whole board, LOD1 when zoomed in.
-- Cosmetics only swap textures on the Sail and hull parts. The captain's pennant and ring take the seat colour and
-- are not part of any look, so a cosmetic can never change whose ship it reads as.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Seats = require(ReplicatedStorage.Shared.Config.Seats)
local Layout = require(script.Parent.Parent.Ui.Layout)
local TestBuild = require(script.Parent.Parent.TestBuild)
local CosmeticArt = require(script.Parent.CosmeticArt)

local ShipArt = {}

local HIDDEN = "AlwaysHidden" -- BoardView's fades skip parts with this attribute
local SAILS = { "plain", "crimson", "night", "striped", "gull", "charter" }
local HULLS = { "tarred", "white", "copper", "green", "blue", "ember" }
local NEAR, FAR = 225, 265 -- camera distance (studs): closer than NEAR shows LOD1, farther than FAR shows LOD2
local PITCH_SIN = math.sin(math.rad(52)) -- the strategy camera looks 52 degrees down (StrategyCamera.luau)
local SEA = Color3.fromRGB(46, 66, 80) -- tools/BuildWorld WATER

type Look = { sail: string, hull: string, parts: CosmeticArt.Wear }
type Entry = { model: Model, root: BasePart, lods: { [number]: Model }, shown: number, seat: number }
-- Phase B (DevCameraV2): the close-up ship (LOD0, 37,830 triangles) for the ships right by the camera. Key CLOSE in
-- Entry.lods (0 means "nothing shown yet"). Closer than CLOSE_IN studs from the camera it comes in, farther than
-- CLOSE_OUT it goes back; at most CLOSE_MAX ships at once (the nearest); made the first time it is needed. Never on a
-- phone or tablet (Layout.compact), like the whale's LOD0.
local CLOSE = 3
ShipArt.CLOSE_IN, ShipArt.CLOSE_OUT, ShipArt.CLOSE_MAX = 60, 80, 2
local entries: { Entry } = {}
local level = 2

local function assets(): Instance?
	local folder = ReplicatedStorage:FindFirstChild("Assets")
	return folder and folder:FindFirstChild("ShipsV2")
end

-- THE switch. "v1" = the ship in the game today, "v2" = the Blender ship. Players always get DEFAULT; change it only
-- after the owners approve the public replacement. In Studio the Workspace attribute DevShipArt ("v1" / "v2")
-- overrides it, live: boards, the harbor ship and the shop preview follow at once (ShipArt.onChanged).
ShipArt.DEFAULT = "v1"

function ShipArt.mode(): string
	if TestBuild.devSwitches() then -- Studio, or the private test copy (TestBuild)
		local dev = Workspace:GetAttribute("DevShipArt")
		if dev == "v1" or dev == "v2" then
			return dev
		end
	end
	return ShipArt.DEFAULT
end

-- Is v2 on (and are its models there)?
function ShipArt.enabled(): boolean
	if ShipArt.mode() ~= "v2" then
		return false
	end
	local folder = assets()
	return folder ~= nil and folder:FindFirstChild("ShipV2_LOD2") ~= nil and folder:FindFirstChild("ShipV2_LOD1") ~= nil
end

-- Runs fn whenever the switch (or the test's look/ring settings) changes.
function ShipArt.onChanged(fn: () -> ()): RBXScriptConnection
	return Workspace.AttributeChanged:Connect(function(name)
		if name == "DevShipArt" or name == "DevShipLooks" or name == "DevShipRing" or name == CosmeticArt.SWITCH then
			fn()
		end
	end)
end

local function look(seat: number): Look
	local dev = Workspace:GetAttribute("DevShipLooks")
	if dev == "mix" then
		local k = (math.max(seat, 1) - 1) % 6 + 1
		return { sail = SAILS[k], hull = HULLS[k], parts = CosmeticArt.wearFor(seat, true) }
	elseif type(dev) == "string" then
		local sail, hull = string.match(dev, "^(%w+),(%w+)$")
		if sail and hull then
			return { sail = sail, hull = hull, parts = {} }
		end
	end
	return { sail = "plain", hull = "tarred", parts = {} }
end

-- LOD0 and LOD1: a look is a ready-made SurfaceAppearance (from Looks_LOD0 / Looks_LOD1), cloned onto the part.
local function dress1(model: Model, wear: Look, sheet: string?)
	local folder = assets()
	local looks = folder and folder:FindFirstChild(sheet or "Looks_LOD1")
	if not looks then
		return
	end
	for part, name in { Sail = `Sail.{wear.sail}`, Hull_Planks = `Hull_Planks.{wear.hull}`, Hull_Bottom = `Hull_Bottom.{wear.hull}`, Trim = `Trim.{wear.hull}` } do
		local target = model:FindFirstChild(part)
		local source = looks:FindFirstChild(name)
		if target and source then
			local old = target:FindFirstChildWhichIsA("SurfaceAppearance")
			if old then
				old:Destroy()
			end
			source:Clone().Parent = target
		end
	end
end

-- LOD2: colour only, so a look is a texture id.
local function dress2(model: Model, wear: Look)
	local folder = assets()
	local looks = folder and folder:FindFirstChild("Looks_LOD2")
	if not looks then
		return
	end
	for part, name in { Sail = `Sail_{wear.sail}`, Body = `Body_{wear.hull}` } do
		local target = model:FindFirstChild(part)
		local id = looks:GetAttribute(name)
		if target and target:IsA("MeshPart") and type(id) == "string" then
			target.TextureID = id
		end
	end
end

-- The captain's own cloth: never part of a look.
local function captain(model: Model, colour: Color3)
	local cloth = model:FindFirstChild("Captain")
	if cloth and cloth:IsA("MeshPart") then
		local appearance = cloth:FindFirstChildWhichIsA("SurfaceAppearance")
		if appearance then
			appearance.Color = colour
		else
			cloth.Color = colour
		end
	end
end

-- The captain ring: a matte oval on the water round the hull. No collisions, ignored by taps (CanQuery off).
-- "thin" (PC): a rim only; the middle is sea-coloured. "base" (small screens): a wider rim and a see-through plate,
-- because a thin rim is under half a point wide on a phone.
local function ring(root: BasePart, colour: Color3, parent: Instance)
	local style = Workspace:GetAttribute("DevShipRing")
	local base = if style == "base" then true elseif style == "thin" then false else Layout.compact()
	local function oval(name: string, long: number, wide: number, lift: number, c: Color3, transparency: number)
		local p = Instance.new("Part")
		p.Name = name
		p.Shape = Enum.PartType.Cylinder
		p.Size = Vector3.new(0.06, wide, long)
		p.Material = Enum.Material.SmoothPlastic
		p.Color = c
		p.Transparency = transparency
		p.Anchored = true
		p.CanCollide = false
		p.CanQuery = false
		p.CanTouch = false
		p.CastShadow = false
		p.CFrame = root.CFrame * CFrame.new(0, lift, -1.2) * CFrame.Angles(0, 0, math.rad(90))
		p.Parent = parent
	end
	if base then
		oval("CaptainRing", 17.6, 8.2, 0.14, colour, 0)
		oval("CaptainRingPlate", 15.6, 6.2, 0.17, colour:Lerp(SEA, 0.55), 0)
	else
		oval("CaptainRing", 15.8, 6.6, 0.14, colour, 0)
		oval("CaptainRingPlate", 14.6, 5.4, 0.17, SEA, 0)
	end
end

local function show(entry: Entry, lod: number)
	if entry.shown == lod then
		return
	end
	-- BoardView fades a ship by setting the Transparency of the parts it can see, so the detail level coming in takes
	-- over the one going out: a ship fading into the fog never pops back fully visible when the camera zooms.
	if lod == CLOSE and entry.lods[CLOSE] == nil and entry.lods[1] == nil then
		return
	end
	local alpha = 0
	local old = entry.lods[entry.shown]
	if old then
		for _, p in old:GetDescendants() do
			if p:IsA("BasePart") and not p:GetAttribute(HIDDEN) then
				alpha = p.Transparency
				break
			end
		end
		old.Parent = nil
	end
	local new = entry.lods[lod]
	if new == nil and lod == CLOSE then
		local wear = look(entry.seat)
		local piece = ShipArt.closeUp(wear.sail, wear.hull, Seats.color(entry.seat), wear.parts)
		local near = entry.lods[1]
		if not (piece and near) then
			return
		end
		-- the same length as the board ship (the close-up is 17 studs long, the board ship smaller)
		local a, b = near:GetExtentsSize(), piece:GetExtentsSize()
		piece:ScaleTo(piece:GetScale() * (math.max(a.X, a.Z) / math.max(b.X, b.Z)))
		piece.Name = "Art0"
		entry.lods[CLOSE] = piece
		new = piece
	end
	for _, p in new:GetDescendants() do
		if p:IsA("BasePart") and not p:GetAttribute(HIDDEN) then
			p.Transparency = alpha
		end
	end
	new:PivotTo(entry.root.CFrame)
	new.Parent = entry.model
	entry.shown = lod
end

-- A v2 board ship for this seat, or nil when the test is off (the caller then builds the v1 ship).
function ShipArt.make(seat: number): Model?
	if not ShipArt.enabled() then
		return nil
	end
	local folder = assets() :: Instance
	local colour = Seats.color(seat)
	local wear = look(seat)
	local model = Instance.new("Model")
	local root = Instance.new("Part")
	root.Name = "Root"
	root.Size = Vector3.one
	root.Transparency = 1
	root.Anchored = true
	root.CanCollide = false
	root.CanQuery = false
	root.CanTouch = false
	root:SetAttribute(HIDDEN, true)
	root.Parent = model
	local lods: { [number]: Model } = {}
	for lod, name in { [1] = "ShipV2_LOD1", [2] = "ShipV2_LOD2" } do
		local copy = (folder:FindFirstChild(name) :: Model):Clone()
		copy.Name = `Art{lod}`
		local inner = copy:FindFirstChild("Root")
		if inner and inner:IsA("BasePart") then
			inner:SetAttribute(HIDDEN, true)
		end
		if lod == 1 then
			dress1(copy, wear)
		else
			dress2(copy, wear)
		end
		captain(copy, colour)
		CosmeticArt.dress(copy, lod, wear.parts)
		lods[lod] = copy
	end
	ring(root, colour, model)
	local entry: Entry = { model = model, root = root, lods = lods, shown = 0, seat = seat }
	show(entry, level)
	table.insert(entries, entry)
	model.AncestryChanged:Connect(function(_, parent)
		if parent == nil then
			local at = table.find(entries, entry)
			if at then
				table.remove(entries, at)
			end
			for _, spare in entry.lods do
				spare:Destroy()
			end
		end
	end)
	return model
end

-- The close-up ship (LOD0, 37,830 triangles) for the harbor and the shop preview: upright, its Root at the
-- waterline, bow at -Z, 17 studs long (scale it with Model:ScaleTo). sail / hull are look ids ("crimson",
-- "copper"); nil = the free ones every ship has. The captain cloth takes `colour`. parts: the figurehead, lantern and
-- banner (Match/CosmeticArt, only with DevCosmeticArt; nil = the free ones). nil when v2 is off.
function ShipArt.closeUp(sail: string?, hull: string?, colour: Color3, parts: CosmeticArt.Wear?): Model?
	if not ShipArt.enabled() then
		return nil
	end
	local source = (assets() :: Instance):FindFirstChild("ShipV2_LOD0")
	if not (source and source:IsA("Model")) then
		return nil
	end
	local model = source:Clone()
	local inner = model:FindFirstChild("Root")
	if inner and inner:IsA("BasePart") then
		inner:SetAttribute(HIDDEN, true)
	end
	dress1(model, { sail = sail or "plain", hull = hull or "tarred", parts = {} }, "Looks_LOD0")
	captain(model, colour)
	CosmeticArt.dress(model, 0, parts)
	return model
end

-- The light ship (LOD2, 2,187 triangles, 3 parts) with the same look, for anything seen from far away (the harbor
-- ship while a match camera looks across the bay). Same frame and size as closeUp. nil when v2 is off.
function ShipArt.farPiece(sail: string?, hull: string?, colour: Color3, parts: CosmeticArt.Wear?): Model?
	if not ShipArt.enabled() then
		return nil
	end
	local model = ((assets() :: Instance):FindFirstChild("ShipV2_LOD2") :: Model):Clone()
	local inner = model:FindFirstChild("Root")
	if inner and inner:IsA("BasePart") then
		inner:SetAttribute(HIDDEN, true)
	end
	dress2(model, { sail = sail or "plain", hull = hull or "tarred", parts = {} })
	captain(model, colour)
	CosmeticArt.dress(model, 2, parts)
	return model
end

-- The look a seat's ship wears on the board (the server has no equipped cosmetics yet: the free ones, or the
-- Studio test's DevShipLooks).
function ShipArt.lookFor(seat: number): (string, string)
	local wear = look(seat)
	return wear.sail, wear.hull
end

-- One check for all ships: the strategy camera's distance decides the detail level (with a dead band).
RunService.Heartbeat:Connect(function()
	if #entries == 0 then
		return
	end
	local camera = Workspace.CurrentCamera
	local distance = camera.CFrame.Position.Y / PITCH_SIN
	local want = level
	if distance < NEAR then
		want = 1
	elseif distance > FAR then
		want = 2
	end
	if want ~= level then
		level = want
	end
	-- the close transition: the nearest ships within CLOSE_IN (kept until CLOSE_OUT), at most CLOSE_MAX
	local close: { [Entry]: boolean } = {}
	if TestBuild.devSwitches() and Workspace:GetAttribute("DevCameraV2") == true and not Layout.compact() then
		local eye = camera.CFrame.Position
		local near: { { e: Entry, d: number } } = {}
		for _, entry in entries do
			if entry.model.Parent then
				local d = (entry.root.Position - eye).Magnitude
				if d < (if entry.shown == CLOSE then ShipArt.CLOSE_OUT else ShipArt.CLOSE_IN) then
					table.insert(near, { e = entry, d = d })
				end
			end
		end
		table.sort(near, function(x, y)
			return x.d < y.d
		end)
		for i = 1, math.min(#near, ShipArt.CLOSE_MAX) do
			close[near[i].e] = true
		end
	end
	for _, entry in entries do
		local want = if close[entry] then CLOSE else level
		if entry.shown ~= want and entry.model.Parent then
			show(entry, want)
		end
	end
end)

-- how many board ships show the close-up model now (tests and the probe)
function ShipArt.closeCount(): number
	local n = 0
	for _, entry in entries do
		if entry.shown == CLOSE then
			n += 1
		end
	end
	return n
end

return ShipArt
