<#
.SYNOPSIS
  Installs Charger Guard for the current user (no admin rights needed).

.DESCRIPTION
  * installs PyQt6 for your Python (pip --user)
  * copies the app to %LOCALAPPDATA%\ChargerGuard
  * adds a Startup shortcut so it runs at every sign-in
  * starts it right away

.PARAMETER Lang
  UI language code: en, tr, es, fr, de, pt, it, ru, zh, ja, ko, hi or ar.
  If omitted, an existing choice is kept (default: en).
  You can also switch it later from the tray icon's menu.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\install.ps1 -Lang tr
#>
param(
    [ValidateSet('en', 'tr', 'es', 'fr', 'de', 'pt', 'it', 'ru', 'zh', 'ja', 'ko', 'hi', 'ar')]
    [string]$Lang
)
$ErrorActionPreference = 'Stop'

$pythonw = Get-Command pythonw.exe -ErrorAction SilentlyContinue
if (-not $pythonw) {
    throw "Python 3.9+ was not found. Install it from https://www.python.org/downloads/ (tick 'Add python.exe to PATH') and run this script again."
}
$python = Join-Path (Split-Path $pythonw.Source) 'python.exe'
$src    = Join-Path $PSScriptRoot 'src'
$dest   = Join-Path $env:LOCALAPPDATA 'ChargerGuard'
$cfgDir = Join-Path $env:APPDATA 'ChargerGuard'
$startup = [Environment]::GetFolderPath('Startup')
$lnkPath = Join-Path $startup 'Charger Guard.lnk'

function Stop-Guard {
    Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" |
        Where-Object { $_.CommandLine -like '*charger_guard*' } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
}

Write-Host '1/4 Installing PyQt6 ...'
& $python -m pip install --user --quiet --disable-pip-version-check PyQt6
if ($LASTEXITCODE -ne 0) { throw 'pip could not install PyQt6.' }

Write-Host '2/4 Copying files ...'
Stop-Guard
New-Item -ItemType Directory -Force $dest | Out-Null
Copy-Item (Join-Path $src '*') $dest -Force
New-Item -ItemType Directory -Force $cfgDir | Out-Null
if ($Lang) { Set-Content -Path (Join-Path $cfgDir 'lang') -Value $Lang -NoNewline -Encoding ascii }

Write-Host '3/4 Adding a Startup shortcut ...'
$shell = New-Object -ComObject WScript.Shell
$lnk = $shell.CreateShortcut($lnkPath)
$lnk.TargetPath = $pythonw.Source
$lnk.Arguments = "-OO -S `"$(Join-Path $dest 'charger_guard.pyw')`""
$lnk.WorkingDirectory = $dest
$lnk.Description = 'Charger Guard'
$lnk.Save()

Write-Host '4/4 Starting ...'
Start-Process $pythonw.Source -ArgumentList "-OO -S `"$(Join-Path $dest 'charger_guard.pyw')`""
Write-Host 'Done. Look for the yellow icon in the system tray (it may be under the ^ arrow).'
