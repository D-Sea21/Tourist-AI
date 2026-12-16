param(
    [string]$Root = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
)

Add-Type -AssemblyName System.Drawing
$outDir = Join-Path $Root 'reports/figures/synthetic_v2'
New-Item -ItemType Directory -Force -Path $outDir | Out-Null
$font = [System.Drawing.Font]::new('Segoe UI', 11, [System.Drawing.FontStyle]::Regular)
$fontSmall = [System.Drawing.Font]::new('Segoe UI', 9, [System.Drawing.FontStyle]::Regular)
$fontTitle = [System.Drawing.Font]::new('Segoe UI', 17, [System.Drawing.FontStyle]::Bold)
$black = [System.Drawing.Brushes]::Black
$gray = [System.Drawing.Pen]::new([System.Drawing.Color]::FromArgb(225, 230, 235), 1)
$axis = [System.Drawing.Pen]::new([System.Drawing.Color]::FromArgb(55, 65, 81), 1.4)
$palette = @(
    [System.Drawing.Color]::FromArgb(37, 99, 235),
    [System.Drawing.Color]::FromArgb(20, 153, 130),
    [System.Drawing.Color]::FromArgb(245, 158, 11),
    [System.Drawing.Color]::FromArgb(139, 92, 246),
    [System.Drawing.Color]::FromArgb(220, 80, 85)
)

function Get-Csv([string]$Relative) {
    return @(Import-Csv -LiteralPath (Join-Path $Root $Relative) -Encoding UTF8)
}

function Save-BarChart([string]$File, [string]$Title, [string]$XAxis, [string]$YAxis, [string[]]$Labels, [double[]]$Values, [string]$Format = 'N0') {
    $width = 1120; $height = 760; $left = 105; $right = 45; $top = 90; $bottom = 500
    $bitmap = [System.Drawing.Bitmap]::new($width, $height)
    $g = [System.Drawing.Graphics]::FromImage($bitmap)
    $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
    $g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
    $g.Clear([System.Drawing.Color]::White)
    $titleRect = [System.Drawing.RectangleF]::new(30, 20, $width - 60, 42)
    $g.DrawString($Title, $fontTitle, $black, $titleRect)
    $plotW = $width - $left - $right; $plotH = $bottom - $top
    $maxV = [Math]::Max(1.0, (($Values | Measure-Object -Maximum).Maximum * 1.12))
    for ($tick = 0; $tick -le 5; $tick++) {
        $y = $bottom - ($plotH * $tick / 5)
        $g.DrawLine($gray, $left, [single]$y, $width - $right, [single]$y)
        $value = $maxV * $tick / 5
        $txt = if ($Format -eq 'P1') { '{0:P0}' -f $value } elseif ($Format -eq 'N2') { '{0:N2}' -f $value } else { '{0:N0}' -f $value }
        $g.DrawString($txt, $fontSmall, $black, [single]4, [single]($y - 9))
    }
    $g.DrawLine($axis, $left, $top, $left, $bottom)
    $g.DrawLine($axis, $left, $bottom, $width - $right, $bottom)
    $count = [Math]::Max(1, $Labels.Count)
    $slot = $plotW / $count
    $barW = [Math]::Max(5, [Math]::Min(64, $slot * 0.62))
    for ($i = 0; $i -lt $count; $i++) {
        $v = if ($i -lt $Values.Count) { $Values[$i] } else { 0.0 }
        $barH = $plotH * $v / $maxV
        $x = $left + $i * $slot + ($slot - $barW) / 2
        $y = $bottom - $barH
        $brush = [System.Drawing.SolidBrush]::new($palette[$i % $palette.Count])
        $g.FillRectangle($brush, [single]$x, [single]$y, [single]$barW, [single]$barH)
        $brush.Dispose()
        $g.TranslateTransform([single]($x + $barW / 2), [single]($bottom + 7))
        $g.RotateTransform(45)
        $g.DrawString($Labels[$i], $fontSmall, $black, [single]0, [single]0)
        $g.ResetTransform()
    }
    $g.DrawString($XAxis, $font, $black, [single]($left + $plotW / 2 - 110), [single]710)
    $g.TranslateTransform([single]24, [single]($top + $plotH / 2 + 70))
    $g.RotateTransform(-90)
    $g.DrawString($YAxis, $font, $black, [single]0, [single]0)
    $g.ResetTransform()
    $bitmap.Save((Join-Path $outDir $File), [System.Drawing.Imaging.ImageFormat]::Png)
    $g.Dispose(); $bitmap.Dispose()
}

