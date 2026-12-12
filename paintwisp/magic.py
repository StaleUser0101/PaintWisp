"""Decorative brush tips, rendered directly into a stroke."""

from math import cos, sin, tau

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QBrush, QColor, QPen, QPolygonF, QRadialGradient

EFFECTS = (
    "Glitter",
    "Bubbles",
    "Confetti",
    "Fireflies",
    "Flowers",
    "Hearts",
    "Snowflakes",
    "Neon",
    "Spiral",
    "Stars",
    "Rain",
    "Grass",
    "Bricks",
    "Scales",
    "Ripples",
    "Lightning",
    "Ribbon",
    "Dots",
    "Cross stitch",
    "Leaves",
)


def polygon(n, inner=1):
    return QPolygonF(
        [
            QPointF(sin(i * tau / n), -cos(i * tau / n)) * (inner if i % 2 else 1)
            for i in range(n)
        ]
    )


def dab(p, effect, color, step, rng):
    """Coordinates span -1 to 1. The caller controls spacing and size."""
    p.setPen(QPen(color, 0.09, Qt.SolidLine, Qt.RoundCap))
    p.setBrush(Qt.NoBrush)
    origin = QPointF()
    hue = QColor.fromHsv(int(step * 37) % 360, 190, 245)
    if effect == "Glitter":
        for _ in range(5):
            p.save()
            p.translate(rng.uniform(-1, 1), rng.uniform(-1, 1))
            p.scale(0.25, 0.25)
            p.setBrush(hue.lighter())
            p.drawPolygon(polygon(8, 0.25))
            p.restore()
    elif effect == "Bubbles":
        p.drawEllipse(origin, 0.85, 0.85)
        p.setBrush(Qt.white)
        p.drawEllipse(QPointF(-0.35, -0.35), 0.2, 0.2)
    elif effect == "Confetti":
        p.setPen(Qt.NoPen)
        for _ in range(7):
            p.rotate(rng.uniform(0, 180))
            p.fillRect(
                QRectF(rng.random(), rng.random(), 0.15, 0.36),
                QColor.fromHsv(int(rng.random() * 360), 210, 245),
            )
    elif effect == "Fireflies":
        gradient = QRadialGradient(origin, 1)
        gradient.setColorAt(0, QColor("white"))
        gradient.setColorAt(0.24, color)
        gradient.setColorAt(1, QColor(Qt.transparent))
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(gradient))
        p.drawEllipse(origin, 1.0, 1.0)
    elif effect == "Flowers":
        p.setBrush(color.lighter(140))
        for _ in range(6):
            p.rotate(60)
            p.drawEllipse(QPointF(0, 0.55), 0.32, 0.42)
        p.setBrush(Qt.yellow)
        p.drawEllipse(origin, 0.28, 0.28)
    elif effect == "Hearts":
        p.setBrush(color)
        p.setPen(Qt.NoPen)
        for x in (-0.41, 0.41):
            p.drawEllipse(QPointF(x, -0.22), 0.52, 0.52)
        p.drawPolygon(
            QPolygonF(
                [QPointF(-0.83, 0.08), QPointF(0, 0.94), QPointF(0.83, 0.08), origin]
            )
        )
    elif effect == "Snowflakes":
        for _ in range(6):
            p.rotate(60)
            p.drawLine(origin, QPointF(0, 1))
            for x in (-0.25, 0.25):
                p.drawLine(QPointF(0, 0.52), QPointF(x, 0.8))
    elif effect == "Neon":
        p.setPen(QPen(color, 0.36))
        p.drawEllipse(origin, 0.7, 0.7)
        p.setPen(QPen(Qt.white, 0.08))
        p.drawEllipse(origin, 0.7, 0.7)
    elif effect == "Spiral":
        p.rotate(step * 17)
        p.drawPolyline(
            QPolygonF(
                [QPointF(cos(i * 0.22), sin(i * 0.22)) * (i / 64) for i in range(65)]
            )
        )
    elif effect == "Stars":
        p.setBrush(hue)
        p.drawPolygon(polygon(10, 0.44))
    elif effect == "Rain":
        for _ in range(5):
            a = QPointF(rng.uniform(-1, 1), rng.uniform(-1, 1))
            p.drawLine(a, a + QPointF(-0.2, 0.5))
    elif effect == "Grass":
        for _ in range(8):
            x = rng.uniform(-0.8, 0.8)
            p.drawLine(
                QPointF(x, 0.8), QPointF(x + rng.uniform(-0.4, 0.4), -rng.random())
            )
    elif effect == "Bricks":
        p.setBrush(color.lighter(130))
        p.drawRoundedRect(QRectF(-1, -0.5, 2, 1), 0.14, 0.14)
    elif effect == "Scales":
        p.setBrush(hue.lighter())
        p.drawPie(QRectF(-1, -1, 2, 2), 0, -180 * 16)
    elif effect == "Ripples":
        for r in (0.35, 0.65, 1.0):
            p.drawEllipse(origin, r, r * 0.5)
    elif effect == "Lightning":
        p.setBrush(Qt.yellow)
        p.drawPolygon(
            QPolygonF(
                [
                    QPointF(x, y)
                    for x, y in [
                        (0, -1),
                        (-0.6, 0.12),
                        (0, 0.12),
                        (-0.15, 1),
                        (0.65, -0.2),
                        (0.18, -0.2),
                        (0.45, -1),
                    ]
                ]
            )
        )
    elif effect == "Ribbon":
        p.rotate(step * 12)
        p.fillRect(QRectF(-0.95, -0.14, 1.9, 0.28), color)
    elif effect == "Dots":
        p.setBrush(hue)
        p.drawEllipse(origin, 0.4, 0.4)
    elif effect == "Cross stitch":
        for x in (-0.7, 0.7):
            p.drawLine(QPointF(x, -0.7), QPointF(-x, 0.7))
    elif effect == "Leaves":
        p.rotate(42 if step % 2 else -42)
        p.setBrush(color.lighter(150))
        p.drawEllipse(origin, 0.44, 0.96)
        p.drawLine(QPointF(0, -0.75), QPointF(0, 1))
