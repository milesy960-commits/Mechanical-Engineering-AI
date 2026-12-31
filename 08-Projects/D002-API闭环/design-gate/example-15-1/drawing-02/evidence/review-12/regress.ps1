param([Parameter(Mandatory)][string]$OutputDirectory)
$ErrorActionPreference='Stop'
$d = '08-Projects/D002-API闭环/design-gate/example-15-1/drawing-02'
$cases = @(
    @{path='review-11/run-B'; flag='CheckGB'},
    @{path='review-08/run-A'; flag=''},
    @{path='review-09/run-A'; flag='CheckDimensions'},
    @{path='review-10/run-A'; flag='CheckFormat'},
    @{path='review-10/variant'; flag='CheckArc'}
)
if(Test-Path -LiteralPath $OutputDirectory){ throw 'Use an empty new path.' }
$failed=@()
foreach ($case in $cases) {
    if (Get-Process SLDWORKS -ErrorAction SilentlyContinue) { throw 'SolidWorks already active' }
    $key=$case.path.Replace('/','-')
    $config=if($case.flag -eq 'CheckArc'){"$d/evidence/closeout/params/drawing-parameters.json"}else{"$d/drawing-parameters.json"}
    $opts=@{Source="$d/$($case.path)/D002-15-1.SLDDRW";ParameterJson=$config;OutputDirectory="$OutputDirectory/$key"}
    if($case.flag){ $opts[$case.flag]=$true }
    try { & ./01-SolidWorks/test-leader-landings.ps1 @opts }
    catch { $failed+=$key; Write-Warning $_.Exception.Message }
}
if($failed.Count) { throw "Failed cases $($failed -join ', ')" }
