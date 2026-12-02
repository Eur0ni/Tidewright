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
| Harbor buildings (9) | `harbor/` | **Corrected greybox, review ready** | 3,780-7,986 | Benchmark house + 8 variants incl. warehouse, lighthouse. Sheets `P2-*` |
| Quay, pier, props kit | `harbor/harbor_kit.blend` | **Corrected greybox, review ready** | 36-4,000 | Captains' table keeps the game's seat ring. Sheet `P3-01` |
| Assembled spawn harbor | `harbor/assembled/` | **Corrected greybox (2 passes), review ready** | ~153k in view | True-scale proposal of today's plan; decisions in harbor/README. Sheets `P4-*` |

| Island kit (bases, pines, settlements, forts) | `islands/islandkit.py` | **Corrected greybox, review ready** | ~3.1k per island | Studs, board scale. Sheet `P5-01` |
| 21-island board | `islands/board/` | **Corrected greybox (2 passes), review ready** | 65.6k islands | Real Map.luau data, game camera 600/300/140, phone framing. Sheets `P6-*` |

## Bow reference for the figureheads
`prototypes/figureheads/bow-reference/` (PR #12): the bare v2 bow with a 1 m grid and the `ATT_Figurehead` mount
(25 deg). Measured room under the bowsprit: about 1 m tall and 2 m long.


## Overnight review package (3 Dec)
PDFs: `powershell -ExecutionPolicy Bypass -File tools\review_pdfs.ps1` -> `review\Tidewright-P1..P6-*.pdf` (git-ignored). Individual sheets: `review_sheets\P*.jpg`; package notes `review_sheets\P*-notes.html`.
