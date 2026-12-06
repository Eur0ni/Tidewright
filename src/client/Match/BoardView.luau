--!strict
-- Draws the match on the bay: island flags in their owner's colour, ships, my order arrows, the selection ring, and
-- the Tide (every move of a turn playing at once). Ships are client-only parts in Workspace.ClientShips.
-- Phase 3 (28 Nov 2026): ships are Jakub's medium ship (ReplicatedStorage.Assets.Ships.Ship, sails in the captain's
-- colour, an invisible "Hull" box to tap); forts stand on each island's "Fort" point; an island's stone rim ("Flag")
-- and banner take the owner's colour. Without the assets everything falls back to the blocks.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Rules = require(ReplicatedStorage.Shared.Rules)
local Map = require(ReplicatedStorage.Shared.Config.Map)
local Seats = require(ReplicatedStorage.Shared.Config.Seats)
local MatchState = require(script.Parent.MatchState)
local TideSailing = require(script.Parent.TideSailing)
local ShipArt = require(script.Parent.ShipArt)
local ArtBerths = require(script.Parent.ArtBerths)
local IslandArt = require(script.Parent.IslandArt)
local SelectionMarks = require(script.Parent.SelectionMarks)
local BoardLabels = require(script.Parent.BoardLabels)
local PhoneFirst = require(script.Parent.Parent.Ui.PhoneFirst)
local StrategyCamera = require(script.Parent.StrategyCamera)
local TestBuild = require(script.Parent.Parent.TestBuild)

local BoardView = {}

-- Q22 (development switch: Studio or the private test copy, like DevShipArt, until the owners approve it): ships rest at the island art's harbor mouths and
-- order arrows run along the lanes from ring edge to ring edge (ArtBerths). Workspace attribute DevArtBerths = true
-- turns it on; removing it brings back today's berths at once (the next sync redraws). Visual only: the rules and
-- the board never see it.
local function artBerths(): boolean
	return TestBuild.devSwitches() and Workspace:GetAttribute("DevArtBerths") == true
end

local SIZE = { home = 22, great = 19, cove = 14, reef = 13 } -- same as tools/BuildWorld
local HULL = Color3.fromRGB(122, 92, 64)
local RIM = Color3.fromHex("A39C8F") -- a Phase 3 island's pale stone rim when nobody owns it
local GOLD = Color3.fromRGB(210, 166, 74)

local folder: Folder
local arrows: Folder
local ships: { [number]: Model } = {}
local selectionRing: Part
local targetRings: Folder
local playing = 0 -- bumps to stop an old Tide

local function islandModel(id: string): Model?
	local bay = Workspace:FindFirstChild("Bay")
	local list = bay and bay:FindFirstChild("Islands")
	return if list then list:FindFirstChild(id) :: Model? else nil
end

-- Where a ship rests at an island: on the water at the island's edge, on the side facing the bay's middle
-- (great ports: facing out).
function BoardView.berth(id: string): CFrame
	if artBerths() then
		local b = ArtBerths.berth(id)
		local pos = Vector3.new(b.x, 1.5, b.z)
		return CFrame.lookAt(pos, pos + Vector3.new(b.lookX, 0, b.lookZ))
	end
	local island = Map.get(id) :: Map.Island
	local centre = Vector3.new(island.x, 0, island.z)
	local toMiddle = if centre.Magnitude > 1 then -centre.Unit else Vector3.new(0, 0, 1)
	if island.kind == "great" then
		toMiddle = -toMiddle
	end
	local pos = centre + toMiddle * (SIZE[island.kind] + 8) + Vector3.new(0, 1.5, 0)
	local side = toMiddle:Cross(Vector3.yAxis)
	return CFrame.lookAt(pos, pos + side)
end

