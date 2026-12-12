import ctypes
import errno
import os
from datetime import datetime
from pathlib import Path
from tempfile import NamedTemporaryFile
from uuid import uuid4

from PySide6.QtCore import QStandardPaths, Qt, QThread, Signal
from PySide6.QtGui import QImage, QImageReader

from .config import LIMIT


def folder():
    base = QStandardPaths.writableLocation(QStandardPaths.PicturesLocation)
    if not base:
        raise OSError("No Pictures folder configured")
    path = Path(base) / "PaintWisp"
    if path.is_symlink():
        raise OSError("PaintWisp folder is a symbolic link")
    return path


def drafts():
    path = (
        Path(QStandardPaths.writableLocation(QStandardPaths.GenericDataLocation))
        / "PaintWisp"
        / "drafts"
    )
    if path.is_symlink():
        raise OSError("Draft folder is a symbolic link")
    return path


def listing(directory):
    if not directory.exists():
        return []
    if not directory.is_dir():
        raise OSError("A file is blocking the artwork folder")
    files = [
        f
        for f in directory.glob("PaintWisp-*.png")
        if not f.is_symlink() and f.is_file()
    ]
    return sorted(files, key=lambda f: f.stat().st_mtime_ns, reverse=True)


def recent():
    return listing(folder())[:8]


def read(path, preview=False, importing=False):
    if not importing and path.parent not in (folder(), drafts()):
        raise OSError("Unknown artwork folder")
    if path.is_symlink() or not path.is_file():
        raise OSError("Artwork is no longer available")
    formats = {".png": b"png", ".jpeg": b"jpeg", ".jpg": b"jpeg"}
    fmt = formats.get(path.suffix.lower())
    if not fmt:
        raise OSError("Choose a PNG or JPEG image")
    reader = QImageReader(str(path), fmt)
    reader.setAutoDetectImageFormat(False)
    reader.setAutoTransform(True)
    size = reader.size()
    if size.isEmpty() or max(size.width(), size.height()) > LIMIT:
        raise OSError(f"Choose a valid image up to {LIMIT} pixels per side")
    if preview:
        reader.setScaledSize(size.scaled(320, 180, Qt.KeepAspectRatio))
    image = reader.read()
    if image.isNull():
        raise OSError("Could not read this image")
    return image


def publish(source, target):
    # Linux RENAME_NOREPLACE performs the collision check inside the rename.
    rename = getattr(ctypes.CDLL(None, use_errno=True), "renameat2", None)
    if rename:
        at_fdcwd, noreplace = -100, 1
        if (
            rename(
                at_fdcwd, os.fsencode(source), at_fdcwd, os.fsencode(target), noreplace
            )
            == 0
        ):
            return
        code = ctypes.get_errno()
        if code not in (errno.ENOSYS, errno.EINVAL, errno.EOPNOTSUPP):
            raise OSError(code, os.strerror(code), str(target))
    os.link(source, target)


def write(image, target):
    fmt = "JPEG" if target.suffix.lower() in (".jpg", ".jpeg") else "PNG"
    with NamedTemporaryFile(dir=target.parent, delete=False) as temp:
        path = Path(temp.name)
        try:
            if not image.save(str(path), fmt, 94 if fmt == "JPEG" else -1):
                raise OSError("Image encoding failed")
            os.fsync(temp.fileno())
            publish(path, target)
        finally:
            path.unlink(missing_ok=True)
    return target


def unique(directory):
    return (
        directory / f"PaintWisp-{datetime.now():%Y%m%d-%H%M%S}-{uuid4().hex[:10]}.png"
    )


def save(image):
    directory = folder()
    directory.mkdir(parents=True, exist_ok=True)
    return write(image, unique(directory))


class Writer(QThread):
    result = Signal(str, str)

    def __init__(self, image, target=None, draft=False):
        super().__init__()
        self.image = QImage(image)
        self.target = target
        self.draft = draft

    def run(self):
        try:
            if self.draft:
                self.target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
            path = write(self.image, self.target) if self.target else save(self.image)
        except (OSError, RuntimeError) as exc:
            self.result.emit("", str(exc))
        else:
            self.result.emit(str(path), "")
