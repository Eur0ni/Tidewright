--!strict
-- Every sound in the game goes through here, so all the levels live in one place (lesson audio-too-loud).
-- Groups: SoundService.Master → Music / Effects / Ambient. The Settings "Music" slider sets Music, the "Sounds"
-- slider sets Effects and Ambient together. From Airplanes' Sounds.luau (2026-11-11).

local Players = game:GetService("Players")
local SoundService = game:GetService("SoundService")
local TweenService = game:GetService("TweenService")

-- Sound ids by name. Only ProSoundEffects / APMOfficial (lesson finding-licensed-sounds). "" = silent for now.
local IDS: { [string]: string } = {
	Click = "",
	Hum = "", -- a looped hum for portals (use SoundLevels.loop)
	Paper = "rbxassetid://9125722939", -- the offer card: Pro Sound Effects "Paper Movement Cu Handling Grabs Flips Waving 14"
	-- The bay (Match/MatchSounds, 2026-11-28). All Pro Sound Effects; Jakub to judge by ear.
	Water = "rbxassetid://9120571336", -- loop: "Water Lap Glugs 1", calm lapping by a dock or hull, 27 s
	Gulls = "rbxassetid://9118858002", -- loop: "Seagulls 1", a flock; faded in now and then, far away (MatchSounds)
	Bell = "rbxassetid://9113585009", -- orders lock: "Brass Hand Bell 5", taps then a long ring, 8.5 s
	Horn = "rbxassetid://9120287545", -- a fight in the Tide: "Tugboat Horn 2", 3.1 s, played a little low
	Foghorn = "rbxassetid://9120287542", -- a fog turn: "Tugboat Horn 1", 3.9 s, slowed to a long low blast
	-- Q28 close-up harbors (Match/Ambient/HarborSounds), both vetted in roblox-brain/assets/sounds.md:
	Marina = "rbxassetid://9112829678", -- loop: "Marina Ambience 5", rigging, soft creaks, gulls, 62 s; only near a harbor
	Creak = "rbxassetid://9120830278", -- now and then: "Wood Creak 2", a single soft timber creak by a pier
}

-- How loud (one-shots are also multiplied by EFFECTS_LEVEL) and how fast each sound plays. 1 = as recorded.
-- Quiet first: test at 100% system volume (lesson audio-too-loud).
-- Balanced by measurement (2026-11-28). PlaybackLoudness is the recording's own loudness (it ignores Volume), so what
-- you hear is about loudness x volume (x EFFECTS_LEVEL for one-shots). Average / peak: Water 8 / 52, Gulls 2 / 6,
-- Bell 10 / 371 (a sharp strike), Horn 7 / 43, Foghorn 4 / 44, Paper 6 / 40. Heard peaks with these levels: water ~6,
-- paper ~8, horns ~12, bell ~20 (a clear signal, not a jolt; at 0.4 it was ~80), far gulls under the water.
local LEVELS: { [string]: { volume: number, pitch: number? } } = {
	Paper = { volume = 0.35 },
	Water = { volume = 0.12 },
	Gulls = { volume = 0.25 },
	Bell = { volume = 0.1 },
	Horn = { volume = 0.5, pitch = 0.85 },
	Foghorn = { volume = 0.5, pitch = 0.6 },
}

-- The levels with both sliders at 100%. Start quiet; test at 100% system volume.
local MUSIC_ID = "" -- e.g. an APM "Bed Version" track (lesson music-from-apm)
local BOSS_MUSIC_ID = "" -- optional: plays while the local player has the attribute FIGHT_ATTRIBUTE
local FIGHT_ATTRIBUTE = "InBossFight"
local MUSIC_VOLUME = 0.1
local BOSS_MUSIC_VOLUME = 0.13
local EFFECTS_LEVEL = 0.55 -- every one-shot's volume is multiplied by this
local FADE = TweenInfo.new(1.5, Enum.EasingStyle.Sine)
local JOIN_FADE = TweenInfo.new(6, Enum.EasingStyle.Sine, Enum.EasingDirection.In)

local SoundLevels = {}

export type GroupName = "Effects" | "Music" | "Ambient"

local function master(): SoundGroup
	local existing = SoundService:FindFirstChild("Master")
	if existing and existing:IsA("SoundGroup") then
		return existing
	end
	local made = Instance.new("SoundGroup")
	made.Name = "Master"
	made.Volume = 1
	made.Parent = SoundService
	return made
end

local function group(name: string): SoundGroup
	local parent = master()
	local existing = parent:FindFirstChild(name)
	if existing and existing:IsA("SoundGroup") then
		return existing
	end
	local made = Instance.new("SoundGroup")
	made.Name = name
	made.Volume = 1
	made.Parent = parent
	return made
end

function SoundLevels.group(name: GroupName): SoundGroup
	return group(name)
end

function SoundLevels.id(name: string): string
	return IDS[name] or ""
end

-- The level a sound plays at (LEVELS), 0.6 when it has none.
function SoundLevels.level(name: string): number
	local entry = LEVELS[name]
	return if entry then entry.volume else 0.6
end

