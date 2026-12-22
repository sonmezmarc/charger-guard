"""Charger Guard - silent watcher (no Qt, no timers, ~0% CPU).

Waits for Windows' power-source notification (WM_POWERBROADCAST). When the charger is plugged
or unplugged it wakes up, does a tiny bit of counting and, if needed, launches the alert UI
(charger_guard_ui.pyw). The UI process exits as soon as the alert is dismissed.
Lives in the system tray; right-click the icon for the menu.

Run with: pythonw -OO -S charger_guard.pyw
"""
import ctypes
import os
import sys
import time
from collections import deque
from ctypes import wintypes as wt

import i18n

WINDOW_SECONDS = 30       # if the power source changes ...
THRESHOLD = 3             # ... this many times within the window -> "charger fault" alert
COOLDOWN_SECONDS = 20     # minimum time between two alerts

HERE = os.path.dirname(os.path.abspath(__file__))
UI_SCRIPT = os.path.join(HERE, "charger_guard_ui.pyw")
TRAY_ICON = os.path.join(HERE, "charger_guard.ico")

u32, k32, s32 = ctypes.windll.user32, ctypes.windll.kernel32, ctypes.windll.shell32
LRESULT = ctypes.c_ssize_t
VP = ctypes.c_void_p

WM_DESTROY, WM_POWERBROADCAST, WM_RBUTTONUP = 0x0002, 0x0218, 0x0205
WM_TRAY = 0x8001                 # WM_APP + 1
PBT_APMPOWERSTATUSCHANGE, PBT_POWERSETTINGCHANGE = 0x000A, 0x8013
# GUID_ACDC_POWER_SOURCE {5D3E9A59-E9D5-4B00-A6BD-FF34FF516548}
GUID_ACDC = bytes.fromhex("599a3e5dd5e9004ba6bdff34ff516548")

WNDPROC = ctypes.WINFUNCTYPE(LRESULT, VP, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t)


class WNDCLASSW(ctypes.Structure):
    _fields_ = [("style", ctypes.c_uint), ("lpfnWndProc", WNDPROC),
                ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int),
                ("hInstance", VP), ("hIcon", VP), ("hCursor", VP), ("hbrBackground", VP),
                ("lpszMenuName", ctypes.c_wchar_p), ("lpszClassName", ctypes.c_wchar_p)]


class NOTIFYICONDATAW(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("hWnd", VP), ("uID", ctypes.c_uint),
                ("uFlags", ctypes.c_uint), ("uCallbackMessage", ctypes.c_uint), ("hIcon", VP),
                ("szTip", ctypes.c_wchar * 128), ("dwState", ctypes.c_uint),
                ("dwStateMask", ctypes.c_uint), ("szInfo", ctypes.c_wchar * 256),
                ("uVersion", ctypes.c_uint), ("szInfoTitle", ctypes.c_wchar * 64),
                ("dwInfoFlags", ctypes.c_uint), ("guidItem", ctypes.c_ubyte * 16),
                ("hBalloonIcon", VP)]


class SYSTEM_POWER_STATUS(ctypes.Structure):
    _fields_ = [("ACLineStatus", ctypes.c_ubyte), ("BatteryFlag", ctypes.c_ubyte),
                ("BatteryLifePercent", ctypes.c_ubyte), ("SystemStatusFlag", ctypes.c_ubyte),
                ("BatteryLifeTime", ctypes.c_ulong), ("BatteryFullLifeTime", ctypes.c_ulong)]


