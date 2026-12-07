--!strict
-- HarborLife (Q27 living world, Phase 5): the close-up harbors breathe. Client only and decorative.
-- - thin chimney smoke on the "Chimney" attachments whose Smoke attribute is true (tools/IslandCloseup puts them on the
--   buildings of every close-up island), drifting with the wind;
-- - the lighthouse lamp: a soft warm glow and a slow turning light on the "Lamp" attachment;
-- - one little boat per close-up island (a rowing dinghy with its rower pulling synced oars, a rigged sailing skiff
--   with a helmsman at homes and great ports: Q28 DinghyV2 / SkiffV2), going slowly to
--   and fro just off the island's quiet side (AmbientPlan.quietSide: away from every lane, so never among the ships).
--   No collision, no queries; its timing comes from the server clock, so every client sees it in the same place.
-- Only the one or two close-up copies on screen are touched (IslandArt makes and destroys them; the effects live
-- inside the copy, so they go with it). A scan twice a second finds new copies; per frame only the lamps turn.
-- - Q28: the cove windmills' sails turn (the close-up export makes them a part of their own, "<ID>C_Sails", centred
--   on the hub; they turn about their thinnest axis), slowly and steadily, all clients together.
-- No gameplay effect, nothing replicated.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local AmbientPlan = require(script.Parent.AmbientPlan)
local Map = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("Map") :: any)

local HarborLife = {}

local SMOKE = "rbxasset://textures/particles/smoke_main.dds" -- Roblox's own smoke picture
HarborLife.SCAN = 0.5 -- seconds between looks for new close-up copies
HarborLife.LAMP_SPEED = 32 -- degrees a second the lighthouse light turns

-- what this module put into each close-up copy (weak keys: a copy IslandArt drops is forgotten with everything in it)
local madeOf: { [Instance]: { Instance } } = setmetatable({}, { __mode = "k" }) :: any
local smokesOf: { [Instance]: number } = setmetatable({}, { __mode = "k" }) :: any
local current: { Instance } = {} -- the list of the copy being decorated
-- Q28: decorating a fresh copy (smoke, lamp, boat) is queued and done a little each frame: all at once it cost a
-- 32 ms frame when the camera jumped between islands
local work: { () -> () } = {}
HarborLife.WORK_MS = 0.8
local decorated: { [Instance]: { Attachment } } = setmetatable({}, { __mode = "k" }) :: any
local lamps: { Attachment } = {}
local scanAt = 0
local smokeOn = 0
-- Q28 rowing (DinghyV2): the oars turn about their oarlocks and the rower leans with the stroke
type Oar = { part: BasePart, lock: Vector3, rel: CFrame, side: number }
type Rowing = { oars: { Oar }, rower: BasePart?, rowerRel: CFrame, hip: Vector3 }
type Boat = { model: Model, cx: number, cz: number, r: number, mid: number, span: number, period: number, seed: number,
	sail: boolean, row: Rowing? }
local boats: { Boat } = {}
local boatNote = "-" -- why the last boat was or was not added (the Studio probe reports it)
local boatOf: { [Instance]: Boat } = setmetatable({}, { __mode = "k" }) :: any
HarborLife.BOAT_Y = 0 -- the boat models pivot on their waterline (assets/Life.rbxm)
HarborLife.STROKE = { period = 2.8, drive = 0.42, sweep = math.rad(24), lift = math.rad(9), lean = math.rad(11) }
HarborLife.BOAT_OUT = 1.08 -- how far out from the island's middle, as a share of its land radius
HarborLife.SAIL_SPEED = 0.42 -- radians a second (a working mill in a steady breeze: one turn in ~15 s)
type Spinner = { part: BasePart, base: CFrame, axis: Vector3 }
local spinnersOf: { [Instance]: { Spinner } } = setmetatable({}, { __mode = "k" }) :: any
local spinners: { Spinner } = {}

local function wind(): Vector3
	local w = Workspace.GlobalWind
	local flat = Vector3.new(w.X, 0, w.Z)
	return if flat.Magnitude > 0.1 then flat.Unit else Vector3.new(0.9, 0, 0.45).Unit
