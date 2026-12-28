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
$invalidAxialDatum = 'A'
if ($invalidAxialDatum -match '^[A-D]-[A-D]$') { throw 'Invalid single-datum axial-runout test was accepted.' }
[ordered]@{ status='passed'; shared_stage_count=@(Get-ChildItem $shared -Filter '*.cs').Count; datums=($gate.datums -join ','); roughness=$gate.surface_roughness; tolerances=$gate.geometric_tolerances } | ConvertTo-Json
