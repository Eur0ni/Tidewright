--!strict
-- The development build's switches (Q22 integration, art/production/INTEGRATION-PLAN.md). Edit mode, in the
-- development place only (Builds/Tidewright-dev.rbxl), after BuildWorld:
--   require(game.ServerStorage.Tools.DevBuild:Clone()).on()    -- every switch the owners approved for the dev build
--   require(game.ServerStorage.Tools.DevBuild:Clone()).off()   -- back to what players get
-- The switches are Workspace attributes. The game reads them only in Studio or the private test copy
-- (TestBuild.devSwitches), so the live game never changes. Rollback: off(), then revert the stage's commit.

local Lighting = game:GetService("Lighting")
local Workspace = game:GetService("Workspace")

local DevBuild = {}

-- name -> value; the stage it belongs to in the integration plan
DevBuild.SWITCHES = {
	DevShipArt = "v2", -- the approved Blender ship (already imported: assets/ShipsV2)
	DevShipLooks = "mix", -- each seat its own approved sail and hull (Stage C)
	DevArtBerths = true, -- ships at the harbor mouths, order arrows along the lanes (Stage B)
	DevIslandArt = true, -- the Blender board islands, LOD1/LOD2, ownership rings, art forts (Stage B, assets/BoardArt)
	DevHarborV2 = true, -- the approved spawn harbor, layout B (Stage A, tools/HarborV2Art; built by BuildWorld)
	DevCosmeticArt = true, -- figureheads, stern lanterns, banners on the v2 ship (Stage C, assets/CosmeticsV2)
	DevBannerWind = true, -- the script-driven wind on the close-up ships' banners (Stage D, Match/BannerWindLive)
	DevIslandTex = true, -- the same islands with baked texture atlases (Q23, assets/BoardArtV6)
	DevSeaV2 = true, -- the approved blue-green sea, shallows and shore foam (Q23, Match/BoardDress, assets/BoardDress)
	DevLinesV2 = true, -- the approved dashed lanes and torus ownership rings (Q23, Match/BoardDress, Match/IslandArt)
	DevFortDefence = true, -- the fort defence badge, board and island panel (Q23, approved for the development build)
	DevWhale = true, -- the living whale on the board during a match (Stage D, Match/WhaleLive, assets/WhaleV2)
	-- Q24 prototypes (owners' Q23 review), all client-only and reversible:
	DevSceneSplit = true, -- the spawn harbor and the characters are not drawn while the board is shown (Match/SceneSplit)
	DevSeaQ24 = true, -- the sea as one opaque vertex-coloured grid: depth, coastal shelves, banks; no mottle layer
	DevLanesQ24 = true, -- thinner, quieter dashes in three widths by zoom (Match/BoardDress, assets/BoardQ24)
	DevSelectionV3 = true, -- outline selection: arcs, ticks, dotted and zigzag rings; no gold disc (Match/SelectionMarks)
	DevLabelsV2 = true, -- island names by zoom, never over each other or under the HUD (Match/BoardLabels)
	DevCameraV2 = true, -- Phase B: zoom to 30 studs toward the cursor, lean in, turn, focus, back to the bay
	DevPhoneFirst = "on", -- phones: the phone-first HUD, Layout B "Ship's Log" (Ui/PhoneFirst; PCs are not affected)
	-- Q26 close inspection (benchmark H1 only, awaiting the owners):
	DevIslandLod0 = true, -- the 21 close-up islands (approved harbor buildings at miniature scale) near the camera; quieter rings and lanes up close
	DevWarmLight = true, -- Q26: a warmer sunset light (between BuildWorld's afternoon and the golden look); DevBuild sets Lighting
	-- Q27 living world (client only, decorative, each one reversible):
	DevAmbient = true, -- the shared runner (Match/Ambient/AmbientLive, assets/Life.rbxm)
	DevDolphins = true, -- a pod of 3-5 dolphins now and then, the same on every screen
	DevGulls = true, -- small gull groups around the island the camera is near
	DevFish = true, -- fish schools in cove and reef shallows, close inspection only
	DevHarbor = true, -- Q27 Phase 5: chimney smoke and the lighthouse light on the close-up islands
	DevVisitors = true, -- Q27: the uncommon humpback / basking shark
	DevMyths = false, -- Q27 Phase 6: the legends stay off even here; Studio shows one with DevMythNow
	-- Q29 (owners' Q28 review):
	DevSeaQ29 = "C", -- the lighter open sea (A = the Q24 tiles, the rollback; B, C = assets/BoardQ29, Match/BoardDress)
} :: { [string]: any }

-- Q26 warm sunset: BuildWorld's afternoon (16:36) moved half-way to the golden look, which had turned the bay brown
-- from the strategy camera. The sea keeps its Q24 colours; only light and air change. off() puts BuildWorld's back.
DevBuild.WARM = {
	lighting = { ClockTime = 17.0, Brightness = 2.9, ExposureCompensation = 0.35, Ambient = Color3.fromRGB(90, 86, 92),
		OutdoorAmbient = Color3.fromRGB(146, 136, 130) },
	atmosphere = { Color = Color3.fromRGB(180, 168, 160), Decay = Color3.fromRGB(158, 118, 92), Glare = 0.55, Haze = 1.25 },
}
-- Q28 ocean light (owners' Q27 review, section 6): the same late afternoon, a little later and warmer on the sunlit
-- sides (ColorShift_Top), with a cool blue-green fill in the shadows (ColorShift_Bottom, cooler OutdoorAmbient) so the
-- sea stays deep blue-green beside warm islands; less glare and softer sky reflections. Light and air only: no
-- post-processing layer, the Q24 sea untouched, the animals not brightened. WARM_Q26 is the rollback.
DevBuild.WARM_Q26 = DevBuild.WARM
DevBuild.WARM = {
	lighting = { ClockTime = 17.2, Brightness = 2.85, ExposureCompensation = 0.32, Ambient = Color3.fromRGB(86, 88, 98),
		OutdoorAmbient = Color3.fromRGB(136, 138, 146), ColorShift_Top = Color3.fromRGB(255, 228, 192),
		ColorShift_Bottom = Color3.fromRGB(62, 84, 94), EnvironmentSpecularScale = 0.4, EnvironmentDiffuseScale = 0.55 },
	atmosphere = { Color = Color3.fromRGB(178, 170, 166), Decay = Color3.fromRGB(164, 122, 92), Glare = 0.32, Haze = 1.15 },
}
DevBuild.AFTERNOON = { -- what BuildWorld sets (keep in step)
	lighting = { ClockTime = 16.6, Brightness = 3, ExposureCompensation = 0.3, Ambient = Color3.fromRGB(90, 90, 96),
		OutdoorAmbient = Color3.fromRGB(140, 138, 140), ColorShift_Top = Color3.new(0, 0, 0), ColorShift_Bottom = Color3.new(0, 0, 0),
		EnvironmentSpecularScale = 1, EnvironmentDiffuseScale = 1 },
	atmosphere = { Color = Color3.fromRGB(176, 170, 168), Decay = Color3.fromRGB(150, 120, 100), Glare = 0.5, Haze = 1.2 },
}

local function light(look: { lighting: { [string]: any }, atmosphere: { [string]: any } })
	for k, v in look.lighting do
		(Lighting :: any)[k] = v
	end
	local atmosphere = Lighting:FindFirstChildOfClass("Atmosphere")
	if atmosphere then
		for k, v in look.atmosphere do
			(atmosphere :: any)[k] = v
		end
	end
end

function DevBuild.report(): string
	local lines = {}
	for name in DevBuild.SWITCHES do
		table.insert(lines, `{name} = {tostring(Workspace:GetAttribute(name))}`)
	end
	table.sort(lines)
	return table.concat(lines, ", ")
end

-- The harbor is built with the world: build again when the dock built is not the harbor switched.
local function rebuildHarbor()
	local dock = Workspace:FindFirstChild("Dock")
	local built = dock ~= nil and dock:GetAttribute("HarborV2") == true
	if built ~= (Workspace:GetAttribute("DevHarborV2") == true) then
		require((game:GetService("ServerStorage") :: any).Tools.BuildWorld:Clone())
	end
end

function DevBuild.on(): string
	for name, value in DevBuild.SWITCHES do
		Workspace:SetAttribute(name, value)
	end
	rebuildHarbor()
	light(DevBuild.WARM)
	local ok, msg = pcall(function()
		return require((game:GetService("ServerStorage") :: any).Tools.IslandCloseup:Clone()).buildAll()
	end)
	return DevBuild.report() .. "\nclose-up islands: " .. tostring(msg) .. (if ok then "" else " (failed)")
end

function DevBuild.off(): string
	for name in DevBuild.SWITCHES do
		Workspace:SetAttribute(name, nil)
	end
	rebuildHarbor()
	light(DevBuild.AFTERNOON)
	return DevBuild.report()
end

return DevBuild
