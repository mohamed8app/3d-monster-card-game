param(
    [int]$CheckIntervalSeconds = 15,
    [switch]$RunOnce
)

# ==============================================================================
# Arena Lab V2 — Silent Background PC #2 Auto-Reconnector (Drive Y:)
# Automatically recovers stale/Unavailable Y: mappings whenever Main PC or PC #2
# reboots, wakes from sleep, or receives a new DHCP IP address on the LAN.
# ==============================================================================

$ErrorActionPreference = "SilentlyContinue"
$BaseDir = Split-Path -Parent $PSScriptRoot
$LogsDir = Join-Path $BaseDir "logs"
New-Item -ItemType Directory -Path $LogsDir -Force | Out-Null
$LogFile = Join-Path $LogsDir "pc2_auto_reconnect.log"
$ConnectScript = Join-Path $PSScriptRoot "connect_main_to_pc2.ps1"

function Write-WatchLog([string]$Msg) {
    try {
        $ts = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
        Add-Content -Path $LogFile -Value "[$ts] $Msg" -Encoding UTF8
        # Keep log compact (trim if > 200 KB)
        $fi = Get-Item -LiteralPath $LogFile -ErrorAction SilentlyContinue
        if ($fi -and $fi.Length -gt 204800) {
            $tail = Get-Content -LiteralPath $LogFile -Tail 200
            Set-Content -Path $LogFile -Value $tail -Encoding UTF8
        }
    } catch {}
}

# Single-instance guard (skip mutex only for explicit -RunOnce calls)
$mutex = $null
if (-not $RunOnce) {
    $createdNew = $false
    $mutex = New-Object System.Threading.Mutex($true, "Global\ArenaLabV2_PC2_AutoReconnect_Y", [ref]$createdNew)
    if (-not $createdNew) {
        exit 0
    }
}

Write-WatchLog "Watchdog started (interval=${CheckIntervalSeconds}s, RunOnce=$RunOnce)."

$lastState = ""

function Ensure-Pc2Connected {
    # Fast healthy path (<1ms): Y:\engine is live and NOT looping back to local PC
    if (Test-Path "Y:\engine") {
        if ($script:lastState -ne "OK") {
            Write-WatchLog "Drive Y: is online and reachable (Y:\engine)."
            $script:lastState = "OK"
        }
        return $true
    }

    # Y: is missing or stuck as Unavailable -> invoke connect_main_to_pc2.ps1 silently
    if ($script:lastState -ne "RECONNECTING") {
        Write-WatchLog "Drive Y: unavailable or disconnected — probing LAN for PC #2..."
        $script:lastState = "RECONNECTING"
    }

    try {
        & $ConnectScript -Silent -BaseDir $BaseDir
        $ok = ($LASTEXITCODE -eq 0) -and (Test-Path "Y:\engine")
        if ($ok) {
            $ipTxt = ""
            $hiFile = Join-Path $LogsDir "pc2_host_info.json"
            if (Test-Path $hiFile) {
                try { $ipTxt = " (" + (Get-Content $hiFile -Raw | ConvertFrom-Json).ip + ")" } catch {}
            }
            Write-WatchLog "Reconnected Drive Y: successfully$ipTxt!"
            $script:lastState = "OK"
            return $true
        }
    } catch {
        Write-WatchLog "Reconnect attempt exception: $($_.Exception.Message)"
    }

    if ($script:lastState -ne "OFFLINE") {
        Write-WatchLog "PC #2 currently offline or unreachable; will retry automatically every ${CheckIntervalSeconds}s."
        $script:lastState = "OFFLINE"
    }
    return $false
}

try {
    if ($RunOnce) {
        $ok = Ensure-Pc2Connected
        exit $(if ($ok) { 0 } else { 1 })
    }

    while ($true) {
        [void](Ensure-Pc2Connected)
        Start-Sleep -Seconds $CheckIntervalSeconds
    }
} finally {
    if ($mutex -ne $null) {
        try { $mutex.ReleaseMutex() } catch {}
        try { $mutex.Dispose() } catch {}
    }
}
