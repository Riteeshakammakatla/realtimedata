# Renders every slide of the deck to PNG with local PowerPoint (for visual checking).
param([string]$Pptx = "$PSScriptRoot\Sentiment_Pipeline_Presentation.pptx", [string]$OutDir = "$PSScriptRoot\preview")
$Pptx = (Resolve-Path $Pptx).Path
New-Item -ItemType Directory -Force $OutDir | Out-Null
$pp = New-Object -ComObject PowerPoint.Application
try {
    $pres = $pp.Presentations.Open($Pptx, $true, $false, $false)   # read-only, no window
    foreach ($sl in $pres.Slides) { $sl.Export((Join-Path $OutDir ("slide{0:D2}.png" -f $sl.SlideIndex)), "PNG", 1600, 900) }
    "rendered $($pres.Slides.Count) slides to $OutDir"
    $pres.Close()
} finally { $pp.Quit() }
