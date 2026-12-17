--!strict
-- Q22 Stage C: the approved cosmetic figureheads, stern lanterns and banners on the v2 ship (Match/ShipArt), behind the
-- developer switch DevCosmeticArt (Studio or the private test copy only, TestBuild.devSwitches). Off: the ship looks
-- as today (its own small stern lantern and banner, no figurehead).
--
-- Art: ReplicatedStorage.Assets.CosmeticsV2/<id> (tools/CosmeticImport.luau): one model per Config/Cosmetics id, in its
-- mount's frame, the ship's studs at scale 1. Which detail goes where:
--   ship LOD0 (the harbor ship, the shop preview)  figurehead LOD0, lantern LOD0 with its light, the banner (skinned;
--                                                 it moves in the wind with DevBannerWind, Match/BannerWindLive)
--   ship LOD1 (the board, zoomed in)              figurehead LOD1, lantern LOD1; the ship keeps its own small banner
--   ship LOD2 (the whole board, far pieces)        figurehead LOD2 only
-- A cosmetic only changes how the ship looks: never its captain colour (pennant and ring), size or anything in the rules.

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local Workspace = game:GetService("Workspace")

local TestBuild = require(script.Parent.Parent.TestBuild)
local BannerWindLive = require(script.Parent.BannerWindLive)

local CosmeticArt = {}

export type Wear = { figurehead: string?, lantern: string?, banner: string? }

CosmeticArt.SWITCH = "DevCosmeticArt"
CosmeticArt.SLOTS = { "figurehead", "lantern", "banner" }
CosmeticArt.FREE = { figurehead = "fig-plain", lantern = "lantern-brass", banner = "banner-plain" } :: { [string]: string }
-- DevShipLooks = "mix": seat k wears the k-th of each (every design on the board at once)
CosmeticArt.MIX = {
	figurehead = { "fig-plain", "fig-gull", "fig-serpent", "fig-whale", "fig-lady", "fig-kraken" },
	lantern = { "lantern-brass", "lantern-green", "lantern-red", "lantern-moon", "lantern-twin", "lantern-storm" },
	banner = { "banner-plain", "banner-gull", "banner-anchor", "banner-compass", "banner-oars", "banner-lighthouse" },
} :: { [string]: { string } }

