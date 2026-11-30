--!strict
-- The first-match coach's memory (Ui/Coach), pure Luau with no Roblox calls (tests: test/client/CoachProgress.spec).
-- Each finished lesson is saved like a tip: the client sends its id with the TipSeen remote, the server (TipService)
-- accepts only ids listed in shared/TipIds, saves them in PlayerData (TipsSeen) and shows the list back as the player
-- attribute "TipsSeen" ("ready,coin,coach_harbor"). So:
--   - a new player gets the coach in their first match;
--   - a rejoin carries on at the first lesson not finished (finished ones are never taught again);
--   - a player who finished every lesson never sees it again, unless they ask to replay it (nothing is erased: a
--     replay just starts at lesson 1 for this session).
-- Never rename an id: saved data uses them.

local CoachProgress = {}

-- In the order of Ui/Coach's STEPS.
CoachProgress.LESSONS = { "coach_harbor", "coach_order", "coach_ready", "coach_tide", "coach_result" }
CoachProgress.TRUST = "coach_trust" -- the card about the first peace offer or call for help

export type Seen = { [string]: boolean }

-- The TipsSeen attribute ("a,b,c", or nil before the data has loaded) as a set.
function CoachProgress.parse(attribute: unknown): Seen
	local seen: Seen = {}
	if type(attribute) == "string" then
		for id in string.gmatch(attribute, "[^,%s]+") do
			seen[id] = true
		end
	end
	return seen
end

-- The lesson a match starts at: 1 on a replay, else the first one not finished, nil when all are finished.
-- Lessons build on each other, so the coach starts at the first gap even if a later one was finished.
function CoachProgress.startAt(seen: Seen, replay: boolean): number?
	if replay then
		return 1
	end
	for i, id in CoachProgress.LESSONS do
		if not seen[id] then
			return i
		end
	end
	return nil
end

-- Can lesson `index` start now? Lessons 1-3 are about giving orders (the orders phase), 4 is watching the Tide (only
-- during one), 5 is what happened (only after a Tide the player watched). This matters when the coach starts in the
-- middle of things (a rejoin, a resumed lesson); during a normal run each lesson starts when the one before is done.
function CoachProgress.canStart(index: number, phase: string, watchedTide: boolean): boolean
	if index <= 3 then
		return phase == "orders"
	elseif index == 4 then
		return phase == "tide" or phase == "report"
	end
	return watchedTide and phase == "orders"
end

-- Show the trust card for the first offer this match? Once ever, or again on a replay.
function CoachProgress.showTrust(seen: Seen, replay: boolean): boolean
	return replay or not seen[CoachProgress.TRUST]
end

-- The id to save when lesson `index` is finished (nil for an unknown index).
function CoachProgress.idOf(index: number): string?
	return CoachProgress.LESSONS[index]
end

return CoachProgress
