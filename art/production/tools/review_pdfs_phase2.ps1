# Phase 2 review: one PDF per package from review_sheets\Q<n>-*.jpg plus a notes page (review_sheets\Q<n>-notes.html).
# Run from art/production:  powershell -ExecutionPolicy Bypass -File tools\review_pdfs_phase2.ps1
# Output (git-ignored): review\Tidewright-Q<n>-<name>.pdf     -Only Q9 builds just that package
param([string[]]$Only = @())
$root = (Resolve-Path .).Path
New-Item -ItemType Directory -Force review | Out-Null
$edge = 'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
$profile = Join-Path $env:TEMP 'tw-edge-pdf-profile'
$packs = @(
  @('Q1', 'textured-lanterns', 'Package 1 - Textured lantern collection (and the Twin Lanterns bracket, revised)'),
  @('Q2', 'banners-textured-animated', 'Package 2 - Textured and animated banner prototypes'),
  @('Q3', 'harbor-material-benchmark', 'Package 3 - Harbor material benchmark and material library'),
  @('Q4', 'landmark-buildings', 'Package 4 - Corrected landmark buildings (geometry)'),
  @('Q5', 'meeting-canopy', 'Package 5 - Revised captains meeting canopy (geometry)'),
  @('Q6', 'harbor-compositions', 'Package 6 - Harbor composition alternatives A and B'),
  @('Q7', 'island-terrain', 'Package 7 - Corrected island terrain benchmarks and coastal pines'),
  @('Q8', 'strategy-board', 'Package 8 - Strategy board preview and performance budget'),
  @('Q9', 'baked-lantern-textures', 'Package 9 - Baked lantern game textures (provisional material review)'),
  @('Q10', 'building-lods', 'Package 10 - Building LODs from the approved geometry, and the Roblox export helper'),
  @('Q11', 'harbor-layout-materials', 'Package 11 - The spawn harbor as one place: layout B with materials (look-dev)'),
  @('Q12', 'baked-sets-and-harbor-v2', 'Package 12 - Baked building texture sets, the assembled harbor v2, landmark corrections'),
  @('Q13', 'tiles-landmarks-vegetation', 'Package 13 - Tile checker fix, landmark geometry sheets, pine optimisation prototype, harbor v3'),
  @('Q14', 'vegetation-banners-board', 'Package 14 - Vegetation corrections, banner wind animation v3, the strategy board in colour'),
  @('Q15', 'landmarks-figureheads-stageb', 'Package 15 - Final landmark materials and LODs, Gull and Whale corrections, figurehead materials (Stage B)'),
  @('Q16', 'figurehead-geometry', 'Package 16 - Sea Serpent and Kraken geometry revisions, Lady of the Lantern full sculpture (geometry)'),
  @('Q17', 'living-whale', 'Package 17 - The living whale: skin materials, gameplay LODs, rig and motion prototype'),
  @('Q18', 'island-kit', 'Package 18 - Island environment kit v4: four benchmark islands (geometry and look-dev)'),
  @('Q19', 'great-port-lods-board', 'Package 19 - The stronger great port, three island LODs, the 21-island board assembly (previews)'),
  @('Q20', 'consolidated-forts-orientation-board', 'Package 20 - Consolidated review: Q18 completed, Q19, forts only when built, islands turned for the gameplay camera, the assembled board', @('Q18', 'Q19')),
  @('Q21', 'banner-wind-whale-controller', 'Package 21 - Script-driven banner wind and the living whale controller (development-only prototypes)'),
  @('Q22', 'final-production-stage', 'Package 22 - Reef fort, Serpent and Kraken with materials, Lady sculpture, whale motion and effects, the sun from six seats, berths and arrows, Twin Lanterns baked', @(),
    @('Q1-06-twin-v1-vs-v2', 'Q1-07-twin-materials', 'Q9-01-closeups', 'Q9-02-on-the-ship-1', 'Q2-02-all-banners', 'Q2-04-on-the-ship', 'Q5-01-canopy-before-after'))
)
foreach ($pk in $packs) {
  if ($Only.Count -and $Only -notcontains $pk[0]) { continue }
  $imgs = @()
  if ($pk.Count -gt 3) { foreach ($x in $pk[3]) { $imgs += @(Get-ChildItem review_sheets -Filter "$x-*.jpg" | Sort-Object Name) } }   # a consolidated package: earlier sheets first
  $imgs += @(Get-ChildItem review_sheets -Filter "$($pk[0])-*.jpg" | Sort-Object Name)
  if ($pk.Count -gt 4) { foreach ($x in $pk[4]) { $imgs += @(Get-ChildItem review_sheets -Filter "$x.jpg") } }   # an appendix: existing evidence sheets, unchanged
  if ($imgs.Count -eq 0) { "skip $($pk[0]) (no sheets)"; continue }
  $notes = Join-Path $root "review_sheets\$($pk[0])-notes.html"
  $body = if (Test-Path $notes) { [IO.File]::ReadAllText($notes) } else { '' }
  $html = @('<html><head><meta charset="utf-8"><style>@page { size: A4 landscape; margin: 9mm }',
    'body { font-family: Georgia, serif; color: #1c242e } section { page-break-after: always }',
    'h1 { font-size: 20pt; margin: 0 0 6pt } h2 { font-size: 13pt; margin: 8pt 0 2pt } p, li, td { font: 9.5pt Segoe UI, sans-serif; color: #2c3640 }',
    'table { border-collapse: collapse } td, th { border: 1px solid #ccd; padding: 2pt 5pt; font: 9pt Segoe UI } img { max-width: 100%; max-height: 180mm; display: block; margin: 0 auto }</style></head><body>',
    "<section><h1>$($pk[2])</h1><p>Tidewright production phase 2, 2 Dec 2026. Blender pictures of real geometry and materials (Cycles for materials, Workbench clay for geometry), not Roblox screenshots. Branch art/blender-production, folder art/production. Self-review is preliminary; ChatGPT and Jakub give the final approval.</p>$body</section>")
  foreach ($im in $imgs) { $html += "<section><img src=""$(([Uri]$im.FullName).AbsoluteUri)""></section>" }
  $html += '</body></html>'
  $hp = Join-Path $root "review\$($pk[0]).html"
  [IO.File]::WriteAllText($hp, ($html -join "`n"), (New-Object System.Text.UTF8Encoding $false))
  $pdf = Join-Path $root "review\Tidewright-$($pk[0])-$($pk[1]).pdf"
  Start-Process -FilePath $edge -ArgumentList @('--headless=new', '--disable-gpu', "--user-data-dir=$profile", '--no-pdf-header-footer', "--print-to-pdf=$pdf", ([Uri]$hp).AbsoluteUri) -Wait -WindowStyle Hidden
  if (Test-Path $pdf) { "wrote $pdf ({0:N0} KB, {1} sheets)" -f ((Get-Item $pdf).Length / 1KB), $imgs.Count } else { "FAILED $pdf" }
}
