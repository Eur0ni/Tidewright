--!strict
-- "Take a seat" (docs/DESIGN.md 6, the first ten seconds: the player spawns facing the Harbormaster's table, "Take a
-- seat."). The six chairs round the table in the lobby (Workspace.Dock.Colliders.Chair1..6, built by tools/BuildWorld
-- from tools/LobbyColliders) each get a prompt. Taking a seat sits your captain down facing the table and sets sail,
-- the same as the Set Sail button (Remotes SetSail: the match starts at once, AI captains fill the empty seats). The
-- prompts only show in the lobby and after a match. Later (Phase 4): the chair in your own seat's colour.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local Remotes = require(ReplicatedStorage.Shared.Remotes)
local MatchState = require(script.Parent.Parent.Match.MatchState)
local Strings = require(script.Parent.Parent.Ui.Strings)

local Chairs = {}

local player = Players.LocalPlayer
local prompts: { ProximityPrompt } = {}
local centre = Vector3.zero -- the table's middle: the seated captain faces it

local function open(): boolean
	return MatchState.phase == "lobby" or MatchState.phase == "over"
end

local function refresh()
	for _, p in prompts do
		p.Enabled = open()
	end
end

local function sit(chair: BasePart)
	local character = player.Character
	local root = character and character:FindFirstChild("HumanoidRootPart") :: BasePart?
	local humanoid = character and character:FindFirstChildOfClass("Humanoid")
	if not (character and root and humanoid) or humanoid.Health <= 0 or not open() then
		return
	end
	-- the hips on the seat (the chair's collider top), facing the table; the sit pose does the rest
	local seat = chair.Position + Vector3.new(0, chair.Size.Y / 2 + root.Size.Y / 2 + 0.1, 0)
	character:PivotTo(CFrame.lookAt(seat, Vector3.new(centre.X, seat.Y, centre.Z)))
	root.AssemblyLinearVelocity = Vector3.zero
	humanoid.Sit = true
	Remotes.get("SetSail"):FireServer()
end

function Chairs.init()
	MatchState.onChanged(refresh)
	task.spawn(function()
		local dock = Workspace:WaitForChild("Dock", 60)
		local colliders = dock and dock:WaitForChild("Colliders", 30)
		if not colliders then
			return -- the Phase 1 deck has no chairs
		end
		local found: { BasePart } = {}
		for i = 1, 6 do
			local chair = colliders:WaitForChild(`Chair{i}`, 10)
			if chair and chair:IsA("BasePart") then
				table.insert(found, chair)
			end
		end
		if #found == 0 then
			return
		end
		local sum = Vector3.zero
		for _, chair in found do
			sum += chair.Position
		end
		centre = sum / #found
		for _, chair in found do
			local p = Instance.new("ProximityPrompt")
			p.Name = "TakeASeat"
			p.ActionText = Strings.TAKE_A_SEAT
			p.ObjectText = Strings.HARBORMASTER_TABLE
			p.HoldDuration = 0
			p.MaxActivationDistance = 7
			p.RequiresLineOfSight = false
			p.Exclusivity = Enum.ProximityPromptExclusivity.OneGlobally -- one prompt at a time, the nearest chair
			p.Enabled = open()
			p.Triggered:Connect(function()
				sit(chair)
			end)
			p.Parent = chair
			table.insert(prompts, p)
		end
	end)
end

return Chairs
