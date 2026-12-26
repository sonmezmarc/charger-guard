<#
.SYNOPSIS
  Removes Charger Guard (process, shortcuts, installed files and settings).

.DESCRIPTION
  Uses %APPDATA%\ChargerGuard\install.json (written by install.ps1) to find the
  install folder and shortcuts you chose. Only Charger Guard's own files are
  deleted from the install folder; the folder itself is removed only if it ends
  up empty.
#>
$ErrorActionPreference = 'SilentlyContinue'
$cfgDir  = Join-Path $env:APPDATA 'ChargerGuard'
$recFile = Join-Path $cfgDir 'install.json'
$appFiles = 'charger_guard.pyw', 'charger_guard_ui.pyw', 'i18n.py', 'charger_guard.ico'

Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" |
    Where-Object { $_.CommandLine -like '*charger_guard*' } |
    ForEach-Object { Stop-Process -Id $_.ProcessId -Force }

$installDir = Join-Path $env:LOCALAPPDATA 'ChargerGuard'
$shortcuts  = @(
    (Join-Path ([Environment]::GetFolderPath('Startup')) 'Charger Guard.lnk'),
    (Join-Path ([Environment]::GetFolderPath('Programs')) 'Charger Guard.lnk'),
    (Join-Path ([Environment]::GetFolderPath('DesktopDirectory')) 'Charger Guard.lnk')
)
if (Test-Path $recFile) {
    $rec = Get-Content $recFile -Raw | ConvertFrom-Json
    if ($rec.InstallDir) { $installDir = $rec.InstallDir }
    $shortcuts += @($rec.Shortcuts)
}

foreach ($s in ($shortcuts | Where-Object { $_ } | Select-Object -Unique)) { Remove-Item $s -Force }
foreach ($f in $appFiles) { Remove-Item (Join-Path $installDir $f) -Force }
Remove-Item (Join-Path $installDir '__pycache__') -Recurse -Force
if ((Test-Path $installDir) -and -not (Get-ChildItem $installDir -Force)) { Remove-Item $installDir -Force }   # only if empty
Remove-Item $cfgDir -Recurse -Force
Write-Host 'Charger Guard has been removed. (PyQt6 was left installed; remove it with: python -m pip uninstall PyQt6)'
