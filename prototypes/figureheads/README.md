# Figureheads: bow reference (before modelling)

**Status (1 Dec 2026): nothing modelled, nothing to approve yet.** These are the "bare v2 bow" renders that
`prototypes/blender-ship/FIGUREHEADS-BRIEF.md` asks for, so ChatGPT can paint each figurehead onto the real bow line at
the real size. They come from the approved `tidewright_ship.blend` (LOD0, untextured clay); the .blend is opened read
only and never saved.

| File | View |
|---|---|
| `bow-reference/1-side.jpg` | from starboard, orthographic, 1 m grid, waterline, metres |
| `bow-reference/2-three-quarter.jpg` | bow, three-quarter from above |
| `bow-reference/3-front.jpg` | head on, orthographic |
| `bow-reference/4-top.jpg` | from above, sails hidden: the bowsprit covers the mount |
| `bow-reference/5-close-side.jpg` | the stem head close up |
| `bow-reference/bow-clearances.json` | the numbers below |

Red ball = `ATT_Figurehead` (the approved 25 deg turn kept). Red rod = its forward axis, blue rod = its up axis (1.5 m
each).

## How much room a figurehead has (measured from the mount, LOD0)
| Direction | Free | Stopped by |
|---|---:|---|
| Straight ahead, level | 2.03 m | the bobstay |
| Ahead, 45 deg up | 2.36 m | the bowsprit |
| Along the mount's up axis | 1.06 m | the bowsprit |
| Straight up | 1.11 m | the bowsprit |
| Along the mount's forward axis | 4.95 m | the bowsprit (the axis runs under it) |

The mount is 3.90 m above the waterline, and the cutwater's tip is 0.24 m ahead of it, so a figurehead's base wraps the
stem head. So a figurehead fits in about **1 m tall and 2 m long** under the bowsprit: in Roblox that is about
0.45 x 0.85 studs (0.4261 studs per metre) on a 17-stud ship. From above it is hidden by the bowsprit, so it is
judged from the side and the three-quarter view (the harbor and the shop).

## Before any modelling
The six concept sheets `art/TIDEWRIGHT_Art_Pack/05_Figureheads/Model_Sheets/*_four_views.png` (Plain Bow, The Gull,
Sea Serpent, The Whale, Lady of the Lantern, The Kraken) are not in Git and are needed first. Then, per figurehead:
ChatGPT's paint-over on `1-side.jpg` and `2-three-quarter.jpg`, then geometry and clay renders, then stop for review.

## Rebuild
```
blender -b ../blender-ship/tidewright_ship.blend --factory-startup --python render_bow_reference.py -- bow-reference
```
Workbench only: 5 pictures in about 10 s on the second laptop (Intel HD 520).
