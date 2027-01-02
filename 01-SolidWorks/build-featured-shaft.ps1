[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$InputJson,
    [Parameter(Mandatory)][string]$OutputDirectory,
    [string]$TemplatePath,
    [switch]$IncludeFinishes,
    [switch]$IncludeHoles,
    [switch]$CaptureViews
)
$ErrorActionPreference = 'Stop'
$inputPath = (Resolve-Path -LiteralPath $InputJson).Path
$spec = Get-Content -LiteralPath $inputPath -Raw -Encoding UTF8 | ConvertFrom-Json
$base = Get-Content -LiteralPath (Join-Path (Split-Path $inputPath) $spec.base) -Raw -Encoding UTF8 | ConvertFrom-Json
if ($spec.keyway_radial_direction_yz.Count -ne 2 -or $spec.keyway_radial_direction_yz[0] -ne 1 -or $spec.keyway_radial_direction_yz[1] -ne 0) {
    throw 'This entry point requires radial direction +Y.'
}
$slots = [Collections.Generic.List[double[]]]::new()
foreach ($slot in $spec.keyways) {
    if ($slot.segment -lt 1 -or $slot.segment -gt $base.segments.Count -or $slot.segment % 1 -ne 0) {
        throw 'Keyway segment index is invalid.'
    }
    $segment = $base.segments[$slot.segment - 1]
    $length = $slot.end_x_mm - $slot.start_x_mm
    $radius = $segment.diameter_mm / 2
    if ($slot.form -cnotin @('A','C') -or $slot.width_mm -le 0 -or
        $slot.depth_mm -le 0 -or $slot.depth_mm -ge $radius -or
        $slot.start_x_mm -lt $segment.start_x_mm -or $slot.end_x_mm -gt $segment.end_x_mm -or
        $length -le $slot.width_mm -or ($slot.form -ceq 'C' -and $slot.start_x_mm -ne 0)) {
        throw "Keyway exceeds its shaft segment or has invalid form, width, or depth (segment $($slot.segment))."
    }
    $slots.Add([double[]]@(($slot.start_x_mm / 1000), ($slot.end_x_mm / 1000), ($slot.width_mm / 1000), ($slot.depth_mm / 1000), ($radius / 1000),
        [int]($slot.form -ceq 'A')))
}
$fillets = [Collections.Generic.List[double[]]]::new()
$chamfers = [Collections.Generic.List[double[]]]::new()
if ($IncludeFinishes) {
    foreach ($f in $spec.shoulder_fillets) {
        if ($f.radius_mm -le 0 -or $f.x_mm -le 0 -or $f.x_mm -ge $base.total_length_mm -or
            $f.x_mm -notin $base.segments.end_x_mm) { throw 'Invalid shoulder fillet.' }
        $fillets.Add([double[]]@(($f.x_mm / 1000), ($f.radius_mm / 1000)))
    }
    foreach ($c in $spec.end_chamfers) {
        if ($c.end -cnotin @('left','right') -or $c.angle_deg -ne 45 -or $c.distance_mm -le 0) {
            throw 'Invalid end chamfer. This entry point requires 45 degrees.'
        }
        $x = if ($c.end -ceq 'left') { 0 } else { $base.total_length_mm }
        $chamfers.Add([double[]]@(($x / 1000), ($c.distance_mm / 1000), ($c.angle_deg * [Math]::PI / 180)))
    }
}
$holes = [Collections.Generic.List[double[]]]::new()
$threads = [Collections.Generic.List[string]]::new()
if ($IncludeHoles) {
    if (!$IncludeFinishes) { throw 'Apply finishes before drilling' }
    foreach ($hole in $spec.left_end_holes) {
        $x = if ($hole.end -eq 'right') { $base.total_length_mm/1000 } elseif (!$hole.end -or $hole.end -eq 'left') { 0 } else { throw 'Unknown end' }
        $y=$hole.location_yz_mm[0]/1000
        $z=$hole.location_yz_mm[1]/1000
        if ($hole.kind -ceq 'threaded') {
            if ($hole.thread -cnotmatch '^M[0-9]+(?:\.[0-9]+)?$' -or $hole.tap_drill_mm -le 0 -or
                $hole.thread_depth_mm -le 0 -or $hole.drill_total_depth_mm -le $hole.thread_depth_mm) { throw 'Invalid tap' }
            $threads.Add($hole.thread)
            $holes.Add([double[]]@($y,$z,($hole.tap_drill_mm/1000),($hole.drill_total_depth_mm/1000),($hole.thread_depth_mm/1000),$x))
        } elseif ($hole.kind -ceq 'pin' -and $hole.diameter_mm -gt 0 -and $hole.depth_mm -gt 0) {
            $threads.Add('')
            $holes.Add([double[]]@($y,$z,($hole.diameter_mm/1000),($hole.depth_mm/1000),
                ($hole.diameter_upper_mm/1000),($hole.diameter_lower_mm/1000),$x))
        } else { throw 'Invalid hole' }
    }
}
$profile = [double[]]($base.revolve_profile_points_mm | ForEach-Object { $_[0]; $_[1] })
$output = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
if (Test-Path -LiteralPath $output) { throw 'Choose a new output directory.' }
New-Item -ItemType Directory -Path $output | Out-Null
$log = [IO.StreamWriter]::new((Join-Path $output 'run.log'))
try {
    $id = (Get-Item 'Registry::HKEY_CLASSES_ROOT\SldWorks.Application.31\CLSID').GetValue('')
    $exe = (Get-Item "Registry::HKEY_CLASSES_ROOT\CLSID\$id\LocalServer32").GetValue('').Trim('"')
    $dlls = @('sldworks','swconst' | ForEach-Object {
        $file = Join-Path (Split-Path $exe) "SolidWorks.Interop.$_.dll"
        [void][Reflection.Assembly]::LoadFrom($file)
        $file
    })
    Add-Type -Path @((Join-Path $PSScriptRoot 'SteppedShaft.cs'),(Join-Path $PSScriptRoot 'FeaturedShaft.cs')) -ReferencedAssemblies ($dlls + 'System.dll')
    $reading = [FeaturedShaft]::Run($profile, $slots.ToArray(), $fillets.ToArray(), $chamfers.ToArray(), $threads.ToArray(), $holes.ToArray(), (Join-Path $output ('FeaturedShaft-' + (Split-Path -Leaf $output) + '.SLDPRT')), $TemplatePath, $log, [bool]$CaptureViews)
    if ([Math]::Abs($reading.total_length_mm - $base.total_length_mm) -gt 0.001) { throw 'Shaft length differs after reopen.' }
    $reading | ConvertTo-Json -Depth 8 | Set-Content -LiteralPath (Join-Path $output 'readback.json') -Encoding UTF8
} catch {
    $log.WriteLine($_.Exception.ToString())
    throw
} finally {
    $log.Dispose()
}
