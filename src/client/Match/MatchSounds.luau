--!strict
-- The bay's sounds (Jakub's onboarding day, 28 Nov 2026; docs/DESIGN.md 2.2). Few sounds and real quiet, never a
-- ticking countdown:
--   always    calm water lapping (a quiet loop) and, now and then, far-away gulls fading in and out
--   Lock      a brass bell when the orders lock and the Tide starts
--   Tide      a low ship's horn when you fought: your ship pushed out or sunk, or your move pushed someone out
--             (at most once per Tide; bounces stay quiet: the report already says "Blocked")
--   fog turn  a long low foghorn at the start of each fog turn
-- Ids and volumes live in shared/SoundLevels (IDS, LEVELS).

local ReplicatedStorage = game:GetService("ReplicatedStorage")
local TweenService = game:GetService("TweenService")

local SoundLevels = require(ReplicatedStorage.Shared.SoundLevels)
local MatchState = require(script.Parent.MatchState)

local MatchSounds = {}

local HORN_DELAY = 1.6 -- seconds into the Tide, when the ships meet
local GULL_GAP = { 45, 90 } -- seconds of quiet between far gulls
local GULL_HOLD = { 4, 8 } -- seconds they stay at full (far-away) volume

local rng = Random.new()
local lastPhase = ""
local foghornFor = "" -- "match:turn" the foghorn last sounded for

-- Did you fight this Tide: one of your ships pushed out or sunk, or your move pushed another captain's ship out?
-- Measured in test matches vs 5 AI: with your blocked moves counted, the horn sounded in 8 of 12 Tides; with every
-- fight in the bay, 6 of 12. Your own fights only keeps it rare enough to mean something.
local function fight(events: { any }, me: number): boolean
	local myMoves: { [string]: boolean } = {}
	for _, e in events do
		if e.kind == "move" and e.seat == me and e.to then
			myMoves[e.to] = true
		end
	end
	for _, e in events do
		if e.kind == "pushed" or e.kind == "sunk" then
			local where = e.from or e.island
			if e.seat == me or (where and myMoves[where]) then
				return true
			end
		end
	end
	return false
end

-- Far gulls only now and then: silent most of the time, a few seconds of muffled calls about once a minute.
local function gullsNowAndThen(gulls: Sound)
	local far = Instance.new("EqualizerSoundEffect")
	far.LowGain = 0
	far.MidGain = -5
	far.HighGain = -18 -- distance takes the screech off
	far.Parent = gulls
	gulls.Volume = 0
	local full = SoundLevels.level("Gulls")
	task.spawn(function()
		while gulls.Parent do
			task.wait(rng:NextNumber(GULL_GAP[1], GULL_GAP[2]))
			gulls.TimePosition = rng:NextNumber(0, math.max(0, gulls.TimeLength - 12))
			TweenService:Create(gulls, TweenInfo.new(4, Enum.EasingStyle.Sine), { Volume = full }):Play()
			task.wait(4 + rng:NextNumber(GULL_HOLD[1], GULL_HOLD[2]))
			TweenService:Create(gulls, TweenInfo.new(5, Enum.EasingStyle.Sine), { Volume = 0 }):Play()
			task.wait(5)
		end
	end)
end

function MatchSounds.init()
	SoundLevels.ambient("Water")
	local gulls = SoundLevels.ambient("Gulls")
	if gulls then
		gullsNowAndThen(gulls)
	end
	lastPhase = MatchState.phase
	MatchState.onChanged(function(phaseChanged: boolean)
		local phase = MatchState.phase
		if phaseChanged then
			if phase == "tide" and lastPhase == "orders" then
				SoundLevels.play("Bell")
				if MatchState.mySeat > 0 and fight(MatchState.events, MatchState.mySeat) then
					task.delay(HORN_DELAY, function()
						SoundLevels.play("Horn")
					end)
				end
			end
			lastPhase = phase
		end
		local board = MatchState.board
		if phase == "orders" and MatchState.fog and board then
			local key = `{MatchState.match}:{board.turn}`
			if key ~= foghornFor then
				foghornFor = key
				SoundLevels.play("Foghorn")
			end
		end
	end)
end

return MatchSounds
