#!/bin/sh
# Fetch the previous release's spyc into DIR (default .obj/bootstrap): the
# spyc that builds this tree's spyc, which never builds itself
# (docs/build.md 9.1). Each release moves VERSION and the checksums to the
# release before it (Workflow, AGENTS.md).
#
#   tools/bootstrap.sh [DIR]
set -eu
VERSION=0.10.1
DIR=${1:-.obj/bootstrap}
case "$(uname -s)-$(uname -m)" in
    Linux-x86_64) platform=linux-x86_64 archive=tar.gz
        sum=d5671db08a8b9816c303cf8cff36602d89b8f99d9ab8a012db5ae82019d56cda ;;
    Linux-aarch64 | Linux-arm64) platform=linux-arm64 archive=tar.gz
        sum=2f3ac18d0e1b231051258475b4a52dc4e61ad0ebac5b0a052ea44a20156a658c ;;
    Darwin-arm64) platform=macos-arm64 archive=tar.gz
        sum=34d22c2a07d07e8a233a90b59ce9a875b952427980b5b15db869b1955e10ca49 ;;
    Darwin-x86_64) platform=macos-x86_64 archive=tar.gz
        sum=487ab5d61c3c07a610e34b5dcfd1fdce201d5edd440f4e427f50d346ef5688fd ;;
    MINGW*-x86_64 | MSYS*-x86_64 | CYGWIN*-x86_64) platform=windows-x86_64 archive=zip
        sum=6eafb00c4400d507d58bde0130c0c5bf34b15cfbd94f4a0d8ffa649decfc45a7 ;;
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
    zip) unzip -q "$DIR/$name.$archive" -d "$DIR" ;;
    *) tar -xf "$DIR/$name.$archive" -C "$DIR" ;;
esac
for file in "$DIR/$name"/spyc*; do cp "$file" "$DIR/"; done
rm -rf "$DIR/$name" "$DIR/$name.$archive"
echo "$VERSION" > "$DIR/VERSION"
