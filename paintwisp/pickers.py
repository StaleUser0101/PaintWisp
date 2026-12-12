"""Illustrated libraries and previews of the actual drawing tools."""

from random import Random

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPixmap
from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QVBoxLayout, QWidget

from .controls import ART, CATEGORIES, Grid, Sheet, button, scroll, tile
from .magic import EFFECTS, dab
from .raster import SHAPES, Drawing

# Each collection uses a cover drawn from the existing stamp library.
BOOKS = (
    ("Animal pals", "Animals0"),
    ("Adventure", "Vehicles4"),
    ("Fairy tales", "Fantasy2"),
    ("Nature", "Bugs0"),
    ("Happy days", "Celebrations2"),
    ("Showtime", "Music0"),
    ("Sports", "Sports1"),
    ("Discovery", "Space1"),
    ("Wildlife", "Birds2"),
    ("Places", "Vehicles21"),
)
BOOK_SIZE = 12

SWATCHES = ("#7745DB", "#00888D", "#E75448", "#3063D9", "#C72F89", "#188557")


def sample(name):
    """Render a deterministic full-color example, independent of canvas history."""
    image = QImage(192, 128, QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    with QPainter(image) as p:
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(Qt.NoPen)
        p.setBrush(
            QColor(
                "#352354" if name in ("Glitter", "Confetti", "Fireflies") else "#fff9ed"
            )
        )
        p.drawRoundedRect(QRectF(0, 0, 192, 128), 26, 26)
        if name in SHAPES:
            drawing = Drawing(1, 1)
            drawing.tool = "Shape"
            drawing.filled = True
            drawing.shape = name
            drawing.color = QColor(SWATCHES[SHAPES.index(name)])
            drawing.size = 5
            drawing.paint(p, QPointF(36, 18), QPointF(156, 110), None)
        else:
            color = QColor(SWATCHES[EFFECTS.index(name) % len(SWATCHES)])
            rng = Random(42)
            for x, y, size, step in (
                (51, 78, 29, 1),
                (112, 50, 38, 2),
                (153, 92, 16, 3),
            ):
                p.save()
                p.translate(x, y)
                p.scale(size, size)
                dab(p, name, color, step, rng)
                p.restore()
    return image


class Library(Sheet):
    """Keep categories visible while browsing one small group of pictures."""

    def __init__(self, parent, pages=False, current=None):
        super().__init__(parent, "Coloring Pages" if pages else "Stamps")
        self.selection = None
        self.pages = pages
        self.current = current
        self.resize(
            min(parent.window().width() - 40, 960),
            min(parent.window().height() - 40, 690),
        )
        row = QHBoxLayout()
        self.body.addLayout(row, 1)
        rail = QWidget()
        column = QVBoxLayout(rail)
        column.setSpacing(2)
        column.setContentsMargins(1, 2, 4, 2)
        column.setAlignment(Qt.AlignTop)
        self.group = QButtonGroup(self)
        categories = BOOKS if pages else [(name, name + "0") for name in CATEGORIES]
        selected = 0
        for index, (name, cover) in enumerate(categories):
            chip = button(name, lambda i=index: self.browse(i))
            chip.setIcon(QIcon(str(ART / f"{cover}.png")))
            chip.setIconSize(QSize(36, 36))
            chip.setCheckable(True)
            chip.setAutoDefault(False)
            chip.setMinimumHeight(44)
            chip.setStyleSheet("QPushButton { text-align:left; padding-left:6px; }")
            self.group.addButton(chip, index)
            column.addWidget(chip)
            if current and current.startswith(name):
                selected = index
        sidebar = scroll(rail)
        sidebar.setFixedWidth(max(176, rail.sizeHint().width() + 22))
        row.addWidget(sidebar)
        self.content = scroll(QWidget())
        row.addWidget(self.content, 1)
        self.body.addWidget(button("Back", self.reject))
        self.browse(selected)
        self.sidebar = sidebar

    def showEvent(self, event):
        super().showEvent(event)
        self.sidebar.ensureWidgetVisible(self.group.checkedButton())

    def browse(self, index):
        chip = self.group.button(index)
        chip.setChecked(True)
        if self.pages:
            first = index * BOOK_SIZE
            names = [f"page{i}.png" for i in range(first, first + BOOK_SIZE)]
            side = 146
        else:
            names = [f"{chip.text()}{i}.png" for i in range(25)]
            side = 88
        items = []
        for number, name in enumerate(names, 1):
            item = tile("", name, lambda n=name: self.pick(n), side, side)
            item.setAccessibleName(f"{chip.text()} {number}")
            if name == self.current:
                item.setCheckable(True)
                item.setChecked(True)
            items.append(item)
        # Let compact windows reflow without orphaning the last stamp on wide ones.
        grid = Grid(items, side + 23)
        grid.setMaximumWidth(586 if not self.pages else 715)
        self.content.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
        self.content.setWidget(grid)
        self.content.verticalScrollBar().setValue(0)
        if self.current in names:
            self.content.ensureWidgetVisible(items[names.index(self.current)])

    def pick(self, name):
        self.selection = name
        self.accept()


class StylePicker(Sheet):
    def __init__(self, parent, tool, current):
        super().__init__(
            parent, "Choose a shape" if tool == "Shape" else "Choose your magic"
        )
        self.selection = None
        shapes = tool == "Shape"
        choices = SHAPES if shapes else EFFECTS
        if shapes:
            self.resize(570, 420)
        items = []
        for name in choices:
            item = tile(name, sample(name), lambda n=name: self.pick(n), 112, 76)
            item.setMinimumWidth(135)
            item.setCheckable(True)
            item.setChecked(current == name)
            items.append(item)
        self.body.addWidget(scroll(Grid(items, 148)))
        self.body.addWidget(button("Back", self.reject))

    def pick(self, name):
        self.selection = name
        self.accept()


def show_sample(control, name):
    control.setIcon(QIcon(QPixmap.fromImage(sample(name))))
    control.setIconSize(QSize(59, 40))
    control.setText(name + "  ›")
    control.setAccessibleName("Change " + name)
