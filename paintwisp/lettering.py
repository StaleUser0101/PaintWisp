"""Offline lettering shared by the canvas and Style previews."""

from functools import cache
from pathlib import Path

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (
    QColor, QFont, QFontDatabase, QImage, QLinearGradient, QPainter, QPainterPath, QPen,
)

FAMILIES = {
    "Classic": ("Nunito", "Lora", "Source Sans 3", "Bree Serif"),
    "Cartoon": ("Fredoka", "Bangers", "Lilita One", "Bubblegum Sans"),
    "Handwriting": ("Patrick Hand", "Pacifico", "Caveat", "Indie Flower"),
    "Decorative": ("Ribeye", "Monoton", "Kablammo", "Berkshire Swash"),
    "Retro": ("Righteous", "Lobster", "Abril Fatface", "Audiowide"),
}
STYLES = ("Normal", "Outline", "Shadow", "Rainbow", "Gradient", "Sticker")


@cache
def load_family(name):
    folder = Path(__file__).with_name("fonts") / name.lower().replace(" ", "")
    path = next(folder.glob("*.ttf"), None)
    if path:
        index = QFontDatabase.addApplicationFont(str(path))
        if index >= 0:
            families = QFontDatabase.applicationFontFamilies(index)
            if families:
                return families[0]
    return "Sans Serif"


def lettering(words, family, pixels):
    font = QFont(load_family(family))
    font.setPixelSize(pixels)
    path = QPainterPath()
    path.addText(QPointF(), font, words)
    return path


def paint_text(painter, path, pixels, color, style):
    bounds = path.boundingRect()
    fill = color
    if style in ("Outline", "Sticker"):
        sticker = style == "Sticker"
        pen = QPen(QColor("white") if sticker else color)
        pen.setWidthF(max(1, pixels * (0.18 if sticker else 0.032)))
        pen.setJoinStyle(Qt.RoundJoin)
        painter.strokePath(path, pen)
        if not sticker:
            return
    elif style == "Shadow":
        offset = pixels * 0.065
        painter.fillPath(path.translated(offset, offset), QColor(31, 16, 69, 155))
    elif style == "Rainbow":
        fill = QLinearGradient(bounds.topLeft(), bounds.topRight())
        for i in range(7):
            fill.setColorAt(i / 6, QColor.fromHsv((max(0, color.hue()) + i * 50) % 360, 220, 235))
    elif style == "Gradient":
        fill = QLinearGradient(bounds.topLeft(), bounds.bottomLeft())
        fill.setColorAt(0, color)
        fill.setColorAt(1, QColor.fromHsv((max(0, color.hue()) + 75) % 360, 205, 240))
    painter.fillPath(path, fill)


def preview(words, family, style, color, pixels=56, width=192, height=100):
    """Fit the ink including effects, without changing the placement baseline."""
    image = QImage(width * 2, height * 2, QImage.Format_ARGB32_Premultiplied)
    image.fill(Qt.transparent)
    path = lettering(words, family, pixels)
    bounds = path.boundingRect()
    with QPainter(image) as p:
        p.setRenderHint(QPainter.Antialiasing)
        p.scale(2, 2)
        p.setPen(Qt.NoPen)
        dark = color.lightness() > 165 or style == "Sticker"
        p.setBrush(QColor("#45386b" if dark else "#dce6ff"))
        p.drawRoundedRect(QRectF(0, 0, width, height), 12, 12)
        if not bounds.isEmpty():
            margin = pixels * 0.22
            scale = min(1, (width - 12) / (bounds.width() + margin),
                        (height - 10) / (bounds.height() + margin))
            p.translate(width / 2, height / 2)
            p.scale(scale, scale)
            p.translate(-bounds.center())
            paint_text(p, path, pixels, color, style)
    image.setDevicePixelRatio(2)
    return image
