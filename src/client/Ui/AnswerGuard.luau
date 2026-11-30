--!strict
-- One answer per offer: a second tap on the same pact offer before the server's reply arrives (the card can still be
-- up for a moment on a phone) must not send the answer twice. Pure Luau, no Roblox calls
-- (tests: test/client/AnswerGuard.spec.luau).
--
--   local allow = AnswerGuard.new(3)   -- seconds an answered offer stays blocked
--   if allow(offer.id, os.clock()) then FireServer(...) end
-- After the window the same id is allowed again (the server may have refused the first answer, e.g. it was too late).

local AnswerGuard = {}

function AnswerGuard.new(window: number): (id: number, now: number) -> boolean
	local last: { [number]: number } = {}
	return function(id: number, now: number): boolean
		local at = last[id]
		if at and now - at < window then
			return false
		end
		last[id] = now
		for other, t in last do -- forget old answers, so the table stays small over a long session
			if now - t > window * 4 then
				last[other] = nil
			end
		end
		return true
	end
end

-- The offer card's taps (found in a Studio test, 30 Nov: a double tap on Agree agreed to the NEXT offer, whose card
-- opened under the same finger before the second tap). `settle` seconds:
--   - after an answer, the next offer's card waits before it opens (waitBeforeOpen);
--   - a card that just opened, or just after an answer, ignores taps (acceptsTap).
export type Gate = {
	answered: (now: number) -> (),
	opened: (now: number) -> (),
	waitBeforeOpen: (now: number) -> number,
	acceptsTap: (now: number) -> boolean,
}

function AnswerGuard.card(settle: number): Gate
	local answeredAt, openedAt = -math.huge, -math.huge
	return {
		answered = function(now: number)
			answeredAt = now
		end,
		opened = function(now: number)
			openedAt = now
		end,
		waitBeforeOpen = function(now: number): number
			return math.max(0, answeredAt + settle - now)
		end,
		acceptsTap = function(now: number): boolean
			return now - openedAt >= settle and now - answeredAt >= settle
		end,
	}
end

return AnswerGuard
