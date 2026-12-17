--!strict
-- AmbientLive (Q27 living world): the one shared runner for the decorative animals during a match. Client only:
-- nothing is sent to the server, nothing can be clicked or blocks a ship, nothing changes the rules.
--   * Encounters: dolphin pods come from AmbientPlan (match number + server clock), the same on every screen; gull
--     groups and fish schools are fixed per island, each client animates its own.
--   * One RenderStepped update for every species; species are made only near the camera and destroyed when it leaves
--     (gulls within GULL_RANGE of the camera's focus, at most MAX_COLONIES groups; fish within FISH_RANGE, at most
--     MAX_SCHOOLS; the dolphin pod whenever it swims and the camera is close enough to see it).
--   * Splashes share three particle emitters (WhaleFx textures, no new upload), phones get half.
--   * Switches (Studio / private test copy, DevBuild): DevAmbient (all), and DevDolphins / DevGulls / DevFish / DevHarbor / DevVisitors
--     / DevFolk / DevSounds (Q28: harbor people and cormorants, harbor sounds) (each;
--     DevMyths must be true for the legends, off by default; Studio: DevMythNow = "kraken" / "serpent";
--     false turns one off). Studio: Workspace attribute DevDolphinsNow = true starts a pod near the camera's focus.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local TestBuild = require(script.Parent.Parent.Parent.TestBuild)
local MatchState = require(script.Parent.Parent.MatchState)
local WhaleFx = require(script.Parent.Parent.Whale.WhaleFx)
local AmbientPlan = require(script.Parent.AmbientPlan)
local Dolphins = require(script.Parent.Dolphins)
local Gulls = require(script.Parent.Gulls)
local Fish = require(script.Parent.Fish)
local Rig = require(script.Parent.Rig)
local HarborLife = require(script.Parent.HarborLife)
local Townsfolk = require(script.Parent.Townsfolk)
local HarborSounds = require(script.Parent.HarborSounds)
local Visitors = require(script.Parent.Visitors)
local MythPlan = require(script.Parent.MythPlan)
local Myths = require(script.Parent.Myths)
local Map = require(ReplicatedStorage:WaitForChild("Shared"):WaitForChild("Config"):WaitForChild("Map") :: any)

local AmbientLive = {}

AmbientLive.GULL_RANGE = 110 -- studs from the camera's focus
AmbientLive.MAX_COLONIES = 2
AmbientLive.FISH_RANGE = 45
AmbientLive.FISH_ZOOM = 90 -- fish only on close inspection (camera within this of its focus)
AmbientLive.MAX_SCHOOLS = 3
AmbientLive.GULL_ZOOM = 200
AmbientLive.LINGER = 4 -- seconds an out-of-range group stays before it is destroyed

local running = false
local conn: RBXScriptConnection? = nil
local folder: Folder? = nil
local fxPart: BasePart? = nil
local islands: { AmbientPlan.Island } = {}
local colonies: { AmbientPlan.Colony } = {}
local schools: { AmbientPlan.School } = {}
local liveColonies: { [string]: any } = {}
local liveSchools: { [string]: any } = {}
local away: { [string]: number } = {}
local pod: any = nil
local podKey: number? = nil
local devPod: AmbientPlan.Pod? = nil
local visitor: any = nil -- the humpback or basking shark passing now
local visitorKey: number? = nil
local devVisitor: AmbientPlan.Visitor? = nil
local devNote = "-" -- Studio: what the last dev trigger did (the probe reports it)
local myth: any = nil -- dev only: a Kraken or Sea Serpent sighting
local mythKey: string? = nil
local devMyth: { s: MythPlan.Sighting, start: number }? = nil
local segs: { MythPlan.Segment } = {}
local RIG_MYTH = { Kraken = { "Krk_Head", "Krk_Mantle", "Krk_Head" }, Serpent = { "Srp_Head", "Srp_18", "Srp_Head" } } -- Q28 v2 rigs
local stat = { ms = 0, frames = 0, msMax = 0 }
AmbientLive.lastMs = 0
-- Q28: the slowest frame per part of the update since the last stats() (finding the activation spikes)
local subMax: { [string]: number } = {}
local lapAt = 0
local function lap(name: string)
	local now = os.clock()
	subMax[name] = math.max(subMax[name] or 0, (now - lapAt) * 1000)
	lapAt = now
