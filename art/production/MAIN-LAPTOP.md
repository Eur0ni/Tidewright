# Running the expensive jobs on the main laptop (optional)

The second laptop stays the Tidewright production machine. Final material renders, texture bakes and big scenes can
also run on the main laptop's GTX 1650 (CUDA and OptiX in Cycles, 4 GB). The jobs are the same files: nothing in
them is tied to one machine. **Nobody starts this automatically.** Jakub decides when, and it must not disturb
Odyssey 9 or a running Rojo.

## What travels with the branch
- Sources: every `.blend` and builder script in `art/production/` (relative paths, run from the folder named in the
  job), the shared material library `tools/matlib.py` (procedural: no texture files needed for the harbor).
- Job lists: `tools/jobs_phase2.ps1` (`Name`, `Group`, working folder, arguments, expected outputs).
- Runner: `tools/blendrun.ps1`. It finds Blender by itself (or `-Blender <exe>`, or `TIDEWRIGHT_BLENDER`), runs one
  Blender at a time, guards memory and writes `review/render-ledger.csv`.
- Not in Git: the ship's textures (run `prototypes/blender-ship/make_textures.py` once, only for ship scenes) and the
  art pack (`art/TIDEWRIGHT_Art_Pack`, only for banner and reference jobs).
- Needs **Blender 5.3**; another version prints a warning, and its results must be checked before they are trusted.

## Steps
1. Close games and Studio: a running game filled this card before (`roblox-brain/lessons/jakubs-laptop.md`).
2. Work in a separate worktree so the main Tidewright folder (and its Rojo) is never switched:
   `git -C Tidewright fetch` then `git -C Tidewright worktree add ..\Tidewright-art art/blender-production`
3. Check the card from Blender's side, not from the spec sheet:
   from the worktree folder: `& "C:\Program Files\Blender Foundation\Blender 5.3\blender.exe" -b --factory-startup --python art\production\tools\gpu_check.py -- render=1`
   It writes `review/gpu-check.json`: the backends Blender sees, the device it will use, free graphics memory
   (nvidia-smi), and the same test scene timed on the CPU and the GPU (`review/gpu-check/test-cpu.jpg`, `test-gpu.jpg`
   must look the same). Use the GPU only if it is listed, picked, and faster. For comparison, this second laptop: no
   Cycles GPU, CPU test 34 s (3 Dec).
4. Run a batch from `art\production`, resumable after any stop (`-NewerThan` = when you started it):
   `powershell -ExecutionPolicy Bypass -File tools\blendrun.ps1 -Jobs tools\jobs_phase2.ps1 -Only hv2,bv2-townhouse-wide -NewerThan "2026-12-04 18:00" -MinFreeMB 3000 -StopFreeMB 1500`
5. Commit only the outputs that batch wrote (`git commit -m "..." -- <paths>`), push, and remove the worktree.

## If the GPU runs out of memory
Cycles stops the job with "out of memory" (the ledger shows `exit` or `python error`). Run that job again with
`TIDEWRIGHT_DEVICE=CPU`: same quality, slower. Never lower samples, resolution or the asset to make it fit.

## Which jobs are worth sending there
| Job | Groups | This laptop (measured) |
|---|---|---|
| The GPU check itself | `gpu` | under a minute |
| Harbor buildings, final material renders | `hv2`, `bv2-<building>`, `matlib3` | 2-12 min each, 14 jobs about 50 min |
| Layout B with materials, full quality (needs `compose-B` run after 3 Dec) | `layoutlook` | see `review/render-ledger.csv` |
| Building LODs (fast, Workbench) | `lods` | under a minute each; no need to move |
| Harbor texture bakes | - | not written yet: they come after the harbor materials are approved |
