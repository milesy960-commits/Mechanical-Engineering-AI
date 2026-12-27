[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$CoreConsole,
    [Parameter(Mandatory)][string]$Dwg,
    [Parameter(Mandatory)][string]$Media,
    [ValidatePattern('^-[a-z0-9-]+$')][string]$Suffix = '-gb',
    [ValidateRange(1,2000)][int]$PaperWidthMm = 420,
    [ValidateRange(1,2000)][int]$PaperHeightMm = 297
)
$ErrorActionPreference = 'Stop'
$source = (Resolve-Path -LiteralPath $Dwg).Path
$stem = [IO.Path]::Combine((Split-Path -Parent $source), [IO.Path]::GetFileNameWithoutExtension($source))
$normalized = $stem + $Suffix + '.dwg'
$pdf = $stem + $Suffix + '-core.pdf'
$log = $stem + $Suffix + '-core.log'
$audit = $stem + $Suffix + '-audit.log'
foreach ($path in $normalized,$pdf,$log,$audit) {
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
$auditCommands = @($commands) + @('(d002-snapshot)')
$commands += @(
    '(setvar "FILEDIA" 0)',
    '(setvar "CMDDIA" 0)',
    '(setvar "BACKGROUNDPLOT" 0)',
    '(d002-snapshot)',
    '(d002-fonts)',
    '(d002-title-layout)',
    '(d002-dimweights)',
    '(d002-lineweights)',
    '(d002-inspect)',
    '(command "_QSAVE")',
    ('(command "_-PLOT" "_Yes" "" "DWG To PDF.pc3" ' + (Get-LispString $Media) +
    ' "_Millimeters" "_Landscape" "_No" "_Window" ''(0 0) ''(' + $PaperWidthMm + ' ' + $PaperHeightMm + ') "1=1" "_Center" "_Yes" "monochrome.ctb" "_Yes" "_As" ' +
    (Get-LispString $pdf) + ' "_No" "_Yes")'),
    '(princ "\nD002_PLOT_END\n")'
)
[IO.File]::WriteAllLines($script, [string[]]$commands, [Text.Encoding]::ASCII)
$sourceHash = (Get-FileHash -LiteralPath $source).Hash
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
    $checks -notmatch 'outline50=[1-9]\d* center25=[1-9]\d* dims25=[1-9]\d*' -or $fonts.Count -eq 0 -or
    ($summary | Where-Object { $_ -like 'D002_DIMSTYLE*' -and $_ -notmatch ' 25 25$' }) -or
    ($fonts | Where-Object { $_ -notmatch ' gbenor\.shx gbcbig\.shx$' })) {
    throw "Core Console checks failed. See $log"
}

# Read the saved DWG in a fresh Core Console process. Any change to a text
# entity's content, dimension metadata, or dimension-block text anchor fails.
$auditScript = Join-Path $env:TEMP ('d002-audit-' + [guid]::NewGuid() + '.scr')
[IO.File]::WriteAllLines($auditScript, [string[]]$auditCommands, [Text.Encoding]::ASCII)
$reopened = Start-Process -FilePath $CoreConsole -ArgumentList ('/i "'+$normalized+'" /s "'+$auditScript+'"') -WindowStyle Hidden -Wait -PassThru -RedirectStandardOutput $audit
$savedLines = [Text.Encoding]::Unicode.GetString([IO.File]::ReadAllBytes($audit)) -split '\r?\n'
$before = @($lines | Where-Object { $_ -match '^D002_AUDIT_' } | Sort-Object)
$after = @($savedLines | Where-Object { $_ -match '^D002_AUDIT_' } | Sort-Object)
$textCount = @($before | Where-Object { $_ -like 'D002_AUDIT_TEXT *' }).Count
$dimCount = @($before | Where-Object { $_ -like 'D002_AUDIT_DIM *' }).Count
$dimTextCount = @($before | Where-Object { $_ -like 'D002_AUDIT_DIMTEXT *' }).Count
$title = @($lines | Where-Object { $_ -match '^D002_TITLE (page|label)$' })
$difference = @(Compare-Object -ReferenceObject $before -DifferenceObject $after -CaseSensitive)
if ($reopened.ExitCode -ne 0 -or $textCount -lt 1 -or $dimCount -lt 1 -or $dimTextCount -lt $dimCount -or
    $checks -notmatch (" dims25=" + $dimCount + "$") -or
    $title.Count -ne 4 -or ($savedLines | Where-Object { $_ -match '^D002_ALERT ' }) -or
    $difference.Count -or (Get-FileHash -LiteralPath $source).Hash -ne $sourceHash) {
    $difference | Write-Output
    throw "DWG text or dimension placement audit failed. See $log and $audit"
}
"DWG audit PASS: $textCount text entities, $dimCount dimension entities, $dimTextCount displayed text anchors."