end
local scaled: { [string]: Model } = {} -- the templates at their board size, made once a match
local SCALE = { Dolphin0 = 1.6, Dolphin1 = 1.6, Gull = 1.6, FishSchool = 1.3 }
local madeThisFrame = false
local harborOn = false
local folkOn, soundsOn = false, false

-- the pool: rigs made while the match loads and reused; a group takes them and gives them back
local pools: { [string]: { any } } = {}
local PREWARM = { Dolphin0 = 5, Dolphin1 = 5, Gull = 14, FishSchool = 3, Humpback = 1, BaskingShark = 1 }
local RIG_ARGS = {
	Dolphin0 = { "Dol_Head", "Dol_Fluke", "Dol_Root" },
	Dolphin1 = { "Dol_Head", "Dol_Fluke", "Dol_Root" },
	Gull = { "Gull_Head", "Gull_Tail", "Gull_Root" },
	FishSchool = { "Fish_Root", "Fish_Root", "Fish_Root" },
	Humpback = { "Hump_Head", "Hump_Fluke", "Hump_Root" },
	BaskingShark = { "Shark_Head", "Shark_Caudal", "Shark_Root" },
}

local function on(kind: string): boolean
	return TestBuild.devSwitches() and Workspace:GetAttribute("DevAmbient") == true and Workspace:GetAttribute("Dev" .. kind) ~= false
end

local function templates(): Instance?
	local a = ReplicatedStorage:FindFirstChild("Assets")
	return a and a:FindFirstChild("Life")
end

local function template(name: string): Model
	local t = scaled[name]
	if not t then
		t = ((templates() :: Instance):FindFirstChild(name) :: Model):Clone()
		;(t :: Model):ScaleTo(SCALE[name] or 1)
		scaled[name] = t :: Model
	end
	return t :: Model
end

local function readIslands(): { AmbientPlan.Island }
	local out = {}
	local bay = Workspace:FindFirstChild("Bay")
	local list = bay and bay:FindFirstChild("Islands")
	if not list then
		return out
	end
	for _, m in list:GetChildren() do
		if m:IsA("Model") and string.match(m.Name, "^%u%d$") then
			local cf, size = m:GetBoundingBox()
			table.insert(out, { id = m.Name, x = cf.Position.X, z = cf.Position.Z, r = math.clamp(math.max(size.X, size.Z) / 2, 5, 16) })
		end
	end
	table.sort(out, function(a, b)
		return a.id < b.id
	end)
	return out
end

