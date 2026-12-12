#!/bin/bash
# Run in the checkout with dpkg-deb, Python 3.12+ and verified build inputs.
set -euo pipefail
inputs=$(realpath "${1:?Pass the directory containing the wheels and extracted source archives}")
(cd "$inputs" && sha256sum -c "$OLDPWD/packaging/inputs.sha256")
out=$(realpath "${2:-dist}")
mkdir -p "$out"
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
version=$(sed -n 's/^__version__ = "\(.*\)"$/\1/p' paintwisp/__init__.py)
bash packaging/install.sh "$stage"
cat packaging/runtime-notice >>"$stage/usr/share/doc/paintwisp/copyright"
python3 packaging/runtime.py "$inputs" "$stage"
mkdir "$stage/DEBIAN"
cat >"$stage/DEBIAN/control" <<CONTROL
Package: paintwisp
Version: $version-1
Section: graphics
Priority: optional
Architecture: amd64
Maintainer: PaintWisp Contributors <paintwisp@localhost>
Installed-Size: $(du -sk "$stage/usr"|cut -f1)
Depends: python3 (>= 3.12), hicolor-icon-theme, libc6 (>= 2.34), libgcc-s1, libstdc++6, libglib2.0-0t64, libegl1, libgl1, libcups2t64, libfontconfig1, libfreetype6, libdbus-1-3, libwayland-client0, libwayland-cursor0, libwayland-egl1, libx11-6, libx11-xcb1, libxcb1, libxcb-cursor0, libxcb-glx0, libxcb-icccm4, libxcb-image0, libxcb-keysyms1, libxcb-randr0, libxcb-render-util0, libxcb-render0, libxcb-shape0, libxcb-shm0, libxcb-sync1, libxcb-util1, libxcb-xfixes0, libxcb-xkb1, libxkbcommon0, libxkbcommon-x11-0, libzstd1, zlib1g
Recommends: fonts-dejavu-core
Description: Offline drawing and coloring studio for children
 Draw on a blank canvas, decorate illustrated scenes and color pictures.
CONTROL
dpkg-deb --root-owner-group -Zzstd -z10 --build "$stage" "$out/paintwisp_${version}-1_amd64.deb"
