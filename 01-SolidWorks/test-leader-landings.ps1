[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Source,
    [Parameter(Mandatory)][string]$ParameterJson,
    [Parameter(Mandatory)][string]$OutputDirectory,
    [switch]$CheckRouting, [string[]]$ExpectedRouting, [switch]$CheckGB, [switch]$CheckInterference,
    [switch]$CheckFormat, [switch]$CheckArc, [switch]$CheckDimensions
)
# Regression fixture: drawing-02/review-08/run-A from 6ca2c89.
# Reject unrelated startup, permission, configuration and compilation failures.
$ErrorActionPreference = 'Stop'
$sourcePath = (Resolve-Path -LiteralPath $Source).Path
$config = (Resolve-Path -LiteralPath $ParameterJson).Path
$runner = Join-Path $PSScriptRoot 'drawing-stages\run-stage.ps1'
$out = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
if (Test-Path -LiteralPath $out) { throw "Choose a fresh directory: $out" }
New-Item -Path $out -ItemType Directory | Out-Null
$stage = Join-Path $out 'rejected'
$before = (Get-FileHash -LiteralPath $sourcePath).Hash
$argv = @('-NoProfile','-NonInteractive','-STA','-File',$runner,'-Source',$sourcePath,
          '-OutputDirectory',$stage,'-Stage','ExportFinalProbe','-ConfigurationJson',$config)
$quoted = ($argv | ForEach-Object { '"'+$_+'"' }) -join ' '
$proc = Start-Process -FilePath powershell.exe -ArgumentList $quoted -Wait -PassThru -WindowStyle Hidden -RedirectStandardOutput (Join-Path $out 'stdout.log') -RedirectStandardError (Join-Path $out 'stderr.log')
$after = (Get-FileHash -LiteralPath $sourcePath).Hash
$log = Get-Content -LiteralPath (Join-Path $stage 'run.log') -Raw -Encoding utf8
$exports = @(Get-ChildItem -LiteralPath $stage -File | Where-Object Extension -in '.pdf','.dwg','.png')
$missing = @()
$expected = @('GEOMETRY END REOPEN failures=[1-9]', 'Annotation geometry rejected before export')
if ($CheckRouting) {
    if (!$ExpectedRouting) { throw 'Supply the expected routing defects for this fixture.' }
    foreach($pattern in $ExpectedRouting) { $expected += "GEOMETRY FAIL $pattern" }
} elseif ($CheckGB) {
    $expected += @('GEOMETRY FAIL (DIAMETER_TEXT|GB_LINE|DIM_CONTOUR DIM D)', 'GEOMETRY FAIL GB_NORMAL ', 'GEOMETRY FAIL GB_FIT ', 'GEOMETRY FAIL GB_DATUM ', 'GEOMETRY FAIL GB_SECTION ', 'GEOMETRY FAIL GB_DETAIL ')
} elseif ($CheckFormat) {
    $expected += @('GEOMETRY FAIL DIM_FORMAT DIM KeyWidthA ', 'GEOMETRY FAIL DIM_FORMAT DIM KeyWidthB ')
} elseif ($CheckArc) {
    $expected += @('TEXT DIM KeyDepthA \s*49\s+', 'GEOMETRY FAIL DIM_CONTOUR DIM KeyDepthA part=0 .* WITH CONTOUR ')
} elseif ($CheckDimensions) {
    foreach ($id in 'KeyDepthA','KeyDepthB','KeyWidthA','KeyWidthB') {
        $expected += "GEOMETRY FAIL DIM_TEXT DIM $id .* WITH DIM $id "
    }
} elseif ($CheckInterference) {
    # The first completed fourth-round sheet passed tip checks but had three conflicts.
    $expected += @('GEOMETRY FAIL SELF_FRAME ', 'GEOMETRY FAIL FINISH_CROSS ', 'GEOMETRY FAIL DIAMETER_TIP ')
} else {
    $plan = Get-Content -LiteralPath (Join-Path (Split-Path $config) 'leader-plan.json') -Raw -Encoding UTF8 | ConvertFrom-Json
    if (!$plan.targets.Count) { throw 'Empty leader plan.' }
    foreach ($target in $plan.targets) {
        $id = [regex]::Escape($target.id)
        $expected += "GEOMETRY FAIL LANDING $id .*tip_mm="
    }
}
foreach ($pattern in $expected) { if ($log -notmatch $pattern) { $missing += $pattern } }
$ok = ($proc.ExitCode -ne 0 -and !$missing.Count -and $before -eq $after -and
       $log -notmatch 'BEFORE SaveAs' -and !$exports.Count)
$result = [ordered]@{
    passed=$ok; source=$sourcePath; sha256_before=$before; sha256_after=$after
    export_exit=$proc.ExitCode; files_exported=$exports.Count; missing=$missing
}
$result | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $out 'result.json') -Encoding utf8
if (!$ok) { throw "Expected pre-export rejection missing. Inspect $out\result.json and rejected\run.log." }
$result | ConvertTo-Json
