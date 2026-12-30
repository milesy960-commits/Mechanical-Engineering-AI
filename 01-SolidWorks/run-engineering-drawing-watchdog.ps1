[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$WorkerScript,
    [Parameter(Mandatory)][string]$OutputDirectory,
    [int]$InactivityTimeoutSeconds = 300,
    [int]$TotalTimeoutSeconds = 1800,
    [string[]]$WorkerArguments
)
$ErrorActionPreference = 'Stop'
. (Join-Path $PSScriptRoot 'drawing-process.ps1')
$worker = (Resolve-Path -LiteralPath $WorkerScript).Path
$out = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($OutputDirectory)
$args = @('-NoProfile','-NonInteractive','-File',$worker) + $WorkerArguments
$quoted = ($args | ForEach-Object { '"' + ([string]$_).Replace('"','\"') + '"' }) -join ' '
$parent = Split-Path -Parent $out
if (-not (Test-Path -LiteralPath $parent)) { New-Item -ItemType Directory -Path $parent | Out-Null }
$tag = [IO.Path]::GetFileName($out)
if (Test-Path -LiteralPath $out) { throw "Choose a new output directory: $out" }
if (Test-Path -LiteralPath (Join-Path $parent ($tag + '-solidworks-process.log'))) { $tag += '-' + [guid]::NewGuid().ToString('N') }
$processLog = Join-Path $parent ($tag + '-solidworks-process.log')
Assert-DrawingSolidWorksAbsent -LogPath $processLog
$seen = @{}
function Update-DrawingProcessLog {
    foreach ($item in Get-DrawingSolidWorksSnapshot) {
        if (-not $seen.ContainsKey($item.Identity)) {
            $seen[$item.Identity] = $item
            Write-DrawingProcessLog $processLog "运行中首次观察到 $($item.Description)"
        }
    }
}
$stdout = Join-Path $parent ($tag + '-watchdog-worker.stdout.log')
$stderr = Join-Path $parent ($tag + '-watchdog-worker.stderr.log')
$proc = Start-Process -FilePath 'powershell.exe' -ArgumentList $quoted -RedirectStandardOutput $stdout -RedirectStandardError $stderr -PassThru -WindowStyle Hidden
$procHandle = $proc.Handle
$startedAt = Get-Date
$totalDeadline = $startedAt.AddSeconds($TotalTimeoutSeconds)
$lastActivityAt = $startedAt
$lastSnapshot = @{}
$last = '<no SolidWorks call has written a log entry>'
[Console]::WriteLine("WATCHDOG START $($startedAt.ToString('o')); inactivity limit $InactivityTimeoutSeconds seconds; total limit $TotalTimeoutSeconds seconds")
try {
    while (-not $proc.HasExited) {
        Update-DrawingProcessLog
        $logs = @(Get-ChildItem -LiteralPath $out -Recurse -Filter '*.log' -File -ErrorAction SilentlyContinue)
        $changed = $false
        foreach ($log in $logs) {
            $line = Get-Content -LiteralPath $log.FullName -Tail 1 -ErrorAction SilentlyContinue
            if ($line) { $last = "$( $log.FullName ): $line" }
            $stamp = $log.FullName + '|' + $log.Length + '|' + $log.LastWriteTimeUtc.Ticks
            if (-not $lastSnapshot.ContainsKey($log.FullName) -or $lastSnapshot[$log.FullName] -ne $stamp) {
                $lastSnapshot[$log.FullName] = $stamp
                $changed = $true
            }
        }
        $now = Get-Date
        if ($changed) { $lastActivityAt = $now }
        if ($now -ge $totalDeadline) {
            $message = "WATCHDOG TOTAL TIMEOUT at $($now.ToString('o')); started $($startedAt.ToString('o')); last log activity $($lastActivityAt.ToString('o')); last logged call: $last"
            [Console]::Error.WriteLine($message)
            throw $message
        }
        if (($now - $lastActivityAt).TotalSeconds -ge $InactivityTimeoutSeconds) {
            $message = "WATCHDOG INACTIVITY TIMEOUT at $($now.ToString('o')); started $($startedAt.ToString('o')); last log activity $($lastActivityAt.ToString('o')); last logged call: $last"
            [Console]::Error.WriteLine($message)
            throw $message
        }
        Start-Sleep -Seconds 2
        $proc.Refresh()
    }
    try { $proc.Refresh(); $exitCode = $proc.ExitCode } catch { throw "Cannot read watchdog worker exit code (handle $procHandle): $($_.Exception.Message)" }
    if ($null -eq $exitCode) { throw "Watchdog worker exit code is unavailable (handle $procHandle)." }
    if ($exitCode -ne 0) { throw "Drawing worker failed with exit code $exitCode. Last logged call: $last" }
} finally {
    # Never kill a process tree or issue commands to an observed SLDWORKS.
    # The direct PowerShell worker is the only process handle we own here.
    if (-not $proc.HasExited) {
        $proc.Kill()
        [void]$proc.WaitForExit(5000)
    }
    $running = @(Get-DrawingSolidWorksSnapshot)
    $ownedLog = Join-Path $out 'solidworks-preflight.log'
    if (Test-Path -LiteralPath $ownedLog) {
        foreach ($line in Get-Content -LiteralPath $ownedLog -Encoding UTF8) {
            if ($line -match ' 本次启动 PID=') { Write-DrawingProcessLog $processLog "COM $line" }
        }
    }
    foreach ($item in $seen.Values) {
        if ($running.Identity -cnotcontains $item.Identity) {
            Write-DrawingProcessLog $processLog "已退出 $($item.Description)"
        }
    }
    foreach ($item in $running) { Write-DrawingProcessLog $processLog "仍在运行 $($item.Description)" }
    if (Test-Path -LiteralPath $out -PathType Container) {
        foreach ($file in $processLog,$stdout,$stderr) {
            $name = [IO.Path]::GetFileName($file).Substring($tag.Length + 1)
            [IO.File]::Copy($file,(Join-Path $out $name))
        }
    }
}
if ($running.Count) { throw 'SLDWORKS.exe is still running. No further worker will be started.' }
