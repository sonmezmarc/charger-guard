<#
.SYNOPSIS
  Removes Charger Guard (process, Startup shortcut, installed files and settings).
#>
$ErrorActionPreference = 'SilentlyContinue'
Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" |
    Where-Object { $_.CommandLine -like '*charger_guard*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
Remove-Item (Join-Path ([Environment]::GetFolderPath('Startup')) 'Charger Guard.lnk') -Force
Remove-Item (Join-Path $env:LOCALAPPDATA 'ChargerGuard') -Recurse -Force
Remove-Item (Join-Path $env:APPDATA 'ChargerGuard') -Recurse -Force
Write-Host 'Charger Guard has been removed. (PyQt6 was left installed; remove it with: python -m pip uninstall PyQt6)'
