import os
import tempfile
import unittest
from unittest.mock import patch

from PyQt5.QtCore import Qt, QSettings, QTimer
from PyQt5.QtTest import QTest
from PyQt5.QtWidgets import QApplication, QDialogButtonBox, QSpinBox, QPushButton
from acetyl import Acetyl, STYLE, DARK


class DesktopTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication([])
        cls.app.setStyle("Fusion")
        cls.app.setStyleSheet(STYLE)
        cls.app.setQuitOnLastWindowClosed(False)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        settings = QSettings(tmp.name + "/test.ini", QSettings.IniFormat)
        settings.setValue("sound", False)
        self.home = Acetyl(settings)
        self.home.show()
        self.addCleanup(self.home.deleteLater)
        self.addCleanup(self.home.reset)
        QTest.qWait(100)

    @unittest.skipUnless(os.getenv("ACETYL_AUDIO_TEST"), "requires a virtual sound device")
    def test_playback(self):
        h = self.home
        a = h.ambience
        self.assertEqual(a.name, "Off")
        for name in a.choices[1:]:
            a.choose(name)
            a.preview.click()
            for _ in range(100):
                QTest.qWait(30)
                if a.player and a.player.status() == a.player.Ready:
                    break
            self.assertIsNotNone(a.player, name)
            self.assertEqual(a.player.status(), a.player.Ready)
            self.assertTrue(a.player.isPlaying())
            self.assertAlmostEqual(a.player.volume(), 1.0)
            a.preview.click()
            self.assertIsNone(a.player)
        a.preview.click()
        h.action()
        self.assertIsNone(a.player)
        QTest.keyClick(h.overlays[0], Qt.Key_Space)
        self.assertTrue(a.player.isPlaying())
        h.action()
        self.assertIsNone(a.player)
        h.action()
        self.assertTrue(a.player.isPlaying())
        h.reset()
        self.assertIsNone(a.player)

    def test_custom(self):
        def enter():
            dialog = self.app.activeModalWidget()
            dialog.findChild(QSpinBox).setValue(52)
            dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.Ok).click()

        QTimer.singleShot(50, enter)
        self.home.work.custom()
        self.assertEqual(self.home.work.value, 52)
        self.assertEqual(self.home.settings.value("minutes", type=int), 52)

    def test_theme_switch(self):
        self.addCleanup(self.app.setStyleSheet, STYLE)
        for dark in (True, False):
            self.app.setStyleSheet(STYLE + (DARK if dark else ""))
            self.app.processEvents()
            bg = self.home.grab().toImage().pixelColor(5, 5)
            self.assertEqual(bg.lightness() < 128, dark)
            self.assertEqual(self.home.work.selector.palette().buttonText().color().lightness() > 128, dark)

    @patch("acetyl.shutil.which", return_value=None)
    @patch("acetyl.now")
    def test_direct_start(self, clock, which):
        h = self.home
        h.fix.populate()
        h.fix.menu.actions()[0].trigger()
        self.assertEqual(h.fix.value, 0)
        self.assertEqual(h.settings.value("seconds", type=int), 0)
        h.work.populate()
        self.assertNotIn("Off", [item.text() for item in h.work.menu.actions()])
        clock.return_value = 100
        with patch.object(h, "cover") as cover:
            h.primary.click()
            cover.assert_not_called()
        self.assertTrue(h.timer.isActive())
        self.assertEqual(h.phase, "work")
        self.assertEqual(h.clock.text(), "60:00")
        clock.return_value += 3600
        h.tick()
        self.check_cover("done")

    def test_controls(self):
        h = self.home
        h.action()
        QTest.keyClick(h.overlays[0], Qt.Key_Escape)
        self.assertEqual(h.phase, "ready")
        h.action()
        QTest.keyClick(h.overlays[0], Qt.Key_Space)
        h.action()
        self.assertEqual(h.phase, "paused")
        h.action()
        self.assertEqual(h.phase, "work")

    @patch("acetyl.shutil.which", return_value=None)
    @patch("acetyl.now")
    def test_full_session(self, clock, which):
        h = self.home
        clock.return_value = 0
        h.fix.select(37)
        h.work.select(52)
        h.primary.click()
        self.check_cover("gaze")
        clock.return_value = 38
        h.tick()
        self.assertFalse(h.overlays)
        self.assertEqual(h.clock.text(), "51:59")
        self.assertTrue(h.isMinimized())
        clock.return_value = 37 + 52 * 60
        h.tick()
        self.check_cover("done")
        h.overlays[0].findChild(QPushButton, "dismiss").click()
        self.assertEqual(h.phase, "ready")
        self.assertFalse(h.overlays)

    def check_cover(self, phase):
        QTest.qWait(200)
        self.assertEqual(self.home.phase, phase)
        self.assertEqual(len(self.home.overlays), len(self.app.screens()))
        for panel in self.home.overlays:
            self.assertTrue(panel.isVisible() and panel.isFullScreen())
            self.assertEqual(panel.size(), panel.screen().size())
