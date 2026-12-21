param(
    [string]$ProjectRoot = "D:\deck game"
)

$localOnlyFolders = @(
    "UnityGame\Assets\StreamingAssets",
    "UnityGame\Library",
    "UnityGame\.utmp",
    "UnityGame\Logs",
    "UnityGame\UserSettings",
    "UnityGame\.vs",
    "Builds",
    "Game_Windows_Exe",
    "Arena_Lab_V2\benchmarks",
    "Arena_Lab_V2\venv",
    "Arena_Lab_V2\logs",
    "Arena_Lab_V2\logs_v3_candidates",
    "Arena_Lab_V2\_backups",
    "Arena_Lab_V2\saved_models_v3_decks",
    "Tools\_backups",
    ".idea"
)

$iniContent = @"
[.ShellClassInfo]
IconResource=C:\Windows\System32\shell32.dll,131
InfoTip=Local Only - NOT pushed to GitHub
"@

$marked = 0
foreach ($rel in $localOnlyFolders) {
    $full = Join-Path $ProjectRoot $rel
    if (Test-Path -LiteralPath $full -PathType Container) {
        $iniPath = Join-Path $full "desktop.ini"
        if (Test-Path -LiteralPath $iniPath) {
            attrib -h -s -r "$iniPath" | Out-Null
        }
        [System.IO.File]::WriteAllText($iniPath, $iniContent, [System.Text.Encoding]::ASCII)
        attrib +h +s "$iniPath" | Out-Null
        attrib +r "$full" | Out-Null
        $marked++
        Write-Host "  [RED ICON] $rel"
    }
}

# Notify Windows Explorer to refresh folder icons immediately
try {
    Add-Type -Namespace Win32 -Name ShellRefresh -MemberDefinition @"
[System.Runtime.InteropServices.DllImport("shell32.dll")]
public static extern void SHChangeNotify(int wEventId, int uFlags, System.IntPtr dwItem1, System.IntPtr dwItem2);
"@
    [Win32.ShellRefresh]::SHChangeNotify(0x08000000, 0x0000, [IntPtr]::Zero, [IntPtr]::Zero)
} catch {}

Write-Host "Done! Marked $marked local-only (non-GitHub) folders with a red icon."
