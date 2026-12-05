# One review sheet from the clay renders: a title line, then the views in a grid with a label under each.
#   powershell -File sheet.ps1 <renders dir> <out.jpg> "<title>" "<facts line>"
param([string]$Dir = 'renders', [string]$Out = 'checkpoint-geometry.jpg', [string]$Title = 'Ambient sperm whale',
      [string]$Facts = '')
Add-Type -AssemblyName System.Drawing
$files = Get-ChildItem -Path $Dir -Filter *.jpg | Sort-Object Name
$cols = 3; $cw = 800; $ch = 450; $lab = 34; $head = 70
$rows = [Math]::Ceiling($files.Count / $cols)
$sheet = New-Object System.Drawing.Bitmap ($cols * $cw), ($head + $rows * ($ch + $lab))
$g = [System.Drawing.Graphics]::FromImage($sheet)
$g.InterpolationMode = 'HighQualityBicubic'
$g.Clear([System.Drawing.Color]::FromArgb(237, 236, 232))
$ink = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(30, 30, 32))
$g.DrawString($Title, (New-Object System.Drawing.Font 'Georgia', 20, ([System.Drawing.FontStyle]::Bold)), $ink, 14, 8)
$g.DrawString($Facts, (New-Object System.Drawing.Font 'Segoe UI', 11), $ink, 16, 42)
$f = New-Object System.Drawing.Font 'Segoe UI', 12
for ($i = 0; $i -lt $files.Count; $i++) {
    $img = [System.Drawing.Image]::FromFile($files[$i].FullName)
    $x = ($i % $cols) * $cw; $y = $head + [Math]::Floor($i / $cols) * ($ch + $lab)
    $s = [Math]::Min($cw / $img.Width, $ch / $img.Height)
    $w = [int]($img.Width * $s); $h = [int]($img.Height * $s)
    $g.DrawImage($img, $x + [int](($cw - $w) / 2), $y + [int](($ch - $h) / 2), $w, $h)
    $g.DrawString(($files[$i].BaseName -replace '^\d+-', '' -replace '-', ' '), $f, $ink, $x + 10, $y + $ch + 6)
    $img.Dispose()
}
$enc = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object MimeType -eq 'image/jpeg'
$p = New-Object System.Drawing.Imaging.EncoderParameters 1
$p.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter ([System.Drawing.Imaging.Encoder]::Quality), 88L
$sheet.Save((Join-Path (Resolve-Path .).Path $Out), $enc, $p)
$g.Dispose(); $sheet.Dispose()
Write-Host "wrote $Out"
