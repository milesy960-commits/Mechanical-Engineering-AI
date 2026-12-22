# Windows PowerShell 5.1 x64, STA. Uses the installed SolidWorks 2023 interop.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$InputJson,
    [Parameter(Mandatory)][string]$OutputDirectory,
    [string]$ExpectedJson = $InputJson,
    [string]$TemplatePath
)

$ErrorActionPreference = 'Stop'
$dimensionTolerance = 0.001
$volumeTolerance = 0.001
$output = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
if (Test-Path -LiteralPath $output) { throw "Choose a new output directory: $output" }
New-Item -ItemType Directory -Path $output | Out-Null
$utf8 = [Text.UTF8Encoding]::new($false)
$logPath = Join-Path $output 'run.log'
$log = [IO.StreamWriter]::new([IO.File]::Open($logPath, [IO.FileMode]::CreateNew), $utf8)
$log.AutoFlush = $true
$result = [ordered]@{ status = 'error'; actual = $null; mismatches = @() }
$exitCode = 1

function Read-ShaftJson([string]$Path) {
    $data = Get-Content -LiteralPath $Path -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($data.schema_version -cne '1.0.0' -or $data.part_type -cne 'stepped_shaft' -or
        $data.units -cne 'mm' -or $data.axis -cne 'X' -or $data.origin -cne 'left_end_face_center' -or
        $data.release_status -cne 'geometry_only_not_for_manufacturing_release' -or
        -not $data.segments) { throw "Unsupported stepped-shaft payload: $Path" }
    return $data
}

function Get-FiniteNumber($Value) {
    if ($Value -isnot [double] -and $Value -isnot [decimal] -and  $Value -isnot [int] -and $Value -isnot [long]) {
        throw "Expected a JSON number, got '$Value'."
    }
    $number = [double]$Value
    if ([double]::IsNaN($number) -or [double]::IsInfinity($number)) { throw 'Nonfinite geometry.' }
    return $number
}

function Get-ProfileCoordinates($Payload) {
    $canonical = [Collections.Generic.List[double]]::new()
    $canonical.AddRange([double[]]@(0, 0))
    $previousEnd = 0
    $previousDiameter = 0
    foreach ($segment in $Payload.segments) {
        $start = Get-FiniteNumber $segment.start_x_mm
        $end = Get-FiniteNumber $segment.end_x_mm
        $diameter = Get-FiniteNumber $segment.diameter_mm
        $length = Get-FiniteNumber $segment.length_mm
        if ($start -ne $previousEnd -or $end -le $start -or $diameter -le 0 -or
            $diameter -eq $previousDiameter -or [Math]::Abs($end - $start - $length) -gt 1e-8) {
            throw 'Segments must be contiguous from X=0, have positive length and diameter, and meet at a diameter change.'
        }
        $canonical.AddRange([double[]]@($start, ($diameter / 2), $end, ($diameter / 2)))
        $previousEnd = $end
        $previousDiameter = $diameter
    }
    $canonical.AddRange([double[]]@($previousEnd, 0, 0, 0))
    $points = [Collections.Generic.List[double]]::new()
    foreach ($point in $Payload.revolve_profile_points_mm) {
        if ($point.Count -ne 2) { throw 'Each profile point must contain exactly [x, radius].' }
        $points.Add((Get-FiniteNumber $point[0]))
        $points.Add((Get-FiniteNumber $point[1]))
    }
    if ($points.Count -ne $canonical.Count) { throw 'Unexpected profile point count.' }
    for ($i = 0; $i -lt $points.Count; $i++) {
        if ([Math]::Abs($points[$i] - $canonical[$i]) -gt 1e-8) {
            throw "Profile coordinate $i disagrees with the segments."
        }
    }
    return ,$points.ToArray()
}

