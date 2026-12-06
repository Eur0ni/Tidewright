--!strict
-- WhaleFx: the living whale's water effects (Q22 review, 6 Dec: "spout particles, subtle surface wake, tail splash,
-- and water disturbance on surfacing and diving"). Pure data (tested offline: WhaleFx.spec.luau); WhaleRoblox.luau
-- builds the ParticleEmitters from it. The cues come from WhaleBrain (foam, spout, splash) and the wake follows its
-- state. Client only, decorative, one whale per match.
-- Textures: ambient-whale/fx/whale_{mist,foam,droplet,wake}.png, uploaded 5 Dec (Q22 Stage D) through Import 3D
-- (ambient-whale/export_fx_cards_glb.py) as images under Eur0ni; a group-owned game needs them uploaded by the group.
-- Budget: at most about 150 particles alive, only around a surfacing or a dive; phones and tablets pass quality 0.5.

local WhaleFx = {}

WhaleFx.TEXTURES = {
	mist = "rbxassetid://137676581161287",
	foam = "rbxassetid://129141362406074",
	droplet = "rbxassetid://114488115599850",
	wake = "rbxassetid://110810637599230",
} :: { [string]: string }

export type Spec = {
	texture: string,
	count: number?, -- a burst (Emit)
	rate: number?, -- continuous (the wake)
	lifetime: { number },
	speed: { number },
	spread: { number },
	size: { { number } }, -- (time 0..1, size in studs)
	transparency: { { number } },
	accel: { number },
	drag: number,
	flat: boolean, -- lies on the water (faces up)
	light: number,
	color: { number },
	rot: { number },
	back: number, -- studs behind the whale's middle (the wake, the tail splash)
	atSpout: boolean?, -- on the blowhole (ATT_Spout) instead of at the waterline
	upright: boolean?, -- faces the camera but keeps the world's up (a column stays a column from any angle)
	squash: { { number } }?, -- (time 0..1, -3..3): above 0 a particle is taller than wide
}

WhaleFx.SPECS = {
	-- the blow: a slanted column of mist that rises 4-6 studs, drifts a little with the wind and thins out
	spout = {
		-- Studio Play, 5 Dec: from the board's camera the column is seen end-on, so it must stay see-through
		-- Q23 (5 Dec, owner: "not a big white ball"): the same 18 particles, but narrow and tall instead of round puffs:
		-- smaller at the start, stretched upward (squash) and kept upright, a tighter cone, a little higher. The board
		-- camera now reads a thin column with a soft top instead of one white blob.
		texture = "mist", count = 18, lifetime = { 1.5, 2.2 }, speed = { 15, 19 }, spread = { 5, 5 },
		size = { { 0, 0.4 }, { 0.3, 1.25 }, { 1, 2.1 } }, transparency = { { 0, 0.62 }, { 0.4, 0.78 }, { 1, 1 } },
		accel = { 1.2, -7, 0 }, drag = 1.1, flat = false, light = 0, color = { 228, 234, 236 }, rot = { -6, 6 },
		back = 0, atSpout = true, upright = true, squash = { { 0, 1.4 }, { 0.5, 0.8 }, { 1, 0.1 } },
	},
	-- a patch of foam that spreads where the back breaks the surface or slides under
	-- Q24 (owners: "bright circular dive foam rings"): it starts fainter and greyer, grows less, and is gone sooner;
	-- the four pieces turn more, so their overlap reads as an irregular patch instead of one white ring
	foam = {
		texture = "foam", count = 4, lifetime = { 1.8, 2.8 }, speed = { 0.05, 0.05 }, spread = { 0, 0 },
		size = { { 0, 3.5 }, { 0.5, 6 }, { 1, 7 } }, transparency = { { 0, 0.58 }, { 0.3, 0.7 }, { 0.7, 0.9 }, { 1, 1 } },
		accel = { 0, 0, 0 }, drag = 0, flat = true, light = 0, color = { 204, 216, 214 }, rot = { -40, 40 }, back = 0,
	},
	-- a soft trail of churned water behind it while it swims at the surface
	-- Q24 ("disconnected wake pieces"): wider pieces from the start, more of them, shorter lives (rate x lifetime, the
	-- particles alive at once, stays 27-28), fading in instead of popping, so they overlap into one trail
	wake = {
		texture = "wake", rate = 8, lifetime = { 2.4, 3.4 }, speed = { 0.05, 0.05 }, spread = { 0, 0 },
		size = { { 0, 3.2 }, { 1, 5.5 } }, transparency = { { 0, 0.85 }, { 0.12, 0.64 }, { 0.55, 0.8 }, { 1, 1 } },
		accel = { 0, 0, 0 }, drag = 0, flat = true, light = 0, color = { 226, 236, 238 }, rot = { -5, 5 }, back = 4,
	},
	-- the flukes going down: a burst of drops that falls back, and a little foam
	splash = {
		texture = "droplet", count = 40, lifetime = { 0.8, 1.3 }, speed = { 7, 12 }, spread = { 30, 30 },
		size = { { 0, 0.35 }, { 1, 0.2 } }, transparency = { { 0, 0.15 }, { 0.8, 0.4 }, { 1, 1 } },
		accel = { 0, -32, 0 }, drag = 0.3, flat = false, light = 0.05, color = { 240, 246, 248 }, rot = { 0, 0 }, back = 5.5,
	},
} :: { [string]: Spec }

-- the wake's rate per whale state (particles a second, before quality)
WhaleFx.WAKE = { Under = 0, Surface = 5, Swim = 8, Dive = 4 } :: { [string]: number }

WhaleFx.SECOND_PUFF = { delay = 0.25, share = 0.4 } -- a blow has two parts: a smaller puff a moment after the first
WhaleFx.BUDGET = 150 -- particles alive at once, at most (computers; phones and tablets run at quality 0.5)

-- how many particles a burst sends at this quality (at least one)
function WhaleFx.count(name: string, quality: number): number
	return math.max(1, math.floor((WhaleFx.SPECS[name].count or 0) * quality + 0.5))
end

-- the most particles that can be alive at once at this quality (every burst of a clip counted as if all its
-- particles lived their longest, plus the wake at its fastest): the budget check
function WhaleFx.peakAlive(quality: number): number
	local function burst(name: string, q: number): number
		return WhaleFx.count(name, q)
	end
	local function wake(state: string): number
		return WhaleFx.WAKE[state] * quality * WhaleFx.SPECS.wake.lifetime[2]
	end
	local surfacing = burst("foam", quality) + burst("spout", quality) + burst("spout", quality * WhaleFx.SECOND_PUFF.share)
		+ wake("Surface")
	local diving = burst("foam", quality) * 2 + burst("splash", quality) + burst("foam", quality * 0.5) + wake("Dive")
	return math.max(surfacing, diving, wake("Swim"))
end

return WhaleFx
