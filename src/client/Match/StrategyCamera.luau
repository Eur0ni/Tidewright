--!strict
-- The strategy camera over the bay (docs/DESIGN.md 2.1): tilted, your home harbor at the bottom of the screen.
-- Drag (mouse or one finger) pans, wheel or pinch zooms, WASD/arrows pan too. A short tap or click (no drag) on the
-- water or an island calls onTap(islandId or nil). While a match runs the character can't walk.
-- A controller (Ui/GamepadControls): the left stick pans, the right stick zooms, A taps what's under the crosshair in the
-- middle of the screen (StrategyCamera.tapCenter).

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local Haze = require(script.Parent.Haze)
local ShipArt = require(script.Parent.ShipArt)
local Layout = require(script.Parent.Parent.Ui.Layout)
local PhoneFirst = require(script.Parent.Parent.Ui.PhoneFirst)

local StrategyCamera = {}

local PITCH = math.rad(52) -- how far the camera looks down
local MIN_DIST, MAX_DIST = 140, 760
local PAN_LIMIT = 380 -- studs from the bay's middle
local KEY_SPEED = 320 -- studs a second at the default zoom
local TAP_SLOP = 10 -- pixels a press may move and still count as a tap
local STICK_DEADZONE = 0.2 -- a controller stick resting off-centre doesn't drift the camera

