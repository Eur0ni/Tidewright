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

return AnswerGuard
