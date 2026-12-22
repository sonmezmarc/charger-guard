"""Charger Guard - alert UI.

Started on demand by charger_guard.pyw. When the alert is dismissed the whole process exits,
so this UI (and Qt) uses no RAM or CPU while nothing is wrong.
Usage: charger_guard_ui.pyw fault|unplug
"""
import ctypes
import math
import random
import sys
import time
import winsound

from PyQt6.QtCore import (QEasingCurve, QPointF, QPropertyAnimation, QRect, QRectF, Qt,
                          QTimer, QVariantAnimation, pyqtSignal)
from PyQt6.QtGui import (QBrush, QColor, QFont, QLinearGradient, QPainter, QPalette, QPen,
                         QPixmap, QPolygonF, QRadialGradient)
from PyQt6.QtWidgets import QApplication, QLabel, QVBoxLayout, QWidget

import i18n

# Dark, macOS-flavoured palette
BG, BORDER = "#1e1e1e", "#3a3a3c"
TEXT, SUBTEXT = "#f2f2f7", "#98989d"
LAMP_YELLOW = QColor("#ffd60a")
RED, GREEN = QColor("#ff453a"), QColor("#30d158")

FONT = ["SF Pro Text", "Segoe UI Variable Text", "Segoe UI"]


def is_single_instance():
    k = ctypes.windll.kernel32
    k.CreateMutexW(None, False, "Local\\ChargerGuardUIMutex")
    return k.GetLastError() != 183  # ERROR_ALREADY_EXISTS


def render_cached(w, h, dpr, draw):
    """Render a static layer once into a pixmap."""
    pm = QPixmap(int(w * dpr), int(h * dpr))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    draw(p)
    p.end()
    return pm


def mix(a, b, x):
    return QColor(int(a.red() + (b.red() - a.red()) * x),
                  int(a.green() + (b.green() - a.green()) * x),
                  int(a.blue() + (b.blue() - a.blue()) * x))


