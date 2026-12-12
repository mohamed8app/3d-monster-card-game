' Launches Auto_Reconnect_PC2_Watchdog.ps1 completely hidden (zero console flash)
Option Explicit
Dim shell, fso, scriptDir, psScript, cmd
Set shell = CreateObject("WScript.Shell")
Set fso = CreateObject("Scripting.FileSystemObject")
scriptDir = fso.GetParentFolderName(WScript.ScriptFullName)
psScript = scriptDir & "\Auto_Reconnect_PC2_Watchdog.ps1"
cmd = "powershell.exe -NoProfile -NonInteractive -WindowStyle Hidden -ExecutionPolicy Bypass -File """ & psScript & """ -CheckIntervalSeconds 15"
shell.Run cmd, 0, False
