## PaintWisp v0.1.0

Draw offline with brushes, shapes, text and symmetry. Choose from 120 coloring pages, 300 stamps, 24 backgrounds and 20 magic brushes. Browse your gallery, recover interrupted work and export PNG or JPEG pictures. No accounts, tracking, advertising or audio.

### Install

Download your unsigned native package and `SHA256SUMS.txt`. Run `sha256sum --ignore-missing -c SHA256SUMS.txt` and confirm your package reports OK. In the download folder, run the command for your system.

- Linux Mint 22.x+ or Ubuntu 24.04 LTS+ — `sudo apt install ./paintwisp_0.1.0-1_amd64.deb`
- CachyOS or Omarchy — apply normal system updates, then run `sudo pacman -U ./paintwisp-0.1.0-1-x86_64.pkg.tar.zst`

Start PaintWisp from the Graphics menu or run `paintwisp`.

Installation and launch were confirmed on CachyOS and Omarchy. Linux Mint and Ubuntu 24.04 LTS passed with the earlier Debian package before the license documentation update.

### Known limitations

On one Linux Mint machine, a launcher icon issue cleared after opening the shortcut properties. It did not recur on a second machine. The cause is unknown. Physical touchscreen input and physical printer output remain unverified.

### Licenses and source

PaintWisp uses the MIT License. The Debian runtime includes Qt, PySide6 Essentials and Shiboken6 under LGPLv3. See `/usr/share/doc/paintwisp/copyright` for Debian license texts and replacement instructions. The Arch package uses system libraries. Download PaintWisp-0.1.0-library-sources.tar.xz here for the corresponding library sources and build information at no charge. This release supersedes the pending-verification wording in the Arch README and the unreleased label in the Arch changelog.
