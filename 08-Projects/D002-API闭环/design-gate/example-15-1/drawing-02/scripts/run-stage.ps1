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
$original = (Resolve-Path -LiteralPath $Source).Path
$out = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
if (Test-Path -LiteralPath $out) { throw "Choose a new output directory: $out" }
if ($Stage -eq 'RemovedSectionProbe' -and ($SectionLabel -cnotin @('A','B') -or
    $SectionXMetres -le 0 -or $SectionColumn -le 0 -or $SectionColumn -ge 1)) {
    throw 'Provide the section label, model station in metres and fractional sheet column.'
}
if ($ConfigurationJson) {
    $config = (Resolve-Path -LiteralPath $ConfigurationJson).Path
    $validator = Join-Path $PSScriptRoot '..\validate-drawing-parameters.ps1'
    if (Test-Path -LiteralPath $validator) { & $validator -ParameterJson $config | Out-Null }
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
    $stageSources = @(Join-Path $PSScriptRoot ($Stage + '.cs'))
    $references = @($dlls + 'System.dll')
    if ($Stage -eq 'FinishProbe') {
        $stageSources += Join-Path $PSScriptRoot 'DrawingParameterConfig.cs'
        $references += 'System.Web.Extensions.dll'
    }
    if ($Stage -eq 'GdtProbe') {
        $stageSources += Join-Path $PSScriptRoot 'DrawingParameterConfig.cs'
        $references += 'System.Web.Extensions.dll'
    }
    $types = Add-Type -Path $stageSources -ReferencedAssemblies $references -PassThru
    $entry = $types | Where-Object Name -ceq $Stage
    $app = $null
    try { $app = [Runtime.InteropServices.Marshal]::GetActiveObject('SldWorks.Application.31') }
    catch [Runtime.InteropServices.COMException] {
        if ($_.Exception.ErrorCode -ne [int32]0x800401E3) { throw }
        $app = [Activator]::CreateInstance([Type]::GetTypeFromProgID('SldWorks.Application.31', $true))
    }
    # The initial pipeline stage sets the shared SolidWorks instance visible in C#.
    # Keep this switch in the stage contract without using PowerShell dynamic COM property dispatch.
    if ($Stage -eq 'RemovedSectionProbe') {
        $entry::Run([string]$copy, $SectionLabel, $SectionXMetres, $SectionColumn, $log)
    } elseif ($Stage -eq 'FinishProbe') {
        $entry::Run([string]$copy, $log, [string]$config)
    } elseif ($Stage -eq 'GdtProbe') {
        $entry::Run([string]$copy, $log, [string]$config)
    } else {
        $entry::Run([string]$copy, $log)
    }
} catch {
    $log.WriteLine($_.Exception.ToString())
    throw
} finally {
    $log.Dispose()
}
