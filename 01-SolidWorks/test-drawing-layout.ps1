[CmdletBinding()]
param(
    [string]$RejectedDrawing,
    [string]$OutputDirectory
)
$ErrorActionPreference = 'Stop'
$dir = Join-Path $PSScriptRoot 'drawing-stages'
$id = (Get-Item 'Registry::HKEY_CLASSES_ROOT\SldWorks.Application.31\CLSID').GetValue('')
$exe = (Get-Item "Registry::HKEY_CLASSES_ROOT\CLSID\$id\LocalServer32").GetValue('').Trim('"')
$dlls = @('sldworks','swconst' | ForEach-Object {
    $dll = Join-Path (Split-Path $exe) "SolidWorks.Interop.$_.dll"
    [void][Reflection.Assembly]::LoadFrom($dll)
    $dll
})
Add-Type -Path (Join-Path $dir 'DrawingLayout.cs') -ReferencedAssemblies ($dlls + 'System.dll')
# The same rectangle predicate used by the COM export stage. Arguments are mm.
function Assert-Envelope([string]$Case, [string]$Expected, [double]$X0, [double]$Y0, [double]$X1, [double]$Y1) {
    $actual = [DrawingLayout]::CheckBox(.594,.420,$X0/1000,$Y0/1000,$X1/1000,$Y1/1000)
    if ($actual -cne $Expected) { throw "$Case expected $Expected got $actual" }
    "$Case [$X0,$Y0,$X1,$Y1] $actual"
}
Assert-Envelope inside OK 25 10 403 400
Assert-Envelope left OUTSIDE_FRAME 24.99 100 26 120
Assert-Envelope top OUTSIDE_FRAME 35 390 75 410.01
Assert-Envelope bottom OUTSIDE_FRAME 65 9.99 90 18
Assert-Envelope right OUTSIDE_FRAME 550 100 584.01 180
Assert-Envelope titleCorner TITLE_BLOCK 390 65 405 90
Assert-Envelope titleInside TITLE_BLOCK 510 30 540 35
Assert-Envelope titleAbove OK 405 66 500 100
Assert-Envelope spansTitle TITLE_BLOCK 390 10 584 90
Assert-Envelope both OUTSIDE_FRAME+TITLE_BLOCK 415 55 605 83
Assert-Envelope empty INVALID_BOX 105 64 105 66
if ($RejectedDrawing) {
    if (!$OutputDirectory -or (Test-Path -LiteralPath $OutputDirectory)) { throw 'Choose a new output directory.' }
    $source = (Resolve-Path -LiteralPath $RejectedDrawing).Path
    $hash = (Get-FileHash -LiteralPath $source).Hash
    & powershell.exe -NoProfile -NonInteractive -STA -File (Join-Path $dir 'run-stage.ps1') -Source $source -OutputDirectory $OutputDirectory -Stage ExportFinalProbe
    $code = $LASTEXITCODE
    $log = Get-Content -LiteralPath (Join-Path $OutputDirectory 'run.log') -Raw -Encoding utf8
    $exports = @(Get-ChildItem -LiteralPath $OutputDirectory -File | Where-Object Extension -in '.pdf','.dwg')
    if ($code -eq 0 -or $log -notmatch 'LAYOUT OUTSIDE_FRAME[^ ]* VIEW ' -or
        $log -notmatch 'Drawing layout rejected before export' -or $log -match 'BEFORE SaveAs' -or
        $exports.Count -ne 0 -or (Get-FileHash -LiteralPath $source).Hash -ne $hash) {
        throw 'Did not reject an out-of-frame view before export, or source was modified.'
    }
    "source_sha256=$hash exit=$code pdf_dwg_count=$($exports.Count)" |
        Tee-Object -FilePath (Join-Path $OutputDirectory 'result.txt')
}
