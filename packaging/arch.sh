#!/bin/bash
# Prepare the local sources and recipe for the official clean chroot builder.
set -euo pipefail
out=$(realpath "${1:?Specify an empty build directory}")
mkdir -p "$out"
version=$(git show HEAD:paintwisp/__init__.py | sed -n 's/^__version__ = "\(.*\)"$/\1/p')
name=paintwisp-$version
git archive --prefix="$name/" -o "$out/$name.tar" HEAD
hash=$(sha256sum "$out/$name.tar")
git show HEAD:packaging/PKGBUILD |
    sed -e "s/@VERSION@/$version/" -e "s/@SHA256@/${hash%% *}/" > "$out/PKGBUILD"