-- shared splashes: three emitters on one invisible anchored part; emit() moves the attachment and bursts
local emitters: { [string]: ParticleEmitter } = {}
local att: Attachment? = nil
local function makeFx(parent: Instance)
	local p = Instance.new("Part")
	p.Name = "AmbientFx"
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch = true, false, false, false
	p.Transparency = 1
	p.Size = Vector3.one * 0.2
	local a = Instance.new("Attachment")
	a.Parent = p
	local function e(name: string, tex: string, life: NumberRange, speed: NumberRange, size: NumberSequence, flat: boolean, accel: Vector3)
		local x = Instance.new("ParticleEmitter")
		x.Name = name
		x.Texture = tex
		x.Rate = 0
		x.Lifetime = life
		x.Speed = speed
		x.SpreadAngle = Vector2.new(35, 35)
		x.Size = size
		x.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.25), NumberSequenceKeypoint.new(1, 1) })
		x.Acceleration = accel
		x.EmissionDirection = Enum.NormalId.Top
		x.LightEmission = 0
		x.LightInfluence = 1
		x.Orientation = if flat then Enum.ParticleOrientation.VelocityPerpendicular else Enum.ParticleOrientation.FacingCamera
		x.Color = ColorSequence.new(Color3.fromRGB(232, 238, 236))
		x.Parent = a
		emitters[name] = x
	end
	e("Drops", WhaleFx.TEXTURES.droplet, NumberRange.new(0.5, 0.9), NumberRange.new(1.2, 2.4),
		NumberSequence.new(0.12, 0.04), false, Vector3.new(0, -9, 0))
	e("Foam", WhaleFx.TEXTURES.foam, NumberRange.new(0.9, 1.4), NumberRange.new(0.05, 0.2),
		NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.25), NumberSequenceKeypoint.new(1, 0.8) }), true, Vector3.zero)
	e("Mist", WhaleFx.TEXTURES.mist, NumberRange.new(1.4, 2.2), NumberRange.new(3.2, 4.4),
		NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.35), NumberSequenceKeypoint.new(1, 1.9) }), false, Vector3.new(0, -1.2, 0))
	emitters.Mist.SpreadAngle = Vector2.new(9, 9)
	emitters.Mist.Drag = 1.2
	-- Q29: fainter (at 0.35 a breach's mist read as cotton balls on the water, Studio 17 Dec)
	emitters.Mist.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.55), NumberSequenceKeypoint.new(0.5, 0.78), NumberSequenceKeypoint.new(1, 1) })
	emitters.Foam.EmissionDirection = Enum.NormalId.Top
	emitters.Foam.SpreadAngle = Vector2.new(0, 0)
	-- Q28: the humpback's blow, built like the sperm whale's spout (WhaleFx.SPECS.spout): narrow particles stretched
	-- upward and kept upright, so it reads as a bushy column, not a white ball; shorter and straighter than the
	-- sperm whale's slanted blow
	e("Plume", WhaleFx.TEXTURES.mist, NumberRange.new(1.3, 1.9), NumberRange.new(10, 13),
		NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.3), NumberSequenceKeypoint.new(0.3, 0.95), NumberSequenceKeypoint.new(1, 1.7) }),
		false, Vector3.new(0.6, -6, 0))
	emitters.Plume.SpreadAngle = Vector2.new(7, 7)
	emitters.Plume.Drag = 1.2
	emitters.Plume.Orientation = Enum.ParticleOrientation.FacingCameraWorldUp
	emitters.Plume.Squash = NumberSequence.new({ NumberSequenceKeypoint.new(0, 1.3), NumberSequenceKeypoint.new(0.5, 0.7), NumberSequenceKeypoint.new(1, 0.1) })
	emitters.Plume.Rotation = NumberRange.new(-8, 8)
	emitters.Plume.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.6), NumberSequenceKeypoint.new(0.4, 0.76), NumberSequenceKeypoint.new(1, 1) })
	emitters.Plume.Color = ColorSequence.new(Color3.fromRGB(228, 234, 236))
	-- Q28: foam that lingers after a breach's re-entry and slowly breaks up (bigger, longer, fainter than Foam).
	-- Q29: the soft mist picture laid flat in a few scattered patches (fx.emit spreads them), not the foam ring: big
	-- white rings read as targets (Studio, 17 Dec: the kraken's arms left bright double rings)
	e("FoamLong", WhaleFx.TEXTURES.mist, NumberRange.new(4.5, 6.5), NumberRange.new(0.02, 0.06),
		NumberSequence.new({ NumberSequenceKeypoint.new(0, 1.1), NumberSequenceKeypoint.new(0.4, 2.4), NumberSequenceKeypoint.new(1, 3.2) }),
		true, Vector3.zero)
	emitters.FoamLong.SpreadAngle = Vector2.new(0, 0)
	emitters.FoamLong.RotSpeed = NumberRange.new(-4, 4)
	emitters.FoamLong.Rotation = NumberRange.new(0, 360)
	-- (Studio 17 Dec, the kraken at 60 studs: still neat bright ovals at first, so fainter, greyer, and a size range)
	emitters.FoamLong.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.9, 0.4), NumberSequenceKeypoint.new(0.4, 2.2, 0.8), NumberSequenceKeypoint.new(1, 3.0, 1.0) })
	emitters.FoamLong.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.93), NumberSequenceKeypoint.new(0.2, 0.9), NumberSequenceKeypoint.new(0.7, 0.96), NumberSequenceKeypoint.new(1, 1) })
	emitters.FoamLong.Color = ColorSequence.new(Color3.fromRGB(168, 184, 188))
	-- Q29: a fin's trailing wake: small, faint, flat foam that widens and fades behind a dolphin's or shark's fin (one
	-- particle every few tenths of a second, so the moving fin leaves a short line, never a white streak). The soft mist
	-- picture, not the foam ring: rings in a row read as a dotted pattern (Studio, 17 Dec)
	-- (Studio, 17 Dec, second look: still white puffs round a dolphin or the shark's fin: fainter, smaller, greyer)
	e("Wake", WhaleFx.TEXTURES.mist, NumberRange.new(1.2, 1.8), NumberRange.new(0.02, 0.05),
		NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.22), NumberSequenceKeypoint.new(0.3, 0.55), NumberSequenceKeypoint.new(1, 0.95) }), true, Vector3.zero)
	emitters.Wake.SpreadAngle = Vector2.new(0, 0)
	emitters.Wake.Rotation = NumberRange.new(0, 360)
	emitters.Wake.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.8), NumberSequenceKeypoint.new(0.4, 0.88), NumberSequenceKeypoint.new(1, 1) })
	emitters.Wake.Color = ColorSequence.new(Color3.fromRGB(184, 200, 204))
	-- Q29: a fish's silver flash: one tiny, very short spark where a fish turns its flank to the light (not a glow:
	-- half lit by the scene, gone in a fifth of a second)
	e("Glint", WhaleFx.TEXTURES.droplet, NumberRange.new(0.12, 0.22), NumberRange.new(0, 0),
		NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.3), NumberSequenceKeypoint.new(1, 0.08) }), false, Vector3.zero)
	emitters.Glint.LightInfluence = 0.5
	emitters.Glint.Transparency = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.05), NumberSequenceKeypoint.new(1, 1) })
	emitters.Glint.Color = ColorSequence.new(Color3.fromRGB(236, 240, 242))
	p.Parent = parent
	fxPart, att = p, a
