# Charger Guard

A tiny Windows tray app that **warns you the moment your laptop charger starts failing**, before the computer shuts itself off.

<p align="center"><img src="assets/demo.gif" alt="Charger Guard alert: a flickering desk lamp and a tripped breaker switch that you flip back on to dismiss" width="380"></p>

It shows a centred alert when

- the charger **keeps connecting and disconnecting** (3 changes within 30 seconds), which is the classic sign of a dying adapter, cable or DC jack, or
- the charger is **unplugged** and the laptop switches to battery power.

Flip the breaker switch (click it, or press `Enter` / `Esc` / `Space`) and the alert shrinks away.

## Why this exists

This project started with a real problem: an ASUS laptop whose **adapter was failing and whose battery was dead at the same time**.

- The adapter would randomly start connecting and disconnecting in a rapid loop. The Windows event log shows it as dozens of "AC / battery" switches in a row.
- Normally the battery bridges this gap and nothing happens. With a dead battery there is nothing to bridge it, so the laptop **powers off instantly**, with no shutdown, no save, nothing. That risks unsaved work and file-system corruption.
- If the cable or the plug was wiggled or re-seated *in time* the problem went away, but there was no way to know it was happening, especially with the screen full of other windows.

Charger Guard makes the invisible visible. When the flapping starts you get an unmissable full-attention alert (plus a beep), so you can fix the connection **before** the machine dies. If you have a similar setup (worn-out battery, loose DC jack, dodgy adapter, flaky power strip, battery removed on purpose) it may save you some work too.

> **It is a safety net, not a repair.** If your charger is failing, replace it. Charger Guard cannot keep a machine alive that has no working power source.

## Features

