[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$CoreConsole,
    [Parameter(Mandatory)][string]$Dwg,
    [Parameter(Mandatory)][string]$Media,
    [ValidatePattern('^-[a-z0-9-]+$')][string]$Suffix = '-gb'
)
$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath $Dwg).Path
$stem = [IO.Path]::Combine((Split-Path -Parent $source), [IO.Path]::GetFileNameWithoutExtension($source))
$normalized = $stem + $Suffix + '.dwg'
$pdf = $stem + $Suffix + '-core.pdf'
$log = $stem + $Suffix + '-core.log'
foreach ($path in $normalized,$pdf,$log) {
    if (Test-Path -LiteralPath $path) { throw "Refusing to overwrite $path" }
}
if ($Media -match '["\r\n]') { throw 'Invalid media name' }
# AutoLISP file paths can contain Unicode. Encode non-ASCII using chr so SCR remains ASCII.
function Get-LispString([string]$Value) {
    $parts = foreach ($character in $Value.Replace('\','/').ToCharArray()) {
        if ([int]$character -gt 127 -or $character -eq '"') { "(chr $([int]$character))" }
        else { '"' + $character + '"' }
    }
    '(strcat ' + ($parts -join ' ') + ')'
}
$script = Join-Path $env:TEMP ('d002-plot-' + [guid]::NewGuid() + '.scr')
$definitions = Get-Content -Raw -Encoding ASCII -LiteralPath (Join-Path $PSScriptRoot 'normalize-shaft-dwg.lsp')
$commands = foreach ($definition in ($definitions -split '(?m)(?=^\(defun|^\(princ)')) {
    if ($definition.Trim()) { $definition.Trim() -replace '\r?\n',' ' }
}
$commands += @(
    '(setvar "FILEDIA" 0)',
    '(setvar "CMDDIA" 0)',
    '(setvar "BACKGROUNDPLOT" 0)',
    '(d002-fonts)',
    '(d002-dimweights)',
    '(d002-lineweights)',
    '(d002-inspect)',
    '(command "_REGEN")',
    '(command "_QSAVE")',
    ('(command "_-PLOT" "_Yes" "" "DWG To PDF.pc3" ' + (Get-LispString $Media) +
    ' "_Millimeters" "_Landscape" "_No" "_Window" ''(0 0) ''(420 297) "1=1" "_Center" "_Yes" "monochrome.ctb" "_Yes" "_As" ' +
    (Get-LispString $pdf) + ' "_No" "_Yes")'),
    '(princ "\nD002_PLOT_END\n")'
)
[IO.File]::WriteAllLines($script, [string[]]$commands, [Text.Encoding]::ASCII)
Copy-Item -LiteralPath $source -Destination $normalized
$stderr = $log + '.stderr'
$process = Start-Process -FilePath $CoreConsole -ArgumentList ('/i "'+$normalized+'" /s "'+$script+'"') -WindowStyle Hidden -Wait -PassThru -RedirectStandardOutput $log -RedirectStandardError $stderr
$content = [Text.Encoding]::Unicode.GetString([IO.File]::ReadAllBytes($log))
$lines = $content -split '\r?\n'
$summary = @($lines | Where-Object { $_ -match '^D002_(FONT|DIMSTYLE|DWG_CHECK|PLOT_END)' })
$summary | Write-Output
$checks = $summary | Where-Object { $_ -like 'D002_DWG_CHECK*' }
$fonts = @($summary | Where-Object { $_ -like 'D002_FONT*' })
if ($process.ExitCode -ne 0 -or -not (Test-Path -LiteralPath $pdf -PathType Leaf) -or
    $checks -notmatch 'outline50=[1-9]\d* center25=1 dims25=10' -or $fonts.Count -eq 0 -or
    ($summary | Where-Object { $_ -like 'D002_DIMSTYLE*' -and $_ -notmatch ' 25 25$' }) -or
    ($fonts | Where-Object { $_ -notmatch ' gbenor\.shx gbcbig\.shx$' })) {
    throw "Core Console checks failed. See $log"
}