end

local function newRig(name: string): any
	local m = template(name):Clone()
	if name == "FishSchool" then
		for _, d in m:GetDescendants() do
			if d:IsA("BasePart") then
				d.Transparency = Fish.TRANSPARENCY
			end
		end
	end
	local a = RIG_ARGS[name]
	-- the fish were built facing Blender +Y, which Import 3D turned into world +Z in the template's rest pose
	return Rig.new(m, a[1], a[2], a[3], if name == "FishSchool" then Vector3.zAxis else nil)
end

-- Q28: a rig not in use is parked far under the sea instead of being taken out of the world. Adding or removing a
-- skinned body costs Roblox ~2.5 ms each (measured: 5.3 ms when a pod came back into view, 4.9 ms when one ended, 7.4 ms
-- for gulls); moving a parked body costs nothing. Rigs enter the world once, while the match loads.
local PARK = CFrame.new(0, -2000, 0)
local pool = {
	take = function(name: string): any
		local list = pools[name]
		if list and #list > 0 then
			return table.remove(list)
		end
		return newRig(name)
	end,
	give = function(name: string, rig: any)
		rig.model:PivotTo(PARK)
		if folder and rig.model.Parent ~= folder then
			rig.model.Parent = folder
		end
		pools[name] = pools[name] or {}
		table.insert(pools[name], rig)
	end,
	park = function(rig: any)
		rig.model:PivotTo(PARK)
	end,
}

local quality = 1
local fx = {
	-- weight scales the drops and mist of one burst (Q29: a breach splash is several weighted bursts along the body);
	-- an "impact" throws its drops and mist outward toward dir instead of straight up
	emit = function(kind: string, pos: Vector3, dir: Vector3, weight: number?)
		if not att then
			return
		end
		local a = att :: Attachment
		if kind == "glint" then
			a.WorldCFrame = CFrame.new(pos)
			emitters.Glint:Emit(1)
			return
		end
		-- drops, foam, mist, plume, lingering foam, fin wake
		local n = { breath = { 5, 0 }, jump = { 14, 2 }, dip = { 6, 1 }, blow = { 2, 0, 0, 14 }, breach = { 45, 4, 6 },
			armrise = { 8, 1, 0 }, reentry = { 70, 6, 6, 0, 3 }, displace = { 30, 4, 3 }, surface = { 3, 2 },
			wake = { 0, 0, 0, 0, 0, 1 }, drip = { 3, 0 }, impact = { 28, 0, 1 }, slick = { 0, 0, 0, 0, 1 }, wash = { 6, 0, 0, 0, 2 }, slip = { 2, 0, 0, 0, 1, 1 } }
		local k = n[kind] or { 4, 1 }
		local w = weight or 1
		if kind == "impact" and dir.Magnitude > 0.01 then
			local d = Vector3.new(dir.X, 0, dir.Z).Unit
			local up = (Vector3.yAxis * math.cos(math.rad(32)) + d * math.sin(math.rad(32))).Unit
			local right = up:Cross(d)
			right = if right.Magnitude > 0.01 then right.Unit else Vector3.xAxis
			a.WorldCFrame = CFrame.fromMatrix(pos, right, up)
		else
			a.WorldCFrame = CFrame.new(pos)
		end
		if k[6] and k[6] > 0 then
			emitters.Wake:Emit(k[6])
		end
		if k[3] and k[3] > 0 then -- a light burst (weight under ~0.75) throws no mist: only the heavy parts of a fall do
			local n = math.floor(k[3] * w * quality + 0.25)
			if n > 0 then
				emitters.Mist:Emit(n)
			end
		end
		if k[1] > 0 then
			local d = emitters.Drops
			if kind == "impact" then -- a breach's fall: spray thrown high and wide, bigger drops
				local sp, sz, sa = d.Speed, d.Size, d.SpreadAngle
				d.Speed, d.SpreadAngle = NumberRange.new(2.6, 4.6), Vector2.new(28, 28)
				d.Size = NumberSequence.new(0.2, 0.06)
				d:Emit(math.max(1, math.floor(k[1] * w * quality)))
				d.Speed, d.Size, d.SpreadAngle = sp, sz, sa
			else
				d:Emit(math.max(1, math.floor(k[1] * w * quality)))
			end
		end
		a.WorldCFrame = CFrame.new(pos) -- foam lies flat on the water
		if k[2] > 0 then
			emitters.Foam:Emit(math.max(1, math.floor(k[2] * quality)))
		end
		if k[4] and k[4] > 0 then
			emitters.Plume:Emit(math.max(1, math.floor(k[4] * quality)))
		end
		if k[5] and k[5] > 0 then -- scattered patches round the spot (broken foam, not one disc)
			for _ = 1, math.max(1, math.floor(k[5] * quality)) do
				local ang = math.random() * math.pi * 2
				local d = 0.6 + math.random() * 1.8
				a.WorldCFrame = CFrame.new(pos + Vector3.new(math.cos(ang) * d, 0, math.sin(ang) * d))
				emitters.FoamLong:Emit(1)
			end
		end
	end,
}

