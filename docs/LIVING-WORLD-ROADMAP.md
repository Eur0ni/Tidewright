# Tidewright: living world and extended camera roadmap

The owner's direction of 5 Dec 2026 ("Living world and extended camera roadmap"), recorded for later production.
**It does not delay the Q22 development integration (Phase A).** No merging, publishing or production replacement
without the owner's explicit approval. Keep the memory watchdog and one heavy job at a time on the second laptop.

**Status 12 Dec 2026 (Q28 done, all behind dev switches, nothing public):** Q28 added harbor folk and cormorants on
every close-up island kind, turning windmill sails, quiet harbor sounds, coursed-stone forts, the Kraken v4 and
Serpent v3 (still development-only, `DevMyths` false), and real-time clips of every animal
(`art/production/INTEGRATION-AUDIT.md` section 11). Seals stay excluded. Waiting for the owners' review of Q28.

**Status 7 Dec 2026 (Q27, all behind dev switches, nothing public):** Phase C framework done (`Match/Ambient/`:
pooling, LOD by camera range, quality, cleanup, deterministic encounters). Wildlife: dolphins, gulls and fish schools
(priority 1) and the humpback and basking shark (priority 2) in; cormorants not started; seals not started (deferred,
as written). Settlements (Phase E): chimney smoke, the lighthouse lamp and one boat per close-up harbor; workers,
windmill motion and sounds not done. Folklore: the Kraken and Sea Serpent as development-only prototypes
(`prototypes/legends/`), never enabled for players. Results: `art/production/INTEGRATION-AUDIT.md` section 10.

## 1. Creative direction
- A mature, historically inspired maritime strategy game with a light touch of traditional sailors' folklore.
- The world feels inhabited, natural and atmospheric: realistic wildlife, coastal settlements, maritime activity and
  environmental motion are the foundation.
- Mythical creatures are extremely rare environmental encounters, never a central feature. Not a fantasy monster game.
- The legends stay exceptional, mysterious and memorable.

## 2. Production order (later phases never block earlier milestones)
| Phase | Work | Status (5 Dec) |
|---|---|---|
| A | Finish the Q22 Roblox development integration: Layout B spawn harbor, complete strategy board, approved islands and forts, ships and cosmetics, banner wind, the existing sperm whale, the approved environment. Measure the integrated game's performance before adding anything. | In progress on `dev/integration` (Stages A-D in; Stage E acceptance and the performance baseline running) |
| B | Prototype and validate the extended camera (section 3) | Not started |
| C | The shared ambient architecture (section 4) and its performance baseline | Not started |
| D | Dolphins, seagulls, fish schools | Not started |
| E | Local settlement activity and ocean animation (sections 7, 8) | Not started |
| F | More approved natural wildlife (basking shark, humpback whale; cormorants later) | Not started |
| G | Original Kraken and Sea Serpent concepts | Not started; concept approval is mandatory |
| H | Produce and integrate the two mythical creatures step by step | Only after concept approval and performance validation |

## 3. Extended strategy camera (Phase B)
The owner wants closer zoom, in the spirit of grand strategy games such as Europa Universalis: houses, harbors, ships,
wildlife and environmental details can be inspected. The current strategic camera and gameplay framing stay.
- **Distances to prototype (experimental, not final):** strategic overview about 600 studs; regional strategy about
  140-300 studs; close inspection 30-60 studs to start; optional cinematic inspection of ships, islands and wildlife.
- **First investigate the real camera code** (`src/client/Match/StrategyCamera.luau` and its callers) before changing it.
- **Support:** smooth continuous zoom; zoom toward the cursor on PC; pinch-to-zoom on phones; controller zoom; optional
  rotation and pitch while inspecting; focus on islands, ships and wildlife; an immediate return to the strategic view;
  restoring the previous camera position; no clipping through geometry (collision protection).
- **Never** interfere with orders, diplomacy, selection or the Ready controls. Inspection must not reveal hidden
  information (fog turns) or give a competitive advantage.
- Use the existing LOD0 models where they fit; never load all 21 islands at full detail at once.
- Inspect buildings, cliffs, vegetation, waterfronts, forts and ships at the new distances and fix meaningful
  weaknesses the closer camera exposes.

## 4. Shared ambient environment system (Phase C)
One lightweight shared architecture for: wildlife, decorative boats, environmental animation, particles, ambient audio,
distance-based activation, geometry and animation LODs, object pooling, quality settings, cleanup and match
transitions. Separate from authoritative gameplay: decorative things never affect movement, combat, ownership, coin,
orders or match outcomes. (Today's whale, `Match/Whale` + `Match/WhaleLive`, and banner wind, `Match/BannerWindLive`,
are the first two clients of the pattern: client only, one switch each, distance limits, cleanup on match change.)

## 5. Natural marine wildlife
Every new visible creature is modeled in Blender: biological references, convincing anatomy, original geometry,
realistic materials, believable movement.
- **Priority 1, dolphins:** a recognizable natural species. Swimming, surfacing, diving, short jumps, small pods (3-5
  to test) with varied phases and spacing; sometimes they accompany sailing ships. Restrained wakes and splashes. They
  never obstruct selection or ship movement.
