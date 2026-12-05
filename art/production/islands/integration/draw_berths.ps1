# The review diagram for ArtBerths (Q22): the board from above with today's berths and the art berths, some order
# arrows along the lanes, and a close-up of a reef (the 15 degree turn, the extra moorings, the arrow passing the bow).
# Reads artberths.json (make_berths.js). Roblox top view: x to the right, z down. Writes artberths-diagram.jpg.
Add-Type -AssemblyName System.Drawing
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$d = Get-Content (Join-Path $here 'artberths.json') -Raw | ConvertFrom-Json
$SIZE = @{ home = 22; great = 19; cove = 14; reef = 13 }
$by = @{}; foreach ($i in $d.islands) { $by[$i.id] = $i }
$L, $B = 17.0, 5.0

$W, $H = 2100, 1060
$bmp = New-Object System.Drawing.Bitmap $W, $H
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = 'AntiAlias'; $g.TextRenderingHint = 'AntiAlias'
$g.Clear([System.Drawing.Color]::FromArgb(255, 38, 58, 70))
$font = New-Object System.Drawing.Font 'Segoe UI', 13, ([System.Drawing.FontStyle]::Bold)
$small = New-Object System.Drawing.Font 'Segoe UI', 11
function C([int]$r, [int]$gg, [int]$b, [int]$a = 255) { [System.Drawing.Color]::FromArgb($a, $r, $gg, $b) }
$seat = @((C 200 70 60), (C 70 130 200), (C 220 180 60), (C 90 170 90), (C 170 90 190), (C 230 130 60))

function Panel($ox, $oy, $size, $cx, $cz, $span) {
  # a square panel: world (cx, cz) at its middle, $span studs across
  $s = $size / $span
  return @{ ox = $ox; oy = $oy; size = $size; cx = $cx; cz = $cz; s = $s }
}
function P($pn, [double]$x, [double]$z) { New-Object System.Drawing.PointF ([float]($pn.ox + $pn.size / 2 + ($x - $pn.cx) * $pn.s)), ([float]($pn.oy + $pn.size / 2 + ($z - $pn.cz) * $pn.s)) }
function Circle($pn, $x, $z, $r, $pen, $brush) {
  $p = P $pn ($x - $r) ($z - $r); $w = [float](2 * $r * $pn.s)
  if ($brush) { $g.FillEllipse($brush, $p.X, $p.Y, $w, $w) }
  if ($pen) { $g.DrawEllipse($pen, $p.X, $p.Y, $w, $w) }
}
function Hull($pn, $x, $z, $lx, $lz, $brush, $pen) {
  $px, $pz = -$lz, $lx
  $pts = @((P $pn ($x - $lx * $L / 2 - $px * $B / 2) ($z - $lz * $L / 2 - $pz * $B / 2)), (P $pn ($x + $lx * ($L / 2 - 2.5) - $px * $B / 2) ($z + $lz * ($L / 2 - 2.5) - $pz * $B / 2)),
           (P $pn ($x + $lx * $L / 2) ($z + $lz * $L / 2)), (P $pn ($x + $lx * ($L / 2 - 2.5) + $px * $B / 2) ($z + $lz * ($L / 2 - 2.5) + $pz * $B / 2)),
           (P $pn ($x - $lx * $L / 2 + $px * $B / 2) ($z - $lz * $L / 2 + $pz * $B / 2)))
  if ($brush) { $g.FillPolygon($brush, [System.Drawing.PointF[]]$pts) }
  if ($pen) { $g.DrawPolygon($pen, [System.Drawing.PointF[]]$pts) }
}
function GameBerth($i) {
  $len = [Math]::Sqrt($i.x * $i.x + $i.z * $i.z)
  $tx, $tz = 0.0, 1.0
  if ($len -gt 1) { $tx, $tz = (-$i.x / $len), (-$i.z / $len) }
  if ($i.kind -eq 'great') { $tx, $tz = (-$tx), (-$tz) }
  $r = $SIZE[$i.kind] + 8
  return @(($i.x + $tx * $r), ($i.z + $tz * $r), (-$tz), $tx)     # position, then look = toMiddle x up
}
function EdgePt($a, $b) {
  $A = $by[$a]; $Bi = $by[$b]; $dx = $Bi.x - $A.x; $dz = $Bi.z - $A.z; $len = [Math]::Sqrt($dx * $dx + $dz * $dz); $r = $A.ring + 2
  return @(($A.x + $dx / $len * $r), ($A.z + $dz / $len * $r))
}
function Arrow($pn, $a, $b, $frac, $col, $wStuds) {
  $f = EdgePt $a $b; $t = EdgePt $b $a
  $tx = $f[0] + ($t[0] - $f[0]) * $frac; $tz = $f[1] + ($t[1] - $f[1]) * $frac
  $pen = New-Object System.Drawing.Pen $col, ([float][Math]::Max(2, $wStuds * $pn.s))
  $pen.EndCap = 'Flat'; $pen.StartCap = 'Flat'
  $g.DrawLine($pen, (P $pn $f[0] $f[1]), (P $pn $tx $tz))
  $ux = ($tx - $f[0]); $uz = ($tz - $f[1]); $ul = [Math]::Sqrt($ux * $ux + $uz * $uz); $ux /= $ul; $uz /= $ul
  foreach ($sd in @(-1, 1)) {
    $a35 = [Math]::PI * 35 / 180 * $sd; $bx = -$ux * [Math]::Cos($a35) + $uz * [Math]::Sin($a35); $bz = -$uz * [Math]::Cos($a35) - $ux * [Math]::Sin($a35)
    $g.DrawLine($pen, (P $pn $tx $tz), (P $pn ($tx + $bx * 6) ($tz + $bz * 6)))
  }
}
function Clip($pn) { $g.SetClip((New-Object System.Drawing.RectangleF ([float]$pn.ox), ([float]$pn.oy), ([float]$pn.size), ([float]$pn.size))) }
function Board($pn, $labels) {
  Clip $pn
  $g.FillRectangle((New-Object System.Drawing.SolidBrush (C 30 48 60)), [float]$pn.ox, [float]$pn.oy, [float]$pn.size, [float]$pn.size)
  $lanePen = New-Object System.Drawing.Pen (C 200 210 215 150), ([float][Math]::Max(1, 0.6 * $pn.s))
  foreach ($ln in $d.lanes) { $a = $by[$ln[0]]; $b = $by[$ln[1]]; $g.DrawLine($lanePen, (P $pn $a.x $a.z), (P $pn $b.x $b.z)) }
  foreach ($i in $d.islands) {
    Circle $pn $i.x $i.z ($SIZE[$i.kind]) $null (New-Object System.Drawing.SolidBrush (C 96 112 84))
    Circle $pn $i.x $i.z $i.ring (New-Object System.Drawing.Pen (C 226 214 176 200), ([float][Math]::Max(1.5, 0.8 * $pn.s))) $null
    if ($labels) { $p = P $pn $i.x $i.z; $g.DrawString($i.id, $small, [System.Drawing.Brushes]::White, $p.X - 10, $p.Y - 8) }
  }
}

