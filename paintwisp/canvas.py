from PySide6.QtCore import QEvent, QPointF, QRectF, QSizeF, Qt, Signal
from PySide6.QtGui import QEventPoint, QPainter
from PySide6.QtWidgets import QWidget


class Canvas(QWidget):
    changed = Signal()
    started = Signal()

    def __init__(self, drawing):
        super().__init__()
        self.drawing = drawing
        self.zoom = 1.0
        self.pan = QPointF()
        self.previous = None
        self.touch_id = None
        self.setAttribute(Qt.WA_AcceptTouchEvents)
        self.setAccessibleName("Drawing canvas")
        self.setCursor(Qt.CrossCursor)

    def target(self):
        size = QSizeF(self.drawing.image.size())
        size.scale(
            max(1, self.width() - 32), max(1, self.height() - 32), Qt.KeepAspectRatio
        )
        rect = QRectF(QPointF(), size * self.zoom)
        rect.moveCenter(QRectF(self.rect()).center() + self.pan)
        return rect

    def local_point(self, point):
        rect = self.target()
        return (point - rect.topLeft()) * (self.drawing.image.width() / rect.width())

    def paintEvent(self, event):
        with QPainter(self) as painter:
            painter.setRenderHint(QPainter.SmoothPixmapTransform)
            painter.drawImage(self.target(), self.drawing.image)

    def magnify(self, factor, anchor=None):
        if self.previous is not None:
            return
        if factor is None:
            self.pan, self.zoom = QPointF(), 1.0
        else:
            value = max(0.25, min(32.0, self.zoom * factor))
            offset = (
                QPointF() if anchor is None else anchor - QRectF(self.rect()).center()
            )
            self.pan = offset + (self.pan - offset) * (value / self.zoom)
            self.zoom = value
        self.update()

    def wheelEvent(self, event):
        self.magnify(1.2 ** (event.angleDelta().y() / 120), event.position())

    def press(self, point):
        if self.previous is not None:
            return
        if self.drawing.tool == "Text" and not self.drawing.text.strip():
            self.window().statusBar().showMessage(
                "Open Style and type some text first."
            )
            return
        self.drag = self.drawing.tool == "Pan"
        if not self.drag and not self.target().contains(point):
            return
        self.previous = point
        self.started.emit()
        if not self.drag:
            self.drawing.begin(self.local_point(point))
            self.changed.emit()
            self.update()

    def move_pointer(self, point):
        if self.previous is None or self.previous == point:
            return
        if self.drag:
            self.pan += point - self.previous
        else:
            self.drawing.line(self.local_point(self.previous), self.local_point(point))
        self.previous = point
        self.update()

    def release(self, point):
        self.move_pointer(point)
        self.previous = None
        self.changed.emit()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton and self.touch_id is None:
            self.press(event.position())

    def mouseMoveEvent(self, event):
        if self.touch_id is None and event.buttons() & Qt.LeftButton:
            self.move_pointer(event.position())

    def mouseReleaseEvent(self, event):
        if self.touch_id is None and event.button() == Qt.LeftButton:
            self.release(event.position())

    def event(self, event):
        kind = event.type()
        if kind == QEvent.TouchCancel:
            self.previous = self.touch_id = None
            self.changed.emit()
            return True
        if kind in (QEvent.TouchBegin, QEvent.TouchUpdate, QEvent.TouchEnd):
            event.accept()
            if kind == QEvent.TouchBegin:
                first = event.points()[0]
                # Let overlaid controls receive Qt's synthesized tap.
                if self.childAt(first.position().toPoint()) is not None:
                    event.ignore()
                    return False
                self.touch_id = first.id()
                self.press(first.position())
            else:
                for point in event.points():
                    if point.id() == self.touch_id:
                        if point.state() == QEventPoint.State.Released:
                            self.release(point.position())
                            self.touch_id = None
                        else:
                            self.move_pointer(point.position())
            return True
        return super().event(event)
