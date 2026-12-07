--!strict
-- HarborSounds (Q28): a quiet soundscape at the close-up harbors on screen, under the bay's own water lap and far
-- gulls (MatchSounds). Client only. One looped marina ambience (rigging, soft creaks, distant gulls) at each shown
-- home, great port or cove harbor, heard only when the camera is close (InverseTapered roll-off, silent past FAR),
-- and now and then a single soft timber creak by the pier. Reefs stay quiet. All Pro Sound Effects ids from
-- SoundLevels (licensed for every Roblox game, roblox-brain/assets/sounds.md); levels kept low so nothing competes
-- with the game's signals (bell, horns). Nothing for the legends: they make no sound.

local Workspace = game:GetService("Workspace")

local SoundLevels = require(game:GetService("ReplicatedStorage"):WaitForChild("Shared"):WaitForChild("SoundLevels") :: any)

local HarborSounds = {}

HarborSounds.SCAN = 0.5
HarborSounds.NEAR, HarborSounds.FAR = 40, 135
HarborSounds.CREAK = { every = 38, volume = 0.07, far = 80 }

type Harbor = { anchor: Attachment, loop: Sound?, creakAt: number, seed: number }
local harborOf: { [Instance]: Harbor | false } = setmetatable({}, { __mode = "k" }) :: any
local live: { Harbor } = {}
local scanAt = 0

local function spotFor(lod0: Instance): Attachment?
	local best: Attachment? = nil
	for _, d in lod0:GetDescendants() do
		if d:IsA("Attachment") and d.Name == "Folk" then
			local k = d:GetAttribute("Kind")
			if k == "pier" then
				return d
			elseif (k == "cargo" or k == "rack" or k == "boat") and not best then
				best = d
			end
		end
	end
	return best
end

local function setup(lod0: Instance, id: string): Harbor | false
	if string.sub(id, 1, 1) == "R" then
		return false
	end
	local spot = spotFor(lod0)
	if not spot then
		return false
	end
	local host = spot.Parent :: BasePart
	local a = Instance.new("Attachment")
	a.Name = "HarborSound"
	a.WorldPosition = spot.WorldPosition + Vector3.new(0, 0.5, 0)
	a.Parent = host
	local loop = SoundLevels.loop("Marina", a, { volume = 0.1, near = HarborSounds.NEAR, far = HarborSounds.FAR })
	if loop then
		loop.TimePosition = (string.byte(id, 2) * 7.3) % 50 -- two harbors never start the recording at the same place
	end
	return { anchor = a, loop = loop, creakAt = 0, seed = string.byte(id, 1) + string.byte(id, 2) * 3 }
end

function HarborSounds.update(now: number)
	if now >= scanAt then
		scanAt = now + HarborSounds.SCAN
		live = {}
		local art = Workspace:FindFirstChild("ClientIslandArt")
		if art then
			for _, island in art:GetChildren() do
				local lod0 = island:FindFirstChild("LOD0")
				if lod0 then
					local h = harborOf[lod0]
					if h == nil then
						h = setup(lod0, island.Name)
						harborOf[lod0] = h
					end
					if h then
						table.insert(live, h :: Harbor)
					end
				end
			end
		end
		for _, h in live do
			if h.anchor.Parent and now >= h.creakAt then
				local slot = math.floor((now + h.seed * 5) / HarborSounds.CREAK.every)
				local due = (slot * HarborSounds.CREAK.every) - h.seed * 5 + (slot * 13 + h.seed) % 17
				if h.creakAt > 0 and now >= due and now - due < HarborSounds.SCAN * 2 then
					SoundLevels.playAt("Creak", h.anchor, HarborSounds.CREAK.volume, HarborSounds.CREAK.far, 0.85 + ((slot * 7) % 5) * 0.06)
				end
				h.creakAt = now + HarborSounds.SCAN
			end
		end
	end
end

function HarborSounds.stats(): { [string]: number }
	return { harborSounds = #live }
end

function HarborSounds.stop()
	for _, h in harborOf do
		if h then
			h.anchor:Destroy()
		end
	end
	harborOf = setmetatable({}, { __mode = "k" }) :: any
	live = {}
	scanAt = 0
end

return HarborSounds