$eventRows = Get-Csv 'reports/synthetic_v2_figure_event_types.csv'
Save-BarChart '01_event_type_distribution.png' 'Synthetic v2 event type distribution' 'Event type' 'Events (count)' @($eventRows.value) @($eventRows | ForEach-Object { [double]$_.count })

$userRows = Get-Csv 'reports/synthetic_v2_figure_user_activity.csv'
$activityBins = @('0-19', '20-24', '25-29', '30-34', '35-39', '40+')
$activityCounts = @(0, 0, 0, 0, 0, 0)
foreach ($row in $userRows) {
    $n = [int]$row.unique_items
    $idx = if ($n -lt 20) { 0 } elseif ($n -lt 25) { 1 } elseif ($n -lt 30) { 2 } elseif ($n -lt 35) { 3 } elseif ($n -lt 40) { 4 } else { 5 }
    $activityCounts[$idx]++
}
Save-BarChart '02_user_activity_distribution.png' 'Synthetic v2 user activity distribution' 'Unique interacted items per user' 'Users (count)' $activityBins $activityCounts

$pop = Get-Csv 'reports/synthetic_v2_figure_popularity.csv'
$popBins = @('0-49', '50-69', '70-89', '90-109', '110-129', '130+')
$popCounts = @(0, 0, 0, 0, 0, 0)
foreach ($row in $pop) {
    $n = [int]$row.interaction_count
    $idx = if ($n -lt 50) { 0 } elseif ($n -lt 70) { 1 } elseif ($n -lt 90) { 2 } elseif ($n -lt 110) { 3 } elseif ($n -lt 130) { 4 } else { 5 }
    $popCounts[$idx]++
}
Save-BarChart '03_item_popularity_distribution.png' 'Synthetic v2 item popularity distribution' 'Interactions per item (bin)' 'Items (count)' $popBins $popCounts

$category = Get-Csv 'reports/synthetic_v2_figure_categories.csv'
Save-BarChart '04_interactions_by_category.png' 'Synthetic v2 interactions by category' 'Catalog category' 'Events (count)' @($category.value) @($category | ForEach-Object { [double]$_.count })
$region = Get-Csv 'reports/synthetic_v2_figure_regions.csv'
Save-BarChart '05_interactions_by_region.png' 'Synthetic v2 interactions by region' 'Catalog region' 'Events (count)' @($region.value) @($region | ForEach-Object { [double]$_.count })

$relation = Get-Csv 'reports/synthetic_v2_figure_relation_rates.csv'
Save-BarChart '06_positive_pair_rate_by_relation.png' 'Positive-pair rate by preference relation' 'User-item category relation' 'Pairs with like/save/visit (%)' @($relation.relation) @($relation | ForEach-Object { [double]$_.positive_pair_rate }) 'P1'
Save-BarChart '07_mean_rating_by_relation.png' 'Mean rating by preference relation' 'User-item category relation' 'Mean rating (1-5)' @($relation.relation) @($relation | ForEach-Object { if ($_.mean_rating) { [double]$_.mean_rating } else { 0.0 } }) 'N2'

# 200 x 116 observed-pair map. Blue is exposure-only; coral means at least one positive event.
$pairs = Get-Csv 'reports/synthetic_v2_user_item_pair_statistics.csv'
$usersSorted = @($userRows | Sort-Object user_id)
$itemsSorted = @($pop | Sort-Object item_id)
$uIndex = @{}; for ($i = 0; $i -lt $usersSorted.Count; $i++) { $uIndex[$usersSorted[$i].user_id] = $i }
$iIndex = @{}; for ($i = 0; $i -lt $itemsSorted.Count; $i++) { $iIndex[$itemsSorted[$i].item_id] = $i }
$cell = 4; $left = 145; $top = 110; $width = $left + $itemsSorted.Count * $cell + 40; $height = $top + $usersSorted.Count * $cell + 100
$bmp = [System.Drawing.Bitmap]::new($width, $height); $g = [System.Drawing.Graphics]::FromImage($bmp); $g.Clear([System.Drawing.Color]::White)
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit
$g.DrawString('Synthetic v2 user-item matrix (200 users x 116 items)', $fontTitle, $black, [single]25, [single]24)
$viewBrush = [System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(37, 99, 235)); $positiveBrush = [System.Drawing.SolidBrush]::new([System.Drawing.Color]::FromArgb(220, 80, 85))
foreach ($p in $pairs) {
    $x = $left + $iIndex[$p.item_id] * $cell; $y = $top + $uIndex[$p.user_id] * $cell
    $brush = if ($p.has_positive_event -eq 'True') { $positiveBrush } else { $viewBrush }
    $g.FillRectangle($brush, $x, $y, $cell, $cell)
}
$g.DrawRectangle($axis, $left, $top, $itemsSorted.Count * $cell, $usersSorted.Count * $cell)
$g.DrawString('Items sorted by item_id', $font, $black, [single]($left + 135), [single]($top + $usersSorted.Count * $cell + 25))
$g.TranslateTransform([single]24, [single]($top + 430)); $g.RotateTransform(-90); $g.DrawString('Users sorted by user_id', $font, $black, [single]0, [single]0); $g.ResetTransform()
$g.FillRectangle($viewBrush, [single]$left, [single]($height - 38), 14, 14); $g.DrawString('View only', $fontSmall, $black, [single]($left + 20), [single]($height - 40))
$g.FillRectangle($positiveBrush, [single]($left + 125), [single]($height - 38), 14, 14); $g.DrawString('At least one positive event', $fontSmall, $black, [single]($left + 145), [single]($height - 40))
$bmp.Save((Join-Path $outDir '08_user_item_matrix.png'), [System.Drawing.Imaging.ImageFormat]::Png); $g.Dispose(); $bmp.Dispose(); $viewBrush.Dispose(); $positiveBrush.Dispose()