local function part(props: { [string]: any }): Part
	local p = Instance.new("Part")
	p.Anchored = true
	p.CanCollide = false
	p.CastShadow = false
	p.TopSurface = Enum.SurfaceType.Smooth
	p.BottomSurface = Enum.SurfaceType.Smooth
	p.Material = Enum.Material.SmoothPlastic
	for key, value in props do
		(p :: any)[key] = value
	end
	return p
end

local HIDDEN = "AlwaysHidden" -- parts a ship fade never shows (the invisible tap box, the model's Root)

local function assetShip(): Model?
	local assets = ReplicatedStorage:FindFirstChild("Assets")
	local ships = assets and assets:FindFirstChild("Ships")
	local model = ships and ships:FindFirstChild("Ship")
	return if model and model:IsA("Model") then model else nil
end

local function makeShip(ship: Rules.Ship): Model
	-- The v2 ship (the Blender model) is a developer-only test: ShipArt.make gives nil unless it is switched on.
	local v2 = ShipArt.make(ship.owner)
	if v2 then
		v2.Name = `Ship{ship.id}`
		v2:SetAttribute("ShipId", ship.id)
		-- the same tap target as the v1 ship, so selecting and berth heights do not change
		local hull = part({ Name = "Hull", Size = Vector3.new(6, 3, 17), Transparency = 1, CanQuery = true })
		hull:SetAttribute(HIDDEN, true)
		hull.CFrame = (v2:FindFirstChild("Root") :: BasePart).CFrame * CFrame.new(0, 1.5, 0)
		hull.Parent = v2
		v2.PrimaryPart = hull
		v2:PivotTo(BoardView.berth(ship.at))
		v2.Parent = folder
		return v2
	end
	local art = assetShip()
	if art then
		local model = art:Clone()
		model.Name = `Ship{ship.id}`
		model:SetAttribute("ShipId", ship.id)
		local colour = Seats.color(ship.owner)
		for _, p in model:GetDescendants() do
			if p:IsA("BasePart") then
				if p.Name == "Root" then
					p:SetAttribute(HIDDEN, true)
				elseif p.Name == "Sail" then
					p.Color = colour
				end
			end
		end
		-- The tap target: a box round the hull (the mesh pieces don't take taps). Its middle sits 1.5 over the water,
		-- like the block hull, so the berth heights in this file still fit.
		local hull = part({ Name = "Hull", Size = Vector3.new(6, 3, 17), Transparency = 1, CanQuery = true })
		hull:SetAttribute(HIDDEN, true)
		hull.CFrame = (model:FindFirstChild("Root") :: BasePart).CFrame * CFrame.new(0, 1.5, 0)
		hull.Parent = model
		model.PrimaryPart = hull
		model:PivotTo(BoardView.berth(ship.at))
		model.Parent = folder
		return model
	end
	local model = Instance.new("Model")
	model.Name = `Ship{ship.id}`
	model:SetAttribute("ShipId", ship.id)
	-- The hull carries a dark shade of the captain's colour, so ships read from the high camera.
	local hull = part({ Name = "Hull", Size = Vector3.new(5.5, 3, 16), Color = HULL:Lerp(Seats.color(ship.owner), 0.55), Material = Enum.Material.Wood, CanQuery = true })
	hull.Parent = model
	local mast = part({ Name = "Mast", Size = Vector3.new(0.7, 13, 0.7), Color = HULL, CanQuery = false })
	mast.CFrame = hull.CFrame * CFrame.new(0, 7, 0)
	mast.Parent = model
	local sail = part({ Name = "Sail", Size = Vector3.new(10, 8.5, 0.4), Color = Seats.color(ship.owner), Material = Enum.Material.Fabric, CanQuery = true })
	sail.CFrame = hull.CFrame * CFrame.new(0, 8, 0.8)
	sail.Parent = model
	model.PrimaryPart = hull
	model:PivotTo(BoardView.berth(ship.at))
	model.Parent = folder
	return model
end

local function setShipVisible(model: Model, alpha: number)
	for _, p in model:GetDescendants() do
		if p:IsA("BasePart") and not p:GetAttribute(HIDDEN) then
			p.Transparency = alpha
		end
	end
end

-- Fade every part of a ship from one transparency to another (after `wait` seconds).
local function fade(model: Model, from: number, to: number, wait: number, seconds: number)
	setShipVisible(model, from)
	task.delay(wait, function()
		for _, p in model:GetDescendants() do
			if p:IsA("BasePart") and p.Parent and not p:GetAttribute(HIDDEN) then
				TweenService:Create(p, TweenInfo.new(seconds), { Transparency = to }):Play()
			end
		end
	end)
end

-- Tween a model's pivot (models can't be tweened directly: tween a CFrameValue and follow it).
local function glide(model: Model, goal: CFrame, seconds: number, style: Enum.EasingStyle?): Tween
	local value = Instance.new("CFrameValue")
	value.Value = model:GetPivot()
	value.Changed:Connect(function(cf)
		if model.Parent then
			model:PivotTo(cf)
		end
	end)
	local tween = TweenService:Create(value, TweenInfo.new(seconds, style or Enum.EasingStyle.Sine, Enum.EasingDirection.InOut), { Value = goal })
	tween.Completed:Once(function()
		value:Destroy()
	end)
	tween:Play()
	return tween
end

local fortFolder: Folder
local STONE = Color3.fromRGB(122, 116, 104)

local lastPainted: Rules.Board? = nil -- the board the islands show now (IslandArt repaints with it when switched)

local function syncForts(board: Rules.Board?)
	if IslandArt.active() then
		fortFolder:ClearAllChildren() -- the art islands bring their own forts (IslandArt.paint)
		return
	end
	for _, island in Map.ISLANDS do
		local has = board ~= nil and board.forts[island.id] == true
		local tower = fortFolder:FindFirstChild(island.id)
		if has and not tower then
			local model = Instance.new("Model")
			model.Name = island.id
			-- on the island's own fort point (Phase 3 islands are taller and have houses), else the old spot
			local r = SIZE[island.kind] * 0.55
			local at = Vector3.new(island.x - r, 0.1, island.z + r)
			local land = islandModel(island.id)
			local root = land and land:FindFirstChild("Root")
			local point = root and root:FindFirstChild("Fort")
			if point and point:IsA("Attachment") then
				at = point.WorldPosition
			end
			local base = part({ Name = "Tower", Shape = Enum.PartType.Cylinder, Size = Vector3.new(5, 4.2, 4.2), Color = STONE, Material = Enum.Material.Slate, CanQuery = false })
			base.CFrame = CFrame.new(at + Vector3.new(0, 2.5, 0)) * CFrame.Angles(0, 0, math.rad(90))
			base.Parent = model
			local top = part({ Name = "Top", Size = Vector3.new(5, 0.8, 5), Color = STONE, Material = Enum.Material.Slate, CanQuery = false })
			top.CFrame = CFrame.new(at + Vector3.new(0, 5.3, 0))
			top.Parent = model
			model.Parent = fortFolder
		elseif not has and tower then
			tower:Destroy()
		end
	end
end

function BoardView.paintIslands(board: Rules.Board?)
	lastPainted = board
	syncForts(board)
	IslandArt.paint(board) -- Q22 board art (development switch): rings and forts in the owner's colour
	for _, island in Map.ISLANDS do
		local model = islandModel(island.id)
		local flag = model and model:FindFirstChild("Flag") :: BasePart?
		local owner = if board then board.owners[island.id] else 0
		if flag and flag:IsA("MeshPart") then
			-- Phase 3: the pale stone rim, painted in the owner's colour (painted stone, not glowing)
			flag.Color = if owner > 0 then Seats.color(owner):Lerp(RIM, 0.2) else RIM
		elseif flag then
			flag.Color = Seats.color(owner)
			flag.Material = if owner > 0 then Enum.Material.Neon else Enum.Material.SmoothPlastic
			flag.Transparency = if owner > 0 then 0.15 else 0
		end
		local banner = model and model:FindFirstChild("Banner") :: BasePart?
		if banner then
			banner.Color = Seats.color(owner)
		end
	end
end

-- Makes the drawn ships match the board exactly (no animation).
function BoardView.syncShips(board: Rules.Board?)
	local keep: { [number]: boolean } = {}
	if board then
		for id, ship in board.ships do
			keep[id] = true
			local model = ships[id]
			if not model then
				model = makeShip(ship)
				ships[id] = model
			end
			setShipVisible(model, 0)
			model:SetAttribute("BerthIsland", ship.at) -- a tap on the ship selects its island
			model:PivotTo(BoardView.berth(ship.at))
		end
	end
	for id, model in ships do
		if not keep[id] then
			model:Destroy()
			ships[id] = nil
		end
	end
end

local function arrow(from: Vector3, to: Vector3, color: Color3, width: number, transparency: number)
	local length = (to - from).Magnitude
	if length < 1 then
		return
	end
	local mid = (from + to) / 2
	local shaft = part({ Name = "Shaft", Size = Vector3.new(width, 0.3, length - 4), Color = color, Material = Enum.Material.Neon, Transparency = transparency, CanQuery = false })
	shaft.CFrame = CFrame.lookAt(mid, to) * CFrame.new(0, 0, 2)
	shaft.Parent = arrows
	-- The head: two bars meeting at the tip (a chevron), each turned 35 degrees off the shaft.
	local back = CFrame.lookAt(to, from) -- looking from the tip back along the shaft
	for _, side in { -1, 1 } do
		local bar = part({ Name = "Head", Size = Vector3.new(width, 0.3, 6), Color = color, Material = Enum.Material.Neon, Transparency = transparency, CanQuery = false })
		bar.CFrame = back * CFrame.Angles(0, math.rad(35 * side), 0) * CFrame.new(0, 0, -3)
		bar.Parent = arrows
	end
end

local function ring(at: Vector3, radius: number, color: Color3, transparency: number)
	local p = part({
		Name = "Ring",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.3, radius * 2, radius * 2),
		CFrame = CFrame.new(at) * CFrame.Angles(0, 0, math.rad(90)),
		Color = color,
		Material = Enum.Material.Neon,
		Transparency = transparency,
		CanQuery = false,
	})
	p.Parent = arrows
