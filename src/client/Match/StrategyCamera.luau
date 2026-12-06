--!strict
-- The strategy camera over the bay (docs/DESIGN.md 2.1): tilted, your home harbor at the bottom of the screen.
-- Drag (mouse or one finger) pans, wheel or pinch zooms, WASD/arrows pan too. A short tap or click (no drag) on the
-- water or an island calls onTap(islandId or nil). While a match runs the character can't walk.
-- A controller (Ui/GamepadControls): the left stick pans, the right stick zooms, A taps what's under the crosshair in the
-- middle of the screen (StrategyCamera.tapCenter).
--
-- Phase B, the closer inspection camera (Q24; development switch DevCameraV2 = true, TestBuild.devSwitches; off = the
-- camera above, unchanged). art/production/PHASE-B-CAMERA.md has the design and the Studio evidence.
--   - Zoom goes on past 140 down to 30 studs, smoothly, toward the point under the mouse or between the pinching fingers
--     (a controller zooms toward the middle of the screen). Below 140 the camera leans in (52 degrees down at 140, 32
--     at 30) and looks at the ground under the screen's middle instead of the sea level, so houses, docks and ships are
--     seen from the side.
--   - Turning, only while inspecting (closer than 200): Q / E, the right mouse button dragged, two fingers twisted, the
--     right stick left / right. Zoomed back out past 300 the camera turns back to the seat's own direction.
--   - Double-tap / double-click an island, or F for the selected one: glide to it at 60 studs.
--   - Back to the whole bay: Backspace or Home, the right stick pressed (R3), or the "Whole bay" button that shows while
--     inspecting. It returns to the exact view the player had before going below 140.
--   - Safety: the eye never goes into an island, a ship or the water (it slides in front of what's in the way).
--   - It never moves by itself toward wildlife, and it shows nothing the board doesn't already show (fog and hidden
--     ships are drawn or not drawn by BoardView / FogView, whatever the distance).

local GuiService = game:GetService("GuiService")
local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local Haze = require(script.Parent.Haze)
local ShipArt = require(script.Parent.ShipArt)
local SceneSplit = require(script.Parent.SceneSplit)
local TestBuild = require(script.Parent.Parent.TestBuild)
local Layout = require(script.Parent.Parent.Ui.Layout)
local PhoneFirst = require(script.Parent.Parent.Ui.PhoneFirst)
local Style = require(script.Parent.Parent.Ui.Style)

local StrategyCamera = {}

local PITCH = math.rad(52) -- how far the camera looks down
local MIN_DIST, MAX_DIST = 140, 760
local PAN_LIMIT = 380 -- studs from the bay's middle
local KEY_SPEED = 320 -- studs a second at the default zoom
local TAP_SLOP = 10 -- pixels a press may move and still count as a tap
local STICK_DEADZONE = 0.2 -- a controller stick resting off-centre doesn't drift the camera

-- Phase B (DevCameraV2)
StrategyCamera.V2 = {
	MIN = 30, -- the closest zoom
	INSPECT = 140, -- below this the camera leans in and remembers the strategic view to go back to
	CLOSE_PITCH = math.rad(32), -- how far it looks down at the closest zoom
	ROTATE_BELOW = 200, -- turning is allowed closer than this
	UNTURN_ABOVE = 300, -- farther than this the camera turns back to the seat's direction
	FOCUS_ZOOM = 60, -- a double-tap or F glides to this distance
	EYE_CLEAR = 3, -- studs the eye keeps above islands, ships and water
	DOUBLE_TAP = 0.35, -- seconds between two taps of a double-tap
}
local V2 = StrategyCamera.V2

