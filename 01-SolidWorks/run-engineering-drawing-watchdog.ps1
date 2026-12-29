[CmdletBinding()]
param(
    [Parameter(Mandatory)][string]$WorkerScript,
    [Parameter(Mandatory)][string]$OutputDirectory,
    [int]$InactivityTimeoutSeconds = 300,
    [int]$TotalTimeoutSeconds = 1800,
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
$procHandle = $proc.Handle
$startedAt = Get-Date
$totalDeadline = $startedAt.AddSeconds($TotalTimeoutSeconds)
$lastActivityAt = $startedAt
$lastSnapshot = @{}
$last = '<no SolidWorks call has written a log entry>'
$solidWorksPids = [Collections.Generic.HashSet[int]]::new()
$initialSolidWorksPids = [Collections.Generic.HashSet[int]]::new()
foreach ($existing in @(Get-Process -Name 'SLDWORKS' -ErrorAction SilentlyContinue)) { [void]$initialSolidWorksPids.Add($existing.Id) }
$processLog = Join-Path $parent ($tag + '-solidworks-process.log')
[IO.File]::WriteAllText($processLog, "WATCHDOG PROCESS MONITOR $($startedAt.ToString('o'))`r`n")
[Console]::WriteLine("WATCHDOG START $($startedAt.ToString('o')); inactivity limit $InactivityTimeoutSeconds seconds; total limit $TotalTimeoutSeconds seconds")
try {
    while (-not $proc.HasExited) {
        foreach ($sw in @(Get-Process -Name 'SLDWORKS' -ErrorAction SilentlyContinue)) {
            if ($solidWorksPids.Add($sw.Id)) {
                $line = "SOLIDWORKS PID START $($sw.Id) at $((Get-Date).ToString('o'))"
                Add-Content -LiteralPath $processLog -Value $line
                [Console]::WriteLine($line)
            }
        }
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
            try { & taskkill.exe /PID $proc.Id /T /F 2>$null | Out-Null } catch { }
            throw $message
        }
        if (($now - $lastActivityAt).TotalSeconds -ge $InactivityTimeoutSeconds) {
            $message = "WATCHDOG INACTIVITY TIMEOUT at $($now.ToString('o')); started $($startedAt.ToString('o')); last log activity $($lastActivityAt.ToString('o')); last logged call: $last"
            [Console]::Error.WriteLine($message)
            try { & taskkill.exe /PID $proc.Id /T /F 2>$null | Out-Null } catch { }
            throw $message
        }
        Start-Sleep -Seconds 2
        $proc.Refresh()
    }
    try { $proc.Refresh(); $exitCode = $proc.ExitCode } catch { throw "Cannot read watchdog worker exit code (handle $procHandle): $($_.Exception.Message)" }
    if ($null -eq $exitCode) { throw "Watchdog worker exit code is unavailable (handle $procHandle)." }
    if ($exitCode -ne 0) { throw "Drawing worker failed with exit code $exitCode. Last logged call: $last" }
} finally {
    if (-not $proc.HasExited) { try { & taskkill.exe /PID $proc.Id /T /F 2>$null | Out-Null } catch { } }
    foreach ($solidWorksPid in $solidWorksPids) {
        if (-not $initialSolidWorksPids.Contains($solidWorksPid) -and (Get-Process -Id $solidWorksPid -ErrorAction SilentlyContinue)) {
            Add-Content -LiteralPath $processLog -Value "SOLIDWORKS PID STILL RUNNING $solidWorksPid at $((Get-Date).ToString('o'))"
        } else {
            $line = "SOLIDWORKS PID EXIT $solidWorksPid at $((Get-Date).ToString('o'))"
            Add-Content -LiteralPath $processLog -Value $line
            [Console]::WriteLine($line)
        }
    }
}
