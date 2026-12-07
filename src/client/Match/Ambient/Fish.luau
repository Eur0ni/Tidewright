--!strict
-- Fish (Q27 living world): a school of small coastal fish (herring / sprat) in a cove's or reef's shallows, seen only
-- on close inspection. The whole school is ONE skinned MeshPart (24 fish, one bone each): the school drifts along a
-- slow loop and now and then turns back; every fish keeps its own place, wobble and tail beat, and the turn ripples
-- through the school. The sea is opaque, so the school swims just at the surface, half transparent and dark-backed:
-- it reads as fish seen through the water without a costly see-through sea.

local AmbientPlan = require(script.Parent.AmbientPlan)

local Fish = {}
Fish.__index = Fish

Fish.Y = 0.03 -- just above the sea plane
Fish.TRANSPARENCY = 0.45
local SEA_Y = 0

function Fish.new(school: AmbientPlan.School, pool: any, folder: Instance)
	local self = setmetatable({}, Fish) :: any
	self.school = school
	self.r = AmbientPlan.rng(school.seed)
	self.rig = pool.take("FishSchool")
	self.pool = pool
	local m = self.rig.model
	local names = {}
	for name in self.rig.bones do
		if name ~= "Fish_Root" then
			table.insert(names, name)
		end
	end
	table.sort(names)
	self.names = names
	self.phase = {}
	for i = 1, #names do
		self.phase[i] = self.r() * 6.28
	end
	self.a = self.r() * math.pi * 2 -- angle on the loop
	self.dir = if self.r() < 0.5 then 1 else -1
	self.w = 0.22 -- radians a second around the loop
	self.turnAt = 10 + self.r() * 15
	self.rx, self.rz = 2.2 + self.r() * 1.2, 1.3 + self.r() * 0.8
	self.model = m
	m.Parent = folder
	return self
end

function Fish.update(self: any, now: number, dt: number, cam: Vector3)
	self.turnAt -= dt
	if self.turnAt <= 0 then
		self.dir = -self.dir
		self.turnAt = 12 + self.r() * 14
	end
	self.w += (self.dir * 0.22 - self.w) * math.min(1, dt * 0.8) -- turning back is gradual
	self.a += self.w * dt
	local s = self.school
	local cx, cz = s.x + math.cos(self.a) * self.rx, s.z + math.sin(self.a) * self.rz
	local tx, tz = -math.sin(self.a) * self.rx * self.w, math.cos(self.a) * self.rz * self.w
	local spd = math.sqrt(tx * tx + tz * tz)
	if spd < 1e-3 then
		tx, tz, spd = 0, 1, 1
	end
	local p = Vector3.new(cx, SEA_Y + Fish.Y, cz)
	self.rig:place(CFrame.lookAt(p, p + Vector3.new(tx, 0, tz)))
	self.frame = (self.frame or 0) + 1
	if self.frame % 3 ~= 0 then
		return -- the fish themselves move 20 times a second; the school glides every frame
	end
	local turning = math.clamp((self.dir * 0.22 - self.w) * 3, -1, 1)
	for i, name in self.names do
		local ph = self.phase[i]
		local wob = Vector3.new(math.sin(now * 0.9 + ph) * 0.06, 0, math.sin(now * 0.7 + ph * 1.3) * 0.08)
		local lag = turning * math.sin(i * 0.4) * 0.6 -- the turn ripples through the school
		local yaw = math.sin(now * 9 + ph) * 0.22 + lag
		self.rig:pose(name, CFrame.new(wob) * CFrame.Angles(0, yaw, 0))
	end
end

function Fish.destroy(self: any)
	self.pool.give("FishSchool", self.rig)
end

return Fish
