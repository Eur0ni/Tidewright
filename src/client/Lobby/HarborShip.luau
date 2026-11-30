--!strict
-- The ship moored at the spawn quay (Workspace.Dock.MooredShip, placed by tools/BuildWorld: the v1 ship at about
-- 1.35x board size). When the ship art switch is "v2" (Match/ShipArt, developer-only for now) this client hides the
-- v1 parts (LocalTransparencyModifier, nothing in the place changes) and moors the v2 ship in the same spot, at the
-- same scale and heading. Switching back to v1 removes it and shows the original again.
--
-- Two detail levels, by how far the camera is: the close-up ship (LOD0, 37,830 triangles, shadows) near the quay,
-- the light one (LOD2, 2,187) from far away. Measured 29 Nov: from the match camera (~950 studs off, off screen) the
-- close-up ship still cost ~36,000 triangles and 16 draw calls.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Seats = require(ReplicatedStorage.Shared.Config.Seats)
local ShipArt = require(script.Parent.Parent.Match.ShipArt)
local MatchState = require(script.Parent.Parent.Match.MatchState)

local HarborShip = {}

local HARBOR_SAIL, HARBOR_HULL = "crimson", "tarred" -- the harbor's own ship: the approved crimson look
local NEAR, FAR = 260, 320 -- studs from the camera: nearer than NEAR the close-up ship, farther than FAR the light one

local moored: Model? = nil
local close: Model? = nil
local far: Model? = nil
local showing: Model? = nil

-- The pennant is never a cosmetic: your seat's colour from your last match, else seat 1's ("your harbor is the red one").
local function seatColour(): Color3
	return Seats.color(math.max(MatchState.mySeat, 1))
end

-- How much bigger the moored ship is than the board ship (the v1 asset), along its length.
local retries = 0 -- apply() waits for the moored ship to stream in (once a second, at most 30 times)

-- The moored ship's size against the board ship's (v1). nil while the moored ship hasn't streamed in yet: with
-- StreamingEnabled its model can arrive before its parts, its bounding box is then empty, and ScaleTo(0) errors.
local function scale(ship: Model): number?
	local v1 = ReplicatedStorage:FindFirstChild("Assets") and ReplicatedStorage.Assets:FindFirstChild("Ships")
	local board = v1 and v1:FindFirstChild("Ship")
	if not (board and board:IsA("Model")) then
		return 1
	end
	local _, mooredSize = ship:GetBoundingBox()
	local _, boardSize = board:GetBoundingBox()
	if mooredSize.Z <= 0.01 or boardSize.Z <= 0.01 then
		return nil
	end
	return mooredSize.Z / boardSize.Z
end

local function showOriginal(ship: Model, visible: boolean)
	for _, p in ship:GetDescendants() do
		if p:IsA("BasePart") and p.Name ~= "Root" then
			p.LocalTransparencyModifier = if visible then 0 else 1
		end
	end
end

local function place(model: Model, ship: Model, factor: number, shadows: boolean)
	model.Name = "MooredShipV2"
	if math.abs(factor - 1) > 0.01 then
		model:ScaleTo(factor)
	end
	model:PivotTo(ship:GetPivot())
	for _, p in model:GetDescendants() do
		if p:IsA("BasePart") then
			p.CastShadow = shadows and p.Name ~= "Root"
		end
	end
end

local function show(model: Model?)
	if showing == model then
		return
	end
	if showing then
		showing.Parent = nil
	end
	if model then
		model.Parent = Workspace
	end
	showing = model
end

local function clear()
	show(nil)
	for _, m in { close, far } do
		if m then
			m:Destroy()
		end
	end
	close, far = nil, nil
end

local function apply()
	local ship = moored
	if not ship then
		return
	end
	clear()
	local colour = seatColour()
	local c = ShipArt.closeUp(HARBOR_SAIL, HARBOR_HULL, colour)
	local f = ShipArt.farPiece(HARBOR_SAIL, HARBOR_HULL, colour)
	if not (c and f) then
		if c then
			c:Destroy()
		end
		if f then
			f:Destroy()
		end
		showOriginal(ship, true)
		return
	end
	local factor = scale(ship)
	if not factor then -- not streamed in yet: keep the moored ship as it is and try again shortly
		c:Destroy()
		f:Destroy()
		showOriginal(ship, true)
		if retries < 30 then
			retries += 1
			task.delay(1, apply)
		end
		return
	end
	retries = 0
	place(c, ship, factor, true)
	place(f, ship, factor, false)
	close, far = c, f
	showOriginal(ship, false)
	local distance = (Workspace.CurrentCamera.CFrame.Position - ship:GetPivot().Position).Magnitude
	show(if distance < FAR then c else f)
end

function HarborShip.init()
	ShipArt.onChanged(apply)
	RunService.Heartbeat:Connect(function()
		local ship = moored
		if not (ship and close and far) then
			return
		end
		local distance = (Workspace.CurrentCamera.CFrame.Position - ship:GetPivot().Position).Magnitude
		if distance < NEAR then
			show(close)
		elseif distance > FAR then
			show(far)
		end
	end)
	task.spawn(function()
		local dock = Workspace:WaitForChild("Dock", 60)
		local ship = dock and dock:WaitForChild("MooredShip", 30)
		if ship and ship:IsA("Model") then
			moored = ship
			apply()
		end
	end)
end

return HarborShip