end

-- My planned orders as arrows on the water (only in the orders phase).
function BoardView.drawOrders()
	arrows:ClearAllChildren()
	local board = MatchState.board
	if not board or MatchState.phase ~= "orders" or MatchState.mySeat == 0 then
		return
	end
	local color = Seats.color(MatchState.mySeat)
	local art = artBerths()
	local function laneArrow(a: string, b: string, fraction: number?): (Vector3, Vector3)
		local f, t = ArtBerths.arrow(a, b, fraction)
		return Vector3.new(f.x, 2.1, f.z), Vector3.new(t.x, 2.1, t.z)
	end
	for shipId, order in MatchState.orders do
		local ship = board.ships[shipId]
		if ship then
			local from = BoardView.berth(ship.at).Position + Vector3.new(0, 0.6, 0)
			if order.kind == "move" and order.to and art then
				local a, b = laneArrow(ship.at, order.to)
				arrow(a, b, color, 1.4, 0.1)
			elseif order.kind == "move" and order.to then
				arrow(from, BoardView.berth(order.to).Position + Vector3.new(0, 0.6, 0), color, 1.4, 0.1)
			elseif order.kind == "hold" then
				ring(from - Vector3.new(0, 0.8, 0), 7, color, 0.55)
			elseif order.kind == "support" and order.target then
				local helped = board.ships[order.target]
				local helpedOrder = MatchState.orders[order.target]
				if helped then
					local place = order.to
						or (if helpedOrder and helpedOrder.kind == "move" and helpedOrder.to then helpedOrder.to else helped.at)
					if art and place ~= ship.at then
						local a, b = laneArrow(ship.at, place)
						arrow(a, b, Color3.fromRGB(236, 226, 200), 0.6, 0.35)
					else
						arrow(from, BoardView.berth(place).Position + Vector3.new(0, 0.6, 0), Color3.fromRGB(236, 226, 200), 0.6, 0.35)
					end
				end
			elseif order.kind == "blockade" and order.to and art then
				local a, b = laneArrow(ship.at, order.to, 0.6)
				arrow(a, b, Color3.fromRGB(70, 66, 60), 1.0, 0.05)
			elseif order.kind == "blockade" and order.to then
				local goal = BoardView.berth(order.to).Position + Vector3.new(0, 0.6, 0)
				arrow(from, from:Lerp(goal, 0.6), Color3.fromRGB(70, 66, 60), 1.0, 0.05)
			end
		end
	end
	for _, island in MatchState.builds do
		ring(BoardView.berth(island).Position - Vector3.new(0, 0.8, 0), 6, GOLD, 0.3)
	end
	for _, island in MatchState.forts do
		local info = Map.get(island) :: Map.Island
		local r = SIZE[info.kind] * 0.55
		local square = part({ Name = "PlannedFort", Size = Vector3.new(6.5, 0.3, 6.5), Color = GOLD, Material = Enum.Material.Neon, Transparency = 0.45, CanQuery = false })
		square.CFrame = CFrame.new(info.x - r, 0.5, info.z + r)
		square.Parent = arrows
	end