function Compare-Reading($Actual, $Expected) {
    $differences = [Collections.Generic.List[string]]::new()
    $checks = [ordered]@{
        body_count = @(1, 0)
        left_x_mm = @(0, $dimensionTolerance)
        total_length_mm = @((Get-FiniteNumber $Expected.total_length_mm), $dimensionTolerance)
        max_diameter_mm = @((Get-FiniteNumber $Expected.max_diameter_mm), $dimensionTolerance)
        volume_mm3 = @((Get-FiniteNumber $Expected.analytic_volume_mm3), $volumeTolerance)
    }
    foreach ($field in $checks.Keys) {
        $target, $tolerance = $checks[$field]
        if ([Math]::Abs($Actual.$field - $target) -gt $tolerance) {
            $differences.Add("$field expected $target, measured $($Actual.$field)")
        }
    }
    if ($Actual.segments.Count -ne $Expected.segments.Count) {
        $differences.Add("Segment count expected $($Expected.segments.Count), measured $($Actual.segments.Count)")
    }
    for ($i = 0; $i -lt [Math]::Min($Actual.segments.Count, $Expected.segments.Count); $i++) {
        foreach ($field in 'start_x_mm', 'end_x_mm', 'length_mm', 'diameter_mm') {
            $target = Get-FiniteNumber $Expected.segments[$i].$field
            $measured = $Actual.segments[$i].$field
            if ([Math]::Abs($measured - $target) -gt $dimensionTolerance) {
                $differences.Add("Segment $($i + 1) $field expected $target, measured $measured")
            }
        }
    }
    return $differences.ToArray()
}

try {
    if ($PSVersionTable.PSEdition -ne 'Desktop' -or -not [Environment]::Is64BitProcess -or
        [Threading.Thread]::CurrentThread.GetApartmentState() -ne 'STA') {
        throw 'Use Windows PowerShell 5.1 x64 with -STA.'
    }
    $result.input_sha256 = (Get-FileHash -LiteralPath $InputJson -Algorithm SHA256).Hash
    $result.expected_sha256 = (Get-FileHash -LiteralPath $ExpectedJson -Algorithm SHA256).Hash
    $inputData = Read-ShaftJson $InputJson
    $expectedData = Read-ShaftJson $ExpectedJson
    [double[]]$profile = Get-ProfileCoordinates $inputData
    [void](Get-ProfileCoordinates $expectedData)
    $result.dimension_tolerance_mm = $dimensionTolerance
    $result.volume_tolerance_mm3 = $volumeTolerance

    $classId = (Get-Item 'Registry::HKEY_CLASSES_ROOT\SldWorks.Application.31\CLSID').GetValue('')
    $server = (Get-Item "Registry::HKEY_CLASSES_ROOT\CLSID\$classId\LocalServer32").GetValue('').Trim('"')
    $interopRoot = Split-Path -Parent $server
    $assemblies = @('SolidWorks.Interop.sldworks.dll', 'SolidWorks.Interop.swconst.dll' | ForEach-Object {
        $assembly = Join-Path $interopRoot $_
        if (-not (Test-Path -LiteralPath $assembly -PathType Leaf)) { throw "Missing installed assembly: $assembly" }
        [void][Reflection.Assembly]::LoadFrom($assembly)
        $assembly
    })
    $log.WriteLine("Compiling with installed interop: $interopRoot")
    Add-Type -Path (Join-Path $PSScriptRoot 'SteppedShaft.cs') -ReferencedAssemblies ($assemblies + 'System.dll')
    if ($TemplatePath) { $TemplatePath = (Resolve-Path -LiteralPath $TemplatePath).Path }
    $modelName = 'SteppedShaft-' + (Split-Path -Leaf $output) + '.SLDPRT'
    $model = Join-Path $output $modelName
    $result.actual = [SteppedShaft]::Run($profile, $model, $TemplatePath, $log)
    $result.model_sha256 = (Get-FileHash -LiteralPath $model -Algorithm SHA256).Hash
    $result.mismatches = @(Compare-Reading $result.actual $expectedData)
    if ($result.mismatches.Count) {
        $result.status = 'mismatch'
        $exitCode = 2
    } else {
        $result.status = 'passed'
        $exitCode = 0
    }
} catch {
    $result.error = $_.Exception.ToString()
    $result.error_record = $_ | Out-String
    [Console]::Error.WriteLine($result.error)
    [Console]::Error.WriteLine($result.error_record)
} finally {
    $json = $result | ConvertTo-Json -Depth 8
    [IO.File]::WriteAllText((Join-Path $output 'readback.json'), $json + [Environment]::NewLine, $utf8)
    $log.WriteLine($json)
    $log.Dispose()
    Write-Output $json
}
exit $exitCode
