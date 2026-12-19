"""Raster tools and per-stroke history."""

import math
import random
import re

from PySide6.QtCore import QPoint, QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen, QPolygonF

from .config import LIMIT
from .magic import EFFECTS, dab, polygon

TOOLS = (
    "Brush",
    "Pencil",
    "Eraser",
    "Marker",
    "Crayon",
    "Rainbow",
    "Spray",
    "Fill",
    "Color Picker",
    "Line",
    "Shape",
    "Text",
    "Stamp",
    "Magic",
    "Pan",
)
SHAPES = ("Rectangle", "Oval", "Triangle", "Diamond", "Star", "Hexagon")
MIRRORS = ("Off", "Left + right", "Top + bottom", "Four ways")


def flood(image, point, color):
    """Scan runs of equal pixels instead of pushing individual pixels onto a stack."""
    x, y = int(point.x()), int(point.y())
    if not image.valid(x, y):
        return
    data = image.bits()
    stride = image.bytesPerLine()
    start = stride * y + x * 4
    old = bytes(data[start : start + 4])
    new = color.rgb().to_bytes(4, "little")
    if new == old:
        return
    runs = re.compile(b"(?:" + re.escape(old) + b")+")
    solid = old * image.width()
    replacement = new * image.width()
    complete = set()
    stack = [(y, x * 4, x * 4 + 4)]
    while stack:
        row, left, right = stack.pop()
        if row in complete:
            continue
        line = data[row * stride : (row + 1) * stride]
        if bytes(line) == solid:
            line[:] = replacement
            complete.add(row)
            for neighbor in (row - 1, row + 1):
                if 0 <= neighbor < image.height():
                    stack.append((neighbor, 0, stride))
            continue
        cursor = left
        while match := runs.search(line, cursor, right):
            lo, hi = match.span()
            if lo % 4:
                cursor = lo + 4 - lo % 4
                continue
            cursor = hi
            if lo == left:
                # Reverse search at the first nonmatching pixel in the prefix.
                prefix = bytes(line[:lo])
                while lo >= 4 and prefix[lo - 4 : lo] == old:
                    lo -= 4
            if hi == right:
                hi = runs.match(line, hi - 4).end()
            line[lo:hi] = new * ((hi - lo) // 4)
            for neighbor in (row - 1, row + 1):
                if 0 <= neighbor < image.height():
                    stack.append((neighbor, lo, hi))


class Drawing:
    def __init__(self, width, height, source=None):
        if not (1 <= width <= LIMIT and 1 <= height <= LIMIT):
            raise ValueError("Unsupported canvas size")
        self.image = QImage(width, height, QImage.Format_RGB32)
        if self.image.isNull():
            raise ValueError("Not enough memory for this canvas")
        self.image.fill(Qt.white)
        if source is not None:
            with QPainter(self.image) as painter:
                painter.drawImage(0, 0, source)
        self.past, self.future = [], []
        self.capacity = min(60, (192 * 1024**2) // self.image.sizeInBytes())
        self.saved = self.image.cacheKey()
        self.tool = "Brush"
        self.color = QColor("#5346d6")
        self.size = 16
        self.shape = SHAPES[0]
        self.filled = False
        self.symmetry = MIRRORS[0]
        self.effect = EFFECTS[0]
        self.random_size = False
        self.text = ""
        self.font = "Sans Serif"
        self.stamp = QImage()
        self.step = 0

    @property
    def dirty(self):
        return self.saved != self.image.cacheKey()

    def begin(self, point):
        if self.tool == "Color Picker":
            pixel = QPoint(int(point.x()), int(point.y()))
            if self.image.valid(pixel):
                self.color = self.image.pixelColor(pixel)
            return
        self.future.clear()
        if len(self.past) >= self.capacity:
            self.past.pop(0)
        self.past.append(QImage(self.image))
        self.origin = point
        self.remaining = 0
        self.line(point, point)

    def line(self, start, end):
        if self.tool == "Color Picker":
            return
        if self.tool in ("Shape", "Line"):
            self.image = QImage(self.past[-1])
            start = self.origin
        if self.tool in ("Stamp", "Text", "Fill") and start != end:
            return
        horizontal = self.symmetry in (MIRRORS[1], MIRRORS[3])
        vertical = self.symmetry in (MIRRORS[2], MIRRORS[3])
        # All mirrored copies of a textured brush use the same particle positions.
        seed = (
            random.getrandbits(32)
            if self.tool in ("Magic", "Crayon", "Spray")
            else None
        )
        for sx in [1, -1] if horizontal else [1]:
            for sy in [1, -1] if vertical else [1]:
                dx = self.image.width() if sx < 0 else 0
                dy = self.image.height() if sy < 0 else 0
                if self.tool == "Fill":
                    flood(
                        self.image,
                        QPointF(dx + sx * start.x(), dy + sy * start.y()),
                        self.color,
                    )
                    continue
                with QPainter(self.image) as p:
                    p.translate(dx, dy)
                    p.scale(sx, sy)
                    self.paint(
                        p, start, end, random.Random(seed) if seed is not None else None
                    )
        if self.tool in ("Magic", "Crayon", "Spray"):
            self.remaining = (
                self.remaining - math.hypot(end.x() - start.x(), end.y() - start.y())
            ) % self.spacing()
        self.step += 1

    def spacing(self):
        if self.tool == "Magic":
            return max(6, self.size) * (0.22 if self.effect == "Ribbon" else 1.45)
        return max(1, self.size * 0.15)

    def paint(self, p, start, end, rng):
        tool = self.tool
        pencil = tool == "Pencil"
        color = QColor("white") if tool == "Eraser" else QColor(self.color)
        width = max(1, self.size // 4) if pencil else self.size
        p.setRenderHint(QPainter.Antialiasing, not pencil)
        if tool == "Rainbow":
            color = QColor.fromHsv(self.step * 9 % 360, 220, 245)
        if tool == "Marker":
            color.setAlpha(110)
            width *= 2
        p.setPen(QPen(color, width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        if tool == "Shape":
            rect = QRectF(start, end).normalized()
            if self.filled:
                p.setBrush(color)
            if self.shape == "Rectangle":
                p.drawRect(rect)
            elif self.shape == "Oval":
                p.drawEllipse(rect)
            else:
                sides = {"Triangle": 3, "Diamond": 4, "Star": 10, "Hexagon": 6}[
                    self.shape
                ]
                poly = polygon(sides, 0.43 if sides == 10 else 1)
                bounds = poly.boundingRect()
                p.drawPolygon(
                    QPolygonF(
                        [
                            QPointF(
                                rect.left()
                                + (pt.x() - bounds.left())
                                * rect.width()
                                / bounds.width(),
                                rect.top()
                                + (pt.y() - bounds.top())
                                * rect.height()
                                / bounds.height(),
                            )
                            for pt in poly
                        ]
                    )
                )
        elif tool == "Text":
            font = QFont(self.font)
            font.setPixelSize(max(12, width * 3))
            p.setFont(font)
            p.drawText(start, self.text)
        elif tool == "Stamp":
            side = max(32, width * 8)
            p.setRenderHint(QPainter.SmoothPixmapTransform)
            p.drawImage(
                QRectF(start.x() - side / 2, start.y() - side / 2, side, side),
                self.stamp,
            )
        elif tool in ("Magic", "Crayon", "Spray"):
            length = math.hypot(end.x() - start.x(), end.y() - start.y())
            pos = self.remaining
            index = 0
            while pos <= length:
                p.save()
                p.translate(start + (end - start) * (pos / max(length, 0.001)))
                if tool == "Magic":
                    size = (
                        rng.uniform(width * 0.25, width)
                        if self.random_size
                        else max(6, width)
                    )
                    p.scale(size, size)
                    dab(p, self.effect, color, self.step + index, rng)
                else:
                    radius = width if tool == "Spray" else width * 0.5
                    color.setAlpha(210 if tool == "Spray" else 90)
                    p.setPen(QPen(color, max(1, width / 16)))
                    for _ in range(10 if tool == "Spray" else 55):
                        angle = rng.random() * math.tau
                        r = radius * math.sqrt(rng.random())
                        p.drawPoint(QPointF(math.cos(angle) * r, math.sin(angle) * r))
                p.restore()
                pos += self.spacing()
                index += 1
        elif start == end:
            p.drawPoint(start)
        else:
            p.drawLine(start, end)

    def history(self, redo=False):
        src, dst = (self.future, self.past) if redo else (self.past, self.future)
        if src:
            dst.append(self.image)
            self.image = src.pop()