end

local function smoke(at: Attachment, quality: number)
	local e = Instance.new("ParticleEmitter")
	e.Name = "HarborSmoke"
	e.Texture = SMOKE
	e.Color = ColorSequence.new(Color3.fromRGB(206, 203, 198), Color3.fromRGB(170, 172, 176))
	e.LightInfluence = 0.55 -- light grey that still darkens at dusk (fully lit smoke vanished against the sea)
	e.LightEmission = 0
	e.Rate = 3 * quality
	e.Lifetime = NumberRange.new(4, 6.5)
	e.Speed = NumberRange.new(0.25, 0.4)
	e.SpreadAngle = Vector2.new(8, 8)
	e.EmissionDirection = Enum.NormalId.Top
	e.Acceleration = wind() * 0.09 + Vector3.new(0, 0.02, 0)
	e.Drag = 0.4
	e.Rotation = NumberRange.new(0, 360)
	e.RotSpeed = NumberRange.new(-12, 12)
	e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.1), NumberSequenceKeypoint.new(1, 0.85) })
	e.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.45),
		NumberSequenceKeypoint.new(0.55, 0.72),
		NumberSequenceKeypoint.new(1, 1),
	})
	e.Parent = at
	table.insert(current, e)
end

local function lamp(at: Attachment)
	local glow = Instance.new("PointLight")
	glow.Name = "HarborLampGlow"
	glow.Color = Color3.fromRGB(255, 196, 120)
	glow.Brightness = 0.7
	glow.Range = 3.5
	glow.Shadows = false
	glow.Parent = at
	local beam = Instance.new("SpotLight")
	beam.Name = "HarborLampBeam"
	beam.Color = Color3.fromRGB(255, 214, 160)
	beam.Brightness = 1.1
	beam.Range = 16
	beam.Angle = 22
	beam.Face = Enum.NormalId.Front
	beam.Shadows = false
	beam.Parent = at
	table.insert(current, glow)
	table.insert(current, beam)
end

local function decorate(lod0: Instance, quality: number): { Attachment }
	local found = {}
	current = {}
	madeOf[lod0] = current
	local n = 0
	for _, d in lod0:GetDescendants() do
		if d:IsA("Attachment") then
			if d.Name == "Chimney" and d:GetAttribute("Smoke") == true and not d:FindFirstChild("HarborSmoke") then
				local list = current
				table.insert(work, function()
					if d.Parent then
						current = list
						smoke(d, quality)
					end
				end)
				n += 1
			elseif d.Name == "Lamp" then
				if not d:FindFirstChild("HarborLampBeam") then
					local list = current
					table.insert(work, function()
						if d.Parent then
							current = list
							lamp(d)
						end
					end)
				end
				table.insert(found, d)
			end
		end
	end
	smokesOf[lod0] = n
	local sp: { Spinner } = {}
	for _, d in lod0:GetDescendants() do
		if d:IsA("BasePart") and string.match(d.Name, "C_Sails$") then
			local s = d.Size
			local axis = if s.X <= s.Y and s.X <= s.Z then Vector3.xAxis elseif s.Y <= s.Z then Vector3.yAxis else Vector3.zAxis
			table.insert(sp, { part = d, base = d.CFrame, axis = axis })
		end
	end
	spinnersOf[lod0] = sp
	return found
end

local where: { [string]: { x: number, z: number } } = {}
for _, isl in Map.ISLANDS do
	where[isl.id] = { x = isl.x, z = isl.z }
end

