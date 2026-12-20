from PySide6.QtCore import QEvent, QRect, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QImage, QPainter, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QCheckBox,
    QColorDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QSlider,
    QVBoxLayout,
    QWidget,
)

from . import config
from .canvas import Canvas
from .controls import ART, button, label, scroll, tile
from .lettering import preview
from .pickers import Fonts, TextStyles, Library, StylePicker, show_sample
from .raster import TOOLS

COLORS = (
    "#211837",
    "#ffffff",
    "#ee3059",
    "#ff8534",
    "#ffd435",
    "#3aad54",
    "#09b9b3",
    "#1876ea",
    "#5346d6",
    "#a438d1",
    "#ef52a3",
    "#88543d",
    "#643726",
    "#bd764d",
    "#e6a978",
    "#ffdfc2",
    "#666677",
    "#bac4ce",
    "#902031",
    "#ffbe8a",
    "#fcf29a",
    "#8ad373",
    "#185f48",
    "#075791",
    "#a6d9fb",
    "#ceb3ff",
    "#ffa7cf",
    "#b19474",
)


class RandomSizeButton(QPushButton):
    """The switch and die are painted parts of a single checkable button."""

    def __init__(self):
        super().__init__("Random Size")
        self.setCheckable(True)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setAttribute(Qt.WA_AcceptTouchEvents)
        self.setStyleSheet("padding-left: 39px; padding-right: 65px;")
        self.die = QIcon(str(ART / "dice.png"))

    def event(self, event):
        # Handle taps before Qt combines rapid touches into a mouse double-click.
        kind = event.type()
        if kind == QEvent.TouchBegin:
            self.setDown(True)
        elif kind == QEvent.TouchCancel:
            self.setDown(False)
        elif kind in (QEvent.TouchUpdate, QEvent.TouchEnd):
            point = event.points()[0]
            movement = point.position() - point.pressPosition()
            if (
                len(event.points()) != 1
                or movement.manhattanLength() >= QApplication.startDragDistance()
                or not self.rect().contains(point.position().toPoint())
            ):
                self.setDown(False)
            if kind == QEvent.TouchEnd and self.isDown():
                self.setDown(False)
                self.click()
        else:
            return super().event(event)
        event.accept()
        return True

    def paintEvent(self, event):
        super().paintEvent(event)
        on = self.isChecked()
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.Antialiasing)
            mid = self.height() // 2
            self.die.paint(painter, QRect(8, mid - 14, 28, 28))
            track = QRect(self.width() - 62, mid - 12, 54, 24)
            ink = QColor("#202343")
            painter.setPen(Qt.NoPen if on else QColor("#adb4d3"))
            painter.setBrush(Qt.white if on else ink)
            painter.drawRoundedRect(track, 12, 12)
            foreground = ink if on else QColor("white")
            painter.setPen(Qt.NoPen)
            painter.setBrush(foreground)
            painter.drawEllipse(track.x() + (33 if on else 3), mid - 9, 18, 18)
            font = painter.font()
            font.setPixelSize(12)
            painter.setFont(font)
            painter.setPen(foreground)
            label = track.adjusted(0, 0, -20, 0) if on else track.adjusted(20, 0, 0, 0)
            painter.drawText(label, Qt.AlignCenter, "On" if on else "Off")


class Panel(QFrame):
    def __init__(self, canvas, title, key, right=False):
        super().__init__(canvas)
        self.setObjectName("panel")
        self.right = right
        self.key = key
        self.tab = button(title, lambda: self.toggle(True))
        self.tab.setParent(canvas)
        self.tab.adjustSize()
        self.tab.setAccessibleName("Show " + title)
        outer = QVBoxLayout(self)
        header = QHBoxLayout()
        header.addWidget(label(title))
        header.addStretch()
        self.pin = button(
            "", lambda: config.preferences().setValue(key, self.pin.isChecked())
        )
        self.pin.setAccessibleName("Pin " + title)
        self.pin.setToolTip("Pin " + title)
        icon = QIcon()
        icon.addFile(str(ART / "unpinned.png"), QSize(), QIcon.Normal, QIcon.Off)
        icon.addFile(str(ART / "pinned.png"), QSize(), QIcon.Normal, QIcon.On)
        self.pin.setIcon(icon)
        self.pin.setIconSize(QSize(34, 34))
        self.pin.setCheckable(True)
        self.pin.setChecked(config.preferences().value(key, False, type=bool))
        header.addWidget(self.pin)
        hide = button("‹" if not right else "›", lambda: self.toggle(False))
        hide.setMinimumWidth(44)
        hide.setAccessibleName("Hide " + title)
        hide.setToolTip("Hide " + title)
        header.addWidget(hide)
        outer.addLayout(header)
        content = QWidget()
        self.body = QVBoxLayout(content)
        self.body.setContentsMargins(2, 2, 2, 2)
        self.body.setSpacing(7)
        self.body.setAlignment(Qt.AlignTop)
        outer.addWidget(scroll(content))
        self.toggle(True)

    def place(self):
        canvas = self.parentWidget()
        width = 254 if self.right else 235
        height = min(canvas.height() - 28, self.body.sizeHint().height() + 94)
        self.setGeometry(
            canvas.width() - width - 12 if self.right else 12, 12, width, height
        )
        self.tab.move(canvas.width() - self.tab.width() - 6 if self.right else 6, 12)

    def toggle(self, show):
        self.setVisible(show)
        self.tab.setVisible(not show)
        self.place()


