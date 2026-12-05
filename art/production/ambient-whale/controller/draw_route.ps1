# Draws the whale's route (whale-path.json) over board v5's overhead render, for the review sheet.
#   powershell -ExecutionPolicy Bypass -File art\production\ambient-whale\controller\draw_route.ps1
# The overhead is orthographic, 760 studs across, centred on the middle, image up = Roblox -Z; the route runs at the
# render's edge, so the canvas gets a sea-coloured margin.
Add-Type -AssemblyName System.Drawing
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$prod = Resolve-Path (Join-Path $here '..\..')
$img = [System.Drawing.Image]::FromFile((Join-Path $prod 'islands\board\renders_v5\01-overhead.jpg'))
$route = Get-Content (Join-Path $here 'whale-path.json') -Raw | ConvertFrom-Json
$k = $img.Width / 760.0                      # pixels per stud
$pad = [int](95 * $k)                        # 95 studs of margin each side
$W = $img.Width + 2 * $pad
$bmp = New-Object System.Drawing.Bitmap $W, $W
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = 'AntiAlias'
$g.TextRenderingHint = 'AntiAlias'
$sea = ([System.Drawing.Bitmap]$img).GetPixel(6, 6)
$g.Clear($sea)
$g.DrawImage($img, $pad, $pad, $img.Width, $img.Height)
$edge = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(90, 255, 255, 255)), 1
$g.DrawRectangle($edge, $pad, $pad, $img.Width, $img.Height)
$c = $W / 2.0
function P($x, $z) { New-Object System.Drawing.PointF ([float]($c + $x * $k)), ([float]($c + $z * $k)) }
$pts = @($route.points | ForEach-Object { P $_.x $_.z })
$pts += $pts[0]
$pen = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(235, 255, 214, 120)), 4
$pen.DashPattern = @(3, 2)
$g.DrawLines($pen, [System.Drawing.PointF[]]$pts)
# direction arrows every 10 points
$ab = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(255, 255, 214, 120))
for ($i = 0; $i -lt $route.points.Count; $i += 10) {
  $a = $route.points[$i]; $b = $route.points[($i + 1) % $route.points.Count]
  $dx = $b.x - $a.x; $dz = $b.z - $a.z; $L = [Math]::Sqrt($dx * $dx + $dz * $dz); $dx /= $L; $dz /= $L
  $mx = ($a.x + $b.x) / 2; $mz = ($a.z + $b.z) / 2
  $tri = [System.Drawing.PointF[]]@((P ($mx + 9 * $dx) ($mz + 9 * $dz)), (P ($mx - 6 * $dx + 6 * $dz) ($mz - 6 * $dz - 6 * $dx)), (P ($mx - 6 * $dx - 6 * $dz) ($mz - 6 * $dz + 6 * $dx)))
  $g.FillPolygon($ab, $tri)
}
# seat 4's start view: the camera stands beyond H4 (0, 300); the bottom of its screen reaches about 440 studs out
$sv = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(200, 255, 255, 255)), 2
$sv.DashPattern = @(1, 2)
$g.DrawLine($sv, (P -150 440), (P 150 440))
$f = New-Object System.Drawing.Font 'Segoe UI', 15
$wb = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::White)
$g.DrawString("seat 4's start view: the bottom of the screen", $f, $wb, (P -150 444))
$g.DrawString('whale route: about 380 studs out, 46+ studs from every ring, 71+ from every lane', $f, $ab, 12, 10)
$out = Join-Path $here 'route-on-board.jpg'
$enc = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq 'image/jpeg' }
$ep = New-Object System.Drawing.Imaging.EncoderParameters 1
$ep.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter ([System.Drawing.Imaging.Encoder]::Quality), 90L
$bmp.Save($out, $enc, $ep)
$g.Dispose(); $bmp.Dispose(); $img.Dispose()
"route-on-board.jpg $W x $W"
