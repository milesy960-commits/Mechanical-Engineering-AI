# Windows PowerShell 5.1 x64, STA. SolidWorks 2023 COM.
[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$Part,
    [Parameter(Mandatory)][string]$ExpectedJson,
    [string]$Template,
    [string]$TemplateDirectory,
    [Parameter(Mandatory)][string]$TitleJson,
    [Parameter(Mandatory)][string]$OutputDirectory,
    [string]$AxialChainJson,
    [int[]]$LowerFirst=@(),
    [switch]$Visible
)
$ErrorActionPreference = 'Stop'
$sha256 = [Security.Cryptography.SHA256]::Create()
function Get-Sha256Hex([string]$LiteralPath) {
    $stream = [IO.File]::OpenRead($LiteralPath)
    try { return ([BitConverter]::ToString($sha256.ComputeHash($stream)) -replace '-','') }
    finally { $stream.Dispose() }
}
$out = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
if (Test-Path -LiteralPath $out) { throw "Choose a new output directory: $out" }
New-Item -ItemType Directory -Path $out | Out-Null
$utf8 = [Text.UTF8Encoding]::new($false)
$log = [IO.StreamWriter]::new([IO.File]::Open((Join-Path $out 'run.log'),[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::Read),$utf8)
$log.AutoFlush = $true
$result = [ordered]@{ status = 'failed'; drawing = $null }
$exitCode = 1
try {
    if ($PSVersionTable.PSEdition -ne 'Desktop' -or -not [Environment]::Is64BitProcess -or
        [Threading.Thread]::CurrentThread.GetApartmentState() -ne 'STA') {
        throw 'Use Windows PowerShell 5.1 x64 with -STA.'
    }
    $source = (Resolve-Path -LiteralPath $Part).Path
    $result.source_sha256 = Get-Sha256Hex $source
    $result.expected_sha256 = Get-Sha256Hex $ExpectedJson
    $golden = Get-Content -LiteralPath $ExpectedJson -Raw -Encoding UTF8 | ConvertFrom-Json
    if ($golden.units -cne 'mm' -or $golden.part_type -cne 'stepped_shaft' -or $golden.segments.Count -lt 2) {
        throw 'Expected a stepped-shaft payload in mm.'
    }
    if ([bool]$Template -eq [bool]$TemplateDirectory) { throw 'Choose Template or TemplateDirectory.' }
    $denominator = 1
    if ($TemplateDirectory) {
        $sheets = @(
            @{name='a3';width=420;height=297},
            @{name='a2';width=594;height=420},
            @{name='a1';width=841;height=594},
            @{name='a0';width=1189;height=841}
        )
        $templatePath = $null
        foreach ($scale in 1,2,5,10) {
            foreach ($sheet in $sheets) {
                $candidate = Join-Path $TemplateDirectory ("gb_"+$sheet.name+".drwdot")
                if ($golden.total_length_mm/$scale + 50 -le $sheet.width -and
                    $golden.max_diameter_mm/$scale + 100 -le $sheet.height -and (Test-Path -LiteralPath $candidate)) {
                    $denominator = $scale
                    $templatePath = (Resolve-Path -LiteralPath $candidate).Path
                    break
                }
            }
            if ($templatePath) { break }
        }
        if (-not $templatePath) { throw 'No installed standard GB sheet and scale can accommodate the shaft.' }
    } else {
        $templatePath = (Resolve-Path -LiteralPath $Template).Path
    }
    $result.selected_scale = "1:$denominator"
    $expected = [Collections.Generic.Dictionary[string,double]]::new()
    $expected.Add('Total',[double]$golden.total_length_mm)
    for ($i = 0; $i -lt $golden.segments.Count; $i++) {
        $expected.Add(('D'+($i+1)),[double]$golden.segments[$i].diameter_mm)
        if ($i -lt $golden.segments.Count - 1) {
            $expected.Add(('L'+($i+1)),[double]$golden.segments[$i].length_mm)
        }
    }
    $featured = $null
    $chain = $null
    if ($AxialChainJson) {
        $featured = [Collections.Generic.List[double[]]]::new()
        foreach ($segment in $golden.segments) {
            $firstSide = if ($LowerFirst -contains ($featured.Count+1)) { -1 } else { 1 }
            $featured.Add([double[]]@(($segment.start_x_mm / 1000), ($segment.end_x_mm / 1000), ($segment.diameter_mm / 1000), $firstSide))
        }
        foreach ($name in @($expected.Keys)) {
            if ($name -notlike 'D*') { [void]$expected.Remove($name) }
        }
        $chain = [Collections.Generic.List[double[]]]::new()
        $rows = Get-Content -LiteralPath $AxialChainJson -Raw -Encoding UTF8 | ConvertFrom-Json
        foreach ($row in $rows) {
            if ($row.end_mm -le $row.start_mm -or $row.offset_mm -le 0) { throw 'Invalid axial dimension.' }
            $chain.Add([double[]]@(($row.start_mm/1000), ($row.end_mm/1000), ($row.offset_mm/1000), [int][bool]$row.reference))
            $expected.Add(('A'+$chain.Count),($row.end_mm-$row.start_mm))
        }
        $featured = $featured.ToArray()
        $chain = $chain.ToArray()
    }
    $result.expected_mm = $expected
    $title = Get-Content -Raw -Encoding UTF8 -LiteralPath $TitleJson | ConvertFrom-Json
    $fields = 'drawing_name','drawing_number','material','notice'
    foreach ($field in $fields) {
        if ($title.$field -isnot [string] -or [string]::IsNullOrWhiteSpace($title.$field)) {
            throw "Missing title field: $field"
        }
    }
    $result.expected_title = $title
    $result.title_input_sha256 = Get-Sha256Hex $TitleJson
    [string[]]$titleValues = foreach ($field in $fields) { $title.$field }

    $classId = (Get-Item 'Registry::HKEY_CLASSES_ROOT\SldWorks.Application.31\CLSID').GetValue('')
    $server = (Get-Item "Registry::HKEY_CLASSES_ROOT\CLSID\$classId\LocalServer32").GetValue('').Trim('"')
    $root = Split-Path -Parent $server
    $assemblies = foreach ($name in 'SolidWorks.Interop.sldworks.dll','SolidWorks.Interop.swconst.dll') {
        $assembly = Join-Path $root $name
        [void][Reflection.Assembly]::LoadFrom($assembly)
        $assembly
    }
    Add-Type -Path @((Join-Path $PSScriptRoot 'SteppedShaftDrawing.cs'),(Join-Path $PSScriptRoot 'drawing-stages\DrawingLayout.cs')) -ReferencedAssemblies ($assemblies + 'System.dll')
    $stem = Join-Path $out ('SteppedShaft-' + (Split-Path -Leaf $out))
    $model = $stem + '.SLDPRT'
    Copy-Item -LiteralPath $source -Destination $model
    $result.drawing = [SteppedShaftDrawing]::Run($model, $templatePath, $stem, $expected, $titleValues, $denominator, $log, $featured, $chain, $Visible.IsPresent)
    if ((Get-Sha256Hex $source) -ne $result.source_sha256 -or
        (Get-Sha256Hex $model) -ne $result.source_sha256) {
        throw 'Source or copied model bytes changed.'
    }
    $result.pdf_sha256 = Get-Sha256Hex ($stem + '.pdf')
    $result.dwg_sha256 = Get-Sha256Hex ($stem + '.dwg')
    $result.status = 'passed'
    $exitCode = 0
} catch {
    $result.error = $_.Exception.ToString()
    $result.error_record = $_ | Out-String
    [Console]::Error.WriteLine($result.error)
    [Console]::Error.WriteLine($result.error_record)
} finally {
    $json = $result | ConvertTo-Json -Depth 10
    [IO.File]::WriteAllText((Join-Path $out 'readback.json'),$json + [Environment]::NewLine,$utf8)
    $log.WriteLine($json)
    $log.Dispose()
}
exit $exitCode
