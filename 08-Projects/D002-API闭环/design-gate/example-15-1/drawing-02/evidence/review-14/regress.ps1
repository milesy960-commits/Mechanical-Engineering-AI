param([Parameter(Mandatory)][string]$OutputDirectory,[string[]]$Only)
$ErrorActionPreference='Stop'
$d = '08-Projects/D002-API闭环/design-gate/example-15-1/drawing-02'
$cases = @(
    @{path='review-13/final-B'; flag='CheckRouting'},
    @{path='review-12/run-B'; flag='CheckRouting'},
    @{path='review-11/run-B'; flag='CheckGB'},
    @{path='review-08/run-A'; flag=''},
    @{path='review-09/run-A'; flag='CheckDimensions'},
    @{path='review-10/run-A'; flag='CheckFormat'},
    @{path='review-10/variant'; flag='CheckArc'}
)
if(Test-Path -LiteralPath $OutputDirectory){ throw 'Use an empty new path.' }
$failed=@()
. ./01-SolidWorks/drawing-process.ps1
$root=(New-Item -ItemType Directory -Path $OutputDirectory).FullName
$sessionLog=Join-Path $root 'solidworks-process.log'
$session=Start-DrawingSolidWorks -LogPath $sessionLog
try {
foreach ($case in $cases) {
    $key=$case.path.Replace('/','-')
    if ($Only -and $key -notin $Only) {continue}
    $config=if($case.flag -eq 'CheckArc'){"$d/evidence/closeout/params/drawing-parameters.json"}else{"$PSScriptRoot/../review-13/legacy/drawing-parameters.json"}
    $opts=@{Source="$d/$($case.path)/D002-15-1.SLDDRW";ParameterJson=$config;OutputDirectory="$OutputDirectory/$key"}
    if($case.flag){ $opts[$case.flag]=$true }
    if($case.flag -eq 'CheckRouting') {
        $opts.ExpectedRouting=@('RA_OUTSIDE Ra-face ', 'CUT_CONTACT SECTION F WITH .*SRUN.*0[.]025', 'LEADER_CROSS .*CYL.*0[.]005.* WITH .*SRUN.*0[.]015')
    }
    if($key -eq 'review-13-final-B'){
        $opts.ParameterJson="$d/drawing-parameters.json"
        $opts.ExpectedRouting=@('TECH_CONTENT','HOLE_NOTE','GENERAL_FINISH','FLOOR_CENTER A-A-floor','FLOOR_CENTER B-B-floor','BREAKOUT_DIM D1')
    }
    try { & ./01-SolidWorks/test-leader-landings.ps1 @opts }
    catch { $failed+=$key; Write-Warning $_.Exception.Message }
}
} finally {
    Stop-DrawingSolidWorks -Session $session -LogPath $sessionLog
}
if($failed.Count) { throw "Failed cases $($failed -join ', ')" }
