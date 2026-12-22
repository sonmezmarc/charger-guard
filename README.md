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
- Very light: about **7 MB** of private memory and **0% CPU** while idle (Python 3.11, Windows 10; your numbers may vary). The alert UI is a separate process that only exists while an alert is on screen.
- Runs below normal priority; never touches the network; stores one tiny file (the language choice).
- 13 languages: English, Türkçe, Español, Français, Deutsch, Português, Italiano, Русский, 简体中文, 日本語, 한국어, हिन्दी and العربية. Switch from the tray menu any time; adding more is easy (see below).
- Tray menu: test both alerts, change language, quit.

## Requirements

- Windows 10 or 11
- [Python](https://www.python.org/downloads/) 3.9 or newer (with `pythonw.exe` on `PATH`)
- PyQt6 (installed by the installer; used for the alert window only)

## Install

```powershell
git clone https://github.com/sonmezmarc/charger-guard.git
cd charger-guard
powershell -ExecutionPolicy Bypass -File .\install.ps1            # English
powershell -ExecutionPolicy Bypass -File .\install.ps1 -Lang tr   # Türkçe (or es, fr, de, pt, it, ru, zh, ja, ko, hi, ar)
```

The installer needs no admin rights. It will:

1. `pip install --user PyQt6`
2. copy the app to `%LOCALAPPDATA%\ChargerGuard`
3. create a Startup shortcut, so it launches at every sign-in
4. start it immediately (look for the yellow icon in the tray, possibly under the `^` arrow)

Read the scripts before you run them. They are short.

**Uninstall:** `powershell -ExecutionPolicy Bypass -File .\uninstall.ps1`

**Run without installing:** `pythonw -OO -S src\charger_guard.pyw` (needs `pip install PyQt6` first).

## Usage

| Action | How |
| --- | --- |
| Dismiss an alert | Click the breaker switch, or press `Enter`, `Esc` or `Space` |
| Try the alerts | Right-click the tray icon, then **Test: charger fault** or **Test: unplugged** |
| Change language | Right-click the tray icon, then pick your language from the list |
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
- The only thing written to disk is `%APPDATA%\ChargerGuard\lang` (`en` or `tr`).
- The watcher launches exactly one thing: the sibling `charger_guard_ui.pyw` file, with a fixed argument (`fault` or `unplug`). It reads no external input other than Windows' power notifications.
- No admin rights, no services, no drivers, no registry changes. Autostart is an ordinary shortcut in your Startup folder.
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
