--!strict
-- BannerWindDriver: runs the wind for many banners and decides which ones get new poses, and how often, from the
-- camera's distance. Pure Luau: the Roblox side is injected (`apply`, `rest`), so it is tested offline
-- (BannerWind.spec.luau). Copied from art/production/banners/wind-script (Q21) for Q22 Stage D (DevBannerWind).
--   near (<= 200 studs): every frame; mid (<= 400): 20 per second; far (<= 650): 8 per second; beyond: holds still.
--   At most `maxActive` banners (nearest first) get poses in one frame; the rest hold their last pose.
--   Every banner's wave keeps moving (cheap), so one that starts updating again is in step with the others.

local BannerWind = require(script.Parent.BannerWind)

local Driver = {}
Driver.__index = Driver

export type Point = { X: number, Y: number, Z: number }
export type Tier = { distance: number, interval: number }
export type Config = {
	apply: (id: string, k: number, lift: number, twist: number, side: number, drop: number) -> (),
	rest: (id: string) -> (), -- put the banner's bones back to rest (removed, or the driver stops)
	maxActive: number?,
	tiers: { Tier }?,
}

type Item = {
	id: string,
	runner: BannerWind.Runner,
	position: Point,
	wait: number, -- seconds since its last pose
	posed: boolean,
}
type Due = { it: Item, d: number }

export type Driver = typeof(setmetatable(
	{} :: { config: Config, items: { [string]: Item }, tiers: { Tier }, maxActive: number },
	Driver
))

Driver.TIERS = {
	{ distance = 200, interval = 0 },
	{ distance = 400, interval = 1 / 20 },
	{ distance = 650, interval = 1 / 8 },
} :: { Tier }
Driver.MAX_ACTIVE = 12

function Driver.new(config: Config): Driver
	return setmetatable({
		config = config,
		items = {},
		tiers = config.tiers or Driver.TIERS,
		maxActive = config.maxActive or Driver.MAX_ACTIVE,
	}, Driver)
end

-- seconds between poses at this distance, or nil (holds still)
function Driver.interval(self: Driver, distance: number): number?
	for _, t in self.tiers do
		if distance <= t.distance then
			return t.interval
		end
	end
	return nil
end

function Driver.add(self: Driver, id: string, banner: BannerWind.Banner, position: Point, state: string, phase0: number?)
	assert(self.items[id] == nil, "banner already added: " .. id)
	self.items[id] = { id = id, runner = BannerWind.new(banner, state, phase0), position = position, wait = math.huge, posed = false }
end

function Driver.remove(self: Driver, id: string)
	local it = self.items[id]
	if it then
		self.items[id] = nil
		if it.posed then
			self.config.rest(id)
		end
	end
end

function Driver.setPosition(self: Driver, id: string, position: Point)
	local it = self.items[id]
	if it then
		it.position = position
	end
end

-- id = nil: every banner (the weather changes for the whole bay)
function Driver.setState(self: Driver, id: string?, state: string, blendTime: number?)
	for key, it in self.items do
		if id == nil or key == id then
			BannerWind.setState(it.runner, state, blendTime)
		end
	end
end

-- returns how many banners got a new pose this frame
function Driver.update(self: Driver, dt: number, camera: Point): number
	local due: { Due } = {}
	for _, it in self.items do
		BannerWind.step(it.runner, dt)
		it.wait += dt
		local dx, dy, dz = it.position.X - camera.X, it.position.Y - camera.Y, it.position.Z - camera.Z
		local d = math.sqrt(dx * dx + dy * dy + dz * dz)
		local iv = self:interval(d)
		if iv ~= nil and it.wait >= iv then
			table.insert(due, { it = it, d = d })
		end
	end
	table.sort(due, function(a: Due, b: Due): boolean
		return a.d < b.d
	end)
	local n = math.min(#due, self.maxActive)
	for i = 1, n do
		local it = due[i].it
		for k = 1, BannerWind.BONES do
			local lift, twist, side, drop = BannerWind.pose(it.runner, k)
			self.config.apply(it.id, k, lift, twist, side, drop)
		end
		it.wait = 0
		it.posed = true
	end
	return n
end

function Driver.destroy(self: Driver)
	for id in self.items do
		self:remove(id)
	end
end

return Driver