local function cameraFocus(): (Vector3, number)
	local cam = Workspace.CurrentCamera
	local cf = cam.CFrame
	local look = cf.LookVector
	if look.Y < -0.05 then
		local t = -cf.Position.Y / look.Y
		local focus = cf.Position + look * t
		return focus, (cf.Position - focus).Magnitude
	end
	return cf.Position, 999
end

local function stopAll()
	HarborLife.stop()
	Townsfolk.stop()
	HarborSounds.stop()
	if myth then
		myth:destroy()
		myth, mythKey, devMyth = nil, nil, nil
	end
	if visitor then
		visitor:destroy()
		visitor, visitorKey = nil, nil
	end
	if conn then
		conn:Disconnect()
		conn = nil
	end
	for _, c in liveColonies do
		c:destroy()
	end
	for _, s in liveSchools do
		s:destroy()
	end
	liveColonies, liveSchools, away = {}, {}, {}
	if pod then
		pod:destroy()
		pod = nil
	end
	podKey, devPod = nil, nil
	if folder then
		folder:Destroy()
		folder = nil
	end
	fxPart, att, emitters = nil, nil, {}
	for _, t in scaled do
		t:Destroy()
	end
	scaled = {}
	for _, list in pools do
		for _, rig in list do
			rig.model:Destroy()
		end
	end
	pools = {}
	running = false
end