# panel 1: the whole board
$p1 = Panel 20 50 1000 0 0 760
Board $p1 $true
$grey = New-Object System.Drawing.Pen (C 190 190 190 230), 2
$grey.DashStyle = 'Dash'
foreach ($i in $d.islands) {
  $gb = GameBerth $i
  Hull $p1 $gb[0] $gb[1] $gb[2] $gb[3] $null $grey
  Hull $p1 $i.bx $i.bz $i.lx $i.lz (New-Object System.Drawing.SolidBrush (C 92 58 36)) (New-Object System.Drawing.Pen (C 240 226 190), 1.5)
}
Arrow $p1 'H4' 'R4' 1 $seat[3] 1.4
Arrow $p1 'R6' 'H6' 1 $seat[5] 1.4
Arrow $p1 'G2' 'R3' 1 $seat[4] 1.4
Arrow $p1 'C3' 'H4' 1 (C 236 226 200) 0.6
Arrow $p1 'R2' 'C2' 0.6 (C 70 66 60) 1.0
$g.ResetClip()
$g.DrawString('The board from above (x right, z down). Brown: the art berth (ArtBerths). Dashed grey: today''s berth.', $font, [System.Drawing.Brushes]::White, 20, 12)
$g.DrawString('Arrows: moves H4>R4, R6>H6, G2>R3; support C3>H4 (cream); blockade R2>C2 (dark, 0.6). Ring edge to ring edge along the lane.', $small, [System.Drawing.Brushes]::White, 20, 1032)

# panel 2: a reef close-up
$p2 = Panel 1060 50 1000 ($by['R6'].x - 2) ($by['R6'].z - 6) 92
Board $p2 $false
$r6 = $by['R6']
$gb = GameBerth $r6
Hull $p2 $gb[0] $gb[1] $gb[2] $gb[3] $null $grey
$dash = New-Object System.Drawing.Pen (C 240 226 190), 2.5; $dash.DashStyle = 'Dot'
foreach ($slot in @(2, 1)) { Hull $p2 ($r6.bx + $r6.ox * 7 * $slot) ($r6.bz + $r6.oz * 7 * $slot) $r6.lx $r6.lz (New-Object System.Drawing.SolidBrush (C 92 58 36 120)) $dash }
Hull $p2 $r6.bx $r6.bz $r6.lx $r6.lz (New-Object System.Drawing.SolidBrush (C 92 58 36)) (New-Object System.Drawing.Pen (C 240 226 190), 2.5)
Arrow $p2 'R6' 'H6' 1 $seat[5] 1.4
Arrow $p2 'R6' 'G3' 1 $seat[5] 1.4
$g.ResetClip()
$pc = P $p2 $r6.x $r6.z; $g.DrawString('R6 (reef)', $font, [System.Drawing.Brushes]::White, $pc.X - 40, $pc.Y - 10)
$g.DrawString('Reef R6 close-up: the ship at its harbor mouth, between the lanes to H6 and C6, turned 15 degrees out to sea. The H6 arrow brushes its stern (0.35 studs).', $small, [System.Drawing.Brushes]::White, 1060, 14)
$g.DrawString('Dotted: where a 2nd and 3rd ship moor for a moment (7 and 14 studs further out). Dashed grey: today''s berth. Ring: the ownership ring.', $small, [System.Drawing.Brushes]::White, 1060, 1032)
$out = Join-Path $here 'artberths-diagram.jpg'
$bmp.Save($out, [System.Drawing.Imaging.ImageFormat]::Jpeg)
$g.Dispose(); $bmp.Dispose()
"diagram $out"
