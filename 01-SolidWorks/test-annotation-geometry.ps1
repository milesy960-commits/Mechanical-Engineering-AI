[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Source,
    [Parameter(Mandatory)][string]$ParameterJson,
    [Parameter(Mandatory)][string]$OutputDirectory
)
# Regression fixture: drawing-02/review-07/run-A from 361f1b4.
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
$exports = @(Get-ChildItem -LiteralPath $stage -File | Where-Object Extension -in '.pdf','.dwg')
$missing = @()
$expected = @('GEOMETRY FAIL DATUM A D3 ', 'GEOMETRY FAIL DATUM B D7 ',
              'GEOMETRY FAIL DATUM C D1 ', 'GEOMETRY FAIL DATUM D D4 ',
              'GEOMETRY FAIL DIAMETER_TEXT D1 ', 'GEOMETRY FAIL DIAMETER_TEXT D3 ',
              'GEOMETRY FAIL LEADER_CROSSES_DATUM .* Ra 1 WITH .* B ',
              'GEOMETRY FAIL SYMMETRY KeyWidthA ', 'GEOMETRY FAIL SYMMETRY KeyWidthB ',
              'GEOMETRY FAIL LEADER_OVERLAP .* Ra 1 segment_mm=.* WITH .* B box_mm=',
              'GEOMETRY FAIL SHAFT_CLEARANCE .*0\.015.* gap_mm=-',
              'GEOMETRY FAIL ON_LINE .*0\.015.* WITH CONTOUR ',
              'GEOMETRY FAIL ON_LINE .*H7.* WITH DIM PinOffset',
              'GEOMETRY FAIL OVERLAP .*Ra 1\.6.* WITH CUT A',
              'GEOMETRY END REOPEN failures=[1-9]', 'Annotation geometry rejected before export')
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