local function step(dt: number)
	local t0 = os.clock()
	lapAt = t0
	local now = Workspace:GetServerTimeNow()
	local cam = Workspace.CurrentCamera.CFrame.Position
	local focus, zoom = cameraFocus()
	local f = folder :: Folder
	madeThisFrame = false
	lap("pre")
	-- dolphins
	if on("Dolphins") then
		local p = devPod
		if p and now > p.stop then
			devPod, p = nil, nil
		end
		p = p or AmbientPlan.podAt(MatchState.match or 0, islands, now)
		local key = p and p.start or nil
		if key ~= podKey then
			if pod then
				pod:destroy()
				pod = nil
			end
			lap("dolphins.end")
			podKey = key
			if p then
				pod = Dolphins.new(p, pool, f, fx)
				madeThisFrame = true
			end
			lap("dolphins.new")
		end
		if pod then
			pod:update(now, dt, cam)
			-- Studio only, for the review videos: DevFollowPod keeps the test camera on the pod (never in a real game)
			if RunService:IsStudio() and Workspace:GetAttribute("DevFollowPod") == true and pod.lead then
				Workspace:SetAttribute("DevCameraFocus", pod.lead)
			end
		end
	elseif pod then
		pod:destroy()
		pod, podKey = nil, nil
	end
	lap("dolphins")
	-- the uncommon visitor (humpback or basking shark)
	if on("Visitors") then
		local v = devVisitor
		if v and now > v.stop then
			devVisitor, v = nil, nil
		end
		v = v or AmbientPlan.visitorAt(MatchState.match or 0, islands, now)
		if v and not (templates() :: Instance):FindFirstChild(if v.kind == "humpback" then "Humpback" else "BaskingShark") then
			v = nil
		end
		local key = v and v.start or nil
		if key ~= visitorKey then
			if visitor then
				visitor:destroy()
				visitor = nil
			end
			visitorKey = key
			if v and not madeThisFrame then
				visitor = Visitors.new(v, pool, f, fx)
				madeThisFrame = true
			elseif v then
				visitorKey = nil -- next frame
			end
		end
		if visitor then
			visitor:update(now, dt, cam)
			if RunService:IsStudio() and Workspace:GetAttribute("DevFollowVisitor") == true then
				Workspace:SetAttribute("DevCameraFocus", visitor:where(now))
			end
		end
	elseif visitor then
		visitor:destroy()
		visitor, visitorKey = nil, nil
	end
	lap("visitor")
	-- legends (development only): DevMyths must be on as well as the dev switches; Studio's DevMythNow also works
	do
		local s: MythPlan.Sighting? = nil
		local startT = 0
		if devMyth and now <= devMyth.start + devMyth.s.dur then
			s, startT = devMyth.s, devMyth.start
		elseif on("Myths") and Workspace:GetAttribute("DevMyths") == true then
			devMyth = nil
			local planned = MythPlan.forMatch(MatchState.match or 0, islands, segs)
			local board = MatchState.board
			if planned and board and board.turn == planned.turn and MatchState.phase == "orders" then
				local a0, a1 = MythPlan.window(planned, MatchState.endsAt)
				if now >= a0 and now <= a1 then
					s, startT = planned, a0
				end
			end
		else
			devMyth = nil
		end
		local key = if s then s.kind .. ":" .. startT else nil
		if key ~= mythKey then
			if myth then
				myth:destroy()
				myth = nil
			end
			mythKey = key
			local assets = ReplicatedStorage:FindFirstChild("Assets")
			local pack = assets and assets:FindFirstChild("Myths")
			local name = if s and s.kind == "kraken" then "Kraken" else "Serpent"
			local t = pack and pack:FindFirstChild(name)
			if s and t and (devMyth or not Myths.shipNear(s.x, s.z)) then
				local ra = RIG_MYTH[name]
				myth = Myths.new(s, startT, Rig.new((t :: Model):Clone(), ra[1], ra[2], ra[3]), f, fx)
			end
		end
		if myth then
			myth:update(now)
			if RunService:IsStudio() and Workspace:GetAttribute("DevFollowMyth") == true then
				Workspace:SetAttribute("DevCameraFocus", myth:where())
			end
		end
	end
	lap("myth")
	-- gulls: the nearest groups to the camera's focus
	local wantC: { [string]: boolean } = {}
	if on("Gulls") and zoom < AmbientLive.GULL_ZOOM then
		local near = {}
		for _, c in colonies do
			local d = (Vector3.new(c.x, 0, c.z) - Vector3.new(focus.X, 0, focus.Z)).Magnitude
			if d < AmbientLive.GULL_RANGE then
				table.insert(near, { c = c, d = d })
			end
		end
		table.sort(near, function(a, b)
			return a.d < b.d
		end)
		for i = 1, math.min(#near, AmbientLive.MAX_COLONIES) do
			wantC[near[i].c.island] = true
		end
	end
	for _, c in colonies do
		local live = liveColonies[c.island]
		if wantC[c.island] then
			away[c.island] = nil
			if not live and not madeThisFrame then
				live = Gulls.new(c, pool, f, fx, { f, Workspace:FindFirstChild("ClientShips") :: any })
				liveColonies[c.island] = live
				madeThisFrame = true
			end
			if live then
				live:update(now, dt, cam)
			end
		elseif live then
			away[c.island] = (away[c.island] or 0) + dt
			if away[c.island] > AmbientLive.LINGER then
				live:destroy()
				liveColonies[c.island] = nil
				away[c.island] = nil
			else
				live:update(now, dt, cam)
			end
		end
	end
	lap("gulls")
	-- harbors: smoke and the lighthouse lamp on the close-up islands on screen (Phase 5)
	if on("Harbor") then
		HarborLife.update(now, quality)
		harborOn = true
	elseif harborOn then
		HarborLife.stop()
		harborOn = false
	end
	lap("harbor")
	-- Q28: harbor folk and cormorants, and the harbor sounds, on the close-up islands on screen
	if on("Folk") then
		Townsfolk.update(now)
		folkOn = true
	elseif folkOn then
		Townsfolk.stop()
		folkOn = false
	end
	if on("Sounds") then
		HarborSounds.update(now)
		soundsOn = true
	elseif soundsOn then
		HarborSounds.stop()
		soundsOn = false
	end
	lap("folk")
	-- fish: close inspection only
	local wantS: { [string]: boolean } = {}
	if on("Fish") and zoom < AmbientLive.FISH_ZOOM then
		local n = 0
		for _, s in schools do
			local d = (Vector3.new(s.x, 0, s.z) - Vector3.new(focus.X, 0, focus.Z)).Magnitude
			if d < AmbientLive.FISH_RANGE and n < AmbientLive.MAX_SCHOOLS then
				wantS[s.island] = true
				n += 1
			end
		end
	end
	for _, s in schools do
		local live = liveSchools[s.island]
		if wantS[s.island] then
			if not live and not madeThisFrame then
				local c: Vector3? = nil
				for _, isl in islands do
					if isl.id == s.island then
						c = Vector3.new(isl.x, 0, isl.z)
					end
				end
				live = Fish.new(s, pool, f, c, fx)
				liveSchools[s.island] = live
				madeThisFrame = true
			end
			if live then
				live:update(now, dt, cam)
			end
		elseif live then
			live:destroy()
			liveSchools[s.island] = nil
		end
	end
	lap("fish")
	local ms = (os.clock() - t0) * 1000
	stat.ms += ms
	stat.frames += 1
	stat.msMax = math.max(stat.msMax, ms)
	AmbientLive.lastMs = ms -- Q29: the last frame's own time, for the test probe's per-frame percentiles
end

local function start()
	local life = templates()
	if not life then
		warn("[AmbientLive] ReplicatedStorage.Assets.Life is missing (assets/Life.rbxm)")
		return
	end
	running = true
	quality = if UserInputService.TouchEnabled and not UserInputService.KeyboardEnabled then 0.5 else 1
	local f = Instance.new("Folder")
	f.Name = "AmbientLife"
	f.Parent = Workspace
	folder = f
	makeFx(f)
	for name, n in PREWARM do -- scaled and rigged once now, while the match loads, not in the middle of play
		pools[name] = {}
		if not (templates() :: Instance):FindFirstChild(name) then
			continue -- not imported in this place yet: that animal stays away
		end
		for _ = 1, n do
			local rig = newRig(name)
			rig.model:PivotTo(PARK)
			rig.model.Parent = f
			table.insert(pools[name], rig)
		end
	end
	islands = readIslands()
	colonies = AmbientPlan.colonies(MatchState.match or 0, islands)
	schools = AmbientPlan.schools(MatchState.match or 0, islands)
	segs = MythPlan.segments(islands, Map.LANES)
	conn = RunService.RenderStepped:Connect(step)
end

local function refresh()
	local live = MatchState.inMatch() and MatchState.phase ~= "over"
	local want = live and TestBuild.devSwitches() and Workspace:GetAttribute("DevAmbient") == true
	if want and not running then
		start()
	elseif not want and running then
		stopAll()
	end
end

-- Studio: a pod now, 18 studs off the camera's focus, swimming across the view
local function devNow()
	if not RunService:IsStudio() or Workspace:GetAttribute("DevDolphinsNow") ~= true then
		return
	end
	Workspace:SetAttribute("DevDolphinsNow", nil)
	if not running then
		warn("[AmbientLive] DevDolphinsNow: not running (DevAmbient on, in a match?)")
		return
	end
	local focus = cameraFocus()
	local now = Workspace:GetServerTimeNow()
	devPod = {
		start = now,
		stop = now + 60,
		x = focus.X - 14,
		z = focus.Z + 6,
		heading = math.pi / 2,
		turn = 0.004,
		speed = 2.8,
		count = 4,
		seed = math.floor(now) % 100000,
		playful = 0.8,
	}
	print("[AmbientLive] a dolphin pod for 60 s near", focus)
end

-- Studio: DevVisitorNow = "humpback" or "shark" starts that visitor now, swimming across the camera's view; a humpback
-- started this way breaches 14 s in
local function devVisitorNow()
	local kind = Workspace:GetAttribute("DevVisitorNow")
	if not RunService:IsStudio() or (kind ~= "humpback" and kind ~= "shark") then
		return
	end
	Workspace:SetAttribute("DevVisitorNow", nil)
	if not running then
		warn("[AmbientLive] DevVisitorNow: not running (DevAmbient on, in a match?)")
		devNote = "visitor:not-running"
		return
	end
	local focus = cameraFocus()
	local now = Workspace:GetServerTimeNow()
	devVisitor = {
		kind = kind :: string,
		start = now,
		stop = now + 60,
		x = focus.X - 30,
		z = focus.Z + 4,
		heading = math.pi / 2,
		turn = 0.002,
		speed = if kind == "humpback" then 1.8 else 1.0,
		count = 1,
		seed = math.floor(now) % 100000,
		playful = 0,
		breach = if kind == "humpback" then now + 14 else 0,
	}
	print("[AmbientLive] a " .. tostring(kind) .. " for 60 s near", focus)
	devNote = string.format("%s@%.0f,%.0f", tostring(kind), focus.X, focus.Z)
end

-- Studio: DevMythNow = "kraken" or "serpent" shows that legend now at the clear bay-edge spot toward the camera
local function devMythNow()
	local kind = Workspace:GetAttribute("DevMythNow")
	if not RunService:IsStudio() or (kind ~= "kraken" and kind ~= "serpent") then
		return
	end
	Workspace:SetAttribute("DevMythNow", nil)
	if not running then
		warn("[AmbientLive] DevMythNow: not running (DevAmbient on, in a match?)")
		devNote = "myth:not-running"
		return
	end
	local focus = cameraFocus()
	local now = Workspace:GetServerTimeNow()
	local s = MythPlan.devNow(kind :: string, now, focus.X, focus.Z, islands, segs)
	if s then
		devMyth = { s = s, start = now }
		print(string.format("[AmbientLive] the %s for %.0f s at (%.0f, %.0f)", tostring(kind), s.dur, s.x, s.z))
		devNote = string.format("%s@%.0f,%.0f", tostring(kind), s.x, s.z)
	else
		devNote = "myth:no-clear-spot"
	end
end

function AmbientLive.stats(): { [string]: any }
	local gulls, colonyN, schoolN = 0, 0, 0
	for _, c in liveColonies do
		colonyN += 1
		gulls += c:count()
	end
	for _ in liveSchools do
		schoolN += 1
	end
	local avg = if stat.frames > 0 then stat.ms / stat.frames else 0
	local out = {
		running = running,
		dolphins = if pod then pod:shown() else 0,
		pod = pod ~= nil,
		colonies = colonyN,
		gulls = gulls,
		schools = schoolN,
		visitor = if visitor then visitor.v.kind else "-",
		myth = if myth then myth.s.kind else "-",
		dev = devNote .. " boat:" .. tostring(HarborLife.stats().boatNote),
		lamps = HarborLife.stats().lamps,
		smokes = HarborLife.stats().smokes,
		boats = HarborLife.stats().boats,
		sails = HarborLife.stats().sails,
		folk = Townsfolk.stats().folk,
		harborSounds = HarborSounds.stats().harborSounds,
		msAvg = math.floor(avg * 1000) / 1000,
		msMax = math.floor(stat.msMax * 1000) / 1000,
	}
	local parts = {}
	for k, v in subMax do
		if v >= 1 then
			table.insert(parts, string.format("%s:%.1f", k, v))
		end
	end
	table.sort(parts)
	out.slow = table.concat(parts, ",")
	out.dolShowMs = math.floor(Dolphins.showMs * 10) / 10
	Dolphins.showMs = 0
	table.clear(subMax)
	stat.ms, stat.frames, stat.msMax = 0, 0, 0
	return out
end

function AmbientLive.init()
	MatchState.onChanged(refresh)
	for _, a in { "DevAmbient", "DevDolphins", "DevGulls", "DevFish", "DevVisitors", "DevHarbor", "DevFolk", "DevSounds" } do
		Workspace:GetAttributeChangedSignal(a):Connect(refresh)
	end
	Workspace:GetAttributeChangedSignal("DevDolphinsNow"):Connect(devNow)
	Workspace:GetAttributeChangedSignal("DevVisitorNow"):Connect(devVisitorNow)
	Workspace:GetAttributeChangedSignal("DevMythNow"):Connect(devMythNow)
	refresh()
end

return AmbientLive