-- A quiet 2D loop heard the same everywhere (the bay's water), in the Ambient group; one per name.
-- nil when the name has no id.
function SoundLevels.ambient(name: string): Sound?
	local id = SoundLevels.id(name)
	if id == "" then
		return nil
	end
	local existing = SoundService:FindFirstChild("Ambient_" .. name)
	if existing and existing:IsA("Sound") then
		return existing
	end
	local sound = Instance.new("Sound")
	sound.Name = "Ambient_" .. name
	sound.SoundId = id
	sound.Looped = true
	sound.Volume = SoundLevels.level(name)
	sound.SoundGroup = group("Ambient")
	sound.Parent = SoundService
	sound:Play()
	return sound
end

-- 0..1 from a Settings slider (this player only). "Effects" turns Ambient with it.
function SoundLevels.setVolume(name: "Effects" | "Music", volume: number)
	local value = math.clamp(volume, 0, 1)
	group(name).Volume = value
	if name == "Effects" then
		group("Ambient").Volume = value
	end
end

function SoundLevels.getVolume(name: "Effects" | "Music"): number
	return group(name).Volume
end

export type LoopOptions = { volume: number, near: number, far: number }

-- A quiet looped sound on a part or attachment, full volume within `near` studs and silent from `far` on.
-- Keep volume under 0.2 and far at 25-40. nil when the name has no id.
function SoundLevels.loop(name: string, parent: Instance, options: LoopOptions): Sound?
	local id = SoundLevels.id(name)
	if id == "" then
		return nil
	end
	local sound = Instance.new("Sound")
	sound.Name = name
	sound.SoundId = id
	sound.Looped = true
	sound.Volume = options.volume
	sound.RollOffMode = Enum.RollOffMode.InverseTapered
	sound.RollOffMinDistance = options.near
	sound.RollOffMaxDistance = options.far
	sound.SoundGroup = group("Ambient")
	sound.Parent = parent
	sound:Play()
	return sound
end

-- A one-shot that everyone hears the same (UI, level up). No volume: its LEVELS entry.
function SoundLevels.play(name: string, volume: number?)
	local id = IDS[name]
	if not id or id == "" then
		return
	end
	local sound = Instance.new("Sound")
	sound.SoundId = id
	sound.Volume = (volume or SoundLevels.level(name)) * EFFECTS_LEVEL
	local entry = LEVELS[name]
	sound.PlaybackSpeed = if entry and entry.pitch then entry.pitch else 1
	sound.SoundGroup = group("Effects")
	sound.Parent = SoundService
	sound.Ended:Connect(function()
		sound:Destroy()
	end)
	sound:Play()
end

-- A one-shot from a part in the world, gone by `far` studs. pitch: 1 = as recorded; wobble it a little for repeats.
function SoundLevels.playAt(name: string, parent: Instance, volume: number, far: number, pitch: number?)
	local id = IDS[name]
	if not id or id == "" then
		return
	end
	local sound = Instance.new("Sound")
	sound.SoundId = id
	sound.Volume = volume * EFFECTS_LEVEL
	sound.PlaybackSpeed = pitch or 1
	sound.RollOffMode = Enum.RollOffMode.InverseTapered
	sound.RollOffMinDistance = math.max(far * 0.15, 4)
	sound.RollOffMaxDistance = far
	sound.SoundGroup = group("Effects")
	sound.Parent = parent
	sound.Ended:Connect(function()
		sound:Destroy()
	end)
	sound:Play()
end

local function track(name: string, id: string): Sound
	local music = Instance.new("Sound")
	music.Name = name
	music.SoundId = id
	music.Looped = true
	music.Volume = 0
	music.SoundGroup = group("Music")
	music.Parent = SoundService
	return music
end

-- Client: the music starts silent and creeps in over 6 s. With a boss track, it crossfades while the local player
-- has FIGHT_ATTRIBUTE = true.
function SoundLevels.startMusic()
	if MUSIC_ID == "" or SoundService:FindFirstChild("BackgroundMusic") then
		return
	end
	local calm = track("BackgroundMusic", MUSIC_ID)
	calm:Play()
	if BOSS_MUSIC_ID == "" then
		TweenService:Create(calm, JOIN_FADE, { Volume = MUSIC_VOLUME }):Play()
		return
	end
	local boss = track("BossMusic", BOSS_MUSIC_ID)
	local player = Players.LocalPlayer
	local fading: { [Sound]: Tween } = {}
	local joining = true

	local function fade(sound: Sound, volume: number)
		local old = fading[sound]
		if old then
			old:Cancel()
		end
		if volume > 0 and not sound.IsPlaying then
			sound:Resume()
		end
		local tween = TweenService:Create(sound, if joining and volume > 0 then JOIN_FADE else FADE, { Volume = volume })
		fading[sound] = tween
		tween.Completed:Connect(function(state)
			if state == Enum.PlaybackState.Completed and volume == 0 then
				sound:Pause()
			end
		end)
		tween:Play()
	end

	local function update()
		if player:GetAttribute(FIGHT_ATTRIBUTE) == true then
			if not boss.IsPlaying then
				boss.TimePosition = 0
			end
			fade(calm, 0)
			fade(boss, BOSS_MUSIC_VOLUME)
		else
			fade(boss, 0)
			fade(calm, MUSIC_VOLUME)
		end
	end
	player:GetAttributeChangedSignal(FIGHT_ATTRIBUTE):Connect(update)
	update()
	joining = false
end

return SoundLevels
