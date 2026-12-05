# Builds the geometry review package from the real Blender renders: one tall full-resolution JPG and one PDF
# (printed by Edge, headless, with its own throwaway profile). Run from art/production:
#   powershell -ExecutionPolicy Bypass -File tools\review_package.ps1 review
# Output (git-ignored): review\Tidewright-geometry-review.jpg and .pdf
param([string]$Out = 'review')
Add-Type -AssemblyName System.Drawing
$root = (Resolve-Path .).Path
$pack = Join-Path $root '..\TIDEWRIGHT_Art_Pack\05_Figureheads\Model_Sheets'
New-Item -ItemType Directory -Force $Out | Out-Null
$outAbs = (Resolve-Path $Out).Path

# [title, note, image] in reading order
$items = @(
  @('Ambient sperm whale v2: clay, wireframe, measured outline, board views', 'Side profile measured from a 16 m male (Steveoc 86, CC BY-SA 4.0). 4,820 triangles; 16.0 m snout to fluke notch.', 'ambient-whale\checkpoint-geometry.jpg'),
  @('Whale size on the board: 600 studs (match start), middle x3', 'True scale 6.8 studs, 1.5x 10.2, 2x 13.6, each with a preview spout, foam ring and wake. Decoration only.', 'ambient-whale\renders_scale\scale-600-studs-x3.jpg'),
  @('Whale size on the board: 140 studs (closest zoom)', 'Same scene at the closest zoom, full frame.', 'ambient-whale\renders_scale\scale-140-studs.jpg'),
  @('Plain Bow: the art pack reference', 'Model sheet from TIDEWRIGHT_Art_Pack (concept, not a render).', (Join-Path $pack 'plain_bow_four_views.png')),
  @('Plain Bow: Blender geometry', 'Isolated clay, wireframe, installed on the approved ship, full ship.', 'figureheads\plain-bow\checkpoint-geometry.jpg'),
  @('The Whale figurehead: the art pack reference', 'Model sheet (concept).', (Join-Path $pack 'whale_four_views.png')),
  @('The Whale figurehead: Blender geometry (pass 2)', 'Squared head, short jaw with small even teeth, lidded eyes, paddle fins, corbel with wave scrolls.', 'figureheads\whale\checkpoint-geometry.jpg'),
  @('The Gull: the art pack reference', 'Model sheet (concept).', (Join-Path $pack 'gull_four_views.png')),
  @('The Gull: Blender geometry (pass 4)', 'Three rows of layered carved feathers on each wing, crisp beak and eyes, coiled scroll.', 'figureheads\gull\checkpoint-geometry.jpg'),
  @('Sea Serpent: the art pack reference', 'Model sheet (concept).', (Join-Path $pack 'sea_serpent_four_views.png')),
  @('Sea Serpent: Blender geometry', 'A heavy coil rising in an S to a crested head with frill fins and neck spines; corbel with a wave scroll.', 'figureheads\sea-serpent\checkpoint-geometry.jpg'),
  @('The Kraken: the art pack reference', 'Model sheet (concept).', (Join-Path $pack 'kraken_four_views.png')),
  @('The Kraken: Blender geometry', 'Domed mantle leaning back, lidded eyes, eight arms curling into spirals; corbel.', 'figureheads\kraken\checkpoint-geometry.jpg'),
  @('Lady of the Lantern: the art pack reference', 'Model sheet (concept).', (Join-Path $pack 'lady_of_the_lantern_four_views.png')),
  @('Lady of the Lantern: POSE checkpoint only', 'Pose and proportions: leaning with the stem, lantern raised forward, cloak behind. Face, hair and drapery detail come after approval.', 'figureheads\lady-of-the-lantern\checkpoint-geometry.jpg')
)

