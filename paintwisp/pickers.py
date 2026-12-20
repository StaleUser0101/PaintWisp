"""Illustrated libraries and previews of the actual drawing tools."""

from random import Random

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import QButtonGroup, QHBoxLayout, QVBoxLayout, QWidget

from .controls import ART, CATEGORIES, Grid, Sheet, background_thumbnail, button, scroll, tile
from .lettering import FAMILIES, STYLES, preview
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


class Browser(Sheet):
    """Keep categories visible while browsing one small group of pictures."""

    def __init__(self, parent, title, categories, selected=0, width=960, height=690):
        super().__init__(parent, title)
        self.selection = None
        self.resize(
            min(parent.window().width() - 40, width),
            min(parent.window().height() - 40, height),
        )
        row = QHBoxLayout()
        self.body.addLayout(row, 1)
        rail = QWidget()
        column = QVBoxLayout(rail)
        column.setSpacing(2)
        column.setContentsMargins(1, 2, 4, 2)
        column.setAlignment(Qt.AlignTop)
        self.group = QButtonGroup(self)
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

    def pick(self, name):
        self.selection = name
        self.accept()


class Library(Browser):
    def __init__(self, parent, pages=False, current=None):
        self.pages = pages
        self.current = current
        categories = BOOKS if pages else [(name, name + "0") for name in CATEGORIES]
        selected = next((i for i, (name, _) in enumerate(categories)
                         if current and current.startswith(name)), 0)
        super().__init__(parent, "Coloring Pages" if pages else "Stamps", categories, selected)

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



SCENES = (
    "Coral Reef", "Moonlit Desert", "Mushroom Grove", "Snowy Peaks",
    "Palm Beach", "Sunny Farm", "Galaxy Glow", "Cherry Blossoms",
    "Autumn Trail", "Hidden Lagoon", "Castle Valley", "City Sunset",
    "Northern Lights", "Candy Hills", "Pirate Cove", "Campfire Stars",
    "Jungle Falls", "Wildflower Meadow", "Volcano Island", "Cloud Kingdom",
    "Red Rock Canyon", "Cozy Cottage", "Sunken Ship", "Moon Walk",
)
PLACES = (
    ("All", "icon", range(len(SCENES))),
    ("Wild places", "Plants0", (1, 3, 8, 16, 18, 20)),
    ("By the sea", "Ocean0", (0, 4, 9, 14, 22)),
    ("Make-believe", "Fantasy2", (2, 10, 13, 19, 21)),
    ("Day trips", "Vehicles4", (5, 7, 11, 17)),
    ("Starry skies", "Space1", (6, 12, 15, 23)),
)


class LandscapeGrid(Grid):
    """Grow each preview to fill its column up to the cached resolution."""

    def reflow(self):
        available = self.width() - 18
        self.cell = 224 if available < 548 else 274
        columns = max(1, available // self.cell)
        width = min(320, max(184, available // columns - 34))
        height = round(width * 9 / 16)
        size = QSize(width, height)
        if self.items[0].iconSize() != size:
            for item in self.items:
                item.setIconSize(size)
                item.setMinimumHeight(height + 44)
        super().reflow()
        self.setMinimumHeight(self.grid.minimumSize().height())


class Backgrounds(Browser):
    def __init__(self, parent):
        super().__init__(parent, "Backgrounds", [(n, art) for n, art, _ in PLACES], width=1140, height=730)

    def browse(self, index):
        self.group.button(index).setChecked(True)
        items = []
        clip = QPainterPath()
        clip.addRoundedRect(QRectF(0, 0, 320, 180), 16, 16)
        for i in PLACES[index][2]:
            name = f"bg{i}.jpg"
            image = QImage(320, 180, QImage.Format_ARGB32_Premultiplied)
            image.fill(Qt.transparent)
            with QPainter(image) as painter:
                painter.setRenderHint(QPainter.Antialiasing)
                painter.setClipPath(clip)
                painter.drawImage(0, 0, background_thumbnail(name))
            item = tile(SCENES[i], image, lambda n=name: self.pick(n), 240, 135)
            item.setAccessibleName(SCENES[i])
            item.setCheckable(True)
            item.setStyleSheet("QToolButton {padding:6px; border-radius:18px;}"
                               "QToolButton:hover,QToolButton:focus {border:3px solid #ffae22}")
            items.append(item)
        grid = LandscapeGrid(items, 274)
        grid.grid.setSpacing(12)
        grid.grid.setAlignment(Qt.AlignTop | Qt.AlignHCenter)
        grid.setMinimumHeight(grid.grid.minimumSize().height())
        self.content.setWidget(grid)
        self.content.verticalScrollBar().setValue(0)


class Fonts(Browser):
    def __init__(self, parent, drawing):
        self.drawing = drawing
        categories = list(zip(FAMILIES, ("tools11", "Animals0", "tools1", "Fantasy2", "Music0")))
        selected = next((i for i, group in enumerate(FAMILIES.values())
                         if drawing.font in group), 0)
        super().__init__(parent, "Choose a font", categories, selected, 780, 435)

    def browse(self, index):
        chip = self.group.button(index)
        chip.setChecked(True)
        items = []
        for name in FAMILIES[chip.text()]:
            image = preview(self.drawing.text.strip()[:12] or "Hello!", name,
                            "Normal", QColor("#4927a2"), 52, 208, 90)
            item = tile(name, image, lambda n=name: self.pick(n), 208, 90)
            item.setCheckable(True)
            item.setChecked(name == self.drawing.font)
            items.append(item)
        grid = Grid(items, 236)
        grid.grid.setAlignment(Qt.AlignTop | Qt.AlignHCenter)
        self.content.setWidget(grid)


class TextStyles(Sheet):
    def __init__(self, parent, drawing):
        super().__init__(parent, "Choose a text style")
        self.resize(min(self.width(), 730), min(self.height(), 470))
        items = []
        for name in STYLES:
            image = preview("Wow!", drawing.font, name, drawing.color, 66)
            item = tile(name, image, lambda n=name: self.pick(n), 192, 100)
            item.setCheckable(True)
            item.setChecked(name == drawing.text_style)
            items.append(item)
        grid = Grid(items, 216)
        grid.grid.setAlignment(Qt.AlignTop | Qt.AlignHCenter)
        self.body.addWidget(scroll(grid))
        self.body.addWidget(button("Back", self.reject))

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
