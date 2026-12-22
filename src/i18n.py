"""Tiny i18n helper: UI strings plus the language preference.

The preference is a one-line text file (%APPDATA%\\ChargerGuard\\lang) so that the always-on
watcher never has to import heavier modules such as json.

To add a language: add an entry to LANGS (native name) and a block to STRINGS with the same keys.
"""
import os

# code -> native name (shown in the tray menu)
LANGS = {
    "en": "English",
    "tr": "Türkçe",
    "es": "Español",
    "fr": "Français",
    "de": "Deutsch",
    "pt": "Português",
    "it": "Italiano",
    "ru": "Русский",
    "zh": "简体中文",
    "ja": "日本語",
    "ko": "한국어",
    "hi": "हिन्दी",
    "ar": "العربية",
}
DEFAULT = "en"
CONFIG_DIR = os.path.join(os.environ.get("APPDATA") or os.path.expanduser("~"), "ChargerGuard")
CONFIG_FILE = os.path.join(CONFIG_DIR, "lang")

STRINGS = {
    "en": {
        "tray_tip": "Charger Guard",
        "menu_test_fault": "Test: charger fault",
        "menu_test_unplug": "Test: unplugged",
        "menu_quit": "Quit",
        "menu_language": "Language",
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
        "menu_language": "Dil",
        "fault_title": "Adaptör arızalı",
        "fault_body": "Şarj sürekli takılıp çıkıyor. Kabloyu ve adaptörü kontrol et, "
                      "yoksa bilgisayar aniden kapanabilir.",
        "unplug_title": "Fiş çıktı, pilde kaldın",
        "unplug_body": "Şarj cihazı çıkarıldı, bilgisayar şu an pilde çalışıyor. "
                       "Batarya yıpranmışsa her an kapanabilir.",
    },
    "es": {
        "tray_tip": "Charger Guard",
        "menu_test_fault": "Prueba: fallo del cargador",
        "menu_test_unplug": "Prueba: cargador desconectado",
        "menu_quit": "Salir",
        "menu_language": "Idioma",
        "fault_title": "Fallo del cargador",
        "fault_body": "La corriente se conecta y se desconecta constantemente. Revisa el cable "
                      "y el adaptador o el equipo podría apagarse sin aviso.",
        "unplug_title": "Cargador desconectado",
        "unplug_body": "Se desconectó el cargador y el equipo funciona con batería. Si la "
                       "batería está desgastada, podría apagarse en cualquier momento.",
    },
    "fr": {
        "tray_tip": "Charger Guard",
        "menu_test_fault": "Test : défaut du chargeur",
        "menu_test_unplug": "Test : chargeur débranché",
        "menu_quit": "Quitter",
        "menu_language": "Langue",
        "fault_title": "Défaut du chargeur",
        "fault_body": "L'alimentation se connecte et se déconnecte sans cesse. Vérifiez le "
                      "câble et l'adaptateur, sinon l'ordinateur risque de s'éteindre sans prévenir.",
        "unplug_title": "Chargeur débranché",
        "unplug_body": "Le chargeur a été débranché et l'ordinateur fonctionne sur batterie. "
                       "Si la batterie est usée, il peut s'éteindre à tout moment.",
    },
    "de": {
        "tray_tip": "Charger Guard",
        "menu_test_fault": "Test: Ladegerät-Störung",
        "menu_test_unplug": "Test: Ladegerät getrennt",
        "menu_quit": "Beenden",
        "menu_language": "Sprache",
        "fault_title": "Ladegerät-Störung",
        "fault_body": "Die Stromversorgung wird ständig getrennt und wieder verbunden. Prüfe "
                      "Kabel und Netzteil, sonst kann sich der Computer ohne Vorwarnung ausschalten.",
        "unplug_title": "Ladegerät getrennt",
        "unplug_body": "Das Ladegerät wurde getrennt, der Computer läuft jetzt im Akkubetrieb. "
                       "Ist der Akku verschlissen, kann er jederzeit ausgehen.",
    },
    "pt": {
        "tray_tip": "Charger Guard",
        "menu_test_fault": "Teste: falha do carregador",
        "menu_test_unplug": "Teste: carregador desconectado",
        "menu_quit": "Sair",
        "menu_language": "Idioma",
        "fault_title": "Falha no carregador",
        "fault_body": "A energia fica conectando e desconectando. Verifique o cabo e o "
                      "adaptador, ou o computador pode desligar sem aviso.",
        "unplug_title": "Carregador desconectado",
        "unplug_body": "O carregador foi desconectado e o computador está usando a bateria. "
                       "Se a bateria estiver gasta, ele pode desligar a qualquer momento.",
    },
    "it": {
        "tray_tip": "Charger Guard",
        "menu_test_fault": "Test: guasto al caricabatterie",
        "menu_test_unplug": "Test: caricabatterie scollegato",
        "menu_quit": "Esci",
        "menu_language": "Lingua",
        "fault_title": "Guasto al caricabatterie",
        "fault_body": "L'alimentazione continua a collegarsi e scollegarsi. Controlla il cavo "
                      "e l'alimentatore, altrimenti il computer potrebbe spegnersi senza preavviso.",
        "unplug_title": "Caricabatterie scollegato",
        "unplug_body": "Il caricabatterie è stato scollegato e il computer è alimentato a "
                       "batteria. Se la batteria è usurata, potrebbe spegnersi in qualsiasi momento.",
    },
    "ru": {
        "tray_tip": "Charger Guard",
        "menu_test_fault": "Тест: сбой зарядки",
        "menu_test_unplug": "Тест: зарядка отключена",
        "menu_quit": "Выход",
        "menu_language": "Язык",
        "fault_title": "Сбой зарядного устройства",
        "fault_body": "Питание постоянно подключается и отключается. Проверьте кабель и "
                      "адаптер, иначе компьютер может внезапно выключиться.",
        "unplug_title": "Зарядка отключена",
        "unplug_body": "Зарядное устройство отключено, компьютер работает от батареи. Если "
                       "батарея изношена, он может выключиться в любой момент.",
    },
    "zh": {
        "tray_tip": "Charger Guard",
        "menu_test_fault": "测试：充电器故障",
        "menu_test_unplug": "测试：充电器已拔出",
        "menu_quit": "退出",
        "menu_language": "语言",
        "fault_title": "充电器故障",
        "fault_body": "电源一直在反复连接和断开。请检查电源线和适配器，"
                      "否则电脑可能会在没有任何提示的情况下关机。",
        "unplug_title": "充电器已拔出",
        "unplug_body": "充电器已断开，电脑正在使用电池供电。如果电池已经老化，电脑可能随时关机。",
    },
    "ja": {
        "tray_tip": "Charger Guard",
        "menu_test_fault": "テスト：充電器の不具合",
        "menu_test_unplug": "テスト：充電器が外れた",
        "menu_quit": "終了",
        "menu_language": "言語",
        "fault_title": "充電器の不具合",
        "fault_body": "電源の接続と切断が繰り返されています。ケーブルとアダプターを確認してください。"
                      "そのままだと、パソコンが突然シャットダウンする可能性があります。",
        "unplug_title": "充電器が外れました",
        "unplug_body": "充電器が外れ、バッテリー駆動に切り替わりました。"
                       "バッテリーが劣化している場合、いつシャットダウンしてもおかしくありません。",
    },
    "ko": {
        "tray_tip": "Charger Guard",
        "menu_test_fault": "테스트: 충전기 오류",
        "menu_test_unplug": "테스트: 충전기 분리됨",
        "menu_quit": "종료",
        "menu_language": "언어",
        "fault_title": "충전기 오류",
        "fault_body": "전원이 계속 연결되었다 끊어지고 있습니다. 케이블과 어댑터를 확인하세요. "
                      "그렇지 않으면 컴퓨터가 예고 없이 꺼질 수 있습니다.",
        "unplug_title": "충전기 분리됨",
        "unplug_body": "충전기가 분리되어 배터리로 작동 중입니다. "
                       "배터리가 노후했다면 언제든 꺼질 수 있습니다.",
    },
    "hi": {
        "tray_tip": "Charger Guard",
        "menu_test_fault": "परीक्षण: चार्जर में खराबी",
        "menu_test_unplug": "परीक्षण: चार्जर निकाला गया",
        "menu_quit": "बंद करें",
        "menu_language": "भाषा",
        "fault_title": "चार्जर में खराबी",
        "fault_body": "बिजली बार-बार जुड़ और कट रही है। केबल और एडेप्टर जाँचें, "
                      "वरना कंप्यूटर बिना चेतावनी के बंद हो सकता है।",
        "unplug_title": "चार्जर निकल गया",
        "unplug_body": "चार्जर निकाल दिया गया है और कंप्यूटर बैटरी पर चल रहा है। "
                       "अगर बैटरी घिस चुकी है, तो यह कभी भी बंद हो सकता है।",
    },
    "ar": {
        "tray_tip": "Charger Guard",
        "menu_test_fault": "اختبار: عطل الشاحن",
        "menu_test_unplug": "اختبار: فصل الشاحن",
        "menu_quit": "إنهاء",
        "menu_language": "اللغة",
        "fault_title": "عطل في الشاحن",
        "fault_body": "يتصل التيار وينقطع باستمرار. تحقق من الكابل والمحوّل، "
                      "وإلا فقد يتوقف الكمبيوتر عن العمل دون تحذير.",
        "unplug_title": "تم فصل الشاحن",
        "unplug_body": "تم فصل الشاحن ويعمل الكمبيوتر الآن على البطارية. "
                       "إذا كانت البطارية متهالكة فقد يتوقف في أي لحظة.",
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
