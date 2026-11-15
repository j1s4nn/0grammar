# Renders the 1280x640 GitHub/social preview for 0grammar.
# Deterministic, no external assets, no network. Requires Windows PowerShell 5.1 + System.Drawing.
param(
    [string]$Out = "assets\social-preview.png"
)

Add-Type -AssemblyName System.Drawing

$W = 1280
$H = 640
$bmp = New-Object System.Drawing.Bitmap($W, $H)
$g = [System.Drawing.Graphics]::FromImage($bmp)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$g.InterpolationMode = [System.Drawing.Drawing2D.InterpolationMode]::HighQualityBicubic

function New-RoundRect([single]$x, [single]$y, [single]$w, [single]$h, [single]$r) {
    $p = New-Object System.Drawing.Drawing2D.GraphicsPath
    $d = $r * 2
    $p.AddArc($x, $y, $d, $d, 180, 90)
    $p.AddArc($x + $w - $d, $y, $d, $d, 270, 90)
    $p.AddArc($x + $w - $d, $y + $h - $d, $d, $d, 0, 90)
    $p.AddArc($x, $y + $h - $d, $d, $d, 90, 90)
    $p.CloseFigure()
    return $p
}

function Draw-Text($text, $fontName, $size, $style, $color, [single]$x, [single]$y) {
    $font = New-Object System.Drawing.Font($fontName, $size, $style, [System.Drawing.GraphicsUnit]::Pixel)
    $brush = New-Object System.Drawing.SolidBrush($color)
    $g.DrawString($text, $font, $brush, $x, $y)
    $brush.Dispose()
    $font.Dispose()
}

function Measure-Text($text, $fontName, $size, $style) {
    $font = New-Object System.Drawing.Font($fontName, $size, $style, [System.Drawing.GraphicsUnit]::Pixel)
    $s = $g.MeasureString($text, $font)
    $font.Dispose()
    return $s
}

# Background: deep navy to indigo
$rect = New-Object System.Drawing.Rectangle(0, 0, $W, $H)
$bg = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
    $rect,
    [System.Drawing.Color]::FromArgb(255, 7, 10, 24),
    [System.Drawing.Color]::FromArgb(255, 23, 31, 69),
    20.0)
$g.FillRectangle($bg, $rect)
$bg.Dispose()

# Ambient glows
$glow1 = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(38, 108, 140, 255))
$g.FillEllipse($glow1, -180, -220, 720, 720)
$glow1.Dispose()
$glow2 = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(28, 139, 92, 246))
$g.FillEllipse($glow2, 880, 240, 620, 620)
$glow2.Dispose()

# Hairline grid
$grid = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(15, 255, 255, 255), 1)
for ($x = 0; $x -lt $W; $x += 64) { $g.DrawLine($grid, $x, 0, $x, $H) }
for ($y = 0; $y -lt $H; $y += 64) { $g.DrawLine($grid, 0, $y, $W, $y) }
$grid.Dispose()

# Logo mark
$mark = New-RoundRect 80 64 56 56 14
$markBrush = New-Object System.Drawing.Drawing2D.LinearGradientBrush(
    (New-Object System.Drawing.PointF(80, 64)),
    (New-Object System.Drawing.PointF(136, 120)),
    [System.Drawing.Color]::FromArgb(255, 108, 140, 255),
    [System.Drawing.Color]::FromArgb(255, 139, 92, 246))
$g.FillPath($markBrush, $mark)
$markBrush.Dispose()
$mark.Dispose()

Draw-Text "0g" "Segoe UI" 26 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::White) 96 76
Draw-Text "0grammar" "Segoe UI" 34 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::White) 152 74

# Headline
Draw-Text "Grammar fixes" "Segoe UI" 74 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::White) 78 196
Draw-Text "in 25 ms." "Segoe UI" 74 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(255, 150, 170, 255)) 78 280

# Subhead
Draw-Text "100% offline. Nothing leaves your device." "Segoe UI" 30 ([System.Drawing.FontStyle]::Regular) ([System.Drawing.Color]::FromArgb(255, 169, 180, 208)) 82 396

# Chips
$chips = @("Offline", "25 ms", "56 MB", "5 platforms")
$cx = 82
foreach ($c in $chips) {
    $size = Measure-Text $c "Segoe UI" 22 ([System.Drawing.FontStyle]::Regular)
    $w = [single]($size.Width + 40)
    $p = New-RoundRect $cx 470 $w 46 23
    $fill = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 26, 34, 68))
    $edge = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(70, 150, 170, 255), 1)
    $g.FillPath($fill, $p)
    $g.DrawPath($edge, $p)
    Draw-Text $c "Segoe UI" 22 ([System.Drawing.FontStyle]::Regular) ([System.Drawing.Color]::FromArgb(255, 214, 222, 245)) ($cx + 20) 482
    $fill.Dispose(); $edge.Dispose(); $p.Dispose()
    $cx += [int]$w + 12
}