def _declare_signatures():
    """Explicit ctypes signatures so 64-bit handles are never truncated."""
    u32.DefWindowProcW.argtypes = [VP, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
    u32.DefWindowProcW.restype = LRESULT
    u32.CreateWindowExW.argtypes = [ctypes.c_uint, ctypes.c_wchar_p, ctypes.c_wchar_p,
                                    ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                    ctypes.c_int, VP, VP, VP, VP]
    u32.CreateWindowExW.restype = VP
    u32.RegisterClassW.argtypes = [ctypes.POINTER(WNDCLASSW)]
    u32.GetMessageW.argtypes = [ctypes.POINTER(wt.MSG), VP, ctypes.c_uint, ctypes.c_uint]
    u32.TranslateMessage.argtypes = [ctypes.POINTER(wt.MSG)]
    u32.DispatchMessageW.argtypes = [ctypes.POINTER(wt.MSG)]
    u32.DestroyWindow.argtypes = [VP]
    u32.PostMessageW.argtypes = [VP, ctypes.c_uint, ctypes.c_size_t, ctypes.c_ssize_t]
    u32.CreatePopupMenu.restype = VP
    u32.AppendMenuW.argtypes = [VP, ctypes.c_uint, ctypes.c_size_t, ctypes.c_wchar_p]
    u32.TrackPopupMenu.argtypes = [VP, ctypes.c_uint, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                                   VP, VP]
    u32.DestroyMenu.argtypes = [VP]
    u32.SetForegroundWindow.argtypes = [VP]
    u32.LoadImageW.argtypes = [VP, ctypes.c_wchar_p, ctypes.c_uint, ctypes.c_int, ctypes.c_int,
                               ctypes.c_uint]
    u32.LoadImageW.restype = VP
    u32.RegisterPowerSettingNotification.argtypes = [VP, VP, ctypes.c_uint]
    u32.RegisterPowerSettingNotification.restype = VP
    k32.GetCurrentProcess.restype = VP
    k32.GetModuleHandleW.restype = VP
    k32.SetPriorityClass.argtypes = [VP, ctypes.c_uint]
    s32.Shell_NotifyIconW.argtypes = [ctypes.c_uint, ctypes.POINTER(NOTIFYICONDATAW)]
    s32.ShellExecuteW.argtypes = [VP, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_wchar_p,
                                  ctypes.c_wchar_p, ctypes.c_int]


def trim_memory():
    """Drop unused pages from the working set."""
    try:
        ctypes.windll.psapi.EmptyWorkingSet(VP(k32.GetCurrentProcess()))
    except Exception:
        pass


def open_alert(kind):
    """Launch the alert UI in its own short-lived process. kind: 'fault' or 'unplug'."""
    exe = sys.executable
    if exe.lower().endswith("python.exe"):          # avoid a console window
        exe = exe[:-len("python.exe")] + "pythonw.exe"
    s32.ShellExecuteW(None, "open", exe, f'-OO "{UI_SCRIPT}" {kind}', None, 0)


class Guard:
    def __init__(self):
        self.last = None                # last known source: 1 = AC (plugged), 0 = battery
        self.changes = deque()
        self.last_alert = 0.0

    def power_source(self, now):
        if now not in (0, 1):
            return
        if self.last is None:           # first notification right after registering: baseline
            self.last = now
            return
        if now == self.last:
            return
        self.last = now
        t = time.monotonic()
        self.changes.append(t)
        while self.changes and t - self.changes[0] > WINDOW_SECONDS:
            self.changes.popleft()
        if len(self.changes) >= THRESHOLD and t - self.last_alert > COOLDOWN_SECONDS:
            self.last_alert = t
            self.changes.clear()
            open_alert("fault")
        elif now == 0 and t - self.last_alert > COOLDOWN_SECONDS:
            open_alert("unplug")


guard = Guard()
_hwnd = None
_tray = None
_taskbar_created_msg = 0


def tray_add():
    global _tray
    nid = NOTIFYICONDATAW()
    nid.cbSize = ctypes.sizeof(NOTIFYICONDATAW)
    nid.hWnd = _hwnd
    nid.uID = 1
    nid.uFlags = 0x1 | 0x2 | 0x4          # NIF_MESSAGE | NIF_ICON | NIF_TIP
    nid.uCallbackMessage = WM_TRAY
    nid.hIcon = u32.LoadImageW(None, TRAY_ICON, 1, 16, 16, 0x10)   # IMAGE_ICON, LR_LOADFROMFILE
    nid.szTip = i18n.t("tray_tip")
    s32.Shell_NotifyIconW(0, ctypes.byref(nid))                    # NIM_ADD
    _tray = nid


def tray_remove():
    if _tray is not None:
        s32.Shell_NotifyIconW(2, ctypes.byref(_tray))              # NIM_DELETE


def show_menu(hwnd):
    cur = i18n.get_lang()
    m = u32.CreatePopupMenu()
    u32.AppendMenuW(m, 0, 1, i18n.t("menu_test_fault"))
    u32.AppendMenuW(m, 0, 2, i18n.t("menu_test_unplug"))
    u32.AppendMenuW(m, 0x800, 0, None)                             # MF_SEPARATOR
    sub = u32.CreatePopupMenu()                                    # language submenu
    for i, (code, name) in enumerate(i18n.LANGS.items()):
        u32.AppendMenuW(sub, 0x8 if code == cur else 0, 10 + i, name)  # MF_CHECKED = current
    u32.AppendMenuW(m, 0x10, sub, i18n.t("menu_language"))         # MF_POPUP (destroyed with m)
    u32.AppendMenuW(m, 0x800, 0, None)
    u32.AppendMenuW(m, 0, 3, i18n.t("menu_quit"))
    pt = wt.POINT()
    u32.GetCursorPos(ctypes.byref(pt))
    u32.SetForegroundWindow(hwnd)
    cmd = u32.TrackPopupMenu(m, 0x100 | 0x2, pt.x, pt.y, 0, hwnd, None)  # RETURNCMD | RIGHTBUTTON
    u32.PostMessageW(hwnd, 0, 0, 0)
    u32.DestroyMenu(m)
    if cmd == 1:
        open_alert("fault")
    elif cmd == 2:
        open_alert("unplug")
    elif cmd == 3:
        u32.DestroyWindow(hwnd)
    elif cmd >= 10:
        i18n.set_lang(list(i18n.LANGS)[cmd - 10])
        tray_remove(); tray_add()                                  # refresh the tooltip


def window_proc(hwnd, msg, wp, lp):
    try:
        if msg == WM_POWERBROADCAST:
            if wp == PBT_POWERSETTINGCHANGE and lp:
                # POWERBROADCAST_SETTING: GUID (16 bytes) + DataLength (4) + Data[]
                if ctypes.string_at(lp, 16) == GUID_ACDC:
                    data = ctypes.string_at(lp + 20, 1)[0]         # 0 = AC, 1 = DC, 2 = UPS
                    guard.power_source({0: 1, 1: 0}.get(data, -1))
            elif wp == PBT_APMPOWERSTATUSCHANGE:
                s = SYSTEM_POWER_STATUS()
                k32.GetSystemPowerStatus(ctypes.byref(s))
                if s.ACLineStatus != 255:
                    guard.power_source(s.ACLineStatus)
            return 1
        if msg == WM_TRAY:
            if lp == WM_RBUTTONUP:
                show_menu(hwnd)
            return 0
        if msg == _taskbar_created_msg and msg:
            tray_add()                  # Explorer restarted: put the icon back
            return 0
        if msg == WM_DESTROY:
            tray_remove()
            u32.PostQuitMessage(0)
            return 0
    except Exception:
        pass
    return u32.DefWindowProcW(hwnd, msg, wp, lp)


_proc_ref = WNDPROC(window_proc)    # keep a reference so it is never garbage-collected


def main():
    global _hwnd, _taskbar_created_msg
    k32.CreateMutexW(None, False, "Local\\ChargerGuardMutex")
    if k32.GetLastError() == 183:    # ERROR_ALREADY_EXISTS: already running
        return
    _declare_signatures()
    k32.SetPriorityClass(k32.GetCurrentProcess(), 0x4000)          # BELOW_NORMAL_PRIORITY_CLASS

    wc = WNDCLASSW()
    wc.lpfnWndProc = _proc_ref
    wc.hInstance = k32.GetModuleHandleW(None)
    wc.lpszClassName = "ChargerGuardWindow"
    u32.RegisterClassW(ctypes.byref(wc))
    _hwnd = u32.CreateWindowExW(0, wc.lpszClassName, "Charger Guard", 0, 0, 0, 0, 0,
                                None, None, wc.hInstance, None)    # invisible, never shown
    _taskbar_created_msg = u32.RegisterWindowMessageW("TaskbarCreated")

    guid = (ctypes.c_ubyte * 16).from_buffer_copy(GUID_ACDC)
    u32.RegisterPowerSettingNotification(_hwnd, ctypes.byref(guid), 0)  # DEVICE_NOTIFY_WINDOW_HANDLE
    tray_add()
    trim_memory()

    msg = wt.MSG()
    while u32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        u32.TranslateMessage(ctypes.byref(msg))
        u32.DispatchMessageW(ctypes.byref(msg))


if __name__ == "__main__":
    main()
