# Crops one region of several same-size images and tiles them side by side, enlarged, for before/after checks:
# crop.ps1 -Out out.jpg -X 280 -Y 900 -W 440 -H 200 -Scale 2 -Images a.jpg,b.jpg -Labels "before|after"
param([string]$Out, [int]$X, [int]$Y, [int]$W, [int]$H, [double]$Scale = 2, [string[]]$Images, [string[]]$Labels = @())
Add-Type -AssemblyName System.Drawing
$Images = @($Images | ForEach-Object { $_ -split ',' }); $Labels = @($Labels | ForEach-Object { $_ -split '\|' })   # -File passes lists as one string
$cw = [int]($W * $Scale); $ch = [int]($H * $Scale); $cap = 30
$bmp = New-Object System.Drawing.Bitmap ($cw * $Images.Count), ($ch + $cap)
$g = [System.Drawing.Graphics]::FromImage($bmp); $g.InterpolationMode = 'HighQualityBicubic'
$g.Clear([System.Drawing.Color]::FromArgb(236, 239, 241))
$ink = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(28, 36, 46)); $f = New-Object System.Drawing.Font 'Segoe UI', 13
for ($i = 0; $i -lt $Images.Count; $i++) {
  $im = [System.Drawing.Image]::FromFile((Resolve-Path $Images[$i]).Path)
  $g.DrawImage($im, (New-Object System.Drawing.Rectangle ($i * $cw), $cap, $cw, $ch), (New-Object System.Drawing.Rectangle $X, $Y, $W, $H), 'Pixel'); $im.Dispose()
  if ($i -lt $Labels.Count) { $g.DrawString($Labels[$i], $f, $ink, ($i * $cw + 8), 5) }
}
$enc = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object MimeType -eq 'image/jpeg'
$p = New-Object System.Drawing.Imaging.EncoderParameters 1
$p.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter ([System.Drawing.Imaging.Encoder]::Quality), 90L
$o = if ([IO.Path]::IsPathRooted($Out)) { $Out } else { Join-Path (Get-Location) $Out }; $bmp.Save($o, $enc, $p); $g.Dispose(); $bmp.Dispose(); "wrote $Out"
