#!/usr/bin/python3
"""Acetyl desktop timer for Ubuntu."""
import math
import shutil
import sys
import time
from pathlib import Path

from PyQt5.QtCore import QProcess, QSettings, Qt, QTimer, QRectF
from PyQt5.QtGui import QColor, QFont, QIcon, QPainter, QPen
from PyQt5.QtWidgets import (
    QApplication, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QMenu,
    QPushButton, QSlider, QSpinBox, QSystemTrayIcon, QVBoxLayout, QWidget,
)

INK, PAPER, ORANGE = "#1f201f", "#f7f6f0", "#fa521f"
ICON = str(Path(__file__).with_name("acetyl.svg"))
STYLE = """
QWidget { color: #1f201f; font-size: 15px; }
#home, QDialog, QMenu { background: #f7f6f0; }
#brand { font-size: 22px; font-weight: 600; }
#row { border-top: 1px solid #dcdcd6; }
#hint { font-size: 12px; color: #646460; }
QPushButton { border: none; padding: 7px 9px; border-radius: 9px; }
QPushButton:hover, QPushButton:focus { background: #e8e7e1; }
QPushButton::menu-indicator { width: 0; }
QMenu::item { padding: 7px 20px; }
QMenu::item:selected { background: #deded7; }
QMenu::separator { height: 1px; background: #dcdcd6; }
#primary { background: #1f201f; color: #f7f6f0; font-weight: 600; font-size: 16px; border-radius: 14px; }
#primary:hover, #primary:focus { background: #383936; }
#overlay { background: #1f201f; }
#overlay QLabel { color: #f7f6f0; font-size: 18px; }
#overlay #title { font-size: 52px; font-weight: 600; }
#dismiss { background: #f7f6f0; color: #1f201f; border-radius: 22px; font-weight: 600; }
#dismiss:hover { background: #deded7; }
QSpinBox { color: #1f201f; background: white; padding: 5px; }
"""


def now():
    # CLOCK_BOOTTIME counts suspend time and ignores wall clock corrections.
    if hasattr(time, "CLOCK_BOOTTIME"):
        return time.clock_gettime(time.CLOCK_BOOTTIME)
    return time.monotonic()


def button(text, action, name=""):
    b = QPushButton(text)
    b.setObjectName(name)
    b.clicked.connect(action)
    b.setCursor(Qt.PointingHandCursor)
    return b


class Duration(QWidget):
    def __init__(self, settings, name, unit, limit):
        super().__init__()
        self.setObjectName("row")
        self.setAttribute(Qt.WA_StyledBackground)
        self.settings, self.name, self.unit, self.limit = settings, name, unit, limit
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(QLabel(name))
        row.addStretch()
        self.selector = QPushButton()
        self.selector.setAccessibleName(name)
        self.selector.setCursor(Qt.PointingHandCursor)
        row.addWidget(self.selector)
        self.setFixedHeight(56)
        self.menu = QMenu(self.selector)
        self.selector.setMenu(self.menu)
        self.menu.aboutToShow.connect(self.populate)
        self.select(settings.value(unit, 60, type=int))

    def title(self, n):
        if self.unit == "seconds" and n % 60:
            return f"{n} sec"
        return f"{n // 60 if self.unit == 'seconds' else n} min"

    def select(self, n):
        self.value = n if 1 <= n <= self.limit else 60
        self.settings.setValue(self.unit, self.value)
        self.selector.setText("▾   " + self.title(self.value))

    def populate(self):
        self.menu.clear()
        for n in sorted({30, 45, 60, 90, self.value}):
            action = self.menu.addAction(self.title(n))
            action.setCheckable(True)
            action.setChecked(n == self.value)
            action.triggered.connect(lambda checked, v=n: self.select(v))
        self.menu.addSeparator()
        self.menu.addAction("Custom…", self.custom)

    def custom(self):
        dialog = QDialog(self)
        dialog.setWindowTitle(self.name)
        box = QVBoxLayout(dialog)
        box.setContentsMargins(20, 16, 20, 16)
        box.setSpacing(14)
        spin = QSpinBox()
        spin.setSuffix(" " + self.unit)
        slider = QSlider(Qt.Horizontal)
        slider.setMinimumWidth(235)
        for control in (spin, slider):
            control.setRange(1, self.limit)
            control.setValue(self.value)
            box.addWidget(control)
        slider.valueChanged.connect(spin.setValue)
        spin.valueChanged.connect(slider.setValue)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Ok).setText("Set")
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        box.addWidget(buttons)
        spin.selectAll()
        if dialog.exec_():
            self.select(spin.value())
        dialog.deleteLater()


