--!strict
-- Callouts: the phone quick lines (docs/PHASE2-SPEC.md 5.3 and 7.3 item 8). From the island panel's Callout ▶ the
-- grid unrolls upward like a chart (0.18 s): 5 fixed lines and ◀ Back; a line goes to the whole table, pinned to the
-- island. One per 10 s (the server drops more; here the grid says so first). A callout shows as a pennant in the
-- sender's colour on its island for 6 s, and a line in the toasts with a "preset" tag (shown outside Roblox chat).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")
local Workspace = game:GetService("Workspace")

local Map = require(ReplicatedStorage.Shared.Config.Map)
local Balance = require(ReplicatedStorage.Shared.Config.Balance)
local Lines = require(ReplicatedStorage.Shared.Config.Lines)
local Seats = require(ReplicatedStorage.Shared.Config.Seats)
local Remotes = require(ReplicatedStorage.Shared.Remotes)
local MatchState = require(script.Parent.Parent.Match.MatchState)
local Style = require(script.Parent.Style)

local Callouts = {}

local HEIGHT = 150 -- the grid covers the island panel exactly
local grid: ImageLabel
local inner: Frame
local island: string? = nil
local lastSent = -math.huge
local pennants: Folder
local toast: ((string, Color3?) -> ())? = nil

function Callouts.isOpen(): boolean
	return grid.Visible
end

function Callouts.close()
	grid.Visible = false
	island = nil
end

function Callouts.open(at: string?)
	if not at then
		return
	end
	island = at
	grid.Visible = true
	-- Unrolls upward like a chart.
	grid.Size = UDim2.fromOffset(440, 0)
	TweenService:Create(grid, TweenInfo.new(0.18, Enum.EasingStyle.Quad, Enum.EasingDirection.Out), {
		Size = UDim2.fromOffset(440, HEIGHT),
	}):Play()
end

local function send(id: string)
	local at = island
	if not at then
		return
	end
	if os.clock() - lastSent < Balance.CALLOUT_SECONDS then
		if toast then
			toast(`One callout every {Balance.CALLOUT_SECONDS} seconds`, Style.PARCHMENT)
		end
		return
	end
	lastSent = os.clock()
	Remotes.get("Callout"):FireServer(id, at)
	Callouts.close()
end

-- A pennant on the island for 6 s: a pole and a swallow-tailed flag in the sender's colour.
local function pennant(seat: number, at: string)
	local info = Map.get(at)
	if not info then
		return
	end
	local old = pennants:FindFirstChild(at)
	if old then
		old:Destroy()
	end
	local model = Instance.new("Model")
	model.Name = at
	local base = Vector3.new(info.x, 0, info.z)
	local function piece(name: string, size: Vector3, cf: CFrame, color: Color3, material: Enum.Material): Part
		local p = Instance.new("Part")
		p.Name = name
		p.Anchored = true
		p.CanCollide = false
		p.CanQuery = false
		p.CanTouch = false
		p.CastShadow = false
		p.Size = size
		p.CFrame = cf
		p.Color = color
		p.Material = material
		p.Parent = model
		return p
	end
	piece("Pole", Vector3.new(0.6, 16, 0.6), CFrame.new(base + Vector3.new(0, 14, 0)), Color3.fromRGB(92, 70, 50), Enum.Material.Wood)
	local cloth = piece("Cloth", Vector3.new(7, 4, 0.3), CFrame.new(base + Vector3.new(3.8, 19.5, 0)), Seats.color(seat), Enum.Material.Fabric)
	model.Parent = pennants
	-- A little wave, then it lowers.
	TweenService:Create(cloth, TweenInfo.new(0.6, Enum.EasingStyle.Sine, Enum.EasingDirection.InOut, 4, true), {
		CFrame = cloth.CFrame * CFrame.Angles(0, math.rad(12), 0),
	}):Play()
	task.delay(6, function()
		for _, p in model:GetChildren() do
			if p:IsA("BasePart") then
				TweenService:Create(p, TweenInfo.new(0.6), { Transparency = 1 }):Play()
			end
		end
		task.wait(0.7)
		model:Destroy()
	end)
end

function Callouts.init(gui: GuiObject, showToast: (string, Color3?) -> ()) -- the HUD's Screen frame (Ui/Layout)
	toast = showToast
	pennants = Instance.new("Folder")
	pennants.Name = "ClientPennants"
	pennants.Parent = Workspace

	grid = Style.plate("Callouts", UDim2.fromOffset(440, HEIGHT), UDim2.new(0.5, 0, 1, -12), Vector2.new(0.5, 1))
	grid.ClipsDescendants = true
	grid.ZIndex = 4
	grid.Visible = false
	inner = Instance.new("Frame")
	inner.Name = "Grid"
	inner.BackgroundTransparency = 1
	inner.AnchorPoint = Vector2.new(0, 1)
	inner.Position = UDim2.new(0, 10, 1, -10)
	inner.Size = UDim2.new(1, -20, 0, HEIGHT - 20)
	local layout = Instance.new("UIGridLayout")
	layout.CellSize = UDim2.fromOffset(134, 60)
	layout.CellPadding = UDim2.fromOffset(9, 10)
	layout.SortOrder = Enum.SortOrder.LayoutOrder
	layout.Parent = inner
	inner.Parent = grid
	for i, line in Lines.CALLOUTS do
		local b = Style.button(line.id, line.text, UDim2.fromOffset(134, 60), Style.PARCHMENT)
		b.frame.LayoutOrder = i
		b.face.TextWrapped = true
		b.face.Activated:Connect(function()
			send(line.id)
		end)
		b.frame.Parent = inner
	end
	local back = Style.button("Back", "◀ Back", UDim2.fromOffset(134, 60), Style.WOOD, Style.PARCHMENT)
	back.frame.LayoutOrder = 99
	back.face.Activated:Connect(Callouts.close)
	back.frame.Parent = inner
	grid.Parent = gui

	Remotes.get("CalloutShown").OnClientEvent:Connect(function(seat: number, lineId: string, at: string, text: string)
		if not MatchState.inMatch() or not Lines.callout(lineId) or not Map.get(at) then
			return
		end
		pennant(seat, at)
		local who = if seat == MatchState.mySeat then "You" else (MatchState.seats[seat] and MatchState.seats[seat].name or "?")
		showToast(`{who}: {text} · {(Map.get(at) :: Map.Island).name}  (preset)`, Seats.color(seat))
	end)
	MatchState.onChanged(function()
		if not MatchState.inMatch() then
			Callouts.close()
		end
	end)
end

return Callouts
