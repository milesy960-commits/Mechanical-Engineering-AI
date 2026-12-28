[CmdletBinding()]
param([Parameter(Mandatory)][string]$ParameterJson)
$ErrorActionPreference = 'Stop'
$path = (Resolve-Path -LiteralPath $ParameterJson).Path
$p = Get-Content -LiteralPath $path -Raw -Encoding UTF8 | ConvertFrom-Json
if ($p.schema -ne 'solidworks-drawing-parameters-1.0' -or $p.units -ne 'mm') { throw 'Unsupported drawing parameter schema or units.' }
foreach ($field in 'drawing_name','drawing_number','material','notice') {
    if ($null -eq $p.title.$field -or [string]::IsNullOrWhiteSpace([string]$p.title.$field)) { throw "Missing title.$field" }
}
$datumNames = @($p.datums.PSObject.Properties.Name)
if (@($datumNames | Sort-Object) -join ',' -ne 'A,B,C,D') { throw 'Datums must be exactly A, B, C, and D.' }
foreach ($datum in $p.datums.PSObject.Properties) {
    if ([string]::IsNullOrWhiteSpace([string]$datum.Value.feature) -or
        [string]::IsNullOrWhiteSpace([string]$datum.Value.dimension)) { throw "Datum $($datum.Name) needs a feature and dimension selector." }
}
if (@($p.geometric_tolerances).Count -eq 0 -or @($p.surface_roughness).Count -eq 0 -or @($p.technical_requirements).Count -eq 0) {
    throw 'Geometric tolerances, roughness, and technical requirements are required.'
}
foreach ($item in $p.surface_roughness) {
    if ($null -eq $item.value -or [double]$item.value -le 0 -or [string]::IsNullOrWhiteSpace([string]$item.feature)) { throw 'Every roughness item needs a feature and positive value.' }
}
foreach ($item in $p.geometric_tolerances) {
    if ([string]::IsNullOrWhiteSpace([string]$item.feature) -or [string]::IsNullOrWhiteSpace([string]$item.symbol) -or [double]$item.value -le 0) { throw 'Every geometric tolerance needs a feature, symbol, and positive value.' }
    if ($item.datum -and $item.datum -notin @('A','B','C','D','A-B')) { throw "Unknown datum reference: $($item.datum)" }
    if ($item.symbol -eq 'axial_runout' -and [string]$item.datum -notmatch '^[A-D]-[A-D]$') { throw "Axial runout must use a two-datum reference such as A-B: $($item.feature)" }
}
$required = @('bearing_seat_left_axis|cylindricity','bearing_seat_right_axis|cylindricity','keyway_1|symmetry','keyway_4|symmetry','shaft_segment_1_axis|circular_runout','shaft_segment_4_axis|circular_runout','shoulder_x366|axial_runout')
$seen = @($p.geometric_tolerances | ForEach-Object { "$($_.feature)|$($_.symbol)" })
foreach ($key in $required) { if ($key -notin $seen) { throw "Missing required geometric tolerance: $key" } }
$result = [ordered]@{ schema=$p.schema; datums=$datumNames; geometric_tolerances=@($p.geometric_tolerances).Count; surface_roughness=@($p.surface_roughness).Count; technical_requirements=@($p.technical_requirements).Count; status='passed' }
$result | ConvertTo-Json -Depth 8
