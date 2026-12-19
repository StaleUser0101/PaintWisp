## PaintWisp v0.2.0

In Magic, turn on **Random Size** in Style to vary marks throughout a stroke. All 20 effects use the slider as the maximum and vary down to a quarter of that size. Tap the dice row to toggle Random Size. The slider reads Maximum Size when enabled and keeps its value. Leave the switch off for the original brush behavior.

Choose from 24 restored 4K backgrounds. Red upright thumbtacks keep panels open. Yellow angled thumbtacks allow auto-hide. Eraser shows size controls and remembers your color. Symmetry has been removed.

### Install

Download your unsigned native package and `SHA256SUMS.txt`. Run `sha256sum --ignore-missing -c SHA256SUMS.txt` and confirm your package reports OK. In the download folder, run the command for your system.

- Linux Mint 22.x+ or Ubuntu 24.04 LTS+ — `sudo apt install ./paintwisp_0.2.0-1_amd64.deb`
- CachyOS or Omarchy — apply normal system updates, then run `sudo pacman -U ./paintwisp-0.2.0-1-x86_64.pkg.tar.zst`

Start PaintWisp from the Graphics menu or run `paintwisp`.

### Known limitations

On one Linux Mint machine, a launcher icon issue cleared after opening the shortcut properties. It did not recur on a second machine. The cause is unknown. Physical touchscreen input and physical printer output remain unverified.

### Licenses and source

PaintWisp uses the MIT License. The Debian runtime includes Qt, PySide6 Essentials and Shiboken6 under LGPLv3. See `/usr/share/doc/paintwisp/copyright` for Debian license texts and replacement instructions. The Arch package uses system libraries. Download PaintWisp-0.2.0-library-sources.tar.xz here for the corresponding library sources and build information at no charge.
