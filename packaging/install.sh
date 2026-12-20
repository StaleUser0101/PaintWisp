#!/bin/bash
set -eu
root=${1:?Specify a staging directory}/usr
install -Dm755 packaging/paintwisp "$root/bin/paintwisp"
install -Dm644 packaging/paintwisp.desktop "$root/share/applications/paintwisp.desktop"
install -Dm644 paintwisp/art/icon.png "$root/share/icons/hicolor/512x512/apps/paintwisp.png"
install -Dm644 LICENSE "$root/share/licenses/paintwisp/LICENSE"
install -Dm644 README.md CHANGELOG.md -t "$root/share/doc/paintwisp"
install -Dm644 docs/artwork.md docs/workspace.png -t "$root/share/doc/paintwisp/docs"
install -Dm644 LICENSE "$root/share/doc/paintwisp/copyright"
install -Dm644 paintwisp/*.py -t "$root/lib/paintwisp/paintwisp"
install -Dm644 paintwisp/art/*.{png,jpg} -t "$root/lib/paintwisp/paintwisp/art"
fonts="$root/lib/paintwisp/paintwisp/fonts"
install -Dm644 paintwisp/fonts/README.md -t "$fonts"
for family in paintwisp/fonts/*/; do
    install -Dm644 "$family"*.ttf "$family"OFL.txt -t "$fonts/$(basename "$family")"
done
mkdir -p "$root/share/doc/paintwisp/paintwisp"
ln -s ../../../../lib/paintwisp/paintwisp/fonts "$root/share/doc/paintwisp/paintwisp/fonts"
printf '\n%s\n' 'The 20 bundled fonts are licensed under the SIL Open Font License 1.1. Each font’s copyright notice and license are included alongside the font.' >> "$root/share/doc/paintwisp/copyright"
