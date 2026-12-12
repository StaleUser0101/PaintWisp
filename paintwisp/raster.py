from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPen

from .config import LIMIT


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

    @property
    def dirty(self):
        return self.saved != self.image.cacheKey()

    def begin(self, point):
        self.future.clear()
        if len(self.past) >= self.capacity:
            self.past.pop(0)
        # QImage shares pixels until the first write of each stroke.
        self.past.append(QImage(self.image))
        self.line(point, point)

    def line(self, start, end):
        pencil = self.tool == "Pencil"
        color = QColor("white") if self.tool == "Eraser" else self.color
        width = max(1, self.size // 4) if pencil else self.size
        with QPainter(self.image) as painter:
            painter.setRenderHint(QPainter.Antialiasing, not pencil)
            painter.setPen(QPen(color, width, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
            if start == end:
                painter.drawPoint(start)
            else:
                painter.drawLine(start, end)

    def history(self, redo=False):
        src, dst = (self.future, self.past) if redo else (self.past, self.future)
        if src:
            dst.append(self.image)
            self.image = src.pop()