local active = false
local mySeat = 1 -- the seat the match gave us (DevCameraSeat may show another seat's view in Studio)
local focus = Vector3.zero
local distance = 560
local yaw = 0
local onTap: ((string?) -> ())? = nil
local glide: Vector3? = nil -- a smooth pan in progress (StrategyCamera.keepInView)

local pointer: InputObject? = nil
local pressAt = Vector2.zero
local lastPos = Vector2.zero
local dragging = false
local touches: { [InputObject]: boolean } = {}

local function controls(): any?
	local player = Players.LocalPlayer
	local module = player:FindFirstChild("PlayerScripts") and player.PlayerScripts:FindFirstChild("PlayerModule")
	if not module then
		return nil
	end
	local ok, playerModule = pcall(require, module)
	return if ok then (playerModule :: any):GetControls() else nil
end

local function groundPoint(screen: Vector2): Vector3?
	local camera = Workspace.CurrentCamera
	local ray = camera:ScreenPointToRay(screen.X, screen.Y) -- input positions leave out the top bar
	if math.abs(ray.Direction.Y) < 1e-4 then
		return nil
	end
	local t = -ray.Origin.Y / ray.Direction.Y
	return if t > 0 then ray.Origin + ray.Direction * t else nil
end

local function clampFocus()
	local flat = Vector3.new(focus.X, 0, focus.Z)
	if flat.Magnitude > PAN_LIMIT then
		flat = flat.Unit * PAN_LIMIT
	end
	focus = flat
end

local function islandAt(screen: Vector2): string?
	local camera = Workspace.CurrentCamera
	local ray = camera:ScreenPointToRay(screen.X, screen.Y) -- input positions leave out the top bar
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	local bay = Workspace:FindFirstChild("Bay")
	local list = { bay and bay:FindFirstChild("Islands"), Workspace:FindFirstChild("ClientShips") }
	params.FilterDescendantsInstances = list :: { Instance }
	local hit = Workspace:Raycast(ray.Origin, ray.Direction * 3000, params)
	if hit then
		local model = hit.Instance:FindFirstAncestorOfClass("Model")
		if model and model:GetAttribute("IslandId") then
			return model:GetAttribute("IslandId") :: string
		end
		if model and model:GetAttribute("ShipId") then
			return model:GetAttribute("BerthIsland") :: string?
		end
	end
	-- Missed: the nearest island to where the tap meets the water, if close (fat fingers).
	local ground = groundPoint(screen)
	if ground then
		local best, bestDist = nil, 34
		for _, island in Map.ISLANDS do
			local d = (Vector3.new(island.x, 0, island.z) - ground).Magnitude
			if d < bestDist then
				best, bestDist = island.id, d
			end
		end
		return best
	end
	return nil
end

local function update(dt: number)
	if not active then
		return
	end
	local move = Vector3.zero
	if not UserInputService:GetFocusedTextBox() then
		local forward = Vector3.new(-math.sin(yaw), 0, -math.cos(yaw))
		local right = Vector3.new(math.cos(yaw), 0, -math.sin(yaw))
		if UserInputService:IsKeyDown(Enum.KeyCode.W) or UserInputService:IsKeyDown(Enum.KeyCode.Up) then
			move += forward
		end
		if UserInputService:IsKeyDown(Enum.KeyCode.S) or UserInputService:IsKeyDown(Enum.KeyCode.Down) then
			move -= forward
		end
		if UserInputService:IsKeyDown(Enum.KeyCode.D) or UserInputService:IsKeyDown(Enum.KeyCode.Right) then
			move += right
		end
		if UserInputService:IsKeyDown(Enum.KeyCode.A) or UserInputService:IsKeyDown(Enum.KeyCode.Left) then
			move -= right
		end
		-- a controller: the left stick pans (as far as it's pushed), the right stick's up/down zooms
		for _, input in UserInputService:GetGamepadState(Enum.UserInputType.Gamepad1) do
			local stick = Vector2.new(input.Position.X, input.Position.Y)
			if stick.Magnitude > STICK_DEADZONE then
				if input.KeyCode == Enum.KeyCode.Thumbstick1 then
					move += forward * stick.Y + right * stick.X
				elseif input.KeyCode == Enum.KeyCode.Thumbstick2 then
					distance = math.clamp(distance * (1 - stick.Y * dt * 1.3), MIN_DIST, MAX_DIST)
				end
			end
		end
	end
	if move.Magnitude > 0 then
		focus += move.Unit * math.min(move.Magnitude, 1) * KEY_SPEED * (distance / 560) * dt
		clampFocus()
	end
	local g = glide
	if g then
		focus = focus:Lerp(g, math.min(1, dt * 9))
		if (focus - g).Magnitude < 0.5 then
			focus = g
			glide = nil
		end
		clampFocus()
	end
	local camera = Workspace.CurrentCamera
	camera.CameraType = Enum.CameraType.Scriptable
	-- Studio only: the Workspace attributes DevCameraDistance / DevCameraFocus (a Vector3) hold the camera still for
	-- recordings (the MCP can't scroll the mouse); never in a live game.
	local devDistance = Workspace:GetAttribute("DevCameraDistance")
	local devFocus = Workspace:GetAttribute("DevCameraFocus")
	if RunService:IsStudio() then
		if type(devDistance) == "number" then
			distance = math.clamp(devDistance, 60, MAX_DIST)
		end
		if typeof(devFocus) == "Vector3" then
			focus = Vector3.new(devFocus.X, 0, devFocus.Z)
			glide = nil
		end
	end
	local back = Vector3.new(math.sin(yaw), 0, math.cos(yaw))
	local eye = focus + back * math.cos(PITCH) * distance + Vector3.new(0, math.sin(PITCH) * distance, 0)
	camera.CFrame = CFrame.lookAt(eye, focus)
	camera.FieldOfView = 50
end

local function zoom(factor: number)
	distance = math.clamp(distance * factor, MIN_DIST, MAX_DIST)
end

-- Studio only: the Workspace attribute DevCameraSeat (1-6) shows that seat's start view instead of ours, with our own
-- HUD, so the light and the board can be judged from every seat in Play mode. Never in live servers.
local function viewSeat(seat: number): number
	local dev = Workspace:GetAttribute("DevCameraSeat")
	if RunService:IsStudio() and typeof(dev) == "number" and dev >= 1 and dev <= 6 and dev % 1 == 0 then
		return dev
	end
	return seat
end

-- Turn the camera so this seat's home harbor is at the bottom of the screen, and look at the whole bay.
function StrategyCamera.start(seat: number)
	mySeat = seat
	local home = Map.get(Map.home(math.max(viewSeat(seat), 1))) :: Map.Island
	yaw = math.atan2(home.x, home.z)
	local homeAt = Vector3.new(home.x, 0, home.z)
	focus = homeAt * 0.6
	local slimHud = RunService:IsStudio() and Workspace:GetAttribute("DevPhoneHud") == "v2" -- Ui/MatchHud prototype
	if (ShipArt.enabled() or slimHud) and Layout.compact() and homeAt.Magnitude > 1 then
		-- Part of the v2 ship test (developer-only): on a phone the HUD plates cover much of the board, and this view
		-- shows 18 of the 21 islands clear of them instead of 13 (prototypes/blender-ship/phone_view_search.js).
		focus = homeAt * 0.2 + (-homeAt.Unit):Cross(Vector3.yAxis) * 50
	end
	if PhoneFirst.enabled() and homeAt.Magnitude > 1 then
		-- the phone-first HUD (phones): the whole bay centred on the screen; the Ship's Log and the left buttons sit in
		-- the free sea at its sides (prototypes/phone-first-hud/README.md)
		focus = homeAt * 0.26
	end
	glide = nil
	distance = 600
	if not active then
		active = true
		Haze.match(true) -- a thinner haze: the camera looks right across the bay
		local c = controls()
		if c then
			c:Disable()
		end
	end
end

function StrategyCamera.stop()
	if not active then
		return
	end
	active = false
	Haze.match(false)
	local camera = Workspace.CurrentCamera
	camera.CameraType = Enum.CameraType.Custom
	camera.FieldOfView = 70
	local c = controls()
	if c then
		c:Enable()
	end
end

-- A controller's A: tap whatever is under the crosshair in the middle of the screen (water = nil, deselects).
function StrategyCamera.tapCenter()
	if not active or not onTap then
		return
	end
	local camera = Workspace.CurrentCamera
	local inset = GuiService:GetGuiInset() -- islandAt takes input positions, which leave out the top bar
	local tap = onTap :: (string?) -> ()
	tap(islandAt(camera.ViewportSize / 2 - inset))
end

function StrategyCamera.isActive(): boolean
	return active
end

function StrategyCamera.lookAt(island: string)
	local info = Map.get(island)
	if info then
		focus = Vector3.new(info.x, 0, info.z)
		clampFocus()
	end
end

-- Pans smoothly so a point of the bay sits inside a screen rectangle (viewport points, top bar included). The phone-first
-- HUD (Ui/PhoneHud) keeps the chosen island out from under its side columns with it.
function StrategyCamera.keepInView(world: Vector3, minX: number, minY: number, maxX: number, maxY: number)
	if not active or (RunService:IsStudio() and Workspace:GetAttribute("DevCameraFocus") ~= nil) then
		return -- a Studio recording holds the camera still (DevCameraFocus): no pan
	end
	local camera = Workspace.CurrentCamera
	local p = camera:WorldToViewportPoint(world)
	local tx = math.clamp(p.X, minX, math.max(minX, maxX))
	local ty = math.clamp(p.Y, minY, math.max(minY, maxY))
	if math.abs(tx - p.X) < 2 and math.abs(ty - p.Y) < 2 then
		return
	end
	local function ground(x: number, y: number): Vector3?
		local ray = camera:ViewportPointToRay(x, y)
		if math.abs(ray.Direction.Y) < 1e-4 then
			return nil
		end
		return ray.Origin + ray.Direction * (-ray.Origin.Y / ray.Direction.Y)
	end
	local a, b = ground(p.X, p.Y), ground(tx, ty)
	if a and b then
		local goal = (glide or focus) + Vector3.new(a.X - b.X, 0, a.Z - b.Z)
		local flat = Vector3.new(goal.X, 0, goal.Z)
		if flat.Magnitude > PAN_LIMIT then
			flat = flat.Unit * PAN_LIMIT
		end
		glide = flat
	end
end

function StrategyCamera.init(tap: (string?) -> ())
	onTap = tap
	RunService:BindToRenderStep("TidewrightCamera", Enum.RenderPriority.Camera.Value + 1, update)
	if RunService:IsStudio() then
		Workspace:GetAttributeChangedSignal("DevCameraSeat"):Connect(function()
			if active then
				StrategyCamera.start(mySeat) -- jump to the new seat's start view
			end
		end)
	end

	UserInputService.InputBegan:Connect(function(input, processed)
		if not active or processed then
			return
		end
		if input.UserInputType == Enum.UserInputType.Touch then
			touches[input] = true
		end
		local isPointer = input.UserInputType == Enum.UserInputType.MouseButton1 or input.UserInputType == Enum.UserInputType.Touch
		if isPointer and not pointer then
			pointer = input
			pressAt = Vector2.new(input.Position.X, input.Position.Y)
			lastPos = pressAt
			dragging = false
		end
	end)

	UserInputService.InputChanged:Connect(function(input, processed)
		if not active then
			return
		end
		if input.UserInputType == Enum.UserInputType.MouseWheel and not processed then
			zoom(if input.Position.Z > 0 then 0.88 else 1.14)
			return
		end
		local moved = input == pointer
			or (input.UserInputType == Enum.UserInputType.MouseMovement and pointer and pointer.UserInputType == Enum.UserInputType.MouseButton1)
		if moved and pointer then
			local count = 0
			for _ in touches do
				count += 1
			end
			if count > 1 then
				return -- two fingers: pinch, not pan
			end
			local pos = Vector2.new(input.Position.X, input.Position.Y)
			if (pos - pressAt).Magnitude > TAP_SLOP then
				dragging = true
			end
			if dragging then
				glide = nil
				local a, b = groundPoint(lastPos), groundPoint(pos)
				if a and b then
					focus -= (b - a)
					clampFocus()
				end
			end
			lastPos = pos
		end
	end)

	UserInputService.InputEnded:Connect(function(input)
		touches[input] = nil
		if input == pointer then
			pointer = nil
			if active and not dragging and onTap then
				onTap(islandAt(pressAt))
			end
			dragging = false
		end
	end)

	UserInputService.TouchPinch:Connect(function(_, scale, _, state, processed)
		if not active or processed then
			return
		end
		if state == Enum.UserInputState.Change and scale > 0 then
			dragging = true -- a pinch is never a tap
			zoom(1 / math.clamp(scale, 0.97, 1.03))
		end
	end)
end

return StrategyCamera
