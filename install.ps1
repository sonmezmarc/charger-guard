<#
.SYNOPSIS
  Installs Charger Guard for the current user (no admin rights needed).

.DESCRIPTION
  * installs PyQt6 for your Python (pip --user)
  * copies the app to the folder you choose (default: %LOCALAPPDATA%\ChargerGuard)
  * optionally creates shortcuts: Startup (run at every sign-in), Start menu, Desktop
  * starts it right away (unless -NoStart)

  Run without choice switches in a normal console and the installer asks you each
  question (press Enter to accept the default). Give any of -Autostart, -StartMenu,
  -Desktop or -Defaults to skip the questions, e.g. for scripted installs.

.PARAMETER Lang
  UI language code: en, tr, es, fr, de, pt, it, ru, zh, ja, ko, hi or ar.
  If omitted, an existing choice is kept (default: en).
  You can also switch it later from the tray icon's menu.

.PARAMETER InstallDir
  Folder to install into. Default: %LOCALAPPDATA%\ChargerGuard.
  It must be empty, new, or an existing Charger Guard install.

.PARAMETER Autostart
  Create a shortcut in the Startup folder so Charger Guard runs at every sign-in.

.PARAMETER StartMenu
  Create a Start menu shortcut.

.PARAMETER Desktop
  Create a Desktop shortcut.

.PARAMETER Defaults
  Do not ask anything: Startup + Start menu shortcuts, default folder.
  Combine with the other switches to add to that (e.g. -Defaults -Desktop).

.PARAMETER NoStart
  Do not launch Charger Guard when the install finishes.

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\install.ps1

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\install.ps1 -Lang tr -Defaults

.EXAMPLE
  powershell -ExecutionPolicy Bypass -File .\install.ps1 -InstallDir D:\Apps\ChargerGuard -StartMenu -Desktop
#>
param(
    [ValidateSet('en', 'tr', 'es', 'fr', 'de', 'pt', 'it', 'ru', 'zh', 'ja', 'ko', 'hi', 'ar')]
    [string]$Lang,
    [string]$InstallDir,
    [switch]$Autostart,
    [switch]$StartMenu,
    [switch]$Desktop,
    [switch]$Defaults,
    [switch]$NoStart
)
$ErrorActionPreference = 'Stop'

$pythonw = Get-Command pythonw.exe -ErrorAction SilentlyContinue
if (-not $pythonw) {
    throw "Python 3.9+ was not found. Install it from https://www.python.org/downloads/ (tick 'Add python.exe to PATH') and run this script again."
}
$python  = Join-Path (Split-Path $pythonw.Source) 'python.exe'
$src     = Join-Path $PSScriptRoot 'src'
$cfgDir  = Join-Path $env:APPDATA 'ChargerGuard'
$recFile = Join-Path $cfgDir 'install.json'
$appFiles = 'charger_guard.pyw', 'charger_guard_ui.pyw', 'i18n.py', 'charger_guard.ico'

$lnkName = 'Charger Guard.lnk'
$lnkDirs = [ordered]@{
    Autostart = [Environment]::GetFolderPath('Startup')
    StartMenu = [Environment]::GetFolderPath('Programs')
    Desktop   = [Environment]::GetFolderPath('DesktopDirectory')
}

# ---- choices -------------------------------------------------------------
function Ask-YesNo([string]$question, [bool]$default) {
    $hint = if ($default) { 'Y/n' } else { 'y/N' }
    $answer = Read-Host "$question [$hint]"
    if ([string]::IsNullOrWhiteSpace($answer)) { return $default }
    return $answer.Trim().ToLower().StartsWith('y')
}

$chosen = $Autostart -or $StartMenu -or $Desktop -or $Defaults
$interactive = [Environment]::UserInteractive -and -not [Console]::IsInputRedirected
$defaultDir = Join-Path $env:LOCALAPPDATA 'ChargerGuard'

$doAutostart = [bool]$Autostart
$doStartMenu = [bool]$StartMenu
$doDesktop   = [bool]$Desktop
if ($Defaults) { $doAutostart = $true; $doStartMenu = $true }