local HIDDEN = "AlwaysHidden" -- BoardView's fades skip parts with this attribute
local PLAN: { [number]: { [string]: string } } = {
	[0] = { figurehead = "LOD0", lantern = "LOD0", banner = "LOD0" },
	[1] = { figurehead = "LOD1", lantern = "LOD1" },
	[2] = { figurehead = "LOD2" },
}
-- the ship's own pieces a cosmetic takes the place of (ShipV2 part names). The placeholder stern lantern is part of the
-- ship's Brass mesh: a worn lantern swaps Brass for CosmeticsV2["ship-brass"] (the same brass without that lantern,
-- art/production/cosmetics/export_ship_brass.py), which wears the ship's own Brass SurfaceAppearance.
local REPLACES = { lantern = { "Lantern_Glass", "Brass" }, banner = { "Banner" } } :: { [string]: { string } }
local SHIP_BRASS = "ship-brass"
local LIGHT = { range = 3.2, brightness = 0.7 } -- per flame, ship scale 1 (the range grows with the ship's scale)
local FLAME = Color3.fromRGB(255, 196, 128)

local function assets(): Instance?
	local a = ReplicatedStorage:FindFirstChild("Assets")
	return a and a:FindFirstChild("CosmeticsV2")
end

function CosmeticArt.enabled(): boolean
	return TestBuild.devSwitches() and Workspace:GetAttribute(CosmeticArt.SWITCH) == true and assets() ~= nil
end

-- the slot of a Config/Cosmetics id that is a part on the ship ("fig-gull" -> "figurehead"), or nil
function CosmeticArt.slotOf(id: string): string?
	if string.sub(id, 1, 4) == "fig-" then
		return "figurehead"
	elseif string.sub(id, 1, 8) == "lantern-" then
		return "lantern"
	elseif string.sub(id, 1, 7) == "banner-" then
		return "banner"
	end
	return nil
end

-- seat k's parts under DevShipLooks = "mix", else the free ones
function CosmeticArt.wearFor(seat: number, mix: boolean): Wear
	if not mix then
		return {}
	end
	local k = (math.max(seat, 1) - 1) % 6 + 1
	return { figurehead = CosmeticArt.MIX.figurehead[k], lantern = CosmeticArt.MIX.lantern[k], banner = CosmeticArt.MIX.banner[k] }
end

local function hide(p: Instance)
	if p:IsA("BasePart") then
		p.Transparency = 1
		p:SetAttribute(HIDDEN, true)
	end
end

-- the ship's brass without the placeholder lantern, at the ship's detail level, scale and place
local function shipBrass(ship: Model, root: BasePart, lod: number, scale: number, folder: Instance)
	local item = folder:FindFirstChild(SHIP_BRASS)
	local source = item and item:FindFirstChild("LOD" .. lod)
	local own = ship:FindFirstChild("Brass", true)
	if not (source and source:IsA("Model") and own and own:IsA("MeshPart")) then
		return
	end
	local copy = source:Clone()
	copy.Name = "Cosmetic_shipBrass"
	if math.abs(scale - 1) > 1e-4 then
		copy:ScaleTo(scale)
	end
	copy:PivotTo(root.CFrame)
	local look = own:FindFirstChildOfClass("SurfaceAppearance")
	for _, p in copy:GetDescendants() do
		if p:IsA("MeshPart") then
			p.Material, p.Color = own.Material, own.Color
			if look then
				look:Clone().Parent = p
			end
		end
	end
	copy.Parent = ship
end

-- Puts the worn parts on a v2 ship model at detail level `lod` (0, 1, 2). The ship: a ShipV2_LOD<n> copy with its Root
-- and the Root's attachments, at any scale. Does nothing when the switch is off. Call it before the ship is shown.
function CosmeticArt.dress(ship: Model, lod: number, wear: Wear?)
	if not CosmeticArt.enabled() then
		return
	end
	local folder = assets() :: Instance
	local root = ship:FindFirstChild("Root")
	if not (root and root:IsA("BasePart")) then
		return
	end
	local scale = ship:GetScale()
	for slot, level in PLAN[lod] or {} do
		local id = (wear and (wear :: any)[slot]) or CosmeticArt.FREE[slot]
		local item = folder:FindFirstChild(id)
		local source = item and item:FindFirstChild(level)
		local mount = item and root:FindFirstChild(item:GetAttribute("Mount") :: string)
		if not (source and source:IsA("Model") and mount and mount:IsA("Attachment")) then
			continue
		end
		local copy = source:Clone()
		copy.Name = "Cosmetic_" .. slot
		copy:SetAttribute("CosmeticId", id)
		-- Q29: the skinned banner's helper RootPart (a 2x2x1 block, invisible in the asset) must stay invisible: BoardView's
		-- ship fades set every part's Transparency, so without the mark it showed as a grey box on the close-up ships
		for _, p in copy:GetDescendants() do
			if p:IsA("BasePart") and p.Transparency >= 0.99 then
				hide(p)
			end
		end
		if math.abs(scale - 1) > 1e-4 then
			copy:ScaleTo(scale)
		end
		copy:PivotTo(root.CFrame * mount.CFrame)
		if lod == 0 and slot == "lantern" then
			for _, glow in copy:GetDescendants() do
				if glow:IsA("Attachment") and glow.Name == "Glow" then
					local light = Instance.new("PointLight")
					light.Color = FLAME
					light.Range = math.min(LIGHT.range * scale, 60)
					light.Brightness = LIGHT.brightness
					light.Shadows = false
					light.Parent = glow
				end
			end
		end
		if slot == "lantern" then
			shipBrass(ship, root, lod, scale, folder) -- before the ship's own Brass is hidden (it copies its look)
		end
		for _, name in REPLACES[slot] or {} do
			for _, own in ship:GetDescendants() do
				if own.Name == name and not own:IsDescendantOf(copy) and own.Parent and own.Parent.Name ~= "Cosmetic_shipBrass" then
					hide(own)
				end
			end
		end
		copy.Parent = ship
		if slot == "banner" and lod == 0 then
			BannerWindLive.add(copy, id)
		end
	end
end

return CosmeticArt
