--!strict
-- Q22 Stage D: after Studio's Import 3D of art/production/ambient-whale/roblox_export... whale.glb (made by
-- ambient-whale/export_whale_glb.py; Creator Me, Rig Type Custom, Scale Unit Stud, Set Pivot to Scene Origin), this
-- turns the imported Workspace.Scene into the game's whale and builds the three clips from whale_motion.json.
-- Edit mode only (the MCP or the command bar), with the json served on localhost (any static server):
--   local W = require(game.ServerStorage.Tools.WhaleImport:Clone())
--   local data = W.load("http://127.0.0.1:8779/whale_motion.json")
--   W.pack(workspace.Scene, data)            -- -> Workspace.Whale (save it as assets/WhaleV2/Whale.rbxm)
--   W.clips(workspace.Whale, data)           -- -> ServerStorage.WhaleClips (Whale_Swim, Whale_Surface, Whale_Dive)
-- The clips are KeyframeSequences on the Whale_* bones. Check them in a playtest with
-- KeyframeSequenceProvider:RegisterKeyframeSequence (no upload), then Save to Roblox each one (Creator Me) and put the
-- ids in src/client/Match/Whale/WhaleRoblox.luau CLIP_IDS.
--
-- The change of axes: the export keeps Blender's bone frames; Import 3D maps Blender (x, y, z) to Roblox (-x, z, y)
-- and may turn a bone about its own axis. For each bone q = (imported rest rotation)^-1 * (Blender rest axes in
-- Roblox's frame), and a Blender pose B (matrix_basis) becomes the Pose CFrame q * B * q^-1. Checked 5 Dec: every bone
-- head matched to 0.0000 studs and every q was a half turn about the bone's own length.

local HttpService = game:GetService("HttpService")
local ServerStorage = game:GetService("ServerStorage")

local WhaleImport = {}

local function M(v: { number }): Vector3
	return Vector3.new(-v[1], v[3], v[2])
end

function WhaleImport.load(url: string): any
	return HttpService:JSONDecode(HttpService:GetAsync(url))
end

local function bonesOf(model: Model): { [string]: Bone }
	local bones = {}
	for _, d in model:GetDescendants() do
		if d:IsA("Bone") then
			bones[d.Name] = d
		end
	end
	return bones
end

-- the imported Scene -> Workspace.Whale: part names Whale_LOD0..2, an Animator, ATT_Spout (a bone on Whale_Head whose
-- up is the blow: forward, left and up)
function WhaleImport.pack(scene: Model, data: any): Model
	scene:PivotTo(CFrame.new())
	for i = 0, 2 do
		local p = scene:FindFirstChild("AmbientWhale_LOD" .. i)
		if p then
			p.Name = "Whale_LOD" .. i
		end
	end
	local ac = scene:FindFirstChildOfClass("AnimationController")
	if ac and not ac:FindFirstChildOfClass("Animator") then
		Instance.new("Animator").Parent = ac
	end
	local root = scene:FindFirstChild("RootPart")
	if root and root:IsA("BasePart") then
		root.Transparency = 1
	end
	local head = bonesOf(scene)[data.spout.bone]
	assert(head, "no " .. tostring(data.spout.bone))
	local old = head:FindFirstChild("ATT_Spout")
	if old then
		old:Destroy()
	end
	local s = data.spout
	local up = M(s.axes[3])
	local right = M(s.axes[1])
	right = (right - up * right:Dot(up)).Unit
	local spout = Instance.new("Bone")
	spout.Name = "ATT_Spout"
	spout.Parent = head
	spout.WorldCFrame = CFrame.fromMatrix(M(s.pos), right, up, right:Cross(up))
	scene.Name = "Whale"
	scene:SetAttribute("Source", "art/production/ambient-whale/export_whale_glb.py (Q22 Stage D)")
	scene:SetAttribute("BoardScale", 1.5)
	return scene
end

-- the three clips as KeyframeSequences in ServerStorage.WhaleClips; returns a line per clip
function WhaleImport.clips(whale: Model, data: any): { string }
	whale:PivotTo(CFrame.new())
	local bones = bonesOf(whale)
	local q: { [string]: CFrame } = {}
	for name, b in bones do
		local r = data.bones[name]
		if r then
			local ax = r.axes
			q[name] = b.WorldCFrame.Rotation:Inverse() * CFrame.fromMatrix(Vector3.zero, M(ax[1]), M(ax[2]), M(ax[3]))
		end
	end
	local rootPart = whale:FindFirstChild("RootPart") :: BasePart
	local old = ServerStorage:FindFirstChild("WhaleClips")
	if old then
		old:Destroy()
	end
	local folder = Instance.new("Folder")
	folder.Name = "WhaleClips"
	local report = {}
	for clipName, frames in data.clips do
		local ks = Instance.new("KeyframeSequence")
		ks.Name = "Whale_" .. clipName
		ks.Loop = data.loop[clipName] == true
		ks.Priority = Enum.AnimationPriority.Core
		for i, pose in frames do
			local kf = Instance.new("Keyframe")
			kf.Time = (i - 1) / data.fps
			local top = Instance.new("Pose")
			top.Name = rootPart.Name
			top.CFrame = CFrame.identity
			local function add(bone: Bone, parentPose: Pose)
				local v = pose[bone.Name]
				local qb = q[bone.Name]
				local p = Instance.new("Pose")
				p.Name = bone.Name
				p.CFrame = CFrame.new(qb:VectorToWorldSpace(Vector3.new(v[1], v[2], v[3])))
					* (qb * CFrame.new(0, 0, 0, v[5], v[6], v[7], v[4]) * qb:Inverse())
				p.EasingStyle = Enum.PoseEasingStyle.Linear
				for _, c in bone:GetChildren() do
					if c:IsA("Bone") and pose[c.Name] then
						add(c, p)
					end
				end
				p.Parent = parentPose
			end
			for _, c in rootPart:GetChildren() do
				if c:IsA("Bone") and pose[c.Name] then
					add(c, top)
				end
			end
			top.Parent = kf
			kf.Parent = ks
		end
		ks.Parent = folder
		table.insert(report, `{clipName}: {#frames} keys, loop {ks.Loop}`)
	end
	folder.Parent = ServerStorage
	return report
end

return WhaleImport
