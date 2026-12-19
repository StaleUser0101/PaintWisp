"""Shared studio controls and artwork catalog."""

from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPixmap
from PySide6.QtWidgets import (
    QDialog,
    QGridLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QScroller,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

ART = Path(__file__).with_name("art")
CATEGORIES = (
    "Animals",
    "Birds",
    "Ocean",
    "Bugs",
    "Plants",
    "Food",
    "Vehicles",
    "Space",
    "Fantasy",
    "Sports",
    "Music",
    "Celebrations",
)


def style(palette):
    dark = palette.window().color().lightness() < 128
    bg = palette.window().color().name()
    ink = palette.windowText().color().name()
    card = palette.button().color().lighter(108 if dark else 112).name()
    edge = QColor(card).lighter(137).name() if dark else "#d5d7ed"
    accent = (
        palette.highlight().color().name()
        if palette.highlight().color().lightness() < 120
        else "#6241d5"
    )
    return f"""
    QMainWindow,QDialog {{background:{bg}}}
    QWidget {{color:{ink};font-size:14px;}}
    QLabel#title {{font-size:24px;font-weight:800;}}
    QLabel#heading {{font-size:18px;font-weight:700;}}
    QFrame#panel,QFrame#bar {{background:{card};border:1px solid {edge};border-radius:20px;}}
    QScrollArea,QScrollArea > QWidget > QWidget {{background:transparent;border:none;}}
    QPushButton,QToolButton,QComboBox,QSpinBox,QLineEdit {{
      background:{card};color:{ink};border:1px solid {edge};border-bottom:3px solid {edge};
      border-radius:14px;padding:0 10px;font-weight:600;
    }}
    QPushButton,QComboBox,QSpinBox,QLineEdit {{min-height:40px}}
    QToolButton {{padding:4px}}
    QPushButton#primary,QPushButton:checked,QToolButton:checked {{
      background:{accent};color:white;border-color:{accent};border-bottom-color:#37237d;
    }}
    QPushButton:hover,QToolButton:hover,QPushButton:focus,QToolButton:focus,
    QComboBox:focus,QLineEdit:focus,QSpinBox:focus {{border:2px solid #f49b16;}}
    QPushButton:pressed,QToolButton:pressed {{background:#ffe287;color:#241938}}
    QPushButton:disabled,QToolButton:disabled {{color:#898999;border-color:transparent}}
    QSlider::groove:horizontal {{height:9px;background:{edge};border-radius:4px}}
    QSlider::handle:horizontal {{width:28px;margin:-10px 0;background:{accent};border-radius:14px}}
    QScrollBar:vertical {{width:12px;background:transparent}}
    QScrollBar::handle:vertical {{background:{edge};min-height:28px;border-radius:6px}}
    QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical {{height:0}}
    """


def button(text, action, shortcut=None, primary=False):
    widget = QPushButton(text)
    widget.clicked.connect(lambda: action())
    if shortcut:
        widget.setShortcut(shortcut)
        widget.setToolTip(f"{text} ({shortcut})")
    if primary:
        widget.setObjectName("primary")
    return widget


def label(text, kind="heading"):
    item = QLabel(text)
    item.setObjectName(kind)
    return item


def picture(name, width, height):
    item = QLabel()
    item.setPixmap(
        QPixmap(str(ART / name)).scaled(
            width * 2, height * 2, Qt.KeepAspectRatio, Qt.SmoothTransformation
        )
    )
    pix = item.pixmap()
    pix.setDevicePixelRatio(2)
    item.setPixmap(pix)
    item.setAccessibleName(name.split(".")[0])
    return item


def tile(title, image, action, width=120, height=82):
    item = QToolButton()
    item.setToolButtonStyle(
        Qt.ToolButtonTextUnderIcon if title else Qt.ToolButtonIconOnly
    )
    item.setIconSize(QSize(width, height))
    item.setMinimumHeight(height + (34 if title else 12))
    item.setIcon(
        QIcon(QPixmap.fromImage(image))
        if isinstance(image, QImage)
        else QIcon(str(ART / image))
    )
    item.setText(title)
    item.clicked.connect(lambda: action())
    return item


def scroll(content):
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setWidget(content)
    QScroller.grabGesture(area.viewport(), QScroller.TouchGesture)
    return area


class Grid(QWidget):
    """Reflow equal-size choices as their available width changes."""

    def __init__(self, items, cell=150, columns=0):
        super().__init__()
        from PySide6.QtWidgets import QLayout

        self.grid = QGridLayout(self)
        self.grid.setSizeConstraint(QLayout.SetNoConstraint)
        self.grid.setAlignment(Qt.AlignTop | Qt.AlignLeft)
        self.items = items
        self.cell = cell
        self.fixed = columns
        self.columns = 0
        self.reflow()

    def minimumSizeHint(self):
        # A previous wide layout must never force horizontal scrolling.
        return QSize(self.cell, self.grid.minimumSize().height())

    def reflow(self):
        cols = self.fixed or max(1, (self.width() - 18) // self.cell)
        if cols != self.columns:
            self.columns = cols
            for i, item in enumerate(self.items):
                self.grid.addWidget(item, i // cols, i % cols)
            self.setMinimumHeight(self.grid.minimumSize().height())
            self.updateGeometry()

    def resizeEvent(self, event):
        self.reflow()
        super().resizeEvent(event)


class Sheet(QDialog):
    def __init__(self, parent, title):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.body = QVBoxLayout(self)
        self.body.setContentsMargins(20, 16, 20, 16)
        self.body.setSpacing(12)
        self.body.addWidget(label(title, "title"))
        self.resize(
            min(850, parent.window().width() - 40),
            min(610, parent.window().height() - 50),
        )


@lru_cache(maxsize=24)
def background_thumbnail(name):
    return QImage(str(ART / ("thumb-" + name)))


def choose(parent, title, names, side=142):
    dialog = Sheet(parent, title)
    dialog.selection = None

    def pick(name):
        dialog.selection = name
        dialog.accept()

    items = []
    for index, name in enumerate(names):
        item = tile("", background_thumbnail(name), lambda n=name: pick(n), side, side)
        item.setAccessibleName(f"{title} {index + 1}")
        items.append(item)
    dialog.body.addWidget(scroll(Grid(items, side + 22)))
    dialog.body.addWidget(button("Back", dialog.reject))
    dialog.exec()
    dialog.deleteLater()
    return dialog.selection
