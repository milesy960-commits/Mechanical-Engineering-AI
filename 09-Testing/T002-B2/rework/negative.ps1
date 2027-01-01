$ErrorActionPreference='Stop'
$root=(Resolve-Path 01-SolidWorks).Path
$out=$PSScriptRoot
. "$root/drawing-process.ps1"
Initialize-DrawingSolidWorksInterop
$lib=Split-Path ([SolidWorks.Interop.sldworks.ISldWorks].Assembly.Location)
$refs=@("$lib/SolidWorks.Interop.sldworks.dll","$lib/SolidWorks.Interop.swconst.dll","System.dll","System.Core.dll","System.Web.Extensions.dll")
[void][Reflection.Assembly]::LoadFrom($refs[1])
Add-Type -Path "$root/shaft-views/ShaftViews.cs" -ReferencedAssemblies $refs
$session=Start-DrawingSolidWorks -LogPath "$out/process.log"

try {
 foreach($folder in '08-Projects/T002-shaft-beta','08-Projects/D002-API闭环/design-gate/example-15-1'){
    $part=Get-Content "$folder/part.json" -Raw -Encoding UTF8|ConvertFrom-Json
    $path=(Resolve-Path "$folder/runs/b2-b/views/views.SLDDRW").Path
    $hash=(Get-FileHash $path).Hash
    $gitPath="$folder/runs/b2-b/views/views.SLDDRW"
    if((git hash-object $path) -ne (git rev-parse "45b2001:$gitPath")){throw 'Original changed'}
    $plan=Get-Content "$folder/runs/b2-b/views/plan.json" -Raw -Encoding UTF8|ConvertFrom-Json
    $plan.title=$part.title
    $plan|Add-Member -NotePropertyName id -NotePropertyValue $part.id
    $plan|Add-Member -NotePropertyName material -NotePropertyValue $part.material
    $config=Join-Path $out "$($part.id).json"
    $plan|ConvertTo-Json -Depth 12|Set-Content $config -Encoding utf8
    $log=[IO.StringWriter]::new()
    $failed=$false
    $before=@(Get-ChildItem (Split-Path $path),$out -File |Where-Object Extension -in '.pdf','.png','.SLDDRW','.dwg' |ForEach-Object {"$($_.FullName) $($_.LastWriteTimeUtc.Ticks)"})
    try { [ShaftViews]::TestOriginal($path,$config,$log) }
    catch {
        $reason=$_.Exception.GetBaseException().Message
        if($reason -ne 'Rejected before export: TITLE,AXIS,LABEL,HLR'){throw}
        $failed=$true
    } finally { $log.ToString()|Set-Content "$out/$($part.id).log" -Encoding UTF8 }
    $after=@(Get-ChildItem (Split-Path $path),$out -File |Where-Object Extension -in '.pdf','.png','.SLDDRW','.dwg' |ForEach-Object {"$($_.FullName) $($_.LastWriteTimeUtc.Ticks)"})
    if(!$failed -or $hash -ne (Get-FileHash $path).Hash -or (Compare-Object $before $after)){throw 'Unsafe negative result'}
    "$($part.id) $hash unchanged $reason exports=0"
 }
}finally{Stop-DrawingSolidWorks -Session $session -LogPath "$out/process.log"}
