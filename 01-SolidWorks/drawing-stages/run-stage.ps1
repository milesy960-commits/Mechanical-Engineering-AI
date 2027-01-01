[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Source,
    [Parameter(Mandatory)][string]$OutputDirectory,
    [Parameter(Mandatory)]
    [ValidateSet('LeftViewProbe','RemovedSectionProbe','DetailViewProbe','AnnotationProbe','HoleAnnotationProbe',
        'GdtProbe','FinishProbe','FinalizeProbe','LayoutFinalProbe','DwgLayoutProbe','PrintLayoutFix','ExportFinalProbe')]
    [string]$Stage,
    [string]$SectionLabel,
    [double]$SectionXMetres,
    [double]$SectionColumn,
    [string]$ConfigurationJson,
    [switch]$Visible
)
$ErrorActionPreference = 'Stop'
$shared = Join-Path $PSScriptRoot '..'
if (!(Test-Path -LiteralPath (Join-Path $shared 'drawing-process.ps1'))) {
    $shared = Join-Path $PSScriptRoot '..\..\..\..\..\..\01-SolidWorks'
}
$original = (Resolve-Path -LiteralPath $Source).Path
$out = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
if (Test-Path -LiteralPath $out) { throw "Choose a new output directory: $out" }
if ($Stage -eq 'RemovedSectionProbe' -and ($SectionLabel -cnotin @('A','B') -or
    $SectionXMetres -le 0 -or $SectionColumn -le 0 -or $SectionColumn -ge 1)) {
    throw 'Provide the section label, model station in metres and fractional sheet column.'
}
if ($ConfigurationJson) {
    $config = (Resolve-Path -LiteralPath $ConfigurationJson).Path
    $validator = Join-Path $shared 'validate-drawing-parameters.ps1'
    & $validator -ParameterJson $config | Out-Null
}
New-Item -ItemType Directory -Path $out | Out-Null
$stem = if ($Stage -eq 'ExportFinalProbe') { 'D002-15-1' } else { Split-Path -Leaf $out }
$copy = Join-Path $out ($stem + '.SLDDRW')
Copy-Item -LiteralPath $original -Destination $copy
$log = [IO.StreamWriter]::new([IO.File]::Open((Join-Path $out 'run.log'),
    [IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read))
$log.AutoFlush = $true
try {
    $id = (Get-Item 'Registry::HKEY_CLASSES_ROOT\SldWorks.Application.31\CLSID').GetValue('')
    $exe = (Get-Item "Registry::HKEY_CLASSES_ROOT\CLSID\$id\LocalServer32").GetValue('').Trim('"')
    $dlls = @('sldworks','swconst' | ForEach-Object {
        $dll = Join-Path (Split-Path $exe) "SolidWorks.Interop.$_.dll"
        [void][Reflection.Assembly]::LoadFrom($dll)
        $dll
    })
    $stageSources = @((Join-Path $PSScriptRoot ($Stage + '.cs')), (Join-Path $PSScriptRoot 'DrawingLayout.cs'))
    $references = @($dlls + 'System.dll')
    $withGeometry = $Stage -in 'PrintLayoutFix','ExportFinalProbe'
    $withParameters = $withGeometry -or $Stage -in 'FinishProbe','GdtProbe','DwgLayoutProbe','HoleAnnotationProbe'
    if ($withGeometry) { $stageSources += Join-Path $PSScriptRoot 'AnnotationGeometry.cs' }
    if ($withParameters) {
        $stageSources += Join-Path $PSScriptRoot 'DrawingParameterConfig.cs'
        $stageSources += Join-Path $PSScriptRoot 'LeaderPlan.cs'
        $references += 'System.Web.Extensions.dll'
    }
    $types = Add-Type -Path $stageSources -ReferencedAssemblies $references -PassThru
    $entry = $types | Where-Object Name -ceq $Stage
    . (Join-Path $shared 'drawing-process.ps1')
    $session = $null
    $processLog = Join-Path $out 'solidworks-attach.log'
    if ($env:DRAWING_SW_IDENTITY) {
        Connect-DrawingSolidWorks -LogPath $processLog
    } else {
        $session = Start-DrawingSolidWorks -LogPath $processLog
    }
    if ($Visible) { [DrawingLayout]::Show() }
    if ($Stage -eq 'RemovedSectionProbe') {
        $entry::Run([string]$copy, $SectionLabel, $SectionXMetres, $SectionColumn, $log)
    } elseif ($withParameters) {
        $entry::Run([string]$copy, $log, [string]$config)
    } else {
        $entry::Run([string]$copy, $log)
    }
} catch {
    $log.WriteLine($_.Exception.ToString())
    throw
} finally {
    $log.Dispose()
    if ($session) { Stop-DrawingSolidWorks -Session $session -LogPath $processLog }
}
