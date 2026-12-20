## PaintWisp v0.3.0

Explore 24 named 4K backgrounds with larger previews and illustrated categories.

Creative Text adds 20 offline fonts. Preview your words in Normal, Outline, Shadow, Rainbow, Gradient or Sticker, adjust size and color, then tap to place them. Your font stays selected across drawings until you quit.

### Install

Download your unsigned native package and `SHA256SUMS.txt`. Run `sha256sum --ignore-missing -c SHA256SUMS.txt` and confirm your package reports OK. In the download folder, run the command for your system.

- Linux Mint 22.x+ or Ubuntu 24.04 LTS+ — `sudo apt install ./paintwisp_0.3.0-1_amd64.deb`
- CachyOS or Omarchy — apply normal system updates, then run `sudo pacman -U ./paintwisp-0.3.0-1-x86_64.pkg.tar.zst`

Start PaintWisp from the Graphics menu or run `paintwisp`.

### Known limitations

On one Linux Mint machine, a launcher icon issue cleared after opening the shortcut properties. It did not recur on a second machine. The cause is unknown. Physical touchscreen input and physical printer output remain unverified.

### Licenses and source

PaintWisp code uses the MIT License. The 20 bundled fonts are licensed under the SIL Open Font License 1.1. Each font’s copyright notice and license are included alongside the font. The Debian runtime includes Qt, PySide6 Essentials and Shiboken6 under LGPLv3. See `/usr/share/doc/paintwisp/copyright` for Debian license texts and replacement instructions. The Arch package uses system libraries. Download PaintWisp-0.3.0-library-sources.tar.xz here for the corresponding library sources and build information at no charge.
