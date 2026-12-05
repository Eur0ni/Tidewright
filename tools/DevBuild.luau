--!strict
-- The development build's switches (Q22 integration, art/production/INTEGRATION-PLAN.md). Edit mode, in the
-- development place only (Builds/Tidewright-dev.rbxl), after BuildWorld:
--   require(game.ServerStorage.Tools.DevBuild:Clone()).on()    -- every switch the owners approved for the dev build
--   require(game.ServerStorage.Tools.DevBuild:Clone()).off()   -- back to what players get
-- The switches are Workspace attributes. The game reads them only in Studio or the private test copy
-- (TestBuild.devSwitches), so the live game never changes. Rollback: off(), then revert the stage's commit.

local Workspace = game:GetService("Workspace")

local DevBuild = {}

-- name -> value; the stage it belongs to in the integration plan
DevBuild.SWITCHES = {
	DevShipArt = "v2", -- the approved Blender ship (already imported: assets/ShipsV2)
	DevShipLooks = "mix", -- each seat its own approved sail and hull (Stage C)
	DevArtBerths = true, -- ships at the harbor mouths, order arrows along the lanes (Stage B)
	DevIslandArt = true, -- the Blender board islands, LOD1/LOD2, ownership rings, art forts (Stage B, assets/BoardArt)
} :: { [string]: any }

function DevBuild.report(): string
	local lines = {}
	for name in DevBuild.SWITCHES do
		table.insert(lines, `{name} = {tostring(Workspace:GetAttribute(name))}`)
	end
	table.sort(lines)
	return table.concat(lines, ", ")
end

function DevBuild.on(): string
	for name, value in DevBuild.SWITCHES do
		Workspace:SetAttribute(name, value)
	end
	return DevBuild.report()
end

function DevBuild.off(): string
	for name in DevBuild.SWITCHES do
		Workspace:SetAttribute(name, nil)
	end
	return DevBuild.report()
end

return DevBuild
