[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$root = Join-Path ([IO.Path]::GetTempPath()) ('watchdog-test-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $root | Out-Null
try {
    $ok = Join-Path $root 'ok.ps1'; $bad = Join-Path $root 'bad.ps1'
    Set-Content $ok "exit 0" -Encoding UTF8
    Set-Content $bad "exit 1" -Encoding UTF8
    foreach($case in @(@{Script=$bad; Name='bad'; Expected=$false},@{Script=$ok; Name='ok'; Expected=$true})) {
        $out = Join-Path $root $case.Name
        $watch = Join-Path $PSScriptRoot 'run-engineering-drawing-watchdog.ps1'
        $argLine = '-NoProfile -File "' + $watch + '" -WorkerScript "' + $case.Script + '" -OutputDirectory "' + $out + '" -InactivityTimeoutSeconds 5 -TotalTimeoutSeconds 30'
        $p = Start-Process -FilePath 'powershell.exe' -ArgumentList $argLine -RedirectStandardOutput ($out + '.out') -RedirectStandardError ($out + '.err') -Wait -PassThru -WindowStyle Hidden
        $passed = ($p.ExitCode -eq 0)
        if ($passed -ne $case.Expected) { throw "Watchdog $($case.Name) case mismatch. Output: $((Get-Content ($out + '.err') -Raw -ErrorAction SilentlyContinue))" }
    }
    'watchdog reverse tests passed'
} finally { Remove-Item -LiteralPath $root -Recurse -Force -ErrorAction SilentlyContinue }
