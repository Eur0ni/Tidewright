--!strict
-- The phone-first match HUD's switch, and what the other layers need to know about it (Layout B "the Ship's Log",
-- prototypes/phone-first-hud). Jakub and ChatGPT approved B as the phone DESIGN DIRECTION on 30 Nov 2026, not as the
-- players' default: players keep the old phone HUD (DEFAULT = "off") until B passes the Studio and real-phone tests
-- and Jakub approves it for players. Then DEFAULT = "on" is the whole change (and "off" again is the rollback).
-- Studio preview: the Workspace attribute DevPhoneFirst = "on" / "off" overrides DEFAULT, live (Studio only, and the
-- private test copy for real phones: TestBuild).
-- Used only on a short screen (Layout.compact: phones) while a match runs; PC, tablets and consoles never change.
-- Tests: test/client/PhoneFirst.spec.luau (node test/client/run.js).
-- Ui/PhoneHud draws it; Ui/MatchHud, Ui/PactCards, Ui/RulesCard, Ui/Tips, Ui/Coach and Match/StrategyCamera ask
-- PhoneFirst.active() / enabled() and step aside, or move to their phone place.
--
-- Shared places (screen points, the whole screen, top bar included; set by Ui/PhoneHud):
--   PhoneFirst.rects.map / log / left / teach   the free bay / the Ship's Log (right) / the diplomacy column (left) /
--                                               the teaching strip (top middle)
--   PhoneFirst.targets.Ready / Agree / CoachCard   controls the coach points at, and its card
--   PhoneFirst.pointAt(target)                  the coach's brass ring: a GuiObject, a Vector3 on the bay, or nil

local GuiService = game:GetService("GuiService")
local Workspace = game:GetService("Workspace")

local Layout = require(script.Parent.Layout)
local TestBuild = require(script.Parent.Parent.TestBuild)
local MatchState = require(script.Parent.Parent.Match.MatchState)

local PhoneFirst = {}

export type Rect = { x: number, y: number, w: number, h: number }

PhoneFirst.DEFAULT = "off" -- players: the old phone HUD. "on" only after Jakub approves Layout B for players
PhoneFirst.rects = {} :: { [string]: Rect }
PhoneFirst.targets = {} :: { [string]: GuiObject }
PhoneFirst.ledgerOpen = false -- the captains' ledger is open (the coach's card steps aside)
PhoneFirst.refreshCoach = nil :: (() -> ())? -- Ui/Coach's update, called when the ledger opens or closes
local pointer: ((any) -> ())? = nil

-- "on" or "off": DEFAULT, or in Studio the DevPhoneFirst attribute when it is set to one of the two.
function PhoneFirst.mode(): string
	if TestBuild.devSwitches() then -- Studio, or the private test copy (TestBuild)
		local override = Workspace:GetAttribute("DevPhoneFirst")
		if override == "on" or override == "off" then
			return override
		end
	end
	return PhoneFirst.DEFAULT
end

function PhoneFirst.enabled(): boolean
	return PhoneFirst.mode() == "on" and Layout.compact()
end

function PhoneFirst.active(): boolean
	return PhoneFirst.enabled() and MatchState.inMatch() and MatchState.phase ~= "over"
end

-- Runs fn when the switch or the screen changes (the match's own changes come through MatchState).
function PhoneFirst.onChanged(fn: () -> ())
	Workspace:GetAttributeChangedSignal("DevPhoneFirst"):Connect(fn)
	Layout.onChanged(fn)
end

function PhoneFirst.setPointer(fn: (any) -> ())
	pointer = fn
end

function PhoneFirst.pointAt(target: any)
	if pointer then
		pointer(target)
	end
end

-- Is a control really on screen: it and every frame above it Visible, and its ScreenGui Enabled. (A button's own
-- Visible stays true while the card around it is hidden: the coach's ring must not point at it then.)
function PhoneFirst.shown(g: GuiObject): boolean
	local node: Instance? = g
	while node do
		if node:IsA("GuiObject") then
			if not (node :: GuiObject).Visible then
				return false
			end
		elseif node:IsA("LayerCollector") then
			return (node :: LayerCollector).Enabled
		end
		node = node.Parent
	end
	return false -- not in a ScreenGui at all
end

-- A screen point (points, top bar included) in a Layout-scaled layer's own units (Ui/Layout: below the top bar).
function PhoneFirst.toHud(x: number, y: number): Vector2
	return Vector2.new(x, y - GuiService:GetGuiInset().Y) / Layout.scale()
end

return PhoneFirst
