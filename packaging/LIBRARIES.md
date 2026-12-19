# PaintWisp 0.2.0 Debian library sources

From the extracted library archive, check the original upstream distributions and unpack them in a fresh directory.

```sh
sha256sum -c packaging/inputs.sha256
for f in *.tar.xz icu4c-73_2-src.tgz; do tar xf "$f"; done
```

The archives contain the complete source distributions, including third-party code, headers, build controls, generators and licenses. See NOTICE.txt for the installed terms, replacement rights and upstream URLs. LICENSE covers PaintWisp's own files. The unmodified x86-64 PySide6 Essentials and Shiboken6 wheels are identified by filename and SHA-256 in packaging/runtime.py. That script selects the distributed subset without patching it. Compare the original installation from /usr/lib/paintwisp with `sha256sum -c /absolute/path/to/runtime.sha256`.

- qtbase 6.12.1 supplies Core, GUI, Widgets, Print Support, DBus, OpenGL, XCB, Wayland client support and plugins.
- qtsvg and qtwayland 6.12.1 provide SVG and additional Wayland sources.
- pyside-setup 6.12.1 includes PySide6, Shiboken6, the generator, typesystems, build_scripts and upstream automation.
- ICU4C 73.2 supplies the ICU libraries and data.

## Build compatible shared libraries

Use a Linux x86-64 development system with a C++17 compiler, make, CMake, Ninja, Perl, pkg-config, Python 3.12 with headers and venv, LLVM and libclang. Install development headers for the system dependencies in packaging/debian.sh including XCB, XKB, Wayland, EGL, OpenGL, D-Bus, CUPS, font and compression libraries, plus Wayland protocols. Use the upstream README files for tool versions and optional dependencies. Set LLVM_INSTALL_DIR to the LLVM prefix. General build tools and system dependencies are installed separately.

These commands illustrate a local shared build. Preserve the ABI, enabled features and plugin versions when substituting individual files. Check Qt's configuration summary for the required backends before building. The upstream wheel build environment can differ.

```sh
set -e
src=$PWD
prefix="$src/local"
export PATH="$prefix/bin:$PATH"
export LD_LIBRARY_PATH="$prefix/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export PKG_CONFIG_PATH="$prefix/lib/pkgconfig${PKG_CONFIG_PATH:+:$PKG_CONFIG_PATH}"
(cd icu/source && ./runConfigureICU Linux --prefix="$prefix" && make && make install)
for mod in qtbase qtsvg qtwayland; do
    mkdir "build-$mod"
    (
        cd "build-$mod"
        tree="$src/$mod-everywhere-src-6.12.1"
        if [ "$mod" = qtbase ]; then
            "$tree/configure" -prefix "$prefix" -opensource -confirm-license -shared -release -icu -nomake examples -nomake tests
        else
            "$prefix/bin/qt-configure-module" "$tree"
        fi
        cmake --build . --parallel 2
        cmake --install .
    )
done
python3 -m venv env
. env/bin/activate
(cd pyside-setup-everywhere-src-6.12.1 &&
    python -m pip install -r requirements.txt &&
    python setup.py install --ignore-git --qtpaths="$prefix/bin/qtpaths" \
        --limited-api=yes --module-subset=Core,Gui,Test,Widgets,PrintSupport)
```

## Use a replacement

For a complete alternative installation, copy just the installed application directory `/usr/lib/paintwisp/paintwisp` into an empty directory. From that directory run `python -m paintwisp` with the new environment active. For individual replacements use a private copy of the entire installation.

```sh
work=$(mktemp -d)
cp -R /usr/lib/paintwisp/. "$work/"
cd "$work"
# Replace compatible files here, keeping the corresponding names and paths.
python3 -B -m paintwisp
```

Qt and ICU libraries go under PySide6/Qt/lib, plugins under PySide6/Qt/plugins, and bindings under PySide6 or shiboken6. Keep symlink targets available. For a system installation an administrator can replace the same files under /usr/lib/paintwisp. Package updates may overwrite those changes. No signing key is required. The installed application includes its Python source. To recreate the Debian package use packaging/BUILD.md in the matching PaintWisp checkout with the supplied inputs and the pinned wheels.

Distribute this archive at no charge beside the Debian download, with equally accessible links for as long as binaries are offered. Preserve the notices and license terms.
