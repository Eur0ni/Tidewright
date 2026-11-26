--!strict
-- The one place a game talks to AnalyticsService (Roblox's Creator Dashboard: Funnels, Economy, Custom events).
-- From roblox-brain/modules/Analytics (first used in Airplanes, 2026-11-12). See ../../platform/analytics.md.
--
-- Roblox only takes these from the server of a published game: in Studio nothing is sent, the events only go into a
-- short list (Analytics.recent(), and Analytics.setPrinting(true) prints each one). Every call is safe anywhere:
-- bad numbers are skipped, it never yields or errors, and it stays under Roblox's per-server rate limit.
--
-- Setup (server): set ONBOARDING and CURRENCY below, then Analytics.init() before your systems start.
-- Use:
--   Analytics.onboarding(player, "First throw")                 -- a step of the new-player funnel (by name)
--   local go = Analytics.newSession()                           -- one go through a recurring funnel
--   Analytics.funnel(player, "Shop", go, 1, "Opened")
--   Analytics.currencyIn(player, 25, "Gameplay")                -- "Gameplay" is added up and sent once a minute
--   Analytics.currencyIn(player, 100, "TimedReward")
--   Analytics.currencyOut(player, 500, "Shop", "sword_2")       -- call after the balance attribute is updated
--   Analytics.event(player, "Boss result", 1, "dragon", "win")  -- up to 3 string fields
--
-- Limits (2026-11): 10 funnels, 100 custom event names, 20 transaction types, 100 item SKUs, 3 custom fields with string
-- values, 120 + 20 x players calls per minute per server.

local AnalyticsService = game:GetService("AnalyticsService")
local HttpService = game:GetService("HttpService")
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")

local Analytics = {}

-- The new-player funnel, in the order most players do it. Each step counts once per player, ever; steps done out of
-- order count (Roblox treats skipped steps as done). Never rename or reorder: add new steps at the end.
Analytics.ONBOARDING = {
	"Loaded",
	"Seated",
	"First order",
	"First capture",
	"First build",
	"First pact",
	"Turn 6",
	"Match finished",
	"Second match started",
}

-- The soft currency's name on the Economy page, and the Player attribute that holds the balance.
Analytics.CURRENCY = "Silver"
Analytics.BALANCE_ATTRIBUTE = "Silver"

local SEND = not RunService:IsStudio()
local LOG_SIZE = 60
local FLUSH_EVERY = 60

local log: { string } = {}
local printing = false
local sentThisMinute = 0
local minuteStarted = os.clock()
local dropped = 0
local onboardingDone: { [Player]: { [number]: boolean } } = {}
local pending: { [Player]: number } = {} -- "Gameplay" currency not sent yet

local function fields(a: string?, b: string?, c: string?): { [string]: string }?
	if not a and not b and not c then
		return nil
	end
	local out = {}
	if a then
		out[Enum.AnalyticsCustomFieldKeys.CustomField01.Name] = a
	end
	if b then
		out[Enum.AnalyticsCustomFieldKeys.CustomField02.Name] = b
	end
	if c then
		out[Enum.AnalyticsCustomFieldKeys.CustomField03.Name] = c
	end
	return out
end

local function allow(): boolean
	local now = os.clock()
	if now - minuteStarted >= 60 then
		minuteStarted = now
		sentThisMinute = 0
	end
	if sentThisMinute >= 100 + 20 * #Players:GetPlayers() then
		dropped += 1
		return false
	end
	sentThisMinute += 1
	return true
end

local function send(text: string, call: () -> ())
	if not allow() then
		return
	end
	table.insert(log, text)
	if #log > LOG_SIZE then
		table.remove(log, 1)
	end
	if printing then
		print(`[Analytics] {text}`)
	end
	if SEND then
		local ok, err = pcall(call)
		if not ok then
			warn(`[Analytics] {text}: {err}`)
		end
	end
end

local function valid(player: Player): boolean
	return player.Parent == Players and player.UserId > 0
end

function Analytics.onboarding(player: Player, stepName: string)
	local step = table.find(Analytics.ONBOARDING, stepName)
	if not step or not valid(player) then
		return
	end
	local done = onboardingDone[player]
	if not done then
		done = {}
		onboardingDone[player] = done
	end
	if done[step] then
		return
	end
	done[step] = true
	send(`onboarding {step} {stepName} ({player.Name})`, function()
		AnalyticsService:LogOnboardingFunnelStepEvent(player, step, stepName)
	end)
end

function Analytics.newSession(): string
	return HttpService:GenerateGUID(false)
end

-- a, b, c: up to 3 custom fields (Roblox only uses them on step 1, for filtering; e.g. which Robux item was prompted).
function Analytics.funnel(player: Player, funnelName: string, session: string, step: number, stepName: string, a: string?, b: string?, c: string?)
	if not valid(player) then
		return
	end
	send(`funnel {funnelName} {step} {stepName} {a or ""} {b or ""} ({player.Name})`, function()
		AnalyticsService:LogFunnelStepEvent(player, funnelName, session, step, stepName, fields(a, b, c))
	end)
end

local function economy(player: Player, flow: Enum.AnalyticsEconomyFlowType, amount: number, kind: string, sku: string?, field: string?)
	if amount ~= amount or amount <= 0 or amount == math.huge or not valid(player) then
		return
	end
	local balance = math.max(0, tonumber(player:GetAttribute(Analytics.BALANCE_ATTRIBUTE)) or 0)
	send(`economy {flow.Name} {math.floor(amount)} {Analytics.CURRENCY} {kind} {sku or ""} ({player.Name})`, function()
		AnalyticsService:LogEconomyEvent(player, flow, Analytics.CURRENCY, amount, balance, kind, sku, fields(field))
	end)
end

-- Currency a player got. kind "Gameplay" is added up and sent once a minute (frequent, small amounts).
function Analytics.currencyIn(player: Player, amount: number, kind: string, sku: string?)
	if kind == "Gameplay" then
		if pending[player] then
			pending[player] += amount
		end
		return
	end
	economy(player, Enum.AnalyticsEconomyFlowType.Source, amount, kind, sku, nil)
end

-- Currency a player spent ("Shop" + what they bought).
function Analytics.currencyOut(player: Player, amount: number, kind: string, sku: string?)
	economy(player, Enum.AnalyticsEconomyFlowType.Sink, amount, kind, sku, nil)
end

function Analytics.event(player: Player, name: string, value: number?, a: string?, b: string?, c: string?)
	local v = value or 1
	if v ~= v or not valid(player) then
		return
	end
	send(`event {name} {v} {a or ""} {b or ""} {c or ""} ({player.Name})`, function()
		AnalyticsService:LogCustomEvent(player, name, v, fields(a, b, c))
	end)
end

local function flush(player: Player)
	local amount = pending[player]
	if amount and amount > 0 then
		pending[player] = 0
		economy(player, Enum.AnalyticsEconomyFlowType.Source, amount, "Gameplay", nil, nil)
	end
end

function Analytics.recent(): { string }
	return table.clone(log)
end

function Analytics.dropped(): number
	return dropped
end

function Analytics.setPrinting(on: boolean)
	printing = on
end

function Analytics.init()
	local function added(player: Player)
		pending[player] = 0
	end
	Players.PlayerAdded:Connect(added)
	for _, player in Players:GetPlayers() do
		added(player)
	end
	Players.PlayerRemoving:Connect(function(player)
		flush(player)
		pending[player] = nil
		onboardingDone[player] = nil
	end)
	task.spawn(function()
		while true do
			task.wait(FLUSH_EVERY)
			for player in pending do
				flush(player)
			end
		end
	end)
end

return Analytics
