from datetime import datetime

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPixmap, QShortcut
from PySide6.QtWidgets import (
    QApplication, QButtonGroup, QColorDialog, QComboBox, QFrame, QGridLayout,
    QHBoxLayout, QLabel, QMainWindow, QMessageBox, QPushButton, QScrollArea,
    QSlider, QSpinBox, QToolButton, QVBoxLayout, QWidget,
)
from . import __version__, config, storage
from .canvas import Canvas
from .raster import Drawing

STYLE = """
QStatusBar, QLabel {color: palette(window-text)}
QComboBox, QSpinBox {min-height: 44px; font-size: 15px}
QPushButton, QToolButton {
 background: palette(button); color: palette(button-text);
 border: 1px solid palette(mid); border-radius: 12px; min-height: 40px; padding: 0 9px;
}
QPushButton:hover, QToolButton:hover {border-color: palette(highlight)}
QPushButton:checked, QPushButton#primary {
 background: palette(highlight); color: palette(highlighted-text); font-weight: bold;
}
QPushButton:disabled {color: palette(mid)}
QPushButton:focus, QToolButton:focus, QSpinBox:focus, QComboBox:focus {
 border: 2px dashed palette(text);
}
QLabel#title {font-size: 28px; font-weight: bold}
QLabel#heading {font-size: 18px; font-weight: bold}
QFrame#hero {border-radius: 22px; background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
 stop:0 #4235ab, stop:0.6 #7541b8, stop:1 #a73883)}
#hero QLabel {color: white; background: transparent}
#hero QPushButton {background:white; color:#45258c; font-weight:bold; min-height:50px}
QScrollArea {border: none}
QSlider::groove:horizontal {height:8px; background:palette(mid);border-radius:4px}
QSlider::handle:horizontal {width:26px; margin:-9px 0; background:palette(highlight);border-radius:13px}
"""


def button(text, action, shortcut=None):
    widget = QPushButton(text)
    widget.clicked.connect(lambda: action())
    if shortcut:
        widget.setShortcut(shortcut)
        widget.setToolTip(f"{text} ({shortcut})")
    return widget


def label(text, style):
    item = QLabel(text)
    item.setObjectName(style)
    return item


def scroll(content):
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setWidget(content)
    return area


