# hud_overlay.ps1 <in.jpg (844x390 board render)> <out.jpg> [panel:0/1] [zoom]
# Draws the phone match HUD over a board render, at the places and sizes the game's own layout code gives
# (src/client/Ui/MatchHud.luau fit() and Ui/Layout.luau: 844 x 390 pt, scale 0.72, Roblox top bar 58 pt, compact).
# It is a schematic of the real HUD (plates, not the real art); the positions and sizes are the real ones.
param([string]$In, [string]$Out, [int]$Panel = 1)
Add-Type -AssemblyName System.Drawing
$src = [System.Drawing.Image]::FromFile($In)
$bmp = New-Object System.Drawing.Bitmap $src.Width, $src.Height
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.InterpolationMode = 'HighQualityBicubic'; $g.SmoothingMode = 'AntiAlias'; $g.TextRenderingHint = 'AntiAlias'
$g.DrawImage($src, 0, 0, $bmp.Width, $bmp.Height)
$Zoom = $src.Width / 844.0   # picture pixels per screen point (the render is 1688 x 780 = 2 px per pt)
$src.Dispose()
$g.ScaleTransform($Zoom, $Zoom)
$plate = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(232, 34, 28, 22))
$edge = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(255, 150, 116, 62)), 1.2
$ink = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 236, 226, 200))
$dim = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 170, 160, 140))
$gold = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(245, 196, 150, 60))
$f1 = New-Object System.Drawing.Font('Segoe UI', 9, [System.Drawing.FontStyle]::Bold)
$f2 = New-Object System.Drawing.Font('Segoe UI', 7)
$f3 = New-Object System.Drawing.Font('Segoe UI', 15, [System.Drawing.FontStyle]::Bold)
function Plate([double]$x0, [double]$y0, [double]$x1, [double]$y1) { $g.FillRectangle($plate, [single]$x0, [single]$y0, [single]($x1 - $x0), [single]($y1 - $y0)); $g.DrawRectangle($edge, [single]$x0, [single]$y0, [single]($x1 - $x0), [single]($y1 - $y0)) }
# Roblox top bar (58 pt): the world shows through, the menu buttons sit top left
$bar = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(70, 0, 0, 0)); $g.FillRectangle($bar, 0, 0, 844, 58)
$g.FillEllipse($plate, 14, 12, 34, 34); $g.FillEllipse($plate, 56, 12, 34, 34); $g.DrawString('Roblox top bar', $f2, $dim, 100, 24)
# captains list: 6 rows of 47 x 0.72 pt
Plate 7.2 63.8 182.2 284.1
$seats = @(@('Red', 213, 94, 0), @('Blue', 86, 180, 233), @('Yellow', 240, 228, 66), @('Green', 0, 158, 115), @('Purple', 204, 121, 167), @('White', 237, 230, 214))
for ($i = 0; $i -lt 6; $i++) {
  $y = 63.8 + 8.6 + $i * 33.84
  $b = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, $seats[$i][1], $seats[$i][2], $seats[$i][3]))
  $g.FillEllipse($b, 14, [single]($y + 8), 16, 16); $g.DrawString(('Captain ' + $seats[$i][0]), $f1, $ink, 38, [single]($y + 7)); $g.DrawString('4', $f1, $dim, 160, [single]($y + 7))
}
Plate 268.3 63.8 459.8 132.9; $g.DrawString('Turn 5 of 12', $f1, $ink, 280, 72); $g.DrawString('Give your orders  0:41', $f2, $dim, 280, 98)
Plate 545.9 63.8 836.8 107.7; $g.DrawString('12 coin   |   4 islands   |   Rules', $f1, $ink, 560, 78)
$g.FillRectangle($gold, [single]612.9, [single]305.0, [single]223.9, [single]77.8); $g.DrawRectangle($edge, [single]612.9, [single]305.0, [single]223.9, [single]77.8)
$dark = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 40, 28, 12)); $g.DrawString('READY', $f3, $dark, 682, 328)
if ($Panel -eq 1) {
  Plate 215.4 266.2 604.2 382.8; $g.DrawString('Low Reef', $f1, $ink, 228, 271); $g.DrawString('Your ship is here. Pick an order.', $f2, $dim, 228, 288)
  $names = @('Move', 'Hold', 'Support', 'Blockade')
  for ($k = 0; $k -lt 4; $k++) { $x = 215.4 + 10.1 + $k * (87.8 + 5.8); $g.FillRectangle($plate, [single]$x, [single]304.4, [single]87.8, [single]69.8); $g.DrawRectangle($edge, [single]$x, [single]304.4, [single]87.8, [single]69.8); $g.DrawString($names[$k], $f1, $ink, [single]($x + 18), 344) }
}
$g.ResetTransform()
$codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' }
$ep = New-Object System.Drawing.Imaging.EncoderParameters 1
$ep.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]90)
$bmp.Save($Out, $codec, $ep); $g.Dispose(); $bmp.Dispose(); "saved $Out"
