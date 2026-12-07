--!strict
-- Visitors (Q27 living world): the uncommon big animals, one at a time (AmbientPlan.visitorAt). Client only, decorative.
-- - Humpback whale (8.3 studs): long slow breaths: it blows a misty spout, rolls its back and small fin through the
--   surface and sinks again; now and then (two visits in five) one breach, most of the body out, turning onto its
--   side and falling back in a big splash; it leaves with a fluke-up dive.
-- - Basking shark (5.1 studs): cruises just under the surface, slow, so only the tall dorsal fin and the tip of the
--   tail cut the water, swinging gently side to side.
-- No collisions, no clicks, nothing replicated; it never comes near an island (AmbientPlan keeps 14 studs).

local AmbientPlan = require(script.Parent.AmbientPlan)

local Visitors = {}
Visitors.__index = Visitors

Visitors.FAR = 360 -- studs from the camera: beyond this nothing is drawn or moved
local SEA_Y = 0

-- pose helpers ------------------------------------------------------------------------------------------------------

local function pitch(rig: any, name: string, a: number)
	rig:pose(name, CFrame.Angles(a, 0, 0))
end

local function yaw(rig: any, name: string, a: number)
	rig:pose(name, CFrame.Angles(0, a, 0))
end

function Visitors.new(v: AmbientPlan.Visitor, pool: any, folder: Instance, fx: any)
	local self = setmetatable({}, Visitors) :: any
	self.v = v
	self.pool = pool
	self.fx = fx
	self.folder = folder
	self.name = if v.kind == "humpback" then "Humpback" else "BaskingShark"
	self.rig = pool.take(self.name)
	self.shown = false
	self.beat = 0
	self.pitch = 0
	self.roll = 0
	self.prevY = -5
	self.cycle = -1
	self.blown = -1
	local r = AmbientPlan.rng(v.seed)
	self.period = 11 + r() * 4
	self.phase = r() * 10
	return self
end

local function show(self: any, on: boolean)
	if self.shown ~= on then
		if on then
			self.rig.model.Parent = self.folder
		else
			self.pool.park(self.rig) -- Q28: parked under the sea, not taken out of the world (~2.5 ms each time)
		end
		self.shown = on
	end
end

-- the humpback's height, pitch and roll at time t (seconds since the visit began), and whether it is blowing now
local function humpback(self: any, now: number, life: number): (number, number, number, boolean)
	local v = self.v
	-- the breach: 0-1.3 s rising steeply, 1.3-2.6 s turning onto its side and falling back
	if v.breach > 0 and now >= v.breach - 1.5 and now < v.breach + 3.2 then
		local k = now - v.breach
		if k < 0 then -- the run-up: deep and pointing up
			local q = (k + 1.5) / 1.5
			return -3.2 + 0.6 * q, math.rad(30 + 40 * q), 0, false
		elseif k < 1.3 then
			local q = k / 1.3
			return -2.6 + 5.4 * math.sin(q * math.pi / 2), math.rad(70 - 8 * q), math.rad(85) * q, false
		elseif k < 2.6 then
			local q = (k - 1.3) / 1.3
			return 2.8 - 5.4 * q * q, math.rad(62 - 50 * q), math.rad(85 + 15 * q), false
		else
			local q = (k - 2.6) / 0.6
			return -2.6 + 0.8 * q, math.rad(12 - 12 * q), math.rad(100) * (1 - q), false
		end
	end
	-- the last dive: nose down, the flukes lift clear of the water, then gone
	local left = v.stop - now
	if left < 9 then
		local q = math.clamp((9 - left) / 5, 0, 1)
		local sink = math.clamp((5 - left) / 5, 0, 1)
		return -0.55 - 0.3 * q - 5 * sink * sink, -math.rad(68) * q * q, 0, false
	end
	-- breathing: surface for ~3 s every period: back and fin roll through, a blow at the start
	local t = now + self.phase
	local u = (t / self.period) % 1
	local arc = 3.2 / self.period
	local depth = 2.2 + (if life < 8 then (8 - life) * 0.5 else 0)
	if u < arc then
		local k = u / arc
		local y = -depth + (depth - 0.5) * math.sin(math.pi * math.min(1, k * 1.25))
		return y, math.rad(9) * math.cos(math.pi * k), 0, k < 0.35
	end
	return -depth + 0.1 * math.sin(t * 0.7), 0, 0, false
end

