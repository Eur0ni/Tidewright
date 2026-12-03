# Tiles images into one grid JPG with captions: grid.ps1 -Out out.jpg -Cols 3 -Cell 600 -Images a.jpg,b.jpg -Labels "A","B"
param([string]$Out, [int]$Cols = 3, [int]$Cell = 600, [string[]]$Images, [string[]]$Labels = @(), [string]$Title = '')
Add-Type -AssemblyName System.Drawing
if ($Images.Count -eq 1) { $Images = @($Images[0] -split ',') }        # -File passes a list as one string
if ($Labels.Count -eq 1) { $Labels = @($Labels[0] -split '\|') }       # (labels: separate with |)
$rows = [math]::Ceiling($Images.Count / $Cols); $top = if ($Title) { 60 } else { 0 }; $cap = 34
$bmp = New-Object System.Drawing.Bitmap ($Cols * $Cell), ($top + $rows * ($Cell + $cap))
$g = [System.Drawing.Graphics]::FromImage($bmp); $g.InterpolationMode = 'HighQualityBicubic'
$g.Clear([System.Drawing.Color]::FromArgb(236, 239, 241))
$ink = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(28, 36, 46))
$f1 = New-Object System.Drawing.Font 'Georgia', 22, ([System.Drawing.FontStyle]::Bold); $f2 = New-Object System.Drawing.Font 'Segoe UI', 14
if ($Title) { $g.DrawString($Title, $f1, $ink, 16, 14) }
for ($i = 0; $i -lt $Images.Count; $i++) {
  $x = ($i % $Cols) * $Cell; $y = $top + [math]::Floor($i / $Cols) * ($Cell + $cap)
  $im = [System.Drawing.Image]::FromFile((Resolve-Path $Images[$i]).Path)
  $s = [math]::Min($Cell / $im.Width, $Cell / $im.Height); $w = [int]($im.Width * $s); $h = [int]($im.Height * $s)
  $g.DrawImage($im, $x + [int](($Cell - $w) / 2), $y + $cap + [int](($Cell - $h) / 2), $w, $h); $im.Dispose()
  if ($i -lt $Labels.Count) { $g.DrawString($Labels[$i], $f2, $ink, $x + 10, $y + 6) }
}
$enc = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object MimeType -eq 'image/jpeg'
$p = New-Object System.Drawing.Imaging.EncoderParameters 1
$p.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter ([System.Drawing.Imaging.Encoder]::Quality), 88L
$o = if ([IO.Path]::IsPathRooted($Out)) { $Out } else { Join-Path (Get-Location) $Out }; $bmp.Save($o, $enc, $p); $g.Dispose(); $bmp.Dispose(); "wrote $Out"