-- one boat for a close-up copy (island id from the copy's parent name), if the boat models are imported
local function addBoat(lod0: Instance, id: string)
	local life = ReplicatedStorage:FindFirstChild("Assets")
	life = life and life:FindFirstChild("Life")
	local sail = string.match(id, "^[HG]") ~= nil
	-- Q28: the planked boats with a crew (DinghyV2, SkiffV2), else the Q27 ones
	local t = life and (life:FindFirstChild(if sail then "SkiffV2" else "DinghyV2") or life:FindFirstChild(if sail then "Skiff" else "Dinghy"))
	local isl = where[id]
	if not (t and isl) then
		boatNote = if isl then "no-model" else "no-island:" .. id
		return
	end
	local land = Workspace:FindFirstChild("Bay")
	land = land and land:FindFirstChild("Islands")
	land = land and land:FindFirstChild(id)
	local r = 8
	if land and land:IsA("Model") then
		local _, size = land:GetBoundingBox()
		r = math.clamp(math.max(size.X, size.Z) / 2, 5, 16)
	end
	local mid, gap = AmbientPlan.quietSide(id, where, Map.LANES)
	local m = (t :: Model):Clone()
	for _, p in m:GetDescendants() do
		if p:IsA("BasePart") then
			p.Anchored = true
			p.CanCollide = false
			p.CanQuery = false
			p.CanTouch = false
		end
	end
	m.Name = "HarborBoat"
	local row: Rowing? = nil
	local hull = m:FindFirstChild("Hull")
	if hull and hull:IsA("BasePart") and m:FindFirstChild("OarR") then
		local piv = m:GetPivot()
		local oars: { Oar } = {}
		for _, nm in { "R", "L" } do
			local oar = m:FindFirstChild("Oar" .. nm)
			local lock = hull:FindFirstChild("Lock" .. nm)
			if oar and oar:IsA("BasePart") and lock and lock:IsA("Attachment") then
				local lp = piv:PointToObjectSpace(lock.WorldPosition)
				table.insert(oars, { part = oar, lock = lp, rel = piv:ToObjectSpace(oar.CFrame), side = if lp.X >= 0 then 1 else -1 })
			end
		end
		local rower = m:FindFirstChild("Rower")
		local rp = if rower and rower:IsA("BasePart") then rower else nil
		local rrel = if rp then piv:ToObjectSpace(rp.CFrame) else CFrame.new()
		row = { oars = oars, rower = rp, rowerRel = rrel,
			hip = if rp then rrel.Position - Vector3.new(0, rp.Size.Y * 0.3, 0) else Vector3.zero }
	end
	local seed = (string.byte(id, 1) * 7 + string.byte(id, 2)) % 23
	local b: Boat = { model = m, cx = isl.x, cz = isl.z, r = r * HarborLife.BOAT_OUT, mid = mid,
		span = math.min(gap * 0.28, math.rad(40)), period = 70 + seed * 2, seed = seed, sail = sail, row = row }
	m.Parent = lod0
	table.insert(madeOf[lod0] or {}, m)
	boatOf[lod0] = b
	boatNote = "ok:" .. id
end

local function moveBoat(b: Boat, now: number)
	-- to and fro along a short arc: eased at the ends, where the boat turns round
	local ph = ((now + b.seed * 9) / b.period) % 1
	local s = math.sin(ph * 2 * math.pi) -- -1 .. 1 along the arc
	local dir = if math.cos(ph * 2 * math.pi) >= 0 then 1 else -1
	local a = b.mid + s * b.span
	local wob = 0.06 * math.sin(now * 0.7 + b.seed)
	local x = b.cx + math.sin(a) * (b.r + wob)
	local z = b.cz + math.cos(a) * (b.r + wob)
	local tangent = Vector3.new(math.cos(a), 0, -math.sin(a)) * dir
	local pos = Vector3.new(x, HarborLife.BOAT_Y + 0.015 * math.sin(now * 1.9 + b.seed), z)
	local roll = math.rad(if b.sail then 6 else 2) * math.sin(now * 1.3 + b.seed)
	local cf = CFrame.lookAt(pos, pos + tangent) * CFrame.Angles(math.rad(1.5) * math.sin(now * 1.1), 0, roll)
	b.model:PivotTo(cf)
	local row = b.row
	if row then
		-- the stroke: the drive (blades in, swept aft, the rower leaning back toward the bow), then the recovery
		-- (blades lifted clear and carried forward, the rower reaching toward the stern); eased, no snapping
		local S = HarborLife.STROKE
		local k = ((now + b.seed * 0.37) / S.period) % 1
		local sweep, lift, lean
		if k < S.drive then
			local q = k / S.drive
			local e = 0.5 - 0.5 * math.cos(q * math.pi)
			sweep = S.sweep * (1 - 2 * e)
			lift = -math.rad(2) * math.sin(q * math.pi)
			lean = S.lean * (1 - 2 * e)
		else
			local q = (k - S.drive) / (1 - S.drive)
			local e = 0.5 - 0.5 * math.cos(q * math.pi)
			sweep = S.sweep * (2 * e - 1)
			lift = S.lift * math.sin(q * math.pi) ^ 0.6
			lean = S.lean * (2 * e - 1)
		end
		for _, o in row.oars do
			local rot = CFrame.Angles(0, sweep * o.side, 0) * CFrame.Angles(0, 0, lift * o.side)
			o.part.CFrame = cf * CFrame.new(o.lock) * rot * CFrame.new(-o.lock) * o.rel
		end
		if row.rower then
			row.rower.CFrame = cf * CFrame.new(row.hip) * CFrame.Angles(lean, 0, 0) * CFrame.new(-row.hip) * row.rowerRel
		end
	end
end

-- now: server time (the lamps of every client turn together); quality: 1 PC, 0.5 phones
function HarborLife.update(now: number, quality: number)
	if now >= scanAt then
		scanAt = now + HarborLife.SCAN
		lamps = {}
		boats = {}
		spinners = {}
		smokeOn = 0
		local art = Workspace:FindFirstChild("ClientIslandArt")
		if art then
			for _, island in art:GetChildren() do
				local lod0 = island:FindFirstChild("LOD0")
				if lod0 then
					local list = decorated[lod0]
					if not list then
						list = decorate(lod0, quality)
						decorated[lod0] = list
						local name = island.Name
						table.insert(work, function()
							if not lod0.Parent then
								return
							end
							local ok, err = pcall(addBoat, lod0, name)
							if not ok then
								boatNote = "error:" .. tostring(err):sub(1, 80)
							end
						end)
					end
					smokeOn += smokesOf[lod0] or 0
					for _, a in list :: { Attachment } do
						table.insert(lamps, a)
					end
					local b = boatOf[lod0]
					if b then
						table.insert(boats, b)
					end
					for _, s in spinnersOf[lod0] or {} do
						table.insert(spinners, s)
					end
				end
			end
		end
	end
	local t0 = os.clock()
	while #work > 0 do
		local job = table.remove(work, 1) :: () -> ()
		job()
		if (os.clock() - t0) * 1000 > HarborLife.WORK_MS then
			break
		end
	end
	for _, b in boats do
		if b.model.Parent then
			moveBoat(b, now)
		end
	end
	local turn = (now * HarborLife.SAIL_SPEED) % (2 * math.pi)
	for _, s in spinners do
		if s.part.Parent then
			s.part.CFrame = s.base * CFrame.fromAxisAngle(s.axis, turn)
		end
	end
	local yaw = (now * HarborLife.LAMP_SPEED) % 360
	for _, a in lamps do
		if a.Parent then
			a.Orientation = Vector3.new(-14, yaw, 0) -- tipped down a little: the light sweeps the sea around the island
		end
	end
end

function HarborLife.stats(): { [string]: number }
	return { lamps = #lamps, smokes = smokeOn, boats = #boats, sails = #spinners, boatNote = boatNote }
end

function HarborLife.stop()
	for _, list in madeOf do
		for _, x in list do
			x:Destroy()
		end
	end
	madeOf = setmetatable({}, { __mode = "k" }) :: any
	work = {}
	smokesOf = setmetatable({}, { __mode = "k" }) :: any
	decorated = setmetatable({}, { __mode = "k" }) :: any
	lamps = {}
	boats = {}
	spinners = {}
	spinnersOf = setmetatable({}, { __mode = "k" }) :: any
	boatOf = setmetatable({}, { __mode = "k" }) :: any
	smokeOn = 0
	scanAt = 0
end

return HarborLife
