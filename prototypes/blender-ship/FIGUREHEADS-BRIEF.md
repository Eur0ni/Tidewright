# Figureheads, lanterns, banner: technical brief for the next Blender stage

Status: **nothing modelled, nothing approved.** Each figurehead gets its own geometry checkpoint and its own visual
review (Jakub's rule). This file only says where things mount and what the import needs.

## Mount points (measured from the approved .blend, `build_ship.py` ATTACH)
| Mount | Roblox (studs, model frame) | Turn | Used by |
|---|---|---|---|
| Figurehead | (0, 1.662, -6.459) | 25 deg about X: leans with the stem | 6 figureheads |
| LanternStern | (0, 2.416, 6.051) | none | every lantern |
| LanternStarboard / LanternPort | (+/-0.790, 2.262, 6.008) | none | Twin Lanterns only |
| Banner | (0, 13.116, 0.046) | none | 6 banners |
| CaptainPennant | (0, 12.151, -3.457) | none | captain colour, **never a cosmetic** |
Model frame: origin midship on the waterline, bow at -Z, starboard +X, 17 studs long (0.4261 studs per Blender metre).

**Fixed 30 Nov:** the figurehead's 25 deg turn was lost on the way to Roblox (the export carried positions only, so
the mount stood upright). `export_roblox.py` now writes an `axes` table, `ShipV2Data.luau` has it, `ShipV2Import`
uses it, and the three models in `assets/ShipsV2` were updated (Orientation 25, 0, 0; checked in Studio).

## What every figurehead must follow
- Built in Blender as its own object, origin on the `ATT_Figurehead` empty and aligned to it (so it lands on the
  Roblox attachment with no offset or extra turn). Same scale as the ship .blend (metres).
- Stays clear of the bowsprit, the bobstay and the jib's foot (check in the .blend from the side and from above).
- LOD0 only to start (harbor and shop are where it is seen). Proposal, to confirm: up to ~2,500 triangles at LOD0,
  ~600 at LOD1, none at LOD2 (at the board's start view the whole ship is ~20 pixels long).
- Materials from the ship's sets (Fitting_Wood, Brass, Iron, painted wood): no new texture sheets unless approved.
- Moderation-safe and no real religious symbols (the "Lady of the Lantern" is a harbor figure, not a saint).

## Per figurehead: references needed before modelling
Art pack `05_Figureheads/Model_Sheets/*_four_views.png` exists for all six (ChatGPT concept sheets):
Plain Bow, The Gull, Sea Serpent, The Whale, Lady of the Lantern, The Kraken. Missing for each: a side view drawn on
the real bow line (the sheets show a generic bow) and a size against the mount. Proposal: one render per figurehead of
the bare v2 bow from the side and three-quarter, with a 1 m grid, for ChatGPT to paint on.

## The sperm whale (two separate uses, do not mix them)
1. **The Whale figurehead**: carved oak, follows the rules above.
2. **The board-look whales** (`prototypes/board-look`, not in the game): animals swimming in the bay seen from the
   strategy camera. Today they are made of plain parts (prototype only). A proper one needs: a Blender mesh with a
   simple rig (body, flukes, jaw) or 3 baked poses, about 2,000 triangles, one 256-512 px texture, a Roblox
   animation for surface / spout / dive, and the whole-board LOD in mind (seen from 600 studs).

## Lanterns and banner
- Lanterns swap the Brass and Lantern_Glass pieces at LanternStern (Twin Lanterns adds the two side mounts). Their
  glow must stay cozy, not blinding (PointLight range <= 8 studs, brightness <= 1.5; proposal).
- Banners replace the Banner cloth only. The captain pennant (CaptainPennant mount) never changes with a banner.
