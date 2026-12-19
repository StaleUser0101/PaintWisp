# Building PaintWisp

Start with a clean source checkout. The version comes from paintwisp/__init__.py. Use the release commit timestamp for SOURCE_DATE_EPOCH. Run these commands from the project root.

## Arch

Use Arch devtools with an up-to-date x86-64 clean chroot using the official core and extra repositories. The preparation script pins the local Git archive of HEAD and fills in the PKGBUILD template.

```sh
set -eu
export SOURCE_DATE_EPOCH=$(git log -1 --format=%ct)
build=$(mktemp -d)
bash packaging/arch.sh "$build"
(cd "$build" && extra-x86_64-build -- -T)
mkdir -p dist
cp "$build"/paintwisp-*.pkg.tar.zst dist/
```

Inspect the package, including .BUILDINFO and .PKGINFO, then remove the temporary build directory. The package uses system libraries.

## Debian

Build on Ubuntu 24.04 amd64 with bash, dpkg, curl, xz-utils and python3-venv. The pinned runtime supports systems without packaged PySide6. The build extracts shared libraries without modifying them. The application never downloads dependencies.

```sh
set -eu
export SOURCE_DATE_EPOCH=$(git log -1 --format=%ct)
inputs=$(mktemp -d)
python3 -m venv "$inputs/venv"
"$inputs/venv/bin/pip" download --only-binary=:all: -d "$inputs" PySide6-Essentials==6.12.1
(
    cd "$inputs"
    for name in qtbase qtwayland qtsvg; do
        curl -fLsS "https://download.qt.io/official_releases/qt/6.12/6.12.1/submodules/$name-everywhere-src-6.12.1.tar.xz" -o "$name.tar.xz"
    done
    curl -fLsS https://download.qt.io/official_releases/QtForPython/pyside6/PySide6-6.12.1-src/pyside-setup-everywhere-src-6.12.1.tar.xz -o pyside.tar.xz
    curl -fLsS https://raw.githubusercontent.com/unicode-org/icu/release-73-2/icu4c/LICENSE -o icu.txt
    curl -fLsS https://github.com/unicode-org/icu/releases/download/release-73-2/icu4c-73_2-src.tgz -o icu4c-73_2-src.tgz
    sha256sum -c "$OLDPWD/packaging/inputs.sha256"
    for archive in *.tar.xz; do tar xf "$archive"; done
)
bash packaging/debian.sh "$inputs" dist
bash packaging/library-sources.sh "$inputs" dist
```

Keep the matching library sources, build instructions and licensing information available with distributed binaries. Remove the temporary build inputs after archiving the necessary materials. Recheck library hashes, licenses, advisories, dynamic dependencies and all target environments when changing the runtime.

## Integrity

```sh
cd dist
sha256sum *.deb *.pkg.tar.zst *-library-sources.tar.xz > SHA256SUMS.txt
sha256sum -c SHA256SUMS.txt
```