class Dial(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(220, 220)
        self.clock, self.state, self.fraction = "", "", 0

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(110, 110)
        for i in range(120):
            major = i % 10 == 0
            color = ORANGE if i < self.fraction * 120 else ("#555650" if major else "#bfbfb9")
            p.setPen(QPen(QColor(color), 1.6 if major else 1))
            p.drawLine(0, -108, 0, -94 if major else -102)
            p.rotate(3)
        p.setPen(QColor(INK))
        for text, size, offset in [(self.clock, 43, 0), (self.state, 12, 42)]:
            font = QFont()
            font.setPixelSize(size)
            font.setWeight(QFont.DemiBold)
            p.setFont(font)
            p.drawText(QRectF(-110, offset - 30, 220, 60), Qt.AlignCenter, text)


class Overlay(QWidget):
    def __init__(self, owner, screen, gaze, target):
        flags = Qt.Window | Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint
        super().__init__(None, flags)
        self.owner, self.gaze, self.target = owner, gaze, target
        self.setObjectName("overlay")
        self.setAttribute(Qt.WA_StyledBackground)
        self.setWindowTitle("Acetyl" if gaze else "Time’s up")
        self.winId()
        self.windowHandle().setScreen(screen)
        self.setGeometry(screen.geometry())
        if gaze:
            self.setCursor(Qt.BlankCursor)
        else:
            box = QVBoxLayout(self)
            box.setSpacing(16)
            box.addStretch()
            mark = QLabel("✓")
            mark.setStyleSheet("color: #fa521f; font-size: 40px;")
            title = QLabel("Time’s up")
            title.setObjectName("title")
            detail = QLabel(f"Your {owner.work.value}-minute work session is complete.")
            dismiss = button("Dismiss", owner.reset, "dismiss")
            dismiss.setFixedSize(148, 44)
            for item in (mark, title, detail):
                box.addWidget(item, 0, Qt.AlignCenter)
            box.addSpacing(16)
            box.addWidget(dismiss, 0, Qt.AlignCenter)
            box.addStretch()

    def paintEvent(self, event):
        if not self.gaze or not self.target:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(self.width() / 2, self.height() / 2)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(PAPER))
        p.drawEllipse(-12, -12, 24, 24)
        p.fillRect(-1, -12, 2, 24, QColor(INK))
        p.fillRect(-12, -1, 24, 2, QColor(INK))
        p.setBrush(QColor(INK))
        p.drawEllipse(-6, -6, 12, 12)
        p.setBrush(QColor(PAPER))
        p.drawEllipse(-3, -3, 6, 6)

    def keyPressEvent(self, event):
        if event.isAutoRepeat():
            return
        if event.key() == Qt.Key_Escape:
            self.owner.reset()
        elif self.gaze and event.key() == Qt.Key_Space:
            self.owner.start_work(now())

    def closeEvent(self, event):
        event.ignore()
        self.owner.reset()


