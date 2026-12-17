--!strict
-- Fish (Q27 living world, Q29 readability pass): a school of small coastal fish (herring / sprat) in a cove's or
-- reef's shallows. The whole school is ONE skinned MeshPart (24 fish, one bone each): every fish keeps its own place,
-- wobble and tail beat, and a turn ripples through the school. The sea is opaque, so the school swims just at the
-- surface, half transparent and dark-backed: fish seen through the water without a costly see-through sea.
-- Q29 (owners' Q28 review: "readable as a collective phenomenon at realistic close zoom", not only 3 studs away):
--   * the school drifts along the shore (a long loop that follows the coast's direction) and turns back now and then;
--   * it spreads and gathers slowly (density changes), and draws together in a turn, never on a rigid grid;
--   * brief silver flashes where single fish turn their flanks to the light (more in a turn), never a glow;
--   * now and then it swims a little shallower (clearer) or deeper (fainter);
--   * the shoal's shade: one soft dark patch under the fish, as a shoal looks from above (Studio 17 Dec: at 22 studs
--     the fish alone read as a few scattered dots).
-- Only beside coves and reefs (AmbientPlan.schools), only on close inspection (AmbientLive.FISH_ZOOM).

local AmbientPlan = require(script.Parent.AmbientPlan)
local WhaleFx = require(script.Parent.Parent.Whale.WhaleFx)

local Fish = {}
Fish.__index = Fish

Fish.Y = 0.03 -- just above the sea plane
Fish.TRANSPARENCY = 0.45
Fish.SPREAD = 2.3 -- the school drawn this much wider than the model (1 x 2.4 studs): about 2.4 x 5.5 studs
Fish.SHADE = { colour = Color3.fromRGB(8, 20, 24), size = Vector3.new(3.6, 0.05, 6.8) }
Fish.GLINT_NEAR = 75 -- silver flashes only this close to the camera
local SEA_Y = 0

-- centre: the island's centre (the loop follows that coast); fx: AmbientLive's emitter (silver flashes)
function Fish.new(school: AmbientPlan.School, pool: any, folder: Instance, centre: Vector3?, fx: any?)
	local self = setmetatable({}, Fish) :: any
	self.school = school
	self.fx = fx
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
	-- each fish's rest place in the school's own frame (bones back at rest first: a pooled rig may still be posed)
	local pivot = m:GetPivot()
	self.rest = {}
	for i, name in names do
		local b = self.rig.bones[name]
		b.Transform = CFrame.identity
		self.rig.last[name] = nil
		local p = self.rig.bodyInv * pivot:PointToObjectSpace(b.WorldPosition)
		self.rest[i] = Vector3.new(p.X, 0, p.Z)
	end
	self.phase = {}
	for i = 1, #names do
		self.phase[i] = self.r() * 6.28
	end
	-- the loop: long along the coast, short across it
	local out = if centre then Vector3.new(school.x - centre.X, 0, school.z - centre.Z) else Vector3.new(1, 0, 0)
	out = if out.Magnitude > 0.01 then out.Unit else Vector3.xAxis
	self.along = Vector3.new(-out.Z, 0, out.X)
	self.out = out
	self.a = self.r() * math.pi * 2 -- angle on the loop
	self.dir = if self.r() < 0.5 then 1 else -1
	self.w = 0.2 -- radians a second around the loop
	self.turnAt = 10 + self.r() * 15
	self.rl, self.rs = 3.4 + self.r() * 1.4, 0.9 + self.r() * 0.5
	self.seed = school.seed % 1000
	self.model = m
	self.part = m:FindFirstChildWhichIsA("MeshPart", true)
	self.tr = Fish.TRANSPARENCY
	m.Parent = folder
	local shade = Instance.new("Part")
	shade.Name = "FishShade"
	shade.Anchored, shade.CanCollide, shade.CanQuery, shade.CanTouch = true, false, false, false
	shade.CastShadow = false
	shade.Transparency = 1
	shade.Size = Fish.SHADE.size
	local d = Instance.new("Decal")
	d.Face = Enum.NormalId.Top
	d.Texture = WhaleFx.TEXTURES.mist
	d.Color3 = Fish.SHADE.colour
	d.Transparency = 0.7
	d.Parent = shade
	shade.CFrame = CFrame.new(school.x, SEA_Y + 0.015, school.z)
	shade.Parent = folder
	self.shade, self.shadeDecal = shade, d
	return self
end

function Fish.update(self: any, now: number, dt: number, cam: Vector3)
	self.turnAt -= dt
	if self.turnAt <= 0 then
		self.dir = -self.dir
		self.turnAt = 12 + self.r() * 14
	end
	self.w += (self.dir * 0.2 - self.w) * math.min(1, dt * 0.8) -- turning back is gradual
	self.a += self.w * dt
	local s = self.school
	local ca, sa = math.cos(self.a), math.sin(self.a)
	local c = Vector3.new(s.x, 0, s.z) + self.along * ca * self.rl + self.out * sa * self.rs
	local v = (self.along * -sa * self.rl + self.out * ca * self.rs) * self.w
	if v.Magnitude < 1e-3 then
		v = self.along
	end
	local p = Vector3.new(c.X, SEA_Y + Fish.Y, c.Z)
	local look = CFrame.lookAt(p, p + Vector3.new(v.X, 0, v.Z))
	self.rig:place(look)
	self.shade.CFrame = look * CFrame.new(0, Fish.Y * -0.5, 0)
	self.frame = (self.frame or 0) + 1
	if self.frame % 3 ~= 0 then
		return -- the fish themselves move 20 times a second; the school glides every frame
	end
	local turning = math.clamp((self.dir * 0.2 - self.w) * 3, -1, 1)
	-- density: the school spreads and gathers slowly and draws together in a turn
	local spread = Fish.SPREAD + 0.4 * math.sin(now * 0.21 + self.seed) - 0.35 * math.abs(turning)
	-- depth: now and then a little shallower (clearer) or deeper (fainter)
	local tr = 0.36 + 0.24 * (0.5 + 0.5 * math.sin(now * 0.13 + self.seed * 2.1))
	if self.part and math.abs(tr - self.tr) > 0.02 then
		self.tr = tr
		self.part.Transparency = tr
		self.shadeDecal.Transparency = 0.62 + (tr - 0.36) * 0.75
	end
	for i, name in self.names do
		local ph = self.phase[i]
		local wob = Vector3.new(math.sin(now * 0.9 + ph) * 0.09, 0, math.sin(now * 0.7 + ph * 1.3) * 0.12)
		local lag = turning * math.sin(i * 0.4) * 0.6 -- the turn ripples through the school
		local yaw = math.sin(now * 9 + ph) * 0.22 + lag
		self.rig:pose(name, CFrame.new(self.rest[i] * (spread - 1) + wob) * CFrame.Angles(0, yaw, 0))
	end
	-- silver flashes: a single fish turning its flank to the light, more in a turn
	local fx = self.fx
	if fx and (cam - p).Magnitude < Fish.GLINT_NEAR and self.r() < 0.1 + 0.5 * math.abs(turning) then
		local name = self.names[1 + math.floor(self.r() * #self.names)]
		local b = self.rig.bones[name]
		if b then
			fx.emit("glint", b.WorldPosition + Vector3.new(0, 0.05, 0), Vector3.yAxis)
		end
	end
end

function Fish.destroy(self: any)
	self.shade:Destroy()
	if self.part then
		self.part.Transparency = Fish.TRANSPARENCY
	end
	self.pool.give("FishSchool", self.rig)
end

return Fish
