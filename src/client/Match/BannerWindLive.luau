--!strict
-- Q22 Stage D: the script-driven banner wind (Match/Wind, from art/production/banners/wind-script, Q21) on the cosmetic
-- banners of the close-up ships (Match/CosmeticArt: the harbor ship), behind the developer switch DevBannerWind
-- (Studio or the private test copy, TestBuild.devSwitches). Off: the banners hold their rest pose.
-- No Animation asset: the bones are posed by script, nearer banners more often (Wind/BannerWindDriver: every frame
-- within 200 studs, 20 a second to 400, 8 a second to 650, still beyond; at most 8 banners posed per frame).
-- A banner joins the wind once its ship stands in the Workspace (placed and scaled), and leaves when it is destroyed.
-- Banners in a ViewportFrame (the Chandler's preview) stay still.

local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local TestBuild = require(script.Parent.Parent.TestBuild)
local BannerWindRoblox = require(script.Parent.Wind.BannerWindRoblox)
local BannerWindData = require(script.Parent.Wind.BannerWindData)

local BannerWindLive = {}

BannerWindLive.SWITCH = "DevBannerWind"
BannerWindLive.STATE = "Breeze" -- the harbor's weather (Calm, Breeze, Fresh)
-- Config/Cosmetics id -> its wind data (Wind/BannerWindData)
local KEY: { [string]: string } = {
	["banner-plain"] = "plain-pennant",
	["banner-gull"] = "gull-and-wave",
	["banner-anchor"] = "anchor",
	["banner-compass"] = "compass-rose",
	["banner-oars"] = "crossed-oars",
	["banner-lighthouse"] = "lighthouse",
}

type Pending = { model: Model, id: string, gone: RBXScriptConnection }
local wind: any = nil
local pending: { Pending } = {}
local watcher: RBXScriptConnection? = nil

function BannerWindLive.enabled(): boolean
	return TestBuild.devSwitches() and Workspace:GetAttribute(BannerWindLive.SWITCH) == true
end

local function step()
	for i = #pending, 1, -1 do
		local p = pending[i]
		if p.model:IsDescendantOf(Workspace) then
			table.remove(pending, i)
			p.gone:Disconnect()
			wind = wind or BannerWindRoblox.start({ banners = BannerWindData, maxActive = 8 })
			local prefix = (string.match(p.id, "^banner%-(%w+)$") or "") .. "_"
			wind:add(p.model, KEY[p.id], BannerWindLive.STATE, prefix)
		end
	end
	if #pending == 0 and watcher then
		watcher:Disconnect()
		watcher = nil
	end
end

-- for checks (Stage E): banners the wind moves now, and banners waiting to reach the Workspace. Ships destroy all
-- their detail levels when they leave the board (ShipArt), and a banner leaves the wind when its part is destroyed.
function BannerWindLive.counts(): (number, number)
	local n = 0
	if wind then
		for _ in wind.rigs do
			n += 1
		end
	end
	return n, #pending
end

-- model: a worn banner (CosmeticArt's "Cosmetic_banner" copy); id: its Config/Cosmetics id. Nothing when off.
function BannerWindLive.add(model: Model, id: string)
	if not (BannerWindLive.enabled() and KEY[id]) then
		return
	end
	local entry: Pending = { model = model, id = id, gone = nil :: any }
	entry.gone = model.Destroying:Connect(function()
		local at = table.find(pending, entry)
		if at then
			table.remove(pending, at)
		end
		entry.gone:Disconnect()
	end)
	table.insert(pending, entry)
	if not watcher then
		watcher = RunService.Heartbeat:Connect(step)
	end
end

return BannerWindLive
