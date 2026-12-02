# One PDF per review package from review_sheets\P<n>-*.jpg plus a notes page (review_sheets\P<n>-notes.html body).
# Run from art/production:  powershell -ExecutionPolicy Bypass -File tools\review_pdfs.ps1
# Output (git-ignored): review\Tidewright-P<n>-<name>.pdf
$root = (Resolve-Path .).Path
New-Item -ItemType Directory -Force review | Out-Null
$edge = 'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
$profile = Join-Path $env:TEMP 'tw-edge-pdf-profile'
$packs = @(
  @('P1', 'ship-cosmetics', 'Package 1 - Ship cosmetics: six lanterns, six banners'),
  @('P2', 'harbor-architecture', 'Package 2 - Harbor architecture: benchmark house and eight more buildings'),
  @('P3', 'harbor-infrastructure-props', 'Package 3 - Quay, pier and harbor props'),
  @('P4', 'assembled-harbor', 'Package 4 - The assembled spawn harbor'),
  @('P5', 'island-kit', 'Package 5 - Island environment kit'),
  @('P6', 'strategy-board', 'Package 6 - The 21-island strategy board')
)
foreach ($pk in $packs) {
  $imgs = Get-ChildItem review_sheets -Filter "$($pk[0])-*.jpg" | Sort-Object Name
  $notes = Join-Path $root "review_sheets\$($pk[0])-notes.html"
  $body = if (Test-Path $notes) { [IO.File]::ReadAllText($notes) } else { '' }
  $html = @('<html><head><meta charset="utf-8"><style>@page { size: A4 landscape; margin: 9mm }',
    'body { font-family: Georgia, serif; color: #1c242e } section { page-break-after: always }',
    'h1 { font-size: 20pt; margin: 0 0 6pt } h2 { font-size: 13pt; margin: 8pt 0 2pt } p, li, td { font: 9.5pt Segoe UI, sans-serif; color: #2c3640 }',
    'table { border-collapse: collapse } td, th { border: 1px solid #ccd; padding: 2pt 5pt; font: 9pt Segoe UI } img { max-width: 100%; max-height: 180mm; display: block; margin: 0 auto }</style></head><body>',
    "<section><h1>$($pk[2])</h1><p>Tidewright overnight greybox production, 2-3 Dec 2026. Blender clay previews of real geometry (not Roblox screenshots). Branch art/blender-production, folder art/production. Self-review is preliminary; ChatGPT and Jakub give the final approval.</p>$body</section>")
  foreach ($im in $imgs) { $html += "<section><img src=""$(([Uri]$im.FullName).AbsoluteUri)""></section>" }
  $html += '</body></html>'
  $hp = Join-Path $root "review\$($pk[0]).html"
  [IO.File]::WriteAllText($hp, ($html -join "`n"), (New-Object System.Text.UTF8Encoding $false))
  $pdf = Join-Path $root "review\Tidewright-$($pk[0])-$($pk[1]).pdf"
  Start-Process -FilePath $edge -ArgumentList @('--headless=new', '--disable-gpu', "--user-data-dir=$profile", '--no-pdf-header-footer', "--print-to-pdf=$pdf", ([Uri]$hp).AbsoluteUri) -Wait -WindowStyle Hidden
  if (Test-Path $pdf) { "wrote $pdf ({0:N0} KB, {1} sheets)" -f ((Get-Item $pdf).Length / 1KB), $imgs.Count } else { "FAILED $pdf" }
}
