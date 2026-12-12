import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PySide6.QtCore import QPointF, QPoint, Qt
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox, QToolButton

from paintwisp import config, storage
from paintwisp.raster import Drawing
from paintwisp.ui import Window


def setUpModule():
    global app
    temp = TemporaryDirectory()
    unittest.addModuleCleanup(temp.cleanup)
    environment = patch.dict(os.environ, HOME=temp.name, XDG_CONFIG_HOME=temp.name)
    environment.start()
    unittest.addModuleCleanup(environment.stop)
    (Path(temp.name)/"user-dirs.dirs").write_text('XDG_PICTURES_DIR="$HOME/My Art"\n')
    app = QApplication.instance() or QApplication([])


class Artwork(unittest.TestCase):
    def test_presets(self):
        for size in config.PRESETS.values():
            d = Drawing(*size)
            d.begin(QPointF(20, 20))
            path = storage.save(d.image)
            self.assertEqual(storage.read(path), d.image)
            path.unlink()
        with self.assertRaises(ValueError):
            Drawing(5000, 1)

    def test_history(self):
        d = Drawing(80, 80)
        point = QPointF(40, 40)
        d.begin(point)
        self.assertTrue(d.dirty)
        self.assertEqual(d.image.pixelColor(40, 40), d.color)
        d.history()
        self.assertFalse(d.dirty)
        d.history(True)
        d.tool = "Eraser"
        d.begin(point)
        self.assertEqual(d.image.pixelColor(40, 40), QColor("white"))
        d.history()
        d.tool = "Pencil"
        d.color = QColor("green")
        d.begin(point)
        self.assertFalse(d.future)
        self.assertEqual(d.image.pixelColor(40, 40), d.color)

    def test_no_clobber(self):
        self.assertEqual(storage.folder().parent.name, "My Art")
        d = Drawing(40, 40)
        first = storage.save(d.image)
        original = first.read_bytes()
        d.begin(QPointF(4, 4))
        second = storage.save(d.image)
        with patch("os.link", side_effect=FileExistsError):
            with self.assertRaises(OSError):
                storage.save(d.image)
        self.assertEqual(first.read_bytes(), original)
        self.assertEqual(set(first.parent.iterdir()), {first, second})
        first.unlink()
        second.unlink()


class Workspace(unittest.TestCase):
    def setUp(self):
        self.w = Window()
        self.w.resize(760, 500)
        self.w.show()
        self.assertTrue(QTest.qWaitForWindowExposed(self.w))
        QTest.qWait(180)
        app.processEvents()
        self.w.open_art(400, 300)
        app.processEvents()
        self.s = self.w.studio
        self.c = self.s.canvas
        self.center = self.c.rect().center()

    def tearDown(self):
        self.w.deleteLater()
        QTest.qWait(10)

    def test_mouse_panel_and_pan(self):
        rect = self.c.target()
        QTest.mousePress(self.c, Qt.LeftButton, pos=self.center)
        QTest.mouseRelease(self.c, Qt.LeftButton, pos=self.center + QPoint(50, 0))
        self.assertTrue(self.s.tab.isVisible())
        self.assertTrue(self.s.undo.isEnabled())
        self.s.tab.click()
        self.s.pin.setChecked(True)
        self.assertEqual(rect, self.c.target())
        self.c.magnify(2)
        self.s.select("Pan")
        QTest.mousePress(self.c, Qt.LeftButton, pos=self.center)
        QTest.mouseRelease(self.c, Qt.LeftButton, pos=self.center + QPoint(42, 0))
        self.assertEqual(self.c.pan.x(), 42)
        self.assertTrue(self.s.panel.isVisible())
        self.c.magnify(None)
        self.assertEqual(rect, self.c.target())
        self.w.fullscreen()
        self.assertTrue(self.w.isFullScreen())
        self.w.leave_fullscreen()

    def test_touch(self):
        device = QTest.createTouchDevice()
        seq = QTest.touchEvent(self.c, device, False)
        seq.press(0, self.center, self.c).commit()
        seq.move(0, self.center + QPoint(50, 0), self.c).commit()
        seq.release(0, self.center + QPoint(50, 0), self.c).commit()
        QTest.qWait(30)
        self.assertEqual(len(self.s.drawing.past), 1)
        self.assertIsNone(self.c.previous)
        self.assertEqual(self.s.drawing.image.pixelColor(210, 150), self.s.drawing.color)

    def test_save_and_reopen(self):
        QTest.mouseClick(self.c, Qt.LeftButton, pos=self.center)
        with patch.object(QMessageBox, "question", return_value=QMessageBox.Cancel):
            self.w.home()
        self.assertIs(self.w.studio, self.s)
        with patch("paintwisp.storage.save", side_effect=OSError("Full")), patch.object(
                QMessageBox, "warning") as warning:
            self.w.save()
            self.wait_save()
            warning.assert_called_once()
        self.assertTrue(self.s.drawing.dirty)
        with patch.object(QMessageBox, "question", return_value=QMessageBox.Save):
            self.w.home()
        self.wait_save()
        self.assertIsNone(self.w.studio)
        self.w.centralWidget().findChild(QToolButton).click()
        self.assertEqual(self.w.studio.drawing.image, self.s.drawing.image)
        storage.recent()[0].unlink()

    def wait_save(self):
        for _ in range(100):
            QTest.qWait(10)
            if not self.w.writer:
                return
        self.fail("Writer stalled")

    def test_themes(self):
        for name in config.THEMES:
            self.w.apply_theme(name)
            self.assertEqual(config.preferences().value("theme"), name)
            self.assertFalse(self.w.grab().isNull())

    def test_custom_home(self):
        self.w.home()
        home = self.w.centralWidget()
        home.preset.setCurrentText("Custom")
        for field, value in zip(home.dimensions, (512, 768)):
            self.assertFalse(field.isReadOnly())
            field.setValue(value)
        from PySide6.QtWidgets import QPushButton
        next(b for b in home.findChildren(QPushButton) if b.text() == "Start drawing").click()
        image = self.w.studio.drawing.image
        self.assertEqual((image.width(), image.height()), (512, 768))
