--!strict
-- HarborLife (Q27 living world, Phase 5): the close-up harbors breathe. Client only and decorative.
-- - thin chimney smoke on the "Chimney" attachments whose Smoke attribute is true (tools/IslandCloseup puts them on the
--   buildings of every close-up island), drifting with the wind;
-- - the lighthouse lamp: a soft warm glow and a slow turning light on the "Lamp" attachment.
-- Only the one or two close-up copies on screen are touched (IslandArt makes and destroys them; the effects live
-- inside the copy, so they go with it). A scan twice a second finds new copies; per frame only the lamps turn.
-- No gameplay effect, nothing replicated.

local Workspace = game:GetService("Workspace")

local HarborLife = {}

local SMOKE = "rbxasset://textures/particles/smoke_main.dds" -- Roblox's own smoke picture
HarborLife.SCAN = 0.5 -- seconds between looks for new close-up copies
HarborLife.LAMP_SPEED = 32 -- degrees a second the lighthouse light turns

local made: { Instance } = {} -- everything this module created (removed on stop)
local decorated: { [Instance]: { Attachment } } = setmetatable({}, { __mode = "k" }) :: any
local lamps: { Attachment } = {}
local scanAt = 0
local smokeOn = 0

local function wind(): Vector3
	local w = Workspace.GlobalWind
	local flat = Vector3.new(w.X, 0, w.Z)
	return if flat.Magnitude > 0.1 then flat.Unit else Vector3.new(0.9, 0, 0.45).Unit
end

local function smoke(at: Attachment, quality: number)
	local e = Instance.new("ParticleEmitter")
	e.Name = "HarborSmoke"
	e.Texture = SMOKE
	e.Color = ColorSequence.new(Color3.fromRGB(206, 203, 198), Color3.fromRGB(170, 172, 176))
	e.LightInfluence = 0.55 -- light grey that still darkens at dusk (fully lit smoke vanished against the sea)
	e.LightEmission = 0
	e.Rate = 3 * quality
	e.Lifetime = NumberRange.new(4, 6.5)
	e.Speed = NumberRange.new(0.25, 0.4)
	e.SpreadAngle = Vector2.new(8, 8)
	e.EmissionDirection = Enum.NormalId.Top
	e.Acceleration = wind() * 0.09 + Vector3.new(0, 0.02, 0)
	e.Drag = 0.4
	e.Rotation = NumberRange.new(0, 360)
	e.RotSpeed = NumberRange.new(-12, 12)
	e.Size = NumberSequence.new({ NumberSequenceKeypoint.new(0, 0.1), NumberSequenceKeypoint.new(1, 0.85) })
	e.Transparency = NumberSequence.new({
		NumberSequenceKeypoint.new(0, 0.45),
		NumberSequenceKeypoint.new(0.55, 0.72),
		NumberSequenceKeypoint.new(1, 1),
	})
	e.Parent = at
	table.insert(made, e)
	smokeOn += 1
end

local function lamp(at: Attachment)
	local glow = Instance.new("PointLight")
	glow.Name = "HarborLampGlow"
	glow.Color = Color3.fromRGB(255, 196, 120)
	glow.Brightness = 0.7
	glow.Range = 3.5
	glow.Shadows = false
	glow.Parent = at
	local beam = Instance.new("SpotLight")
	beam.Name = "HarborLampBeam"
	beam.Color = Color3.fromRGB(255, 214, 160)
	beam.Brightness = 1.1
	beam.Range = 16
	beam.Angle = 22
	beam.Face = Enum.NormalId.Front
	beam.Shadows = false
	beam.Parent = at
	table.insert(made, glow)
	table.insert(made, beam)
end

local function decorate(lod0: Instance, quality: number): { Attachment }
	local found = {}
	for _, d in lod0:GetDescendants() do
		if d:IsA("Attachment") then
			if d.Name == "Chimney" and d:GetAttribute("Smoke") == true and not d:FindFirstChild("HarborSmoke") then
				smoke(d, quality)
			elseif d.Name == "Lamp" then
				if not d:FindFirstChild("HarborLampBeam") then
					lamp(d)
				end
				table.insert(found, d)
			end
		end
	end
	return found
end

-- now: server time (the lamps of every client turn together); quality: 1 PC, 0.5 phones
function HarborLife.update(now: number, quality: number)
	if now >= scanAt then
		scanAt = now + HarborLife.SCAN
		lamps = {}
		local art = Workspace:FindFirstChild("ClientIslandArt")
		if art then
			for _, island in art:GetChildren() do
				local lod0 = island:FindFirstChild("LOD0")
				if lod0 then
					local list = decorated[lod0]
					if not list then
						list = decorate(lod0, quality)
						decorated[lod0] = list
					end
					for _, a in list :: { Attachment } do
						table.insert(lamps, a)
					end
				end
			end
		end
	end
	local yaw = (now * HarborLife.LAMP_SPEED) % 360
	for _, a in lamps do
		if a.Parent then
			a.Orientation = Vector3.new(-14, yaw, 0) -- tipped down a little: the light sweeps the sea around the island
		end
	end
end

function HarborLife.stats(): { [string]: number }
	return { lamps = #lamps, smokes = smokeOn }
end

function HarborLife.stop()
	for _, x in made do
		x:Destroy()
	end
	made = {}
	decorated = setmetatable({}, { __mode = "k" }) :: any
	lamps = {}
	smokeOn = 0
	scanAt = 0
end

return HarborLife
