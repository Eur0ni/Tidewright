# Tiles images into one grid JPG with captions: grid.ps1 -Out out.jpg -Cols 3 -Cell 600 -Images a.jpg,b.jpg -Labels "A","B"
# Cells are -Cell wide and as tall as the tallest picture needs (no empty bands round landscape pictures; at most
# 1.5 x -Cell for portrait ones); the title and the captions wrap instead of running off the sheet (4 Dec).
param([string]$Out, [int]$Cols = 3, [int]$Cell = 600, [string[]]$Images, [string[]]$Labels = @(), [string]$Title = '')
Add-Type -AssemblyName System.Drawing
if ($Images.Count -eq 1) { $Images = @($Images[0] -split ',') }        # -File passes a list as one string
if ($Labels.Count -eq 1) { $Labels = @($Labels[0] -split '\|') }       # (labels: separate with |)
$sizes = foreach ($p in $Images) { $im = [System.Drawing.Image]::FromFile((Resolve-Path $p).Path); , @($im.Width, $im.Height); $im.Dispose() }
$ch = [int][math]::Min($Cell * 1.5, ($sizes | ForEach-Object { $Cell * $_[1] / $_[0] } | Measure-Object -Maximum).Maximum)
$W = [math]::Min($Cols, $Images.Count) * $Cell
$probe = New-Object System.Drawing.Bitmap 8, 8; $pg = [System.Drawing.Graphics]::FromImage($probe)
$f1 = New-Object System.Drawing.Font 'Georgia', 22, ([System.Drawing.FontStyle]::Bold); $f2 = New-Object System.Drawing.Font 'Segoe UI', 14
$top = if ($Title) { [int]$pg.MeasureString($Title, $f1, $W - 32).Height + 24 } else { 0 }
$cap = 34
foreach ($l in $Labels) { $cap = [math]::Max($cap, [int]$pg.MeasureString($l, $f2, $Cell - 20).Height + 12) }
$pg.Dispose(); $probe.Dispose()
$rows = [math]::Ceiling($Images.Count / $Cols)
$bmp = New-Object System.Drawing.Bitmap $W, ($top + $rows * ($ch + $cap))
$g = [System.Drawing.Graphics]::FromImage($bmp); $g.InterpolationMode = 'HighQualityBicubic'
$g.Clear([System.Drawing.Color]::FromArgb(236, 239, 241))
$ink = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(28, 36, 46))
if ($Title) { $g.DrawString($Title, $f1, $ink, (New-Object System.Drawing.RectangleF 16, 12, ($W - 32), ($top - 12))) }
for ($i = 0; $i -lt $Images.Count; $i++) {
  $x = ($i % $Cols) * $Cell; $y = $top + [math]::Floor($i / $Cols) * ($ch + $cap)
  $im = [System.Drawing.Image]::FromFile((Resolve-Path $Images[$i]).Path)
  $s = [math]::Min($Cell / $im.Width, $ch / $im.Height); $w = [int]($im.Width * $s); $h = [int]($im.Height * $s)
  $g.DrawImage($im, $x + [int](($Cell - $w) / 2), $y + $cap + [int](($ch - $h) / 2), $w, $h); $im.Dispose()
  if ($i -lt $Labels.Count) { $g.DrawString($Labels[$i], $f2, $ink, (New-Object System.Drawing.RectangleF ($x + 10), ($y + 5), ($Cell - 20), ($cap - 6))) }
}
$enc = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object MimeType -eq 'image/jpeg'
$p = New-Object System.Drawing.Imaging.EncoderParameters 1
$p.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter ([System.Drawing.Imaging.Encoder]::Quality), 88L
$o = if ([IO.Path]::IsPathRooted($Out)) { $Out } else { Join-Path (Get-Location) $Out }; $bmp.Save($o, $enc, $p); $g.Dispose(); $bmp.Dispose(); "wrote $Out"
