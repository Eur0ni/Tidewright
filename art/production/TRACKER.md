# Tidewright art production tracker

One row per asset. **Stages:** Not started > Modeling > Geometry review ready > Geometry approved > Texturing >
Material review ready > Export ready.
- Each asset lives in its own folder here, with its .blend, build script, references, renders and a README.
- Visual references: `art/TIDEWRIGHT_Art_Pack` (not in Git, 182 MB).
- The approved ship (`prototypes/blender-ship`) is the quality bar and is never rebuilt.

| Asset | Folder | Stage | Triangles | Notes / decisions needed |
|---|---|---|---:|---|
| Ambient sperm whale | `ambient-whale/` | **Geometry review ready** (v2) | 4,820 | Size comparison 1x / 1.5x / 2x in `renders_scale/` (preferred 1.5x) |
| Figurehead: Plain Bow | `figureheads/plain-bow/` | **Geometry review ready** | 3,016 | Swept scroll on the stem head; rigging clear, seated |
| Figurehead: The Gull | `figureheads/gull/` | **Geometry review ready** (pass 4) | 4,796 | Three rows of layered carved feathers; coiled scroll |
| Figurehead: Sea Serpent | `figureheads/sea-serpent/` | **Geometry review ready** | 3,776 | Heavy coil, crested head, frill fins; scales come as carving in Stage B |
| Figurehead: The Whale | `figureheads/whale/` | **Geometry review ready** (pass 2) | 4,436 | Matched to its sheet: squared head, short jaw, small even teeth, corbel with wave scrolls |
| Figurehead: Lady of the Lantern | `figureheads/lady-of-the-lantern/` | **Pose checkpoint** | 4,460 | Pose and proportions only; face, hair and drapery pass after approval |
| Figurehead: The Kraken | `figureheads/kraken/` | **Geometry review ready** | 4,620 | Domed mantle, eight curling arms, lidded eyes |
| Lanterns (6) | `lanterns/` | **Corrected greybox, review ready** (2 passes) | 3,844-7,844 | All CLEAR on the ship. Decide: 1.3x size, Twin at the quarters vs compact. Sheets `review_sheets/P1-0*` |
| Banners (6) | `banners/` | **Corrected greybox, review ready** (2 passes) | 1,568 each | Flagstaff on the main truck (decision); UV check with pack artwork; sheets `P1-07..09` |
| Harbor house (benchmark) | `harbor/` | Not started | | Then merchant house, warehouse, Chandler, cottage, quay, pier, lighthouse |
| Harbor props | `props/` | Not started | | Captains' table and chairs keep their seat interactions |
| Board islands kit | `islands/` | Not started | | Visual only: the 21-island graph, coordinates and lanes never change |

## Bow reference for the figureheads
`prototypes/figureheads/bow-reference/` (PR #12): the bare v2 bow with a 1 m grid and the `ATT_Figurehead` mount
(25 deg). Measured room under the bowsprit: about 1 m tall and 2 m long.