class Studio(QWidget):
    def __init__(self, window, drawing):
        super().__init__()
        self.canvas = Canvas(drawing)
        self.drawing = drawing
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 0)
        frame = QFrame()
        frame.setObjectName("bar")
        bar = QHBoxLayout(frame)
        bar.setContentsMargins(9, 6, 9, 6)
        layout.addWidget(frame)
        home = button("", window.home)
        home.setAccessibleName("Home")
        contents = QHBoxLayout(home)
        contents.setContentsMargins(10, 4, 10, 4)
        contents.setSpacing(10)
        mascot = QLabel()
        mascot.setPixmap(
            window.windowIcon().pixmap(QSize(31, 31), home.devicePixelRatioF())
        )
        mascot.setFixedSize(31, 31)
        caption = QLabel("Home")
        caption.setStyleSheet("font-weight: 600")
        for part in (mascot, caption):
            part.setAttribute(Qt.WA_TransparentForMouseEvents)
            contents.addWidget(part)
        home.setFixedWidth(contents.sizeHint().width() + 2)
        bar.addWidget(home)
        self.undo = button("Undo", self.history, "Ctrl+Z")
        self.redo = button("Redo", lambda: self.history(True), "Ctrl+Shift+Z")
        self.save = button("Save", window.save, "Ctrl+S", True)
        for control in (
            self.undo,
            self.redo,
            self.save,
            button("Output…", window.output),
        ):
            bar.addWidget(control)
        bar.addStretch()
        for text, factor, name in (
            ("−", 0.8, "Zoom out"),
            ("Fit", None, "Fit canvas"),
            ("+", 1.25, "Zoom in"),
        ):
            control = button(text, lambda f=factor: self.canvas.magnify(f))
            control.setMinimumWidth(44)
            control.setAccessibleName(name)
            control.setToolTip(name)
            bar.addWidget(control)
        bar.addWidget(button("Full screen", window.fullscreen))
        layout.addWidget(self.canvas, 1)
        self.panel = Panel(self.canvas, "Tools", "pin")
        self.tab, self.pin = self.panel.tab, self.panel.pin
        self.options = Panel(self.canvas, "Style", "stylePin", True)
        self.auto_hide = config.preferences().value("hide", True, type=bool)
        self.group = QButtonGroup(self)
        grid = QGridLayout()
        grid.setSpacing(5)
        for i, name in enumerate(TOOLS):
            item = tile("", f"tools{i}.png", lambda n=name: self.select(n), 42, 42)
            item.setToolTip(name)
            item.setAccessibleName(name)
            item.setCheckable(True)
            item.setChecked(name == drawing.tool)
            self.group.addButton(item)
            grid.addWidget(item, i // 3, i % 3)
        self.panel.body.addLayout(grid)
        body = self.options.body
        self.title = label(drawing.tool)
        body.addWidget(self.title)
        self.context = {}
        self.pickers = {}
        for tool, field in (("Shape", "shape"), ("Magic", "effect")):
            control = button("", lambda t=tool, f=field: self.choose_style(t, f))
            control.setMinimumHeight(54)
            show_sample(control, getattr(drawing, field))
            self.pickers[tool] = control
            body.addWidget(control)
            self.context[control] = tool
        filled = QCheckBox("Filled shape")
        filled.setMinimumHeight(42)
        filled.toggled.connect(lambda value: setattr(drawing, "filled", value))
        self.context[filled] = "Shape"
        body.addWidget(filled)
        random_size = RandomSizeButton()
        random_size.setChecked(drawing.random_size)
        random_size.toggled.connect(self.toggle_random_size)
        self.context[random_size] = "Magic"
        body.addWidget(random_size)
        self.words = QLineEdit()
        self.words.setPlaceholderText("Type, then tap paper")
        self.words.setAccessibleName("Text to draw")
        self.words.setMaxLength(120)
        drawing.font = getattr(window, "session_font", drawing.font)
        self.text_preview = QLabel()
        self.text_preview.setAlignment(Qt.AlignCenter)
        self.text_preview.setAccessibleName("Text preview")
        self.font_button = button("", lambda: self.choose_text(Fonts, "font"))
        self.style_button = button("", lambda: self.choose_text(TextStyles, "text_style"))
        self.words.textChanged.connect(self.update_text)
        self.context[self.words] = "Text"
        body.addWidget(self.words)
        for control in (self.text_preview, self.font_button, self.style_button):
            self.context[control] = "Text"
            body.addWidget(control)
        self.stamp = button("Pick stamp  ›", self.stamps)
        self.stamp.setIconSize(QSize(54, 54))
        self.stamp.setMinimumHeight(64)
        self.set_stamp("Animals0.png")
        self.context[self.stamp] = "Stamp"
        body.addWidget(self.stamp)
        self.size_label = QLabel()
        body.addWidget(self.size_label)
        slider = QSlider(Qt.Horizontal)
        self.slider = slider
        slider.setRange(1, 128)
        slider.setMinimumHeight(42)
        slider.valueChanged.connect(self.resize_tip)
        slider.setValue(drawing.size)
        body.addWidget(slider)
        self.colors = QWidget()
        color_controls = QVBoxLayout(self.colors)
        color_controls.setContentsMargins(0, 0, 0, 0)
        color_controls.setSpacing(body.spacing())
        body.addWidget(self.colors)
        self.color = button("Choose color", self.pick)
        color_controls.addWidget(self.color)
        self.swatch(drawing.color)
        palette = QGridLayout()
        palette.setSpacing(5)
        self.extra = []
        for i, name in enumerate(COLORS):
            chip = button("", lambda n=name: self.swatch(QColor(n)))
            chip.setToolTip(name)
            chip.setAccessibleName(QColor(name).name())
            chip.setFixedSize(44, 44)
            chip.setStyleSheet(
                f"QPushButton {{background:{name};padding:0;border-radius:21px;border:2px solid #a8a4bd}} QPushButton:focus,QPushButton:hover {{border:4px solid #ffae22}}"
            )
            if i >= 12:
                self.extra.append(chip)
                chip.hide()
            palette.addWidget(chip, i // 4, i % 4)
        color_controls.addLayout(palette)
        self.more = button("More colors", self.expand)
        self.more.setCheckable(True)
        color_controls.addWidget(self.more)
        self.canvas.changed.connect(self.refresh)
        self.canvas.started.connect(self.hide_panels)
        self.select("Brush")
        self.refresh()

    def choose_text(self, browser, field):
        picker = browser(self, self.drawing)
        if picker.exec():
            setattr(self.drawing, field, picker.selection)
            if field == "font":
                self.window().session_font = picker.selection
            self.update_text()
        picker.deleteLater()

    def update_text(self):
        d = self.drawing
        d.text = self.words.text()
        self.font_button.setText(d.font + "  ›")
        self.style_button.setText(d.text_style + "  ›")
        self.font_button.setAccessibleName("Choose font, " + d.font)
        self.style_button.setAccessibleName("Choose text style, " + d.text_style)
        image = preview(d.text.strip() or "Hello!", d.font, d.text_style,
                        d.color, max(12, d.size * 3), 194, 72)
        self.text_preview.setPixmap(QPixmap.fromImage(image))

    def choose_style(self, tool, field):
        picker = StylePicker(self, tool, getattr(self.drawing, field))
        if picker.exec():
            setattr(self.drawing, field, picker.selection)
            show_sample(self.pickers[tool], picker.selection)
        picker.deleteLater()

    def set_stamp(self, name):
        self.stamp_name = name
        self.drawing.stamp = QImage(str(ART / name))
        self.stamp.setIcon(QIcon(str(ART / name)))

    def stamps(self):
        library = Library(self, current=self.stamp_name)
        if library.exec():
            self.set_stamp(library.selection)
        library.deleteLater()

    def expand(self):
        expanded = self.more.isChecked()
        self.more.setText("Fewer colors" if expanded else "More colors")
        for chip in self.extra:
            chip.setVisible(expanded)
        self.options.place()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.panel.place()
        self.options.place()

    def hide_panels(self):
        if self.auto_hide:
            for panel in (self.panel, self.options):
                if not panel.pin.isChecked():
                    panel.toggle(False)

    def select(self, name):
        self.drawing.tool = name
        self.title.setText(name)
        self.update_size_label()
        self.colors.setVisible(name != "Eraser")
        self.canvas.setCursor(Qt.OpenHandCursor if name == "Pan" else Qt.CrossCursor)
        for control, tool in self.context.items():
            control.setVisible(tool == name)
        for control in (self.size_label, self.slider):
            control.setVisible(name not in ("Fill", "Color Picker", "Pan"))
        self.options.toggle(True)
        if name == "Text":
            self.update_text()
            self.words.setFocus()

    def resize_tip(self, size):
        self.drawing.size = size
        if self.drawing.tool == "Text":
            self.update_text()
        self.update_size_label()

    def toggle_random_size(self, enabled):
        self.drawing.random_size = enabled
        self.update_size_label()

    def update_size_label(self):
        maximum = self.drawing.tool == "Magic" and self.drawing.random_size
        label = "Maximum Size" if maximum else "Size"
        self.size_label.setText(f"{label}   {self.drawing.size}")
        self.slider.setAccessibleName(label)

    def pick(self):
        color = QColorDialog.getColor(self.drawing.color, self, "Choose a color")
        if color.isValid():
            self.swatch(color)

    def swatch(self, color):
        self.drawing.color = color
        if self.drawing.tool == "Text":
            self.update_text()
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
        if self.drawing.tool == "Color Picker":
            self.swatch(self.drawing.color)
            if idle:
                self.options.toggle(True)
        self.window().setWindowModified(self.drawing.dirty)