- **Priority 1, seagulls:** realistic maritime gulls. Gliding, wingbeats, banking, landing, taking off, occasional
  fishing dives. Small groups around harbors and fishing settlements; restrained spatial calls. Less or no detailed
  animation when zoomed out.
- **Priority 1, fish schools:** lightweight schools around docks, coves and shallow coast. No per-fish physics or AI;
  coherent movement with natural variation. Mainly a reward for close inspection.
- **Priority 2, basking shark:** biologically believable and harmless: dorsal fins, body shape, slow swimming;
  occasional sightings in deeper water; never aggressive to ships.
- **Priority 2, humpback whale:** a distinct animal, not a reskinned sperm whale: long pectoral fins, its own
  proportions. Swimming, surfacing, diving, occasional breaching. Avoid too much large-animal activity at once.
- **Priority 3, cormorants:** maybe later (performance and priorities); diving, gliding and resting unlike gulls.
- **Deferred, seals:** do not start. Reconsider only if the extended camera shows they would clearly help.

## 6. Extremely rare maritime folklore
Only two mythical creatures are authorized, for future concept work: **the Kraken and the Sea Serpent** (both tie to the
existing figureheads). Not the Crimson Leviathan, Phantom Ray or Ancient Turtle; no other mythical creature without
owner approval; never copy another game's creature designs. Original concept approval comes before detailed Blender work.
- **Kraken:** original, from traditional maritime myth and real cephalopod anatomy. Enormous but believable scale,
  natural mantle, tapering arms, convincing sucker placement, fluid underwater movement, restrained and mysterious.
  Most sightings: a few enormous tentacles rising briefly from distant open water; a full body is not needed. Never
  attacks ships or touches the strategy game.
- **Sea Serpent:** original, from sailors' legends and the carved figurehead. Long powerful marine body, distinctive
  but believable head, restrained crest and fins, dark green, bronze or muted natural colours, fluid serpentine
  swimming. A sighting may show the head and a few coils before it disappears. No exaggerated fantasy styling, neon or
  cartoon dragon anatomy.
- **Encounters:** extremely rare; most matches have none; at most one mythical encounter per match as the first rule
  (exact odds need owner approval). Significant encounters are synchronized for all players from shared match timing.
  Outside lanes, ownership rings and important areas. Never interrupt play, force the camera or hide strategic
  information. No boss fights, special resources, monster attacks or rewards without separate owner approval.
  Development-only triggers for checking.

## 7. Living settlements (Phase E)
Subtle activity that makes islands feel inhabited.
- **Spawn harbor and great ports:** dockworkers and fishermen, small decorative boats, moving cargo hoists, gently
  rocking moored boats, hanging signs, moving fabric awnings, chimney smoke, warm window light, lighthouse activity.
- **Fishing coves:** fishing boats, nets, fishermen, turning windmills, coastal birds, fish schools.
- **Reefs:** breaking waves, rock splashes, seabirds, beacon activity.
- People mostly at the spawn harbor or in close inspection. No expensive humanoid NPC simulation on every island:
  lightweight animated meshes and set motion loops. Decorative boats must be instantly told apart from playable warships.

## 8. Ocean and atmosphere
Keep the approved blue-green water and warm late-afternoon light. Restrained motion: ship wakes, coastal waves,
shoreline foam, rock splashes, wildlife water displacement, moving clouds, subtle mist, wind in vegetation, lighthouse
light, spatial environmental audio. Weather stays decorative. Never hide strategic information or undo the approved
glare fix (proposal D). No excessive effects.

## 9. Performance requirements
The added creatures and activity must not make Tidewright noticeably slower.
- First measure the integrated development build (Phase A), then add systems **one at a time** and measure each.
- **Techniques:** client-side decorative animation; minimal replication; shared textures; geometry and animation LODs;
  camera-distance activation; frustum-aware culling where it helps; object pooling; strict active-entity limits;
  strict particle budgets; slower updates far away; no needless physics; no decorative humanoid pathfinding; no
  uncontrolled per-creature update connections; automatic quality reduction; a separate switch per feature; complete
  cleanup.
- At full-board zoom, individual fish, dockworkers and detailed bird animation stay off unless clearly visible; close
  inspection wakes only the local detail.
- **Proposed first budget:** about 5 % extra typical frame time for the whole ambient system. A proposal, not a measured
  capability, and never a reason to exceed existing device targets.
- **Measure:** median and 95th-percentile frame times, spikes, CPU and GPU cost, memory and texture memory, draw calls,
  active geometry, animation cost, particle cost. Test fast camera moves, zoom transitions, ordinary matches and the
  worst case of visible wildlife. Compare each system on and off. Revise or defer anything that costs too much. Never
  lower the quality of approved assets to fit more activity.

## 10. Artistic quality and verification
The established Blender workflow: references -> original concepts -> editable geometry -> rendering -> critical visual
review -> correction -> comparison -> materials -> LODs -> animation -> isolated integration -> measured acceptance.
Preserve all approved assets and the maritime identity. Routine corrections inside approved designs may go on.
Automated tests alone never establish artistic or performance acceptance.