# Glass card
$cardPath = New-RoundRect 762 150 446 340 26
$cardFill = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(30, 255, 255, 255))
$cardEdge = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(60, 255, 255, 255), 1.2)
$g.FillPath($cardFill, $cardPath)
$g.DrawPath($cardEdge, $cardPath)

Draw-Text "Fix" "Segoe UI" 18 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(255, 150, 170, 255)) 800 190
Draw-Text "I has went to the office yesterday." "Segoe UI" 24 ([System.Drawing.FontStyle]::Regular) ([System.Drawing.Color]::FromArgb(255, 226, 231, 245)) 800 226

# Red strikethrough on the wrong phrase
$pre = "I "
$bad = "has went"
$rest = " to the office yesterday."
$preW = (Measure-Text $pre "Segoe UI" 24 ([System.Drawing.FontStyle]::Regular)).Width
$badSize = Measure-Text $bad "Segoe UI" 24 ([System.Drawing.FontStyle]::Regular)
$redPen = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(255, 255, 107, 107), 1.6)
$g.DrawLine($redPen, 800 + $preW, 246, 800 + $preW + $badSize.Width, 246)
$redPen.Dispose()

# Corrected line
Draw-Text "I" "Segoe UI" 24 ([System.Drawing.FontStyle]::Regular) ([System.Drawing.Color]::FromArgb(255, 226, 231, 245)) 800 292
$greenW = (Measure-Text "I" "Segoe UI" 24 ([System.Drawing.FontStyle]::Regular)).Width
Draw-Text "went" "Segoe UI" 24 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::FromArgb(255, 74, 222, 128)) (800 + $greenW + 8) 292
$afterW = (Measure-Text "went" "Segoe UI" 24 ([System.Drawing.FontStyle]::Bold)).Width
Draw-Text "to the office yesterday." "Segoe UI" 24 ([System.Drawing.FontStyle]::Regular) ([System.Drawing.Color]::FromArgb(255, 226, 231, 245)) (800 + $greenW + 8 + $afterW + 8) 292

# Divider
$div = New-Object System.Drawing.Pen([System.Drawing.Color]::FromArgb(35, 255, 255, 255), 1)
$g.DrawLine($div, 800, 348, 1170, 348)
$div.Dispose()

# Small stat lines
Draw-Text "1 edit" "Segoe UI" 18 ([System.Drawing.FontStyle]::Regular) ([System.Drawing.Color]::FromArgb(255, 154, 165, 196)) 800 366
Draw-Text "0 data sent" "Segoe UI" 18 ([System.Drawing.FontStyle]::Regular) ([System.Drawing.Color]::FromArgb(255, 154, 165, 196)) 900 366

# Insert button
$btn = New-RoundRect 1044 388 126 44 22
$btnBrush = New-Object System.Drawing.SolidBrush([System.Drawing.Color]::FromArgb(255, 108, 140, 255))
$g.FillPath($btnBrush, $btn)
$btnBrush.Dispose()
Draw-Text "Insert" "Segoe UI" 20 ([System.Drawing.FontStyle]::Bold) ([System.Drawing.Color]::White) 1070 400

$cardFill.Dispose(); $cardEdge.Dispose(); $cardPath.Dispose()
$btn.Dispose()

# Footer
Draw-Text "Windows  |  macOS  |  Linux  |  Android  |  iOS" "Segoe UI" 20 ([System.Drawing.FontStyle]::Regular) ([System.Drawing.Color]::FromArgb(255, 120, 132, 168)) 82 566
Draw-Text "github.com/j1s4nn/0grammar" "Segoe UI" 20 ([System.Drawing.FontStyle]::Regular) ([System.Drawing.Color]::FromArgb(255, 150, 170, 255)) 940 566

$dir = Split-Path -Parent $Out
if ($dir -and -not (Test-Path -LiteralPath $dir)) { New-Item -ItemType Directory -Path $dir -Force | Out-Null }
$bmp.Save($Out, [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose()
$bmp.Dispose()

$info = Get-Item -LiteralPath $Out
"wrote $($info.FullName) $($info.Length) bytes"
