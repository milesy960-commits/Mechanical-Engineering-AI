[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Part,
    [Parameter(Mandatory)][string]$ExpectedJson,
    [Parameter(Mandatory)][string]$FeatureJson,
    [Parameter(Mandatory)][string]$ParameterJson,
    [Parameter(Mandatory)][string]$TemplateDirectory,
    [Parameter(Mandatory)][string]$OutputDirectory,
    [string]$AxialChainJson,
    [switch]$Visible
)
$ErrorActionPreference = 'Stop'
$out = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
if (Test-Path -LiteralPath $out) { throw "Choose an empty, new output directory: $out" }
New-Item -ItemType Directory -Path $out | Out-Null
$root = Split-Path -Parent $PSScriptRoot
$parameterPath = (Resolve-Path -LiteralPath $ParameterJson).Path
& (Join-Path $PSScriptRoot 'validate-drawing-parameters.ps1') -ParameterJson $parameterPath | Set-Content -LiteralPath (Join-Path $out 'parameter-gate.json') -Encoding UTF8
$parameters = Get-Content -LiteralPath $parameterPath -Raw -Encoding UTF8 | ConvertFrom-Json
$planDir = Split-Path -Parent $parameterPath
$plan = Get-Content -LiteralPath (Join-Path $planDir 'leader-plan.json') -Raw -Encoding UTF8 | ConvertFrom-Json
if ((Resolve-Path -LiteralPath (Join-Path $planDir $plan.shaft)).Path -ne (Resolve-Path -LiteralPath $ExpectedJson).Path -or
    (Resolve-Path -LiteralPath (Join-Path $planDir $plan.features)).Path -ne (Resolve-Path -LiteralPath $FeatureJson).Path) {
    throw 'Leader targets must use the same shaft and features as the drawing.'
}
$titlePath = Join-Path $out 'title.json'
$titleText = $parameters.title | ConvertTo-Json -Depth 5
[IO.File]::WriteAllText($titlePath, $titleText + [Environment]::NewLine, [Text.UTF8Encoding]::new($false))
$stageRoot = Join-Path $out 'stages'
New-Item -ItemType Directory -Path $stageRoot | Out-Null
$base = Join-Path $stageRoot '00-base'
. (Join-Path $PSScriptRoot 'drawing-process.ps1')
$processLog = Join-Path $out 'solidworks-preflight.log'
$session = Start-DrawingSolidWorks -LogPath $processLog
try {
$build = Join-Path $PSScriptRoot 'build-stepped-shaft-drawing.ps1'
$buildArgs = @{ Part=$Part; ExpectedJson=$ExpectedJson; TitleJson=$titlePath; TemplateDirectory=$TemplateDirectory; OutputDirectory=$base }
if ($AxialChainJson) { $buildArgs.AxialChainJson = $AxialChainJson; $buildArgs.LowerFirst = $plan.lower_first }
if ($Visible) { $buildArgs.Visible = $true }
& $build @buildArgs
if ($LASTEXITCODE -ne 0) { throw "Base drawing generation failed with exit code $LASTEXITCODE" }
$source = Join-Path $base 'SteppedShaft-00-base.SLDDRW'
$revision = Join-Path $stageRoot '01-main-revision'
$revise = Join-Path $PSScriptRoot 'revise-featured-shaft-main.ps1'
$reviseArgs = @{ Drawing=$source; FeatureJson=$FeatureJson; OutputDirectory=$revision }
if ($Visible) { $reviseArgs.Visible = $true }
& $revise @reviseArgs
if ($LASTEXITCODE -ne 0) { throw "Main-view revision failed with exit code $LASTEXITCODE" }
$source = Join-Path $revision 'D002-main-review.SLDDRW'
$runner = Join-Path $PSScriptRoot 'drawing-stages\run-stage.ps1'
$stages = @(
    @{Name='LeftViewProbe'},
    @{Name='RemovedSectionProbe'; Label='A'; X=0.04; Column=0.22},
    @{Name='RemovedSectionProbe'; Label='B'; X=0.234; Column=0.43},
    @{Name='DetailViewProbe'},
    @{Name='AnnotationProbe'},
    @{Name='HoleAnnotationProbe'},
    @{Name='GdtProbe'},
    @{Name='FinishProbe'},
    @{Name='FinalizeProbe'},
    @{Name='LayoutFinalProbe'},
    @{Name='DwgLayoutProbe'},
    @{Name='PrintLayoutFix'},
    @{Name='ExportFinalProbe'}
)
$index = 1
foreach ($stage in $stages) {
    $stageOut = Join-Path $stageRoot ('{0:D2}-{1}' -f $index,$stage.Name)
    $stageArguments = @('-Source',$source,'-OutputDirectory',$stageOut,'-Stage',$stage.Name,'-ConfigurationJson',$parameterPath)
    if ($stage.Label) { $stageArguments += @('-SectionLabel',$stage.Label,'-SectionXMetres',[string]$stage.X,'-SectionColumn',[string]$stage.Column) }
    if ($Visible) { $stageArguments += '-Visible' }
    & powershell.exe -NoProfile -NonInteractive -STA -File $runner @stageArguments
    if ($LASTEXITCODE -ne 0) { throw "Stage $($stage.Name) failed with exit code $LASTEXITCODE" }
    $source = Get-ChildItem -LiteralPath $stageOut -Filter '*.SLDDRW' | Select-Object -First 1 -ExpandProperty FullName
    if (-not $source) { throw "Stage $($stage.Name) produced no SLDDRW." }
    $index++
}
$finalDir = Split-Path -Parent $source
Get-ChildItem -LiteralPath $finalDir -File | Where-Object { $_.Extension -in '.pdf','.dwg','.SLDDRW','.json','.log' } | Copy-Item -Destination $out -Force
$pdf = Get-ChildItem -LiteralPath $out -Filter '*.pdf' -File | Select-Object -First 1
$png = Join-Path $out $pdf.BaseName
& pdftoppm.exe -singlefile -png -r 220 $pdf.FullName $png
if ($LASTEXITCODE -ne 0 -or !(Test-Path -LiteralPath ($png + '.png'))) { throw 'Whole-sheet PNG rendering failed.' }
Write-Output "Generated drawing package: $out"
} finally {
    Stop-DrawingSolidWorks -Session $session -LogPath $processLog
}