local active = false
local mySeat = 1 -- the seat the match gave us (DevCameraSeat may show another seat's view in Studio)
local focus = Vector3.zero
local distance = 560
local yaw = 0
local seatYaw = 0 -- the seat's own direction (home harbor at the bottom)
local onTap: ((string?) -> ())? = nil
local glide: Vector3? = nil -- a smooth pan in progress (StrategyCamera.keepInView, focus, overview)

-- Phase B state
local zoomGoal: number? = nil -- a smooth zoom in progress
local anchorScreen: Vector2? = nil -- the screen point (input coordinates) that stays over anchorWorld while zooming
local anchorWorld: Vector3? = nil
local yawGoal: number? = nil
local strategic: { focus: Vector3, distance: number, yaw: number }? = nil -- the view to go back to
local lookY = 0 -- the height the camera looks at (sea level far out, the ground close in)
local lastTapAt, lastTapPos = 0, Vector2.zero
local lastIsland: string? = nil -- the island last tapped (F inspects it)
local rotating = false -- the right mouse button is held
local lastRotate = 0 -- TouchRotate's running angle
local overviewGui: ScreenGui? = nil

local pointer: InputObject? = nil
local pressAt = Vector2.zero
local lastPos = Vector2.zero
local dragging = false
local touches: { [InputObject]: boolean } = {}

local function v2(): boolean
	return TestBuild.devSwitches() and Workspace:GetAttribute("DevCameraV2") == true
end

local function minDist(): number
	return if v2() then V2.MIN else MIN_DIST
end

local function smooth(t: number): number
	t = math.clamp(t, 0, 1)
	return t * t * (3 - 2 * t)
end

-- how much the camera has leaned in: 0 at INSPECT and farther, 1 at the closest zoom
local function lean(d: number): number
	if not v2() then
		return 0
	end
	return smooth((V2.INSPECT - d) / (V2.INSPECT - V2.MIN))
end

local function pitchFor(d: number): number
	return PITCH + (V2.CLOSE_PITCH - PITCH) * lean(d)
end

local function angleLerp(a: number, b: number, t: number): number
	local diff = (b - a + math.pi) % (2 * math.pi) - math.pi
	return a + diff * t
end

-- Q26: extra pitch (radians) while the island's own hill hides the focus: the camera tilts up over it instead of
-- sliding in against the slope (eased, so turning round a tall island stays smooth)
local tilt = 0
local TILT_STEP, TILT_MAX = math.rad(4), math.rad(78)

local function cameraCF(f: Vector3, d: number, y: number, ly: number, extra: number?): CFrame
	local p = math.min(math.max(pitchFor(d), TILT_MAX), pitchFor(d) + (extra or 0))
	local target = Vector3.new(f.X, ly, f.Z)
	local back = Vector3.new(math.sin(y), 0, math.cos(y))
	local eye = target + back * math.cos(p) * d + Vector3.new(0, math.sin(p) * d, 0)
	return CFrame.lookAt(eye, target)
end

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

-- the sea-level point under a screen point (input coordinates) for a camera that isn't drawn yet
local function groundFrom(cf: CFrame, screen: Vector2): Vector3?
	local camera = Workspace.CurrentCamera
	local vp = camera.ViewportSize
	local inset = GuiService:GetGuiInset()
	local x, y = screen.X + inset.X, screen.Y + inset.Y
	local th = math.tan(math.rad(camera.FieldOfView) / 2)
	local nx = (2 * x / vp.X - 1) * th * vp.X / vp.Y
	local ny = (1 - 2 * y / vp.Y) * th
	local dir = cf:VectorToWorldSpace(Vector3.new(nx, ny, -1)).Unit
	if math.abs(dir.Y) < 1e-4 then
		return nil
	end
	local t = -cf.Position.Y / dir.Y
	return if t > 0 then cf.Position + dir * t else nil
end

local function clampFocus()
	local flat = Vector3.new(focus.X, 0, focus.Z)
	if flat.Magnitude > PAN_LIMIT then
		flat = flat.Unit * PAN_LIMIT
	end
	focus = flat
end

local function solidParams(): RaycastParams
	local params = RaycastParams.new()
	params.FilterType = Enum.RaycastFilterType.Include
	local list = {}
	for _, name in { "ClientIslandArt", "ClientShips", "ClientForts" } do
		local f = Workspace:FindFirstChild(name)
		if f then
			table.insert(list, f)
		end
	end
	local bay = Workspace:FindFirstChild("Bay")
	local islands = bay and bay:FindFirstChild("Islands")
	if islands then
		table.insert(list, islands)
	end
	params.FilterDescendantsInstances = list
	params.RespectCanCollide = false
	return params
end

-- the top of the land / ship at a point (sea level 0 if nothing); visible parts only (the old islands are invisible)
local function groundHeight(x: number, z: number, params: RaycastParams): number
	local origin = Vector3.new(x, 120, z)
	for _ = 1, 4 do
		local hit = Workspace:Raycast(origin, Vector3.new(0, -130, 0), params)
		if not hit then
			return 0
		end
		local p = hit.Instance
		if p.Transparency < 0.95 and p.LocalTransparencyModifier < 0.95 then
			return math.max(0, hit.Position.Y)
		end
		origin = hit.Position - Vector3.new(0, 0.05, 0)
	end
	return 0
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

-- ---------------------------------------------------------------- Phase B: zoom, focus, overview
local function rememberStrategic()
	if v2() and distance >= V2.INSPECT and not zoomGoal and not glide then
		strategic = { focus = focus, distance = distance, yaw = yaw }
	end
end

-- zoom by a factor toward a screen point (input coordinates; nil = the middle of the screen)
local function zoomAt(factor: number, screen: Vector2?)
	if not v2() then
		distance = math.clamp(distance * factor, MIN_DIST, MAX_DIST)
		return
	end
	local goal = math.clamp((zoomGoal or distance) * factor, V2.MIN, MAX_DIST)
	if (zoomGoal or distance) >= V2.INSPECT and goal < V2.INSPECT and not zoomGoal then
		rememberStrategic()
	end
	zoomGoal = goal
	if screen then
		local g = groundFrom(cameraCF(focus, distance, yaw, 0), screen)
		anchorScreen, anchorWorld = if g then screen else nil, g
	else
		anchorScreen, anchorWorld = nil, nil
	end
	glide = nil
end

local function zoom(factor: number)
	zoomAt(factor, nil)
end

function StrategyCamera.focusIsland(island: string)
	if not active or not v2() then
		return
	end
	local info = Map.get(island)
	if not info then
		return
	end
	if distance >= V2.INSPECT then
		strategic = { focus = focus, distance = distance, yaw = yaw }
	end
	glide = Vector3.new(info.x, 0, info.z)
	zoomGoal = V2.FOCUS_ZOOM
	anchorScreen, anchorWorld = nil, nil
end

-- back to the strategic view the player had before inspecting (or the seat's start view)
function StrategyCamera.overview()
	if not active or not v2() then
		return
	end
	local s = strategic
	if s then
		glide, zoomGoal, yawGoal = s.focus, s.distance, s.yaw
	else
		local home = Map.get(Map.home(math.max(mySeat, 1))) :: Map.Island
		glide, zoomGoal, yawGoal = Vector3.new(home.x, 0, home.z) * 0.6, 600, seatYaw
	end
	anchorScreen, anchorWorld = nil, nil
end

function StrategyCamera.distance(): number
	return distance
end

local function overviewButton()
	local gui = overviewGui
	if gui == nil then
		local g = Instance.new("ScreenGui")
		g.Name = "CameraOverview"
		g.ResetOnSpawn = false
		g.IgnoreGuiInset = false
		g.DisplayOrder = 4
		local b = Style.button("Overview", "Whole bay", UDim2.fromOffset(132, 40), Style.WOOD)
		b.frame.AnchorPoint = Vector2.new(1, 0.5)
		b.frame.Position = UDim2.new(1, -12, 0.56, 0)
		b.face.Activated:Connect(function()
			StrategyCamera.overview()
		end)
		b.frame.Parent = g
		g.Enabled = false
		g.Parent = Players.LocalPlayer:WaitForChild("PlayerGui")
		overviewGui = g
		gui = g
	end
	return gui :: ScreenGui
end

-- ---------------------------------------------------------------- the frame
local function update(dt: number)
	if not active then
		return
	end
	local isV2 = v2()
	local move = Vector3.zero
	local turn = 0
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
		if isV2 then
			if UserInputService:IsKeyDown(Enum.KeyCode.Q) then
				turn -= 1
			end
			if UserInputService:IsKeyDown(Enum.KeyCode.E) then
				turn += 1
			end
		end
		-- a controller: the left stick pans (as far as it's pushed), the right stick's up/down zooms (and with Phase B,
		-- left/right turns while inspecting)
		for _, input in UserInputService:GetGamepadState(Enum.UserInputType.Gamepad1) do
			local stick = Vector2.new(input.Position.X, input.Position.Y)
			if stick.Magnitude > STICK_DEADZONE then
				if input.KeyCode == Enum.KeyCode.Thumbstick1 then
					move += forward * stick.Y + right * stick.X
				elseif input.KeyCode == Enum.KeyCode.Thumbstick2 then
					if isV2 then
						if math.abs(stick.Y) > STICK_DEADZONE then
							if distance >= V2.INSPECT and distance * (1 - stick.Y * dt * 1.3) < V2.INSPECT then
								rememberStrategic()
							end
							distance = math.clamp(distance * (1 - stick.Y * dt * 1.3), V2.MIN, MAX_DIST)
							zoomGoal = nil
						end
						turn += if math.abs(stick.X) > 0.35 then stick.X else 0
					else
						distance = math.clamp(distance * (1 - stick.Y * dt * 1.3), MIN_DIST, MAX_DIST)
					end
				end
			end
		end
	end
	if move.Magnitude > 0 then
		glide = nil
		focus += move.Unit * math.min(move.Magnitude, 1) * KEY_SPEED * (distance / 560) * dt
		clampFocus()
	end
	if isV2 then
		-- smooth zoom, keeping the anchored point under the cursor / fingers
		local zg = zoomGoal
		if zg then
			local nd = distance + (zg - distance) * math.min(1, dt * 10)
			if math.abs(nd - zg) < 0.05 then
				nd = zg
				zoomGoal = nil
			end
			local aS, aW = anchorScreen, anchorWorld
			if aS and aW then
				local g = groundFrom(cameraCF(focus, nd, yaw, 0), aS)
				if g then
					focus += Vector3.new(aW.X - g.X, 0, aW.Z - g.Z)
					clampFocus()
				end
			end
			distance = nd
			if not zoomGoal then
				anchorScreen, anchorWorld = nil, nil
			end
		end
		-- turning: only while inspecting; far out the seat's direction comes back
		if turn ~= 0 and distance < V2.ROTATE_BELOW then
			yaw += turn * dt * 1.6
			yawGoal = nil
		end
		local yg = yawGoal
		if yg then
			yaw = angleLerp(yaw, yg, math.min(1, dt * 6))
			if math.abs(((yg - yaw + math.pi) % (2 * math.pi)) - math.pi) < 0.002 then
				yaw = yg
				yawGoal = nil
			end
		elseif distance > V2.UNTURN_ABOVE and math.abs(((seatYaw - yaw + math.pi) % (2 * math.pi)) - math.pi) > 0.002 then
			yaw = angleLerp(yaw, seatYaw, math.min(1, dt * 3))
		end
		if distance >= V2.INSPECT then
			rememberStrategic()
		end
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
	-- recordings (the MCP can't scroll the mouse); never in a live game. DevCameraYaw (radians, Phase B) turns it.
	local devDistance = Workspace:GetAttribute("DevCameraDistance")
	local devFocus = Workspace:GetAttribute("DevCameraFocus")
	if RunService:IsStudio() then
		if type(devDistance) == "number" then
			distance = math.clamp(devDistance, 20, MAX_DIST)
			zoomGoal = nil
		end
		if typeof(devFocus) == "Vector3" then
			focus = Vector3.new(devFocus.X, 0, devFocus.Z)
			glide = nil
		end
		local devYaw = Workspace:GetAttribute("DevCameraYaw")
		if isV2 and type(devYaw) == "number" then
			yaw = seatYaw + devYaw
			yawGoal = nil
		end
	end
	local cf: CFrame
	if isV2 then
		local params = solidParams()
		-- close in, look at the ground under the screen's middle (not into the island at sea level)
		local l = lean(distance)
		local want = if l > 0 then groundHeight(focus.X, focus.Z, params) * l else 0
		lookY += (want - lookY) * math.min(1, dt * 8)
		cf = cameraCF(focus, distance, yaw, lookY)
		if l > 0 then
			-- keep the eye out of islands, ships and the water: slide it in front of whatever is in the way
			local target = Vector3.new(focus.X, lookY + 0.5, focus.Z)
			local need = 0
			while pitchFor(distance) + need < TILT_MAX do
				local e2 = cameraCF(focus, distance, yaw, lookY, need).Position
				if not Workspace:Raycast(target, e2 - target, params) then
					break
				end
				need += TILT_STEP
			end
			tilt += (need - tilt) * math.min(1, dt * 6)
			cf = cameraCF(focus, distance, yaw, lookY, tilt)
			local eye = cf.Position
			local hit = Workspace:Raycast(target, eye - target, params)
			if hit then
				eye = hit.Position + (target - eye).Unit * 1.5
			end
			local floor = groundHeight(eye.X, eye.Z, params) + V2.EYE_CLEAR
			if eye.Y < floor then
				eye = Vector3.new(eye.X, floor, eye.Z)
			end
			cf = CFrame.lookAt(eye, target)
		end
		local gui = overviewGui
		local inspecting = distance < V2.INSPECT
		if inspecting and not gui then
			gui = overviewButton()
		end
		if gui then
			gui.Enabled = inspecting
			-- the phone-first HUD: in the free bay's bottom-left corner, clear of the Ship's Log and the left buttons
			local frame = gui:FindFirstChild("Overview") :: Frame?
			local map = PhoneFirst.rects.map
			if inspecting and frame then
				if PhoneFirst.active() and map then
					local inset = GuiService:GetGuiInset()
					frame.AnchorPoint = Vector2.new(0, 1)
					frame.Position = UDim2.fromOffset(map.x + 8, map.y + map.h - 8 - inset.Y)
				else
					frame.AnchorPoint = Vector2.new(1, 0.5)
					frame.Position = UDim2.new(1, -12, 0.56, 0)
				end
			end
		end
	else
		lookY = 0
		local back = Vector3.new(math.sin(yaw), 0, math.cos(yaw))
		local eye = focus + back * math.cos(PITCH) * distance + Vector3.new(0, math.sin(PITCH) * distance, 0)
		cf = CFrame.lookAt(eye, focus)
		if overviewGui then
			overviewGui.Enabled = false
		end
	end
	camera.CFrame = cf
	camera.FieldOfView = 50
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
	seatYaw = yaw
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
	zoomGoal, yawGoal, anchorScreen, anchorWorld, strategic = nil, nil, nil, nil, nil
	lookY = 0
	if not active then
		active = true
		Haze.match(true) -- a thinner haze: the camera looks right across the bay
		SceneSplit.enter() -- the harbor stops being drawn on this screen while the board is shown (DevSceneSplit)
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
	SceneSplit.leave()
	if overviewGui then
		overviewGui.Enabled = false
	end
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

-- the island under a screen point (input coordinates): SelectionMarks' hover uses it
function StrategyCamera.islandAt(screen: Vector2): string?
	return islandAt(screen)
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
		if v2() then
			if input.UserInputType == Enum.UserInputType.MouseButton2 then
				rotating = true
			elseif input.KeyCode == Enum.KeyCode.Backspace or input.KeyCode == Enum.KeyCode.Home
				or input.KeyCode == Enum.KeyCode.ButtonR3 then
				StrategyCamera.overview()
			elseif input.KeyCode == Enum.KeyCode.F then
				if lastIsland then
					StrategyCamera.focusIsland(lastIsland)
				end
			end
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
			local mouse = UserInputService:GetMouseLocation() - GuiService:GetGuiInset()
			zoomAt(if input.Position.Z > 0 then 0.88 else 1.14, mouse)
			return
		end
		if rotating and input.UserInputType == Enum.UserInputType.MouseMovement then
			if distance < V2.ROTATE_BELOW then
				yaw -= input.Delta.X * 0.006
				yawGoal = nil
			end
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
					focus -= Vector3.new(b.X - a.X, 0, b.Z - a.Z)
					clampFocus()
				end
			end
			lastPos = pos
		end
	end)

	UserInputService.InputEnded:Connect(function(input)
		touches[input] = nil
		if input.UserInputType == Enum.UserInputType.MouseButton2 then
			rotating = false
		end
		if input == pointer then
			pointer = nil
			if active and not dragging and onTap then
				local island = islandAt(pressAt)
				onTap(island)
				lastIsland = island
				-- Phase B: a second tap on the same spot soon after: inspect that island
				local now = os.clock()
				if v2() and island and now - lastTapAt < V2.DOUBLE_TAP and (pressAt - lastTapPos).Magnitude < 30 then
					StrategyCamera.focusIsland(island)
					lastTapAt = 0
				else
					lastTapAt, lastTapPos = now, pressAt
				end
			end
			dragging = false
		end
	end)

	UserInputService.TouchPinch:Connect(function(positions, scale, _, state, processed)
		if not active or processed then
			return
		end
		if state == Enum.UserInputState.Change and scale > 0 then
			dragging = true -- a pinch is never a tap
			local factor = 1 / math.clamp(scale, 0.97, 1.03)
			if v2() and #positions >= 2 then
				zoomAt(factor, (positions[1] + positions[2]) / 2) -- toward the point between the fingers
			else
				zoom(factor)
			end
		end
	end)

	UserInputService.TouchRotate:Connect(function(_, rotation, _, state, processed)
		if not active or processed or not v2() then
			return
		end
		if state == Enum.UserInputState.Begin then
			lastRotate = rotation
		elseif state == Enum.UserInputState.Change then
			if distance < V2.ROTATE_BELOW then
				yaw -= math.rad(rotation - lastRotate)
				yawGoal = nil
			end
			lastRotate = rotation
		end
	end)
end

return StrategyCamera
