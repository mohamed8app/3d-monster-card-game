param(
    [string]$SourceRoot = "D:\deck game",
    [string]$DestRoot = ""
)

[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

# Auto-select PC #2 over LAN ONLY (never writes a backup copy to this PC!)
if ([string]::IsNullOrWhiteSpace($DestRoot)) {
    if (Test-Path -LiteralPath "\\192.168.1.6\DeckGame_Local_Backup") {
        $DestRoot = "\\192.168.1.6\DeckGame_Local_Backup"
    } elseif (Test-Path -LiteralPath "Y:\") {
        $DestRoot = "Y:\_DeckGame_Local_Backup"
    } elseif (Test-Path -LiteralPath "\\192.168.1.6\Arena_Lab_V2") {
        $DestRoot = "\\192.168.1.6\Arena_Lab_V2\_DeckGame_Local_Backup"
    } else {
        Write-Host "[ERROR] PC #2 (192.168.1.6 / Y:\) is not connected!" -ForegroundColor Red
        Write-Host "Run Arena_Lab_V2\LAN_Setup\Reconnect_PC2_Now.bat first, then retry." -ForegroundColor Yellow
        exit 1
    }
}

Write-Host "======================================================================"
Write-Host "  Deck of Veils - Incremental LAN Backup to PC #2 (Non-GitHub Assets)"
Write-Host "======================================================================"
Write-Host "Source (This PC): $SourceRoot"
Write-Host "Target (PC #2):   $DestRoot"
Write-Host "Mode:             Incremental (copies ONLY new or modified files)"
Write-Host ""

if (-not (Test-Path -LiteralPath $DestRoot)) {
    New-Item -ItemType Directory -Path $DestRoot -Force | Out-Null
}

Write-Host "[1/4] Refreshing RED icons on non-GitHub folders..."
& (Join-Path $SourceRoot "Tools\mark_local_folders_red.ps1") -ProjectRoot $SourceRoot
Write-Host ""

function Sync-ToPC2 {
    param([string]$Src, [string]$Dst, [string[]]$ExcludeDirs = @())
    if (-not (Test-Path -LiteralPath $Src)) {
        Write-Host "  [SKIP] Not found: $Src"
        return
    }
    # /XO = skip older/unchanged files | /FFT = SMB/LAN timestamp tolerance | /MT:8 = fast multi-threaded copy
    $args = @($Src, $Dst, "/E", "/MT:8", "/R:2", "/W:2", "/XO", "/FFT", "/XF", "desktop.ini", "/NFL", "/NDL", "/NJH", "/NP")
    if ($ExcludeDirs.Count -gt 0) {
        $args += "/XD"
        $args += $ExcludeDirs
    }
    & robocopy @args | Out-Host
    if ($LASTEXITCODE -ge 8) {
        throw "Robocopy failed for $Src with exit code $LASTEXITCODE"
    }
}

Write-Host "[2/4] Syncing UnityGame\Assets\StreamingAssets (Art, Videos, Audio - 100% lossless)..."
Sync-ToPC2 (Join-Path $SourceRoot "UnityGame\Assets\StreamingAssets") (Join-Path $DestRoot "UnityGame\Assets\StreamingAssets")
Write-Host ""

Write-Host "[3/4] Syncing Arena_Lab_V2\benchmarks (Active AI Brains & Benchmarks)..."
Sync-ToPC2 (Join-Path $SourceRoot "Arena_Lab_V2\benchmarks") (Join-Path $DestRoot "Arena_Lab_V2\benchmarks") -ExcludeDirs @("backup_pre_v4_upgrade_20261213_193835", "_backup_before_pc2_c282_20261214")
Write-Host ""

Write-Host "[4/4] Syncing Tools\_backups..."
Sync-ToPC2 (Join-Path $SourceRoot "Tools\_backups") (Join-Path $DestRoot "Tools\_backups")
Write-Host ""

# Write one-click Restore script inside PC #2 backup folder
$restorePs1 = @'
param([string]$TargetGame = "D:\deck game")
$BackupDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Write-Host "Restoring local assets from $BackupDir into $TargetGame ..."
if (-not (Test-Path -LiteralPath $TargetGame)) {
    Write-Host "[ERROR] Folder '$TargetGame' not found! Clone GitHub repo there first." -ForegroundColor Red
    exit 1
}
foreach ($rel in @("UnityGame\Assets\StreamingAssets", "Arena_Lab_V2\benchmarks", "Tools\_backups")) {
    $s = Join-Path $BackupDir $rel
    $d = Join-Path $TargetGame $rel
    if (Test-Path -LiteralPath $s) {
        Write-Host "  Restoring $rel ..."
        & robocopy $s $d /E /MT:8 /R:1 /W:1 /XO /FFT /NFL /NDL /NJH /NP | Out-Host
    }
}
$redScript = Join-Path $TargetGame "Tools\mark_local_folders_red.ps1"
if (Test-Path -LiteralPath $redScript) {
    & $redScript -ProjectRoot $TargetGame
}
Write-Host "`n[SUCCESS] All local assets restored cleanly into $TargetGame !" -ForegroundColor Green
'@
[System.IO.File]::WriteAllText((Join-Path $DestRoot "restore_local_assets.ps1"), $restorePs1, [System.Text.Encoding]::UTF8)

$restoreBat = "@echo off`r`npowershell -NoProfile -ExecutionPolicy Bypass -File `"%~dp0restore_local_assets.ps1`" %*`r`npause`r`n"
[System.IO.File]::WriteAllText((Join-Path $DestRoot "استعادة_على_الجهاز_التاني.bat"), $restoreBat, [System.Text.Encoding]::ASCII)

Write-Host "======================================================================"
Write-Host "[SUCCESS] Incremental sync to PC #2 completed cleanly!"
Write-Host "PC #2 Backup Path: $DestRoot"
Write-Host "======================================================================"
