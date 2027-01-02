[CmdletBinding(DefaultParameterSetName='Validate')]
param(
    [Parameter(Mandatory)][string]$PartDirectory,
    [Parameter(ParameterSetName='Validate')][switch]$ValidateOnly,
    [Parameter(ParameterSetName='Model')][switch]$ModelOnly,
    [Parameter(Mandatory,ParameterSetName='Full')][switch]$Full,
    [Parameter(Mandatory,ParameterSetName='Final')][switch]$CompleteOnly,
    [Parameter(Mandatory,ParameterSetName='Annotations')][switch]$AnnotateOnly,
    [Parameter(Mandatory,ParameterSetName='Views')][switch]$ViewsOnly,
    [Parameter(Mandatory,ParameterSetName='Views')]
    [Parameter(Mandatory,ParameterSetName='Final')]
    [Parameter(Mandatory,ParameterSetName='Annotations')]
    [Parameter(ParameterSetName='Full')]
    [Parameter(ParameterSetName='Model')][ValidatePattern('^[A-Za-z0-9_-]+$')]
    [string]$RunId = [guid]::NewGuid().ToString('N')
)
$ErrorActionPreference = 'Stop'
$folder = (Resolve-Path -LiteralPath $PartDirectory).Path
if ($ValidateOnly) {
    & python -X utf8 -B (Join-Path $PSScriptRoot 'part-schema/validate_part.py') $folder
    exit $LASTEXITCODE
}
if ($Full) {
    & python -B -X utf8 "$PSScriptRoot/shaft-views/completion.py" $folder
    if ($LASTEXITCODE) {throw 'Invalid complete drawing input'}
    & powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File $PSCommandPath -PartDirectory $folder -RunId $RunId -ModelOnly
    if ($LASTEXITCODE) {throw 'Model stage failed'}
    & powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File "$PSScriptRoot/shaft-views/build.ps1" -Folder $folder -RunId $RunId -NativeOnly
    if ($LASTEXITCODE) {throw 'View stage failed'}
}
if ($CompleteOnly -or $Full) {
    & powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'shaft-views/annotate.ps1') -Folder $folder -RunId $RunId -Complete
    exit $LASTEXITCODE
}
if ($AnnotateOnly) {
    & powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'shaft-views/annotate.ps1') -Folder $folder -RunId $RunId
    exit $LASTEXITCODE
}
if ($ViewsOnly) {
    & powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File (Join-Path $PSScriptRoot 'shaft-views/build.ps1') -Folder $folder -RunId $RunId
    exit $LASTEXITCODE
}
if (!$ModelOnly) { throw '未实现：请指定 -ValidateOnly 或 -ModelOnly' }
if ($PSVersionTable.PSEdition -ne 'Desktop') {
    & powershell.exe -NoProfile -STA -ExecutionPolicy Bypass -File $PSCommandPath -PartDirectory $folder -ModelOnly -RunId $RunId
    exit $LASTEXITCODE
}
& python -X utf8 -B (Join-Path $PSScriptRoot 'part-schema/model_input.py') $folder $RunId
if ($LASTEXITCODE) { throw 'Invalid model input or existing run' }
$run = Join-Path $folder "runs/$RunId"
$features = Join-Path $run 'features.json'
$data = Get-Content $features -Raw -Encoding UTF8 | ConvertFrom-Json
$native = Join-Path $run 'native'
$log = Join-Path $run 'process.log'
. (Join-Path $PSScriptRoot 'drawing-process.ps1')
$session = Start-DrawingSolidWorks -LogPath $log
try {
    & (Join-Path $PSScriptRoot 'build-featured-shaft.ps1') -InputJson $features -OutputDirectory $native -IncludeFinishes -IncludeHoles:($data.left_end_holes.Count -gt 0)
} finally {
    Stop-DrawingSolidWorks -Session $session -LogPath $log
}
& python -X utf8 -B (Join-Path $PSScriptRoot 'verify-featured-shaft-volume.py') $features (Join-Path $native 'readback.json') |
    Set-Content -Encoding UTF8 -LiteralPath (Join-Path $run 'volume.json')
if ($LASTEXITCODE) { throw 'Independent volume verification failed' }
Get-Content -LiteralPath (Join-Path $run 'volume.json')
Write-Output $run