class Acetyl(QWidget):
    def __init__(self, settings):
        super().__init__()
        self.setObjectName("home")
        self.setAttribute(Qt.WA_StyledBackground)
        self.settings = settings
        self.overlays = []
        self.phase = "ready"
        self.sound = settings.value("sound", True, type=bool)
        self.setWindowTitle("Acetyl")
        box = QVBoxLayout(self)
        box.setContentsMargins(32, 14, 32, 20)
        box.setSpacing(0)
        header = QHBoxLayout()
        brand = QLabel('<span style="color:#fa521f;font-size:13px">●</span> Acetyl')
        brand.setObjectName("brand")
        header.addWidget(brand)
        header.addStretch()
        self.audio = button("", self.toggle_sound)
        header.addWidget(self.audio)
        self.sound_icon()
        box.addLayout(header)
        box.addStretch()
        self.fix = Duration(settings, "Fixation", "seconds", 120)
        self.work = Duration(settings, "Work", "minutes", 240)
        box.addWidget(self.fix)
        box.addWidget(self.work)
        self.rule = QWidget()
        self.rule.setFixedHeight(1)
        self.rule.setStyleSheet("background: #dcdcd6;")
        box.addWidget(self.rule)
        self.dial = Dial()
        box.addWidget(self.dial, 0, Qt.AlignCenter)
        self.end = button("End session", self.reset)
        box.addWidget(self.end)
        box.addStretch()
        self.primary = button("Start session   →", self.action, "primary")
        self.primary.setFixedHeight(50)
        box.addWidget(self.primary)
        self.hint = QLabel("Esc to cancel fixation  ·  Space to skip")
        self.hint.setObjectName("hint")
        self.hint.setAlignment(Qt.AlignCenter)
        self.hint.setContentsMargins(0, 12, 0, 0)
        box.addWidget(self.hint)
        self.tray = QSystemTrayIcon(QIcon(ICON), self)
        menu = QMenu(self)
        self.status = menu.addAction("Acetyl", self.reveal)
        menu.addAction("Quit Acetyl", QApplication.quit)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self.reveal)
        self.tray.messageClicked.connect(self.reveal)
        self.layout_mode(False)
        app = QApplication.instance()
        app.screenAdded.connect(self.screens_changed)
        app.screenRemoved.connect(self.screens_changed)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)
        self.timer.setInterval(250)

    def layout_mode(self, active):
        for item in (self.fix, self.work, self.rule, self.hint):
            item.setVisible(not active)
        self.dial.setVisible(active)
        self.end.setVisible(active)
        self.setFixedSize(360, 436 if active else 300)

    def toggle_sound(self):
        self.sound = not self.sound
        self.settings.setValue("sound", self.sound)
        self.sound_icon()

    def sound_icon(self):
        self.audio.setIcon(QIcon.fromTheme("audio-volume-high" if self.sound else "audio-volume-muted",
                                           self.style().standardIcon(self.style().SP_MediaVolume if self.sound
                                                                     else self.style().SP_MediaVolumeMuted)))
        self.audio.setToolTip("Mute sounds" if self.sound else "Enable sounds")

    def chime(self, name):
        if self.sound:
            path = Path("/usr/share/sounds/freedesktop/stereo") / (name + ".oga")
            if path.exists() and shutil.which("paplay"):
                QProcess.startDetached("paplay", [str(path)])
            else:
                QApplication.beep()

    def action(self):
        t = now()
        if self.phase == "ready":
            self.phase = "gaze"
            self.deadline = t + self.fix.value
            self.focus_screen = self.screen().name()
            self.cover()
            self.hide()
            self.timer.start()
        elif self.phase == "work":
            if t >= self.deadline:
                self.finish()
                return
            self.held = self.deadline - t
            self.phase = "paused"
            self.primary.setText("Resume")
            self.tick()
            self.timer.stop()
        elif self.phase == "paused":
            self.deadline = t + self.held
            self.phase = "work"
            self.primary.setText("Pause")
            self.timer.start()
            self.tick()

    def clear_overlays(self):
        for panel in self.overlays:
            panel.hide()
            panel.deleteLater()
        self.overlays.clear()

    def screens_changed(self, screen):
        if self.phase in ("gaze", "done"):
            QTimer.singleShot(0, self.cover)

    def cover(self):
        if self.phase not in ("gaze", "done"):
            return
        self.clear_overlays()
        screens = QApplication.screens()
        if not screens:
            return
        focus = next((s for s in screens if s.name() == self.focus_screen), screens[0])
        for screen in screens:
            panel = Overlay(self, screen, self.phase == "gaze", screen == focus)
            self.overlays.append(panel)
            panel.showFullScreen()
        self.reveal()

    def reveal(self):
        if self.overlays:
            panel = next(w for w in self.overlays if w.target)
        else:
            panel = self
            self.showNormal()
        panel.raise_()
        panel.activateWindow()

    def start_work(self, start):
        self.clear_overlays()
        self.phase = "work"
        self.deadline = start + self.work.value * 60
        self.layout_mode(True)
        self.primary.setText("Pause")
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray.show()
        self.showMinimized()
        if now() < self.deadline:
            self.chime("message")
        self.tick()

    def tick(self):
        t = now()
        if self.phase == "gaze" and t >= self.deadline:
            self.start_work(self.deadline)
            return
        if self.phase not in ("work", "paused"):
            return
        left = self.held if self.phase == "paused" else self.deadline - t
        if left <= 0:
            self.finish()
            return
        minutes, seconds = divmod(math.ceil(left), 60)
        self.dial.clock = f"{minutes:02}:{seconds:02}"
        self.dial.state = self.phase.upper()
        self.dial.fraction = 1 - left / (self.work.value * 60)
        self.dial.update()
        title = f"Acetyl · {self.dial.clock}" + (" · Paused" if self.phase == "paused" else "")
        self.setWindowTitle(title)
        self.status.setText(title)
        self.tray.setToolTip(title)

    def finish(self):
        self.timer.stop()
        self.phase = "done"
        self.status.setText("Time’s up")
        self.tray.setToolTip("Time’s up")
        self.hide()
        self.cover()
        self.chime("complete")
        if shutil.which("notify-send"):
            QProcess.startDetached("notify-send", ["--app-name=Acetyl", "--hint=boolean:suppress-sound:true",
                                                   "--icon=" + ICON, "Time’s up", "Your work session is complete."])

    def reset(self):
        self.timer.stop()
        self.clear_overlays()
        self.tray.hide()
        self.phase = "ready"
        self.layout_mode(False)
        self.primary.setText("Start session   →")
        self.setWindowTitle("Acetyl")
        self.reveal()

    def closeEvent(self, event):
        if self.phase in ("work", "paused"):
            event.ignore()
            self.showMinimized()
        else:
            event.accept()


if __name__ == "__main__":
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling)
    app = QApplication(sys.argv)
    app.setApplicationName("Acetyl")
    app.setDesktopFileName("acetyl")
    app.setWindowIcon(QIcon(ICON))
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    home = Acetyl(QSettings("Acetyl", "Acetyl"))
    home.show()
    sys.exit(app.exec_())