end

-- The selected island gets a brass ring; `targets` (where the selected ship can sail) get a faint one each.
function BoardView.select(island: string?, targets: { string }?)
	targetRings:ClearAllChildren()
	BoardLabels.setFocus(island, targets)
	if SelectionMarks.enabled() then
		-- Selection v3 (Q24): outline shapes instead of the disc and the faint target rings
		selectionRing.Transparency = 1
		SelectionMarks.show(island, targets)
		-- the island panel covers the bottom third: slide a chosen island up into the free sea (Studio Play, 6 Dec: a
		-- home chosen at the start view sat under the panel, its selection hidden). The phone-first HUD does its own.
		local info = island and Map.get(island)
		if info and not PhoneFirst.active() then
			local vp = Workspace.CurrentCamera.ViewportSize
			StrategyCamera.keepInView(Vector3.new(info.x, 0, info.z), vp.X * 0.22, vp.Y * 0.22, vp.X * 0.78, vp.Y * 0.66)
		end
		return
	end
	SelectionMarks.show(nil, nil)
	for _, id in targets or {} do
		local info = Map.get(id) :: Map.Island
		local radius = IslandArt.ringRadius(id) or SIZE[info.kind] -- the board art is wider than today's islands
		local r = part({
			Name = id,
			Shape = Enum.PartType.Cylinder,
			Size = Vector3.new(0.3, radius * 2 + 4, radius * 2 + 4),
			CFrame = CFrame.new(info.x, 0.25, info.z) * CFrame.Angles(0, 0, math.rad(90)),
			Color = Color3.fromRGB(236, 226, 200),
			Material = Enum.Material.Neon,
			Transparency = 0.7,
			CanQuery = false,
		})
		r.Parent = targetRings
	end
	if island then
		local info = Map.get(island) :: Map.Island
		local radius = IslandArt.ringRadius(island) or SIZE[info.kind]
		selectionRing.Size = Vector3.new(0.4, radius * 2 + 6, radius * 2 + 6)
		selectionRing.CFrame = CFrame.new(info.x, 0.3, info.z) * CFrame.Angles(0, 0, math.rad(90))
		selectionRing.Transparency = 0.35
	else
		selectionRing.Transparency = 1
	end
