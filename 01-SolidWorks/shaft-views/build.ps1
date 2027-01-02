param([string]$Folder,[ValidatePattern('^[A-Za-z0-9_-]+$')][string]$RunId,[switch]$NativeOnly)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
& python -X utf8 -B "$root/part-schema/validate_part.py" $Folder
if($LASTEXITCODE){throw 'Invalid package'}
& python -X utf8 -B "$PSScriptRoot/plan.py" $Folder $RunId
if($LASTEXITCODE){throw 'Planning failed'}
$run=Join-Path $Folder "runs/$RunId"
$out=Join-Path $run 'views'
$model=Join-Path $run 'native/FeaturedShaft-native.SLDPRT'
$template=Join-Path $env:ProgramData 'SOLIDWORKS/SOLIDWORKS 2023/templates/gb_a2.drwdot'
. "$root/drawing-process.ps1"
Initialize-DrawingSolidWorksInterop
$lib=Split-Path ([SolidWorks.Interop.sldworks.ISldWorks].Assembly.Location)
$refs=@("$lib/SolidWorks.Interop.sldworks.dll","$lib/SolidWorks.Interop.swconst.dll","System.dll","System.Core.dll","System.Web.Extensions.dll")
[void][Reflection.Assembly]::LoadFrom($refs[1])
Add-Type -Path "$PSScriptRoot/ShaftViews.cs" -ReferencedAssemblies $refs
[ShaftViews]::NativeOnly=[bool]$NativeOnly
$session=Start-DrawingSolidWorks -LogPath "$out/process.log"
try {
    $log=[IO.StreamWriter]::new("$out/run.log")
    $log.AutoFlush=$true
    try { [ShaftViews]::Run($out,$model,$template,$log) }
    catch { $log.WriteLine($_.Exception.ToString());throw }
    finally { $log.Dispose() }
} finally { Stop-DrawingSolidWorks -Session $session -LogPath "$out/process.log" }
if($NativeOnly){exit 0}
$dpi=(Get-Content "$out/plan.json" -Raw|ConvertFrom-Json).dpi
& pdftoppm -singlefile -png -r $dpi "$out/views.pdf" "$out/views"
if($LASTEXITCODE -or !(Test-Path "$out/views.png")){throw 'PNG export failed'}