# ---------------------------------------------------------------- Desk lamp
class DeskLamp(QWidget):
    """A glowing desk lamp that flickers now and then (lightweight animation)."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(260, 170)
        self.t0 = time.time()
        self.glow = 1.0
        self._drawn_glow = -1.0
        self.steady = False
        self.flicker_end = 0.0
        self.next_flicker = self.t0 + 1.0
        self.flicker_last = 0.0
        self._static = None
        self.timer = QTimer(self, interval=50, timeout=self.tick)  # 20 fps is plenty

    def showEvent(self, e):
        self.timer.start()

    def hideEvent(self, e):
        self.timer.stop()

    def steady_on(self):
        """Stop flickering and shine steadily (power is back)."""
        self.steady = True

    def tick(self):
        t = time.time()
        if self.steady:
            self.glow += (1.0 - self.glow) * 0.3
        elif t < self.flicker_end:
            if t - self.flicker_last > 0.05:
                self.flicker_last = t
                self.glow = random.choice([0.12, 0.2, 1.0, 0.6])
        else:
            if t >= self.next_flicker:
                self.flicker_end = t + random.uniform(0.3, 0.6)
                self.next_flicker = self.flicker_end + random.uniform(1.2, 2.6)
            self.glow = 0.9 + 0.1 * math.sin((t - self.t0) * 3)
        if abs(self.glow - self._drawn_glow) < 0.025:
            return  # change is invisible: skip the repaint (saves CPU)
        self._drawn_glow = self.glow
        self.update()

    @staticmethod
    def _draw_static(p):
        p.translate(24, 0)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#48484a"))
        p.drawRoundedRect(QRectF(38, 150, 66, 9), 4, 4)                      # base
        p.setPen(QPen(QColor("#8e8e93"), 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(QPointF(70, 150), QPointF(52, 102))                       # lower arm
        p.drawLine(QPointF(52, 102), QPointF(92, 56))                        # upper arm
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#c7c7cc"))
        p.drawEllipse(QPointF(52, 102), 5, 5)                                # joints
        p.drawEllipse(QPointF(70, 150), 4, 4)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        k = self.glow
        if self._static is None:
            self._static = render_cached(260, 170, self.devicePixelRatioF(), self._draw_static)
        p.translate(24, 0)
        p.setPen(Qt.PenStyle.NoPen)

        # light pool on the floor (where the cone meets it, x ~ 152)
        pool = QRadialGradient(QPointF(152, 150), 62)
        c = QColor(LAMP_YELLOW); c.setAlphaF(0.30 * k)
        z = QColor(LAMP_YELLOW); z.setAlpha(0)
        pool.setColorAt(0, c); pool.setColorAt(1, z)
        p.setBrush(QBrush(pool))
        p.drawEllipse(QPointF(152, 150), 62, 13)

        # base + arms (cached)
        p.translate(-24, 0)
        p.drawPixmap(0, 0, self._static)
        p.translate(24, 0)

        # lamp head: rotated coordinate system
        p.save()
        p.setClipRect(QRectF(-30, 0, 300, 152))  # light ends at the floor
        p.translate(92, 56)
        p.rotate(-32)                            # head points down and to the right

        cone = QLinearGradient(0, 18, 0, 125)
        a = QColor(LAMP_YELLOW); a.setAlphaF(0.32 * k)
        b = QColor(LAMP_YELLOW); b.setAlphaF(0.08 * k)
        cone.setColorAt(0, a); cone.setColorAt(1, b)
        p.setBrush(QBrush(cone))
        p.drawPolygon(QPolygonF([QPointF(-20, 18), QPointF(20, 18),
                                 QPointF(60, 125), QPointF(-60, 125)]))

        glow = QRadialGradient(QPointF(0, 20), 46)
        g1 = QColor(255, 240, 170); g1.setAlphaF(0.95 * k)
        g2 = QColor(LAMP_YELLOW); g2.setAlphaF(0.30 * k)
        g3 = QColor(LAMP_YELLOW); g3.setAlpha(0)
        glow.setColorAt(0, g1); glow.setColorAt(0.35, g2); glow.setColorAt(1, g3)
        p.setBrush(QBrush(glow))
        p.drawEllipse(QPointF(0, 20), 46, 46)

        bulb = QColor(255, 250, 215); bulb.setAlphaF(0.35 + 0.65 * k)
        p.setBrush(bulb)
        p.drawEllipse(QPointF(0, 19), 7, 7)

        p.setBrush(QColor("#ff9f0a"))                                        # shade
        p.drawPolygon(QPolygonF([QPointF(-9, -14), QPointF(9, -14),
                                 QPointF(24, 14), QPointF(-24, 14)]))
        p.setBrush(QColor(255, 255, 255, 40))                                # highlight
        p.drawPolygon(QPolygonF([QPointF(-9, -14), QPointF(-2, -14),
                                 QPointF(-8, 14), QPointF(-24, 14)]))
        p.restore()
        p.end()


# ---------------------------------------------------------------- Breaker switch
class BreakerSwitch(QWidget):
    """A tripped circuit breaker: the lever starts DOWN; clicking flips it UP, LED turns green."""
    pressed = pyqtSignal()
    W, H = 104, 144           # widget size (includes room for the outer shadow)
    OX, OY = 8, 4             # housing offset inside the widget
    GW, GH = 88, 128          # housing size
    LEVER_UP, LEVER_DOWN = 36.0, 70.0
    LED = QPointF(44, 17)     # LED centre in housing coordinates

    def __init__(self):
        super().__init__()
        self.setFixedSize(self.W, self.H)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.raised = False
        self._x = 0.0   # 0 = lever down (tripped), 1 = lever up (on)
        self.t0 = time.time()
        self._static = None
        self.f_io = QFont(); self.f_io.setFamilies(FONT)
        self.f_io.setPixelSize(10); self.f_io.setWeight(QFont.Weight.Bold)
        self.anim = QVariantAnimation(self)
        self.anim.setDuration(260)
        self.anim.setEasingCurve(QEasingCurve.Type.OutBack)  # snaps into place with a tiny bounce
        self.anim.valueChanged.connect(self._set)
        self.anim.finished.connect(self._on_anim_finished)
        self.pulse = QTimer(self, interval=80, timeout=self._on_pulse)
        self.led_region = QRect(int(self.OX + self.LED.x() - 18), int(self.OY + self.LED.y() - 18),
                                36, 36)

    def showEvent(self, e):
        self.pulse.start()

    def hideEvent(self, e):
        self.pulse.stop()

    def _on_pulse(self):
        if self.anim.state() != QVariantAnimation.State.Running:
            self.update(self.led_region)  # repaint only the LED area

    def _set(self, v):
        self._x = float(v)
        self.update()

    def _on_anim_finished(self):
        self.pulse.stop()   # steady green from here on, no more pulsing
        self.update()

    def raise_lever(self):
        self.raised = True
        self.anim.stop()
        self.anim.setStartValue(self._x)
        self.anim.setEndValue(1.0)
        self.anim.start()

    def mousePressEvent(self, e):
        if not self.raised:
            self.pressed.emit()

    # --- static layer: shadow, housing, edge shading, screws, slot, LED bezel
    def _draw_static(self, p):
        GW, GH = self.GW, self.GH
        p.translate(self.OX, self.OY)
        p.setPen(Qt.PenStyle.NoPen)

        for i in range(10, 0, -1):                                           # soft outer shadow
            p.setBrush(QColor(0, 0, 0, 9))
            p.drawRoundedRect(QRectF(-i, -i + 4, GW + 2 * i, GH + 2 * i), 15 + i, 15 + i)

        body = QLinearGradient(0, 0, 0, GH)
        body.setColorAt(0, QColor("#4a4a4d")); body.setColorAt(1, QColor("#242426"))
        p.setBrush(QBrush(body))
        p.drawRoundedRect(QRectF(0, 0, GW, GH), 15, 15)

        # edge shading: lit from the top-left, darker towards the bottom-right
        edge = QLinearGradient(0, 0, GW, GH)
        edge.setColorAt(0, QColor(255, 255, 255, 70)); edge.setColorAt(0.5, QColor(0, 0, 0, 0))
        edge.setColorAt(1, QColor(0, 0, 0, 120))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QBrush(edge), 3))
        p.drawRoundedRect(QRectF(1.5, 1.5, GW - 3, GH - 3), 13.5, 13.5)
        p.setPen(QPen(QColor(0, 0, 0, 160), 1))                              # outline
        p.drawRoundedRect(QRectF(0.5, 0.5, GW - 1, GH - 1), 14.5, 14.5)

        for cx, cy in ((12, 12), (GW - 12, 12), (12, GH - 12), (GW - 12, GH - 12)):  # screws
            screw = QRadialGradient(QPointF(cx - 1, cy - 1), 5)
            screw.setColorAt(0, QColor("#8e8e93")); screw.setColorAt(1, QColor("#48484a"))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QBrush(screw))
            p.drawEllipse(QPointF(cx, cy), 4, 4)
            p.setPen(QPen(QColor("#1c1c1e"), 1.2))
            p.drawLine(QPointF(cx - 2.4, cy + 0.8), QPointF(cx + 2.4, cy - 0.8))

        slot = QRectF(20, 32, 48, 78)                                        # recessed slot
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(255, 255, 255, 34))                                # bottom lip light
        p.drawRoundedRect(slot.translated(0, 1.2), 11, 11)
        inner = QLinearGradient(0, slot.top(), 0, slot.bottom())
        inner.setColorAt(0, QColor("#060607")); inner.setColorAt(1, QColor("#1a1a1c"))
        p.setBrush(QBrush(inner))
        p.drawRoundedRect(slot, 11, 11)
        top = QLinearGradient(0, slot.top(), 0, slot.top() + 26)             # inner top shadow
        top.setColorAt(0, QColor(0, 0, 0, 170)); top.setColorAt(1, QColor(0, 0, 0, 0))
        p.setBrush(QBrush(top))
        p.drawRoundedRect(QRectF(slot.left(), slot.top(), slot.width(), 26), 11, 11)

        p.setBrush(QColor("#111113"))                                        # LED bezel
        p.drawEllipse(self.LED, 7, 7)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 40), 1))
        p.drawEllipse(self.LED, 7, 7)

    def paintEvent(self, e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self._static is None:
            self._static = render_cached(self.W, self.H, self.devicePixelRatioF(),
                                         self._draw_static)
        p.drawPixmap(0, 0, self._static)

        x = max(0.0, min(1.0, self._x))
        t = time.time() - self.t0
        # tripped: red LED gently breathes; restored: steady green
        breath = 0.5 + 0.5 * math.sin(t * 4.0)
        strength = x * 1.0 + (1 - x) * (0.55 + 0.45 * breath)
        led = mix(RED, GREEN, x)

        p.translate(self.OX, self.OY)

        # LED: a crisp dot with a soft glow around it
        halo = QRadialGradient(self.LED, 17)
        for pos, alpha in ((0.0, 0.50), (0.25, 0.26), (0.55, 0.08), (1.0, 0.0)):
            c = QColor(led); c.setAlphaF(alpha * strength)
            halo.setColorAt(pos, c)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(halo))
        p.drawEllipse(self.LED, 17, 17)
        p.setBrush(led)
        p.drawEllipse(self.LED, 4.2, 4.2)
        p.setBrush(QColor(255, 255, 255, int(110 * (0.6 + 0.4 * strength))))  # tiny specular
        p.drawEllipse(QPointF(self.LED.x() - 1.2, self.LED.y() - 1.4), 1.4, 1.4)

        # I / O marks (the one not covered by the lever is visible)
        p.setFont(self.f_io)
        p.setPen(QColor("#8e8e93") if x < 0.5 else QColor("#4a4a4d"))
        p.drawText(QRectF(20, 38, 48, 14), Qt.AlignmentFlag.AlignCenter, "I")
        p.setPen(QColor("#ff6961") if x < 0.5 else QColor("#8e8e93"))
        p.drawText(QRectF(20, 90, 48, 14), Qt.AlignmentFlag.AlignCenter, "O")

        # lever (up = on, down = tripped)
        y = self.LEVER_DOWN + (self.LEVER_UP - self.LEVER_DOWN) * x
        kx, kw, kh = 25, 38, 38
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(0, 0, 0, 120))
        p.drawRoundedRect(QRectF(kx + 1, y + 3, kw, kh), 9, 9)               # drop shadow
        lever = QLinearGradient(kx, 0, kx + kw, 0)                           # cylindrical look
        lever.setColorAt(0.0, QColor("#8e8e93")); lever.setColorAt(0.3, QColor("#f5f5f7"))
        lever.setColorAt(0.7, QColor("#d1d1d6")); lever.setColorAt(1.0, QColor("#7c7c80"))
        p.setBrush(QBrush(lever))
        p.drawRoundedRect(QRectF(kx, y, kw, kh), 9, 9)
        shade = QLinearGradient(0, y, 0, y + kh)                             # top light, bottom shade
        shade.setColorAt(0, QColor(255, 255, 255, 40)); shade.setColorAt(0.6, QColor(0, 0, 0, 0))
        shade.setColorAt(1, QColor(0, 0, 0, 70))
        p.setBrush(QBrush(shade))
        p.drawRoundedRect(QRectF(kx, y, kw, kh), 9, 9)
        p.setBrush(led)                                                      # coloured stripe
        p.drawRoundedRect(QRectF(kx + 8, y + 5, kw - 16, 3.5), 1.75, 1.75)
        p.setBrush(QColor(0, 0, 0, 45))                                      # grip lines
        for i in range(3):
            p.drawRoundedRect(QRectF(kx + 8, y + 16 + i * 5.5, kw - 16, 2.2), 1.1, 1.1)
        p.end()


# ---------------------------------------------------------------- Alert window
class AlertWindow(QWidget):
    MARGINS = (40, 30, 40, 50)  # left, top, right, bottom (room for the shadow)

    def __init__(self, title, message):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint |
                            Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.Tool)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(*self.MARGINS)
        self.card = QWidget()           # layout container only; the card is painted in paintEvent
        outer.addWidget(self.card)

        lay = QVBoxLayout(self.card)
        lay.setContentsMargins(34, 26, 34, 30)
        lay.setSpacing(0)
        self._shrink_pm = None
        self._bg = None
        self._scale = 1.0
        self.lamp = DeskLamp()
        lay.addWidget(self.lamp, alignment=Qt.AlignmentFlag.AlignHCenter)

        lay.addSpacing(6)
        lay.addWidget(self._label(title, 22, TEXT, QFont.Weight.DemiBold))
        msg = self._label(message, 14, SUBTEXT, QFont.Weight.Normal)
        msg.setWordWrap(True); msg.setFixedWidth(340)
        lay.addSpacing(8); lay.addWidget(msg, alignment=Qt.AlignmentFlag.AlignHCenter)

        self.switch = BreakerSwitch()
        self.switch.pressed.connect(self.dismiss)
        lay.addSpacing(14); lay.addWidget(self.switch, alignment=Qt.AlignmentFlag.AlignHCenter)

        self.adjustSize()
        self.setFixedSize(self.size())
        screen = QApplication.primaryScreen().availableGeometry()
        self.move(screen.center().x() - self.width() // 2,
                  screen.center().y() - self.height() // 2)

        self.beep = QTimer(self, interval=1500, timeout=lambda: winsound.MessageBeep(
            winsound.MB_ICONEXCLAMATION))
        self._dismissing = False

    @staticmethod
    def _label(text, px, color, weight):
        label = QLabel(text)
        f = QFont(); f.setFamilies(FONT); f.setPixelSize(px); f.setWeight(weight)
        label.setFont(f)
        pal = label.palette(); pal.setColor(QPalette.ColorRole.WindowText, QColor(color))
        label.setPalette(pal)
        label.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        return label

    def _make_background(self):
        """Shadow + card, rendered once (no live blur effect -> very little CPU)."""
        left, top, right, bottom = self.MARGINS
        card = QRectF(left, top, self.width() - left - right, self.height() - top - bottom)

        def draw(p):
            p.setPen(Qt.PenStyle.NoPen)
            for i in range(26, 0, -1):
                p.setBrush(QColor(0, 0, 0, 5))
                p.drawRoundedRect(card.adjusted(-i, -i, i, i).translated(0, 12), 16 + i, 16 + i)
            p.setBrush(QColor(BG))
            p.setPen(QPen(QColor(BORDER), 1))
            p.drawRoundedRect(card.adjusted(0.5, 0.5, -0.5, -0.5), 16, 16)
        return render_cached(self.width(), self.height(), self.devicePixelRatioF(), draw)

    def present(self):
        self.setWindowOpacity(0)
        self.show()
        self.raise_(); self.activateWindow()
        self.fade_in = QPropertyAnimation(self, b"windowOpacity", self)
        self.fade_in.setDuration(220); self.fade_in.setStartValue(0.0); self.fade_in.setEndValue(1.0)
        self.fade_in.setEasingCurve(QEasingCurve.Type.OutCubic)
        self.fade_in.start()
        winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
        self.beep.start()

    def dismiss(self):
        if self._dismissing:
            return
        self._dismissing = True
        self.beep.stop()
        self.switch.raise_lever()    # breaker flips back on: power is restored
        self.lamp.steady_on()        # the lamp stops flickering
        QTimer.singleShot(500, self._shrink)  # half a second later the window shrinks away

    def _shrink(self):
        self._shrink_pm = self.grab()
        self.card.hide()
        self.shrink_anim = QVariantAnimation(self)
        self.shrink_anim.setDuration(280)
        self.shrink_anim.setStartValue(1.0); self.shrink_anim.setEndValue(0.0)
        self.shrink_anim.setEasingCurve(QEasingCurve.Type.InCubic)
        self.shrink_anim.valueChanged.connect(self._set_scale)
        self.shrink_anim.finished.connect(self.close)
        self.shrink_anim.start()

    def _set_scale(self, v):
        self._scale = float(v)
        self.update()

    def paintEvent(self, e):
        p = QPainter(self)
        if self._shrink_pm is not None:
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            s = self._scale
            p.setOpacity(min(1.0, s * 1.6))
            p.translate(self.width() / 2, self.height() / 2)
            p.scale(s, s)
            p.drawPixmap(int(-self.width() / 2), int(-self.height() / 2), self._shrink_pm)
        else:
            if self._bg is None:
                self._bg = self._make_background()
            p.drawPixmap(0, 0, self._bg)
        p.end()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Escape, Qt.Key.Key_Space):
            self.dismiss()

    def closeEvent(self, e):
        self._shrink_pm = None
        self._bg = None
        super().closeEvent(e)
        QApplication.instance().quit()


def main():
    if not is_single_instance():
        return
    kind = sys.argv[1] if len(sys.argv) > 1 and sys.argv[1] in ("fault", "unplug") else "fault"
    app = QApplication(sys.argv)
    window = AlertWindow(i18n.t(f"{kind}_title"), i18n.t(f"{kind}_body"))
    window.present()
    sys.exit(app.exec())   # exits when the window closes


if __name__ == "__main__":
    main()
