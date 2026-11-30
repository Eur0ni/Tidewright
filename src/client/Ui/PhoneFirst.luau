--!strict
-- The phone-first match HUD's switch, and what the other layers need to know about it (a PROTOTYPE,
-- prototypes/phone-first-hud). Studio only, off for every player: the Workspace attribute DevPhoneFirst = "on".
-- It is used on phones only (Layout.compact: a short screen) and only while a match runs (not in the lobby or on the over
-- screen), so PC, tablets and consoles never change. Ui/PhoneHud draws it; Ui/MatchHud, Ui/PactCards, Ui/RulesCard,
-- Ui/Tips, Ui/Coach and Match/StrategyCamera ask PhoneFirst.active() and step aside, or move to their phone place.
--
-- Shared places (screen points, the whole screen, top bar included; set by Ui/PhoneHud):
--   PhoneFirst.rects.map / log / left / teach   the free bay / the Ship's Log (right) / the diplomacy column (left) /
--                                               the teaching strip (top middle)
--   PhoneFirst.targets.Ready / Agree / CoachCard   controls the coach points at, and its card
--   PhoneFirst.pointAt(target)                  the coach's brass ring: a GuiObject, a Vector3 on the bay, or nil

local GuiService = game:GetService("GuiService")
local RunService = game:GetService("RunService")
local Workspace = game:GetService("Workspace")

local Layout = require(script.Parent.Layout)
local MatchState = require(script.Parent.Parent.Match.MatchState)

local PhoneFirst = {}

export type Rect = { x: number, y: number, w: number, h: number }

PhoneFirst.rects = {} :: { [string]: Rect }
PhoneFirst.targets = {} :: { [string]: GuiObject }
PhoneFirst.ledgerOpen = false -- the captains' ledger is open (the coach's card steps aside)
PhoneFirst.refreshCoach = nil :: (() -> ())? -- Ui/Coach's update, called when the ledger opens or closes
local pointer: ((any) -> ())? = nil

function PhoneFirst.enabled(): boolean
	return RunService:IsStudio() and Workspace:GetAttribute("DevPhoneFirst") == "on" and Layout.compact()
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

-- A screen point (points, top bar included) in a Layout-scaled layer's own units (Ui/Layout: below the top bar).
function PhoneFirst.toHud(x: number, y: number): Vector2
	return Vector2.new(x, y - GuiService:GetGuiInset().Y) / Layout.scale()
end

return PhoneFirst
