param([string]$Folder,[ValidatePattern('^[A-Za-z0-9_-]+$')][string]$RunId,[switch]$Complete)
$ErrorActionPreference='Stop'
$root=Split-Path $PSScriptRoot
& python -X utf8 -B "$root/part-schema/validate_part.py" $Folder
if($LASTEXITCODE){throw 'Invalid package'}
$options=@()
if($Complete){$options+='--complete'}
& python -X utf8 -B "$PSScriptRoot/engineering.py" $Folder $RunId @options
if($LASTEXITCODE){throw 'Planning failed'}
$run=Join-Path $Folder "runs/$RunId"
$out=Join-Path $run 'annotations'
if($Complete){$out=Join-Path $run 'final'}
$model=Join-Path $run 'native/FeaturedShaft-native.SLDPRT'
$checker=Join-Path $PSScriptRoot "check_annotations.py"
. "$root/drawing-process.ps1"
Initialize-DrawingSolidWorksInterop
$lib=Split-Path ([SolidWorks.Interop.sldworks.ISldWorks].Assembly.Location)
$refs=@("$lib/SolidWorks.Interop.sldworks.dll","$lib/SolidWorks.Interop.swconst.dll","System.dll","System.Core.dll","System.Web.Extensions.dll")
[void][Reflection.Assembly]::LoadFrom($refs[1])
Add-Type -Path "$PSScriptRoot/ShaftViews.cs","$PSScriptRoot/Engineering.cs","$PSScriptRoot/Completion.cs" -ReferencedAssemblies $refs
$session=Start-DrawingSolidWorks -LogPath "$out/process.log"
try {
    $log=[IO.StreamWriter]::new("$out/run.log")
    $log.AutoFlush=$true
    try { [ShaftViews]::Annotate($out,$model,$checker,$log) }
    catch { $log.WriteLine($_.Exception.ToString());throw }
    finally { $log.Dispose() }
} finally { Stop-DrawingSolidWorks -Session $session -LogPath "$out/process.log" }
$dpi=(Get-Content "$out/plan.json" -Raw|ConvertFrom-Json).dpi
& pdftoppm -singlefile -png -r $dpi "$out/annotations.pdf" "$out/annotations"
if($LASTEXITCODE -or !(Test-Path "$out/annotations.png")){throw 'PNG export failed'}
