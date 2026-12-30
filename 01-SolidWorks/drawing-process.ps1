# Shared by the watchdog, the one-click worker and standalone stage runners.
# Only the worker that created the COM object receives the ExitOwned capability.
function Write-DrawingProcessLog([string]$LogPath, [string]$Message) {
    $line = (Get-Date).ToString('o') + ' ' + $Message
    [Console]::WriteLine($line)
    [IO.File]::AppendAllText($LogPath, $line + [Environment]::NewLine, [Text.UTF8Encoding]::new($true))
}

function Get-DrawingSolidWorksSnapshot {
    # Enumerate explicitly: a query error must not be treated as an empty list.
    foreach ($item in [Diagnostics.Process]::GetProcessesByName('SLDWORKS')) {
        try {
            $started = $item.StartTime
            if ($null -eq $started) { throw "Cannot read SLDWORKS StartTime for PID=$($item.Id)" }
            [pscustomobject]@{
                Id = $item.Id
                StartTime = $started
                Identity = "$($item.Id):$($started.ToUniversalTime().Ticks)"
                Description = "PID=$($item.Id) StartTime=$($started.ToString('o'))"
            }
        } finally { $item.Dispose() }
    }
}

function Assert-DrawingSolidWorksAbsent([Parameter(Mandatory)][string]$LogPath) {
    $existing = @(Get-DrawingSolidWorksSnapshot)
    foreach ($item in $existing) {
        Write-DrawingProcessLog $LogPath "运行前已存在 $($item.Description)"
    }
    if ($existing.Count) { throw 'Existing SLDWORKS.exe detected. Aborting without attaching or closing it.' }
    Write-DrawingProcessLog $LogPath '运行前已存在 0'
}

function Initialize-DrawingSolidWorksInterop {
    if ('DrawingSolidWorksSession' -as [type]) { return }
    $id = (Get-Item 'Registry::HKEY_CLASSES_ROOT\SldWorks.Application.31\CLSID').GetValue('')
    $exe = (Get-Item "Registry::HKEY_CLASSES_ROOT\CLSID\$id\LocalServer32").GetValue('').Trim('"')
    $dll = Join-Path (Split-Path $exe) 'SolidWorks.Interop.sldworks.dll'
    [void][Reflection.Assembly]::LoadFrom($dll)
    Add-Type -Path (Join-Path $PSScriptRoot 'DrawingSolidWorksSession.cs') -ReferencedAssemblies @($dll,'System.dll')
}

function Start-DrawingSolidWorks([Parameter(Mandatory)][string]$LogPath) {
    Assert-DrawingSolidWorksAbsent -LogPath $LogPath
    if ($env:DRAWING_SW_IDENTITY) { throw 'A stage cannot start another SolidWorks session.' }
    Initialize-DrawingSolidWorksInterop
    try {
        $session = [DrawingSolidWorksSession]::Launch()
    } catch {
        foreach ($item in Get-DrawingSolidWorksSnapshot) {
            Write-DrawingProcessLog $LogPath "启动未确认，仍在运行 $($item.Description)"
        }
        throw
    }
    $env:DRAWING_SW_TICKET = $session.Ticket
    $env:DRAWING_SW_IDENTITY = $session.Identity
    Write-DrawingProcessLog $LogPath "本次启动 PID=$($session.Id) StartTime=$($session.StartTime.ToString('o'))"
    return $session
}

function Connect-DrawingSolidWorks([Parameter(Mandatory)][string]$LogPath) {
    if (-not $env:DRAWING_SW_IDENTITY) { throw 'Missing SolidWorks worker identity.' }
    Initialize-DrawingSolidWorksInterop
    [DrawingSolidWorksSession]::Attach($env:DRAWING_SW_IDENTITY,$env:DRAWING_SW_TICKET)
    Write-DrawingProcessLog $LogPath "子阶段 COM 连接 PID:StartTimeUtcTicks=$env:DRAWING_SW_IDENTITY"
}

function Stop-DrawingSolidWorks([Parameter(Mandatory)]$Session, [Parameter(Mandatory)][string]$LogPath) {
    $description = "PID=$($Session.Id) StartTime=$($Session.StartTime.ToString('o'))"
    try {
        if ($Session.Identity -cne $env:DRAWING_SW_IDENTITY) { throw 'Worker session identity changed.' }
        $Session.ExitOwned()
        # Release outstanding RCWs before waiting for the local COM server.
        [GC]::Collect()
        [GC]::WaitForPendingFinalizers()
        [GC]::Collect()
        [GC]::WaitForPendingFinalizers()
        Write-DrawingProcessLog $LogPath "已调用 ExitApp $description"
    } catch {
        Write-DrawingProcessLog $LogPath "未确认 ExitApp $description $($_.Exception.Message)"
        throw
    } finally {
        $env:DRAWING_SW_IDENTITY = $null
        $env:DRAWING_SW_TICKET = $null
        $deadline = [DateTime]::UtcNow.AddSeconds(30)
        do {
            $alive = @(Get-DrawingSolidWorksSnapshot | Where-Object Identity -CEQ $Session.Identity)
            if (-not $alive.Count) { break }
            Start-Sleep -Milliseconds 250
        } while ([DateTime]::UtcNow -lt $deadline)
        if ($alive.Count) {
            Write-DrawingProcessLog $LogPath "仍在运行 $description"
        } else {
            Write-DrawingProcessLog $LogPath "已退出 $description"
        }
    }
    if ($alive.Count) { throw "SolidWorks did not exit: $description" }
}