end

-- Plays one turn: from `before` to the current board, using the events. Moves and bounces at once (3 s), then
-- pushed ships and sinkings (1.5 s), then new ships and the new island colours.
function BoardView.playTide(before: Rules.Board, after: Rules.Board, events: { Rules.Event }, seconds: number)
	playing += 1
	local mine = playing
	arrows:ClearAllChildren()
	BoardView.paintIslands(before)
	-- The fog lifts: ships this client hadn't drawn appear at their berth (fade in 0.6 s), then everything moves.
	local drawn: { [number]: boolean } = {}
	for id in ships do
		drawn[id] = true
	end
	BoardView.syncShips(before)
	local lead = 0
	for id, model in ships do
		if not drawn[id] then
			fade(model, 1, 0, 0, 0.6)
			lead = 0.6
		end
	end
	-- The fog rolls in: ships that leave my sight (gone from the new board, not sunk where I can see) fade at their
	-- berth, without moving, so nothing tells which way they went.
	local sunk: { [number]: boolean } = {}
	for _, e in events do
		if e.kind == "sunk" and e.ship then
			sunk[e.ship] = true
		end
	end
	for id in before.ships do
		if not after.ships[id] and not sunk[id] and ships[id] then
			fade(ships[id], 0, 1, 0.3, 1.2)
		end
	end
	local moveTime = math.min(3, seconds * 0.4)
	if lead > 0 then
		local inner = mine
		task.delay(lead, function()
			if playing == inner then
				BoardView.playMoves(events, moveTime, inner)
			end
		end)
	else
		BoardView.playMoves(events, moveTime, mine)
	end
	task.delay(lead + moveTime, function()
		if playing ~= mine then
			return
		end
		local sailing = TideSailing.enabled()
		local function alive(): boolean
			return playing == mine
		end
		for _, e in events do
			local model = e.ship and ships[e.ship]
			if model and sailing and e.kind == "pushed" and e.from and e.to then
				TideSailing.pushed(model, e.from, BoardView.berth(e.from), e.to, BoardView.berth(e.to), 1.4, alive)
			elseif model and sailing and e.kind == "sunk" then
				TideSailing.sink(model, 1.4, alive)
			elseif model and e.kind == "pushed" and e.to then
				glide(model, BoardView.berth(e.to), 1.2, Enum.EasingStyle.Back)
			elseif model and e.kind == "sunk" then
				glide(model, model:GetPivot() * CFrame.new(0, -6, 0) * CFrame.Angles(math.rad(25), 0, 0), 1.4)
			end
		end
	end)
	task.delay(lead + moveTime + 1.5, function()
		if playing ~= mine then
			return
		end
		BoardView.paintIslands(after)
		BoardView.syncShips(after)
	end)
