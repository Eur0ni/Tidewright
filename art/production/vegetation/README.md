# Vegetation optimisation prototype (Q13)

**Status:** prototype for review (started 4 Dec). Nothing here is in the harbor or the game until it is approved.
The detailed Q12 pines (`islands/flora.pine_hq`) stay unchanged as the visual benchmark.

**Why:** the Q12 harbor's ground group (hill, pines, gorse, rock) went from 7.6k to 64.4k triangles for the close-up
look. Review (4 Dec): prototype a ~20k version, with 20k as a target, not a quality limit; natural branch silhouettes,
alpha-textured needle clusters, irregular crown density, gaps between branches, variation between trees, simple
distant LODs, grass/gorse/soil/rock transitions; no flat stars, stacked green blocks or low-poly cones; measure
transparency overdraw against geometry instead of assuming cards are cheaper on phones.

## Files
- `needles.py`: the needle textures, drawn with numpy (no bake). `tex/needle_cards_*` is a 1024 RGBA atlas of four
  sprays (branchlet A, branchlet B, tuft, sparse with old needles). `tex/needle_mass_*` is a 512 opaque tile for the
  crown cores.
- `pines2.py`: one natural skeleton per tree (umbrella, maritime, windswept, young), dressed in one of three ways:
  - `cards`: alpha sprays only;
  - `geometry`: opaque cores with needle-bundle spikes, no transparency;
  - `hybrid`: a smaller core plus a few sprays round its rim.

  Plus `lod1` (cores only, neighbours merged) and `lod2` (a few masses).
- `veg_materials.py`: the image materials (what a SurfaceAppearance can show), plus the overdraw-counting materials.
- `proto_pines.py`: renders and measurements (jobs `veg-*` in `tools/jobs_phase2.ps1`).
  - Each style: one tree from across the street, at arm's length, and its overdraw (every front face, and after the
    depth test).
  - A hillside of 8 pines with gorse, rock, needle litter and a path: benchmark against optimised, near and far.
  - Facts in `renders/facts/*.json`.

## What is not verified (needs Roblox Studio)
- **Transparency:** how Roblox sorts alpha cards inside one MeshPart (SurfaceAppearance AlphaMode Transparency), and
  whether they cast shadows.
- **Phone cost:** the overdraw counts here are a model of GPU work, not a measurement.
- **Distance:** how mipmapped alpha thins the cards far away.
- **Custom normals:** whether the custom foliage normals survive the import.
- **Terrain grass:** what Roblox Terrain grass (decoration) looks like at each graphics level, if we use it for the
  hill.
