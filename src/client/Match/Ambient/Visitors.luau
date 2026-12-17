--!strict
-- Visitors (Q27 living world): the uncommon big animals, one at a time (AmbientPlan.visitorAt). Client only, decorative.
-- - Humpback whale (8.3 studs): long slow breaths: it blows a misty spout, rolls its back and small fin through the
--   surface and sinks again; now and then (two visits in five) one breach, most of the body out, turning onto its
--   side and falling back in a big splash; it leaves with a fluke-up dive.
-- - Basking shark (5.1 studs): cruises just under the surface, slow, so only the tall dorsal fin and the tip of the
--   tail cut the water, swinging gently side to side.
-- No collisions, no clicks, nothing replicated; it never comes near an island (AmbientPlan keeps 14 studs).
-- Q29 (owners' Q28 review of clip 10): the breach splash starts when the flank actually meets the water and runs
-- along the body, heavier on the side it falls to and ahead of it (no white ring round one point); the foam that
-- lingers is a broken, body-long slick; the flukes make their own smaller wash where they go under. The blow comes
-- from the blowholes' real position and only when they are out of the water on a surfacing breath. The flippers
-- spread as it leaves the water and fold as it falls. The shark's fin and tail tip leave a small trailing wake.

local AmbientPlan = require(script.Parent.AmbientPlan)

local Visitors = {}
Visitors.__index = Visitors

Visitors.FAR = 360 -- studs from the camera: beyond this nothing is drawn or moved
Visitors.FX_NEAR = 260 -- splashes only this close
Visitors.ALONG = { -3.4, -1.7, 0, 1.7, 3.4 } -- the humpback's centre line, snout (-) to tail stock (+), studs
Visitors.IMPACT = { 0.7, 1.0, 0.95, 0.7, 0.5 } -- how heavy the splash is where each of them hits the water
Visitors.WAKE_NEAR = 140 -- the shark's fin wake only this close (the gameplay camera's 30-140 studs)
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
		local cf = CFrame.lookAt(pos, pos + fwd) * CFrame.Angles(self.pitch, 0, 0) * CFrame.Angles(0, 0, self.roll)
		rig:place(cf)
		local cyc = math.floor((now + self.phase) / self.period)
		local inBreach = v.breach > 0 and now >= v.breach - 1.5 and now < v.breach + 9
		-- the blow: from the blowholes (on top, about a quarter of the length behind the snout), only once they are out
		-- of the water on a surfacing breath, never during or just after a breach; an upright bushy plume
		local hole = cf:PointToWorldSpace(Vector3.new(0, 1.0, -1.9))
		if blowing and not inBreach and self.blown ~= cyc and dist < 220 and hole.Y > SEA_Y - 0.05 then
			self.blown = cyc
			self.fx.emit("blow", Vector3.new(hole.X, math.max(hole.Y, SEA_Y + 0.15), hole.Z), fwd)
			self.fx.emit("surface", Vector3.new(hole.X, SEA_Y + 0.05, hole.Z), fwd)
		end
		if inBreach and dist < Visitors.FX_NEAR then
			-- Q29 (Studio check 17 Dec: a steep breach never lifts the whole body clear, so "all out / back in" never
			-- happened and nothing splashed): five points along the body's centre line, each with its own moment of
			-- crossing the surface. Rising (snout first): the water heaves up where the body comes out. Falling (the
			-- body comes down tail first and on its side): the splash where each part hits, heaviest at the chest,
			-- thrown outward toward the side it falls to, with broken foam left along the body.
			local up = cf.UpVector
			local side = Vector3.new(up.X, 0, up.Z)
			side = if side.Magnitude > 0.05 then side.Unit else fwd:Cross(Vector3.yAxis)
			local k = now - v.breach
			self.prevAlong = self.prevAlong or {}
			local r = self.breachR or AmbientPlan.rng(v.seed + 5)
			self.breachR = r
			for i, zz in Visitors.ALONG do
				local p = cf:PointToWorldSpace(Vector3.new(0, 0, zz))
				local was = self.prevAlong[i]
				self.prevAlong[i] = p.Y
				if was then
					if was < SEA_Y and p.Y >= SEA_Y and k > -0.5 and k < 1.6 then
						self.fx.emit(if i <= 2 then "displace" else "surface", Vector3.new(p.X, SEA_Y + 0.05, p.Z), fwd, if i == 1 then 1 else 0.6)
					elseif was >= SEA_Y and p.Y < SEA_Y and k > 1.3 and k < 4 then
						local q = p + side * (0.5 + 0.8 * r())
						local w = Visitors.IMPACT[i]
						self.fx.emit("impact", Vector3.new(q.X, SEA_Y + 0.05, q.Z), (fwd * 0.45 + side * 0.55).Unit, w)
						if w > 0.9 or r() < 0.25 then
							local q2 = q + side * (r() - 0.3) * 1.4 + fwd * (r() - 0.5) * 1.0
							self.fx.emit("slick", Vector3.new(q2.X, SEA_Y + 0.05, q2.Z), fwd)
						end
					end
				end
			end
			-- the flukes go under last: their own, smaller wash
			local fluke = cf:PointToWorldSpace(Vector3.new(0, 0, 3.9))
			if k > 1.3 and (self.prevFluke or fluke.Y) >= SEA_Y and fluke.Y < SEA_Y and not self.flukeDone then
				self.flukeDone = true
				self.fx.emit("wash", Vector3.new(fluke.X, SEA_Y + 0.05, fluke.Z), fwd)
			end
			self.prevFluke = fluke.Y
		elseif not inBreach then
			self.prevAlong, self.flukeDone, self.prevFluke, self.breachR = nil, nil, nil, nil
		end
		self.prevY = y
		if pos.Y < SEA_Y - 3 then
			return -- deep under the opaque sea: no bones
		end
		self.beat += dt * 0.55 * math.pi * 2
		local b = self.beat
		-- in a breach the long flippers spread wide as it leaves the water and fold back as it falls; the tail stays
		-- heavy and slow (a third of the swimming beat)
		local spread = 0
		local tailAmp = 1
		if inBreach then
			local k = now - v.breach
			spread = if k < 0 then 0.3 * (k + 1.5) / 1.5 elseif k < 1.3 then 0.3 + 0.7 * (k / 1.3) elseif k < 2.6 then 1 - 0.6 * ((k - 1.3) / 1.3) else math.max(0, 0.4 - (k - 2.6) * 0.3)
			tailAmp = 0.35
		end
		pitch(rig, "Hump_Spine", math.sin(b - 0.3) * math.rad(2) * tailAmp)
		pitch(rig, "Hump_Tail1", math.sin(b - 0.8) * math.rad(4) * tailAmp)
		pitch(rig, "Hump_Tail2", math.sin(b - 1.3) * math.rad(7) * tailAmp)
		pitch(rig, "Hump_Fluke", math.sin(b - 1.9) * math.rad(12) * tailAmp)
		local flap = math.rad(8) * math.sin(b * 0.5) * (1 - spread) + math.rad(38) * spread
		rig:pose("Hump_PecL", CFrame.Angles(0, 0, flap))
		rig:pose("Hump_PecR", CFrame.Angles(0, 0, -flap))
	else
		-- just under the surface: the dorsal fin's top and the tail's upper lobe show; deeper at the ends
		local depth = 0.72 + (if life < 6 then (6 - life) * 0.4 else 0)
		self.beat += dt * 0.7 * math.pi * 2
		local b = self.beat
		local sway = math.sin(b) * math.rad(3)
		local pos = Vector3.new(x, SEA_Y - depth, z)
		local cf = CFrame.lookAt(pos, pos + fwd) * CFrame.Angles(0, sway * 0.4, 0)
		rig:place(cf)
		if depth > 2.5 then
			return
		end
		-- Q29: the fin and the tail tip cut the water: a small trailing wake behind each (faint, never a white streak)
		if depth < 0.9 and dist < Visitors.WAKE_NEAR and now >= (self.wakeT or 0) then
			self.wakeT = now + 0.26 + 0.1 * math.sin(now * 3.7)
			local fin = cf:PointToWorldSpace(Vector3.new(0, 0, -0.35))
			self.fx.emit("wake", Vector3.new(fin.X, SEA_Y + 0.03, fin.Z), fwd)
			self.tailN = (self.tailN or 0) + 1
			if self.tailN % 3 == 0 then
				local tip = cf:PointToWorldSpace(Vector3.new(math.sin(b - 2.1) * 0.35, 0, 2.3))
				self.fx.emit("wake", Vector3.new(tip.X, SEA_Y + 0.03, tip.Z), fwd)
			end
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