- Event driven: it sleeps until Windows reports a power-source change. **No polling, no timers.**
- Very light: about **7 MB** of private memory (1-2 MB in Task Manager) and **0% CPU** while idle. The alert UI is a separate process that only exists while an alert is on screen. See [Performance](#performance-cpu-and-ram).
- Runs below normal priority; never touches the network; stores one tiny file (the language choice).
- 13 languages: English, Türkçe, Español, Français, Deutsch, Português, Italiano, Русский, 简体中文, 日本語, 한국어, हिन्दी and العربية. Switch from the tray menu any time; adding more is easy (see below).
- Tray menu: test both alerts, change language, quit.

## Performance (CPU and RAM)

Charger Guard is built to be invisible while nothing is wrong. There are two processes:

| | Watcher (always running) | Alert window (only while an alert is on screen) |
| --- | --- | --- |
| What it is | Pure `ctypes`, no Qt, tray icon | PyQt6 window with the lamp and switch |
| **CPU** | **0%** (0 ms of CPU time in 10 s; no timers, no polling) | about **2.5%** of one core while visible (~20 fps animation), then gone |
| **RAM, Task Manager "working set"** | about **1-2 MB** | about **44 MB** |
| **RAM, private memory** | about **7.4 MB** (this is mostly the Python interpreter itself) | about **21 MB** |
| Lifetime | Until you quit it | Seconds; the process exits when you dismiss the alert |

Notes:

- When idle, only the watcher exists. Qt is not even loaded, so you pay roughly **7 MB** of private memory and nothing else.
- The watcher sleeps inside the Windows message loop and wakes only when Windows announces a power-source change (a handful of times per event), so it does not wake the CPU in between.
- It trims its working set at startup (hence the very small Task Manager number) and runs at below-normal priority.
- The alert UI draws its shadow, card, lamp and switch body once into cached pixmaps and only repaints the parts that change, so the animation stays cheap. After you dismiss the alert, all of its memory is returned to the system.
- Numbers were measured on one machine (Windows 10 22H2, Python 3.11.6, PyQt6) using the installed copy. Your results will vary a little with Python version, Windows version and display scaling.

## Requirements

- Windows 10 or 11
- [Python](https://www.python.org/downloads/) 3.9 or newer (with `pythonw.exe` on `PATH`)
- PyQt6 (installed by the installer; used for the alert window only)

## Install

```powershell
git clone https://github.com/sonmezmarc/charger-guard.git
cd charger-guard
powershell -ExecutionPolicy Bypass -File .\install.ps1
```

The installer needs no admin rights. It asks a few questions (press Enter for the default):

| Question | Default |
| --- | --- |
| Install folder | `%LOCALAPPDATA%\ChargerGuard` |
| Run at every sign-in (Startup shortcut) | yes |
| Start menu shortcut | yes |
| Desktop shortcut | no |

Then it runs `pip install --user PyQt6`, copies the app, creates the shortcuts you picked and starts it (look for the yellow icon in the tray, possibly under the `^` arrow). The install folder must be empty, new, or an existing Charger Guard install; the installer refuses to write into a folder that holds other files.

To skip the questions (scripted installs), pass switches instead:

```powershell
.\install.ps1 -Defaults                                   # Startup + Start menu shortcuts, default folder
.\install.ps1 -Lang tr -Defaults                          # same, in Türkçe (or es, fr, de, pt, it, ru, zh, ja, ko, hi, ar)
.\install.ps1 -InstallDir D:\Apps\ChargerGuard -StartMenu -Desktop   # custom folder, no autostart
.\install.ps1 -Autostart -NoStart                         # only autostart, do not launch now
```

Read the scripts before you run them. They are short.

**Uninstall:** `powershell -ExecutionPolicy Bypass -File .\uninstall.ps1` removes exactly what the installer created (it remembers your choices in `%APPDATA%\ChargerGuard\install.json`).

**Run without installing:** `pythonw -OO -S src\charger_guard.pyw` (needs `pip install PyQt6` first).

## Usage

| Action | How |
| --- | --- |
| Dismiss an alert | Click the breaker switch, or press `Enter`, `Esc` or `Space` |
| Try the alerts | Right-click the tray icon, then **Test: charger fault** or **Test: unplugged** |
| Change language | Right-click the tray icon, then **Language** and pick yours |
| Quit | Right-click the tray icon, then **Quit** |

### Tuning

At the top of `src/charger_guard.pyw`:

```python
WINDOW_SECONDS = 30       # if the power source changes ...
THRESHOLD = 3             # ... this many times within the window -> "charger fault" alert
COOLDOWN_SECONDS = 20     # minimum time between two alerts
```

### Adding a language

Add an entry to `LANGS` (the language's own name) and a block with the same eight keys to `STRINGS` in `src/i18n.py`. The tray menu and alerts pick it up automatically. Translations were written with care but not all by native speakers, so corrections are very welcome. Pull requests are appreciated.

## How it works

- `src/charger_guard.pyw` is a small, dependency-free (`ctypes` only) watcher. It creates a hidden window, registers for the `GUID_ACDC_POWER_SOURCE` power-setting notification (and also handles `PBT_APMPOWERSTATUSCHANGE`), and blocks in `GetMessage`. A tray icon is added through `Shell_NotifyIcon`.
- On each AC/battery change it counts events in a sliding window. Enough changes mean "charger fault"; a plain switch to battery means "unplugged".
- It then starts `src/charger_guard_ui.pyw` (PyQt6) in a new process. That process paints the lamp and the switch, shows the alert and **exits when it is dismissed**, so Qt is only in memory while you are looking at an alert.

## Privacy and security

- No network access, no telemetry, no analytics, no accounts.
- The only things written to disk are `%APPDATA%\ChargerGuard\lang` (your language code) and `%APPDATA%\ChargerGuard\install.json` (where it was installed, so the uninstaller can undo it).
- The watcher launches exactly one thing: the sibling `charger_guard_ui.pyw` file, with a fixed argument (`fault` or `unplug`). It reads no external input other than Windows' power notifications.
- No admin rights, no services, no drivers, no registry changes. Autostart (optional) is an ordinary shortcut in your Startup folder.
- Found a problem? Please open an issue (or a private security advisory on GitHub for anything sensitive).

## Limitations

- Windows only. It reacts to power-source *changes*; it does not read battery health.
- It cannot prevent a shutdown. It can only warn you early.
- Developed and tested on Windows 10 with Python 3.11 on a single laptop. Reports from other hardware and Windows 11 are welcome.
- Some docks, UPS devices and USB-C chargers report power changes differently; if you see missing or extra alerts, please open an issue.

## Troubleshooting

- **No tray icon:** check the `^` overflow area; make sure `pythonw.exe` is installed (it ships with python.org Python).
- **Alert never shows:** use the tray **Test** items. If a test works but real events do not, open an issue and include your laptop/dock model.
- **Nothing happens at sign-in:** check that `Charger Guard.lnk` exists in `shell:startup`.

## Contributing

Issues and pull requests are welcome, especially new translations and reports from other hardware. Please keep the "tiny and quiet" spirit: no polling, no heavy dependencies in the watcher.

## License

[MIT](LICENSE)
