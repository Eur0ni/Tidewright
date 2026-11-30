--!strict
-- How thick the air is (Lighting's Atmosphere.Density), in one place. The place's own haze (tools/BuildWorld) suits the
-- lobby, where you look a few dozen studs; the strategy camera looks 600-900 studs across the bay, where that haze
-- turned the far side into a dark wall with only the names showing (Jakub, 28 Nov: "there is this bad view
-- sometimes"). So a match thins it, and the fog turns thicken it a little on top of that (Match/FogView).
--   Haze.match(on)    StrategyCamera.start / stop
--   Haze.fog(extra)   FogView: extra density while the fog is down (0 when it lifts)

local Lighting = game:GetService("Lighting")
local TweenService = game:GetService("TweenService")

local Haze = {}

Haze.MATCH = 0.14 -- the density during a match (BuildWorld's lobby: 0.28)

local lobby: number? = nil -- the place's own density, read the first time we change it
local inMatch = false
local fogExtra = 0

local function apply(seconds: number)
	local atmosphere = Lighting:FindFirstChildOfClass("Atmosphere")
	if not atmosphere then
		return
	end
	lobby = lobby or atmosphere.Density
	local target = (if inMatch then Haze.MATCH else lobby :: number) + fogExtra
	TweenService:Create(atmosphere, TweenInfo.new(seconds), { Density = target }):Play()
end

function Haze.match(on: boolean)
	inMatch = on
	if not on then
		fogExtra = 0
	end
	apply(if on then 0.6 else 1)
end

function Haze.fog(extra: number)
	fogExtra = extra
	apply(2)
end

return Haze