$timeline = Get-Csv 'reports/synthetic_v2_figure_timeline.csv' | Sort-Object value
Save-BarChart '09_timeline_event_distribution.png' 'Synthetic v2 timeline event distribution' 'Month (UTC)' 'Events (count)' @($timeline.value) @($timeline | ForEach-Object { [double]$_.count })

$metricRows = Get-Csv 'reports/synthetic_v2_figure_v1_v2_metrics.csv'
$width = 1120; $height = 760; $left = 115; $right = 55; $top = 95; $bottom = 515
$bmp = [System.Drawing.Bitmap]::new($width, $height); $g = [System.Drawing.Graphics]::FromImage($bmp); $g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias; $g.Clear([System.Drawing.Color]::White)
$g.DrawString('Synthetic v1 vs v2 key metrics', $fontTitle, $black, [single]30, [single]24)
$plotW = $width - $left - $right; $plotH = $bottom - $top; $maxV = 130.0
for ($t = 0; $t -le 5; $t++) { $y = $bottom - $plotH * $t / 5; $g.DrawLine($gray, $left, [single]$y, $width-$right, [single]$y); $g.DrawString(('{0:N0}' -f ($maxV*$t/5)), $fontSmall, $black, [single]35, [single]($y-8)) }
$g.DrawLine($axis, $left, $top, $left, $bottom); $g.DrawLine($axis, $left, $bottom, $width-$right, $bottom)
$slot = $plotW / [Math]::Max(1,$metricRows.Count); $barW = 20
for ($i=0; $i -lt $metricRows.Count; $i++) {
    $row=$metricRows[$i]; $x0=$left + $i*$slot + $slot*0.25; $x1=$x0+$barW+5
    foreach ($pair in @(@($row.v1_index,$x0,$palette[0]),@($row.v2_index,$x1,$palette[1]))) {
        $val=[Math]::Max(0,[Math]::Min($maxV,[double]$pair[0])); $bh=$plotH*$val/$maxV; $br=[System.Drawing.SolidBrush]::new($pair[2]); $g.FillRectangle($br,[single]$pair[1],[single]($bottom-$bh),[single]$barW,[single]$bh); $br.Dispose()
    }
    $g.TranslateTransform([single]($left+$i*$slot+$slot/2),[single]($bottom+8)); $g.RotateTransform(45); $g.DrawString($row.metric,$fontSmall,$black,[single]0,[single]0); $g.ResetTransform()
}
$g.FillRectangle([System.Drawing.SolidBrush]::new($palette[0]),[single]($left+220),[single]650,14,14); $g.DrawString('V1',$fontSmall,$black,[single]($left+240),[single]648)
$g.FillRectangle([System.Drawing.SolidBrush]::new($palette[1]),[single]($left+300),[single]650,14,14); $g.DrawString('V2',$fontSmall,$black,[single]($left+320),[single]648)
$g.DrawString('Metric index (V1 = 100)', $font, $black, [single]($left+370), [single]648)
$bmp.Save((Join-Path $outDir '10_v1_v2_key_metric_comparison.png'),[System.Drawing.Imaging.ImageFormat]::Png); $g.Dispose(); $bmp.Dispose()

$font.Dispose(); $fontSmall.Dispose(); $fontTitle.Dispose(); $gray.Dispose(); $axis.Dispose()
Write-Output "Rendered 10 PNG figures to $outDir"
