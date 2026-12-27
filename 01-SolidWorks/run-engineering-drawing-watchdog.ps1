[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$WorkerScript,
    [Parameter(Mandatory)][string]$OutputDirectory,
    [int]$TimeoutSeconds = 300,
    [string[]]$WorkerArguments
)
$ErrorActionPreference = 'Stop'
$worker = (Resolve-Path -LiteralPath $WorkerScript).Path
$out = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
$args = @('-NoProfile','-NonInteractive','-File',$worker) + $WorkerArguments
$quoted = ($args | ForEach-Object { '"' + ([string]$_).Replace('"','\"') + '"' }) -join ' '
$parent = Split-Path -Parent $out
if (-not (Test-Path -LiteralPath $parent)) { New-Item -ItemType Directory -Path $parent | Out-Null }
$tag = [IO.Path]::GetFileName($out)
$stdout = Join-Path $parent ($tag + '-watchdog-worker.stdout.log')
$stderr = Join-Path $parent ($tag + '-watchdog-worker.stderr.log')
$proc = Start-Process -FilePath 'powershell.exe' -ArgumentList $quoted -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru -WindowStyle Hidden
$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
$last = '<no SolidWorks call has written a log entry>'
try {
    while (-not $proc.HasExited -and (Get-Date) -lt $deadline) {
        $logs = @(Get-ChildItem -LiteralPath $out -Recurse -Filter '*.log' -File -ErrorAction SilentlyContinue)
        foreach ($log in $logs) {
            $line = Get-Content -LiteralPath $log.FullName -Tail 1 -ErrorAction SilentlyContinue
            if ($line) { $last = "$( $log.FullName ): $line" }
        }
        Start-Sleep -Seconds 2
        $proc.Refresh()
    }
    if (-not $proc.HasExited) {
        $message = "WATCHDOG TIMEOUT after $TimeoutSeconds seconds. Last logged call: $last"
        [Console]::Error.WriteLine($message)
        try { Stop-Process -Id $proc.Id -ErrorAction SilentlyContinue } catch { }
        throw $message
    }
    if ($proc.ExitCode -ne 0) { throw "Drawing worker failed with exit code $($proc.ExitCode). Last logged call: $last" }
} finally {
    if (-not $proc.HasExited) { try { Stop-Process -Id $proc.Id -ErrorAction SilentlyContinue } catch { } }
}
