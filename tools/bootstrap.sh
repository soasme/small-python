#!/bin/sh
# Fetch the previous release's spyc into DIR (default .obj/bootstrap): the
# spyc that builds this tree's spyc, which never builds itself
# (docs/build.md 9.1). Each release moves VERSION and the checksums to the
# release before it (Workflow, AGENTS.md).
#
#   tools/bootstrap.sh [DIR]
set -eu
VERSION=0.11.2
DIR=${1:-.obj/bootstrap}
DIR=${DIR%/}
case "$(uname -s)-$(uname -m)" in
    Linux-x86_64) platform=linux-x86_64 archive=tar.gz
        sum=5aceb8af5a883c2e299a316e72861337048de805815a23cee02ebd5ff0377f0b ;;
    Linux-aarch64 | Linux-arm64) platform=linux-arm64 archive=tar.gz
        sum=00aa2c186bbca5814d41fd2690a8e0027542b59f4653cf65815b1ccd79be2ed3 ;;
    Darwin-arm64) platform=macos-arm64 archive=tar.gz
        sum=c82a7ad86e3fc52ef15d4b378557f3adfa47c34b7664db918d93a30be63752f4 ;;
    Darwin-x86_64) platform=macos-x86_64 archive=tar.gz
        sum=45a0b751650580345b66804e123bcb6fdb039275eb69bce449334ca28e9a4b28 ;;
    MINGW*-x86_64 | MSYS*-x86_64 | CYGWIN*-x86_64) platform=windows-x86_64 archive=zip
        sum=dbd247d3f93f028db090255fdaa7675bf2c9ecc6318c20365c9d531e37c54d27 ;;
    *) echo "bootstrap: spyc $VERSION has no release for $(uname -sm); build spyc with SPYC_BOOTSTRAP=path/to/spyc" >&2
       exit 1 ;;
esac
if [ "$(cat "$DIR/VERSION" 2>/dev/null)" = "$VERSION" ]; then exit 0; fi
name=small-python-$VERSION-$platform
mkdir -p "$DIR"
curl -sSfL --retry 5 --retry-all-errors -o "$DIR/$name.$archive" "https://github.com/soasme/small-python/releases/download/v$VERSION/$name.$archive"
if command -v sha256sum >/dev/null; then actual=$(sha256sum "$DIR/$name.$archive"); else actual=$(shasum -a 256 "$DIR/$name.$archive"); fi
if [ "${actual%% *}" != "$sum" ]; then
    echo "bootstrap: $name.$archive does not match its checksum" >&2
    rm -f "$DIR/$name.$archive"
    exit 1
fi
case $archive in
    zip) if command -v unzip >/dev/null; then unzip -q "$DIR/$name.$archive" -d "$DIR"
         else powershell -NoProfile -Command "Expand-Archive -Force -Path '$DIR/$name.$archive' -DestinationPath '$DIR'"; fi ;;
    *) tar -xf "$DIR/$name.$archive" -C "$DIR" ;;
esac
for file in "$DIR/$name"/spyc*; do cp "$file" "$DIR/"; done
rm -rf "$DIR/$name" "$DIR/$name.$archive"
echo "$VERSION" > "$DIR/VERSION"
