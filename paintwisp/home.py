from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (
    QButtonGroup,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from . import __version__, config, storage
from .controls import ART, Grid, Sheet, button, choose, label, picture, scroll, tile
from .pickers import Library


class Sizes(Sheet):
    def __init__(self, parent):
        super().__init__(parent, "Choose your canvas")
        self.options = QButtonGroup(self)
        grid = QGridLayout()
        fields = QHBoxLayout()
        self.dimensions = []
        for name in ("Width", "Height"):
            field = QSpinBox()
            field.setRange(1, config.LIMIT)
            field.setAccessibleName(name)
            fields.addWidget(QLabel(name))
            fields.addWidget(field)
            self.dimensions.append(field)
        for i, (name, (w, h)) in enumerate(config.PRESETS.items()):
            item = button(f"{name}\n{w} × {h}", lambda n=name: self.select(n))
            icon = QPixmap(60, 60)
            icon.fill(Qt.transparent)
            with QPainter(icon) as p:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(("#ffb72c", "#fb7390", "#13bda4")[i % 3]))
                p.drawRoundedRect(
                    4, 4, int(52 * w / max(w, h)), int(52 * h / max(w, h)), 5, 5
                )
            item.setIcon(QIcon(icon))
            item.setIconSize(QSize(56, 56))
            item.setMinimumHeight(76)
            item.setCheckable(True)
            self.options.addButton(item)
            grid.addWidget(item, i // 3, i % 3)
        self.body.addLayout(grid)
        custom = button("Custom", lambda: self.select("Custom"))
        custom.setCheckable(True)
        self.options.addButton(custom)
        fields.insertWidget(0, custom)
        self.body.addLayout(fields)
        self.options.buttons()[0].setChecked(True)
        self.select("Wide")
        self.body.addStretch()
        self.body.addWidget(button("Start drawing", self.accept, primary=True))
        self.resize(self.width(), 350)

    def select(self, name):
        for i, field in enumerate(self.dimensions):
            field.setReadOnly(name != "Custom")
            if name in config.PRESETS:
                field.setValue(config.PRESETS[name][i])


class Home(QWidget):
    def __init__(self, window):
        super().__init__()
        self.main = window
        content = QWidget()
        outer = QVBoxLayout(self)
        outer.addWidget(scroll(content))
        layout = QVBoxLayout(content)
        layout.setContentsMargins(16, 8, 16, 20)
        layout.setSpacing(14)
        header = QHBoxLayout()
        layout.addLayout(header)
        header.addWidget(picture("fairy.png", 124, 142))
        header.addWidget(picture("wordmark.png", 280, 112))
        header.addStretch()
        header.addWidget(button("Import", self.import_image))
        header.addWidget(button("Settings", self.settings))
        layout.addWidget(label("What will you make today?", "title"))
        row = QHBoxLayout()
        row.setSpacing(15)
        layout.addLayout(row)
        self.cards = []
        for i, (name, action, base, edge) in enumerate(
            [
                ("New Drawing", self.new, "#6741cf", "#412295"),
                ("Coloring Pages", lambda: self.template(True), "#c02965", "#841045"),
                ("Backgrounds", lambda: self.template(False), "#007d83", "#05515f"),
            ]
        ):
            card = tile(name, f"card{i}.png", action, 165, 145)
            card.setStyleSheet(f"""QToolButton {{background:{base};color:white;border:3px solid {base};
                border-bottom:7px solid {edge};border-radius:24px;padding:12px;font-size:19px;font-weight:800}}
                QToolButton:hover,QToolButton:focus {{border-color:#ffcc46}}
                QToolButton:pressed {{border-bottom:2px solid {edge}}}""")
            row.addWidget(card, 1)
            self.cards.append(card)
        actions = QHBoxLayout()
        actions.addWidget(label("Recent artwork"))
        actions.addStretch()
        actions.addWidget(button("Recovery", lambda: self.gallery(True)))
        actions.addWidget(button("Gallery", lambda: self.gallery(False), primary=True))
        layout.addLayout(actions)
        try:
            files = storage.recent()
            if files:
                self.recent = Grid([self.thumbnail(path) for path in files], 166)
                layout.addWidget(self.recent)
            else:
                layout.addWidget(
                    QLabel("Your drawings will appear here after you save.")
                )
        except OSError as error:
            layout.addWidget(QLabel(str(error)))
        try:
            if storage.listing(storage.drafts()):
                layout.insertWidget(
                    1,
                    button(
                        "Open recovery drawings",
                        lambda: self.gallery(True),
                        primary=True,
                    ),
                )
        except OSError as error:
            layout.addWidget(QLabel(str(error)))
        layout.addStretch()
        layout.addWidget(QLabel(f"PaintWisp  {__version__}    ·    F1   Help"))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        side = max(110, min(218, self.height() // 4, self.width() // 4))
        for card in self.cards:
            card.setIconSize(QSize(side, side))
            card.setMinimumHeight(side + 72)
            card.setFixedWidth(max(186, (self.width() - 126) // 3))

    def new(self):
        sizes = Sizes(self)
        if sizes.exec():
            self.main.open_art(*(f.value() for f in sizes.dimensions))

    def template(self, pages):
        if pages:
            library = Library(self, pages=True)
            library.exec()
            choice = library.selection
            library.deleteLater()
        else:
            choice = choose(self, "Backgrounds", [f"bg{i}.jpg" for i in range(24)])
        if choice:
            self.main.open_art(path=ART / choice, template=True)

    def import_image(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Import a picture",
            "",
            "Pictures (*.png *.jpg *.jpeg *.PNG *.JPG *.JPEG)",
        )
        if path:
            self.main.open_art(path=Path(path), importing=True)

    def settings(self):
        dialog = Sheet(self, "Studio settings")
        prefs = config.preferences()
        dialog.resize(min(520, dialog.width()), 390)
        dialog.body.addWidget(label("Appearance"))
        themes = QComboBox()
        themes.setAccessibleName("Theme")
        themes.addItems(list(config.THEMES))
        themes.setCurrentText(self.main.theme)
        themes.currentTextChanged.connect(self.main.apply_theme)
        dialog.body.addWidget(themes)
        dialog.body.addWidget(label("Workspace"))
        for key, title, default in (
            ("hide", "Automatically hide unpinned panels", True),
            ("recovery", "Automatically save recovery copies", True),
        ):
            option = QCheckBox(title)
            option.setMinimumHeight(44)
            option.setChecked(prefs.value(key, default, type=bool))
            option.toggled.connect(lambda checked, k=key: prefs.setValue(k, checked))
            dialog.body.addWidget(option)
        dialog.body.addWidget(QLabel("Save location   ·   Pictures / PaintWisp"))
        dialog.body.addStretch()
        dialog.body.addWidget(button("Done", dialog.accept, primary=True))
        dialog.exec()

    def thumbnail(self, path, action=None):
        try:
            image = storage.read(path, True)
            date = datetime.fromtimestamp(path.stat().st_mtime).strftime(
                "%b %d · %H:%M"
            )
            item = tile(
                date, image, action or (lambda: self.main.open_art(path=path)), 140, 94
            )
            item.setToolTip(path.name)
            return item
        except OSError:
            item = button("Unreadable", lambda: None)
            item.setDisabled(True)
            return item

    def gallery(self, recovery):
        dialog = Sheet(self, "Recovery" if recovery else "Gallery")
        try:
            files = storage.listing(storage.drafts() if recovery else storage.folder())
        except OSError as exc:
            QMessageBox.warning(self, "Cannot list pictures", str(exc))
            return

        def open_file(path):
            dialog.accept()
            self.main.open_art(path=path, recovering=recovery)

        def trash(path, box):
            if (
                QMessageBox.question(
                    dialog,
                    "Move to Trash?",
                    f"Move {path.name} to Trash?",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No,
                )
                != QMessageBox.Yes
            ):
                return
            from PySide6.QtCore import QFile

            ok, _ = QFile.moveToTrash(str(path))
            if not ok:
                QMessageBox.warning(dialog, "Kept picture", "Trash is unavailable.")
            else:
                box.hide()
                dialog.changed = True

        dialog.changed = False
        gallery = scroll(QWidget())
        page = QLabel()
        index = 0

        def show_page(delta):
            nonlocal index
            index += delta
            boxes = []
            for path in files[index : index + 12]:
                boxes.append(entry(path))
            gallery.setWidget(Grid(boxes, 194))
            page.setText(f"{index + 1}–{min(len(files), index + 12)} of {len(files)}")
            previous.setEnabled(index > 0)
            following.setEnabled(index + 12 < len(files))

        def entry(path):
            box = QWidget()
            column = QVBoxLayout(box)
            column.addWidget(self.thumbnail(path, lambda p=path: open_file(p)))
            column.addWidget(button("Trash", lambda p=path, b=box: trash(p, b)))
            return box

        if files:
            dialog.body.addWidget(gallery)
            previous = button("Previous", lambda: show_page(-12))
            following = button("Next", lambda: show_page(12))
            if len(files) > 12:
                navigation = QHBoxLayout()
                for widget in (previous, page, following):
                    navigation.addWidget(widget)
                dialog.body.addLayout(navigation)
            show_page(0)
        else:
            dialog.body.addWidget(QLabel("No pictures here yet."))
        dialog.body.addWidget(button("Back", dialog.reject))
        if not dialog.exec() and dialog.changed:
            self.main.home()