if (-not $InstallDir) { $InstallDir = $defaultDir }
if (-not $chosen -and $interactive) {
    Write-Host 'Charger Guard setup (press Enter to accept the [default])'
    $answer = Read-Host "Install folder [$InstallDir]"
    if (-not [string]::IsNullOrWhiteSpace($answer)) { $InstallDir = $answer.Trim('"', ' ') }
    $doAutostart = Ask-YesNo 'Run at every sign-in (Startup shortcut)?' $true
    $doStartMenu = Ask-YesNo 'Add a Start menu shortcut?' $true
    $doDesktop   = Ask-YesNo 'Add a Desktop shortcut?' $false
}
elseif (-not $chosen) {
    # non-interactive and nothing specified: keep the historic behaviour (autostart only)
    $doAutostart = $true
}
$dest = [IO.Path]::GetFullPath($InstallDir)

# ---- safety: never write into a folder that holds something else ---------
if (Test-Path $dest) {
    $existing = @(Get-ChildItem $dest -Force -ErrorAction SilentlyContinue)
    $isOurs = Test-Path (Join-Path $dest 'charger_guard.pyw')
    if ($existing.Count -gt 0 -and -not $isOurs) {
        throw "'$dest' is not empty and is not a Charger Guard install. Pick an empty or new folder (e.g. $dest\ChargerGuard)."
    }
}

function Stop-Guard {
    Get-CimInstance Win32_Process -Filter "Name='pythonw.exe'" |
        Where-Object { $_.CommandLine -like '*charger_guard*' } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force }
}

# ---- clean up a previous install that used other choices -----------------
if (Test-Path $recFile) {
    try {
        $old = Get-Content $recFile -Raw | ConvertFrom-Json
        foreach ($p in @($old.Shortcuts)) { if ($p) { Remove-Item $p -Force -ErrorAction SilentlyContinue } }
        if ($old.InstallDir -and ([IO.Path]::GetFullPath($old.InstallDir) -ne $dest) -and (Test-Path $old.InstallDir)) {
            Stop-Guard
            foreach ($f in $appFiles) { Remove-Item (Join-Path $old.InstallDir $f) -Force -ErrorAction SilentlyContinue }
            Remove-Item (Join-Path $old.InstallDir '__pycache__') -Recurse -Force -ErrorAction SilentlyContinue
            if (-not (Get-ChildItem $old.InstallDir -Force -ErrorAction SilentlyContinue)) { Remove-Item $old.InstallDir -Force -ErrorAction SilentlyContinue }
        }
    } catch { }
}

Write-Host '1/4 Installing PyQt6 ...'
& $python -m pip install --user --quiet --disable-pip-version-check PyQt6
if ($LASTEXITCODE -ne 0) { throw 'pip could not install PyQt6.' }

Write-Host "2/4 Copying files to $dest ..."
Stop-Guard
New-Item -ItemType Directory -Force $dest | Out-Null
Copy-Item (Join-Path $src '*') $dest -Force
New-Item -ItemType Directory -Force $cfgDir | Out-Null
if ($Lang) { Set-Content -Path (Join-Path $cfgDir 'lang') -Value $Lang -NoNewline -Encoding ascii }

Write-Host '3/4 Creating shortcuts ...'
$target  = Join-Path $dest 'charger_guard.pyw'
$wanted  = @{ Autostart = $doAutostart; StartMenu = $doStartMenu; Desktop = $doDesktop }
$created = @()
$shell = New-Object -ComObject WScript.Shell
foreach ($key in $lnkDirs.Keys) {
    if (-not $wanted[$key]) { continue }
    $path = Join-Path $lnkDirs[$key] $lnkName
    $lnk = $shell.CreateShortcut($path)
    $lnk.TargetPath = $pythonw.Source
    $lnk.Arguments = "-OO -S `"$target`""
    $lnk.WorkingDirectory = $dest
    $lnk.IconLocation = (Join-Path $dest 'charger_guard.ico')
    $lnk.Description = 'Charger Guard'
    $lnk.Save()
    $created += $path
    Write-Host "    $key -> $path"
}
if ($created.Count -eq 0) { Write-Host '    (none)' }

# remember what we did so uninstall.ps1 can undo exactly this
[pscustomobject]@{ InstallDir = $dest; Shortcuts = $created } |
    ConvertTo-Json | Set-Content -Path $recFile -Encoding utf8

if ($NoStart) {
    Write-Host '4/4 Skipping start (-NoStart).'
} else {
    Write-Host '4/4 Starting ...'
    Start-Process $pythonw.Source -ArgumentList "-OO -S `"$target`"" -WorkingDirectory $dest
}
Write-Host 'Done. Look for the yellow icon in the system tray (it may be under the ^ arrow).'
