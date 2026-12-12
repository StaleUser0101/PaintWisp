from pathlib import Path

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon, QPainter, QShortcut
from PySide6.QtWidgets import QApplication, QFileDialog, QMainWindow, QMessageBox

from . import __version__, config, storage
from .controls import ART, Sheet, button, style
from .home import Home
from .raster import Drawing
from .studio import Studio


def print_image(image, printer):
    painter = QPainter()
    if not painter.begin(printer):
        raise OSError("Printer is unavailable")
    viewport = painter.viewport()
    size = image.size().scaled(viewport.size(), Qt.KeepAspectRatio)
    rect = viewport
    center = rect.center()
    rect.setSize(size)
    rect.moveCenter(center)
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    painter.drawImage(rect, image)
    if not painter.end():
        raise OSError("Printing failed")


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.writer = self.studio = self.backup = self.draft = None
        self.timer = QTimer(self)
        self.timer.setInterval(30000)
        self.timer.timeout.connect(self.autosave)
        self.setWindowTitle(f"PaintWisp {__version__}[*]")
        self.setWindowIcon(QIcon(str(ART / "icon.png")))
        self.setMinimumSize(740, 480)
        self.resize(1120, 780)
        self.system = QApplication.palette()
        name = config.preferences().value("theme", "System")
        self.apply_theme(name if name in config.THEMES else "System", False)
        QShortcut("F11", self, activated=self.fullscreen)
        QShortcut("Esc", self, activated=self.leave_fullscreen)
        QShortcut("F1", self, activated=self.help)
        self.statusBar().setSizeGripEnabled(False)
        self.home()

    def apply_theme(self, name, persist=True):
        self.theme = name
        QApplication.setPalette(
            self.system if name == "System" else config.palette(name)
        )
        self.setStyleSheet("")
        self.setStyleSheet(
            style(self.system if name == "System" else config.palette(name))
        )
        if persist:
            config.preferences().setValue("theme", name)

    def help(self):
        QMessageBox.information(
            self,
            "Drawing help",
            "Tap or drag to draw. Select a tool, then open Style to change its settings. "
            "Type text before placing it. Choose Pan to move the paper. Fit centers it. "
            "Pin each panel separately.\n\nCtrl+Z undoes, Ctrl+Shift+Z redoes. "
            "Ctrl+S saves a new PNG in Pictures/PaintWisp. Output exports or prints. "
            "F11 toggles full screen and Esc leaves it.",
        )

    def fullscreen(self):
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    def leave_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()

    def open_art(
        self,
        width=None,
        height=None,
        path=None,
        template=False,
        importing=False,
        recovering=False,
    ):
        try:
            image = (
                storage.read(path, importing=importing or template) if path else None
            )
            if template:
                if path.suffix == ".png":
                    image = image.scaled(
                        1448, 1448, Qt.IgnoreAspectRatio, Qt.SmoothTransformation
                    )
                else:
                    image = image.scaled(
                        1920, 1080, Qt.IgnoreAspectRatio, Qt.SmoothTransformation
                    )
            if image is not None:
                width, height = image.width(), image.height()
            drawing = Drawing(width, height, image)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "Cannot open canvas", str(exc))
            return
        if recovering:
            drawing.saved = None
        self.snapshot = None
        self.studio = Studio(self, drawing)
        self.setCentralWidget(self.studio)
        self.studio.refresh()
        self.statusBar().showMessage(f"{width} × {height}    ·    F1 for help")
        if config.preferences().value("recovery", True, type=bool):
            self.timer.start()

    def autosave(self):
        if (
            not self.studio
            or self.writer
            or self.backup
            or self.studio.canvas.previous is not None
        ):
            return
        drawing = self.studio.drawing
        if not drawing.dirty or self.snapshot == drawing.image.cacheKey():
            return
        try:
            target = storage.unique(storage.drafts())
        except OSError as error:
            self.statusBar().showMessage(f"Recovery unavailable. {error}")
            return
        self.backup = storage.Writer(drawing.image, target, True)
        self.pending_snapshot = drawing.image.cacheKey()
        self.backup.result.connect(self.backed_up)
        self.backup.start()

    def backed_up(self, path, error):
        self.backup.wait()
        self.backup.deleteLater()
        self.backup = None
        if error:
            self.statusBar().showMessage(f"Recovery failed. Save a copy. {error}")
            return
        self.clear_draft()
        self.draft = Path(path)
        self.snapshot = self.pending_snapshot
        self.statusBar().showMessage("Recovery copy saved", 3000)

    def clear_draft(self):
        if self.draft:
            try:
                self.draft.unlink(missing_ok=True)
            except OSError:
                self.statusBar().showMessage("Earlier copy kept in Recovery.")
        self.draft = self.snapshot = None

    def output(self):
        dialog = Sheet(self, "Export or print")
        for name in ("PNG", "JPEG", "Print"):
            dialog.body.addWidget(
                button(
                    name,
                    lambda n=name: dialog.done({"PNG": 1, "JPEG": 2, "Print": 3}[n]),
                )
            )
        dialog.body.addStretch()
        dialog.body.addWidget(button("Cancel", dialog.reject))
        result = dialog.exec()
        if result == 3:
            try:
                from PySide6.QtPrintSupport import QPrintDialog, QPrinter

                printer = QPrinter(QPrinter.HighResolution)
                if QPrintDialog(printer, self).exec():
                    print_image(self.studio.drawing.image, printer)
            except (ImportError, OSError) as exc:
                QMessageBox.warning(self, "Cannot print", str(exc))
        elif result:
            suffix = ".png" if result == 1 else ".jpg"
            name, _ = QFileDialog.getSaveFileName(
                self,
                "Export to a new file",
                "Drawing" + suffix,
                f"Image (*{suffix})",
                options=QFileDialog.DontConfirmOverwrite,
            )
            if name:
                target = Path(name)
                if target.suffix.lower() != suffix:
                    target = Path(name + suffix)
                self.save(target=target)

    def save(self, afterwards=None, target=None):
        if self.writer or not self.studio or self.studio.canvas.previous is not None:
            return
        if self.backup:
            self.statusBar().showMessage(
                "Finishing recovery copy. Try Save again in a moment."
            )
            return
        self.afterwards = afterwards
        self.exporting = target is not None
        self.studio.setDisabled(True)
        self.statusBar().showMessage("Saving…")
        self.writer = storage.Writer(self.studio.drawing.image, target)
        self.writer.result.connect(self.saved)
        self.writer.start()

    def saved(self, path, error):
        self.writer.wait()
        self.writer.deleteLater()
        self.writer = None
        self.studio.setEnabled(True)
        if error:
            self.statusBar().showMessage("Save failed")
            QMessageBox.warning(
                self,
                "Drawing still open",
                f"Could not save. Choose a new filename and check free space and permissions.\n{error}",
            )
            return
        if not self.exporting:
            drawing = self.studio.drawing
            drawing.saved = drawing.image.cacheKey()
            self.clear_draft()
            self.studio.refresh()
        self.statusBar().showMessage(f"Saved to {path}")
        if self.afterwards:
            self.afterwards()

    def can_leave(self, afterwards):
        if self.backup:
            self.statusBar().showMessage(
                "Finishing recovery copy. Please try again shortly."
            )
            return False
        if self.writer or (self.studio and self.studio.canvas.previous is not None):
            return False
        if not self.studio or not self.studio.drawing.dirty:
            return True
        choice = QMessageBox.question(
            self,
            "Unsaved drawing",
            "Save your drawing first?",
            QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel,
            QMessageBox.Save,
        )
        if choice == QMessageBox.Save:
            self.save(afterwards)
        return choice == QMessageBox.Discard

    def home(self):
        if self.can_leave(self.home):
            self.timer.stop()
            self.clear_draft()
            self.studio = None
            self.setWindowModified(False)
            self.statusBar().clearMessage()
            self.setCentralWidget(Home(self))

    def closeEvent(self, event):
        if not self.can_leave(self.close):
            event.ignore()
        else:
            self.timer.stop()
            self.clear_draft()