class Home(QWidget):
    def __init__(self, window):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(28, 18, 28, 18)
        bar = QHBoxLayout()
        outer.addLayout(bar)
        bar.addWidget(label("PaintWisp", "title"))
        bar.addSpacing(8)
        bar.addWidget(QLabel(__version__))
        bar.addStretch()
        bar.addWidget(QLabel("Theme"))
        theme = QComboBox()
        theme.setAccessibleName("Theme")
        theme.addItems(list(config.THEMES))
        theme.setCurrentText(window.theme)
        theme.currentTextChanged.connect(window.apply_theme)
        bar.addWidget(theme)
        bar.addWidget(button("Help", window.help))
        content = QWidget()
        outer.addWidget(scroll(content))
        layout = QVBoxLayout(content)
        layout.setSpacing(16)
        hero = QFrame()
        hero.setObjectName("hero")
        card = QVBoxLayout(hero)
        card.setContentsMargins(28, 26, 28, 26)
        card.setSpacing(16)
        card.addWidget(label("What will you draw today?", "title"))
        card.addWidget(QLabel("Choose a canvas  ·  Width × height in pixels"))
        row = QHBoxLayout()
        card.addLayout(row)
        self.preset = QComboBox()
        self.preset.setAccessibleName("Canvas size")
        self.preset.setMinimumWidth(120)
        self.preset.addItems([*config.PRESETS, "Custom"])
        row.addWidget(self.preset, 1)
        self.dimensions = []
        for name in ("Width", "Height"):
            field = QSpinBox()
            field.setAccessibleName(name)
            field.setRange(1, config.LIMIT)
            field.setMinimumWidth(94)
            self.dimensions.append(field)
            if name == "Height":
                row.addWidget(QLabel("×"))
            row.addWidget(field)
        self.preset.currentTextChanged.connect(self.choose)
        self.choose(self.preset.currentText())
        row.addWidget(button("Start drawing", lambda: window.open_art(
            *(field.value() for field in self.dimensions))))
        layout.addWidget(hero)
        layout.addWidget(label("Recent artwork", "heading"))
        grid = QGridLayout()
        layout.addLayout(grid)
        try:
            files = storage.recent()
            if not files:
                layout.addWidget(QLabel("Save your first drawing to see it here."))
            for index, path in enumerate(files):
                tile = QToolButton()
                tile.setToolButtonStyle(Qt.ToolButtonTextUnderIcon)
                tile.setIconSize(QSize(140, 86))
                tile.setText(datetime.fromtimestamp(path.stat().st_mtime).strftime("%b %d · %H:%M:%S"))
                tile.setToolTip(str(path))
                try:
                    tile.setIcon(QIcon(QPixmap.fromImage(storage.read(path, True))))
                except OSError:
                    tile.setText("Unreadable PNG")
                    tile.setDisabled(True)
                tile.clicked.connect(lambda checked=False, p=path: window.open_art(path=p))
                grid.addWidget(tile, index//4, index%4)
        except OSError as exc:
            message = QLabel(f"Cannot list artwork. Check Pictures permissions. {exc}")
            message.setWordWrap(True)
            layout.addWidget(message)
        layout.addStretch()

    def choose(self, name):
        preset = config.PRESETS.get(name)
        for index, field in enumerate(self.dimensions):
            field.setReadOnly(bool(preset))
            if preset:
                field.setValue(preset[index])


class Studio(QWidget):
    def __init__(self, window, drawing):
        super().__init__()
        self.canvas = Canvas(drawing)
        self.drawing = drawing
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        bar = QHBoxLayout()
        layout.addLayout(bar)
        self.undo = button("Undo", self.history, "Ctrl+Z")
        self.redo = button("Redo", lambda: self.history(True), "Ctrl+Shift+Z")
        self.save = button("Save", window.save, "Ctrl+S")
        self.save.setObjectName("primary")
        bar.addWidget(button("Home", window.home))
        for control in (self.undo, self.redo, self.save):
            bar.addWidget(control)
        bar.addStretch()
        for text, factor, name in (("−", .8, "Zoom out"), ("Fit", None, "Fit canvas"),
                                   ("+", 1.25, "Zoom in")):
            control = button(text, lambda f=factor: self.canvas.magnify(f))
            control.setMinimumWidth(44)
            control.setAccessibleName(name)
            control.setToolTip(name)
            bar.addWidget(control)
        bar.addWidget(button("Full screen", window.fullscreen))
        layout.addWidget(self.canvas)
        self.tab = button("Tools ›", lambda: self.toggle(True))
        self.tab.setParent(self.canvas)
        self.tab.adjustSize()
        self.tab.move(4, 8)
        tools = QWidget()
        self.panel = scroll(tools)
        self.panel.setParent(self.canvas)
        self.panel.setAccessibleName("Drawing tools")
        column = QVBoxLayout(tools)
        head = QHBoxLayout()
        column.addLayout(head)
        self.pin = button("Pin", self.persist)
        self.pin.setCheckable(True)
        self.pin.setChecked(config.preferences().value("pin", False, type=bool))
        head.addWidget(self.pin)
        head.addWidget(button("Hide", lambda: self.toggle(False)))
        self.group = QButtonGroup(self)
        for name in ("Brush", "Pencil", "Eraser", "Pan"):
            tool = button(name, lambda n=name: self.select(n))
            tool.setCheckable(True)
            tool.setChecked(name == drawing.tool)
            self.group.addButton(tool)
            column.addWidget(tool)
        self.color = button("Color…", self.pick)
        column.addWidget(self.color)
        self.swatch(drawing.color)
        swatches = QGridLayout()
        column.addLayout(swatches)
        for i, name in enumerate(("black", "crimson", "darkorange", "gold",
                                  "seagreen", "dodgerblue", "indigo", "hotpink")):
            chip = button("", lambda n=name: self.swatch(QColor(n)))
            chip.setToolTip(name)
            chip.setAccessibleName(name)
            chip.setFixedSize(44, 44)
            chip.setStyleSheet(f"background:{name}; padding:0; border-radius:20px")
            swatches.addWidget(chip, i//4, i%4)
        self.size_label = QLabel()
        column.addWidget(self.size_label)
        slider = QSlider(Qt.Horizontal)
        slider.setAccessibleName("Tool size")
        slider.setRange(1, 128)
        slider.setMinimumHeight(44)
        slider.valueChanged.connect(self.resize_tip)
        slider.setValue(drawing.size)
        column.addWidget(slider)
        column.addStretch()
        self.canvas.changed.connect(self.refresh)
        self.canvas.started.connect(lambda: self.toggle(self.pin.isChecked()))
        self.toggle(True)
        self.refresh()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.panel.setGeometry(4, 8, max(240, self.panel.widget().minimumSizeHint().width()+26),
                               min(self.canvas.height()-16, self.panel.widget().sizeHint().height()+4))

    def toggle(self, visible):
        self.panel.setVisible(visible)
        self.tab.setVisible(not visible)

    def persist(self):
        config.preferences().setValue("pin", self.pin.isChecked())

    def select(self, name):
        self.drawing.tool = name
        self.canvas.setCursor(Qt.OpenHandCursor if name == "Pan" else Qt.CrossCursor)

    def resize_tip(self, size):
        self.drawing.size = size
        self.size_label.setText(f"Size   {size}")

    def pick(self):
        color = QColorDialog.getColor(self.drawing.color, self, "Choose a color")
        if color.isValid():
            self.swatch(color)

    def swatch(self, color):
        self.drawing.color = color
        icon = QPixmap(26, 26)
        icon.fill(color)
        self.color.setIcon(QIcon(icon))
        self.color.setIconSize(icon.size())
        self.color.setAccessibleName("Color " + color.name())

    def history(self, redo=False):
        self.drawing.history(redo)
        self.canvas.update()
        self.refresh()

    def refresh(self):
        idle = self.canvas.previous is None
        self.undo.setEnabled(idle and bool(self.drawing.past))
        self.redo.setEnabled(idle and bool(self.drawing.future))
        self.save.setEnabled(idle)
        self.window().setWindowModified(self.drawing.dirty)


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.writer = self.studio = None
        self.setWindowTitle(f"PaintWisp {__version__}[*]")
        self.setMinimumSize(740, 480)
        self.resize(1080, 740)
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
        QApplication.setPalette(self.system if name == "System" else config.palette(name))
        self.setStyleSheet("")
        self.setStyleSheet(STYLE)
        if persist:
            config.preferences().setValue("theme", name)

    def help(self):
        QMessageBox.information(self, "Drawing help",
            "Tap or drag to draw. Choose Pan to move the paper. Fit centers it. "
            "Pin keeps tools open. Hide and Tools switch the panel.\n\n"
            "Ctrl+Z undoes, Ctrl+Shift+Z redoes. Ctrl+S saves a new PNG in "
            "Pictures/PaintWisp. F11 toggles full screen and Esc leaves it.")

    def fullscreen(self):
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    def leave_fullscreen(self):
        if self.isFullScreen():
            self.showNormal()

    def open_art(self, width=None, height=None, path=None):
        try:
            image = storage.read(path) if path else None
            if image is not None:
                width, height = image.width(), image.height()
            drawing = Drawing(width, height, image)
        except (OSError, ValueError) as exc:
            QMessageBox.warning(self, "Cannot open canvas", str(exc))
            return
        self.studio = Studio(self, drawing)
        self.setCentralWidget(self.studio)
        self.studio.refresh()
        self.statusBar().showMessage(f"{width} × {height}    ·    F1 for help")

    def save(self, afterwards=None):
        if self.writer or not self.studio or self.studio.canvas.previous is not None:
            return
        self.afterwards = afterwards
        self.studio.setDisabled(True)
        self.statusBar().showMessage("Saving…")
        self.writer = storage.Writer(self.studio.drawing.image)
        self.writer.result.connect(self.saved)
        self.writer.start()

    def saved(self, path, error):
        self.writer.wait()
        self.writer.deleteLater()
        self.writer = None
        self.studio.setEnabled(True)
        if error:
            self.statusBar().showMessage("Save failed")
            QMessageBox.warning(self, "Drawing still open",
                f"Could not save. Check free space and Pictures permissions.\n{error}")
            return
        drawing = self.studio.drawing
        drawing.saved = drawing.image.cacheKey()
        self.studio.refresh()
        self.statusBar().showMessage(f"Saved to {path}")
        if self.afterwards:
            self.afterwards()

    def can_leave(self, afterwards):
        if self.writer or (self.studio and self.studio.canvas.previous is not None):
            return False
        if not self.studio or not self.studio.drawing.dirty:
            return True
        choice = QMessageBox.question(self, "Unsaved drawing", "Save your drawing first?",
            QMessageBox.Save | QMessageBox.Discard | QMessageBox.Cancel, QMessageBox.Save)
        if choice == QMessageBox.Save:
            self.save(afterwards)
        return choice == QMessageBox.Discard

    def home(self):
        if self.can_leave(self.home):
            self.studio = None
            self.setWindowModified(False)
            self.statusBar().clearMessage()
            self.setCentralWidget(Home(self))

    def closeEvent(self, event):
        if not self.can_leave(self.close):
            event.ignore()
