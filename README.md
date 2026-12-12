# PaintWisp

PaintWisp is an offline drawing studio for ages 4–12+. Start with a blank canvas, color one of 120 pictures or add your own characters to 24 painted scenes. No accounts, tracking, ads or audio.

![The Galaxy studio with floating tools and a beach scene decorated with ocean and bird stamps](docs/workspace.png)

## Install 0.1.0 on x86-64 Linux

These unsigned packages are awaiting desktop verification. Use a trusted copy. In the directory containing both packages and the checksum file, run `sha256sum -c SHA256SUMS.txt`. Check that both files report OK. Checksums detect file changes but do not authenticate the sender.

**Linux Mint 22.x+ and Ubuntu 24.04 LTS+**

```sh
sudo apt update
sudo apt install ./paintwisp_0.1.0-1_amd64.deb
```

**CachyOS and Omarchy**

Apply normal system updates before installing. On Omarchy use the standard system updater.

```sh
sudo pacman -U ./paintwisp-0.1.0-1-x86_64.pkg.tar.zst
```

Open **PaintWisp** from the Graphics menu or run `paintwisp` as a regular account. Install a newer local package with the same command and its new filename. For removal use `sudo apt remove paintwisp` or `sudo pacman -R paintwisp`. Removal leaves artwork, preferences and recovery copies in place.

## Runtime and source

The Arch package uses system Python, PySide6 and Qt 6. The Debian package uses system Python with private dynamically linked portions of PySide6 Essentials, Shiboken6 and Qt 6.12.1 under LGPLv3, plus ICU 73. Library notices and source locations are in `/usr/share/doc/paintwisp/copyright` and `third-party.txt` on Debian-based systems. Update PaintWisp to update its private libraries. Printing requires a configured print service.

In a source checkout, use Python 3.12+ with PySide6 Essentials and a working Qt Wayland or X11 plugin. Run `python -m paintwisp` or test with `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests`. Native build instructions are in `packaging/BUILD.md` in the source tree.

## Draw

- **Coloring Pages** has ten illustrated collections. Pick a category and tap any of its 12 pictures to start coloring.
- **New Drawing** opens a size picker. Start with Wide (1920 × 1080), 4K, Square, Portrait, US Letter, A4 or Custom (1–4096 pixels per side). Import opens a PNG or JPEG within the same limits. Transparency is flattened onto white.
- Tap or drag with your finger or mouse. Pick Brush, Pencil, Marker, Crayon, Rainbow or Spray. Eraser paints white. Use the eyedropper to sample a color, then pick another tool. Fill colors connected pixels of the same color.
- Drag to draw lines or shapes. Tap the shape preview in Style to choose one of six shapes and toggle the optional fill. For text, enter a message in Style and tap where its baseline should start. Text becomes paint once placed.
- Choose Stamp and tap Pick stamp to browse 300 pictures across 12 illustrated categories. Tap the paper to place one. For Magic, tap the preview in Style to compare 20 decorative brushes. Set symmetry to reflect strokes horizontally, vertically or both.
- **Tools** and **Style** float above the paper. Pin them separately, hide them with the arrows or tap their tabs to bring them back. More colors expands the swatches. Choose color opens the full picker.
- Use + and − or the wheel to zoom. Select Pan and drag to move the paper. Fit resets the view. F11 toggles full screen, Esc exits full screen and F1 opens help.
- Undo with Ctrl+Z and redo with Ctrl+Shift+Z. History holds up to 60 strokes or 192 MiB of snapshots.

## Keep your work

**Save** (Ctrl+S) writes a new PNG inside PaintWisp in your configured Pictures directory. Earlier versions stay intact. Home shows eight recent pictures. Gallery browses all saved copies and can move a picture to the system Trash after confirmation.

**Output** exports a separate PNG or JPEG to a new filename, or prints a copy scaled to the page. Export leaves the current drawing’s save status unchanged. If a write fails, keep the drawing open, choose a fresh filename and check available space and permissions. The destination must support atomic no-replace rename or hard links.

Every 30 seconds the studio checks for unsaved changes between strokes. **Recovery** opens local snapshots left by an interrupted session. Save the recovered picture before removing its original snapshot. Saving or explicitly discarding the active drawing clears its current session snapshot. Changes since the last snapshot may be lost after a crash.

Settings controls automatic panel hiding, recovery and the System, Light, Dark, Ocean, Forest and Galaxy themes. Preferences and pins use the XDG configuration folder under PaintWisp/studio.ini. Drafts use the XDG data folder under PaintWisp/drafts.

Before 1.0, controls and settings may change between minor versions. Saved PNGs remain independent.

[Artwork credits](docs/artwork.md) · [MIT license](LICENSE)
