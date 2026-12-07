--!strict
-- Dolphins (Q27 living world): one pod of 3-5 bottlenose dolphins swimming an arc of open water (AmbientPlan),
-- client only and decorative. Each animal keeps its own spacing, breathing rhythm and tail beat; it rises to breathe
-- (back and fin break the surface), dives, and now and then jumps a short arc. The opaque sea hides them under water.
-- If the pod passes close to a moving ship it may run alongside it for a while (this client only), then leaves.
-- Geometry LOD: the detailed body near the camera, the light one further out, nothing past FAR. Animation LOD: the
-- light body is moved every other frame.

local Workspace = game:GetService("Workspace")

local AmbientPlan = require(script.Parent.AmbientPlan)

local Dolphins = {}
Dolphins.__index = Dolphins

Dolphins.NEAR = 80 -- studs from the camera: the detailed body
Dolphins.FAR = 300 -- beyond this nothing is drawn or moved
Dolphins.DEPTH = 0.85 -- swimming depth of the body's centre (the sea is opaque: hidden)
Dolphins.SCALE = 1.6 -- of the 1.66-stud model: 2.7 studs, readable from the strategy camera (the whale is 10.5)
local SEA_Y = 0

export type Animal = {
	rig0: any,
	rig1: any,
	shown: number, -- -1 none, 0 detailed, 1 light
	side: number,
	back: number,
	period: number,
	phase: number,
	beat: number,
	prevY: number,
	pitch: number,
	cycle: number,
	jump: boolean,
}

local function noise(t: number, k: number): number
	return math.sin(t * 0.37 + k * 1.7) * 0.6 + math.sin(t * 0.91 + k * 4.1) * 0.4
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
	local r = AmbientPlan.rng(pod.seed)
	for i = 1, pod.count do
		local a: Animal = {
			rig0 = pool.take("Dolphin0"),
			rig1 = pool.take("Dolphin1"),
			shown = -1,
			side = (i - (pod.count + 1) / 2) * 0.95 + (r() - 0.5) * 0.5,
			back = math.abs(i - (pod.count + 1) / 2) * 0.9 + r() * 0.8,
			period = 3.8 + r() * 2.7, -- a travelling pod breathes every few seconds
			phase = r() * 10,
			beat = r() * 6,
			prevY = -1,
			pitch = 0,
			cycle = -1,
			jump = false,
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
			continue
		end
		if which == 1 and (self.frame + i) % 2 == 1 then
			continue -- the light body moves every other frame
		end
		local t = now + a.phase
		local side = a.side + 0.35 * noise(t * 0.4, i)
		local back = a.back + 0.45 * noise(t * 0.3, i + 7)
		local pos = lead - fwd * back + right * side
		-- breathing: a surfacing arc once a period; some arcs are jumps
		local cyc = math.floor(t / a.period)
		if cyc ~= a.cycle then
			a.cycle = cyc
			local rr = AmbientPlan.rng(pod.seed + i * 977 + cyc * 31)
			a.jump = life > 8 and rr() < 0.06 + 0.16 * pod.playful
		end
		local u = (t / a.period) % 1
		local arc = (if a.jump then 1.7 else 1.25) / a.period
		local peak = if a.jump then 1.0 else -0.13 * Dolphins.SCALE -- a breath shows the back and fin, not the whole body
		local depth = Dolphins.DEPTH + (if life < 6 then (6 - life) * 0.3 else 0)
		local y, dy
		if u < arc then
			local k = u / arc
			y = -depth + (depth + peak) * math.sin(math.pi * k)
			dy = (depth + peak) * math.pi * math.cos(math.pi * k) / (arc * a.period)
		else
			y = -depth + 0.05 * math.sin(t * 1.3)
			dy = 0.065 * math.cos(t * 1.3)
		end
		local speed = pod.speed
		local pitch = math.atan2(dy, speed)
		a.pitch += (pitch - a.pitch) * math.min(1, dt * 10)
		local p = Vector3.new(pos.X, SEA_Y + y, pos.Z)
		local line = SEA_Y - 0.12 * Dolphins.SCALE -- the back breaks the surface here
		if (a.prevY < line) ~= (p.Y < line) and dist < Dolphins.NEAR * 1.6 then
			self.fx.emit(if a.jump then "jump" else "breath", Vector3.new(p.X, SEA_Y + 0.02, p.Z) + fwd * 0.4, fwd)
		end
		a.prevY = p.Y
		local cf = CFrame.lookAt(p, p + fwd) * CFrame.Angles(a.pitch, 0, 0)
		local rig = if which == 0 then a.rig0 else a.rig1
		rig:place(cf)
		if p.Y < SEA_Y - 0.62 then
			continue -- fully under the opaque sea: the body moves, the bones can wait
		end
		-- tail beat: stronger toward the flukes, slower while breathing and in the air
		local freq = if u < arc then (if a.jump then 0.4 else 1.3) else 2.1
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
	end
	self.animals = {}
end

return Dolphins
