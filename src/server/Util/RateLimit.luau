--!strict
-- Per-player token bucket rate limiter for client -> server remotes.
-- From roblox-brain/modules/RateLimit (first used in HauntedHouseBLOX).
-- Each limiter allows `burst` calls at once, refilling at `perSecond` calls per second.

local Players = game:GetService("Players")

export type Limiter = {
	allow: (Player) -> boolean,
}

local RateLimit = {}

function RateLimit.new(perSecond: number, burst: number): Limiter
	local buckets: { [Player]: { tokens: number, updated: number } } = {}

	Players.PlayerRemoving:Connect(function(player)
		buckets[player] = nil
	end)

	local function allow(player: Player): boolean
		local now = os.clock()
		local bucket = buckets[player]
		if not bucket then
			bucket = { tokens = burst, updated = now }
			buckets[player] = bucket
		end
		bucket.tokens = math.min(burst, bucket.tokens + (now - bucket.updated) * perSecond)
		bucket.updated = now
		if bucket.tokens < 1 then
			return false
		end
		bucket.tokens -= 1
		return true
	end

	return { allow = allow }
end

return RateLimit