function Visitors.update(self: any, now: number, dt: number, cam: Vector3)
	local v = self.v
	local x, z, heading = AmbientPlan.routeAt(v :: any, now)
	local dist = (cam - Vector3.new(x, 0, z)).Magnitude
	local life = math.min(now - v.start, v.stop - now)
	show(self, dist < Visitors.FAR and life >= 0)
	if not self.shown then
		return
	end
	local fwd = Vector3.new(math.sin(heading), 0, math.cos(heading))
	local rig = self.rig
	if v.kind == "humpback" then
		local y, p, roll, blowing = humpback(self, now, life)
		self.pitch += (p - self.pitch) * math.min(1, dt * 6)
		self.roll += (roll - self.roll) * math.min(1, dt * 6)
		local pos = Vector3.new(x, SEA_Y + y, z)
		rig:place(CFrame.lookAt(pos, pos + fwd) * CFrame.Angles(self.pitch, 0, 0) * CFrame.Angles(0, 0, self.roll))
		local cyc = math.floor((now + self.phase) / self.period)
		-- Q28: the blow comes from the blowholes (about a quarter of the length behind the snout, on top), as the back
		-- first breaks the surface; an upright bushy plume (AmbientLive's Plume, as the sperm whale's spout)
		if blowing and self.blown ~= cyc and dist < 220 and pos.Y > SEA_Y - 1.4 then
			self.blown = cyc
			self.fx.emit("blow", Vector3.new(x, SEA_Y + 0.3, z) + fwd * 1.85, fwd)
			self.fx.emit("surface", Vector3.new(x, SEA_Y + 0.05, z) + fwd * 1.2, fwd)
		end
		-- the breach: water heaved up as it leaves the sea, a heavy splash as it falls back on its side, foam that
		-- lingers and breaks up, then a smaller wash where the flukes go under
		local line = SEA_Y - 0.4
		local crossing = (self.prevY < line) ~= (pos.Y < line)
		if crossing and dist < 260 and math.abs(self.roll) > 0.15 then
			if pos.Y > self.prevY then
				self.fx.emit("displace", Vector3.new(x, SEA_Y + 0.05, z) + fwd * 1.5, fwd)
			else
				self.fx.emit("reentry", Vector3.new(x, SEA_Y + 0.05, z), fwd)
				self.washAt = now + 0.7
			end
		end
		if self.washAt and now >= self.washAt then
			self.washAt = nil
			self.fx.emit("breach", Vector3.new(x, SEA_Y + 0.05, z) - fwd * 3, fwd)
		end
		self.prevY = pos.Y
		if pos.Y < SEA_Y - 3 then
			return -- deep under the opaque sea: no bones
		end
		self.beat += dt * 0.55 * math.pi * 2
		local b = self.beat
		pitch(rig, "Hump_Spine", math.sin(b - 0.3) * math.rad(2))
		pitch(rig, "Hump_Tail1", math.sin(b - 0.8) * math.rad(4))
		pitch(rig, "Hump_Tail2", math.sin(b - 1.3) * math.rad(7))
		pitch(rig, "Hump_Fluke", math.sin(b - 1.9) * math.rad(12))
		local flap = math.rad(8) * math.sin(b * 0.5)
		rig:pose("Hump_PecL", CFrame.Angles(0, 0, flap))
		rig:pose("Hump_PecR", CFrame.Angles(0, 0, -flap))
	else
		-- just under the surface: the dorsal fin's top and the tail's upper lobe show; deeper at the ends
		local depth = 0.72 + (if life < 6 then (6 - life) * 0.4 else 0)
		self.beat += dt * 0.7 * math.pi * 2
		local b = self.beat
		local sway = math.sin(b) * math.rad(3)
		local pos = Vector3.new(x, SEA_Y - depth, z)
		rig:place(CFrame.lookAt(pos, pos + fwd) * CFrame.Angles(0, sway * 0.4, 0))
		if depth > 2.5 then
			return
		end
		yaw(rig, "Shark_Head", -sway * 0.6)
		yaw(rig, "Shark_Spine", math.sin(b - 0.5) * math.rad(4))
		yaw(rig, "Shark_Tail1", math.sin(b - 1.0) * math.rad(7))
		yaw(rig, "Shark_Tail2", math.sin(b - 1.5) * math.rad(10))
		yaw(rig, "Shark_Caudal", math.sin(b - 2.1) * math.rad(15))
	end
end

-- where the visitor is now (Studio follow camera)
function Visitors.where(self: any, now: number): Vector3
	local x, z = AmbientPlan.routeAt(self.v :: any, now)
	return Vector3.new(x, 0, z)
end

function Visitors.destroy(self: any)
	self.pool.give(self.name, self.rig)
end

return Visitors
