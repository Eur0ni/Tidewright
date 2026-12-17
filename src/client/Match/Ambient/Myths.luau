--!strict
-- Myths (Q27 Phase 6, DEVELOPMENT ONLY): a glimpse of the Kraken or the Sea Serpent far out at the bay's edge
-- (MythPlan). AmbientLive runs this only when the dev switches are on AND Workspace.DevMyths == true (off by default,
-- even in dev builds); public players never see it. Studio: DevMythNow = "kraken" / "serpent" starts one now at the
-- clear edge spot toward the camera's focus.
-- What it may do: rise, move a little, sink again, with splashes. What it never does: attack, come near a lane, ring,
-- island or ship, move or lock the camera, show a cutscene or any text, or reveal anything about the match.
--
-- Kraken (v4 geometry, Q29 encounter in stages; the owners' Q28 review: "disconnected brown curves" -> "enormous
-- submerged mass"): it comes in from the open sea under the surface:
--   1. a slight disturbance travels across the water toward the spot;
--   2. a dim dark mass shows under the surface if you look closely (one flat dark oval: the sea is opaque);
--   3. ONE heavy arm breaks the surface in a slow, low arch;
--   4. smaller arms follow at different times and heights (one only curls its tip out), all on one side;
--   5. the main arm curls at the tip and slides back under with weight (slow start, slow end);
--   6. broken foam lingers where the arms went down, the mass fades and the sea settles.
-- The mantle never surfaces (Q28: a hump in a ring of arms read as a spider). Roots thick, tips tapered (the model).
-- Sea Serpent (v3 geometry, Q29 animation; the owners' Q28 review: "too regular, evenly spaced waves"): it swims
-- head first and the body follows the head's own path, so every move starts at the head and reaches the tail later;
-- the head's path rises and dips irregularly, its swimming depth and the size of its undulations change slowly, it
-- turns and banks gently. Sometimes three humps break the surface, sometimes one, sometimes only the head. Small wakes
-- where the body cuts the surface; it enters and leaves head first.

local Workspace = game:GetService("Workspace")

local MythPlan = require(script.Parent.MythPlan)
local WhaleFx = require(script.Parent.Parent.Whale.WhaleFx)

local Myths = {}
Myths.__index = Myths

local SEA_Y = 0
Myths.RISE = 3.5 -- seconds to surface and to sink

local function ease(x: number): number
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end

local function wrap(a: number): number
	return (a + math.pi) % (2 * math.pi) - math.pi
end

-- a dim shape seen through the surface: the soft mist picture tinted dark on an invisible flat part (Q29: a flat dark
-- oval had a hard edge and read as a hole in the sea)
local function softShape(size: Vector3, colour: Color3, folder: Instance): (BasePart, Decal)
	local p = Instance.new("Part")
	p.Name = "MythShape"
	p.Anchored, p.CanCollide, p.CanQuery, p.CanTouch = true, false, false, false
	p.CastShadow = false
	p.Transparency = 1
	p.Size = size
	local d = Instance.new("Decal")
	d.Face = Enum.NormalId.Top
	d.Texture = WhaleFx.TEXTURES.mist
	d.Color3 = colour
	d.Transparency = 1
	d.Parent = p
	p.CFrame = CFrame.new(0, -2000, 0)
	p.Parent = folder
	return p, d
end

-- ---------------------------------------------------------------------------------------------------- the serpent
Myths.SERPENT = { speed = 2.2, length = 30, step = 0.1 }
local SRP_NAMES = { "Srp_Head" }
for j = 1, 18 do
	table.insert(SRP_NAMES, string.format("Srp_%02d", j))
end
-- distance of each bone behind the head (studs, measured on the imported rig: head 1.8, then 1.518 a bone)
local SRP_AT = { 0 }
for j = 1, 18 do
	SRP_AT[j + 1] = 1.8 + (j - 1) * 1.518
end

-- the head's path, worked out once: heading wanders gently, the path is placed so the head passes the spot mid-sighting
local function serpentPath(self: any)
	local s = self.s
	local v = Myths.SERPENT.speed
	local r = MythPlan.rng(s.seed)
	local ph = {}
	for i = 1, 12 do
		ph[i] = r() * math.pi * 2
	end
	self.ph = ph
	local psi0 = math.atan2(-math.sin(s.heading), -math.cos(s.heading))
	local t0 = -(Myths.SERPENT.length / v) - 2
	local t1 = s.dur + 2
	local dt = Myths.SERPENT.step
	local xs, zs = { 0 }, { 0 }
	local x, z = 0, 0
	local n = math.ceil((t1 - t0) / dt)
	local mid = math.floor((s.dur * 0.5 - t0) / dt) + 1
	for i = 1, n do
		local tau = t0 + (i - 1) * dt
		local psi = psi0 + 0.32 * math.sin(0.1 * tau + ph[1]) + 0.14 * math.sin(0.23 * tau + ph[2])
		x += -math.sin(psi) * v * dt
		z += -math.cos(psi) * v * dt
		xs[i + 1], zs[i + 1] = x, z
	end
	local ox, oz = s.x - xs[mid], s.z - zs[mid]
	for i = 1, #xs do
		xs[i] += ox
		zs[i] += oz
	end
	self.path = { xs = xs, zs = zs, t0 = t0, dt = dt }
end

local function pathAt(self: any, tau: number): (number, number)
	local p = self.path
	local f = (tau - p.t0) / p.dt + 1
	local i = math.clamp(math.floor(f), 1, #p.xs - 1)
	local k = math.clamp(f - i, 0, 1)
	return p.xs[i] + (p.xs[i + 1] - p.xs[i]) * k, p.zs[i] + (p.zs[i + 1] - p.zs[i]) * k
end

-- the centre line's height s studs behind the head at time t: the head's own vertical path, delayed by s / speed
local function serpentHeight(self: any, s_: number, t: number): number
	local ph = self.ph
	local tau = t - s_ / Myths.SERPENT.speed
	local w = 0.62 * math.sin(1.2 * tau + ph[3]) + 0.28 * math.sin(2.05 * tau + ph[4]) + 0.22 * math.sin(0.47 * tau + ph[5])
	local amp = 1.15 + 0.4 * math.sin(0.19 * tau + ph[6])
	local depth = -1.0 + 0.42 * math.sin(0.13 * tau + ph[7])
	local dur = self.s.dur
	local fade = ease(tau / 4.5) * ease((dur - 3 - tau) / 4.5) -- head first in, head first out
	local h = depth + amp * w * (1 - 0.3 * s_ / Myths.SERPENT.length)
	h -= 0.035 * math.max(0, s_ - 16) -- the tail runs a little deeper
	h -= (1 - fade) * 4.5
	if s_ < 4 then -- now and then the head lifts for a look
		h += 0.55 * math.max(0, math.sin(0.36 * t + ph[8])) ^ 6 * (1 - s_ / 4)
	end
	return h
end

local function serpent(self: any, now: number, t: number)
	local rig = self.rig
	local v = Myths.SERPENT.speed
	-- every bone's point on the path and height
	local pts = {}
	for j = 1, #SRP_AT + 1 do
		local sj = if j <= #SRP_AT then SRP_AT[j] else SRP_AT[#SRP_AT] + 1.518
		local x, z = pathAt(self, t - sj / v)
		pts[j] = Vector3.new(x, SEA_Y + serpentHeight(self, sj, t), z)
	end
	-- each segment's heading (psi, about +Y) and pitch (nose up +), from the point behind it to its own point
	local psi, theta = {}, {}
	for j = 1, #SRP_AT do
		local d = pts[j] - pts[j + 1]
		psi[j] = math.atan2(-d.X, -d.Z)
		theta[j] = math.atan2(d.Y, math.sqrt(d.X * d.X + d.Z * d.Z))
	end
	-- banking into the turn
	local x1, z1 = pathAt(self, t - 0.5)
	local x2, z2 = pathAt(self, t + 0.5)
	local turn = wrap(math.atan2(-(x2 - pts[1].X), -(z2 - pts[1].Z)) - math.atan2(-(pts[1].X - x1), -(pts[1].Z - z1)))
	local roll = math.clamp(-turn * 1.6, -0.14, 0.14)
	rig:place(CFrame.new(pts[1]) * CFrame.Angles(0, psi[1], 0) * CFrame.Angles(0, 0, roll))
	for j, name in SRP_NAMES do
		local dPitch = if j == 1 then theta[1] else theta[j] - theta[j - 1]
		local dYaw = if j == 1 then 0 else wrap(psi[j] - psi[j - 1])
		rig:pose(name, CFrame.Angles(dPitch, dYaw, 0))
	end
	-- small splashes where the head enters or leaves the water, and short wakes where the body cuts the surface
	local headY = pts[1].Y
	local line = SEA_Y - 0.35
	if self.headPrev and (self.headPrev < line) ~= (headY < line) then
		self.fx.emit("slip", Vector3.new(pts[1].X, SEA_Y + 0.05, pts[1].Z), Vector3.yAxis)
	end
	self.headPrev = headY
	if now >= (self.wakeT or 0) then
		self.wakeT = now + 0.24
		-- the body slides through the same hole the head made: one wake there every ~0.7 s, not one per bone (they
		-- stacked into a bright white dot, Studio 17 Dec)
		self.recent = self.recent or {}
		local keep = {}
		for _, r in self.recent do
			if now - r.t < 0.7 then
				table.insert(keep, r)
			end
		end
		self.recent = keep
		local n = 0
		for j = 1, #SRP_AT do
			local a, b = pts[j].Y - line, pts[j + 1].Y - line
			if (a > 0) ~= (b > 0) and n < 3 then
				n += 1
				local k = a / (a - b)
				local q = pts[j]:Lerp(pts[j + 1], k)
				local fresh = true
				for _, r in self.recent do
					if (r.p - q).Magnitude < 1.2 then
						fresh = false
					end
				end
				if fresh then
					table.insert(self.recent, { p = q, t = now })
					self.fx.emit("wake", Vector3.new(q.X, SEA_Y + 0.03, q.Z), Vector3.yAxis)
				end
			end
		end
	end
end

-- ---------------------------------------------------------------------------------------------------- the kraken
-- Q29: arm poses joint by joint (radians, + = down). Joint 1 is measured from the arm's own rest direction laid level
-- (the import's arms rest at different angles, from 37 degrees up to pointing down), so every arm of a role makes
-- the same shape whichever arm it is. SUNK hangs under the surface; HIGH is the main arm's heavy arch (about 7 studs
-- of arm out of the water, 2.4 high); LOW a smaller arch; TIP only curls its tip out.
Myths.POSE = {
	SUNK = { math.rad(25), math.rad(8), math.rad(4), math.rad(2) },
	HIGH = { math.rad(-50), math.rad(30), math.rad(45), math.rad(35) },
	LOW = { math.rad(-45), math.rad(30), math.rad(45), math.rad(30) },
	TIP = { math.rad(0), math.rad(-15), math.rad(-35), math.rad(75) },
}
Myths.CURL = { 0, math.rad(10), math.rad(30), math.rad(46) } -- the tip curls under as an arm goes back down
-- the head's centre under the surface while the arms are up (measured in Studio: with the body tilted 10 degrees head
-- up the mantle's top stays ~0.5 studs under; arm roots there too, so only the arms' upper parts break the surface)
Myths.KRAKEN_DEPTH = -2.1
Myths.KRAKEN_TILT = math.rad(10)
Myths.APPROACH = 14 -- studs it travels under the surface before the arms come up
Myths.MASS = { colour = Color3.fromRGB(14, 22, 26), clearest = 0.35 } -- the dim, soft-edged shape under the water

-- roles of the four arms that surface: their pose, when it starts up, how long it takes, when it goes back
local KRAKEN_ROLES = {
	{ pose = "HIGH", at = 8.5, rise = 6.5, back = -12.5, sink = 7.5 }, -- the main arm (back < 0: seconds before the end)
	{ pose = "LOW", at = 12.0, rise = 4.6, back = 7.5, sink = 5.0 }, -- (back > 0: seconds after it is fully up)
	{ pose = "TIP", at = 14.6, rise = 4.0, back = 5.0, sink = 4.0 },
	{ pose = "LOW", at = 17.2, rise = 4.6, back = -8.5, sink = 5.5 },
}

local function kraken(self: any, now: number, t: number)
	local s = self.s
	local rig = self.rig
	local left = self.stop - now
	local fwd = Vector3.new(math.sin(s.heading), 0, math.cos(s.heading))
	-- 1. it comes in under the surface from the open sea (fwd faces the bay's middle), rises a little and tilts its
	-- head up while the arms are out, then sinks away
	local come = ease(t / 9)
	local base = Vector3.new(s.x, 0, s.z) - fwd * Myths.APPROACH * (1 - come)
	local engaged = ease((t - 5) / 3) * ease((left - 5) / 4)
	local y = Myths.KRAKEN_DEPTH - 0.9 * (1 - engaged) - 3 * (1 - ease(t / 3)) - 3 * (1 - ease(left / 4))
	local pos = Vector3.new(base.X, SEA_Y + y + 0.08 * math.sin(t * 0.6), base.Z)
	local yaw = math.rad(6) * math.sin(t * 0.21)
	-- the body lies ALONG the bay's edge (Studio 17 Dec: facing the bay's middle, its arms reached toward the viewer and
	-- every arch was seen end-on, as a spike); arms that reach out sideways show their arches in profile
	local along = fwd:Cross(Vector3.yAxis) * self.side
	local body = CFrame.lookAt(pos, pos + along)
	rig:place(body * CFrame.Angles(0, yaw, 0) * CFrame.Angles(Myths.KRAKEN_TILT * engaged, 0, math.rad(2) * math.sin(t * 0.33)))
	if t > 0.5 and t < 9 and now >= (self.rippleT or 0) then
		self.rippleT = now + 0.5
		local q = base + fwd * (2.5 + 1.5 * math.sin(t * 1.7)) + fwd:Cross(Vector3.yAxis) * 2.2 * math.sin(t * 2.3)
		self.fx.emit("wake", Vector3.new(q.X, SEA_Y + 0.03, q.Z), fwd)
	end
	-- 2. the dark mass: there from a few seconds in, clearest while the arms are up, gone as it leaves
	local seen = ease((t - 4) / 5) * ease((left - 4) / 6)
	local mass = self.mass :: BasePart
	local decal = self.massDecal :: Decal
	if seen > 0.01 then
		decal.Transparency = 1 - (1 - Myths.MASS.clearest) * seen
		local at = Vector3.new(pos.X, SEA_Y + 0.06, pos.Z)
		mass.CFrame = CFrame.lookAt(at, at + along) * CFrame.new(0, 0, 0.5)
	elseif decal.Transparency < 1 then
		decal.Transparency = 1
	end
	-- 3-5. the arms
	local sunk = Myths.POSE.SUNK
	for _, arm in self.arms do
		local up, curl = 0, 0
		local role = arm.role
		local shape = sunk
		if role then
			shape = Myths.POSE[role.pose]
			local out = if role.back < 0 then s.dur + role.back else role.at + role.rise + role.back
			local rise = ease((t - role.at) / role.rise)
			local back = ease((t - out) / role.sink) -- smooth both ends: a heavy start and a heavy finish
			up = rise * (1 - back)
			curl = if role.pose == "TIP" then 0 else math.sin(math.pi * math.min(1, back * 1.15)) * 0.6 + back * 0.4
		end
		for j = 1, 4 do
			-- slow, heavy writhing, a wave running out along the arm; more at the tip
			local w = math.sin(t * 0.85 - j * 0.7 + arm.k * 1.7) * math.rad(3 + 3 * j) * (0.35 + 0.65 * up)
			local side = math.sin(t * 0.5 + arm.k * 2.3 + j * 0.5) * math.rad(3 + 2 * j)
			local ang = sunk[j] + (shape[j] - sunk[j]) * up + w + Myths.CURL[j] * curl
			if j == 1 then
				ang += arm.elev -- from the arm's own rest direction to level
			end
			rig:pose(arm.name .. j, CFrame.fromAxisAngle(arm.bend, ang) * CFrame.fromAxisAngle(arm.rad, side))
		end
		-- a restrained swirl where an arm breaks the surface, and broken foam that lingers where it goes back down
		if role then
			local b3 = rig.bones[arm.name .. "3"]
			local at = if b3 then b3.WorldPosition else body:PointToWorldSpace(arm.rad * 4)
			local p = Vector3.new(at.X, SEA_Y + 0.05, at.Z)
			if not arm.splashed and up > 0.45 then
				arm.splashed = true
				self.fx.emit("armrise", p, Vector3.yAxis)
			elseif arm.splashed and not arm.settled and up < 0.2 and t > role.at + role.rise then
				arm.settled = true
				self.fx.emit("wash", p, fwd)
				self.fx.emit("slick", p + fwd * 0.8, fwd)
			end
		end
	end
end

-- ---------------------------------------------------------------------------------------------------- shared
-- rig: a pooled Rig of ReplicatedStorage.Assets.Myths.Kraken / Serpent; fx: AmbientLive's splash emitter
function Myths.new(s: MythPlan.Sighting, start: number, rig: any, folder: Instance, fx: any)
	local self = setmetatable({}, Myths) :: any
	self.s = s
	self.start = start
	self.stop = start + s.dur
	self.rig = rig
	self.fx = fx
	rig.model.Parent = folder
	-- the kraken's arms: their outward directions in the body frame, read from the rest pose (the rig is new and still
	-- unposed here), so the import's axes cannot turn an arm the wrong way
	self.arms = {}
	if s.kind == "kraken" then
		self.side = if math.floor(s.x + s.z) % 2 == 0 then 1 else -1
		self.mass, self.massDecal = softShape(Vector3.new(13, 0.05, 17), Myths.MASS.colour, folder)
		local pivot = rig.model:GetPivot()
		-- which arms surface (by arm number from the rest pose): mostly one side (1-4 right, 5-8 left), never a ring;
		-- the sighting's spot turns the choice so no two look the same
		local seed = math.floor((s.x * 7 + s.z * 13) % 8)
		local order = { 2, 3, 6, 1, 7, 4, 5, 8 }
		local roles: { [number]: any } = {}
		for i = 1, 4 do
			roles[order[((i - 1 + seed) % 8) + 1]] = KRAKEN_ROLES[i]
		end
		for a = 1, 10 do
			local base = rig.bones[string.format("Krk_A%02d_1", a)]
			local tip = rig.bones[string.format("Krk_A%02d_4", a)]
			if not (base and tip) then
				continue
			end
			local p = rig.bodyInv * pivot:PointToObjectSpace(tip.WorldPosition)
			local b0 = rig.bodyInv * pivot:PointToObjectSpace(base.WorldPosition)
			local d = p - b0
			local rad = Vector3.new(d.X, 0, d.Z).Unit
			local bend = Vector3.yAxis:Cross(rad) -- turning about this tips the arm down (+) or up (-)
			local elev = math.atan2(d.Y, Vector3.new(d.X, 0, d.Z).Magnitude) -- its rest direction, up +
			table.insert(self.arms, { name = string.format("Krk_A%02d_", a), rad = rad, bend = bend, elev = elev, k = a,
				role = roles[a], splashed = false, settled = false })
		end
	else
		serpentPath(self)
	end
	return self
end

function Myths.alive(self: any, now: number): boolean
	return now <= self.stop
end

function Myths.update(self: any, now: number)
	local t = now - self.start
	if self.s.kind == "kraken" then
		kraken(self, now, t)
	else
		serpent(self, now, t)
	end
end

-- a ship near the spot: the sighting waits (MythLive checks before it starts)
function Myths.shipNear(x: number, z: number): boolean
	local ships = Workspace:FindFirstChild("ClientShips")
	if not ships then
		return false
	end
	for _, m in ships:GetChildren() do
		if m:IsA("Model") then
			local p = m:GetPivot().Position
			if (p.X - x) ^ 2 + (p.Z - z) ^ 2 < MythPlan.SHIP_CLEAR ^ 2 then
				return true
			end
		end
	end
	return false
end

function Myths.where(self: any): Vector3
	return Vector3.new(self.s.x, 0, self.s.z)
end

function Myths.destroy(self: any)
	if self.mass then
		self.mass:Destroy()
		self.mass = nil
	end
	self.rig.model:Destroy()
end

return Myths
