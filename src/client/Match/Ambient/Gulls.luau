--!strict
-- Gulls (Q27 living world): a small group of herring gulls around one island (great ports, coves, home harbors with
-- their lighthouses, a pair on the reefs), client only and decorative. Each bird wanders between its own waypoints,
-- glides with now and then a burst of wingbeats, banks into its turns, sometimes drops to the water in a fishing dive,
-- sometimes lands on a roof, quay or rock and rests, then takes off. Rare, quiet calls from one bird at a time, and only
-- when the camera is close. No formations: every bird keeps its own timing.

local Workspace = game:GetService("Workspace")

local AmbientPlan = require(script.Parent.AmbientPlan)
local SoundLevels = require(game:GetService("ReplicatedStorage"):WaitForChild("Shared"):WaitForChild("SoundLevels"))

local Gulls = {}
Gulls.__index = Gulls

Gulls.SPEED = 2.4 -- studs a second (the towns are miniatures; ships and gulls sit between the scales)
Gulls.TURN = 1.1 -- radians a second at most
Gulls.CALL_NEAR = 70 -- calls only within this many studs of the camera
local SEA_Y = 0

type Bird = {
	rig: any,
	pos: Vector3,
	heading: number,
	bank: number,
	state: string, -- "fly", "dive", "land", "perch", "rise"
	target: Vector3,
	timer: number,
	flap: number, -- seconds of wingbeats left
	wing: number,
	r: () -> number,
	fold: number, -- 0 flying .. 1 folded (perched)
}

-- pool: { take = function(name) -> rig, give = function(name, rig) } (AmbientLive): no copying during play
function Gulls.new(colony: AmbientPlan.Colony, pool: any, folder: Instance, fx: any, exclude: { Instance })
	local self = setmetatable({}, Gulls) :: any
	self.colony = colony
	self.centre = Vector3.new(colony.x, SEA_Y, colony.z)
	self.birds = {} :: { Bird }
	self.fx = fx
	self.folder = folder
	self.frame = 0
	self.params = RaycastParams.new()
	self.params.FilterType = Enum.RaycastFilterType.Exclude
	self.params.FilterDescendantsInstances = exclude
	local r = AmbientPlan.rng(colony.seed)
	self.r = r
	self.made = 0
	self.callAt = 6 + r() * 20
	self.pool = pool
	self.sound = nil :: Sound?
	return self
end