end

-- The moves and bounces of a Tide, all at once.
function BoardView.playMoves(events: { Rules.Event }, moveTime: number, mine: number)
	local sailing = TideSailing.enabled()
	local function alive(): boolean
		return playing == mine
	end
	for _, e in events do
		local model = e.ship and ships[e.ship]
		if model and e.from and e.to and sailing then
			-- Phase 3: real sailing round the islands and visible fights (TideSailing; Workspace.TideSailing = false: old glide)
			if e.kind == "move" then
				TideSailing.move(model, e.from, BoardView.berth(e.from), e.to, BoardView.berth(e.to), moveTime, alive)
			elseif e.kind == "bounce" then
				TideSailing.bounce(model, e.from, BoardView.berth(e.from), e.to, BoardView.berth(e.to), moveTime, alive)
			end
		elseif model and e.from and e.to then
			if e.kind == "move" then
				glide(model, BoardView.berth(e.to), moveTime)
			elseif e.kind == "bounce" then
				-- Half way, then back.
				local start = BoardView.berth(e.from)
				local goal = BoardView.berth(e.to)
				local half = start:Lerp(goal, 0.45)
				local t = glide(model, half, moveTime / 2, Enum.EasingStyle.Quad)
				t.Completed:Once(function()
					if playing == mine then
						glide(model, start, moveTime / 2, Enum.EasingStyle.Quad)
					end
				end)
			end
		end
	end