# ---- the tall JPG
$W = 2400; $titleH = 90; $gap = 40
$heights = @(); foreach ($it in $items) { $im = [System.Drawing.Image]::FromFile((Resolve-Path $it[2]).Path); $heights += [int]($im.Height * $W / $im.Width); $im.Dispose() }
$total = 160 + ($items.Count * ($titleH + $gap)) + ($heights | Measure-Object -Sum).Sum
$bmp = New-Object System.Drawing.Bitmap $W, $total
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.InterpolationMode = 'HighQualityBicubic'
$g.Clear([System.Drawing.Color]::FromArgb(236, 239, 241))
$ink = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(28, 36, 46))
$dim = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(84, 96, 108))
$big = New-Object System.Drawing.Font 'Georgia', 40, ([System.Drawing.FontStyle]::Bold)
$mid = New-Object System.Drawing.Font 'Georgia', 26, ([System.Drawing.FontStyle]::Bold)
$small = New-Object System.Drawing.Font 'Segoe UI', 17
$g.DrawString('Tidewright geometry review - Blender clay renders (no concept art except the labelled references)', $big, $ink, 30, 30)
$g.DrawString('Ambient sperm whale and five figureheads (Plain Bow, Whale, Gull, Sea Serpent, Kraken) and the Lady of the Lantern pose. Branch art/blender-production, art/production/.', $small, $dim, 34, 105)
$y = 160
for ($i = 0; $i -lt $items.Count; $i++) {
  $g.DrawString($items[$i][0], $mid, $ink, 30, $y + 6); $g.DrawString($items[$i][1], $small, $dim, 34, $y + 52)
  $y += $titleH
  $im = [System.Drawing.Image]::FromFile((Resolve-Path $items[$i][2]).Path)
  $g.DrawImage($im, 0, $y, $W, $heights[$i]); $im.Dispose()
  $y += $heights[$i] + $gap
}
$enc = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object MimeType -eq 'image/jpeg'
$p = New-Object System.Drawing.Imaging.EncoderParameters 1
$p.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter ([System.Drawing.Imaging.Encoder]::Quality), 88L
$jpg = Join-Path $outAbs 'Tidewright-geometry-review.jpg'
$bmp.Save($jpg, $enc, $p); $g.Dispose(); $bmp.Dispose()
"wrote $jpg ($W x $total)"

# ---- the PDF: one page per picture, landscape
$html = @('<html><head><meta charset="utf-8"><style>@page { size: A4 landscape; margin: 9mm }',
  'body { font-family: Georgia, serif; color: #1c242e } section { page-break-after: always }',
  'h1 { font-size: 22pt; margin: 0 0 4pt } h2 { font-size: 15pt; margin: 0 0 2pt } p { font: 10pt Segoe UI, sans-serif; color: #54606c; margin: 0 0 6pt }',
  'img { max-width: 100%; max-height: 165mm; display: block; margin: 0 auto }</style></head><body>',
  '<section><h1>Tidewright geometry review</h1><p>Blender clay renders of the real geometry. Concept sheets appear only where labelled "art pack reference".</p>',
  '<h2>Decisions needed</h2><p>1. Approve or change each model. 2. Whale size on the board: true scale, 1.5x (preferred if natural) or 2x. 3. The figureheads are 3,000-4,800 triangles (agreed for the close-up version); lighter gameplay versions come after approval. Lady of the Lantern is a pose checkpoint only.</p></section>')
foreach ($it in $items) { $src = ([Uri](Resolve-Path $it[2]).Path).AbsoluteUri; $html += "<section><h2>$($it[0])</h2><p>$($it[1])</p><img src=""$src""></section>" }
$html += '</body></html>'
$htmlPath = Join-Path $outAbs 'review.html'
[IO.File]::WriteAllText($htmlPath, ($html -join "`n"), (New-Object System.Text.UTF8Encoding $false))
$pdf = Join-Path $outAbs 'Tidewright-geometry-review.pdf'
$profile = Join-Path $env:TEMP 'tw-edge-pdf-profile'
$edge = 'C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe'
$args = @('--headless=new', '--disable-gpu', "--user-data-dir=$profile", '--no-pdf-header-footer', "--print-to-pdf=$pdf", ([Uri]$htmlPath).AbsoluteUri)
$proc = Start-Process -FilePath $edge -ArgumentList $args -PassThru -Wait -WindowStyle Hidden
if (Test-Path $pdf) { "wrote $pdf ({0:N0} KB)" -f ((Get-Item $pdf).Length / 1KB) } else { "PDF not written (Edge exit $($proc.ExitCode))" }
