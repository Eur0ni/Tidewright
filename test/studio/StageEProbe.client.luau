--!strict
-- Stage E probe (Q22): a temporary LocalScript for Studio Play only, never saved in the place. Every 5 s it sends the
-- client's frame times, memory and the decorative systems' counts to the server through ReplicatedStorage.StageEReport
-- (a RemoteEvent the test's server script makes and prints from), because client prints don't reach the MCP's log.
-- Studio numbers include Studio's own editor cost on this laptop: they compare builds, they are not a phone's numbers.

local Players = game:GetService("Players")
local ReplicatedStorage = game:GetService("ReplicatedStorage")
local RunService = game:GetService("RunService")
local Stats = game:GetService("Stats")
local Workspace = game:GetService("Workspace")

local ev = ReplicatedStorage:WaitForChild("StageEReport", 60) :: RemoteEvent?
if not ev then
	return
end
local client = Players.LocalPlayer:WaitForChild("PlayerScripts"):WaitForChild("Client")
local MatchState = require(client:WaitForChild("Match"):WaitForChild("MatchState")) :: any
local BannerWindLive = require(client.Match:WaitForChild("BannerWindLive")) :: any

local frames: { number } = {}
RunService.RenderStepped:Connect(function(dt: number)
	table.insert(frames, dt)
end)

local TAGS = { "GraphicsTexture", "GraphicsMeshParts", "GraphicsParticles", "Animation", "Gui", "LuaHeap" }

local function stat(name: string): number
	local ok, v = pcall(function()
		return (Stats :: any)[name]
	end)
	return if ok and type(v) == "number" then v else -1
end

local started = os.clock()
while true do
	task.wait(5)
	local f = frames
	frames = {}
	table.sort(f)
	local sum = 0
	for _, d in f do
		sum += d
	end
	local n = #f
	local avg = if n > 0 then sum / n * 1000 else 0
	local p95 = if n > 0 then f[math.max(1, math.floor(n * 0.95))] * 1000 else 0
	local worst = if n > 0 then f[n] * 1000 else 0
	local mem = {}
	for _, t in TAGS do
		local ok, v = pcall(function()
			return Stats:GetMemoryUsageMbForTag((Enum.DeveloperMemoryTag :: any)[t])
		end)
		table.insert(mem, string.format("%s %.0f", t, if ok then v else -1))
	end
	local whale = Workspace:FindFirstChild("WhaleArt")
	local whales, particles = 0, 0
	if whale then
		for _, d in whale:GetDescendants() do
			if d:IsA("Model") and d.Name == "Whale" then
				whales += 1
			elseif d:IsA("ParticleEmitter") then
				particles += 1
			end
		end
	end
	local banners, waiting = BannerWindLive.counts()
	local board = MatchState.board
	ev:FireServer(string.format(
		"t%.0f %s turn %s | %.0f fps, avg %.1f p95 %.1f worst %.1f ms | render cpu %.1f gpu %.1f | mem %.0f MB (%s) | parts %.0f | whale %d (emitters %d) banners %d+%d",
		os.clock() - started,
		tostring(MatchState.phase),
		tostring(board and board.turn or "-"),
		n / 5,
		avg,
		p95,
		worst,
		stat("RenderCPUFrameTime"),
		stat("RenderGPUFrameTime"),
		Stats:GetTotalMemoryUsageMb(),
		table.concat(mem, ", "),
		stat("PrimitivesCount"),
		whales,
		particles,
		banners,
		waiting
	))
end
