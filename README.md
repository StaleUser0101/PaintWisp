# PaintWisp

An offline drawing studio for ages 4–12+. Choose a canvas, draw with a finger or mouse, and return to your eight most recent drawings from Home. No accounts, tracking, ads or audio.

![Ocean workspace with the drawing tools open and a rainbow drawn in six colors](docs/workspace.png)

## Run from source

Version 0.1.0 is in development. The x86-64 desktop targets are Mint 22.x+, Ubuntu 24.04 LTS+, CachyOS and Omarchy. Desktop and package acceptance is pending. Native Debian and Arch packages are planned.

Use Python 3.12 or later with PySide6 Essentials and a working Qt 6 Wayland or X11 platform plugin. Development checks used PySide6 6.12.1. From the project root run `python -m paintwisp`. No compilation or background service is needed. To run the tests use `QT_QPA_PLATFORM=offscreen python -m unittest discover -s tests`.

## Draw

- Start with Wide (1920 × 1080), 4K, Square, Portrait, US Letter, A4 or Custom (1–4096 pixels per side).
- Pick Brush or the finer, hard-edged Pencil. Tap a swatch or choose Color for more. Eraser paints white. Size adjusts the tip.
- Begin drawing to hide the tools. Tap Tools to bring them back or Pin to keep them open. Hide folds the panel away. Pin and the Home theme persist in the configuration directory under PaintWisp/studio.ini.
- Use + and − or the wheel to zoom. Choose Pan and drag to move the paper. Fit resets the view. F11 toggles full screen, Esc exits full screen and F1 opens help.
- Undo with Ctrl+Z and redo with Ctrl+Shift+Z. History is limited to 60 strokes or 192 MiB of snapshots, whichever comes first.

## Keep your work

Save (Ctrl+S) writes a new PNG inside PaintWisp in your configured Pictures directory. Earlier copies stay intact. Save before closing. Recovery after a crash is unavailable. If saving fails, keep the drawing open and check available space, permissions and filesystem support for hard links.

To update a source checkout, replace the program files with a newer version. To uninstall, remove the program files. Keep drawings and settings separately. Before 1.0, controls and configuration may change between minor versions. Saved PNGs remain independent.

[MIT license](LICENSE)
