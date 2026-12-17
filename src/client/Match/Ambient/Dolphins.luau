--!strict
-- Dolphins (Q27 living world, Q29 visibility pass): one pod of 3-5 bottlenose dolphins swimming an arc of open water
-- (AmbientPlan), client only and decorative. The same on every screen: every animal's moves come from the pod's seed
-- and the server clock, nothing is remembered between frames that changes what they do.
-- Q29 (owners' Q28 review: "at 30 studs a player should recognise a nearby pod during ordinary swimming"): each
-- animal now has its own cycle of
--   * shallow swimming just under the surface, where the dorsal fin (and on a breath the back) cuts the water and
--     leaves a small trailing wake; a dim body shape shows through the shallow water (one flat dark oval: the sea is
--     opaque, so this stands in for seeing it under the surface);
--   * one or two breaths (the back rolls out, drops run off it, a small splash where it breaks and where it goes in);
--   * a dive out of sight;
--   * now and then a leap instead of a breath: its own height, length and a little roll, a splash out and a splash in.
-- Periods, depths, spacing and timing differ per animal, so the pod never moves as one. No glow, no outline, no marker,
-- and the leaps stay rare. If the pod passes close to a moving ship it may run alongside it for a while (this client
-- only), then leaves. Geometry LOD: the detailed body near the camera, the light one further out, nothing past FAR.

local Workspace = game:GetService("Workspace")

local AmbientPlan = require(script.Parent.AmbientPlan)

local Dolphins = {}
Dolphins.__index = Dolphins

Dolphins.NEAR = 80 -- studs from the camera: the detailed body
Dolphins.FAR = 300 -- beyond this nothing is drawn or moved
Dolphins.SCALE = 1.6 -- of the 1.66-stud model: 2.7 studs, readable from the strategy camera (the whale is 10.5)
Dolphins.FX_NEAR = 130 -- splashes, wakes and the body shape only this close (the gameplay camera's 30-140 studs)
-- heights of the body's centre (studs; the back's top is ~0.26 above it, the dorsal fin's tip ~0.5)
Dolphins.CRUISE = -0.42 -- shallow swimming: the fin's tip cuts the surface, the back stays under
Dolphins.BREATH = -0.16 -- a breath: back and fin out
Dolphins.DIVE = -1.25 -- out of sight
Dolphins.SHAPE = { colour = Color3.fromRGB(26, 44, 52), clearest = 0.6 } -- the body shape seen through shallow water
local SEA_Y = 0
local BACK_TOP = 0.26
local PARK = CFrame.new(0, -2000, 0)

export type Animal = {
	rig0: any,
	rig1: any,
	shape: BasePart,
	shapeOn: boolean,
	shown: number, -- -1 none, 0 detailed, 1 light
	side: number,
	back: number,
	period: number,
	phase: number,
	dive: number,
	beat: number,
	prevY: number,
	pitch: number,
	wakeT: number,
	dripAt: number,
}

local function noise(t: number, k: number): number
	return math.sin(t * 0.37 + k * 1.7) * 0.6 + math.sin(t * 0.91 + k * 4.1) * 0.4
end

local function smooth(x: number): number
	local t = math.clamp(x, 0, 1)
	return t * t * (3 - 2 * t)
end

-- one cycle's plan, from the seed only (every screen gets the same): where the dive starts, the breaths, and whether
-- one breath is a leap (its height, length and roll)
type Event = { at: number, len: number, top: number, leap: boolean, roll: number }
type Plan = { diveAt: number, events: { Event } }

local function planFor(seed: number, i: number, cyc: number, period: number, playful: number, leapsOk: boolean): Plan
	local rr = AmbientPlan.rng(seed + i * 977 + cyc * 31)
	local diveAt = 0.6 + 0.18 * rr()
	local events: { Event } = {}
	local n = if rr() < 0.55 then 2 else 1
	local span = diveAt - 0.24
	for j = 1, n do
		local at = 0.14 + span * ((j - 1) + 0.25 + 0.5 * rr()) / n
		table.insert(events, { at = at, len = (0.8 + 0.35 * rr()) / period, top = Dolphins.BREATH + 0.05 * rr(), leap = false, roll = 0 })
	end
	-- a leap: rare, never twice in a row for one animal (odd/even cycles alternate between the animals)
	if leapsOk and (cyc + i) % 2 == 0 and rr() < 0.07 + 0.16 * playful then
		local e = events[#events]
		e.leap = true
		e.len = (1.25 + 0.55 * rr()) / period
		e.top = 0.75 + 0.6 * rr()
		e.roll = (rr() - 0.5) * 0.8
	end
	return { diveAt = diveAt, events = events }
end

-- the body's centre height and roll at time t for animal i (and whether it is in a leap)
local function heightAt(self: any, i: number, a: Animal, t: number, leapsOk: boolean): (number, number, boolean)
	local cyc = math.floor(t / a.period)
	local u = (t / a.period) - cyc
	local key = cyc * 8 + i
	local cache = self.plans
	local plan = cache[key]
	if not plan then
		plan = planFor(self.pod.seed, i, cyc, a.period, self.pod.playful, leapsOk)
		cache[key] = plan
		cache[key - 16] = nil -- two cycles back: no longer needed
	end
	local cruise = Dolphins.CRUISE + 0.07 * math.sin(t * 1.1 + i * 2.3) + 0.03 * math.sin(t * 2.7 + i)
	local y
	if u < 0.1 then
		y = a.dive + (cruise - a.dive) * smooth(u / 0.1)
	elseif u < plan.diveAt then
		y = cruise
	else
		y = cruise + (a.dive - cruise) * smooth((u - plan.diveAt) / 0.12)
	end
	local roll = 0.07 * math.sin(t * 0.6 + i * 2)
	local leaping = false
	for _, e in plan.events do
		local k = (u - e.at) / e.len
		if k > 0 and k < 1 then
			local s = math.sin(math.pi * k)
			y = cruise + (e.top - cruise) * s
			if e.leap then
				roll += e.roll * s
				leaping = true
			end
		end
	end
	return y, roll, leaping
end

-- templates: ReplicatedStorage.Assets.Life.Dolphin0 / Dolphin1, already scaled (AmbientLive); fx: { emit = function(kind, pos, n) }
Dolphins.SHOW_PER_FRAME = 2
Dolphins.showMs = 0

function Dolphins.new(pod: AmbientPlan.Pod, pool: any, folder: Instance, fx: any)
	local self = setmetatable({}, Dolphins) :: any
	self.pod = pod
	self.folder = folder
	self.fx = fx
	self.animals = {} :: { Animal }
	self.frame = 0
	self.escort = nil :: any
	self.escorted = false
	self.shipSeen = {} :: { [Model]: Vector3 }
	self.pool = pool
	self.plans = {}
	local r = AmbientPlan.rng(pod.seed)
	for i = 1, pod.count do
		local shape = Instance.new("Part")
		shape.Name = "DolphinShape"
		shape.Anchored, shape.CanCollide, shape.CanQuery, shape.CanTouch = true, false, false, false
		shape.CastShadow = false
		shape.Material = Enum.Material.SmoothPlastic
		shape.Color = Dolphins.SHAPE.colour
		shape.Transparency = 1
		shape.Size = Vector3.new(0.62, 0.02, 2.35)
		local mesh = Instance.new("SpecialMesh")
		mesh.MeshType = Enum.MeshType.Sphere
		mesh.Parent = shape
		shape.CFrame = PARK
		shape.Parent = folder
		local a: Animal = {
			rig0 = pool.take("Dolphin0"),
			rig1 = pool.take("Dolphin1"),
			shape = shape,
			shapeOn = false,
			shown = -1,
			-- Q29: wider, uneven spacing (0.8-1.5 body widths apart side to side, staggered front to back)
			side = (i - (pod.count + 1) / 2) * (0.95 + 0.55 * r()) + (r() - 0.5) * 0.7,
			back = math.abs(i - (pod.count + 1) / 2) * (0.9 + 0.8 * r()) + r() * 1.2,
			period = 7 + r() * 4.5,
			phase = r() * 20,
			dive = Dolphins.DIVE - 0.25 * r(),
			beat = r() * 6,
			prevY = -1,
			pitch = 0,
			wakeT = 0,
			dripAt = 0,
		}
		table.insert(self.animals, a)
	end
	return self
end

local function show(a: Animal, which: number, folder: Instance, pool: any)
	if a.shown == which then
		return
	end
	local t0 = os.clock()
	-- Q28: the body not shown is parked under the sea by the pool (taking it out of the world cost ~2.5 ms a body)
	if which == 0 then
		a.rig0.model.Parent = folder
	elseif a.shown == 0 then
		pool.park(a.rig0)
	end
	if which == 1 then
		a.rig1.model.Parent = folder
	elseif a.shown == 1 then
		pool.park(a.rig1)
	end
	a.shown = which
	Dolphins.showMs = math.max(Dolphins.showMs, (os.clock() - t0) * 1000) -- the Studio probe reads and clears it
end

-- a moving ship near the pod: run alongside it for up to 25 s, once per encounter
local function nearShip(self: any, x: number, z: number, now: number, dt: number): (Vector3?, Vector3?)
	local ships = Workspace:FindFirstChild("ClientShips")
	if self.escort then
		local e = self.escort
		if now > e.untilT or not e.ship.Parent then
			self.escort = nil
		else
			local cf = e.ship:GetPivot()
			return cf.Position + cf.RightVector * e.side * 3.2 + cf.LookVector * 1.5, cf.LookVector
		end
	end
	if self.escorted or not ships or dt <= 0 then
		return nil, nil
	end
	for _, s in ships:GetChildren() do
		if s:IsA("Model") then
			local p = s:GetPivot().Position
			local last = self.shipSeen[s]
			self.shipSeen[s] = p
			if last then
				local v = (p - last) / dt
				local dx, dz = p.X - x, p.Z - z
				if v.Magnitude > 0.8 and dx * dx + dz * dz < 30 * 30 then
					self.escorted = true
					self.escort = { ship = s, untilT = now + 18 + (self.pod.seed % 8), side = if (self.pod.seed % 2) == 0 then 1 else -1 }
					return nil, nil
				end
			end
		end
	end
	return nil, nil
end

local function hideShape(a: Animal)
	if a.shapeOn then
		a.shape.CFrame = PARK
		a.shape.Transparency = 1
		a.shapeOn = false
	end
end

function Dolphins.update(self: any, now: number, dt: number, cam: Vector3)
	local pod = self.pod
	self.frame += 1
	local lx, lz, heading = AmbientPlan.routeAt(pod, now)
	local escortAt, escortDir = nearShip(self, lx, lz, now, dt)
	local lead = Vector3.new(lx, SEA_Y, lz)
	local fwd = Vector3.new(math.sin(heading), 0, math.cos(heading))
	if escortAt and escortDir then
		self.blend = math.min(1, (self.blend or 0) + dt * 0.25)
	else
		self.blend = math.max(0, (self.blend or 0) - dt * 0.2)
	end
	local b = self.blend or 0
	if b > 0 and self.lastEscort then
		lead = lead:Lerp(Vector3.new(self.lastEscort.X, SEA_Y, self.lastEscort.Z), b)
		local d = fwd:Lerp(self.lastDir, b)
		fwd = if d.Magnitude > 1e-3 then d.Unit else fwd
	end
	self.lead = lead -- where the pod is (Studio camera follow)
	if escortAt then
		self.lastEscort, self.lastDir = escortAt, Vector3.new(escortDir.X, 0, escortDir.Z).Unit
	end
	local right = fwd:Cross(Vector3.yAxis)
	local dist = (cam - lead).Magnitude
	-- fade in and out at the ends of the encounter: they arrive and leave under water
	local life = math.min(now - pod.start, pod.stop - now)
	local leapsOk = life > 10
	local near = dist < Dolphins.FX_NEAR
	-- Q28: at most SHOW_PER_FRAME bodies appear (or change detail) in one frame: a whole pod at once cost an 8.7 ms
	-- frame in Studio; the others follow over the next frames, still under water while the pod arrives
	local changes = 0
	for i, a in self.animals do
		local which = if dist > Dolphins.FAR or life < 0 then -1 elseif dist < Dolphins.NEAR then 0 else 1
		if which ~= a.shown and which >= 0 then
			if changes >= Dolphins.SHOW_PER_FRAME then
				which = a.shown
			else
				changes += 1
			end
		end
		show(a, which, self.folder, self.pool)
		if which < 0 then
			hideShape(a)
			continue
		end
		if which == 1 and (self.frame + i) % 2 == 1 then
			continue -- the light body moves every other frame
		end
		local t = now + a.phase
		local side = a.side + 0.45 * noise(t * 0.4, i)
		local back = a.back + 0.6 * noise(t * 0.3, i + 7)
		local pos = lead - fwd * back + right * side
		local y, roll, leaping = heightAt(self, i, a, t, leapsOk)
		local y2 = heightAt(self, i, a, t + 0.05, leapsOk)
		if life < 6 then
			local sink = (6 - math.max(life, 0)) * 0.3
			y -= sink
			y2 -= sink
		end
		local pitch = math.atan2((y2 - y) / 0.05, pod.speed)
		a.pitch += (pitch - a.pitch) * math.min(1, dt * 10)
		local p = Vector3.new(pos.X, SEA_Y + y, pos.Z)
		-- splashes where the back breaks the surface and where it goes back in; a leap throws more
		local line = SEA_Y - BACK_TOP
		if near and (a.prevY < line) ~= (p.Y < line) then
			local up = p.Y > a.prevY
			self.fx.emit(if leaping then "jump" elseif up then "breath" else "dip", Vector3.new(p.X, SEA_Y + 0.02, p.Z) + fwd * (if up then 0.6 else -0.2), fwd)
			if up then
				a.dripAt = now + 0.35 -- wet skin: a few drops run off the back a moment later
			end
		end
		a.prevY = p.Y
		if a.dripAt > 0 and now >= a.dripAt then
			a.dripAt = 0
			if near and p.Y > line then
				self.fx.emit("drip", p + Vector3.new(0, BACK_TOP, 0), fwd)
			end
		end
		-- the fin's wake: while the fin cuts the water, a small trail behind it
		if near and y > Dolphins.CRUISE - 0.12 and y < 0.2 and now >= a.wakeT then
			a.wakeT = now + 0.16 + 0.12 * ((math.sin(t * 7.3 + i) + 1) / 2) -- uneven, so the trail is no row of dots
			self.fx.emit("wake", Vector3.new(p.X, SEA_Y + 0.03, p.Z) - fwd * 0.2 + right * 0.08 * math.sin(t * 5.1), fwd)
		end
		-- the body seen through shallow water: clearest while swimming shallow, gone when it is out or deep
		if near then
			local clear = math.clamp((y - a.dive) / (Dolphins.CRUISE - a.dive), 0, 1) * (1 - smooth((y - (Dolphins.BREATH - 0.05)) / 0.15))
			local tr = 1 - (1 - Dolphins.SHAPE.clearest) * clear
			if tr < 0.98 then
				a.shape.Transparency = tr
				a.shape.CFrame = CFrame.lookAt(Vector3.new(p.X, SEA_Y + 0.09, p.Z), Vector3.new(p.X, SEA_Y + 0.09, p.Z) + fwd)
				a.shapeOn = true
			else
				hideShape(a)
			end
		else
			hideShape(a)
		end
		local cf = CFrame.lookAt(p, p + fwd) * CFrame.Angles(a.pitch, 0, 0) * CFrame.Angles(0, 0, roll)
		local rig = if which == 0 then a.rig0 else a.rig1
		rig:place(cf)
		if p.Y < SEA_Y - 0.9 then
			continue -- fully under the opaque sea: the body moves, the bones can wait
		end
		-- tail beat: stronger toward the flukes, slower while breathing and in the air
		local freq = if leaping then 0.4 elseif y > Dolphins.BREATH - 0.1 then 1.3 else 2.1
		a.beat += dt * freq * math.pi * 2
		local s = math.sin(a.beat)
		local function pitchBone(name: string, amp: number, lag: number)
			rig:pose(name, CFrame.Angles(math.sin(a.beat - lag) * amp, 0, 0))
		end
		pitchBone("Dol_Head", math.rad(1.5), 0)
		pitchBone("Dol_Spine", math.rad(3), 0.4)
		pitchBone("Dol_Tail1", math.rad(4), 0.9)
		pitchBone("Dol_Tail2", math.rad(7), 1.4)
		pitchBone("Dol_Fluke", math.rad(12), 2.0)
		rig:pose("Dol_PecL", CFrame.Angles(0, 0, math.rad(6) * s))
		rig:pose("Dol_PecR", CFrame.Angles(0, 0, -math.rad(6) * s))
	end
end

function Dolphins.shown(self: any): number
	local n = 0
	for _, a in self.animals do
		if a.shown >= 0 then
			n += 1
		end
	end
	return n
end

function Dolphins.destroy(self: any)
	for _, a in self.animals do
		self.pool.give("Dolphin0", a.rig0)
		self.pool.give("Dolphin1", a.rig1)
		a.shape:Destroy()
	end
	self.animals = {}
	self.plans = {}
end

return Dolphins
