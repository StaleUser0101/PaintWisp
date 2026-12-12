from PySide6.QtCore import QSettings
from PySide6.QtGui import QColor, QPalette

PRESETS = {
    "Wide": (1920, 1080),
    "4K": (3840, 2160),
    "Square": (2048, 2048),
    "Portrait": (1080, 1920),
    "US Letter": (2550, 3300),
    "A4": (2480, 3508),
}
LIMIT = 4096
THEMES = {
    "System": None,
    "Light": ("#eff1fb", "#ffffff", "#202343", "#5841c7"),
    "Dark": ("#1c1e28", "#303445", "#fafaff", "#6448cf"),
    "Ocean": ("#092d46", "#12435b", "#efffff", "#007584"),
    "Forest": ("#e2f1e7", "#fafff8", "#163c34", "#17694e"),
    "Galaxy": ("#201437", "#372254", "#fff1ff", "#944092"),
}


def preferences():
    return QSettings(QSettings.IniFormat, QSettings.UserScope, "PaintWisp", "studio")


def palette(name):
    result = QPalette()
    if colors := THEMES.get(name):
        bg, card, ink, accent = map(QColor, colors)
        for role, color in {
            QPalette.Window: bg,
            QPalette.Base: card,
            QPalette.Button: card,
            QPalette.Text: ink,
            QPalette.WindowText: ink,
            QPalette.ButtonText: ink,
            QPalette.Highlight: accent,
            QPalette.HighlightedText: QColor("white"),
        }.items():
            result.setColor(role, color)
    return result
