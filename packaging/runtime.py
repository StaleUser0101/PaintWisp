"""Stage the required x86-64 Qt libraries and their notices for Debian builds."""

import hashlib
import re
import sys
from pathlib import Path
from zipfile import ZipFile

inputs, root = map(Path, sys.argv[1:])
lib = root / "usr/lib/paintwisp"
doc = root / "usr/share/doc/paintwisp"
wheels = {
    "pyside6_essentials": "a00502f8690532b30eb5a40fc2b9268cb43448c668030812f29b542c09f5cec2",
    "shiboken6": "d03e14ac31e1c14929ac3962120000165a14d87ffef518c6b06457786c1b6f03",
}
runtime = re.compile(
    r"shiboken6/[^/]+(\.py|\.so|\.so\.6\.12)|"
    r"PySide6/(?:[^/]+\.py|support/[^/]+\.py|libpyside6\.abi3\.so\.6\.12|"
    r"Qt(Core|Gui|Widgets|PrintSupport)\.abi3\.so|"
    r"Qt/lib/(?:libicu\w+\.so\.73|libQt6(Core|Gui|Widgets|DBus|PrintSupport|WaylandClient|XcbQpa|OpenGL|Svg)\.so\.6)|"
    r"Qt/plugins/(?:platforms/libq(xcb|wayland|offscreen)|imageformats/libqjpeg|"
    r"printsupport/libcupsprintersupport|wayland-decoration-client/lib\w+|"
    r"wayland-graphics-integration-client/libqt-plugin-wayland-egl|"
    r"wayland-shell-integration/libxdg-shell|xcbglintegrations/libqxcb-\w+-integration)\.so)"
)

for package, expected in wheels.items():
    wheel = inputs / f"{package}-6.12.1-cp310-abi3-manylinux_2_34_x86_64.whl"
    if hashlib.file_digest(wheel.open("rb"), "sha256").hexdigest() != expected:
        raise SystemExit(f"Unexpected checksum for {wheel}")
    with ZipFile(wheel) as archive:
        for name in archive.namelist():
            if runtime.fullmatch(name):
                archive.extract(name, lib)

# Carry upstream attribution metadata and license texts, including the JPEG notices.
required = {
    "qtbase": [
        "LICENSES/GPL-3.0-only.txt",
        "LICENSES/LGPL-3.0-only.txt",
        "src/3rdparty/wayland/protocols/appmenu/LGPL-2.1-or-later.txt",
    ],
    "qtwayland": ["src/3rdparty/protocol/ivi/MIT.txt"],
    "pyside-setup": [
        "sources/shiboken6/libshiboken/bufferprocs_py37.h",
        "sources/shiboken6/shibokenmodule/files.dir/shibokensupport/signature/PSF-3.7.0.txt",
    ],
}
with (doc / "copyright").open("ab") as out:
    out.write(b"\n\n--- ICU 73.2 ---\n")
    out.write((inputs / "icu.txt").read_bytes())
    for project in ("qtbase", "qtwayland", "qtsvg", "pyside-setup"):
        tree = inputs / f"{project}-everywhere-src-6.12.1"
        if not tree.is_dir():
            raise SystemExit(f"Missing sources for {project}")
        for name in required.get(project, ()):
            data = (tree / name).read_bytes()
            if name.endswith(".h"):
                data = data[:data.index(b"*/") + 2]
            out.write(f"\n\n--- {project}/{name} ---\n".encode())
            out.write(data)
        for file in sorted(tree.rglob("*")):
            relative = file.relative_to(tree)
            if relative.parts[0] not in ("LICENSES", "src", "sources"):
                continue
            if (
                file.is_file()
                and re.fullmatch(
                    r"qt_attribution.json|(?:[\w.-]*licen[cs]e[s]?|copying|copyright|notice)(?:[.-].*)?",
                    file.name,
                    re.IGNORECASE,
                )
                and file.suffix not in (".cpp", ".h", ".py")
            ):
                out.write(f"\n\n--- {project}/{relative} ---\n".encode())
                out.write(file.read_bytes())
