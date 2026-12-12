import sys

try:
    from PySide6.QtWidgets import QApplication

    from .ui import Window
except ImportError as error:
    sys.exit(f"PaintWisp needs PySide6 Essentials and its platform libraries. {error}")

app = QApplication(sys.argv)
app.setApplicationName("PaintWisp")
window = Window()
window.show()
sys.exit(app.exec())
