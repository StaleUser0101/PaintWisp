from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
import os
from uuid import uuid4

from PySide6.QtCore import QStandardPaths, QThread, Signal
from PySide6.QtGui import QImageReader

from .config import LIMIT


def folder():
    base = QStandardPaths.writableLocation(QStandardPaths.PicturesLocation)
    if not base:
        raise OSError("No Pictures folder configured")
    path = Path(base) / "PaintWisp"
    if path.is_symlink():
        raise OSError("PaintWisp folder is a symbolic link")
    return path


def recent():
    path = folder()
    if not path.exists():
        return []
    files = [f for f in path.glob("PaintWisp-*.png") if not f.is_symlink() and f.is_file()]
    return sorted(files, key=lambda f: f.stat().st_mtime_ns, reverse=True)[:8]


def read(path, preview=False):
    if path.parent != folder() or path.is_symlink() or not path.is_file():
        raise OSError("Artwork is no longer available")
    reader = QImageReader(str(path), b"png")
    reader.setAutoDetectImageFormat(False)
    size = reader.size()
    if size.isEmpty() or max(size.width(), size.height()) > LIMIT:
        raise OSError("Invalid artwork size")
    if preview:
        from PySide6.QtCore import Qt
        reader.setScaledSize(size.scaled(320, 180, Qt.KeepAspectRatio))
    image = reader.read()
    if image.isNull():
        raise OSError("Could not read this PNG")
    return image


def save(image):
    directory = folder()
    directory.mkdir(parents=True, exist_ok=True)
    target = directory / f"PaintWisp-{datetime.now():%Y%m%d-%H%M%S}-{uuid4().hex[:10]}.png"
    with NamedTemporaryFile(dir=directory) as temp:
        if not image.save(temp.name, "PNG"):
            raise OSError("PNG encoding failed")
        os.fsync(temp.fileno())
        # Publish only a complete image. A concurrent file can never be replaced.
        os.link(temp.name, target)
    return target


class Writer(QThread):
    result = Signal(str, str)

    def __init__(self, image):
        super().__init__()
        self.image = image

    def run(self):
        try:
            path = save(self.image)
        except (OSError, RuntimeError) as exc:
            self.result.emit("", str(exc))
        else:
            self.result.emit(str(path), "")
