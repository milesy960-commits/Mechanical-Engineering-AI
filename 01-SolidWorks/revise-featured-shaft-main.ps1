[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Drawing,
    [Parameter(Mandatory)][string]$FeatureJson,
    [Parameter(Mandatory)][string]$OutputDirectory,
    [switch]$Visible
)
$ErrorActionPreference='Stop'
$d=New-Item -ItemType Directory -Path $OutputDirectory
$source=(Resolve-Path -LiteralPath $Drawing).Path
$target=Join-Path $d.FullName 'D002-main-review.SLDDRW'
Copy-Item -LiteralPath $source -Destination $target
$log=[IO.StreamWriter]::new([IO.File]::Open((Join-Path $d.FullName 'run.log'),[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read))
$log.AutoFlush=$true
try {
$id=(Get-Item 'Registry::HKEY_CLASSES_ROOT\SldWorks.Application.31\CLSID').GetValue('')
$exe=(Get-Item "Registry::HKEY_CLASSES_ROOT\CLSID\$id\LocalServer32").GetValue('').Trim('"')
$dlls=@('sldworks','swconst' | ForEach-Object {$p=Join-Path (Split-Path $exe) "SolidWorks.Interop.$_.dll";[void][Reflection.Assembly]::LoadFrom($p);$p})
Add-Type -Path @((Join-Path $PSScriptRoot 'SteppedShaftDrawing.cs'),(Join-Path $PSScriptRoot 'drawing-stages\DrawingLayout.cs')) -ReferencedAssemblies ($dlls+'System.dll')
$featurePath=(Resolve-Path -LiteralPath $FeatureJson).Path
$m=Get-Content -LiteralPath $featurePath -Raw -Encoding utf8 | ConvertFrom-Json
$b=Get-Content -LiteralPath (Join-Path (Split-Path $featurePath) $m.base) -Raw -Encoding utf8 | ConvertFrom-Json
$slots=[Collections.Generic.List[double[]]]::new()
foreach($k in $m.keyways){ $slots.Add([double[]]@(($k.start_x_mm/1000), ($k.end_x_mm/1000), ($k.width_mm/1000))) }
 [SteppedShaftDrawing]::SetVisibleForPipeline($Visible.IsPresent)
 $thread=@($m.left_end_holes | Where-Object kind -eq 'threaded')
 if($thread.Count -ne 1){throw 'Expected one axial tapped hole.'}
 [SteppedShaftDrawing]::ReviseFeaturedMain($target,(Join-Path $d.FullName 'D002-main-review.pdf'),$slots.ToArray(),($b.total_length_mm/1000),($b.segments[$m.keyways[1].segment-1].end_x_mm/1000),($thread[0].drill_total_depth_mm/1000),($thread[0].tap_drill_mm/1000),($b.max_diameter_mm/2000),$log)
} catch { $log.WriteLine($_.Exception.ToString()); throw } finally { $log.Dispose() }
