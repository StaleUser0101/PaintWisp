import os
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QColor
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox

from paintwisp import config, storage
from paintwisp.raster import Drawing
from paintwisp.ui import Window


def setUpModule():
    global app
    temp = TemporaryDirectory()
    unittest.addModuleCleanup(temp.cleanup)
    environment = patch.dict(
        os.environ, HOME=temp.name, XDG_CONFIG_HOME=temp.name, XDG_DATA_HOME=temp.name
    )
    environment.start()
    unittest.addModuleCleanup(environment.stop)
    (Path(temp.name) / "user-dirs.dirs").write_text('XDG_PICTURES_DIR="$HOME/My Art"\n')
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
        with patch("os.link", side_effect=AssertionError("hard link used")):
            third = storage.save(d.image)
            third.unlink()
            with self.assertRaises(FileExistsError):
                storage.write(d.image, first)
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

    def test_random_size_row(self):
        from PySide6.QtGui import QAccessible
        from paintwisp.studio import RandomSizeButton

        s = self.s
        s.select("Magic")
        row = s.findChild(RandomSizeButton)
        s.slider.setValue(127)
        changes = []
        row.toggled.connect(changes.append)
        interface = QAccessible.queryAccessibleInterface(row)
        self.assertEqual(interface.text(QAccessible.Name), "Random Size")
        self.assertTrue(interface.state().checkable)
        for theme in config.THEMES:
            self.w.apply_theme(theme)
            QTest.qWait(50)
            self.assertEqual(row.width(), s.color.width())
            self.assertGreaterEqual(row.width(), row.minimumSizeHint().width())
            self.assertFalse(row.die.isNull())
            for x in (15, row.width() // 2, row.width() - 12, 4):
                count = len(changes)
                QTest.mouseClick(row, Qt.LeftButton, pos=QPoint(x, row.height() // 2))
                self.assertEqual(len(changes), count + 1)
                enabled = bool(len(changes) % 2)
                self.assertEqual(interface.state().checked, enabled)
                self.assertEqual(s.drawing.random_size, enabled)
                label = "Maximum Size" if enabled else "Size"
                self.assertEqual(s.size_label.text(), f"{label}   127")
                self.assertEqual(s.slider.accessibleName(), label)
                self.assertEqual(s.slider.value(), 127)
        row.setFocus()
        QTest.keyClick(row, Qt.Key_Space)
        self.assertTrue(s.drawing.random_size)
        s.slider.setValue(128)
        self.assertEqual(s.size_label.text(), "Maximum Size   128")
        s.select("Brush")
        self.assertEqual(s.size_label.text(), "Size   128")
        s.select("Magic")
        self.assertEqual(s.size_label.text(), "Maximum Size   128")
        QTest.keyClick(row, Qt.Key_Space)
        self.assertFalse(s.drawing.random_size)
        self.assertFalse(s.drawing.past)

    def test_magic_size_control(self):
        box = next(w for w, tool in self.s.context.items()
                   if tool == "Magic" and w != self.s.pickers["Magic"])
        self.assertTrue(box.isHidden())
        self.s.select("Magic")
        QTest.qWait(100)
        self.assertFalse(box.isChecked())
        for width, height in ((1280, 800), (760, 500)):
            self.w.resize(width, height)
            QTest.qWait(60)
            self.assertGreaterEqual(box.visibleRegion().boundingRect().height(), 42)
            self.assertGreaterEqual(box.width(), box.minimumSizeHint().width())
        device = QTest.createTouchDevice()
        seq = QTest.touchEvent(box, device, False)
        changes = []
        box.toggled.connect(changes.append)
        point = QPoint(box.width() - 20, box.height() // 2)
        # Keep the target on screen even on a scaled virtual display.
        if app.platformName() == "offscreen":
            self.w.move(app.primaryScreen().geometry().center() - box.mapTo(self.w, point))
            app.processEvents()
        for tap in (point, box.rect().center(), point):
            seq.press(0, tap, box).commit()
            seq.release(0, tap, box).commit()
            QTest.qWait(170)
        self.assertEqual(changes, [True, False, True])
        drag = point - QPoint(0, 70)
        seq.press(0, point, box).commit()
        seq.move(0, drag, box).commit()
        seq.release(0, drag, box).commit()
        QTest.qWait(150)
        self.assertEqual(changes, [True, False, True])
        if app.platformName() == "offscreen":
            self.w.move(app.primaryScreen().geometry().center() - self.c.mapTo(self.w, self.center))
            app.processEvents()
        self.assertTrue(self.s.drawing.random_size)
        self.assertFalse(self.s.drawing.past)
        seq = QTest.touchEvent(self.c, device, False)
        seq.press(0, self.center, self.c).commit()
        end = self.center + QPoint(60, 0)
        seq.move(0, end, self.c).commit()
        seq.release(0, end, self.c).commit()
        QTest.qWait(60)
        self.assertEqual(len(self.s.drawing.past), 1)
        self.assertNotEqual(self.s.drawing.image, self.s.drawing.past[0])
        self.s.select("Brush")
        self.assertTrue(box.isHidden())
        self.s.select("Magic")
        app.processEvents()
        QTest.mouseClick(box, Qt.LeftButton)
        self.assertFalse(self.s.drawing.random_size)

    def test_touch(self):
        device = QTest.createTouchDevice()
        seq = QTest.touchEvent(self.c, device, False)
        seq.press(0, self.center, self.c).commit()
        seq.move(0, self.center + QPoint(50, 0), self.c).commit()
        seq.release(0, self.center + QPoint(50, 0), self.c).commit()
        QTest.qWait(30)
        self.assertEqual(len(self.s.drawing.past), 1)
        self.assertIsNone(self.c.previous)
        self.assertEqual(
            self.s.drawing.image.pixelColor(210, 150), self.s.drawing.color
        )

    def test_save_and_reopen(self):
        QTest.mouseClick(self.c, Qt.LeftButton, pos=self.center)
        with patch.object(QMessageBox, "question", return_value=QMessageBox.Cancel):
            self.w.home()
        self.assertIs(self.w.studio, self.s)
        with (
            patch("paintwisp.storage.save", side_effect=OSError("Full")),
            patch.object(QMessageBox, "warning") as warning,
        ):
            self.w.save()
            self.wait_save()
            warning.assert_called_once()
        self.assertTrue(self.s.drawing.dirty)
        with patch.object(QMessageBox, "question", return_value=QMessageBox.Save):
            self.w.home()
        self.wait_save()
        self.assertIsNone(self.w.studio)
        self.w.centralWidget().recent.items[0].click()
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
        from PySide6.QtCore import QTimer

        from paintwisp.home import Sizes

        def choose():
            dialog = app.activeModalWidget()
            if not isinstance(dialog, Sizes):
                return
            dialog.options.buttons()[-1].click()
            for field, value in zip(dialog.dimensions, (512, 768)):
                if not field.isReadOnly():
                    field.setValue(value)
            dialog.accept()

        QTimer.singleShot(10, choose)
        home.cards[0].click()
        image = self.w.studio.drawing.image
        self.assertEqual((image.width(), image.height()), (512, 768))

    def test_recovery(self):
        d = self.s.drawing
        d.begin(QPointF(200, 150))
        self.w.autosave()
        for _ in range(100):
            QTest.qWait(10)
            if self.w.backup is None:
                break
        draft = self.w.draft
        self.assertEqual(storage.read(draft), d.image)
        other = Window()
        other.open_art(path=draft, recovering=True)
        self.assertTrue(other.studio.drawing.dirty)
        self.assertEqual(other.studio.drawing.image, d.image)
        other.deleteLater()
        self.w.save()
        self.wait_save()
        self.assertFalse(draft.exists())
        storage.recent()[0].unlink()

    def test_fonts_and_effects(self):
        from paintwisp.lettering import FAMILIES, STYLES, load_family
        from paintwisp.controls import ART

        d = Drawing(480, 200)
        d.tool, d.text, d.size = "Text", "Happy!", 24
        d.image.fill(QColor("#beddf0"))
        paper = d.image.copy()
        names = set()
        for group in FAMILIES.values():
            self.assertEqual(len(group), 4)
            for name in group:
                self.assertEqual(load_family(name), name)
                folder = ART.parent / "fonts" / name.lower().replace(" ", "")
                self.assertIn("OPEN FONT LICENSE Version 1.1", (folder / "OFL.txt").read_text())
                names.add(name)
                d.font = name
                d.begin(QPointF(25, 125))
                self.assertNotEqual(d.image, paper)
                d.history()
        self.assertEqual(len(names), 20)
        results = []
        d.font = "Lilita One"
        for style in STYLES:
            d.text_style = style
            d.begin(QPointF(25, 125))
            self.assertNotIn(d.image, results)
            self.assertNotEqual(d.image, paper)
            results.append(d.image.copy())
            d.history()
            self.assertEqual(d.image, paper)
            d.history(True)
            self.assertEqual(d.image, results[-1])
            d.history()
        self.assertEqual(len(results), 6)
        self.assertIn(b"\xff" * 4, bytes(results[-1].bits()))

    def test_text_preview_and_placement(self):
        from PySide6.QtCore import QTimer
        from paintwisp.controls import Grid

        self.s.select("Text")
        d = self.s.drawing
        self.s.words.setText("Hi!")
        before = self.s.text_preview.pixmap().toImage()
        self.s.slider.setValue(10)
        self.assertNotEqual(before, self.s.text_preview.pixmap().toImage())
        self.s.swatch(QColor("red"))

        def pick_font():
            dialog = app.activeModalWidget()
            dialog.group.button(1).click()
            dialog.content.widget().items[2].click()

        QTimer.singleShot(60, pick_font)
        self.s.font_button.click()
        self.assertEqual(d.font, "Lilita One")
        QTimer.singleShot(60, lambda: app.activeModalWidget().findChild(Grid).items[5].click())
        self.s.style_button.click()
        self.assertEqual(d.text_style, "Sticker")
        self.assertFalse(d.past)
        self.assertFalse(d.dirty)
        device = QTest.createTouchDevice()
        seq = QTest.touchEvent(self.c, device, False)
        seq.press(0, self.center, self.c).commit()
        seq.release(0, self.center, self.c).commit()
        QTest.qWait(80)
        self.assertEqual(len(d.past), 1)
        self.assertIn(QColor("red"), [d.image.pixelColor(x, y)
                      for x in range(200, 250) for y in range(120, 150)])
        self.s.history()
        self.w.home()
        self.w.open_art(400, 300)
        self.assertEqual(self.w.studio.drawing.font, "Lilita One")

    def test_background_categories(self):
        from paintwisp.pickers import Backgrounds

        picker = Backgrounds(self.w)
        picker.show()
        QTest.qWait(80)
        self.assertEqual(picker.group.checkedButton().text(), "All")
        grid = picker.content.widget()
        names = [item.text() for item in grid.items]
        self.assertEqual(len(set(names)), 24)
        for width in (1100, 610, 760):
            picker.resize(width, 440)
            QTest.qWait(50)
            self.assertEqual(picker.content.horizontalScrollBar().maximum(), 0)
            self.assertLessEqual(grid.items[-1].geometry().bottom(), grid.height())
        grouped = []
        for index in range(1, len(picker.group.buttons())):
            picker.group.button(index).click()
            grouped.extend(item.text() for item in picker.content.widget().items)
        self.assertCountEqual(grouped, names)
        picker.reject()
        picker.deleteLater()

    def test_background_browser(self):
        from PySide6.QtCore import QSize, QTimer
        from paintwisp.controls import Grid, background_thumbnail

        self.w.home()
        background_thumbnail.cache_clear()

        def pick():
            dialog = app.activeModalWidget()
            grid = dialog.findChild(Grid)
            grid.items[-1].click()

        QTimer.singleShot(100, pick)
        self.w.centralWidget().template(False)
        drawing = self.w.studio.drawing
        self.assertEqual(drawing.image.size(), QSize(3840, 2160))
        self.assertEqual(background_thumbnail.cache_info().currsize, 24)
        for i in range(24):
            thumbnail = background_thumbnail(f"bg{i}.jpg")
            self.assertEqual(thumbnail.size(), QSize(320, 180))
        self.assertEqual(background_thumbnail.cache_info().hits, 24)
        drawing.tool = "Magic"
        drawing.random_size = True
        drawing.begin(QPointF(300, 300))
        self.assertNotEqual(drawing.image, drawing.past[-1])
        drawing.history()
        self.assertFalse(drawing.dirty)

    def test_eraser_and_legacy_settings(self):
        settings = config.preferences()
        settings.setValue("symmetry", "Four ways")
        self.addCleanup(settings.remove, "symmetry")
        self.w.open_art(400, 300)
        s = self.w.studio
        color = QColor("#d03180")
        s.swatch(color)
        s.more.click()
        d = s.drawing
        point = QPointF(100, 80)
        d.begin(point)
        self.assertEqual(d.image.pixelColor(300, 220), QColor("white"))
        s.select("Eraser")
        app.processEvents()
        self.assertTrue(s.slider.isVisible())
        for control in (s.color, s.more, *s.extra):
            self.assertFalse(control.isVisible())
        s.slider.setValue(32)
        d.begin(point)
        self.assertEqual(d.image.pixelColor(100, 80), QColor("white"))
        d.history()
        self.assertEqual(d.image.pixelColor(100, 80), color)
        d.history(True)
        self.assertEqual(d.image.pixelColor(100, 80), QColor("white"))
        s.select("Brush")
        self.assertTrue(s.extra[0].isVisible())
        self.assertEqual(d.color, color)
        d.begin(QPointF(20, 20))
        self.assertEqual(d.image.pixelColor(20, 20), color)

    def test_pin_touch(self):
        device = QTest.createTouchDevice()
        for panel in (self.s.panel, self.s.options):
            pin = panel.pin
            self.assertFalse(pin.icon().isNull())
            self.assertFalse(pin.isChecked())
            point = pin.rect().center()
            if app.platformName() == "offscreen":
                self.w.move(app.primaryScreen().geometry().center() - pin.mapTo(self.w, point))
            QTest.qWait(100)
            off = pin.grab().toImage()
            touch = QTest.touchEvent(pin, device, False)
            touch.press(0, point, pin).commit()
            touch.release(0, point, pin).commit()
            QTest.qWait(150)
            self.assertTrue(pin.isChecked())
            self.assertTrue(config.preferences().value(panel.key, type=bool))
            self.assertNotEqual(off, pin.grab().toImage())
            self.assertFalse(self.s.drawing.past)
            self.s.hide_panels()
            self.assertTrue(panel.isVisible())
            pin.click()
            self.assertFalse(config.preferences().value(panel.key, type=bool))
            self.s.panel.toggle(True)
            self.s.options.toggle(True)

    def test_panels(self):
        self.s.options.pin.setChecked(True)
        rect = self.c.target()
        QTest.mouseClick(self.c, Qt.LeftButton, pos=self.center)
        self.assertTrue(self.s.options.isVisible())
        self.assertFalse(self.s.panel.isVisible())
        self.s.more.click()
        self.assertTrue(self.s.extra[0].isVisible())
        self.assertEqual(rect, self.c.target())

    def test_print_and_import(self):
        from PySide6.QtPrintSupport import QPrinter

        from paintwisp.ui import print_image

        with TemporaryDirectory() as temp:
            pdf = Path(temp) / "test.pdf"
            printer = QPrinter()
            printer.setOutputFormat(QPrinter.PdfFormat)
            printer.setOutputFileName(str(pdf))
            print_image(self.s.drawing.image, printer)
            self.assertTrue(pdf.read_bytes().startswith(b"%PDF"))
            for ext in ("png", "jpg"):
                path = Path(temp) / ("test." + ext)
                storage.write(self.s.drawing.image, path)
                self.assertEqual(
                    storage.read(path, importing=True).size(),
                    self.s.drawing.image.size(),
                )
            broken = Path(temp) / "broken.jpg"
            broken.write_bytes(b"not an image")
            with self.assertRaises(OSError):
                storage.read(broken, importing=True)

    def test_home_spacing(self):
        from PySide6.QtWidgets import QPushButton

        home = next(
            b for b in self.s.findChildren(QPushButton) if b.accessibleName() == "Home"
        )
        icon, caption = (home.layout().itemAt(i).widget() for i in range(2))
        self.assertEqual(caption.x() - icon.geometry().right() - 1, 10)
        self.assertLessEqual(
            abs(icon.x() - (home.width() - caption.geometry().right() - 1)), 2
        )
        self.assertGreaterEqual(caption.width(), caption.sizeHint().width())
        self.assertFalse(icon.pixmap().isNull())
        QTest.mouseClick(home, Qt.LeftButton)
        self.assertIsNone(self.w.studio)

    def test_identity(self):
        from PySide6.QtGui import QImage
        from PySide6.QtWidgets import QLabel

        from paintwisp.controls import ART

        self.w.home()
        fairy = next(
            widget
            for widget in self.w.centralWidget().findChildren(QLabel)
            if widget.accessibleName() == "fairy"
        )
        self.assertFalse(fairy.pixmap().isNull())
        for name in ("icon", "fairy"):
            image = QImage(str(ART / f"{name}.png"))
            self.assertTrue(image.hasAlphaChannel())
            self.assertGreaterEqual(image.width(), 512)
        self.assertFalse(self.w.windowIcon().pixmap(32, 32).isNull())

    def test_collections(self):
        from paintwisp.controls import ART
        from paintwisp.pickers import BOOKS, Library

        self.w.home()
        library = Library(self.w.centralWidget(), pages=True)
        library.show()
        QTest.qWait(40)
        self.assertEqual(len(BOOKS), 10)
        for i in range(10):
            library.group.button(i).click()
            app.processEvents()
            grid = library.content.widget()
            self.assertEqual(len(grid.items), 12)
            self.assertTrue(all(not b.icon().isNull() for b in grid.items))
            self.assertEqual(library.content.horizontalScrollBar().maximum(), 0)
            library.content.ensureWidgetVisible(grid.items[-1])
            app.processEvents()
            last = grid.items[-1]
            self.assertTrue(
                library.content.viewport()
                .rect()
                .contains(last.mapTo(library.content.viewport(), last.rect().center()))
            )
        grid.items[-1].click()
        self.assertEqual(library.selection, "page119.png")
        self.w.open_art(path=ART / library.selection, template=True)
        d = self.w.studio.drawing
        self.assertEqual(d.image.width(), 1448)
        d.tool = "Fill"
        d.begin(QPointF(1, 1))
        self.assertEqual(d.image.pixelColor(1, 1), d.color)

    def test_visual_selectors(self):
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QToolButton

        from paintwisp.raster import TOOLS

        rect = self.c.target()
        self.s.options.pin.setChecked(True)
        for tool, choice, expected in (
            ("Stamp", 4, "Ocean4.png"),
            ("Magic", 5, "Hearts"),
            ("Shape", 4, "Star"),
        ):
            self.s.group.buttons()[TOOLS.index(tool)].click()

            def pick(tool=tool, choice=choice):
                dialog = app.activeModalWidget()
                if tool == "Stamp":
                    dialog.group.button(2).click()
                    dialog.content.widget().items[choice].click()
                else:
                    dialog.findChildren(QToolButton)[choice].click()

            QTimer.singleShot(50, pick)
            (self.s.stamp if tool == "Stamp" else self.s.pickers[tool]).click()
            self.assertEqual(
                {
                    "Shape": self.s.drawing.shape,
                    "Magic": self.s.drawing.effect,
                    "Stamp": self.s.stamp_name,
                }[tool],
                expected,
            )
            self.assertEqual(rect, self.c.target())
            self.assertTrue(self.s.options.pin.isChecked())
        QTimer.singleShot(40, lambda: app.activeModalWidget().reject())
        self.s.pickers["Shape"].click()
        self.assertEqual(self.s.drawing.shape, "Star")

    def test_selector_touch(self):
        from PySide6.QtWidgets import QToolButton

        from paintwisp.pickers import Library, StylePicker

        device = QTest.createTouchDevice()

        def tap(item):
            point = item.rect().center()
            sequence = QTest.touchEvent(item, device, False)
            sequence.press(0, point, item).commit()
            sequence.release(0, point, item).commit()
            QTest.qWait(400)

        from paintwisp.pickers import Backgrounds, Fonts

        for picker, expected in (
            (Library(self.s, pages=True), "page12.png"),
            (Library(self.s), "Birds0.png"),
            (Backgrounds(self.s), "bg1.jpg"),
            (Fonts(self.s, self.s.drawing), "Fredoka"),
        ):
            picker.show()
            self.assertTrue(QTest.qWaitForWindowExposed(picker))
            QTest.qWait(180)
            tap(picker.group.button(1))
            self.assertEqual(picker.group.checkedId(), 1)
            tap(picker.content.widget().items[0])
            self.assertEqual(picker.selection, expected)
        for tool, expected in (("Shape", "Oval"), ("Magic", "Bubbles")):
            picker = StylePicker(self.s, tool, "")
            picker.show()
            self.assertTrue(QTest.qWaitForWindowExposed(picker))
            QTest.qWait(180)
            tap(picker.findChildren(QToolButton)[1])
            self.assertEqual(picker.selection, expected)


class Tools(unittest.TestCase):
    def test_assets(self):
        from hashlib import sha256

        from PySide6.QtGui import QImage

        from paintwisp.controls import ART, CATEGORIES

        for names in (
            [f"{category}{i}.png" for category in CATEGORIES for i in range(25)],
            [f"page{i}.png" for i in range(120)],
            [f"bg{i}.jpg" for i in range(24)],
        ):
            seen = set()
            for name in names:
                image = QImage(str(ART / name))
                self.assertFalse(image.isNull(), name)
                if name.startswith("bg"):
                    self.assertEqual((image.width(), image.height()), (3840, 2160))
                seen.add(sha256(image.constBits()).digest())
            self.assertEqual(len(seen), len(names))

    def test_magic_sizes(self):
        from paintwisp.magic import EFFECTS, dab

        sizes = []

        def record(painter, *args):
            sizes.append(abs(painter.transform().m11()))
            dab(painter, *args)

        d = Drawing(1024, 512)
        d.tool = "Magic"
        start, end = QPointF(80, 128), QPointF(460, 128)
        with patch("paintwisp.raster.dab", record):
            for width in (1, 5, 16, 128):
                d.size = width
                d.random_size = False
                sizes.clear()
                d.begin(start)
                d.line(start, end)
                self.assertEqual(set(sizes), {max(6, width)})
                d.random_size = True
                for effect in EFFECTS:
                    d.effect = effect
                    sizes.clear()
                    with patch("random.getrandbits", return_value=123):
                        d.begin(start)
                        d.line(start, end)
                    self.assertGreater(len(set(sizes[1:])), 1, effect)
                    self.assertTrue(all(width / 4 <= x <= width for x in sizes))
            d.size = 32
            d.effect = "Bubbles"
            before = d.image.copy()
            d.begin(start)
            sizes.clear()
            with patch("random.Random.uniform", side_effect=[8, 32]) as sample:
                d.line(start, QPointF(160, 128))
            sample.assert_called_with(8, 32)
            self.assertEqual(sizes, [8, 32])
            after = d.image.copy()
            self.assertNotEqual(before, after)
            d.history()
            self.assertEqual(before, d.image)
            d.history(True)
            self.assertEqual(after, d.image)

    def test_effects(self):
        from hashlib import sha256

        from paintwisp.magic import EFFECTS

        d = Drawing(200, 200)
        d.tool = "Magic"
        images = set()
        for effect in EFFECTS:
            d.effect = effect
            d.begin(QPointF(32, 32))
            d.line(QPointF(32, 32), QPointF(150, 100))
            self.assertNotEqual(d.image, d.past[-1], effect)
            images.add(sha256(d.image.constBits()).digest())
            d.history()
        self.assertEqual(len(images), 20)

    def test_drawing(self):
        from PySide6.QtGui import QImage

        from paintwisp.controls import ART
        from paintwisp.raster import SHAPES

        d = Drawing(1920, 1080)
        d.text = "Hello"
        d.stamp = QImage(str(ART / "Birds3.png"))
        for tool in (
            "Marker",
            "Crayon",
            "Spray",
            "Rainbow",
            "Stamp",
            "Text",
            "Line",
            *SHAPES,
        ):
            if tool in SHAPES:
                d.tool = "Shape"
                d.shape = tool
            else:
                d.tool = tool
            d.begin(QPointF(200, 200))
            d.line(QPointF(200, 200), QPointF(900, 600))
            self.assertNotEqual(d.image, d.past[-1], tool)
            d.history()
            self.assertFalse(d.dirty)

    def test_fill_pick(self):
        d = Drawing(200, 200)
        d.begin(QPointF(40, 40))
        self.assertEqual(d.image.pixelColor(40, 40), d.color)
        self.assertEqual(d.image.pixelColor(160, 160), QColor("white"))
        d.tool = "Fill"
        d.color = QColor("red")
        d.begin(QPointF(100, 100))
        self.assertEqual(d.image.pixelColor(199, 199), d.color)
        d.tool = "Color Picker"
        d.begin(QPointF(40, 40))
        self.assertEqual(d.color, QColor("#5346d6"))
        self.assertEqual(len(d.past), 2)
