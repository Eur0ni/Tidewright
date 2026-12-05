--!strict
-- BannerWind: the approved banner wind (Q14 v3: Calm, Breeze, Fresh) as a formula, so a script can drive the
-- 7 banner bones instead of playing clips. Pure Luau, no Roblox calls (tested offline: BannerWind.spec.luau).
-- Copied from art/production/banners/wind-script (Q21) for Q22 Stage D (DevBannerWind).; not in src/. The clip FBXs stay as the fallback.
--
-- Same numbers and formula as <banner>/export/<banner>_wind.json (wind_script_check.py: the formula matches the
-- approved clips within 0.0001 rad on all three states). Added for the script:
--   * continuous phase: the wave angle only ever moves forward, so a state change never jumps;
--   * smooth state changes: every number blends over BLEND_TIME seconds (smoothstep);
--   * Calm drape: the fly end sags a little (the review: "a little more drape in Calm"), as a drop of each bone,
--     not a bend (a bend in the cloth's own plane stretches it; measured: 3% of the length keeps stretch at 2.4%).

local BannerWind = {}

export type Params = {
	loop_s: number, -- seconds per wave
	A: number, -- side swing (rad)
	T: number, -- twist (rad)
	Lf: number, -- lift (rad)
	ripple: number,
	lag: number, -- wave delay per bone (rad)
	drape: number, -- the fly end's extra drop, share of the cloth length
}

export type Banner = {
	name: string,
	lengthRatio: number, -- cloth length / bone span (Hoist to Fly6); the drop is a share of the cloth length
	offset: number,
	ripple_phase: number,
	twist_phase: number,
	lift_phase: number,
	states: { [string]: Params },
}

export type Runner = {
	banner: Banner,
	state: string,
	phase: number, -- 0..2pi, only moves forward
	from: Params,
	to: Params,
	blend: number, -- 0..1 (1 = settled on `to`)
	blendTime: number,
}

BannerWind.BONES = 6 -- moving bones Fly1..Fly6 (bone 0, the Hoist, never moves)
BannerWind.BLEND_TIME = 1.5
-- measured in wind_script_check.py (anchor): Calm 3% of the length; Breeze keeps a third; Fresh none
BannerWind.DRAPE = { Calm = 0.03, Breeze = 0.01, Fresh = 0 } :: { [string]: number }

local TAU = 2 * math.pi

-- `wind` is one entry of BannerWindData.luau (a <banner>_wind.json plus the measured calm_drape and lengths);
-- a plain _wind.json works too (default drape, ratio 1)
function BannerWind.fromWind(wind: any): Banner
	local states: { [string]: Params } = {}
	local calm = wind.calm_drape or BannerWind.DRAPE.Calm
	for name, s in wind.states do
		local drape = BannerWind.DRAPE[name] or 0
		states[name] = {
			loop_s = s.loop_s,
			A = s.A,
			T = s.T,
			Lf = s.Lf,
			ripple = s.ripple,
			lag = s.lag,
			drape = drape * calm / BannerWind.DRAPE.Calm,
		}
	end
	return {
		name = wind.banner,
		lengthRatio = if wind.cloth_length_m and wind.bone_span_m then wind.cloth_length_m / wind.bone_span_m else 1,
		offset = wind.offset,
		ripple_phase = wind.ripple_phase,
		twist_phase = wind.twist_phase,
		lift_phase = wind.lift_phase,
		states = states,
	}
end

local function copy(p: Params): Params
	return { loop_s = p.loop_s, A = p.A, T = p.T, Lf = p.Lf, ripple = p.ripple, lag = p.lag, drape = p.drape }
end

local function smooth(x: number): number
	x = math.clamp(x, 0, 1)
	return x * x * (3 - 2 * x)
end

local function mix(a: Params, b: Params, w: number): Params
	local function m(x: number, y: number): number
		return x + (y - x) * w
	end
	-- the wave speed blends as a frequency, so the motion speeds up and slows down evenly
	local f = m(1 / a.loop_s, 1 / b.loop_s)
	return { loop_s = 1 / f, A = m(a.A, b.A), T = m(a.T, b.T), Lf = m(a.Lf, b.Lf), ripple = m(a.ripple, b.ripple), lag = m(a.lag, b.lag), drape = m(a.drape, b.drape) }
end

-- phase0: where in the wave the banner starts (seconds into the state's loop); 0 matches the clip's frame 0
function BannerWind.new(banner: Banner, state: string, phase0: number?): Runner
	local p = assert(banner.states[state], "no wind state " .. state)
	return {
		banner = banner,
		state = state,
		phase = ((phase0 or 0) / p.loop_s * TAU) % TAU,
		from = copy(p),
		to = copy(p),
		blend = 1,
		blendTime = BannerWind.BLEND_TIME,
	}
end

function BannerWind.params(r: Runner): Params
	if r.blend >= 1 then
		return r.to
	end
	return mix(r.from, r.to, smooth(r.blend))
end

-- change the wind; a change in the middle of another change starts from what is showing now
function BannerWind.setState(r: Runner, state: string, blendTime: number?)
	if state == r.state then
		return
	end
	local p = assert(r.banner.states[state], "no wind state " .. state)
	r.from = copy(BannerWind.params(r))
	r.to = copy(p)
	r.state = state
	r.blendTime = blendTime or BannerWind.BLEND_TIME
	r.blend = if r.blendTime <= 0 then 1 else 0
end

function BannerWind.step(r: Runner, dt: number)
	if dt <= 0 then
		return
	end
	local p = BannerWind.params(r)
	r.phase = (r.phase + dt / p.loop_s * TAU) % TAU
	if r.blend < 1 then
		r.blend = math.min(1, r.blend + dt / r.blendTime)
	end
end

-- Bone k (1..6): lift, twist, side (radians, Blender XYZ euler in the bone's rest frame: X first, then Y, then Z),
-- and drop (this bone's own extra drop, share of the cloth length; the bones below it follow, as in a chain).
function BannerWind.pose(r: Runner, k: number): (number, number, number, number)
	local p = BannerWind.params(r)
	local b = r.banner
	local t = r.phase + b.offset
	local g = 0.45 + 0.55 * k / 6
	local w = t - k * p.lag
	local side = p.A * g * math.sin(w) + p.ripple * p.A * g * (k / 6) ^ 2 * math.sin(2 * t - 2 * k * p.lag + b.ripple_phase)
	local twist = p.T * g * math.sin(w + b.twist_phase)
	local lift = p.Lf * g * math.sin(2 * t - k * p.lag + b.lift_phase)
	local drop = p.drape * ((k / 6) ^ 2 - ((k - 1) / 6) ^ 2)
	return lift, twist, side, drop
end

return BannerWind
