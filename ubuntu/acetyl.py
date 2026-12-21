#!/usr/bin/python3
"""Acetyl desktop timer for Ubuntu."""
import math
import shutil
import sys
import time
from pathlib import Path

from PyQt5.QtCore import QProcess, QSettings, Qt, QTimer, QRectF, QUrl
from PyQt5.QtMultimedia import QSoundEffect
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
#rule { background: #dcdcd6; }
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


DARK = """
QWidget { color: #f7f6f0; }
#home, QDialog, QMenu { background: #1f201f; }
#row { border-top: 1px solid #424340; }
#rule, QMenu::separator { background: #424340; }
#hint { color: #b8b9b3; }
QPushButton:hover, QPushButton:focus, QMenu::item:selected { background: #383936; }
#primary { background: #f7f6f0; color: #1f201f; }
#primary:hover, #primary:focus { background: #deded7; }
QSpinBox { color: #f7f6f0; background: #343532; }
"""


def follow_theme(app):
    fallback = app.palette().window().color().lightness() < 128

    def apply(preference):
        dark = preference == "prefer-dark" or (not preference and fallback)
        app.setStyleSheet(STYLE + (DARK if dark else ""))

    apply("")
    if not shutil.which("gsettings"):
        return
    key = ["org.gnome.desktop.interface", "color-scheme"]
    reader = QProcess(app)
    reader.start("gsettings", ["get", *key])
    if reader.waitForFinished(1000) and reader.exitCode() == 0:
        apply(bytes(reader.readAllStandardOutput()).decode().strip().strip("'"))
        watcher = QProcess(app)

        def changed():
            while watcher.canReadLine():
                apply(bytes(watcher.readLine()).decode().split(":")[-1].strip().strip("'"))

        watcher.readyReadStandardOutput.connect(changed)
        watcher.start("gsettings", ["monitor", *key])
        app.aboutToQuit.connect(watcher.terminate)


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


class Ambience(QWidget):
    choices = ("Off", "Brown noise", "Light rain", "Soft wind")

    def __init__(self, home):
        super().__init__()
        self.home = home
        self.player = None
        self.timeout = QTimer(self)
        self.timeout.setSingleShot(True)
        self.timeout.timeout.connect(self.stop)
        self.setObjectName("row")
        self.setAttribute(Qt.WA_StyledBackground)
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(0)
        top = QWidget()
        top.setFixedHeight(56)
        row = QHBoxLayout(top)
        row.setContentsMargins(0, 0, 0, 0)
        row.addWidget(QLabel("Ambience"))
        row.addStretch()
        self.selector = QPushButton()
        self.selector.setAccessibleName("Ambience")
        self.selector.setCursor(Qt.PointingHandCursor)
        menu = QMenu(self.selector)
        self.selector.setMenu(menu)
        for name in self.choices:
            action = menu.addAction(name)
            action.setCheckable(True)
            action.triggered.connect(lambda checked, n=name: self.choose(n))
        row.addWidget(self.selector)
        box.addWidget(top)
        self.controls = QWidget()
        self.controls.setFixedHeight(40)
        controls = QHBoxLayout(self.controls)
        controls.setContentsMargins(0, 0, 0, 10)
        self.preview = button("▶", self.toggle_preview)
        self.preview.setToolTip("Preview for 10 seconds")
        controls.addWidget(self.preview)
        self.level = QSlider(Qt.Horizontal)
        self.level.setRange(0, 100)
        self.level.setValue(home.settings.value("ambientVolume", 35, type=int))
        self.level.setAccessibleName("Ambience volume")
        self.level.valueChanged.connect(self.volume)
        controls.addWidget(self.level)
        self.percent = QLabel(f"{self.level.value()}%")
        self.percent.setMinimumWidth(40)
        controls.addWidget(self.percent)
        box.addWidget(self.controls)
        name = home.settings.value("ambience", "Off")
        self.choose(name if name in self.choices else "Off")

    def choose(self, name):
        self.stop()
        self.name = name
        self.home.settings.setValue("ambience", name)
        self.selector.setText("▾   " + name)
        for item in self.selector.menu().actions():
            item.setChecked(item.text() == name)
        self.controls.setVisible(name != "Off")
        self.setFixedHeight(56 if name == "Off" else 96)
        self.home.resize_home()
        if self.home.phase == "work":
            self.play()

    def volume(self, n):
        self.percent.setText(f"{n}%")
        self.home.settings.setValue("ambientVolume", n)
        if self.player:
            self.player.setVolume(n / 100)

    def toggle_preview(self):
        if self.player:
            self.stop()
        else:
            self.preview.setText("■")
            self.play()
            if self.player:
                self.timeout.start(10000)

    def play(self):
        if self.name == "Off" or self.player:
            return
        path = Path(__file__).resolve().parent / "Audio" / (self.name + ".wav")
        if not path.exists():
            path = path.parent.parent.parent / "Audio" / path.name
        self.player = QSoundEffect(self)
        self.player.setLoopCount(QSoundEffect.Infinite)
        self.player.setVolume(self.level.value() / 100)
        self.player.statusChanged.connect(self.check_audio)
        self.player.setSource(QUrl.fromLocalFile(str(path)))
        if self.player:
            self.player.play()

    def check_audio(self):
        if self.player and self.player.status() == QSoundEffect.Error:
            self.stop()
            self.percent.setText("Audio unavailable")

    def stop(self):
        self.timeout.stop()
        self.preview.setText("▶")
        self.percent.setText(f"{self.level.value()}%")
        if self.player:
            old, self.player = self.player, None
            old.stop()
            old.deleteLater()