end

-- The island names (BuildWorld's always-on-top "Label" over every island) belong to the match view. In the harbor
-- they floated over the horizon behind the welcome line and the table (Q23 audit, 5 Dec): only in a match now.
local labelsOn: boolean? = nil
local function showLabels(on: boolean)
	local bay = Workspace:FindFirstChild("Bay")
	local list = bay and bay:FindFirstChild("Islands")
	if not list then
		return
	end
	labelsOn = on
	for _, d in list:GetDescendants() do
		if d:IsA("BillboardGui") and d.Name == "Label" then
			d.Enabled = on
		end
	end
	BoardLabels.setAllowed(on) -- by zoom and free space (DevLabelsV2)
end

function BoardView.clear()
	playing += 1
	showLabels(false)
	arrows:ClearAllChildren()
	BoardView.syncShips(nil)
	BoardView.paintIslands(nil)
	BoardView.select(nil)
end

function BoardView.init()
	folder = Instance.new("Folder")
	folder.Name = "ClientShips"
	folder.Parent = Workspace
	arrows = Instance.new("Folder")
	arrows.Name = "ClientOrders"
	arrows.Parent = Workspace
	targetRings = Instance.new("Folder")
	targetRings.Name = "ClientTargets"
	targetRings.Parent = Workspace
	fortFolder = Instance.new("Folder")
	fortFolder.Name = "ClientForts"
	fortFolder.Parent = Workspace
	selectionRing = part({
		Name = "Selection",
		Shape = Enum.PartType.Cylinder,
		Size = Vector3.new(0.4, 40, 40),
		Color = GOLD,
		Material = Enum.Material.Neon,
		Transparency = 1,
		CanQuery = false,
	})
	selectionRing.Parent = folder
	SelectionMarks.init(function(id: string): number
		local info = Map.get(id) :: Map.Island
		return IslandArt.ringRadius(id) or SIZE[info.kind]
	end, StrategyCamera.islandAt)
	BoardLabels.init()

	-- The ship art switch (ShipArt, v1/v2) changed: draw every ship again from the same board. Looks only; the board,
	-- the berths and the tap boxes are the same for both.
	ShipArt.onChanged(function()
		for id, model in ships do
			model:Destroy()
			ships[id] = nil
		end
		if MatchState.inMatch() and MatchState.phase ~= "tide" then
			BoardView.syncShips(MatchState.board)
			BoardView.drawOrders()
		end
	end)

	MatchState.onChanged(function(phaseChanged)
		local board = MatchState.board
		if not MatchState.inMatch() then
			BoardView.clear()
			return
		end
		if labelsOn ~= true then
			showLabels(true)
		end
		if phaseChanged and MatchState.phase == "tide" and MatchState.before and board then
			BoardView.playTide(MatchState.before, board, MatchState.events, MatchState.timeLeft())
			return
		end
		if MatchState.phase == "orders" or phaseChanged then
			if MatchState.phase ~= "tide" then
				playing += 1
				BoardView.paintIslands(board)
				BoardView.syncShips(board)
			end
		end
		BoardView.drawOrders()
	end)

	-- no names over the harbor before the first match. The islands stream in after this runs (Studio Play, 6 Dec: the
	-- folder was there with no island in it yet), so every name that arrives later takes the current setting too.
	task.defer(function()
		local bay = Workspace:WaitForChild("Bay", 60)
		local list = bay and bay:WaitForChild("Islands", 60)
		if not list then
			return
		end
		list.DescendantAdded:Connect(function(d)
			if d:IsA("BillboardGui") and d.Name == "Label" then
				d.Enabled = labelsOn == true
			end
		end)
		if not MatchState.inMatch() then
			showLabels(false)
		end
	end)

	-- Q22 board art (development switch DevIslandArt): repaint forts, rings and the selection with the islands shown
	IslandArt.init(function()
		BoardView.paintIslands(lastPainted)
	end)
end

return BoardView
