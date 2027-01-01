[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$PartDirectory,
    [switch]$ValidateOnly
)
$ErrorActionPreference = 'Stop'
if (!$ValidateOnly) { throw '未实现：当前仅支持 -ValidateOnly' }
$folder = (Resolve-Path -LiteralPath $PartDirectory).Path
& python -X utf8 -B (Join-Path $PSScriptRoot 'part-schema/validate_part.py') $folder
exit $LASTEXITCODE