-- Q29: the birds join one a frame (each rig's first move into view is the costly part; a colony at once was 5 ms)
local function addBird(self: any)
	local colony, r = self.colony, self.r
	self.made += 1
	local i = self.made
	do
		local rig = self.pool.take("Gull")
		local m = rig.model
		local a = r() * math.pi * 2
		local rad = colony.r * (0.5 + r() * 0.8)
		local b: Bird = {
			rig = rig,
			pos = self.centre + Vector3.new(math.sin(a) * rad, 3 + r() * 4, math.cos(a) * rad),
			heading = r() * math.pi * 2,
			bank = 0,
			state = "fly",
			target = self.centre,
			timer = 0,
			flap = r() * 2,
			wing = r() * 6,
			r = AmbientPlan.rng(colony.seed + i * 131),
			fold = 0,
		}
		if m.Parent ~= self.folder then
			m.Parent = self.folder
		end
		table.insert(self.birds, b)
	end
end

local function newWaypoint(self: any, b: Bird)
	local c, R = self.centre, self.colony.r
	local roll = b.r()
	if roll < 0.12 then -- land somewhere on the island
		local a, d = b.r() * math.pi * 2, b.r() * R * 0.75
		local from = c + Vector3.new(math.sin(a) * d, 60, math.cos(a) * d)
		local hit = Workspace:Raycast(from, Vector3.new(0, -80, 0), self.params)
		if hit and hit.Position.Y > SEA_Y + 0.25 and hit.Normal.Y > 0.75 and hit.Instance.Name ~= "Water" then
			b.state, b.target = "land", hit.Position
			return
		end
	elseif roll < 0.2 then -- a fishing dive just off the shore
		local a = b.r() * math.pi * 2
		local d = R + 1.5 + b.r() * 5
		b.state, b.target = "dive", c + Vector3.new(math.sin(a) * d, SEA_Y + 0.05, math.cos(a) * d)
		return
	end
	local a = b.r() * math.pi * 2
	local d = R * (0.3 + b.r() * 1.1)
	b.state = "fly"
	b.target = c + Vector3.new(math.sin(a) * d, 2.5 + b.r() * 6, math.cos(a) * d)
	b.timer = 4 + b.r() * 5
end

local function call(self: any, b: Bird, cam: Vector3)
	if (b.pos - cam).Magnitude > Gulls.CALL_NEAR then
		return
	end
	if not self.sound then
		local holder = Instance.new("Attachment")
		holder.Name = "GullCall"
		local s = Instance.new("Sound")
		s.SoundId = SoundLevels.id("Gulls")
		s.SoundGroup = SoundLevels.group("Effects")
		s.Volume = 0.22
		s.RollOffMode = Enum.RollOffMode.InverseTapered
		s.RollOffMinDistance = 12
		s.RollOffMaxDistance = Gulls.CALL_NEAR
		s.Parent = holder
		holder.Parent = Workspace.Terrain
		self.sound = s
	end
	local s = self.sound :: Sound
	local holder = s.Parent :: Attachment
	holder.WorldPosition = b.pos
	s.PlaybackSpeed = 0.95 + b.r() * 0.15
	s.TimePosition = b.r() * 20
	s:Play()
	task.delay(1.0 + b.r() * 1.4, function()
		if s.Parent then
			s:Stop()
		end
	end)
end

function Gulls.update(self: any, now: number, dt: number, cam: Vector3)
	self.frame += 1
	if self.made < self.colony.count then
		addBird(self)
	end
	-- animation LOD: 30 updates a second near, 15 far or off screen (birds a few pixels across)
	local far = (cam - self.centre).Magnitude > 75
	local camera = Workspace.CurrentCamera
	local _, onScreen = camera:WorldToViewportPoint(self.centre + Vector3.new(0, 4, 0))
	local near = (cam - self.centre).Magnitude < self.colony.r + 20
	local step = if far or not (onScreen or near) then 4 else 2
	if self.frame % step ~= 0 then
		return
	end
	dt *= step
	for _, b in self.birds do
		-- movement
		if b.state == "perch" then
			b.timer -= dt
			b.fold = math.min(1, b.fold + dt * 2.5)
			if b.timer <= 0 then
				b.state = "rise"
				b.target = b.pos + Vector3.new(math.sin(b.heading) * 3, 3 + b.r() * 2, math.cos(b.heading) * 3)
				b.flap = 2.2
			end
		else
			b.fold = math.max(0, b.fold - dt * 3)
			local to = b.target - b.pos
			local flat = Vector3.new(to.X, 0, to.Z)
			local want = math.atan2(flat.X, flat.Z)
			local diff = (want - b.heading + math.pi) % (2 * math.pi) - math.pi
			local turn = math.clamp(diff, -Gulls.TURN * dt, Gulls.TURN * dt)
			b.heading += turn
			b.bank += (math.clamp(-turn / math.max(dt, 1e-3) * 0.45, -0.7, 0.7) - b.bank) * math.min(1, dt * 3)
			local speed = Gulls.SPEED * (if b.state == "land" and flat.Magnitude < 2 then 0.5 else 1)
			local climb = math.clamp(to.Y, -1.6, 1.2)
			if b.state == "dive" then
				climb = math.clamp(to.Y * 2, -4, 1)
			end
			b.pos += Vector3.new(math.sin(b.heading) * speed * dt, climb * dt, math.cos(b.heading) * speed * dt)
			if climb > 0.4 then
				b.flap = math.max(b.flap, 0.6)
			end
			b.timer -= dt
			if b.state == "land" and to.Magnitude < 0.5 then
				b.state, b.pos, b.timer = "perch", b.target, 6 + b.r() * 10
			elseif b.state == "dive" and to.Magnitude < 0.35 then
				self.fx.emit("dip", Vector3.new(b.pos.X, SEA_Y + 0.02, b.pos.Z), Vector3.zero)
				b.state = "rise"
				b.target = b.pos + Vector3.new(math.sin(b.heading) * 4, 4, math.cos(b.heading) * 4)
				b.flap = 2
			elseif b.state == "rise" and to.Magnitude < 1 then
				newWaypoint(self, b)
			elseif b.state == "fly" and (b.timer <= 0 or flat.Magnitude < 1) then
				newWaypoint(self, b)
			end
			if b.flap <= 0 and b.r() < dt * 0.12 then
				b.flap = 0.8 + b.r() * 1.4 -- a burst of wingbeats now and then
			end
		end
		-- pose
		local pitch = if b.state == "dive" then -0.6 elseif b.state == "rise" then 0.25 else 0
		local cf = CFrame.new(b.pos) * CFrame.Angles(0, b.heading + math.pi, 0) * CFrame.Angles(pitch, 0, 0)
		cf = CFrame.lookAt(b.pos, b.pos + Vector3.new(math.sin(b.heading), 0, math.cos(b.heading)))
			* CFrame.Angles(pitch, 0, b.bank * (1 - b.fold))
		b.rig:place(cf)
		local beat = 0
		if b.flap > 0 and b.state ~= "perch" then
			b.flap -= dt
			b.wing += dt * 3.4 * math.pi * 2
			beat = math.sin(b.wing)
		end
		local glide = 0.07 + 0.04 * math.sin(now * 0.8 + b.heading)
		local w1 = (beat * 0.62 + (if beat == 0 then glide else 0.1)) * (1 - b.fold)
		local w2 = (math.sin(b.wing - 0.7) * 0.4 * math.abs(beat) - (if b.state == "dive" then 0.5 else 0)) * (1 - b.fold)
		-- folded: the arm swept back along the body, the hand back over it
		-- the "L" bones sit on the bird's right (Blender +X): there +roll raises the wing and -yaw sweeps it back
		local foldL = CFrame.Angles(0, -1.62 * b.fold, -0.12 * b.fold)
		local foldR = CFrame.Angles(0, 1.62 * b.fold, 0.12 * b.fold)
		b.rig:pose("Gull_WingL1", foldL * CFrame.Angles(0, 0, w1))
		b.rig:pose("Gull_WingR1", foldR * CFrame.Angles(0, 0, -w1))
		b.rig:pose("Gull_WingL2", CFrame.Angles(0, 2.85 * b.fold, w2))
		b.rig:pose("Gull_WingR2", CFrame.Angles(0, -2.85 * b.fold, -w2))
		b.rig:pose("Gull_Legs", CFrame.Angles(-1.3 * (1 - b.fold), 0, 0))
		b.rig:pose("Gull_Head", CFrame.Angles(0, 0.3 * math.sin(now * 0.5 + b.heading * 3) * b.fold, 0))
		b.rig:pose("Gull_Tail", CFrame.Angles(0, -b.bank * 0.3, 0))
	end
	self.callAt -= dt
	if self.callAt <= 0 then
		self.callAt = 18 + self.r() * 35
		local b = self.birds[1 + math.floor(self.r() * #self.birds)]
		if b and b.state ~= "perch" then
			call(self, b, cam)
		end
	end
end

function Gulls.count(self: any): number
	return #self.birds
end

function Gulls.destroy(self: any)
	for _, b in self.birds do
		self.pool.give("Gull", b.rig)
	end
	self.birds = {}
	if self.sound then
		(self.sound.Parent :: Instance):Destroy()
		self.sound = nil
	end
end

return Gulls
