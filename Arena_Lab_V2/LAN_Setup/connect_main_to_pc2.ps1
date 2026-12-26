param(
    [switch]$Silent,
    [string]$BaseDir = ""
)

$ErrorActionPreference = "SilentlyContinue"
if (-not $BaseDir) {
    $BaseDir = Split-Path -Parent $PSScriptRoot
}
$LogsDir = Join-Path $BaseDir "logs"
New-Item -ItemType Directory -Path $LogsDir -Force | Out-Null

# Collect all local IPs + hostname so we NEVER map Y: back to THIS PC!
$allLocal = [System.Collections.Generic.HashSet[string]]::new([System.StringComparer]::OrdinalIgnoreCase)
foreach ($a in (Get-NetIPAddress -AddressFamily IPv4).IPAddress) {
    if ($a) { [void]$allLocal.Add([string]$a) }
}
[void]$allLocal.Add($env:COMPUTERNAME)
[void]$allLocal.Add("localhost")
[void]$allLocal.Add("127.0.0.1")

function Test-Smb445([string]$Ip, [int]$TimeoutMs = 400) {
    try {
        $cli = New-Object System.Net.Sockets.TcpClient
        $ar = $cli.BeginConnect($Ip, 445, $null, $null)
        $ok = $ar.AsyncWaitHandle.WaitOne($TimeoutMs, $false) -and $cli.Connected
        try { $cli.Close() } catch {}
        return [bool]$ok
    } catch {
        return $false
    }
}

function Test-Pc2Share([string]$Ip) {
    if (-not $Ip -or $allLocal.Contains($Ip)) { return $false }
    if (-not (Test-Smb445 $Ip 450)) { return $false }
    $unc = "\\$Ip\Arena_Lab_V2\engine"
    if (Test-Path $unc) { return $true }
    try {
        & cmdkey.exe /add:$Ip /user:"$Ip\ArenaLAN" /pass:Arena2026 | Out-Null
        return [bool](Test-Path $unc)
    } catch {
        return $false
    }
}

# 1. Fast path: Verify existing Y: mapping points to a DIFFERENT PC (not self!)
$yRemoteHost = ""
try {
    $smb = Get-SmbMapping -LocalPath "Y:" -ErrorAction SilentlyContinue
    if ($smb -and $smb.RemotePath -match '^\\\\([^\\]+)\\') {
        $yRemoteHost = $Matches[1]
    }
} catch {}
if (-not $yRemoteHost) {
    $nu = (& net.exe use Y: 2>$null) -join "`n"
    if ($nu -match '\\\\([^\\\s]+)\\') {
        $yRemoteHost = $Matches[1]
    }
}

$utf8NoBom = [System.Text.UTF8Encoding]::new($false)

function Write-JsonNoBom([string]$Path, $Obj) {
    $json = ($Obj | ConvertTo-Json)
    [System.IO.File]::WriteAllText($Path, $json, $utf8NoBom)
}

if ($yRemoteHost -and (-not $allLocal.Contains($yRemoteHost)) -and (Test-Path "Y:\engine")) {
    $hiPath = Join-Path $LogsDir "pc2_host_info.json"
    Write-JsonNoBom $hiPath @{ hostname = "PC2"; ip = $yRemoteHost; share = "\\$yRemoteHost\Arena_Lab_V2"; ts = (Get-Date -Format "yyyy-MM-dd HH:mm:ss") }
    if (-not $Silent) { Start-Process explorer.exe "Y:\" }
    exit 0
}

# Clear broken or self-looping Y: mapping before finding PC #2
if ((Test-Path "Y:\engine") -or $yRemoteHost) {
    & net.exe use Y: /delete /y | Out-Null
}

# 2. Check cached pc2_host_info.json (only if non-local IP)
$pc2Ip = ""
$hiFile = Join-Path $LogsDir "pc2_host_info.json"
if (Test-Path $hiFile) {
    try {
        $j = Get-Content $hiFile -Raw | ConvertFrom-Json
        if ($j.ip -and (Test-Pc2Share ([string]$j.ip))) {
            $pc2Ip = [string]$j.ip
        }
    } catch {}
}

# 3. Parallel subnet port-445 scan (0.5s, skipping local IPs)
if (-not $pc2Ip) {
    $lanIps = @((Get-NetIPAddress -AddressFamily IPv4 | Where-Object {
        $_.IPAddress -ne "127.0.0.1" -and $_.IPAddress -notlike "169.254.*"
    }).IPAddress)
    $prefix = if ($lanIps.Count -gt 0) { ($lanIps[0] -split '\.')[0..2] -join '.' } else { "192.168.1" }
    $tasks = @()
    1..254 | ForEach-Object {
        $ip = "$prefix.$_"
        if ($allLocal.Contains($ip)) { return }
        try {
            $t = New-Object System.Net.Sockets.TcpClient
            $ar = $t.BeginConnect($ip, 445, $null, $null)
            $tasks += ,@($ip, $t, $ar)
        } catch {}
    }
    Start-Sleep -Milliseconds 500
    $open = @()
    foreach ($item in $tasks) {
        if ($item[1].Connected) { $open += $item[0] }
        try { $item[1].Close() } catch {}
    }
    foreach ($ip in $open) {
        if (Test-Pc2Share $ip) {
            $pc2Ip = $ip
            break
        }
    }
}

if (-not $pc2Ip) {
    if (-not $Silent) {
        Write-Host "========================================================================"
        Write-Host " PC #2 SHARE NOT FOUND OR UNREACHABLE ON LAN!"
        Write-Host " Make sure PC #2 is ON and Setup_And_Clean_PC2_Once.bat ran on PC #2."
        Write-Host "========================================================================"
    }
    exit 1
}

$shareUnc = "\\$pc2Ip\Arena_Lab_V2"
$lanUser = "$pc2Ip\ArenaLAN"
$lanPass = "Arena2026"

& net.exe use Y: /delete /y | Out-Null
& net.exe use $shareUnc /delete /y | Out-Null
& cmdkey.exe /add:$pc2Ip /user:$lanUser /pass:$lanPass | Out-Null
& net.exe use Y: $shareUnc /user:$lanUser $lanPass /persistent:yes | Out-Null

if (Test-Path "Y:\engine") {
    $cfgPath = Join-Path $LogsDir "analytics_config.json"
    Write-JsonNoBom $cfgPath @{ mode = "remote"; remote_dir = "Y:\"; auto_refresh = $true }

    $hiPath = Join-Path $LogsDir "pc2_host_info.json"
    Write-JsonNoBom $hiPath @{ hostname = "PC2"; ip = $pc2Ip; share = $shareUnc; ts = (Get-Date -Format "yyyy-MM-dd HH:mm:ss") }

    if (-not $Silent) { Start-Process explorer.exe "Y:\" }
    exit 0
}

exit 1
