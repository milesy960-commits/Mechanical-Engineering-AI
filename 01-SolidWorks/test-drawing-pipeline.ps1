[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$ParameterJson,
    [Parameter(Mandatory)][string]$ProjectStages
)
$ErrorActionPreference = 'Stop'
$gate = & (Join-Path $PSScriptRoot 'validate-drawing-parameters.ps1') -ParameterJson $ParameterJson | ConvertFrom-Json
if ($gate.status -ne 'passed' -or ($gate.datums -join ',') -ne 'A,B,C,D') { throw 'Parameter gate failed.' }
$shared = Join-Path $PSScriptRoot 'drawing-stages'
foreach ($name in (Get-ChildItem -LiteralPath $shared -Filter '*.cs').Name) {
    $project = Join-Path $ProjectStages $name
    if (-not (Test-Path -LiteralPath $project) -or
        (Get-FileHash -LiteralPath (Join-Path $shared $name)).Hash -ne (Get-FileHash -LiteralPath $project).Hash) { throw "Stage source is not synchronized: $name" }
}
$gdt = Get-Content -LiteralPath (Join-Path $shared 'GdtProbe.cs') -Raw
$export = Get-Content -LiteralPath (Join-Path $shared 'ExportFinalProbe.cs') -Raw
if ($gdt -match 'Datum\(doc,main,gear,"E"' -or $gdt -match 'left\?"D":"E"' -or $export -match 'SetEquals\(new\[\]\{"A","B","C","D","E"\}\)') { throw 'Obsolete datum E remains.' }
$params = Get-Content -LiteralPath $ParameterJson -Raw -Encoding UTF8 | ConvertFrom-Json
if ([string]::IsNullOrWhiteSpace([string]$params.title.notice)) { throw 'Process-validation notice is missing from JSON.' }
if (@($params.technical_requirements).Count -lt 1) { throw 'At least one technical requirement is required.' }
foreach ($requirement in @($params.technical_requirements)) { if ([string]::IsNullOrWhiteSpace([string]$requirement)) { throw 'Technical requirements must be non-empty.' } }
$bad = Join-Path ([IO.Path]::GetTempPath()) ('drawing-parameters-invalid-' + [guid]::NewGuid().ToString('N') + '.json')
$badOut = $bad + '.out'; $badErr = $bad + '.err'
try {
    $copy = Get-Content -LiteralPath $ParameterJson -Raw -Encoding UTF8 | ConvertFrom-Json
    ($copy.geometric_tolerances | Where-Object symbol -eq 'axial_runout' | Select-Object -First 1).datum = 'A'
    $copy | ConvertTo-Json -Depth 20 | Set-Content -LiteralPath $bad -Encoding UTF8
    $p = Start-Process -FilePath 'powershell.exe' -ArgumentList @('-NoProfile','-File',(Join-Path $PSScriptRoot 'validate-drawing-parameters.ps1'),'-ParameterJson',$bad) -RedirectStandardOutput $badOut -RedirectStandardError $badErr -Wait -PassThru -WindowStyle Hidden
    $diagnostic = (Get-Content $badErr -Raw -ErrorAction SilentlyContinue) + (Get-Content $badOut -Raw -ErrorAction SilentlyContinue)
    if ($p.ExitCode -eq 0 -or $diagnostic -notmatch 'Axial runout') { throw "Invalid single-datum axial-runout test was accepted or wrong error was returned. Exit=$($p.ExitCode) $diagnostic" }
} finally { Remove-Item -LiteralPath @($bad,$badOut,$badErr) -Force -ErrorAction SilentlyContinue }
[ordered]@{ status='passed'; shared_stage_count=@(Get-ChildItem $shared -Filter '*.cs').Count; datums=($gate.datums -join ','); roughness=$gate.surface_roughness; tolerances=$gate.geometric_tolerances } | ConvertTo-Json