class Dial(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(220, 220)
        self.clock, self.state, self.fraction = "", "", 0

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.translate(110, 110)
        dark = self.palette().windowText().color().lightness() > 128
        major_color, minor_color = ("#c8c8bf", "#595a55") if dark else ("#555650", "#bfbfb9")
        for i in range(120):
            major = i % 10 == 0
            color = ORANGE if i < self.fraction * 120 else (major_color if major else minor_color)
            p.setPen(QPen(QColor(color), 1.6 if major else 1))
            p.drawLine(0, -108, 0, -94 if major else -102)
            p.rotate(3)
        p.setPen(self.palette().windowText().color())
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
        self.rule.setObjectName("rule")
        self.dial = Dial()
        box.addWidget(self.dial, 0, Qt.AlignCenter)
        self.end = button("End session", self.reset)
        box.addWidget(self.end)
        self.ambience = Ambience(self)
        box.addWidget(self.ambience)
        box.addWidget(self.rule)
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
        for item in (self.fix, self.work, self.hint):
            item.setVisible(not active)
        self.dial.setVisible(active)
        self.end.setVisible(active)
        self.ambience.preview.setVisible(not active)
        self.resize_home()

    def resize_home(self):
        active = self.phase in ("work", "paused")
        height = 492 if active else 356
        self.setFixedSize(360, height + (40 if self.settings.value("ambience") != "Off" else 0))

    def toggle_sound(self):
        self.sound = not self.sound
        self.settings.setValue("sound", self.sound)
        self.sound_icon()

    def sound_icon(self):
        self.audio.setIcon(QIcon.fromTheme("audio-volume-high" if self.sound else "audio-volume-muted",
                                           self.style().standardIcon(self.style().SP_MediaVolume if self.sound
                                                                     else self.style().SP_MediaVolumeMuted)))
        self.audio.setToolTip("Mute timer chimes" if self.sound else "Enable timer chimes")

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
            self.ambience.stop()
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
            self.ambience.stop()
            self.phase = "paused"
            self.primary.setText("Resume")
            self.tick()
            self.timer.stop()
        elif self.phase == "paused":
            self.deadline = t + self.held
            self.phase = "work"
            self.ambience.play()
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
            self.ambience.play()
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
        self.ambience.stop()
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
        self.ambience.stop()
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
    follow_theme(app)
    home = Acetyl(QSettings("Acetyl", "Acetyl"))
    home.show()
    sys.exit(app.exec_())
