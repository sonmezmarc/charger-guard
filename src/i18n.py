"""Tiny i18n helper: UI strings plus the language preference.

The preference is a one-line text file (%APPDATA%\\ChargerGuard\\lang) so that the always-on
watcher never has to import heavier modules such as json.
"""
import os

LANGS = {"en": "English", "tr": "Türkçe"}
DEFAULT = "en"
CONFIG_DIR = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "ChargerGuard")
CONFIG_FILE = os.path.join(CONFIG_DIR, "lang")

STRINGS = {
    "en": {
        "tray_tip": "Charger Guard",
        "menu_test_fault": "Test: charger fault",
        "menu_test_unplug": "Test: unplugged",
        "menu_quit": "Quit",
        "fault_title": "Charger fault",
        "fault_body": "Power keeps connecting and disconnecting. Check the cable and the "
                      "adapter, or your computer may shut down without warning.",
        "unplug_title": "Unplugged, on battery",
        "unplug_body": "The charger was disconnected and your computer is now running on "
                       "battery. If the battery is worn out, it may shut down at any moment.",
    },
    "tr": {
        "tray_tip": "Şarj Bekçisi",
        "menu_test_fault": "Test: adaptör arızası",
        "menu_test_unplug": "Test: fiş çıktı",
        "menu_quit": "Kapat",
        "fault_title": "Adaptör arızalı",
        "fault_body": "Şarj sürekli takılıp çıkıyor. Kabloyu ve adaptörü kontrol et, "
                      "yoksa bilgisayar aniden kapanabilir.",
        "unplug_title": "Fiş çıktı, pilde kaldın",
        "unplug_body": "Şarj cihazı çıkarıldı, bilgisayar şu an pilde çalışıyor. "
                       "Batarya yıpranmışsa her an kapanabilir.",
    },
}


def get_lang():
    try:
        with open(CONFIG_FILE, encoding="utf-8") as f:
            code = f.read().strip().lower()
        if code in LANGS:
            return code
    except OSError:
        pass
    return DEFAULT


def set_lang(code):
    if code not in LANGS:
        return
    try:
        os.makedirs(CONFIG_DIR, exist_ok=True)
        with open(CONFIG_FILE, "w", encoding="utf-8") as f:
            f.write(code)
    except OSError:
        pass


def t(key):
    return STRINGS.get(get_lang(), STRINGS[DEFAULT]).get(key) or STRINGS[DEFAULT][key]
