--!strict
-- WhaleRoblox: the thin Roblox side of the living whale (client only, decorative).
-- NOT RUN YET: it needs Studio, the imported whale (rig + LOD meshes) and the three clips uploaded through Studio's
-- animation import under the game's owner (the person does the clicks; ids go into CLIP_IDS). First test: watch one
-- full cycle (about 1.5 minutes) from the start camera: the head leads, the spout comes as the blowhole clears the
-- water, nothing can be clicked or blocks a ship.
-- Development-only preparation (Q20, priority 6); not in src/.
--
--   local whale = WhaleRoblox.start({ model = whaleModel, seaY = 0, random = Random.new(seed),
--                                     spout = spoutEmitter, foam = foamEmitter, ships = shipCircles })
--   whale:stop()   -- leaving the match

local RunService = game:GetService("RunService")

local WhaleBrain = require(script.Parent.WhaleBrain)
local WhalePath = require(script.Parent.WhalePath)

-- filled in after the upload (Studio: Avatar > Import 3D for the rig; the clips through the Animation Editor's import)
local CLIP_IDS = { Swim = "rbxassetid://0", Surface = "rbxassetid://0", Dive = "rbxassetid://0" }
-- the model's front after import: check once in Studio (the head must lead); turn it here if it swims backwards
local FACING = CFrame.identity
local SPOUT_PARTICLES, FOAM_PARTICLES = 40, 24

export type Options = {
	model: Model, -- the whale: an AnimationController with an Animator, its meshes, ATT_Spout on the Head bone
	seaY: number, -- the sea surface height (the clips move the whale up and down from here)
	random: Random?, -- the same seed on every client makes every player see the same whale
	spout: ParticleEmitter?, -- cloned under ATT_Spout, fired once per surfacing
	foam: ParticleEmitter?, -- cloned under the model's root, a ring of foam when it breaks the surface
	ships: (() -> { { x: number, z: number, r: number } })?, -- places the whale must not surface near
}

local WhaleRoblox = {}
WhaleRoblox.__index = WhaleRoblox

local function decorative(model: Model)
	-- nothing on the whale can be clicked, touched, hit or block a ray (ship selection, the camera)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.CanCollide = false
			d.CanTouch = false
			d.CanQuery = false
			d.Anchored = true
		end
	end
end

local function setVisible(model: Model, on: boolean)
	for _, d in model:GetDescendants() do
		if d:IsA("BasePart") then
			d.LocalTransparencyModifier = if on then 0 else 1
		end
	end
end

function WhaleRoblox.start(o: Options)
	local animator = o.model:FindFirstChildWhichIsA("Animator", true)
	assert(animator, "WhaleRoblox: the whale needs an AnimationController with an Animator")
	decorative(o.model)
	setVisible(o.model, false)
	local tracks: { [string]: AnimationTrack } = {}
	for name, id in CLIP_IDS do
		local anim = Instance.new("Animation")
		anim.AnimationId = id
		local track = (animator :: Animator):LoadAnimation(anim)
		track.Looped = name == "Swim"
		track.Priority = Enum.AnimationPriority.Core
		tracks[name] = track
	end
	local spoutAt = o.model:FindFirstChild("ATT_Spout", true)
	local spout = if o.spout and spoutAt then o.spout:Clone() else nil
	if spout then
		spout.Enabled = false
		spout.Parent = spoutAt
	elseif o.spout then
		warn("WhaleRoblox: no ATT_Spout in the whale; no spout")
	end
	local foam = if o.foam and o.model.PrimaryPart then o.foam:Clone() else nil
	if foam then
		foam.Enabled = false
		foam.Parent = o.model.PrimaryPart
	end
	local rng = o.random or Random.new()
	local ships = o.ships
	local brain = WhaleBrain.new({
		path = WhalePath,
		random = function()
			return rng:NextNumber()
		end,
		canSurface = if ships then WhaleBrain.clearOf(ships) else nil,
	})
	brain.s = rng:NextNumber() * brain.total -- start somewhere on the route
	local self = setmetatable({ model = o.model, tracks = tracks, playing = nil :: AnimationTrack?, spout = spout, foam = foam }, WhaleRoblox)
	self.conn = RunService.PreRender:Connect(function(dt: number)
		for _, e in WhaleBrain.step(brain, dt) do
			if e.kind == "show" then
				setVisible(o.model, true)
			elseif e.kind == "hide" then
				setVisible(o.model, false)
				if self.playing then
					self.playing:Stop(0)
					self.playing = nil
				end
			elseif e.kind == "play" and e.clip then
				local t = tracks[e.clip]
				if self.playing and self.playing ~= t then
					self.playing:Stop(e.fade or 0)
				end
				t:Play(e.fade or 0)
				self.playing = t
				if e.clip == "Surface" and foam then
					foam:Emit(FOAM_PARTICLES)
				end
			elseif e.kind == "spout" and spout then
				spout:Emit(SPOUT_PARTICLES)
			end
		end
		local dir = Vector3.new(math.sin(brain.heading), 0, math.cos(brain.heading))
		o.model:PivotTo(CFrame.lookAlong(Vector3.new(brain.x, o.seaY, brain.z), dir) * FACING)
	end)
	return self
end

function WhaleRoblox.stop(self: any)
	self.conn:Disconnect()
	for _, t in self.tracks do
		t:Stop(0)
		t:Destroy()
	end
	if self.spout then
		self.spout:Destroy()
	end
	if self.foam then
		self.foam:Destroy()
	end
	setVisible(self.model, false)
end

return WhaleRoblox
