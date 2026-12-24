param(
    [Parameter(Mandatory = $true)]
    [string]$ExePath,
    [int]$StartupWaitSec = 6,
    [int]$ShutdownWaitSec = 8
)

$ErrorActionPreference = "Stop"

if (-not (Test-Path -Path $ExePath -PathType Leaf)) {
    throw "Smoke test failed: executable not found: $ExePath"
}

$resolvedExe = (Resolve-Path -Path $ExePath).Path
Write-Host "[smoke] launch $resolvedExe"

$proc = Start-Process -FilePath $resolvedExe -PassThru
if (-not $proc) {
    throw "Smoke test failed: process was not created."
}

try {
    Start-Sleep -Seconds ([Math]::Max(1, $StartupWaitSec))
    $proc.Refresh()
    if ($proc.HasExited) {
        throw "Smoke test failed: process exited too early with code $($proc.ExitCode)."
    }
    if ($proc.MainWindowTitle -notlike 'EndoHelper - *') {
        throw "Smoke test failed: application window not found. Title: $($proc.MainWindowTitle)"
    }

    Write-Host "[smoke] main window found pid=$($proc.Id)"
    if (-not $proc.CloseMainWindow() -or -not $proc.WaitForExit([Math]::Max(1, $ShutdownWaitSec) * 1000)) {
        throw 'Smoke test failed: application did not shut down normally.'
    }
    if ($proc.ExitCode -ne 0) {
        throw "Smoke test failed: application closed with code $($proc.ExitCode)."
    }
} finally {
    if (-not $proc.HasExited) {
        Stop-Process -Id $proc.Id -Force
    }
}

Write-Host "[smoke] ok"
