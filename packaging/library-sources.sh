#!/bin/bash
# Run from the same checkout and verified inputs as the Debian build.
set -euo pipefail
inputs=$(realpath "${1:?Specify verified source inputs}")
out=$(realpath "${2:-dist}")
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT
name=PaintWisp-0.1.0-library-sources
root="$stage/$name"
mkdir -p "$root/packaging"
cp packaging/{BUILD.md,inputs.sha256,runtime.py,runtime-notice,install.sh,debian.sh,library-sources.sh,paintwisp,paintwisp.desktop,LIBRARIES.md} "$root/packaging/"
cp LICENSE "$root/"
cp packaging/LIBRARIES.md "$root/README.md"
while read -r hash file; do
    cp "$inputs/$file" "$root/"
done < packaging/inputs.sha256
(cd "$root" && sha256sum -c packaging/inputs.sha256)
dpkg-deb -x "$out/paintwisp_0.1.0-1_amd64.deb" "$stage/package"
cp "$stage/package/usr/share/doc/paintwisp/copyright" "$root/NOTICE.txt"
(cd "$stage/package/usr/lib/paintwisp" && find PySide6 shiboken6 -type f -print0 |
    sort -z | xargs -0 sha256sum) > "$root/runtime.sha256"
XZ_OPT=-1 tar --sort=name --mtime="@${SOURCE_DATE_EPOCH:?Set the source timestamp}" \
    --owner=0 --group=0 --numeric-owner -C "$stage" -cJf "$out/$name.tar.xz" "$name"
